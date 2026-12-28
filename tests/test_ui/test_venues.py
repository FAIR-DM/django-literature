"""Tests for ``literature/ui/venues.py``."""

import html
import re

import pytest
from django.urls import reverse

from literature.choices import IdentifierType, ItemType, NameRole
from literature.ui.contributors import name_text
from literature.ui.scopes import JOURNAL as JOURNAL_KIND
from tests.factories import (
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)

JOURNAL = ItemType.ARTICLE_JOURNAL


def journal_page(client, name, **params):
    return client.get(reverse("literature:journal-detail"), {"name": name, **params})


@pytest.mark.django_db
class TestVenueIndexView:
    def test_lists_each_journal_with_how_many_references_it_holds(self, client):
        ItemFactory.create_batch(2, type=JOURNAL, container_title="Nature")
        ItemFactory(type=JOURNAL, container_title="Science")
        response = client.get(reverse("literature:journal-index"))
        assert response.status_code == 200
        assert [(v["name"], v["count"]) for v in response.context["venues"]] == [
            ("Nature", 2),
            ("Science", 1),
        ]

    def test_a_journal_row_opens_the_journal_page(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature")
        response = client.get(reverse("literature:journal-index"))
        assert response.context["venues"][0]["url"] == response.context["kind"].url(
            "Nature"
        )

    def test_a_book_title_is_not_a_journal(self, client):
        ItemFactory(type=ItemType.CHAPTER, container_title="Handbook of Rocks")
        response = client.get(reverse("literature:journal-index"))
        assert response.context["venues"] == []

    def test_lists_each_publisher_whatever_the_type(self, client):
        ItemFactory(type=ItemType.BOOK, publisher="Wiley")
        ItemFactory(type=JOURNAL, publisher="Wiley")
        response = client.get(reverse("literature:publisher-index"))
        assert [(v["name"], v["count"]) for v in response.context["venues"]] == [
            ("Wiley", 2)
        ]

    def test_the_search_narrows_by_name_ignoring_case(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature")
        ItemFactory(type=JOURNAL, container_title="Science")
        response = client.get(reverse("literature:journal-index"), {"q": "NATUR"})
        assert [v["name"] for v in response.context["venues"]] == ["Nature"]
        assert response.context["total"] == 1

    def test_pages_through_a_long_index(self, client):
        for n in range(45):
            ItemFactory(type=JOURNAL, container_title=f"Journal {n:02}")
        first = client.get(reverse("literature:journal-index"))
        second = client.get(reverse("literature:journal-index"), {"page": 2})
        assert len(first.context["venues"]) == 40
        assert len(second.context["venues"]) == 5

    def test_an_empty_catalogue_still_renders(self, client):
        assert client.get(reverse("literature:publisher-index")).status_code == 200


@pytest.mark.django_db
class TestVenueDetailView:
    def test_lists_the_references_the_journal_holds_ignoring_case(self, client):
        ours = ItemFactory(type=JOURNAL, container_title="nature")
        also_ours = ItemFactory(type=JOURNAL, container_title="Nature")
        ItemFactory(type=JOURNAL, container_title="Science")
        response = journal_page(client, "NATURE")
        assert {item.pk for item in response.context["object_list"]} == {
            ours.pk,
            also_ours.pk,
        }

    def test_two_spellings_beyond_case_are_two_pages(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature")
        assert journal_page(client, "Nature.").status_code == 404

    def test_a_publisher_page_lists_what_the_publisher_holds(self, client):
        item = ItemFactory(type=ItemType.BOOK, publisher="Wiley")
        ItemFactory(type=ItemType.BOOK, publisher="Elsevier")
        response = client.get(reverse("literature:publisher-detail"), {"name": "Wiley"})
        assert [i.pk for i in response.context["object_list"]] == [item.pk]

    def test_a_page_with_no_name_is_not_found(self, client):
        assert client.get(reverse("literature:journal-detail")).status_code == 404

    def test_a_venue_holding_nothing_is_not_found(self, client):
        assert journal_page(client, "No Such Journal").status_code == 404

    def test_the_toolbar_narrows_the_venues_references(self, client):
        book = ItemFactory(type=ItemType.REVIEW, container_title="Nature")
        ItemFactory(type=JOURNAL, container_title="Nature")
        response = journal_page(client, "Nature", type=ItemType.REVIEW)
        assert [i.pk for i in response.context["object_list"]] == [book.pk]

    def test_the_toolbar_offers_the_types_the_venue_holds_with_their_counts(
        self, client
    ):
        ItemFactory(type=JOURNAL, container_title="Nature")
        ItemFactory(type=ItemType.REVIEW, container_title="Science")
        response = journal_page(client, "Nature")
        choices = response.context["filter"].filters["type"].extra["choices"]
        assert [choice[0] for choice in choices] == [JOURNAL]

    def test_submitting_the_toolbar_keeps_the_venue(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature")
        content = journal_page(client, "Nature").content.decode()
        assert 'name="name"' in content
        assert 'value="Nature"' in content

    def test_the_sidebar_says_how_the_journal_is_abbreviated_and_its_issn(self, client):
        item = ItemFactory(
            type=JOURNAL, container_title="Nature", container_title_short="Nat."
        )
        ItemIdentifierFactory(item=item, type=IdentifierType.ISSN, value="0028-0836")
        response = journal_page(client, "Nature")
        assert response.context["abbreviations"] == ["Nat."]
        assert response.context["issns"] == ["0028-0836"]

    def test_a_publisher_page_names_no_abbreviation(self, client):
        ItemFactory(type=ItemType.BOOK, publisher="Wiley", container_title_short="W.")
        response = client.get(reverse("literature:publisher-detail"), {"name": "Wiley"})
        assert response.context["abbreviations"] == []

    def test_offers_the_other_kind_only_when_the_venue_has_one(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature", publisher="")
        assert journal_page(client, "Nature").context["has_others"] is False
        ItemFactory(type=JOURNAL, container_title="Nature", publisher="Springer")
        assert journal_page(client, "Nature").context["has_others"] is True

    def test_the_breadcrumb_runs_from_the_catalogue_through_the_index(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature")
        trail = journal_page(client, "Nature").context["view"].get_breadcrumbs()
        assert [crumb.get("href") for crumb in trail] == [
            reverse("literature:item-list"),
            reverse("literature:journal-index"),
            None,
        ]

    def test_query_count_does_not_grow_with_the_references_held(
        self, client, django_assert_num_queries
    ):
        ItemFactory.create_batch(3, type=JOURNAL, container_title="Nature")
        journal_page(client, "Nature")
        with django_assert_num_queries(17):
            journal_page(client, "Nature")
        ItemFactory.create_batch(12, type=JOURNAL, container_title="Nature")
        with django_assert_num_queries(17):
            journal_page(client, "Nature")


@pytest.mark.django_db
class TestFacetsView:
    @staticmethod
    def facets(client, **params):
        return client.get(reverse("literature:facets"), params)

    def test_lists_the_people_credited_within_a_journal_most_first(self, client):
        busy, quiet = NameFactory(family="Busy"), NameFactory(family="Quiet")
        for item in ItemFactory.create_batch(2, type=JOURNAL, container_title="Nature"):
            ItemNameFactory(item=item, name=busy)
        ItemNameFactory(
            item=ItemFactory(type=JOURNAL, container_title="Nature"), name=quiet
        )
        ItemNameFactory(
            item=ItemFactory(type=JOURNAL, container_title="Science"),
            name=NameFactory(family="Elsewhere"),
        )
        data = self.facets(client, of="people", scope="journal", value="Nature").json()
        assert [(row["label"], row["count"]) for row in data["results"]] == [
            (name_text(busy), 2),
            (name_text(quiet), 1),
        ]
        assert data["results"][0]["url"] == reverse(
            "literature:contributor-detail", kwargs={"pk": busy.pk}
        )

    def test_lists_the_co_contributors_without_the_contributor_themself(self, client):
        mine, partner = NameFactory(family="Mine"), NameFactory(family="Partner")
        item = ItemFactory()
        ItemNameFactory(item=item, name=mine, role=NameRole.AUTHOR)
        ItemNameFactory(item=item, name=partner, role=NameRole.AUTHOR)
        data = self.facets(
            client, of="people", scope="contributor", value=mine.pk
        ).json()
        assert [row["label"] for row in data["results"]] == [name_text(partner)]

    def test_same_spelling_widens_the_contributor_to_every_record_spelled_alike(
        self, client
    ):
        first = NameFactory(family="Smith", given="J")
        second = NameFactory(family="Smith", given="J")
        for name, partner in ((first, "A"), (second, "B")):
            item = ItemFactory()
            ItemNameFactory(item=item, name=name)
            ItemNameFactory(item=item, name=NameFactory(family=partner))
        params = {"of": "people", "scope": "contributor", "value": first.pk}
        alone = self.facets(client, **params).json()
        widened = self.facets(client, **params, same="1").json()
        assert len(alone["results"]) == 1
        assert len(widened["results"]) == 2

    def test_lists_the_journals_a_contributor_appeared_in(self, client):
        mine = NameFactory()
        ItemNameFactory(
            item=ItemFactory(type=JOURNAL, container_title="Nature"), name=mine
        )
        data = self.facets(
            client, of="journal", scope="contributor", value=mine.pk
        ).json()
        assert data["results"] == [
            {
                "label": "Nature",
                "url": JOURNAL_KIND.url("Nature"),
                "count": 1,
            }
        ]

    def test_lists_the_publishers_a_journal_appears_with(self, client):
        ItemFactory(type=JOURNAL, container_title="Nature", publisher="Springer")
        data = self.facets(
            client, of="publisher", scope="journal", value="Nature"
        ).json()
        assert [row["label"] for row in data["results"]] == ["Springer"]

    def test_the_search_narrows_by_label_ignoring_case(self, client):
        for family in ("Alpha", "Beta"):
            ItemNameFactory(
                item=ItemFactory(type=JOURNAL, container_title="Nature"),
                name=NameFactory(family=family, given=""),
            )
        data = self.facets(
            client, of="people", scope="journal", value="Nature", q="BET"
        ).json()
        assert [row["label"] for row in data["results"]] == ["Beta"]
        assert data["count"] == 1

    def test_pages_through_the_rows_and_names_the_next_page(self, client):
        for n in range(11):
            ItemNameFactory(
                item=ItemFactory(type=JOURNAL, container_title="Nature"),
                name=NameFactory(family=f"Family{n:02}"),
            )
        params = {"of": "people", "scope": "journal", "value": "Nature"}
        first = self.facets(client, **params).json()
        assert len(first["results"]) == 8
        assert first["count"] == 11
        second = client.get(first["next"]).json()
        assert len(second["results"]) == 3
        assert second["next"] is None

    @pytest.mark.parametrize(
        "params",
        [
            {"of": "nonsense", "scope": "journal", "value": "x"},
            {"of": "people", "scope": "nonsense", "value": "x"},
            {"of": "people", "scope": "contributor", "value": "not-a-key"},
            {"of": "people", "scope": "contributor", "value": "999999"},
            {"of": "people", "scope": "contributor", "value": "\u00b2"},
            {"of": "people", "scope": "journal", "value": ""},
        ],
        ids=[
            "of",
            "scope",
            "key-not-a-number",
            "no-such-name",
            "superscript-digit",
            "blank-venue",
        ],
    )
    def test_a_request_it_cannot_answer_is_not_found(self, client, params):
        assert self.facets(client, **params).status_code == 404


@pytest.fixture
def held_by_a_journal_and_a_publisher(db):
    """Two references of different types, both in one journal and from one publisher."""
    contributor = NameFactory(family="Larsen", given="")
    for item_type in (JOURNAL, ItemType.REVIEW):
        item = ItemFactory(
            type=item_type, container_title="Nature", publisher="Springer"
        )
        ItemNameFactory(item=item, name=contributor, role=NameRole.AUTHOR)
    return contributor


@pytest.mark.django_db
class TestVenuePagesAreOpenToAnyone:
    @pytest.mark.parametrize(
        ("route_name", "params", "shown"),
        [
            ("literature:journal-index", {}, "Nature"),
            ("literature:publisher-index", {}, "Springer"),
            ("literature:journal-detail", {"name": "Nature"}, "Nature"),
            ("literature:publisher-detail", {"name": "Springer"}, "Springer"),
        ],
    )
    def test_open_for_a_visitor_who_is_not_signed_in(
        self,
        anonymous_client,
        held_by_a_journal_and_a_publisher,
        route_name,
        params,
        shown,
    ):
        response = anonymous_client.get(reverse(route_name), params)
        assert response.status_code == 200
        assert shown in response.content.decode()

    def test_the_sidebar_data_answers_a_visitor_who_is_not_signed_in(
        self, anonymous_client, held_by_a_journal_and_a_publisher
    ):
        response = anonymous_client.get(
            reverse("literature:facets"),
            {"of": "people", "scope": "journal", "value": "Nature"},
        )
        assert response.status_code == 200
        assert [row["label"] for row in response.json()["results"]] == [
            name_text(held_by_a_journal_and_a_publisher)
        ]


@pytest.mark.django_db
class TestNeitherIndexLinksToTheOther:
    def test_the_journals_index_holds_no_link_to_the_publishers_index(
        self, client, held_by_a_journal_and_a_publisher
    ):
        content = client.get(reverse("literature:journal-index")).content.decode()
        assert f'href="{reverse("literature:publisher-index")}"' not in content

    def test_the_publishers_index_holds_no_link_to_the_journals_index(
        self, client, held_by_a_journal_and_a_publisher
    ):
        content = client.get(reverse("literature:publisher-index")).content.decode()
        assert f'href="{reverse("literature:journal-index")}"' not in content


@pytest.mark.django_db
class TestVenueToolbarCountAndClearLink:
    @pytest.mark.parametrize(
        ("route_name", "name"),
        [
            ("literature:journal-detail", "Nature"),
            ("literature:publisher-detail", "Springer"),
        ],
    )
    def test_states_the_count_and_offers_the_way_back_only_under_a_filter(
        self, client, held_by_a_journal_and_a_publisher, route_name, name
    ):
        url = reverse(route_name)
        unfiltered = client.get(url, {"name": name}).content.decode()
        response = client.get(url, {"name": name, "type": ItemType.REVIEW})
        filtered = response.content.decode()
        count = r"data-result-count[^>]*>\s*([^<]*?)\s*<"
        assert re.search(count, unfiltered).group(1) == "2 references"
        assert "data-clear-filters" not in unfiltered
        assert re.search(count, filtered).group(1) == "1 reference"
        link = re.search(r"<a\b[^>]*data-clear-filters[^>]*>", filtered).group(0)
        href = html.unescape(re.search(r'href="([^"]*)"', link).group(1))
        assert href == response.context["clear_filters_url"]
        assert client.get(href).context["result_count"] == 2
