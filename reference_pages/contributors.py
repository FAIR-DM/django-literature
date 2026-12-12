"""The contributor page, redesigned: the catalogue narrowed to one name, with filters, and a sidebar
saying who this is in the catalogue: how much, when, in what roles, with whom and where.

Names are never merged (ADR 0017, ADR 0031), so the page is about one name record. Records with
exactly the same spelling are counted in the sidebar, and can be included on request, never by
default.
"""

from collections import Counter
from urllib.parse import urlencode

from crispy_forms.layout import HTML
from django.db.models import Q
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext as _

from literature.choices import ItemType, NameRole
from literature.models import ItemName, Name
from literature.ui import kinds
from literature.ui.views import ContributorDetailView

from .filters import ReferenceFilterSet
from .layout import ROLE_PLURAL


def spelling_q(name: Name) -> Q:
    if name.family:
        return Q(family__iexact=name.family, given__iexact=name.given or "", literal="")
    return Q(literal__iexact=name.literal)


def display(name: Name) -> str:
    if name.literal and not name.family:
        return name.literal
    return " ".join(p for p in (name.given, name.non_dropping_particle, name.family, name.suffix) if p)


class ContributorPageView(ContributorDetailView):
    template_name = "reference_pages/contributor.html"
    list_item_template = "reference_pages/_reference_card.html"
    filterset_class = ReferenceFilterSet
    page_class = ""

    def same_spelling(self):
        return list(Name.objects.filter(spelling_q(self.contributor)).exclude(pk=self.contributor.pk).values_list("pk", flat=True))

    def name_pks(self):
        pks = [self.contributor.pk]
        if self.request.GET.get("same") == "1":
            pks += self.same_spelling()
        return pks

    def get_queryset(self):
        qs = super(ContributorDetailView, self).get_queryset()
        return qs.filter(item_names__name__in=self.name_pks()).distinct()

    def get_page_title(self):
        return display(self.contributor) or str(self.contributor)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pks = self.name_pks()
        links = ItemName.objects.filter(name__in=pks).select_related("item")
        items = {link.item_id: link.item for link in links}
        roles = Counter(link.role for link in links)
        # Their role on each reference, for the card ("Editor").
        role_on = {}
        for link in links:
            role_on.setdefault(link.item_id, set()).add(link.role)
        years = sorted(
            d.begin.year for item in items.values() for d in item.item_dates.all() if d.date_type == "issued" and d.begin
        )
        # Everyone else credited on the same references, grouped by spelling.
        together = Counter()
        sample = {}
        for link in ItemName.objects.filter(item__in=items.keys()).exclude(name__in=pks).select_related("name"):
            key = display(link.name)
            if not key:
                continue
            together[key] += 1
            sample[key] = link.name.pk
        venues = Counter(i.container_title for i in items.values() if i.container_title)
        types = Counter(i.type for i in items.values())
        total = len(items) or 1
        role_labels = dict(NameRole.choices)
        # The list draws each card with the item alone, so what the card needs travels on it.
        for item in context["object_list"]:
            item.refpages_highlight = pks
            item.refpages_roles = sorted(role_on.get(item.pk, ()))
        keep = {"same": "1"} if self.request.GET.get("same") == "1" else {}
        if "filter" in context:
            for k, v in keep.items():
                context["filter"].form.helper.layout.append(HTML(format_html('<input type="hidden" name="{}" value="{}">', k, v)))
        context.update({
            "keep_query": urlencode(keep),
            "contributor": self.contributor,
            "display_name": display(self.contributor),
            "initials": "".join(w[0] for w in display(self.contributor).split()[:2] if w).upper() or "?",
            "is_org": bool(self.contributor.literal and not self.contributor.family),
            "highlight_pks": pks,
            "role_on": role_on,
            "reference_count": len(items),
            "first_year": years[0] if years else None,
            "last_year": years[-1] if years else None,
            "roles": [
                {"role": r, "label": str(role_labels.get(r, r)), "count": n}
                for r, n in roles.most_common()
            ],
            "together": [
                {"name": k, "count": n, "url": reverse("literature:contributor-detail", kwargs={"pk": sample[k]})}
                for k, n in together.most_common(8)
            ],
            "venues": [{"name": k, "count": n} for k, n in venues.most_common(5)],
            "types": [
                {"label": dict(ItemType.choices).get(t, t),
                 "count": n, "percent": round(100 * n / total), "variant": kinds.variant(t)}
                for t, n in types.most_common()
            ],
            "same_spelling_count": len(self.same_spelling()),
            "including_same": self.request.GET.get("same") == "1",
            "role_plural": {k: str(v) for k, v in ROLE_PLURAL.items()},
            "people_url": reverse("reference_pages:facets") + "?" + urlencode({"of": "people", "scope": "contributor", "value": self.contributor.pk, **({"same": "1"} if self.request.GET.get("same") == "1" else {})}),
            "journals_url": reverse("reference_pages:facets") + "?" + urlencode({"of": "journal", "scope": "contributor", "value": self.contributor.pk, **({"same": "1"} if self.request.GET.get("same") == "1" else {})}),
            "publishers_url": reverse("reference_pages:facets") + "?" + urlencode({"of": "publisher", "scope": "contributor", "value": self.contributor.pk, **({"same": "1"} if self.request.GET.get("same") == "1" else {})}),
        })
        return context
