"""One reference as the editor holds it, and back again.

The editor is a single client-side state object (see static/reference_pages/editor.js):

    {
      "type": "article-journal",
      "citation_key": "Vaswani2017",
      "fields": {"title": "...", "container_title": "...", ...every scalar field},
      "contributors": [{"id": 12|null, "role": "author", "family": "", "given": "",
                        "literal": "", "org": false, "non_dropping_particle": "",
                        "dropping_particle": "", "suffix": ""}],
      "identifiers": [{"type": "DOI", "value": "10.1/x"}],
      "dates": {"issued": {"begin": "2017-12", "end": "", "text": ""}, ...},
    }

The page posts it back as one JSON value, and save_state() writes it in one transaction.
Errors come back keyed by the same paths the editor draws ("fields.title",
"contributors.2.family", "identifiers.0.value", "dates.issued.begin").
"""

from __future__ import annotations

import json

from django import forms
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.translation import gettext as _
from partial_dates import PartialDate

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature import converters
from literature.converters import from_csl_json
from literature.models import Item, ItemDate, ItemIdentifier, ItemName, Name
from literature.validators import normalize_doi, validate_identifier

NOT_SCALAR = {"id", "type", "citation_key", "categories", "custom", "created", "modified"}

SCALAR_FIELDS = [
    f.name
    for f in Item._meta.get_fields()
    if getattr(f, "concrete", False)
    and not f.is_relation
    and f.name not in NOT_SCALAR
]

NAME_TEXT = ("family", "given", "literal", "non_dropping_particle", "dropping_particle", "suffix")

KNOWN_IDENTIFIERS = list(IdentifierType.values)


class ItemFieldsForm(forms.ModelForm):
    """Validates the item's own columns, nothing else."""

    class Meta:
        model = Item
        fields = ["type", "citation_key", *SCALAR_FIELDS]


def empty_state(item_type: str = "") -> dict:
    """The state of a reference nobody has written anything into yet."""
    return {
        "type": item_type,
        "citation_key": "",
        "citation_key_auto": True,
        "fields": dict.fromkeys(SCALAR_FIELDS, ""),
        "contributors": [],
        "identifiers": [],
        "dates": {},
    }


def item_state(item: Item) -> dict:
    """The editor state of a stored reference."""
    state = empty_state(item.type)
    state["citation_key"] = item.citation_key
    state["citation_key_auto"] = False
    for name in SCALAR_FIELDS:
        state["fields"][name] = getattr(item, name) or ""
    for link in item.item_names.select_related("name").order_by("role", "order"):
        n = link.name
        row = {"id": n.pk, "role": link.role, "org": bool(n.literal and not n.family)}
        for part in NAME_TEXT:
            row[part] = getattr(n, part) or ""
        state["contributors"].append(row)
    # Authors first, then the order the roles are usually read in.
    role_rank = {role: i for i, role in enumerate(NameRole.values)}
    role_rank[NameRole.AUTHOR] = -2
    role_rank[NameRole.EDITOR] = -1
    state["contributors"].sort(key=lambda r: role_rank.get(r["role"], 99))
    for ident in item.item_identifiers.all():
        state["identifiers"].append({"type": ident.type, "value": ident.value})
    for d in item.item_dates.all():
        state["dates"][d.date_type] = {
            "begin": d.begin.isoformat() if d.begin else "",
            "end": d.end.isoformat() if d.end else "",
            "text": d.literal or (d.raw if not d.begin else ""),
        }
    return state


class Rollback(Exception):
    pass


def csl_state(csl: dict) -> dict:
    """Read a CSL JSON record into editor state with the package's own converter, storing nothing."""
    csl = dict(csl)
    csl.setdefault("id", csl.get("citation-key") or "draft")
    state = None
    try:
        with transaction.atomic():
            item = from_csl_json(csl)
            state = item_state(item)
            raise Rollback
    except Rollback:
        pass
    for row in state["contributors"]:
        row["id"] = None
    state["citation_key_auto"] = True
    state["citation_key"] = ""
    return state


def csl_field_keys() -> dict[str, str]:
    """Field name -> CSL JSON key, so the editor can build a CSL record for its preview."""
    return {name: getattr(converters, "_django_field_to_csl_key")(name) for name in SCALAR_FIELDS}


def parse_partial(value: str) -> PartialDate | None:
    value = (value or "").strip()
    if not value:
        return None
    return PartialDate.fromisoformat(value)


def name_changed(name: Name, row: dict) -> bool:
    return any((getattr(name, part) or "") != (row.get(part) or "").strip() for part in NAME_TEXT)


def validate_state(state: dict) -> dict[str, str]:
    """Every problem with the state, keyed by the path the editor draws it at."""
    errors: dict[str, str] = {}
    data = {"type": state.get("type", ""), "citation_key": state.get("citation_key", "")}
    data.update({k: (state.get("fields") or {}).get(k, "") or "" for k in SCALAR_FIELDS})
    form = ItemFieldsForm(data=data)
    if not form.is_valid():
        for field, messages in form.errors.items():
            path = field if field in ("type", "citation_key") else f"fields.{field}"
            errors[path] = " ".join(messages)

    for i, row in enumerate(state.get("contributors") or []):
        if row.get("org"):
            if not (row.get("literal") or "").strip():
                errors[f"contributors.{i}.literal"] = _("Enter the organisation's name, or remove this row.")
        elif not (row.get("family") or "").strip():
            errors[f"contributors.{i}.family"] = _("Enter a family name, or remove this row.")
        if row.get("role") not in NameRole.values:
            errors[f"contributors.{i}.role"] = _("Choose a role.")

    seen = {}
    for i, ident in enumerate(state.get("identifiers") or []):
        kind = (ident.get("type") or "").strip()
        value = (ident.get("value") or "").strip()
        if not value:
            continue
        known = next((k for k in KNOWN_IDENTIFIERS if k.lower() == kind.lower()), None)
        kind = known or kind
        if not kind:
            errors[f"identifiers.{i}.type"] = _("Say what kind of identifier this is.")
            continue
        if kind in seen:
            errors[f"identifiers.{i}.type"] = _("This reference already has a %(type)s.") % {"type": kind}
            continue
        seen[kind] = i
        if kind == "DOI":
            value = normalize_doi(value)
        try:
            validate_identifier(kind, value)
        except ValidationError as exc:
            errors[f"identifiers.{i}.value"] = " ".join(exc.messages)

    for slot, date in (state.get("dates") or {}).items():
        if slot not in DateType.values:
            continue
        try:
            begin = parse_partial(date.get("begin"))
        except (ValueError, TypeError):
            errors[f"dates.{slot}.begin"] = _("Write the date as a year, a year and month, or a full date.")
            continue
        try:
            end = parse_partial(date.get("end"))
        except (ValueError, TypeError):
            errors[f"dates.{slot}.end"] = _("Write the date as a year, a year and month, or a full date.")
            continue
        if end and not begin:
            errors[f"dates.{slot}.begin"] = _("An end date needs a start date.")
        elif begin and end and end.start < begin.start:
            errors[f"dates.{slot}.end"] = _("The end date is before the start date.")
    return errors


def save_state(state: dict, item: Item | None = None) -> Item:
    """Write a validated state, creating the item when none is given."""
    with transaction.atomic():
        item = item or Item()
        item.type = state["type"]
        item.citation_key = state["citation_key"].strip()
        for name in SCALAR_FIELDS:
            setattr(item, name, ((state.get("fields") or {}).get(name) or "").strip())
        item.save()

        # Contributors: a name record shared with another reference is never changed from
        # here; a row that edits one gets a record of its own.
        existing = {link.name_id: link.name for link in item.item_names.select_related("name")}
        item.item_names.all().delete()
        orders: dict[str, int] = {}
        used: set[tuple[str, int]] = set()
        for row in state.get("contributors") or []:
            row = {**row}
            if row.get("org"):
                for part in ("family", "given", "non_dropping_particle", "dropping_particle", "suffix"):
                    row[part] = ""
            else:
                row["literal"] = ""
            name = existing.get(row.get("id"))
            if name is not None and name_changed(name, row):
                shared = ItemName.objects.filter(name=name).exists()
                if shared:
                    name = None
                else:
                    for part in NAME_TEXT:
                        setattr(name, part, (row.get(part) or "").strip())
                    name.save()
            if name is None:
                name = Name.objects.create(**{p: (row.get(p) or "").strip() for p in NAME_TEXT})
            role = row["role"]
            if (role, name.pk) in used:
                name = Name.objects.create(**{p: (row.get(p) or "").strip() for p in NAME_TEXT})
            used.add((role, name.pk))
            ItemName.objects.create(item=item, name=name, role=role, order=orders.get(role, 0))
            orders[role] = orders.get(role, 0) + 1

        item.item_identifiers.all().delete()
        for ident in state.get("identifiers") or []:
            value = (ident.get("value") or "").strip()
            if not value:
                continue
            kind = (ident.get("type") or "").strip()
            kind = next((k for k in KNOWN_IDENTIFIERS if k.lower() == kind.lower()), kind)
            if kind == "DOI":
                value = normalize_doi(value)
            ItemIdentifier.objects.create(item=item, type=kind, value=value)

        kept = {}
        for d in item.item_dates.all():
            kept[d.date_type] = d
        for slot, date in (state.get("dates") or {}).items():
            if slot not in DateType.values:
                continue
            begin = parse_partial(date.get("begin"))
            end = parse_partial(date.get("end"))
            row = kept.pop(slot, None)
            if not begin and not end:
                text = (date.get("text") or "").strip()
                if row is not None and (row.literal or row.raw) and text:
                    continue  # imported text kept as it was
                if row is not None:
                    row.delete()
                continue
            row = row or ItemDate(item=item, date_type=slot)
            row.begin, row.end = begin, end
            row.save()
        for row in kept.values():
            # A slot the editor never drew stays as it was.
            pass
    return item


def state_from_post(raw: str) -> dict:
    """Parse the posted state, tolerating the shape a hand-made request might send."""
    try:
        state = json.loads(raw or "{}")
    except json.JSONDecodeError:
        state = {}
    if not isinstance(state, dict):
        state = {}
    base = empty_state()
    base.update({k: v for k, v in state.items() if k in base})
    base["fields"] = {**empty_state()["fields"], **(state.get("fields") or {})}
    return base


def type_choices() -> list[tuple[str, str]]:
    return list(ItemType.choices)


def role_choices() -> list[tuple[str, str]]:
    return list(NameRole.choices)


def date_choices() -> list[tuple[str, str]]:
    return list(DateType.choices)


def field_meta() -> dict[str, dict]:
    """Label, help and kind of every scalar field, for the editor to draw them by."""
    meta = {}
    for name in SCALAR_FIELDS:
        f = Item._meta.get_field(name)
        meta[name] = {
            "label": str(f.verbose_name)[:1].upper() + str(f.verbose_name)[1:],
            "help": str(f.help_text or ""),
            "long": isinstance(f, models.TextField),
        }
    return meta
