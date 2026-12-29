"""Finding the references the catalogue already holds (FS-003 US-7, #221).

An entry is held already when a stored reference has the same DOI, ISBN or PubMed id,
or the same title written the same way. Nothing is merged: a caller shows the stored
reference beside the entry and lets a person decide. Looser matching (a title with a
typo, an authors-and-year guess) is not attempted (#214).

The import contract itself compares nothing (ADR 0038): the import pages and the add
page call this, so one definition of "already held" serves both.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from django.db.models import Value
from django.db.models.functions import Length, Lower, Replace, Trim, Upper

from literature.choices import IdentifierType
from literature.importers.normalizers import IdentifierNormalizer
from literature.models import Item, ItemIdentifier

#: A title shorter than this names no single reference ("Preface", "Introduction"), so
#: it is never matched on.
MIN_TITLE_LENGTH = 9

#: What an entry is compared on, in the order its matches are listed.
DEFAULT_KINDS = ("doi", "isbn", "pubmed", "title")


def doi_key(entry: Mapping[str, Any]) -> str:
    """Return the entry's DOI as the catalogue stores one, lower-cased.

    Args:
        entry: The entry as CSL JSON.

    Returns:
        The DOI, or an empty string when the entry has none.
    """
    return IdentifierNormalizer.normalize_doi(str(entry.get("DOI") or "")).lower()


def title_key(entry: Mapping[str, Any]) -> str:
    """Return the entry's title trimmed and case-folded.

    Args:
        entry: The entry as CSL JSON.

    Returns:
        The title, or an empty string when it is too short to match on.
    """
    title = str(entry.get("title") or "").strip().casefold()
    return title if len(title) >= MIN_TITLE_LENGTH else ""


def isbn_key(entry: Mapping[str, Any]) -> str:
    """Return the entry's ISBN as digits and ``X`` only, upper-cased.

    Args:
        entry: The entry as CSL JSON.

    Returns:
        The ISBN without hyphens and spaces, or an empty string when it has none.
    """
    return "".join(
        char for char in str(entry.get("ISBN") or "").upper() if char.isalnum()
    )


def pubmed_key(entry: Mapping[str, Any]) -> str:
    """Return the entry's PubMed id trimmed.

    Args:
        entry: The entry as CSL JSON.

    Returns:
        The PubMed id, or an empty string when the entry has none.
    """
    return str(entry.get("PMID") or "").strip()


def held_by_identifier(type_: str, annotation, keys: set[str]) -> dict[str, list[Item]]:
    """Return the stored references holding an identifier of ``type_``.

    Args:
        type_: The ``IdentifierType`` value to compare.
        annotation: The expression that turns a stored value into its comparable form.
        keys: The comparable forms to find.

    Returns:
        The stored references by comparable form, earliest stored first.
    """
    stored = (
        ItemIdentifier.objects.annotate(key=annotation)
        .filter(type=type_, key__in=keys)
        .select_related("item")
        .order_by("item_id", "pk")
    )
    held: dict[str, list[Item]] = {}
    for identifier in stored:
        held.setdefault(identifier.key, []).append(identifier.item)
    return held


def held_by_title(keys: set[str]) -> dict[str, list[Item]]:
    """Return the stored references with one of the titles.

    A stored title is trimmed and case-folded here, the way an entry's title is, so a
    capital outside ASCII matches on every database: SQLite's ``LOWER()`` changes
    only the 26 ASCII letters. The database only narrows the candidates by length,
    since case-folding never makes a title shorter.

    Args:
        keys: The titles, trimmed and case-folded.

    Returns:
        The stored references by title, earliest stored first.
    """
    candidates = (
        Item.objects.annotate(length=Length(Trim("title")))
        .filter(length__lte=max(map(len, keys), default=0))
        .order_by("pk")
        .values_list("pk", "title")
    )
    pks: dict[str, list[int]] = {}
    for pk, title in candidates:
        key = title.strip().casefold()
        if key in keys:
            pks.setdefault(key, []).append(pk)
    items = Item.objects.in_bulk({pk for held in pks.values() for pk in held})
    return {key: [items[pk] for pk in held] for key, held in pks.items()}


def find_matches(
    entries: Sequence[Mapping[str, Any] | None],
    kinds: Sequence[str] = DEFAULT_KINDS,
) -> dict[int, list[Item]]:
    """Find, for each entry, every stored reference that holds the same identifier.

    A DOI is compared as the catalogue stores one (without its resolver address or
    ``doi:`` label), ignoring case. An ISBN is compared without hyphens and spaces, on
    both sides. A PubMed id is compared as it is. A title is compared whole, ignoring
    case and the space around it, and never when shorter than ``MIN_TITLE_LENGTH``.
    A fixed number of queries per kind answers any number of entries.

    Args:
        entries: Each entry as CSL JSON, in order; ``None`` for one that could not be
            read.
        kinds: Which of ``doi``, ``isbn``, ``pubmed`` and ``title`` to compare.

    Returns:
        The stored references for each entry that has any, by the entry's position in
        ``entries``: DOI matches first, then ISBN, PubMed id and title, each reference
        once and the earliest stored first within a kind. An entry with no match has
        no key.
    """
    spaceless = Replace(Replace("value", Value(" "), Value("")), Value("-"), Value(""))
    readers = {
        "doi": (
            doi_key,
            lambda keys: held_by_identifier(IdentifierType.DOI, Lower("value"), keys),
        ),
        "isbn": (
            isbn_key,
            lambda keys: held_by_identifier(
                IdentifierType.ISBN, Upper(spaceless), keys
            ),
        ),
        "pubmed": (
            pubmed_key,
            lambda keys: held_by_identifier(IdentifierType.PMID, Trim("value"), keys),
        ),
        "title": (title_key, held_by_title),
    }
    found: dict[int, list[Item]] = {}
    for kind in DEFAULT_KINDS:
        if kind not in kinds:
            continue
        key_of, hold = readers[kind]
        keys = {
            i: key
            for i, entry in enumerate(entries)
            if entry and (key := key_of(entry))
        }
        if not keys:
            continue
        held = hold(set(keys.values()))
        for position, key in keys.items():
            matches = found.setdefault(position, [])
            matches.extend(item for item in held.get(key, []) if item not in matches)
    return {position: matches for position, matches in found.items() if matches}


def find_duplicates(
    entries: Sequence[Mapping[str, Any] | None],
) -> dict[int, Item]:
    """Find, for each entry, the stored reference that holds the same DOI or title.

    Compares as :func:`find_matches` does, on DOI and title only. When both match
    different references the DOI wins; among several references matching the same
    way, the earliest stored is named. A fixed number of queries answers any number of
    entries.

    Args:
        entries: Each entry as CSL JSON, in file order; ``None`` for one a format could
            not read.

    Returns:
        The stored ``Item`` for each entry that has one, by the entry's position in
        ``entries``. An entry with no match has no key.
    """
    matches = find_matches(entries, kinds=("doi", "title"))
    return {position: items[0] for position, items in matches.items()}
