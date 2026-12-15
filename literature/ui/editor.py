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
from django.core.validators import MaxLengthValidator
from django.db import models, transaction
from django.forms import modelform_factory
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from partial_dates import PartialDate

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.converters import django_field_to_csl_key, from_csl_json
from literature.models import Item, ItemDate, ItemIdentifier, ItemName, Name
from literature.ui import kinds
from literature.ui.fieldgroups import (
    COMMON_TYPES,
    DATE_LABELS,
    GROUPS,
    IDENTIFIER_ORDER,
    OWN_PLACE,
    PRIMARY,
    TYPE_DATE_SLOTS,
    TYPE_GROUPS,
    FieldLabels,
)
from literature.validators import (
    IDENTIFIER_PATTERNS,
    normalize_doi,
    validate_identifier,
)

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

    #: The most contributors and identifiers one post may hold; each row costs a write.
    MAX_CONTRIBUTORS = 500
    MAX_IDENTIFIERS = 100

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
        place: dict[str, int] = {
            kind: position for position, kind in enumerate(IDENTIFIER_ORDER)
        }
        for identifier in sorted(
            item.item_identifiers.all(),
            key=lambda held: place.get(held.type, len(place)),
        ):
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
    def from_csl(cls, csl: dict[str, Any]) -> State:
        """Read a CSL JSON record into a state, with the package's own converter.

        The converter can only read a record by writing it, so the rows it writes are
        read back and rolled away in the same transaction: nothing is stored. Save
        signals of the models it writes (``Item``, ``Name`` and the link models) still
        fire for those rows, so a receiver of them sees records that never exist.

        Args:
            csl: One CSL JSON record.

        Returns:
            The state. No row points at a stored name record, and the citation key
            is left to be made automatically.

        Raises:
            ValidationError: The converter refuses the record, such as one with a
                type it does not know, or the record is not shaped as CSL JSON is.
        """
        record = {**csl}
        record.setdefault("id", record.get("citation-key") or "draft")
        try:
            with transaction.atomic():
                state = cls.from_item(from_csl_json(record))
                transaction.set_rollback(True)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise ValidationError(
                _("The record is not shaped as CSL JSON is.")
            ) from error
        for row in state["contributors"]:
            row["id"] = None
        state["citation_key_auto"] = True
        state["citation_key"] = cls.make_key(state)
        return state

    @classmethod
    def blank_contributor(cls, role: str = NameRole.AUTHOR) -> dict[str, Any]:
        """Return a contributor row with nothing written in it.

        Args:
            role: The role the row starts with.

        Returns:
            The row, as the state holds one.
        """
        return {
            "id": None,
            "role": role,
            "org": False,
            **dict.fromkeys(cls.NAME_TEXT, ""),
        }

    @classmethod
    def from_post(cls, raw: str) -> State:
        """Read the text the editor posted, tolerating one a hand-made request sends.

        Args:
            raw: The posted JSON text.

        Returns:
            The state :meth:`from_value` makes of it; text that is not JSON reads as
            an empty state.
        """
        try:
            return cls.from_value(json.loads(raw or "{}"))
        except (ValueError, RecursionError):
            return cls.from_value({})

    @classmethod
    def from_value(cls, posted: Any) -> State:
        """Read a posted value into a state of exactly the shape the editor holds.

        Args:
            posted: The value the editor posted, already parsed.

        Returns:
            The state. A value that is not an object reads as an empty state, any column
            the post leaves out is empty, and anything the editor does not hold is
            dropped. Every column is text, every row a dict of text, every contributor
            id a whole number or ``None``, and the two flags are ``True`` or ``False``.
            A part of the wrong shape (a number where text belongs, text the database
            cannot store) reads as empty and is listed under ``malformed``, which
            :meth:`validate` reports. The citation key is made from the first
            contributor and the year when the person has not written one.
        """
        if not isinstance(posted, dict):
            posted = {}
        problems: dict[str, str] = {}
        state = cls.empty()
        for name in ("type", "citation_key"):
            state[name] = cls.text(posted.get(name), name, problems)
        state["citation_key_auto"] = cls.flag(
            posted.get("citation_key_auto"), True, "citation_key_auto", problems
        )
        fields = cls.mapping(posted.get("fields"), "fields", problems)
        for name in cls.SCALAR_FIELDS:
            state["fields"][name] = cls.text(
                fields.get(name), f"fields.{name}", problems
            )
        for position, row in enumerate(
            cls.rows(posted.get("contributors"), "contributors", problems)
        ):
            path = f"contributors.{position}"
            row = cls.mapping(row, path, problems)
            state["contributors"].append(
                {
                    "id": cls.row_id(row.get("id")),
                    "org": cls.flag(row.get("org"), False, f"{path}.org", problems),
                    **{
                        part: cls.text(row.get(part), f"{path}.{part}", problems)
                        for part in ("role", *cls.NAME_TEXT)
                    },
                }
            )
        for position, row in enumerate(
            cls.rows(posted.get("identifiers"), "identifiers", problems)
        ):
            path = f"identifiers.{position}"
            row = cls.mapping(row, path, problems)
            state["identifiers"].append(
                {
                    part: cls.text(row.get(part), f"{path}.{part}", problems)
                    for part in ("type", "value")
                }
            )
        dates = cls.mapping(posted.get("dates"), "dates", problems)
        for slot in DateType.values:
            if slot in dates:
                date = cls.mapping(dates[slot], f"dates.{slot}", problems)
                state["dates"][slot] = {
                    part: cls.text(date.get(part), f"dates.{slot}.{part}", problems)
                    for part in ("begin", "end", "text")
                }
        if problems:
            state["malformed"] = problems
        if state["citation_key_auto"] or not state["citation_key"].strip():
            state["citation_key"] = cls.make_key(state)
        return state

    @classmethod
    def text(cls, value: Any, path: str, problems: dict[str, str]) -> str:
        """Read one posted value as text.

        Args:
            value: What was posted: text or nothing.
            path: Where the page draws a problem with it.
            problems: Collects the paths of values that cannot be read, with a message.

        Returns:
            The text, or an empty string for nothing, for a value of another kind
            (a number, a flag, a list) and for text the database cannot store: one
            holding a NUL character or a lone surrogate.
        """
        if value is None:
            return ""
        if not isinstance(value, str):
            problems[path] = str(_("This is not in the form the editor sends."))
            return ""
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            storable = False
        else:
            storable = "\0" not in value
        if storable:
            return value
        problems[path] = str(_("This contains a character that cannot be stored."))
        return ""

    @classmethod
    def flag(
        cls, value: Any, default: bool, path: str, problems: dict[str, str]
    ) -> bool:
        """Read one posted value as a yes or no.

        Args:
            value: What was posted: ``True``, ``False``, the text ``"true"``,
                ``"false"``, ``"1"`` or ``"0"``, or nothing.
            default: What nothing reads as.
            path: Where the page draws a problem with it.
            problems: Collects the paths of values of another kind, with a message.

        Returns:
            The flag, *default* for nothing or for a value of another kind.
        """
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.strip().lower() in ("true", "1"):
            return True
        if isinstance(value, str) and value.strip().lower() in ("false", "0"):
            return False
        problems[path] = str(_("This is not in the form the editor sends."))
        return default

    @classmethod
    def mapping(cls, value: Any, path: str, problems: dict[str, str]) -> dict:
        """Read one posted value as an object, reporting one of another kind.

        Args:
            value: What was posted: an object, or nothing.
            path: Where the page draws a problem with it.
            problems: Collects the paths of values of another kind, with a message.

        Returns:
            The object, or an empty one for nothing or for a value of another kind.
        """
        if isinstance(value, dict):
            return value
        if value is not None:
            problems[path] = str(_("This is not in the form the editor sends."))
        return {}

    @classmethod
    def rows(cls, value: Any, path: str, problems: dict[str, str]) -> list:
        """Read one posted value as a list, reporting one of another kind.

        Args:
            value: What was posted: a list, or nothing.
            path: Where the page draws a problem with it.
            problems: Collects the paths of values of another kind, with a message.

        Returns:
            The list, or an empty one for nothing or for a value of another kind.
        """
        if isinstance(value, list):
            return value
        if value is not None:
            problems[path] = str(_("This is not in the form the editor sends."))
        return []

    @classmethod
    def row_id(cls, value: Any) -> int | None:
        """Read a posted name record id: a whole number, else ``None``.

        Args:
            value: What was posted: a whole number or the digits of one.

        Returns:
            The id, or ``None`` for anything else.
        """
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, str) and value.isascii() and value.isdigit():
            try:
                return int(value)
            except ValueError:  # More digits than Python converts: no id of ours.
                return None
        return None

    @classmethod
    def make_key(cls, state: State) -> str:
        """Make a citation key from the first author and the year: ``Vaswani2017``.

        Args:
            state: The state to name.

        Returns:
            The family name (or organisation name) of the first author, else of the
            first contributor, else the first long word of the title, followed by the
            year of the issued date, cut short to fit the column the key is stored in.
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
        limit = cls.column_limit(Item, "citation_key")
        room = limit - len(year) if limit else None
        return f"{(word or 'ref')[:room]}{year}"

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
            when the state can be saved. Nothing is written. A state made by
            :meth:`from_value` is never of a shape that fails here with an exception.
        """
        errors = cls.column_errors(state)
        errors.update(cls.contributor_errors(state))
        errors.update(cls.identifier_errors(state))
        errors.update(cls.date_errors(state))
        errors.update(state.get("malformed") or {})
        return errors

    @classmethod
    def column_errors(cls, state: State) -> dict[str, str]:
        """Return the problems the model finds in the type, key and plain columns.

        Args:
            state: The state to check.

        Returns:
            Each problem's message, keyed by the column's path.
        """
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
            errors[name if own else f"fields.{name}"] = " ".join(map(str, messages))
        return errors

    @classmethod
    def contributor_errors(cls, state: State) -> dict[str, str]:
        """Return the rows with no name, a name too long to store or an unknown role.

        Args:
            state: The state to check.

        Returns:
            Each problem's message, keyed by the row's path and the part it concerns.
            A state with more rows than :attr:`MAX_CONTRIBUTORS` is refused whole, at
            ``contributors``, and its rows are not checked.
        """
        rows = state.get("contributors") or []
        if len(rows) > cls.MAX_CONTRIBUTORS:
            return {
                "contributors": str(
                    _("A reference can hold at most %(limit)d contributors.")
                    % {"limit": cls.MAX_CONTRIBUTORS}
                )
            }
        errors = {}
        for position, row in enumerate(rows):
            for part, value in cls.name_parts(row).items():
                problem = cls.length_problem(Name, part, value)
                if problem:
                    errors[f"contributors.{position}.{part}"] = problem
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
    def column_limit(cls, model: type[models.Model], column: str) -> int | None:
        """Return how many characters a text column of *model* holds, if it is limited.

        Args:
            model: The model that stores the value.
            column: The column's name.

        Returns:
            The column's ``max_length``, or ``None`` for a column with no limit.
        """
        return getattr(model._meta.get_field(column), "max_length", None)

    @classmethod
    def length_problem(cls, model: type[models.Model], column: str, value: str) -> str:
        """Return what the model says of a value too long for its column, else nothing.

        Args:
            model: The model that stores the value.
            column: The column's name.
            value: The text to store.

        Returns:
            The message, or an empty string when the value fits.
        """
        limit = cls.column_limit(model, column)
        if not limit:
            return ""
        try:
            MaxLengthValidator(limit)(value)
        except ValidationError as error:
            return " ".join(error.messages)
        return ""

    @classmethod
    def identifier_kind(cls, kind: str) -> str:
        """Return *kind* as the known identifier type it matches, else as typed.

        Args:
            kind: The identifier type as written.

        Returns:
            The known type spelled as the package spells it, else *kind* stripped.
        """
        kind = (kind or "").strip()
        return next(
            (known for known in IdentifierType.values if known.lower() == kind.lower()),
            kind,
        )

    @classmethod
    def identifier_errors(cls, state: State) -> dict[str, str]:
        """Return the identifiers with no type, a repeated type or a malformed value.

        Args:
            state: The state to check.

        Returns:
            Each problem's message, keyed by the row's path and ``type`` or ``value``.
            A state with more rows than :attr:`MAX_IDENTIFIERS` is refused whole, at
            ``identifiers``, and its rows are not checked.
        """
        rows = state.get("identifiers") or []
        if len(rows) > cls.MAX_IDENTIFIERS:
            return {
                "identifiers": str(
                    _("A reference can hold at most %(limit)d identifiers.")
                    % {"limit": cls.MAX_IDENTIFIERS}
                )
            }
        errors = {}
        seen = set()
        for position, row in enumerate(rows):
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
                for column, text in (("type", kind), ("value", value)):
                    problem = cls.length_problem(ItemIdentifier, column, text)
                    if problem:
                        errors[f"{path}.{column}"] = problem
                if f"{path}.type" in errors or f"{path}.value" in errors:
                    continue
                try:
                    validate_identifier(kind, value)
                except ValidationError as error:
                    errors[f"{path}.value"] = " ".join(error.messages)
        return errors

    @classmethod
    def parse_date(cls, text: str | None) -> PartialDate | None:
        """Read a year, a year and month, or a full date; ``None`` for an empty text.

        Args:
            text: What was typed.

        Returns:
            The date, or ``None`` when nothing was typed.

        Raises:
            ValueError: The text is not a date.
        """
        text = (text or "").strip()
        return PartialDate.fromisoformat(text) if text else None

    @classmethod
    def date_errors(cls, state: State) -> dict[str, str]:
        """Return the dates that cannot be read, run backwards or lack a start.

        Args:
            state: The state to check.

        Returns:
            Each problem's message, keyed by the slot and the end (``begin`` or
            ``end``) it concerns.
        """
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

    @classmethod
    def save(cls, state: State, item: Item | None = None) -> Item:
        """Write a state that :meth:`validate` accepted, all or nothing.

        A name record another reference also credits is never edited from here: the
        row gets a record of its own. A name nothing else credits is updated in place.
        A date slot the state does not name stays as it was, and a date held only as
        imported text keeps that text.

        Args:
            state: The state to write.
            item: The reference to update; a new one is created when it is ``None``.

        Returns:
            The saved reference.

        Raises:
            ValidationError: A part the model refuses; nothing is written.
        """
        with transaction.atomic():
            item = item or Item()
            item.type = state["type"]
            item.citation_key = state["citation_key"]
            fields = state.get("fields") or {}
            for name in cls.SCALAR_FIELDS:
                setattr(item, name, fields.get(name) or "")
            item.save()
            cls.save_contributors(state, item)
            cls.save_identifiers(state, item)
            cls.save_dates(state, item)
        return item

    @classmethod
    def name_parts(cls, row: dict[str, Any]) -> dict[str, str]:
        """Return the text a row stores: an organisation keeps its name alone.

        Args:
            row: A contributor row of the state.

        Returns:
            Each text part of a name, stripped; a person has no organisation name and
            an organisation has only that.
        """
        parts = {part: (row.get(part) or "").strip() for part in cls.NAME_TEXT}
        if row.get("org"):
            return {
                part: (value if part == "literal" else "")
                for part, value in parts.items()
            }
        return {**parts, "literal": ""}

    @classmethod
    def new_name(cls, parts: dict[str, str]) -> Name:
        """Create a name record of its own, even when an identical one is stored.

        Args:
            parts: The text parts of the name, as :meth:`name_parts` makes them.

        Returns:
            The saved name record.

        Raises:
            ValidationError: A part the model refuses.
        """
        name = Name(**parts)
        name.full_clean()
        name.save()
        return name

    @classmethod
    def save_contributors(cls, state: State, item: Item) -> None:
        """Replace the reference's credits with the state's rows, in credited order.

        Args:
            state: The state being saved.
            item: The saved reference whose credits are replaced.

        Raises:
            ValidationError: A name the model refuses.
        """
        held = {
            link.name_id: link.name for link in item.item_names.select_related("name")
        }
        item.item_names.all().delete()
        orders: dict[str, int] = {}
        credited: set[tuple[str, int]] = set()
        for row in state.get("contributors") or []:
            parts = cls.name_parts(row)
            name = held.get(row.get("id"))
            if name is not None and any(
                getattr(name, part) != value for part, value in parts.items()
            ):
                if ItemName.objects.filter(name=name).exists():
                    name = None
                else:
                    for part, value in parts.items():
                        setattr(name, part, value)
                    name.full_clean()
                    name.save()
            role = row["role"]
            if name is None or (role, name.pk) in credited:
                name = cls.new_name(parts)
            credited.add((role, name.pk))
            order = orders.get(role, 0)
            ItemName.objects.create(item=item, name=name, role=role, order=order)
            orders[role] = order + 1

    @classmethod
    def save_identifiers(cls, state: State, item: Item) -> None:
        """Replace the identifiers with the state's rows that hold a value.

        Args:
            state: The state being saved.
            item: The saved reference whose identifiers are replaced.
        """
        item.item_identifiers.all().delete()
        for row in state.get("identifiers") or []:
            value = (row.get("value") or "").strip()
            if not value:
                continue
            kind = cls.identifier_kind(row.get("type"))
            if kind == IdentifierType.DOI:
                value = normalize_doi(value)
            ItemIdentifier.objects.create(item=item, type=kind, value=value)

    @classmethod
    def save_dates(cls, state: State, item: Item) -> None:
        """Write the slots the state names, and leave every other slot alone.

        Args:
            state: The state being saved.
            item: The saved reference whose dates are written.
        """
        held = {date.date_type: date for date in item.item_dates.all()}
        for slot, date in (state.get("dates") or {}).items():
            if slot not in DateType.values:
                continue
            begin = cls.parse_date(date.get("begin"))
            end = cls.parse_date(date.get("end"))
            row = held.get(slot)
            if begin is None and end is None:
                if row is None:
                    continue
                if row.literal or row.raw or row.raw_date_parts:
                    row.begin = row.end = None
                    row.save()
                else:
                    row.delete()
                continue
            row = row or ItemDate(item=item, date_type=slot)
            row.begin, row.end = begin, end
            row.save()


class EditorConfig:
    """What the editor's script needs to lay out any type, as JSON-ready data."""

    @classmethod
    def build(cls) -> dict[str, Any]:
        """Return the editor's configuration.

        Every label here is translated for the active language. The wording the script
        adds around them comes from the page's template, never from here.

        Returns:
            A dict of plain strings, lists and dicts that ``json_script`` can draw.
        """
        return {
            "typeGroupsForSelect": cls.select_groups(),
            "fields": {
                name: {
                    "label": FieldLabels.label("", name),
                    "help": FieldLabels.help_text(name),
                }
                for name in EditorState.SCALAR_FIELDS
            },
            "typeLabels": {
                item_type: {
                    name: str(label)
                    for name, label in FieldLabels.TYPE_LABELS[item_type].items()
                }
                for item_type in FieldLabels.TYPE_LABELS
            },
            "typePlaceholders": {
                item_type: {name: str(text) for name, text in texts.items()}
                for item_type, texts in FieldLabels.TYPE_PLACEHOLDERS.items()
            },
            "primary": {
                item_type: [[list(cell) for cell in row] for row in rows]
                for item_type, rows in PRIMARY.items()
            },
            "typeGroups": {
                item_type: sorted(TYPE_GROUPS[item_type]) for item_type in TYPE_GROUPS
            },
            "groups": {group: list(names) for group, names in GROUPS.items()},
            "typeDates": {
                item_type: sorted(str(slot) for slot in slots)
                for item_type, slots in TYPE_DATE_SLOTS.items()
            },
            "typeRoles": {
                item_type: list(roles)
                for item_type, roles in FieldLabels.TYPE_ROLES.items()
            },
            "types": [
                {
                    "value": value,
                    "label": str(label),
                    "icon": kinds.icon(value),
                    "variant": kinds.variant(value),
                }
                for value, label in ItemType.choices
            ],
            "commonTypes": list(COMMON_TYPES),
            "roles": [
                {"value": value, "label": str(label)}
                for value, label in NameRole.choices
            ],
            "dates": [
                {"value": value, "label": str(DATE_LABELS.get(value, label))}
                for value, label in DateType.choices
            ],
            "identifierTypes": list(IDENTIFIER_ORDER),
            "identifierPatterns": dict(IDENTIFIER_PATTERNS),
            "cslKeys": {
                name: django_field_to_csl_key(name)
                for name in EditorState.SCALAR_FIELDS
            },
            "ownPlace": sorted(OWN_PLACE),
            "limits": cls.limits(),
            "lookup_split_url": reverse("literature:item-lookup-split"),
            "lookup_url": reverse("literature:item-lookup"),
            "refill_url": reverse("literature:item-lookup-refill"),
        }

    @classmethod
    def limits(cls) -> dict[str, Any]:
        """Return how many characters each text box takes, as the model's columns do.

        Returns:
            The limits of the columns, of a name's parts, of an identifier and of the
            citation key. A column with no limit is left out.
        """
        limit = EditorState.column_limit
        return {
            "fields": {
                name: limit(Item, name)
                for name in EditorState.SCALAR_FIELDS
                if limit(Item, name)
            },
            "name": {part: limit(Name, part) for part in EditorState.NAME_TEXT},
            "identifier": {
                column: limit(ItemIdentifier, column) for column in ("type", "value")
            },
            "citation_key": limit(Item, "citation_key"),
        }

    @classmethod
    def select_groups(cls) -> list[dict[str, Any]]:
        """Return the types for the type select, a group for each kind of work.

        Returns:
            A list of groups, each a label and the types of that kind, by label.
        """
        groups = []
        for family, details in kinds.FAMILIES.items():
            members = [
                {"value": value, "label": str(type_label)}
                for value, type_label in sorted(
                    ItemType.choices, key=lambda choice: str(choice[1])
                )
                if kinds.family(value) == family
            ]
            groups.append({"label": str(details[0]), "types": members})
        return groups


def csl_state(csl: dict[str, Any]) -> State:
    """Read a CSL JSON record into editor state, storing nothing.

    The name other code imports to fill the editor from a found record; the next
    feature's specification names it.

    Args:
        csl: One CSL JSON record.

    Returns:
        The state :meth:`EditorState.from_csl` reads.
    """
    return EditorState.from_csl(csl)
