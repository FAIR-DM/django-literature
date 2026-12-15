"""URL configuration for the opt-in front end, included by the host at a prefix of its choice."""

from django.urls import path

from . import venues, views
from .catalogue import catalogue
from .scopes import JOURNAL, PUBLISHER

app_name = "literature"

urlpatterns = [
    # The one route whose view a project chooses (``LITERATURE["CATALOGUE_VIEW"]``).
    # Routes share one namespace, so the choice is made behind the name.
    path("", catalogue, name="item-list"),
    path("add/", views.ItemCreateView.as_view(), name="item-create"),
    path("import/", views.ItemImportView.as_view(), name="item-import"),
    # A GET rebuilds the report from the staged file, so reloading imports nothing.
    path(
        "import/preview/",
        views.ItemImportPreviewView.as_view(),
        name="item-import-preview",
    ),
    path(
        "import/restart/",
        views.ItemImportRestartView.as_view(),
        name="item-import-restart",
    ),
    # A route of its own, so only the staged file's token says which upload this POST means.
    path(
        "import/confirm/",
        views.ItemImportConfirmView.as_view(),
        name="item-import-confirm",
    ),
    path(
        "autocomplete/",
        views.ReferenceAutocompleteView.as_view(),
        name="item-autocomplete",
    ),
    path(
        "journals/",
        venues.VenueIndexView.as_view(kind=JOURNAL),
        name="journal-index",
    ),
    path(
        "journals/view/",
        venues.VenueDetailView.as_view(kind=JOURNAL),
        name="journal-detail",
    ),
    path(
        "publishers/",
        venues.VenueIndexView.as_view(kind=PUBLISHER),
        name="publisher-index",
    ),
    path(
        "publishers/view/",
        venues.VenueDetailView.as_view(kind=PUBLISHER),
        name="publisher-detail",
    ),
    # The JSON the sidebar pickers search.
    path("facets/", venues.FacetsView.as_view(), name="facets"),
    path("<int:pk>/", views.ItemDetailView.as_view(), name="item-detail"),
    path("<int:pk>/citation/", views.ItemCitationView.as_view(), name="item-citation"),
    # The same answer for a reference that is not saved yet, as the editor holds it.
    path(
        "citation/",
        views.ItemCitationDraftView.as_view(),
        name="item-citation-draft",
    ),
    # Finding a reference by an identifier: split a paste, then look each line up.
    path(
        "lookup/split/",
        views.LookupSplitView.as_view(),
        name="item-lookup-split",
    ),
    path("lookup/", views.LookupView.as_view(), name="item-lookup"),
    # Check an edited reference against the record its DOI names.
    path(
        "lookup/refill/",
        views.RefillView.as_view(),
        name="item-lookup-refill",
    ),
    # Spellings of stored names for the editor's contributor rows to suggest.
    path(
        "names/",
        views.ItemNameSuggestionsView.as_view(),
        name="item-name-suggestions",
    ),
    path(
        "<int:pk>/export/<str:kind>/",
        views.ItemExportView.as_view(),
        name="item-export",
    ),
    path(
        "citation-style/",
        views.CitationStyleView.as_view(),
        name="citation-style",
    ),
    path("<int:pk>/update/", views.ItemUpdateView.as_view(), name="item-update"),
    path("<int:pk>/delete/", views.ItemDeleteView.as_view(), name="item-delete"),
    path(
        "contributors/<int:pk>/",
        views.ContributorDetailView.as_view(),
        name="contributor-detail",
    ),
]
