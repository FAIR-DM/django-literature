"""Say what a line of text is, and split a paste into the lines to look up."""

import re
from dataclasses import dataclass, field, replace

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from literature.importers.normalizers import IdentifierNormalizer
from literature.validators import (
    normalize_doi,
    validate_doi,
    validate_isbn,
    validate_pmid,
)

ARXIV_ID = r"(\d{4}\.\d{4,5})(?:v\d+)?"
ARXIV_BARE_RE = re.compile(rf"^(?:arxiv:\s*)?{ARXIV_ID}$", re.IGNORECASE)
ARXIV_LINK_RE = re.compile(
    rf"^https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/{ARXIV_ID}(?:\.pdf)?$",
    re.IGNORECASE,
)
ISBN_BODY_RE = re.compile(r"^[0-9][0-9\- ]{8,16}[0-9Xx]$")
PUBMED_PREFIXED_RE = re.compile(r"^pmid:?\s*(\d{1,9})$", re.IGNORECASE)
PUBMED_BARE_RE = re.compile(r"^(\d{5,9})$")
URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
WWW_RE = re.compile(r"^www\.\S+$", re.IGNORECASE)
RIS_START_RE = re.compile(r"TY {2}-")

TRAILING_PUNCTUATION = ".,;"


@dataclass(frozen=True)
class Recognised:
    """One thing to look up.

    Attributes:
        kind: ``doi``, ``arxiv``, ``isbn``, ``pubmed``, ``url``, ``entry``, or an
            empty string for a line that is none of them.
        value: The identifier without its prefix or link, the address, the whole
            pasted entry, or the line as written when ``kind`` is empty.
        label: A short phrase naming what was found, such as ``DOI 10.1000/x``.
            Empty when ``kind`` is empty.
        typed: The line as it was written, trimmed, for showing back to the person.
            Not part of what makes two items the same.
    """

    kind: str
    value: str
    label: str
    typed: str = field(default="", compare=False)


def is_valid(validator, value: str) -> bool:
    """Return whether ``validator`` accepts ``value``.

    Args:
        validator: A validator that raises ``ValidationError``.
        value: The text to check.

    Returns:
        Whether the validator raised nothing.
    """
    try:
        validator(value)
    except ValidationError:
        return False
    return True


def doi(line: str) -> Recognised | None:
    """Return the DOI a line is, or ``None``.

    Args:
        line: One trimmed line.

    Returns:
        The ``doi`` item, or ``None``.
    """
    value = normalize_doi(line)
    if not is_valid(validate_doi, value):
        return None
    return Recognised("doi", value, f"DOI {value}")


def arxiv(line: str) -> Recognised | None:
    """Return the arXiv id a line is, or ``None``.

    Args:
        line: One trimmed line.

    Returns:
        The ``arxiv`` item, or ``None``.
    """
    match = ARXIV_BARE_RE.match(line) or ARXIV_LINK_RE.match(line)
    if match is None:
        return None
    return Recognised("arxiv", match.group(1), f"arXiv {match.group(1)}")


def isbn(line: str) -> Recognised | None:
    """Return the ISBN a line is, or ``None``.

    Args:
        line: One trimmed line.

    Returns:
        The ``isbn`` item, or ``None`` when it is not one or its check digit fails.
    """
    body = IdentifierNormalizer.normalize_isbn(line)
    if not ISBN_BODY_RE.match(body) or not is_valid(validate_isbn, body):
        return None
    digits = re.sub(r"[- ]", "", body).upper()
    return Recognised(
        "isbn", digits, _("ISBN {digits}, from Open Library").format(digits=digits)
    )


def pubmed(line: str) -> Recognised | None:
    """Return the PubMed id a line is, or ``None``.

    Args:
        line: One trimmed line.

    Returns:
        The ``pubmed`` item, or ``None``.
    """
    match = PUBMED_PREFIXED_RE.match(line) or PUBMED_BARE_RE.match(line)
    if match is None or not is_valid(validate_pmid, match.group(1)):
        return None
    return Recognised("pubmed", match.group(1), f"PubMed {match.group(1)}")


def url(line: str) -> Recognised | None:
    """Return the web address a line is, or ``None``.

    Args:
        line: One trimmed line.

    Returns:
        The ``url`` item, with ``https://`` added to a ``www.`` address, or ``None``.
    """
    if URL_RE.match(line):
        return Recognised("url", line, line)
    if WWW_RE.match(line):
        return Recognised("url", f"https://{line}", f"https://{line}")
    return None


def recognise(line: str) -> Recognised:
    """Say what one line is.

    The first of DOI, arXiv id, ISBN, PubMed id and web address to match wins. A
    doi.org address is a DOI and an arxiv.org address an arXiv id. A number that
    fails its check digit, or is too short to be a PubMed id, is none of them.

    Args:
        line: One line of text, as typed or pasted.

    Returns:
        What the line is. ``kind`` is empty when it is not something to look up.
    """
    text = line.strip().rstrip(TRAILING_PUNCTUATION).strip()
    for read in (doi, arxiv, isbn, pubmed, url):
        found = read(text)
        if found is not None:
            return found
    return Recognised("", line.strip(), "")


def is_entry(text: str) -> bool:
    """Return whether ``text`` starts like a BibTeX or RIS entry.

    Args:
        text: A paste with its outer whitespace removed.

    Returns:
        Whether it starts with ``@`` or ``TY  -``.
    """
    return text.startswith("@") or RIS_START_RE.match(text) is not None


def entry_label(text: str) -> str:
    """Name the format of a pasted entry.

    Args:
        text: A paste with its outer whitespace removed, for which
            :func:`is_entry` is true.

    Returns:
        ``BibTeX entry`` for a paste that starts with ``@``, else ``RIS entry``.
    """
    return _("BibTeX entry") if text.startswith("@") else _("RIS entry")


def split_paste(text: str) -> list[Recognised]:
    """Split a paste into the items to look up.

    A paste that starts with ``@`` (BibTeX) or ``TY  -`` (RIS) is one ``entry``
    item for the whole paste. Anything else is one item per non-blank line, in
    order, with a line that repeats an earlier one's kind and value left out.

    Args:
        text: The pasted text.

    Returns:
        The items, in the order they were written.
    """
    stripped = text.strip()
    if is_entry(stripped):
        return [Recognised("entry", stripped, entry_label(stripped), stripped)]
    items: list[Recognised] = []
    seen: set[Recognised] = set()
    for line in stripped.splitlines():
        if line.strip():
            item = recognise(line)
            if item not in seen:
                seen.add(item)
                items.append(replace(item, typed=line.strip()))
    return items
