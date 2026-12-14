"""Tests for ``literature/ui/editor.py``."""

import json

import pytest
from django.core.exceptions import ValidationError

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.models import Item, ItemName, Name
from literature.ui import kinds
from literature.ui.editor import EditorConfig, EditorState, csl_state
from literature.ui.fieldgroups import COMMON_TYPES, FieldLabels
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
        assert config["identifierTypes"] == list(IdentifierType.values)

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
    def test_reads_an_object_already_parsed(self):
        state = EditorState.from_value({"type": "book"})
        assert state["type"] == "book"

    @pytest.mark.parametrize("value", [None, [1], "text", 3])
    def test_a_value_that_is_not_an_object_reads_as_an_empty_state(self, value):
        assert EditorState.from_value(value) == EditorState.from_value({})
