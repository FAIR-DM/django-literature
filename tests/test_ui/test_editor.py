"""Tests for ``literature/ui/editor.py``."""

import copy
import json
from pathlib import Path

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from playwright.sync_api import expect

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.models import Item, ItemIdentifier, ItemName, Name
from literature.ui import kinds
from literature.ui.editor import EditorConfig, EditorState, csl_state
from literature.ui.fieldgroups import COMMON_TYPES, IDENTIFIER_ORDER, FieldLabels
from literature.validators import validate_identifier
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)
from tests.test_ui.conftest import EXCLUDED_FROM_FORM, in_browser, scalar_field_names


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

    def test_lists_identifiers_in_the_order_the_add_buttons_offer_them(self):
        item = ItemFactory()
        for kind, value in (
            ("ARK", "ark:/1/x"),
            ("ISSN", "1742-2094"),
            ("DOI", "10.1000/xyz"),
        ):
            ItemIdentifierFactory(item=item, type=kind, value=value)
        rows = EditorState.from_item(item)["identifiers"]
        assert [row["type"] for row in rows] == ["DOI", "ISSN", "ARK"]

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

    def test_text_nested_past_what_can_be_read_reads_as_an_empty_state(self):
        assert EditorState.from_post("[" * 100000) == EditorState.from_post("{}")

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

    def test_a_value_at_the_limit_with_edge_whitespace_is_too_long_to_store(self):
        limit = Item._meta.get_field("volume").max_length
        state = state_of()
        state["fields"]["volume"] = " " + "9" * limit
        assert list(EditorState.validate(state)) == ["fields.volume"]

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

    def test_a_name_part_longer_than_a_name_holds_is_reported_on_that_part(self):
        reported = {}
        for part in EditorState.NAME_TEXT:
            if part == "literal":
                continue
            longest = Name._meta.get_field(part).max_length
            row = contributor(**{part: "x" * (longest + 1)})
            errors = EditorState.validate(state_of(contributors=[row]))
            reported[part] = list(errors)
        assert reported == {
            part: [f"contributors.0.{part}"]
            for part in EditorState.NAME_TEXT
            if part != "literal"
        }

    def test_an_organisation_name_longer_than_a_name_holds_is_reported(self):
        longest = Name._meta.get_field("literal").max_length
        row = contributor("", literal="x" * (longest + 1), org=True)
        errors = EditorState.validate(state_of(contributors=[row]))
        assert list(errors) == ["contributors.0.literal"]

    def test_a_family_name_too_long_for_a_key_is_not_reported_on_the_key(self):
        state = EditorState.from_value(
            {
                "type": "book",
                "contributors": [{"role": "author", "family": "x" * 256}],
            }
        )
        assert list(EditorState.validate(state)) == ["contributors.0.family"]

    def test_an_identifier_longer_than_its_columns_is_reported_on_its_row(self):
        rows = [
            {"type": "x" * 51, "value": "v"},
            {"type": "URL", "value": "https://example.org/" + "a" * 500},
        ]
        errors = EditorState.validate(state_of(identifiers=rows))
        assert set(errors) == {"identifiers.0.type", "identifiers.1.value"}

    def test_a_post_with_more_contributors_than_the_limit_is_refused_whole(self):
        rows = [contributor(f"Doe{n}") for n in range(EditorState.MAX_CONTRIBUTORS + 1)]
        errors = EditorState.validate(state_of(contributors=rows))
        assert list(errors) == ["contributors"]

    def test_a_post_with_more_identifiers_than_the_limit_is_refused_whole(self):
        rows = [
            {"type": f"kind{n}", "value": "v"}
            for n in range(EditorState.MAX_IDENTIFIERS + 1)
        ]
        errors = EditorState.validate(state_of(identifiers=rows))
        assert list(errors) == ["identifiers"]

    def test_every_problem_is_reported_at_once(self):
        state = state_of(type="", contributors=[contributor("")])
        assert set(EditorState.validate(state)) == {"type", "contributors.0.family"}


@pytest.mark.django_db
class TestEditorStateSave:
    def test_creates_the_reference_with_everything_it_holds(self):
        state = state_of(
            identifiers=[{"type": "doi", "value": "https://doi.org/10.1000/xyz"}],
            dates={"issued": {"begin": "2017-12", "end": "", "text": ""}},
        )
        state["fields"]["volume"] = "4"
        item = EditorState.save(state)
        assert (item.type, item.citation_key, item.title, item.volume) == (
            ItemType.BOOK,
            "Doe2020",
            "A title",
            "4",
        )
        assert list(item.item_names.values_list("name__family", "role")) == [
            ("Doe", "author")
        ]
        identifier = item.item_identifiers.get()
        assert (identifier.type, identifier.value) == ("DOI", "10.1000/xyz")
        assert str(item.item_dates.get(date_type="issued").begin) == "2017-12"

    def test_writes_nothing_when_any_part_fails_to_save(self):
        state = state_of(identifiers=[{"type": "ISBN", "value": "not-an-isbn"}])
        with pytest.raises(ValidationError):
            EditorState.save(state)
        assert not Item.objects.exists()
        assert not Name.objects.exists()

    def test_a_save_leaves_categories_and_custom_as_they_were(self):
        item = ItemFactory(
            title="Old", categories=["physics", "optics"], custom={"note": "kept"}
        )
        state = EditorState.from_item(item)
        state["fields"]["title"] = "New"
        EditorState.save(state, item)
        item.refresh_from_db()
        assert (item.title, item.categories, item.custom) == (
            "New",
            ["physics", "optics"],
            {"note": "kept"},
        )

    def test_updates_the_reference_it_is_given(self):
        item = ItemFactory(title="Old")
        state = EditorState.from_item(item)
        state["fields"]["title"] = "New"
        assert EditorState.save(state, item).pk == item.pk
        item.refresh_from_db()
        assert item.title == "New"
        assert Item.objects.count() == 1

    def test_keeps_the_credited_order_of_each_role(self):
        state = state_of(
            contributors=[
                contributor("B"),
                contributor("E1", role="editor"),
                contributor("A"),
                contributor("E2", role="editor"),
            ]
        )
        item = EditorState.save(state)
        links = item.item_names.order_by("role", "order")
        assert [(c.role, c.order, c.name.family) for c in links] == [
            ("author", 0, "B"),
            ("author", 1, "A"),
            ("editor", 0, "E1"),
            ("editor", 1, "E2"),
        ]

    def test_enters_a_name_matching_a_stored_one_as_a_record_of_its_own(self):
        NameFactory(family="Doe", given="")
        EditorState.save(state_of())
        assert Name.objects.filter(family="Doe").count() == 2

    def test_enters_the_same_name_twice_in_one_role_as_two_records(self):
        item = EditorState.save(state_of(contributors=[contributor(), contributor()]))
        assert len({link.name_id for link in item.item_names.all()}) == 2

    def test_never_edits_a_name_record_another_reference_uses(self):
        shared = NameFactory(family="Shared", given="")
        other = ItemNameFactory(name=shared)
        mine = ItemNameFactory(name=shared)
        state = EditorState.from_item(mine.item)
        state["contributors"][0]["family"] = "Renamed"
        EditorState.save(state, mine.item)
        shared.refresh_from_db()
        assert shared.family == "Shared"
        assert other.item.item_names.get().name.family == "Shared"
        assert mine.item.item_names.get().name.family == "Renamed"

    def test_edits_a_name_record_nothing_else_uses_in_place(self):
        link = ItemNameFactory(name=NameFactory(family="Before"))
        state = EditorState.from_item(link.item)
        state["contributors"][0]["family"] = "After"
        EditorState.save(state, link.item)
        link.name.refresh_from_db()
        assert link.name.family == "After"
        assert Name.objects.count() == 1

    def test_a_row_left_as_it_was_keeps_its_name_record(self):
        link = ItemNameFactory()
        EditorState.save(EditorState.from_item(link.item), link.item)
        assert link.item.item_names.get().name_id == link.name_id

    def test_removing_a_row_removes_the_credit_and_never_the_name(self):
        link = ItemNameFactory()
        state = EditorState.from_item(link.item)
        state["contributors"] = []
        EditorState.save(state, link.item)
        assert not ItemName.objects.exists()
        assert Name.objects.filter(pk=link.name_id).exists()

    def test_an_organisation_is_stored_by_its_name_alone(self):
        row = contributor("Ignored", given="Ignored", org=True, literal="UNESCO")
        item = EditorState.save(state_of(contributors=[row]))
        name = item.item_names.get().name
        assert (name.literal, name.family, name.given) == ("UNESCO", "", "")

    def test_a_person_is_stored_without_an_organisation_name(self):
        row = contributor("Doe", literal="Leftover")
        name = EditorState.save(state_of(contributors=[row])).item_names.get().name
        assert (name.family, name.literal) == ("Doe", "")

    def test_replaces_the_identifiers(self):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type="URL", value="https://old.example")
        state = EditorState.from_item(item)
        state["identifiers"] = [{"type": "URL", "value": "https://new.example"}]
        EditorState.save(state, item)
        assert list(item.item_identifiers.values_list("value", flat=True)) == [
            "https://new.example"
        ]

    def test_an_identifier_kind_the_package_does_not_know_is_stored_as_typed(self):
        state = state_of(identifiers=[{"type": "arxiv", "value": "any text"}])
        identifier = EditorState.save(state).item_identifiers.get()
        assert (identifier.type, identifier.value) == ("arxiv", "any text")

    def test_stores_a_range_on_one_slot(self):
        date = {"begin": "2019", "end": "2021", "text": ""}
        item = EditorState.save(state_of(dates={"event-date": date}))
        stored = item.item_dates.get(date_type=DateType.EVENT_DATE)
        assert (str(stored.begin), str(stored.end)) == ("2019", "2021")

    def test_a_slot_left_empty_stores_nothing(self):
        empty = {"begin": "", "end": "", "text": ""}
        assert not EditorState.save(state_of(dates={"issued": empty})).item_dates.all()

    def test_clearing_a_slot_removes_its_date_and_no_other(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2021")
        state = EditorState.from_item(item)
        state["dates"]["issued"] = {"begin": "", "end": "", "text": ""}
        EditorState.save(state, item)
        assert list(item.item_dates.values_list("date_type", flat=True)) == [
            DateType.ACCESSED
        ]

    def test_a_slot_the_state_does_not_name_stays_as_it_was(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2021")
        state = EditorState.from_item(item)
        state["dates"] = {}
        EditorState.save(state, item)
        assert item.item_dates.filter(date_type=DateType.ACCESSED).exists()

    def test_clearing_a_slot_holding_imported_text_keeps_the_text(self):
        item = ItemFactory()
        ItemDateFactory(
            item=item, date_type=DateType.ISSUED, begin="1922", literal="circa 1922"
        )
        state = EditorState.from_item(item)
        state["dates"]["issued"] = {"begin": "", "end": "", "text": "circa 1922"}
        EditorState.save(state, item)
        date = item.item_dates.get(date_type=DateType.ISSUED)
        assert (date.begin, date.literal) == (None, "circa 1922")

    def test_a_slot_holding_only_imported_text_left_alone_keeps_the_text(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, literal="circa 1922")
        EditorState.save(EditorState.from_item(item), item)
        assert item.item_dates.get().literal == "circa 1922"

    def test_typing_a_date_over_imported_text_stores_the_date_and_keeps_the_text(
        self,
    ):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, literal="circa 1922")
        state = EditorState.from_item(item)
        state["dates"]["issued"]["begin"] = "1922"
        EditorState.save(state, item)
        date = item.item_dates.get(date_type=DateType.ISSUED)
        assert (str(date.begin), date.literal) == ("1922", "circa 1922")

    def test_keeps_a_value_with_edge_whitespace_exactly_as_imported(self):
        item = ItemFactory(title=" padded ")
        EditorState.save(EditorState.from_item(item), item)
        item.refresh_from_db()
        assert item.title == " padded "

    def test_a_keyword_string_unchanged_is_stored_unchanged(self):
        item = ItemFactory(keyword="zebra; apple")
        EditorState.save(EditorState.from_item(item), item)
        item.refresh_from_db()
        assert item.keyword == "zebra; apple"


@pytest.mark.django_db
class TestEditorStateFromCsl:
    RECORD = {
        "id": "vaswani2017",
        "type": "article-journal",
        "title": "Attention is all you need",
        "container-title": "NeurIPS",
        "author": [{"family": "Vaswani", "given": "Ashish"}, {"literal": "Google"}],
        "issued": {"date-parts": [[2017, 12]]},
        "DOI": "10.5555/3295222.3295349",
    }

    def test_reads_the_record_into_a_state(self):
        state = EditorState.from_csl(self.RECORD)
        assert state["type"] == "article-journal"
        assert state["fields"]["container_title"] == "NeurIPS"
        assert [row["family"] or row["literal"] for row in state["contributors"]] == [
            "Vaswani",
            "Google",
        ]
        assert state["dates"]["issued"]["begin"] == "2017-12"
        assert state["identifiers"] == [
            {"type": "DOI", "value": "10.5555/3295222.3295349"}
        ]

    def test_stores_nothing(self):
        EditorState.from_csl(self.RECORD)
        assert not Item.objects.exists()
        assert not Name.objects.exists()

    def test_leaves_what_was_stored_as_it_was(self):
        stored = NameFactory(family="Vaswani", given="Ashish")
        EditorState.from_csl(self.RECORD)
        assert list(Name.objects.all()) == [stored]

    def test_never_points_a_row_at_a_stored_name_record(self):
        NameFactory(family="Vaswani", given="Ashish")
        rows = EditorState.from_csl(self.RECORD)["contributors"]
        assert {row["id"] for row in rows} == {None}

    def test_makes_the_citation_key_automatically(self):
        state = EditorState.from_csl(self.RECORD)
        assert (state["citation_key"], state["citation_key_auto"]) == (
            "Vaswani2017",
            True,
        )

    def test_reads_a_record_with_no_key_of_its_own(self):
        record = {key: value for key, value in self.RECORD.items() if key != "id"}
        assert EditorState.from_csl(record)["fields"]["title"] == (
            "Attention is all you need"
        )

    def test_the_wrapper_other_code_imports_gives_the_same_state(self):
        assert csl_state(self.RECORD) == EditorState.from_csl(self.RECORD)

    def test_a_record_the_converter_refuses_raises(self):
        with pytest.raises(ValidationError):
            EditorState.from_csl({"id": "x", "type": "spaceship"})

    def test_a_malformed_contributor_raises_a_validation_error(self):
        record = {"id": "x", "type": "book", "title": "T", "author": [5]}
        with pytest.raises(ValidationError):
            EditorState.from_csl(record)


class TestEditorConfig:
    @pytest.fixture(scope="class")
    def config(self):
        return EditorConfig.build()

    def test_is_plain_data_a_page_can_hand_to_its_script(self, config):
        assert json.loads(json.dumps(config)) == config

    def test_offers_every_type_once_in_the_select(self, config):
        offered = [
            entry["value"]
            for group in config["typeGroupsForSelect"]
            for entry in group["types"]
        ]
        assert sorted(offered) == sorted(ItemType.values)

    def test_gives_the_length_each_text_box_takes_from_the_model(self, config):
        limits = config["limits"]
        assert limits["name"] == {
            part: Name._meta.get_field(part).max_length
            for part in EditorState.NAME_TEXT
        }
        assert limits["identifier"] == {
            column: ItemIdentifier._meta.get_field(column).max_length
            for column in ("type", "value")
        }
        assert limits["citation_key"] == Item._meta.get_field("citation_key").max_length
        assert limits["fields"]["volume"] == Item._meta.get_field("volume").max_length
        assert "abstract" not in limits["fields"]

    def test_names_the_two_lookup_routes_the_find_box_posts_to(self, config):
        assert config["lookup_split_url"] == reverse("literature:item-lookup-split")
        assert config["lookup_url"] == reverse("literature:item-lookup")

    def test_names_the_route_the_refill_dialog_posts_to(self, config):
        assert config["refill_url"] == reverse("literature:item-lookup-refill")

    def test_describes_every_column_the_editor_sets(self, config):
        assert set(config["fields"]) == set(EditorState.SCALAR_FIELDS)
        assert set(config["cslKeys"]) == set(EditorState.SCALAR_FIELDS)

    def test_names_the_csl_key_each_column_is_sent_under(self, config):
        assert config["cslKeys"]["container_title"] == "container-title"

    def test_gives_a_column_the_label_its_type_reads_it_by(self, config):
        journal = config["typeLabels"][ItemType.ARTICLE_JOURNAL]
        assert journal["container_title"] == FieldLabels.label(
            ItemType.ARTICLE_JOURNAL, "container_title"
        )

    def test_lists_the_roles_of_every_type_with_the_default_first(self, config):
        assert set(config["typeRoles"]) <= set(ItemType.values)
        for item_type, roles in config["typeRoles"].items():
            assert list(roles) == list(FieldLabels.roles_for(item_type))

    def test_describes_each_type_by_an_icon_and_a_variant(self, config):
        entry = next(
            entry for entry in config["types"] if entry["value"] == ItemType.BOOK
        )
        assert (entry["icon"], entry["variant"]) == (
            kinds.icon(ItemType.BOOK),
            kinds.variant(ItemType.BOOK),
        )

    def test_the_common_types_are_types_the_package_knows(self, config):
        assert config["commonTypes"] == list(COMMON_TYPES)
        assert set(COMMON_TYPES) <= set(ItemType.values)

    def test_offers_every_role_date_slot_and_identifier_type(self, config):
        assert [role["value"] for role in config["roles"]] == list(NameRole.values)
        assert [slot["value"] for slot in config["dates"]] == list(DateType.values)
        assert config["identifierTypes"] == list(IDENTIFIER_ORDER)
        assert set(IDENTIFIER_ORDER) == set(IdentifierType.values)

    def test_every_field_a_type_shows_up_front_is_a_column(self, config):
        names = {
            cell[0]
            for rows in config["primary"].values()
            for row in rows
            for cell in row
        }
        assert names <= set(EditorState.SCALAR_FIELDS)

    def test_every_group_holds_columns_the_editor_sets(self, config):
        grouped = {name for names in config["groups"].values() for name in names}
        assert grouped - {"type", "citation_key"} <= set(EditorState.SCALAR_FIELDS)


class TestEditorStateBlankContributor:
    def test_starts_as_an_author_with_nothing_written(self):
        row = EditorState.blank_contributor()
        assert row["role"] == NameRole.AUTHOR
        assert not any(row[part] for part in EditorState.NAME_TEXT)

    def test_a_blank_row_is_a_row_the_state_checks_for_a_name(self):
        state = state_of(contributors=[EditorState.blank_contributor()])
        assert list(EditorState.validate(state)) == ["contributors.0.family"]


class TestEditorStateFromValue:
    WRONG_SHAPES = [
        {"contributors": {"role": "author"}},
        {"contributors": "Doe"},
        {"contributors": ["Doe"]},
        {"contributors": [3]},
        {"identifiers": "10.1000/xyz"},
        {"identifiers": ["10.1000/xyz"]},
        {"dates": []},
        {"dates": {"issued": "2017"}},
        {"dates": {"issued": ["2017"]}},
        {"fields": {"title": ["a"]}},
        {"fields": ["title"]},
        {"type": ["book"]},
        {"citation_key": {"a": 1}},
        {"fields": {"title": float("nan")}},
        {"fields": {"title": 12}},
        {"citation_key_auto": "maybe"},
        {"contributors": [{"role": "author", "literal": "Acme", "org": 2}]},
    ]

    def test_reads_an_object_already_parsed(self):
        state = EditorState.from_value({"type": "book"})
        assert state["type"] == "book"

    @pytest.mark.parametrize("value", [None, [1], "text", 3])
    def test_a_value_that_is_not_an_object_reads_as_an_empty_state(self, value):
        assert EditorState.from_value(value) == EditorState.from_value({})

    def test_reads_every_part_in_the_shape_the_state_holds(self):
        state = EditorState.from_value(
            {
                "type": "book",
                "fields": {"title": "Whales", "volume": None},
                "contributors": [
                    {"id": "7", "role": "author", "family": "Doe", "org": True}
                ],
                "identifiers": [{"type": "DOI", "value": "10.1000/xyz"}],
                "dates": {"issued": {"begin": "2017"}},
            }
        )
        assert state["fields"]["title"] == "Whales"
        assert state["fields"]["volume"] == ""
        assert state["contributors"][0]["id"] == 7
        assert state["contributors"][0]["family"] == "Doe"
        assert state["contributors"][0]["org"] is True
        assert state["identifiers"] == [{"type": "DOI", "value": "10.1000/xyz"}]
        assert state["dates"] == {"issued": {"begin": "2017", "end": "", "text": ""}}

    @pytest.mark.parametrize("posted_id", [[1], "x", True, 1.5, {}, "9" * 5000])
    def test_a_contributor_id_that_is_no_whole_number_reads_as_none(self, posted_id):
        row = {"id": posted_id, "role": "author", "family": "Doe"}
        state = EditorState.from_value({"contributors": [row]})
        assert state["contributors"][0]["id"] is None

    def test_a_value_of_the_wrong_shape_is_reported_and_never_raises(self):
        accepted = []
        for posted in self.WRONG_SHAPES:
            state = EditorState.from_value(
                {"type": "book", "citation_key": "k", **posted}
            )
            if not EditorState.validate(state):
                accepted.append(posted)
        assert accepted == []

    @pytest.mark.parametrize("posted", ["false", "False", "0", False])
    def test_a_flag_posted_as_false_reads_false(self, posted):
        state = EditorState.from_value(
            {
                "citation_key_auto": posted,
                "contributors": [{"role": "author", "family": "Doe", "org": posted}],
            }
        )
        assert state["citation_key_auto"] is False
        assert state["contributors"][0]["org"] is False

    @pytest.mark.parametrize("stored", ["\ud800", "a\x00b"])
    def test_text_the_database_cannot_store_is_refused_at_its_own_path(self, stored):
        state = EditorState.from_value(
            {
                "type": "book",
                "citation_key": stored,
                "fields": {"title": stored},
                "contributors": [{"role": "author", "family": stored}],
                "identifiers": [{"type": "DOI", "value": stored}],
                "dates": {"issued": {"begin": "2017", "text": stored}},
            }
        )
        assert set(EditorState.validate(state)) == {
            "citation_key",
            "fields.title",
            "contributors.0.family",
            "identifiers.0.value",
            "dates.issued.text",
        }


ADD = "literature:item-create"
ROW = "[data-editor-contributor]"
FAMILY = "[data-editor-family]"


@pytest.fixture
def editor_page(signed_in, live_server):
    """Return a page open on the form for a new book."""
    signed_in.goto(f"{live_server.url}{reverse(ADD)}?type=book")
    signed_in.wait_for_selector("[data-editor-form]", state="visible")
    return signed_in


def open_editor(page, live_server, item):
    """Open the edit page of *item* and wait for its form."""
    page.goto(f"{live_server.url}{reverse('literature:item-update', args=[item.pk])}")
    page.wait_for_selector("[data-editor-form]", state="visible")


def browser_state(page):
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


@in_browser
class TestBrowserStartScreen:
    def test_choosing_a_type_opens_the_form_with_the_title_focused(
        self, signed_in, live_server
    ):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.click('[data-editor-type="book"]')
        assert signed_in.evaluate("document.activeElement.id") == "field-title"
        assert browser_state(signed_in)["type"] == "book"


@in_browser
class TestBrowserReading:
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
                LiteratureEditor.NameParser.list(text)
                    .map(n => [n.family, n.given])]))""",
            list(cases),
        )
        assert read == cases

    def test_a_name_keeps_its_particles_suffix_and_organisations(self, editor_page):
        read = editor_page.evaluate(
            """() => {
                const parser = LiteratureEditor.NameParser;
                const person = parser.row("Ludwig van Beethoven Jr.");
                const body = parser.row("World Health Organization");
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
            ["PMCID", "1234567", ""],
            ["PMID", "1234567890", ""],
            ["URL", "ftp://files.example.org/a", ""],
            ["URL", "http://localhost:8000/a", ""],
            ["DOI", "10.123456789012/x", ""],
        ]
        found = editor_page.evaluate(
            """cases => {
                const root = document.querySelector("[data-literature-editor]");
                const patterns = Alpine.$data(root).config.identifierPatterns;
                return cases.map(([kind, value]) =>
                    LiteratureEditor.IdentifierChecker.problem(kind, value, patterns));
            }""",
            cases,
        )
        assert found == [case[2] for case in cases]

    def test_the_script_and_the_server_agree_on_digits_outside_ascii(self, editor_page):
        cases = [
            ("PMID", "\u0661\u0662\u0663"),
            ("PMCID", "PMC\u0661\u0662\u0663"),
            ("DOI", "10.\u0661\u0662\u0663\u0664/x"),
        ]
        found = editor_page.evaluate(
            """cases => {
                const root = document.querySelector("[data-literature-editor]");
                const patterns = Alpine.$data(root).config.identifierPatterns;
                return cases.map(([kind, value]) =>
                    LiteratureEditor.IdentifierChecker.problem(kind, value, patterns));
            }""",
            cases,
        )
        refused = []
        for kind, value in cases:
            try:
                validate_identifier(kind, value)
            except ValidationError:
                refused.append(True)
            else:
                refused.append(False)
        assert [bool(problem) for problem in found] == refused


@in_browser
class TestBrowserContributors:
    def test_pasting_a_list_into_a_name_box_makes_a_row_for_each_name(
        self, editor_page
    ):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam; Parmar, Niki")
        assert families(editor_page) == ["Vaswani", "Shazeer", "Parmar"]

    def test_a_new_row_joins_the_end_of_its_roles_group(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        editor_page.click('[data-editor-add-role="editor"]')
        editor_page.click('[data-editor-add-role="author"]')
        roles = [row["role"] for row in browser_state(editor_page)["contributors"]]
        assert roles == ["author", "author", "author", "editor"]

    def test_the_names_of_a_rows_controls_follow_what_the_row_is_now(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish")
        row = editor_page.locator(ROW).first
        toggle = row.locator("[data-editor-org-toggle]")
        handle = row.locator("[data-handle]")
        person_toggle = toggle.get_attribute("aria-label")
        person_handle = handle.get_attribute("aria-label")
        toggle.click()
        editor_page.wait_for_function(
            "arg => document.querySelector('[data-editor-org-toggle]')"
            ".getAttribute('aria-label') !== arg",
            arg=person_toggle,
        )
        assert handle.get_attribute("aria-label") != person_handle
        toggle.click()
        editor_page.wait_for_function(
            "arg => document.querySelector('[data-editor-org-toggle]')"
            ".getAttribute('aria-label') === arg",
            arg=person_toggle,
        )
        assert handle.get_attribute("aria-label") == person_handle

    def test_removing_a_row_moves_focus_to_a_neighbour_and_then_to_the_add_button(
        self, editor_page
    ):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam; Parmar, Niki")
        remove = editor_page.locator(f"{ROW} [data-editor-remove-contributor]")
        focused_family = (
            "arg => document.activeElement"
            ".matches('[data-editor-remove-contributor]') &&"
            " document.activeElement.closest('[data-editor-contributor]')"
            ".querySelector('[data-editor-family]').value === arg"
        )
        remove.nth(1).click()
        editor_page.wait_for_function(focused_family, arg="Parmar")
        remove.nth(1).click()
        editor_page.wait_for_function(focused_family, arg="Vaswani")
        remove.nth(0).click()
        editor_page.wait_for_function(
            "document.activeElement.matches('[data-editor-add-role]')"
        )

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
        roles = [row["role"] for row in browser_state(editor_page)["contributors"]]
        assert roles == ["author", "editor", "editor"]

    def test_a_role_a_row_holds_gets_its_own_add_button_after_the_types_own(
        self, editor_page
    ):
        paste(editor_page, FAMILY, "Vaswani, Ashish")
        editor_page.locator(f"{ROW} [data-editor-role]").first.select_option("director")
        buttons = editor_page.locator("[data-editor-add-role]")
        values = buttons.evaluate_all("els => els.map(e => e.dataset.editorAddRole)")
        assert values == ["author", "editor", "translator", "illustrator", "director"]

    def test_choosing_a_held_roles_button_adds_a_row_at_the_end_of_its_group(
        self, editor_page
    ):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        editor_page.locator(f"{ROW} [data-editor-role]").nth(1).select_option(
            "director"
        )
        editor_page.click('[data-editor-add-role="author"]')
        editor_page.click('[data-editor-add-role="director"]')
        roles = [row["role"] for row in browser_state(editor_page)["contributors"]]
        assert roles == ["author", "author", "director", "director"]

    def test_the_held_roles_button_goes_with_its_last_row(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish")
        editor_page.locator(f"{ROW} [data-editor-role]").first.select_option("director")
        held = editor_page.locator('[data-editor-add-role="director"]')
        expect(held).to_have_count(1)
        editor_page.locator(f"{ROW} [data-editor-remove-contributor]").first.click()
        expect(held).to_have_count(0)

    def test_a_role_the_type_credits_keeps_its_button_once_no_row_holds_it(
        self, editor_page
    ):
        expect(
            editor_page.locator('[data-editor-add-role="translator"]')
        ).to_have_count(1)

    def test_enter_in_the_last_name_starts_the_next_row(self, editor_page):
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.press(f"{ROW} {FAMILY}", "Enter")
        expect(editor_page.locator(ROW)).to_have_count(2)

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
        expect(shown).to_have_count(10)
        signed_in.click("[data-editor-show-people]")
        expect(shown).to_have_count(14)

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


@in_browser
class TestBrowserDates:
    def test_a_typed_date_is_said_back_in_words(self, editor_page):
        editor_page.fill("#date-issued", "4 Dec 2017")
        said = editor_page.inner_text("#date-issued-note")
        assert "2017" in said
        assert browser_state(editor_page)["dates"]["issued"]["begin"] == "2017-12-04"

    def test_a_date_that_cannot_be_read_is_flagged_and_stored_as_nothing(
        self, editor_page
    ):
        editor_page.fill("#date-issued", "sometime")
        assert "text-error" in editor_page.get_attribute("#date-issued-note", "class")
        assert browser_state(editor_page)["dates"]["issued"]["begin"] == ""

    def test_an_end_date_can_be_added_and_removed_again(self, editor_page):
        editor_page.fill("#date-issued", "2017")
        editor_page.click("[data-editor-add-end]")
        editor_page.fill("#date-issued-end", "2018")
        assert browser_state(editor_page)["dates"]["issued"]["end"] == "2018"
        editor_page.click("[data-editor-remove-end]")
        assert browser_state(editor_page)["dates"]["issued"]["end"] == ""
        expect(editor_page.locator("#date-issued-end")).to_have_count(0)

    def test_accessed_appears_once_a_link_does(self, editor_page):
        expect(editor_page.locator("#sec-find #date-accessed")).to_have_count(0)
        editor_page.click('[data-editor-add-identifier="URL"]')
        editor_page.keyboard.type("https://example.org/page")
        expect(editor_page.locator("#sec-find #date-accessed")).to_have_count(1)


@in_browser
class TestBrowserIdentifiers:
    def test_a_check_digit_that_does_not_add_up_is_flagged(self, editor_page):
        editor_page.click('[data-editor-add-identifier="ISBN"]')
        editor_page.keyboard.type("978-0-262-03384-9")
        expect(editor_page.locator("[data-editor-identifier-problem]")).to_be_visible()

    def test_a_doi_pasted_as_a_link_is_trimmed_to_the_doi(self, editor_page):
        editor_page.click('[data-editor-add-identifier="DOI"]')
        editor_page.keyboard.type("https://doi.org/10.1038/nature14539")
        editor_page.keyboard.press("Tab")
        assert (
            browser_state(editor_page)["identifiers"][0]["value"]
            == "10.1038/nature14539"
        )

    def test_a_stored_identifier_the_server_accepts_never_blocks_a_save(
        self, signed_in, live_server
    ):
        item = ItemFactory(title="Stored")
        for kind, value in [
            ("DOI", "10.123456789012/x"),
            ("PMCID", "1234567"),
            ("URL", "ftp://files.example.org/a"),
        ]:
            ItemIdentifierFactory(item=item, type=kind, value=value)
        open_editor(signed_in, live_server, item)
        signed_in.click("[data-editor-save]")
        signed_in.wait_for_url(f"**{item.get_absolute_url()}", wait_until="commit")

    def test_removing_an_identifier_names_its_button_and_moves_focus_on(
        self, editor_page
    ):
        for kind in ("DOI", "ISBN"):
            editor_page.click(f'[data-editor-add-identifier="{kind}"]')
        remove_doi = editor_page.get_by_role("button", name="Remove DOI")
        remove_isbn = editor_page.get_by_role("button", name="Remove ISBN")
        assert (remove_doi.count(), remove_isbn.count()) == (1, 1)
        remove_doi.click()
        editor_page.wait_for_function(
            "document.activeElement.getAttribute('aria-label') === 'Remove ISBN'"
        )
        remove_isbn.click()
        editor_page.wait_for_function(
            "document.activeElement.matches('[data-editor-add-identifier]')"
        )

    def test_a_kind_already_present_is_no_longer_offered(self, editor_page):
        editor_page.click('[data-editor-add-identifier="DOI"]')
        expect(editor_page.locator('[data-editor-add-identifier="DOI"]')).to_have_count(
            0
        )

    def test_a_kind_of_your_own_can_be_typed(self, editor_page):
        editor_page.click("[data-editor-add-identifier-other]")
        editor_page.wait_for_function(
            "document.activeElement && document.activeElement.tagName === 'INPUT'"
        )
        editor_page.keyboard.type("Handle")
        editor_page.wait_for_function(
            "Alpine.$data(document.querySelector('[data-literature-editor]'))"
            ".state.identifiers[0].type === 'Handle'"
        )
        assert browser_state(editor_page)["identifiers"][0]["type"] == "Handle"


@in_browser
class TestBrowserKeywordsAndKey:
    def test_keywords_become_tags_and_backspace_removes_the_last(self, editor_page):
        editor_page.fill("#keyword-input", "deep, nets")
        editor_page.press("#keyword-input", "Enter")
        assert browser_state(editor_page)["fields"]["keyword"] == "deep, nets"
        editor_page.press("#keyword-input", "Backspace")
        assert browser_state(editor_page)["fields"]["keyword"] == "deep"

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


@in_browser
class TestBrowserLiveCitation:
    def test_the_bar_draws_what_is_typed_by_asking_the_server(self, editor_page):
        editor_page.fill("#field-title", "Attention is all you need")
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.wait_for_function(
            "(document.querySelector('[data-literature-entry]') || {}).innerText"
            " && document.querySelector('[data-literature-entry]')"
            ".innerText.includes('Vaswani')"
        )

    def test_an_empty_draft_shows_what_the_server_draws_for_it(self, editor_page):
        editor_page.wait_for_function(
            "(document.querySelector('[data-literature-entry]') || {}).innerText"
        )
        expect(editor_page.locator("[data-literature-empty]")).to_be_hidden()
        assert not editor_page.locator("[data-literature-copy-entry]").count()

    def test_the_hint_to_fill_it_in_shows_when_the_server_cannot_draw_it(
        self, signed_in, live_server
    ):
        signed_in.route(
            f"**{reverse('literature:item-citation-draft')}",
            lambda route: route.fulfill(
                json={"style": "apa", "html": "", "text": "", "drawn": False}
            ),
        )
        signed_in.goto(f"{live_server.url}{reverse(ADD)}?type=book")
        signed_in.wait_for_selector("[data-literature-empty]", state="visible")

    def test_the_bar_is_hidden_until_the_form_is_shown(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.wait_for_selector("[data-editor-start]", state="visible")
        expect(signed_in.locator("[data-literature-preview-bar]")).to_be_hidden()
        signed_in.click('[data-editor-type="book"]')
        expect(signed_in.locator("[data-literature-preview-bar]")).to_be_visible()

    def test_whether_the_bar_is_open_is_remembered_across_reloads(self, editor_page):
        body = editor_page.locator("#literature-preview-body")
        open_before = body.is_visible()
        editor_page.click("[data-literature-toggle]")
        if open_before:
            expect(body).to_be_hidden()
        else:
            expect(body).to_be_visible()
        editor_page.reload()
        editor_page.wait_for_selector("[data-editor-form]", state="visible")
        body = editor_page.locator("#literature-preview-body")
        if open_before:
            expect(body).to_be_hidden()
        else:
            expect(body).to_be_visible()


@in_browser
class TestBrowserSaving:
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
        key = browser_state(editor_page)["contributors"][1]["key"]
        editor_page.wait_for_function(
            "key => document.activeElement.id === `contributor-${key}-literal`",
            arg=key,
        )
        assert browser_state(editor_page)["contributors"][1]["family"] == "Vaswani"

    def test_a_problem_in_a_part_of_a_name_is_shown_on_that_names_row(
        self, editor_page
    ):
        editor_page.fill(f"{ROW} {FAMILY}", "Vaswani")
        editor_page.evaluate(
            """() => {
                const root = document.querySelector("[data-literature-editor]");
                const row = Alpine.$data(root).state.contributors[0];
                row.given = "x".repeat(300);
                row.suffix = "y".repeat(60);
            }"""
        )
        editor_page.click("[data-editor-save]")
        row = editor_page.locator(ROW).first
        row.locator("[data-editor-details-problem]").wait_for(state="visible")
        expect(row.locator("[data-editor-given][aria-invalid=true]")).to_have_count(1)

    def test_leaving_with_unsaved_changes_asks_first(self, editor_page):
        editor_page.fill("#field-title", "A title")
        prevented = editor_page.evaluate(
            "(() => { const e = new Event('beforeunload', { cancelable: true });"
            " window.dispatchEvent(e); return e.defaultPrevented; })()"
        )
        assert prevented


@in_browser
class TestBrowserWhatTheEditPageShows:
    def test_a_field_outside_the_types_own_groups_is_drawn_when_it_holds_a_value(
        self, signed_in, live_server
    ):
        # A book has no reviewed work, so the field is drawn only for one holding one.
        empty = ItemFactory(type=ItemType.BOOK, reviewed_title="")
        open_editor(signed_in, live_server, empty)
        expect(signed_in.locator("#field-reviewed_title")).to_have_count(0)
        held = ItemFactory(type=ItemType.BOOK, reviewed_title="A reviewed work")
        open_editor(signed_in, live_server, held)
        expect(signed_in.locator("#field-reviewed_title")).to_have_count(1)

    def test_a_date_slot_the_type_does_not_lead_with_is_drawn_when_it_holds_a_date(
        self, signed_in, live_server
    ):
        slot = DateType.EVENT_DATE
        empty = ItemFactory(type=ItemType.BOOK)
        open_editor(signed_in, live_server, empty)
        expect(signed_in.locator(f'[data-editor-date="{slot}"]')).to_be_hidden()
        held = ItemFactory(type=ItemType.BOOK)
        ItemDateFactory(item=held, date_type=slot, begin="2001-05")
        open_editor(signed_in, live_server, held)
        expect(signed_in.locator(f'[data-editor-date="{slot}"]')).to_be_visible()

    def test_a_problem_in_a_folded_field_opens_more_details_to_show_it(
        self, signed_in, live_server
    ):
        item = ItemFactory(type=ItemType.BOOK)
        open_editor(signed_in, live_server, item)
        expect(signed_in.locator("#more-body")).to_be_hidden()
        signed_in.evaluate(
            """() => {
                const root = document.querySelector("[data-literature-editor]");
                Alpine.$data(root).state.fields.volume = "9".repeat(600);
            }"""
        )
        signed_in.click("[data-editor-save]")
        signed_in.wait_for_selector("#field-volume", state="visible")
        expect(signed_in.locator("#more-body")).to_be_visible()

    def test_a_problem_in_a_folded_date_slot_draws_the_slot_and_links_to_it(
        self, signed_in, live_server
    ):
        slot = DateType.SUBMITTED
        item = ItemFactory(type=ItemType.BOOK)
        open_editor(signed_in, live_server, item)
        field = signed_in.locator(f'[data-editor-date="{slot}"]')
        expect(field).to_be_hidden()
        signed_in.evaluate(
            """(slot) => {
                const root = document.querySelector("[data-literature-editor]");
                Alpine.$data(root).state.dates[slot] = {
                    begin: "20x4", end: "", text: ""
                };
            }""",
            slot,
        )
        signed_in.click("[data-editor-save]")
        expect(field).to_be_visible()
        signed_in.click("[data-editor-problems] button")
        expect(field).to_be_focused()

    def test_a_problem_with_no_row_is_listed_by_its_message_alone(
        self, signed_in, live_server
    ):
        open_editor(signed_in, live_server, ItemFactory(type=ItemType.BOOK))
        labels = signed_in.evaluate(
            """() => {
                const root = document.querySelector("[data-literature-editor]");
                const state = Alpine.$data(root);
                state.errors = {
                    contributors: "Too many.",
                    identifiers: "Too many.",
                    dates: "Not a date.",
                    citation_key_auto: "Not a flag.",
                };
                return state.errorList.map((problem) => problem.label);
            }"""
        )
        assert labels == ["", "", "", ""]

    def test_changing_the_type_and_saving_keeps_values_the_new_type_does_not_use(
        self, signed_in, live_server
    ):
        item = ItemFactory(type=ItemType.BOOK, reviewed_title="A reviewed work")
        open_editor(signed_in, live_server, item)
        signed_in.select_option("#field-type", ItemType.ARTICLE_JOURNAL)
        signed_in.click("[data-editor-save]")
        signed_in.wait_for_url(f"**{item.get_absolute_url()}", wait_until="commit")
        item.refresh_from_db()
        assert item.type == ItemType.ARTICLE_JOURNAL
        assert item.reviewed_title == "A reviewed work"


@in_browser
class TestBrowserLinkedAnchors:
    @pytest.mark.parametrize(
        "fragment", ["contributors-notarole", "identifier-notakind", "%E0%A4%A"]
    )
    def test_a_fragment_that_names_nothing_the_page_holds_adds_nothing(
        self, signed_in, live_server, fragment
    ):
        item = ItemFactory(type=ItemType.BOOK)
        errors = []
        signed_in.on("pageerror", lambda error: errors.append(str(error)))
        base = reverse("literature:item-update", args=[item.pk])
        signed_in.goto(f"{live_server.url}{base}#{fragment}")
        signed_in.wait_for_selector("[data-editor-form]", state="visible")
        state = browser_state(signed_in)
        assert (state["contributors"], state["identifiers"], errors) == ([], [], [])

    def test_a_fragment_that_names_a_role_adds_a_row_for_it(
        self, signed_in, live_server
    ):
        item = ItemFactory(type=ItemType.BOOK)
        base = reverse("literature:item-update", args=[item.pk])
        signed_in.goto(f"{live_server.url}{base}#contributors-editor")
        signed_in.wait_for_selector("[data-editor-form]", state="visible")
        roles = [row["role"] for row in browser_state(signed_in)["contributors"]]
        assert roles == ["editor"]


@in_browser
class TestBrowserLoad:
    def test_load_replaces_the_whole_state_and_marks_it_unsaved(self, editor_page):
        editor_page.fill("#field-title", "Typed by hand")
        replaced = editor_page.evaluate(
            """() => {
                const root = document.querySelector("[data-literature-editor]");
                const data = Alpine.$data(root);
                const next = JSON.parse(JSON.stringify(data.state));
                next.fields = { title: "Found elsewhere" };
                data.load(next, "A note");
                return [data.state.fields.title, data.dirty];
            }"""
        )
        assert replaced == ["Found elsewhere", True]
        expect(editor_page.locator("[data-editor-source]")).to_have_text("A note")


FIND_ANSWERS = json.loads(
    (Path(__file__).parents[1] / "data/lookup/find_answers.json").read_text()
)
RESULT = "[data-find-result]"


class FindRoutes:
    """Answers the lookup routes from recorded JSON, holding a lookup back on demand.

    Attributes:
        lookups: The text of each lookup asked, in order.
        added: The title of each reference posted to the add page, in order.
        held: Routes of lookups waiting to be answered, by text.
    """

    def __init__(self, page, split):
        self.lookups = []
        self.added = []
        self.held = {}
        self.hold_texts = set()
        self.split = FIND_ANSWERS["splits"][split]
        page.route(f"**{reverse('literature:item-lookup-split')}", self.answer_split)
        page.route(f"**{reverse('literature:item-lookup')}", self.answer_lookup)
        page.on("request", self.note_add)

    def answer_split(self, route):
        route.fulfill(json=self.split)

    def answer_lookup(self, route):
        text = route.request.post_data_json["text"]
        self.lookups.append(text)
        if text in self.hold_texts:
            self.held[text] = route
        else:
            route.fulfill(json=FIND_ANSWERS["lookups"][text])

    def note_add(self, request):
        if request.method == "POST" and request.url.endswith(reverse(ADD)):
            self.added.append(request.post_data_json["state"]["fields"]["title"])

    def release(self, text):
        """Answer a held lookup."""
        self.held.pop(text).fulfill(json=FIND_ANSWERS["lookups"][text])


def find(page, text):
    """Type *text* into the find box and press Find."""
    page.fill("[data-find-input]", text)
    page.click("[data-find-submit]")


@in_browser
class TestBrowserFindBox:
    @pytest.fixture
    def add_page(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.wait_for_selector("[data-find-box]", state="visible")
        return signed_in

    def test_add_all_posts_only_the_results_with_no_warning(self, add_page):
        routes = FindRoutes(add_page, "three")
        find(add_page, "10.1000/alpha\n10.1000/beta\n10.1000/gamma")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(3)
        expect(add_page.locator("[data-find-add-all]")).to_contain_text("2")
        add_page.click("[data-find-add-all]")
        expect(add_page.locator(f"{RESULT}[data-status=added]")).to_have_count(2)
        assert routes.added == ["Gamma rays", "Alpha waves"]
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(1)
        assert Item.objects.count() == 2

    def test_add_all_stops_at_the_first_refused_add(self, add_page):
        routes = FindRoutes(add_page, "three")
        add_page.route(
            f"**{reverse(ADD)}",
            lambda route: route.fulfill(
                json={"ok": False, "errors": {"title": ["Refused"]}}
            ),
        )
        find(add_page, "10.1000/alpha\n10.1000/beta\n10.1000/gamma")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(3)
        add_page.click("[data-find-add-all]")
        add_page.wait_for_selector("[data-editor-form]", state="visible")
        assert routes.added == ["Gamma rays"]
        assert Item.objects.count() == 0

    def test_an_entry_shows_looking_up_until_its_answer_while_the_others_carry_on(
        self, add_page
    ):
        routes = FindRoutes(add_page, "two")
        routes.hold_texts.add("10.1000/alpha")
        find(add_page, "10.1000/alpha\n10.1000/gamma")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(1)
        expect(add_page.locator(f"{RESULT}[data-status=looking]")).to_have_count(1)
        routes.release("10.1000/alpha")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(2)

    def test_a_line_pasted_again_is_still_one_entry(self, add_page):
        routes = FindRoutes(add_page, "alpha")
        find(add_page, "10.1000/alpha")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(1)
        expect(add_page.locator("[data-find-input]")).to_have_value("")
        find(add_page, "10.1000/alpha")
        expect(add_page.locator(RESULT)).to_have_count(1)
        assert routes.lookups == ["10.1000/alpha"]

    def test_the_last_line_typed_is_listed_first(self, add_page):
        FindRoutes(add_page, "three")
        find(add_page, "10.1000/alpha\n10.1000/beta\n10.1000/gamma")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(3)
        citations = add_page.locator(f"{RESULT} [data-find-citation]")
        assert [
            text.split(".")[-2].strip() for text in citations.all_inner_texts()
        ] == [
            "Gamma rays",
            "Beta decay",
            "Alpha waves",
        ]

    def test_a_looking_up_card_shows_the_line_as_it_was_typed(self, add_page):
        routes = FindRoutes(add_page, "alpha")
        routes.hold_texts.add("10.1000/alpha")
        add_page.route(
            f"**{reverse('literature:item-lookup-split')}",
            lambda route: route.fulfill(
                json={
                    "items": [
                        {
                            "kind": "doi",
                            "label": "DOI",
                            "text": "10.1000/alpha",
                            "typed": "https://doi.org/10.1000/alpha",
                        }
                    ]
                }
            ),
        )
        find(add_page, "https://doi.org/10.1000/alpha")
        card = add_page.locator(f"{RESULT}[data-status=looking]")
        expect(card).to_contain_text("https://doi.org/10.1000/alpha")
        routes.release("10.1000/alpha")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(1)

    def test_an_example_fills_the_box_and_finds_it(self, add_page):
        split = reverse("literature:item-lookup-split")
        add_page.route(f"**{split}", lambda route: None)
        with add_page.expect_request(f"**{split}") as asked:
            add_page.locator("[data-find-example]").nth(1).click()
        assert asked.value.post_data_json["text"] == "978-0-262-03384-8"
        expect(add_page.locator("[data-find-input]")).to_have_value("978-0-262-03384-8")

    def test_removing_a_result_leaves_the_window_where_it_was(self, add_page):
        FindRoutes(add_page, "three")
        add_page.set_viewport_size({"width": 1400, "height": 500})
        find(add_page, "10.1000/alpha\n10.1000/beta\n10.1000/gamma")
        expect(add_page.locator(f"{RESULT}[data-status=found]")).to_have_count(3)
        add_page.evaluate("window.scrollTo(0, 300)")
        before = add_page.evaluate("window.scrollY")
        assert before > 0
        add_page.locator("[data-find-remove]").nth(1).click()
        expect(add_page.locator(RESULT)).to_have_count(2)
        assert add_page.evaluate("window.scrollY") == before

    def test_adding_a_result_in_place_leaves_no_message_for_the_next_page(
        self, add_page, live_server
    ):
        FindRoutes(add_page, "alpha")
        find(add_page, "10.1000/alpha")
        add_page.click("[data-find-quick-add]")
        expect(add_page.locator(f"{RESULT}[data-status=added]")).to_have_count(1)
        assert Item.objects.count() == 1
        add_page.goto(f"{live_server.url}{Item.objects.get().get_absolute_url()}")
        expect(add_page.locator("#mvp-messages .alert")).to_have_count(0)

    def test_a_failed_lookup_says_why_and_can_be_removed(self, add_page):
        FindRoutes(add_page, "missing")
        find(add_page, "10.1000/missing")
        expect(add_page.locator("[data-find-failure]")).to_have_text(
            FIND_ANSWERS["lookups"]["10.1000/missing"]["results"][0]["message"]
        )
        add_page.click("[data-find-remove]")
        expect(add_page.locator(RESULT)).to_have_count(0)

    def test_a_refused_add_opens_the_editor_with_the_error_at_its_field(self, add_page):
        FindRoutes(add_page, "long")
        find(add_page, "10.1000/long")
        add_page.click("[data-find-quick-add]")
        add_page.wait_for_selector("[data-editor-form]", state="visible")
        add_page.wait_for_selector("#field-volume", state="visible")
        expect(add_page.locator("#field-volume[aria-invalid=true]")).to_have_count(1)
        assert browser_state(add_page)["fields"]["title"] == "Long volume"
        assert Item.objects.count() == 0

    def test_check_and_edit_first_opens_the_editor_filled_in(self, add_page):
        FindRoutes(add_page, "alpha")
        find(add_page, "10.1000/alpha")
        add_page.click("[data-find-review]")
        add_page.wait_for_selector("[data-editor-form]", state="visible")
        assert browser_state(add_page)["fields"]["title"] == "Alpha waves"
        expect(add_page.locator("[data-editor-source]")).to_be_visible()

    def test_the_note_over_the_form_sets_the_source_in_strong_type(self, add_page):
        FindRoutes(add_page, "alpha")
        find(add_page, "10.1000/alpha")
        add_page.click("[data-find-review]")
        add_page.wait_for_selector("[data-editor-form]", state="visible")
        source = add_page.locator("[data-editor-source] strong")
        expect(source).to_have_text("Crossref")
        assert (
            add_page.locator("[data-editor-source]")
            .inner_text()
            .endswith("Check it over, then save.")
        )

    def answer_alpha_with(self, page, **changes):
        """Answer the lookup of the first recorded DOI with its record changed."""
        answer = copy.deepcopy(FIND_ANSWERS["lookups"]["10.1000/alpha"])
        answer["results"][0].update(changes)
        page.route(
            f"**{reverse('literature:item-lookup')}",
            lambda route: route.fulfill(json=answer),
        )
        return answer["results"][0]

    def test_a_result_the_catalogue_may_hold_is_added_by_its_own_button(self, add_page):
        routes = FindRoutes(add_page, "alpha")
        held = ItemFactory(title="Alpha waves")
        result = self.answer_alpha_with(
            add_page,
            duplicates=[{"title": held.title, "year": "2019", "url": "/held/"}],
        )
        posts = []
        add_page.on(
            "request",
            lambda request: (
                posts.append(request.post_data_json)
                if request.method == "POST" and request.url.endswith(reverse(ADD))
                else None
            ),
        )
        find(add_page, "10.1000/alpha")
        expect(add_page.locator("[data-find-duplicate]")).to_be_visible()
        add_page.click("[data-find-quick-add]")
        expect(add_page.locator(f"{RESULT}[data-status=added]")).to_have_count(1)
        assert routes.added == ["Alpha waves"]
        assert len(posts) == 1
        assert posts[0]["quick"] is True
        assert posts[0]["state"] == result["state"]
        assert Item.objects.filter(title="Alpha waves").count() == 2

    def test_a_found_result_shows_its_source_and_type_as_text(self, add_page):
        FindRoutes(add_page, "alpha")
        self.answer_alpha_with(
            add_page, source="<i>Cross</i>ref", type_label="<u>Journal</u> article"
        )
        find(add_page, "10.1000/alpha")
        card = add_page.locator(f"{RESULT}[data-status=found]")
        expect(card.locator(".badge")).to_have_text("<u>Journal</u> article")
        expect(card).to_contain_text("<i>Cross</i>ref")
        assert card.locator("u").count() == 0
        source = card.locator("span", has_text="<i>Cross</i>ref").last
        assert source.locator("*").count() == 0


REFILL_ANSWERS = json.loads(
    (Path(__file__).parents[1] / "data/lookup/refill_answers.json").read_text()
)
REFILL_BUTTON = "[data-editor-refill]"
REFILL_DIALOG = "[data-editor-refill-dialog]"
REFILL_ROW = "[data-editor-refill-row]"
REFILL_APPLY = "[data-editor-refill-apply]"


class RefillRoute:
    """Answers the refill route from a recorded answer and notes every post made.

    Attributes:
        asked: The state each refill request carried, in order.
        saved: The address of each post to the add or edit page.
    """

    def __init__(self, page, answer, saving):
        self.asked = []
        self.saved = []
        self.saving = saving
        self.answer = REFILL_ANSWERS[answer]
        page.route(f"**{reverse('literature:item-lookup-refill')}", self.respond)
        page.on("request", self.note_save)

    def respond(self, route):
        self.asked.append(route.request.post_data_json["state"])
        route.fulfill(json=self.answer)

    def note_save(self, request):
        if request.method == "POST" and request.url.endswith(self.saving):
            self.saved.append(request.url)


@pytest.fixture
def refill_item():
    """Return a saved book with a DOI, an author and an editor."""
    item = ItemFactory(type=ItemType.BOOK, title="Old title", volume="")
    ItemIdentifierFactory(item=item, type="DOI", value="10.1234/test")
    ItemNameFactory(
        item=item,
        role=NameRole.AUTHOR,
        name=NameFactory(family="Doe", given="Jane"),
    )
    ItemNameFactory(
        item=item,
        role=NameRole.EDITOR,
        name=NameFactory(family="Roe", given="Rick"),
    )
    return item


def refill(page, answer, item):
    """Route the refill answer for *item*'s page and press the button."""
    saving = (reverse(ADD), reverse("literature:item-update", args=[item.pk]))
    route = RefillRoute(page, answer, saving)
    page.click(REFILL_BUTTON)
    return route


@in_browser
class TestBrowserRefill:
    @pytest.fixture
    def edit_page(self, signed_in, live_server, refill_item):
        open_editor(signed_in, live_server, refill_item)
        return signed_in

    def test_the_button_shows_and_hides_as_the_doi_becomes_valid_and_invalid(
        self, edit_page, refill_item
    ):
        expect(edit_page.locator(REFILL_BUTTON)).to_be_visible()
        edit_page.fill('[data-editor-identifiers] input[type="text"]', "not a doi")
        expect(edit_page.locator(REFILL_BUTTON)).to_be_hidden()
        edit_page.fill('[data-editor-identifiers] input[type="text"]', "10.5555/ok")
        expect(edit_page.locator(REFILL_BUTTON)).to_be_visible()

    def test_the_button_is_not_offered_while_the_form_holds_no_doi(
        self, signed_in, live_server
    ):
        open_editor(signed_in, live_server, ItemFactory(title="No DOI"))
        expect(signed_in.locator(REFILL_BUTTON)).to_be_hidden()

    def test_the_button_is_not_offered_for_an_identifier_that_is_not_a_doi(
        self, signed_in, live_server
    ):
        item = ItemFactory(title="ISSN only")
        ItemIdentifierFactory(item=item, type="ISSN", value="0028-0836")
        open_editor(signed_in, live_server, item)
        expect(signed_in.locator(REFILL_BUTTON)).to_be_hidden()

    def test_the_form_is_sent_as_it_stands_to_the_refill_route(
        self, edit_page, refill_item
    ):
        edit_page.fill("#field-title", "Typed here")
        route = refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_ROW)).to_have_count(6)
        assert route.asked[0]["fields"]["title"] == "Typed here"

    def test_rows_come_ticked_as_the_server_gave_them(self, edit_page, refill_item):
        refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_ROW)).to_have_count(6)
        ticked = edit_page.locator(f"{REFILL_ROW} input[type=checkbox]:checked")
        expect(ticked).to_have_count(3)
        expect(edit_page.locator(REFILL_APPLY)).to_be_enabled()

    def test_applying_fills_the_ticked_rows_only_and_posts_nothing(
        self, edit_page, refill_item
    ):
        route = refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_ROW)).to_have_count(6)
        edit_page.click(REFILL_APPLY)
        expect(edit_page.locator(REFILL_DIALOG)).not_to_have_attribute("open", "")
        state = browser_state(edit_page)
        assert state["fields"]["volume"] == "12"
        assert state["dates"]["issued"]["begin"] == "2020-05"
        assert [(i["type"], i["value"]) for i in state["identifiers"]] == [
            ("DOI", "10.1234/test"),
            ("ISSN", "0028-0836"),
        ]
        assert (state["type"], state["fields"]["title"]) == ("book", "Old title")
        assert families(edit_page) == ["Doe", "Roe"]
        assert route.saved == []
        assert edit_page.evaluate(
            "Alpine.$data(document.querySelector('[data-literature-editor]')).dirty"
        )

    def test_applying_a_role_replaces_that_roles_rows_and_keeps_the_others(
        self, edit_page, refill_item
    ):
        route = refill(edit_page, "differences", refill_item)
        edit_page.locator(f"{REFILL_ROW} input[type=checkbox]").nth(5).check()
        edit_page.click(REFILL_APPLY)
        assert families(edit_page) == ["Smith", "Lee", "Roe"]
        rows = browser_state(edit_page)["contributors"]
        assert [row["id"] for row in rows[:2]] == [None, None]
        assert route.saved == []

    def test_a_held_identifier_is_replaced_and_a_stored_id_is_not_kept(
        self, edit_page, refill_item
    ):
        refill(edit_page, "replaces", refill_item)
        edit_page.click(REFILL_APPLY)
        state = browser_state(edit_page)
        assert [(i["type"], i["value"]) for i in state["identifiers"]] == [
            ("DOI", "10.1234/other")
        ]
        assert [row["id"] for row in state["contributors"][:1]] == [None]

    def test_a_ticked_conflict_replaces_the_forms_value(self, edit_page, refill_item):
        refill(edit_page, "differences", refill_item)
        edit_page.locator(f"{REFILL_ROW} input[type=checkbox]").nth(0).check()
        edit_page.locator(f"{REFILL_ROW} input[type=checkbox]").nth(1).check()
        edit_page.click(REFILL_APPLY)
        state = browser_state(edit_page)
        assert (state["type"], state["fields"]["title"]) == (
            "article-journal",
            "New title",
        )

    def test_everything_matching_shows_no_apply(self, edit_page, refill_item):
        refill(edit_page, "matches", refill_item)
        expect(edit_page.locator("[data-editor-refill-matches]")).to_be_visible()
        expect(edit_page.locator(REFILL_APPLY)).to_be_hidden()
        expect(edit_page.locator(REFILL_ROW)).to_have_count(0)

    def test_a_failure_says_why_and_leaves_the_form_unchanged(
        self, edit_page, refill_item
    ):
        before = browser_state(edit_page)
        refill(edit_page, "failure", refill_item)
        expect(edit_page.locator("[data-editor-refill-message]")).to_have_text(
            REFILL_ANSWERS["failure"]["message"]
        )
        expect(edit_page.locator(REFILL_APPLY)).to_be_hidden()
        assert browser_state(edit_page) == before

    def test_escape_closes_the_dialog(self, edit_page, refill_item):
        refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_DIALOG)).to_have_attribute("open", "")
        edit_page.keyboard.press("Escape")
        expect(edit_page.locator(REFILL_DIALOG)).not_to_have_attribute("open", "")

    def test_the_dialog_is_named_after_the_check(self, edit_page, refill_item):
        refill(edit_page, "differences", refill_item)
        expect(
            edit_page.get_by_role("dialog", name="Check against the DOI")
        ).to_be_visible()

    def test_the_rows_are_one_list_without_group_headings(self, edit_page, refill_item):
        refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_ROW)).to_have_count(6)
        expect(edit_page.locator(f"{REFILL_DIALOG} h4")).to_have_count(0)
        expect(edit_page.locator(f"{REFILL_DIALOG} ul")).to_have_count(1)

    @pytest.mark.parametrize("size", [(390, 844), (1280, 800)])
    def test_close_and_apply_stay_outside_the_list_that_scrolls(
        self, edit_page, refill_item, size
    ):
        edit_page.set_viewport_size({"width": size[0], "height": size[1]})
        refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_ROW)).to_have_count(6)
        outside = edit_page.evaluate(
            """() => {
                const list = document.querySelector('[data-editor-refill-rows]');
                const buttons = document.querySelectorAll(
                    '[data-editor-refill-dialog] .modal-action button');
                return buttons.length === 2 &&
                    [...buttons].every(button => !list.contains(button));
            }"""
        )
        assert outside

    def test_opening_and_closing_leave_the_window_where_it_was(
        self, edit_page, refill_item
    ):
        edit_page.set_viewport_size({"width": 1280, "height": 500})
        edit_page.evaluate("window.scrollTo(0, 120)")
        before = edit_page.evaluate("window.scrollY")
        assert before > 0
        RefillRoute(edit_page, "differences", ())
        edit_page.evaluate(
            """() => {
                const button = document.querySelector('[data-editor-refill]');
                button.focus({ preventScroll: true });
                button.click();
            }"""
        )
        expect(edit_page.locator(REFILL_ROW)).to_have_count(6)
        assert edit_page.evaluate("window.scrollY") == before
        edit_page.keyboard.press("Escape")
        expect(edit_page.locator(REFILL_DIALOG)).not_to_have_attribute("open", "")
        assert edit_page.evaluate("window.scrollY") == before
        assert edit_page.evaluate(
            "document.activeElement.matches('[data-editor-refill]')"
        )

    @pytest.mark.parametrize(
        ("answer", "line"),
        [
            ("differences", "3 changes applied. Save to keep them."),
        ],
    )
    def test_the_line_after_applying_has_the_count(
        self, edit_page, refill_item, answer, line
    ):
        refill(edit_page, answer, refill_item)
        edit_page.click(REFILL_APPLY)
        expect(edit_page.get_by_text(line)).to_be_visible()

    def test_focus_moves_into_the_dialog(self, edit_page, refill_item):
        refill(edit_page, "differences", refill_item)
        expect(edit_page.locator(REFILL_DIALOG)).to_have_attribute("open", "")
        assert edit_page.evaluate(
            "document.activeElement.closest('[data-editor-refill-dialog]') !== null"
        )


def open_new(page, live_server, item_type):
    """Open the add page on the form for a new reference of *item_type*."""
    page.goto(f"{live_server.url}{reverse(ADD)}?type={item_type}")
    page.wait_for_selector("[data-editor-form]", state="visible")


@in_browser
class TestBrowserStartOver:
    @staticmethod
    def record_dialogs(page):
        seen = []

        def accept(dialog):
            seen.append(dialog.type)
            dialog.accept()

        page.on("dialog", accept)
        return seen

    def test_with_only_a_type_chosen_it_asks_nothing(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.click('[data-editor-type="book"]')
        seen = self.record_dialogs(signed_in)
        signed_in.click("[data-editor-start-over]")
        expect(signed_in.locator("[data-editor-start]")).to_be_visible()
        assert seen == []

    def test_after_typing_it_asks_once(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.click('[data-editor-type="book"]')
        signed_in.fill("#field-title", "A title")
        seen = self.record_dialogs(signed_in)
        signed_in.click("[data-editor-start-over]")
        expect(signed_in.locator("[data-editor-start]")).to_be_visible()
        assert seen == ["confirm"]

    def test_declining_the_question_keeps_the_form(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse(ADD)}")
        signed_in.click('[data-editor-type="book"]')
        signed_in.fill("#field-title", "A title")
        signed_in.on("dialog", lambda dialog: dialog.dismiss())
        signed_in.click("[data-editor-start-over]", no_wait_after=True)
        expect(signed_in.locator("[data-editor-form]")).to_be_visible()
        assert signed_in.input_value("#field-title") == "A title"


@in_browser
class TestBrowserMoreDetails:
    def test_a_field_other_types_use_is_offered_only_with_the_toggle_on(
        self, signed_in, live_server
    ):
        open_new(signed_in, live_server, "article-journal")
        signed_in.click("#sec-more > button")
        expect(signed_in.locator("#field-dimensions")).to_have_count(0)
        signed_in.check("[data-editor-show-all]")
        expect(signed_in.locator("#field-dimensions")).to_have_count(1)
        signed_in.uncheck("[data-editor-show-all]")
        expect(signed_in.locator("#field-dimensions")).to_have_count(0)

    def test_the_count_follows_the_fields_filled_in_under_more_details(
        self, signed_in, live_server
    ):
        open_new(signed_in, live_server, "article-journal")
        signed_in.click("#sec-more > button")
        signed_in.check("[data-editor-show-all]")
        badge = "#sec-more > button .badge"
        expect(signed_in.locator(badge)).to_be_hidden()
        signed_in.fill("#field-dimensions", "12 cm")
        expect(signed_in.locator(badge)).to_contain_text("1")
        signed_in.fill("#field-scale", "1:50")
        expect(signed_in.locator(badge)).to_contain_text("2")
        signed_in.fill("#field-dimensions", "")
        expect(signed_in.locator(badge)).to_contain_text("1")


@in_browser
class TestBrowserSections:
    def test_a_section_is_ticked_in_the_rail_once_it_holds_a_value(self, editor_page):
        editor_page.set_viewport_size({"width": 1280, "height": 700})
        tick = '[data-editor-rail] a[href="#sec-what"] .text-success'
        # The tick's icon is a font glyph with no size without the font, so the
        # check is on whether the element is shown at all, not on its box.
        expect(editor_page.locator(tick)).to_have_css("display", "none")
        editor_page.fill("#field-title", "A title")
        expect(editor_page.locator(tick)).not_to_have_css("display", "none")
        editor_page.fill("#field-title", "")
        expect(editor_page.locator(tick)).to_have_css("display", "none")

    def test_a_rail_link_scrolls_to_its_section(self, editor_page):
        editor_page.set_viewport_size({"width": 1280, "height": 600})
        editor_page.click('[data-editor-rail] a[href="#sec-abstract"]')
        editor_page.wait_for_function(
            """() => {
                const top = document.getElementById("sec-abstract")
                    .getBoundingClientRect().top;
                return top >= 0 && top < 300;
            }"""
        )

    def test_the_rail_link_to_more_details_opens_it(self, editor_page):
        editor_page.set_viewport_size({"width": 1280, "height": 700})
        expect(editor_page.locator("#more-body")).to_be_hidden()
        editor_page.click('[data-editor-rail] a[href="#sec-more"]')
        expect(editor_page.locator("#more-body")).to_be_visible()


@in_browser
class TestBrowserDragging:
    def add_editor(self, page):
        page.click('[data-editor-add-role="editor"]')
        page.locator(f"{ROW} {FAMILY}").nth(2).fill("Parmar")

    def test_an_author_dragged_onto_another_author_swaps_places(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        self.add_editor(editor_page)
        rows = editor_page.locator(ROW)
        rows.nth(0).locator("[data-handle]").drag_to(rows.nth(1))
        assert families(editor_page) == ["Shazeer", "Vaswani", "Parmar"]

    def test_an_author_dragged_onto_an_editor_moves_nothing(self, editor_page):
        paste(editor_page, FAMILY, "Vaswani, Ashish; Shazeer, Noam")
        self.add_editor(editor_page)
        rows = editor_page.locator(ROW)
        rows.nth(0).locator("[data-handle]").drag_to(rows.nth(2))
        state = browser_state(editor_page)["contributors"]
        assert [(row["family"], row["role"]) for row in state] == [
            ("Vaswani", "author"),
            ("Shazeer", "author"),
            ("Parmar", "editor"),
        ]


@in_browser
class TestBrowserPastingNames:
    @pytest.mark.parametrize("count", [2, 3, 5])
    def test_pasting_a_list_announces_how_many_names_were_added(
        self, editor_page, count
    ):
        names = "; ".join(f"Family{n}, Given{n}" for n in range(count))
        paste(editor_page, FAMILY, names)
        announced = editor_page.locator("[data-literature-toasts]")
        expect(announced).to_contain_text(str(count))

    def test_the_dialog_lists_the_names_before_adding_and_leaves_no_empty_row(
        self, editor_page
    ):
        editor_page.click("[data-editor-open-paste]")
        editor_page.fill(
            "[data-editor-paste-area]",
            "Vaswani, Ashish; Shazeer, Noam; Parmar, Niki",
        )
        listed = editor_page.locator("[data-editor-paste-preview] li")
        expect(listed).to_have_count(3)
        assert "Vaswani" in listed.nth(0).inner_text()
        assert families(editor_page) == [""]
        editor_page.click("[data-editor-paste-apply]")
        assert families(editor_page) == ["Vaswani", "Shazeer", "Parmar"]
        expect(editor_page.locator("[data-literature-toasts]")).to_contain_text("3")


@in_browser
class TestBrowserToday:
    def test_today_fills_in_the_accessed_date(self, signed_in, live_server):
        open_new(signed_in, live_server, "webpage")
        signed_in.click('[data-editor-add-identifier="URL"]')
        signed_in.keyboard.type("https://example.org/page")
        signed_in.click("#sec-find [x-on\\:click=\"today('accessed')\"]")
        today = signed_in.evaluate(
            """() => {
                const now = new Date();
                const pad = (n) => String(n).padStart(2, "0");
                return now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-"
                    + pad(now.getDate());
            }"""
        )
        assert browser_state(signed_in)["dates"]["accessed"]["begin"] == today
        assert signed_in.input_value("#date-accessed") != ""


@in_browser
class TestBrowserKeywordCasing:
    def test_a_keyword_already_there_in_other_casing_is_not_added_twice(
        self, editor_page
    ):
        editor_page.fill("#keyword-input", "Deep")
        editor_page.press("#keyword-input", "Enter")
        editor_page.fill("#keyword-input", "deep")
        editor_page.press("#keyword-input", "Enter")
        assert browser_state(editor_page)["fields"]["keyword"] == "Deep"


@in_browser
class TestBrowserLinkedFields:
    def follow(self, page, live_server, item, fragment):
        base = reverse("literature:item-update", args=[item.pk])
        page.goto(f"{live_server.url}{base}#{fragment}")
        page.wait_for_selector("[data-editor-form]", state="visible")

    def test_a_link_to_a_field_kept_under_more_details_opens_and_focuses_it(
        self, signed_in, live_server
    ):
        item = ItemFactory(type=ItemType.WEBPAGE)
        self.follow(signed_in, live_server, item, "field-page")
        expect(signed_in.locator("#more-body")).to_be_visible()
        expect(signed_in.locator("#field-page")).to_be_focused()

    def test_a_link_to_the_accessed_date_opens_and_focuses_it(
        self, signed_in, live_server
    ):
        item = ItemFactory(type=ItemType.BOOK)
        self.follow(signed_in, live_server, item, "date-accessed")
        expect(signed_in.locator("#date-accessed")).to_be_focused()

    def test_a_link_to_an_identifier_the_reference_lacks_adds_a_row_for_it(
        self, signed_in, live_server
    ):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        self.follow(signed_in, live_server, item, "identifier-DOI")
        identifiers = browser_state(signed_in)["identifiers"]
        assert [row["type"] for row in identifiers] == ["DOI"]
        expect(
            signed_in.locator("#sec-find [data-editor-identifiers] input")
        ).to_be_focused()
