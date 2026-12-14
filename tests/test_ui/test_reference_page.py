"""Tests for ``literature/ui/reference_page.py``: what the reference page is made of."""

import pytest

from literature.choices import DateType, IdentifierType, NameRole
from literature.models import Item
from literature.ui.contributors import ContributorGroups
from literature.ui.reference_page import ReferencePage
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)


def credit(item, family, role=NameRole.AUTHOR, given="Ada", order=0):
    """Credit a new name on *item* in *role* and return the name."""
    name = NameFactory(family=family, given=given)
    ItemNameFactory(item=item, name=name, role=role, order=order)
    return name


def page_for(item):
    """Return the page for *item* as a fresh load of it would see it."""
    loaded = Item.objects.prefetch_related(
        "item_names__name", "item_dates", "item_identifiers"
    ).get(pk=item.pk)
    return ReferencePage(loaded)


@pytest.mark.django_db
class TestCredits:
    def test_the_first_eight_authors_are_shown_and_the_rest_counted(self):
        item = ItemFactory()
        for position in range(11):
            credit(item, f"Writer{position:02}", order=position)
        byline = page_for(item).credits
        assert [name.family for name in byline.shown] == [
            f"Writer{position:02}" for position in range(8)
        ]
        assert byline.hidden_count == 3
        assert len(byline.authors) == 11

    def test_a_short_list_hides_nobody(self):
        item = ItemFactory()
        credit(item, "Solo")
        byline = page_for(item).credits
        assert byline.hidden_count == 0
        assert [name.family for name in byline.shown] == ["Solo"]

    def test_other_roles_are_listed_apart_in_a_stable_order(self):
        item = ItemFactory()
        credit(item, "Wright")
        credit(item, "Reader", role=NameRole.TRANSLATOR)
        credit(item, "Pinner", role=NameRole.EDITOR)
        roles = [group["role"] for group in page_for(item).credits.others]
        assert roles == [NameRole.EDITOR, NameRole.TRANSLATOR]

    def test_a_role_with_a_title_page_heading_uses_it_and_others_keep_theirs(self):
        item = ItemFactory()
        credit(item, "Pinner", role=NameRole.EDITOR)
        credit(item, "Singer", role=NameRole.PERFORMER)
        labels = {
            group["role"]: group["label"] for group in page_for(item).credits.others
        }
        assert (
            labels[NameRole.EDITOR] == ContributorGroups.TITLE_LABELS[NameRole.EDITOR]
        )
        assert labels[NameRole.PERFORMER] == ContributorGroups.role_label(
            NameRole.PERFORMER, 1
        )

    def test_a_reference_with_no_author_has_no_byline(self):
        item = ItemFactory()
        credit(item, "Pinner", role=NameRole.EDITOR)
        byline = page_for(item).credits
        assert byline.shown == []
        assert [group["role"] for group in byline.others] == [NameRole.EDITOR]


@pytest.mark.django_db
class TestVenue:
    def test_says_where_it_appeared_in_the_order_a_citation_reads(self):
        item = ItemFactory(
            container_title="A Journal",
            volume="27",
            issue="3",
            page="379-423",
            publisher="Bell Labs",
            publisher_place="Murray Hill",
        )
        venue = page_for(item).venue
        assert [segment["kind"] for segment in venue] == [
            "container",
            "numbering",
            "publisher",
        ]
        assert venue[2]["text"] == "Bell Labs, Murray Hill"

    def test_one_page_is_a_page_and_a_range_is_pages(self):
        single = page_for(ItemFactory(page="12")).venue[0]["text"]
        several = page_for(ItemFactory(page="12-19")).venue[0]["text"]
        assert single.split()[0] != several.split()[0]

    def test_a_reference_with_nothing_to_say_has_no_venue(self):
        assert page_for(ItemFactory()).venue == []

    def test_a_journal_and_a_publisher_link_to_their_pages(self):
        item = ItemFactory(container_title="A Journal", publisher="Bell Labs")
        venue = {segment["kind"]: segment for segment in page_for(item).venue}
        assert "A+Journal" in venue["container"]["url"]
        assert "Bell" in venue["publisher"]["url"]

    def test_a_book_title_is_not_a_journal_page(self):
        item = ItemFactory(type="chapter", container_title="A Book")
        assert page_for(item).venue[0]["url"] == ""


@pytest.mark.django_db
class TestIdentifiers:
    def link(self, kind, value):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type=kind, value=value)
        return page_for(item).identifiers[0]["href"]

    def test_a_bare_doi_links_to_the_resolver(self):
        assert self.link(IdentifierType.DOI, "10.1234/abc") == (
            "https://doi.org/10.1234/abc"
        )

    def test_a_pubmed_id_links_to_pubmed(self):
        assert "pubmed" in self.link(IdentifierType.PMID, "12345678")

    def test_an_isbn_links_to_open_library_without_its_hyphens(self):
        href = self.link(IdentifierType.ISBN, "978-0-262-03384-8")
        assert href.endswith("9780262033848")

    def test_an_address_that_is_not_a_web_address_is_not_a_link(self):
        assert self.link("Handle", "javascript:alert(1)") is None

    def test_a_kind_with_nowhere_to_link_is_text(self):
        assert self.link(IdentifierType.ISSN, "0378-5955") is None

    def test_they_are_listed_doi_first(self):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.ISBN, value="9780262033848"
        )
        ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value="10.1000/x")
        kinds = [row["type"] for row in page_for(item).identifiers]
        assert kinds == [IdentifierType.DOI, IdentifierType.ISBN]

    def test_read_online_prefers_the_doi_then_a_web_address(self):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.URL, value="https://x.org/"
        )
        assert page_for(item).open_link["href"] == "https://x.org/"
        ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value="10.1000/x")
        assert page_for(item).open_link["type"] == IdentifierType.DOI

    def test_nothing_to_open_when_no_identifier_links(self):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type=IdentifierType.ISSN, value="0378-5955")
        assert page_for(item).open_link is None


@pytest.mark.django_db
class TestTimeline:
    def test_dates_are_listed_in_the_order_a_work_happens(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2017-12")
        ItemDateFactory(item=item, date_type=DateType.SUBMITTED, begin="2017-06-01")
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2020-01-02")
        slots = [row["slot"] for row in page_for(item).timeline]
        assert slots == [DateType.SUBMITTED, DateType.ISSUED, DateType.ACCESSED]

    def test_a_date_is_said_in_plain_words(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.EVENT_DATE, begin="2017-12-04")
        assert page_for(item).timeline[0]["text"] == "4 Dec 2017"

    def test_one_date_is_not_a_timeline(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2017-12")
        assert page_for(item).shows_timeline is False

    def test_a_second_date_makes_one(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2017-12")
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2020-01-02")
        assert page_for(item).shows_timeline is True

    def test_no_dates_no_timeline(self):
        assert page_for(ItemFactory()).shows_timeline is False


@pytest.mark.django_db
class TestDetails:
    @staticmethod
    def headings(item):
        return [str(section["label"]) for section in page_for(item).detail_sections]

    def test_a_field_the_title_block_draws_is_not_repeated(self):
        item = ItemFactory(title="T", container_title="J", volume="1", edition="2nd")
        values = {
            value
            for section in page_for(item).detail_sections
            for label, value in section["rows"]
        }
        assert "2nd" in values
        assert not {"T", "J", "1"} & values

    def test_a_value_sits_under_its_sections_heading(self):
        item = ItemFactory(edition="2nd", journal_abbreviation="J. Test")
        assert self.headings(item) == ["Publication", "Other titles"]

    def test_a_status_is_a_publication_detail(self):
        sections = page_for(ItemFactory(status="in press")).detail_sections
        assert [(str(s["label"]), [v for _, v in s["rows"]]) for s in sections] == [
            ("Publication", ["in press"])
        ]

    def test_blank_values_are_not_carried(self):
        item = ItemFactory(edition="", medium="")
        assert page_for(item).detail_sections == []

    def test_a_section_with_nothing_in_it_is_left_out(self):
        assert page_for(ItemFactory()).detail_sections == []

    def test_a_long_abstract_starts_folded_and_a_short_one_does_not(self):
        assert page_for(ItemFactory(abstract="x" * 2000)).abstract_is_long
        assert not page_for(ItemFactory(abstract="short")).abstract_is_long

    def test_keywords_are_split_into_tags(self):
        item = ItemFactory(keyword="heat flow; geothermal, crust")
        assert page_for(item).keywords == ["heat flow", "geothermal", "crust"]


@pytest.mark.django_db
class TestCompletion:
    def test_an_editor_is_told_what_this_type_of_reference_usually_holds(self):
        item = ItemFactory(type="article-journal", title="T")
        anchors = {prompt["anchor"] for prompt in page_for(item).completion}
        assert {"identifier-DOI", "field-page", "contributors-author"} <= anchors

    def test_something_the_reference_holds_is_not_asked_for(self):
        item = ItemFactory(type="article-journal", page="1-2")
        ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value="10.1000/x")
        anchors = {prompt["anchor"] for prompt in page_for(item).completion}
        assert "field-page" not in anchors
        assert "identifier-DOI" not in anchors

    def test_either_of_two_alternatives_satisfies_the_prompt(self):
        item = ItemFactory(type="paper-conference", event_title="A Meeting")
        anchors = {prompt["anchor"] for prompt in page_for(item).completion}
        assert "field-container_title" not in anchors

    def test_a_type_with_no_expectations_asks_for_nothing(self):
        assert page_for(ItemFactory(type="map")).completion == []


@pytest.mark.django_db
class TestRelated:
    def test_more_by_these_authors_matches_on_spelling_and_leaves_this_one_out(self):
        item = ItemFactory()
        credit(item, "Larsen", given="Lena")
        other = ItemFactory()
        credit(other, "Larsen", given="Lena")
        unrelated = ItemFactory()
        credit(unrelated, "Larsen", given="Someone")
        assert page_for(item).by_same_authors == [other]

    def test_the_first_sixty_authors_are_matched(self):
        item = ItemFactory()
        for position in range(61):
            credit(item, f"Writer{position:02}", order=position)
        late = ItemFactory()
        credit(late, "Writer60")
        sixtieth = ItemFactory()
        credit(sixtieth, "Writer59")
        assert page_for(item).by_same_authors == [sixtieth]

    def test_the_same_journal_leaves_out_what_the_authors_list_already_holds(self):
        item = ItemFactory(container_title="A Journal")
        credit(item, "Larsen", given="Lena")
        by_author = ItemFactory(container_title="A Journal")
        credit(by_author, "Larsen", given="Lena")
        by_journal = ItemFactory(container_title="a journal")
        page = page_for(item)
        assert page.by_same_authors == [by_author]
        assert page.in_same_journal == [by_journal]

    def test_a_reference_with_no_journal_has_no_journal_list(self):
        assert page_for(ItemFactory()).in_same_journal == []
