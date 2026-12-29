"""Tests for ``literature/ui/views.py``."""

import html
import json
import os
import re
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import urljoin

import django_filters
import pytest
from crispy_forms.layout import Field
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.template.loader import get_template
from django.test import Client, RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from playwright.sync_api import expect

import literature
from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.converters import from_csl_json, to_csl_json
from literature.models import Item, ItemDate, ItemIdentifier, ItemName, Name
from literature.ui.citations import STYLES, CitationFormatter
from literature.ui.contributors import name_text
from literature.ui.editor import EditorState
from literature.ui.exports import ItemExport
from literature.ui.fieldgroups import COMMON_TYPES, FieldLabels
from literature.ui.filters import ItemFilterSet, ItemTableFilterSet
from literature.ui.importing import FORMAT_EXTENSIONS
from literature.ui.staging import RETENTION_WINDOW, StagedUpload
from literature.ui.views import (
    SEARCH_LIMIT,
    ContributorDetailView,
    ItemCreateView,
    ItemListView,
    ItemTableView,
)
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
    UserFactory,
)
from tests.test_ui.conftest import in_browser

#: Real, single-entry fixtures rather than hand-rolled minimal ones — one
#: DOI-bearing article, shared by the BibTeX and RIS upload scenarios below.
DATA_DIR = Path(__file__).resolve().parents[1] / "data"

#: A minimal, valid RIS entry. Not ``tests/data/publication.ris``, whose ``Y2``
#: tag ("1/26/2023") trips a date-parsing defect in ``literature.importers.ris``.
RIS_ONE_GOOD_ENTRY = """TY  - JOUR
AU  - Doe, Jane
TI  - A Working RIS Reference
PY  - 2020
JO  - Journal of Testing
ER  -
"""

#: A RIS file mixing an entry that converts with one the format's contract
#: refuses: the second record's missing ``TY`` tag is ``RISFormat``'s own
#: documented ``EntryError``, not an incidental malformation.
RIS_ONE_GOOD_ONE_BAD = """TY  - JOUR
AU  - Doe, Jane
TI  - A Working RIS Reference
PY  - 2020
JO  - Journal of Testing
ER  -

AU  - Roe, Jan
T1  - A Record With No Reference Type
ER  -
"""


#: What each list page costs in queries, whatever the number of rows it shows.
CARD_LIST_QUERIES = 11
TABLE_QUERIES = 10
CONTRIBUTOR_PAGE_QUERIES = 19
AUTOCOMPLETE_QUERIES = 6


def rendered_page_link(content, page_number):
    """Return the unescaped ``href`` of the rendered link to ``page_number``.

    Read from the markup, so the test follows the address a reader's click carries. Unescaped
    because ``{% querystring %}`` writes ``&amp;page=2``, which the test client would read as a
    parameter named ``amp;page``.
    """
    match = re.search(rf'<a\b[^>]*href="([^"]*)"[^>]*>\s*{page_number}\s*</a>', content)
    assert match, f"no rendered link to page {page_number}"
    return html.unescape(match.group(1))


def rendered_sort_link(content, column_name):
    """Return the unescaped ``href`` of the rendered link that sorts by ``column_name``."""
    match = re.search(
        rf'<a\b[^>]*href="([^"]*[?&;]sort=-?{re.escape(column_name)}\b[^"]*)"', content
    )
    assert match, f"no rendered sort link for column {column_name!r}"
    return html.unescape(match.group(1))


def rendered_filter_form_data(response, **overrides):
    """Build a GET query dict from a rendered page's own filter form.

    Starts from what the bound form carries, hidden fields included, so it submits exactly what
    the filter modal would.
    """
    form = response.context["filter"].form
    data = {name: (form[name].value() or "") for name in form.fields}
    data.update(overrides)
    return data


#: Both catalogue presentations, so a "both presentations owe this" test
#: is one parametrized method rather than two near-identical
#: ones. ``literature:item-list`` is the table; the card is
#: reachable at the test urlconf's own second route.
CATALOGUE_ROUTES = ["literature:item-list", "item-list-cards"]


class TestItemListView:
    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_lists_items_most_recently_added_first(self, client, db, route_name):
        older = ItemFactory(title="Older Reference")
        newer = ItemFactory(title="Newer Reference")
        response = client.get(reverse(route_name))
        content = response.content.decode()
        assert content.index("Newer Reference") < content.index("Older Reference")

    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_page_holds_no_more_than_paginate_by_items_whatever_the_catalogue_size(
        self, client, db, route_name
    ):
        ItemFactory.create_batch(30)
        response = client.get(reverse(route_name))
        if route_name == "literature:item-list":
            # The table route's own page: at 0.19.1
            # MVPTableViewMixin.paginate_queryset() leaves the queryset
            # whole and republishes the page from the table, so
            # object_list there is the whole catalogue, not one page of it.
            assert len(response.context["table"].page.object_list) == 24
        else:
            assert len(response.context["object_list"]) == 24

    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_pagination_states_position_and_offers_navigation(
        self, client, db, route_name
    ):
        ItemFactory.create_batch(30)
        response = client.get(reverse(route_name))
        content = response.content.decode()
        assert "1\u201324 of 30" in content
        assert 'href="?page=2"' in content

    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_page_number_past_the_end_is_a_404(self, client, db, route_name):
        ItemFactory()
        response = client.get(reverse(route_name), {"page": 999})
        assert response.status_code == 404

    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_each_row_links_to_that_items_page(self, client, db, route_name):
        item = ItemFactory(title="A Linked Reference")
        response = client.get(reverse(route_name))
        content = response.content.decode()
        assert reverse("literature:item-detail", kwargs={"pk": item.pk}) in content

    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_the_add_link_renders_and_points_at_the_create_page(
        self, client, db, route_name
    ):
        # directory = ["create"] alone renders nothing without
        # show_create_action set.
        content = client.get(reverse(route_name)).content.decode()
        assert f'href="{reverse("literature:item-create")}"' in content

    def test_item_with_no_title_shows_its_citation_key(self, client, db):
        # The card's own single-level fallback (title -> citation_key); the
        # table's five-rung chain is tables.py's own contract, tested in
        # tests/test_ui/test_tables.py::TestTitleColumn.
        ItemFactory(title="", citation_key="FallbackKey2026")
        response = client.get(reverse("item-list-cards"))
        content = response.content.decode()
        assert "FallbackKey2026" in content

    def test_row_carries_contributors_issued_date_and_citation_key(self, client, db):
        item = ItemFactory(title="With Everything", citation_key="Everything2026")
        item_name = ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        response = client.get(reverse("item-list-cards"))
        content = response.content.decode()
        assert "Everything2026" in content
        assert "2020" in content
        assert item_name.name.family in content

    def test_query_count_does_not_grow_with_row_count(
        self, client, add_items, django_assert_num_queries
    ):
        add_items(3)
        with django_assert_num_queries(CARD_LIST_QUERIES):
            response = client.get(reverse("item-list-cards"))
        assert response.status_code == 200

        add_items(15)
        with django_assert_num_queries(CARD_LIST_QUERIES):
            response = client.get(reverse("item-list-cards"))
        assert response.status_code == 200


class TestCatalogueListReadability:
    def test_contributor_names_link_to_their_page(self, client, db):
        # The reference page carries this link; the row once showed
        # the same names as plain text, so a reader could not tell from the
        # catalogue that a contributor had a page at all.
        item_name = ItemNameFactory(role=NameRole.AUTHOR)
        content = client.get(reverse("item-list-cards")).content.decode()
        contributor_url = reverse(
            "literature:contributor-detail", kwargs={"pk": item_name.name.pk}
        )
        assert f'href="{contributor_url}"' in content

    def test_a_row_shows_a_snippet_of_the_abstract(self, client, db):
        ItemFactory(abstract="Sediment cores record the drainage history of the basin.")
        content = client.get(reverse("item-list-cards")).content.decode()
        assert "Sediment cores record the drainage history of the basin." in content

    def test_a_long_abstract_is_cut_to_a_snippet(self, client, db):
        ItemFactory(abstract=" ".join(f"word{n}" for n in range(60)))
        content = client.get(reverse("item-list-cards")).content.decode()
        assert "word0" in content
        assert "word59" not in content

    def test_a_row_carrying_no_abstract_still_renders(self, client, db):
        item = ItemFactory(abstract="")
        content = client.get(reverse("item-list-cards")).content.decode()
        assert item.citation_key in content


class TestTheCardListStaysAvailable:
    def test_itemlistview_is_importable_from_the_views_module(self):
        from literature.ui.views import ItemListView

        assert ItemListView.list_item_template == "literature/ui/item_list_item.html"

    def test_routing_a_url_at_it_renders_cards_not_the_table(self, client, db):
        # "<table" is unique to django-tables2's own template
        # (django_tables2/bootstrap5-mvp.html) — nothing in the card's own
        # chain renders one, so its presence or absence tells the two
        # presentations apart directly.
        ItemFactory(title="A Card-Rendered Reference")
        content = client.get(reverse("item-list-cards")).content.decode()
        assert "<table" not in content
        assert "A Card-Rendered Reference" in content

    def test_routing_a_url_at_it_keeps_pagination_and_the_create_action(
        self, client, db
    ):
        # Empty state first — populating the catalogue would hide it.
        empty_content = client.get(reverse("item-list-cards")).content.decode()
        assert f'href="{reverse("literature:item-create")}"' in empty_content

        ItemFactory.create_batch(30)
        populated_content = client.get(reverse("item-list-cards")).content.decode()
        assert "1\u201324 of 30" in populated_content
        assert 'href="?page=2"' in populated_content

    def test_the_contributor_page_still_presents_cards(self, client, db):
        contributor = NameFactory()
        item = ItemFactory(title="A Contributor Page Reference")
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        content = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        ).content.decode()
        assert "<table" not in content
        assert "A Contributor Page Reference" in content

    def test_no_template_is_copied_out_of_the_package_to_render_the_cards(self):
        # Every template the card chain reaches for resolves inside the
        # literature package itself, so a project routing at ItemListView
        # needs to write nothing of its own to get the card list.
        package_root = Path(literature.__file__).resolve().parent
        for template_name in ("literature/ui/item_list_item.html",):
            origin = Path(get_template(template_name).origin.name).resolve()
            assert package_root in origin.parents, (
                f"{template_name} resolved outside the package at {origin}"
            )


class TestTheCardListFiltersAndSearches:
    def test_a_search_term_narrows_the_card_list(self, client, db):
        matching = ItemFactory(title="Whale Migration Patterns")
        other = ItemFactory(title="Unrelated Reference")
        content = client.get(
            reverse("item-list-cards"), {"q": "whale"}
        ).content.decode()
        assert matching.title in content
        assert other.title not in content

    def test_a_filter_narrows_the_card_list(self, client, db):
        book = ItemFactory(type=ItemType.BOOK)
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        content = client.get(
            reverse("item-list-cards"), {"type": ItemType.BOOK}
        ).content.decode()
        assert book.citation_key in content
        assert article.citation_key not in content

    def test_a_sort_with_no_filter_in_force_shows_no_applied_filter_badge(
        self, client, db
    ):
        # The card list has no sort of its own, so a "sort" address
        # parameter is not a filter and nothing counts it as one.
        ItemFactory()
        response = client.get(reverse("item-list-cards"), {"sort": "-citation_key"})
        assert not response.context.get("applied_filters")
        assert not response.context.get("applied_filter_count")


def catalogue_pks(route_name, params):
    """Return the primary keys a request against ``route_name`` narrows to."""
    response = Client().get(reverse(route_name), params)
    if route_name == "literature:item-list":
        return {row.record.pk for row in response.context["table"].page.object_list}
    return {obj.pk for obj in response.context["object_list"]}


class TestBothPresentationsReturnTheSameReferences:
    @pytest.fixture
    def catalogue(self, db):
        matching = ItemFactory(
            title="Whale Migration Patterns", type=ItemType.BOOK, language="en"
        )
        ItemDateFactory(item=matching, date_type=DateType.ISSUED, begin="2020")
        ItemNameFactory(item=matching, name=NameFactory(family="Darwin"))
        other = ItemFactory(
            title="Unrelated Reference", type=ItemType.ARTICLE_JOURNAL, language="fr"
        )
        ItemDateFactory(item=other, date_type=DateType.ISSUED, begin="2021")
        return matching, other

    @pytest.mark.parametrize(
        "params",
        [
            {"q": "whale"},
            {"type": ItemType.BOOK},
            {"q": "darwin"},
            {"language": "en"},
            {"year_from": 2020, "year_to": 2020},
            {"q": "whale", "type": ItemType.BOOK},
        ],
        ids=[
            "search",
            "type",
            "search-by-contributor",
            "language",
            "year-range",
            "search-and-filter",
        ],
    )
    def test_the_two_routes_narrow_to_the_same_references(self, catalogue, params):
        matching, _other = catalogue
        table_pks = catalogue_pks("literature:item-list", params)
        card_pks = catalogue_pks("item-list-cards", params)
        assert table_pks == card_pks == {matching.pk}


class TestItemTableView:
    def test_no_cell_renders_stored_text_unescaped(self, client, db):
        # Every free-text column at once, on the rendered page rather than
        # on a cell: a plain column's own cell value is its raw text and the
        # escaping is the table template's, so a cell-level assertion would
        # be checking the wrong layer. All four fields below are entered
        # through this package's own write pages, which it deliberately
        # leaves open (Article V).
        payload = "<script>alert(1)</script>"
        item = ItemFactory(citation_key=payload, title=payload, container_title=payload)
        ItemNameFactory(
            item=item, name=NameFactory(family=payload, given=""), role=NameRole.AUTHOR
        )

        content = client.get(reverse("literature:item-list")).content.decode()

        assert payload not in content
        assert content.count("&lt;script&gt;alert(1)&lt;/script&gt;") == 4

    def test_a_row_carries_all_six_data_columns_for_one_reference(self, client, db):
        item = ItemFactory(
            title="A Complete Reference",
            citation_key="Complete2026",
            container_title="Journal of Everything",
            type=ItemType.ARTICLE_JOURNAL,
        )
        item_name = ItemNameFactory(item=item, role=NameRole.AUTHOR)
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        content = client.get(reverse("literature:item-list")).content.decode()
        assert "Complete2026" in content
        assert str(ItemType.ARTICLE_JOURNAL.label) in content
        assert "A Complete Reference" in content
        assert "Journal of Everything" in content
        assert str(item_name.name) in content
        assert "2020" in content

    def test_paging_to_the_next_page_renders_the_next_rows_under_the_same_headings(
        self, client, db
    ):
        ItemFactory.create_batch(30)
        response = client.get(reverse("literature:item-list"), {"page": 2})
        content = response.content.decode()
        assert response.status_code == 200
        # The table's own page — see the sibling
        # assertion above for why object_list no longer means this here.
        assert len(response.context["table"].page.object_list) == 6

    def test_query_count_does_not_grow_with_row_count(
        self, client, add_items, django_assert_num_queries
    ):
        # Proves the view's prefetches are actually being read, rather
        # than the manager: the credited-names cell filtering
        # record.item_names.filter(...) would cost one query per row.
        #
        # Extended, not duplicated: every item's
        # title carries the same term throughout, so a search for it goes on
        # matching the whole catalogue as it grows, and the query count under
        # search is compared against itself at two sizes exactly as the
        # unfiltered count is above.
        add_items(3, title="Whale Reference")
        with django_assert_num_queries(TABLE_QUERIES):
            response = client.get(reverse("literature:item-list"))
        assert response.status_code == 200

        add_items(15, title="Whale Reference")
        with django_assert_num_queries(TABLE_QUERIES):
            response = client.get(reverse("literature:item-list"))
        assert response.status_code == 200

        with django_assert_num_queries(TABLE_QUERIES):
            response = client.get(reverse("literature:item-list"), {"q": "whale"})
        assert response.status_code == 200

        add_items(15, title="Whale Reference")
        with django_assert_num_queries(TABLE_QUERIES):
            response = client.get(reverse("literature:item-list"), {"q": "whale"})
        assert response.status_code == 200

    def test_carries_search_and_every_filter_in_its_toolbar(self, client, db):
        # Asserted against the rendered page, so a filter the layout forgot is caught.
        item = ItemFactory(language="en")
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        content = client.get(reverse("literature:item-list")).content.decode()
        for name in ("q", "type", "year_from", "year_to", "language"):
            assert f'name="{name}"' in content
        assert f'href="{reverse("literature:item-create")}"' in content
        assert f'href="{reverse("literature:item-import")}"' in content
        # No column-chooser ships in either django-tables2 or django-mvp
        # today — nothing here builds one.

    def test_the_hidden_sort_field_is_drawn_inside_the_filter_form(self, client, db):
        # The form carries the table's sort, so applying a filter keeps the
        # order the reader chose.
        ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"sort": "-citation_key"}
        ).content.decode()
        form_start = content.rindex("<form", 0, content.index('id="filterForm"'))
        form_end = content.index("</form>", form_start)
        assert re.search(
            r'<input[^>]+name="sort"[^>]+value="-citation_key"',
            content[form_start:form_end],
        )

    def test_the_import_link_follows_the_views_import_action_flag(
        self, client, db, monkeypatch
    ):
        # The gate on the seam itself: the wrapper template draws the link
        # from the view's directory, so switching the action off removes the
        # link and leaves the page's own search and filters in place.
        from literature.ui.views import ItemTableView

        monkeypatch.setattr(ItemTableView, "show_import_action", False)
        ItemFactory()
        content = client.get(reverse("literature:item-list")).content.decode()
        assert f'href="{reverse("literature:item-import")}"' not in content
        assert 'name="q"' in content

    def test_the_search_box_submits_through_the_filter_form(self, client, db):
        # The search input sits inside the toolbar's filter form, and that
        # form is only drawn when the view has a filterset. Asserted on the
        # rendered markup, so a missing filterset would leave typing into the
        # search box with nothing to submit it.
        ItemFactory()
        content = client.get(reverse("literature:item-list")).content.decode()
        form_start = content.rindex("<form", 0, content.index('id="filterForm"'))
        form_end = content.index("</form>", form_start)
        assert 'name="q"' in content[form_start:form_end]

    def test_the_queryset_annotates_issued_matching_the_items_own_issued_date(
        self, client, db
    ):
        # The issued sort reads this Subquery annotation. A join-based filter is deliberately not used, since
        # it risks row multiplication and interferes with the paginator's
        # count query.
        #
        # Discriminating: the reference also carries an accessed date
        # of 2021-01-01, so an annotation drawing from the wrong date slot
        # still fails. Nothing renders this annotation directly — the
        # rendered cell reads the prefetched ItemDate row instead
        # (literature/ui/tables.py IssuedColumn), which is where the
        # precision-and-range display rule lives.
        item = ItemFactory()
        issued_date = ItemDateFactory(
            item=item, date_type=DateType.ISSUED, begin="2020-05-01"
        )
        issued_date.refresh_from_db()
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2021-01-01")
        # The annotation arrives with the filterset, which django-filter binds
        # only when the address carries a parameter, as a sort on the column does.
        response = client.get(reverse("literature:item-list"), {"sort": "issued"})
        (annotated_item,) = [
            row.record
            for row in response.context["table"].page.object_list
            if row.record.pk == item.pk
        ]
        assert annotated_item.issued == issued_date.begin

    def test_the_issued_annotation_is_none_for_a_reference_with_no_issued_date(
        self, client, db
    ):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2021-01-01")
        # The annotation arrives with the filterset, which django-filter binds
        # only when the address carries a parameter, as a sort on the column does.
        response = client.get(reverse("literature:item-list"), {"sort": "issued"})
        (annotated_item,) = [
            row.record
            for row in response.context["table"].page.object_list
            if row.record.pk == item.pk
        ]
        assert annotated_item.issued is None


class TestCatalogueImportAction:
    def test_the_table_catalogue_carries_a_link_to_the_import_route(self, client, db):
        content = client.get(reverse("literature:item-list")).content.decode()
        assert f'href="{reverse("literature:item-import")}"' in content

    def test_the_contributor_page_carries_no_import_link(self, client, db):
        contributor = NameFactory()
        content = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        ).content.decode()
        assert f'href="{reverse("literature:item-import")}"' not in content

    def test_the_card_catalogue_carries_no_import_link_even_for_an_editor(
        self, client, db, django_user_model
    ):
        editor = django_user_model.objects.create_user(
            username="editor", password="password"
        )
        editor.user_permissions.add(Permission.objects.get(codename="add_item"))
        client.force_login(editor)
        ItemFactory()
        content = client.get(reverse("item-list-cards")).content.decode()
        assert f'href="{reverse("literature:item-import")}"' not in content

    def test_the_table_catalogue_still_renders_search_filter_and_create(
        self, client, db
    ):
        ItemFactory()
        content = client.get(reverse("literature:item-list")).content.decode()
        assert 'name="q"' in content
        assert 'name="type"' in content
        assert f'href="{reverse("literature:item-create")}"' in content

    def test_the_card_catalogue_still_renders_search_filter_and_create(
        self, client, db
    ):
        # A list with no records and nothing applied draws no toolbar, so
        # the catalogue holds one reference.
        ItemFactory()
        content = client.get(reverse("item-list-cards")).content.decode()
        assert 'name="q"' in content
        assert 'name="type"' in content
        assert f'href="{reverse("literature:item-create")}"' in content


class TestCatalogueSearch:
    @pytest.mark.parametrize(
        "field",
        ["citation_key", "title", "title_short", "original_title", "container_title"],
    )
    def test_matches_a_term_in_each_scalar_field(self, client, db, field):
        matching = ItemFactory(**{field: "Whale Migration Patterns"})
        other = ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"q": "whale"}
        ).content.decode()
        assert matching.citation_key in content
        assert other.citation_key not in content

    def test_matches_a_contributors_family_name(self, client, db):
        item = ItemFactory()
        ItemNameFactory(item=item, name=NameFactory(family="Darwin"))
        other = ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"q": "darwin"}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_matches_a_contributors_given_name(self, client, db):
        item = ItemFactory()
        ItemNameFactory(item=item, name=NameFactory(given="Charles"))
        other = ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"q": "charles"}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_matches_an_organizational_literal_name(self, client, db):
        item = ItemFactory()
        ItemNameFactory(
            item=item,
            name=NameFactory(family="", given="", literal="Smithsonian Institution"),
        )
        other = ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"q": "smithsonian"}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_matching_is_case_insensitive(self, client, db):
        item = ItemFactory(title="Whale Migration Patterns")
        other = ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"q": "WHALE"}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_a_fragment_living_only_in_the_abstract_or_a_keyword_finds_nothing(
        self, client, db
    ):
        # Neither field is in SEARCH_FIELDS (tests/test_ui/test_filters.py
        # ::TestSearchFields already pins the declared list itself).
        ItemFactory(abstract="Discusses whale migration patterns at length.")
        ItemFactory(keyword="whale, migration")
        response = client.get(reverse("literature:item-list"), {"q": "whale"})
        assert len(response.context["table"].page.object_list) == 0

    def test_a_reference_matching_several_fields_appears_once(self, client, db):
        # The shared fragment sits in three different
        # searched paths (title, container_title, a contributor's family
        # name) at once, over a distinct row so no other match can hide a
        # duplicate.
        item = ItemFactory(title="Zzyxq Behavior", container_title="The Zzyxq Journal")
        ItemNameFactory(item=item, name=NameFactory(family="Zzyxqson"))
        response = client.get(reverse("literature:item-list"), {"q": "zzyxq"})
        matches = [
            row
            for row in response.context["table"].page.object_list
            if row.record.pk == item.pk
        ]
        assert len(matches) == 1

    def test_a_one_character_fragment_matches_literally(self, client, db):
        item = ItemFactory(title="Zebra Migration")
        other = ItemFactory(title="Unrelated Reference")
        content = client.get(
            reverse("literature:item-list"), {"q": "Z"}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_a_term_of_only_spaces_is_a_no_op(self, client, db):
        # The upstream mixin strips and checks truthiness before
        # filtering at all, so this is the empty-query no-op under
        # a different guise rather than a wildcard match.
        ItemFactory.create_batch(3)
        response = client.get(reverse("literature:item-list"), {"q": "   "})
        assert len(response.context["table"].page.object_list) == 3

    def test_a_percent_sign_is_matched_literally_not_as_a_wildcard(self, client, db):
        # "%" is the database's own multi-character wildcard. A
        # naive, unescaped `LIKE '%' || value || '%'` would match "100X..."
        # too, since the user's own "%" would itself act as a wildcard;
        # confirmed directly against this database with an unescaped raw
        # query before writing this test. Django's ORM-level icontains
        # escapes the value first, so only the literal substring matches.
        literal_match = ItemFactory(title="100% Guaranteed Results")
        decoy = ItemFactory(title="100X Guaranteed Results")
        content = client.get(
            reverse("literature:item-list"), {"q": "100%"}
        ).content.decode()
        assert literal_match.citation_key in content
        assert decoy.citation_key not in content

    def test_an_underscore_is_matched_literally_not_as_a_wildcard(self, client, db):
        # "_" is the database's own single-character wildcard,
        # confirmed the same way as the "%" case above.
        literal_match = ItemFactory(title="Sample_ID Formation")
        decoy = ItemFactory(title="SampleXID Formation")
        content = client.get(
            reverse("literature:item-list"), {"q": "Sample_ID"}
        ).content.decode()
        assert literal_match.citation_key in content
        assert decoy.citation_key not in content

    def test_a_search_matching_something_states_how_many(self, client, db):
        # django-mvp's own position line, which already reads the
        # table's narrowed page and paginator (no production change of this
        # feature's own): confirmed the search reduces what it counts, not
        # only what it lists.
        ItemFactory.create_batch(3)
        ItemFactory(title="Zzyxq Unique Match")
        response = client.get(reverse("literature:item-list"), {"q": "zzyxq"})
        assert response.context["result_count"] == 1

    def test_a_search_matching_nothing_keeps_its_controls(self, client, db):
        ItemFactory.create_batch(3)
        content = client.get(
            reverse("literature:item-list"), {"q": "no-such-term-anywhere"}
        ).content.decode()
        assert 'name="q"' in content
        assert 'name="type"' in content

    @pytest.mark.parametrize(
        "clearing_params", [{"q": ""}, {}], ids=["empty-q", "no-q"]
    )
    def test_clearing_the_search_restores_the_unnarrowed_catalogue(
        self, client, db, clearing_params
    ):
        # A request carrying an empty q, and one carrying no q at
        # all, each return the whole catalogue where the preceding search
        # had narrowed it. Upstream's search mixin already no-ops on an
        # empty term; this is the guard that it goes on doing so.
        ItemFactory.create_batch(5)
        narrowed = client.get(
            reverse("literature:item-list"), {"q": "no-such-term-anywhere"}
        )
        assert len(narrowed.context["table"].page.object_list) == 0
        cleared = client.get(reverse("literature:item-list"), clearing_params)
        assert len(cleared.context["table"].page.object_list) == 5


class TestCatalogueFilters:
    def test_type_narrows_to_the_chosen_type(self, client, db):
        book = ItemFactory(type=ItemType.BOOK)
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        content = client.get(
            reverse("literature:item-list"), {"type": ItemType.BOOK}
        ).content.decode()
        assert book.citation_key in content
        assert article.citation_key not in content

    def test_type_choices_offer_the_translatable_label_while_the_url_narrows_on_the_stored_value(
        self, client, db
    ):
        # Read from the filter control, not a row's type cell, which would
        # pass even if the control's own choices broke.
        ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        response = client.get(reverse("literature:item-list"))
        choices = response.context["filter"].filters["type"].extra["choices"]
        assert choices == [
            (ItemType.ARTICLE_JOURNAL.value, f"{ItemType.ARTICLE_JOURNAL.label} (1)")
        ]

    def test_a_reference_crediting_the_same_contributor_in_two_roles_is_returned_once(
        self, client, db
    ):
        item = ItemFactory()
        darwin = NameFactory(family="Darwin")
        ItemNameFactory(item=item, name=darwin, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=darwin, role=NameRole.EDITOR)
        response = client.get(reverse("literature:item-list"), {"q": "darwin"})
        matches = [
            row
            for row in response.context["table"].page.object_list
            if row.record.pk == item.pk
        ]
        assert len(matches) == 1

    def test_the_year_range_narrows_on_a_year_only_stored_date(self, client, db):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        other = ItemFactory()
        ItemDateFactory(item=other, date_type=DateType.ISSUED, begin="2021")
        content = client.get(
            reverse("literature:item-list"), {"year_from": 2020, "year_to": 2020}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_the_year_range_narrows_on_a_range_beginning_that_year(self, client, db):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2019", end="2021")
        other = ItemFactory()
        ItemDateFactory(item=other, date_type=DateType.ISSUED, begin="2021")
        content = client.get(
            reverse("literature:item-list"), {"year_from": 2019, "year_to": 2019}
        ).content.decode()
        assert item.citation_key in content
        assert other.citation_key not in content

    def test_the_year_range_excludes_a_reference_carrying_no_issued_date(
        self, client, db
    ):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        undated = ItemFactory()
        content = client.get(
            reverse("literature:item-list"), {"year_from": 2020, "year_to": 2020}
        ).content.decode()
        assert item.citation_key in content
        assert undated.citation_key not in content

    def test_language_narrows_on_the_stored_value(self, client, db):
        en_item = ItemFactory(language="en")
        other = ItemFactory(language="fr")
        content = client.get(
            reverse("literature:item-list"), {"language": "en"}
        ).content.decode()
        assert en_item.citation_key in content
        assert other.citation_key not in content

    def test_language_choices_offer_only_values_the_catalogue_holds(self, client, db):
        ItemFactory(language="en")
        response = client.get(reverse("literature:item-list"))
        choices = response.context["filter"].filters["language"].extra["choices"]
        assert [choice[0] for choice in choices] == ["en"]

    def test_language_is_left_out_of_the_toolbar_when_no_reference_records_one(
        self, client, db
    ):
        ItemFactory(language="")
        content = client.get(reverse("literature:item-list")).content.decode()
        assert 'name="language"' not in content

    def test_language_is_in_the_toolbar_once_a_reference_records_one(self, client, db):
        ItemFactory(language="de")
        content = client.get(reverse("literature:item-list")).content.decode()
        assert 'name="language"' in content

    def test_type_is_left_out_of_the_toolbar_over_an_empty_catalogue(self, client, db):
        content = client.get(
            reverse("literature:item-list"), {"q": "nothing"}
        ).content.decode()
        assert 'name="type"' not in content


class TestCatalogueFilterComposition:
    def test_more_than_one_value_within_a_filter_widens_to_either(self, client, db):
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        chapter = ItemFactory(type=ItemType.CHAPTER)
        book = ItemFactory(type=ItemType.BOOK)
        content = client.get(
            reverse("literature:item-list"),
            {"type": [ItemType.ARTICLE_JOURNAL, ItemType.CHAPTER]},
        ).content.decode()
        assert article.citation_key in content
        assert chapter.citation_key in content
        assert book.citation_key not in content

    def test_two_filters_narrow_to_both(self, client, db):
        matching = ItemFactory(type=ItemType.BOOK, language="en")
        wrong_type = ItemFactory(type=ItemType.ARTICLE_JOURNAL, language="en")
        wrong_language = ItemFactory(type=ItemType.BOOK, language="fr")
        content = client.get(
            reverse("literature:item-list"), {"type": ItemType.BOOK, "language": "en"}
        ).content.decode()
        assert matching.citation_key in content
        assert wrong_type.citation_key not in content
        assert wrong_language.citation_key not in content

    def test_a_filter_and_a_search_term_narrow_to_both_and_the_count_reflects_it(
        self, client, db
    ):
        matching = ItemFactory(type=ItemType.BOOK, title="Whale Migration Patterns")
        wrong_type = ItemFactory(
            type=ItemType.ARTICLE_JOURNAL, title="Whale Migration Patterns"
        )
        wrong_term = ItemFactory(type=ItemType.BOOK, title="Unrelated Reference")
        response = client.get(
            reverse("literature:item-list"), {"q": "whale", "type": ItemType.BOOK}
        )
        content = response.content.decode()
        assert matching.citation_key in content
        assert wrong_type.citation_key not in content
        assert wrong_term.citation_key not in content
        assert response.context["result_count"] == 1

    def test_widening_within_type_still_narrows_against_a_second_filter(
        self, client, db
    ):
        # Both directions in one request: "articles or chapters, from 2019".
        article_2019 = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        ItemDateFactory(item=article_2019, date_type=DateType.ISSUED, begin="2019")
        chapter_2019 = ItemFactory(type=ItemType.CHAPTER)
        ItemDateFactory(item=chapter_2019, date_type=DateType.ISSUED, begin="2019")
        book_2019 = ItemFactory(type=ItemType.BOOK)
        ItemDateFactory(item=book_2019, date_type=DateType.ISSUED, begin="2019")
        article_2020 = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        ItemDateFactory(item=article_2020, date_type=DateType.ISSUED, begin="2020")
        content = client.get(
            reverse("literature:item-list"),
            {
                "type": [ItemType.ARTICLE_JOURNAL, ItemType.CHAPTER],
                "year_from": 2019,
                "year_to": 2019,
            },
        ).content.decode()
        assert article_2019.citation_key in content
        assert chapter_2019.citation_key in content
        assert book_2019.citation_key not in content
        assert article_2020.citation_key not in content


class TestCatalogueFilterVisibility:
    def test_no_filter_is_counted_when_nothing_is_applied(self, client, db):
        ItemFactory()
        response = client.get(reverse("item-list-cards"))
        assert not response.context.get("applied_filter_count")
        assert not response.context.get("applied_filters")

    def test_a_filter_in_force_is_counted(self, client, db):
        ItemFactory(type=ItemType.BOOK)
        response = client.get(reverse("item-list-cards"), {"type": ItemType.BOOK})
        assert response.context["applied_filter_count"] == 1

    def test_two_filters_in_force_are_both_counted(self, client, db):
        ItemFactory(type=ItemType.BOOK, language="en")
        response = client.get(
            reverse("item-list-cards"), {"type": ItemType.BOOK, "language": "en"}
        )
        assert response.context["applied_filter_count"] == 2

    def test_the_chosen_value_stays_selected_on_the_rendered_control(self, client, db):
        ItemFactory(type=ItemType.BOOK)
        content = client.get(
            reverse("literature:item-list"), {"type": ItemType.BOOK}
        ).content.decode()
        assert re.search(
            r'<input[^>]+name="type"[^>]+value="book"[^>]*\schecked', content
        )
        assert not re.search(
            r'<input[^>]+name="type"[^>]+value="chapter"[^>]*\schecked', content
        )

    def test_each_filter_in_force_is_listed_with_a_link_that_removes_it(
        self, client, db
    ):
        ItemFactory(type=ItemType.BOOK, language="en")
        response = client.get(
            reverse("literature:item-list"), {"type": ItemType.BOOK, "language": "en"}
        )
        removals = {
            refinement["name"]: refinement["remove_url"]
            for refinement in response.context["refinements"]
        }
        assert removals == {
            "type": f"{reverse('literature:item-list')}?language=en",
            "language": f"{reverse('literature:item-list')}?type=book",
        }

    @pytest.mark.parametrize(
        "clearing_params", [{"type": ""}, {}], ids=["empty-type", "no-params"]
    )
    def test_clearing_a_filter_restores_the_unfiltered_catalogue(
        self, client, db, clearing_params
    ):
        matching = ItemFactory(type=ItemType.BOOK)
        other = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        narrowed = client.get(reverse("literature:item-list"), {"type": ItemType.BOOK})
        assert len(narrowed.context["table"].page.object_list) == 1
        cleared = client.get(reverse("literature:item-list"), clearing_params)
        cleared_pks = {
            row.record.pk for row in cleared.context["table"].page.object_list
        }
        assert cleared_pks == {matching.pk, other.pk}


class TestCatalogueFilterValidation:
    def test_a_valid_value_no_reference_has_matches_nothing(self, client, db):
        ItemFactory(language="en")
        response = client.get(reverse("literature:item-list"), {"year_from": 3000})
        assert response.status_code == 200
        assert len(response.context["table"].page.object_list) == 0

    def test_an_invalid_value_of_a_declared_filter_is_ignored(self, client, db):
        # django-mvp drops a value its filter cannot accept, for that filter
        # alone, so the list is never emptied by a stale bookmark.
        ItemFactory()
        response = client.get(
            reverse("literature:item-list"), {"year_from": "notanumber"}
        )
        assert response.status_code == 200
        assert len(response.context["table"].page.object_list) == 1

    @pytest.mark.parametrize("year", ["0", "99999"])
    def test_a_year_outside_the_calendar_is_ignored_not_an_error(
        self, client, db, year
    ):
        ItemFactory()
        response = client.get(reverse("literature:item-list"), {"year_from": year})
        assert response.status_code == 200
        assert len(response.context["table"].page.object_list) == 1

    def test_an_invalid_value_leaves_the_other_filters_in_force(self, client, db):
        kept = ItemFactory(type=ItemType.BOOK)
        ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        response = client.get(
            reverse("literature:item-list"),
            {"type": ItemType.BOOK, "year_from": "notanumber"},
        )
        assert [row.record for row in response.context["table"].page.object_list] == [
            kept
        ]

    def test_an_address_carrying_an_undeclared_key_is_ignored_not_rejected(
        self, client, db
    ):
        # Validation reads a filter *value*, not an undefined key: a Django
        # form simply ignores data it has no field for, so an address like
        # this carries no filter value at all, and this feature
        # deliberately builds no rejection mechanism for it.
        # Pinned as what actually happens — 200, no exception, the
        # catalogue unnarrowed — not as a contract this feature owns.
        item = ItemFactory()
        response = client.get(reverse("literature:item-list"), {"bogus": "xyz"})
        assert response.status_code == 200
        assert [
            row.record.pk for row in response.context["table"].page.object_list
        ] == [item.pk]


#: One item-building override per plain sortable column, cycled by index so
#: 30 references get 30 distinct, independently-sortable values.
#: "type" cycles a fixed set of stored slugs rather than a unique value per
#: item — sorting is still monotonic across ties, and it doubles as the
#: check that ordering follows the stored slug, not the translated label.
PLAIN_SORTABLE_COLUMN_OVERRIDES = {
    "citation_key": lambda n: {"citation_key": f"Key{n:03d}"},
    "title": lambda n: {"title": f"Title{n:03d}"},
    "container_title": lambda n: {"container_title": f"Container{n:03d}"},
    "type": lambda n: {
        "type": [ItemType.ARTICLE, ItemType.BOOK, ItemType.CHAPTER][n % 3]
    },
}


class TestCatalogueOrdering:
    def catalogue_column_values(self, client, column, sort_param=None):
        """Return every reference's ``column`` value across both pages of the catalogue.

        Reads ``table.page``: ``SingleTableMixin`` sorts its own copy of the queryset, and
        ``object_list`` never reflects the sort.
        """
        values = []
        params = {"sort": sort_param} if sort_param else {}
        for page in (1, 2):
            response = client.get(
                reverse("literature:item-list"), {**params, "page": page}
            )
            values += [
                getattr(row.record, column)
                for row in response.context["table"].page.object_list
            ]
        return values

    @pytest.mark.parametrize("column", sorted(PLAIN_SORTABLE_COLUMN_OVERRIDES))
    def test_ascending_sort_orders_the_whole_catalogue_not_only_the_current_page(
        self, client, db, column
    ):
        # 30 references over a 24-row page.
        for n in range(30):
            ItemFactory(**PLAIN_SORTABLE_COLUMN_OVERRIDES[column](n))
        values = self.catalogue_column_values(client, column, sort_param=column)
        assert len(values) == 30
        assert values == sorted(values)

    def test_ascending_sort_by_issued_date_keeps_undated_references_last(
        self, client, db
    ):
        # Read through the HTTP sort param rather than only through
        # order_issued directly (TestIssuedOrdering already covers that).
        dated_keys = []
        for n in range(20):
            item = ItemFactory(citation_key=f"Dated{n:03d}")
            ItemDateFactory(item=item, date_type=DateType.ISSUED, begin=str(2000 + n))
            dated_keys.append(item.citation_key)
        undated_keys = {
            ItemFactory(citation_key=f"Undated{n:03d}").citation_key for n in range(10)
        }
        citation_keys = self.catalogue_column_values(
            client, "citation_key", sort_param="issued"
        )
        assert citation_keys[:20] == dated_keys
        assert set(citation_keys[20:]) == undated_keys

    def test_sort_direction_reverses_on_a_second_request(self, client, db):
        for n in range(30):
            ItemFactory(citation_key=f"Key{n:03d}")
        ascending = self.catalogue_column_values(
            client, "citation_key", sort_param="citation_key"
        )
        descending = self.catalogue_column_values(
            client, "citation_key", sort_param="-citation_key"
        )
        assert ascending == list(reversed(descending))
        assert ascending != descending

    def test_sort_by_the_contributors_column_is_refused(self, client, db):
        # The credited-names cell has no single value to order on.
        first = ItemFactory(citation_key="First")
        second = ItemFactory(citation_key="Second")
        response = client.get(reverse("literature:item-list"), {"sort": "contributors"})
        assert response.status_code == 200
        # Refused, not errored: django-tables2 silently drops an order_by
        # alias naming a non-orderable column, so the table keeps its
        # default newest-first order rather than raising or reordering.
        citation_keys = [
            row.record.citation_key
            for row in response.context["table"].page.object_list
        ]
        assert citation_keys == [second.citation_key, first.citation_key]

    def test_sort_survives_following_the_rendered_link_to_page_2(self, client, db):
        # citation_key runs the opposite way to creation order, so a sort by
        # -citation_key produces a different row order than the catalogue's
        # default (-created) — a test where the two coincide would pass
        # whether or not the followed link actually carried the sort.
        for n in range(30):
            ItemFactory(citation_key=f"Key{29 - n:03d}")
        list_url = reverse("literature:item-list")
        first_page = client.get(list_url, {"sort": "-citation_key"})
        second_page_href = rendered_page_link(first_page.content.decode(), 2)
        second_page = client.get(urljoin(list_url, second_page_href))
        first_page_records = [
            row.record for row in first_page.context["table"].page.object_list
        ]
        second_page_records = [
            row.record for row in second_page.context["table"].page.object_list
        ]
        # Still descending across the page boundary.
        assert second_page_records[0].citation_key < first_page_records[-1].citation_key


class TestCatalogueStateSurvivesAPageMove:
    def test_a_search_survives_following_the_rendered_link_to_page_2(self, client, db):
        for n in range(30):
            ItemFactory(title=f"Whale Migration {n:03d}")
        ItemFactory.create_batch(5, title="Unrelated Reference")
        list_url = reverse("literature:item-list")
        first_page = client.get(list_url, {"q": "whale"})
        first_page_records = [
            row.record for row in first_page.context["table"].page.object_list
        ]
        second_page_href = rendered_page_link(first_page.content.decode(), 2)
        second_page = client.get(urljoin(list_url, second_page_href))
        second_page_records = [
            row.record for row in second_page.context["table"].page.object_list
        ]
        assert second_page_records
        # Not merely "narrowed" — the second page's own rows, distinct from
        # the first's. A ?page=2 read as the literal parameter "amp;page"
        # falls back to page one, which would satisfy the narrowing
        # assertion below without ever proving a page move happened.
        assert {r.pk for r in second_page_records}.isdisjoint(
            {r.pk for r in first_page_records}
        )
        assert all("Whale Migration" in record.title for record in second_page_records)

    def test_a_filter_survives_following_the_rendered_link_to_page_2(self, client, db):
        ItemFactory.create_batch(30, type=ItemType.BOOK)
        ItemFactory.create_batch(5, type=ItemType.ARTICLE_JOURNAL)
        list_url = reverse("literature:item-list")
        first_page = client.get(list_url, {"type": ItemType.BOOK})
        first_page_records = [
            row.record for row in first_page.context["table"].page.object_list
        ]
        second_page_href = rendered_page_link(first_page.content.decode(), 2)
        second_page = client.get(urljoin(list_url, second_page_href))
        second_page_records = [
            row.record for row in second_page.context["table"].page.object_list
        ]
        assert second_page_records
        assert {r.pk for r in second_page_records}.isdisjoint(
            {r.pk for r in first_page_records}
        )
        assert all(record.type == ItemType.BOOK for record in second_page_records)

    def test_a_search_a_filter_and_a_sort_all_survive_together_following_the_rendered_link_to_page_2(
        self, client, db
    ):
        for n in range(30):
            ItemFactory(
                type=ItemType.BOOK,
                title=f"Whale Migration {n:03d}",
                citation_key=f"Key{29 - n:03d}",
            )
        ItemFactory.create_batch(
            5, type=ItemType.ARTICLE_JOURNAL, title="Whale Migration Decoy"
        )
        ItemFactory.create_batch(5, type=ItemType.BOOK, title="Unrelated Reference")
        list_url = reverse("literature:item-list")
        params = {"q": "whale", "type": ItemType.BOOK, "sort": "-citation_key"}
        first_page = client.get(list_url, params)
        first_page_records = [
            row.record for row in first_page.context["table"].page.object_list
        ]
        second_page_href = rendered_page_link(first_page.content.decode(), 2)
        second_page = client.get(urljoin(list_url, second_page_href))
        second_page_records = [
            row.record for row in second_page.context["table"].page.object_list
        ]
        assert second_page_records
        assert all("Whale Migration" in record.title for record in second_page_records)
        assert all(record.type == ItemType.BOOK for record in second_page_records)
        assert second_page_records[0].citation_key < first_page_records[-1].citation_key


class TestCatalogueStateSurvivesAPageMoveOnTheCardList:
    def test_a_search_survives_following_the_rendered_link_to_page_2(self, client, db):
        for n in range(30):
            ItemFactory(title=f"Whale Migration {n:03d}")
        ItemFactory.create_batch(5, title="Unrelated Reference")
        list_url = reverse("item-list-cards")
        first_page = client.get(list_url, {"q": "whale"})
        first_page_records = list(first_page.context["object_list"])
        second_page_href = rendered_page_link(first_page.content.decode(), 2)
        second_page = client.get(urljoin(list_url, second_page_href))
        second_page_records = list(second_page.context["object_list"])
        assert second_page_records
        assert {r.pk for r in second_page_records}.isdisjoint(
            {r.pk for r in first_page_records}
        )
        assert all("Whale Migration" in record.title for record in second_page_records)

    def test_a_filter_survives_following_the_rendered_link_to_page_2(self, client, db):
        ItemFactory.create_batch(30, type=ItemType.BOOK)
        ItemFactory.create_batch(5, type=ItemType.ARTICLE_JOURNAL)
        list_url = reverse("item-list-cards")
        first_page = client.get(list_url, {"type": ItemType.BOOK})
        first_page_records = list(first_page.context["object_list"])
        second_page_href = rendered_page_link(first_page.content.decode(), 2)
        second_page = client.get(urljoin(list_url, second_page_href))
        second_page_records = list(second_page.context["object_list"])
        assert second_page_records
        assert {r.pk for r in second_page_records}.isdisjoint(
            {r.pk for r in first_page_records}
        )
        assert all(record.type == ItemType.BOOK for record in second_page_records)


class TestCatalogueStateSurvivesAChangeOfSort:
    def test_search_and_a_filter_survive_a_change_of_sort_from_a_column_heading(
        self, client, db
    ):
        matching_high = ItemFactory(
            type=ItemType.BOOK, title="Whale Migration Zeta", citation_key="KeyZ"
        )
        matching_low = ItemFactory(
            type=ItemType.BOOK, title="Whale Migration Alpha", citation_key="KeyA"
        )
        wrong_type = ItemFactory(
            type=ItemType.ARTICLE_JOURNAL,
            title="Whale Migration Beta",
            citation_key="KeyB",
        )
        wrong_term = ItemFactory(
            type=ItemType.BOOK, title="Unrelated Reference", citation_key="KeyC"
        )
        list_url = reverse("literature:item-list")
        first_page = client.get(list_url, {"q": "whale", "type": ItemType.BOOK})
        sort_href = rendered_sort_link(first_page.content.decode(), "citation_key")
        sorted_response = client.get(urljoin(list_url, sort_href))
        sorted_records = [
            row.record for row in sorted_response.context["table"].page.object_list
        ]
        # Narrowed to the two matches, not the whole four-row catalogue —
        # the search and the filter are both still in force.
        assert {r.pk for r in sorted_records} == {matching_high.pk, matching_low.pk}
        assert wrong_type.pk not in {r.pk for r in sorted_records}
        assert wrong_term.pk not in {r.pk for r in sorted_records}
        # Ordered by the clicked column, over only the narrowed set.
        assert [r.citation_key for r in sorted_records] == [
            matching_low.citation_key,
            matching_high.citation_key,
        ]


class TestCatalogueStateSurvivesAChangeOfFilter:
    def test_sort_survives_a_change_of_filter_submitted_from_the_filter_form(
        self, client, db
    ):
        # citation_key runs the opposite way to creation order, so a sort
        # by -citation_key produces a different row order than the
        # catalogue's default (-created), for the same reason as the sort
        # fixtures above: a test where the two
        # coincide would pass whether or not the sort actually survived.
        older_last_key = ItemFactory(type=ItemType.BOOK, citation_key="KeyZ")
        newer_first_key = ItemFactory(type=ItemType.BOOK, citation_key="KeyA")
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, citation_key="KeyM")
        list_url = reverse("literature:item-list")
        first_response = client.get(list_url, {"sort": "-citation_key"})
        form_data = rendered_filter_form_data(first_response, type=ItemType.BOOK)
        filtered_response = client.get(list_url, form_data)
        filtered_records = [
            row.record for row in filtered_response.context["table"].page.object_list
        ]
        # Narrowed to the two BOOK rows, and still ordered by -citation_key
        # (KeyZ before KeyA) — the catalogue's default (-created) would
        # order them the other way (newer_first_key before older_last_key).
        assert filtered_records == [older_last_key, newer_first_key]

    def test_an_active_sort_is_not_counted_or_shown_as_an_applied_filter(
        self, client, db
    ):
        ItemFactory(type=ItemType.BOOK)
        list_url = reverse("literature:item-list")
        unsorted = client.get(list_url, {"type": ItemType.BOOK})
        sorted_ = client.get(list_url, {"type": ItemType.BOOK, "sort": "-citation_key"})
        assert (
            sorted_.context["applied_filter_count"]
            == unsorted.context["applied_filter_count"]
        )
        assert set(sorted_.context["applied_filters"]) == set(
            unsorted.context["applied_filters"]
        )

    def test_a_sort_alone_counts_no_applied_filter(self, client, db):
        ItemFactory()
        response = client.get(
            reverse("literature:item-list"), {"sort": "-citation_key"}
        )
        assert not response.context.get("applied_filter_count")


class TestCatalogueStateSurvivesReopeningTheAddress:
    def test_a_bookmarked_address_reopens_to_the_same_narrowed_result(self, db):
        matching = ItemFactory(type=ItemType.BOOK, title="Whale Migration Patterns")
        ItemFactory(type=ItemType.ARTICLE_JOURNAL, title="Whale Migration Patterns")
        ItemFactory(type=ItemType.BOOK, title="Unrelated Reference")
        list_url = reverse("literature:item-list")
        params = {"q": "whale", "type": ItemType.BOOK}
        # Two independent clients, no cookies shared between them — if the
        # narrowing lived in a session rather than the address, the second
        # would come back to the unfiltered catalogue instead.
        first_visit = Client().get(list_url, params)
        reopened = Client().get(list_url, params)
        first_pks = {
            row.record.pk for row in first_visit.context["table"].page.object_list
        }
        reopened_pks = {
            row.record.pk for row in reopened.context["table"].page.object_list
        }
        assert first_pks == {matching.pk}
        assert reopened_pks == first_pks


#: What the editor page reads from the view's context.
EDITOR_CONTEXT_KEYS = {
    "editor_state",
    "editor_errors",
    "editor_config",
    "show_help_text",
    "preview_position",
    "item",
    "mode",
    "common_types",
    "cancel_url",
    "delete_url",
    "styles",
    "style",
    "name_suggestions_url",
    "preview_url",
    "page_title",
}


def editor_state(item_type=ItemType.BOOK, **fields):
    """A state the editor could post, valid as it stands, with *fields* set."""
    state = EditorState.empty(item_type)
    state["citation_key"] = "Entered2024"
    state["citation_key_auto"] = False
    state["fields"].update(fields)
    state["contributors"] = [EditorState.blank_contributor() | {"family": "Doe"}]
    return state


def post_state(client, url, state):
    """Post *state* the way the page's script does, as JSON."""
    return client.post(
        url, data=json.dumps({"state": state}), content_type="application/json"
    )


def post_state_field(client, url, state):
    """Post *state* the way the page does without its script, as a form field."""
    return client.post(url, {"state": json.dumps(state)})


@pytest.mark.django_db
class TestItemCreateView:
    url = reverse_lazy("literature:item-create")

    def test_hands_the_page_everything_it_reads(self, client):
        context = client.get(self.url).context
        assert [key for key in EDITOR_CONTEXT_KEYS if key not in context] == []

    def test_with_no_type_chosen_it_starts_with_the_tiles(self, client):
        context = client.get(self.url).context
        assert context["mode"] == "start"
        assert context["editor_state"] == EditorState.empty()
        assert context["item"] is None

    def test_with_a_type_chosen_it_starts_by_hand_with_one_empty_row(self, client):
        context = client.get(self.url, {"type": ItemType.BOOK}).context
        state = context["editor_state"]
        assert context["mode"] == "edit"
        assert state["type"] == ItemType.BOOK
        assert [row["role"] for row in state["contributors"]] == [NameRole.AUTHOR]

    def test_the_empty_row_takes_the_role_the_type_credits_first(self, client):
        context = client.get(self.url, {"type": ItemType.MOTION_PICTURE}).context
        assert context["editor_state"]["contributors"][0]["role"] == NameRole.DIRECTOR

    def test_a_type_that_does_not_exist_starts_with_the_tiles(self, client):
        context = client.get(self.url, {"type": "spaceship"}).context
        assert context["mode"] == "start"

    def test_offers_the_common_types_as_tiles(self, client):
        tiles = client.get(self.url).context["common_types"]
        assert [tile["value"] for tile in tiles] == COMMON_TYPES
        assert set(tiles[0]) == {"value", "label", "icon", "variant"}

    def test_has_no_delete_address_since_nothing_is_saved_yet(self, client):
        assert client.get(self.url).context["delete_url"] == ""

    def test_the_page_takes_its_help_and_preview_position_from_the_view(self, client):
        context = client.get(self.url).context
        assert context["show_help_text"] is True
        assert context["preview_position"] == "footer"

    def test_a_project_changes_them_by_subclassing_or_as_view_arguments(self, editor):
        request = RequestFactory().get(self.url)
        request.user = editor
        response = ItemCreateView.as_view(
            show_help_text=False, preview_position="rail"
        )(request)
        assert response.context_data["show_help_text"] is False
        assert response.context_data["preview_position"] == "rail"

    def test_posting_json_saves_the_reference_and_answers_where_it_is(self, client):
        response = post_state(client, self.url, editor_state(title="Entered"))
        item = Item.objects.get()
        assert response.status_code == 200
        assert response.json() == {
            "ok": True,
            "pk": item.pk,
            "url": item.get_absolute_url(),
            "title": "Entered",
        }
        assert item.item_names.get().name.family == "Doe"

    def test_posting_json_with_a_problem_saves_nothing_and_says_where(self, client):
        state = editor_state()
        state["contributors"].append(EditorState.blank_contributor())
        response = post_state(client, self.url, state)
        assert response.status_code == 400
        assert list(response.json()["errors"]) == ["contributors.1.family"]
        assert response.json()["ok"] is False
        assert not Item.objects.exists()
        assert not Name.objects.exists()

    def test_posting_json_of_the_wrong_shape_says_so_and_saves_nothing(self, client):
        state = editor_state() | {"contributors": ["Doe"]}
        response = post_state(client, self.url, state)
        assert response.status_code == 400
        assert not Item.objects.exists()

    def test_posting_a_name_too_long_to_store_says_where_and_saves_nothing(
        self, client
    ):
        state = editor_state()
        state["contributors"][0]["given"] = "x " * 150
        response = post_state(client, self.url, state)
        assert response.status_code == 400
        assert list(response.json()["errors"]) == ["contributors.0.given"]
        assert not Item.objects.exists()

    def test_a_part_the_model_refuses_at_save_is_a_set_of_problems_not_an_error(
        self, client, monkeypatch
    ):
        def refuse(state, item=None):
            raise ValidationError("A part was refused.")

        monkeypatch.setattr(EditorState, "save", refuse)
        response = post_state(client, self.url, editor_state())
        assert response.status_code == 400
        assert response.json()["ok"] is False
        assert response.json()["errors"][""] == "A part was refused."

    def test_posting_json_nested_past_what_can_be_read_is_a_bad_request(self, client):
        response = client.post(
            self.url, data="[" * 100000, content_type="application/json"
        )
        assert response.status_code == 400

    def test_posting_text_the_database_cannot_store_is_a_bad_request(self, client):
        state = editor_state(title="\ud800")
        response = client.post(
            self.url,
            data=json.dumps({"state": state}, ensure_ascii=True),
            content_type="application/json",
        )
        assert response.status_code == 400
        assert "fields.title" in response.json()["errors"]

    @pytest.mark.parametrize("body", ["not json", "[1]", "null", '{"state": 3}'])
    def test_posting_json_that_holds_no_state_is_a_set_of_problems_not_an_error(
        self, client, body
    ):
        response = client.post(self.url, data=body, content_type="application/json")
        assert response.status_code == 400
        assert "type" in response.json()["errors"]

    def test_posting_the_state_as_a_form_field_redirects_to_the_new_reference(
        self, client
    ):
        response = post_state_field(client, self.url, editor_state())
        assert response.status_code == 302
        assert response.url == Item.objects.get().get_absolute_url()

    def test_the_page_a_saved_reference_lands_on_carries_the_success_message(
        self, client
    ):
        answer = post_state(client, self.url, editor_state()).json()
        landed = client.get(answer["url"])
        assert [message.level for message in landed.context["messages"]] == [
            messages.SUCCESS
        ]
        assert 'id="mvp-messages"' in landed.content.decode()

    def test_a_quick_add_leaves_no_message_for_the_next_page(self, client):
        response = client.post(
            self.url,
            data=json.dumps({"state": editor_state(), "quick": True}),
            content_type="application/json",
        )
        assert response.json()["ok"] is True
        assert Item.objects.count() == 1
        assert list(get_messages(client.get(self.url).wsgi_request)) == []

    def test_either_way_of_posting_leaves_one_success_message(self, client):
        post_state_field(client, self.url, editor_state())
        post_state(client, self.url, editor_state() | {"citation_key": "Second"})
        assert len(list(get_messages(client.get(self.url).wsgi_request))) == 2

    def test_a_form_post_with_a_problem_draws_the_page_again_with_everything_typed(
        self, client
    ):
        state = editor_state(title="Typed and kept")
        state["fields"]["volume"] = "9" * 500
        response = post_state_field(client, self.url, state)
        assert response.status_code == 200
        assert list(response.context["editor_errors"]) == ["fields.volume"]
        assert response.context["editor_state"]["fields"]["title"] == "Typed and kept"
        assert response.context["mode"] == "edit"
        assert not Item.objects.exists()

    def test_a_reference_posted_without_a_type_is_not_saved(self, client):
        response = post_state(client, self.url, editor_state(item_type=""))
        assert list(response.json()["errors"]) == ["type"]

    def test_a_key_left_to_the_page_is_made_from_the_author_and_the_year(self, client):
        state = editor_state()
        state["citation_key"] = ""
        state["dates"] = {"issued": {"begin": "2017-12", "end": "", "text": ""}}
        post_state(client, self.url, state)
        assert Item.objects.get().citation_key == "Doe2017"

    def test_a_key_another_reference_holds_is_stored_unchanged(self, client):
        ItemFactory(citation_key="Entered2024")
        post_state(client, self.url, editor_state())
        assert Item.objects.filter(citation_key="Entered2024").count() == 2


@pytest.mark.django_db
class TestItemUpdateView:
    def url(self, item):
        return reverse("literature:item-update", kwargs={"pk": item.pk})

    def test_opens_with_the_stored_reference(self, client):
        item = ItemFactory(title="Stored")
        context = client.get(self.url(item)).context
        assert context["editor_state"] == EditorState.from_item(item)
        assert context["item"] == item
        assert context["mode"] == "edit"
        assert [key for key in EDITOR_CONTEXT_KEYS if key not in context] == []

    def test_cancelling_returns_to_the_reference(self, client):
        item = ItemFactory()
        assert client.get(self.url(item)).context["cancel_url"] == (
            item.get_absolute_url()
        )

    def test_offers_delete_to_a_user_who_may_delete(self, client):
        item = ItemFactory()
        context = client.get(self.url(item)).context
        assert context["delete_url"] == reverse(
            "literature:item-delete", kwargs={"pk": item.pk}
        )

    def test_offers_no_delete_to_a_user_who_may_only_change(self, db):
        item = ItemFactory()
        context = user_holding("change_item").get(self.url(item)).context
        assert context["delete_url"] == ""

    def test_the_type_the_reference_is_stored_under_opens_chosen(self, client):
        item = ItemFactory(type=ItemType.THESIS)
        assert client.get(self.url(item)).context["editor_state"]["type"] == "thesis"

    def test_posting_json_changes_the_reference_it_belongs_to(self, client):
        item = ItemFactory(title="Before")
        state = EditorState.from_item(item)
        state["fields"]["title"] = "After"
        response = post_state(client, self.url(item), state)
        item.refresh_from_db()
        assert response.status_code == 200
        assert response.json()["pk"] == item.pk
        assert item.title == "After"
        assert Item.objects.count() == 1

    def test_posting_json_with_a_problem_leaves_the_reference_as_it_was(self, client):
        item = ItemFactory(title="Before")
        state = EditorState.from_item(item)
        state["fields"]["title"] = "After"
        state["type"] = ""
        response = post_state(client, self.url(item), state)
        item.refresh_from_db()
        assert response.status_code == 400
        assert item.title == "Before"

    def test_a_form_post_redirects_to_the_reference_and_says_it_is_updated(
        self, client
    ):
        item = ItemFactory()
        response = post_state_field(client, self.url(item), EditorState.from_item(item))
        assert response.status_code == 302
        assert response.url == item.get_absolute_url()
        assert len(list(get_messages(response.wsgi_request))) == 1

    def test_a_form_post_with_a_problem_draws_the_page_again_with_what_was_typed(
        self, client
    ):
        item = ItemFactory(title="Before")
        state = EditorState.from_item(item)
        state["fields"]["title"] = "Typed"
        state["fields"]["volume"] = "9" * 500
        response = post_state_field(client, self.url(item), state)
        assert response.status_code == 200
        assert response.context["editor_state"]["fields"]["title"] == "Typed"
        assert list(response.context["editor_errors"]) == ["fields.volume"]
        item.refresh_from_db()
        assert item.title == "Before"

    def test_saving_what_the_page_opened_with_leaves_the_reference_as_it_was(
        self, client
    ):
        item = ItemFactory(title="  Padded  ", abstract="One\n\nTwo\n")
        link = ItemNameFactory(item=item)
        identifier = ItemIdentifierFactory(item=item)
        date = ItemDateFactory(item=item, begin="2020")
        post_state(client, self.url(item), EditorState.from_item(item))
        item.refresh_from_db()
        assert (item.title, item.abstract) == ("  Padded  ", "One\n\nTwo\n")
        assert item.item_names.get().name_id == link.name_id
        assert item.item_identifiers.get().value == identifier.value
        assert item.item_dates.get().pk == date.pk

    def test_a_reference_that_does_not_exist_answers_not_found(self, db):
        response = user_holding("change_item").get(
            reverse("literature:item-update", kwargs={"pk": 999999})
        )
        assert response.status_code == 404


class TestCSLRoundTrip:
    def test_an_item_entered_through_the_editor_round_trips_through_csl_json(
        self, client, db
    ):
        state = editor_state(
            ItemType.ARTICLE_JOURNAL,
            title="A Representative Reference",
            container_title="Journal of Testing",
            volume="12",
            issue="3",
            page="100-110",
            abstract="An abstract with representative content.",
            language="en",
        )
        state["citation_key"] = "HandEntered2024"
        post_state(client, reverse("literature:item-create"), state)
        original = Item.objects.get(citation_key="HandEntered2024")

        original_csl = to_csl_json(original)
        round_tripped_csl = to_csl_json(from_csl_json(original_csl))

        # Every CSL key round-trips unchanged, "id" (citation_key) included: the
        # original is still in the store and its key is stored again as given, not
        # rewritten (ADR 0023).
        assert round_tripped_csl == original_csl


class TestItemImportView:
    def test_get_renders_the_form_page_with_a_format_choice_and_a_file_control(
        self, client, db
    ):
        response = client.get(reverse("literature:item-import"))
        assert response.status_code == 200
        content = response.content.decode()
        assert re.search(r'<input[^>]+name="format"[^>]+value="bibtex"', content)
        assert 'type="file"' in content

    def test_a_valid_bibtex_upload_creates_the_reference_and_responds_with_the_report(
        self, client, db
    ):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload, "skip_preview": "on"},
        )

        assert response.status_code == 200  # a report page, never a redirect
        assert Item.objects.filter(citation_key="10.1093/gji/ggz376").exists()

    def test_the_response_carries_the_counts_and_one_row_per_entry_in_source_order(
        self, client, db
    ):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload, "skip_preview": "on"},
        )

        report = response.context["report"]
        assert report.total == 1
        assert report.created == 1
        assert [row.position for row in report.rows] == [1]

    def test_a_created_row_links_to_its_reference(self, client, db):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload, "skip_preview": "on"},
        )

        item = Item.objects.get(citation_key="10.1093/gji/ggz376")
        content = response.content.decode()
        assert (
            f'href="{reverse("literature:item-detail", kwargs={"pk": item.pk})}"'
            in content
        )

    def test_the_same_file_uploaded_as_ris_behaves_the_same_way(self, client, db):
        upload = SimpleUploadedFile("publication.ris", RIS_ONE_GOOD_ENTRY.encode())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "ris", "file": upload, "skip_preview": "on"},
        )

        assert response.status_code == 200
        assert response.context["report"].created == 1
        assert response.context["report"].total == 1

    def test_a_file_mixing_a_converting_entry_with_a_failing_one_reports_each_correctly(
        self, client, db
    ):
        upload = SimpleUploadedFile("mixed.ris", RIS_ONE_GOOD_ONE_BAD.encode())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "ris", "file": upload, "skip_preview": "on"},
        )

        report = response.context["report"]
        assert report.created == 1
        assert report.failed == 1
        assert Item.objects.filter(title="A Working RIS Reference").exists()
        assert not Item.objects.filter(title="A Record With No Reference Type").exists()

    def test_the_report_is_not_paginated(self, client, db):
        upload = SimpleUploadedFile("mixed.ris", RIS_ONE_GOOD_ONE_BAD.encode())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "ris", "file": upload, "skip_preview": "on"},
        )
        assert (
            "page_obj" not in response.context or response.context["page_obj"] is None
        )


class TestItemImportViewRejects:
    def test_no_file_attached_redisplays_the_form_with_a_reason_and_imports_nothing(
        self, client, db
    ):
        response = client.post(reverse("literature:item-import"), {"format": "bibtex"})
        assert response.status_code == 200  # form_invalid renders, never redirects
        assert response.context["form"].errors["file"]
        assert Item.objects.count() == 0

    def test_no_format_chosen_redisplays_the_form_with_a_reason_and_imports_nothing(
        self, client, db
    ):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        response = client.post(reverse("literature:item-import"), {"file": upload})
        assert response.status_code == 200
        assert response.context["form"].errors["format"]
        assert Item.objects.count() == 0

    def test_an_empty_file_is_reported_with_a_reason_and_no_server_error(
        self, client, db
    ):
        upload = SimpleUploadedFile("empty.bib", b"")
        response = client.post(
            reverse("literature:item-import"), {"format": "bibtex", "file": upload}
        )
        assert response.status_code == 200
        assert response.context["form"].errors["file"]
        assert Item.objects.count() == 0

    def test_a_file_the_chosen_format_cannot_read_carries_the_formats_own_reason(
        self, client, db
    ):
        # RIS content submitted as bibtex — bibtexparser finds no "@type{" block.
        # A valid form submission previews by default now, so
        # the failure surfaces on the preview address reached by redirect,
        # not on this response directly.
        upload = SimpleUploadedFile("wrong-format.bib", RIS_ONE_GOOD_ENTRY.encode())
        response = client.post(
            reverse("literature:item-import"), {"format": "bibtex", "file": upload}
        )
        assert response.status_code == 302
        report = client.get(response.url).context["report"]
        assert report.failed == 1
        assert Item.objects.count() == 0

    def test_undecodable_bytes_are_reported_and_no_server_error_is_raised(
        self, client, db
    ):
        upload = SimpleUploadedFile("bad-bytes.ris", b"\x80\x81\x82")
        response = client.post(
            reverse("literature:item-import"), {"format": "ris", "file": upload}
        )
        assert response.status_code == 302
        report = client.get(response.url).context["report"]
        assert report.failed == 1
        # Names the encoding attempted and the offset that broke, which is
        # what a reader can act on.
        reason = report.rows[0].reason
        assert "utf-8" in reason
        assert "offset 0" in reason
        assert Item.objects.count() == 0


class TestItemImportPreviewPage:
    def test_submitting_the_form_redirects_to_the_preview_address(
        self, client, db, stage_import
    ):
        response = stage_import()
        assert response.status_code == 302
        assert response.url == reverse("literature:item-import-preview")

    def test_the_redirect_imports_nothing(self, client, db, stage_import):
        stage_import()
        assert Item.objects.count() == 0

    def test_a_get_of_the_preview_rebuilds_the_report_from_the_staged_file(
        self, client, db, stage_import
    ):
        stage_import()
        response = client.get(reverse("literature:item-import-preview"))
        assert response.status_code == 200
        report = response.context["report"]
        assert report.total == 1
        assert report.created == 1
        assert [row.position for row in report.rows] == [1]
        assert Item.objects.count() == 0

    def test_reloading_the_preview_shows_the_same_thing_and_imports_nothing(
        self, client, db, stage_import
    ):
        # Not a raw content comparison: {% csrf_token %} mints a fresh masked
        # token on every render, so two otherwise-identical responses never
        # match byte for byte. The report itself is what "the same thing"
        # means here.
        stage_import()
        first = client.get(reverse("literature:item-import-preview")).context["report"]
        second = client.get(reverse("literature:item-import-preview")).context["report"]
        assert [row.position for row in first.rows] == [
            row.position for row in second.rows
        ]
        assert first.created == second.created == 1
        assert Item.objects.count() == 0

    def test_reaching_it_with_nothing_staged_does_not_raise(self, client, db):
        response = client.get(reverse("literature:item-import-preview"))
        assert response.status_code == 200

    def test_the_session_holds_the_staged_token_and_format(
        self, client, db, stage_import
    ):
        stage_import()
        assert client.session["literature_import_token"]
        assert client.session["literature_import_format"] == "bibtex"

    def test_the_preview_page_does_not_contain_the_token(
        self, client, db, stage_import
    ):
        stage_import()
        token = client.session["literature_import_token"]
        content = client.get(reverse("literature:item-import-preview")).content.decode()
        assert token not in content

    def test_a_file_the_chosen_format_cannot_read_previews_as_a_failure(
        self, client, db
    ):
        upload = SimpleUploadedFile("wrong-format.bib", RIS_ONE_GOOD_ENTRY.encode())
        client.post(
            reverse("literature:item-import"), {"format": "bibtex", "file": upload}
        )
        response = client.get(reverse("literature:item-import-preview"))
        report = response.context["report"]
        assert report.failed == 1
        assert report.created == 0

    def test_submitting_to_the_preview_address_is_refused_not_a_server_error(
        self, client, db, stage_import
    ):
        # Nothing on the page submits here — confirm and restart each have
        # their own address — so a submission is a refusal, not a crash.
        stage_import()
        response = client.post(reverse("literature:item-import-preview"), {})
        assert response.status_code == 405


class TestItemImportRestart:
    def test_restarting_discards_the_staged_file_and_lands_on_an_empty_form(
        self, client, db, stage_import
    ):
        stage_import()
        token = client.session["literature_import_token"]
        response = client.post(reverse("literature:item-import-restart"))
        assert response.status_code == 302
        assert response.url == reverse("literature:item-import")
        assert StagedUpload().open(token) is None
        assert "literature_import_token" not in client.session

    def test_restarting_with_nothing_staged_still_lands_on_the_empty_form(
        self, client, db
    ):
        response = client.post(reverse("literature:item-import-restart"))
        assert response.status_code == 302
        assert response.url == reverse("literature:item-import")


class TestItemImportConfirm:
    def _confirm_fields(self, preview):
        """What the preview page's own confirm control posts back."""
        content = preview.content.decode()
        confirm = content[content.index(reverse("literature:item-import-confirm")) :]
        return dict(re.findall(r'name="(preview)"[^>]*value="([^"]*)"', confirm))

    def test_confirming_redirects_to_the_catalogue(self, client, db, preview_import):
        preview = preview_import()
        response = client.post(
            reverse("literature:item-import-confirm"), self._confirm_fields(preview)
        )
        assert response.status_code == 302
        assert response.url == reverse("literature:item-list")

    def test_confirming_imports_the_staged_file_and_matches_the_preview(
        self, client, db, preview_import
    ):
        preview = preview_import()
        client.post(
            reverse("literature:item-import-confirm"), self._confirm_fields(preview)
        )
        assert Item.objects.filter(citation_key="10.1093/gji/ggz376").exists()
        assert Item.objects.count() == preview.context["report"].created

    def test_confirming_leaves_one_success_message(self, client, db, preview_import):
        preview = preview_import()
        response = client.post(
            reverse("literature:item-import-confirm"),
            self._confirm_fields(preview),
            follow=True,
        )
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]

    def test_following_the_redirect_consumes_the_message(
        self, client, db, preview_import
    ):
        preview = preview_import()
        client.post(
            reverse("literature:item-import-confirm"),
            self._confirm_fields(preview),
            follow=True,
        )
        second_visit = client.get(reverse("literature:item-list"))
        assert list(get_messages(second_visit.wsgi_request)) == []

    def test_the_reader_is_not_asked_for_the_file_again(
        self, client, db, preview_import
    ):
        preview = preview_import()
        # No file and no format: what the confirm control posts back names
        # only which preview the page was showing, which reaches nothing on
        # its own.
        fields = self._confirm_fields(preview)
        assert set(fields) == {"preview"}
        client.post(reverse("literature:item-import-confirm"), fields)
        assert Item.objects.count() == 1

    def test_the_staged_file_is_gone_afterwards(self, client, db, preview_import):
        preview = preview_import()
        token = client.session["literature_import_token"]
        client.post(
            reverse("literature:item-import-confirm"), self._confirm_fields(preview)
        )
        assert StagedUpload().open(token) is None

    def test_a_confirmation_from_a_session_that_staged_nothing_imports_nothing(
        self, client, db
    ):
        response = client.post(reverse("literature:item-import-confirm"), follow=True)
        assert response.status_code == 200
        assert Item.objects.count() == 0

    def test_a_confirmation_from_a_different_session_imports_nothing(
        self, client, editor, preview_import
    ):
        # A file staged by one session is not reachable through another, even
        # the same editor's.
        preview_import()
        other_client = Client()
        other_client.force_login(editor)
        response = other_client.post(
            reverse("literature:item-import-confirm"), follow=True
        )
        assert response.status_code == 200
        assert Item.objects.count() == 0

    def test_a_confirmation_whose_staged_file_has_been_swept_imports_nothing(
        self, client, db, preview_import
    ):
        preview_import()
        token = client.session["literature_import_token"]
        # Simulate a sweep having already removed it, without waiting on
        # the retention window StagedUpload.sweep() itself is tested against
        # (tests/test_ui/test_staging.py) — the confirm view's own job is to
        # cope with the file already being gone, however that happened.
        StagedUpload().discard(token)

        response = client.post(reverse("literature:item-import-confirm"), follow=True)
        assert response.status_code == 200
        assert Item.objects.count() == 0

    def test_confirming_a_superseded_preview_imports_nothing(
        self, client, db, preview_import
    ):
        # Two previews from one session — a second tab, or going back and
        # submitting again. The first tab still shows the first preview and
        # its confirm control. Following it must not import the second file:
        # what commits is what was previewed, or nothing.
        stale = preview_import()
        preview_import("second.ris", "ris", content=RIS_ONE_GOOD_ENTRY)

        response = client.post(
            reverse("literature:item-import-confirm"),
            self._confirm_fields(stale),
            follow=True,
        )

        assert response.status_code == 200
        assert Item.objects.count() == 0

    def test_a_superseded_previews_file_is_not_left_staged(
        self, client, db, preview_import
    ):
        # The reader can no longer reach it, so nothing should be holding it
        # on disk for the retention window.
        preview_import()
        superseded = client.session["literature_import_token"]
        preview_import("second.ris", "ris", content=RIS_ONE_GOOD_ENTRY)
        assert StagedUpload().open(superseded) is None

    def test_a_second_confirmation_of_the_same_token_imports_nothing(
        self, client, db, preview_import
    ):
        preview = preview_import()
        fields = self._confirm_fields(preview)
        client.post(reverse("literature:item-import-confirm"), fields)
        assert Item.objects.count() == 1
        client.post(reverse("literature:item-import-confirm"), fields, follow=True)
        assert Item.objects.count() == 1


SAMPLE_BIB = (
    "@article{one, title={A First Held Reference}, doi={10.1000/one}, year={2020}}\n"
    "@article{two, title={A Second Held Reference}, doi={10.1000/two}, year={2021}}\n"
    "@article{three, title={A Third Fresh Reference}, "
    "doi={10.1000/three}, year={2022}}\n"
)


class TestItemImportFlagsHeldEntries:
    @staticmethod
    def hold(doi=None, title=None):
        """Store a reference the sample file's entry would duplicate."""
        item = ItemFactory(**({"title": title} if title else {}))
        if doi:
            ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value=doi)
        return item

    def test_the_preview_flags_the_entries_whose_doi_or_title_the_catalogue_holds(
        self, preview_import, db
    ):
        by_doi = self.hold(doi="10.1000/one")
        by_title = self.hold(title="A Second Held Reference")
        report = preview_import("held.bib", "bibtex", content=SAMPLE_BIB).context[
            "report"
        ]
        assert [row.duplicate_of for row in report.rows] == [by_doi, by_title, None]

    def test_every_flagged_entry_starts_ticked_to_be_left_out(self, preview_import, db):
        self.hold(doi="10.1000/one")
        context = preview_import("held.bib", "bibtex", content=SAMPLE_BIB).context
        assert context["flagged_positions"] == ["0"]

    def test_a_preview_of_a_file_the_catalogue_holds_none_of_flags_nothing(
        self, preview_import, db
    ):
        report = preview_import("held.bib", "bibtex", content=SAMPLE_BIB).context[
            "report"
        ]
        assert report.flagged == 0

    def test_confirming_leaves_out_the_entries_ticked_and_adds_the_rest(
        self, client, preview_import, db
    ):
        self.hold(doi="10.1000/one")
        preview = preview_import("held.bib", "bibtex", content=SAMPLE_BIB)
        preview_id = client.session["literature_import_preview"]
        client.post(
            reverse("literature:item-import-confirm"),
            {"preview": preview_id, "skip": ["0"]},
        )
        assert set(Item.objects.values_list("citation_key", flat=True)) >= {
            "two",
            "three",
        }
        assert not Item.objects.filter(citation_key="one").exists()
        assert preview.context["report"].created == 3

    def test_an_entry_unticked_is_added_as_a_new_reference_and_nothing_is_merged(
        self, client, preview_import, db
    ):
        held = self.hold(doi="10.1000/one")
        preview_import("held.bib", "bibtex", content=SAMPLE_BIB)
        client.post(
            reverse("literature:item-import-confirm"),
            {"preview": client.session["literature_import_preview"]},
        )
        added = Item.objects.get(citation_key="one")
        assert added.pk != held.pk
        held.refresh_from_db()
        assert held.item_identifiers.count() == 1

    def test_the_message_says_how_many_were_left_out(self, client, preview_import, db):
        self.hold(doi="10.1000/one")
        self.hold(doi="10.1000/two")
        preview_import("held.bib", "bibtex", content=SAMPLE_BIB)
        response = client.post(
            reverse("literature:item-import-confirm"),
            {
                "preview": client.session["literature_import_preview"],
                "skip": ["0", "1"],
            },
            follow=True,
        )
        (message,) = get_messages(response.wsgi_request)
        assert message.level == messages.SUCCESS
        assert "1" in str(message)
        assert "2" in str(message)

    def test_a_position_the_file_does_not_hold_leaves_nothing_out(
        self, client, preview_import, db
    ):
        preview_import("held.bib", "bibtex", content=SAMPLE_BIB)
        client.post(
            reverse("literature:item-import-confirm"),
            {
                "preview": client.session["literature_import_preview"],
                "skip": ["99", "not-a-position"],
            },
        )
        assert Item.objects.count() == 3

    def test_an_import_without_a_preview_flags_nothing_and_links_what_it_made(
        self, stage_import, db
    ):
        self.hold(doi="10.1000/one")
        response = stage_import(
            "held.bib", "bibtex", content=SAMPLE_BIB, skip_preview="on"
        )
        report = response.context["report"]
        assert report.flagged == 0
        assert all(row.item_url for row in report.rows)
        assert report.rows[0].summary.title == "A First Held Reference"

    def test_the_start_page_offers_the_format_each_file_name_suggests(self, client, db):
        response = client.get(reverse("literature:item-import"))
        suggestions = json.loads(response.context["format_extensions"])
        assert suggestions[".bib"] == "bibtex"
        assert suggestions[".ris"] == "ris"


class TestItemImportSkipPreview:
    def test_ticking_the_skip_control_imports_in_one_step(self, client, db):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload, "skip_preview": "on"},
        )
        assert response.status_code == 200
        assert Item.objects.filter(citation_key="10.1093/gji/ggz376").exists()

    def test_the_report_carries_no_confirm_control(self, client, db):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        response = client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload, "skip_preview": "on"},
        )
        content = response.content.decode()
        # The upload form the page carries above its results is a different
        # form, submitting a new file to a new run.
        assert f'action="{reverse("literature:item-import-confirm")}"' not in content

    def test_skipping_the_preview_stages_nothing(self, client, db):
        with (DATA_DIR / "publication.bib").open("rb") as handle:
            upload = SimpleUploadedFile("publication.bib", handle.read())
        client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": upload, "skip_preview": "on"},
        )
        assert "literature_import_token" not in client.session

    def test_importing_in_one_step_discards_a_file_staged_before_it(self, client, db):
        # An earlier preview left a file staged. Importing something else in
        # one step supersedes it just as previewing again would: the reader
        # cannot reach that preview any more, so nothing should still hold
        # its file — least of all a confirm that would import it a second
        # time on top of what they have just done.
        staged = SimpleUploadedFile(
            "staged.bib",
            b"@book{StagedEarlier2020, title={Staged Earlier}, year={2020}}",
        )
        client.post(
            reverse("literature:item-import"), {"format": "bibtex", "file": staged}
        )
        preview_id = (
            client.get(reverse("literature:item-import-preview"))
            .context["confirm_form"]["preview"]
            .value()
        )

        one_step = SimpleUploadedFile(
            "one-step.bib",
            b"@book{OneStepLater2021, title={One Step Later}, year={2021}}",
        )
        client.post(
            reverse("literature:item-import"),
            {"format": "bibtex", "file": one_step, "skip_preview": "on"},
        )
        after_one_step = set(Item.objects.values_list("citation_key", flat=True))
        assert after_one_step == {"OneStepLater2021"}
        assert "literature_import_token" not in client.session

        client.post(reverse("literature:item-import-confirm"), {"preview": preview_id})
        assert (
            set(Item.objects.values_list("citation_key", flat=True)) == after_one_step
        )


def import_rows(response):
    """Return the markup of each entry the page draws, in order."""
    return re.findall(
        r"<li\b[^>]*data-import-row.*?</li>", response.content.decode(), re.DOTALL
    )


def breadcrumb_links(response):
    """Return where each link of the page's breadcrumb goes."""
    content = response.content.decode()
    crumbs = content[content.index('class="mvp-crumbs') :]
    crumbs = crumbs[: crumbs.index("</nav>")]
    return re.findall(r'<a\b[^>]*href="([^"]*)"', crumbs)


class TestItemImportSweepsAbandonedFiles:
    @pytest.mark.parametrize("method", ["get", "post"])
    def test_every_request_to_the_import_page_removes_an_expired_staged_file(
        self, client, db, method
    ):
        staging = StagedUpload()
        token = staging.save(ContentFile(b"abandoned", name="abandoned.bib"))
        expired = (timezone.now() - RETENTION_WINDOW - timedelta(minutes=1)).timestamp()
        os.utime(staging.storage.path(f"{staging.directory}/{token}"), (expired,) * 2)

        getattr(client, method)(reverse("literature:item-import"))

        assert StagedUpload().open(token) is None


class TestItemImportConfirmRoute:
    def test_a_get_goes_back_to_the_import_page(self, client, db):
        response = client.get(reverse("literature:item-import-confirm"))
        assert response.status_code == 302
        assert response.url == reverse("literature:item-import")


class TestItemImportBreadcrumb:
    def test_every_import_page_has_one_link_up_to_the_catalogue(
        self, client, db, stage_import
    ):
        start = client.get(reverse("literature:item-import"))
        stage_import("held.bib", "bibtex", content=SAMPLE_BIB)
        preview = client.get(reverse("literature:item-import-preview"))
        finished = stage_import(skip_preview="on")

        assert breadcrumb_links(start) == [reverse("literature:item-list")]
        assert breadcrumb_links(preview) == [reverse("literature:item-list")]
        assert breadcrumb_links(finished) == [reverse("literature:item-list")]


class TestItemImportFormatSuggestions:
    @staticmethod
    def suggestions(client):
        response = client.get(reverse("literature:item-import"))
        return json.loads(response.context["format_extensions"])

    def test_an_ending_a_project_adds_for_a_configured_format_is_suggested(
        self, client, db, monkeypatch
    ):
        monkeypatch.setitem(FORMAT_EXTENSIONS, ".refs", "ris")
        assert self.suggestions(client)[".refs"] == "ris"

    def test_an_ending_mapped_to_a_format_not_configured_is_left_out(
        self, client, db, monkeypatch
    ):
        monkeypatch.setitem(FORMAT_EXTENSIONS, ".refs", "not-a-configured-format")
        assert ".refs" not in self.suggestions(client)


#: Five entries in the shapes a preview tells apart: two the catalogue holds (by
#: title), one it lacks, one that is only a reference type (skipped), one with no
#: reference type (fails).
HELD_TITLES = ("A First Held Reference", "A Second Held Reference")
HELD_ONLY_RIS = f"""TY  - JOUR
ID  - held1
AU  - Doe, Jane
TI  - {HELD_TITLES[0]}
PY  - 2020
JO  - Journal of Testing
ER  -

TY  - JOUR
ID  - held2
AU  - Doe, Jane
TI  - {HELD_TITLES[1]}
PY  - 2021
JO  - Journal of Testing
ER  -
"""
MIXED_RIS = (
    HELD_ONLY_RIS
    + """
TY  - JOUR
ID  - fresh
AU  - Roe, Jan
TI  - A Fresh Reference
PY  - 2022
JO  - Journal of Testing
ER  -

TY  - JOUR
ER  -

AU  - Roe, Jan
T1  - A Record With No Reference Type
ER  -
"""
)


@pytest.fixture
def held_references(db):
    """Store the two references ``MIXED_RIS`` repeats."""
    return [ItemFactory(title=title) for title in HELD_TITLES]


@pytest.fixture
def mixed_preview(held_references, preview_import):
    """Return the preview of ``MIXED_RIS``."""
    return preview_import("mixed.ris", "ris", content=MIXED_RIS)


class TestItemImportRowsAreDrawnAsTheReference:
    FOUR_AUTHORS = """TY  - JOUR
ID  - Alpha2020
AU  - Alpha, Anna
AU  - Bravo, Ben
AU  - Charlie, Cleo
AU  - Delta, Dan
TI  - A Reference With Four Authors
PY  - 2020
T2  - Journal of Testing
ER  -
"""
    NO_TITLE = """TY  - JOUR
ID  - Untitled2021
AU  - Echo, Eve
PY  - 2021
ER  -
"""

    def test_a_row_shows_title_three_names_year_and_container(self, db, preview_import):
        response = preview_import("four.ris", "ris", content=self.FOUR_AUTHORS)
        (row,) = import_rows(response)

        for shown in (
            "A Reference With Four Authors",
            "Alpha",
            "Bravo",
            "Charlie",
            "2020",
            "Journal of Testing",
        ):
            assert shown in row
        assert "Delta" not in row

    def test_the_citation_key_sits_beside_the_badge_of_an_entry_with_a_title(
        self, db, preview_import
    ):
        response = preview_import("four.ris", "ris", content=self.FOUR_AUTHORS)
        (row,) = import_rows(response)
        assert re.search(r"<code\b[^>]*>\s*Alpha2020\s*</code>", row)

    def test_the_citation_key_stands_in_for_the_title_of_an_entry_without_one(
        self, db, preview_import
    ):
        response = preview_import("none.ris", "ris", content=self.NO_TITLE)
        (row,) = import_rows(response)
        assert "Untitled2021" in row
        assert "<code" not in row


class TestItemImportRowReasons:
    def test_a_skipped_entrys_reason_is_drawn_in_its_row(self, mixed_preview):
        report = mixed_preview.context["report"]
        skipped = next(row for row in report.rows if row.outcome.value == "skipped")
        rows = import_rows(mixed_preview)

        assert skipped.reason
        assert skipped.reason in html.unescape(rows[skipped.position - 1])


class TestItemImportPreviewStates:
    def test_with_nothing_staged_it_points_back_to_the_import_page(self, client, db):
        content = client.get(reverse("literature:item-import-preview")).content.decode()
        assert f'href="{reverse("literature:item-import")}"' in content
        assert "data-import-counts" not in content

    def test_a_file_with_nothing_addable_offers_no_confirm_control(
        self, db, preview_import
    ):
        failing = "AU  - Roe, Jan\nT1  - No Reference Type\nER  -\n"
        response = preview_import("none.ris", "ris", content=failing)
        assert response.context["report"].created == 0
        assert 'id="confirm-form"' not in response.content.decode()


class TestItemImportConfirmMessage:
    def test_the_message_carries_the_added_and_the_unreadable_counts(
        self, client, db, preview_import
    ):
        content = (
            RIS_ONE_GOOD_ENTRY
            + "\n"
            + RIS_ONE_GOOD_ENTRY.replace("Working", "Second")
            + "\n"
            + RIS_ONE_GOOD_ENTRY.replace("Working", "Third")
            + "\nAU  - Roe, Jan\nT1  - No Reference Type\nER  -\n"
        )
        preview_import("counts.ris", "ris", content=content)
        response = client.post(
            reverse("literature:item-import-confirm"),
            {"preview": client.session["literature_import_preview"]},
            follow=True,
        )

        (message,) = get_messages(response.wsgi_request)
        assert re.search(r"\b3\b", str(message))
        assert re.search(r"\b1\b", str(message))


class TestItemImportConfirmKeepsEarlierEntries:
    def test_entries_added_before_a_later_one_fails_stay_added(
        self, client, db, preview_import
    ):
        content = (
            RIS_ONE_GOOD_ENTRY
            + "\nAU  - Roe, Jan\nT1  - No Reference Type\nER  -\n\n"
            + RIS_ONE_GOOD_ENTRY.replace("Working", "Later")
        )
        preview_import("partial.ris", "ris", content=content)
        client.post(
            reverse("literature:item-import-confirm"),
            {"preview": client.session["literature_import_preview"]},
        )

        assert set(Item.objects.values_list("title", flat=True)) == {
            "A Working RIS Reference",
            "A Later RIS Reference",
        }


def choose_file(page, name, content=b"x"):
    """Choose a file called ``name`` in the file control."""
    page.set_input_files(
        "#id_file", {"name": name, "mimeType": "text/plain", "buffer": content}
    )


@in_browser
class TestBrowserImportStart:
    FORMAT = "input[name=format][value={}]"

    @pytest.fixture
    def start(self, signed_in, live_server):
        signed_in.goto(f"{live_server.url}{reverse('literature:item-import')}")
        # A file chosen before Alpine has set the page up is never seen by its
        # handlers. The hint gets its inline style when Alpine reaches it, last.
        signed_in.wait_for_load_state("networkidle")
        signed_in.wait_for_selector("[data-format-hint][style]", state="attached")
        return signed_in

    @pytest.mark.parametrize(
        ("filename", "format_name"), [("refs.bib", "bibtex"), ("refs.ris", "ris")]
    )
    def test_a_file_name_selects_its_format(self, start, filename, format_name):
        choose_file(start, filename)
        expect(start.locator(self.FORMAT.format(format_name))).to_be_checked()

    def test_a_name_that_suggests_nothing_leaves_the_choice_as_it_was(self, start):
        start.check(self.FORMAT.format("ris"), force=True)
        choose_file(start, "refs.txt")
        expect(start.locator("[data-chosen-file]")).to_be_visible()
        expect(start.locator(self.FORMAT.format("ris"))).to_be_checked()
        expect(start.locator(self.FORMAT.format("bibtex"))).not_to_be_checked()

    def test_the_editor_can_choose_another_format_after_a_suggestion(self, start):
        choose_file(start, "refs.bib")
        expect(start.locator(self.FORMAT.format("bibtex"))).to_be_checked()
        start.click('[data-format="ris"]')
        expect(start.locator(self.FORMAT.format("ris"))).to_be_checked()
        expect(start.locator(self.FORMAT.format("bibtex"))).not_to_be_checked()

    def test_the_hint_is_not_shown_for_a_format_the_editor_chose(self, start):
        start.click('[data-format="ris"]')
        choose_file(start, "refs.txt")
        expect(start.locator("[data-chosen-file]")).to_be_visible()
        expect(start.locator(self.FORMAT.format("ris"))).to_be_checked()
        expect(start.locator("[data-format-hint]")).to_be_hidden()

        choose_file(start, "refs.bib")
        expect(start.locator("[data-format-hint]")).to_be_visible()
        start.click('[data-format="ris"]')
        expect(start.locator("[data-format-hint]")).to_be_hidden()

    def test_dropping_a_file_suggests_its_format_the_same_way(self, start):
        start.evaluate(
            """() => {
                const transfer = new DataTransfer();
                transfer.items.add(new File(['x'], 'dropped.ris'));
                document.querySelector('[data-dropzone]').dispatchEvent(
                    new DragEvent('drop', {
                        dataTransfer: transfer, bubbles: true, cancelable: true,
                    })
                );
            }"""
        )
        expect(start.locator(self.FORMAT.format("ris"))).to_be_checked()
        expect(start.locator("[data-format-hint]")).to_be_visible()

    def test_neither_import_button_works_until_a_file_and_a_format_are_chosen(
        self, start
    ):
        buttons = start.locator("[data-import-preview], [data-import-now]")
        expect(buttons).to_have_count(2)
        for button in buttons.all():
            expect(button).to_be_disabled()

        choose_file(start, "refs.txt")  # a file whose name suggests no format
        for button in buttons.all():
            expect(button).to_be_disabled()

        start.click('[data-format="bibtex"]')
        for button in buttons.all():
            expect(button).to_be_enabled()

    def test_choosing_a_format_without_a_file_enables_neither_button(self, start):
        start.click('[data-format="bibtex"]')
        expect(start.locator(self.FORMAT.format("bibtex"))).to_be_checked()
        for button in start.locator("[data-import-preview], [data-import-now]").all():
            expect(button).to_be_disabled()


def count_of(page, kind):
    """Return the number a count button of the preview shows."""
    return int(page.locator(f"[data-count={kind}] .tabular-nums").inner_text())


@pytest.fixture
def preview(signed_in, live_server, mixed_preview):
    """Return the browser on the preview of ``MIXED_RIS``."""
    signed_in.goto(f"{live_server.url}{reverse('literature:item-import-preview')}")
    expect(signed_in.locator("[data-import-row]")).to_have_count(5)
    return signed_in


@in_browser
class TestBrowserImportPreviewNarrowing:
    # The mixed file holds, in order: two flagged entries, a new one, a skipped
    # one and a failed one. Flagged entries start ticked, so they count as skipped.
    ROWS_LISTED = {"created": 1, "flagged": 2, "skipped": 3, "failed": 1}

    @pytest.mark.parametrize("kind", ROWS_LISTED)
    def test_pressing_a_count_lists_only_that_kind_without_a_request(
        self, preview, kind
    ):
        requests = []
        preview.on("request", lambda request: requests.append(request.url))

        preview.click(f"[data-count={kind}]")

        visible = preview.locator("[data-import-row]:visible")
        expect(visible).to_have_count(self.ROWS_LISTED[kind])
        assert requests == []

    def test_pressing_the_same_count_again_lists_every_entry(self, preview):
        preview.click("[data-count=failed]")
        expect(preview.locator("[data-import-row]:visible")).to_have_count(1)
        preview.click("[data-count=failed]")
        expect(preview.locator("[data-import-row]:visible")).to_have_count(5)

    def test_show_all_lists_every_entry(self, preview):
        preview.click("[data-count=failed]")
        expect(preview.locator("[data-import-row]:visible")).to_have_count(1)
        preview.click("[data-show-all]")
        expect(preview.locator("[data-import-row]:visible")).to_have_count(5)

    def test_narrowing_never_changes_the_counts(self, preview):
        before = {kind: count_of(preview, kind) for kind in self.ROWS_LISTED}
        preview.click("[data-count=flagged]")
        expect(preview.locator("[data-import-row]:visible")).to_have_count(2)
        assert {kind: count_of(preview, kind) for kind in self.ROWS_LISTED} == before


@in_browser
class TestBrowserImportPreviewDuplicates:
    @staticmethod
    def flagged_ticks(page):
        return page.locator("[data-import-row][data-flagged] input[type=checkbox]")

    def test_unticking_a_flagged_entry_adds_it_and_moves_the_numbers(self, preview):
        first = preview.locator("[data-import-row][data-flagged]").first
        badge = first.locator("[data-row-badge]")
        expect(badge).to_have_attribute("data-state", "skipped")

        first.locator("input[type=checkbox]").uncheck()

        expect(badge).to_have_attribute("data-state", "new")
        expect(preview.locator("[data-count=created] .tabular-nums")).to_have_text("2")
        expect(preview.locator("[data-count=skipped] .tabular-nums")).to_have_text("2")
        expect(preview.locator("[data-import-confirm]")).to_contain_text(
            re.compile(r"\b2\b")
        )
        # "1 of 2 possible duplicates will be skipped": the count fell, the total
        # did not.
        expect(preview.locator("[data-import-duplicates] .font-semibold")).to_have_text(
            re.compile(r"^\s*1\D+2\D*$")
        )

    def test_add_them_all_unticks_every_flagged_entry(self, preview):
        preview.click("[data-keep-all]")
        for tick in self.flagged_ticks(preview).all():
            expect(tick).not_to_be_checked()

    def test_skip_them_all_ticks_every_flagged_entry_again(self, preview):
        preview.click("[data-keep-all]")
        preview.click("[data-skip-all]")
        for tick in self.flagged_ticks(preview).all():
            expect(tick).to_be_checked()

    def test_review_them_lists_only_the_flagged_entries(self, preview):
        preview.click("[data-review-duplicates]")
        expect(preview.locator("[data-import-row]:visible")).to_have_count(2)
        expect(
            preview.locator("[data-import-row][data-flagged]:visible")
        ).to_have_count(2)


@in_browser
class TestBrowserImportConfirmControl:
    def test_the_add_button_is_disabled_while_every_new_entry_is_flagged_and_ticked(
        self, signed_in, live_server, held_references, preview_import
    ):
        preview_import("held.ris", "ris", content=HELD_ONLY_RIS)
        signed_in.goto(f"{live_server.url}{reverse('literature:item-import-preview')}")
        confirm = signed_in.locator("[data-import-confirm]")
        expect(confirm).to_be_disabled()

        signed_in.locator("[data-import-row][data-flagged] input").first.uncheck()

        expect(confirm).to_be_enabled()


class TestItemDetailView:
    def test_carried_fields_appear_and_absent_fields_do_not(self, client, db):
        item = ItemFactory(title="Full Record", edition="2nd", section="")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        rows = {
            str(label): value
            for section in response.context["reference"].detail_sections
            for label, value in section["rows"]
        }
        assert rows[str(FieldLabels.label(item.type, "edition"))] == "2nd"
        assert str(FieldLabels.label(item.type, "section")) not in rows

    def test_a_reference_with_a_long_author_list_relates_only_the_first_sixty(
        self, client, db
    ):
        item = ItemFactory()
        names = Name.objects.bulk_create(
            Name(family=f"Author{number:04}") for number in range(150)
        )
        ItemName.objects.bulk_create(
            ItemName(item=item, name=name, role=NameRole.AUTHOR, order=order)
            for order, name in enumerate(names)
        )
        shares_first = ItemFactory()
        ItemNameFactory(item=shares_first, name=names[0], role=NameRole.AUTHOR)
        shares_last = ItemFactory()
        ItemNameFactory(item=shares_last, name=names[-1], role=NameRole.AUTHOR)
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert response.status_code == 200
        assert response.context["reference"].by_same_authors == [shares_first]

    @pytest.mark.slow
    def test_a_reference_with_more_than_a_thousand_authors_opens(self, client, db):
        # On SQLite, a query over every author's name at once exceeds the
        # 1,000-deep expression limit on Django 5.2.
        item = ItemFactory()
        names = Name.objects.bulk_create(
            Name(family=f"Author{number:04}") for number in range(1001)
        )
        ItemName.objects.bulk_create(
            ItemName(item=item, name=name, role=NameRole.AUTHOR, order=order)
            for order, name in enumerate(names)
        )
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert response.status_code == 200

    def test_the_page_is_titled_with_the_full_title(self, client, db):
        # str(item) cuts a title at 80 characters for lists; the page about
        # the item names it in full.
        title = "A " + "very " * 30 + "long title"
        item = ItemFactory(title=title)
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert response.context["page"]["title"] == title

    def test_a_bare_doi_links_to_doi_org(self, client, db):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type="DOI", value="10.1234/abc")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert 'href="https://doi.org/10.1234/abc"' in response.content.decode()

    def test_the_publication_line_carries_volume_issue_and_pages(self, client, db):
        item = ItemFactory(
            container_title="A Journal", volume="27", issue="3", page="379-423"
        )
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert response.context["reference"].numbering == "Vol. 27, no. 3, pp. 379-423"

    def test_contributors_grouped_by_role_and_in_stored_order(self, client, db):
        item = ItemFactory()
        first_author = ItemNameFactory(item=item, role=NameRole.AUTHOR)
        second_author = ItemNameFactory(item=item, role=NameRole.AUTHOR)
        editor = ItemNameFactory(item=item, role=NameRole.EDITOR)
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        assert (
            content.index(name_text(first_author.name))
            < content.index(name_text(second_author.name))
            < content.index(name_text(editor.name))
        )

    def test_item_type_reads_as_its_label_not_its_stored_slug(self, client, db):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        content = client.get(
            reverse("literature:item-detail", kwargs={"pk": item.pk})
        ).content.decode()
        assert str(ItemType.ARTICLE_JOURNAL.label) in content
        assert "article-journal" not in content

    def test_year_only_date_renders_at_its_own_precision(self, client, db):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="1998")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        assert "1998" in content
        assert "1998-01-01" not in content

    def test_full_date_renders_at_its_own_precision(self, client, db):
        item = ItemFactory()
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="1998-03-14")
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2001")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert "14 Mar 1998" in response.content.decode()

    def test_range_date_shown_as_a_range(self, client, db):
        item = ItemFactory()
        ItemDateFactory(
            item=item,
            date_type=DateType.EVENT_DATE,
            begin="2020-01-01",
            end="2020-01-05",
        )
        ItemDateFactory(item=item, date_type=DateType.ACCESSED, begin="2021")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        assert "1\N{EN DASH}5 Jan 2020" in content

    def test_identifiers_show_their_type_including_types_the_store_does_not_recognise(
        self, client, db
    ):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type="ARK", value="ark:/12345/x")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        assert "ARK" in content
        assert "ark:/12345/x" in content

    def test_identifier_addressing_a_resolvable_location_is_followable(
        self, client, db
    ):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type="URL", value="https://example.org/paper")
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert 'href="https://example.org/paper"' in response.content.decode()

    def test_identifier_carrying_a_script_scheme_is_never_followable(self, client, db):
        # An unrecognised identifier type skips format validation entirely,
        # so the value reaching this page is arbitrary stored text.
        item = ItemFactory()
        payload = "javascript://%0aalert(document.cookie)"
        ItemIdentifierFactory(item=item, type="CUSTOM", value=payload)
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        assert f'href="{payload}"' not in content
        assert 'href="javascript' not in content
        # Still shown in full, just as text rather than as a link.
        assert payload in content

    def test_missing_item_is_a_404(self, client, db):
        response = client.get(reverse("literature:item-detail", kwargs={"pk": 999999}))
        assert response.status_code == 404

    def test_renders_without_contributors_dates_or_identifiers(self, client, db):
        item = ItemFactory()
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert response.status_code == 200

    @pytest.mark.parametrize("item_type", ItemType.values)
    def test_renders_for_every_item_type(self, client, db, item_type):
        item = ItemFactory(type=item_type)
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        assert response.status_code == 200

    def test_breadcrumb_links_to_the_catalogue_by_its_resolved_url(self, client, db):
        # The plain MVPDetailView.crud_views mapping is un-namespaced, so
        # reverse('item-list') raises NoReverseMatch under this app's
        # namespaced urls.py; resolve_crud_url is what prevents that.
        item = ItemFactory()
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        catalogue_url = reverse("literature:item-list")
        assert f'href="{catalogue_url}"' in content

    def test_contributor_names_link_to_their_page(self, client, db):
        # The only reachability path into the contributor page
        # is a link from here.
        item = ItemFactory()
        item_name = ItemNameFactory(item=item, role=NameRole.AUTHOR)
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        contributor_url = reverse(
            "literature:contributor-detail", kwargs={"pk": item_name.name.pk}
        )
        assert f'href="{contributor_url}"' in content

    def test_the_edit_action_renders_and_points_at_the_update_page(self, client, db):
        # Directory alone renders nothing without show_update_action.
        item = ItemFactory()
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        update_url = reverse("literature:item-update", kwargs={"pk": item.pk})
        assert f'href="{update_url}"' in content

    def test_the_delete_action_renders_and_points_at_the_delete_page(self, client, db):
        item = ItemFactory()
        response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
        content = response.content.decode()
        delete_url = reverse("literature:item-delete", kwargs={"pk": item.pk})
        assert f'href="{delete_url}"' in content

    def test_a_reader_is_offered_no_editing_and_no_completion_prompt(
        self, reader_client, db
    ):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        response = reader_client.get(item.get_absolute_url())
        content = response.content.decode()
        assert "data-literature-edit" not in content
        assert "data-literature-delete" not in content
        assert "data-literature-complete-record" not in content

    def test_an_editor_is_offered_what_the_record_lacks_each_opening_the_editor(
        self, client, db
    ):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        content = client.get(item.get_absolute_url()).content.decode()
        update_url = reverse("literature:item-update", kwargs={"pk": item.pk})
        assert "data-literature-complete-record" in content
        assert f'href="{update_url}#identifier-DOI"' in content

    def test_read_online_opens_the_reference_where_its_identifier_leads(
        self, client, db
    ):
        item = ItemFactory()
        ItemIdentifierFactory(item=item, type="DOI", value="10.1000/xyz123")
        content = client.get(item.get_absolute_url()).content.decode()
        assert 'href="https://doi.org/10.1000/xyz123"' in content
        assert "data-literature-read-online" in content


#: The view each catalogue route serves, for what a test reads off the view itself.
CATALOGUE_VIEWS = {
    "literature:item-list": ItemTableView,
    "item-list-cards": ItemListView,
}


def result_count_text(content):
    """Return the words the toolbar's result count shows."""
    match = re.search(r"data-result-count[^>]*>\s*([^<]*?)\s*<", content)
    assert match, "no result count drawn"
    return match.group(1)


def clear_filters_href(content):
    """Return the unescaped address of the toolbar's clear-filters link, or ``None``."""
    match = re.search(r"<a\b[^>]*data-clear-filters[^>]*>", content)
    if match is None:
        return None
    href = re.search(r'href="([^"]*)"', match.group(0))
    assert href, "the clear-filters link has no address"
    return html.unescape(href.group(1))


def tag_text(content, marker, end):
    """Return the text between ``marker`` and the next ``end``, tags removed."""
    start = content.index(marker) + len(marker)
    stop = content.index(end, start)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", content[start:stop])).split())


class TestAnEmptyCatalogue:
    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_draws_the_views_own_empty_state(self, client, db, route_name):
        view = CATALOGUE_VIEWS[route_name]
        response = client.get(reverse(route_name))
        content = response.content.decode()
        assert response.status_code == 200
        assert "mvp-list-empty" in content
        assert str(view.empty_state_heading) in content


class TestASearchMatchingNothing:
    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_is_not_reported_as_an_empty_catalogue_and_keeps_the_toolbar(
        self, client, db, route_name
    ):
        ItemFactory(title="Whale Migration")
        view = CATALOGUE_VIEWS[route_name]
        response = client.get(reverse(route_name), {"q": "zzzzqqqq"})
        content = response.content.decode()
        assert response.status_code == 200
        assert "mvp-list-empty" in content
        assert str(view.empty_state_heading) not in content
        assert 'name="q"' in content

    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    def test_a_filter_matching_nothing_gets_the_same_state(
        self, client, db, route_name
    ):
        ItemFactory(type=ItemType.BOOK)
        view = CATALOGUE_VIEWS[route_name]
        response = client.get(reverse(route_name), {"year_from": "1"})
        content = response.content.decode()
        assert "mvp-list-empty" in content
        assert str(view.empty_state_heading) not in content


@pytest.fixture
def two_credited_references(db):
    """Two references of different types, both credited to one contributor."""
    contributor = NameFactory(family="Larsen")
    for item_type in (ItemType.ARTICLE_JOURNAL, ItemType.REVIEW):
        item = ItemFactory(type=item_type, container_title="Nature")
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
    return contributor


class TestTheToolbarCountAndClearLink:
    @pytest.fixture
    def pages(self, two_credited_references):
        return {
            "card list": reverse("item-list-cards"),
            "contributor": reverse(
                "literature:contributor-detail",
                kwargs={"pk": two_credited_references.pk},
            ),
        }

    @pytest.mark.parametrize("page", ["card list", "contributor"])
    def test_states_how_many_references_match_and_offers_no_clear_link_unfiltered(
        self, client, pages, page
    ):
        content = client.get(pages[page]).content.decode()
        assert result_count_text(content) == "2 references"
        assert clear_filters_href(content) is None

    @pytest.mark.parametrize("page", ["card list", "contributor"])
    def test_a_filter_in_force_narrows_the_count_and_offers_the_way_back(
        self, client, pages, page
    ):
        response = client.get(pages[page], {"type": ItemType.REVIEW})
        content = response.content.decode()
        assert result_count_text(content) == "1 reference"
        href = clear_filters_href(content)
        assert href == response.context["clear_filters_url"]
        assert client.get(href).context["result_count"] == 2


class TestCatalogueDoiSearch:
    @pytest.mark.parametrize("route_name", CATALOGUE_ROUTES)
    @pytest.mark.parametrize(
        "typed",
        ["https://doi.org/10.5555/abc.123", "doi:10.5555/abc.123", "10.5555/ABC.123"],
    )
    def test_finds_the_reference_however_the_doi_is_typed(self, db, route_name, typed):
        item = ItemFactory(title="Unrelated")
        ItemIdentifierFactory(item=item, value="10.5555/abc.123")
        ItemFactory()
        assert catalogue_pks(route_name, {"q": typed}) == {item.pk}


class TestCatalogueQueryCountUnderSearchAndFilter:
    @pytest.mark.parametrize(
        ("route_name", "params"),
        [
            ("item-list-cards", {"q": "whale"}),
            ("item-list-cards", {"type": ItemType.ARTICLE_JOURNAL}),
            ("literature:item-list", {"type": ItemType.ARTICLE_JOURNAL}),
        ],
        ids=["cards-search", "cards-filter", "table-filter"],
    )
    def test_does_not_grow_with_row_count(
        self, client, add_items, django_assert_num_queries, route_name, params
    ):
        fields = {"title": "Whale Reference", "type": ItemType.ARTICLE_JOURNAL}
        add_items(3, **fields)
        url = reverse(route_name)
        client.get(url, params)
        with CaptureQueriesContext(connection) as few:
            client.get(url, params)
        add_items(12, **fields)
        with django_assert_num_queries(len(few)):
            response = client.get(url, params)
        assert response.status_code == 200


class StatusFilterSet(ItemFilterSet):
    """A project's own filter set: the catalogue's plus a status filter."""

    status = django_filters.CharFilter(field_name="status")

    def toolbar(self):
        helper = super().toolbar()
        helper.layout.append(Field("status"))
        return helper


class StatusTableFilterSet(StatusFilterSet, ItemTableFilterSet):
    pass


class StatusCardView(ItemListView):
    filterset_class = StatusFilterSet


class StatusTableView(ItemTableView):
    filterset_class = StatusTableFilterSet


class TestAProjectsOwnFilterSet:
    @pytest.mark.parametrize("view_class", [StatusCardView, StatusTableView])
    def test_the_toolbar_and_the_narrowing_follow_it(
        self, client, db, settings, view_class
    ):
        settings.LITERATURE = {
            "CATALOGUE_VIEW": f"{view_class.__module__}.{view_class.__name__}"
        }
        wanted = ItemFactory(status="in press")
        ItemFactory(status="")
        url = reverse("literature:item-list")
        response = client.get(url, {"status": "in press"})
        assert 'name="status"' in response.content.decode()
        assert catalogue_pks_in(response) == {wanted.pk}
        assert 'name="status"' not in self.default_page(client, settings, url)

    @staticmethod
    def default_page(client, settings, url):
        settings.LITERATURE = {}
        return client.get(url).content.decode()


def catalogue_pks_in(response):
    """Return the primary keys a catalogue response lists, in either presentation."""
    if "table" in response.context:
        return {row.record.pk for row in response.context["table"].page.object_list}
    return {obj.pk for obj in response.context["object_list"]}


@pytest.fixture
def project_card(tmp_path, settings):
    """Put the project's own ``literature/ui/item_list_item.html`` first on the path."""
    directory = tmp_path / "project_templates"
    (directory / "literature" / "ui").mkdir(parents=True)
    (directory / "literature" / "ui" / "item_list_item.html").write_text(
        '<div data-project-card="{{ object.pk }}"></div>'
    )
    engine = settings.TEMPLATES[0]
    settings.TEMPLATES = [{**engine, "DIRS": [str(directory), *engine.get("DIRS", [])]}]


class TestAProjectsOwnCard:
    @pytest.fixture
    def pages(self, db):
        contributor = NameFactory(family="Larsen")
        items = [
            ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
            for _ in range(2)
        ]
        for item in items:
            ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        return items, {
            "card list": (reverse("item-list-cards"), {}),
            "contributor": (
                reverse("literature:contributor-detail", kwargs={"pk": contributor.pk}),
                {},
            ),
            "journal": (reverse("literature:journal-detail"), {"name": "Nature"}),
        }

    @pytest.mark.parametrize("page", ["card list", "contributor", "journal"])
    def test_replaces_the_catalogues_card(self, client, project_card, pages, page):
        items, urls = pages
        url, params = urls[page]
        content = client.get(url, params).content.decode()
        for item in items:
            assert f'data-project-card="{item.pk}"' in content
        assert "data-item-card" not in content


class TestTheContributorPageIsOpenToAnyone:
    def test_opens_for_a_visitor_who_is_not_signed_in(self, anonymous_client, db):
        contributor = NameFactory(family="Larsen", given="")
        ItemNameFactory(
            item=ItemFactory(title="Open Work"), name=contributor, role=NameRole.AUTHOR
        )
        response = anonymous_client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        assert response.status_code == 200
        assert "Open Work" in response.content.decode()


@pytest.fixture
def contributor_page(client):
    """Return a function that opens a contributor's page."""

    def open_page(contributor, **params):
        return client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk}),
            params,
        )

    return open_page


class TestAContributorCreditedOnNothing:
    def test_shows_the_empty_state_of_the_view(self, contributor_page, db):
        response = contributor_page(NameFactory())
        assert response.status_code == 200
        content = response.content.decode()
        assert "mvp-list-empty" in content
        assert str(ContributorDetailView.empty_state_heading) in content


class TestTheContributorHeadingCountAndYears:
    @staticmethod
    def credit_issued(contributor, *years):
        for year in years:
            item = ItemFactory()
            ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
            ItemDateFactory(item=item, date_type=DateType.ISSUED, begin=year)

    def heading(self, response):
        return tag_text(response.content.decode(), "data-contributor-head", "</header>")

    def test_gives_the_count_and_the_first_and_last_year(self, contributor_page, db):
        contributor = NameFactory()
        self.credit_issued(contributor, "1998", "2021")
        heading = self.heading(contributor_page(contributor))
        assert "2 references" in heading
        assert "1998\N{EN DASH}2021" in heading

    def test_gives_a_single_year_once(self, contributor_page, db):
        contributor = NameFactory()
        self.credit_issued(contributor, "2005", "2005")
        heading = self.heading(contributor_page(contributor))
        assert heading.count("2005") == 1
        assert "\N{EN DASH}" not in heading

    def test_a_single_reference_is_counted_in_the_singular(self, contributor_page, db):
        contributor = NameFactory()
        self.credit_issued(contributor, "2005")
        assert "1 reference" in self.heading(contributor_page(contributor))
        assert "1 references" not in self.heading(contributor_page(contributor))


class TestTheContributorSidebarLeavesOutEmptyLists:
    def test_a_sole_name_outside_any_journal_has_no_co_contributors_or_journals(
        self, contributor_page, db
    ):
        contributor = NameFactory()
        item = ItemFactory(type=ItemType.BOOK, container_title="")
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        response = contributor_page(contributor)
        content = response.content.decode()
        assert response.context["has_co_contributors"] is False
        assert response.context["has_journals"] is False
        assert "data-contributor-together" not in content
        assert "data-contributor-venues" not in content

    def test_a_shared_reference_in_a_journal_draws_both(self, contributor_page, db):
        contributor = NameFactory()
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=NameFactory(), role=NameRole.AUTHOR)
        content = contributor_page(contributor).content.decode()
        assert "data-contributor-together" in content
        assert "data-contributor-venues" in content


def writers(item, count, role=NameRole.AUTHOR):
    """Credit ``count`` authors (Writer00, Writer01 ...) on ``item``; return them."""
    names = [NameFactory(family=f"Writer{n:02}", given="") for n in range(count)]
    for order, name in enumerate(names):
        ItemNameFactory(item=item, name=name, role=role, order=order)
    return names


def section(content, marker):
    """Return the ``<section>`` that carries ``marker`` as a hook."""
    start = content.index(marker)
    return content[start : content.index("</section>", start)]


class TestTheReferencePageAuthors:
    def test_hides_the_authors_past_the_eighth_behind_a_count_of_the_rest(
        self, client, db
    ):
        item = ItemFactory()
        writers(item, 10)
        content = client.get(item.get_absolute_url()).content.decode()
        button = re.search(
            r"data-literature-more-authors[^>]*>\s*(.*?)\s*</button>", content, re.S
        )
        assert button.group(1) == "and 2 more"
        for hidden in ("Writer08", "Writer09"):
            assert re.search(
                rf'<span x-show="all" x-cloak>\s*<a[^>]*>\s*{hidden}\s*</a>', content
            )
        assert not re.search(
            r'<span x-show="all" x-cloak>\s*<a[^>]*>\s*Writer07\s*</a>', content
        )

    def test_a_short_list_has_no_control(self, client, db):
        item = ItemFactory()
        writers(item, 8)
        content = client.get(item.get_absolute_url()).content.decode()
        assert "data-literature-more-authors" not in content


class TestTheReferencePageTitleBlock:
    def test_the_citation_key_stands_in_for_a_missing_title(self, client, db):
        item = ItemFactory(title="", citation_key="Untitled2026")
        response = client.get(item.get_absolute_url())
        content = response.content.decode()
        heading = tag_text(content, "data-literature-title>", "</h1>")
        assert heading == "Untitled2026"
        assert response.context["view"].get_page_title() == "Untitled2026"
        assert "Untitled2026" in re.search(
            r"<title>(.*?)</title>", content, re.S
        ).group(1)

    def test_shows_the_status_and_the_language(self, client, db):
        item = ItemFactory(status="in press", language="de")
        content = client.get(item.get_absolute_url()).content.decode()
        block = tag_text(
            content, "data-literature-title-block", "data-literature-title>"
        )
        assert "in press" in block
        assert re.search(r"(^|\s)de(\s|$)", block)


class TestTheReferencePageAbstract:
    @staticmethod
    def folds(client, abstract):
        item = ItemFactory(abstract=abstract)
        content = client.get(item.get_absolute_url()).content.decode()
        return re.search(
            r'x-data="\{ open: false, long: (true|false) \}"'
            r"\s+data-literature-abstract",
            content,
        ).group(1)

    def test_a_long_abstract_starts_folded(self, client, db):
        assert self.folds(client, "a" * 1000) == "true"

    def test_a_short_abstract_is_not_folded(self, client, db):
        assert self.folds(client, "A short abstract.") == "false"


class TestTheReferencePageDatesAndNotes:
    def test_the_line_gives_when_the_reference_was_added_and_last_changed(
        self, client, db
    ):
        item = ItemFactory()
        Item.objects.filter(pk=item.pk).update(
            created=datetime(2019, 3, 4, 12, tzinfo=UTC),
            modified=datetime(2020, 11, 9, 12, tzinfo=UTC),
        )
        content = client.get(item.get_absolute_url()).content.decode()
        assert "4 Mar 2019" in content
        assert "9 Nov 2020" in content

    def test_a_note_and_an_annotation_are_drawn_among_the_details(self, client, db):
        item = ItemFactory(note="Check the page proofs", annote="Worth a second read")
        content = client.get(item.get_absolute_url()).content.decode()
        details = section(content, "data-literature-details")
        assert "Check the page proofs" in details
        assert "Worth a second read" in details


class TestTheReferencePageCopyButtons:
    def test_each_identifier_and_the_key_can_be_copied_and_so_can_the_link(
        self, client, db
    ):
        item = ItemFactory(citation_key="Larsen2021")
        ItemIdentifierFactory(item=item, type=IdentifierType.DOI, value="10.5555/abc.1")
        ItemIdentifierFactory(
            item=item, type=IdentifierType.ISBN, value="9780306406157"
        )
        response = client.get(item.get_absolute_url())
        content = response.content.decode()
        identifiers = {
            i["value"] if isinstance(i, dict) else i.value
            for i in response.context["reference"].identifiers
        }
        copied = set(re.findall(r'data-copy-value="([^"]*)"', content))
        assert len(identifiers) == 2
        assert copied == identifiers | {"Larsen2021"}
        assert "data-copy-address" in content


class TestTheReferencePageRelatedLists:
    @pytest.fixture
    def related(self, db):
        larsen = NameFactory(family="Larsen", given="")
        smith = NameFactory(family="Smith", given="")
        first = ItemFactory(title="First Paper", container_title="Journal J")
        ItemNameFactory(item=first, name=larsen, role=NameRole.AUTHOR)
        second = ItemFactory(title="Second Paper", container_title="Other Journal")
        ItemNameFactory(item=second, name=larsen, role=NameRole.AUTHOR, order=0)
        ItemNameFactory(item=second, name=smith, role=NameRole.AUTHOR, order=1)
        third = ItemFactory(title="Third Paper", container_title="Journal J")
        return first, second, third

    def test_draws_both_sections_as_cards(self, client, related):
        first, *_ = related
        content = client.get(first.get_absolute_url()).content.decode()
        authors = section(content, 'data-literature-related="authors"')
        journal = section(content, 'data-literature-related="journal"')
        assert "Second Paper" in authors
        assert "data-item-card" in authors
        assert "Third Paper" in journal
        assert "data-item-card" in journal

    def test_the_journal_heading_names_the_journal(self, client, related):
        first, *_ = related
        content = client.get(first.get_absolute_url()).content.decode()
        journal = section(content, 'data-literature-related="journal"')
        assert "Journal J" in tag_text(journal, "<h2", "</h2>")

    def test_the_authors_of_this_reference_are_in_bold_and_the_others_are_not(
        self, client, related
    ):
        first, *_ = related
        content = client.get(first.get_absolute_url()).content.decode()
        authors = section(content, 'data-literature-related="authors"')
        larsen = re.search(r'data-highlighted="(\w+)"[^>]*>\s*Larsen', authors)
        smith = re.search(r'data-highlighted="(\w+)"[^>]*>\s*Smith', authors)
        assert larsen.group(1) == "yes"
        assert smith.group(1) == "no"

    def test_the_heading_follows_how_many_authors_the_reference_has(
        self, client, related
    ):
        first, second, _ = related

        def heading(item):
            content = client.get(item.get_absolute_url()).content.decode()
            related_authors = section(content, 'data-literature-related="authors"')
            return tag_text(related_authors, "<h2", "</h2>")

        assert heading(first) != heading(second)


class TestTheNoAbstractPrompt:
    def test_shows_to_someone_who_may_edit_with_a_link_to_the_field(self, client, db):
        item = ItemFactory(abstract="")
        content = client.get(item.get_absolute_url()).content.decode()
        assert "data-literature-no-abstract" in content
        assert "#field-abstract" in content

    def test_is_left_out_for_a_reader(self, reader_client, db):
        item = ItemFactory(abstract="")
        response = reader_client.get(item.get_absolute_url())
        assert response.status_code == 200
        assert "data-literature-no-abstract" not in response.content.decode()
        assert "#field-abstract" not in response.content.decode()


class TestItemDeleteView:
    def test_get_renders_a_confirmation_naming_the_reference_and_deletes_nothing(
        self, client, db
    ):
        item = ItemFactory(title="A Reference Marked For Removal")
        response = client.get(reverse("literature:item-delete", kwargs={"pk": item.pk}))
        assert response.status_code == 200
        assert "A Reference Marked For Removal" in response.content.decode()
        assert Item.objects.filter(pk=item.pk).exists()

    def test_declining_returns_to_the_references_own_page_and_the_item_still_exists(
        self, client, db
    ):
        # MVPDeleteView.get_back_url() falls back to
        # the catalogue list, and the detail page's own delete link carries no
        # ?back (only the update page's does), so declining would otherwise
        # strand the reader on the catalogue instead of the reference they
        # chose not to remove.
        item = ItemFactory()
        response = client.get(reverse("literature:item-delete", kwargs={"pk": item.pk}))
        detail_url = reverse("literature:item-detail", kwargs={"pk": item.pk})
        assert response.context["back_url"] == detail_url
        assert f'href="{detail_url}"' in response.content.decode()
        assert Item.objects.filter(pk=item.pk).exists()

    def test_an_inherited_back_parameter_is_honoured_ahead_of_the_reference_page(
        self, client, db
    ):
        # get_back_url() honours a validated ?back first — only once
        # that is absent does it fall through to the reference's own page.
        item = ItemFactory()
        response = client.get(
            reverse("literature:item-delete", kwargs={"pk": item.pk}),
            {"back": "/catalogue/"},
        )
        assert response.context["back_url"] == "/catalogue/"

    def test_post_removes_the_item_with_its_names_dates_and_identifiers_and_redirects_to_the_catalogue(
        self, client, populated_item
    ):
        item = populated_item
        item_name_pk = item.item_names.get().pk
        item_date_pk = item.item_dates.get().pk
        item_identifier_pk = item.item_identifiers.get().pk

        response = client.post(
            reverse("literature:item-delete", kwargs={"pk": item.pk})
        )

        assert response.status_code == 302
        assert response.url == reverse("literature:item-list")
        assert not Item.objects.filter(pk=item.pk).exists()
        assert not ItemName.objects.filter(pk=item_name_pk).exists()
        assert not ItemDate.objects.filter(pk=item_date_pk).exists()
        assert not ItemIdentifier.objects.filter(pk=item_identifier_pk).exists()

    def test_names_survive_deletion_whether_or_not_credited_elsewhere(self, client, db):
        # Nothing points from Item to Name directly, only ItemName
        # rows cascade, so this is already true of the model; the test
        # asserts the guarantee rather than any code that implements it.
        # Covers both a contributor still credited elsewhere
        # and one left credited on nothing, whose own page still has to
        # render.
        item = ItemFactory()
        other_item = ItemFactory()
        shared_contributor = NameFactory()
        solo_contributor = NameFactory()
        ItemNameFactory(item=item, name=shared_contributor, role=NameRole.AUTHOR)
        ItemNameFactory(item=other_item, name=shared_contributor, role=NameRole.EDITOR)
        ItemNameFactory(item=item, name=solo_contributor, role=NameRole.AUTHOR)

        client.post(reverse("literature:item-delete", kwargs={"pk": item.pk}))

        assert Name.objects.filter(pk=shared_contributor.pk).exists()
        assert Name.objects.filter(pk=solo_contributor.pk).exists()

        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": solo_contributor.pk})
        )
        assert response.status_code == 200

    def test_unknown_pk_is_a_404(self, client, db):
        response = client.get(reverse("literature:item-delete", kwargs={"pk": 999999}))
        assert response.status_code == 404

    def test_deleting_adds_a_success_message(self, client, db):
        item = ItemFactory()
        response = client.post(
            reverse("literature:item-delete", kwargs={"pk": item.pk}), follow=True
        )
        assert [m.level for m in get_messages(response.wsgi_request)] == [
            messages.SUCCESS
        ]

    def test_deleting_the_last_reference_leaves_the_catalogues_empty_state(
        self, client, db
    ):
        from literature.ui.views import ItemListView

        item = ItemFactory()
        response = client.post(
            reverse("literature:item-delete", kwargs={"pk": item.pk}), follow=True
        )
        assert response.redirect_chain[-1][0] == reverse("literature:item-list")
        assert str(ItemListView.empty_state_heading) in response.content.decode()

    def test_deleting_one_of_several_references_leaves_no_empty_state(self, client, db):
        from literature.ui.views import ItemListView

        item = ItemFactory()
        ItemFactory()
        response = client.post(
            reverse("literature:item-delete", kwargs={"pk": item.pk}), follow=True
        )
        assert str(ItemListView.empty_state_heading) not in response.content.decode()


class TestReferencePageVenueLinks:
    def test_the_journal_links_to_the_journal_page(self, client, db):
        item = ItemFactory(type=ItemType.ARTICLE_JOURNAL, container_title="Nature")
        response = client.get(item.get_absolute_url())
        expected = reverse("literature:journal-detail") + "?name=Nature"
        assert f'href="{expected}"' in response.content.decode()

    def test_the_publisher_links_to_the_publisher_page(self, client, db):
        item = ItemFactory(
            type=ItemType.BOOK, publisher="Wiley", publisher_place="Oxford"
        )
        response = client.get(item.get_absolute_url())
        content = response.content.decode()
        expected = reverse("literature:publisher-detail") + "?name=Wiley"
        assert f'href="{expected}"' in content
        assert "Oxford" in content

    def test_the_title_of_a_book_a_chapter_sits_in_is_not_a_journal(self, client, db):
        item = ItemFactory(type=ItemType.CHAPTER, container_title="Handbook")
        response = client.get(item.get_absolute_url())
        assert reverse("literature:journal-detail") not in response.content.decode()


class TestContributorDetailView:
    def test_renders_the_search_box_and_the_filters(self, client, db):
        contributor = NameFactory()
        item = ItemFactory(language="en")
        ItemNameFactory(item=item, name=contributor)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        assert response.status_code == 200
        content = response.content.decode()
        for name in ("q", "type", "year_from", "year_to", "language"):
            assert f'name="{name}"' in content

    def test_lists_the_items_the_contributor_is_credited_on(self, client, db):
        contributor = NameFactory()
        item = ItemFactory(title="Credited Work")
        ItemNameFactory(item=item, name=contributor, role=NameRole.EDITOR)
        ItemFactory(title="Somebody Else's Work")
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        content = response.content.decode()
        assert "Credited Work" in content
        assert "Somebody Else's Work" not in content

    def test_credit_row_carries_what_a_catalogue_row_carries(self, client, db):
        # A credit row is the catalogue's card, so it shows the item's own
        # authors, not only the contributor whose page this is.
        contributor = NameFactory(family="Rowe", given="A")
        coauthor = NameFactory(family="Peralta", given="B")
        item = ItemFactory(title="Jointly Written Work", citation_key="rowe2021joint")
        ItemNameFactory(item=item, name=contributor, role=NameRole.EDITOR)
        ItemNameFactory(item=item, name=coauthor, role=NameRole.AUTHOR)
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2021")

        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        content = response.content.decode()

        assert "Jointly Written Work" in content
        assert coauthor.family in content
        assert "rowe2021joint" in content
        assert "2021" in content
        assert str(item.get_type_display()) in content

    def test_the_filters_narrow_the_contributors_references_only(self, client, db):
        contributor = NameFactory()
        book = ItemFactory(type=ItemType.BOOK)
        article = ItemFactory(type=ItemType.ARTICLE_JOURNAL)
        ItemNameFactory(item=book, name=contributor)
        ItemNameFactory(item=article, name=contributor)
        ItemFactory(type=ItemType.BOOK)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk}),
            {"type": ItemType.BOOK},
        )
        assert [item.pk for item in response.context["object_list"]] == [book.pk]

    def test_the_type_filter_offers_only_what_this_contributor_holds(self, client, db):
        contributor = NameFactory()
        ItemNameFactory(item=ItemFactory(type=ItemType.BOOK), name=contributor)
        ItemFactory(type=ItemType.THESIS)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        choices = response.context["filter"].filters["type"].extra["choices"]
        assert [choice[0] for choice in choices] == [ItemType.BOOK]

    def test_the_sidebar_counts_the_references_by_role_and_by_type(self, client, db):
        contributor = NameFactory()
        book = ItemFactory(type=ItemType.BOOK)
        ItemNameFactory(item=book, name=contributor, role=NameRole.AUTHOR)
        ItemNameFactory(item=book, name=contributor, role=NameRole.EDITOR)
        thesis = ItemFactory(type=ItemType.THESIS)
        ItemNameFactory(item=thesis, name=contributor, role=NameRole.AUTHOR)
        ItemDateFactory(item=book, date_type=DateType.ISSUED, begin="2018")
        ItemDateFactory(item=thesis, date_type=DateType.ISSUED, begin="2022")
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        context = response.context
        assert [(r["label"], r["count"]) for r in context["credited_as"]] == [
            (NameRole.AUTHOR.label, 2),
            (NameRole.EDITOR.label, 1),
        ]
        assert [t["count"] for t in context["summary"]["types"]] == [1, 1]
        assert (context["summary"]["first_year"], context["summary"]["last_year"]) == (
            2018,
            2022,
        )

    def test_a_role_other_than_author_is_named_on_the_card(self, client, db):
        contributor = NameFactory()
        item = ItemFactory()
        ItemNameFactory(item=item, name=contributor, role=NameRole.EDITOR)
        other = ItemFactory()
        ItemNameFactory(item=other, name=contributor, role=NameRole.AUTHOR)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        roles = {i.pk: i.highlighted_roles for i in response.context["object_list"]}
        assert roles == {item.pk: [str(NameRole.EDITOR.label)], other.pk: []}

    def test_the_contributor_is_in_bold_on_every_card(self, client, db):
        contributor = NameFactory()
        item = ItemFactory()
        ItemNameFactory(item=item, name=contributor)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        (listed,) = response.context["object_list"]
        assert listed.highlighted_name_pks == [contributor.pk]

    def test_an_organisation_is_marked_as_one(self, client, db):
        organisation = NameFactory(family="", given="", literal="World Bank")
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": organisation.pk})
        )
        assert response.context["is_organisation"] is True
        assert response.context["view"].get_page_title() == "World Bank"

    def test_a_person_is_headed_by_their_initials(self, client, db):
        person = NameFactory(family="Vaswani", given="Ashish")
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": person.pk})
        )
        assert response.context["initials"] == "AV"
        assert response.context["is_organisation"] is False

    def test_a_name_spelled_alike_is_counted_and_never_merged_by_default(
        self, client, db
    ):
        first = NameFactory(family="Smith", given="J")
        second = NameFactory(family="Smith", given="J")
        mine, theirs = ItemFactory(), ItemFactory()
        ItemNameFactory(item=mine, name=first)
        ItemNameFactory(item=theirs, name=second)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": first.pk})
        )
        assert response.context["same_spelling_count"] == 1
        assert response.context["including_same"] is False
        assert [i.pk for i in response.context["object_list"]] == [mine.pk]

    def test_the_references_of_a_name_spelled_alike_are_included_on_request(
        self, client, db
    ):
        first = NameFactory(family="Smith", given="J")
        second = NameFactory(family="smith", given="j")
        NameFactory(family="Smith", given="K")
        mine, theirs = ItemFactory(), ItemFactory()
        ItemNameFactory(item=mine, name=first)
        ItemNameFactory(item=theirs, name=second)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": first.pk}),
            {"same": "1"},
        )
        assert {i.pk for i in response.context["object_list"]} == {mine.pk, theirs.pk}
        assert response.context["same_spelling_count"] == 1
        assert 'name="same"' in response.content.decode()

    def test_a_record_spelled_alike_is_matched_by_an_organisations_literal(
        self, client, db
    ):
        first = NameFactory(family="", given="", literal="World Bank")
        NameFactory(family="", given="", literal="world bank")
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": first.pk})
        )
        assert response.context["same_spelling_count"] == 1

    def test_breadcrumb_links_to_the_catalogue_by_its_resolved_url(self, client, db):
        # The model-derived crud_views entry would be 'name-list', a route
        # this app does not have.
        contributor = NameFactory()
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        assert f'href="{reverse("literature:item-list")}"' in response.content.decode()

    def test_item_held_under_two_roles_appears_once(self, client, db):
        contributor = NameFactory()
        item = ItemFactory(title="Dual Role Work")
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=contributor, role=NameRole.EDITOR)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        content = response.content.decode()
        assert content.count("Dual Role Work") == 1

    def test_list_paginates_in_the_catalogues_order(self, client, db):
        contributor = NameFactory()
        older = ItemFactory(title="Older Credit")
        newer = ItemFactory(title="Newer Credit")
        ItemNameFactory(item=older, name=contributor, role=NameRole.AUTHOR)
        ItemNameFactory(item=newer, name=contributor, role=NameRole.AUTHOR)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        content = response.content.decode()
        assert content.index("Newer Credit") < content.index("Older Credit")

    def test_page_holds_no_more_than_paginate_by_items_whatever_the_credit_count(
        self, client, db
    ):
        contributor = NameFactory()
        for _ in range(30):
            item = ItemFactory()
            ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        assert len(response.context["page_obj"]) == 24

    def test_page_number_past_the_end_is_a_404(self, client, db):
        contributor = NameFactory()
        item = ItemFactory()
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk}),
            {"page": 999},
        )
        assert response.status_code == 404

    def test_institutional_name_renders_unsplit(self, client, db):
        contributor = NameFactory(
            family="", given="", literal="Some Research Institute"
        )
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})
        )
        assert response.status_code == 200
        assert "Some Research Institute" in response.content.decode()

    def test_missing_contributor_is_a_404(self, client, db):
        response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": 999999})
        )
        assert response.status_code == 404

    def test_two_records_with_identical_names_keep_separate_pages(self, client, db):
        first = NameFactory(family="Smith", given="J")
        second = NameFactory(family="Smith", given="J")
        first_item = ItemFactory(title="First Smiths Work")
        second_item = ItemFactory(title="Second Smiths Work")
        ItemNameFactory(item=first_item, name=first, role=NameRole.AUTHOR)
        ItemNameFactory(item=second_item, name=second, role=NameRole.AUTHOR)

        first_response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": first.pk})
        )
        first_content = first_response.content.decode()
        assert "First Smiths Work" in first_content
        assert "Second Smiths Work" not in first_content

        second_response = client.get(
            reverse("literature:contributor-detail", kwargs={"pk": second.pk})
        )
        second_content = second_response.content.decode()
        assert "Second Smiths Work" in second_content
        assert "First Smiths Work" not in second_content

    def test_query_count_does_not_grow_with_credit_count(
        self, client, add_items, django_assert_num_queries
    ):
        contributor = NameFactory()
        url = reverse("literature:contributor-detail", kwargs={"pk": contributor.pk})

        add_items(3, name=contributor)
        with django_assert_num_queries(CONTRIBUTOR_PAGE_QUERIES):
            response = client.get(url)
        assert response.status_code == 200

        add_items(15, name=contributor)
        with django_assert_num_queries(CONTRIBUTOR_PAGE_QUERIES):
            response = client.get(url)
        assert response.status_code == 200


#: Every write route, with the URL kwargs it needs and the HTTP method that
#: reaches it. Restart and confirm accept only a POST.
WRITE_ROUTES = [
    ("literature:item-create", False, "get"),
    ("literature:item-import", False, "get"),
    ("literature:item-import-preview", False, "get"),
    ("literature:item-import-restart", False, "post"),
    ("literature:item-import-confirm", False, "post"),
    ("literature:item-update", True, "get"),
    ("literature:item-delete", True, "get"),
    ("literature:item-delete", True, "post"),
]


def write_route_url(route_name, takes_pk):
    if takes_pk:
        return reverse(route_name, kwargs={"pk": ItemFactory().pk})
    return reverse(route_name)


@pytest.mark.django_db
class TestWritePagesRequirePermission:
    @pytest.mark.parametrize(("route_name", "takes_pk", "method"), WRITE_ROUTES)
    def test_a_visitor_who_is_not_signed_in_is_sent_to_sign_in(
        self, anonymous_client, settings, route_name, takes_pk, method
    ):
        url = write_route_url(route_name, takes_pk)

        response = getattr(anonymous_client, method)(url)

        assert response.status_code == 302
        assert response.url.startswith(settings.LOGIN_URL)

    @pytest.mark.parametrize(("route_name", "takes_pk", "method"), WRITE_ROUTES)
    def test_a_signed_in_user_without_the_permission_is_refused(
        self, reader_client, route_name, takes_pk, method
    ):
        url = write_route_url(route_name, takes_pk)

        response = getattr(reader_client, method)(url)

        assert response.status_code == 403

    @pytest.mark.parametrize(
        ("route_name", "permission"),
        [
            ("literature:item-create", "add_item"),
            ("literature:item-import", "add_item"),
            ("literature:item-update", "change_item"),
            ("literature:item-delete", "delete_item"),
        ],
    )
    def test_each_page_opens_for_a_user_holding_only_its_own_permission(
        self, route_name, permission, db
    ):
        user = UserFactory()
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="literature", codename=permission
            )
        )
        user_client = Client()
        user_client.force_login(user)

        response = user_client.get(
            write_route_url(route_name, route_name.endswith(("update", "delete")))
        )

        assert response.status_code == 200

    def test_a_refused_delete_leaves_the_reference_in_place(self, reader_client):
        item = ItemFactory()

        reader_client.post(reverse("literature:item-delete", kwargs={"pk": item.pk}))

        assert Item.objects.filter(pk=item.pk).exists()


@pytest.mark.django_db
class TestWriteLinksFollowPermission:
    @pytest.mark.parametrize("route_name", ["literature:item-list", "item-list-cards"])
    def test_the_catalogue_offers_no_add_or_import_without_permission(
        self, reader_client, route_name
    ):
        ItemFactory()

        content = reader_client.get(reverse(route_name)).content.decode()

        assert f'href="{reverse("literature:item-create")}"' not in content
        assert f'href="{reverse("literature:item-import")}"' not in content

    def test_the_reference_page_offers_no_edit_or_delete_without_permission(
        self, reader_client
    ):
        item = ItemFactory()

        content = reader_client.get(item.get_absolute_url()).content.decode()

        assert reverse("literature:item-update", kwargs={"pk": item.pk}) not in content
        assert reverse("literature:item-delete", kwargs={"pk": item.pk}) not in content

    def test_the_contributor_page_offers_no_add_without_permission(self, reader_client):
        name = ItemNameFactory().name

        content = reader_client.get(
            reverse("literature:contributor-detail", kwargs={"pk": name.pk})
        ).content.decode()

        assert f'href="{reverse("literature:item-create")}"' not in content

    def test_the_reference_page_offers_edit_and_delete_to_an_editor(self, client):
        item = ItemFactory()

        content = client.get(item.get_absolute_url()).content.decode()

        assert reverse("literature:item-update", kwargs={"pk": item.pk}) in content
        assert reverse("literature:item-delete", kwargs={"pk": item.pk}) in content


@pytest.mark.django_db
class TestReferenceAutocompleteView:
    @staticmethod
    def search(client, text):
        response = client.get(reverse("literature:item-autocomplete"), {"q": text})
        assert response.status_code == 200
        return response.json()["results"]

    @staticmethod
    def values(results):
        return [result["id"] for result in results]

    def test_the_route_reverses_under_the_catalogue_prefix(self):
        assert reverse("literature:item-autocomplete") == "/catalogue/autocomplete/"

    def test_a_result_carries_the_pk_and_the_label(self, anonymous_client):
        item = ItemFactory(title="Deep Time")

        (result,) = self.search(anonymous_client, "deep")

        assert result["id"] == item.pk
        assert "Deep Time" in result["label"]

    @pytest.mark.parametrize(
        "field",
        ["title", "citation_key"],
    )
    def test_matches_a_part_of_the_title_or_citation_key(self, anonymous_client, field):
        item = ItemFactory(**{field: "xylophone-marker"})
        ItemFactory()

        results = self.search(anonymous_client, "LOPHONE-mar")

        assert self.values(results) == [item.pk]

    def test_matches_a_contributors_family_name(self, anonymous_client):
        item = ItemFactory(title="Unrelated")
        ItemNameFactory(item=item, name=NameFactory(family="Quillfeather"))
        ItemFactory()

        assert self.values(self.search(anonymous_client, "quillfea")) == [item.pk]

    def test_matches_a_contributors_literal_name(self, anonymous_client):
        item = ItemFactory(title="Unrelated")
        organisation = NameFactory(family="", given="", literal="Bureau of Quillwork")
        ItemNameFactory(item=item, name=organisation)
        ItemFactory()

        assert self.values(self.search(anonymous_client, "of quillwork")) == [item.pk]

    @pytest.mark.parametrize(
        "typed",
        [
            "10.5555/abc.123",
            "10.5555/ABC.123",
            "https://doi.org/10.5555/abc.123",
            "http://dx.doi.org/10.5555/abc.123",
            "https://dx.doi.org/10.5555/abc.123",
            "doi:10.5555/abc.123",
            "DOI:10.5555/abc.123",
            "HTTPS://DOI.ORG/10.5555/ABC.123",
        ],
    )
    def test_matches_a_doi_however_it_is_typed(self, anonymous_client, typed):
        item = ItemFactory(title="Unrelated")
        ItemIdentifierFactory(item=item, value="10.5555/abc.123")
        ItemFactory()

        assert self.values(self.search(anonymous_client, typed)) == [item.pk]

    @pytest.mark.parametrize("typed", ["doi:", "https://doi.org/"])
    def test_a_bare_doi_prefix_is_read_as_no_text(self, anonymous_client, typed):
        item = ItemFactory(title="Deep time")
        ItemIdentifierFactory(item=item, value="10.5555/abc.123")
        ItemFactory(title="Ocean heat")

        assert self.values(self.search(anonymous_client, typed)) == self.values(
            self.search(anonymous_client, "")
        )

    def test_an_identifier_of_any_type_is_searched(self, anonymous_client):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.ISBN, value="978-3-16-148410-0"
        )
        ItemFactory()

        assert self.values(self.search(anonymous_client, "148410")) == [item.pk]

    def test_empty_text_returns_the_first_page_by_title(self, anonymous_client):
        second = ItemFactory(title="Ocean heat")
        first = ItemFactory(title="Deep time")

        for text in ("", "   "):
            assert self.values(self.search(anonymous_client, text)) == [
                first.pk,
                second.pk,
            ]

    def test_a_missing_q_returns_the_first_page(self, anonymous_client):
        item = ItemFactory(title="Deep time")

        response = anonymous_client.get(reverse("literature:item-autocomplete"))

        assert response.status_code == 200
        assert self.values(response.json()["results"]) == [item.pk]

    def test_empty_text_returns_at_most_one_page(self, anonymous_client):
        for number in range(SEARCH_LIMIT + 5):
            ItemFactory(title=f"Reference {number:02}")

        assert len(self.search(anonymous_client, "")) == SEARCH_LIMIT

    def test_no_match_returns_an_empty_list(self, anonymous_client):
        ItemFactory(title="Deep Time")

        assert self.search(anonymous_client, "zzzz") == []

    @pytest.mark.parametrize(
        ("title", "typed"),
        [("100% sure", "100%"), ("snake_case", "e_c"), ("It's here", "it's")],
    )
    def test_wildcards_and_quotes_match_literally(self, anonymous_client, title, typed):
        item = ItemFactory(title=title)
        ItemFactory(title="100 percent sure")
        ItemFactory(title="snakeXcase")

        assert self.values(self.search(anonymous_client, typed)) == [item.pk]

    def test_a_reference_matched_twice_appears_once(self, anonymous_client):
        item = ItemFactory(title="Quill")
        ItemNameFactory(item=item, name=NameFactory(family="Quillson"))
        ItemNameFactory(item=item, name=NameFactory(family="Quillby"))
        ItemIdentifierFactory(item=item, value="10.1234/quill")

        assert self.values(self.search(anonymous_client, "quill")) == [item.pk]

    def test_results_stop_at_the_search_limit(self, anonymous_client):
        for number in range(SEARCH_LIMIT + 5):
            ItemFactory(title=f"Common {number}")

        assert len(self.search(anonymous_client, "common")) == SEARCH_LIMIT

    def test_a_title_starting_with_the_text_ranks_first(self, anonymous_client):
        containing = ItemFactory(title="About Quill")
        starting = ItemFactory(title="Quill Work")

        values = self.values(self.search(anonymous_client, "quill"))

        assert values == [starting.pk, containing.pk]

    def test_a_citation_key_starting_with_the_text_ranks_first(self, anonymous_client):
        containing = ItemFactory(title="About Quill", citation_key="zz")
        starting = ItemFactory(title="Other", citation_key="quill2020")

        values = self.values(self.search(anonymous_client, "quill"))

        assert values == [starting.pk, containing.pk]

    def test_anonymous_clients_are_answered(self, anonymous_client):
        ItemFactory(title="Deep Time")

        response = anonymous_client.get(
            reverse("literature:item-autocomplete"), {"q": "deep"}
        )

        assert response.status_code == 200

    def test_only_get_is_answered(self, anonymous_client):
        response = anonymous_client.post(
            reverse("literature:item-autocomplete"), {"q": "x"}
        )

        assert response.status_code == 405

    def test_query_count_does_not_grow_with_result_count(
        self, anonymous_client, add_items, django_assert_num_queries
    ):
        add_items(1, title="Common", year="2020")
        with django_assert_num_queries(AUTOCOMPLETE_QUERIES):
            self.search(anonymous_client, "common")

        add_items(6, title="Common", year="2020")
        with django_assert_num_queries(AUTOCOMPLETE_QUERIES):
            self.search(anonymous_client, "common")

    def test_text_containing_a_nul_character_is_refused_before_any_query(
        self, anonymous_client, django_assert_num_queries
    ):
        ItemFactory(title="Deep Time")

        with django_assert_num_queries(0):
            response = anonymous_client.get(
                reverse("literature:item-autocomplete"), {"q": "deep\x00time"}
            )

        assert response.status_code == 400
        assert response.json() == {"results": []}

    def test_text_longer_than_the_limit_is_cut_and_still_finds_the_reference(
        self, anonymous_client
    ):
        item = ItemFactory(title="a" * 200 + " and the rest of a long title")

        response = anonymous_client.get(
            reverse("literature:item-autocomplete"), {"q": "a" * 10_000}
        )

        assert response.status_code == 200
        assert self.values(response.json()["results"]) == [item.pk]

    def test_text_longer_than_the_limit_costs_the_queries_a_short_text_does(
        self, anonymous_client, add_items, django_assert_num_queries
    ):
        add_items(1, title="a" * 200)

        with django_assert_num_queries(AUTOCOMPLETE_QUERIES):
            self.search(anonymous_client, "a")
        with django_assert_num_queries(AUTOCOMPLETE_QUERIES):
            self.search(anonymous_client, "a" * 10_000)

    def test_a_requested_page_size_cannot_exceed_the_search_limit(
        self, anonymous_client
    ):
        for number in range(SEARCH_LIMIT + 5):
            ItemFactory(title=f"Common {number}")

        response = anonymous_client.get(
            reverse("literature:item-autocomplete"), {"q": "common", "page_size": 100}
        )

        assert len(response.json()["results"]) == SEARCH_LIMIT


def credit(item, count):
    """Credit *count* more authors on *item*, each a name of their own."""
    start = item.item_names.count()
    for order in range(start, start + count):
        ItemNameFactory(item=item, order=order)


class TestItemCitationView:
    def test_answers_the_json_shape_to_an_anonymous_client(self, db):
        item = ItemFactory(title="Whales")
        credit(item, 1)
        response = Client().get(
            reverse("literature:item-citation", kwargs={"pk": item.pk}),
            {"style": "ieee"},
        )
        body = response.json()
        assert response.status_code == 200
        assert set(body) == {
            "style",
            "html",
            "text",
            "in_text",
            "in_text_html",
            "drawn",
        }
        assert body["style"] == "ieee"
        assert body["drawn"] is True
        assert "Whales" in body["text"]

    def test_a_style_outside_the_seven_is_a_bad_request(self, db):
        item = ItemFactory()
        url = reverse("literature:item-citation", kwargs={"pk": item.pk})
        assert Client().get(url, {"style": "bogus"}).status_code == 400
        assert Client().get(url).status_code == 400

    def test_a_missing_reference_is_not_found(self, db):
        url = reverse("literature:item-citation", kwargs={"pk": 999999})
        assert Client().get(url, {"style": "apa"}).status_code == 404

    def test_a_reference_no_style_draws_answers_drawn_false_with_empty_text(
        self, db, monkeypatch
    ):
        monkeypatch.setattr(
            "literature.ui.views.CitationFormatter.format", lambda *args, **kw: None
        )
        item = ItemFactory()
        response = Client().get(
            reverse("literature:item-citation", kwargs={"pk": item.pk}),
            {"style": "apa"},
        )
        body = response.json()
        assert response.status_code == 200
        assert body["drawn"] is False
        assert body["text"] == ""
        assert body["html"] == ""

    def test_query_count_does_not_grow_with_contributors(
        self, db, django_assert_num_queries
    ):
        item = ItemFactory(title="Whales")
        url = reverse("literature:item-citation", kwargs={"pk": item.pk})
        credit(item, 1)
        client = Client()
        client.get(url, {"style": "apa"})
        with CaptureQueriesContext(connection) as one:
            client.get(url, {"style": "apa"})
        credit(item, 3)
        with django_assert_num_queries(len(one)):
            client.get(url, {"style": "apa"})


class TestCitationStyleView:
    url = "literature:citation-style"

    def test_stores_the_style_for_a_signed_in_client_and_the_page_carries_it(
        self, client
    ):
        item = ItemFactory()
        response = client.post(reverse(self.url), {"style": "nature"})
        page = client.get(item.get_absolute_url())
        assert response.status_code == 204
        assert page.context["style"] == "nature"

    def test_the_page_starts_in_apa(self, client):
        page = client.get(ItemFactory().get_absolute_url())
        assert page.context["style"] == "apa"
        assert page.context["styles"] == STYLES

    def test_stores_nothing_for_an_anonymous_client(self, db):
        before = dict(get_user_model().objects.values_list("pk", "preferences"))
        response = Client().post(reverse(self.url), {"style": "nature"})
        after = dict(get_user_model().objects.values_list("pk", "preferences"))
        assert response.status_code == 204
        assert before == after

    def test_a_style_outside_the_seven_is_a_bad_request(self, client):
        for data in ({"style": "bogus"}, {}):
            assert client.post(reverse(self.url), data).status_code == 400

    def test_refuses_a_post_without_a_csrf_token(self, editor, settings):
        # The view carries its own check, so it holds with a project's middleware off.
        settings.MIDDLEWARE = [
            name for name in settings.MIDDLEWARE if "CsrfViewMiddleware" not in name
        ]
        client = Client(enforce_csrf_checks=True)
        client.force_login(editor)
        response = client.post(reverse(self.url), {"style": "nature"})
        assert response.status_code == 403

    def test_only_a_post_is_answered(self, client):
        assert client.get(reverse(self.url)).status_code == 405


class TestItemDetailViewQueries:
    def test_query_count_does_not_grow_with_contributors(
        self, client, django_assert_num_queries
    ):
        item = ItemFactory(title="Whales")
        credit(item, 1)
        url = item.get_absolute_url()
        client.get(url)
        with CaptureQueriesContext(connection) as one:
            client.get(url)
        credit(item, 3)
        with django_assert_num_queries(len(one)):
            client.get(url)


class BarPage(HTMLParser):
    """The elements a browser draws, each as ``(tag, attributes, text)``.

    What sits inside a ``<template>`` is not drawn until a script clones it, so it
    is left out.
    """

    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.stack = []
        self.templates = 0
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        if self.templates:
            self.templates += tag == "template"
            return
        element = [tag, dict(attrs), ""]
        self.elements.append(element)
        if tag not in ("br", "img", "input", "link", "meta", "source"):
            self.stack.append(element)
        self.templates += tag == "template"

    def handle_endtag(self, tag):
        if self.templates:
            self.templates -= tag == "template"
            if self.templates:
                return
        while self.stack:
            if self.stack.pop()[0] == tag:
                break

    def handle_data(self, data):
        for element in self.stack:
            element[2] += data

    def find(self, attribute):
        """Return the elements that carry *attribute*."""
        return [element for element in self.elements if attribute in element[1]]


def get_bar_page(client, item):
    response = client.get(reverse("literature:item-detail", kwargs={"pk": item.pk}))
    content = response.content.decode()
    return response, content, BarPage(content)


def drawn_in(item, style):
    return CitationFormatter().format(to_csl_json(item), style)


class TestTheCitationArrivesDrawn:
    def test_an_anonymous_reader_gets_the_citation_and_in_text_form_in_apa(
        self, anonymous_client, item
    ):
        _, content, _ = get_bar_page(anonymous_client, item)
        citation = drawn_in(item, "apa")
        assert citation.html in content
        assert citation.in_text_html in content

    def test_a_signed_in_reader_gets_the_stored_style(self, client, editor, item):
        editor.preferences.change("citation", style="ieee")
        editor.preferences.save()
        response, content, _ = get_bar_page(client, item)
        citation = drawn_in(item, "ieee")
        assert response.context["style"] == "ieee"
        assert citation.html in content
        assert citation.html != drawn_in(item, "apa").html

    def test_a_reader_without_a_stored_style_is_not_shown_another_readers(
        self, reader_client, item
    ):
        other = UserFactory()
        other.preferences.change("citation", style="nature")
        other.preferences.save()
        response, _, _ = get_bar_page(reader_client, item)
        assert response.context["style"] == "apa"

    def test_the_select_offers_the_seven_styles_in_order_with_the_current_chosen(
        self, client, editor, item
    ):
        editor.preferences.change("citation", style="harvard-cite-them-right")
        editor.preferences.save()
        page = get_bar_page(client, item)[2]
        select = page.find("data-literature-style")[0]
        options = [e for e in page.elements if e[0] == "option"]
        assert select[0] == "select"
        assert [e[1]["value"] for e in options] == [value for value, _ in STYLES]
        assert [e[1]["value"] for e in options if "selected" in e[1]] == [
            "harvard-cite-them-right"
        ]

    def test_the_bar_names_where_to_ask_for_a_style_and_where_to_save_it(
        self, client, item
    ):
        _, _, page = get_bar_page(client, item)
        bar = page.find("data-literature-preview-bar")[0][1]
        assert bar["data-citation-url"] == reverse(
            "literature:item-citation", kwargs={"pk": item.pk}
        )
        assert bar["data-style-url"] == reverse("literature:citation-style")
        assert bar["data-csrf-token"]

    def test_a_title_holding_a_script_tag_is_text_in_the_page(self, client, db):
        item = ItemFactory(title="<script>alert(1)</script>")
        _, content, _ = get_bar_page(client, item)
        assert "<script>alert(1)" not in content


class TestWhatTheBarOffersToCopy:
    def test_a_style_with_no_in_text_form_offers_nothing_to_copy_for_it(
        self, client, item
    ):
        entry = drawn_in(item, "apa")._replace(in_text=None, in_text_html=None)
        with mock.patch.object(CitationFormatter, "format", return_value=entry):
            _, _, page = get_bar_page(client, item)
        assert page.find("data-literature-copy-entry")
        assert not page.find("data-literature-copy-in-text")

    def test_a_style_with_no_in_text_form_leaves_the_in_text_attributes_empty(
        self, client, item
    ):
        entry = drawn_in(item, "apa")._replace(in_text=None, in_text_html=None)
        with mock.patch.object(CitationFormatter, "format", return_value=entry):
            _, _, page = get_bar_page(client, item)
        (bar,) = page.find("data-literature-preview-bar")
        assert bar[1]["data-in-text"] == ""
        assert bar[1]["data-in-text-html"] == ""

    def test_a_reference_no_style_can_draw_is_reported_with_nothing_to_copy(
        self, client, item
    ):
        with mock.patch.object(CitationFormatter, "format", return_value=None):
            _, _, page = get_bar_page(client, item)
        assert page.find("data-literature-failed")
        assert not page.find("data-literature-copy-entry")
        assert not page.find("data-literature-copy-in-text")

    def test_a_reference_the_formatter_raises_on_is_reported_not_a_server_error(
        self, client, item
    ):
        with mock.patch.object(CitationFormatter, "run", side_effect=TypeError("x")):
            response, _, page = get_bar_page(client, item)
        assert response.status_code == 200
        assert page.find("data-literature-failed")
        assert not page.find("data-literature-copy-entry")

    def test_a_drawn_reference_carries_no_failure_text(self, client, item):
        _, _, page = get_bar_page(client, item)
        assert not page.find("data-literature-failed")

    def test_each_copy_button_has_an_accessible_name(self, client, item):
        _, _, page = get_bar_page(client, item)
        for attribute in ("data-literature-copy-entry", "data-literature-copy-in-text"):
            button = page.find(attribute)[0]
            assert button[0] == "button"
            assert button[1].get("aria-label") or button[2].strip()


class TestTheBarsPlaceOnThePage:
    def test_the_header_is_a_named_button_that_says_whether_the_bar_is_open(
        self, client, item
    ):
        _, _, page = get_bar_page(client, item)
        header = page.find("data-literature-toggle")[0]
        assert header[1]["role"] == "button"
        assert header[1]["tabindex"] == "0"
        assert header[1]["aria-expanded"] in ("true", "false")
        name = header[2]
        for option in (e for e in page.elements if e[0] == "option"):
            name = name.replace(option[2], "", 1)
        assert name.strip()

    def test_the_bar_is_the_only_footer_and_sits_in_it(self, client, item):
        _, content, page = get_bar_page(client, item)
        footers = [e for e in page.elements if e[0] == "footer"]
        assert len(footers) == 1
        assert content.index("<footer") < content.index("data-literature-preview-bar")
        assert content.index("data-literature-preview-bar") < content.index("</footer>")

    def test_confirmations_are_read_out_politely(self, client, item):
        _, _, page = get_bar_page(client, item)
        region = page.find("data-literature-toasts")[0]
        assert region[1]["aria-live"] == "polite"

    def test_the_script_is_on_the_page(self, client, item):
        _, content, _ = get_bar_page(client, item)
        assert "literature/citation.js" in content


SCRIPT = Path(literature.__file__).parent / "ui/static/literature/citation.js"


class TestTheScriptsHooks:
    def test_every_data_attribute_the_script_reads_is_on_the_bar(self, client, item):
        read = set(re.findall(r"(?:\bdata|\$root\.dataset)\.(\w+)", SCRIPT.read_text()))
        names = {
            "data-" + re.sub(r"[A-Z]", lambda m: "-" + m.group().lower(), word)
            for word in read
        }
        _, _, page = get_bar_page(client, item)
        bar = page.find("data-literature-preview-bar")[0][1]
        assert names
        assert names <= set(bar), sorted(names - set(bar))

    def test_the_style_list_is_the_one_the_script_reads(self, client, item):
        refs = set(re.findall(r"\$refs\.(\w+)", SCRIPT.read_text()))
        _, _, page = get_bar_page(client, item)
        named = {e[1]["x-ref"] for e in page.find("x-ref")}
        assert refs
        assert refs <= named, sorted(refs - named)


class TestItemExportView:
    @pytest.mark.parametrize("kind", ItemExport.kinds())
    def test_each_kind_is_an_attachment_written_by_its_writer(self, db, kind):
        item = ItemFactory(title="Whales", citation_key="Smith2020")
        credit(item, 1)
        export = ItemExport(kind)
        response = Client().get(
            reverse("literature:item-export", kwargs={"pk": item.pk, "kind": kind})
        )
        assert response.status_code == 200
        assert response["Content-Type"].startswith(export.content_type)
        disposition = response["Content-Disposition"]
        assert disposition.startswith("attachment")
        assert export.file_name("Smith2020") in disposition
        assert response.content.decode() == export.write(to_csl_json(item))

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_a_reference_dated_with_raw_date_parts_is_downloaded(self, db, kind):
        item = ItemFactory(title="Whales")
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin="",
            raw_date_parts=[["2020", "spring"]],
        )
        response = Client().get(
            reverse("literature:item-export", kwargs={"pk": item.pk, "kind": kind})
        )
        assert response.status_code == 200

    @pytest.mark.parametrize("kind", ["pdf", "BibTeX", "csl", "bib"])
    def test_a_kind_outside_the_three_is_not_found(self, db, kind):
        item = ItemFactory()
        url = reverse("literature:item-export", kwargs={"pk": item.pk, "kind": kind})
        assert Client().get(url).status_code == 404

    def test_a_missing_reference_is_not_found(self, db):
        url = reverse("literature:item-export", kwargs={"pk": 999999, "kind": "ris"})
        assert Client().get(url).status_code == 404

    def test_query_count_does_not_grow_with_contributors(
        self, db, django_assert_num_queries
    ):
        item = ItemFactory(title="Whales")
        url = reverse("literature:item-export", kwargs={"pk": item.pk, "kind": "ris"})
        credit(item, 1)
        client = Client()
        client.get(url)
        with CaptureQueriesContext(connection) as one:
            client.get(url)
        credit(item, 3)
        with django_assert_num_queries(len(one)):
            client.get(url)


class TestTheExportList:
    def test_the_export_section_is_named_by_its_heading(self, client, db):
        _, _, page = get_bar_page(client, ItemFactory())
        section = [e for e in page.elements if e[0] == "section"]
        labelled = [e for e in section if "aria-labelledby" in e[1]]
        assert len(labelled) == 1
        heading = [e for e in page.elements if e[1].get("id") == "export-heading"]
        assert [e[1].get("id") for e in heading] == [labelled[0][1]["aria-labelledby"]]
        assert heading[0][2].strip()

    def test_the_sidebar_links_the_three_downloads_in_order_and_nothing_else_does(
        self, client, db
    ):
        item = ItemFactory(title="Whales")
        credit(item, 1)
        _, _, page = get_bar_page(client, item)
        links = [
            element[1]["href"]
            for element in page.elements
            if element[0] == "a" and "/export/" in element[1].get("href", "")
        ]
        assert links == [
            reverse("literature:item-export", kwargs={"pk": item.pk, "kind": kind})
            for kind in ("bibtex", "ris", "csl-json")
        ]
        assert not [
            element
            for element in page.elements
            if element[0] == "a" and "download" in element[1]
        ]

    def test_each_link_carries_the_confirmation_the_toast_announces(self, client, db):
        item = ItemFactory()
        _, _, page = get_bar_page(client, item)
        links = page.find("data-literature-export")
        assert [element[1]["data-literature-export"] for element in links] == list(
            ItemExport.kinds()
        )
        assert all(element[1].get("data-downloaded") for element in links)


def user_holding(*codenames):
    """Return a client signed in as a user holding only the named item permissions."""
    user = UserFactory()
    user.user_permissions.set(
        Permission.objects.filter(
            content_type__app_label="literature", codename__in=codenames
        )
    )
    user_client = Client()
    user_client.force_login(user)
    return user_client


class TestItemNameSuggestionsView:
    url = "literature:item-name-suggestions"

    def suggest(self, client, text):
        response = client.get(reverse(self.url), {"q": text})
        assert response.status_code == 200
        return response.json()["names"]

    def test_answers_the_spellings_that_start_with_the_text_in_any_case(self, client):
        NameFactory(family="Doe", given="Jane")
        NameFactory(family="Dolan", given="")
        NameFactory(family="Roe", given="Jan")
        assert self.suggest(client, "DO") == ["Doe, Jane", "Dolan"]

    def test_matches_the_start_of_the_name_and_not_the_middle(self, client):
        NameFactory(family="Doe")
        assert self.suggest(client, "oe") == []

    def test_matches_an_organisation_by_its_name(self, client):
        NameFactory(family="", given="", literal="UNESCO")
        assert self.suggest(client, "une") == ["UNESCO"]

    def test_answers_each_spelling_once_however_many_records_share_it(self, client):
        NameFactory.create_batch(3, family="Doe", given="Jane")
        assert self.suggest(client, "doe") == ["Doe, Jane"]

    def test_answers_at_most_ten_in_order(self, client):
        for number in range(12):
            NameFactory(family=f"Smith{number:02}", given="")
        names = self.suggest(client, "smith")
        assert names == [f"Smith{number:02}" for number in range(10)]

    def test_answers_nothing_for_no_text(self, client):
        NameFactory()
        assert self.suggest(client, "") == []

    def test_reads_a_wildcard_as_text(self, client):
        NameFactory(family="Doe")
        assert self.suggest(client, "D%") == []

    def test_answers_nothing_until_two_characters_are_typed(self, client):
        NameFactory(family="Doe", given="")
        assert self.suggest(client, "D") == []
        assert self.suggest(client, " D ") == []
        assert self.suggest(client, "Do") == ["Doe"]

    def test_counts_spellings_and_not_records_towards_the_limit(self, client):
        for number in range(12):
            NameFactory(family="Smith", given="Al", literal=f"lit{number:02}")
        NameFactory(family="Smithers", given="Bo")
        assert self.suggest(client, "smi") == ["Smith, Al", "Smithers, Bo"]

    def test_answers_spelling_only_and_never_a_record_id(self, client):
        NameFactory(family="Doe", given="Jane")
        body = client.get(reverse(self.url), {"q": "doe"}).json()
        assert body == {"names": ["Doe, Jane"]}

    @pytest.mark.parametrize("permission", ["add_item", "change_item"])
    def test_answers_a_user_who_may_add_or_may_change(self, db, permission):
        assert self.suggest(user_holding(permission), "x") == []

    def test_sends_a_visitor_who_is_not_signed_in_to_sign_in(
        self, anonymous_client, settings
    ):
        response = anonymous_client.get(reverse(self.url), {"q": "x"})
        assert response.status_code == 302
        assert response.url.startswith(settings.LOGIN_URL)

    def test_refuses_a_user_who_may_neither_add_nor_change(self, reader_client):
        assert reader_client.get(reverse(self.url), {"q": "x"}).status_code == 403


class TestItemCitationDraftView:
    url = "literature:item-citation-draft"

    def ask(self, client, **body):
        return client.post(
            reverse(self.url), data=json.dumps(body), content_type="application/json"
        )

    def test_answers_the_shape_the_stored_reference_is_answered_in(self, client):
        item = ItemFactory(title="Whales")
        credit(item, 1)
        stored = client.get(
            reverse("literature:item-citation", kwargs={"pk": item.pk}),
            {"style": "ieee"},
        )
        draft = self.ask(client, style="ieee", csl=to_csl_json(item))
        assert draft.status_code == 200
        assert draft.json() == stored.json()

    def test_formats_what_the_request_holds_and_saves_nothing(self, client, db):
        response = self.ask(
            client, style="apa", csl={"type": "book", "title": "Unsaved Title"}
        )
        assert "Unsaved Title" in response.json()["text"]
        assert not Item.objects.exists()

    @pytest.mark.parametrize(
        "body",
        [
            {"style": "bogus", "csl": {}},
            {"csl": {}},
            {"style": "apa"},
            {"style": "apa", "csl": ["not", "an", "object"]},
            {"style": "apa", "csl": "text"},
        ],
    )
    def test_a_style_outside_the_seven_or_a_record_that_is_no_object_is_a_bad_request(
        self, client, body
    ):
        assert self.ask(client, **body).status_code == 400

    @pytest.mark.parametrize("raw", ["not json", "[1]", "null"])
    def test_a_body_that_is_not_a_json_object_is_a_bad_request(self, client, raw):
        response = client.post(
            reverse(self.url), data=raw, content_type="application/json"
        )
        assert response.status_code == 400

    def test_a_body_nested_past_what_can_be_read_is_a_bad_request(self, client):
        response = client.post(
            reverse(self.url), data="[" * 100000, content_type="application/json"
        )
        assert response.status_code == 400

    def test_refuses_a_post_without_a_csrf_token(self, editor, settings):
        # The view carries its own check, so it holds with a project's middleware off.
        settings.MIDDLEWARE = [
            name for name in settings.MIDDLEWARE if "CsrfViewMiddleware" not in name
        ]
        client = Client(enforce_csrf_checks=True)
        client.force_login(editor)
        assert self.ask(client, style="apa", csl={}).status_code == 403

    def test_only_a_post_is_answered(self, client):
        assert client.get(reverse(self.url)).status_code == 405

    @pytest.mark.parametrize("permission", ["add_item", "change_item"])
    def test_answers_a_user_who_may_add_or_may_change(self, db, permission):
        response = self.ask(user_holding(permission), style="apa", csl={})
        assert response.status_code == 200

    def test_sends_a_visitor_who_is_not_signed_in_to_sign_in(
        self, anonymous_client, settings
    ):
        response = self.ask(anonymous_client, style="apa", csl={})
        assert response.status_code == 302
        assert response.url.startswith(settings.LOGIN_URL)

    def test_refuses_a_user_who_may_neither_add_nor_change(self, reader_client):
        assert self.ask(reader_client, style="apa", csl={}).status_code == 403


EDITOR_SCRIPT = Path(literature.__file__).parent / "ui/static/literature/item-form.js"
EDITOR_TEMPLATES = Path(literature.__file__).parent / "ui/templates"

DOCUMENT_RE = r'<script id="{id}" type="application/json">(.*?)</script>'


def embedded_document(response, document):
    """Return the JSON document the page embeds under *document*."""
    found = re.search(
        DOCUMENT_RE.format(id=document), response.content.decode(), re.DOTALL
    )
    assert found, f"the page embeds no {document}"
    return json.loads(found.group(1))


def page_attribute(response, name):
    """Return the value of the first ``name="..."`` attribute on the page."""
    found = re.search(rf'\b{name}="([^"]*)"', response.content.decode())
    return found.group(1) if found else None


@pytest.fixture
def editor_add_page(client):
    return client.get(reverse("literature:item-create"))


@pytest.fixture
def editor_edit_page(client):
    item = ItemFactory(title="A reference", citation_key="Doe2020")
    return client.get(reverse("literature:item-update", args=[item.pk]))


class FindBoxPage(HTMLParser):
    """The elements of the find box and its results, templates included, as
    ``(tag, attrs, text)``.

    The results are drawn from templates a script clones, so unlike ``BarPage`` this
    reads inside them.
    """

    VOID = ("br", "img", "input", "link", "meta", "source")

    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.stack = []
        self.depth = 0
        self.labels = set()
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-find-box" in attrs or "data-find-results" in attrs:
            self.depth = 1
        elif self.depth and tag not in self.VOID:
            self.depth += 1
        if not self.depth:
            return
        if tag == "label" and "for" in attrs:
            self.labels.add(attrs["for"])
        element = [tag, attrs, ""]
        self.elements.append(element)
        if tag not in self.VOID:
            self.stack.append(element)
        if "textContent" in attrs.get("x-effect", ""):
            self.handle_data("text set by the script")

    def handle_endtag(self, tag):
        if not self.depth:
            return
        self.depth -= 1
        while self.stack:
            if self.stack.pop()[0] == tag:
                break

    def handle_data(self, data):
        for element in self.stack:
            element[2] += data

    def find(self, attribute):
        """Return the elements that carry *attribute*."""
        return [element for element in self.elements if attribute in element[1]]

    def controls(self):
        """Return the buttons, links and boxes a person operates."""
        return [
            tuple(element)
            for element in self.elements
            if element[0] in ("button", "textarea", "input", "a", "select")
        ]

    def named(self, attrs, text):
        """Return whether a control has a name: a label, its text or an attribute."""
        return bool(
            attrs.get("aria-label") or text.strip() or attrs.get("id") in self.labels
        )


class RefillPage(FindBoxPage):
    """The refill button and dialog, read the way ``FindBoxPage`` reads the find box.

    Text an ``x-effect`` sets counts as the control's name, and
    so does the label a box sits inside.
    """

    ROOTS = ("data-editor-refill", "data-editor-refill-dialog")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if any(root in attrs for root in self.ROOTS):
            self.depth = 1
        elif self.depth and tag not in self.VOID:
            self.depth += 1
        if not self.depth:
            return
        if tag == "label" and "for" in attrs:
            self.labels.add(attrs["for"])
        element = [tag, attrs, ""]
        self.elements.append(element)
        if tag not in self.VOID:
            self.stack.append(element)
        if "textContent" in attrs.get("x-effect", ""):
            self.handle_data("text set by the script")
        if tag == "input" and any(held[0] == "label" for held in self.stack):
            element[2] = "named by the label around it"


class TestEditorPageStartScreen:
    def test_adding_opens_on_the_start_screen_with_a_tile_per_common_type(
        self, editor_add_page
    ):
        html = editor_add_page.content.decode()
        assert page_attribute(editor_add_page, "data-mode") == "start"
        for value in COMMON_TYPES:
            assert f'data-editor-type="{value}"' in html

    def test_a_type_in_the_address_opens_the_form(self, client):
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert page_attribute(response, "data-mode") == "edit"

    def test_the_find_box_fills_the_seam_above_the_type_tiles(self, editor_add_page):
        html = editor_add_page.content.decode()
        seam = html.index('data-editor-seam="find"')
        assert seam < html.index("data-find-box") < html.index("data-editor-type-tiles")

    def test_the_results_region_is_a_polite_live_region(self, editor_add_page):
        page = FindBoxPage(editor_add_page.content.decode())
        region = page.find("data-find-results")
        assert len(region) == 1
        assert region[0][1]["aria-live"] == "polite"

    def test_every_control_in_the_find_box_has_an_accessible_name(
        self, editor_add_page
    ):
        page = FindBoxPage(editor_add_page.content.decode())
        controls = page.controls()
        assert controls
        unnamed = [tag for tag, attrs, text in controls if not page.named(attrs, text)]
        assert not unnamed

    def test_editing_has_no_start_screen(self, editor_edit_page):
        assert "data-editor-start" not in editor_edit_page.content.decode()

    def test_the_refill_button_and_dialog_are_not_on_the_add_page(
        self, editor_add_page
    ):
        html = editor_add_page.content.decode()
        assert "data-editor-refill" not in html


class TestEditorPageEditPage:
    def test_the_find_box_is_not_on_the_edit_page(self, editor_edit_page):
        assert "data-find-box" not in editor_edit_page.content.decode()

    def test_the_refill_button_sits_in_the_identifiers_section(self, editor_edit_page):
        html = editor_edit_page.content.decode()
        section = html.index('id="sec-find"')
        button = html.index("data-editor-refill>")
        assert section < button < html.index("</section>", section)
        assert button < html.index("data-editor-identifiers", section)

    def test_the_page_header_holds_no_refill_seam(self, editor_edit_page):
        assert 'data-editor-seam="refill"' not in editor_edit_page.content.decode()

    def test_the_refill_dialog_is_on_the_edit_page(self, editor_edit_page):
        assert "data-editor-refill-dialog" in editor_edit_page.content.decode()

    def test_the_refill_results_region_is_a_polite_live_region(self, editor_edit_page):
        page = RefillPage(editor_edit_page.content.decode())
        region = page.find("data-editor-refill-results")
        assert len(region) == 1
        assert region[0][1]["aria-live"] == "polite"

    def test_every_control_in_the_refill_button_and_dialog_has_an_accessible_name(
        self, editor_edit_page
    ):
        page = RefillPage(editor_edit_page.content.decode())
        controls = page.controls()
        assert controls
        unnamed = [tag for tag, attrs, text in controls if not page.named(attrs, text)]
        assert not unnamed

    def test_the_page_opens_on_the_form(self, editor_edit_page):
        assert page_attribute(editor_edit_page, "data-mode") == "edit"

    def test_the_stored_reference_is_embedded_as_state(self, editor_edit_page):
        assert embedded_document(editor_edit_page, "literature-editor-state")["fields"][
            "title"
        ] == ("A reference")

    def test_the_layout_tables_and_the_problems_are_embedded(self, editor_edit_page):
        assert "typeGroupsForSelect" in embedded_document(
            editor_edit_page, "literature-editor-config"
        )
        assert embedded_document(editor_edit_page, "literature-editor-errors") == {}

    def test_a_title_cannot_close_the_embedding_script(self, client):
        title = "</script><script>alert(1)</script>"
        item = ItemFactory(title=title)
        response = client.get(reverse("literature:item-update", args=[item.pk]))
        assert "</script><script>alert" not in response.content.decode()
        assert (
            embedded_document(response, "literature-editor-state")["fields"]["title"]
            == title
        )

    def test_the_script_is_told_where_to_ask_for_names_and_for_the_draft(
        self, editor_edit_page
    ):
        assert page_attribute(editor_edit_page, "data-name-suggestions-url") == reverse(
            "literature:item-name-suggestions"
        )
        assert page_attribute(editor_edit_page, "data-draft-url") == reverse(
            "literature:item-citation-draft"
        )


class TestEditorPageSwitches:
    @pytest.mark.parametrize("shown", [True, False])
    def test_the_help_line_follows_show_help_text(self, client, monkeypatch, shown):
        monkeypatch.setattr(ItemCreateView, "show_help_text", shown)
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert ("data-editor-help" in response.content.decode()) is shown
        assert page_attribute(response, "data-show-help") == (
            "true" if shown else "false"
        )

    def test_the_footer_carries_the_preview_by_default(self, editor_edit_page):
        html = editor_edit_page.content.decode()
        assert "data-editor-preview-rail" not in html
        assert "data-editor-savebar" in html

    def test_the_rail_carries_the_preview_when_the_view_says_so(
        self, client, monkeypatch
    ):
        monkeypatch.setattr(ItemCreateView, "preview_position", "rail")
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert "data-editor-preview-rail" in response.content.decode()

    def test_the_rail_page_holds_the_phone_fold_for_the_citation(
        self, client, monkeypatch
    ):
        monkeypatch.setattr(ItemCreateView, "preview_position", "rail")
        response = client.get(reverse("literature:item-create") + "?type=book")
        assert "data-editor-preview-phone" in response.content.decode()

    def test_the_footer_page_holds_no_phone_fold(self, editor_edit_page):
        assert "data-editor-preview-phone" not in editor_edit_page.content.decode()

    def test_the_page_carries_a_notice_for_a_browser_without_javascript(
        self, editor_add_page
    ):
        assert "<noscript>" in editor_add_page.content.decode()

    def test_a_project_template_replaces_a_component_the_page_draws(
        self, client, settings, tmp_path
    ):
        component = tmp_path / "cotton" / "literature" / "editor_rail.html"
        component.parent.mkdir(parents=True)
        component.write_text('<aside data-project-rail="yes"></aside>')
        engine = settings.TEMPLATES[0]
        settings.TEMPLATES = [
            {**engine, "DIRS": [tmp_path, *engine.get("DIRS", [])]},
        ]
        content = client.get(
            reverse("literature:item-create") + "?type=book"
        ).content.decode()
        assert 'data-project-rail="yes"' in content
        assert "data-editor-rail" not in content


class TestEditorPageDelete:
    def test_the_rail_offers_delete_to_someone_who_may_delete(self, editor_edit_page):
        assert "data-editor-delete" in editor_edit_page.content.decode()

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


class TestEditorPageTranslatedSentences:
    """The script holds no wording: it asks the page for each sentence by its key."""

    KEY = re.compile(r"^[a-z]+(\.[a-z]+)+$")

    def asked_for(self):
        """Return every sentence key the script and the templates ask for."""
        script = re.sub(r"^\s*//.*$", "", EDITOR_SCRIPT.read_text(), flags=re.MULTILINE)
        templates = [
            path.read_text()
            for path in [
                *EDITOR_TEMPLATES.rglob("editor_*.html"),
                *EDITOR_TEMPLATES.rglob("item_form.html"),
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

    def test_every_sentence_asked_for_is_on_the_page(self, editor_edit_page):
        on_page = set(
            re.findall(r'data-string="([^"]+)"', editor_edit_page.content.decode())
        )
        assert not self.asked_for() - on_page


LOOKUP_DOI = "10.1093/gji/ggz376"
LOOKUP_DOI_URL = f"https://doi.org/{LOOKUP_DOI}"
LOOKUP_ISBN = "9780262033848"
LOOKUP_ISBN_URL = (
    "https://openlibrary.org/api/books?bibkeys=ISBN:9780262033848"
    "&format=json&jscmd=data"
)
LOOKUP_PUBMED_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    "?db=pubmed&id=31402780&retmode=json"
)
LOOKUP_PAGE = "https://example.org/articles/heat"
LOOKUP_HTML = "text/html; charset=utf-8"
LOOKUP_ROUTES = ["literature:item-lookup-split", "literature:item-lookup"]
BIBTEX_ENTRY = """@article{doe2020,
  author = {Doe, Jane},
  title = {Heat Flow Beneath the Ice},
  journal = {Journal of Testing},
  year = {2020},
  doi = {10.1000/doe2020}
}"""
RIS_ENTRY = """TY  - JOUR
AU  - Doe, Jane
TI  - Heat Flow Beneath the Ice
PY  - 2020
JO  - Journal of Testing
DO  - 10.1000/doe2020
ER  -
"""


def lookup_post(client, route, body):
    """Post *body* to a lookup route as the editor's script does."""
    return client.post(
        reverse(route), data=json.dumps(body), content_type="application/json"
    )


@pytest.fixture
def found_record():
    """Return the CSL record a lookup finds, with one author and a DOI."""
    return {
        "type": "article-journal",
        "title": "Heat Flow Beneath the Ice",
        "author": [{"family": "Doe", "given": "Jane"}],
        "issued": {"date-parts": [[2020]]},
        "container-title": "Journal of Testing",
        "DOI": "10.1000/doe2020",
    }


@pytest.fixture
def answer_with(monkeypatch):
    """Return a function that makes every lookup answer with the given outcomes."""
    from literature.ui import views

    def answer(*outcomes):
        monkeypatch.setattr(views, "look_up", lambda line, user: list(outcomes))

    return answer


def one_result(client, text="anything"):
    """Look *text* up and return the single result."""
    response = lookup_post(client, "literature:item-lookup", {"text": text})
    assert response.status_code == 200
    (result,) = response.json()["results"]
    return result


@pytest.mark.django_db
class TestLookupRoutesRequirePermission:
    @pytest.mark.parametrize("route", LOOKUP_ROUTES)
    def test_a_visitor_is_sent_to_sign_in(self, anonymous_client, settings, route):
        response = lookup_post(anonymous_client, route, {"text": "x"})
        assert response.status_code == 302
        assert response.url.startswith(settings.LOGIN_URL)

    @pytest.mark.parametrize("route", LOOKUP_ROUTES)
    def test_a_user_without_add_item_is_refused(self, reader_client, route):
        assert lookup_post(reader_client, route, {"text": "x"}).status_code == 403

    @pytest.mark.parametrize("route", LOOKUP_ROUTES)
    def test_a_user_holding_only_add_item_is_answered(self, route, db):
        user = UserFactory()
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="literature", codename="add_item"
            )
        )
        user_client = Client()
        user_client.force_login(user)
        assert lookup_post(user_client, route, {"text": "x"}).status_code == 200

    @pytest.mark.parametrize("route", LOOKUP_ROUTES)
    def test_a_post_without_a_csrf_token_is_refused(self, editor, settings, route):
        settings.MIDDLEWARE = [
            name for name in settings.MIDDLEWARE if "CsrfViewMiddleware" not in name
        ]
        client = Client(enforce_csrf_checks=True)
        client.force_login(editor)
        assert lookup_post(client, route, {"text": "x"}).status_code == 403

    @pytest.mark.parametrize("route", LOOKUP_ROUTES)
    def test_only_a_post_is_answered(self, client, route):
        assert client.get(reverse(route)).status_code == 405

    @pytest.mark.parametrize("route", LOOKUP_ROUTES)
    @pytest.mark.parametrize("body", ["not json", "[]", "{}", '{"text": 3}'])
    def test_a_body_that_is_not_a_text_is_a_bad_request(self, client, route, body):
        response = client.post(
            reverse(route), data=body, content_type="application/json"
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestLookupSplitView:
    def test_three_lines_are_three_items_with_their_kinds(self, client):
        text = f"{LOOKUP_DOI}\n\n9780262033848\nhello there"
        response = lookup_post(client, "literature:item-lookup-split", {"text": text})
        items = response.json()["items"]
        assert [item["kind"] for item in items] == ["doi", "isbn", ""]
        assert [item["text"] for item in items] == [
            LOOKUP_DOI,
            "9780262033848",
            "hello there",
        ]
        assert all(set(item) == {"text", "kind", "label", "typed"} for item in items)

    def test_nothing_is_looked_up(self, client, registry):
        lookup_post(client, "literature:item-lookup-split", {"text": LOOKUP_DOI})
        assert registry.calls == []


@pytest.mark.django_db
class TestLookupView:
    def test_a_found_record_comes_with_its_state_and_citation(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        answer_with(Found("DOI 10.1000/doe2020", found_record))
        result = one_result(client)
        assert result["ok"] is True
        assert result["source"] == "DOI 10.1000/doe2020"
        assert result["type"] == "article-journal"
        assert result["type_label"] == ItemType("article-journal").label
        assert result["state"]["citation_key"] == "Doe2020"
        assert result["state"]["fields"]["title"] == "Heat Flow Beneath the Ice"
        assert result["drawn"] is True
        assert "Heat Flow Beneath the Ice" in result["citation_text"]
        assert "Heat Flow Beneath the Ice" in result["citation_html"]
        assert result["duplicates"] == []

    @pytest.mark.parametrize(
        ("kind", "csl", "make"),
        [
            (
                "doi",
                {"DOI": "10.1000/doe2020"},
                {"type": IdentifierType.DOI, "value": "10.1000/doe2020"},
            ),
            (
                "isbn",
                {"ISBN": "9780262033848"},
                {"type": IdentifierType.ISBN, "value": "978-0-262-03384-8"},
            ),
            (
                "pubmed",
                {"PMID": "31402780"},
                {"type": IdentifierType.PMID, "value": "31402780"},
            ),
            ("title", {}, None),
        ],
    )
    def test_a_stored_reference_matching_one_way_is_linked(
        self, client, answer_with, found_record, kind, csl, make
    ):
        from literature.ui.lookup.service import Found

        record = {
            key: value for key, value in found_record.items() if key != "DOI"
        } | csl
        stored = (
            ItemIdentifierFactory(item=ItemFactory(title="Stored Title"), **make).item
            if make
            else ItemFactory(title=found_record["title"])
        )
        answer_with(Found("source", record))
        assert one_result(client)["duplicates"] == [
            {
                "title": stored.title,
                "url": stored.get_absolute_url(),
                "year": None,
            }
        ]

    def test_a_linked_reference_carries_the_year_it_was_issued(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        stored = ItemIdentifierFactory(
            item=ItemFactory(title="Stored Title"),
            type=IdentifierType.DOI,
            value=found_record["DOI"],
        ).item
        ItemDateFactory(item=stored, begin="2015")
        answer_with(Found("source", found_record))
        (duplicate,) = one_result(client)["duplicates"]
        assert duplicate["year"] == 2015

    def test_a_record_whose_author_is_stored_twice_is_still_shown(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        NameFactory(family="Doe", given="Jane")
        NameFactory(family="Doe", given="Jane")
        answer_with(Found("source", found_record))
        result = one_result(client)
        assert result["ok"] is True
        assert result["state"]["contributors"][0]["family"] == "Doe"

    def test_a_record_that_cannot_be_read_for_any_reason_is_a_missed_line(
        self, client, answer_with, found_record, monkeypatch
    ):
        from literature.ui import views
        from literature.ui.lookup import reasons
        from literature.ui.lookup.service import Found

        def refuse(csl):
            raise RuntimeError("something unforeseen")

        monkeypatch.setattr(views, "csl_state", refuse)
        answer_with(Found("source", found_record))
        assert one_result(client) == {
            "ok": False,
            "reason": reasons.ENTRY_UNREADABLE.code,
            "message": reasons.ENTRY_UNREADABLE.sentence(),
        }

    def test_a_missed_line_carries_its_reason_and_a_sentence(self, client, answer_with):
        from literature.ui.lookup import reasons
        from literature.ui.lookup.service import Missed

        answer_with(Missed(reasons.NO_RECORD))
        assert one_result(client) == {
            "ok": False,
            "reason": "no_record",
            "message": reasons.NO_RECORD.sentence(),
        }

    @pytest.mark.parametrize(
        ("line", "url", "name"),
        [
            (LOOKUP_DOI, LOOKUP_DOI_URL, "DOI"),
            (LOOKUP_ISBN, LOOKUP_ISBN_URL, "Open Library"),
        ],
    )
    def test_a_registry_that_did_not_answer_is_named_in_the_sentence(
        self, client, registry, line, url, name
    ):
        from literature.ui.lookup import fetch

        registry.fail(url, fetch.COULD_NOT_REACH)
        response = lookup_post(client, "literature:item-lookup", {"text": line})
        (result,) = response.json()["results"]
        assert result["reason"] == "unreachable"
        assert name in result["message"]

    def test_a_pasted_block_of_three_entries_gives_three_results(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        answer_with(*(Found(f"Entry {n}", found_record) for n in range(3)))
        response = lookup_post(client, "literature:item-lookup", {"text": "@x"})
        assert [r["source"] for r in response.json()["results"]] == [
            "Entry 0",
            "Entry 1",
            "Entry 2",
        ]

    def test_the_stored_style_of_the_user_draws_the_citation(
        self, client, editor, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        answer_with(Found("source", found_record))
        apa = one_result(client)["citation_text"]
        editor.preferences.change("citation", style="ieee")
        editor.preferences.save()
        assert one_result(client)["citation_text"] != apa

    def test_a_record_no_style_draws_has_no_citation(
        self, client, answer_with, found_record, monkeypatch
    ):
        from literature.ui.lookup.service import Found

        monkeypatch.setattr(CitationFormatter, "format", lambda *args: None)
        answer_with(Found("source", found_record))
        result = one_result(client)
        assert result["drawn"] is False
        assert result["citation_html"] == result["citation_text"] == ""

    def test_markup_in_a_title_comes_out_as_text(self, client, registry, recorded):
        record = recorded("crossref_article") | {"title": ["<script>x</script>"]}
        registry.answer(LOOKUP_DOI_URL, record)
        result = one_result(client, LOOKUP_DOI)
        assert result["state"]["fields"]["title"] == "x"
        assert "<script" not in json.dumps({**result, "citation_html": ""})

    def test_an_unknown_type_is_a_missed_result(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup import reasons
        from literature.ui.lookup.service import Found

        answer_with(Found("source", found_record | {"type": "spaceship"}))
        result = one_result(client)
        assert result["ok"] is False
        assert result["reason"] == reasons.ENTRY_UNREADABLE.code

    def test_a_refused_identifier_is_shown_as_a_row_and_reported_on_adding(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        record = found_record | {"ISBN": "9780262033849", "ISSN": ["0956-540X"]}
        answer_with(Found("source", record))
        result = one_result(client)
        assert result["ok"] is True
        rows = {row["type"]: row["value"] for row in result["state"]["identifiers"]}
        assert rows["ISBN"] == "9780262033849"
        assert rows["DOI"] == "10.1000/doe2020"
        response = post_state(
            client, reverse("literature:item-create"), result["state"]
        )
        assert response.status_code == 400
        errors = response.json()["errors"]
        assert any(
            path.endswith(".value") and path.startswith("identifiers.")
            for path in errors
        )
        assert not Item.objects.exists()

    def test_a_record_refused_for_more_than_its_identifiers_is_a_missed_result(
        self, client, answer_with, found_record
    ):
        from literature.ui.lookup.service import Found

        answer_with(Found("source", found_record | {"type": "spaceship", "ISBN": "1"}))
        assert one_result(client)["ok"] is False


@pytest.mark.django_db
class TestLookupResultsCanBeAdded:
    """Every kind of answer, posted back as the page does, stores the reference."""

    @pytest.fixture
    def answers(self, registry, recorded, recorded_text):
        registry.answer(LOOKUP_DOI_URL, recorded("crossref_article"))
        registry.answer(
            "https://doi.org/10.48550/arXiv.2101.00001",
            recorded("datacite_dataset") | {"DOI": "10.48550/arxiv.2101.00001"},
        )
        registry.answer(LOOKUP_ISBN_URL, recorded("openlibrary_book"))
        registry.answer(LOOKUP_PUBMED_URL, recorded("pubmed_with_doi"))
        registry.answer(LOOKUP_PAGE, recorded_text("page_citation.html"), LOOKUP_HTML)

    @pytest.mark.parametrize(
        "text",
        [
            LOOKUP_DOI,
            "arXiv:2101.00001",
            LOOKUP_ISBN,
            "PMID 31402780",
            LOOKUP_PAGE,
            BIBTEX_ENTRY,
            RIS_ENTRY,
        ],
        ids=["doi", "arxiv", "isbn", "pubmed", "page", "bibtex", "ris"],
    )
    def test_the_stored_reference_has_what_the_result_showed(
        self, client, answers, text
    ):
        result = one_result(client, text)
        assert result["ok"] is True
        response = post_state(
            client, reverse("literature:item-create"), result["state"]
        )
        assert response.status_code == 200, response.json()
        assert response.json()["ok"] is True
        stored = to_csl_json(Item.objects.get(pk=response.json()["pk"]))
        state = result["state"]
        assert stored["title"] == state["fields"]["title"]
        assert stored["type"] == state["type"]
        shown = {row["type"]: row["value"] for row in state["identifiers"]}
        for kind in ("DOI", "ISBN"):
            if kind in shown:
                assert (
                    stored[kind].replace("-", "")
                    == shown[kind].replace("-", "").lower()
                    or stored[kind] == shown[kind]
                )
        first = next(row for row in state["contributors"] if row["role"] == "author")
        assert stored["author"][0]["family"] == first["family"]


REFILL_ROUTE = "literature:item-lookup-refill"


def refill_post(client, state):
    """Post *state* to the check against the DOI as the editor's script does."""
    return client.post(
        reverse(REFILL_ROUTE),
        data=json.dumps({"state": state}),
        content_type="application/json",
    )


@pytest.fixture
def form_with_doi():
    """Return a function that makes the state of a form holding a DOI."""

    def make(doi=LOOKUP_DOI, **fields):
        state = EditorState.empty("article-journal")
        state["fields"].update(fields)
        state["identifiers"] = [{"type": "DOI", "value": doi}] if doi else []
        return state

    return make


@pytest.fixture
def crossref(registry, recorded):
    """Make the registry answer the recorded article for the lookup DOI."""
    registry.answer(LOOKUP_DOI_URL, recorded("crossref_article"))
    return registry


@pytest.fixture(autouse=False)
def fresh_lookup_cache():
    """Start with no lookup counted or kept."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
@pytest.mark.usefixtures("fresh_lookup_cache")
class TestRefillView:
    def test_a_visitor_is_sent_to_sign_in(
        self, anonymous_client, settings, form_with_doi
    ):
        response = refill_post(anonymous_client, form_with_doi())
        assert response.status_code == 302
        assert response.url.startswith(settings.LOGIN_URL)

    def test_a_user_holding_only_add_item_is_refused(self, form_with_doi):
        assert refill_post(user_holding("add_item"), form_with_doi()).status_code == 403

    def test_a_user_holding_only_change_item_is_answered(self, crossref, form_with_doi):
        response = refill_post(user_holding("change_item"), form_with_doi())
        assert response.status_code == 200
        assert response.json()["ok"] is True

    def test_a_post_without_a_csrf_token_is_refused(
        self, editor, settings, form_with_doi
    ):
        settings.MIDDLEWARE = [
            name for name in settings.MIDDLEWARE if "CsrfViewMiddleware" not in name
        ]
        client = Client(enforce_csrf_checks=True)
        client.force_login(editor)
        assert refill_post(client, form_with_doi()).status_code == 403

    def test_only_a_post_is_answered(self, client):
        assert client.get(reverse(REFILL_ROUTE)).status_code == 405

    @pytest.mark.parametrize(
        "body", ["not json", "[]", "{}", '{"state": 3}', '{"state": "x"}']
    )
    def test_a_body_that_holds_no_state_is_a_bad_request(self, client, body):
        response = client.post(
            reverse(REFILL_ROUTE), data=body, content_type="application/json"
        )
        assert response.status_code == 400

    @pytest.mark.parametrize("doi", ["", "not a doi"])
    def test_a_form_with_no_valid_doi_gets_a_sentence_and_no_lookup(
        self, client, registry, form_with_doi, doi
    ):
        response = refill_post(client, form_with_doi(doi))
        assert response.status_code == 200
        answer = response.json()
        assert answer["ok"] is False
        assert answer["message"]
        assert registry.calls == []

    def test_the_doi_typed_in_the_unsaved_form_is_the_one_looked_up(
        self, client, crossref, form_with_doi
    ):
        stored = ItemFactory()
        ItemIdentifierFactory(item=stored, type=IdentifierType.DOI, value="10.1000/old")
        refill_post(client, form_with_doi(f" {LOOKUP_DOI} "))
        assert crossref.urls == [LOOKUP_DOI_URL]

    def test_the_rows_set_the_form_beside_the_record(
        self, client, crossref, form_with_doi
    ):
        answer = refill_post(client, form_with_doi(title="Heat")).json()
        assert answer["ok"] is True
        assert answer["source"]
        rows = {row["name"]: row for row in answer["rows"]}
        assert rows["title"]["current"] == "Heat"
        assert rows["title"]["found"].startswith("A global heat flow")
        assert rows["title"]["ticked"] is False
        assert rows["issued"]["ticked"] is True
        assert rows["author"]["kind"] == "contributors"

    def test_a_record_the_form_already_matches_gives_no_rows(
        self, client, editor, crossref
    ):
        from literature.ui.editor import csl_state
        from literature.ui.lookup.service import look_up

        (found,) = look_up(LOOKUP_DOI, editor)
        state = csl_state(found.csl)
        answer = refill_post(client, state).json()
        assert answer == {"ok": True, "source": answer["source"], "rows": []}

    def test_a_lookup_counts_against_the_limit_and_at_the_limit_says_so(
        self, client, crossref, form_with_doi, settings
    ):
        settings.LITERATURE = {"LOOKUP_LIMIT": 1, "LOOKUP_LIMIT_PERIOD": 3600}
        assert refill_post(client, form_with_doi()).json()["ok"] is True
        answer = refill_post(client, form_with_doi()).json()
        assert answer["ok"] is False
        assert answer["message"]

    def test_an_unknown_doi_gives_a_sentence(self, client, registry, form_with_doi):
        answer = refill_post(client, form_with_doi()).json()
        assert answer["ok"] is False
        assert answer["message"]

    def test_an_unreachable_registry_gives_a_sentence(
        self, client, registry, form_with_doi
    ):
        from literature.ui.lookup import fetch

        registry.fail(LOOKUP_DOI_URL, fetch.COULD_NOT_REACH)
        answer = refill_post(client, form_with_doi()).json()
        assert answer["ok"] is False
        assert answer["message"]

    def test_a_record_the_editor_cannot_read_gives_a_sentence(
        self, client, answer_with, form_with_doi, found_record
    ):
        from literature.ui.lookup.service import Found

        answer_with(Found("source", found_record | {"type": "spaceship"}))
        answer = refill_post(client, form_with_doi()).json()
        assert answer["ok"] is False
        assert answer["message"]

    def test_nothing_is_stored(self, client, crossref, form_with_doi):
        ItemFactory()
        before = Item.objects.count(), Name.objects.count()
        refill_post(client, form_with_doi())
        assert (Item.objects.count(), Name.objects.count()) == before
