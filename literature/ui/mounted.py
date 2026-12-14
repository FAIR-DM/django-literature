"""The catalogue as a django-mvp mounted app.

A project mounts it with one line and gets the catalogue's own sidebar menu
on every catalogue page::

    from mvp.mounted import mount
    from literature.ui.mounted import LiteratureApp

    literature = LiteratureApp()
    urlpatterns = [mount("literature/", literature)]

and adds its entry to the project's own menu with
``AppMenu.append(literature.menu_item())``.
"""

from django.utils.translation import gettext_lazy as _
from flex_menu import Menu, MenuItem
from mvp.mounted import MountedApp

from literature.ui.views import ADD_PERMISSION


def can_add(request, **kwargs):
    """Show an entry only to someone who may add references."""
    return request.user.has_perm(ADD_PERMISSION)


LiteratureMenu = Menu(
    "LiteratureMenu",
    children=[
        MenuItem(
            name="literature-references",
            view_name="literature:item-list",
            extra_context={"label": _("Publications"), "icon": "bookmark"},
        ),
        MenuItem(
            name="literature-add",
            view_name="literature:item-create",
            check=can_add,
            extra_context={"label": _("Add a reference"), "icon": "add"},
        ),
        MenuItem(
            name="literature-import",
            view_name="literature:item-import",
            check=can_add,
            extra_context={"label": _("Import references"), "icon": "import"},
        ),
        MenuItem(
            name="literature-journals",
            view_name="literature:journal-index",
            extra_context={"label": _("Journals"), "icon": "document"},
        ),
        MenuItem(
            name="literature-publishers",
            view_name="literature:publisher-index",
            extra_context={"label": _("Publishers"), "icon": "folder"},
        ),
    ],
    extra_context={"label": _("Literature")},
)


class LiteratureApp(MountedApp):
    """The reference catalogue: browse, add, import and edit references."""

    name = _("Literature")
    icon = "bookmark"
    description = _("The papers, books and datasets the project cites.")
    menu = LiteratureMenu
    urls = "literature.ui.urls"
    landing = "literature:item-list"
