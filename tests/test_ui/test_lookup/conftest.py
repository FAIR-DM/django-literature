"""Fixtures for the lookup tests: recorded answers from the registries."""

import io
import ipaddress
import json
import socket
import ssl
from pathlib import Path

import pytest

from literature.ui.lookup import fetch
from tests.factories import UserFactory

LOOKUP_DATA = Path(__file__).resolve().parents[2] / "data" / "lookup"


@pytest.fixture
def recorded():
    """Return a function that loads ``tests/data/lookup/<name>.json``.

    Each call returns a fresh copy, so a test may change what it loads.
    """

    def load(name):
        return json.loads((LOOKUP_DATA / f"{name}.json").read_text())

    return load


class FakeSocket:
    """A socket that answers one canned reply and records what was sent."""

    def __init__(self, network, address, reply):
        self.network = network
        self.address = address
        self.reply = reply
        self.sent = b""
        self.timeouts = []
        self.shut = False

    def settimeout(self, value):
        self.timeouts.append(value)

    def sendall(self, data):
        self.sent += data

    def shutdown(self, how):
        self.shut = True

    def makefile(self, mode="rb", *args, **kwargs):
        if self.network.trickle:
            return io.BufferedReader(TrickleReader(self))
        return SlowReader(self.network, self.reply)

    def close(self):
        pass


class SlowReader(io.BytesIO):
    """A reader whose every read moves the fake clock on."""

    def __init__(self, network, data):
        super().__init__(data)
        self.network = network

    def read(self, *args):
        self.network.clock += self.network.step
        return super().read(*args)

    def read1(self, *args):
        self.network.clock += self.network.step
        return super().read1(*args)

    def readinto(self, buffer):
        self.network.clock += self.network.step
        return super().readinto(buffer)

    def readline(self, *args):
        self.network.clock += self.network.step
        return super().readline(*args)


class TrickleReader(io.RawIOBase):
    """A reader that hands over one byte per read, as a slow server does.

    Every byte takes a step of the fake clock, and a socket shut down meanwhile
    reads as closed.
    """

    def __init__(self, fake):
        self.fake = fake
        self.rest = io.BytesIO(fake.reply)

    def readable(self):
        return True

    def readinto(self, buffer):
        self.fake.network.pass_time(self.fake.network.step)
        if self.fake.shut:
            return 0
        data = self.rest.read(1)
        buffer[: len(data)] = data
        return len(data)


class FakeTimer:
    """A timer the fake clock runs when it passes the delay."""

    def __init__(self, due, action):
        self.due = due
        self.action = action
        self.cancelled = False
        self.ran = False

    def cancel(self):
        self.cancelled = True


class FakeContext:
    """A TLS context that records the server name and wraps nothing."""

    def __init__(self, network):
        self.network = network

    def wrap_socket(self, sock, server_hostname=None):
        self.network.tls_names.append(server_hostname)
        if self.network.tls_error:
            raise ssl.SSLError("handshake failed")
        return sock


class FakeNetwork:
    """The resolver, the socket factory and the clock a fetch talks to."""

    def __init__(self):
        self.dns = {}
        self.refuse = set()
        self.replies = []
        self.resolved = []
        self.opened = []
        self.sockets = []
        self.tls_names = []
        self.tls_error = False
        self.clock = 0.0
        self.step = 0.0
        self.connect_cost = 0.0
        self.trickle = False
        self.timers = []

    def start_timer(self, delay, action):
        timer = FakeTimer(self.clock + delay, action)
        self.timers.append(timer)
        return timer

    def pass_time(self, seconds):
        """Move the clock on and run every timer that has come due."""
        self.clock += seconds
        for timer in self.timers:
            if timer.due <= self.clock and not (timer.cancelled or timer.ran):
                timer.ran = True
                timer.action()

    def resolve(self, host, port):
        self.resolved.append(host)
        if host in self.dns:
            answer = self.dns[host]
            return answer.pop(0) if answer and isinstance(answer[0], list) else answer
        try:
            ipaddress.ip_address(host)
        except ValueError:
            raise socket.gaierror("no such name") from None
        return [host]

    def open_socket(self, address, timeout):
        self.opened.append(address)
        self.clock += self.connect_cost
        if address[0] in self.refuse:
            raise ConnectionRefusedError("refused")
        reply = self.replies.pop(0) if self.replies else reply_to(404)
        fake = FakeSocket(self, address, reply)
        self.sockets.append(fake)
        return fake

    def monotonic(self):
        return self.clock


def reply_to(status, body=b"", headers=None):
    """Return the bytes of an HTTP answer with ``status`` and ``body``."""
    lines = [f"HTTP/1.1 {status} Status"]
    given = {"Content-Length": str(len(body)), **(headers or {})}
    lines += [f"{name}: {value}" for name, value in given.items()]
    return ("\r\n".join(lines) + "\r\n\r\n").encode() + body


@pytest.fixture
def network(monkeypatch):
    """Replace the resolver, the socket factory, the clock and TLS."""
    fake = FakeNetwork()
    monkeypatch.setattr(fetch, "resolve", fake.resolve)
    monkeypatch.setattr(fetch, "open_socket", fake.open_socket)
    monkeypatch.setattr(fetch, "monotonic", fake.monotonic)
    monkeypatch.setattr(fetch, "start_timer", fake.start_timer)
    monkeypatch.setattr(
        fetch.ssl, "create_default_context", lambda *args, **kwargs: FakeContext(fake)
    )
    return fake


@pytest.fixture
def answer():
    """Return the function that builds an HTTP answer."""
    return reply_to


@pytest.fixture
def recorded_text():
    """Return a function that reads ``tests/data/lookup/<filename>`` as text."""

    def load(filename):
        return (LOOKUP_DATA / filename).read_text()

    return load


class FakeRegistry:
    """The fetch function, answering recorded bodies and noting each request.

    An address nobody gave an answer for is a 404.
    """

    def __init__(self):
        self.answers = {}
        self.calls = []

    def answer(self, url, body, content_type="application/json"):
        """Answer ``url`` with ``body``, given as text, bytes or a JSON value."""
        if not isinstance(body, str | bytes):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.answers[url] = fetch.Fetched(body, content_type, url)

    def fail(self, url, cause):
        """Make ``url`` fail with ``cause``."""
        self.answers[url] = fetch.FetchFailed(cause)

    @property
    def urls(self):
        """The addresses asked for, in order."""
        return [url for url, accept in self.calls]

    def __call__(self, url, accept, max_bytes=fetch.MAX_BYTES):
        self.calls.append((url, accept))
        outcome = self.answers.get(url, fetch.FetchFailed(fetch.NOT_FOUND))
        if isinstance(outcome, fetch.FetchFailed):
            raise outcome
        return outcome


@pytest.fixture
def registry(monkeypatch):
    """Replace the fetch function with one that answers recorded bodies."""
    fake = FakeRegistry()
    monkeypatch.setattr(fetch, "fetch", fake)
    return fake


@pytest.fixture
def other_user(db):
    """Return a second saved user."""
    return UserFactory(username="other.user")
