"""Finding the references the catalogue already holds (FS-011, #221).

An entry is held already when a stored reference has the same DOI, or the same title
written the same way. Nothing is merged: a caller shows the stored reference beside the
entry and lets a person decide. Looser matching (a title with a typo, an
authors-and-year
guess) is not attempted (#214).

The import contract itself compares nothing (ADR 0038): the import pages and the add
page call this, so one definition of "already held" serves both.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from django.db.models import Q
from django.db.models.functions import Lower, Trim

from literature.choices import IdentifierType
from literature.importers.normalizers import IdentifierNormalizer
from literature.models import Item, ItemIdentifier

#: A title shorter than this names no single reference ("Preface", "Introduction"), so
#: it is never matched on.
MIN_TITLE_LENGTH = 9


def doi_key(entry: Mapping[str, Any]) -> str:
    """Return the entry's DOI as the catalogue stores one, lower-cased.

    Args:
        entry: The entry as CSL JSON.

    Returns:
        The DOI, or an empty string when the entry has none.
    """
    return IdentifierNormalizer.normalize_doi(str(entry.get("DOI") or "")).lower()


def title_key(entry: Mapping[str, Any]) -> str:
    """Return the entry's title trimmed and lower-cased.

    Args:
        entry: The entry as CSL JSON.

    Returns:
        The title, or an empty string when it is too short to match on.
    """
    title = str(entry.get("title") or "").strip().lower()
    return title if len(title) >= MIN_TITLE_LENGTH else ""


def find_duplicates(
    entries: Sequence[Mapping[str, Any] | None],
) -> dict[int, Item]:
    """Find, for each entry, the stored reference that holds the same DOI or title.

    A DOI is compared as the catalogue stores one (without its resolver address or
    ``doi:`` label), ignoring case. A title is compared whole, ignoring case and the
    space around it. When both match different references the DOI wins; among several
    references matching the same way, the earliest stored is named. Two queries answer
    any number of entries.

    Args:
        entries: Each entry as CSL JSON, in file order; ``None`` for one a format could
            not read.

    Returns:
        The stored ``Item`` for each entry that has one, by the entry's position in
        ``entries``. An entry with no match has no key.
    """
    dois = {
        i: key for i, entry in enumerate(entries) if entry and (key := doi_key(entry))
    }
    titles = {
        i: key for i, entry in enumerate(entries) if entry and (key := title_key(entry))
    }

    by_doi: dict[str, Item] = {}
    if dois:
        stored = (
            ItemIdentifier.objects.annotate(key=Lower("value"))
            .filter(type=IdentifierType.DOI, key__in=set(dois.values()))
            .select_related("item")
            .order_by("-item_id")
        )
        # Latest first, so the earliest stored reference is the one left in the map.
        by_doi = {identifier.key: identifier.item for identifier in stored}

    by_title: dict[str, Item] = {}
    if titles:
        stored_items = (
            Item.objects.annotate(key=Lower(Trim("title")))
            .filter(Q(key__in=set(titles.values())))
            .order_by("-pk")
        )
        by_title = {item.key: item for item in stored_items}

    found: dict[int, Item] = {}
    for position in range(len(entries)):
        match = by_doi.get(dois.get(position, "")) or by_title.get(
            titles.get(position, "")
        )
        if match is not None:
            found[position] = match
    return found
