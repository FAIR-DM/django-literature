"""What the editor and the reference page show for each reference type, and what they call it.

People add a handful of types almost all the time, so those get a hand-picked set of fields in
the order a citation reads them. Every other type falls back to the package's own type groups.
"""

from django.utils.translation import gettext_lazy as _

from literature.ui import kinds
from literature.ui.fieldgroups import GROUPS, TYPE_DATE_SLOTS, TYPE_GROUPS

#: Plain labels and a line of help, for a person rather than for CSL.
LABELS = {
    "title": (_("Title"), ""),
    "title_short": (_("Short title"), _("A shorter form some styles print.")),
    "original_title": (_("Original title"), _("The title in its original language, for a translation.")),
    "container_title": (_("Published in"), ""),
    "container_title_short": (_("Short journal or book title"), _("As some styles print it.")),
    "journal_abbreviation": (_("Journal abbreviation"), _("As styles print it, such as Phys. Rev. Lett.")),
    "collection_title": (_("Series"), _("A series the work belongs to.")),
    "collection_number": (_("Number in series"), ""),
    "volume_title": (_("Volume title"), ""),
    "volume_title_short": (_("Short volume title"), ""),
    "part_title": (_("Part title"), ""),
    "reviewed_title": (_("Title of the reviewed work"), ""),
    "reviewed_genre": (_("Reviewed work type"), ""),
    "abstract": (_("Abstract"), ""),
    "note": (_("Note"), _("Printed by some styles, such as extra publication details.")),
    "annote": (_("Your annotation"), _("For your own notes. Not part of the citation.")),
    "publisher": (_("Publisher"), ""),
    "publisher_place": (_("Place"), _("Where the publisher is based.")),
    "original_publisher": (_("Original publisher"), ""),
    "original_publisher_place": (_("Original place"), ""),
    "event_title": (_("Event"), _("The conference, meeting or exhibition.")),
    "event_place": (_("Event location"), ""),
    "volume": (_("Volume"), ""),
    "issue": (_("Issue"), ""),
    "page": (_("Pages"), _("A page or a range, such as 379–423.")),
    "page_first": (_("First page"), ""),
    "number": (_("Number"), ""),
    "number_of_pages": (_("Number of pages"), ""),
    "number_of_volumes": (_("Number of volumes"), ""),
    "edition": (_("Edition"), _("Such as 2nd, or Revised.")),
    "version": (_("Version"), ""),
    "chapter_number": (_("Chapter"), ""),
    "section": (_("Section"), ""),
    "part": (_("Part"), ""),
    "supplement": (_("Supplement"), ""),
    "printing": (_("Printing"), ""),
    "status": (_("Status"), _("Only for unpublished work, such as in press or forthcoming.")),
    "medium": (_("Medium"), _("Such as CD-ROM, or Online.")),
    "genre": (_("Type"), ""),
    "language": (_("Language"), _("A language code, such as en or de.")),
    "archive": (_("Archive"), ""),
    "archive_collection": (_("Collection in the archive"), ""),
    "archive_location": (_("Location in the archive"), _("Box, folder or shelf mark.")),
    "archive_place": (_("Archive location"), ""),
    "authority": (_("Authority"), _("The court, legislature or body that issued it.")),
    "jurisdiction": (_("Jurisdiction"), ""),
    "call_number": (_("Call number"), _("The library's shelf mark.")),
    "dimensions": (_("Dimensions"), _("Size or running time.")),
    "division": (_("Division"), ""),
    "scale": (_("Scale"), _("Such as 1:50,000.")),
    "source": (_("Source"), _("Where you found this record, such as a database.")),
    "references": (_("References"), _("Cross-references, for legal material.")),
    "keyword": (_("Keywords"), ""),
}

#: Labels that read differently for a type. Anything not named keeps its own label.
TYPE_LABELS = {
    "article-journal": {"container_title": _("Journal")},
    "article-magazine": {"container_title": _("Magazine")},
    "article-newspaper": {"container_title": _("Newspaper"), "section": _("Section of the paper")},
    "review": {"container_title": _("Journal")},
    "review-book": {"container_title": _("Journal")},
    "chapter": {"container_title": _("Book title"), "chapter_number": _("Chapter number")},
    "entry-encyclopedia": {"container_title": _("Encyclopedia")},
    "entry-dictionary": {"container_title": _("Dictionary")},
    "entry": {"container_title": _("Reference work")},
    "paper-conference": {"container_title": _("Proceedings")},
    "webpage": {"container_title": _("Website"), "publisher": _("Site owner")},
    "post-weblog": {"container_title": _("Blog")},
    "post": {"container_title": _("Forum or platform")},
    "report": {
        "container_title": _("Series"),
        "publisher": _("Institution"),
        "number": _("Report number"),
        "genre": _("Report type"),
    },
    "thesis": {"publisher": _("University"), "genre": _("Thesis type")},
    "dataset": {"publisher": _("Repository"), "container_title": _("Collection")},
    "software": {"publisher": _("Publisher or repository")},
    "patent": {"number": _("Patent number"), "authority": _("Patent office")},
    "standard": {"number": _("Standard number"), "authority": _("Standards body")},
    "bill": {"number": _("Bill number")},
    "motion_picture": {"publisher": _("Distributor")},
    "song": {"container_title": _("Album")},
}

#: Placeholders that show the shape of a good answer.
TYPE_PLACEHOLDERS = {
    "thesis": {"genre": _("PhD thesis")},
    "report": {"genre": _("Technical report")},
}

#: The fields a common type shows straight away, in reading order. Rows of widths in twelfths.
PRIMARY = {
    "article-journal": [[("container_title", 12)], [("volume", 3), ("issue", 3), ("page", 6)]],
    "article-magazine": [[("container_title", 12)], [("volume", 3), ("issue", 3), ("page", 6)]],
    "article-newspaper": [[("container_title", 8), ("section", 4)], [("page", 6), ("publisher_place", 6)]],
    "review": [[("container_title", 12)], [("volume", 3), ("issue", 3), ("page", 6)], [("reviewed_title", 12)]],
    "review-book": [[("container_title", 12)], [("volume", 3), ("issue", 3), ("page", 6)], [("reviewed_title", 12)]],
    "book": [[("publisher", 7), ("publisher_place", 5)], [("edition", 4), ("number_of_pages", 4), ("collection_title", 4)]],
    "chapter": [[("container_title", 12)], [("page", 4), ("chapter_number", 3), ("edition", 5)], [("publisher", 7), ("publisher_place", 5)]],
    "entry-encyclopedia": [[("container_title", 12)], [("volume", 3), ("page", 4), ("edition", 5)], [("publisher", 7), ("publisher_place", 5)]],
    "entry-dictionary": [[("container_title", 12)], [("volume", 3), ("page", 4), ("edition", 5)], [("publisher", 7), ("publisher_place", 5)]],
    "paper-conference": [[("container_title", 12)], [("event_title", 7), ("event_place", 5)], [("page", 4), ("publisher", 8)]],
    "report": [[("publisher", 7), ("publisher_place", 5)], [("number", 4), ("genre", 8)], [("container_title", 12)]],
    "thesis": [[("genre", 5), ("publisher", 7)], [("publisher_place", 6), ("number_of_pages", 6)]],
    "dataset": [[("publisher", 8), ("version", 4)], [("container_title", 12)]],
    "software": [[("publisher", 8), ("version", 4)], [("medium", 12)]],
    "webpage": [[("container_title", 7), ("publisher", 5)]],
    "post-weblog": [[("container_title", 12)]],
    "post": [[("container_title", 12)]],
    "manuscript": [[("archive", 7), ("archive_location", 5)], [("genre", 12)]],
    "map": [[("publisher", 7), ("publisher_place", 5)], [("scale", 6), ("dimensions", 6)]],
    "patent": [[("number", 6), ("authority", 6)], [("jurisdiction", 12)]],
    "standard": [[("number", 6), ("authority", 6)], [("publisher", 12)]],
    "classic": [[("original_publisher", 7), ("original_publisher_place", 5)], [("archive", 12)]],
}

#: Fields that never go in "Where and when" because they have their own place on the page.
OWN_PLACE = {"title", "abstract", "keyword", "annote"}

#: The details a record of each type is expected to hold, for the "complete this record" prompt.
EXPECTED = {
    "article-journal": ["author", "issued", "container_title", "volume", "page", "DOI"],
    "article-magazine": ["author", "issued", "container_title", "page"],
    "article-newspaper": ["author", "issued", "container_title", "URL"],
    "book": ["author|editor", "issued", "publisher", "ISBN"],
    "chapter": ["author", "issued", "container_title", "editor", "page", "publisher"],
    "paper-conference": ["author", "issued", "container_title|event_title", "page|DOI"],
    "report": ["author", "issued", "publisher", "number|URL"],
    "thesis": ["author", "issued", "publisher", "genre"],
    "dataset": ["author", "issued", "publisher", "DOI|URL", "version"],
    "software": ["author", "issued", "version", "DOI|URL"],
    "webpage": ["title", "URL", "accessed", "container_title"],
    "post-weblog": ["author", "issued", "URL", "container_title"],
    "entry-encyclopedia": ["author", "issued", "container_title", "publisher"],
    "review-book": ["author", "issued", "container_title", "reviewed_title"],
}

#: The types offered as tiles when entering a reference by hand.
COMMON_TYPES = [
    "article-journal",
    "book",
    "chapter",
    "paper-conference",
    "report",
    "thesis",
    "dataset",
    "software",
    "webpage",
]

#: The dates each common type shows beside "Published", on top of the package's own map.
DATE_LABELS = {
    "issued": _("Published"),
    "available-date": _("Online first"),
    "accessed": _("Accessed"),
    "event-date": _("Event date"),
    "original-date": _("First published"),
    "submitted": _("Submitted"),
}

#: The roles each type usually credits, the first being the role a new row starts with. CSL
#: publishes no such table; this one follows the role definitions in the CSL 1.0.2 specification
#: (Appendix IV, name variables) and how citation styles print each type. A thesis credits its
#: author alone: CSL has no supervisor or examiner role. Any role stays available under "Other".
TYPE_ROLES = {
    "article": ["author"],
    "article-journal": ["author"],
    "article-magazine": ["author"],
    "article-newspaper": ["author"],
    "bill": ["author"],
    "book": ["author", "editor", "translator", "illustrator"],
    "broadcast": ["director", "host", "guest", "producer", "script-writer"],
    "chapter": ["author", "editor", "container-author", "translator"],
    "classic": ["author", "editor", "translator"],
    "collection": ["editor", "curator", "compiler"],
    "dataset": ["author", "contributor"],
    "document": ["author", "editor"],
    "entry": ["author", "editor"],
    "entry-dictionary": ["author", "editor"],
    "entry-encyclopedia": ["author", "editor"],
    "event": ["organizer", "chair"],
    "figure": ["author", "illustrator"],
    "graphic": ["author", "illustrator"],
    "hearing": ["author"],
    "interview": ["author", "interviewer"],
    "legal_case": ["author"],
    "legislation": ["author"],
    "manuscript": ["author", "editor", "translator"],
    "map": ["author", "editor"],
    "motion_picture": ["director", "producer", "script-writer", "performer"],
    "musical_score": ["composer", "editor"],
    "pamphlet": ["author"],
    "paper-conference": ["author", "editor"],
    "patent": ["author"],
    "performance": ["performer", "director", "composer"],
    "periodical": ["editor", "editorial-director"],
    "personal_communication": ["author", "recipient"],
    "post": ["author"],
    "post-weblog": ["author"],
    "regulation": ["author"],
    "report": ["author", "editor", "contributor"],
    "review": ["author", "reviewed-author"],
    "review-book": ["author", "reviewed-author"],
    "software": ["author", "contributor"],
    "song": ["performer", "composer", "author"],
    "speech": ["author"],
    "standard": ["author", "editor"],
    "thesis": ["author"],
    "treaty": ["author"],
    "webpage": ["author"],
}

ROLE_PLURAL = {
    "author": _("Authors"),
    "editor": _("Edited by"),
    "translator": _("Translated by"),
    "container-author": _("Book by"),
    "collection-editor": _("Series edited by"),
    "director": _("Directed by"),
    "illustrator": _("Illustrated by"),
    "compiler": _("Compiled by"),
    "curator": _("Curated by"),
    "reviewed-author": _("Reviewed work by"),
    "contributor": _("With contributions by"),
}


def field_group():
    return {name: group for group, names in GROUPS.items() for name in names}


def editor_config():
    """Everything the editor needs to lay out any type, as JSON-ready data."""
    from literature.choices import DateType, ItemType, NameRole

    from .state import SCALAR_FIELDS, csl_field_keys

    type_groups = []
    for fam, family_info in kinds.FAMILIES.items():
        fam_label = family_info[0]
        members = [
            {"value": v, "label": str(l)}
            for v, l in sorted(ItemType.choices, key=lambda c: str(c[1]))
            if kinds.family(v) == fam
        ]
        type_groups.append({"label": str(fam_label), "types": members})
    return {
        "typeGroupsForSelect": type_groups,
        "fields": {
            name: {"label": str(LABELS.get(name, (name, ""))[0]), "help": str(LABELS.get(name, ("", ""))[1])}
            for name in SCALAR_FIELDS
        },
        "typeLabels": {t: {k: str(v) for k, v in d.items()} for t, d in TYPE_LABELS.items()},
        "typePlaceholders": {t: {k: str(v) for k, v in d.items()} for t, d in TYPE_PLACEHOLDERS.items()},
        "primary": PRIMARY,
        "typeGroups": {str(t): sorted(g) for t, g in TYPE_GROUPS.items()},
        "groups": {g: list(names) for g, names in GROUPS.items()},
        "typeDates": {str(t): sorted(str(s) for s in slots) for t, slots in TYPE_DATE_SLOTS.items()},
        "typeRoles": TYPE_ROLES,
        "types": [{"value": v, "label": str(l), "icon": kinds.icon(v), "variant": kinds.variant(v)} for v, l in ItemType.choices],
        "commonTypes": COMMON_TYPES,
        "roles": [{"value": v, "label": str(l)} for v, l in NameRole.choices],
        "dates": [{"value": v, "label": str(DATE_LABELS.get(v, l))} for v, l in DateType.choices],
        "identifierTypes": ["DOI", "URL", "ISBN", "ISSN", "PMID", "PMCID"],
        "cslKeys": csl_field_keys(),
        "ownPlace": sorted(OWN_PLACE),
    }
