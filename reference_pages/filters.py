"""The filters above a list of references, each behind a toolbar dropdown (django-mvp-forms).

The search is one joined input and button. Type and language list only the values the
references on this page hold, each with how many, as ticks: a contributor or a journal rarely
spans more than a few of either, so a search box over forty-five types was more control than the
choice needs. Year is one joined range, from and to.
"""

from collections import Counter

import django_filters
from crispy_forms.helper import FormHelper
from crispy_forms.layout import HTML, Div, Field, Layout
from django import forms
from django.db.models import Q
from mvp_forms.layout import Join, StrictButton, ToolbarDropdown

from literature.choices import ItemType
from literature.models import Item
from literature.ui.filters import SEARCH_FIELDS, CatalogueSearchFilter, annotate_issued

LANGUAGE_NAMES = {
    "en": "English", "de": "German", "fr": "French", "es": "Spanish", "it": "Italian",
    "pt": "Portuguese", "nl": "Dutch", "ja": "Japanese", "zh": "Chinese", "ru": "Russian",
}


class ReferenceFilterSet(django_filters.FilterSet):
    q = CatalogueSearchFilter(fields=SEARCH_FIELDS)
    type = django_filters.MultipleChoiceFilter(label="Type", widget=forms.CheckboxSelectMultiple)
    year_from = django_filters.NumberFilter(method="filter_year_from", label="From")
    year_to = django_filters.NumberFilter(method="filter_year_to", label="To")
    language = django_filters.MultipleChoiceFilter(label="Language", widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Item
        fields: list[str] = []

    def __init__(self, data=None, queryset=None, **kwargs):
        super().__init__(data, queryset, **kwargs)
        scope = self.queryset if self.queryset is not None else Item.objects.all()
        types = Counter(scope.values_list("type", flat=True))
        labels = dict(ItemType.choices)
        self.filters["type"].extra["choices"] = [
            (t, f"{labels.get(t, t)} ({n})") for t, n in sorted(types.items(), key=lambda kv: (-kv[1], str(labels.get(kv[0], kv[0]))))
        ]
        langs = Counter(v for v in scope.values_list("language", flat=True) if v)
        self.filters["language"].extra["choices"] = [
            (v, f"{LANGUAGE_NAMES.get(v.split('-')[0].lower(), v)} ({n})") for v, n in langs.most_common()
        ]
        form = self.form
        form.fields["q"].widget.attrs.update({"placeholder": "Search titles, names, DOIs", "type": "search"})
        for name, holder in (("year_from", "From"), ("year_to", "To")):
            form.fields[name].widget = forms.NumberInput({"placeholder": holder, "min": 1000, "max": 2100, "class": "flex-1 min-w-0"})
        helper = FormHelper(form)
        helper.form_method = "get"
        # django-mvp's list view points every filter widget at form="filterForm".
        helper.form_id = "filterForm"
        helper.form_show_labels = False
        helper.form_class = "flex flex-wrap items-center gap-2"
        dropdowns = []
        if self.filters["type"].extra["choices"]:
            dropdowns.append(ToolbarDropdown("type", label="Type"))
        dropdowns.append(ToolbarDropdown(Join("year_from", HTML("–"), "year_to"), label="Year"))
        if self.filters["language"].extra["choices"]:
            dropdowns.append(ToolbarDropdown("language", label="Language", align="end"))
        helper.layout = Layout(
            Div(
                Join(Field("q", css_class="grow"), StrictButton("Search", type="submit", css_class="btn-primary"), css_class="w-full"),
                css_class="w-full md:w-auto md:flex-1 md:min-w-72 [&_.join]:w-full [&_.join>*:first-child]:grow",
            ),
            *dropdowns,
        )
        form.helper = helper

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


class ReferenceTableFilterSet(ReferenceFilterSet):
    """The same filters for the table, which also carries the chosen column order in the form."""

    sort = django_filters.CharFilter(method="keep_sort", widget=forms.HiddenInput(), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.form.helper.layout.append(Field("sort"))

    def keep_sort(self, queryset, name, value):
        return queryset
