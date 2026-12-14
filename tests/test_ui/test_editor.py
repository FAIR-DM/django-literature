"""Tests for ``literature/ui/editor.py``."""

import json

import pytest

from literature.choices import DateType, ItemType, NameRole
from literature.ui.editor import EditorState
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)
from tests.test_ui.conftest import EXCLUDED_FROM_FORM, scalar_field_names


def contributor(family="Doe", role="author", **parts):
    """One contributor row as the editor holds it."""
    row = {
        "id": None,
        "role": role,
        "family": family,
        "given": "",
        "literal": "",
        "org": False,
        "non_dropping_particle": "",
        "dropping_particle": "",
        "suffix": "",
    }
    row.update(parts)
    return row


def state_of(**changes):
    """A state that is valid as it stands, with *changes* laid on top."""
    state = EditorState.empty(ItemType.BOOK)
    state["citation_key"] = "Doe2020"
    state["fields"]["title"] = "A title"
    state["contributors"] = [contributor()]
    state.update(changes)
    return state


class TestEditorStateEmpty:
    def test_holds_every_column_the_editor_can_set(self):
        scalars = scalar_field_names() - EXCLUDED_FROM_FORM - {"type", "citation_key"}
        assert set(EditorState.empty()["fields"]) == scalars
        assert set(EditorState.SCALAR_FIELDS) == scalars

    def test_starts_with_the_citation_key_made_automatically(self):
        state = EditorState.empty(ItemType.BOOK)
        assert (state["type"], state["citation_key_auto"]) == (ItemType.BOOK, True)


@pytest.mark.django_db
class TestEditorStateFromItem:
    def test_reads_the_columns_and_marks_the_stored_key_as_the_persons_own(self):
        item = ItemFactory(title="On Things", citation_key="Things1", volume="4")
        state = EditorState.from_item(item)
        assert state["fields"]["title"] == "On Things"
        assert state["fields"]["volume"] == "4"
        assert (state["citation_key"], state["citation_key_auto"]) == (
            "Things1",
            False,
        )

    def test_lists_authors_then_editors_then_the_rest_each_in_credited_order(self):
        item = ItemFactory()
        for role, family, order in [
            (NameRole.TRANSLATOR, "Tran", 0),
            (NameRole.EDITOR, "Edit", 0),
            (NameRole.AUTHOR, "Second", 1),
            (NameRole.AUTHOR, "First", 0),
        ]:
            ItemNameFactory(
                item=item,
                role=role,
                order=order,
                name=NameFactory(family=family),
            )
        rows = EditorState.from_item(item)["contributors"]
        assert [row["family"] for row in rows] == ["First", "Second", "Edit", "Tran"]

    def test_marks_a_name_held_only_as_a_literal_as_an_organisation(self):
        item = ItemFactory()
        ItemNameFactory(
            item=item, name=NameFactory(family="", given="", literal="UNESCO")
        )
        row = EditorState.from_item(item)["contributors"][0]
        assert (row["org"], row["literal"]) == (True, "UNESCO")

    def test_carries_the_name_record_each_row_stands_for(self):
        link = ItemNameFactory()
        row = EditorState.from_item(link.item)["contributors"][0]
        assert row["id"] == link.name_id

    def test_reads_identifiers_and_dates_by_slot(self):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type="DOI", value="10.1000/xyz")
        ItemDateFactory(
            item=item, date_type=DateType.EVENT_DATE, begin="2019-03", end="2019-04"
        )
        state = EditorState.from_item(item)
        assert state["identifiers"] == [{"type": "DOI", "value": "10.1000/xyz"}]
        assert state["dates"]["event-date"] == {
            "begin": "2019-03",
            "end": "2019-04",
            "text": "",
        }

    def test_shows_a_date_held_only_as_text_by_its_text(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, literal="circa 1922")
        assert EditorState.from_item(item)["dates"]["issued"]["text"] == "circa 1922"


class TestEditorStateFromPost:
    def test_reads_the_posted_value(self):
        raw = json.dumps({"type": "book", "fields": {"title": "T"}})
        state = EditorState.from_post(raw)
        assert (state["type"], state["fields"]["title"]) == ("book", "T")

    @pytest.mark.parametrize("raw", ["", "not json", "[1, 2]", "null"])
    def test_a_value_that_is_not_a_state_reads_as_an_empty_one(self, raw):
        assert EditorState.from_post(raw) == EditorState.from_post("{}")

    def test_keeps_every_column_when_the_post_names_only_some(self):
        state = EditorState.from_post(json.dumps({"fields": {"title": "T"}}))
        assert set(state["fields"]) == set(EditorState.SCALAR_FIELDS)

    def test_drops_what_the_editor_does_not_hold(self):
        state = EditorState.from_post(json.dumps({"admin": True}))
        assert "admin" not in state

    def test_makes_the_key_from_the_first_author_and_the_year(self):
        raw = json.dumps(
            {
                "type": "book",
                "citation_key_auto": True,
                "contributors": [
                    contributor("Vaswani"),
                    contributor("Shazeer"),
                ],
                "dates": {"issued": {"begin": "2017-12", "end": "", "text": ""}},
            }
        )
        assert EditorState.from_post(raw)["citation_key"] == "Vaswani2017"

    def test_keeps_a_key_the_person_wrote(self):
        raw = json.dumps(
            {
                "citation_key": "mine",
                "citation_key_auto": False,
                "contributors": [contributor("Vaswani")],
            }
        )
        assert EditorState.from_post(raw)["citation_key"] == "mine"

    def test_makes_a_key_when_the_person_left_it_empty(self):
        raw = json.dumps(
            {"citation_key_auto": False, "contributors": [contributor("Vaswani")]}
        )
        assert EditorState.from_post(raw)["citation_key"] == "Vaswani"

    def test_falls_back_to_a_word_of_the_title_without_a_contributor(self):
        raw = json.dumps({"fields": {"title": "On the origin of species"}})
        assert EditorState.from_post(raw)["citation_key"] == "origin"


class TestEditorStateValidate:
    def test_a_state_with_a_type_and_a_key_is_valid(self):
        state = EditorState.empty(ItemType.ARTICLE_JOURNAL)
        state["citation_key"] = "Doe2024"
        assert EditorState.validate(state) == {}

    def test_a_missing_type_is_reported_on_the_type(self):
        state = state_of(type="")
        assert "type" in EditorState.validate(state)

    def test_a_type_the_package_does_not_know_is_reported_on_the_type(self):
        assert "type" in EditorState.validate(state_of(type="spaceship"))

    def test_a_missing_key_is_reported_on_the_key(self):
        assert "citation_key" in EditorState.validate(state_of(citation_key=""))

    @pytest.mark.django_db
    def test_a_key_another_reference_holds_is_valid(self):
        ItemFactory(citation_key="Doe2024")
        assert EditorState.validate(state_of(citation_key="Doe2024")) == {}

    def test_a_column_too_long_is_reported_on_that_column(self):
        state = state_of()
        state["fields"]["volume"] = "9" * 500
        assert "fields.volume" in EditorState.validate(state)

    def test_a_person_needs_a_family_name(self):
        state = state_of(contributors=[contributor(""), contributor("Roe")])
        assert list(EditorState.validate(state)) == ["contributors.0.family"]

    def test_an_organisation_needs_its_name_and_not_a_family_name(self):
        row = contributor("Ignored", org=True)
        errors = EditorState.validate(state_of(contributors=[row]))
        assert list(errors) == ["contributors.0.literal"]

    def test_a_role_the_package_does_not_know_is_reported_on_the_row(self):
        state = state_of(contributors=[contributor(role="wizard")])
        assert list(EditorState.validate(state)) == ["contributors.0.role"]

    def test_an_identifier_is_checked_by_its_type(self):
        state = state_of(identifiers=[{"type": "ISBN", "value": "not-an-isbn"}])
        assert list(EditorState.validate(state)) == ["identifiers.0.value"]

    def test_a_type_written_in_other_case_is_checked_as_the_known_type(self):
        state = state_of(identifiers=[{"type": "isbn", "value": "not-an-isbn"}])
        assert list(EditorState.validate(state)) == ["identifiers.0.value"]

    def test_a_kind_the_package_does_not_know_is_not_checked(self):
        state = state_of(identifiers=[{"type": "arxiv", "value": "anything at all"}])
        assert EditorState.validate(state) == {}

    def test_a_row_with_no_value_is_ignored(self):
        state = state_of(identifiers=[{"type": "", "value": ""}])
        assert EditorState.validate(state) == {}

    def test_a_value_with_no_type_is_reported_on_the_type(self):
        state = state_of(identifiers=[{"type": "", "value": "10.1000/x"}])
        assert list(EditorState.validate(state)) == ["identifiers.0.type"]

    def test_a_second_identifier_of_one_type_is_reported_on_that_row(self):
        rows = [{"type": "URL", "value": "https://a.org"}] * 2
        errors = EditorState.validate(state_of(identifiers=rows))
        assert list(errors) == ["identifiers.1.type"]

    @pytest.mark.parametrize(
        ("date", "path"),
        [
            ({"begin": "20x7", "end": "", "text": ""}, "dates.issued.begin"),
            ({"begin": "2017", "end": "20x9", "text": ""}, "dates.issued.end"),
            ({"begin": "", "end": "2019", "text": ""}, "dates.issued.begin"),
            ({"begin": "2019", "end": "2017", "text": ""}, "dates.issued.end"),
        ],
    )
    def test_a_date_that_cannot_be_read_or_runs_backwards_is_reported(self, date, path):
        errors = EditorState.validate(state_of(dates={"issued": date}))
        assert list(errors) == [path]

    @pytest.mark.parametrize("begin", ["2019", "2019-03", "2019-03-14"])
    def test_a_date_of_any_precision_is_valid(self, begin):
        date = {"begin": begin, "end": "", "text": ""}
        assert EditorState.validate(state_of(dates={"issued": date})) == {}

    def test_a_slot_the_package_does_not_know_is_ignored(self):
        date = {"begin": "nonsense", "end": "", "text": ""}
        assert EditorState.validate(state_of(dates={"made-up": date})) == {}

    def test_every_problem_is_reported_at_once(self):
        state = state_of(type="", contributors=[contributor("")])
        assert set(EditorState.validate(state)) == {"type", "contributors.0.family"}
