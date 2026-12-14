"""The journal and publisher pages, and the JSON their sidebar pickers search (FS-006, #220).

Neither has a model: see ``literature.ui.scopes``.
"""

from crispy_forms.layout import Hidden
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.functional import cached_property
from django.views import View
from mvp.views import MVPListView, MVPTemplateView, PageWidth

from literature.models import Item, ItemIdentifier, Name
from literature.ui.contributors import name_text, spelling_q
from literature.ui.filters import ItemFilterSet
from literature.ui.scopes import (
    JOURNAL,
    PUBLISHER,
    VENUE_KINDS,
    facet_url,
    people_in,
    scope_summary,
    venue_q,
    venue_url,
    venues_in,
)
from literature.ui.views import CATALOGUE_TITLE, CatalogueListMixin

#: How many venues one page of an index lists.
INDEX_PAGE_SIZE = 40


class VenueIndexView(MVPTemplateView):
    """Every journal, or every publisher, with how many references each holds."""

    template_name = "literature/ui/venue_index.html"
    page_width = PageWidth.WIDE
    kind = JOURNAL

    def get_page_title(self):
        """Title the page with the kind's plural."""
        return self.kind.title

    def get_context_data(self, **kwargs):
        """Add one page of venues, narrowed by the search."""
        context = super().get_context_data(**kwargs)
        search = self.request.GET.get("q", "").strip()
        venues = venues_in(Item.objects.all(), self.kind)
        if search:
            venues = [row for row in venues if search.lower() in row[0].lower()]
        page = Paginator(venues, INDEX_PAGE_SIZE).get_page(self.request.GET.get("page"))
        context.update(
            {
                "kind": self.kind,
                "search": search,
                "page_obj": page,
                "venues": [
                    {"name": name, "count": count, "url": venue_url(self.kind, name)}
                    for name, count in page
                ],
                "total": len(venues),
            }
        )
        return context


class VenueDetailView(CatalogueListMixin, MVPListView):
    """One journal or publisher: its references, with the toolbar, and a sidebar about it."""

    template_name = "literature/ui/venue_page.html"
    filterset_class = ItemFilterSet
    page_width = PageWidth.WIDE
    paginate_by = 20
    directory: list[str] = []
    kind = JOURNAL

    @cached_property
    def venue(self):
        """Return the venue's text as the address names it."""
        name = self.request.GET.get("name", "").strip()
        if not name:
            raise Http404
        return name

    def get_queryset(self):
        """Filter the catalogue to the references that venue holds."""
        scope = super().get_queryset().filter(venue_q(self.kind, self.venue))
        if not scope.exists():
            raise Http404
        return scope

    def get_page_title(self):
        """Title the page with the venue's text."""
        return self.venue

    def get_breadcrumbs(self):
        """Link back to the catalogue and the kind's index, then name the venue."""
        return [
            {"text": CATALOGUE_TITLE, "href": reverse("literature:item-list")},
            {"text": self.kind.title, "href": reverse(self.kind.index_name)},
            {"text": self.venue},
        ]

    def get_context_data(self, **kwargs):
        """Add what the heading and the sidebar say about this venue."""
        context = super().get_context_data(**kwargs)
        scope = Item.objects.filter(venue_q(self.kind, self.venue))
        other = PUBLISHER if self.kind is JOURNAL else JOURNAL
        abbreviations = set()
        if self.kind is JOURNAL:
            held = scope.values_list("container_title_short", "journal_abbreviation")
            abbreviations = {text for pair in held for text in pair if text}
        issns = (
            ItemIdentifier.objects.filter(item__in=scope, type="ISSN")
            .order_by("value")
            .values_list("value", flat=True)
            .distinct()
        )
        # The form is submitted as a GET, which would otherwise drop the venue's name.
        context["filter"].form.helper.layout.append(Hidden("name", self.venue))
        picker = {"scope": self.kind.slug, "value": self.venue}
        context.update(
            {
                "kind": self.kind,
                "venue": self.venue,
                "summary": scope_summary(scope),
                "abbreviations": sorted(abbreviations),
                "issns": list(issns),
                "other": other,
                "has_others": bool(venues_in(scope, other)),
                "contributors_url": facet_url("people", **picker),
                "others_url": facet_url(other.slug, **picker),
                "index_url": reverse(self.kind.index_name),
            }
        )
        return context


class FacetsView(View):
    """The JSON a sidebar picker searches: the names, journals or publishers within a scope.

    Query parameters: ``of`` is ``people``, ``journal`` or ``publisher``; ``scope`` is
    ``contributor``, ``journal`` or ``publisher``; ``value`` is the scope's key (a
    name's primary key, or a venue's text); ``same`` set to ``1`` widens a contributor
    to the records spelled alike; ``q`` narrows by label; ``page`` pages through.
    """

    page_size = 8

    def scoped_items(self):
        """Return the references the scope holds, and the name records it is about."""
        scope = self.request.GET.get("scope")
        value = self.request.GET.get("value", "")
        if scope == "contributor":
            if not value.isdigit():
                raise Http404
            name = get_object_or_404(Name, pk=value)
            pks = [name.pk]
            if self.request.GET.get("same") == "1":
                pks = list(
                    Name.objects.filter(spelling_q(name)).values_list("pk", flat=True)
                )
            return Item.objects.filter(item_names__name__in=pks), pks
        if scope in VENUE_KINDS:
            return Item.objects.filter(venue_q(VENUE_KINDS[scope], value)), []
        raise Http404

    def rows(self, items, exclude):
        """Return every ``(label, url, count)`` the picker could list, most frequent first."""
        of = self.request.GET.get("of")
        if of == "people":
            return [
                (
                    name_text(name) or str(name),
                    reverse("literature:contributor-detail", kwargs={"pk": name.pk}),
                    count,
                )
                for name, count in people_in(items, exclude)
            ]
        if of in VENUE_KINDS:
            kind = VENUE_KINDS[of]
            return [
                (name, venue_url(kind, name), count)
                for name, count in venues_in(items, kind)
            ]
        raise Http404

    def get(self, request):
        """Answer with one page of rows, and the address of the next."""
        items, exclude = self.scoped_items()
        search = request.GET.get("q", "").strip().lower()
        rows = [row for row in self.rows(items, exclude) if search in row[0].lower()]
        page = Paginator(rows, self.page_size).get_page(request.GET.get("page"))
        following = None
        if page.has_next():
            params = request.GET.copy()
            params["page"] = page.next_page_number()
            following = request.path + "?" + params.urlencode()
        return JsonResponse(
            {
                "count": len(rows),
                "next": following,
                "results": [
                    {"label": label, "url": url, "count": count}
                    for label, url, count in page
                ],
            }
        )
