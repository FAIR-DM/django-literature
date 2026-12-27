"""Search and filter definitions for the catalogue, shared by both presentations.

Specified in FS-008 (#96).
"""

import django_filters
from crispy_forms.helper import FormHelper
from crispy_forms.layout import HTML, Div, Field, Layout
from django import forms
from django.db.models import Count, Max, OuterRef, Subquery
from django.utils.translation import get_language_info
from django.utils.translation import gettext_lazy as _
from django_filters import fields as filter_fields
from mvp.filters import SearchFilter
from mvp_forms.layout import Join, StrictButton, ToolbarDropdown

from literature.choices import DateType, ItemType
from literature.importers.normalizers import IdentifierNormalizer
from literature.models import Item, ItemDate

#: The ORM paths a catalogue search matches: the item's identity and title fields,
#: every contributor's name parts whatever the role, and its identifiers.
SEARCH_FIELDS = [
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


class CatalogueSearchFilter(SearchFilter):
    """django-mvp's search, with each word read as a DOI would be stored.

    A DOI pasted with its ``https://doi.org/`` address or a ``doi:`` label in
    front finds the reference that stores the bare DOI. A word that is only
    such a prefix searches nothing.
    """

    def filter(self, qs, value):
        """Strip DOI prefixes from each word, then search as django-mvp does."""
        words = (
            IdentifierNormalizer.normalize_doi(word) for word in (value or "").split()
        )
        return super().filter(qs, " ".join(word for word in words if word))


def annotate_issued(queryset):
    """Annotate ``issued`` from the ``issued`` date slot's ``begin``.

    A ``Subquery`` rather than a join, as a join multiplies the rows of an item
    carrying more than one ``ItemDate`` and corrupts a paginator's count.

    Args:
        queryset: The ``Item`` queryset to annotate.

    Returns:
        The queryset with an ``issued`` annotation.
    """
    issued_begin = ItemDate.objects.filter(
        item=OuterRef("pk"), date_type=DateType.ISSUED
    ).values("begin")[:1]
    return queryset.annotate(issued=Subquery(issued_begin))


#: The search box's wrapper: full width on a phone, growing beside the dropdowns.
TOOLBAR_SEARCH_CLASSES = (
    "w-full md:w-auto md:flex-1 md:min-w-72 "
    "[&_.join]:w-full [&_.join>*:first-child]:grow"
)


class TickListWidget(forms.CheckboxSelectMultiple):
    """Tick boxes that accept a bare stored value as well as a list of them.

    ``CheckboxSelectMultiple`` reads a list from a ``QueryDict`` but a bare value
    from a plain ``dict``, and ``ItemFilterSet`` is also built directly from a
    ``dict``. A blank entry is dropped because ``?type=`` must mean no filter.
    """

    def value_from_datadict(self, data, files, name):
        """Widen a bare stored value to a one-item list, and drop blank entries."""
        value = super().value_from_datadict(data, files, name)
        if isinstance(value, str):
            value = [value]
        return [v for v in value if v] if value else value


class TickListField(filter_fields.MultipleChoiceField):
    """Ticks for the values a scope holds, accepting any value that might be stored.

    The offered choices are only the values present on the page, so a bookmark
    carrying a value the page holds none of narrows it to nothing rather than being
    dropped as an invalid choice and showing every reference.
    """

    widget = TickListWidget

    def valid_value(self, value):
        """Accept any value."""
        return True


class TickListFilter(django_filters.MultipleChoiceFilter):
    """One or more stored values, any of which may match, through ``TickListField``."""

    field_class = TickListField


class YearFilter(django_filters.Filter):
    """One end of a range of issued years, through an integer a date can hold."""

    field_class = forms.IntegerField

    def __init__(self, *args, **kwargs):
        super().__init__(*args, min_value=1, max_value=9999, **kwargs)


def language_name(code):
    """Name a language by its code.

    Args:
        code: The stored language code, such as ``en`` or ``pt-BR``.

    Returns:
        The language's name, or the code itself when Django has no name for it.
    """
    try:
        return str(get_language_info(code.split("-")[0].lower())["name_translated"])
    except KeyError:
        return code


def counted(scope, field, label, *, newest_first=False):
    """Count the values of ``field`` a scope holds, each with how many.

    Counts distinct references: a scope reached through a contributor joins one row
    per credit.

    Args:
        scope: The ``Item`` queryset the page lists.
        field: The ``Item`` field to count.
        label: Turns a stored value into the words that name it.
        newest_first: Break ties by the newest reference holding the value, not by its
            name.

    Returns:
        ``(value, "Name (n)")`` pairs, most held first.
    """
    rows = (
        Item.objects.filter(pk__in=scope.order_by().values("pk"))
        .exclude(**{field: ""})
        .order_by()
        .values(field)
        .annotate(held=Count("pk"), newest=Max("created"))
    )
    ranked = sorted(
        (
            (row[field], str(label(row[field])), row["held"], row["newest"])
            for row in rows
        ),
        key=lambda entry: (
            -entry[2],
            -entry[3].timestamp() if newest_first else 0,
            entry[1],
        ),
    )
    return [(value, f"{name} ({held})") for value, name, held, newest in ranked]


class ItemFilterSet(django_filters.FilterSet):
    """The search and filters above every list of references (FS-008 US-3, US-4, #96).

    Type and language are tick lists of the values the scope holds, with how many of
    each; the issued year is a range. Search covers contributor names, so there is no
    separate contributor filter. The filter form carries the toolbar it is drawn as.
    """

    q = CatalogueSearchFilter(fields=SEARCH_FIELDS)

    # Any of several, so "articles or chapters, from 2019" widens the type while the
    # year narrows it.
    type = TickListFilter(label=_("Type"))
    year_from = YearFilter(
        field_name="issued__year", lookup_expr="gte", label=_("From")
    )
    year_to = YearFilter(field_name="issued__year", lookup_expr="lte", label=_("To"))
    language = TickListFilter(label=_("Language"))

    class Meta:
        model = Item
        fields: list[str] = []

    def __init__(self, data=None, queryset=None, **kwargs):
        super().__init__(data, queryset, **kwargs)
        types = dict(ItemType.choices)
        self.filters["type"].extra["choices"] = counted(
            self.queryset, "type", lambda value: types.get(value, value)
        )
        self.filters["language"].extra["choices"] = counted(
            self.queryset, "language", language_name, newest_first=True
        )
        self.form.helper = self.toolbar()

    def toolbar(self):
        """Return the helper that draws the form."""
        form = self.form
        search = form.fields["q"].widget
        search.input_type = "search"
        search.attrs["placeholder"] = _("Search titles, names, DOIs")
        for name, placeholder in (("year_from", _("From")), ("year_to", _("To"))):
            form.fields[name].widget = forms.NumberInput(
                {
                    "placeholder": placeholder,
                    "min": 1,
                    "max": 9999,
                    "class": "flex-1 min-w-0",
                }
            )
        helper = FormHelper(form)
        helper.form_method = "get"
        # django-mvp points every filter widget at form="filterForm".
        helper.form_id = "filterForm"
        helper.form_show_labels = False
        helper.form_class = "flex flex-wrap items-center gap-2"
        dropdowns = []
        if self.filters["type"].extra["choices"]:
            dropdowns.append(ToolbarDropdown("type", label=_("Type")))
        dropdowns.append(
            ToolbarDropdown(
                Join("year_from", HTML("&ndash;"), "year_to"), label=_("Year")
            )
        )
        if self.filters["language"].extra["choices"]:
            dropdowns.append(
                ToolbarDropdown("language", label=_("Language"), align="end")
            )
        helper.layout = Layout(
            Div(
                Join(
                    Field("q", css_class="grow"),
                    StrictButton(_("Search"), type="submit", css_class="btn-primary"),
                    css_class="w-full",
                ),
                css_class=TOOLBAR_SEARCH_CLASSES,
            ),
            *dropdowns,
        )
        return helper

    def filter_queryset(self, queryset):
        """Annotate ``issued`` and return each match once."""
        # Annotated unconditionally so ItemTable.order_issued can always sort on it, and
        # distinct() here because the search paths through item_names can multiply rows.
        queryset = annotate_issued(queryset)
        return super().filter_queryset(queryset).distinct()


class ItemTableFilterSet(ItemFilterSet):
    """The catalogue's filters plus the table's own ordering, carried by the form.

    The table sorts through django-tables2's ``sort`` query parameter. The
    filter form is a plain GET form, so a hidden field here keeps the chosen
    column order when the form is submitted again.
    """

    sort = django_filters.CharFilter(
        method="filter_sort",
        label=_("Sort"),
        widget=forms.HiddenInput(),
        required=False,
    )

    def toolbar(self):
        """Return the same toolbar, with the table's ordering carried through it."""
        helper = super().toolbar()
        helper.layout.append(Field("sort"))
        return helper

    def filter_sort(self, queryset, name, value):
        """Leave the queryset alone; ``sort`` only round-trips the table's ordering.

        Args:
            queryset: The queryset, returned unchanged.
            name: The filter's name. Unused.
            value: The chosen column order. Unused.

        Returns:
            The queryset.
        """
        return queryset
