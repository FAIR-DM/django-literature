"""Tests for ``demo/smoke.py``: the link patterns and checks the walk depends on.

Each pattern is asserted against the HTML the front end really renders, so it cannot keep
passing after the templates move on.
"""

import json
import re
import urllib.request
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from django.urls import reverse

from demo.smoke import (
    BODY_EXCERPT_LIMIT,
    CITATION_BAR_RE,
    CONFIRM_IMPORT_RE,
    CONTRIBUTOR_LINK_RE,
    CREATE_LINK_RE,
    DELETE_LINK_RE,
    EDIT_LINK_RE,
    EXPORT_KINDS,
    EXPORT_LINK_RE,
    IMPORT_LINK_RE,
    ITEM_LINK_RE,
    RESTART_IMPORT_RE,
    SECOND_PAGE_LINK_RE,
    DemoWalk,
    SmokeCheckFailed,
    editor_post,
    editor_state,
    encode_multipart,
    form_fields,
)
from literature.ui.contributors import name_text
from tests.factories import ItemFactory, ItemNameFactory

DEMO_URLS = Path(__file__).resolve().parent.parent.parent / "demo" / "urls.py"


class TestItemLinkPattern:
    def test_matches_the_anchor_the_catalogue_list_renders(self, client, db):
        item = ItemFactory(title="A Walked Reference")

        response = client.get(reverse("literature:item-list"))
        matches = ITEM_LINK_RE.findall(response.content.decode())

        assert (
            reverse("literature:item-detail", kwargs={"pk": item.pk}),
            item.title,
        ) in matches

    def test_does_not_match_a_contributor_link(self, db):
        # Both live under /catalogue/; only the reference page's path is a bare
        # primary key (ADR-0015), and a pattern that matched both would send the
        # walk to a contributor page while reporting a reference page.
        item_name = ItemNameFactory(item=ItemFactory())
        contributor_path = reverse(
            "literature:contributor-detail", kwargs={"pk": item_name.name.pk}
        )

        assert ITEM_LINK_RE.search(f'<a href="{contributor_path}">Someone</a>') is None


class TestSecondPageLinkPattern:
    def test_matches_the_bare_link_the_paginated_list_renders(self, client, db):
        ItemFactory.create_batch(30)

        response = client.get(reverse("literature:item-list"))
        match = SECOND_PAGE_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("query") == "?page=2"

    def test_matches_a_link_the_paginated_list_renders_when_a_filter_is_also_in_force(
        self, client, db
    ):
        # A second query parameter joins the pagination link with the HTML
        # entity `&amp;`, not a bare `&` (`{% querystring %}`'s own
        # escaping) — the guard reads this straight off
        # raw HTML (demo/smoke.py), so the pattern itself has to tolerate
        # the entity rather than relying on an unescape step upstream of it.
        ItemFactory.create_batch(30, language="en")

        response = client.get(reverse("literature:item-list"), {"language": "en"})
        match = SECOND_PAGE_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("query") == "?language=en&amp;page=2"

    def test_matches_a_page_link_that_also_carries_a_leading_parameter(self):
        match = SECOND_PAGE_LINK_RE.search('href="?sort=title&page=2"')

        assert match is not None
        assert match.group("query") == "?sort=title&page=2"

    def test_matches_a_page_link_that_also_carries_a_trailing_parameter(self):
        match = SECOND_PAGE_LINK_RE.search('href="?page=2&sort=title"')

        assert match is not None
        assert match.group("query") == "?page=2&sort=title"

    def test_does_not_match_a_link_with_no_page_parameter(self):
        assert SECOND_PAGE_LINK_RE.search('href="?sort=title"') is None

    def test_does_not_match_a_different_page_number(self):
        assert SECOND_PAGE_LINK_RE.search('href="?page=20"') is None


class TestContributorLinkPattern:
    def test_matches_the_anchor_the_reference_page_renders(self, client, db):
        item = ItemFactory()
        item_name = ItemNameFactory(item=item)

        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        match = CONTRIBUTOR_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse(
            "literature:contributor-detail", kwargs={"pk": item_name.name.pk}
        )
        assert match.group("text") == name_text(item_name.name)


class TestReferencePagePatterns:
    @pytest.fixture
    def body(self, client, db):
        item = ItemFactory()

        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        return item, response.content.decode()

    def test_the_citation_bar_pattern_matches_the_bar_the_reference_page_renders(
        self, body
    ):
        _item, content = body

        assert CITATION_BAR_RE.search(content) is not None

    def test_the_citation_bar_pattern_does_not_match_a_page_without_the_bar(self):
        assert CITATION_BAR_RE.search('<div class="footer"></div>') is None

    def test_the_export_pattern_finds_one_link_for_each_download_the_page_renders(
        self, body
    ):
        item, content = body

        found = {
            match.group("kind"): match.group("path")
            for match in EXPORT_LINK_RE.finditer(content)
        }

        assert found == {
            kind: reverse(
                "literature:item-export", kwargs={"pk": item.pk, "kind": kind}
            )
            for kind in EXPORT_KINDS
        }


class TestPatternPrefix:
    def test_the_demo_mounts_the_front_end_where_the_patterns_look_for_it(self):
        # The suite reaches these pages through reverse() under tests/urls.py, so a
        # test suite that stayed green would say nothing about where the demo serves
        # them. Read the demo's URLconf as text: importing it evaluates
        # admin.site.urls against the suite's app registry, which is the coupling
        # this suite avoids.
        source = DEMO_URLS.read_text(encoding="utf-8")

        assert re.search(r'mount\(\s*"catalogue/",\s*literature\b', source)


class TestFailureReport:
    def test_bounds_the_body_it_reports(self):
        # The demo runs with DEBUG = True, so an unbounded body would put Django's
        # technical-500 page — settings and the request environment — into a public log.
        walk = DemoWalk("http://127.0.0.1:8000")

        with pytest.raises(SmokeCheckFailed) as excinfo:
            walk.fail(
                "http://127.0.0.1:8000/catalogue/",
                500,
                "unsuccessful response",
                "SECRET" * 1000,
            )

        body_excerpt = str(excinfo.value).split("\n", 1)[1]
        assert len(body_excerpt) == BODY_EXCERPT_LIMIT

    def test_names_the_url_the_status_and_the_reason(self):
        walk = DemoWalk("http://127.0.0.1:8000")

        with pytest.raises(SmokeCheckFailed) as excinfo:
            walk.fail(
                "http://127.0.0.1:8000/catalogue/2/", 404, "unsuccessful response"
            )

        message = str(excinfo.value)
        assert "http://127.0.0.1:8000/catalogue/2/" in message
        assert "404" in message
        assert "unsuccessful response" in message


class FakeResponse:
    """The part of ``urlopen``'s return value ``get`` uses."""

    def __init__(self, body, final_url):
        self.body = body
        self.final_url = final_url

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self):
        return self.body.encode()

    def geturl(self):
        return self.final_url


class TestLoginRedirect:
    def test_a_redirect_to_a_login_page_fails_the_check(self, monkeypatch):
        monkeypatch.setattr(
            "urllib.request.OpenerDirector.open",
            lambda self, url, timeout=None: FakeResponse(
                "<h1>Log in</h1>", "http://127.0.0.1:8000/accounts/login/?next=/"
            ),
        )
        walk = DemoWalk("http://127.0.0.1:8000")

        with pytest.raises(SmokeCheckFailed):
            walk.get("http://127.0.0.1:8000/catalogue/")

    def test_a_page_served_without_a_login_returns_its_body(self, monkeypatch):
        monkeypatch.setattr(
            "urllib.request.OpenerDirector.open",
            lambda self, url, timeout=None: FakeResponse(
                "<h1>Catalogue</h1>", "http://127.0.0.1:8000/catalogue/"
            ),
        )
        walk = DemoWalk("http://127.0.0.1:8000")

        assert walk.get("http://127.0.0.1:8000/catalogue/") == "<h1>Catalogue</h1>"


class TestSignIn:
    def test_a_refused_sign_in_fails_the_check(self, monkeypatch):
        monkeypatch.setattr(
            "urllib.request.OpenerDirector.open",
            lambda self, request, timeout=None: FakeResponse(
                '<form method="post"><input name="username"></form>',
                "http://127.0.0.1:8000/admin/login/?next=/catalogue/",
            ),
        )
        walk = DemoWalk("http://127.0.0.1:8000")

        with pytest.raises(SmokeCheckFailed):
            walk.sign_in()

    def test_a_sign_in_that_lands_on_the_catalogue_passes(self, monkeypatch):
        monkeypatch.setattr(
            "urllib.request.OpenerDirector.open",
            lambda self, request, timeout=None: FakeResponse(
                "<h1>Catalogue</h1>", "http://127.0.0.1:8000/catalogue/"
            ),
        )
        walk = DemoWalk("http://127.0.0.1:8000")

        walk.sign_in()


class TestSharedOpener:
    def test_the_walk_builds_one_opener_carrying_a_cookie_processor(self):
        walk = DemoWalk("http://127.0.0.1:8000")

        assert isinstance(walk.opener, urllib.request.OpenerDirector)
        cookie_handlers = [
            h
            for h in walk.opener.handlers
            if isinstance(h, urllib.request.HTTPCookieProcessor)
        ]
        assert len(cookie_handlers) == 1


class TestCreateLinkPattern:
    def test_matches_the_anchor_the_catalogue_list_renders(self, client, db):
        response = client.get(reverse("literature:item-list"))
        match = CREATE_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse("literature:item-create")


class TestEditLinkPattern:
    def test_matches_the_anchor_the_reference_page_renders(self, client, db):
        item = ItemFactory()

        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        match = EDIT_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse(
            "literature:item-update", kwargs={"pk": item.pk}
        )


class TestEditorState:
    def test_the_edit_page_hands_over_the_reference_it_opens_with(self, client, db):
        item = ItemFactory(title="Round Trip Title", citation_key="rt-001")
        ItemNameFactory(item=item)

        response = client.get(reverse("literature:item-update", kwargs={"pk": item.pk}))
        state = editor_state(response.content.decode())

        assert state["fields"]["title"] == "Round Trip Title"
        assert state["citation_key"] == "rt-001"
        assert state["type"] == item.type
        assert len(state["contributors"]) == 1
        assert state["identifiers"] == []
        assert state["dates"] == {}

    def test_the_add_page_started_with_a_type_carries_a_contributor_row(
        self, client, db
    ):
        response = client.get(reverse("literature:item-create"), {"type": "book"})
        state = editor_state(response.content.decode())

        assert state["type"] == "book"
        assert [row["role"] for row in state["contributors"]] == ["author"]

    def test_a_page_with_no_state_is_refused(self):
        with pytest.raises(ValueError, match="no editor state"):
            editor_state("<h1>Catalogue</h1>")

    def test_the_post_carries_the_token_and_the_state_as_one_field(self, client, db):
        response = client.get(reverse("literature:item-create"), {"type": "book"})
        body = response.content.decode()
        state = editor_state(body)

        fields = editor_post(body, state)

        assert fields["csrfmiddlewaretoken"]
        assert json.loads(fields["state"]) == state


class TestDeleteLinkPattern:
    def test_matches_the_anchor_the_reference_page_renders(self, client, db):
        item = ItemFactory()

        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        match = DELETE_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse(
            "literature:item-delete", kwargs={"pk": item.pk}
        )


class TestFormFields:
    def test_captures_the_csrf_token_of_the_add_page_form(self, client, db):
        response = client.get(reverse("literature:item-create"))
        fields = form_fields(response.content.decode())

        assert fields.get("csrfmiddlewaretoken")

    def test_a_textarea_fields_content_is_captured_as_its_value(self):
        body = '<form><textarea name="note">\nTwo\nlines.</textarea></form>'

        assert form_fields(body) == {"note": "Two\nlines."}

    def test_a_field_with_no_name_is_not_captured(self):
        body = (
            '<form><input type="checkbox" checked><input name="kept" value="1"></form>'
        )

        assert form_fields(body) == {"kept": "1"}

    def test_the_delete_confirmation_carries_only_the_csrf_token(self, client, db):
        # require_confirmation is off: the confirmation page's
        # form has nothing to fill in, only the token to post back.
        item = ItemFactory()

        response = client.get(reverse("literature:item-delete", kwargs={"pk": item.pk}))
        fields = form_fields(response.content.decode())

        assert list(fields) == ["csrfmiddlewaretoken"]


class TestMultipartEncoder:
    def test_a_view_parses_back_the_same_fields_and_file(self):
        body, content_type = encode_multipart(
            {"format": "bibtex"},
            {
                "file": (
                    "import-sample.bib",
                    b"@book{Key2020, title={A Title}}",
                    "application/octet-stream",
                )
            },
        )

        request = RequestFactory().post(
            "/catalogue/import/", data=body, content_type=content_type
        )

        assert request.POST.get("format") == "bibtex"
        uploaded = request.FILES["file"]
        assert uploaded.name == "import-sample.bib"
        assert uploaded.read() == b"@book{Key2020, title={A Title}}"


class TestImportLinkPattern:
    def test_matches_the_anchor_the_catalogue_list_renders(self, client, db):
        response = client.get(reverse("literature:item-list"))
        match = IMPORT_LINK_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse("literature:item-import")


class TestConfirmImportPattern:
    def test_matches_the_form_the_preview_page_really_renders(self, client, db):
        upload = SimpleUploadedFile(
            "import.bib", b"@article{Key2020, title={A Title}, address={x}}"
        )
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload},
            follow=True,
        )
        match = CONFIRM_IMPORT_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse("literature:item-import-confirm")


class TestRestartImportPattern:
    def test_matches_the_form_the_preview_page_really_renders(self, client, db):
        upload = SimpleUploadedFile(
            "import.bib", b"@article{Key2020, title={A Title}, address={x}}"
        )
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload},
            follow=True,
        )
        match = RESTART_IMPORT_RE.search(response.content.decode())

        assert match is not None
        assert match.group("path") == reverse("literature:item-import-restart")
