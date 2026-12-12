from django.apps import AppConfig


class ReferencePagesConfig(AppConfig):
    """Prototype: the reference page and the editor, redesigned."""

    name = "reference_pages"
    default_auto_field = "django.db.models.BigAutoField"
    tailwind_css = "tailwind/index.css"

    def ready(self):
        from . import preferences  # noqa: F401 — registers the preference group
