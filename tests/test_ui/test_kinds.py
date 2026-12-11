"""How each reference type is drawn: its family, colour and icon."""

import pytest

from literature.choices import ItemType
from literature.ui import kinds


class TestFamily:
    @pytest.mark.parametrize(
        ("item_type", "family"),
        [
            ("article-journal", "article"),
            ("chapter", "book"),
            ("thesis", "report"),
            ("software", "data"),
            ("webpage", "web"),
            ("song", "media"),
            ("patent", "legal"),
        ],
    )
    def test_groups_a_type_into_its_family(self, item_type, family):
        assert kinds.family(item_type) == family

    def test_every_type_belongs_to_a_named_family(self):
        assert set(ItemType.values) <= set(kinds.TYPE_FAMILY)

    def test_a_type_it_does_not_know_falls_in_the_report_family(self):
        assert kinds.family("not-a-csl-type") == "report"


class TestColourAndIcon:
    def test_a_type_takes_its_familys_colour_and_icon(self):
        assert kinds.variant(value="book") == "secondary"
        assert kinds.icon(value="book") == "bookmark"

    def test_every_family_has_its_own_colour_and_icon(self):
        colours = [family[1] for family in kinds.FAMILIES.values()]
        icons = [family[2] for family in kinds.FAMILIES.values()]
        assert len(set(colours)) == len(colours)
        assert len(set(icons)) == len(icons)

    def test_every_icon_is_one_django_mvps_icon_set_names(self):
        from mvp.utils import BS5_ICONS

        names = {name.strip() for key in BS5_ICONS for name in key.split(",")}
        assert {family[2] for family in kinds.FAMILIES.values()} <= names
