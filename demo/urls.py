"""URL configuration for the demo project."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from mvp.mounted import mount

from literature.ui.mounted import LiteratureApp

# The catalogue is the demo's whole site, so it is mounted as the main app and
# its menu is the sidebar.
literature = LiteratureApp()

urlpatterns = [
    path("admin/", admin.site.urls),
    # django-mvp's own pages: the development sign-in and sign-out, and the Account Center.
    path("", include("mvp.urls")),
    mount("catalogue/", literature, main=True),
    path("", RedirectView.as_view(pattern_name="literature:item-list"), name="home"),
]

if settings.LIVE_RELOAD:
    urlpatterns += [path("__reload__/", include("django_browser_reload.urls"))]
