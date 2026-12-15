"""Tests for ``literature/ui/lookup/fetch.py``: the one outside request."""

import pytest

from literature.ui.lookup import fetch, reasons

PUBLIC = "93.184.216.34"
OTHER_PUBLIC = "8.8.8.8"

NON_PUBLIC = [
    "127.0.0.1",
    "10.0.0.1",
    "169.254.169.254",
    "::1",
    "fe80::1",
    "fc00::1",
    "0.0.0.0",  # noqa: S104
    "::ffff:127.0.0.1",
    "64:ff9b::7f00:1",
    "::127.0.0.1",
    "100.64.0.1",
    "224.0.0.1",
    "ff0e::1",
    "::ffff:0:a00:1",
    "fec0::1",
]


def literal(address):
    """Return ``address`` as it is written in a web address."""
    return f"[{address}]" if ":" in address else address


class TestNonPublicHosts:
    @pytest.mark.parametrize("address", NON_PUBLIC)
    def test_a_name_answering_with_it_is_refused_without_a_connection(
        self, network, address
    ):
        network.dns["intranet.example"] = [address]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://intranet.example/", "text/html")

        assert raised.value.cause == fetch.NON_PUBLIC
        assert raised.value.reason is reasons.HOST_REFUSED
        assert network.opened == []

    @pytest.mark.parametrize("name", ["2130706433", "0x7f000001", "0177.0.0.1"])
    def test_a_spelling_the_resolver_turns_into_loopback_is_refused(
        self, network, name
    ):
        network.dns[name] = ["127.0.0.1"]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch(f"http://{name}/", "text/html")

        assert raised.value.cause == fetch.NON_PUBLIC
        assert network.opened == []

    def test_one_private_address_among_public_ones_refuses_the_host(self, network):
        network.dns["mixed.example"] = [PUBLIC, "10.0.0.1"]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://mixed.example/", "text/html")

        assert raised.value.cause == fetch.NON_PUBLIC
        assert network.opened == []

    @pytest.mark.parametrize("status", [301, 302, 307])
    @pytest.mark.parametrize("address", NON_PUBLIC)
    def test_a_redirect_to_it_is_refused_before_the_second_connection(
        self, network, answer, status, address
    ):
        network.dns["start.example"] = [PUBLIC]
        target = f"http://{literal(address)}/inside"
        network.replies = [answer(status, headers={"Location": target})]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://start.example/", "text/html")

        assert raised.value.cause == fetch.NON_PUBLIC
        assert network.opened == [(PUBLIC, 80)]


class TestWhereTheConnectionGoes:
    def test_the_socket_opens_to_the_checked_address_and_not_the_name(
        self, network, answer
    ):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"hello", {"Content-Type": "text/plain"})]

        fetched = fetch.fetch("https://example.org/page", "text/html")

        assert network.opened == [(PUBLIC, 443)]
        assert fetched.body == b"hello"
        assert fetched.content_type == "text/plain"
        assert fetched.final_url == "https://example.org/page"

    def test_tls_names_the_host_and_the_request_carries_it(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x")]

        fetch.fetch("https://example.org/page", "text/html")

        assert network.tls_names == ["example.org"]
        assert b"Host: example.org\r\n" in network.sockets[0].sent

    def test_the_name_is_resolved_once_per_hop(self, network, answer):
        network.dns["example.org"] = [[PUBLIC], ["127.0.0.1"]]
        network.replies = [answer(200, b"x")]

        fetch.fetch("http://example.org/", "text/html")

        assert network.opened == [(PUBLIC, 80)]
        assert network.resolved == ["example.org"]

    def test_the_second_address_is_tried_when_the_first_refuses(self, network, answer):
        network.dns["example.org"] = [PUBLIC, OTHER_PUBLIC]
        network.refuse = {PUBLIC}
        network.replies = [answer(200, b"x")]

        fetched = fetch.fetch("http://example.org/", "text/html")

        assert network.opened == [(PUBLIC, 80), (OTHER_PUBLIC, 80)]
        assert fetched.body == b"x"

    def test_every_address_refusing_is_could_not_reach(self, network):
        network.dns["example.org"] = [PUBLIC, OTHER_PUBLIC]
        network.refuse = {PUBLIC, OTHER_PUBLIC}

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.COULD_NOT_REACH
        assert raised.value.reason is reasons.UNREACHABLE


class TestWhatIsAllowed:
    @pytest.mark.parametrize("url", ["ftp://example.org/", "file:///etc/passwd"])
    def test_a_scheme_other_than_http_and_https_is_refused(self, network, url):
        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch(url, "text/html")

        assert raised.value.cause == fetch.COULD_NOT_OPEN
        assert network.resolved == []

    @pytest.mark.parametrize(
        "url", ["http://example.org:8080/", "https://example.org:22/"]
    )
    def test_a_port_other_than_80_and_443_is_refused(self, network, url):
        network.dns["example.org"] = [PUBLIC]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch(url, "text/html")

        assert raised.value.cause == fetch.NON_PUBLIC
        assert network.opened == []

    def test_a_redirect_to_a_scheme_not_allowed_is_refused(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(302, headers={"Location": "ftp://example.org/"})]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.COULD_NOT_OPEN


class TestAnswersThatCloseTheConnection:
    def test_a_server_that_closes_after_its_answer_is_read_to_the_end(
        self, network, answer
    ):
        network.dns["registry.example"] = [PUBLIC]
        network.replies = [answer(200, b"whole body", headers={"Connection": "close"})]

        fetched = fetch.fetch("http://registry.example/", "text/plain")

        assert fetched.body == b"whole body"


class TestRedirects:
    def test_five_redirects_are_followed(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [
            *[answer(302, headers={"Location": f"/{n}"}) for n in range(1, 6)],
            answer(200, b"end"),
        ]

        fetched = fetch.fetch("http://example.org/0", "text/html")

        assert fetched.body == b"end"
        assert fetched.final_url == "http://example.org/5"

    def test_a_sixth_redirect_stops(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [
            answer(302, headers={"Location": f"/{n}"}) for n in range(1, 8)
        ]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/0", "text/html")

        assert raised.value.cause == fetch.TOO_MANY_REDIRECTS

    def test_a_redirect_with_no_location_is_not_answered(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(302)]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.NOT_ANSWERED


class TestLimits:
    def test_a_body_over_the_cap_is_too_large(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x" * 5000)]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html", max_bytes=4096)

        assert raised.value.cause == fetch.TOO_LARGE

    def test_a_body_at_the_cap_is_read_whole(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x" * 4096)]

        fetched = fetch.fetch("http://example.org/", "text/html", max_bytes=4096)

        assert len(fetched.body) == 4096

    def test_a_body_sent_a_byte_at_a_time_times_out_at_the_deadline(
        self, network, answer
    ):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x" * 1000)]
        network.trickle = True
        network.step = 1.0

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.TIMED_OUT
        assert network.sockets[0].shut

    def test_headers_sent_a_byte_at_a_time_time_out_at_the_deadline(
        self, network, answer
    ):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(404, b"", {"X-Slow": "y" * 100})]
        network.trickle = True
        network.step = 1.0

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.TIMED_OUT

    def test_an_answer_in_time_leaves_no_timer_running(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x")]

        fetch.fetch("http://example.org/", "text/html")

        assert all(timer.cancelled for timer in network.timers)
        assert not network.sockets[0].shut

    def test_the_deadline_is_checked_before_each_connect(self, network):
        network.dns["example.org"] = [PUBLIC, OTHER_PUBLIC]
        network.refuse = {PUBLIC, OTHER_PUBLIC}
        network.connect_cost = 25.0

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.TIMED_OUT
        assert network.opened == [(PUBLIC, 80)]


class TestFailures:
    def test_a_resolver_failure_is_could_not_reach(self, network):
        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://nowhere.example/", "text/html")

        assert raised.value.cause == fetch.COULD_NOT_REACH

    def test_a_tls_failure_is_could_not_open(self, network):
        network.dns["example.org"] = [PUBLIC]
        network.tls_error = True

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("https://example.org/", "text/html")

        assert raised.value.cause == fetch.COULD_NOT_OPEN
        assert raised.value.reason is reasons.PAGE_UNOPENED

    @pytest.mark.parametrize("status", [404, 410])
    def test_a_missing_record_is_not_found(self, network, answer, status):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(status)]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.NOT_FOUND
        assert raised.value.reason is reasons.NO_RECORD

    @pytest.mark.parametrize("status", [400, 403, 429, 500, 503])
    def test_any_other_status_is_not_answered(self, network, answer, status):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(status)]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.NOT_ANSWERED

    def test_a_garbled_answer_is_could_not_open(self, network):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [b"not http at all\r\n\r\n"]

        with pytest.raises(fetch.FetchFailed) as raised:
            fetch.fetch("http://example.org/", "text/html")

        assert raised.value.cause == fetch.COULD_NOT_OPEN


class TestUserAgent:
    def user_agent(self, network):
        sent = network.sockets[0].sent.decode()
        return next(
            line.split(": ", 1)[1]
            for line in sent.split("\r\n")
            if line.lower().startswith("user-agent:")
        )

    def test_the_contact_is_given_when_set(self, network, answer, settings):
        settings.LITERATURE = {"LOOKUP_CONTACT": "editor@example.org"}
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x")]

        fetch.fetch("http://example.org/", "text/html")

        agent = self.user_agent(network)
        assert agent.startswith("django-literature/")
        assert agent.endswith(" (reference lookup; editor@example.org)")

    def test_the_contact_and_its_separator_are_left_out_when_unset(
        self, network, answer, settings
    ):
        settings.LITERATURE = {}
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x")]

        fetch.fetch("http://example.org/", "text/html")

        assert self.user_agent(network).endswith(" (reference lookup)")

    def test_the_accept_header_is_sent(self, network, answer):
        network.dns["example.org"] = [PUBLIC]
        network.replies = [answer(200, b"x")]

        fetch.fetch("http://example.org/", "application/json")

        assert b"Accept: application/json\r\n" in network.sockets[0].sent
