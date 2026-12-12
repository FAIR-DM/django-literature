"""The filters above a list of references, each behind a toolbar dropdown (django-mvp-forms).

Type is a searchable list that stays open, year is a range (from, to), and language is a
searchable list of the languages the catalogue holds. The search box stays in the row.
"""

import django_filters
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Div, Field, Layout, Submit
from django import forms
from django.db.models import Q
from mvp_forms.layout import ToolbarDropdown
from mvp_forms.widgets import TomSelect, TomSelectMultiple

from literature.choices import ItemType
from literature.models import Item
from literature.ui.filters import SEARCH_FIELDS, CatalogueSearchFilter, annotate_issued

LANGUAGE_NAMES = {
    "en": "English", "de": "German", "fr": "French", "es": "Spanish", "it": "Italian",
    "pt": "Portuguese", "nl": "Dutch", "ja": "Japanese", "zh": "Chinese", "ru": "Russian",
}


class ReferenceFilterSet(django_filters.FilterSet):
    q = CatalogueSearchFilter(fields=SEARCH_FIELDS)
    type = django_filters.MultipleChoiceFilter(
        choices=ItemType.choices,
        label="Type",
        widget=TomSelectMultiple(placeholder="Search types", open_list=True, counted=True, none_text="Any type"),
    )
    year_from = django_filters.NumberFilter(method="filter_year_from", label="From")
    year_to = django_filters.NumberFilter(method="filter_year_to", label="To")
    language = django_filters.ChoiceFilter(
        label="Language",
        widget=TomSelect(placeholder="Search languages", open_list=True),
        empty_label="",
    )

    class Meta:
        model = Item
        fields: list[str] = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        languages = (
            Item.objects.exclude(language="").order_by("language").values_list("language", flat=True).distinct()
        )
        self.filters["language"].extra["choices"] = [
            (v, f"{LANGUAGE_NAMES.get(v.split('-')[0].lower(), v)} ({v})") for v in languages
        ]
        form = self.form
        form.fields["q"].widget.attrs.update({"placeholder": "Search titles, names, DOIs", "type": "search"})
        for name in ("year_from", "year_to"):
            form.fields[name].widget = forms.NumberInput({"placeholder": "Year", "min": 1000, "max": 2100})
        helper = FormHelper(form)
        helper.form_method = "get"
        # django-mvp's list view points every filter widget at form="filterForm".
        helper.form_id = "filterForm"
        helper.form_tag = True
        helper.form_show_labels = False
        helper.form_class = "flex flex-wrap items-start gap-2"
        helper.layout = Layout(
            Div(
                Field("q", wrapper_class="!p-0 !m-0 grow"),
                Submit("search", "Search", css_class="btn-neutral btn-sm"),
                css_class="flex items-start gap-2 w-full md:w-auto md:flex-1 md:min-w-60",
            ),
            ToolbarDropdown("type", size="sm"),
            ToolbarDropdown("year_from", "year_to", label="Year", size="sm"),
            ToolbarDropdown("language", size="sm", align="end"),
        )
        helper.form_size = "sm"
        form.helper = helper
        for name in ("year_from", "year_to"):
            form.fields[name].label = "From" if name == "year_from" else "To"

    def filter_year_from(self, queryset, name, value):
        return queryset.filter(issued__year__gte=int(value))

    def filter_year_to(self, queryset, name, value):
        return queryset.filter(issued__year__lte=int(value))

    def filter_queryset(self, queryset):
        return super().filter_queryset(annotate_issued(queryset)).distinct()

    @property
    def chosen(self) -> bool:
        data = self.form.data if self.is_bound else {}
        return any(data.get(k) for k in ("q", "type", "year_from", "year_to", "language"))


def scope_q(kind: str, value: str) -> Q:
    """References published in a journal, or by a publisher, matched on the stored text."""
    if kind == "journal":
        return Q(container_title__iexact=value)
    return Q(publisher__iexact=value)
