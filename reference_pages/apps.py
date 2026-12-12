from django.apps import AppConfig


class ReferencePagesConfig(AppConfig):
    """Prototype: the reference page and the editor, redesigned."""

    name = "reference_pages"
    default_auto_field = "django.db.models.BigAutoField"
    tailwind_css = "tailwind/index.css"

    def ready(self):
        from . import preferences  # noqa: F401 — registers the preference group

        # Every card list of references uses the prototype's card.
        from flex_menu import MenuItem

        from literature.ui.mounted import LiteratureMenu
        from literature.ui.views import ItemListView

        ItemListView.list_item_template = "reference_pages/_reference_card.html"
        LiteratureMenu.append(MenuItem(name="refpages-journals", view_name="refpages-journals", extra_context={"label": "Journals", "icon": "document"}))
        LiteratureMenu.append(MenuItem(name="refpages-publishers", view_name="refpages-publishers", extra_context={"label": "Publishers", "icon": "folder"}))
