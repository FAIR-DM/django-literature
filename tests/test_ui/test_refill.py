"""Tests for ``literature/ui/refill.py``: what a check against a DOI lists."""

import pytest

from literature.ui.editor import EditorState
from literature.ui.refill import differences


@pytest.fixture
def form_state():
    """Return the state of an empty form for an article."""
    return EditorState.empty("article-journal")


@pytest.fixture
def found_state():
    """Return the state of a record that holds nothing."""
    return EditorState.empty("article-journal")


@pytest.fixture
def person():
    """Return a function that makes a contributor row for a role."""

    def make(role, family, given=""):
        return {
            **EditorState.blank_contributor(role),
            "family": family,
            "given": given,
        }

    return make


def only(rows, name):
    """Return the one row called *name*, failing when there is not exactly one."""
    (row,) = [row for row in rows if row["name"] == name]
    return row


class TestDifferences:
    def test_identical_states_give_no_rows(self, form_state, found_state):
        form_state["fields"]["title"] = "Heat flow"
        found_state["fields"]["title"] = "Heat flow"
        assert differences(form_state, found_state) == []

    def test_an_empty_field_the_record_holds_is_a_ticked_row(
        self, form_state, found_state
    ):
        found_state["fields"]["title"] = "Heat flow"
        row = only(differences(form_state, found_state), "title")
        assert row["kind"] == "field"
        assert (row["current"], row["found"]) == ("", "Heat flow")
        assert row["empty"] is True
        assert row["ticked"] is True
        assert row["value"] == "Heat flow"

    def test_a_differing_field_is_an_unticked_row(self, form_state, found_state):
        form_state["fields"]["title"] = "Heat"
        found_state["fields"]["title"] = "Heat flow"
        row = only(differences(form_state, found_state), "title")
        assert (row["current"], row["found"]) == ("Heat", "Heat flow")
        assert row["empty"] is False
        assert row["ticked"] is False

    def test_a_field_the_record_lacks_gives_no_row(self, form_state, found_state):
        form_state["fields"]["title"] = "Heat flow"
        assert differences(form_state, found_state) == []

    def test_whitespace_is_not_a_difference(self, form_state, found_state):
        form_state["fields"]["title"] = "  Heat flow "
        found_state["fields"]["title"] = "Heat flow\n"
        assert differences(form_state, found_state) == []

    def test_a_blank_form_value_counts_as_empty(self, form_state, found_state):
        form_state["fields"]["title"] = "   "
        found_state["fields"]["title"] = "Heat flow"
        assert only(differences(form_state, found_state), "title")["ticked"] is True

    def test_a_differing_type_is_a_row(self, form_state, found_state):
        found_state["type"] = "book"
        row = only(differences(form_state, found_state), "type")
        assert row["kind"] == "type"
        assert row["value"] == "book"
        assert row["ticked"] is False

    def test_an_empty_form_type_is_ticked(self, form_state, found_state):
        form_state["type"] = ""
        found_state["type"] = "book"
        assert only(differences(form_state, found_state), "type")["ticked"] is True

    def test_a_date_slot_compares_by_its_parts(self, form_state, found_state):
        form_state["dates"]["issued"] = {"begin": "2020", "end": "", "text": ""}
        found_state["dates"]["issued"] = {"begin": "2021-03", "end": "", "text": ""}
        row = only(differences(form_state, found_state), "issued")
        assert row["kind"] == "date"
        assert (row["current"], row["found"]) == ("2020", "2021-03")
        assert row["value"] == {"begin": "2021-03", "end": "", "text": ""}
        assert row["ticked"] is False

    def test_a_date_with_the_same_parts_is_no_row(self, form_state, found_state):
        form_state["dates"]["issued"] = {"begin": " 2020 ", "end": "", "text": ""}
        found_state["dates"]["issued"] = {"begin": "2020", "end": "", "text": ""}
        assert differences(form_state, found_state) == []

    def test_a_slot_the_form_lacks_is_ticked(self, form_state, found_state):
        found_state["dates"]["issued"] = {"begin": "2021", "end": "", "text": ""}
        assert only(differences(form_state, found_state), "issued")["ticked"] is True

    def test_a_date_slot_the_record_holds_nothing_in_gives_no_row(
        self, form_state, found_state
    ):
        form_state["dates"]["issued"] = {"begin": "2020", "end": "", "text": ""}
        found_state["dates"]["issued"] = {"begin": "", "end": "", "text": ""}
        assert differences(form_state, found_state) == []

    def test_an_identifier_type_the_form_lacks_is_ticked(self, form_state, found_state):
        found_state["identifiers"] = [{"type": "ISSN", "value": "1234-5679"}]
        row = only(differences(form_state, found_state), "ISSN")
        assert row["kind"] == "identifier"
        assert row["ticked"] is True
        assert row["value"] == "1234-5679"

    def test_a_differing_identifier_is_unticked(self, form_state, found_state):
        form_state["identifiers"] = [{"type": "ISSN", "value": "1234-5679"}]
        found_state["identifiers"] = [{"type": "ISSN", "value": "2049-3630"}]
        row = only(differences(form_state, found_state), "ISSN")
        assert (row["current"], row["found"]) == ("1234-5679", "2049-3630")
        assert row["ticked"] is False

    def test_the_same_identifier_is_no_row(self, form_state, found_state):
        form_state["identifiers"] = [{"type": "ISSN", "value": " 1234-5679"}]
        found_state["identifiers"] = [{"type": "ISSN", "value": "1234-5679"}]
        assert differences(form_state, found_state) == []

    def test_a_doi_in_another_letter_case_is_no_row(self, form_state, found_state):
        form_state["identifiers"] = [{"type": "DOI", "value": "10.1000/ABC"}]
        found_state["identifiers"] = [{"type": "DOI", "value": "10.1000/abc"}]
        assert differences(form_state, found_state) == []

    def test_a_role_carries_the_registry_names_in_order(
        self, form_state, found_state, person
    ):
        form_state["contributors"] = [person("author", "Doe", "Jane")]
        found_state["contributors"] = [
            person("author", "Roe", "Rick"),
            person("author", "Poe", "Pat"),
        ]
        row = only(differences(form_state, found_state), "author")
        assert row["kind"] == "contributors"
        assert row["current"] == "Jane Doe"
        assert row["found"] == "Rick Roe, Pat Poe"
        assert row["value"] == found_state["contributors"]
        assert row["ticked"] is False

    def test_a_role_with_the_same_names_is_no_row(
        self, form_state, found_state, person
    ):
        form_state["contributors"] = [person("author", "Doe", "Jane")]
        found_state["contributors"] = [person("author", "Doe", " Jane")]
        assert differences(form_state, found_state) == []

    def test_a_role_is_ticked_only_when_the_form_has_no_one_in_it(
        self, form_state, found_state, person
    ):
        form_state["contributors"] = [person("author", "Doe", "Jane")]
        found_state["contributors"] = [person("editor", "Roe", "Rick")]
        rows = differences(form_state, found_state)
        assert [(row["name"], row["ticked"]) for row in rows] == [("editor", True)]

    def test_a_blank_contributor_row_is_no_one(self, form_state, found_state, person):
        form_state["contributors"] = [person("author", "")]
        found_state["contributors"] = [person("author", "Roe", "Rick")]
        assert only(differences(form_state, found_state), "author")["ticked"] is True

    def test_every_row_names_its_group_and_a_label(self, form_state, found_state):
        found_state["type"] = "book"
        found_state["fields"]["title"] = "Heat flow"
        found_state["dates"]["issued"] = {"begin": "2021", "end": "", "text": ""}
        for row in differences(form_state, found_state):
            assert row["label"]
            assert row["group"]
            assert set(row) == {
                "name",
                "label",
                "group",
                "current",
                "found",
                "empty",
                "ticked",
                "kind",
                "value",
            }
