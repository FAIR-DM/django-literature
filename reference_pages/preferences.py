"""The citation style a signed-in reader last chose, kept with their other preferences."""

from django import forms
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from object_preferences.registry import register

STYLES = [
    ("apa", "APA"),
    ("chicago-author-date", "Chicago"),
    ("harvard-cite-them-right", "Harvard"),
    ("modern-language-association", "MLA"),
    ("ieee", "IEEE"),
    ("vancouver", "Vancouver"),
    ("nature", "Nature"),
]


@register(get_user_model(), name="citation", verbose_name=_("Citations"))
class CitationPreferences(forms.Form):
    style = forms.ChoiceField(label=_("Citation style"), choices=STYLES, initial="apa")
