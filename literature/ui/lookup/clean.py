"""Make a registry's record fit the catalogue.

It maps types to CSL types, keeps the stored variables and reduces markup to text.
"""

import html
import re
from functools import cache
from typing import Any
from urllib.parse import unquote

from django.utils.html import strip_tags

from literature.choices import DateType, IdentifierType, ItemType, NameRole
from literature.converters import django_field_to_csl_key

CROSSREF_TYPES = {
    "journal-article": "article-journal",
    "journal-issue": "periodical",
    "journal-volume": "periodical",
    "journal": "periodical",
    "book-chapter": "chapter",
    "book-part": "chapter",
    "book-section": "chapter",
    "book-track": "chapter",
    "proceedings-article": "paper-conference",
    "proceedings": "book",
    "proceedings-series": "periodical",
    "posted-content": "article",
    "monograph": "book",
    "edited-book": "book",
    "reference-book": "book",
    "book-series": "book",
    "book-set": "collection",
    "book": "book",
    "reference-entry": "entry-encyclopedia",
    "dissertation": "thesis",
    "report": "report",
    "report-component": "report",
    "report-series": "report",
    "dataset": "dataset",
    "standard": "standard",
    "standard-series": "standard",
    "peer-review": "review",
    "component": "document",
    "grant": "document",
    "other": "document",
}

NOT_STORED_FIELDS = frozenset(
    {"id", "citation_key", "categories", "custom", "created", "modified", "source"}
)
TEXT_KEYS = ("title", "abstract", "container-title")
#: The variables that hold a list of names.
NAME_KEYS = tuple(NameRole.values)

FIRST_ENTRY_KEYS = ("ISSN", "ISBN", "title", "container-title")
SPACES_RE = re.compile(r"\s+")
SECTION_TITLE_RE = re.compile(r"<jats:title>.*?</jats:title>", re.DOTALL)
PARAGRAPH_BREAK_RE = re.compile(r"</jats:p>\s*<jats:p[^>]*>")
DOI_LINK_RE = re.compile(r"^https?://(?:dx\.)?doi\.org/(?P<doi>.+)$", re.IGNORECASE)


@cache
def stored_keys() -> frozenset[str]:
    """Return the CSL variables the catalogue stores for a reference.

    Returns:
        The variable names: the scalar fields, the name roles, the dates, the
        identifiers and ``type``.
    """
    from literature.models import Item

    scalars = {
        django_field_to_csl_key(field.name)
        for field in Item._meta.get_fields()
        if hasattr(field, "attname") and field.name not in NOT_STORED_FIELDS
    }
    return frozenset(
        scalars
        | {role.value for role in NameRole}
        | {kind.value for kind in DateType}
        | {kind.value for kind in IdentifierType}
        | {"type"}
    )


def first_entry(value: Any) -> Any:
    """Return the first entry of a list, or ``value`` when it is not a list.

    Args:
        value: A list or a single value.

    Returns:
        The first entry, ``None`` for an empty list, or ``value`` itself.
    """
    if isinstance(value, list):
        return value[0] if value else None
    return value


def plain_text(value: Any) -> str | None:
    """Return ``value`` as text without markup, entities or runs of whitespace.

    A break between two JATS paragraphs stays, as a blank line.

    Args:
        value: The title, abstract or container title as the registry gave it.

    Returns:
        The text, or ``None`` when ``value`` is not text or holds nothing.
    """
    if not isinstance(value, str):
        return None
    paragraphs = PARAGRAPH_BREAK_RE.split(SECTION_TITLE_RE.sub("", value))
    cleaned = (
        SPACES_RE.sub(" ", html.unescape(strip_tags(paragraph))).strip()
        for paragraph in paragraphs
    )
    return "\n\n".join(paragraph for paragraph in cleaned if paragraph) or None


def repeats_doi_link(url: Any, doi: Any) -> bool:
    """Return whether ``url`` is only the resolver address of ``doi``.

    Args:
        url: The record's ``URL``.
        doi: The record's ``DOI``.

    Returns:
        Whether ``url`` is ``doi.org`` or ``dx.doi.org``, over ``http`` or ``https``,
        followed by the same DOI, compared ignoring letter case.
    """
    if not isinstance(url, str) or not isinstance(doi, str) or not doi:
        return False
    match = DOI_LINK_RE.match(url.strip())
    if match is None:
        return False
    return unquote(match.group("doi")).casefold() == doi.strip().casefold()


def csl_type(record_type: Any, source: str) -> str | None:
    """Return the catalogue's type for a record's ``type``.

    Crossref's own types are mapped for a Crossref record. A type the catalogue
    does not hold becomes ``document``.

    Args:
        record_type: The record's ``type``.
        source: The registry the record came from.

    Returns:
        The catalogue type, or ``None`` when the record has no usable type.
    """
    if not isinstance(record_type, str) or not record_type:
        return None
    if source.casefold() == "crossref":
        record_type = CROSSREF_TYPES.get(record_type, record_type)
    return record_type if record_type in ItemType.values else "document"


def literal_name(person: Any) -> Any:
    """Return an organisation a registry gives as ``{"name": ...}`` as a literal name.

    Args:
        person: One entry of a CSL name list.

    Returns:
        ``{"literal": name}`` for an entry that names an organisation and no person,
        else the entry.
    """
    if (
        isinstance(person, dict)
        and person.get("name")
        and not {"family", "given", "literal"} & set(person)
    ):
        return {"literal": person["name"]}
    return person


def clean_csl(record: dict[str, Any], source: str) -> dict[str, Any]:
    """Return a registry's record as a CSL item the catalogue can store.

    Only the variables the catalogue stores are kept, so counts, licences, funders,
    reference lists, links and registry bookkeeping are left out. Markup in the
    title, abstract and container title is reduced to plain text. A variable the
    catalogue holds once (ISSN, ISBN, title, container title) keeps its first entry.
    A ``URL`` that only repeats the DOI's resolver address is dropped, and a JATS
    abstract does not keep its section title.
    Names, dates and identifiers are kept as they came. The record given is not
    changed, and a record with unknown keys or no title does not raise.

    Args:
        record: The registry's record, as a flat CSL-style dict.
        source: The registry the record came from, such as ``"crossref"``. Crossref's
            own types (``journal-article``, ``book-chapter``, ...) are mapped to CSL
            types only for ``"crossref"``.

    Returns:
        The cleaned record.
    """
    keep = stored_keys()
    cleaned = {key: value for key, value in record.items() if key in keep}
    for key in FIRST_ENTRY_KEYS:
        if key in cleaned:
            cleaned[key] = first_entry(cleaned[key])
    for key in TEXT_KEYS:
        if key in cleaned:
            cleaned[key] = plain_text(cleaned[key])
    for key in NAME_KEYS:
        if isinstance(cleaned.get(key), list):
            cleaned[key] = [literal_name(person) for person in cleaned[key]]
    if "type" in cleaned:
        cleaned["type"] = csl_type(cleaned["type"], source)
    if repeats_doi_link(cleaned.get("URL"), cleaned.get("DOI")):
        del cleaned["URL"]
    return {key: value for key, value in cleaned.items() if value not in (None, "")}
