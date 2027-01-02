"""Tests for ``literature/converters.py``."""

import json
import logging
import os

import pytest
from django.core.exceptions import ValidationError
from partial_dates import PartialDate

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.converters import (
    django_field_to_csl_key,
    from_csl_json,
    from_csl_json_list,
    to_csl_json,
)
from literature.models import Item, ItemDate, ItemIdentifier, ItemName, Name
from literature.utils import parse_date_parts
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)

# Load the real-world fixture
_FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "data", "publication-csl.json")
with open(_FIXTURE_PATH) as _f:
    _FIXTURE_CSL = json.load(_f)


def _item_scalar_field_names() -> list[str]:
    """Every Item field that to_csl_json() treats as a plain scalar column.

    Mirrors the skip set in ``to_csl_json()`` so this list tracks the model
    automatically as fields are added, instead of a hand-maintained duplicate.
    """
    skip = {
        "id",
        "pk",
        "citation_key",
        "type",
        "categories",
        "custom",
        "created",
        "modified",
    }
    return [
        f.name
        for f in Item._meta.get_fields()
        if hasattr(f, "attname") and f.name not in skip
    ]


@pytest.mark.django_db
class TestToCslJson:
    def test_always_has_id_and_type(self):
        item = ItemFactory(citation_key="Test2024", type=ItemType.BOOK)
        result = to_csl_json(item)
        assert "id" in result
        assert result["id"] == "Test2024"
        assert "type" in result
        assert result["type"] == ItemType.BOOK

    def test_export_writes_id_and_no_citation_key(self):
        item = ItemFactory(citation_key="Key2024", type=ItemType.BOOK)

        result = to_csl_json(item)

        assert result["id"] == "Key2024"
        assert "citation-key" not in result

    def test_a_name_with_nothing_filled_is_left_out_of_the_export(self, item):
        empty = Name.objects.bulk_create([Name()])[0]
        filled = NameFactory(family="Jennings", given="Sam")
        ItemNameFactory(item=item, name=empty, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=filled, role=NameRole.AUTHOR)

        result = to_csl_json(item)

        assert result["author"] == [{"family": "Jennings", "given": "Sam"}]

    def test_an_item_whose_only_name_is_empty_has_no_array_for_the_role(self, item):
        empty = Name.objects.bulk_create([Name()])[0]
        ItemNameFactory(item=item, name=empty, role="author")

        assert "author" not in to_csl_json(item)

    @pytest.mark.parametrize(
        "key",
        [
            "citation-label",
            "citation-number",
            "first-reference-note-number",
            "locator",
            "year-suffix",
        ],
    )
    def test_processor_variables_are_never_written(self, key):
        item = ItemFactory(title="Anything")

        assert key not in to_csl_json(item)

    def test_omits_blank_fields(self):
        item = ItemFactory(citation_key="Minimal2024", type=ItemType.ARTICLE)
        result = to_csl_json(item)
        assert "abstract" not in result
        assert "title" not in result
        assert "publisher" not in result

    def test_includes_non_blank_fields(self):
        item = ItemFactory(
            citation_key="Full2024",
            type=ItemType.ARTICLE_JOURNAL,
            title="My Title",
            volume="3",
            issue="1",
            page="10-20",
            language="en",
            container_title="Some Journal",
        )
        result = to_csl_json(item)
        assert result["title"] == "My Title"
        assert result["volume"] == "3"
        assert result["issue"] == "1"
        assert result["page"] == "10-20"
        assert result["language"] == "en"
        assert result["container-title"] == "Some Journal"

    def test_name_arrays_ordered(self, item):
        n1 = NameFactory(family="Alpha", given="A")
        n2 = NameFactory(family="Beta", given="B")
        n3 = NameFactory(family="Gamma", given="G")
        ItemNameFactory(item=item, name=n1, role=NameRole.AUTHOR, order=0)
        ItemNameFactory(item=item, name=n2, role=NameRole.AUTHOR, order=1)
        ItemNameFactory(item=item, name=n3, role=NameRole.AUTHOR, order=2)
        result = to_csl_json(item)
        assert "author" in result
        assert [a["family"] for a in result["author"]] == ["Alpha", "Beta", "Gamma"]

    def test_known_identifier_as_top_level_key(self, item):
        ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value="10.1234/test")
        ItemIdentifierFactory(item=item, type=IdentifierType.ISSN, value="0956-540X")
        result = to_csl_json(item)
        assert result["DOI"] == "10.1234/test"
        assert result["ISSN"] == "0956-540X"

    def test_unknown_identifier_in_custom(self, item):
        ItemIdentifierFactory(item=item, type="arXiv", value="2103.12345")
        result = to_csl_json(item)
        assert "arXiv" not in result
        assert "custom" in result
        assert result["custom"]["arXiv"] == "2103.12345"

    def test_real_fixture(self):
        item = from_csl_json(_FIXTURE_CSL)
        result = to_csl_json(item)
        assert result["id"] == item.citation_key
        assert result["type"] == "article-journal"
        assert result["title"] == _FIXTURE_CSL["title"]
        assert result["DOI"] == _FIXTURE_CSL["DOI"]

    @pytest.mark.parametrize("item_type", ItemType.values)
    def test_round_trip_all_types(self, item_type):
        original = ItemFactory(citation_key=f"RoundTrip_{item_type}", type=item_type)
        exported = to_csl_json(original)
        assert exported["type"] == item_type

        reimported = from_csl_json(exported)
        assert reimported.type == item_type
        assert reimported.citation_key == original.citation_key

    def test_date_year_only(self, item):
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019"),
        )
        result = to_csl_json(item)
        assert result["issued"]["date-parts"] == [[2019]]

    def test_date_year_month(self, item):
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08"),
        )
        result = to_csl_json(item)
        assert result["issued"]["date-parts"] == [[2019, 8]]

    def test_date_full(self, item):
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08-16"),
        )
        result = to_csl_json(item)
        assert result["issued"]["date-parts"] == [[2019, 8, 16]]

    def test_date_range(self, item):
        ItemDateFactory(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-12"),
            end=PartialDate.fromisoformat("2019-08-16"),
        )
        result = to_csl_json(item)
        assert result["event-date"]["date-parts"] == [[2019, 8, 12], [2019, 8, 16]]

    def test_date_with_literal_season_circa(self, item):
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=None,
            literal="Summer 2019",
            season="Summer",
            circa=True,
        )
        result = to_csl_json(item)
        assert result["issued"]["literal"] == "Summer 2019"
        assert result["issued"]["season"] == "Summer"
        assert result["issued"]["circa"] is True

    def test_categories_and_custom_json(self):
        item = ItemFactory(
            categories=["physics", "geophysics"],
            custom={"note": "internal reference"},
        )
        result = to_csl_json(item)
        assert result["categories"] == ["physics", "geophysics"]
        assert result["custom"]["note"] == "internal reference"

    def test_name_all_parts(self, item):
        name = NameFactory(
            family="García",
            given="José",
            dropping_particle="de",
            non_dropping_particle="la",
            suffix="Jr.",
            comma_suffix=True,
            static_ordering=True,
            parse_names=True,
        )
        ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR, order=0)
        result = to_csl_json(item)
        author = result["author"][0]
        assert author["family"] == "García"
        assert author.get("dropping-particle") == "de"
        assert author.get("non-dropping-particle") == "la"
        assert author.get("suffix") == "Jr."
        assert author.get("comma-suffix") is True
        assert author.get("static-ordering") is True
        assert author.get("parse-names") is True


@pytest.mark.django_db
class TestFromCslJson:
    def test_missing_type_raises(self):
        with pytest.raises(ValidationError, match="'type'"):
            from_csl_json({"citation-key": "Test2024"})

    def test_unknown_type_raises(self):
        with pytest.raises(ValidationError, match="not-a-real-type"):
            from_csl_json({"citation-key": "Test2024", "type": "not-a-real-type"})

    def test_missing_both_keys_raises(self):
        with pytest.raises(ValidationError):
            from_csl_json({"type": "article-journal"})

    def test_citation_key_preferred_over_id(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "Preferred2024",
                "id": "Fallback2024",
            }
        )
        assert item.citation_key == "Preferred2024"

    def test_falls_back_to_id(self):
        item = from_csl_json({"type": "article-journal", "id": "FallbackId2024"})
        assert item.citation_key == "FallbackId2024"

    def test_gives_the_item_the_primary_key_asked_for(self):
        item = from_csl_json(
            {"type": "book", "citation-key": "Kept2024", "author": [{"family": "Ng"}]},
            pk=4711,
        )

        assert Item.objects.get(pk=4711) == item
        assert item.item_names.get().name.family == "Ng"

    @pytest.mark.django_db
    def test_a_name_stored_twice_with_the_same_spelling_is_linked_to_the_earlier(self):
        earlier = NameFactory(family="Ng", given="Ada")
        NameFactory(family="Ng", given="Ada")

        item = from_csl_json(
            {
                "type": "book",
                "citation-key": "Ng2024",
                "author": [{"family": "Ng", "given": "Ada"}],
            }
        )

        assert item.item_names.get().name == earlier
        assert Name.objects.count() == 2

    def test_a_key_already_in_the_store_is_stored_again_as_given(self):
        ItemFactory(citation_key="Smith2009", type=ItemType.ARTICLE)

        item = from_csl_json({"type": "article-journal", "citation-key": "Smith2009"})

        assert item.citation_key == "Smith2009"
        assert Item.objects.filter(citation_key="Smith2009").count() == 2

    def test_a_key_longer_than_the_column_is_rejected(self):
        with pytest.raises(ValidationError):
            from_csl_json({"type": "article-journal", "citation-key": "x" * 256})

    def test_a_key_repeated_many_times_never_acquires_a_suffix(self):
        for _ in range(5):
            from_csl_json({"type": "article-journal", "citation-key": "Smith2009"})

        assert (
            list(Item.objects.values_list("citation_key", flat=True))
            == ["Smith2009"] * 5
        )

    def test_date_year_only(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "Date2024a",
                "issued": {"date-parts": [[2019]]},
            }
        )
        date = ItemDate.objects.get(item=item, date_type=DateType.ISSUED)
        assert date.begin is not None
        assert str(date.begin) == "2019"

    def test_date_year_month(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "Date2024b",
                "issued": {"date-parts": [[2019, 8]]},
            }
        )
        date = ItemDate.objects.get(item=item, date_type=DateType.ISSUED)
        assert date.begin is not None
        assert str(date.begin).startswith("2019-08")

    def test_date_full(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "Date2024c",
                "issued": {"date-parts": [[2019, 8, 16]]},
            }
        )
        date = ItemDate.objects.get(item=item, date_type=DateType.ISSUED)
        assert date.begin is not None
        assert str(date.begin).startswith("2019-08-16")

    def test_date_range(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "DateRange2024",
                "event-date": {"date-parts": [[2019, 8, 12], [2019, 8, 16]]},
            }
        )
        date = ItemDate.objects.get(item=item, date_type=DateType.EVENT_DATE)
        assert date.begin is not None
        assert date.end is not None
        assert str(date.begin).startswith("2019-08-12")
        assert str(date.end).startswith("2019-08-16")

    def test_date_raw_fallback(self):
        unparseable_parts = [["not-a-year"]]
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "Fallback2024",
                "issued": {"date-parts": unparseable_parts},
            }
        )
        date = ItemDate.objects.get(item=item, date_type=DateType.ISSUED)
        assert date.begin is None
        assert date.raw_date_parts == unparseable_parts

    def test_an_unreadable_start_with_a_readable_end_keeps_the_parts_as_given(self):
        date_parts = [["spring"], [1999, 6]]

        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "SpringEnd1999",
                "issued": {"date-parts": date_parts},
            }
        )

        date = ItemDate.objects.get(item=item, date_type=DateType.ISSUED)
        assert date.begin is None
        assert date.end is None
        assert date.raw_date_parts == date_parts

    def test_an_unreadable_start_with_a_readable_end_exports_as_given(self):
        date_parts = [["spring"], [1999, 6]]
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "SpringEnd1999",
                "issued": {"date-parts": date_parts},
            }
        )

        assert to_csl_json(item)["issued"] == {"date-parts": date_parts}

    def test_literal_name(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "LiteralName2024",
                "author": [{"literal": "World Health Organization"}],
            }
        )
        item_names = ItemName.objects.filter(item=item, role=NameRole.AUTHOR)
        assert item_names.count() == 1
        assert item_names.first().name.literal == "World Health Organization"

    def test_name_find_or_create(self):
        # Import same author twice
        from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "FindOrCreate1",
                "author": [{"family": "Smith", "given": "John"}],
            }
        )
        from_csl_json(
            {
                "type": "article-journal",
                "citation-key": "FindOrCreate2",
                "author": [{"family": "Smith", "given": "John"}],
            }
        )
        # Should have only one Name record for Smith, John
        assert Name.objects.filter(family="Smith", given="John").count() == 1

    def test_deprecated_aliases(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "id": "DeprecatedAliasTest",
                "shortTitle": "Short Title",
                "event": "Some Conference",
            }
        )
        assert item.title_short == "Short Title"
        assert item.event_title == "Some Conference"

    def test_unknown_identifier_in_custom(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "id": "CustomIdentifierTest",
                "custom": {"arXiv": "2104.00001"},
            }
        )
        ident = ItemIdentifier.objects.get(item=item, type="arXiv")
        assert ident.value == "2104.00001"

    def test_unknown_identifier_under_custom_is_logged_naming_type_and_item(
        self, caplog
    ):
        with caplog.at_level(logging.WARNING, logger="literature.converters"):
            from_csl_json(
                {
                    "type": "article-journal",
                    "id": "LoggedKey",
                    "custom": {"arXiv": "2104.00001"},
                }
            )

        messages = [
            record.getMessage()
            for record in caplog.records
            if record.levelno >= logging.WARNING
        ]
        assert any("arXiv" in m and "LoggedKey" in m for m in messages)

    def test_a_number_is_stored_as_text(self):
        item = from_csl_json({"type": "book", "id": "Numeric", "volume": 3})

        assert Item.objects.get(pk=item.pk).volume == "3"

    def test_a_date_whose_numbers_name_no_date_refuses_the_record(self):
        data = {
            "type": "book",
            "id": "BadDate",
            "issued": {"date-parts": [[2000, 13]]},
        }

        with pytest.raises(ValidationError):
            from_csl_json(data)

    @pytest.mark.parametrize(
        "key",
        [
            "citation-label",
            "citation-number",
            "first-reference-note-number",
            "locator",
            "year-suffix",
            "not-a-csl-variable",
        ],
    )
    def test_processor_variables_and_undefined_keys_are_dropped(self, key):
        data = {"type": "book", "id": "Dropped", "title": "Kept", key: "value"}

        item = from_csl_json(data)

        assert "value" not in {
            getattr(item, f.name)
            for f in Item._meta.get_fields()
            if hasattr(f, "attname") and f.name not in ("custom", "categories")
        }
        assert "value" not in to_csl_json(item).values()

    @pytest.mark.parametrize(
        "written",
        [
            "https://doi.org/10.1029/2023EA003186",
            "http://dx.doi.org/10.1029/2023EA003186",
            "doi:10.1029/2023EA003186",
            "10.1029/2023EA003186",
        ],
    )
    def test_doi_written_as_resolver_url_is_stored_bare(self, written):
        item = from_csl_json({"type": "article-journal", "id": "Doi1", "DOI": written})
        assert (
            ItemIdentifier.objects.get(item=item, type="DOI").value
            == "10.1029/2023EA003186"
        )

    @pytest.mark.parametrize(
        "written", ["https://example.org/10.1029/2023EA003186", "not a doi"]
    )
    def test_doi_that_is_not_a_doi_is_still_refused(self, written):
        with pytest.raises(ValidationError):
            from_csl_json({"type": "article-journal", "id": "Doi2", "DOI": written})

    def test_issn_without_hyphen_is_stored_hyphenated(self):
        item = from_csl_json(
            {"type": "article-journal", "id": "Issn1", "ISSN": "19938233"}
        )
        assert ItemIdentifier.objects.get(item=item, type="ISSN").value == "1993-8233"

    @pytest.mark.parametrize("written", ["19938234", "1993-8234", "9780306406157"])
    def test_issn_that_fails_its_check_is_still_refused(self, written):
        with pytest.raises(ValidationError):
            from_csl_json({"type": "article-journal", "id": "Issn2", "ISSN": written})

    def test_name_repeated_under_one_role_is_stored_once(self):
        item = from_csl_json(
            {
                "type": "book",
                "id": "Dup1",
                "author": [
                    {"family": "Ng", "given": "Ada"},
                    {"family": "Ng", "given": "Ada"},
                    {"family": "Lee", "given": "Bo"},
                ],
            }
        )
        rows = ItemName.objects.filter(item=item, role="author").order_by("order")
        assert [(r.name.family, r.order) for r in rows] == [("Ng", 0), ("Lee", 1)]

    def test_categories_imported(self):
        item = from_csl_json(
            {
                "type": "article-journal",
                "id": "CategoriesTest",
                "categories": ["earth-science", "geophysics"],
            }
        )
        assert item.categories == ["earth-science", "geophysics"]


@pytest.mark.django_db
class TestFromCslJsonList:
    def test_imports_all_valid(self):
        data = [
            {"type": "article-journal", "citation-key": "List1"},
            {"type": "book", "citation-key": "List2"},
            {"type": "thesis", "citation-key": "List3"},
        ]
        items = from_csl_json_list(data)
        assert len(items) == 3

    def test_skips_invalid_items(self):
        data = [
            {"type": "article-journal", "citation-key": "ValidItem"},
            {"type": "article-journal"},  # missing citation-key and id
            {"citation-key": "MissingType"},  # missing type
        ]
        items = from_csl_json_list(data)
        assert len(items) == 1
        assert items[0].citation_key == "ValidItem"

    def test_unexpected_error_surfaces(self, monkeypatch):
        import literature.converters as converters

        def boom(_item_data):
            raise TypeError("importer bug, not bad input")

        monkeypatch.setattr(converters, "from_csl_json", boom)

        with pytest.raises(TypeError, match="importer bug"):
            from_csl_json_list([{"type": "article-journal", "citation-key": "X"}])


@pytest.mark.django_db
class TestRoundTripFidelity:
    def test_full_item_round_trip_preserves_every_field(self):
        # Every scalar field gets its own field name as the value: short,
        # collision-free, and self-documenting on a mismatch.
        scalar_kwargs = {name: name for name in _item_scalar_field_names()}

        original = ItemFactory(
            citation_key="FullRoundTrip",
            type=ItemType.ARTICLE_JOURNAL,
            categories=["physics", "geophysics"],
            **scalar_kwargs,
        )

        # Contributors across several roles, including a fully detailed name
        # and a literal (organization) name.
        author_one = NameFactory(family="Alpha", given="Ada")
        author_two = NameFactory(family="Beta", given="Bao")
        editor = NameFactory(
            family="García",
            given="José",
            dropping_particle="de",
            non_dropping_particle="la",
            suffix="Jr.",
            comma_suffix=True,
            static_ordering=True,
            parse_names=True,
        )
        translator = NameFactory(
            family="", given="", literal="World Health Organization"
        )
        ItemNameFactory(item=original, name=author_one, role=NameRole.AUTHOR)
        ItemNameFactory(item=original, name=author_two, role=NameRole.AUTHOR)
        ItemNameFactory(item=original, name=editor, role=NameRole.EDITOR)
        ItemNameFactory(item=original, name=translator, role=NameRole.TRANSLATOR)

        # Every CSL date form, one per date-variable slot: year-only,
        # year-month, full date, full date range, partial date range, and a
        # literal/season/circa date with no date-parts at all.
        ItemDateFactory(
            item=original,
            date_type=DateType.ORIGINAL_DATE,
            begin=PartialDate.fromisoformat("2015"),
        )
        ItemDateFactory(
            item=original,
            date_type=DateType.ACCESSED,
            begin=PartialDate.fromisoformat("2020-03"),
        )
        ItemDateFactory(
            item=original,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08-16"),
        )
        ItemDateFactory(
            item=original,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-12"),
            end=PartialDate.fromisoformat("2019-08-16"),
        )
        ItemDateFactory(
            item=original,
            date_type=DateType.AVAILABLE_DATE,
            begin=PartialDate.fromisoformat("2021"),
            end=PartialDate.fromisoformat("2021-06-30"),
        )
        ItemDateFactory(
            item=original,
            date_type=DateType.SUBMITTED,
            begin=None,
            literal="Summer 2019",
            season="Summer",
            circa=True,
        )

        # A set of identifiers: several known top-level types plus one
        # unknown type routed through the custom object.
        ItemIdentifierFactory(
            item=original, type=IdentifierType.DOI, value="10.1234/full-round-trip"
        )
        ItemIdentifierFactory(
            item=original, type=IdentifierType.ISBN, value="978-3-16-148410-0"
        )
        ItemIdentifierFactory(
            item=original, type=IdentifierType.ISSN, value="0956-540X"
        )
        ItemIdentifierFactory(item=original, type="arXiv", value="2103.12345")

        exported = to_csl_json(original)
        exported["citation-key"] = "FullRoundTrip_reimported"
        reimported = from_csl_json(exported)

        # Scalar fields, plus type and categories.
        for name in _item_scalar_field_names():
            assert getattr(reimported, name) == getattr(original, name), name
        assert reimported.type == original.type
        assert reimported.categories == original.categories

        # Contributors: same roles, same order within each role, same name parts.
        def _name_signature(for_item):
            return [
                (n.role, n.order, n.name.family, n.name.given, n.name.literal)
                for n in ItemName.objects.filter(item=for_item).order_by(
                    "role", "order"
                )
            ]

        assert _name_signature(reimported) == _name_signature(original)

        # Dates: same slot, same begin/end/literal/season/circa.
        def _date_signature(for_item):
            return {
                d.date_type: (
                    str(d.begin) if d.begin is not None else None,
                    str(d.end) if d.end is not None else None,
                    d.literal,
                    d.season,
                    d.circa,
                )
                for d in ItemDate.objects.filter(item=for_item)
            }

        assert _date_signature(reimported) == _date_signature(original)

        # Identifiers: same (type, value) set.
        def _identifier_signature(for_item):
            return {
                (i.type, i.value) for i in ItemIdentifier.objects.filter(item=for_item)
            }

        assert _identifier_signature(reimported) == _identifier_signature(original)


@pytest.mark.django_db
class TestUnreadableDateRoundTrip:
    def round_trip(self, date_variable):
        record = {
            "type": "article-journal",
            "citation-key": "Unreadable2027",
            "issued": date_variable,
        }
        return to_csl_json(from_csl_json(record))["issued"]

    def test_raw_only_date_comes_back_with_its_raw(self):
        assert self.round_trip({"raw": "Spring 1999"}) == {"raw": "Spring 1999"}

    def test_span_with_unreadable_end_keeps_the_original_parts(self):
        parts = [[1999, 3], ["spring"]]
        assert self.round_trip({"date-parts": parts}) == {"date-parts": parts}

    def test_readable_start_and_raw_are_both_written(self):
        item = ItemFactory()
        ItemDate.objects.create(
            item=item,
            date_type=DateType.ISSUED,
            begin=parse_date_parts([1999, 3]),
            raw="March 1999",
        )
        assert to_csl_json(item)["issued"] == {
            "date-parts": [[1999, 3]],
            "raw": "March 1999",
        }

    def test_readable_span_is_written_from_its_dates(self):
        parts = [[2019, 8, 12], [2019, 8, 16]]
        assert self.round_trip({"date-parts": parts}) == {"date-parts": parts}


@pytest.mark.django_db
class TestFromCslJsonListStillWarns:
    def test_skipping_an_invalid_item_logs_a_warning(self, caplog):
        data = [
            {"type": "article-journal", "citation-key": "Kept"},
            {
                "citation-key": "MissingType"
            },  # missing "type" -> ValidationError, skipped
        ]

        with caplog.at_level(logging.WARNING, logger="literature.converters"):
            items = from_csl_json_list(data)

        assert len(items) == 1
        assert items[0].citation_key == "Kept"
        (record,) = caplog.records
        assert record.levelno == logging.WARNING
        assert record.name == "literature.converters"


class TestRefusedRecordStoresNothing:
    """A record refused part way leaves no item and no related rows (FS-002)."""

    REFUSED = {
        "identifier": {"DOI": "not-a-doi", "author": [{"family": "A"}]},
        "date": {"issued": {"date-parts": [[2020, 13]]}},
        "name": {"author": [{"family": "A"}, {"family": "B" * 300}]},
        "empty name": {"author": [{"family": "A"}, {}]},
        "name of only a suffix": {"editor": [{"suffix": "Jr."}]},
    }

    @staticmethod
    def record(case):
        return {"type": "book", "id": "bad1", "title": "T", **case}

    @pytest.mark.django_db
    @pytest.mark.parametrize("case", REFUSED.values(), ids=REFUSED.keys())
    def test_from_csl_json_stores_nothing(self, case):
        with pytest.raises(ValidationError):
            from_csl_json(self.record(case))

        assert not Item.objects.exists()
        assert not Name.objects.exists()
        assert not ItemName.objects.exists()
        assert not ItemDate.objects.exists()
        assert not ItemIdentifier.objects.exists()

    @pytest.mark.django_db
    @pytest.mark.parametrize("case", REFUSED.values(), ids=REFUSED.keys())
    def test_from_csl_json_list_stores_nothing(self, case):
        assert from_csl_json_list([self.record(case)]) == []

        assert not Item.objects.exists()
        assert not Name.objects.exists()


class TestUnknownIdentifierIsStoredOnce:
    @pytest.mark.django_db
    def test_removing_the_identifier_removes_it_from_the_export(self):
        item = from_csl_json(
            {"type": "book", "id": "c1", "custom": {"arXiv": "1234.5678"}}
        )
        assert to_csl_json(item)["custom"] == {"arXiv": "1234.5678"}

        item.item_identifiers.filter(type="arXiv").delete()

        assert "custom" not in to_csl_json(item)

    @pytest.mark.django_db
    def test_other_custom_keys_are_kept(self):
        item = from_csl_json(
            {
                "type": "book",
                "id": "c2",
                "custom": {"arXiv": "1234.5678", "note": {"a": 1}, "tag": 3},
            }
        )

        assert item.custom == {"note": {"a": 1}, "tag": 3}
        assert to_csl_json(item)["custom"] == {
            "arXiv": "1234.5678",
            "note": {"a": 1},
            "tag": 3,
        }


class TestDjangoFieldToCslKey:
    @pytest.mark.parametrize(
        "field_name,csl_key",
        [
            ("journal_abbreviation", "journalAbbreviation"),
            ("archive_location", "archive_location"),
            ("citation_key", "citation-key"),
            ("publisher_place", "publisher-place"),
        ],
    )
    def test_a_field_name_maps_to_its_csl_key(self, field_name, csl_key):
        assert django_field_to_csl_key(field_name) == csl_key
