"""Tests for ``literature/duplicates.py``."""

import pytest

from literature.choices import IdentifierType
from literature.duplicates import MIN_TITLE_LENGTH, find_duplicates
from tests.factories import ItemFactory, ItemIdentifierFactory

LONG_TITLE = "Deep Learning for Heat Flow"


@pytest.mark.django_db
class TestFindDuplicates:
    def test_an_entry_with_a_stored_doi_is_held_already(self):
        stored = ItemIdentifierFactory(
            type=IdentifierType.DOI, value="10.1000/abc"
        ).item
        assert find_duplicates([{"DOI": "10.1000/abc"}]) == {0: stored}

    def test_a_doi_is_read_as_it_would_be_stored(self):
        stored = ItemIdentifierFactory(
            type=IdentifierType.DOI, value="10.1000/abc"
        ).item
        entries = [{"DOI": "https://doi.org/10.1000/ABC"}, {"DOI": "doi: 10.1000/abc"}]
        assert find_duplicates(entries) == {0: stored, 1: stored}

    def test_only_a_doi_identifier_counts(self):
        ItemIdentifierFactory(type="local-id", value="10.1000/abc")
        assert find_duplicates([{"DOI": "10.1000/abc"}]) == {}

    def test_an_entry_with_a_stored_title_is_held_already(self):
        stored = ItemFactory(title=LONG_TITLE)
        assert find_duplicates([{"title": f"  {LONG_TITLE.upper()} "}]) == {0: stored}

    def test_a_title_is_matched_whole_never_as_a_part_or_a_wildcard(self):
        ItemFactory(title=LONG_TITLE + " Revisited")
        entries = [{"title": LONG_TITLE}, {"title": "Deep%"}]
        assert find_duplicates(entries) == {}

    def test_a_title_too_short_to_name_one_reference_matches_nothing(self):
        title = "x" * (MIN_TITLE_LENGTH - 1)
        ItemFactory(title=title)
        assert find_duplicates([{"title": title}]) == {}

    def test_a_title_just_long_enough_matches(self):
        title = "x" * MIN_TITLE_LENGTH
        stored = ItemFactory(title=title)
        assert find_duplicates([{"title": title}]) == {0: stored}

    def test_the_doi_wins_over_the_title_when_they_name_different_references(self):
        by_doi = ItemIdentifierFactory(type=IdentifierType.DOI, value="10.1000/a").item
        ItemFactory(title=LONG_TITLE)
        entry = {"DOI": "10.1000/a", "title": LONG_TITLE}
        assert find_duplicates([entry]) == {0: by_doi}

    def test_the_earliest_stored_reference_is_the_one_named(self):
        first = ItemFactory(title=LONG_TITLE)
        ItemFactory(title=LONG_TITLE)
        assert find_duplicates([{"title": LONG_TITLE}]) == {0: first}

    def test_an_entry_the_format_could_not_read_matches_nothing(self):
        ItemFactory(title=LONG_TITLE)
        assert find_duplicates([None, {"title": LONG_TITLE}]) == {
            1: ItemFactory._meta.model.objects.get(title=LONG_TITLE)
        }

    def test_entries_are_told_apart_by_position(self):
        one = ItemFactory(title=LONG_TITLE)
        two = ItemFactory(title=LONG_TITLE + " Two")
        entries = [
            {"title": LONG_TITLE + " Two"},
            {"title": "Unheld title here"},
            {"title": LONG_TITLE},
        ]
        assert find_duplicates(entries) == {0: two, 2: one}

    def test_nothing_is_asked_of_the_database_when_there_is_nothing_to_match(
        self, django_assert_num_queries
    ):
        with django_assert_num_queries(0):
            assert find_duplicates([None, {}, {"title": "short"}]) == {}

    def test_the_cost_does_not_grow_with_the_entries(self, django_assert_num_queries):
        ItemFactory(title=LONG_TITLE)
        entries = [
            {"title": f"Title number {n} here", "DOI": f"10.1/{n}"} for n in range(20)
        ]
        with django_assert_num_queries(2):
            find_duplicates(entries)
