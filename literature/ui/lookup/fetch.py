"""The one outside request a lookup makes, to a public address it has checked.

Not a public interface. A host is resolved once, every address it answers with
must be public, and the connection is made to those addresses, never to the
name again. Redirects are followed by hand and each hop is checked afresh.
"""

import contextlib
import http.client
import ipaddress
import socket
import ssl
import threading
import time
from dataclasses import dataclass
from importlib import metadata
from urllib.parse import urljoin, urlsplit

from literature.ui.lookup import config, reasons

COULD_NOT_REACH = "could_not_reach"
COULD_NOT_OPEN = "could_not_open"
TIMED_OUT = "timed_out"
TOO_LARGE = "too_large"
TOO_MANY_REDIRECTS = "too_many_redirects"
NOT_FOUND = "not_found"
NOT_ANSWERED = "not_answered"
NON_PUBLIC = "non_public"

CAUSES = {
    COULD_NOT_REACH: reasons.UNREACHABLE,
    COULD_NOT_OPEN: reasons.PAGE_UNOPENED,
    TIMED_OUT: reasons.UNREACHABLE,
    TOO_LARGE: reasons.PAGE_UNOPENED,
    TOO_MANY_REDIRECTS: reasons.PAGE_UNOPENED,
    NOT_FOUND: reasons.NO_RECORD,
    NOT_ANSWERED: reasons.UNREACHABLE,
    NON_PUBLIC: reasons.HOST_REFUSED,
}

MAX_BYTES = 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = 10.0
DEADLINE = 20.0
CHUNK = 16 * 1024
PORTS = {"http": 80, "https": 443}
REDIRECTS = {301, 302, 303, 307, 308}
NAT64_PREFIX = bytes.fromhex("0064ff9b0000000000000000")
COMPATIBLE_PREFIX = bytes(12)
TRANSLATED_PREFIX = bytes.fromhex("0000000000000000ffff0000")
SITE_LOCAL = ipaddress.ip_network("fec0::/10")


class FetchFailed(Exception):
    """A request that did not give an answer.

    Attributes:
        cause: Which of the module's cause constants stopped the request.
        reason: The sentence-bearing reason that cause is shown as.
    """

    def __init__(self, cause: str):
        super().__init__(cause)
        self.cause = cause
        self.reason = CAUSES[cause]


@dataclass(frozen=True)
class Fetched:
    """An answer read whole.

    Attributes:
        body: The bytes of the answer, never longer than the cap asked for.
        content_type: The ``Content-Type`` header, empty when absent.
        final_url: The address the answer came from after any redirects.
    """

    body: bytes
    content_type: str
    final_url: str


def resolve(host: str, port: int) -> list[str]:
    """Return every address ``host`` resolves to, in the resolver's order.

    Args:
        host: A name or an address.
        port: The port the connection will use.

    Returns:
        The addresses as text, each once.

    Raises:
        OSError: The name does not resolve.
    """
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(dict.fromkeys(str(info[4][0]) for info in found))


def open_socket(address: tuple[str, int], timeout: float) -> socket.socket:
    """Open a connected socket to ``address``.

    Args:
        address: The address as text and the port.
        timeout: Seconds to wait to connect and between reads.

    Returns:
        The connected socket.

    Raises:
        OSError: The connection could not be made.
    """
    return socket.create_connection(address, timeout)


monotonic = time.monotonic


def start_timer(delay: float, action):
    """Run ``action`` once, ``delay`` seconds from now, on a thread of its own.

    Args:
        delay: Seconds to wait.
        action: The function to call with no arguments.

    Returns:
        The running timer; its ``cancel()`` stops it.
    """
    timer = threading.Timer(delay, action)
    timer.daemon = True
    timer.start()
    return timer


def is_public(address: str) -> bool:
    """Say whether a connection to ``address`` is one the site will make.

    Args:
        address: An IPv4 or IPv6 address as text.

    Returns:
        True only for a global, non-multicast address. An IPv6 address that
        embeds an IPv4 one is judged as the IPv4 address, and a site-local one is
        refused.
    """
    try:
        found = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(found, ipaddress.IPv6Address):
        if found.ipv4_mapped is not None:
            found = found.ipv4_mapped
        elif found.packed[:12] in (NAT64_PREFIX, COMPATIBLE_PREFIX, TRANSLATED_PREFIX):
            found = ipaddress.IPv4Address(found.packed[12:])
        elif found in SITE_LOCAL:
            return False
    return found.is_global and not found.is_multicast


def remaining(deadline: float) -> float:
    """Return the seconds left to ``deadline``.

    Args:
        deadline: A reading of the clock.

    Returns:
        The seconds left.

    Raises:
        FetchFailed: None are left.
    """
    left = deadline - monotonic()
    if left <= 0:
        raise FetchFailed(TIMED_OUT)
    return left


def connect_checked(port: int, addresses: list[str], deadline: float) -> socket.socket:
    """Connect to the first of ``addresses`` that accepts.

    Args:
        port: The port to connect to.
        addresses: The checked addresses, in the order to try them.
        deadline: The clock reading after which no connection is begun.

    Returns:
        The connected socket.

    Raises:
        FetchFailed: Every address refused or timed out, or the deadline passed.
    """
    cause = COULD_NOT_REACH
    for address in addresses:
        timeout = min(TIMEOUT, remaining(deadline))
        try:
            return open_socket((address, port), timeout)
        except TimeoutError:
            cause = TIMED_OUT
        except OSError:
            cause = COULD_NOT_REACH
    raise FetchFailed(cause)


class CheckedHTTPConnection(http.client.HTTPConnection):
    """A plain connection that goes to addresses already checked."""

    def __init__(self, host, port, addresses, deadline):
        super().__init__(host, port)
        self.addresses = addresses
        self.deadline = deadline

    def connect(self):
        """Connect to the checked addresses, never resolving the name."""
        self.sock = connect_checked(self.port, self.addresses, self.deadline)


class CheckedHTTPSConnection(http.client.HTTPSConnection):
    """A TLS connection that goes to addresses already checked."""

    def __init__(self, host, port, addresses, deadline):
        super().__init__(host, port)
        self.addresses = addresses
        self.deadline = deadline

    def connect(self):
        """Connect to the checked addresses and open TLS for the host's name."""
        sock = connect_checked(self.port, self.addresses, self.deadline)
        try:
            self.sock = ssl.create_default_context().wrap_socket(
                sock, server_hostname=self.host
            )
        except BaseException:
            sock.close()
            raise


def user_agent() -> str:
    """Return the user agent every request carries.

    Returns:
        ``django-literature/<version> (reference lookup; <contact>)``, with
        the contact and its separator left out when none is set.
    """
    try:
        version = metadata.version("django-literature")
    except metadata.PackageNotFoundError:
        version = "unknown"
    contact = config.contact()
    note = f"reference lookup; {contact}" if contact else "reference lookup"
    return f"django-literature/{version} ({note})"


def check_host(host: str, port: int) -> list[str]:
    """Resolve ``host`` once and check every address it answers with.

    Args:
        host: The name or address from the web address.
        port: The port the connection will use.

    Returns:
        The addresses, all public.

    Raises:
        FetchFailed: The name did not resolve, or an address is not public.
    """
    try:
        addresses = resolve(host, port)
    except (OSError, UnicodeError, ValueError) as error:
        raise FetchFailed(COULD_NOT_REACH) from error
    if not addresses:
        raise FetchFailed(COULD_NOT_REACH)
    if not all(is_public(address) for address in addresses):
        raise FetchFailed(NON_PUBLIC)
    return addresses


def read_body(
    response: http.client.HTTPResponse,
    max_bytes: int,
    deadline: float,
) -> bytes:
    """Read the body in chunks, stopping at the cap and at the deadline.

    Args:
        response: The answer whose headers have been read.
        max_bytes: The longest body accepted.
        deadline: The clock reading after which reading stops.

    Returns:
        The body.

    Raises:
        FetchFailed: The body is longer than ``max_bytes`` or time ran out.
    """
    chunks: list[bytes] = []
    size = 0
    while True:
        remaining(deadline)
        chunk = response.read(CHUNK)
        if not chunk:
            return b"".join(chunks)
        size += len(chunk)
        if size > max_bytes:
            raise FetchFailed(TOO_LARGE)
        chunks.append(chunk)


def hop(url: str, accept: str, max_bytes: int, deadline: float):
    """Make one request, without following a redirect.

    Args:
        url: The address to request.
        accept: The ``Accept`` header to send.
        max_bytes: The longest body accepted.
        deadline: The clock reading after which the call stops.

    Returns:
        A ``Fetched`` for an answer, or the absolute address to go to next.

    Raises:
        FetchFailed: The request did not give an answer.
    """
    parts = urlsplit(url)
    host = parts.hostname
    if parts.scheme not in PORTS or not host:
        raise FetchFailed(COULD_NOT_OPEN)
    port = parts.port or PORTS[parts.scheme]
    if port not in PORTS.values():
        raise FetchFailed(NON_PUBLIC)
    addresses = check_host(host, port)
    connection_class = (
        CheckedHTTPSConnection if parts.scheme == "https" else CheckedHTTPConnection
    )
    connection = connection_class(host, port, addresses, deadline)
    expired = threading.Event()
    timer = None
    try:
        connection.connect()
        timer = start_timer(remaining(deadline), cut_connection(connection, expired))
        try:
            outcome = answer_from(connection, url, accept, max_bytes, deadline)
        except (FetchFailed, OSError, http.client.HTTPException) as error:
            if expired.is_set():
                raise FetchFailed(TIMED_OUT) from error
            raise
        if expired.is_set():
            raise FetchFailed(TIMED_OUT)
        return outcome
    finally:
        if timer is not None:
            timer.cancel()
        connection.close()


def cut_connection(connection: http.client.HTTPConnection, expired: threading.Event):
    """Return the action that cuts a connection when its deadline passes.

    Args:
        connection: The connected connection.
        expired: The event the action sets before it cuts.

    Returns:
        A function taking no arguments.
    """
    sock = connection.sock

    def cut():
        expired.set()
        with contextlib.suppress(OSError):
            sock.shutdown(socket.SHUT_RDWR)

    return cut


def answer_from(
    connection: http.client.HTTPConnection,
    url: str,
    accept: str,
    max_bytes: int,
    deadline: float,
):
    """Send the request on a connected connection and read what comes back.

    Args:
        connection: The connected connection.
        url: The address requested.
        accept: The ``Accept`` header to send.
        max_bytes: The longest body accepted.
        deadline: The clock reading after which reading stops.

    Returns:
        A ``Fetched`` for an answer, or the absolute address to go to next.

    Raises:
        FetchFailed: The request did not give an answer.
    """
    parts = urlsplit(url)
    target = parts.path or "/"
    if parts.query:
        target = f"{target}?{parts.query}"
    connection.request(
        "GET",
        target,
        headers={
            "Accept": accept,
            "User-Agent": user_agent(),
            "Accept-Encoding": "identity",
            "Connection": "close",
        },
    )
    response = connection.getresponse()
    status = response.status
    if status in REDIRECTS:
        location = response.getheader("Location")
        if not location:
            raise FetchFailed(NOT_ANSWERED)
        return urljoin(url, location)
    if status in (404, 410):
        raise FetchFailed(NOT_FOUND)
    if not 200 <= status < 300:
        raise FetchFailed(NOT_ANSWERED)
    body = read_body(response, max_bytes, deadline)
    return Fetched(body, response.getheader("Content-Type") or "", url)


def fetch(url: str, accept: str, max_bytes: int = MAX_BYTES) -> Fetched:
    """Fetch ``url`` from a public address, following at most five redirects.

    Args:
        url: An ``http`` or ``https`` address on port 80 or 443.
        accept: The ``Accept`` header to send.
        max_bytes: The longest body accepted.

    Returns:
        The body, its content type and the address it came from.

    Raises:
        FetchFailed: The request did not give an answer; ``cause`` says why.
    """
    deadline = monotonic() + DEADLINE
    for redirects in range(MAX_REDIRECTS + 1):
        try:
            outcome = hop(url, accept, max_bytes, deadline)
        except FetchFailed:
            raise
        except TimeoutError as error:
            raise FetchFailed(TIMED_OUT) from error
        except (
            OSError,
            http.client.HTTPException,
            ValueError,
            UnicodeError,
        ) as error:
            raise FetchFailed(COULD_NOT_OPEN) from error
        if isinstance(outcome, Fetched):
            return outcome
        if redirects == MAX_REDIRECTS:
            break
        url = outcome
    raise FetchFailed(TOO_MANY_REDIRECTS)
