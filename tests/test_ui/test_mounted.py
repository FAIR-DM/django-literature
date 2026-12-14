"""The catalogue as a django-mvp mounted app."""

from django.contrib.auth.models import AnonymousUser, Permission
from django.test import RequestFactory

from literature.ui.mounted import LiteratureApp, LiteratureMenu, can_add


class TestLiteratureApp:
    def test_lands_on_the_catalogue(self):
        app = LiteratureApp()
        assert app.landing == "literature:item-list"
        assert app.urls == "literature.ui.urls"
        assert app.menu is LiteratureMenu

    def test_its_menu_lists_the_catalogue_add_import_journals_and_publishers(self):
        assert [item.view_name for item in LiteratureMenu.children] == [
            "literature:item-list",
            "literature:item-create",
            "literature:item-import",
            "literature:journal-index",
            "literature:publisher-index",
        ]


class TestCanAdd:
    def test_refuses_a_visitor_who_is_not_signed_in(self):
        request = RequestFactory().get("/")
        request.user = AnonymousUser()
        assert can_add(request) is False

    def test_refuses_a_user_without_the_add_permission(self, db, django_user_model):
        request = RequestFactory().get("/")
        request.user = django_user_model.objects.create_user("reader")
        assert can_add(request) is False

    def test_allows_a_user_with_the_add_permission(self, db, django_user_model):
        user = django_user_model.objects.create_user("editor")
        user.user_permissions.add(Permission.objects.get(codename="add_item"))
        request = RequestFactory().get("/")
        request.user = django_user_model.objects.get(pk=user.pk)
        assert can_add(request) is True
