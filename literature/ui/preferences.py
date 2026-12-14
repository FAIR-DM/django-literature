"""The citation style a signed-in person has chosen, stored with their preferences.

django-object-preferences imports this module while apps load, so the group is
registered with no import in ``apps.py``.
"""

from django import forms
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from object_preferences.registry import register

from literature.ui.citations import STYLES

DEFAULT_STYLE = STYLES[0][0]


@register(get_user_model(), name="citation", verbose_name=_("Citations"))
class CitationPreferences(forms.Form):
    """The style the reference page's citation bar opens in."""

    style = forms.ChoiceField(
        label=_("Citation style"),
        choices=STYLES,
        initial=DEFAULT_STYLE,
    )

    @classmethod
    def style_for(cls, user):
        """Return the style a person's citations are shown in.

        Args:
            user: The request's user, signed in or not.

        Returns:
            The stored style identifier, or the starting style for anyone who is
            signed out or has nothing stored that is one of the seven.
        """
        if not user.is_authenticated:
            return DEFAULT_STYLE
        stored = user.preferences["citation"]["style"]
        if stored in dict(STYLES):
            return stored
        return DEFAULT_STYLE
