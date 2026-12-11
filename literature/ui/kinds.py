"""How each reference type is drawn: a family, a colour and an icon.

CSL has over forty types. A reader scanning a catalogue needs to tell a
journal article from a book, a dataset or a web page at a glance, not to
read forty colours, so the types fall into seven families and each family
has one colour and one icon.
"""

from django.utils.translation import gettext_lazy as _

#: family -> (label, daisyUI colour, icon name)
FAMILIES = {
    "article": (_("Articles"), "primary", "lit-article"),
    "book": (_("Books"), "secondary", "lit-book"),
    "report": (_("Reports and theses"), "accent", "lit-report"),
    "data": (_("Data and software"), "info", "lit-data"),
    "web": (_("Web"), "neutral", "lit-web"),
    "media": (_("Media"), "warning", "lit-media"),
    "legal": (_("Legal and standards"), "error", "lit-legal"),
}

TYPE_FAMILY = {
    **dict.fromkeys(
        [
            "article", "article-journal", "article-magazine", "article-newspaper",
            "paper-conference", "review", "review-book", "periodical",
        ],
        "article",
    ),
    **dict.fromkeys(
        [
            "book", "chapter", "classic", "collection", "entry", "entry-dictionary",
            "entry-encyclopedia", "pamphlet",
        ],
        "book",
    ),
    **dict.fromkeys(
        ["report", "thesis", "manuscript", "document", "speech", "event"], "report"
    ),
    **dict.fromkeys(["dataset", "software", "figure", "map"], "data"),
    **dict.fromkeys(["webpage", "post", "post-weblog"], "web"),
    **dict.fromkeys(
        ["broadcast", "graphic", "interview", "performance", "song"], "media"
    ),
    **dict.fromkeys(
        ["bill", "hearing", "legislation", "patent", "regulation", "standard", "treaty"],
        "legal",
    ),
}

#: Bootstrap Icons for the family icon names, as a django-easy-icons pack.
ICONS = {
    "lit-article": "bi bi-journal-text",
    "lit-book": "bi bi-book",
    "lit-report": "bi bi-file-earmark-text",
    "lit-data": "bi bi-database",
    "lit-web": "bi bi-globe2",
    "lit-media": "bi bi-play-btn",
    "lit-legal": "bi bi-bank",
    "lit-doi": "bi bi-link-45deg",
    "lit-quote": "bi bi-quote",
}


def family(type_value):
    """Return the family key for a stored type, ``"report"`` when unknown."""
    return TYPE_FAMILY.get(type_value, "report")


def variant(value=None, **kwargs):
    """The badge colour for a stored type."""
    return FAMILIES[family(value)][1]


def icon(value=None, **kwargs):
    """The icon name for a stored type."""
    return FAMILIES[family(value)][2]
