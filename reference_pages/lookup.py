"""Find a reference from what a person has in front of them.

A DOI (or a doi.org link), an arXiv id, an ISBN, a PubMed id, a web page, or a pasted BibTeX or
RIS entry. Every source is turned into CSL JSON, and the package's own converter reads that.

Sources, all free and keyless:
- DOI: doi.org content negotiation, which answers CSL JSON for Crossref, DataCite and mEDRA DOIs.
- arXiv: its DataCite DOI, 10.48550/arXiv.<id>.
- ISBN: the Open Library books API.
- PubMed: NCBI's esummary; through the DOI when it lists one.
- A web page: its Highwire Press citation_* tags, then Open Graph and <title>.
- BibTeX and RIS: the package's own formats.
"""

from __future__ import annotations

import datetime
import html
import io
import json
import re
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

from django.core.cache import cache

USER_AGENT = "django-literature (reference lookup; https://github.com/FAIR-DM/django-literature)"
TIMEOUT = 12

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.I)
ARXIV_RE = re.compile(r"(?:arxiv(?:\.org/(?:abs|pdf)/|:\s*))?(\d{4}\.\d{4,5})(?:v\d+)?", re.I)
ARXIV_STRICT_RE = re.compile(r"^(?:arxiv:\s*)?(\d{4}\.\d{4,5})(?:v\d+)?$", re.I)
PMID_RE = re.compile(r"^(?:pmid:?\s*)(\d{1,9})$|^(\d{5,9})$", re.I)
ISBN_RE = re.compile(r"^(?:isbn(?:-1[03])?:?\s*)?([0-9][0-9\- ]{8,16}[0-9Xx])$", re.I)


class LookupError_(Exception):
    """A lookup that found nothing, with a sentence for the person."""


def fetch(url: str, accept: str = "*/*") -> tuple[bytes, str]:
    req = Request(url, headers={"Accept": accept, "User-Agent": USER_AGENT})
    with urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 — fixed schemes below
        return resp.read(2_000_000), resp.geturl()


def isbn_ok(digits: str) -> bool:
    if len(digits) == 10:
        total = sum((10 - i) * (10 if c in "Xx" else int(c)) for i, c in enumerate(digits))
        return total % 11 == 0
    if len(digits) == 13 and digits.isdigit():
        total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(digits))
        return total % 10 == 0
    return False


def detect(text: str) -> tuple[str, str] | None:
    """Say what a line of text is: ("doi", "10.1/x"), ("isbn", ...), and so on."""
    text = text.strip().strip(".,;")
    if not text:
        return None
    if text.startswith("@"):
        return ("bibtex", text)
    if re.match(r"^TY\s{2}-", text):
        return ("ris", text)
    m = ARXIV_STRICT_RE.match(text) or (re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", text, re.I))
    if m:
        return ("arxiv", m.group(1))
    m = DOI_RE.search(text)
    if m:
        return ("doi", m.group(1).rstrip(".,;)"))
    m = re.match(r"^pmid:?\s*(\d{1,9})$", text, re.I)
    if m:
        return ("pmid", m.group(1))
    m = ISBN_RE.match(text)
    if m:
        digits = re.sub(r"[\- ]", "", m.group(1))
        if isbn_ok(digits):
            return ("isbn", digits)
    if re.match(r"^\d{1,9}$", text):
        return ("pmid", text)
    if re.match(r"^https?://", text, re.I):
        return ("url", text)
    if re.match(r"^www\.", text, re.I):
        return ("url", "https://" + text)
    return None


def split_input(text: str) -> list[str]:
    """One entry per line, but a pasted BibTeX or RIS block stays whole."""
    text = text.strip()
    if text.startswith("@"):
        parts = re.split(r"\n(?=@)", text)
        return [p.strip() for p in parts if p.strip()]
    if re.match(r"^TY\s{2}-", text):
        parts = re.split(r"(?<=ER  -)\s*\n", text)
        return [p.strip() for p in parts if p.strip()]
    return [line.strip() for line in text.splitlines() if line.strip()]


def by_doi(doi: str) -> dict:
    key = "refpages:doi:" + doi.lower()
    hit = cache.get(key)
    if hit:
        return hit
    try:
        body = fetch("https://doi.org/" + quote(doi, safe="/:;()"), "application/vnd.citationstyles.csl+json")[0]
    except HTTPError as exc:
        if exc.code == 404:
            raise LookupError_(f"No DOI {doi} is registered.") from exc
        raise LookupError_("The DOI service did not answer. Try again in a moment.") from exc
    except (URLError, TimeoutError) as exc:
        raise LookupError_("The DOI service could not be reached.") from exc
    try:
        csl = json.loads(body)
    except ValueError as exc:
        raise LookupError_(f"The DOI {doi} has no citation data.") from exc
    csl = clean_csl(csl)
    csl.setdefault("DOI", doi)
    cache.set(key, csl, 60 * 60 * 24)
    return csl


def clean_csl(csl: dict) -> dict:
    """Keep what a citation needs from a registry record, and tidy what registries get wrong."""
    drop = {
        "indexed", "reference-count", "license", "content-domain", "created", "deposited",
        "is-referenced-by-count", "reference", "relation", "link", "member", "prefix",
        "score", "subject", "update-policy", "funder", "assertion", "resource", "published",
        "published-print", "published-online", "journal-issue", "alternative-id",
        "content-created", "content-updated", "short-container-title", "references-count",
        "institution", "subtitle", "copyright", "update-to", "archive", "clinical-trial-number",
        "free-to-read", "original-title", "group-title", "categories",
    }
    out = {k: v for k, v in csl.items() if k not in drop}
    if csl.get("subtitle") and isinstance(csl["subtitle"], list) and csl["subtitle"][0]:
        out["title"] = f"{out.get('title', '').rstrip(':')}: {csl['subtitle'][0]}"
    for key in ("title", "container-title", "publisher", "abstract"):
        value = out.get(key)
        if isinstance(value, list):
            value = value[0] if value else ""
        if isinstance(value, str):
            value = re.sub(r"<[^>]+>", "", value) if key != "abstract" else strip_jats(value)
            value = html.unescape(re.sub(r"\s+", " ", value)).strip()
        if value:
            out[key] = value
        else:
            out.pop(key, None)
    sct = csl.get("short-container-title")
    if isinstance(sct, list) and sct and "container-title-short" not in out:
        out["container-title-short"] = sct[0]
    if isinstance(out.get("ISSN"), list):
        out["ISSN"] = out["ISSN"][0] if out["ISSN"] else None
    if isinstance(out.get("ISBN"), list):
        out["ISBN"] = out["ISBN"][0] if out["ISBN"] else None
    for k in ("ISSN", "ISBN"):
        if not out.get(k):
            out.pop(k, None)
    for role in ("author", "editor", "translator", "container-author"):
        names = out.get(role)
        if isinstance(names, list):
            out[role] = [
                {k: v for k, v in n.items() if k in ("family", "given", "literal", "suffix", "non-dropping-particle", "dropping-particle")}
                or {"literal": n.get("name", "")}
                for n in names
                if isinstance(n, dict)
            ]
            for n in out[role]:
                if "name" in n:
                    n.pop("name")
    if out.get("type") in ("journal-article",):
        out["type"] = "article-journal"
    if out.get("type") == "posted-content":
        out["type"] = "article"
    if out.get("type") == "proceedings-article":
        out["type"] = "paper-conference"
    if out.get("type") == "book-chapter":
        out["type"] = "chapter"
    if out.get("URL", "").startswith("https://dx.doi.org/") or out.get("URL", "").startswith("http://dx.doi.org/"):
        out.pop("URL")
    out.pop("id", None)
    out.pop("source", None)
    out.pop("citation-key", None)
    return out


def strip_jats(text: str) -> str:
    text = re.sub(r"<jats:title>.*?</jats:title>", "", text, flags=re.S)
    text = re.sub(r"</jats:p>\s*<jats:p>", "\n\n", text)
    return re.sub(r"<[^>]+>", "", text)


def by_isbn(isbn: str) -> dict:
    key = "refpages:isbn:" + isbn
    hit = cache.get(key)
    if hit:
        return hit
    try:
        body = fetch(f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn}&format=json&jscmd=data", "application/json")[0]
    except (HTTPError, URLError, TimeoutError) as exc:
        raise LookupError_("Open Library could not be reached.") from exc
    data = json.loads(body).get(f"ISBN:{isbn}")
    if not data:
        raise LookupError_(f"No book with ISBN {isbn} was found.")
    csl = {"type": "book", "title": re.sub(r"\s+:", ":", data.get("title", "")), "ISBN": isbn}
    if data.get("subtitle"):
        csl["title"] = f"{csl['title']}: {data['subtitle']}"
    authors = []
    for a in data.get("authors") or []:
        authors.append(split_name(a.get("name", "")))
    if authors:
        csl["author"] = authors
    pubs = data.get("publishers") or []
    if pubs:
        csl["publisher"] = pubs[0].get("name", "")
    places = data.get("publish_places") or []
    if places:
        csl["publisher-place"] = places[0].get("name", "")
    year = re.search(r"\d{4}", data.get("publish_date", "") or "")
    if year:
        csl["issued"] = {"date-parts": [[int(year.group())]]}
    if data.get("number_of_pages"):
        csl["number-of-pages"] = str(data["number_of_pages"])
    cache.set(key, csl, 60 * 60 * 24)
    return csl


def split_name(text: str) -> dict:
    text = text.strip()
    if "," in text:
        family, given = [p.strip() for p in text.split(",", 1)]
        return {"family": family, "given": given}
    parts = text.split()
    if len(parts) == 1:
        return {"family": parts[0]}
    return {"family": parts[-1], "given": " ".join(parts[:-1])}


def by_pmid(pmid: str) -> dict:
    try:
        body = fetch(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={pmid}&retmode=json", "application/json")[0]
    except (HTTPError, URLError, TimeoutError) as exc:
        raise LookupError_("PubMed could not be reached.") from exc
    doc = (json.loads(body).get("result") or {}).get(pmid)
    if not doc or doc.get("error"):
        raise LookupError_(f"No PubMed record {pmid} was found.")
    doi = next((a["value"] for a in doc.get("articleids", []) if a.get("idtype") == "doi"), None)
    if doi:
        try:
            csl = by_doi(doi)
            csl["PMID"] = pmid
            return csl
        except LookupError_:
            pass
    csl = {
        "type": "article-journal",
        "title": doc.get("title", "").rstrip("."),
        "container-title": doc.get("fulljournalname") or doc.get("source", ""),
        "container-title-short": doc.get("source", ""),
        "volume": doc.get("volume", ""),
        "issue": doc.get("issue", ""),
        "page": doc.get("pages", ""),
        "PMID": pmid,
    }
    year = re.search(r"\d{4}", doc.get("pubdate", ""))
    if year:
        csl["issued"] = {"date-parts": [[int(year.group())]]}
    authors = []
    for a in doc.get("authors", []):
        if a.get("authtype") != "Author":
            continue
        bits = a.get("name", "").rsplit(" ", 1)
        authors.append({"family": bits[0], "given": bits[1] if len(bits) > 1 else ""})
    if authors:
        csl["author"] = authors
    if doi:
        csl["DOI"] = doi
    return {k: v for k, v in csl.items() if v}


class MetaTags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta: dict[str, list[str]] = {}
        self.in_title = False
        self.title = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, []).append(a["content"].strip())
        elif tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def by_url(url: str) -> dict:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise LookupError_("That is not a web address.")
    m = DOI_RE.search(url)
    if m and "doi.org" in parsed.netloc:
        return by_doi(m.group(1))
    try:
        body, final = fetch(url, "text/html,application/xhtml+xml")
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise LookupError_("That page could not be opened.") from exc
    p = MetaTags()
    try:
        p.feed(body.decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001 — a broken page still has a title worth trying
        pass
    meta = p.meta
    one = lambda *keys: next((meta[k][0] for k in keys if meta.get(k)), "")  # noqa: E731
    doi = one("citation_doi", "dc.identifier", "prism.doi")
    if doi and DOI_RE.search(doi):
        try:
            csl = by_doi(DOI_RE.search(doi).group(1))
            csl.setdefault("URL", final)
            return csl
        except LookupError_:
            pass
    today = datetime.date.today()
    csl: dict = {"URL": final, "accessed": {"date-parts": [[today.year, today.month, today.day]]}}
    if meta.get("citation_title"):
        csl["type"] = "article-journal" if meta.get("citation_journal_title") else "report" if meta.get("citation_technical_report_institution") else "webpage"
        csl["title"] = one("citation_title")
        csl["author"] = [split_name(n) for n in meta.get("citation_author", [])]
        csl["container-title"] = one("citation_journal_title", "citation_conference_title", "citation_book_title")
        csl["publisher"] = one("citation_publisher", "citation_technical_report_institution", "citation_dissertation_institution")
        csl["volume"] = one("citation_volume")
        csl["issue"] = one("citation_issue")
        first, last = one("citation_firstpage"), one("citation_lastpage")
        csl["page"] = f"{first}–{last}" if first and last else first
        csl["abstract"] = one("citation_abstract", "description")
        date = one("citation_publication_date", "citation_date", "citation_online_date")
        parts = [int(x) for x in re.findall(r"\d+", date)[:3]] if date else []
        if parts and parts[0] > 999:
            csl["issued"] = {"date-parts": [parts]}
        if meta.get("citation_isbn"):
            csl["ISBN"] = one("citation_isbn")
        if meta.get("citation_dissertation_institution"):
            csl["type"] = "thesis"
    else:
        csl["type"] = "webpage"
        csl["title"] = one("og:title", "twitter:title") or html.unescape(p.title.strip())
        csl["container-title"] = one("og:site_name") or parsed.netloc.removeprefix("www.")
        csl["abstract"] = one("og:description", "description")
        author = one("author", "article:author")
        if author and not author.startswith("http"):
            csl["author"] = [split_name(author)]
        date = one("article:published_time", "date", "dc.date")
        parts = [int(x) for x in re.findall(r"\d+", date)[:3]] if date else []
        if parts and parts[0] > 999:
            csl["issued"] = {"date-parts": [parts]}
    if not csl.get("title"):
        raise LookupError_("That page has no title to cite.")
    site = csl.get("container-title", "")
    title = csl["title"]
    for sep in (" | ", " – ", " — ", " - ", " · "):
        if sep in title:
            head, tail = title.rsplit(sep, 1)
            if site and (tail.lower() in site.lower() or site.lower() in tail.lower()):
                title = head
    csl["title"] = title.strip()
    return {k: v for k, v in csl.items() if v}


def by_format(fmt: str, text: str) -> dict:
    from literature.importers import BibTeXFormat, RISFormat

    cls = BibTeXFormat if fmt == "bibtex" else RISFormat
    f = cls()
    handle = io.StringIO(text)
    try:
        entries = list(f.parse(handle))
    except Exception as exc:  # noqa: BLE001 — any parser failure reads the same to a person
        raise LookupError_(f"That {('BibTeX' if fmt == 'bibtex' else 'RIS')} entry could not be read: {exc}") from exc
    if not entries:
        raise LookupError_("No entry was found in what you pasted.")
    csl = f.to_csl_json(entries[0])
    csl.pop("id", None)
    csl.pop("citation-key", None)
    return csl


def find(text: str) -> tuple[str, dict]:
    """Look one entry up. Returns a sentence saying where it came from, and its CSL JSON."""
    kind = detect(text)
    if kind is None:
        raise LookupError_("That doesn't look like a DOI, ISBN, PubMed or arXiv id, a web address, or a BibTeX or RIS entry.")
    what, value = kind
    if what == "doi":
        return f"DOI {value}", by_doi(value)
    if what == "arxiv":
        csl = by_doi(f"10.48550/arXiv.{value}")
        csl.setdefault("URL", f"https://arxiv.org/abs/{value}")
        return f"arXiv {value}", csl
    if what == "isbn":
        return f"ISBN {value}, from Open Library", by_isbn(value)
    if what == "pmid":
        return f"PubMed {value}", by_pmid(value)
    if what == "url":
        return urlparse(value).netloc.removeprefix("www."), by_url(value)
    return ("BibTeX entry" if what == "bibtex" else "RIS entry"), by_format(what, value)
