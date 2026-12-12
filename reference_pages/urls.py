"""The prototype's pages, mounted ahead of the catalogue's own at the same addresses."""

from django.urls import path

from . import views

app_name = "reference_pages"

urlpatterns = [
    path("lookup/", views.LookupView.as_view(), name="lookup"),
    path("cite-style/", views.CitationStyleView.as_view(), name="cite-style"),
]

# Same paths and names as the catalogue's, so every link in the catalogue lands here.
from . import importing  # noqa: E402

overrides = [
    path("catalogue/import/", importing.ImportStartView.as_view()),
    path("catalogue/import/preview/", importing.ImportPreviewView.as_view()),
    path("catalogue/add/", views.ReferenceCreateView.as_view()),
    path("catalogue/<int:pk>/", views.ReferenceDetailView.as_view()),
    path("catalogue/<int:pk>/update/", views.ReferenceUpdateView.as_view()),
]
