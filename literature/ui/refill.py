"""The differences between the form as it stands and what a registry holds.

Not a public interface beyond :func:`differences`. A check against a DOI lists
each value the registry's record holds that the form does not, so the person
chooses which to take; nothing is listed for a value the record lacks.
"""

from typing import Any

from django.utils.translation import gettext as _

from literature.choices import DateType, IdentifierType, ItemType
from literature.ui.contributors import ContributorGroups
from literature.ui.editor import State
from literature.ui.fieldgroups import DATE_LABELS, GROUPS, FieldLabels

Row = dict[str, Any]


class Differences:
    """The rows that set a form's state beside a found record's state.

    Args:
        form: The state the editor holds, unsaved changes included.
        found: The state read from the registry's record.
    """

    NAME_PARTS = (
        "given",
        "dropping_particle",
        "non_dropping_particle",
        "family",
        "suffix",
    )
    DATE_PARTS = ("begin", "end", "text")

    def __init__(self, form: State, found: State):
        self.form = form
        self.found = found

    def rows(self) -> list[Row]:
        """Return every difference.

        The type comes first, then fields, dates, identifiers and the contributors
        of each role.

        Returns:
            One row for each value the record holds and the form does not match.
        """
        return [
            *self.type_rows(),
            *self.field_rows(),
            *self.date_rows(),
            *self.identifier_rows(),
            *self.contributor_rows(),
        ]

    @staticmethod
    def trimmed(value: Any) -> str:
        """Return *value* as text with the whitespace around it removed.

        Args:
            value: A posted value.

        Returns:
            The trimmed text; an empty string for ``None``.
        """
        return str(value or "").strip()

    @staticmethod
    def row(**parts: Any) -> Row:
        """Return a row, ticked exactly when the form's value is empty.

        Args:
            **parts: The row's ``name``, ``label``, ``group``, ``kind``, ``current``,
                ``found``, ``value`` and ``empty``.

        Returns:
            The row, ticked exactly when the form's value is empty.
        """
        return {**parts, "ticked": parts["empty"]}

    def type_rows(self) -> list[Row]:
        """Return the row for the reference type, when it differs.

        Returns:
            Zero or one row.
        """
        found = self.trimmed(self.found.get("type"))
        current = self.trimmed(self.form.get("type"))
        if not found or found == current:
            return []
        labels = dict(ItemType.choices)
        return [
            self.row(
                name="type",
                label=_("Type"),
                group="core",
                kind="type",
                current=str(labels.get(current, current)),
                found=str(labels.get(found, found)),
                value=found,
                empty=not current,
            )
        ]

    def field_rows(self) -> list[Row]:
        """Return a row for each field the record holds that the form's differs from.

        Returns:
            The rows, in the order the state lists the fields.
        """
        item_type = self.form.get("type") or self.found.get("type") or ""
        groups = {name: group for group, names in GROUPS.items() for name in names}
        rows = []
        for name, value in self.found["fields"].items():
            found = self.trimmed(value)
            current = self.trimmed(self.form["fields"].get(name))
            if not found or found == current:
                continue
            rows.append(
                self.row(
                    name=name,
                    label=FieldLabels.label(item_type, name),
                    group=groups.get(name, "general"),
                    kind="field",
                    current=current,
                    found=found,
                    value=found,
                    empty=not current,
                )
            )
        return rows

    def date_parts(self, date: dict[str, Any] | None) -> dict[str, str]:
        """Return a date's parts as trimmed text.

        Args:
            date: The slot's state, or ``None`` for a slot the state lacks.

        Returns:
            The begin, end and text of the date.
        """
        date = date or {}
        return {part: self.trimmed(date.get(part)) for part in self.DATE_PARTS}

    @staticmethod
    def date_text(parts: dict[str, str]) -> str:
        """Return a date's parts as one line.

        Args:
            parts: The date's begin, end and text.

        Returns:
            The begin, with the end after a dash when there is one, else the text.
        """
        if parts["begin"] and parts["end"]:
            return f"{parts['begin']} \N{EN DASH} {parts['end']}"
        return parts["begin"] or parts["end"] or parts["text"]

    def date_rows(self) -> list[Row]:
        """Return a row for each date slot the record holds that differs.

        Returns:
            The rows, in the order the state lists the slots.
        """
        labels = dict(DateType.choices)
        rows = []
        for slot, date in self.found["dates"].items():
            found = self.date_parts(date)
            current = self.date_parts(self.form["dates"].get(slot))
            if not any(found.values()) or found == current:
                continue
            rows.append(
                self.row(
                    name=slot,
                    label=str(DATE_LABELS.get(slot) or labels.get(slot, slot)),
                    group="dates",
                    kind="date",
                    current=self.date_text(current),
                    found=self.date_text(found),
                    value=found,
                    empty=not any(current.values()),
                )
            )
        return rows

    def identifier_rows(self) -> list[Row]:
        """Return a row for each identifier type the record holds that differs.

        Returns:
            The rows, in the record's order.
        """
        labels = dict(IdentifierType.choices)
        held = {
            self.trimmed(row.get("type")): self.trimmed(row.get("value"))
            for row in self.form["identifiers"]
        }
        rows = []
        for row in self.found["identifiers"]:
            kind = self.trimmed(row.get("type"))
            found = self.trimmed(row.get("value"))
            current = held.get(kind, "")
            if kind == "DOI":
                same = found.lower() == current.lower()
            else:
                same = found == current
            if not found or same:
                continue
            rows.append(
                self.row(
                    name=kind,
                    label=str(labels.get(kind, kind)),
                    group="identifiers",
                    kind="identifier",
                    current=current,
                    found=found,
                    value=found,
                    empty=not current,
                )
            )
        return rows

    def names(self, contributors: list[dict[str, Any]], role: str) -> list[str]:
        """Return the names of a role, each as a reader says it.

        Args:
            contributors: The state's contributor rows.
            role: The role to read.

        Returns:
            One text for each row of the role that holds a name, in order.
        """
        said = []
        for row in contributors:
            if row.get("role") != role:
                continue
            if row.get("literal") and not row.get("family"):
                text = self.trimmed(row["literal"])
            else:
                text = " ".join(
                    part
                    for part in (self.trimmed(row.get(key)) for key in self.NAME_PARTS)
                    if part
                )
            if text:
                said.append(text)
        return said

    def contributor_rows(self) -> list[Row]:
        """Return a row for each role whose names in the record differ from the form's.

        Returns:
            The rows, in the order the roles first appear in the record. A row's
            ``value`` is the record's rows for the role, to replace the form's.
        """
        roles = list(dict.fromkeys(row["role"] for row in self.found["contributors"]))
        rows = []
        for role in roles:
            found = self.names(self.found["contributors"], role)
            current = self.names(self.form["contributors"], role)
            if not found or found == current:
                continue
            rows.append(
                self.row(
                    name=role,
                    label=str(ContributorGroups.role_label(role, len(found))),
                    group="contributors",
                    kind="contributors",
                    current=", ".join(current),
                    found=", ".join(found),
                    value=[
                        {**row, "id": None}
                        for row in self.found["contributors"]
                        if row["role"] == role
                    ],
                    empty=not current,
                )
            )
        return rows


def differences(form_state: State, found_state: State) -> list[Row]:
    """Return what the registry's record holds that the form does not match.

    Args:
        form_state: The state the editor holds, as ``EditorState.from_value`` reads it.
        found_state: The state read from the registry's record.

    Returns:
        One row for the type, each field, each date slot, each identifier type and
        each contributor role, only for a value the record holds and the form does
        not. A row has ``name``, ``label``, ``group``, ``kind``, ``current`` and
        ``found`` (text for the person), ``value`` (what to put in the form: text, a
        date's parts, or the rows of a role's list), ``empty`` and ``ticked``, true
        when the form's value is empty.
    """
    return Differences(form_state, found_state).rows()
