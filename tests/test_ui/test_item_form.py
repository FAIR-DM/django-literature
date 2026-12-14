"""Tests for the add and edit page's markup: ``literature/ui/item_form.html``.

What the page's script reads is checked here: the JSON documents, the translated sentences,
the seams and the switches the view sets. How the page looks is not.
"""

import json
import re
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import reverse

from literature.ui import fieldgroups, views
from tests.factories import ItemFactory, UserFactory

UI_DIR = Path(__file__).resolve().parents[2] / "literature" / "ui"
SCRIPT = UI_DIR / "static" / "literature" / "item-form.js"
TEMPLATES = UI_DIR / "templates"

DOCUMENT_RE = r'<script id="{id}" type="application/json">(.*?)</script>'


def embedded(response, document):
    """Return the JSON document the page embeds under *document*."""
    found = re.search(
        DOCUMENT_RE.format(id=document), response.content.decode(), re.DOTALL
    )
    assert found, f"the page embeds no {document}"
    return json.loads(found.group(1))


def attribute(response, name):
    """Return the value of the first ``name="..."`` attribute on the page."""
    found = re.search(rf'\b{name}="([^"]*)"', response.content.decode())
    return found.group(1) if found else None


@pytest.fixture
def add_page(client):
    return client.get(reverse("literature:item-create"))


@pytest.fixture
def edit_page(client):
    item = ItemFactory(title="A reference", citation_key="Doe2020")
    return client.get(reverse("literature:item-update", args=[item.pk]))


class TestStartScreen:
    def test_adding_opens_on_the_start_screen_with_a_tile_per_common_type(
        self, add_page
    ):
        html = add_page.content.decode()
        assert attribute(add_page, "data-mode") == "start"
        for value in fieldgroups.COMMON_TYPES:
            assert f'data-editor-type="{value}"' in html

    def test_a_type_in_the_address_opens_the_form(self, client):
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert attribute(response, "data-mode") == "edit"

    def test_the_seam_for_finding_a_reference_is_there_and_empty(self, add_page):
        assert '<div data-editor-seam="find"></div>' in add_page.content.decode()

    def test_editing_has_no_start_screen(self, edit_page):
        assert "data-editor-start" not in edit_page.content.decode()


class TestEditPage:
    def test_the_seam_for_checking_a_reference_is_there_and_empty(self, edit_page):
        assert '<div data-editor-seam="refill"></div>' in edit_page.content.decode()

    def test_the_page_opens_on_the_form(self, edit_page):
        assert attribute(edit_page, "data-mode") == "edit"

    def test_the_stored_reference_is_embedded_as_state(self, edit_page):
        assert embedded(edit_page, "literature-editor-state")["fields"]["title"] == (
            "A reference"
        )

    def test_the_layout_tables_and_the_problems_are_embedded(self, edit_page):
        assert "typeGroupsForSelect" in embedded(edit_page, "literature-editor-config")
        assert embedded(edit_page, "literature-editor-errors") == {}

    def test_a_title_cannot_close_the_embedding_script(self, client):
        title = "</script><script>alert(1)</script>"
        item = ItemFactory(title=title)
        response = client.get(reverse("literature:item-update", args=[item.pk]))
        assert "</script><script>alert" not in response.content.decode()
        assert embedded(response, "literature-editor-state")["fields"]["title"] == title

    def test_the_script_is_told_where_to_ask_for_names_and_for_the_draft(
        self, edit_page
    ):
        assert attribute(edit_page, "data-name-suggestions-url") == reverse(
            "literature:item-name-suggestions"
        )
        assert attribute(edit_page, "data-draft-url") == reverse(
            "literature:item-citation-draft"
        )


class TestSwitches:
    @pytest.mark.parametrize("shown", [True, False])
    def test_the_help_line_follows_show_help_text(self, client, monkeypatch, shown):
        monkeypatch.setattr(views.ItemCreateView, "show_help_text", shown)
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert ("data-editor-help" in response.content.decode()) is shown
        assert attribute(response, "data-show-help") == ("true" if shown else "false")

    def test_the_footer_carries_the_preview_by_default(self, edit_page):
        html = edit_page.content.decode()
        assert "data-editor-preview-rail" not in html
        assert "data-editor-savebar" in html

    def test_the_rail_carries_the_preview_when_the_view_says_so(
        self, client, monkeypatch
    ):
        monkeypatch.setattr(views.ItemCreateView, "preview_position", "rail")
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert "data-editor-preview-rail" in response.content.decode()


class TestDelete:
    def test_the_rail_offers_delete_to_someone_who_may_delete(self, edit_page):
        assert "data-editor-delete" in edit_page.content.decode()

    def test_the_rail_offers_no_delete_to_someone_who_may_not(self, db):
        user = UserFactory(username="changer")
        user.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label="literature", codename="change_item"
            )
        )
        changer = Client()
        changer.force_login(user)
        item = ItemFactory()
        response = changer.get(reverse("literature:item-update", args=[item.pk]))
        assert "data-editor-delete" not in response.content.decode()


class TestTranslatedSentences:
    """The script holds no wording: it asks the page for each sentence by its key."""

    KEY = re.compile(r"^[a-z]+(\.[a-z]+)+$")

    def asked_for(self):
        """Return every sentence key the script and the templates ask for."""
        script = re.sub(r"^\s*//.*$", "", SCRIPT.read_text(), flags=re.MULTILINE)
        templates = [
            path.read_text()
            for path in [
                *TEMPLATES.rglob("editor_*.html"),
                *TEMPLATES.rglob("item_form.html"),
            ]
        ]
        stems = set(re.findall(r"plural\(['\"]([a-z.]+)['\"]", script))
        keys = {f"{stem}.{form}" for stem in stems for form in ("one", "other")}
        keys.update(text for text in script.split('"') if self.KEY.match(text))
        for source in templates:
            keys.update(re.findall(r"\bt\('([a-z.]+)'", source))
            for stem in re.findall(r"plural\('([a-z.]+)'", source):
                keys.update({f"{stem}.one", f"{stem}.other"})
        return keys - stems

    def test_every_sentence_asked_for_is_on_the_page(self, edit_page):
        on_page = set(re.findall(r'data-string="([^"]+)"', edit_page.content.decode()))
        assert not self.asked_for() - on_page
