"""URL configuration for the literature test suite."""

from django.urls import include, path

from literature.ui.views import ItemListView
from tests import pages

urlpatterns = [
    path("catalogue/", include("literature.ui.urls")),
    # Pins the card view directly, so shared list behaviour can be tested
    # against both presentations without re-reading LITERATURE["CATALOGUE_VIEW"]
    # (FS-008 US-8). That setting itself is covered in tests/test_ui/test_catalogue.py.
    path("catalogue/cards/", ItemListView.as_view(), name="item-list-cards"),
    # Pages that draw the reference picker, for the browser tests (FS-015).
    path("pickers/open/", pages.open_picker, name="picker-open"),
    path("pickers/restricted/", pages.restricted_pickers, name="picker-restricted"),
    path("pickers/formset/", pages.formset_pickers, name="picker-formset"),
]
