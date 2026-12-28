"""Tests for formatting a reference in the seven bundled citation styles, and for the
citation bar and copy buttons on a reference page, driven in a browser."""

import json
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from literature.choices import DateType, IdentifierType, NameRole
from literature.ui.citations import (
    NUMBERED,
    STOP_WORDS_PATH,
    STYLES,
    CitationFormatter,
)
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)
from tests.test_ui.conftest import in_browser

SEED = Path(__file__).resolve().parents[2] / "demo" / "seed" / "catalogue.json"
STYLE_IDS = [identifier for identifier, label in STYLES]
ALLOWED = {"i", "b", "sup", "sub", "span"}

AUTHORS = [
    {"family": "Alpha", "given": "A."},
    {"family": "Beta", "given": "B."},
    {"family": "Gamma", "given": "C."},
]


def seed_references():
    references = json.loads(SEED.read_text())
    for reference in references:
        reference["id"] = reference.pop("citation-key")
    return references


def tags_in(markup):
    """Return the names of the tags found by parsing *markup*."""
    found = []

    class Collector(HTMLParser):
        def handle_starttag(self, tag, attrs):
            found.append(tag)

    Collector().feed(markup)
    return found


def article(**overrides):
    reference = {
        "id": "ref",
        "type": "article-journal",
        "title": "A title",
        "author": AUTHORS[:1],
        "container-title": "A Journal",
        "issued": {"date-parts": [[1999]]},
    }
    reference.update(overrides)
    return reference


@pytest.fixture
def formatter():
    return CitationFormatter()


class TestFormat:
    @pytest.mark.parametrize("style", STYLE_IDS)
    def test_every_seed_reference_formats_in_every_style(self, formatter, style):
        for reference in seed_references():
            citation = formatter.format(reference, style)
            assert citation is not None, reference["id"]
            assert citation.html.strip()
            assert citation.text.strip()

    @pytest.mark.parametrize("style", STYLE_IDS)
    @pytest.mark.parametrize(
        "reference",
        [
            {"id": "a", "type": "book", "title": "Only a title"},
            {
                "id": "b",
                "type": "book",
                "title": "No contributors",
                "issued": {"date-parts": [[2001]]},
            },
            {"id": "c", "type": "book", "title": "No date", "author": AUTHORS[:1]},
            {
                "id": "d",
                "type": "book",
                "title": "A date held as text",
                "author": AUTHORS[:1],
                "issued": {"literal": "Spring 1999"},
            },
        ],
        ids=["title-only", "no-contributors", "no-date", "date-as-text"],
    )
    def test_sparse_references_format_in_every_style(self, formatter, style, reference):
        assert formatter.format(reference, style) is not None

    @pytest.mark.parametrize("style", STYLE_IDS)
    def test_markup_and_ampersands_in_a_title_come_out_as_text(self, formatter, style):
        hostile = "<script>x</script> & more"
        citation = formatter.format(article(title=hostile), style)
        assert set(tags_in(citation.html)) <= ALLOWED
        assert set(tags_in(citation.in_text_html or "")) <= ALLOWED
        assert "&lt;script&gt;x&lt;/script&gt;" in citation.html.lower()
        assert hostile.lower() in citation.text.lower()

    def test_output_holding_a_foreign_tag_is_refused(self, formatter):
        with mock.patch.object(
            CitationFormatter, "run", return_value=("<script>x</script>", "(a)")
        ):
            assert formatter.format(article(), "apa") is None

    def test_a_reference_no_style_rule_reaches_gives_none(self, formatter):
        with mock.patch.object(CitationFormatter, "run", return_value=None):
            assert formatter.format(article(), "apa") is None

    def test_a_style_outside_the_seven_raises(self, formatter):
        with pytest.raises(ValueError, match="not a bundled citation style"):
            formatter.format(article(), "chicago-note-bibliography")

    def test_a_classic_formats_in_chicago_through_its_parent_type(self, formatter):
        classic = {"id": "beowulf", "type": "classic", "title": "Beowulf"}
        citation = formatter.format(classic, "chicago-author-date")
        assert "Beowulf" in citation.text

    def test_the_same_formatter_gives_the_output_a_fresh_one_does(self, formatter):
        first, second = article(id="one"), article(id="two", title="Another")
        formatter.format(first, "apa")
        again = formatter.format(second, "apa")
        assert again == CitationFormatter().format(second, "apa")

    def test_output_with_a_stray_angle_bracket_is_refused(self, formatter):
        with mock.patch.object(
            CitationFormatter, "run", return_value=("<i>a</i> < b", "(a)")
        ):
            assert formatter.format(article(), "apa") is None

    def test_a_span_with_attributes_other_than_small_caps_is_refused(self, formatter):
        entry = '<span onclick="x()">a</span>'
        with mock.patch.object(CitationFormatter, "run", return_value=(entry, "(a)")):
            assert formatter.format(article(), "apa") is None

    def test_a_style_with_no_in_text_form_gives_none_for_it(self, formatter):
        with mock.patch.object(CitationFormatter, "run", return_value=("<i>a</i>", "")):
            citation = formatter.format(article(), "apa")
        assert citation.in_text is None
        assert citation.in_text_html is None

    @pytest.mark.parametrize("style", STYLE_IDS)
    @pytest.mark.parametrize(
        ("key", "empty"),
        [
            ("issued", {"date-parts": [[]]}),
            ("author", [{}]),
            ("container-title", "  "),
            ("volume", ""),
        ],
    )
    def test_an_empty_value_is_read_as_absent(self, formatter, style, key, empty):
        without = article()
        without.pop(key, None)
        assert formatter.format({**without, key: empty}, style) == formatter.format(
            without, style
        )

    def test_a_reference_with_no_type_is_formatted_as_a_document(self, formatter):
        citation = formatter.format({"id": "x", "title": "Just a title"}, "apa")
        assert "Just a title" in citation.text


class TestListNumbers:
    @pytest.mark.parametrize("style", sorted(NUMBERED))
    def test_a_numbered_style_entry_carries_no_list_number(self, formatter, style):
        citation = formatter.format(article(), style)
        assert "Alpha" in citation.text
        assert not citation.text.startswith(("[", "1"))

    def test_an_apa_title_beginning_with_a_digit_keeps_it(self, formatter):
        untitled = article(title="1984 revisited")
        del untitled["author"]
        assert formatter.format(untitled, "apa").text.startswith("1984")


class TestInText:
    def test_apa_names_the_author_and_year(self, formatter):
        citation = formatter.format(article(), "apa")
        assert "Alpha" in citation.in_text
        assert "1999" in citation.in_text

    def test_ieee_is_a_bracketed_number(self, formatter):
        assert formatter.format(article(), "ieee").in_text == "[1]"

    def test_a_list_of_pieces_is_joined_into_one_string(self, formatter):
        citation = formatter.format(article(author=AUTHORS), "apa")
        assert isinstance(citation.in_text, str)
        assert "et al." in citation.in_text


class TestLocaleFor:
    @pytest.mark.parametrize(
        ("language", "locale"),
        [
            ("en-us", "en-US"),
            ("en-US", "en-US"),
            ("en", "en-US"),
            ("en-gb", "en-GB"),
            ("de", "de-DE"),
            ("de-at", "de-AT"),
            ("tlh", "en-US"),
            ("", "en-US"),
            (None, "en-US"),
        ],
    )
    def test_the_active_language_picks_a_shipped_locale(
        self, formatter, language, locale
    ):
        assert formatter.locale_for(language) == locale


class TestLanguage:
    def test_german_gives_german_connecting_words(self, formatter):
        reference = article(author=AUTHORS)
        german = formatter.format(reference, "chicago-author-date", language="de")
        english = formatter.format(reference, "chicago-author-date")
        assert " und " in german.text
        assert " and " in english.text

    def test_a_language_with_no_locale_gives_english(self, formatter):
        reference = article(author=AUTHORS)
        assert formatter.format(
            reference, "chicago-author-date", language="tlh"
        ) == formatter.format(reference, "chicago-author-date")

    def test_nature_keeps_its_own_locale_under_german(self, formatter):
        reference = article(author=AUTHORS)
        assert formatter.format(reference, "nature", language="de") == (
            formatter.format(reference, "nature")
        )


def seed_reference(key):
    return next(item for item in seed_references() if item["id"] == key)


class TestWording:
    """What the processor writes differently from citeproc-js, per reference."""

    @pytest.mark.parametrize(
        ("key", "style", "inside"),
        [
            ("Vaswani2017", "chicago-author-date", "Need.”"),
            ("Vaswani2017", "harvard-cite-them-right", "Need,”"),
            ("pep20", "chicago-author-date", "Python.”"),
        ],
    )
    def test_us_english_puts_a_comma_or_full_stop_inside_the_closing_quote(
        self, formatter, key, style, inside
    ):
        citation = formatter.format(seed_reference(key), style)
        assert inside in citation.text

    def test_the_in_text_form_puts_its_comma_inside_the_closing_quote(self, formatter):
        citation = formatter.format(seed_reference("pep20"), "chicago-author-date")
        assert "Python,”" in citation.in_text

    def test_british_english_leaves_the_comma_outside_the_quote(self, formatter):
        citation = formatter.format(
            seed_reference("Vaswani2017"), "chicago-author-date", language="en-GB"
        )
        assert "Need\u2019." in citation.text

    def test_a_stored_closing_quote_keeps_its_place(self, formatter):
        title = "On “Raw Data”, Again"
        citation = formatter.format(article(title=title), "apa")
        assert "“Raw Data”, Again" in citation.text

    def test_a_straight_apostrophe_inside_a_word_is_written_curly(self, formatter):
        citation = formatter.format(seed_reference("Calvino1981"), "apa")
        assert "Winter\u2019s" in citation.text
        assert "d\u2019inverno" in citation.text
        assert "'" not in citation.text

    def test_an_apostrophe_outside_a_word_stays_straight(self, formatter):
        citation = formatter.format(seed_reference("Pavel2018"), "apa")
        assert "WWW '18" in citation.text

    def test_vancouver_separates_the_parts_of_a_full_date(self, formatter):
        citation = formatter.format(seed_reference("Abbott2024"), "vancouver")
        assert "2024 Apr 11" in citation.text

    def test_nature_ends_et_al_with_one_full_stop(self, formatter):
        citation = formatter.format(seed_reference("Vaswani2017"), "nature")
        assert "et al.." not in citation.text
        assert "et al.</i>." not in citation.html

    def test_apa_capitalises_the_translator_label(self, formatter):
        citation = formatter.format(seed_reference("Calvino1981"), "apa")
        assert "Trans.)" in citation.text


class TestProcessorGaps:
    """Rules of the CSL specification that citeproc-py leaves out."""

    @pytest.mark.parametrize(
        "style",
        [
            "apa",
            "chicago-author-date",
            "harvard-cite-them-right",
            "modern-language-association",
        ],
    )
    def test_a_reference_with_no_author_writes_its_title_once(self, formatter, style):
        reference = {**seed_reference("Vaswani2017"), "author": []}
        citation = formatter.format(reference, style)
        assert citation.text.count("Attention Is All You Need") == 1

    @pytest.mark.parametrize(
        "style", ["chicago-author-date", "modern-language-association"]
    )
    def test_a_name_the_style_says_not_to_initialize_is_written_in_full(
        self, formatter, style
    ):
        citation = formatter.format(seed_reference("Vaswani2017"), style)
        assert "Ashish" in citation.text

    def test_a_given_name_is_still_initialized_where_the_style_says_so(self, formatter):
        citation = formatter.format(seed_reference("Vaswani2017"), "apa")
        assert "Vaswani, A.," in citation.text
        assert "Ashish" not in citation.text

    def test_an_initial_the_style_says_not_to_initialize_takes_the_style_s_mark(
        self, formatter
    ):
        reference = article(author=[{"family": "Gomez", "given": "Aidan N."}])
        citation = formatter.format(reference, "chicago-author-date")
        assert "Gomez, Aidan N." in citation.text

    def test_a_status_is_not_followed_by_a_literal_date_of_the_same_words(
        self, formatter
    ):
        citation = formatter.format(seed_reference("Okafor"), "chicago-author-date")
        assert "in press in press" not in citation.text.lower()
        assert citation.text.endswith("Journal International, In press.")

    def test_a_conference_date_range_in_chicago_reads_as_a_range(self, formatter):
        citation = formatter.format(
            seed_reference("Vaswani2017"), "chicago-author-date"
        )
        assert "December 4\N{EN DASH}9, 2017" in citation.text

    @pytest.mark.parametrize("style", STYLE_IDS)
    def test_a_date_given_as_a_span_of_years_is_drawn_in_every_style(
        self, formatter, style
    ):
        reference = article(issued={"date-parts": [[2020], [2021]]})
        citation = formatter.format(reference, style)
        assert citation is not None
        assert "2020" in citation.text

    @pytest.mark.parametrize("style", STYLE_IDS)
    def test_a_date_given_as_a_span_of_months_is_drawn_in_every_style(
        self, formatter, style
    ):
        reference = article(issued={"date-parts": [[2020, 1], [2020, 3]]})
        assert formatter.format(reference, style) is not None

    @pytest.mark.parametrize(
        "parts",
        [[[2020, 1, 2], [2020, 1, 5]], [[2020, 1], [2020, 3]], [[2020], [2020]]],
    )
    def test_a_range_whose_shown_parts_do_not_differ_still_draws_its_year(
        self, formatter, parts
    ):
        citation = formatter.format(article(issued={"date-parts": parts}), "apa")
        assert "2020" in citation.text
        assert "2020" in citation.in_text

    @pytest.mark.parametrize("style", ["apa", "ieee"])
    def test_an_error_raised_while_drawing_is_answered_with_none(
        self, formatter, style
    ):
        with mock.patch.object(CitationFormatter, "run", side_effect=TypeError("x")):
            assert formatter.format(article(), style) is None

    def test_an_error_raised_while_reading_the_style_is_answered_with_none(
        self, formatter
    ):
        with mock.patch.object(CitationFormatter, "parse", side_effect=OSError("x")):
            assert formatter.format(article(), "apa") is None

    @pytest.mark.parametrize("style", STYLE_IDS)
    def test_a_substitute_inside_a_substitute_formats_without_error(
        self, formatter, style
    ):
        formatter.format({"id": "bare", "type": "interview"}, style)


STOP_WORDS = json.loads(STOP_WORDS_PATH.read_text(encoding="utf-8"))["stop-words"]
SINGLE_STOP_WORDS = [word for word in STOP_WORDS if " " not in word and "'" not in word]


class TestTitleCase:
    """Title case follows the Title Case Conversion rules of CSL 1.0.2."""

    @staticmethod
    def title_in(formatter, title, style="chicago-author-date", **overrides):
        """Return the text of a Chicago citation of an article called *title*."""
        return formatter.format(article(title=title, **overrides), style).text

    def test_chicago_keeps_a_preposition_lowercase_and_capitalises_each_hyphen_part(
        self, formatter
    ):
        citation = formatter.format(seed_reference("Okafor"), "chicago-author-date")
        assert "Rocks under In-Situ Conditions" in citation.text

    @pytest.mark.parametrize(
        "style", ["chicago-author-date", "modern-language-association"]
    )
    def test_an_elided_article_stays_lowercase_in_a_title(self, formatter, style):
        citation = formatter.format(seed_reference("Calvino1981"), style)
        assert "Notte d\u2019inverno" in citation.text

    def test_a_stop_word_is_lowercase_inside_a_title_and_capital_at_the_ends(
        self, formatter
    ):
        words = [*SINGLE_STOP_WORDS[::9], "under", "through", "since", "until", "upon"]
        failures = []
        for word in words:
            capital = word.capitalize()
            expected = {
                f"alpha {word} beta": f"Alpha {word} Beta",
                f"{word} alpha beta": f"{capital} Alpha Beta",
                f"alpha beta {word}": f"Alpha Beta {capital}",
                f"alpha: {word} beta": f"Alpha: {capital} Beta",
            }
            failures += [
                (title, want)
                for title, want in expected.items()
                if want not in self.title_in(formatter, title)
            ]
        assert not failures

    @pytest.mark.parametrize(
        ("title", "expected"),
        [
            ("smith v. jones", "Smith v. Jones"),
            ("smith vs. jones", "Smith vs. Jones"),
            (
                "the state vis-\u00e0-vis the market",
                "The State vis-\u00e0-vis the Market",
            ),
        ],
    )
    def test_a_stop_word_written_with_a_full_stop_or_hyphens_stays_lowercase(
        self, formatter, title, expected
    ):
        assert expected in self.title_in(formatter, title)

    def test_a_stop_word_of_several_words_is_lowercase_inside_a_title(self, formatter):
        title = self.title_in(formatter, "alpha according to beta")
        assert "Alpha according to Beta" in title
        assert "Alpha ahead of Beta" in self.title_in(formatter, "alpha ahead of beta")

    def test_an_upper_case_stop_word_is_lowercased_inside_a_title(self, formatter):
        assert "Alpha under Beta" in self.title_in(formatter, "Alpha UNDER Beta")

    def test_every_part_of_a_hyphenated_word_is_capitalised(self, formatter):
        assert "Two-Thirds Majority" in self.title_in(formatter, "two-thirds majority")

    def test_a_stop_word_inside_a_hyphenated_word_stays_lowercase(self, formatter):
        title = self.title_in(formatter, "state-of-the-art methods")
        assert "State-of-the-Art Methods" in title

    def test_a_word_that_is_not_lowercase_keeps_its_case(self, formatter):
        title = self.title_in(formatter, "the NASA and McDonald archive")
        assert "The NASA and McDonald Archive" in title

    @pytest.mark.parametrize("dash", ["-", "\u2013", "\u2014"])
    def test_a_word_after_a_dash_standing_alone_is_capitalised(self, formatter, dash):
        title = self.title_in(formatter, f"pep 20 {dash} the zen of python")
        assert f"Pep 20 {dash} The Zen of Python" in title

    @pytest.mark.parametrize(
        "style", ["chicago-author-date", "modern-language-association"]
    )
    def test_a_string_in_capitals_is_left_as_written(self, formatter, style):
        title = self.title_in(formatter, "JOURNAL OF THE SEA", style=style)
        assert "JOURNAL OF THE SEA" in title

    def test_a_word_beginning_with_the_elided_article_keeps_the_rest_of_its_case(
        self, formatter
    ):
        title = self.title_in(formatter, "alpha D'Inverno beta")
        assert "Alpha d\u2019Inverno Beta" in title

    @pytest.mark.parametrize("language", ["de", "fr-FR"])
    def test_an_item_that_is_not_english_is_left_as_written(self, formatter, language):
        title = self.title_in(formatter, "the road under the sea", language=language)
        assert "the road under the sea" in title

    @pytest.mark.parametrize("language", ["en", "en-GB", "EN-us"])
    def test_an_item_whose_language_begins_with_en_is_english(
        self, formatter, language
    ):
        title = self.title_in(formatter, "the road under the sea", language=language)
        assert "The Road under the Sea" in title


# The citation bar and copy buttons on a reference page, in a browser
# (``literature/ui/static/literature/citation.js`` and ``reference-page.js``).

ENTRY = "[data-literature-entry]"
IN_TEXT = "[data-literature-in-text]"
STYLE = "[data-literature-style]"
BAR = "[data-literature-preview-bar]"
BODY = "#literature-preview-body"
TOASTS = "[data-literature-toasts]"
#: The header's title: at 390 px the middle of the header is the style list.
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

        citation_url = reverse("literature:item-citation", args=[reference.pk])
        with signed_in.expect_request(
            lambda request: (
                request.url.startswith(f"{live_server.url}{citation_url}")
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
        # A request is recorded before it is routed, so stopping the outside world here
        # keeps the test off the network without hiding what the page asked for.
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if urlsplit(route.request.url).netloc == own_host
                else route.abort()
            ),
        )

        open_reference(page, live_server, reference)
        citation_url = reverse("literature:item-citation", args=[reference.pk])
        with page.expect_response(
            lambda response: (
                citation_url in response.url and "style=ieee" in response.url
            )
        ):
            page.select_option(STYLE, "ieee")
        expect(page.locator(ENTRY)).to_be_visible(timeout=15_000)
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
