"""Tests for ``literature/ui/picker.py``."""

import json

import pytest
from django import forms
from django.apps import apps
from django.contrib.auth.models import AnonymousUser
from django.db import connection, models
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import reverse
from django_tomselect.app_settings import Const, PluginRemoveButton, TomSelectConfig
from django_tomselect.middleware import TomSelectMiddleware
from playwright.sync_api import expect

from literature.choices import DateType, NameRole
from literature.models import Item, ItemName
from literature.ui.picker import ReferenceField, ReferenceMultipleField, item_label
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemNameFactory,
    NameFactory,
)
from tests.test_ui.conftest import in_browser


def prefetched(*items):
    """Return the given items as the picker's own queries load them."""
    return list(
        Item.objects.filter(pk__in=[item.pk for item in items])
        .order_by("pk")
        .prefetch_related("item_dates", "item_names__name")
    )


@pytest.mark.django_db
class TestItemLabel:
    def test_label_shows_title_year_and_first_author(self):
        item = ItemFactory(title="Deep Time")
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        ItemNameFactory(item=item, name=NameFactory(family="Rowe"))

        (loaded,) = prefetched(item)
        label = item_label(loaded)

        assert "Deep Time" in label
        assert "2020" in label
        assert "Rowe" in label

    def test_label_omits_the_year_when_there_is_none(self):
        item = ItemFactory(title="Deep Time")
        ItemNameFactory(item=item, name=NameFactory(family="Rowe"))

        (loaded,) = prefetched(item)
        label = item_label(loaded)

        assert "Deep Time" in label
        assert "Rowe" in label
        assert "None" not in label
        assert "()" not in label

    def test_label_omits_the_author_when_there_are_no_contributors(self):
        item = ItemFactory(title="Deep Time")
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")

        (loaded,) = prefetched(item)

        assert item_label(loaded) == item_label(Item.objects.get(pk=item.pk))
        assert "Deep Time" in item_label(loaded)
        assert not item_label(loaded).rstrip().endswith(",")

    def test_label_falls_back_to_the_citation_key_without_a_title(self):
        item = ItemFactory(title="", citation_key="rowe2020")

        (loaded,) = prefetched(item)

        assert "rowe2020" in item_label(loaded)

    def test_label_shows_an_organisations_literal_name(self):
        item = ItemFactory(title="Annual Report")
        organisation = NameFactory(
            family="", given="", literal="World Health Organization"
        )
        ItemNameFactory(item=item, name=organisation)

        (loaded,) = prefetched(item)

        assert "World Health Organization" in item_label(loaded)

    def test_label_prefers_the_first_author_over_an_editor_credited_first(self):
        item = ItemFactory(title="Collected Essays")
        ItemNameFactory(
            item=item, name=NameFactory(family="Editorson"), role=NameRole.EDITOR
        )
        ItemNameFactory(
            item=item, name=NameFactory(family="Authorson"), role=NameRole.AUTHOR
        )

        (loaded,) = prefetched(item)
        label = item_label(loaded)

        assert "Authorson" in label
        assert "Editorson" not in label

    def test_label_takes_the_lowest_order_among_authors(self):
        item = ItemFactory(title="Collected Essays")
        ItemNameFactory(
            item=item, name=NameFactory(family="First"), role=NameRole.AUTHOR, order=0
        )
        ItemNameFactory(
            item=item, name=NameFactory(family="Second"), role=NameRole.AUTHOR, order=1
        )

        (loaded,) = prefetched(item)

        assert "First" in item_label(loaded)
        assert "Second" not in item_label(loaded)

    def test_label_names_a_non_author_when_nobody_is_an_author(self):
        item = ItemFactory(title="Collected Essays")
        ItemNameFactory(
            item=item, name=NameFactory(family="Editorson"), role=NameRole.EDITOR
        )

        (loaded,) = prefetched(item)

        assert "Editorson" in item_label(loaded)

    def test_labelling_prefetched_items_issues_no_queries(
        self, django_assert_num_queries
    ):
        items = []
        for number in range(3):
            item = ItemFactory(title=f"Title {number}")
            ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
            ItemNameFactory(item=item)
            items.append(item)
        loaded = prefetched(*items)

        with django_assert_num_queries(0):
            labels = [item_label(item) for item in loaded]

        assert len(labels) == 3


def drawn(form, name="reference"):
    """Return the field drawn on a page, as django-tomselect draws it for a request."""
    request = RequestFactory().get("/form/")
    request.user = AnonymousUser()
    drawing = {}

    def respond(request):
        drawing["html"] = str(form[name])
        return HttpResponse()

    TomSelectMiddleware(respond)(request)
    return drawing["html"]


class ReferenceForm(forms.Form):
    reference = ReferenceField()


class OptionalReferenceForm(forms.Form):
    reference = ReferenceField(required=False)


class ItemNameForm(forms.ModelForm):
    class Meta:
        model = ItemName
        fields = ["item"]
        field_classes = {"item": ReferenceField}


def restricted(field_class=ReferenceField, **config):
    class RestrictedForm(forms.Form):
        reference = field_class(config=TomSelectConfig(**config))

    return RestrictedForm


@pytest.mark.django_db
class TestReferenceField:
    def test_the_control_points_at_the_search_route_by_name(self):
        html = drawn(ReferenceForm())

        assert reverse("literature:item-autocomplete") in html

    @pytest.mark.urls("tests.urls_refs")
    def test_the_control_follows_where_the_front_end_is_mounted(self):
        html = drawn(ReferenceForm())

        assert "/refs/autocomplete/" in html
        assert "/catalogue/autocomplete/" not in html

    def test_a_chosen_reference_is_drawn_labelled_by_item_label(self):
        chosen = ItemFactory(title="Chosen Title")
        ItemNameFactory(item=chosen, name=NameFactory(family="Rowe"))
        ItemFactory(title="Left out")

        html = drawn(ReferenceForm(initial={"reference": chosen}))

        assert item_label(Item.objects.get(pk=chosen.pk)) in html
        assert "Left out" not in html

    def test_a_valid_pk_cleans_to_the_item(self):
        item = ItemFactory()
        form = ReferenceForm(data={"reference": str(item.pk)})

        assert form.is_valid()
        assert form.cleaned_data["reference"] == item

    def test_a_vanished_pk_is_refused_with_invalid_choice(self):
        item = ItemFactory()
        pk = item.pk
        item.delete()
        form = ReferenceForm(data={"reference": str(pk)})

        assert not form.is_valid()
        assert form.has_error("reference", code="invalid_choice")

    def test_an_empty_submission_is_refused_when_required(self):
        form = ReferenceForm(data={"reference": ""})

        assert form.has_error("reference", code="required")

    def test_an_empty_submission_is_accepted_when_not_required(self):
        form = OptionalReferenceForm(data={"reference": ""})

        assert form.is_valid()
        assert form.cleaned_data["reference"] is None

    def test_a_developers_config_merges_over_the_default(self):
        field = restricted(placeholder="Find a source", max_items=3)().fields[
            "reference"
        ]

        assert field.config.placeholder == "Find a source"
        assert field.config.max_items == 3
        assert field.config.url == "literature:item-autocomplete"
        assert field.config.label_field == "label"

    def test_a_plugin_setting_merges_over_the_default(self):
        field = ReferenceMultipleField(
            config=TomSelectConfig(
                plugin_remove_button=PluginRemoveButton(title="Drop")
            )
        )

        assert field.config.plugin_remove_button.title == "Drop"

    def test_a_config_given_as_a_dict_merges_over_the_default(self):
        field = ReferenceField(config={"placeholder": "Find a source"})

        assert field.config.placeholder == "Find a source"
        assert field.config.url == "literature:item-autocomplete"

    def test_a_config_can_name_another_search_route(self):
        field = ReferenceField(config=TomSelectConfig(url="literature:item-list"))

        assert field.config.url == "literature:item-list"

    def test_a_constant_filter_refuses_an_item_outside_it_on_submit(self):
        book = ItemFactory(type="book")
        article = ItemFactory(type="article")
        form_class = restricted(filter_by=Const("book", "type"))

        assert form_class(data={"reference": str(book.pk)}).is_valid()
        outside = form_class(data={"reference": str(article.pk)})
        assert not outside.is_valid()
        assert outside.has_error("reference", code="invalid_choice")

    def test_a_saved_choice_outside_the_restriction_is_drawn_when_the_record_is_opened(
        self,
    ):
        article = ItemFactory(type="article", title="Saved Article")
        form_class = restricted(filter_by=Const("book", "type"))

        html = drawn(form_class(initial={"reference": article}))

        assert item_label(Item.objects.get(pk=article.pk)) in html

    def test_a_constant_exclude_refuses_an_excluded_item_on_submit(self):
        book = ItemFactory(type="book")
        article = ItemFactory(type="article")
        form_class = restricted(exclude_by=Const("article", "type"))

        assert form_class(data={"reference": str(book.pk)}).is_valid()
        excluded = form_class(data={"reference": str(article.pk)})
        assert not excluded.is_valid()
        assert excluded.has_error("reference", code="invalid_choice")

    def test_a_list_lookup_constant_filter_is_applied(self):
        book = ItemFactory(type="book")
        article = ItemFactory(type="article")
        report = ItemFactory(type="report")
        form_class = restricted(filter_by=Const(["book", "article"], "type__in"))

        assert form_class(data={"reference": str(book.pk)}).is_valid()
        assert form_class(data={"reference": str(article.pk)}).is_valid()
        assert not form_class(data={"reference": str(report.pk)}).is_valid()


@pytest.mark.django_db
class TestReferenceFieldOnAModelForm:
    def test_field_classes_builds_the_picker_from_the_model_field(self):
        assert isinstance(ItemNameForm().fields["item"], ReferenceField)

    def test_required_follows_a_model_field_that_is_not_blank(self):
        assert ItemNameForm().fields["item"].required is True

    def test_required_follows_a_model_field_that_is_blank(self):
        foreign_key = models.ForeignKey(Item, on_delete=models.CASCADE, blank=True)

        field = foreign_key.formfield(form_class=ReferenceField)

        assert isinstance(field, ReferenceField)
        assert field.required is False

    def test_an_existing_instance_renders_its_choice(self):
        link = ItemNameFactory(item=ItemFactory(title="Linked"))

        html = drawn(ItemNameForm(instance=link), "item")

        assert item_label(link.item) in html

    def test_the_form_cleans_to_the_item(self):
        item = ItemFactory()
        form = ItemNameForm(data={"item": str(item.pk)})

        assert form.is_valid()
        assert form.cleaned_data["item"] == item


@pytest.mark.django_db
class TestReferenceMultipleField:
    def test_the_control_points_at_the_search_route_by_name(self):
        class Form(forms.Form):
            references = ReferenceMultipleField()

        assert reverse("literature:item-autocomplete") in drawn(Form(), "references")

    def test_several_pks_clean_to_the_items(self):
        class Form(forms.Form):
            references = ReferenceMultipleField()

        first, second = ItemFactory(), ItemFactory()
        form = Form(data={"references": [str(first.pk), str(second.pk)]})

        assert form.is_valid()
        assert set(form.cleaned_data["references"]) == {first, second}

    def test_a_vanished_pk_is_refused_with_invalid_choice(self):
        class Form(forms.Form):
            references = ReferenceMultipleField()

        kept, gone = ItemFactory(), ItemFactory()
        pk = gone.pk
        gone.delete()
        form = Form(data={"references": [str(kept.pk), str(pk)]})

        assert form.has_error("references", code="invalid_choice")

    def test_an_empty_submission_follows_required(self):
        class Required(forms.Form):
            references = ReferenceMultipleField()

        class Optional(forms.Form):
            references = ReferenceMultipleField(required=False)

        assert Required(data={"references": []}).has_error(
            "references", code="required"
        )
        assert Optional(data={"references": []}).is_valid()

    def test_one_item_outside_a_constant_filter_refuses_the_submission(self):
        book = ItemFactory(type="book")
        article = ItemFactory(type="article")

        class Form(forms.Form):
            references = ReferenceMultipleField(
                config=TomSelectConfig(filter_by=Const("book", "type"))
            )

        assert Form(data={"references": [str(book.pk)]}).is_valid()
        outside = Form(data={"references": [str(book.pk), str(article.pk)]})
        assert not outside.is_valid()
        assert outside.has_error("references", code="invalid_choice")

    def test_a_blank_many_to_many_makes_the_field_optional(self):
        many_to_many = models.ManyToManyField(Item, blank=True)

        field = many_to_many.formfield(form_class=ReferenceMultipleField)

        assert isinstance(field, ReferenceMultipleField)
        assert field.required is False

    def test_a_many_to_many_that_is_not_blank_makes_the_field_required(self):
        field = models.ManyToManyField(Item).formfield(
            form_class=ReferenceMultipleField
        )

        assert field.required is True


@pytest.fixture
def reading_list_form(transactional_db):
    """Return a model form for a many-to-many field to references, and one saved record.

    The model and its table exist for the length of the test only. A model left in the
    registry would make every later deletion of a reference look for its table, and a
    migration for it in ``tests.host`` would change what the upgrade command's tests
    move through.

    Returns:
        The form class; its ``_meta.model`` is the model.
    """

    class ReadingList(models.Model):
        references = models.ManyToManyField(
            Item,
            blank=True,
            verbose_name="references",
            help_text="The references on the list.",
        )

        class Meta:
            app_label = "host"

    class ReadingListForm(forms.ModelForm):
        class Meta:
            model = ReadingList
            fields = ["references"]
            field_classes = {"references": ReferenceMultipleField}

    with connection.schema_editor() as editor:
        editor.create_model(ReadingList)
    yield ReadingListForm
    with connection.schema_editor() as editor:
        editor.delete_model(ReadingList)
    for name in ("readinglist", "readinglist_references"):
        apps.all_models["host"].pop(name, None)
    apps.clear_cache()


@pytest.fixture
def reading_list(reading_list_form):
    """Return a stored reading list."""
    return reading_list_form._meta.model.objects.create()


class TestReferenceMultipleFieldOnAModelForm:
    @staticmethod
    def save(form_class, instance, *items):
        form = form_class(
            data={"references": [str(item.pk) for item in items]}, instance=instance
        )
        assert form.is_valid()
        form.save()

    def test_a_reference_chosen_twice_is_linked_once(
        self, reading_list_form, reading_list
    ):
        item = ItemFactory()

        self.save(reading_list_form, reading_list, item, item)

        assert list(reading_list.references.all()) == [item]

    def test_leaving_one_reference_out_removes_only_that_link(
        self, reading_list_form, reading_list
    ):
        first, second, third = ItemFactory(), ItemFactory(), ItemFactory()
        self.save(reading_list_form, reading_list, first, second, third)

        self.save(reading_list_form, reading_list, first, third)

        assert set(reading_list.references.all()) == {first, third}


@pytest.mark.django_db
class TestRestrictedSearch:
    """What the search route answers to a picker limited to one set.

    django-tomselect puts a constant condition in the address as
    ``f='__const__<lookup>=<value>'``; the browser tests check a control sends it.
    """

    @staticmethod
    def search(client, text, restriction):
        response = client.get(
            reverse("literature:item-autocomplete"),
            {"q": text, "f": f"'__const__{restriction}'"},
        )
        assert response.status_code == 200
        return {result["id"] for result in response.json()["results"]}

    @pytest.mark.parametrize("kind", ["book", "article"])
    def test_a_search_for_a_title_two_types_share_answers_only_the_asked_type(
        self, anonymous_client, kind
    ):
        book = ItemFactory(type="book", title="Shared Title")
        article = ItemFactory(type="article", title="Shared Title")

        found = self.search(anonymous_client, "shared", f"type={kind}")

        assert found == {book.pk if kind == "book" else article.pk}

    def test_a_search_with_no_restriction_answers_both(self, anonymous_client):
        book = ItemFactory(type="book", title="Shared Title")
        article = ItemFactory(type="article", title="Shared Title")

        response = anonymous_client.get(
            reverse("literature:item-autocomplete"), {"q": "shared"}
        )

        found = {result["id"] for result in response.json()["results"]}
        assert found == {book.pk, article.pk}


OPTION = ".ts-dropdown:visible .option"


def control(field):
    """Return the selector of the box a person types in for the picker named *field*."""
    return f"#id_{field}-ts-control"


def search(page, field, text):
    """Type *text* into the picker named *field*."""
    page.click(control(field))
    page.fill(control(field), text)


def offered(page):
    """Return the primary keys the open dropdown offers, in order."""
    return [
        int(value)
        for value in page.locator(OPTION).evaluate_all(
            "options => options.map(option => option.dataset.value)"
        )
    ]


def posted(page):
    """Return what the page's post answered, once the browser shows it."""
    page.wait_for_url("**/pickers/**", wait_until="load")
    return json.loads(page.inner_text("body"))


@in_browser
class TestBrowserPicker:
    @pytest.fixture
    def references(self, db):
        """Return a book and an article that share a title, and a second book."""
        return {
            "book": ItemFactory(type="book", title="Shared Title"),
            "article": ItemFactory(type="article", title="Shared Title"),
            "other_book": ItemFactory(type="book", title="Another Shared Book"),
        }

    def open(self, signed_in, live_server, name):
        signed_in.goto(f"{live_server.url}{reverse(name)}")
        signed_in.wait_for_selector(".ts-wrapper", state="visible")
        return signed_in

    def test_opening_the_picker_with_nothing_typed_offers_the_first_references_by_title(
        self, signed_in, live_server
    ):
        zebra = ItemFactory(title="Zebra")
        apple = ItemFactory(title="Apple")
        mango = ItemFactory(title="Mango")
        page = self.open(signed_in, live_server, "picker-open")

        page.click(control("reference"))

        expect(page.locator(OPTION).first).to_be_visible()
        assert offered(page) == [apple.pk, mango.pk, zebra.pk]

    def test_a_restricted_picker_offers_only_its_own_set(
        self, signed_in, live_server, references
    ):
        page = self.open(signed_in, live_server, "picker-restricted")

        with page.expect_request(
            lambda request: "/autocomplete/" in request.url
        ) as asked:
            search(page, "book", "shared")

        expect(page.locator(OPTION).first).to_be_visible()
        assert (
            "__const__type%3Dbook" in asked.value.url
            or "__const__type=book" in asked.value.url
        )
        assert sorted(offered(page)) == sorted(
            [references["book"].pk, references["other_book"].pk]
        )

    def test_two_pickers_on_one_page_each_offer_their_own_set(
        self, signed_in, live_server, references
    ):
        page = self.open(signed_in, live_server, "picker-restricted")

        search(page, "article", "shared")
        expect(page.locator(OPTION).first).to_be_visible()
        from_articles = offered(page)
        page.keyboard.press("Escape")
        search(page, "book", "shared")
        expect(page.locator(OPTION).first).to_be_visible()
        from_books = offered(page)

        assert from_articles == [references["article"].pk]
        assert references["article"].pk not in from_books
        assert references["book"].pk in from_books

    def test_each_row_of_a_formset_holds_its_own_choice_including_one_added_later(
        self, signed_in, live_server
    ):
        first = ItemFactory(title="First Choice")
        second = ItemFactory(title="Second Choice")
        page = self.open(signed_in, live_server, "picker-formset")
        search(page, "form-0-reference", "first")
        page.locator(f"{OPTION}[data-value='{first.pk}']").click()

        page.click("[data-add-row]")
        page.wait_for_selector("#id_form-1-reference-ts-control", state="visible")
        search(page, "form-1-reference", "second")
        page.locator(f"{OPTION}[data-value='{second.pk}']").click()
        page.click("[data-picker-submit]")

        assert posted(page) == {"values": [first.pk, second.pk]}
