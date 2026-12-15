"""AppConfig for the opt-in catalogue front end."""

from django.apps import AppConfig
from django.core.checks import register
from django.utils.translation import gettext_lazy as _


class LiteratureUIConfig(AppConfig):
    """Django AppConfig for the opt-in catalogue front end."""

    name = "literature.ui"
    label = "literature_ui"
    verbose_name = _("Literature UI")
    #: Read by django-mvp's ``mvp_tailwind`` command, so a project's build styles every class the catalogue writes.
    tailwind_css = "tailwind/index.css"

    def ready(self):
        """Register the check on the lookup settings."""
        from literature.ui.checks import check_lookup_settings

        register(check_lookup_settings)
