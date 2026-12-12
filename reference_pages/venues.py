"""Journals and publishers as pages, with no model of their own.

A journal is the text stored in a reference's "published in" field (container_title) for the
article types; a publisher is the text in its publisher field. Both are matched exactly,
ignoring case, and addressed by a query parameter: /catalogue/journals/view/?name=Nature.

Also the JSON the sidebars' nav pickers search: co-contributors, journals and publishers within a
scope (one contributor, one journal, one publisher), in the shape django-mvp's nav picker reads.
"""

from collections import Counter
from urllib.parse import urlencode

from crispy_forms.layout import HTML
from django.core.paginator import Paginator
from django.utils.html import format_html
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.urls import reverse
from django.views import View
from mvp.views import MVPListView, MVPTemplateView, PageWidth

from literature.choices import ItemType
from literature.models import Item, ItemName, Name
from literature.ui import kinds
from literature.ui.views import CATALOGUE_TITLE

from .contributors import display, spelling_q
from .filters import ReferenceFilterSet, scope_q

JOURNAL_TYPES = ["article", "article-journal", "article-magazine", "article-newspaper", "review", "review-book"]

KINDS = {
    "journal": {"title": "Journals", "one": "Journal", "field": "container_title", "icon": "document",
                "lead": "Every journal, magazine and newspaper the catalogue's articles appeared in."},
    "publisher": {"title": "Publishers", "one": "Publisher", "field": "publisher", "icon": "bookmark",
                  "lead": "Every publisher, institution and repository named in the catalogue."},
}


def venue_url(kind: str, name: str) -> str:
    return reverse(f"refpages-{kind}") + "?" + urlencode({"name": name})


def venue_base(kind: str):
    qs = Item.objects.all()
    if kind == "journal":
        qs = qs.filter(type__in=JOURNAL_TYPES)
    field = KINDS[kind]["field"]
    return qs.exclude(**{field: ""})


class VenueIndexView(MVPTemplateView):
    """Every journal (or publisher) in the catalogue, with how many references each holds."""

    template_name = "reference_pages/venue_index.html"
    page_width = PageWidth.WIDE
    kind = "journal"

    def get_page_title(self):
        return KINDS[self.kind]["title"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        field = KINDS[self.kind]["field"]
        q = self.request.GET.get("q", "").strip()
        rows = venue_base(self.kind).values(field).annotate(n=Count("pk")).order_by("-n", field)
        if q:
            rows = rows.filter(**{f"{field}__icontains": q})
        page = Paginator(rows, 40).get_page(self.request.GET.get("page"))
        context.update({
            "kind": self.kind,
            "info": KINDS[self.kind],
            "q": q,
            "page_obj": page,
            "venues": [{"name": r[field], "count": r["n"], "url": venue_url(self.kind, r[field])} for r in page],
            "total": rows.count(),
            "other": "publisher" if self.kind == "journal" else "journal",
        })
        return context


class VenuePageView(MVPListView):
    """One journal or publisher: its references, filtered, with a sidebar about it."""

    model = Item
    template_name = "reference_pages/venue.html"
    list_item_template = "reference_pages/_reference_card.html"
    filterset_class = ReferenceFilterSet
    page_width = PageWidth.WIDE
    paginate_by = 20
    kind = "journal"

    @property
    def venue(self) -> str:
        name = self.request.GET.get("name", "").strip()
        if not name:
            raise Http404
        return name

    def get_queryset(self):
        return (
            venue_base(self.kind).filter(scope_q(self.kind, self.venue))
            .prefetch_related("item_names__name", "item_dates", "item_identifiers")
        )

    def get_page_title(self):
        return self.venue

    def get_breadcrumbs(self):
        return [
            {"text": CATALOGUE_TITLE, "href": reverse("literature:item-list")},
            {"text": KINDS[self.kind]["title"], "href": reverse(f"refpages-{self.kind}s")},
            {"text": self.venue},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        items = list(self.get_queryset())
        years = sorted(i.year for i in items if i.year)
        types = Counter(i.type for i in items)
        total = len(items) or 1
        other = "publisher" if self.kind == "journal" else "journal"
        other_field = KINDS[other]["field"]
        others = Counter(getattr(i, other_field) for i in items if getattr(i, other_field))
        abbrevs = sorted({i.container_title_short or i.journal_abbreviation for i in items if (i.container_title_short or i.journal_abbreviation)}) if self.kind == "journal" else []
        issns = sorted({ident.value for i in items for ident in i.item_identifiers.all() if ident.type == "ISSN"})
        context["filter"].form.helper.layout.append(HTML(format_html('<input type="hidden" name="name" value="{}">', self.venue)))
        context["keep_query"] = urlencode({"name": self.venue})
        for item in context["object_list"]:
            item.refpages_highlight = []
            item.refpages_roles = []
        context.update({
            "kind": self.kind,
            "info": KINDS[self.kind],
            "venue": self.venue,
            "reference_count": len(items),
            "first_year": years[0] if years else None,
            "last_year": years[-1] if years else None,
            "types": [
                {"label": dict(ItemType.choices).get(t, t), "count": n, "percent": round(100 * n / total), "variant": kinds.variant(t)}
                for t, n in types.most_common()
            ],
            "abbreviations": abbrevs,
            "issns": issns,
            "other_kind": other,
            "other_info": KINDS[other],
            "other_count": len(others),
            "people_url": reverse("reference_pages:facets") + "?" + urlencode({"of": "people", "scope": self.kind, "value": self.venue}),
            "others_url": reverse("reference_pages:facets") + "?" + urlencode({"of": other, "scope": self.kind, "value": self.venue}),
            "index_url": reverse(f"refpages-{self.kind}s"),
        })
        return context


class FacetsView(View):
    """JSON for a nav picker: the people, journals or publishers within a scope, most frequent first.

    ?of=people|journal|publisher &scope=contributor|journal|publisher &value=<pk or name> &q= &page=
    """

    page_size = 8

    def scoped_items(self, scope, value):
        if scope == "contributor":
            name = Name.objects.filter(pk=value).first()
            if name is None:
                raise Http404
            pks = [name.pk]
            if self.request.GET.get("same") == "1":
                pks += list(Name.objects.filter(spelling_q(name)).values_list("pk", flat=True))
            return Item.objects.filter(item_names__name__in=pks).distinct(), pks
        if scope in KINDS:
            return venue_base(scope).filter(scope_q(scope, value)), []
        raise Http404

    def get(self, request):
        of = request.GET.get("of")
        items, exclude = self.scoped_items(request.GET.get("scope"), request.GET.get("value", ""))
        q = request.GET.get("q", "").strip().lower()
        counts = Counter()
        urls = {}
        if of == "people":
            links = ItemName.objects.filter(item__in=items).exclude(name__in=exclude).select_related("name")
            for link in links:
                label = display(link.name)
                if label:
                    counts[label] += 1
                    urls[label] = reverse("literature:contributor-detail", kwargs={"pk": link.name.pk})
        elif of in KINDS:
            field = KINDS[of]["field"]
            base = items.filter(type__in=JOURNAL_TYPES) if of == "journal" else items
            for value in base.exclude(**{field: ""}).values_list(field, flat=True):
                counts[value] += 1
                urls[value] = venue_url(of, value)
        else:
            raise Http404
        rows = [(label, n) for label, n in counts.most_common() if not q or q in label.lower()]
        page = Paginator(rows, self.page_size).get_page(request.GET.get("page"))
        nxt = None
        if page.has_next():
            params = request.GET.copy()
            params["page"] = page.next_page_number()
            nxt = request.path + "?" + params.urlencode()
        return JsonResponse({
            "count": len(rows),
            "next": nxt,
            "results": [{"label": label, "url": urls[label], "count": n} for label, n in page],
        })
