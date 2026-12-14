"""Tests for ``literature/ui/contributors.py``."""

import pytest
from django.utils.translation import override

from literature.choices import NameRole
from literature.models import Name
from literature.ui.contributors import (
    ContributorGroups,
    contributor_groups,
    name_text,
    spelling_q,
    stored_contributor_names,
)
from tests.factories import ItemFactory, ItemNameFactory, NameFactory


def role_message(role, count):
    """The role's label for ``count`` names, rendered from its own message pair."""
    return str(ContributorGroups.ROLE_LABELS[role] % {"count": count})


class TestRoleLabel:
    def test_one_name_reads_the_singular(self):
        assert ContributorGroups.role_label(NameRole.AUTHOR, 1) == role_message(
            NameRole.AUTHOR, 1
        )

    def test_more_than_one_name_reads_the_plural(self):
        assert ContributorGroups.role_label(NameRole.AUTHOR, 3) == role_message(
            NameRole.AUTHOR, 3
        )
        assert role_message(NameRole.AUTHOR, 3) != role_message(NameRole.AUTHOR, 1)

    def test_the_plural_is_a_message_of_its_own_not_the_singular_plus_a_letter(self):
        # The point of the pair: a translator supplies each form, so a language
        # whose plural is not "the singular plus a letter" is served correctly.
        # ``Boîtiers``-style forms and the three- and four-form languages both
        # depend on this being a separate message rather than a suffix.
        assert ContributorGroups.role_label(
            NameRole.EDITORIAL_DIRECTOR, 2
        ) == role_message(NameRole.EDITORIAL_DIRECTOR, 2)

    def test_every_role_has_a_label_pair(self):
        assert set(ContributorGroups.ROLE_LABELS) == set(NameRole)

    def test_an_unknown_role_falls_back_to_the_stored_value(self):
        # ``ItemName.role`` carries choices but the store accepts what it is
        # given; ``get_role_display()`` returns an unmapped value unchanged and
        # this does the same rather than raising on a row the catalogue holds.
        assert ContributorGroups.role_label("dedicatee", 2) == "dedicatee"

    def test_the_label_is_resolved_in_the_active_language(self):
        # Nothing is translated yet — the package ships the base English
        # catalog only — so this pins the mechanism rather than a translation:
        # the pair is evaluated at call time under the active locale, not
        # frozen at import.
        with override("en"):
            assert ContributorGroups.role_label(NameRole.TRANSLATOR, 2) == role_message(
                NameRole.TRANSLATOR, 2
            )


@pytest.mark.django_db
class TestContributorGroups:
    def test_a_role_with_several_names_is_one_group_headed_by_the_plural(self):
        item = ItemFactory()
        for _ in range(3):
            ItemNameFactory(item=item, role=NameRole.AUTHOR)
        (group,) = contributor_groups(item)
        assert group["label"] == role_message(NameRole.AUTHOR, 3)
        assert len(group["names"]) == 3

    def test_a_role_with_one_name_is_headed_by_the_singular(self):
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.EDITOR)
        (group,) = contributor_groups(item)
        assert group["label"] == role_message(NameRole.EDITOR, 1)

    def test_each_role_is_its_own_group(self):
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, role=NameRole.EDITOR)
        labels = [group["label"] for group in contributor_groups(item)]
        assert labels == [
            role_message(NameRole.AUTHOR, 2),
            role_message(NameRole.EDITOR, 1),
        ]

    def test_names_keep_the_position_order_stored_within_a_role(self):
        item = ItemFactory()
        first = ItemNameFactory(
            item=item, role=NameRole.AUTHOR, name=NameFactory(family="Aardvark")
        )
        second = ItemNameFactory(
            item=item, role=NameRole.AUTHOR, name=NameFactory(family="Zebra")
        )
        (group,) = contributor_groups(item)
        assert group["names"] == [first.name, second.name]

    def test_an_item_with_no_contributors_has_no_groups(self):
        assert contributor_groups(ItemFactory()) == []

    def test_the_result_can_be_iterated_more_than_once(self):
        # The catalogue row is rendered from an annotation on the page's items;
        # a generator would be empty the second time anything looked at it.
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        groups = contributor_groups(item)
        assert list(groups) == list(groups)

    def test_roles_credited_out_of_order_still_form_one_group_per_role(self):
        # ``groupby`` only groups consecutive equal keys, so a role credited
        # again after another one would render as two headings unless the
        # store hands the names back role by role.
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, role=NameRole.EDITOR)
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        groups = contributor_groups(item)
        assert len(groups) == 2
        assert sorted(len(group["names"]) for group in groups) == [1, 2]

    def test_a_subclass_can_supply_its_own_role_labels(self):
        # The reason this is a class: a host calling its authors something else
        # overrides the table rather than patching a module function.
        class CreatorGroups(ContributorGroups):
            ROLE_LABELS = {**ContributorGroups.ROLE_LABELS, NameRole.AUTHOR: "Creators"}

        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        (group,) = CreatorGroups(item).groups()
        assert group["label"] == "Creators"

    def test_it_reads_the_prefetch_rather_than_querying_per_role(
        self, django_assert_num_queries
    ):
        item = ItemFactory()
        ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, role=NameRole.EDITOR)
        prefetched = (
            type(item).objects.prefetch_related("item_names__name").get(pk=item.pk)
        )
        with django_assert_num_queries(0):
            contributor_groups(prefetched)


@pytest.mark.django_db
class TestStoredContributorNames:
    def test_returns_the_distinct_stored_family_names(self):
        NameFactory(family="Aardvark")
        NameFactory(family="Zebra")
        assert set(stored_contributor_names()) == {"Aardvark", "Zebra"}

    def test_a_name_stored_twice_appears_once(self):
        NameFactory(family="Repeated")
        NameFactory(family="Repeated")
        assert list(stored_contributor_names()).count("Repeated") == 1

    def test_an_unparsed_organizational_name_carries_no_family_and_is_excluded(self):
        NameFactory(family="", given="", literal="United Nations")
        assert "" not in stored_contributor_names()

    def test_the_result_is_ordered(self):
        NameFactory(family="Zebra")
        NameFactory(family="Aardvark")
        assert list(stored_contributor_names()) == sorted(stored_contributor_names())


@pytest.mark.django_db
class TestNameText:
    def test_reads_in_the_order_a_person_says_it(self):
        name = NameFactory(
            given="Ludwig",
            dropping_particle="van",
            non_dropping_particle="der",
            family="Beethoven",
            suffix="Jr.",
        )
        assert name_text(name) == "Ludwig van der Beethoven Jr."

    def test_an_organisation_is_its_literal(self):
        assert name_text(NameFactory(family="", given="", literal="World Bank")) == (
            "World Bank"
        )


@pytest.mark.django_db
class TestSpellingQ:
    def test_finds_records_spelled_alike_ignoring_case(self):
        first = NameFactory(family="Smith", given="J")
        alike = NameFactory(family="SMITH", given="j")
        NameFactory(family="Smith", given="K")
        NameFactory(family="Smith", given="J", literal="a literal too")
        found = Name.objects.filter(spelling_q(first))
        assert set(found) == {first, alike}

    def test_a_name_with_only_a_given_part_is_not_spelled_like_everyone(self):
        plato = NameFactory(family="", given="Plato", literal="")
        NameFactory(family="Smith", given="J", literal="")
        NameFactory(family="", given="", literal="World Bank")
        assert set(Name.objects.filter(spelling_q(plato))) == {plato}

    def test_a_name_with_no_part_at_all_is_spelled_like_nothing(self):
        empty = NameFactory(family="", given="", literal="")
        NameFactory(family="Smith", given="J", literal="")
        assert not Name.objects.filter(spelling_q(empty)).exists()

    def test_a_suffix_tells_two_spellings_apart(self):
        junior = NameFactory(family="Smith", given="J", suffix="Jr.")
        senior = NameFactory(family="Smith", given="J", suffix="")
        assert set(Name.objects.filter(spelling_q(junior))) == {junior}
        assert senior not in Name.objects.filter(spelling_q(junior))

    def test_an_organisation_is_found_by_its_literal(self):
        first = NameFactory(family="", given="", literal="World Bank")
        alike = NameFactory(family="", given="", literal="WORLD BANK")
        assert set(Name.objects.filter(spelling_q(first))) == {first, alike}
