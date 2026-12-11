"""How each reference type is drawn: a family, a colour and an icon.

CSL has over forty types. A reader scanning a catalogue needs to tell a
journal article from a book, a dataset or a web page at a glance, not to
read forty colours, so the types fall into seven families and each family
has one colour and one icon.
"""

from django.utils.translation import gettext_lazy as _

#: family -> (label, daisyUI colour, icon name). The icons are names django-mvp's
#: own icon set defines, so a project needs no icon setting of its own.
FAMILIES = {
    "article": (_("Articles"), "primary", "document"),
    "book": (_("Books"), "secondary", "bookmark"),
    "report": (_("Reports and theses"), "accent", "folder"),
    "data": (_("Data and software"), "info", "database"),
    "web": (_("Web"), "neutral", "globe"),
    "media": (_("Media"), "warning", "video"),
    "legal": (_("Legal and standards"), "error", "archive"),
}

TYPE_FAMILY = {
    **dict.fromkeys(
        [
            "article",
            "article-journal",
            "article-magazine",
            "article-newspaper",
            "paper-conference",
            "review",
            "review-book",
            "periodical",
        ],
        "article",
    ),
    **dict.fromkeys(
        [
            "book",
            "chapter",
            "classic",
            "collection",
            "entry",
            "entry-dictionary",
            "entry-encyclopedia",
            "pamphlet",
        ],
        "book",
    ),
    **dict.fromkeys(
        [
            "report",
            "thesis",
            "manuscript",
            "document",
            "speech",
            "event",
            "personal_communication",
        ],
        "report",
    ),
    **dict.fromkeys(["dataset", "software", "figure", "map"], "data"),
    **dict.fromkeys(["webpage", "post", "post-weblog"], "web"),
    **dict.fromkeys(
        [
            "broadcast",
            "graphic",
            "interview",
            "motion_picture",
            "musical_score",
            "performance",
            "song",
        ],
        "media",
    ),
    **dict.fromkeys(
        [
            "bill",
            "hearing",
            "legal_case",
            "legislation",
            "patent",
            "regulation",
            "standard",
            "treaty",
        ],
        "legal",
    ),
}


def family(type_value):
    """Return the family key for a stored type, ``"report"`` when unknown."""
    return TYPE_FAMILY.get(type_value, "report")


def variant(value=None, **kwargs):
    """Return the badge colour for a stored type."""
    return FAMILIES[family(value)][1]


def icon(value=None, **kwargs):
    """Return the icon name for a stored type."""
    return FAMILIES[family(value)][2]
