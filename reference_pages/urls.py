"""The prototype's pages, mounted ahead of the catalogue's own at the same addresses."""

from django.urls import path

from . import views

app_name = "reference_pages"

urlpatterns = [
    path("lookup/", views.LookupView.as_view(), name="lookup"),
    path("cite-style/", views.CitationStyleView.as_view(), name="cite-style"),
]

# Same paths and names as the catalogue's, so every link in the catalogue lands here.
overrides = [
    path("catalogue/add/", views.ReferenceCreateView.as_view()),
    path("catalogue/<int:pk>/", views.ReferenceDetailView.as_view()),
    path("catalogue/<int:pk>/update/", views.ReferenceUpdateView.as_view()),
]
