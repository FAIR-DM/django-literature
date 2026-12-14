"""Tests for ``literature/ui/scopes.py``."""

import pytest
from django.urls import reverse

from literature.choices import DateType, ItemType, NameRole
from literature.models import Item
from literature.ui.scopes import (
    JOURNAL,
    PUBLISHER,
    facet_url,
    people_in,
    scope_summary,
    venue_q,
    venue_url,
    venues_in,
)
from tests.factories import ItemDateFactory, ItemFactory, ItemNameFactory, NameFactory


@pytest.mark.django_db
class TestVenueQ:
    def test_a_journal_is_the_container_of_an_article_type_only(self):
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
        ItemFactory(type=ItemType.CHAPTER, container_title="A Book Title")
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="")
        assert list(Item.objects.filter(venue_q(JOURNAL))) == [article]

    def test_a_publisher_is_the_publisher_text_of_any_type(self):
        book = ItemFactory(type=ItemType.BOOK, publisher="Elsevier")
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL, publisher="Elsevier")
        ItemFactory(publisher="")
        assert set(Item.objects.filter(venue_q(PUBLISHER))) == {book, article}

    def test_a_name_is_matched_ignoring_case(self):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="nature")
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature Geoscience")
        assert list(Item.objects.filter(venue_q(JOURNAL, "NATURE"))) == [item]

    def test_a_name_is_matched_whole_not_as_a_wildcard_or_a_part(self):
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature_Physics")
        assert not Item.objects.filter(venue_q(JOURNAL, "Nature%")).exists()
        assert not Item.objects.filter(venue_q(JOURNAL, "Nature")).exists()


class TestVenueUrl:
    def test_the_name_travels_as_a_query_parameter(self):
        url = venue_url(JOURNAL, "Earth & Planetary Letters")
        assert url == (
            reverse("literature:journal-detail") + "?name=Earth+%26+Planetary+Letters"
        )

    def test_a_publisher_has_its_own_address(self):
        assert venue_url(PUBLISHER, "Wiley").startswith(
            reverse("literature:publisher-detail")
        )


@pytest.mark.django_db
class TestScopeSummary:
    def test_counts_the_references_once_each(self):
        item = ItemFactory()
        darwin = NameFactory(family="Darwin")
        ItemNameFactory(item=item, name=darwin, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=darwin, role=NameRole.EDITOR)
        scope = Item.objects.filter(item_names__name=darwin)
        assert scope_summary(scope)["count"] == 1

    def test_reads_the_first_and_last_year_an_issued_date_begins_in(self):
        for begin in ("2019", "2023-05-01", "2021"):
            ItemDateFactory(item=ItemFactory(), date_type=DateType.ISSUED, begin=begin)
        ItemDateFactory(item=ItemFactory(), date_type=DateType.ACCESSED, begin="1990")
        summary = scope_summary(Item.objects.all())
        assert (summary["first_year"], summary["last_year"]) == (2019, 2023)

    def test_has_no_years_when_no_reference_carries_an_issued_date(self):
        ItemFactory()
        summary = scope_summary(Item.objects.all())
        assert (summary["first_year"], summary["last_year"]) == (None, None)

    def test_lists_each_type_held_most_first_with_its_share(self):
        for _unused in range(3):
            ItemFactory(type=ItemType.BOOK)
        ItemFactory(type=ItemType.THESIS)
        types = scope_summary(Item.objects.all())["types"]
        assert [(t["count"], t["percent"]) for t in types] == [(3, 75), (1, 25)]
        assert types[0]["label"] == ItemType.BOOK.label

    def test_an_empty_scope_has_nothing_to_list(self):
        assert scope_summary(Item.objects.none()) == {
            "count": 0,
            "first_year": None,
            "last_year": None,
            "types": [],
        }


@pytest.mark.django_db
class TestPeopleIn:
    def test_counts_the_references_each_name_is_credited_on(self):
        busy, quiet = NameFactory(family="Busy"), NameFactory(family="Quiet")
        for _unused in range(2):
            ItemNameFactory(item=ItemFactory(), name=busy)
        ItemNameFactory(item=ItemFactory(), name=quiet)
        found = people_in(Item.objects.all())
        assert [(name.pk, count) for name, count in found] == [
            (busy.pk, 2),
            (quiet.pk, 1),
        ]

    def test_a_name_credited_twice_on_one_reference_counts_once(self):
        item = ItemFactory()
        name = NameFactory()
        ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=name, role=NameRole.EDITOR)
        assert [count for _name, count in people_in(Item.objects.all())] == [1]

    def test_names_spelled_alike_stay_separate_entries(self):
        for _unused in range(2):
            ItemNameFactory(
                item=ItemFactory(), name=NameFactory(family="Smith", given="J")
            )
        assert len(people_in(Item.objects.all())) == 2

    def test_leaves_out_the_names_it_is_told_to(self):
        mine = NameFactory()
        other = ItemNameFactory(item=ItemFactory(), name=NameFactory()).name
        ItemNameFactory(item=ItemFactory(), name=mine)
        found = people_in(Item.objects.all(), exclude=[mine.pk])
        assert [name.pk for name, _count in found] == [other.pk]


@pytest.mark.django_db
class TestVenuesIn:
    def test_counts_the_references_in_each_venue_most_first(self):
        for _unused in range(2):
            ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Science")
        assert venues_in(Item.objects.all(), JOURNAL) == [("Nature", 2), ("Science", 1)]

    def test_one_venue_spelled_two_ways_by_case_is_one_entry(self):
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="nature")
        found = venues_in(Item.objects.all(), JOURNAL)
        assert [count for _name, count in found] == [2]

    def test_a_scope_reached_through_a_name_counts_each_reference_once(self):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
        darwin = NameFactory()
        ItemNameFactory(item=item, name=darwin, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=darwin, role=NameRole.EDITOR)
        scope = Item.objects.filter(item_names__name=darwin)
        assert venues_in(scope, JOURNAL) == [("Nature", 1)]

    def test_a_publisher_list_reads_the_publisher_text(self):
        ItemFactory(type=ItemType.BOOK, publisher="Wiley")
        assert venues_in(Item.objects.all(), PUBLISHER) == [("Wiley", 1)]


class TestFacetUrl:
    def test_carries_what_is_listed_and_what_it_is_within(self):
        url = facet_url("people", "journal", "Nature", same="1")
        assert url == reverse("literature:facets") + (
            "?of=people&scope=journal&value=Nature&same=1"
        )
