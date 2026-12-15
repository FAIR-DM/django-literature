"""Tests for the stored citation style (``literature/ui/preferences.py``)."""

from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from object_preferences.registry import registry

from literature.ui.citations import STYLES
from literature.ui.preferences import CitationPreferences
from tests.factories import UserFactory


class TestCitationPreferences:
    def test_a_stored_value_that_is_not_a_style_is_not_trusted(self):
        user = SimpleNamespace(
            is_authenticated=True, preferences={"citation": {"style": "bogus"}}
        )
        assert CitationPreferences.style_for(user) == "apa"

    def test_the_user_model_holds_a_citation_group_of_the_seven_styles_in_order(self):
        group = registry.get_group(get_user_model(), "citation")
        choices = group.form_class().fields["style"].choices
        assert group.form_class is CitationPreferences
        assert [(value, str(label)) for value, label in choices] == [
            (value, str(label)) for value, label in STYLES
        ]

    def test_an_anonymous_reader_gets_apa(self):
        assert CitationPreferences.style_for(AnonymousUser()) == "apa"

    def test_a_user_with_nothing_stored_gets_apa(self, db):
        assert CitationPreferences.style_for(UserFactory()) == "apa"

    def test_a_stored_style_is_read_back(self, db):
        user = UserFactory()
        user.preferences.change("citation", style="nature")
        user.preferences.save()
        user.refresh_from_db()
        assert CitationPreferences.style_for(user) == "nature"

    def test_a_change_saved_for_one_user_affects_no_other(self, db):
        first, second = UserFactory(), UserFactory()
        first.preferences.change("citation", style="ieee")
        first.preferences.save()
        second.refresh_from_db()
        assert CitationPreferences.style_for(second) == "apa"
