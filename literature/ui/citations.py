"""Format one reference as a citation in one of seven bundled styles.

The formatting is done on the server by citeproc-py, from the CSL JSON the
package already stores. The processor does not escape a reference's text, so
:class:`CitationFormatter` makes the text inert before formatting and refuses
any output that holds markup a style could not have written.
"""

import functools
import html
import json
import logging
import re
from collections import namedtuple
from pathlib import Path

from citeproc import (
    Citation as CiteprocCitation,
)
from citeproc import (
    CitationItem,
    CitationStylesBibliography,
    CitationStylesStyle,
    formatter,
)
from citeproc.frontend import LOCALES_PATH
from citeproc.model import CitationStylesElement, Date, Name, Substitute, Text, etree
from citeproc.source import LiteralDate
from citeproc.source.json import CiteProcJSON
from django.utils.translation import gettext_lazy

STYLES_PATH = Path(__file__).resolve().parent / "static" / "literature" / "styles"

#: The CSL schema's stop words, which title case leaves lowercase.
STOP_WORDS_PATH = STYLES_PATH / "stop-words.json"

#: The seven styles, as ``(identifier, label)``. An identifier is the style
#: file's name without ``.csl``; labels that are words are translated and
#: acronyms stay bare.
STYLES = (
    ("apa", "APA"),
    ("chicago-author-date", gettext_lazy("Chicago")),
    ("harvard-cite-them-right", gettext_lazy("Harvard")),
    ("modern-language-association", "MLA"),
    ("ieee", "IEEE"),
    ("vancouver", gettext_lazy("Vancouver")),
    ("nature", gettext_lazy("Nature")),
)

#: Styles that number their entries. The processor glues the number to the
#: entry, and a copied entry carries none.
NUMBERED = frozenset({"ieee", "vancouver", "nature"})

#: What a formatted citation holds: the entry and the in-text form, each as
#: HTML and as plain text. The in-text form is ``None`` when a style has none.
Citation = namedtuple("Citation", ["html", "text", "in_text_html", "in_text"])

#: A type the style has no rule for is tried once more as its CSL parent.
PARENT_TYPES = {
    "classic": "book",
    "dataset": "document",
    "entry-dictionary": "book",
    "entry-encyclopedia": "book",
    "review-book": "review",
    "software": "document",
}

#: Private-use characters that stand in for ``<``, ``>`` and ``&`` while the
#: processor runs. Escaping first would let a style's case rules turn
#: ``&amp;`` into ``&Amp;``.
INERT = {"<": "", ">": "", "&": ""}
RESTORED = {"": "&lt;", "": "&gt;", "": "&amp;"}

TAG = re.compile(r"<(/?)([a-zA-Z][^\s>/]*)([^>]*)>")
SMALL_CAPS = re.compile(r'\s+style="font-variant:\s*small-caps;?"\s*')
ALLOWED_TAGS = frozenset({"i", "b", "sup", "sub"})
LIST_NUMBER = re.compile(r"^(?:\[\d+\]|\d+\.)\s*")
ANY_TAG = re.compile(r"<[^>]*>")

DEFAULT_LOCALE = "en-US"

#: Words made of a dash alone, after which a subtitle begins.
DASHES = frozenset({"-", "\u2013", "\u2014"})

#: Punctuation that may stand round a word without being part of it.
EDGE_MARKS = "\"'\u201c\u201d\u2018\u2019()[]{}.,;:!?"

#: Written before each closing quote a style draws, so a comma or full stop that
#: follows can be moved inside it while a quote in a reference's own text stays put.
CLOSING_MARK = "\ue003"
QUOTE_THEN_STOP = re.compile(rf"(?<![.,]){CLOSING_MARK}(.)([.,])")
STOP_ALREADY_INSIDE = re.compile(rf"([.,]){CLOSING_MARK}(.)\1")
CURLY_APOSTROPHE = re.compile(r"(?<=\w)'(?=\w)")
SPLIT_TAGS = re.compile(r"(<[^>]*>)")
CSL_URI = "http://purl.org/net/xbiblio/csl"
CSL_NS = {"cs": CSL_URI}


class StyleName(Name):
    """A ``cs:name`` that honours ``initialize="false"``."""

    INITIALS = re.compile(r"[^\W\d_a-z][^\W\d_a-z.\-]*\.?(?:-?[^\W\d_a-z]\.?)*")

    def initialize(self, given, mark, context):
        """Return *given* initialized, unless the name says not to.

        With ``initialize="false"`` a word that is already an initial takes the
        style's ``initialize-with`` and a full word is left as written.

        Args:
            given: The given names.
            mark: The style's ``initialize-with`` text.
            context: The element the name is rendered for.

        Returns:
            The given names as the style asks them to be written.
        """
        setting = self.xpath("ancestor-or-self::*[@initialize][1]/@initialize")
        if not setting or setting[0] != "false":
            return super().initialize(given, mark, context)
        words = []
        for word in given.split():
            if self.INITIALS.fullmatch(word) and word == word.upper():
                word = super().initialize(word, mark, context)
            words.append(word)
        return " ".join(words)


class TitleCase:
    """Title case as CSL 1.0.2 defines it for English.

    The first letter of each lowercase word is capitalised, and a word in mixed or
    upper case is left as written. The specification also lowercases the rest of a
    string in capitals, which would turn a journal's acronym into a word, so a
    string in capitals is returned unchanged. Stop words are lowercased unless they
    are the first or last word, follow a colon, or follow a hyphen or dash standing
    alone. The parts of a hyphenated word count as words of their own, but a
    hyphenated word always begins with a capital, as in "In-Situ", unless the whole
    word is a stop word such as "vis-à-vis".

    Args:
        entries: The stop words of the specification's list.
    """

    def __init__(self, entries):
        self.elided = tuple(entry for entry in entries if entry.endswith("'"))
        self.singles = {
            entry for entry in entries if " " not in entry and entry not in self.elided
        }
        self.runs = sorted(
            (tuple(entry.split()) for entry in entries if " " in entry),
            key=len,
            reverse=True,
        )

    @classmethod
    @functools.cache
    def shipped(cls):
        """Return the title case of the stop words shipped beside the styles."""
        entries = json.loads(STOP_WORDS_PATH.read_text(encoding="utf-8"))
        return cls(entries["stop-words"])

    @staticmethod
    def bare(word, keep=""):
        """Return a word lowercased, without the punctuation around it.

        Args:
            word: A word of a title.
            keep: Marks of the edge punctuation to leave in place.

        Returns:
            The word as it is matched against the stop words.
        """
        marks = "".join(mark for mark in EDGE_MARKS if mark not in keep)
        return str(word).strip(marks).lower().replace("\u2019", "'")

    def listed(self, word):
        """Return whether a whole word is one stop word, as written.

        Args:
            word: A word of the title, hyphenated words not yet split.

        Returns:
            True when the word, with or without its full stop, is on the list.
        """
        return (
            self.bare(word) in self.singles or self.bare(word, keep=".") in self.singles
        )

    def elision(self, word):
        """Return how many characters of *word* an elided prefix takes, or 0.

        Args:
            word: A word of the title, such as ``d'inverno``.

        Returns:
            The length of the leading punctuation plus the prefix, so that the rest
            of the word starts there, or 0 when the word has no elided prefix.
        """
        text = self.bare(word)
        for prefix in self.elided:
            if text.startswith(prefix) and len(text) > len(prefix):
                return len(str(word)) - len(str(word).lstrip(EDGE_MARKS)) + len(prefix)
        return 0

    def stopped(self, parts):
        """Return which of *parts*, the words of a title, are stop words.

        Args:
            parts: The words of the title, hyphenated words already split.

        Returns:
            A list of booleans, one for each part.
        """
        lowered = [self.bare(part) for part in parts]
        flags = [self.listed(part) or self.elision(part) > 0 for part in parts]
        for index in range(len(parts)):
            for run in self.runs:
                if tuple(lowered[index : index + len(run)]) == run:
                    flags[index : index + len(run)] = [True] * len(run)
        return flags

    def split(self, word):
        """Return the parts of a word that count as words of their own.

        Args:
            word: A word of the title.

        Returns:
            The word on its own when it is a dash or hyphen standing alone or a stop
            word that holds hyphens, and otherwise one part for each hyphenated piece.
        """
        if str(word) in DASHES or self.listed(word):
            return [word]
        return [word.__class__(part) for part in str(word).split("-")]

    def apply(self, text):
        """Return *text* in title case.

        Args:
            text: The processor's string for the field, which may hold marked-up
                pieces.

        Returns:
            The string in title case, or unchanged when it is written in capitals.
        """
        if str(text).isupper():
            return text
        words = [self.split(word) for word in text.words()]
        parts = [part for word in words for part in word]
        flags = self.stopped(parts)
        output = []
        index = 0
        for word in words:
            pieces = []
            for position, part in enumerate(word):
                capital = (
                    (position == 0 and len(word) > 1)
                    or index in (0, len(parts) - 1)
                    or str(parts[index - 1]).endswith(":")
                    or str(parts[index - 1]) in DASHES
                )
                cut = self.elision(part)
                if flags[index] and not capital:
                    part = part.__class__(str(part)[:cut].lower() + str(part)[cut:])
                    part = part if cut else part.soft_lower()
                elif part.islower():
                    part = part.capitalize_first()
                pieces.append(str(part))
                index += 1
            output.append(word[0].__class__("-".join(pieces)))
        return " ".join(output)


class StyleText(Text):
    """A ``cs:text`` that tells a substitute which variables it drew."""

    def case(self, text, language=None):
        """Return *text* with the element's text case applied.

        Title case follows the CSL specification, which citeproc-py's does not:
        its stop words are a fixed list of 26 and it capitalises only the first
        part of a hyphenated word. Every other case is the processor's own.

        Args:
            text: The text the element drew.
            language: The primary language tag of the item.

        Returns:
            The text in the case the element asks for.
        """
        if self.get("text-case") == "title" and language == "en":
            return TitleCase.shipped().apply(text)
        return super().case(text, language)

    def process(self, item, context=None, **kwargs):
        """Return the text and language, noting a variable when it is drawn."""
        text, language = super().process(item, context=context, **kwargs)
        language = language.lower()
        if text and self.get("variable") and context is not None:
            drawn = getattr(context.get_layout(), "drawn_variables", None)
            if drawn is not None:
                drawn.append((self.tag, self.get("variable")))
        return text, language


class StyleSubstitute(Substitute):
    """A ``cs:substitute`` that suppresses what a child without a variable drew."""

    def render(self, item, context=None, **kwargs):
        """Render the first child that gives text, noting the variables drawn.

        Args:
            item: The cited item.
            context: The element the substitute stands in for.
            **kwargs: Passed to each child.

        Returns:
            The text of the first child that drew any, or ``None``.
        """
        layout = context.get_layout()
        outer = getattr(layout, "drawn_variables", None)
        layout.drawn_variables = []
        try:
            return super().render(item, context=context, **kwargs)
        finally:
            if outer is not None:
                outer.extend(layout.drawn_variables)
            layout.drawn_variables = outer

    def add_to_repressed_list(self, child, context):
        """Suppress the variable of *child*, or those a macro or condition drew.

        Args:
            child: The child that gave the text.
            context: The element the substitute stands in for.
        """
        layout = context.get_layout()
        if child.get("variable") is not None:
            super().add_to_repressed_list(child, context)
            return
        for tag, variable in layout.drawn_variables:
            layout.repressed.setdefault(tag, []).append(variable)


class StyleDate(Date):
    """A ``cs:date`` that follows the specification where citeproc-py does not."""

    def process(self, item, variable=None, show_parts=None, context=None, **kwargs):
        """Draw a literal date only through a date-part for the year.

        Args:
            item: The cited item.
            variable: The date variable, or ``None`` for this element's own.
            show_parts: The date parts to draw, or ``None`` for all.
            context: The element the date is drawn for.
            **kwargs: Passed on.

        Returns:
            The date's text, or ``None``.
        """
        name = (variable or self.get("variable") or "").replace("-", "_")
        if (
            (self.is_locale_date() or self.get("form") is None)
            and isinstance(getattr(item.reference, name, None), LiteralDate)
            and not self.draws_year(show_parts)
        ):
            return None
        return super().process(
            item, variable=variable, show_parts=show_parts, context=context, **kwargs
        )

    def draws_year(self, show_parts):
        """Return whether the date has a year part among *show_parts*."""
        parts = show_parts or ["year", "month", "day"]
        return any(
            part.get("name") == "year" and "year" in parts
            for part in self.iterchildren()
        )

    def render_date_range(
        self, date_range, show_parts=None, context=None, year_suffix=None, item=None
    ):
        """Draw a range as one date, the parts that differ written as a range.

        Args:
            date_range: The begin and end dates.
            show_parts: The date parts to draw.
            context: The element the date is drawn for.
            year_suffix: A disambiguating suffix for the year.
            item: The cited item.

        Returns:
            The range's text, or ``None``.
        """
        if date_range.end.is_nil():
            return super().render_date_range(
                date_range, show_parts, context, year_suffix, item
            )
        begin, end = date_range.begin, date_range.end
        differing = list(show_parts)
        same = []
        for name in ("year", "month", "day"):
            if name not in differing:
                continue
            try:
                equal = getattr(begin, name) == getattr(end, name)
            except AttributeError:
                equal = False
            if not equal:
                break
            differing.remove(name)
            same.append(name)
        scope = self.join
        pieces, drawn = [], False
        for part in self.iterchildren():
            name = part.get("name")
            if name in same:
                pieces.append(self.draw_part(part, end, context, year_suffix, item))
            elif name in differing and not drawn:
                drawn = True
                pieces.append(self.draw_span(differing, date_range, context, item))
        if not drawn:
            return self.render_single_date(
                date_range.begin, show_parts, context, year_suffix, item
            )
        return scope([piece for piece in pieces if piece])

    def draw_part(self, part, date, context, year_suffix, item):
        """Return one date part drawn for *date*, or ``None``."""
        parts = self.parts(date, [part.get("name")], context, year_suffix, item)
        return parts[0] if parts else None

    def draw_span(self, names, date_range, context, item):
        """Return the parts in *names* as ``begin`` en dash ``end``."""
        parts = [part for part in self.iterchildren() if part.get("name") in names]
        begin = self.parts(date_range.begin, names, context, None, item)
        end = self.parts(date_range.end, names, context, None, item)
        first = str(begin[-1]).rstrip() if begin else ""
        suffix = parts[-1].get("suffix") if parts else None
        if suffix and begin and str(begin[-1]).endswith(suffix):
            first = str(begin[-1])[: -len(suffix)]
        begin = [*begin[:-1], first]
        scope = self.join
        return scope(begin) + self.unicode_character("EN DASH") + scope(end)


STYLE_ELEMENTS = {
    "date": StyleDate,
    "name": StyleName,
    "substitute": StyleSubstitute,
    "text": StyleText,
}


def make_inert(value):
    """Return *value* with every string's ``<``, ``>`` and ``&`` swapped out.

    Args:
        value: A string, or a list or mapping holding strings.

    Returns:
        The same shape with the three characters swapped for private-use ones.
    """
    if isinstance(value, str):
        return value.translate(str.maketrans(INERT))
    if isinstance(value, dict):
        return {key: make_inert(item) for key, item in value.items()}
    if isinstance(value, list):
        return [make_inert(item) for item in value]
    return value


def drop_blanks(value):
    """Return *value* without blank strings, empty lists and empty mappings.

    Args:
        value: A string, or a list or mapping holding strings.

    Returns:
        The same shape with blank entries removed.
    """
    if isinstance(value, dict):
        cleaned = {key: drop_blanks(item) for key, item in value.items()}
        return {
            key: item for key, item in cleaned.items() if item not in (None, "", [], {})
        }
    if isinstance(value, list):
        cleaned = [drop_blanks(item) for item in value]
        return [item for item in cleaned if item not in (None, "", [], {})]
    if isinstance(value, str):
        return value.strip()
    return value


def restore(text):
    """Return *text* with the stand-in characters written as entities.

    Args:
        text: Formatted output holding the stand-in characters.

    Returns:
        The text with each stand-in written as an entity.
    """
    return text.translate(str.maketrans(RESTORED))


def is_safe(markup):
    """Return whether *markup* holds only tags a citation style may write.

    Args:
        markup: Formatted output with the stand-ins already restored.

    Returns:
        ``True`` when every tag is ``i``, ``b``, ``sup``, ``sub`` or a span
        carrying only the small-caps style.
    """
    for match in TAG.finditer(markup):
        closing, name, attributes = match.groups()
        name = name.lower()
        if name in ALLOWED_TAGS and not attributes.strip():
            continue
        if name == "span" and (closing or SMALL_CAPS.fullmatch(attributes)):
            continue
        return False
    # A "<" that is not part of a well-formed tag is also refused.
    return "<" not in TAG.sub("", markup)


def plain(markup):
    """Return *markup* as text: tags removed and entities decoded.

    Args:
        markup: Formatted output.

    Returns:
        The text without tags, entities decoded.
    """
    return html.unescape(ANY_TAG.sub("", markup))


class CitationFormatter:
    """Format a CSL JSON reference in one of the bundled styles."""

    def locale_for(self, language_code):
        """Return the shipped CSL locale that matches a Django language code.

        The match is exact and ignores case. A bare language code takes the
        main dialect citeproc-py lists for it (``de`` is ``de-DE``, ``en`` is
        ``en-US``). Only locale files that ship are chosen; anything else gives
        US English.

        Args:
            language_code: The active language, such as ``"de"`` or ``"en-gb"``.

        Returns:
            The locale's name, such as ``"de-DE"``.
        """
        code = (language_code or "").strip().lower()
        shipped = {
            path.stem.removeprefix("locales-").lower(): path.stem.removeprefix(
                "locales-"
            )
            for path in Path(LOCALES_PATH).glob("locales-*.xml")
        }
        if code in shipped:
            return shipped[code]
        dialects = json.loads((Path(LOCALES_PATH) / "locales.json").read_text())[
            "primary-dialects"
        ]
        main = dialects.get(code)
        if main and main.lower() in shipped:
            return shipped[main.lower()]
        return DEFAULT_LOCALE

    def format(self, csl, style, language=None):
        """Format *csl* in *style*.

        Args:
            csl: One reference as CSL JSON (a ``dict``).
            style: One of the identifiers in :data:`STYLES`.
            language: The active Django language, or ``None`` for US English.

        Returns:
            A :data:`Citation`, or ``None`` when the style cannot draw the
            reference, the processor raises on it, or its output holds markup a
            style would not write.

        Raises:
            ValueError: If *style* is not one of the seven.
        """
        if style not in dict(STYLES):
            raise ValueError(f"{style!r} is not a bundled citation style")
        item = make_inert(drop_blanks(csl))
        item["id"] = str(item.get("id") or "item")
        item.setdefault("type", "document")
        try:
            parsed = self.parse(style, language)
            result = self.run(parsed, item)
            parent = PARENT_TYPES.get(item["type"])
            if result is None and parent:
                result = self.run(parsed, {**item, "type": parent})
        except Exception:
            logging.getLogger(__name__).warning(
                "Could not draw a reference in %s", style, exc_info=True
            )
            return None
        if result is None:
            return None
        piq = parsed.root.get_locale_option("punctuation-in-quote") == "true"
        et_al = str(parsed.root.get_single_term(name="et-al"))
        entry, in_text = (self.polish(restore(part), piq, et_al) for part in result)
        if not is_safe(entry) or not is_safe(in_text):
            logging.getLogger(__name__).warning(
                "Refused a %s citation holding unexpected markup", style
            )
            return None
        if style in NUMBERED:
            entry = LIST_NUMBER.sub("", entry)
        return Citation(
            html=entry,
            text=plain(entry),
            in_text_html=in_text or None,
            in_text=plain(in_text) or None,
        )

    def parse(self, style, language):
        """Return the parsed style file with the locale for *language*."""
        path = str(STYLES_PATH / f"{style}.csl")
        parsed = CitationStylesStyle(path, validate=False)
        if not parsed.root.get("default-locale"):
            parsed = CitationStylesStyle(
                path, validate=False, locale=self.locale_for(language)
            )
        self.install(parsed)
        self.adjust(parsed)
        return parsed

    def install(self, parsed):
        """Give the parsed style and its locales the formatter's own elements.

        Only the element classes of this parse change; the processor itself is
        left as installed.

        Args:
            parsed: A style freshly parsed with its locales.
        """
        lookup = etree.ElementNamespaceClassLookup()
        namespace = lookup.get_namespace(CSL_URI)
        namespace[None] = CitationStylesElement
        namespace.update(
            {
                cls.__name__.replace("_", "-").lower(): cls
                for cls in CitationStylesElement.__subclasses__()
            }
        )
        namespace.update(STYLE_ELEMENTS)
        parsers = {
            id(root.getroottree().parser): root.getroottree().parser
            for root in (parsed.root, *parsed.root.locales)
        }
        for parser in parsers.values():
            parser.set_element_class_lookup(lookup)

    def adjust(self, parsed):
        """Make the parsed style behave as the CSL specification says it should.

        The style file on disk is never changed, only its parsed copy. Three
        rules citeproc-py leaves out are applied: a label's title case works
        in every language, a date that takes its form from the locale also
        takes the locale's delimiter, and each closing quote is marked.

        Args:
            parsed: A style freshly parsed with its locales.
        """
        root = parsed.root
        for label in root.xpath('.//cs:label[@text-case="title"]', namespaces=CSL_NS):
            label.set("text-case", "capitalize-all")
        dates = root.xpath(
            ".//cs:date[@form and not(@delimiter) and not(ancestor::cs:locale)]",
            namespaces=CSL_NS,
        )
        for date in dates:
            localized = date.get_date(date.get("form"))
            if localized is not None and localized.get("delimiter"):
                date.set("delimiter", localized.get("delimiter"))
        for scope in (root, *root.locales):
            terms = scope.xpath('.//cs:term[@name="close-quote"]', namespaces=CSL_NS)
            for term in terms:
                holder = term.find("cs:single", CSL_NS)
                holder = term if holder is None else holder
                holder.text = CLOSING_MARK + (holder.text or "")

    def polish(self, markup, piq, et_al):
        """Return *markup* with the punctuation citeproc-js would have written.

        Only the text between tags is touched.

        Args:
            markup: Formatted output with the stand-ins already restored.
            piq: Whether the locale puts a comma or full stop inside a closing
                quote.
            et_al: The locale's "et al." term.

        Returns:
            The markup with quotes, apostrophes and a doubled full stop after
            "et al." put right.
        """
        if piq:
            markup = STOP_ALREADY_INSIDE.sub(r"\1\2", markup)
            markup = QUOTE_THEN_STOP.sub(r"\2\1", markup)
        markup = markup.replace(CLOSING_MARK, "")
        if et_al.endswith("."):
            doubled = re.compile(rf"({re.escape(et_al)})((?:</[a-z]+>)*)\.(?!\.)")
            markup = doubled.sub(r"\1\2", markup)
        return "".join(
            part if part.startswith("<") else CURLY_APOSTROPHE.sub("\u2019", part)
            for part in SPLIT_TAGS.split(markup)
        )

    def run(self, parsed, item):
        """Return the ``(entry, in_text)`` HTML pair, or ``None`` if empty."""
        bibliography = CitationStylesBibliography(
            parsed, CiteProcJSON([item]), formatter.html
        )
        citation = CiteprocCitation([CitationItem(item["id"])])
        bibliography.register(citation)
        cited = bibliography.cite(citation, lambda missing: None)
        if not isinstance(cited, str):
            cited = "".join(str(piece) for piece in cited)
        entry = "".join(str(piece) for piece in bibliography.bibliography())
        if not plain(entry).strip():
            return None
        return entry, cited
