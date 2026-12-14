"""Tests for ``literature/ui/filters.py``."""

import pytest

from literature.choices import DateType, ItemType, NameRole
from literature.models import Item
from literature.ui.filters import SEARCH_FIELDS, ItemFilterSet
from tests.factories import ItemDateFactory, ItemFactory, ItemNameFactory, NameFactory


class TestSearchFields:
    def test_is_exactly_the_nine_declared_paths(self):
        assert SEARCH_FIELDS == [
            "citation_key",
            "title",
            "title_short",
            "original_title",
            "container_title",
            "item_names__name__family",
            "item_names__name__given",
            "item_names__name__literal",
            "item_identifiers__value",
        ]

    @pytest.mark.parametrize("path", SEARCH_FIELDS)
    def test_every_path_resolves_against_the_model(self, path):
        # Building the filter (never evaluating it) is enough: Django
        # resolves an ORM lookup path into fields at .filter()-call time, so
        # a renamed field raises FieldError here rather than as a silently
        # empty search once this list is wired into a view.
        Item.objects.filter(**{f"{path}__icontains": "x"})


@pytest.mark.django_db
class TestItemFilterSetType:
    def test_narrows_to_the_chosen_type(self):
        book = ItemFactory(type=ItemType.BOOK)
        ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        filterset = ItemFilterSet(
            data={"type": ItemType.BOOK}, queryset=Item.objects.all()
        )
        assert list(filterset.qs) == [book]

    def test_several_types_widen_the_catalogue(self):
        book = ItemFactory(type=ItemType.BOOK)
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        ItemFactory(type=ItemType.THESIS)
        filterset = ItemFilterSet(
            data={"type": [ItemType.BOOK, ItemType.ARTICLE_JOURNAL]},
            queryset=Item.objects.all(),
        )
        assert set(filterset.qs) == {book, article}

    def test_a_type_the_scope_holds_none_of_narrows_to_nothing(self):
        ItemFactory(type=ItemType.BOOK)
        filterset = ItemFilterSet(
            data={"type": ItemType.THESIS}, queryset=Item.objects.all()
        )
        assert list(filterset.qs) == []

    def test_a_blank_type_is_no_filter(self):
        item = ItemFactory()
        filterset = ItemFilterSet(data={"type": ""}, queryset=Item.objects.all())
        assert list(filterset.qs) == [item]

    def test_choices_are_the_types_the_scope_holds_with_how_many_each(self):
        for _unused in range(2):
            ItemFactory(type=ItemType.BOOK)
        ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        filterset = ItemFilterSet(data={}, queryset=Item.objects.all())
        choices = dict(filterset.filters["type"].extra["choices"])
        assert list(choices) == [ItemType.BOOK, ItemType.ARTICLE_JOURNAL]
        assert choices[ItemType.BOOK].endswith("(2)")

    def test_counts_are_of_the_scope_not_of_the_catalogue(self):
        mine = ItemFactory(type=ItemType.BOOK)
        ItemFactory(type=ItemType.THESIS)
        filterset = ItemFilterSet(data={}, queryset=Item.objects.filter(pk=mine.pk))
        assert list(dict(filterset.filters["type"].extra["choices"])) == [ItemType.BOOK]

    def test_a_reference_credited_twice_in_the_scope_is_counted_once(self):
        item = ItemFactory(type=ItemType.BOOK)
        darwin = NameFactory(family="Darwin")
        ItemNameFactory(item=item, name=darwin, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=darwin, role=NameRole.EDITOR)
        scope = Item.objects.filter(item_names__name=darwin).distinct()
        filterset = ItemFilterSet(data={}, queryset=scope)
        choices = dict(filterset.filters["type"].extra["choices"])
        assert choices[ItemType.BOOK].endswith("(1)")


@pytest.mark.django_db
class TestItemFilterSetSearchByContributor:
    def test_matches_a_family_name_fragment(self):
        item = ItemFactory()
        ItemNameFactory(item=item, name=NameFactory(family="Darwin"))
        other = ItemFactory()
        ItemNameFactory(item=other, name=NameFactory(family="Wallace"))
        filterset = ItemFilterSet(data={"q": "darwin"}, queryset=Item.objects.all())
        assert list(filterset.qs) == [item]

    def test_matches_a_given_name_fragment(self):
        item = ItemFactory()
        ItemNameFactory(item=item, name=NameFactory(given="Charles"))
        filterset = ItemFilterSet(data={"q": "charles"}, queryset=Item.objects.all())
        assert item in filterset.qs

    def test_matches_a_literal_organizational_name(self):
        item = ItemFactory()
        ItemNameFactory(
            item=item,
            name=NameFactory(family="", given="", literal="Smithsonian Institution"),
        )
        filterset = ItemFilterSet(
            data={"q": "smithsonian"}, queryset=Item.objects.all()
        )
        assert item in filterset.qs

    def test_matches_a_contributor_regardless_of_role(self):
        item = ItemFactory()
        ItemNameFactory(
            item=item, name=NameFactory(family="Darwin"), role=NameRole.EDITOR
        )
        filterset = ItemFilterSet(data={"q": "darwin"}, queryset=Item.objects.all())
        assert item in filterset.qs


@pytest.mark.django_db
class TestItemFilterSetDistinct:
    def test_a_contributor_credited_in_two_roles_is_returned_once(self):
        item = ItemFactory()
        darwin = NameFactory(family="Darwin")
        ItemNameFactory(item=item, name=darwin, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=darwin, role=NameRole.EDITOR)
        filterset = ItemFilterSet(data={"q": "darwin"}, queryset=Item.objects.all())
        assert list(filterset.qs) == [item]

    def test_two_related_rows_matching_the_same_search_still_return_the_reference_once(
        self,
    ):
        item = ItemFactory()
        ItemNameFactory(
            item=item, name=NameFactory(family="Darwin"), role=NameRole.AUTHOR
        )
        ItemNameFactory(
            item=item, name=NameFactory(given="Darwiniana"), role=NameRole.EDITOR
        )
        filterset = ItemFilterSet(data={"q": "darwin"}, queryset=Item.objects.all())
        assert list(filterset.qs) == [item]

    def test_a_search_and_a_year_together_return_the_reference_once(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        darwin = NameFactory(family="Darwin")
        ItemNameFactory(item=item, name=darwin, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=darwin, role=NameRole.EDITOR)
        filterset = ItemFilterSet(
            data={"q": "darwin", "year_from": "2020"}, queryset=Item.objects.all()
        )
        assert list(filterset.qs) == [item]


@pytest.mark.django_db
class TestItemFilterSetLanguage:
    def test_choices_are_the_stored_languages_with_how_many_each(self):
        ItemFactory(language="en")
        ItemFactory(language="en")
        ItemFactory(language="fr")
        filterset = ItemFilterSet(data={}, queryset=Item.objects.all())
        choices = dict(filterset.filters["language"].extra["choices"])
        assert list(choices) == ["en", "fr"]
        assert choices["en"].endswith("(2)")

    def test_choices_never_include_the_empty_string(self):
        ItemFactory(language="")
        ItemFactory(language="en")
        filterset = ItemFilterSet(data={}, queryset=Item.objects.all())
        values = [v for v, _label in filterset.filters["language"].extra["choices"]]
        assert values == ["en"]

    def test_a_language_without_a_known_name_is_offered_as_stored(self):
        ItemFactory(language="xx-private")
        filterset = ItemFilterSet(data={}, queryset=Item.objects.all())
        choices = dict(filterset.filters["language"].extra["choices"])
        assert choices["xx-private"].startswith("xx-private")

    def test_narrows_to_the_chosen_language(self):
        en_item = ItemFactory(language="en")
        ItemFactory(language="fr")
        filterset = ItemFilterSet(data={"language": "en"}, queryset=Item.objects.all())
        assert list(filterset.qs) == [en_item]

    def test_several_languages_widen_the_catalogue(self):
        en_item = ItemFactory(language="en")
        fr_item = ItemFactory(language="fr")
        ItemFactory(language="de")
        filterset = ItemFilterSet(
            data={"language": ["en", "fr"]}, queryset=Item.objects.all()
        )
        assert set(filterset.qs) == {en_item, fr_item}


@pytest.mark.django_db
class TestItemFilterSetYearRange:
    @staticmethod
    def _issued(year, **kwargs):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin=year, **kwargs)
        return item

    def test_from_keeps_that_year_and_later(self):
        self._issued("2019")
        keep = [self._issued("2020"), self._issued("2021")]
        filterset = ItemFilterSet(data={"year_from": 2020}, queryset=Item.objects.all())
        assert set(filterset.qs) == set(keep)

    def test_to_keeps_that_year_and_earlier(self):
        keep = [self._issued("2019"), self._issued("2020")]
        self._issued("2021")
        filterset = ItemFilterSet(data={"year_to": 2020}, queryset=Item.objects.all())
        assert set(filterset.qs) == set(keep)

    def test_both_bound_the_years_held(self):
        self._issued("2018")
        inside = self._issued("2020")
        self._issued("2022")
        filterset = ItemFilterSet(
            data={"year_from": 2019, "year_to": 2021}, queryset=Item.objects.all()
        )
        assert list(filterset.qs) == [inside]

    def test_a_range_counts_in_the_year_it_begins(self):
        item = self._issued("2019", end="2021")
        filterset = ItemFilterSet(data={"year_from": 2021}, queryset=Item.objects.all())
        assert item not in filterset.qs

    def test_a_reference_with_no_issued_date_is_excluded(self):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2020")
        filterset = ItemFilterSet(data={"year_from": 2000}, queryset=Item.objects.all())
        assert list(filterset.qs) == []

    @pytest.mark.parametrize("value", ["notanumber", "0", "10000"])
    def test_a_value_that_is_not_a_year_is_ignored(self, value):
        item = ItemFactory()
        filterset = ItemFilterSet(
            data={"year_from": value, "year_to": value}, queryset=Item.objects.all()
        )
        assert list(filterset.qs) == [item]

    def test_unfiltered_the_annotation_is_still_present_for_ordering(self):
        # filter_queryset() annotates unconditionally, so ItemTable.order_issued can
        # sort whether or not a year was asked for.
        item = self._issued("2020")
        undated = ItemFactory()
        filterset = ItemFilterSet(data={}, queryset=Item.objects.all())
        annotated = {row.pk: row.issued for row in filterset.qs}
        assert annotated[item.pk] is not None
        assert annotated[undated.pk] is None
