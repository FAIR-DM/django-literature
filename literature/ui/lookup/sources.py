"""One function per kind of line, each answering with a cleaned CSL record.

Not a public interface. Every request goes through :func:`fetch.fetch`, to a
registry or to a page, and everything an outside record holds is untrusted data.
``csl_state`` later builds the editor's state from these records.
"""

import datetime
import io
import json
import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote

from literature.importers import get_format
from literature.importers.exceptions import SkipEntry, UnknownFormat
from literature.ui.lookup import fetch, reasons, recognise
from literature.ui.lookup.clean import clean_csl

CSL_ACCEPT = "application/vnd.citationstyles.csl+json"
JSON_ACCEPT = "application/json"
OPEN_LIBRARY = "https://openlibrary.org/api/books"
PUBMED = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
ARXIV_DOI_PREFIX = "10.48550/arXiv."
YEAR_RE = re.compile(r"\d{4}")
DEFINITE_MISSES = (reasons.NO_RECORD, reasons.NO_DATA)
PAGE_ACCEPT = "text/html,application/xhtml+xml"
PAGE_TYPES = ("text/html", "application/xhtml+xml")
CHARSET_RE = re.compile(r"charset=([\w.:-]+)", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d+")
MAX_PAGE_NAMES = 100
DOI_TAGS = ("citation_doi", "dc.identifier", "prism.doi")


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


def ask_registry(url: str, accept: str) -> fetch.Fetched:
    """Fetch an answer from a registry, a failure to open it being no answer.

    Args:
        url: The registry address.
        accept: The ``Accept`` header to send.

    Returns:
        The answer.

    Raises:
        fetch.FetchFailed: The registry did not answer; a transport failure that
            would read as an unopened page is reported as an unanswered request.
    """
    try:
        return fetch.fetch(url, accept)
    except fetch.FetchFailed as failure:
        if failure.reason is reasons.PAGE_UNOPENED:
            raise fetch.FetchFailed(fetch.NOT_ANSWERED) from failure
        raise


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
    answer = ask_registry(f"https://doi.org/{quote(value, safe='/')}", CSL_ACCEPT)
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
    answer = ask_registry(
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
    answer = ask_registry(f"{PUBMED}?db=pubmed&id={value}&retmode=json", JSON_ACCEPT)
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


class PageTags(HTMLParser):
    """The meta tags and the title of a page, read as the page is parsed.

    Attributes:
        meta: Each meta tag's content, in page order, by lower-cased name.
        title: The text of the page's first ``<title>``, trimmed.
    """

    def __init__(self):
        super().__init__()
        self.meta: dict[str, list[str]] = {}
        self.title = ""
        self.reading_title = False
        self.title_done = False

    def handle_starttag(self, tag, attrs):
        """Keep a meta tag's content and begin reading the first title."""
        given = dict(attrs)
        if tag == "meta":
            name = (given.get("name") or given.get("property") or "").lower()
            content = (given.get("content") or "").strip()
            if name and content:
                self.meta.setdefault(name, []).append(content)
        elif tag == "title" and not self.title_done:
            self.reading_title = True

    def handle_endtag(self, tag):
        """Stop reading the title at its end."""
        if tag == "title" and self.reading_title:
            self.reading_title = False
            self.title_done = True
            self.title = " ".join(self.title.split())

    def handle_data(self, data):
        """Add the text inside the title."""
        if self.reading_title:
            self.title += data

    def first(self, *names: str) -> str:
        """Return the first value held under any of ``names``.

        Args:
            *names: Lower-cased tag names, in order of preference.

        Returns:
            The value, or an empty string.
        """
        return next((self.meta[name][0] for name in names if self.meta.get(name)), "")

    def issued(self, *names: str) -> dict[str, list[list[int]]] | None:
        """Return the date held under any of ``names`` as CSL date parts.

        Args:
            *names: Lower-cased tag names, in order of preference.

        Returns:
            The date parts, or ``None`` when no tag holds a date with a year.
        """
        parts = [int(number) for number in NUMBER_RE.findall(self.first(*names))[:3]]
        return {"date-parts": [parts]} if parts and parts[0] > 999 else None

    def citation_record(self) -> dict[str, Any]:
        """Return the record the page's ``citation_*`` tags describe.

        Returns:
            The record, not yet cleaned.
        """
        record: dict[str, Any] = {
            "title": self.first("citation_title"),
            "author": [
                split_name(name)
                for name in self.meta.get("citation_author", [])[:MAX_PAGE_NAMES]
            ],
            "container-title": self.first(
                "citation_journal_title",
                "citation_conference_title",
                "citation_book_title",
            ),
            "publisher": self.first(
                "citation_publisher",
                "citation_technical_report_institution",
                "citation_dissertation_institution",
            ),
            "volume": self.first("citation_volume"),
            "issue": self.first("citation_issue"),
            "abstract": self.first("citation_abstract", "description"),
            "ISBN": self.first("citation_isbn"),
            "issued": self.issued(
                "citation_publication_date", "citation_date", "citation_online_date"
            ),
        }
        first, last = self.first("citation_firstpage"), self.first("citation_lastpage")
        record["page"] = f"{first}-{last}" if first and last else first
        if self.first("citation_dissertation_institution"):
            record["type"] = "thesis"
        elif self.first("citation_technical_report_institution"):
            record["type"] = "report"
        elif self.first("citation_conference_title"):
            record["type"] = "paper-conference"
        elif self.first("citation_journal_title"):
            record["type"] = "article-journal"
        else:
            record["type"] = "webpage"
        return record

    def webpage_record(self) -> dict[str, Any]:
        """Return the record Open Graph tags, or failing those the title, describe.

        Returns:
            A ``webpage`` record, not yet cleaned.
        """
        author = self.first("author", "article:author")
        return {
            "type": "webpage",
            "title": self.first("og:title", "twitter:title") or self.title,
            "container-title": self.first("og:site_name"),
            "abstract": self.first("og:description", "description"),
            "author": [split_name(author)] if author and "/" not in author else [],
            "issued": self.issued("article:published_time", "date", "dc.date"),
        }


def decode(answer: fetch.Fetched) -> str:
    """Return a page's text in the character set its header names, or UTF-8.

    Args:
        answer: The page as fetched.

    Returns:
        The text, with anything undecodable replaced.
    """
    found = CHARSET_RE.search(answer.content_type)
    try:
        return answer.body.decode(found.group(1) if found else "utf-8", "replace")
    except LookupError:
        return answer.body.decode("utf-8", "replace")


def url(value: str) -> dict[str, Any]:
    """Read a web page's own description of itself.

    The page's ``citation_*`` tags are read first, then Open Graph tags, then the
    title. A tag naming a DOI hands the lookup to the DOI registry.

    Args:
        value: A web address.

    Returns:
        The cleaned record, with the address and the day it was read.

    Raises:
        fetch.FetchFailed: The page could not be reached.
        LookupFailed: The page could not be opened, is not HTML or has no title.
    """
    try:
        answer = fetch.fetch(value, PAGE_ACCEPT)
    except fetch.FetchFailed as failure:
        if failure.cause in (fetch.NOT_FOUND, fetch.NOT_ANSWERED):
            raise LookupFailed(reasons.PAGE_UNOPENED) from failure
        raise
    if answer.content_type.split(";")[0].strip().lower() not in PAGE_TYPES:
        raise LookupFailed(reasons.PAGE_UNOPENED)
    tags = PageTags()
    tags.feed(decode(answer))
    tags.close()
    for name in DOI_TAGS:
        found = recognise.doi(tags.first(name)) if tags.first(name) else None
        record = known_doi(found.value) if found else None
        if record is not None:
            record.setdefault("URL", answer.final_url)
            return record
    record = tags.citation_record() if tags.first("citation_title") else None
    record = record or tags.webpage_record()
    cleaned = clean_csl({key: item for key, item in record.items() if item}, "page")
    if not cleaned.get("title"):
        raise LookupFailed(reasons.NO_TITLE)
    today = datetime.date.today()
    cleaned["URL"] = answer.final_url
    cleaned["accessed"] = {"date-parts": [[today.year, today.month, today.day]]}
    return cleaned


def entry(text: str) -> list[dict[str, Any] | reasons.Reason]:
    """Read a pasted BibTeX or RIS entry, or several, with no outside request.

    The configured format named ``bibtex`` reads a paste that starts with ``@``,
    the one named ``ris`` any other.

    Args:
        text: The paste.

    Returns:
        One cleaned record per entry, in order. An entry that cannot be read is
        its reason in that place. Comments and header material are left out.

    Raises:
        LookupFailed: The site does not read the format, or nothing in the paste
            could be read.
    """
    name = "bibtex" if text.startswith("@") else "ris"
    try:
        reader = get_format(name)()
    except UnknownFormat as error:
        raise LookupFailed(reasons.FORMAT_UNREAD) from error
    found: list[dict[str, Any] | reasons.Reason] = []
    try:
        for raw in reader.parse(io.StringIO(text)):
            try:
                record = clean_csl(reader.to_csl_json(raw), name)
            except SkipEntry:
                continue
            except Exception:
                found.append(reasons.ENTRY_UNREADABLE)
                continue
            found.append(record if record.get("title") else reasons.ENTRY_UNREADABLE)
    except Exception as error:
        if not found:
            raise LookupFailed(reasons.ENTRY_UNREADABLE) from error
        found.append(reasons.ENTRY_UNREADABLE)
    if not found:
        raise LookupFailed(reasons.ENTRY_UNREADABLE)
    return found
