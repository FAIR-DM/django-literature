"""Tests for ``literature/ui/static/literature/item-form.js`` and the citation bar's draft mode.

Everything here needs a browser: the script's keyboard, focus, drag, storage and timing. The
tests run the demo-less test site on a live server and drive it with Playwright. Under the
``CI`` environment variable the first test installs Chromium; a browser that cannot start
fails the test, never skips it.
"""

import os
import subprocess
import sys

import pytest
from django.urls import reverse

from tests.factories import ItemFactory, ItemNameFactory, NameFactory

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.django_db(transaction=True),
    pytest.mark.usefixtures("chromium_installed"),
]

# Playwright's sync API runs an event loop in the test's thread, and Django refuses the ORM
# there unless told otherwise. Set before the test database is made, so at import.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

ADD = "literature:item-create"
ROW = "[data-editor-contributor]"
FAMILY = "[data-editor-family]"


@pytest.fixture(scope="session")
def chromium_installed():
    """Install Chromium where the job has none: the browser tests never skip."""
    if os.environ.get("CI"):
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"],
            check=True,
        )


@pytest.fixture
def signed_in(page, live_server, client):
    """Return the browser page, signed in as the editor, with the outside world cut off."""
    session = client.cookies["sessionid"].value
    page.context.add_cookies(
        [{"name": "sessionid", "value": session, "url": live_server.url}]
    )
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(live_server.url)
            else route.abort()
        ),
    )
    return page


@pytest.fixture
def editor_page(signed_in, live_server):
    """Return a page open on the form for a new book."""
    signed_in.goto(f"{live_server.url}{reverse(ADD)}?type=book")
    signed_in.wait_for_selector("[data-editor-form]", state="visible")
    return signed_in


def state_of(page):
    """Return the state the editor holds right now."""
    return page.evaluate(
        "JSON.parse(JSON.stringify(Alpine.$data("
        "document.querySelector('[data-literature-editor]')).state))"
    )


def families(page):
    """Return the family names in the contributor list, in order."""
    return page.locator(f"{ROW} {FAMILY}").evaluate_all("els => els.map(e => e.value)")


def paste(page, selector, text):
    """Paste *text* into the box at *selector*, as the clipboard would."""
    page.evaluate(
        """([selector, text]) => {
            const box = document.querySelector(selector);
            const data = new DataTransfer();
            data.setData("text", text);
            box.dispatchEvent(new ClipboardEvent("paste", {
                clipboardData: data, bubbles: true, cancelable: true }));
        }""",
        [selector, text],
    )


class TestStartScreen:
    def test_choosing_a_type_opens_the_form_with_the_title_focused(
        self, signed_in, live_server
    ):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.click('[data-editor-type="book"]')
        assert signed_in.evaluate("document.activeElement.id") == "field-title"
        assert state_of(signed_in)["type"] == "book"


class TestReading:
    """What the script makes of text, asked of its parts in one trip to the browser."""

    def test_typed_dates_are_read(self, editor_page):
        cases = {
            "2017": "2017",
            "2017-12": "2017-12",
            "4 Dec 2017": "2017-12-04",
            "December 2017": "2017-12",
            "12/04/2017": "2017-04-12",
            "31 Feb 2017": None,
            "sometime": None,
        }
        read = editor_page.evaluate(
            """cases => Object.fromEntries(cases.map(text => {
                const read = LiteratureEditor.DateReader.read(text);
                return [text, read.ok ? read.iso : null];
            }))""",
            list(cases),
        )
        assert read == cases

    def test_pasted_lists_are_split_into_names(self, editor_page):
        cases = {
            "Vaswani, Ashish; Shazeer, Noam": [
                ["Vaswani", "Ashish"],
                ["Shazeer", "Noam"],
            ],
            "Ashish Vaswani and Noam Shazeer": [
                ["Vaswani", "Ashish"],
                ["Shazeer", "Noam"],
            ],
            "Doe, J., Roe, R.": [["Doe", "J."], ["Roe", "R."]],
            "Martin Luther King Jr.": [["King", "Martin Luther"]],
        }
        read = editor_page.evaluate(
            """cases => Object.fromEntries(cases.map(text => [text,
                LiteratureEditor.NameParser.list(text).map(n => [n.family, n.given])]))""",
            list(cases),
        )
        assert read == cases

    def test_a_name_keeps_its_particles_suffix_and_organisations(self, editor_page):
        read = editor_page.evaluate(
            """() => {
                const person = LiteratureEditor.NameParser.row("Ludwig van Beethoven Jr.");
                const body = LiteratureEditor.NameParser.row("World Health Organization");
                return [person.non_dropping_particle, person.family, person.suffix,
                        body.org, body.literal];
            }"""
        )
        assert read == ["van", "Beethoven", "Jr.", True, "World Health Organization"]

    def test_identifiers_are_checked(self, editor_page):
        cases = [
            ["DOI", "10.1038/nature14539", ""],
            ["DOI", "https://doi.org/10.1038/nature14539", ""],
            ["DOI", "nature14539", "identifier.doi"],
            ["ISBN", "978-0-262-03384-8", ""],
            ["ISBN", "978-0-262-03384-9", "identifier.check"],
            ["ISBN", "12345", "identifier.isbn.shape"],
            ["ISSN", "0028-0836", ""],
            ["ISSN", "0028-0837", "identifier.check"],
            ["URL", "example.org", "identifier.url"],
            ["PMCID", "PMC1234567", ""],
        ]
        found = editor_page.evaluate(
            """cases => cases.map(([kind, value]) =>
                LiteratureEditor.IdentifierChecker.problem(kind, value))""",
            cases,
        )
        assert found == [case[2] for case in cases]


class TestContributors:
    def test_pasting_a_list_into_a_name_box_makes_a_row_for_each_name(
        self, editor_page
    ):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam; Parmar, Niki")
        assert families(editor_page) == ["Vaswani", "Shazeer", "Parmar"]

    def test_a_new_row_joins_the_end_of_its_roles_group(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        editor_page.click('[data-editor-add-role="editor"]')
        editor_page.click('[data-editor-add-role="author"]')
        roles = [row["role"] for row in state_of(editor_page)["contributors"]]
        assert roles == ["author", "author", "author", "editor"]

    def test_move_up_and_down_stop_at_the_edge_of_the_group(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        editor_page.click('[data-editor-add-role="editor"]')
        rows = editor_page.locator(ROW)
        assert rows.nth(0).locator('[data-move="up"]').is_disabled()
        assert rows.nth(1).locator('[data-move="down"]').is_disabled()
        rows.nth(0).locator('[data-move="down"]').click()
        assert families(editor_page)[:2] == ["Shazeer", "Vaswani"]

    def test_alt_and_an_arrow_on_the_handle_move_the_row(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        editor_page.locator(f"{ROW} [data-handle]").first.focus()
        editor_page.keyboard.press("Alt+ArrowDown")
        assert families(editor_page) == ["Shazeer", "Vaswani"]

    def test_changing_a_role_moves_the_row_to_the_end_of_that_group(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        editor_page.click('[data-editor-add-role="editor"]')
        editor_page.locator(f"{ROW} [data-editor-role]").first.select_option("editor")
        roles = [row["role"] for row in state_of(editor_page)["contributors"]]
        assert roles == ["author", "editor", "editor"]

    def test_enter_in_the_last_name_starts_the_next_row(self, editor_page):
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.press(f"{ROW} {FAMILY}", "Enter")
        assert editor_page.locator(ROW).count() == 2

    def test_a_long_list_folds_after_ten_names_behind_show_all(
        self, signed_in, live_server
    ):
        item = ItemFactory()
        ItemNameFactory.create_batch(14, item=item)
        signed_in.goto(
            f"{live_server.url}{reverse('literature:item-update', args=[item.pk])}"
        )
        signed_in.wait_for_selector("[data-editor-form]", state="visible")
        shown = signed_in.locator(f"{ROW}:visible")
        assert shown.count() == 10
        signed_in.click("[data-editor-show-people]")
        assert shown.count() == 14

    def test_names_complete_from_the_server_as_they_are_typed(self, editor_page):
        NameFactory(family="Vaswani", given="Ashish")
        editor_page.fill(f"{ROW} {FAMILY}", "Vas")
        editor_page.wait_for_function(
            "document.querySelectorAll('#literature-known-names option').length > 0"
        )
        offered = editor_page.locator("#literature-known-names option").evaluate_all(
            "els => els.map(e => e.value)"
        )
        assert any(name.startswith("Vaswani") for name in offered)


class TestDates:
    def test_a_typed_date_is_said_back_in_words(self, editor_page):
        editor_page.fill("#date-issued", "4 Dec 2017")
        said = editor_page.inner_text("#date-issued-note")
        assert "2017" in said
        assert state_of(editor_page)["dates"]["issued"]["begin"] == "2017-12-04"

    def test_a_date_that_cannot_be_read_is_flagged_and_stored_as_nothing(
        self, editor_page
    ):
        editor_page.fill("#date-issued", "sometime")
        assert "text-error" in editor_page.get_attribute("#date-issued-note", "class")
        assert state_of(editor_page)["dates"]["issued"]["begin"] == ""

    def test_an_end_date_can_be_added_and_removed_again(self, editor_page):
        editor_page.fill("#date-issued", "2017")
        editor_page.click("[data-editor-add-end]")
        editor_page.fill("#date-issued-end", "2018")
        assert state_of(editor_page)["dates"]["issued"]["end"] == "2018"
        editor_page.click("[data-editor-remove-end]")
        assert state_of(editor_page)["dates"]["issued"]["end"] == ""
        assert editor_page.locator("#date-issued-end").count() == 0

    def test_accessed_appears_once_a_link_does(self, editor_page):
        assert editor_page.locator("#sec-find #date-accessed").count() == 0
        editor_page.click('[data-editor-add-identifier="URL"]')
        editor_page.keyboard.type("https://example.org/page")
        assert editor_page.locator("#sec-find #date-accessed").count() == 1


class TestIdentifiers:
    def test_a_check_digit_that_does_not_add_up_is_flagged(self, editor_page):
        editor_page.click('[data-editor-add-identifier="ISBN"]')
        editor_page.keyboard.type("978-0-262-03384-9")
        assert editor_page.locator("[data-editor-identifier-problem]").is_visible()

    def test_a_doi_pasted_as_a_link_is_trimmed_to_the_doi(self, editor_page):
        editor_page.click('[data-editor-add-identifier="DOI"]')
        editor_page.keyboard.type("https://doi.org/10.1038/nature14539")
        editor_page.keyboard.press("Tab")
        assert state_of(editor_page)["identifiers"][0]["value"] == "10.1038/nature14539"

    def test_a_kind_already_present_is_no_longer_offered(self, editor_page):
        editor_page.click('[data-editor-add-identifier="DOI"]')
        assert editor_page.locator('[data-editor-add-identifier="DOI"]').count() == 0

    def test_a_kind_of_your_own_can_be_typed(self, editor_page):
        editor_page.click("[data-editor-add-identifier-other]")
        editor_page.keyboard.type("Handle")
        assert state_of(editor_page)["identifiers"][0]["type"] == "Handle"


class TestKeywordsAndKey:
    def test_keywords_become_tags_and_backspace_removes_the_last(self, editor_page):
        editor_page.fill("#keyword-input", "deep, nets")
        editor_page.press("#keyword-input", "Enter")
        assert state_of(editor_page)["fields"]["keyword"] == "deep, nets"
        editor_page.press("#keyword-input", "Backspace")
        assert state_of(editor_page)["fields"]["keyword"] == "deep"

    def test_the_citation_key_follows_the_author_and_year(self, editor_page):
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.fill("#date-issued", "2017")
        assert editor_page.input_value("#field-citation_key") == "Vaswani2017"

    def test_a_typed_key_stays_until_made_automatic_again(self, editor_page):
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.fill("#field-citation_key", "mine")
        editor_page.fill(f"{ROW} {FAMILY}", "Shazeer")
        assert editor_page.input_value("#field-citation_key") == "mine"
        editor_page.click("[data-editor-key-auto]")
        assert editor_page.input_value("#field-citation_key") == "Shazeer"


class TestLiveCitation:
    def test_the_bar_draws_what_is_typed_by_asking_the_server(self, editor_page):
        editor_page.fill("#field-title", "Attention is all you need")
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.wait_for_function(
            "(document.querySelector('[data-literature-entry]') || {}).innerText"
            " && document.querySelector('[data-literature-entry]')"
            ".innerText.includes('Vaswani')"
        )

    def test_the_bar_is_hidden_until_the_form_is_shown(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.wait_for_selector("[data-editor-start]", state="visible")
        assert not signed_in.locator("[data-literature-preview-bar]").is_visible()
        signed_in.click('[data-editor-type="book"]')
        assert signed_in.locator("[data-literature-preview-bar]").is_visible()

    def test_whether_the_bar_is_open_is_remembered_across_reloads(self, editor_page):
        body = "#literature-preview-body"
        editor_page.click("[data-literature-toggle]")
        was_open = editor_page.locator(body).is_visible()
        editor_page.reload()
        editor_page.wait_for_selector("[data-editor-form]", state="visible")
        assert editor_page.locator(body).is_visible() is was_open


class TestSaving:
    def test_a_change_marks_the_page_unsaved(self, editor_page):
        assert not editor_page.evaluate(
            "Alpine.$data(document.querySelector('[data-literature-editor]')).dirty"
        )
        editor_page.fill("#field-title", "A title")
        assert editor_page.evaluate(
            "Alpine.$data(document.querySelector('[data-literature-editor]')).dirty"
        )

    def test_ctrl_s_saves_and_goes_to_the_reference(self, editor_page):
        editor_page.fill("#field-title", "Attention is all you need")
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.keyboard.press("Control+s")
        editor_page.wait_for_url(lambda url: "/add/" not in url, wait_until="commit")
        assert editor_page.locator("h1").first.inner_text()

    def test_problems_are_listed_and_each_leads_to_the_row_that_has_it(
        self, editor_page
    ):
        # The first row is left empty, so the server counts the second as its first.
        editor_page.click('[data-editor-add-role="author"]')
        second = editor_page.locator(ROW).nth(1)
        second.locator(FAMILY).fill("Vaswani")
        second.locator("[data-editor-org-toggle]").click()
        editor_page.click("[data-editor-save]")
        editor_page.wait_for_selector("[data-editor-problems]", state="visible")
        editor_page.click("[data-editor-problems] button")
        key = state_of(editor_page)["contributors"][1]["key"]
        editor_page.wait_for_function(
            "key => document.activeElement.id === `contributor-${key}-literal`",
            arg=key,
        )
        assert state_of(editor_page)["contributors"][1]["family"] == "Vaswani"

    def test_leaving_with_unsaved_changes_asks_first(self, editor_page):
        editor_page.fill("#field-title", "A title")
        prevented = editor_page.evaluate(
            "(() => { const e = new Event('beforeunload', { cancelable: true });"
            " window.dispatchEvent(e); return e.defaultPrevented; })()"
        )
        assert prevented


class TestLoad:
    def test_load_replaces_the_whole_state_and_marks_it_unsaved(self, editor_page):
        editor_page.fill("#field-title", "Typed by hand")
        replaced = editor_page.evaluate(
            """() => {
                const data = Alpine.$data(document.querySelector("[data-literature-editor]"));
                const next = JSON.parse(JSON.stringify(data.state));
                next.fields = { title: "Found elsewhere" };
                data.load(next, "A note");
                return [data.state.fields.title, data.dirty];
            }"""
        )
        assert replaced == ["Found elsewhere", True]
        assert editor_page.locator("[data-editor-source]").inner_text() == "A note"
