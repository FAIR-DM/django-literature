"""The import report: turning one ``ImportResult`` into what a page renders (FS-011, #103)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Any, cast

from literature.duplicates import find_duplicates
from literature.importers.base import BibFormat
from literature.importers.results import EntryResult, ImportResult, Outcome
from literature.models import Item

#: The most names an entry's byline spells out before it says "et al.".
BYLINE_NAMES = 3

#: Which format a file is suggested to be read as, by the end of its name. Only formats the
#: installation has configured are offered (``suggest_format``).
FORMAT_EXTENSIONS = {
    ".bib": "bibtex",
    ".bibtex": "bibtex",
    ".ris": "ris",
    ".enw": "ris",
}


def suggest_format(filename, available):
    """Suggest the format a file is written in from the end of its name.

    A suggestion only: the reader sees it and can change it before anything is read
    (ADR 0039). Nothing here looks inside the file.

    Args:
        filename: The file's name as the reader's device gives it.
        available: The names of the formats the installation has configured.

    Returns:
        The format's name, or ``None`` when the name says nothing or the suggested format
        is not configured.
    """
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    suggested = FORMAT_EXTENSIONS.get(suffix)
    return suggested if suggested in available else None


@dataclass(frozen=True)
class EntrySummary:
    """What a person reads to recognise one entry of a file.

    Attributes:
        title: The entry's title, or an empty string.
        byline: Up to three family names, then "et al.", or an empty string.
        year: The year, or the date as written when it has no year.
        container: Where it appeared: the journal or book title, else the publisher.
    """

    title: str
    byline: str
    year: str
    container: str


def summarise(csl: Mapping[str, Any]) -> EntrySummary:
    """Summarise one entry, given as CSL JSON, for the preview.

    Args:
        csl: The entry as a format's ``to_csl_json`` returns it.

    Returns:
        The summary; empty strings for what the entry does not carry.
    """
    names: list[str] = []
    for role in ("author", "editor"):
        names = [
            str(name.get("family") or name.get("literal") or "")
            for name in csl.get(role) or []
            if isinstance(name, dict)
        ]
        names = [name for name in names if name]
        if names:
            break
    byline = ", ".join(names[:BYLINE_NAMES])
    if len(names) > BYLINE_NAMES:
        byline += " et al."
    issued = csl.get("issued")
    year = ""
    if isinstance(issued, dict):
        parts = issued.get("date-parts")
        if parts and parts[0]:
            year = str(parts[0][0])
        else:
            year = str(issued.get("literal") or "")
    return EntrySummary(
        title=str(csl.get("title") or ""),
        byline=byline,
        year=year,
        container=str(csl.get("container-title") or csl.get("publisher") or ""),
    )


def read_entries(format_class: type[BibFormat], handle) -> list[dict[str, Any] | None]:
    """Read every entry of a file as CSL JSON, so the preview can show each reference.

    The import itself reports only outcomes, so the entries are read a second time
    through the same format.

    Args:
        format_class: The format to read the file with.
        handle: An open handle on the file.

    Returns:
        One CSL JSON dict per entry, in file order, ``None`` for an entry the format
        cannot read. Empty when the file cannot be read at all: the import reports that.
    """
    reader = format_class()
    entries: list[dict[str, Any] | None] = []
    try:
        for raw in reader.parse(handle):
            try:
                entries.append(reader.to_csl_json(raw))
            except Exception:
                entries.append(None)
    except Exception:
        return []
    return entries


def leaving_out(
    format_class: type[BibFormat], positions: Sequence[int], reason: str
) -> type[BibFormat]:
    """Return ``format_class`` set to skip the entries at ``positions`` and import the rest.

    Args:
        format_class: The format to import with.
        positions: Zero-based positions of the entries to leave out.
        reason: Why they were left out, as the report words it.

    Returns:
        A subclass whose import reports those entries skipped without storing them.
    """
    left_out = frozenset(positions)

    class LeavingOut(format_class):  # type: ignore[valid-type, misc]
        """The format, skipping the entries it was told to leave out."""

        def import_entry(self, raw, index, *, dry_run):
            """Skip an entry left out, import any other as the format does."""
            if index not in left_out:
                return super().import_entry(raw, index, dry_run=dry_run)
            try:
                handle = self.handle_for(raw)
            except Exception:
                handle = None
            return self.entry_skipped(index=index, handle=handle, reason=reason)

    return LeavingOut


@dataclass(frozen=True)
class ImportReportRow:
    """One rendered row of an import report.

    Attributes:
        position: The entry's place in the source file, counted from one —
            the report counts from one, the import contract counts from
            zero.
        outcome: Carried straight through from the ``EntryResult``.
        citation_key: The source's own handle for the entry, or ``None`` —
            never invented for an entry whose source carried none.
        reason: Why the entry failed, or what was recognised and set aside
            for one that was skipped, or ``None`` where neither applies.
        item_url: The created reference's own page, or ``None`` for an entry
            that created nothing.
        summary: What the entry says it is, or ``None`` when the report was built
            without the entries' contents.
        duplicate_of: The stored reference holding this entry's DOI or title, for an
            entry a preview would add; ``None`` otherwise.
    """

    position: int
    outcome: Outcome
    citation_key: str | None
    reason: str | None
    item_url: str | None
    summary: EntrySummary | None = None
    duplicate_of: Item | None = None


class ImportReport:
    """The front end's own rendering of one ``ImportResult``.

    Wraps the result and exposes ``rows`` in source order, plus the counts the
    result already carries. Given the entries' contents it shows each as the reference
    it describes and, for a preview, flags the ones the catalogue already holds.

    Args:
        result: The import run to render.
        entries: Each entry as CSL JSON, by position, as ``read_entries`` returns them.
        flag_duplicates: Look for the stored reference each entry the run would add
            already holds. For a preview only: after an import the stored reference
            would be the one just made.
    """

    def __init__(
        self,
        result: ImportResult,
        entries: Sequence[Mapping[str, Any] | None] = (),
        *,
        flag_duplicates: bool = False,
    ):
        self.result = result
        self.entries = entries
        self.flag_duplicates = flag_duplicates

    @cached_property
    def duplicates(self) -> dict[int, Item]:
        """The stored reference each flagged entry already holds, by entry index."""
        if not self.flag_duplicates:
            return {}
        added = {entry.index for entry in self.result.created}
        found = find_duplicates(self.entries)
        return {index: item for index, item in found.items() if index in added}

    @cached_property
    def rows(self) -> list[ImportReportRow]:
        """Every entry the source file held, as one row each, in source order."""
        return [self._row(entry) for entry in self.result]

    def _row(self, entry: EntryResult) -> ImportReportRow:
        """Build the report row for one entry result.

        Args:
            entry: The entry result to render.

        Returns:
            The row, with a link to the created reference when there is one.
        """
        content = self.entries[entry.index] if entry.index < len(self.entries) else None
        # The import contract leaves ``entry.item`` untyped; a created entry's item is always an Item.
        item_url = None
        if entry.item is not None:
            item_url = cast(Item, entry.item).get_absolute_url()
        return ImportReportRow(
            position=entry.index + 1,
            outcome=entry.outcome,
            citation_key=entry.handle,
            reason=entry.reason,
            item_url=item_url,
            summary=summarise(content) if content else None,
            duplicate_of=self.duplicates.get(entry.index),
        )

    @property
    def created(self) -> int:
        """How many entries created a reference."""
        return len(self.result.created)

    @property
    def skipped(self) -> int:
        """How many entries were recognised and set aside."""
        return len(self.result.skipped)

    @property
    def failed(self) -> int:
        """How many entries failed."""
        return len(self.result.failed)

    @property
    def total(self) -> int:
        """How many entries the source file held."""
        return len(self.result)

    @property
    def flagged(self) -> int:
        """How many entries the catalogue already holds, which the page offers to skip."""
        return len(self.duplicates)

    @property
    def flagged_positions(self) -> list[int]:
        """The zero-based positions of the flagged entries, which start out skipped."""
        return sorted(self.duplicates)

    @property
    def new(self) -> int:
        """How many entries a preview would add that the catalogue does not already hold."""
        return len(self.result.created) - self.flagged
