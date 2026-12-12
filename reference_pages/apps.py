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

        from literature.ui.views import ItemTableView

        from .filters import ReferenceFilterSet, ReferenceTableFilterSet

        # Every list of references: the card, and the same filter toolbar as the contributor,
        # journal and publisher pages.
        ItemListView.list_item_template = "reference_pages/_reference_card.html"
        ItemListView.filterset_class = ReferenceFilterSet
        ItemListView.template_name = "reference_pages/card_list_page.html"
        # The prototype draws the toolbar itself; django-mvp only needs to know about the search.
        ItemListView.toolbar_filters = ["q"]
        ItemTableView.filterset_class = ReferenceTableFilterSet
        ItemTableView.template_name = "reference_pages/table_page.html"
        ItemTableView.toolbar_filters = ["q"]
        LiteratureMenu.append(MenuItem(name="refpages-journals", view_name="refpages-journals", extra_context={"label": "Journals", "icon": "document"}))
        LiteratureMenu.append(MenuItem(name="refpages-publishers", view_name="refpages-publishers", extra_context={"label": "Publishers", "icon": "folder"}))
