"""Tests for ``literature/ui/static/literature/citation.js`` and the copy buttons of
``reference-page.js``, driven on a reference page in a browser."""

from urllib.parse import urlsplit

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from literature.choices import DateType, IdentifierType, NameRole
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)
from tests.test_ui.conftest import in_browser

ENTRY = "[data-literature-entry]"
IN_TEXT = "[data-literature-in-text]"
STYLE = "[data-literature-style]"
BAR = "[data-literature-preview-bar]"
BODY = "#literature-preview-body"
TOASTS = "[data-literature-toasts]"
#: The header's title: clicking the middle of the header lands on the style list at 390 px.
TITLE = "[data-literature-toggle] .literature-preview-title"
OPEN_KEY = "literature.preview.open"
DOI = "10.1000/clip"

#: Hosts a reference page may ask for besides the test server. django-mvp's page shell
#: loads its icon font from here; nothing of the package's own is allowed to.
ALLOWED_HOSTS = {"cdn.jsdelivr.net"}


@pytest.fixture
def reference(db):
    """Return a stored book with an author, a year and a DOI."""
    item = ItemFactory(type="book", title="Deep Time")
    ItemNameFactory(
        item=item, name=NameFactory(family="Rowe", given="Ada"), role=NameRole.AUTHOR
    )
    ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
    ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value=DOI)
    return item


@pytest.fixture
def other_reference(db):
    """Return a second stored book, to open after the first."""
    item = ItemFactory(type="book", title="Shallow Time")
    ItemNameFactory(item=item, name=NameFactory(family="Lowe"), role=NameRole.AUTHOR)
    ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2021")
    return item


@pytest.fixture
def clipboard(signed_in, live_server):
    """Return the page with clipboard access granted to the test server."""
    signed_in.context.grant_permissions(
        ["clipboard-read", "clipboard-write"], origin=live_server.url
    )
    return signed_in


def open_reference(page, live_server, item):
    """Open the page of *item* and wait for its citation bar to be drawn."""
    page.goto(f"{live_server.url}{item.get_absolute_url()}")
    page.wait_for_selector(BAR, state="attached")
    page.wait_for_selector("[data-literature-toggle][aria-expanded]")


def clipboard_types(page):
    """Return what the clipboard holds, by type."""
    return page.evaluate(
        """async () => {
            const held = {};
            for (const item of await navigator.clipboard.read()) {
                for (const type of item.types) {
                    held[type] = await (await item.getType(type)).text();
                }
            }
            return held;
        }"""
    )


def chosen_label(page):
    """Return the label of the style the bar has selected."""
    return page.locator(f"{STYLE} option:checked").inner_text()


@in_browser
class TestBrowserCitationStyle:
    def test_choosing_a_style_redraws_the_citation_without_leaving_the_page(
        self, signed_in, live_server, reference
    ):
        open_reference(signed_in, live_server, reference)
        address = signed_in.url
        signed_in.evaluate("window.sameDocument = true")
        before = (
            signed_in.locator(ENTRY).inner_text(),
            signed_in.locator(IN_TEXT).inner_text(),
        )

        with signed_in.expect_request(
            lambda request: (
                request.url.startswith(
                    f"{live_server.url}{reverse('literature:item-citation', args=[reference.pk])}"
                )
                and "style=ieee" in request.url
            )
        ):
            signed_in.select_option(STYLE, "ieee")

        expect(signed_in.locator(ENTRY)).not_to_have_text(before[0])
        expect(signed_in.locator(IN_TEXT)).not_to_have_text(before[1])
        assert signed_in.url == address
        assert signed_in.evaluate("window.sameDocument") is True

    def test_the_chosen_style_is_posted_to_be_remembered(
        self, signed_in, live_server, reference
    ):
        open_reference(signed_in, live_server, reference)

        with signed_in.expect_request(
            lambda request: (
                request.method == "POST"
                and urlsplit(request.url).path == reverse("literature:citation-style")
            )
        ) as posted:
            signed_in.select_option(STYLE, "ieee")

        assert posted.value.post_data == "style=ieee"


@in_browser
class TestBrowserCopyingACitation:
    def test_copy_puts_the_formatted_and_the_plain_citation_on_the_clipboard(
        self, clipboard, live_server, reference
    ):
        open_reference(clipboard, live_server, reference)
        plain = clipboard.locator(BAR).get_attribute("data-text")

        clipboard.click("[data-literature-copy-entry]")

        expect(clipboard.locator(TOASTS)).to_contain_text(chosen_label(clipboard))
        held = clipboard_types(clipboard)
        assert "<i>" in held["text/html"]
        assert held["text/plain"] == plain
        assert "<i>" not in held["text/plain"]

    def test_the_announcement_names_the_style_that_was_chosen(
        self, clipboard, live_server, reference
    ):
        open_reference(clipboard, live_server, reference)
        clipboard.select_option(STYLE, "ieee")
        expect(clipboard.locator(ENTRY)).to_be_visible()

        clipboard.click("[data-literature-copy-entry]")

        label = chosen_label(clipboard)
        expect(clipboard.locator(f"{TOASTS} [role=none]")).to_contain_text(label)
        expect(clipboard.locator(TOASTS)).to_have_attribute("aria-live", "polite")

    def test_copy_leaves_plain_text_where_the_browser_cannot_write_formatted_text(
        self, clipboard, live_server, reference
    ):
        clipboard.add_init_script("window.ClipboardItem = undefined")
        open_reference(clipboard, live_server, reference)
        plain = clipboard.locator(BAR).get_attribute("data-text")

        clipboard.click("[data-literature-copy-entry]")

        expect(clipboard.locator(TOASTS)).to_contain_text(chosen_label(clipboard))
        assert clipboard.evaluate("navigator.clipboard.readText()") == plain

    def test_the_in_text_copy_puts_the_in_text_form_on_the_clipboard(
        self, clipboard, live_server, reference
    ):
        open_reference(clipboard, live_server, reference)
        in_text = clipboard.locator(BAR).get_attribute("data-in-text")

        clipboard.click("[data-literature-copy-in-text]")

        assert clipboard.evaluate("navigator.clipboard.readText()") == in_text
        expect(clipboard.locator(f"{TOASTS} [role=none]")).to_have_count(1)


@in_browser
class TestBrowserCopyButtons:
    def test_a_copy_button_writes_its_value_and_announces_it(
        self, clipboard, live_server, reference
    ):
        open_reference(clipboard, live_server, reference)
        button = clipboard.locator(f"[data-copy-value='{DOI}'] button")

        button.click()

        assert clipboard.evaluate("navigator.clipboard.readText()") == DOI
        copied = clipboard.locator(f"[data-copy-value='{DOI}']").get_attribute(
            "data-copied"
        )
        expect(clipboard.locator(TOASTS)).to_contain_text(copied)

    def test_copy_link_writes_the_address_of_the_page(
        self, clipboard, live_server, reference
    ):
        open_reference(clipboard, live_server, reference)

        clipboard.locator("[data-literature-copy-link]:visible").first.click()

        assert clipboard.evaluate("navigator.clipboard.readText()") == clipboard.url
        expect(clipboard.locator(f"{TOASTS} [role=none]")).to_have_count(1)


@in_browser
class TestBrowserExportLinks:
    def test_an_export_link_announces_its_download(
        self, signed_in, live_server, reference
    ):
        open_reference(signed_in, live_server, reference)
        link = signed_in.locator("[data-literature-export=ris]")
        announced = link.get_attribute("data-downloaded")

        with signed_in.expect_download():
            link.click()

        expect(signed_in.locator(TOASTS)).to_contain_text(announced)


@in_browser
class TestBrowserBarOpenState:
    @pytest.mark.parametrize(("width", "open_by_default"), [(1400, True), (390, False)])
    def test_the_bar_starts_open_on_a_wide_screen_and_folded_on_a_narrow_one(
        self, signed_in, live_server, reference, width, open_by_default
    ):
        signed_in.set_viewport_size({"width": width, "height": 900})

        open_reference(signed_in, live_server, reference)

        body = signed_in.locator(BODY)
        if open_by_default:
            expect(body).to_be_visible()
        else:
            expect(body).to_be_hidden()

    def test_folding_the_bar_keeps_it_folded_on_the_next_reference(
        self, signed_in, live_server, reference, other_reference
    ):
        signed_in.set_viewport_size({"width": 1400, "height": 900})
        open_reference(signed_in, live_server, reference)
        signed_in.click(TITLE)
        expect(signed_in.locator(BODY)).to_be_hidden()

        signed_in.goto(f"{live_server.url}{other_reference.get_absolute_url()}")
        signed_in.wait_for_selector(BAR, state="attached")

        expect(signed_in.locator(BODY)).to_be_hidden()
        assert signed_in.evaluate(f"localStorage.getItem('{OPEN_KEY}')") == "0"

    def test_opening_the_bar_keeps_it_open_on_a_narrow_screen(
        self, signed_in, live_server, reference, other_reference
    ):
        signed_in.set_viewport_size({"width": 390, "height": 900})
        open_reference(signed_in, live_server, reference)
        expect(signed_in.locator("[data-literature-toggle]")).to_have_attribute(
            "aria-expanded", "false"
        )
        signed_in.click(TITLE)
        expect(signed_in.locator(BODY)).to_be_visible()

        signed_in.goto(f"{live_server.url}{other_reference.get_absolute_url()}")
        signed_in.wait_for_selector(BAR, state="attached")

        expect(signed_in.locator(BODY)).to_be_visible()


@in_browser
class TestBrowserNothingLeavesTheSite:
    def test_citing_copying_and_downloading_ask_no_other_host(
        self, page, live_server, client, reference
    ):
        session = client.cookies["sessionid"].value
        page.context.add_cookies(
            [{"name": "sessionid", "value": session, "url": live_server.url}]
        )
        page.context.grant_permissions(
            ["clipboard-read", "clipboard-write"], origin=live_server.url
        )
        asked = []
        page.on("request", lambda request: asked.append(request.url))
        own_host = urlsplit(live_server.url).netloc

        open_reference(page, live_server, reference)
        page.select_option(STYLE, "ieee")
        expect(page.locator(ENTRY)).to_be_visible()
        page.click("[data-literature-copy-entry]")
        page.click("[data-literature-copy-in-text]")
        for kind in ("bibtex", "ris", "csl-json"):
            with page.expect_download():
                page.click(f"[data-literature-export={kind}]")
        page.wait_for_load_state("networkidle")

        elsewhere = {
            urlsplit(url).netloc
            for url in asked
            if urlsplit(url).scheme in ("http", "https")
            and urlsplit(url).netloc != own_host
        }
        assert elsewhere <= ALLOWED_HOSTS
