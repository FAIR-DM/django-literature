"""Tests for ``literature/models.py``."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from partial_dates import PartialDate

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.models import Item, ItemDate, ItemIdentifier, ItemName, Name
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)


@pytest.mark.django_db
class TestItemModel:
    @pytest.mark.parametrize("item_type", ItemType.values)
    def test_crud_all_types(self, item_type):
        citation_key = f"TestKey2024_{item_type}"
        item = ItemFactory(citation_key=citation_key, type=item_type)
        retrieved = Item.objects.get(pk=item.pk)
        assert retrieved.citation_key == citation_key
        assert retrieved.type == item_type

    def test_required_fields_only(self):
        item = ItemFactory(citation_key="Minimal2024", type=ItemType.ARTICLE_JOURNAL)
        assert item.pk is not None

    def test_optional_fields_persist(self):
        item = ItemFactory(
            citation_key="Full2024",
            type=ItemType.BOOK,
            title="The Full Book",
            title_short="Full Book",
            abstract="An abstract.",
            publisher="Test Publisher",
            publisher_place="Test City",
            volume="2",
            issue="3",
            page="100-200",
            language="en",
            keyword="science, research",
            categories=["cat1", "cat2"],
            custom={"extra": "value"},
        )
        retrieved = Item.objects.get(pk=item.pk)
        assert retrieved.title == "The Full Book"
        assert retrieved.title_short == "Full Book"
        assert retrieved.abstract == "An abstract."
        assert retrieved.publisher == "Test Publisher"
        assert retrieved.publisher_place == "Test City"
        assert retrieved.volume == "2"
        assert retrieved.issue == "3"
        assert retrieved.page == "100-200"
        assert retrieved.language == "en"
        assert retrieved.keyword == "science, research"
        assert retrieved.categories == ["cat1", "cat2"]
        assert retrieved.custom == {"extra": "value"}

    def test_str_returns_citation_key(self):
        item = ItemFactory(citation_key="CiteKey2024", type=ItemType.ARTICLE)
        assert str(item) == "CiteKey2024"
        assert len(str(item)) > 0

    def test_str_returns_title_when_set(self):
        item = ItemFactory(
            citation_key="CiteKey2024", type=ItemType.ARTICLE, title="A Short Title"
        )
        assert str(item) == "A Short Title"

    def test_str_fallback_to_citation_key(self):
        item = ItemFactory(citation_key="FallbackKey", type=ItemType.BOOK, title="")
        assert str(item) == "FallbackKey"

    def test_str_truncates_long_title(self):
        long_title = "A" * 81
        item = ItemFactory(
            citation_key="LongTitle2024", type=ItemType.BOOK, title=long_title
        )
        result = str(item)
        assert result == "A" * 80 + "…"
        assert len(result) == 81  # 80 chars + 1 ellipsis char

    def test_an_unknown_item_type_is_refused_by_full_clean(self):
        item = Item(citation_key="Bad2024", type="not-a-csl-type")

        with pytest.raises(ValidationError) as excinfo:
            item.full_clean()

        assert "type" in excinfo.value.error_dict

    def test_items_are_read_newest_first(self):
        oldest, middle, newest = ItemFactory.create_batch(3)
        Item.objects.filter(pk=oldest.pk).update(created="2020-01-01T00:00:00Z")
        Item.objects.filter(pk=middle.pk).update(created="2021-01-01T00:00:00Z")
        Item.objects.filter(pk=newest.pk).update(created="2022-01-01T00:00:00Z")

        assert list(Item.objects.all()) == [newest, middle, oldest]

    def test_two_items_may_hold_the_same_citation_key(self):
        first = Item.objects.create(citation_key="Shared2024", type=ItemType.BOOK)
        second = Item.objects.create(citation_key="Shared2024", type=ItemType.BOOK)

        found = Item.objects.filter(citation_key="Shared2024")

        assert set(found) == {first, second}

    def test_auto_timestamps_set_on_creation(self):
        item = ItemFactory(citation_key="Auto2024", type=ItemType.REPORT)
        assert item.created is not None
        assert item.modified is not None


@pytest.mark.django_db
class TestItemAddressAndCitationFacts:
    def test_absolute_url_is_the_reference_page(self):
        item = ItemFactory()

        url = item.get_absolute_url()

        assert url == reverse("literature:item-detail", kwargs={"pk": item.pk})

    def test_doi_is_the_stored_doi_identifier(self):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.ISBN, value="9780306406157"
        )
        ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1000/xyz123"
        )

        assert item.doi == "10.1000/xyz123"

    def test_doi_is_none_without_a_doi_identifier(self):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.ISBN, value="9780306406157"
        )

        assert item.doi is None

    def test_doi_url_resolves_the_doi_at_doi_org(self):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1000/xyz123"
        )

        assert item.doi_url == "https://doi.org/10.1000/xyz123"

    def test_doi_url_is_none_without_a_doi(self):
        item = ItemFactory()

        assert item.doi_url is None

    def test_year_is_the_year_of_the_issued_date(self):
        item = ItemFactory()
        ItemDateFactory(
            item=item,
            date_type=DateType.ACCESSED,
            begin=PartialDate.fromisoformat("2024-01-05"),
        )
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08"),
        )

        assert item.year == 2019

    def test_year_is_none_without_an_issued_date(self):
        item = ItemFactory()
        ItemDateFactory(
            item=item,
            date_type=DateType.ACCESSED,
            begin=PartialDate.fromisoformat("2024-01-05"),
        )

        assert item.year is None

    def test_year_is_none_for_an_issued_date_held_only_as_text(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, literal="in press")

        assert item.year is None

    def test_doi_and_year_read_prefetched_rows_without_querying(
        self, django_assert_num_queries
    ):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1000/xyz123"
        )
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019"),
        )
        prefetched = Item.objects.prefetch_related(
            "item_identifiers", "item_dates"
        ).get(pk=item.pk)

        with django_assert_num_queries(0):
            assert (prefetched.doi, prefetched.year) == ("10.1000/xyz123", 2019)

    def test_authors_are_the_author_credits_in_their_stored_order(self):
        item = ItemFactory()
        second = ItemNameFactory(item=item, role=NameRole.AUTHOR, order=1).name
        first = ItemNameFactory(item=item, role=NameRole.AUTHOR, order=0).name
        ItemNameFactory(item=item, role=NameRole.EDITOR)

        assert item.authors == [first, second]

    def test_editors_are_the_editor_credits_only(self):
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        editor = ItemNameFactory(item=item, role=NameRole.EDITOR).name

        assert item.editors == [editor]

    def test_names_in_role_is_empty_for_a_role_nobody_holds(self):
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)

        assert item.names_in_role(NameRole.TRANSLATOR) == []

    def test_authors_and_editors_read_prefetched_rows_without_querying(
        self, django_assert_num_queries
    ):
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, role=NameRole.EDITOR)
        prefetched = Item.objects.prefetch_related("item_names__name").get(pk=item.pk)

        with django_assert_num_queries(0):
            assert len(prefetched.authors) == len(prefetched.editors) == 1


@pytest.mark.django_db
class TestDeletingAnItem:
    def test_deleting_an_item_removes_its_credits_and_keeps_each_name(self):
        author = NameFactory()
        item = ItemFactory()
        other = ItemFactory()
        ItemNameFactory(item=item, name=author)
        ItemNameFactory(item=other, name=author)

        deleted_pk = item.pk

        item.delete()

        assert not ItemName.objects.filter(item_id=deleted_pk).exists()
        assert Name.objects.filter(pk=author.pk).exists()
        assert list(
            ItemName.objects.filter(name=author).values_list("item", flat=True)
        ) == [other.pk]


@pytest.mark.django_db
class TestFindingReferences:
    def test_items_are_found_by_type(self):
        book = ItemFactory(type=ItemType.BOOK)
        ItemFactory(type=ItemType.ARTICLE_JOURNAL)

        assert list(Item.objects.filter(type=ItemType.BOOK)) == [book]

    def test_items_are_found_by_contributor_family_name_and_role(self):
        authored = ItemFactory()
        edited = ItemFactory()
        person = NameFactory(family="Jennings")
        ItemNameFactory(item=authored, name=person, role=NameRole.AUTHOR)
        ItemNameFactory(item=edited, name=person, role=NameRole.EDITOR)

        found = Item.objects.filter(
            item_names__name__family="Jennings", item_names__role=NameRole.AUTHOR
        )

        assert list(found) == [authored]

    def test_an_item_is_found_from_its_identifier(self):
        item = ItemFactory()
        ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1093/gji/ggz376"
        )

        found = ItemIdentifier.objects.get(
            type=IdentifierType.DOI, value="10.1093/gji/ggz376"
        ).item

        assert found == item

    def test_items_are_found_by_date_type_and_earliest_begin(self):
        recent = ItemFactory()
        old = ItemFactory()
        accessed = ItemFactory()
        ItemDateFactory(
            item=recent, date_type=DateType.ISSUED, begin=PartialDate(2020, 5, 1)
        )
        ItemDateFactory(
            item=old, date_type=DateType.ISSUED, begin=PartialDate(2010, 5, 1)
        )
        ItemDateFactory(
            item=accessed, date_type=DateType.ACCESSED, begin=PartialDate(2021, 1, 1)
        )

        found = Item.objects.filter(
            item_dates__date_type=DateType.ISSUED, item_dates__begin__gte="2015-01-01"
        )

        assert list(found) == [recent]


@pytest.mark.django_db
class TestNameModel:
    def test_all_parts_persist(self):
        name = NameFactory(
            family="Smith",
            given="John A.",
            dropping_particle="von",
            non_dropping_particle="de",
            suffix="Jr.",
            literal="",
            comma_suffix=True,
            static_ordering=False,
            parse_names=True,
        )
        retrieved = Name.objects.get(pk=name.pk)
        assert retrieved.family == "Smith"
        assert retrieved.given == "John A."
        assert retrieved.dropping_particle == "von"
        assert retrieved.non_dropping_particle == "de"
        assert retrieved.suffix == "Jr."
        assert retrieved.comma_suffix is True
        assert retrieved.static_ordering is False
        assert retrieved.parse_names is True

    def test_literal_only(self):
        name = NameFactory(family="", given="", literal="World Health Organization")
        retrieved = Name.objects.get(pk=name.pk)
        assert retrieved.literal == "World Health Organization"
        assert retrieved.family == ""
        assert retrieved.given == ""

    def test_str_family_given(self):
        name = NameFactory(family="Smith", given="John")
        result = str(name)
        assert len(result) > 0
        assert "Smith" in result

    def test_str_family_given_format(self):
        name = NameFactory(family="Smith", given="John")
        assert str(name) == "Smith, John"

    def test_str_family_only(self):
        name = NameFactory(family="Smith", given="")
        assert str(name) == "Smith"

    def test_str_literal_fallback(self):
        name = NameFactory(family="", given="", literal="Harvard University")
        assert str(name) == "Harvard University"

    def test_str_pk_fallback(self):
        name = Name.objects.bulk_create([Name()])[0]
        assert str(name) == f"Name #{name.pk}"

    def test_str_literal_only(self):
        name = NameFactory(family="", given="", literal="World Health Organization")
        result = str(name)
        assert len(result) > 0
        assert "World Health Organization" in result

    @pytest.mark.parametrize(
        "parts",
        [
            {},
            {"family": "   ", "given": "\t", "literal": " "},
            {"suffix": "Jr.", "dropping_particle": "von", "parse_names": True},
        ],
        ids=["no parts", "blank parts", "only particles and flags"],
    )
    def test_a_name_with_no_family_given_or_literal_is_refused(self, parts):
        name = Name(**parts)

        with pytest.raises(ValidationError, match="needs a name"):
            name.full_clean()
        with pytest.raises(ValidationError, match="needs a name"):
            name.save()

        assert not Name.objects.exists()

    @pytest.mark.parametrize("part", ["family", "given", "literal"])
    def test_any_one_of_family_given_or_literal_is_stored(self, part):
        name = Name(**{part: "Darwin"})

        name.full_clean()
        name.save()

        assert Name.objects.get(pk=name.pk) == name

    def test_an_objects_create_cannot_skip_the_rule(self):
        with pytest.raises(ValidationError):
            Name.objects.create()

        assert not Name.objects.exists()

    def test_a_stored_name_cannot_be_blanked(self):
        name = NameFactory(family="Darwin", given="")

        name.family = ""

        with pytest.raises(ValidationError):
            name.save()
        assert Name.objects.get(pk=name.pk).family == "Darwin"


@pytest.mark.django_db
class TestItemNameModel:
    def test_records_role(self, item, name):
        item_name = ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR)
        assert item_name.role == NameRole.AUTHOR

    def test_unique_constraint(self, item, name):
        ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR)
        with pytest.raises(Exception):  # IntegrityError on duplicate
            ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR)

    def test_multiple_roles_same_name(self, item, name):
        ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=name, role=NameRole.EDITOR)
        assert ItemName.objects.filter(item=item, name=name).count() == 2

    def test_ordering_preserved(self, item):
        n1 = NameFactory(family="First", given="A")
        n2 = NameFactory(family="Second", given="B")
        n3 = NameFactory(family="Third", given="C")
        ItemNameFactory(item=item, name=n1, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=n2, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=n3, role=NameRole.AUTHOR)
        ordered = list(
            ItemName.objects.filter(item=item, role=NameRole.AUTHOR).order_by("order")
        )
        assert [in_.name.family for in_ in ordered] == ["First", "Second", "Third"]

    def test_ordering_scoped_per_role(self, item):
        a1 = ItemNameFactory(
            item=item, name=NameFactory(family="Auth1"), role=NameRole.AUTHOR
        )
        e1 = ItemNameFactory(
            item=item, name=NameFactory(family="Edit1"), role=NameRole.EDITOR
        )
        a2 = ItemNameFactory(
            item=item, name=NameFactory(family="Auth2"), role=NameRole.AUTHOR
        )
        a1.refresh_from_db()
        e1.refresh_from_db()
        a2.refresh_from_db()
        assert [a1.order, a2.order] == [0, 1]
        assert e1.order == 0

    def test_str_non_empty(self, item, name):
        item_name = ItemNameFactory(item=item, name=name, role=NameRole.AUTHOR)
        assert len(str(item_name)) > 0


@pytest.mark.django_db
class TestItemDateModel:
    def test_year_only(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin) == "2019"

    def test_year_month(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08")

    def test_full_date(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08-16"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-16")

    def test_range(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-12"),
            end=PartialDate.fromisoformat("2019-08-16"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-12")
        assert str(retrieved.end).startswith("2019-08-16")

    def test_unique_constraint(self, item):
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019"),
        )
        with pytest.raises(Exception):  # IntegrityError on duplicate
            ItemDateFactory(
                item=item,
                date_type=DateType.ISSUED,
                begin=PartialDate.fromisoformat("2020"),
            )

    def test_str_non_empty(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2019-08-16"),
        )
        assert len(str(item_date)) > 0

    def test_all_fields(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.SUBMITTED,
            season="1",
            circa=True,
            literal="Spring 2019",
            raw="2019 spring",
            raw_date_parts=[[2019]],
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert retrieved.season == "1"
        assert retrieved.circa is True
        assert retrieved.literal == "Spring 2019"
        assert retrieved.raw == "2019 spring"
        assert retrieved.raw_date_parts == [[2019]]


@pytest.mark.django_db
class TestItemDateSpanRule:
    def test_end_without_begin_is_rejected(self, item):
        with pytest.raises(ValidationError):
            ItemDateFactory(
                item=item,
                date_type=DateType.EVENT_DATE,
                begin=None,
                end=PartialDate.fromisoformat("2019-08-16"),
            )
        assert not ItemDate.objects.filter(
            item=item, date_type=DateType.EVENT_DATE
        ).exists()

    def test_end_before_begin_is_rejected(self, item):
        with pytest.raises(ValidationError):
            ItemDateFactory(
                item=item,
                date_type=DateType.EVENT_DATE,
                begin=PartialDate.fromisoformat("2019-08-16"),
                end=PartialDate.fromisoformat("2019-08-12"),
            )
        assert not ItemDate.objects.filter(
            item=item, date_type=DateType.EVENT_DATE
        ).exists()

    def test_end_equal_to_begin_is_accepted(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-16"),
            end=PartialDate.fromisoformat("2019-08-16"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-16")
        assert str(retrieved.end).startswith("2019-08-16")

    def test_end_after_begin_is_accepted(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-12"),
            end=PartialDate.fromisoformat("2019-08-16"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-12")
        assert str(retrieved.end).startswith("2019-08-16")

    def test_mixed_precision_span_is_accepted(self, item):
        item_date = ItemDateFactory(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-16"),
            end=PartialDate.fromisoformat("2020"),
        )
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-16")
        assert str(retrieved.end) == "2020"

    def test_direct_create_rejects_the_defect(self, item):
        with pytest.raises(ValidationError):
            ItemDate.objects.create(
                item=item,
                date_type=DateType.EVENT_DATE,
                begin=None,
                end=PartialDate.fromisoformat("2019"),
            )

    def test_instance_save_rejects_the_defect(self, item):
        with pytest.raises(ValidationError):
            ItemDate(
                item=item,
                date_type=DateType.EVENT_DATE,
                begin=None,
                end=PartialDate.fromisoformat("2019"),
            ).save()

    def test_an_empty_string_end_is_treated_as_no_end(self, item):
        # A ModelForm leaves a blank optional end as "", never None, and clean() sees it
        # unconverted.
        item_date = ItemDate(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin=PartialDate.fromisoformat("2019-08-16"),
            end="",
        )
        item_date.save()
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-16")
        assert not retrieved.end

    def test_raw_date_strings_are_compared_correctly(self, item):
        # clean() alone never runs clean_fields(), so a raw date string reaches it unconverted.
        item_date = ItemDate(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin="2019-08-12",
            end="2019-08-16",
        )
        item_date.save()
        retrieved = ItemDate.objects.get(pk=item_date.pk)
        assert str(retrieved.begin).startswith("2019-08-12")
        assert str(retrieved.end).startswith("2019-08-16")

    def test_raw_date_strings_out_of_order_are_still_rejected(self, item):
        with pytest.raises(ValidationError):
            ItemDate(
                item=item,
                date_type=DateType.EVENT_DATE,
                begin="2019-08-16",
                end="2019-08-12",
            ).save()


@pytest.mark.django_db
class TestItemIdentifierModel:
    @pytest.mark.parametrize(
        "identifier_type,value",
        [
            (IdentifierType.DOI, "10.1093/gji/ggz376"),
            (IdentifierType.ISBN, "978-3-16-148410-0"),
            (IdentifierType.ISSN, "0956-540X"),
            (IdentifierType.PMID, "19482853"),
            (IdentifierType.PMCID, "PMC2728067"),
            (IdentifierType.URL, "https://example.com/article"),
        ],
    )
    def test_known_types(self, item, identifier_type, value):
        ident = ItemIdentifierFactory(item=item, type=identifier_type, value=value)
        retrieved = ItemIdentifier.objects.get(pk=ident.pk)
        assert retrieved.type == identifier_type
        assert retrieved.value == value

    def test_unknown_type(self, item):
        ident = ItemIdentifierFactory(item=item, type="arXiv", value="2103.12345")
        retrieved = ItemIdentifier.objects.get(pk=ident.pk)
        assert retrieved.type == "arXiv"
        assert retrieved.value == "2103.12345"

    def test_a_lower_case_known_type_is_stored_unchecked_as_the_current_contract(
        self, item
    ):
        """Records current behaviour: the type is looked up case-sensitively, so
        ``"doi"`` is not the known ``"DOI"`` and its value is not validated.
        A deliberate change to this contract should update this test.
        """
        ident = ItemIdentifier(item=item, type="doi", value="garbage")

        ident.save()

        assert ItemIdentifier.objects.get(pk=ident.pk).value == "garbage"

    def test_unique_constraint(self, item):
        ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value="10.1234/first")
        with pytest.raises(Exception):  # IntegrityError on duplicate
            ItemIdentifierFactory(
                item=item, type=IdentifierType.DOI, value="10.1234/second"
            )

    def test_str_non_empty(self, item):
        ident = ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1234/test"
        )
        assert len(str(ident)) > 0


@pytest.mark.django_db
class TestItemIdentifierWritePathValidation:
    @pytest.mark.parametrize(
        "identifier_type,value",
        [
            (IdentifierType.DOI, "not-a-doi"),
            (IdentifierType.ISBN, "978-3-16-148410-1"),
            (IdentifierType.ISSN, "0956540X"),
            (IdentifierType.PMID, "not-numeric"),
            (IdentifierType.PMCID, "PMC-oops"),
            (IdentifierType.URL, "/relative/path"),
        ],
    )
    def test_direct_create_rejects_invalid_known_type(
        self, item, identifier_type, value
    ):
        with pytest.raises(ValidationError):
            ItemIdentifier.objects.create(item=item, type=identifier_type, value=value)
        assert not ItemIdentifier.objects.filter(
            item=item, type=identifier_type
        ).exists()

    def test_instance_save_rejects_invalid_known_type(self, item):
        with pytest.raises(ValidationError):
            ItemIdentifier(
                item=item, type=IdentifierType.DOI, value="10.1/too-few-digits"
            ).save()

    def test_update_to_invalid_value_is_rejected(self, item):
        ident = ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1234/valid"
        )
        ident.value = "not-a-doi"
        with pytest.raises(ValidationError):
            ident.save()
        assert ItemIdentifier.objects.get(pk=ident.pk).value == "10.1234/valid"

    def test_direct_create_accepts_unknown_type(self, item):
        ident = ItemIdentifier.objects.create(
            item=item, type="arXiv", value="anything at all"
        )
        assert ItemIdentifier.objects.get(pk=ident.pk).value == "anything at all"

    def test_bulk_create_bypasses_validation(self, item):
        ItemIdentifier.objects.bulk_create(
            [ItemIdentifier(item=item, type=IdentifierType.DOI, value="not-a-doi")]
        )
        assert (
            ItemIdentifier.objects.get(item=item, type=IdentifierType.DOI).value
            == "not-a-doi"
        )


#: Item fields with no CSL JSON key: Django bookkeeping and reverse relations.
NON_CSL_FIELDS = frozenset(
    {
        "id",
        "created",
        "modified",
        "item_names",
        "itemname_set",
        "itemdate_set",
        "itemidentifier_set",
        "item_dates",
        "item_identifiers",
    }
)

ITEM_CSL_FIELD_NAMES = [
    field.name
    for field in Item._meta.get_fields()
    if field.name not in NON_CSL_FIELDS and hasattr(field, "help_text")
]


class TestHelpTextCoverage:
    @pytest.mark.parametrize("field_name", ITEM_CSL_FIELD_NAMES)
    def test_item_field_has_help_text(self, field_name):
        field = Item._meta.get_field(field_name)
        assert field.help_text, (
            f"Item.{field_name} is missing help_text describing its CSL JSON mapping"
        )
