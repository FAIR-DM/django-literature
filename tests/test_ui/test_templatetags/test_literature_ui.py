"""Tests for ``literature/ui/templatetags/literature_ui.py``."""

import pytest

from literature.choices import ItemType
from literature.ui import kinds
from literature.ui.templatetags.literature_ui import (
    CARD_NAMES,
    highlighted_after_card_names,
    name_text,
    type_icon,
    type_variant,
)
from tests.factories import NameFactory


class TestTypeFilters:
    def test_the_variant_is_the_kinds_own(self):
        assert type_variant(ItemType.BOOK) == kinds.variant(ItemType.BOOK)

    def test_the_icon_is_the_kinds_own(self):
        assert type_icon(ItemType.BOOK) == kinds.icon(ItemType.BOOK)


@pytest.mark.django_db
class TestNameText:
    def test_reads_given_name_first(self):
        assert name_text(NameFactory(family="Vaswani", given="Ashish")) == (
            "Ashish Vaswani"
        )


@pytest.mark.django_db
class TestHighlightedAfterCardNames:
    @pytest.fixture
    def names(self):
        return [NameFactory(family=f"Family{n:02}") for n in range(CARD_NAMES + 3)]

    def test_names_the_highlighted_ones_past_the_limit_with_their_place(self, names):
        late = names[CARD_NAMES + 1]
        found = highlighted_after_card_names(names, [late.pk])
        assert found == [(CARD_NAMES + 2, late)]

    def test_leaves_out_a_highlighted_name_the_card_already_shows(self, names):
        assert highlighted_after_card_names(names, [names[0].pk]) == []

    def test_no_highlight_names_nobody(self, names):
        assert highlighted_after_card_names(names, None) == []
