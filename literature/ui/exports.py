"""Write one reference as a BibTeX entry, an RIS record or CSL JSON.

Each writer is the reverse of the package's own reader for that file type: the
BibTeX entry is built from the field tables in ``literature.importers.bibtex``,
the RIS record from those in ``literature.importers.ris``, and the CSL JSON is
what ``literature.converters.from_csl_json`` reads. A file written here reads
back through the matching import with the entry accepted, keeping its title,
its contributors in credited order and its year.

The three downloads are *export kinds*. ``ItemExport`` holds the closed set,
so the download view asks it rather than keeping a list of its own.
"""

import json
import re
from collections import namedtuple

from django.core.exceptions import SuspiciousFileOperation
from django.utils.text import get_valid_filename

#: The name a download takes when its reference's key leaves nothing usable.
GENERIC_NAME = "reference"

#: CSL type -> the BibTeX entry type the reader maps back to it. A type with no
#: row is written as ``misc``, which the reader reads as ``document``.
BIBTEX_TYPES = {
    "article-journal": "article",
    "book": "book",
    "chapter": "incollection",
    "collection": "collection",
    "dataset": "dataset",
    "document": "misc",
    "entry": "inreference",
    "graphic": "artwork",
    "manuscript": "unpublished",
    "pamphlet": "booklet",
    "paper-conference": "inproceedings",
    "patent": "patent",
    "periodical": "periodical",
    "report": "techreport",
    "thesis": "phdthesis",
    "webpage": "online",
}

#: CSL type -> the RIS reference type the reader maps back to it. A type with
#: no row is written as ``GEN``, which the reader reads as ``document``.
RIS_TYPES = {
    "article-journal": "JOUR",
    "article-magazine": "MGZN",
    "article-newspaper": "NEWS",
    "bill": "BILL",
    "book": "BOOK",
    "chapter": "CHAP",
    "classic": "CLSWK",
    "dataset": "DATA",
    "document": "GEN",
    "entry-dictionary": "DICT",
    "entry-encyclopedia": "ENCYC",
    "figure": "FIGURE",
    "graphic": "ART",
    "hearing": "HEAR",
    "legal_case": "CASE",
    "legislation": "LEGAL",
    "manuscript": "MANSCPT",
    "map": "MAP",
    "motion_picture": "MPCT",
    "musical_score": "MUSIC",
    "pamphlet": "PAMP",
    "paper-conference": "CONF",
    "patent": "PAT",
    "periodical": "JFULL",
    "personal_communication": "PCOMM",
    "post-weblog": "BLOG",
    "report": "RPRT",
    "software": "COMP",
    "song": "SOUND",
    "standard": "STAND",
    "thesis": "THES",
    "webpage": "ELEC",
}

#: CSL variable -> BibTeX field, for the scalar variables the reader's field
#: table maps. ``container-title`` is placed by :func:`bibtex_container_field`.
BIBTEX_FIELDS = (
    ("title", "title"),
    ("title-short", "shorttitle"),
    ("collection-title", "series"),
    ("volume", "volume"),
    ("issue", "number"),
    ("page", "pages"),
    ("edition", "edition"),
    ("publisher", "publisher"),
    ("publisher-place", "address"),
    ("genre", "type"),
    ("medium", "howpublished"),
    ("chapter-number", "chapter"),
    ("language", "language"),
    ("keyword", "keywords"),
    ("note", "note"),
    ("abstract", "abstract"),
)

#: CSL identifier key -> BibTeX field.
BIBTEX_IDENTIFIERS = (
    ("DOI", "doi"),
    ("ISBN", "isbn"),
    ("ISSN", "issn"),
    ("URL", "url"),
)

#: CSL variable -> RIS tag, for the variables whose tag does not depend on the
#: reference type.
RIS_FIELDS = (
    ("title", "TI"),
    ("abstract", "AB"),
    ("title-short", "ST"),
    ("volume", "VL"),
    ("issue", "IS"),
    ("language", "LA"),
    ("genre", "M3"),
    ("edition", "ET"),
    ("publisher", "PB"),
    ("publisher-place", "CY"),
)

#: Reference types that are their own container: the reader takes their ``T2``
#: for a series title, and their ``SP`` for a page count on the first three.
RIS_BOOK_LIKE = frozenset(
    {"BOOK", "EDBOOK", "RPRT", "ELEC", "MAP", "CLSWK", "COMP", "MULTI", "UNPB"}
)
RIS_PAGE_COUNT = frozenset({"BOOK", "EBOOK", "EDBOOK", "THES"})

#: The reference types of a conference paper. Reference managers keep the year of
#: the conference in ``C2``.
RIS_CONFERENCE = frozenset({"CONF", "CPAPER"})

#: The tag that holds the container's title where it is not ``T2``: a conference
#: paper names its proceedings in ``C3``.
RIS_CONTAINER_TAGS = {"CONF": "C3", "CPAPER": "C3"}

#: Reference types the reader gives a translator tag to.
RIS_TRANSLATOR = frozenset(
    {"BOOK", "CHAP", "ANCIENT", "CLSWK", "CTLG", "DICT", "EDBOOK", "ENCYC", "PAMP"}
)

#: A character a BibTeX entry's text cannot hold as it is, and what the reader
#: decodes back to it. A brace has no LaTeX spelling the reader decodes, so it
#: goes as a numeric character reference, which the reader resolves after the
#: LaTeX pass.
BIBTEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\&\#123;",
    "}": r"\&\#125;",
    "&": r"\&",
    "%": r"\%",
    "$": r"\textdollar{}",
    "#": r"\#",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\^{}",
}

BIBTEX_ESCAPE_RE = re.compile("[" + re.escape("".join(BIBTEX_ESCAPES)) + "]")

#: An ampersand that starts something the reader would resolve as an entity.
ENTITY_START_RE = re.compile(
    r"&(?=(?:amp|lt|gt|quot|apos|#\d{1,7}|#[xX][0-9a-fA-F]{1,6});)"
)

#: Characters that cannot appear in a BibTeX cite key.
BIBTEX_KEY_UNSAFE_RE = re.compile(r"[\s,{}\"#%'()=~\\]+")

LINE_BREAKS_RE = re.compile(r"\s*[\r\n]+\s*")

#: A word of a title: a run of letters and digits. A hyphen or slash ends one.
TITLE_WORD_RE = re.compile(r"[^\W_]+")

#: The end of a text that closes a clause with a colon, where a new sentence starts.
AFTER_COLON_RE = re.compile(r":\s+$")


def escape_bibtex(text):
    """Return *text* as the reader decodes back to *text*.

    Args:
        text: The text of one field.

    Returns:
        The text with each character the reader would misread spelled as it decodes.
    """
    text = str(text)
    return BIBTEX_ESCAPE_RE.sub(
        lambda m: (
            r"\&\#38;"
            if m.group() == "&" and ENTITY_START_RE.match(text, m.start())
            else BIBTEX_ESCAPES[m.group()]
        ),
        text,
    )


def protect_capitals(text):
    """Return *text* with each capitalised word wrapped in braces.

    BibTeX styles lower-case a title; a word in braces keeps its capital. A
    word with a capital in it is wrapped, unless it opens the text or follows a
    colon: those open a sentence and are left as written. The reader drops the
    braces again.

    Args:
        text: The escaped text of a title field.

    Returns:
        The text with its capitalised words in braces.
    """
    pieces = []
    last = 0
    for match in TITLE_WORD_RE.finditer(text):
        word = match.group()
        opens_sentence = match.start() == 0 or AFTER_COLON_RE.search(
            text[: match.start()]
        )
        if any(char.isupper() for char in word) and not opens_sentence:
            pieces.append(text[last : match.start()])
            pieces.append("{" + word + "}")
            last = match.end()
    pieces.append(text[last:])
    return "".join(pieces)


def bibtex_key(citation_key):
    """Return *citation_key* with the characters a cite key cannot hold replaced.

    Args:
        citation_key: The reference's citation key.

    Returns:
        The key, safe as a BibTeX cite key.
    """
    key = BIBTEX_KEY_UNSAFE_RE.sub("_", str(citation_key)).strip("_")
    return key or GENERIC_NAME


def bibtex_name(name):
    """Return one CSL name as BibTeX writes it, or ``""`` for one naming nobody.

    Args:
        name: One CSL name object.

    Returns:
        The name, or an empty string when it names nobody.
    """
    literal = name.get("literal")
    if literal:
        return "{" + escape_bibtex(literal) + "}"
    family = " ".join(
        part for part in (name.get("non-dropping-particle"), name.get("family")) if part
    )
    given = " ".join(
        part for part in (name.get("given"), name.get("dropping-particle")) if part
    )
    if not family:
        return "{" + escape_bibtex(given) + "}" if given else ""
    parts = [escape_bibtex(family)]
    if name.get("suffix"):
        parts.append(escape_bibtex(name["suffix"]))
    if given:
        parts.append(escape_bibtex(given))
    return ", ".join(parts)


def bibtex_names(names):
    """Return a CSL name list as a BibTeX name list, in credited order.

    Args:
        names: A CSL name list.

    Returns:
        The names joined with ``and``.
    """
    return " and ".join(filter(None, (bibtex_name(name) for name in names)))


def bibtex_container_field(csl_type):
    """Return the BibTeX field a container title goes in for *csl_type*.

    Args:
        csl_type: The reference's CSL type.

    Returns:
        ``journal`` or ``booktitle``.
    """
    return "journal" if csl_type.startswith("article-") else "booktitle"


def date_parts(date):
    """Return the numbers of a CSL date's first ``date-parts`` entry, or ``[]``.

    Args:
        date: A CSL date object, or ``None``.

    Returns:
        The year, then month and day where stated; ``[]`` when a part is not a
        number, as for a date the import kept as it was given.
    """
    parts = (date or {}).get("date-parts") or [[]]
    try:
        return [int(part) for part in parts[0]]
    except (TypeError, ValueError):
        return []


def bibtex_dates(csl):
    """Return the date fields of one BibTeX entry.

    Args:
        csl: The reference as CSL JSON.

    Returns:
        The ``year``, ``month``, ``date`` and ``urldate`` fields it states.
    """
    fields = {}
    issued = csl.get("issued") or {}
    parts = date_parts(issued)
    if parts:
        fields["year"] = str(parts[0])
        if len(parts) > 1:
            fields["month"] = str(parts[1])
        if len(parts) > 2:
            fields["date"] = "-".join(f"{part:02d}" for part in (parts[0], *parts[1:]))
    elif issued.get("literal"):
        fields["year"] = escape_bibtex(issued["literal"])
    accessed = date_parts(csl.get("accessed"))
    if accessed:
        fields["urldate"] = "-".join(
            f"{part:04d}" if index == 0 else f"{part:02d}"
            for index, part in enumerate(accessed)
        )
    elif (csl.get("accessed") or {}).get("literal"):
        fields["urldate"] = escape_bibtex(csl["accessed"]["literal"])
    return fields


def write_bibtex(csl):
    """Return *csl* as one BibTeX entry.

    Args:
        csl: The reference as CSL JSON.

    Returns:
        The entry as text.
    """
    csl_type = csl.get("type", "")
    entry = {
        "ENTRYTYPE": BIBTEX_TYPES.get(csl_type, "misc"),
        "ID": bibtex_key(csl.get("id") or csl.get("citation-key") or ""),
    }
    for role, field in (("author", "author"), ("editor", "editor")):
        names = bibtex_names(csl.get(role) or [])
        if names:
            entry[field] = names
    for variable, field in BIBTEX_FIELDS:
        if csl.get(variable):
            entry[field] = escape_bibtex(csl[variable])
    if entry.get("title"):
        entry["title"] = protect_capitals(entry["title"])
    if csl.get("container-title"):
        field = bibtex_container_field(csl_type)
        entry[field] = escape_bibtex(csl["container-title"])
        if field == "booktitle":
            entry[field] = protect_capitals(entry[field])
    entry.update(bibtex_dates(csl))
    for variable, field in BIBTEX_IDENTIFIERS:
        if csl.get(variable):
            entry[field] = escape_bibtex(csl[variable])
    lines = [f"@{entry.pop('ENTRYTYPE')}{{{entry.pop('ID')},"]
    lines.extend(f"  {field} = {{{value}}}," for field, value in entry.items())
    lines.append("}")
    return "\n".join(lines) + "\n"


def ris_value(value):
    """Return *value* on one line, as an RIS value must be.

    Args:
        value: A field's value.

    Returns:
        The value on one line.
    """
    return LINE_BREAKS_RE.sub(" ", str(value)).strip()


def ris_name(name):
    """Return one CSL name as RIS writes it, or ``""`` for one naming nobody.

    Args:
        name: One CSL name object.

    Returns:
        The name, or an empty string when it names nobody.
    """
    literal = name.get("literal")
    if literal:
        return ris_value(literal)
    family = " ".join(
        part for part in (name.get("non-dropping-particle"), name.get("family")) if part
    )
    given = " ".join(
        part for part in (name.get("given"), name.get("dropping-particle")) if part
    )
    if not family:
        return ris_value(given)
    parts = [family, given]
    if name.get("suffix"):
        parts.append(name["suffix"])
    elif not given:
        return ris_value(family)
    return ris_value(", ".join(parts))


def ris_date(parts):
    """Return the numbers of a date as RIS writes them.

    Args:
        parts: A date's year, then month and day where stated.

    Returns:
        The date as ``YYYY/M/D/``, the year, month and day each as far as it
        goes, then the empty place for further text the format keeps.
    """
    year, month, day = [*parts, "", ""][:3]
    return f"{year}/{month}/{day}/"


def ris_lines(csl):
    """Return the ``(tag, value)`` pairs of one RIS record, in writing order.

    Args:
        csl: The reference as CSL JSON.

    Returns:
        The tag and value pairs, ``TY`` first.
    """
    ris_type = RIS_TYPES.get(csl.get("type", ""), "GEN")
    lines = [("TY", ris_type)]
    if csl.get("id") or csl.get("citation-key"):
        lines.append(("ID", csl.get("id") or csl["citation-key"]))
    for name in csl.get("author") or []:
        lines.append(("AU", ris_name(name)))
    for name in csl.get("editor") or []:
        lines.append(("ED", ris_name(name)))
    if ris_type in RIS_TRANSLATOR:
        for name in csl.get("translator") or []:
            lines.append(("A4", ris_name(name)))
    for variable, tag in RIS_FIELDS:
        if csl.get(variable):
            lines.append((tag, csl[variable]))
    if ris_type in RIS_BOOK_LIKE:
        container = csl.get("collection-title") or csl.get("container-title")
    else:
        container = csl.get("container-title")
    if container:
        lines.append((RIS_CONTAINER_TAGS.get(ris_type, "T2"), container))
    pages = (
        csl.get("number-of-pages") or csl.get("page")
        if ris_type in RIS_PAGE_COUNT
        else csl.get("page")
    )
    if pages:
        lines.append(("SP", pages))
    issued = csl.get("issued") or {}
    parts = date_parts(issued)
    if parts:
        lines.append(("PY", str(parts[0])))
        lines.append(("DA", ris_date(parts)))
        if ris_type in RIS_CONFERENCE:
            lines.append(("C2", str(parts[0])))
    elif issued.get("literal"):
        lines.append(("PY", issued["literal"]))
    accessed = csl.get("accessed") or {}
    if date_parts(accessed):
        lines.append(("Y2", ris_date(date_parts(accessed))))
    elif accessed.get("literal"):
        lines.append(("Y2", accessed["literal"]))
    for variable, tag in (("DOI", "DO"), ("URL", "UR"), ("ISSN", "SN"), ("ISBN", "SN")):
        if csl.get(variable):
            lines.append((tag, csl[variable]))
    return lines


def write_ris(csl):
    """Return *csl* as one RIS record, one tag per line.

    Args:
        csl: The reference as CSL JSON.

    Returns:
        The record as text, ending ``ER  - ``.
    """
    lines = [f"{tag}  - {ris_value(value)}" for tag, value in ris_lines(csl)]
    lines.append("ER  - ")
    return "\r\n".join(lines) + "\r\n"


def write_csl_json(csl):
    """Return *csl* as CSL JSON text: a list of the one item, with its ``citation-key``.

    Args:
        csl: The reference as CSL JSON.

    Returns:
        The text of a JSON list holding the reference.
    """
    item = dict(csl)
    if not item.get("citation-key") and item.get("id"):
        item["citation-key"] = item["id"]
    return json.dumps([item], indent=2, ensure_ascii=False)


#: One export kind: its writer, file extension and content type.
ExportKind = namedtuple("ExportKind", ["writer", "extension", "content_type"])


class ItemExport:
    """One reference as one kind of download.

    The kinds are ``bibtex``, ``ris`` and ``csl-json``, and no others: the
    download view reads its set from :meth:`kinds`. ``ItemExport("ris")``
    holds the writer, the extension and the content type for that kind.

    Attributes:
        kind: The kind's identifier.
        extension: The file extension, with its dot.
        content_type: The content type the file is served as.
    """

    KINDS = {
        "bibtex": ExportKind(write_bibtex, ".bib", "application/x-bibtex"),
        "ris": ExportKind(write_ris, ".ris", "application/x-research-info-systems"),
        "csl-json": ExportKind(write_csl_json, ".json", "application/json"),
    }

    def __init__(self, kind):
        if kind not in self.KINDS:
            raise ValueError(f"Unknown export kind: {kind!r}")
        self.kind = kind
        self.extension = self.KINDS[kind].extension
        self.content_type = self.KINDS[kind].content_type

    @classmethod
    def kinds(cls):
        """Return the identifiers of the three export kinds."""
        return tuple(cls.KINDS)

    def write(self, csl):
        """Return the text of this kind's file for one reference.

        Args:
            csl: The reference as CSL JSON.

        Returns:
            The file's text.
        """
        return self.KINDS[self.kind].writer(csl)

    def file_name(self, citation_key):
        """Return the download's file name: the safe citation key, then the extension.

        A key with nothing usable left in it gives ``reference``.

        Args:
            citation_key: The reference's citation key.

        Returns:
            The file name.
        """
        try:
            stem = get_valid_filename(str(citation_key))
        except SuspiciousFileOperation:
            stem = ""
        stem = stem.strip(".")
        if not stem or ".." in stem:
            stem = GENERIC_NAME
        return stem + self.extension
