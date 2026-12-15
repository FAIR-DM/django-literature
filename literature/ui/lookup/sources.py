"""One function per kind of line, each answering with a cleaned CSL record.

Not a public interface. Every request goes through :func:`fetch.fetch`, to a
registry or to a page, and everything an outside record holds is untrusted data.
``csl_state`` later builds the editor's state from these records.
"""

import json
import re
from typing import Any
from urllib.parse import quote

from literature.ui.lookup import fetch, reasons
from literature.ui.lookup.clean import clean_csl

CSL_ACCEPT = "application/vnd.citationstyles.csl+json"
JSON_ACCEPT = "application/json"
OPEN_LIBRARY = "https://openlibrary.org/api/books"
PUBMED = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
ARXIV_DOI_PREFIX = "10.48550/arXiv."
YEAR_RE = re.compile(r"\d{4}")
DEFINITE_MISSES = (reasons.NO_RECORD, reasons.NO_DATA)


class LookupFailed(Exception):
    """A lookup that found nothing, for a reason the answer itself gave.

    Attributes:
        reason: The reason shown for it.
    """

    def __init__(self, reason: reasons.Reason):
        super().__init__(reason.code)
        self.reason = reason


def read_json(body: bytes) -> Any:
    """Read an answer as JSON.

    Args:
        body: The bytes of the answer.

    Returns:
        The decoded value.

    Raises:
        LookupFailed: The body is not JSON.
    """
    try:
        return json.loads(body)
    except ValueError as error:
        raise LookupFailed(reasons.NO_DATA) from error


def split_name(text: str) -> dict[str, str]:
    """Split a personal name into CSL's family and given parts.

    Args:
        text: ``Family, Given`` or ``Given Family``.

    Returns:
        The name as a CSL name object.
    """
    text = text.strip()
    if "," in text:
        family, given = (part.strip() for part in text.split(",", 1))
        return {"family": family, "given": given} if given else {"family": family}
    parts = text.split()
    if len(parts) < 2:
        return {"family": text}
    return {"family": parts[-1], "given": " ".join(parts[:-1])}


def year_of(text: str) -> dict[str, list[list[int]]] | None:
    """Return the year a date written in text holds, as CSL date parts.

    Args:
        text: A date such as ``July 31, 2009`` or ``1998 Mar``.

    Returns:
        ``{"date-parts": [[year]]}``, or ``None`` when no year is written.
    """
    found = YEAR_RE.search(text or "")
    return {"date-parts": [[int(found.group())]]} if found else None


def doi(value: str) -> dict[str, Any]:
    """Look a DOI up in the DOI registry.

    Args:
        value: A bare DOI.

    Returns:
        The cleaned record, always holding the DOI.

    Raises:
        fetch.FetchFailed: The registry did not answer or does not know the DOI.
        LookupFailed: The answer is not a record or has no title.
    """
    answer = fetch.fetch(f"https://doi.org/{quote(value, safe='/')}", CSL_ACCEPT)
    record = read_json(answer.body)
    if not isinstance(record, dict):
        raise LookupFailed(reasons.NO_DATA)
    cleaned = clean_csl(record, "crossref")
    if not cleaned.get("title"):
        raise LookupFailed(reasons.NO_DATA)
    cleaned.setdefault("DOI", value)
    return cleaned


def known_doi(value: str) -> dict[str, Any] | None:
    """Look a DOI up, treating a definite miss as no record.

    Args:
        value: A bare DOI.

    Returns:
        The record, or ``None`` when the registry has none or none with a title.

    Raises:
        fetch.FetchFailed: The registry did not answer, which is not a miss.
    """
    try:
        return doi(value)
    except (fetch.FetchFailed, LookupFailed) as failure:
        if failure.reason in DEFINITE_MISSES:
            return None
        raise


def arxiv(value: str) -> dict[str, Any]:
    """Look an arXiv id up through the DOI arXiv registers for it.

    Args:
        value: The arXiv id without a version.

    Returns:
        The cleaned record, with the arXiv abstract address as its URL.

    Raises:
        fetch.FetchFailed: The registry did not answer or does not know the id.
        LookupFailed: The answer is not a record or has no title.
    """
    record = doi(f"{ARXIV_DOI_PREFIX}{value}")
    record["URL"] = f"https://arxiv.org/abs/{value}"
    return record


def isbn(value: str) -> dict[str, Any]:
    """Look an ISBN up in Open Library.

    Args:
        value: The ISBN as digits, with no hyphens.

    Returns:
        A cleaned ``book`` record.

    Raises:
        fetch.FetchFailed: Open Library did not answer.
        LookupFailed: It holds no book for the ISBN, or answered with no data.
    """
    key = f"ISBN:{value}"
    answer = fetch.fetch(
        f"{OPEN_LIBRARY}?bibkeys={key}&format=json&jscmd=data", JSON_ACCEPT
    )
    held = read_json(answer.body)
    book = held.get(key) if isinstance(held, dict) else None
    if not isinstance(book, dict) or not book.get("title"):
        raise LookupFailed(reasons.NO_RECORD)
    title = str(book["title"]).replace(" :", ":")
    if book.get("subtitle"):
        title = f"{title}: {book['subtitle']}"
    record: dict[str, Any] = {"type": "book", "title": title, "ISBN": value}
    names = [
        split_name(author["name"])
        for author in book.get("authors") or []
        if isinstance(author, dict) and author.get("name")
    ]
    if names:
        record["author"] = names
    publishers = book.get("publishers") or []
    if publishers and isinstance(publishers[0], dict):
        record["publisher"] = publishers[0].get("name")
    places = book.get("publish_places") or []
    if places and isinstance(places[0], dict):
        record["publisher-place"] = places[0].get("name")
    issued = year_of(str(book.get("publish_date") or ""))
    if issued:
        record["issued"] = issued
    if book.get("number_of_pages"):
        record["number-of-pages"] = str(book["number_of_pages"])
    if book.get("url"):
        record["URL"] = book["url"]
    return clean_csl(record, "openlibrary")


def pubmed(value: str) -> dict[str, Any]:
    """Look a PubMed id up through NCBI's summary service.

    A summary that lists a DOI is answered by the DOI registry, and the record
    keeps the PubMed id. Otherwise the record comes from the summary itself.

    Args:
        value: The PubMed id as digits.

    Returns:
        The cleaned record, holding the PubMed id.

    Raises:
        fetch.FetchFailed: A service did not answer.
        LookupFailed: PubMed holds no record for the id, or answered with no data.
    """
    answer = fetch.fetch(f"{PUBMED}?db=pubmed&id={value}&retmode=json", JSON_ACCEPT)
    held = read_json(answer.body)
    summaries = held.get("result") if isinstance(held, dict) else None
    summary = summaries.get(value) if isinstance(summaries, dict) else None
    if not isinstance(summary, dict) or summary.get("error"):
        raise LookupFailed(reasons.NO_RECORD)
    listed = next(
        (
            str(item.get("value"))
            for item in summary.get("articleids") or []
            if isinstance(item, dict) and item.get("idtype") == "doi"
        ),
        "",
    )
    record = known_doi(listed) if listed else None
    if record is not None:
        record["PMID"] = value
        return record
    return summary_record(summary, value, listed)


def summary_record(summary: dict[str, Any], value: str, listed: str) -> dict[str, Any]:
    """Build a record from a PubMed summary.

    Args:
        summary: The summary for one PubMed id.
        value: The PubMed id.
        listed: The DOI the summary lists, or an empty string.

    Returns:
        The cleaned record.

    Raises:
        LookupFailed: The summary has no title.
    """
    record: dict[str, Any] = {
        "type": "article-journal",
        "title": str(summary.get("title") or "").rstrip("."),
        "container-title": summary.get("fulljournalname") or summary.get("source"),
        "container-title-short": summary.get("source"),
        "volume": summary.get("volume"),
        "issue": summary.get("issue"),
        "page": summary.get("pages"),
        "PMID": value,
        "DOI": listed,
    }
    issued = year_of(str(summary.get("pubdate") or ""))
    if issued:
        record["issued"] = issued
    names = []
    for author in summary.get("authors") or []:
        if isinstance(author, dict) and author.get("authtype") == "Author":
            parts = str(author.get("name", "")).strip().rsplit(" ", 1)
            if parts[0]:
                names.append(dict(zip(("family", "given"), parts, strict=False)))
    if names:
        record["author"] = names
    cleaned = clean_csl(record, "pubmed")
    if not cleaned.get("title"):
        raise LookupFailed(reasons.NO_DATA)
    return cleaned
