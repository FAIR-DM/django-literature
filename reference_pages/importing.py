"""The import pages, redesigned: a drop zone, then a preview that shows each reference itself.

The staging, the dry run and the confirmation are the catalogue's own views; only what the
pages show is new. Each previewed entry is read again through its format, so the preview can
show the reference (title, names, year, where it appeared) and flag one the catalogue already
holds, where the old table showed a citation key.
"""

from __future__ import annotations

import re

from django.db.models import Q

from literature.importers import get_format
from literature.importers.results import Outcome
from literature.models import Item
from literature.ui.staging import StagedUpload
from literature.ui.views import (
    IMPORT_FORMAT_SESSION_KEY,
    IMPORT_TOKEN_SESSION_KEY,
    ItemImportPreviewView,
    ItemImportView,
)

#: Where each format usually comes from, so the drop zone can say how to get the file.
EXPORT_HELP = [
    ("Zotero", "File → Export Library…, then BibTeX or RIS"),
    ("Mendeley", "Select references → File → Export…, then BibTeX"),
    ("EndNote", "File → Export…, Output style: RefMan (RIS)"),
    ("Google Scholar", "Settings → Bibliography manager → Show links to import into BibTeX"),
]


def summarise(csl: dict) -> dict:
    """What a person reads to recognise an entry: its title, names, year and where it appeared."""
    names = []
    for role in ("author", "editor"):
        for n in csl.get(role) or []:
            if isinstance(n, dict):
                names.append(n.get("family") or n.get("literal") or "")
        if names:
            break
    names = [n for n in names if n]
    if len(names) > 3:
        byline = ", ".join(names[:3]) + " et al."
    else:
        byline = ", ".join(names)
    year = ""
    issued = csl.get("issued") or {}
    parts = issued.get("date-parts") if isinstance(issued, dict) else None
    if parts and parts[0]:
        year = str(parts[0][0])
    elif isinstance(issued, dict) and issued.get("literal"):
        year = issued["literal"]
    return {
        "title": csl.get("title") or "",
        "byline": byline,
        "year": year,
        "container": csl.get("container-title") or csl.get("publisher") or "",
        "type": csl.get("type") or "",
        "doi": csl.get("DOI") or "",
    }


def matches_in_catalogue(summaries: list[dict]) -> dict[int, dict]:
    """Entries the catalogue already holds, by DOI or exact title. index -> {pk, title, url}."""
    dois = {s["doi"].lower(): i for i, s in enumerate(summaries) if s and s["doi"]}
    titles = {s["title"].strip().lower(): i for i, s in enumerate(summaries) if s and len(s["title"]) > 8}
    found = {}
    if dois:
        q = Q()
        for d in dois:
            q |= Q(item_identifiers__type="DOI", item_identifiers__value__iexact=d)
        for item in Item.objects.filter(q).prefetch_related("item_identifiers").distinct():
            doi = (item.doi or "").lower()
            if doi in dois:
                found[dois[doi]] = item
    if titles:
        q = Q()
        for t in titles:
            q |= Q(title__iexact=t)
        for item in Item.objects.filter(q):
            i = titles.get(item.title.strip().lower())
            if i is not None and i not in found:
                found[i] = item
    return {i: {"pk": it.pk, "title": it.title, "url": it.get_absolute_url()} for i, it in found.items()}


def read_entries(format_name: str, handle) -> list[dict | None]:
    """Every entry's summary, by position; None where the format can't read it."""
    fmt = get_format(format_name)()
    out = []
    try:
        entries = list(fmt.parse(handle))
    except Exception:  # noqa: BLE001 — the dry run reports the failure itself
        return out
    for raw in entries:
        try:
            out.append(summarise(fmt.to_csl_json(raw)))
        except Exception:  # noqa: BLE001
            out.append(None)
    return out


class ImportReportMixin:
    def rows(self, result, summaries):
        matches = matches_in_catalogue([s or {} for s in summaries]) if result.dry_run else {}
        rows = []
        for entry in result:
            s = summaries[entry.index] if entry.index < len(summaries) else None
            rows.append({
                "position": entry.index + 1,
                "outcome": entry.outcome.value,
                "outcome_label": entry.outcome.label,
                "handle": entry.handle,
                "reason": entry.reason,
                "summary": s,
                "match": matches.get(entry.index),
                "url": entry.item.get_absolute_url() if entry.item is not None and getattr(entry.item, "pk", None) else "",
            })
        return rows


class ImportStartView(ImportReportMixin, ItemImportView):
    template_name = "reference_pages/import_start.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["formats"] = list(context["form"].fields["format"].choices)
        context["export_help"] = EXPORT_HELP
        return context

    def form_valid(self, form):
        if not form.cleaned_data["skip_preview"]:
            return super().form_valid(form)
        # Imported in one step: the same list the preview shows, each linking to what was made.
        from django.shortcuts import render

        format_name = form.cleaned_data["format"]
        upload = form.cleaned_data["file"]
        self.discard_staging()
        result = get_format(format_name)().import_file(upload)
        upload.seek(0)
        summaries = read_entries(format_name, upload)
        context = self.get_context_data(form=form)
        rows = self.rows(result, summaries)
        context.update({
            "rows": rows,
            "format_label": str(get_format(format_name).label),
            "created": sum(1 for r in rows if r["outcome"] == Outcome.CREATED),
            "skipped": sum(1 for r in rows if r["outcome"] == Outcome.SKIPPED),
            "failed": sum(1 for r in rows if r["outcome"] == Outcome.FAILED),
        })
        return render(self.request, "reference_pages/import_report.html", context)


class ImportPreviewView(ImportReportMixin, ItemImportPreviewView):
    template_name = "reference_pages/import_preview.html"

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        context = response.context_data
        if context.get("nothing_staged"):
            return response
        token = request.session.get(IMPORT_TOKEN_SESSION_KEY)
        format_name = request.session.get(IMPORT_FORMAT_SESSION_KEY)
        staging = StagedUpload()
        handle = staging.open(token)
        with handle:
            summaries = read_entries(format_name, handle)
        report = context["report"]
        rows = self.rows(report.result, summaries)
        context["rows"] = rows
        context["format_label"] = str(get_format(format_name).label)
        context["duplicates"] = sum(1 for r in rows if r["match"])
        context["will_add"] = report.created
        return response
