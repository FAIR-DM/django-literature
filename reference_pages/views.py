"""The reference page, the editor and the lookup behind "Add a reference"."""

from __future__ import annotations

import json
import re
import unicodedata

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views import View
from mvp.views import MVPDetailView, MVPFormView, PageWidth

from literature.choices import DateType, ItemType, NameRole
from literature.converters import to_csl_json
from literature.models import Item
from literature.ui import kinds
from literature.ui.links import web_url
from literature.ui.views import (
    ADD_PERMISSION,
    CATALOGUE_TITLE,
    CHANGE_PERMISSION,
    CRUD_VIEWS,
    DELETE_PERMISSION,
    HasPermission,
)
from literature.utils import doi_url

from . import layout, lookup
from .preferences import STYLES
from .state import (
    empty_state,
    item_state,
    save_state,
    state_from_post,
    validate_state,
)

def normalise_title(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def duplicates_of(state: dict, exclude: int | None = None) -> list[dict]:
    """References already in the catalogue that look like this one: same DOI or ISBN, or same title."""
    q = Q()
    for ident in state.get("identifiers") or []:
        if ident.get("type") in ("DOI", "ISBN", "PMID") and ident.get("value"):
            q |= Q(item_identifiers__type=ident["type"], item_identifiers__value__iexact=ident["value"].strip())
    title = (state.get("fields") or {}).get("title", "")
    found = list(Item.objects.filter(q).distinct()[:5]) if q else []
    if title and len(title) > 8:
        for item in Item.objects.filter(title__iexact=title.strip())[:5]:
            if item not in found:
                found.append(item)
        if not found:
            target = normalise_title(title)
            words = [w for w in target.split() if len(w) > 3][:3]
            if words:
                cands = Item.objects.all()
                for w in words:
                    cands = cands.filter(title__icontains=w)
                for item in cands[:20]:
                    if normalise_title(item.title) == target:
                        found.append(item)
    return [
        {"pk": i.pk, "title": i.title or i.citation_key, "url": i.get_absolute_url(), "year": i.year}
        for i in found
        if i.pk != exclude
    ]


def style_for(user) -> str:
    if user.is_authenticated:
        try:
            return user.preferences["citation"].get("style") or "apa"
        except Exception:  # noqa: BLE001 — a reader with nothing stored yet
            return "apa"
    return "apa"


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def one_date(d) -> str:
    if d is None:
        return ""
    if d.day:
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    if d.month:
        return f"{MONTHS[d.month - 1]} {d.year}"
    return str(d.year)


def human_date(item_date) -> str:
    """A date as a reader says it: "4–9 Dec 2017", "Dec 2017", "2017", or the imported text."""
    b, e = item_date.begin, item_date.end
    if b and e:
        if b.year == e.year and b.month and e.month and b.month == e.month and b.day and e.day:
            return f"{b.day}\u2013{e.day} {MONTHS[b.month - 1]} {b.year}"
        if b.year == e.year and b.month and e.month and b.day and e.day:
            return f"{b.day} {MONTHS[b.month - 1]} \u2013 {e.day} {MONTHS[e.month - 1]} {b.year}"
        return f"{one_date(b)} \u2013 {one_date(e)}"
    if b:
        return one_date(b)
    return item_date.literal or item_date.raw or ""


def byline(item: Item):
    groups = {}
    for link in item.item_names.all():
        groups.setdefault(link.role, []).append(link.name)
    for names in groups.values():
        pass
    authors = groups.pop(NameRole.AUTHOR, [])
    others = []
    role_labels = dict(NameRole.choices)
    for role in [NameRole.EDITOR, *[r for r in NameRole.values if r != NameRole.EDITOR]]:
        if role in groups:
            others.append({"role": role, "label": layout.ROLE_PLURAL.get(role, role_labels[role]), "names": groups[role]})
    return authors, others


def expected_missing(item: Item, state: dict) -> list[dict]:
    """What a record of this type usually holds and this one doesn't, each with where to add it."""
    wanted = layout.EXPECTED.get(item.type)
    if not wanted:
        return []
    have_roles = {c["role"] for c in state["contributors"]}
    have_ids = {i["type"] for i in state["identifiers"] if i.get("value")}
    have_dates = {k for k, d in state["dates"].items() if d.get("begin") or d.get("text")}
    labels = {**{k: v[0] for k, v in layout.LABELS.items()}, **layout.TYPE_LABELS.get(item.type, {})}
    missing = []

    def has(key):
        if key in NameRole.values:
            return key in have_roles
        if key in DateType.values:
            return key in have_dates
        if key in ("DOI", "URL", "ISBN", "ISSN", "PMID", "PMCID"):
            return key in have_ids
        return bool(state["fields"].get(key))

    def label(key):
        if key in NameRole.values:
            return str(layout.ROLE_PLURAL.get(key, key)).replace(" by", "").replace("Edited", "Editors")
        if key in DateType.values:
            return str(layout.DATE_LABELS.get(key, key)) + " " + _("date")
        if key in ("DOI", "URL", "ISBN", "ISSN", "PMID", "PMCID"):
            return key
        return str(labels.get(key, key))

    def anchor(key):
        if key in NameRole.values:
            return f"contributors-{key}"
        if key in DateType.values:
            return f"date-{key}"
        if key in ("DOI", "URL", "ISBN", "ISSN", "PMID", "PMCID"):
            return f"identifier-{key}"
        return f"field-{key}"

    for want in wanted:
        options = want.split("|")
        if any(has(o) for o in options):
            continue
        missing.append({
            "label": _(" or ").join(label(o) for o in options),
            "href": reverse("literature:item-update", kwargs={"pk": item.pk}) + "#" + anchor(options[0]),
        })
    return missing


class ReferenceDetailView(MVPDetailView):
    """The reference page: read it, open it, cite it, and for an editor, finish it."""

    model = Item
    template_name = "reference_pages/detail.html"
    page_width = PageWidth.WIDE
    list_view_title = CATALOGUE_TITLE
    show_list_action = True
    directory: list[str] = ["update", "delete"]
    show_update_action = HasPermission(CHANGE_PERMISSION)
    show_delete_action = HasPermission(DELETE_PERMISSION)
    crud_views = CRUD_VIEWS

    def get_queryset(self):
        return super().get_queryset().prefetch_related("item_names__name", "item_dates", "item_identifiers")

    def get_page_title(self):
        return self.object.title or self.object.citation_key

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        item = self.object
        state = item_state(item)
        authors, others = byline(item)
        context["authors"] = authors
        context["other_roles"] = others
        context["type_variant"] = kinds.variant(item.type)
        context["type_icon"] = kinds.icon(item.type)
        context["type_label"] = item.get_type_display()
        context["year"] = item.year
        labels = {**{k: v[0] for k, v in layout.LABELS.items()}, **layout.TYPE_LABELS.get(item.type, {})}

        # The line that says where it appeared, in the order a citation reads.
        venue = []
        if item.container_title:
            venue.append(("container", item.container_title))
        numbering = []
        if item.volume:
            numbering.append(_("Vol. %(v)s") % {"v": item.volume})
        if item.issue:
            numbering.append(_("no. %(v)s") % {"v": item.issue})
        if item.page:
            numbering.append(_("pp. %(v)s") % {"v": item.page} if re.search(r"[-–]", item.page) else _("p. %(v)s") % {"v": item.page})
        if numbering:
            venue.append(("numbering", ", ".join(numbering)))
        pub = ", ".join(v for v in (item.publisher, item.publisher_place) if v)
        if pub:
            venue.append(("publisher", pub))
        if item.event_title:
            venue.append(("event", ", ".join(v for v in (item.event_title, item.event_place) if v)))
        context["venue"] = venue

        identifiers = []
        for ident in item.item_identifiers.all():
            href = web_url(ident.value)
            if href is None and ident.type == "DOI":
                href = doi_url(ident.value)
            if href is None and ident.type == "PMID":
                href = f"https://pubmed.ncbi.nlm.nih.gov/{ident.value}/"
            if href is None and ident.type == "PMCID":
                href = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{ident.value}/"
            if href is None and ident.type == "ISBN":
                href = f"https://openlibrary.org/isbn/{re.sub(r'[^0-9Xx]', '', ident.value)}"
            identifiers.append({"type": ident.type, "value": ident.value, "href": href})
        order = {"DOI": 0, "URL": 1, "ISBN": 2, "ISSN": 3, "PMID": 4, "PMCID": 5}
        identifiers.sort(key=lambda i: order.get(i["type"], 9))
        context["identifiers"] = identifiers
        doi = next((i for i in identifiers if i["type"] == "DOI"), None)
        url = next((i for i in identifiers if i["type"] == "URL"), None)
        context["open_link"] = (doi or url or next((i for i in identifiers if i["href"]), None))
        context["open_label"] = _("Read online")

        dates = []
        date_order = ["submitted", "available-date", "issued", "event-date", "original-date", "accessed"]
        for d in sorted(item.item_dates.all(), key=lambda d: date_order.index(d.date_type) if d.date_type in date_order else 9):
            dates.append({"label": layout.DATE_LABELS.get(d.date_type, d.get_date_type_display()), "text": human_date(d), "slot": d.date_type})
        context["dates"] = dates

        # Every other value the record holds, under a heading a reader would look for.
        shown = {"title", "abstract", "container_title", "volume", "issue", "page", "publisher", "publisher_place", "event_title", "event_place", "keyword", "note", "annote"}
        sections = [
            (_("Publication"), ["edition", "number", "genre", "medium", "version", "status", "number_of_pages", "number_of_volumes", "chapter_number", "page_first", "collection_title", "collection_number", "section", "part", "supplement", "printing"]),
            (_("Other titles"), ["title_short", "original_title", "container_title_short", "journal_abbreviation", "volume_title", "volume_title_short", "part_title", "reviewed_title", "reviewed_genre"]),
            (_("Original publication"), ["original_publisher", "original_publisher_place"]),
            (_("Archive and holding"), ["archive", "archive_collection", "archive_location", "archive_place", "call_number", "source"]),
            (_("Legal"), ["authority", "jurisdiction", "division", "references"]),
            (_("Physical"), ["dimensions", "scale"]),
        ]
        detail_sections = []
        for heading, names in sections:
            rows = [(labels.get(n, n), getattr(item, n)) for n in names if n not in shown and getattr(item, n)]
            if rows:
                detail_sections.append({"heading": heading, "rows": rows})
        context["detail_sections"] = detail_sections
        context["keywords"] = [k.strip() for k in re.split(r"[,;]", item.keyword or "") if k.strip()]

        user = self.request.user
        context["can_edit"] = user.has_perm(CHANGE_PERMISSION)
        context["can_delete"] = user.has_perm(DELETE_PERMISSION)
        context["missing"] = expected_missing(item, state) if context["can_edit"] else []
        context["csl_json"] = to_csl_json(item)
        context["styles"] = STYLES
        context["style"] = style_for(user)
        context["style_names_json"] = json.dumps(dict(STYLES))

        # Related: the same people (by spelling, as names are never merged) and the same venue.
        related = Item.objects.none()
        people = Q()
        for name in authors[:60]:
            if name.family:
                people |= Q(item_names__name__family__iexact=name.family, item_names__name__given__iexact=name.given or "")
            elif name.literal:
                people |= Q(item_names__name__literal__iexact=name.literal)
        if people:
            related = Item.objects.filter(people).exclude(pk=item.pk).distinct().prefetch_related("item_names__name", "item_dates", "item_identifiers")[:6]
        context["by_same_people"] = list(related)
        venue_items = []
        if item.container_title:
            venue_items = list(
                Item.objects.filter(container_title__iexact=item.container_title).exclude(pk=item.pk)
                .exclude(pk__in=[r.pk for r in context["by_same_people"]])
                .prefetch_related("item_names__name", "item_dates", "item_identifiers")[:4]
            )
        context["same_venue"] = venue_items
        context["author_pks"] = [n.pk for n in authors]
        from .venues import JOURNAL_TYPES, venue_url

        context["journal_url"] = venue_url("journal", item.container_title) if item.container_title and item.type in JOURNAL_TYPES else ""
        context["publisher_url"] = venue_url("publisher", item.publisher) if item.publisher else ""
        return context


class EditorMixin:
    template_name = "reference_pages/editor.html"
    page_width = PageWidth.WIDE
    list_view_title = CATALOGUE_TITLE
    crud_views = CRUD_VIEWS

    #: Show the line of help under a field. Off for a team that knows the fields well.
    show_help_text = True
    #: Where the live citation sits: "footer" (a bar along the foot of the page) or "rail" (the side column).
    preview_position = "footer"
    # django-mvp's page wrapper leaves a 4rem margin under the content, which would hold the
    # footer bar off the bottom of the window once the page is scrolled to its end.
    page_class = "!mb-0"

    def editor_context(self, state, errors=None, item=None):
        return {
            "show_help_text": self.show_help_text,
            "preview_position": self.preview_position,
            "editor_state": state,
            "editor_errors": errors or {},
            "editor_config": layout.editor_config(),
            "styles": STYLES,
            "style": style_for(self.request.user),
            "item": item,
            "lookup_url": reverse("reference_pages:lookup"),
            "contributor_names": stored_names(),
            "common_types": [
                {"value": t, "label": dict(ItemType.choices)[t], "icon": kinds.icon(t), "variant": kinds.variant(t)}
                for t in layout.COMMON_TYPES
            ],
        }

    def handle_post(self, item=None):
        is_json = self.request.content_type == "application/json"
        raw = self.request.body.decode() if is_json else self.request.POST.get("state", "")
        state = state_from_post(raw if not is_json else json.dumps(json.loads(raw).get("state", {})))
        if state.get("citation_key_auto") or not (state.get("citation_key") or "").strip():
            state["citation_key"] = auto_key(state)
        errors = validate_state(state)
        if errors:
            if is_json:
                return JsonResponse({"ok": False, "errors": errors}, status=400)
            return None, state, errors
        saved = save_state(state, item)
        if is_json:
            return JsonResponse({"ok": True, "pk": saved.pk, "url": saved.get_absolute_url(), "title": saved.title})
        messages.success(self.request, _("Saved.") if item else _("Added to the catalogue."))
        return redirect(saved.get_absolute_url()), state, None


def stored_names() -> list[str]:
    from literature.models import Name

    seen = []
    for family, given in Name.objects.exclude(family="").values_list("family", "given").distinct().order_by("family")[:2000]:
        seen.append(f"{family}, {given}" if given else family)
    return sorted(set(seen))


def auto_key(state: dict) -> str:
    """FamilyYear, the way most reference managers mint a key: Vaswani2017."""
    first = next((c for c in state.get("contributors") or [] if c.get("role") == "author"), None) or next(iter(state.get("contributors") or []), None)
    word = ""
    if first:
        word = first.get("family") or first.get("literal") or ""
    if not word:
        word = next((w for w in (state.get("fields") or {}).get("title", "").split() if len(w) > 3), "ref")
    word = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode()
    word = re.sub(r"[^A-Za-z0-9]", "", word.title() if word.isupper() else word) or "ref"
    year = ((state.get("dates") or {}).get("issued") or {}).get("begin", "")[:4]
    return f"{word}{year}"


class ReferenceUpdateView(PermissionRequiredMixin, EditorMixin, MVPDetailView):
    model = Item
    permission_required = CHANGE_PERMISSION
    show_list_action = True
    show_detail_action = True
    page_title = _("Edit reference")

    def get_page_title(self):
        return _("Edit reference")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        state = getattr(self, "posted_state", None) or item_state(self.object)
        context.update(self.editor_context(state, getattr(self, "posted_errors", None), self.object))
        context["mode"] = "edit"
        context["cancel_url"] = self.object.get_absolute_url()
        context["delete_url"] = reverse("literature:item-delete", kwargs={"pk": self.object.pk}) if self.request.user.has_perm(DELETE_PERMISSION) else ""
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        result = self.handle_post(self.object)
        if isinstance(result, JsonResponse):
            return result
        response, self.posted_state, self.posted_errors = result
        if response is not None:
            return response
        return self.render_to_response(self.get_context_data(object=self.object))


class ReferenceCreateView(PermissionRequiredMixin, EditorMixin, MVPFormView):
    model = Item
    form_class = forms.Form
    permission_required = ADD_PERMISSION
    show_list_action = True
    page_title = _("Add a reference")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        item_type = self.request.GET.get("type", "")
        if item_type not in ItemType.values:
            item_type = ""
        state = getattr(self, "posted_state", None) or empty_state(item_type)
        if not getattr(self, "posted_state", None) and item_type:
            state["contributors"] = [{"id": None, "role": "author", "family": "", "given": "", "literal": "", "org": False, "non_dropping_particle": "", "dropping_particle": "", "suffix": ""}]
        context.update(self.editor_context(state, getattr(self, "posted_errors", None)))
        context["mode"] = "edit" if (item_type or getattr(self, "posted_state", None)) else "start"
        context["cancel_url"] = reverse("literature:item-list")
        return context

    def post(self, request, *args, **kwargs):
        result = self.handle_post(None)
        if isinstance(result, JsonResponse):
            return result
        response, self.posted_state, self.posted_errors = result
        if response is not None:
            return response
        return self.render_to_response(self.get_context_data())


class LookupView(PermissionRequiredMixin, View):
    """POST {"text": "..."} -> where it came from, its editor state and any likely duplicates."""

    permission_required = ADD_PERMISSION

    def post(self, request):
        try:
            payload = json.loads(request.body or "{}")
        except ValueError:
            payload = {}
        text = (payload.get("text") or "").strip()
        exclude = payload.get("exclude")
        if not text:
            return JsonResponse({"ok": False, "message": _("Paste something to look up.")}, status=400)
        try:
            source, csl = lookup.find(text)
        except lookup.LookupError_ as exc:
            return JsonResponse({"ok": False, "message": str(exc)}, status=200)
        from .state import csl_state

        try:
            state = csl_state(csl)
        except Exception as exc:  # noqa: BLE001 — a record the converter refuses
            return JsonResponse({"ok": False, "message": _("Found it, but couldn't read the record: %(e)s") % {"e": exc}})
        state["citation_key"] = auto_key(state)
        return JsonResponse({
            "ok": True,
            "source": source,
            "state": state,
            "duplicates": duplicates_of(state, exclude=exclude),
        })


class CitationStyleView(View):
    """Remember the citation style a signed-in reader last chose."""

    def post(self, request):
        style = request.POST.get("style") or json.loads(request.body or "{}").get("style")
        if style not in dict(STYLES):
            raise Http404
        if request.user.is_authenticated:
            request.user.preferences.change("citation", style=style)
            request.user.preferences.save()
        return JsonResponse({"ok": True})
