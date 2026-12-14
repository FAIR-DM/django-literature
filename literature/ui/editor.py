"""One reference as the editor holds it, and back again.

The editor page keeps the whole reference in one client-side value, the *state*, and
posts it back as one JSON value. :class:`EditorState` reads a state from a stored
reference or a posted value, checks it, and writes it in one transaction. The state is a
plain dict::

    {
      "type": "article-journal",
      "citation_key": "Vaswani2017",
      "citation_key_auto": True,
      "fields": {"title": "...", "container_title": "...", ...every scalar field},
      "contributors": [{"id": 12, "role": "author", "family": "", "given": "",
                        "literal": "", "org": False, "non_dropping_particle": "",
                        "dropping_particle": "", "suffix": ""}],
      "identifiers": [{"type": "DOI", "value": "10.1/x"}],
      "dates": {"issued": {"begin": "2017-12", "end": "", "text": ""}},
    }

Problems come back keyed by the paths the page draws them at: ``type``,
``citation_key``, ``fields.title``, ``contributors.2.family``, ``identifiers.0.value``,
``dates.issued.begin``.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.forms import modelform_factory
from django.utils.translation import gettext_lazy as _
from partial_dates import PartialDate

from literature.choices import DateType, IdentifierType, NameRole
from literature.models import Item
from literature.validators import normalize_doi, validate_identifier

State = dict[str, Any]


class EditorState:
    """Reads, checks and writes the state the reference editor holds."""

    #: The columns of ``Item`` the editor sets as plain text, besides the type and key.
    SCALAR_FIELDS: tuple[str, ...] = tuple(
        field.name
        for field in Item._meta.get_fields()
        if getattr(field, "concrete", False)
        and not field.is_relation
        and field.name
        not in {
            "id",
            "type",
            "citation_key",
            "categories",
            "custom",
            "created",
            "modified",
        }
    )

    #: The text parts of a name, in the order they are compared and written.
    NAME_TEXT = (
        "family",
        "given",
        "literal",
        "non_dropping_particle",
        "dropping_particle",
        "suffix",
    )

    @classmethod
    def empty(cls, item_type: str = "") -> State:
        """Return the state of a reference nothing has been written into yet.

        Args:
            item_type: The reference type to start with, or an empty string.

        Returns:
            The state, with the citation key left to be made automatically.
        """
        return {
            "type": item_type,
            "citation_key": "",
            "citation_key_auto": True,
            "fields": dict.fromkeys(cls.SCALAR_FIELDS, ""),
            "contributors": [],
            "identifiers": [],
            "dates": {},
        }

    @classmethod
    def from_item(cls, item: Item) -> State:
        """Return the state of a stored reference.

        Args:
            item: A saved reference.

        Returns:
            The state. Contributors come authors first, then editors, then the other
            roles in the order the roles are listed, each role in its credited order.
        """
        state = cls.empty(item.type)
        state["citation_key"] = item.citation_key
        state["citation_key_auto"] = False
        for name in cls.SCALAR_FIELDS:
            state["fields"][name] = getattr(item, name) or ""
        rank = {role: position for position, role in enumerate(NameRole.values)}
        rank[NameRole.AUTHOR] = -2
        rank[NameRole.EDITOR] = -1
        links = item.item_names.select_related("name").order_by("role", "order")
        for link in sorted(links, key=lambda link: rank.get(link.role, len(rank))):
            row = {
                "id": link.name_id,
                "role": link.role,
                "org": bool(link.name.literal and not link.name.family),
            }
            for part in cls.NAME_TEXT:
                row[part] = getattr(link.name, part) or ""
            state["contributors"].append(row)
        for identifier in item.item_identifiers.all():
            state["identifiers"].append(
                {"type": identifier.type, "value": identifier.value}
            )
        for date in item.item_dates.all():
            state["dates"][date.date_type] = {
                "begin": date.begin.isoformat() if date.begin else "",
                "end": date.end.isoformat() if date.end else "",
                "text": date.literal or ("" if date.begin else date.raw),
            }
        return state

    @classmethod
    def from_post(cls, raw: str) -> State:
        """Read the value the editor posted, tolerating one a hand-made request sends.

        Args:
            raw: The posted JSON text.

        Returns:
            The state. A value that is not a JSON object reads as an empty state, any
            column the post leaves out is empty, and anything the editor does not hold
            is dropped. The citation key is made from the first contributor and the
            year when the person has not written one.
        """
        try:
            posted = json.loads(raw or "{}")
        except json.JSONDecodeError:
            posted = {}
        if not isinstance(posted, dict):
            posted = {}
        state = cls.empty()
        state.update({key: value for key, value in posted.items() if key in state})
        fields = posted.get("fields")
        state["fields"] = {
            **cls.empty()["fields"],
            **(fields if isinstance(fields, dict) else {}),
        }
        if state["citation_key_auto"] or not str(state["citation_key"]).strip():
            state["citation_key"] = cls.make_key(state)
        return state

    @classmethod
    def make_key(cls, state: State) -> str:
        """Make a citation key from the first author and the year: ``Vaswani2017``.

        Args:
            state: The state to name.

        Returns:
            The family name (or organisation name) of the first author, else of the
            first contributor, else the first long word of the title, followed by the
            year of the issued date.
        """
        rows = state.get("contributors") or []
        first = next((row for row in rows if row.get("role") == "author"), None)
        first = first or next(iter(rows), None)
        word = (first or {}).get("family") or (first or {}).get("literal") or ""
        if not word:
            title = (state.get("fields") or {}).get("title", "")
            word = next((part for part in title.split() if len(part) > 3), "ref")
        word = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode()
        word = re.sub(r"[^A-Za-z0-9]", "", word.title() if word.isupper() else word)
        year = ((state.get("dates") or {}).get("issued") or {}).get("begin", "")[:4]
        return f"{word or 'ref'}{year}"

    @classmethod
    def columns_form(cls, data: dict[str, Any]) -> forms.ModelForm:
        """Return a form over the reference's own columns, holding *data*.

        Text is left exactly as typed, so a save that changes nothing leaves an
        imported value with edge whitespace byte for byte as it was.

        Args:
            data: The type, the citation key and every column, by name.

        Returns:
            A bound ``ModelForm`` of ``Item``.
        """
        form_class = modelform_factory(
            Item, fields=["type", "citation_key", *cls.SCALAR_FIELDS]
        )
        form = form_class(data=data)
        for field in form.fields.values():
            if isinstance(field, forms.CharField):
                field.strip = False
        return form

    @classmethod
    def validate(cls, state: State) -> dict[str, str]:
        """Return every problem with the state.

        Args:
            state: The state to check.

        Returns:
            Each problem's message, keyed by the path the page draws it at. Empty
            when the state can be saved. Nothing is written.
        """
        errors = cls.column_errors(state)
        errors.update(cls.contributor_errors(state))
        errors.update(cls.identifier_errors(state))
        errors.update(cls.date_errors(state))
        return errors

    @classmethod
    def column_errors(cls, state: State) -> dict[str, str]:
        """Return the problems the model finds in the type, key and plain columns."""
        fields = state.get("fields") or {}
        data = {
            "type": state.get("type", ""),
            "citation_key": state.get("citation_key", ""),
            **{name: fields.get(name) or "" for name in cls.SCALAR_FIELDS},
        }
        form = cls.columns_form(data)
        errors = {}
        for name, messages in form.errors.items():
            own = name in ("type", "citation_key")
            errors[name if own else f"fields.{name}"] = " ".join(messages)
        return errors

    @classmethod
    def contributor_errors(cls, state: State) -> dict[str, str]:
        """Return the rows with no name, or with a role the package does not know."""
        errors = {}
        for position, row in enumerate(state.get("contributors") or []):
            if row.get("org"):
                if not (row.get("literal") or "").strip():
                    errors[f"contributors.{position}.literal"] = str(
                        _("Enter the organisation's name, or remove this row.")
                    )
            elif not (row.get("family") or "").strip():
                errors[f"contributors.{position}.family"] = str(
                    _("Enter a family name, or remove this row.")
                )
            if row.get("role") not in NameRole.values:
                errors[f"contributors.{position}.role"] = str(_("Choose a role."))
        return errors

    @classmethod
    def identifier_kind(cls, kind: str) -> str:
        """Return *kind* spelled as the known identifier type it matches, else as typed."""
        kind = (kind or "").strip()
        return next(
            (known for known in IdentifierType.values if known.lower() == kind.lower()),
            kind,
        )

    @classmethod
    def identifier_errors(cls, state: State) -> dict[str, str]:
        """Return the identifiers with no type, a repeated type or a malformed value."""
        errors = {}
        seen = set()
        for position, row in enumerate(state.get("identifiers") or []):
            value = (row.get("value") or "").strip()
            kind = cls.identifier_kind(row.get("type"))
            if not value:
                continue
            path = f"identifiers.{position}"
            if not kind:
                errors[f"{path}.type"] = str(_("Choose the identifier type."))
            elif kind in seen:
                errors[f"{path}.type"] = str(
                    _("This reference already has a %(kind)s identifier.")
                    % {"kind": kind}
                )
            else:
                seen.add(kind)
                if kind == IdentifierType.DOI:
                    value = normalize_doi(value)
                try:
                    validate_identifier(kind, value)
                except ValidationError as error:
                    errors[f"{path}.value"] = " ".join(error.messages)
        return errors

    @classmethod
    def parse_date(cls, text: str | None) -> PartialDate | None:
        """Read a year, a year and month, or a full date; ``None`` for an empty text.

        Raises:
            ValueError: The text is not a date.
        """
        text = (text or "").strip()
        return PartialDate.fromisoformat(text) if text else None

    @classmethod
    def date_errors(cls, state: State) -> dict[str, str]:
        """Return the dates that cannot be read, run backwards or end without a start."""
        unreadable = str(
            _("Write the date as a year, a year and month, or a full date.")
        )
        errors = {}
        for slot, date in (state.get("dates") or {}).items():
            if slot not in DateType.values:
                continue
            path = f"dates.{slot}"
            try:
                begin = cls.parse_date(date.get("begin"))
            except (ValueError, TypeError):
                errors[f"{path}.begin"] = unreadable
                continue
            try:
                end = cls.parse_date(date.get("end"))
            except (ValueError, TypeError):
                errors[f"{path}.end"] = unreadable
                continue
            if end and not begin:
                errors[f"{path}.begin"] = str(_("An end date needs a start date."))
            elif begin and end and end.start < begin.start:
                errors[f"{path}.end"] = str(_("The end date is before the start date."))
        return errors
