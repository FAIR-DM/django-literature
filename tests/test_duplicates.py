"""Tests for ``literature/duplicates.py``."""

import pytest

from literature.choices import IdentifierType
from literature.duplicates import (
    MIN_TITLE_LENGTH,
    find_duplicates,
    find_matches,
    held_by_title,
    isbn_key,
    pubmed_key,
)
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


class TestKeys:
    def test_an_isbn_is_read_without_hyphens_and_spaces_in_capitals(self):
        assert isbn_key({"ISBN": "978-0 262-03384-8"}) == "9780262033848"
        assert isbn_key({"ISBN": "0-8044-2957-x"}) == "080442957X"

    def test_an_entry_without_an_isbn_or_pubmed_id_has_empty_keys(self):
        assert isbn_key({}) == ""
        assert pubmed_key({}) == ""

    def test_a_pubmed_id_is_read_trimmed(self):
        assert pubmed_key({"PMID": " 12345 "}) == "12345"


@pytest.mark.django_db
class TestTitlesWithCapitalsOutsideAscii:
    def test_a_stored_title_with_such_a_capital_is_found_written_either_way(self):
        stored = ItemFactory(title="Über die Wärmeleitung der Erdkruste")

        assert find_duplicates([{"title": "Über die Wärmeleitung der Erdkruste"}]) == {
            0: stored
        }
        assert find_duplicates([{"title": "über die wärmeleitung der erdkruste"}]) == {
            0: stored
        }

    def test_no_titles_to_look_for_finds_nothing(self):
        ItemFactory(title="Über die Wärmeleitung der Erdkruste")

        assert held_by_title(set()) == {}

    def test_a_stored_title_in_lower_case_is_found_written_with_the_capital(self):
        stored = ItemFactory(title="études géologiques du massif")

        assert find_matches([{"title": "ÉTUDES géologiques du massif"}]) == {
            0: [stored]
        }


@pytest.mark.django_db
class TestFindMatches:
    def test_an_isbn_matches_whatever_the_hyphens_and_spaces(self):
        stored = ItemIdentifierFactory(
            type=IdentifierType.ISBN, value="978-0-262-03384-8"
        ).item
        assert find_matches([{"ISBN": "9780262033848"}]) == {0: [stored]}

    def test_a_pubmed_id_matches(self):
        stored = ItemIdentifierFactory(type=IdentifierType.PMID, value="12345").item
        assert find_matches([{"PMID": "12345"}]) == {0: [stored]}

    def test_a_doi_matches_ignoring_case_and_resolver_prefix(self):
        stored = ItemIdentifierFactory(
            type=IdentifierType.DOI, value="10.1000/abc"
        ).item
        assert find_matches([{"DOI": "https://doi.org/10.1000/ABC"}]) == {0: [stored]}

    def test_a_title_short_of_the_floor_never_matches(self):
        title = "x" * (MIN_TITLE_LENGTH - 1)
        ItemFactory(title=title)
        assert find_matches([{"title": title}]) == {}

    def test_every_match_comes_once_in_the_order_of_the_kinds(self):
        by_title = ItemFactory(title=LONG_TITLE)
        by_pubmed = ItemIdentifierFactory(type=IdentifierType.PMID, value="7").item
        by_isbn = ItemIdentifierFactory(
            type=IdentifierType.ISBN, value="9780306406157"
        ).item
        by_doi = ItemIdentifierFactory(type=IdentifierType.DOI, value="10.1000/a").item
        entry = {
            "title": LONG_TITLE,
            "PMID": "7",
            "ISBN": "978-0-306-40615-7",
            "DOI": "10.1000/a",
        }
        assert find_matches([entry]) == {0: [by_doi, by_isbn, by_pubmed, by_title]}

    def test_a_reference_matching_two_ways_is_named_once(self):
        stored = ItemFactory(title=LONG_TITLE)
        ItemIdentifierFactory(item=stored, type=IdentifierType.DOI, value="10.1000/a")
        entry = {"title": LONG_TITLE, "DOI": "10.1000/a"}
        assert find_matches([entry]) == {0: [stored]}

    def test_the_earliest_stored_comes_first_within_a_kind(self):
        first = ItemFactory(title=LONG_TITLE)
        second = ItemFactory(title=LONG_TITLE)
        assert find_matches([{"title": LONG_TITLE}]) == {0: [first, second]}

    def test_only_the_kinds_asked_for_are_compared(self):
        ItemIdentifierFactory(type=IdentifierType.ISBN, value="9780306406157")
        ItemFactory(title=LONG_TITLE)
        entry = {"ISBN": "978-0-306-40615-7", "title": LONG_TITLE}
        assert find_matches([entry], kinds=("doi",)) == {}

    def test_the_cost_does_not_grow_with_the_entries(self, django_assert_num_queries):
        ItemFactory(title=LONG_TITLE)
        entries = [
            {
                "title": f"Title number {n} here",
                "DOI": f"10.1/{n}",
                "ISBN": str(n),
                "PMID": str(n),
            }
            for n in range(20)
        ]
        with django_assert_num_queries(4):
            find_matches(entries)

    def test_find_duplicates_never_matches_an_isbn_or_a_pubmed_id(self):
        ItemIdentifierFactory(type=IdentifierType.ISBN, value="9780306406157")
        ItemIdentifierFactory(type=IdentifierType.PMID, value="7")
        assert find_duplicates([{"ISBN": "978-0-306-40615-7", "PMID": "7"}]) == {}
