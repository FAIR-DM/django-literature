"""The item-type-to-field mapping the write form scopes itself by."""

from django.utils.translation import gettext_lazy as _

from literature.choices import DateType, IdentifierType, ItemType, NameRole

#: Field membership, one field in exactly one group. CSL publishes no type-to-field
#: mapping, so this one is authored here at group level rather than field level
#: (docs/adr/0020-the-item-type-field-mapping-is-ours.md).
#: It governs presentation, never what can be stored.
GROUPS: dict[str, tuple[str, ...]] = {
    "core": ("type", "citation_key", "title", "abstract"),
    "general": (
        "note",
        "annote",
        "keyword",
        "language",
        "status",
        "source",
        "call_number",
    ),
    "titles": (
        "title_short",
        "original_title",
        "part_title",
        "volume_title",
        "volume_title_short",
    ),
    "container": (
        "container_title",
        "container_title_short",
        "journal_abbreviation",
        "collection_title",
        "collection_number",
    ),
    "publication": (
        "publisher",
        "publisher_place",
        "edition",
        "medium",
        "genre",
        "version",
    ),
    "original": ("original_publisher", "original_publisher_place"),
    "numbering": (
        "volume",
        "issue",
        "page",
        "page_first",
        "number",
        "number_of_pages",
        "number_of_volumes",
        "chapter_number",
        "section",
        "part",
        "supplement",
        "printing",
    ),
    "event": ("event_title", "event_place"),
    "review": ("reviewed_title", "reviewed_genre"),
    "legal": ("authority", "jurisdiction", "division", "references"),
    "archive": ("archive", "archive_collection", "archive_location", "archive_place"),
    "physical": ("dimensions", "scale"),
}

#: User-visible group headings. Not annotated ``dict[str, str]``: ``gettext_lazy``
#: returns a lazy proxy, which mypy rejects as a ``str``.
GROUP_LABELS = {
    "core": _("Core"),
    "general": _("General"),
    "titles": _("Alternate titles"),
    "container": _("Published in"),
    "publication": _("Publication"),
    "original": _("Original publication"),
    "numbering": _("Numbering and pagination"),
    "event": _("Event"),
    "review": _("Reviewed work"),
    "legal": _("Legal"),
    "archive": _("Archive"),
    "physical": _("Physical description"),
}

#: Groups each type shows beyond ``core`` and ``general``; the code beside each entry is
#: the criterion that decided it, applied in this order:
#:
#: - C1: the type's definition in CSL's Appendix III names the group.
#: - C2: a variable's definition in Appendix IV is written in terms of the type, so the
#:   group holding that variable is used.
#: - C2a: a type that sits inside a container takes ``container``, not ``numbering``
#:   alone, since a page range without the thing it is in is not a usable form.
#: - C3: ``archive``, for the types whose subject is a held object.
#: - C4: ``numbering``, where the type is or sits inside a numbered sequence. C4a is a
#:   periodical article with its own volume, issue and page; C4b one embedded in a
#:   paginated host; C4c one identified by an official or report number.
#: - C5: ``original``, where republication or translation is ordinary for the type.
#: - C6: otherwise the group is not used. Absence is the default, so the form stays
#:   short.
#: ``titles`` is assigned to no type, so it is reached only through "Show every field".
TYPE_GROUPS: dict[str, frozenset[str]] = {
    ItemType.ARTICLE: frozenset({"numbering"}),  # C4a
    ItemType.ARTICLE_JOURNAL: frozenset({"container", "numbering"}),  # C2 + C2a + C4a
    ItemType.ARTICLE_MAGAZINE: frozenset({"container", "numbering"}),  # C2a + C4a
    ItemType.ARTICLE_NEWSPAPER: frozenset({"container", "numbering"}),  # C2 + C2a + C4a
    ItemType.BILL: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.BOOK: frozenset(
        {"container", "publication", "original", "numbering"}
    ),  # C1 + C2 + C5
    ItemType.BROADCAST: frozenset({"container", "publication"}),  # C1
    ItemType.CHAPTER: frozenset({"container", "numbering"}),  # C2 + C2a + C4b
    ItemType.CLASSIC: frozenset({"archive", "original"}),  # C3 + C5
    ItemType.COLLECTION: frozenset({"archive"}),  # C3
    ItemType.DATASET: frozenset(),  # C6
    ItemType.DOCUMENT: frozenset(),  # C6
    ItemType.ENTRY: frozenset({"container", "numbering"}),  # C2a + C4b
    ItemType.ENTRY_DICTIONARY: frozenset({"container", "numbering"}),  # C2a + C4b
    ItemType.ENTRY_ENCYCLOPEDIA: frozenset({"container", "numbering"}),  # C2a + C4b
    ItemType.EVENT: frozenset({"event"}),  # C2
    ItemType.FIGURE: frozenset({"archive", "publication"}),  # C3 + C1
    ItemType.GRAPHIC: frozenset({"archive", "publication"}),  # C3 + C1
    ItemType.HEARING: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.INTERVIEW: frozenset(),  # C6
    ItemType.LEGAL_CASE: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.LEGISLATION: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.MANUSCRIPT: frozenset({"archive"}),  # C3
    ItemType.MAP: frozenset({"physical"}),  # C2
    ItemType.MOTION_PICTURE: frozenset({"container"}),  # C1
    ItemType.MUSICAL_SCORE: frozenset(),  # C6
    ItemType.PAMPHLET: frozenset({"archive"}),  # C3
    ItemType.PAPER_CONFERENCE: frozenset(
        {"container", "event", "numbering"}
    ),  # C2 + C2a + C4b
    ItemType.PATENT: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.PERFORMANCE: frozenset({"event"}),  # C2
    ItemType.PERIODICAL: frozenset(),  # C6
    ItemType.PERSONAL_COMMUNICATION: frozenset({"archive"}),  # C3
    ItemType.POST: frozenset(),  # C6
    ItemType.POST_WEBLOG: frozenset(),  # C6
    ItemType.REGULATION: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.REPORT: frozenset({"container", "numbering"}),  # C1 + C4c
    ItemType.REVIEW: frozenset({"container", "review", "numbering"}),  # C2 + C2a + C4b
    ItemType.REVIEW_BOOK: frozenset(
        {"container", "review", "numbering"}
    ),  # C2 + C2a + C4b
    ItemType.SOFTWARE: frozenset({"publication"}),  # C2
    ItemType.SONG: frozenset({"container", "numbering"}),  # C1 + C2
    ItemType.SPEECH: frozenset({"container", "event", "publication"}),  # C2 + C1
    ItemType.STANDARD: frozenset({"numbering"}),  # C4c
    ItemType.THESIS: frozenset({"publication"}),  # C1
    ItemType.TREATY: frozenset({"legal", "numbering"}),  # C2 + C4c
    ItemType.WEBPAGE: frozenset({"container"}),  # C1
}

#: Date slots that lead for each type beyond ``issued``, which is always on; the code
#: beside each entry is the criterion that decided it, taken from Appendix III (the
#: types) and Appendix IV (the date variables) alone. This is a mapping of its own
#: because ``GROUPS`` is flattened into the form's fields, which only model columns
#: can be.
#:
#: - DC1: ``accessed``, where Appendix III's definition of the type uses the word
#:   "online".
#: - DC2: ``available-date``, where Appendix IV's definition of ``available-date`` names
#:   the type by example.
#: - DC3: ``event-date``, where the type carries ``event`` in ``TYPE_GROUPS``.
#: - DC4: ``original-date``, where the type carries ``original`` in ``TYPE_GROUPS``.
#: - DC5: ``submitted``, where Appendix IV's definition of ``submitted`` names the type
#:   by example.
#: - DC6: otherwise ``issued`` alone.
TYPE_DATE_SLOTS: dict[str, frozenset[str]] = {
    ItemType.ARTICLE: frozenset(),  # DC6
    ItemType.ARTICLE_JOURNAL: frozenset({DateType.AVAILABLE_DATE}),  # DC2
    ItemType.ARTICLE_MAGAZINE: frozenset(),  # DC6
    ItemType.ARTICLE_NEWSPAPER: frozenset(),  # DC6
    ItemType.BILL: frozenset(),  # DC6
    ItemType.BOOK: frozenset({DateType.ORIGINAL_DATE}),  # DC4
    ItemType.BROADCAST: frozenset(),  # DC6
    ItemType.CHAPTER: frozenset(),  # DC6
    ItemType.CLASSIC: frozenset({DateType.ORIGINAL_DATE}),  # DC4
    ItemType.COLLECTION: frozenset(),  # DC6
    ItemType.DATASET: frozenset(),  # DC6
    ItemType.DOCUMENT: frozenset(),  # DC6
    ItemType.ENTRY: frozenset(),  # DC6
    ItemType.ENTRY_DICTIONARY: frozenset(),  # DC6
    ItemType.ENTRY_ENCYCLOPEDIA: frozenset(),  # DC6
    ItemType.EVENT: frozenset({DateType.EVENT_DATE}),  # DC3
    ItemType.FIGURE: frozenset(),  # DC6
    ItemType.GRAPHIC: frozenset(),  # DC6
    ItemType.HEARING: frozenset(),  # DC6
    ItemType.INTERVIEW: frozenset(),  # DC6
    ItemType.LEGAL_CASE: frozenset(),  # DC6
    ItemType.LEGISLATION: frozenset(),  # DC6
    ItemType.MANUSCRIPT: frozenset({DateType.SUBMITTED}),  # DC5
    ItemType.MAP: frozenset(),  # DC6
    ItemType.MOTION_PICTURE: frozenset(),  # DC6
    ItemType.MUSICAL_SCORE: frozenset(),  # DC6
    ItemType.PAMPHLET: frozenset(),  # DC6
    ItemType.PAPER_CONFERENCE: frozenset({DateType.EVENT_DATE}),  # DC3
    ItemType.PATENT: frozenset(),  # DC6
    ItemType.PERFORMANCE: frozenset({DateType.EVENT_DATE}),  # DC3
    ItemType.PERIODICAL: frozenset(),  # DC6
    ItemType.PERSONAL_COMMUNICATION: frozenset(),  # DC6
    ItemType.POST: frozenset({DateType.ACCESSED}),  # DC1
    ItemType.POST_WEBLOG: frozenset(),  # DC6
    ItemType.REGULATION: frozenset(),  # DC6
    ItemType.REPORT: frozenset(),  # DC6
    ItemType.REVIEW: frozenset(),  # DC6
    ItemType.REVIEW_BOOK: frozenset(),  # DC6
    ItemType.SOFTWARE: frozenset(),  # DC6
    ItemType.SONG: frozenset(),  # DC6
    ItemType.SPEECH: frozenset({DateType.EVENT_DATE}),  # DC3
    ItemType.STANDARD: frozenset(),  # DC6
    ItemType.THESIS: frozenset(),  # DC6
    ItemType.TREATY: frozenset({DateType.AVAILABLE_DATE}),  # DC2
    ItemType.WEBPAGE: frozenset({DateType.ACCESSED}),  # DC1
}


class FieldGroups:
    """Lookups over the item-type-to-field mapping above.

    The mapping is data a subclass may extend, the way
    :class:`~literature.ui.contributors.ContributorGroups` is extended, never
    something a project configures at runtime.
    """

    GROUPS = GROUPS
    GROUP_LABELS = GROUP_LABELS
    TYPE_GROUPS = TYPE_GROUPS
    TYPE_DATE_SLOTS = TYPE_DATE_SLOTS

    #: Groups every type carries regardless of its own ``TYPE_GROUPS`` entry.
    ALWAYS_ON = frozenset({"core", "general"})

    @classmethod
    def groups_for(cls, item_type) -> frozenset[str]:
        """Return the group names the form shows by default for ``item_type``.

        Always includes :attr:`ALWAYS_ON`; an unrecognised type resolves to
        just that baseline rather than raising, so a value the store accepts
        but the mapping has no opinion on still renders a form.

        Args:
            item_type: The stored item type value.

        Returns:
            The group names to show.
        """
        return cls.ALWAYS_ON | cls.TYPE_GROUPS.get(item_type, frozenset())

    @classmethod
    def fields_for(cls, group: str) -> tuple[str, ...]:
        """Return the field names belonging to ``group``.

        Args:
            group: A key of :attr:`GROUPS`.

        Returns:
            The field names in the group.
        """
        return cls.GROUPS[group]


#: The roles each type usually credits, the first being the role a new row starts with.
#: CSL publishes no such table; this one follows the role definitions in the CSL 1.0.2
#: specification (Appendix IV, name variables) and how citation styles print each type.
#: A thesis credits its author alone: CSL has no supervisor or examiner role. Any role
#: stays available under "Other".
TYPE_ROLES: dict[str, tuple[str, ...]] = {
    "article": ("author",),
    "article-journal": ("author",),
    "article-magazine": ("author",),
    "article-newspaper": ("author",),
    "bill": ("author",),
    "book": ("author", "editor", "translator", "illustrator"),
    "broadcast": ("director", "host", "guest", "producer", "script-writer"),
    "chapter": ("author", "editor", "container-author", "translator"),
    "classic": ("author", "editor", "translator"),
    "collection": ("editor", "curator", "compiler"),
    "dataset": ("author", "contributor"),
    "document": ("author", "editor"),
    "entry": ("author", "editor"),
    "entry-dictionary": ("author", "editor"),
    "entry-encyclopedia": ("author", "editor"),
    "event": ("organizer", "chair"),
    "figure": ("author", "illustrator"),
    "graphic": ("author", "illustrator"),
    "hearing": ("author",),
    "interview": ("author", "interviewer"),
    "legal_case": ("author",),
    "legislation": ("author",),
    "manuscript": ("author", "editor", "translator"),
    "map": ("author", "editor"),
    "motion_picture": ("director", "producer", "script-writer", "performer"),
    "musical_score": ("composer", "editor"),
    "pamphlet": ("author",),
    "paper-conference": ("author", "editor"),
    "patent": ("author",),
    "performance": ("performer", "director", "composer"),
    "periodical": ("editor", "editorial-director"),
    "personal_communication": ("author", "recipient"),
    "post": ("author",),
    "post-weblog": ("author",),
    "regulation": ("author",),
    "report": ("author", "editor", "contributor"),
    "review": ("author", "reviewed-author"),
    "review-book": ("author", "reviewed-author"),
    "software": ("author", "contributor"),
    "song": ("performer", "composer", "author"),
    "speech": ("author",),
    "standard": ("author", "editor"),
    "thesis": ("author",),
    "treaty": ("author",),
    "webpage": ("author",),
}

#: Plain labels and a line of help, for a person rather than for CSL.
LABELS = {
    "title": (_("Title"), ""),
    "title_short": (_("Short title"), _("A shorter form some styles print.")),
    "original_title": (
        _("Original title"),
        _("The title in its original language, for a translation."),
    ),
    "container_title": (_("Published in"), ""),
    "container_title_short": (
        _("Short journal or book title"),
        _("As some styles print it."),
    ),
    "journal_abbreviation": (
        _("Journal abbreviation"),
        _("As styles print it, such as Phys. Rev. Lett."),
    ),
    "collection_title": (_("Series"), _("A series the work belongs to.")),
    "collection_number": (_("Number in series"), ""),
    "volume_title": (_("Volume title"), ""),
    "volume_title_short": (_("Short volume title"), ""),
    "part_title": (_("Part title"), ""),
    "reviewed_title": (_("Title of the reviewed work"), ""),
    "reviewed_genre": (_("Reviewed work type"), ""),
    "abstract": (_("Abstract"), ""),
    "note": (
        _("Note"),
        _("Printed by some styles, such as extra publication details."),
    ),
    "annote": (
        _("Your annotation"),
        _("For your own notes. Not part of the citation."),
    ),
    "publisher": (_("Publisher"), ""),
    "publisher_place": (_("Place"), _("Where the publisher is based.")),
    "original_publisher": (_("Original publisher"), ""),
    "original_publisher_place": (_("Original place"), ""),
    "event_title": (_("Event"), _("The conference, meeting or exhibition.")),
    "event_place": (_("Event location"), ""),
    "volume": (_("Volume"), ""),
    "issue": (_("Issue"), ""),
    "page": (_("Pages"), _("A page or a range, such as 379\u2013423.")),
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
    "status": (
        _("Status"),
        _("Only for unpublished work, such as in press or forthcoming."),
    ),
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
    "article-newspaper": {
        "container_title": _("Newspaper"),
        "section": _("Section of the paper"),
    },
    "review": {"container_title": _("Journal")},
    "review-book": {"container_title": _("Journal")},
    "chapter": {
        "container_title": _("Book title"),
        "chapter_number": _("Chapter number"),
    },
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

#: The fields a common type shows straight away, in reading order. Rows of widths in
#: twelfths.
PRIMARY = {
    "article-journal": [
        [("container_title", 12)],
        [("volume", 3), ("issue", 3), ("page", 6)],
    ],
    "article-magazine": [
        [("container_title", 12)],
        [("volume", 3), ("issue", 3), ("page", 6)],
    ],
    "article-newspaper": [
        [("container_title", 8), ("section", 4)],
        [("page", 6), ("publisher_place", 6)],
    ],
    "review": [
        [("container_title", 12)],
        [("volume", 3), ("issue", 3), ("page", 6)],
        [("reviewed_title", 12)],
    ],
    "review-book": [
        [("container_title", 12)],
        [("volume", 3), ("issue", 3), ("page", 6)],
        [("reviewed_title", 12)],
    ],
    "book": [
        [("publisher", 7), ("publisher_place", 5)],
        [("edition", 4), ("number_of_pages", 4), ("collection_title", 4)],
    ],
    "chapter": [
        [("container_title", 12)],
        [("page", 4), ("chapter_number", 3), ("edition", 5)],
        [("publisher", 7), ("publisher_place", 5)],
    ],
    "entry-encyclopedia": [
        [("container_title", 12)],
        [("volume", 3), ("page", 4), ("edition", 5)],
        [("publisher", 7), ("publisher_place", 5)],
    ],
    "entry-dictionary": [
        [("container_title", 12)],
        [("volume", 3), ("page", 4), ("edition", 5)],
        [("publisher", 7), ("publisher_place", 5)],
    ],
    "paper-conference": [
        [("container_title", 12)],
        [("event_title", 7), ("event_place", 5)],
        [("page", 4), ("publisher", 8)],
    ],
    "report": [
        [("publisher", 7), ("publisher_place", 5)],
        [("number", 4), ("genre", 8)],
        [("container_title", 12)],
    ],
    "thesis": [
        [("genre", 5), ("publisher", 7)],
        [("publisher_place", 6), ("number_of_pages", 6)],
    ],
    "dataset": [[("publisher", 8), ("version", 4)], [("container_title", 12)]],
    "software": [[("publisher", 8), ("version", 4)], [("medium", 12)]],
    "webpage": [[("container_title", 7), ("publisher", 5)]],
    "post-weblog": [[("container_title", 12)]],
    "post": [[("container_title", 12)]],
    "manuscript": [[("archive", 7), ("archive_location", 5)], [("genre", 12)]],
    "map": [
        [("publisher", 7), ("publisher_place", 5)],
        [("scale", 6), ("dimensions", 6)],
    ],
    "patent": [[("number", 6), ("authority", 6)], [("jurisdiction", 12)]],
    "standard": [[("number", 6), ("authority", 6)], [("publisher", 12)]],
    "classic": [
        [("original_publisher", 7), ("original_publisher_place", 5)],
        [("archive", 12)],
    ],
}

#: Fields that never go in "Where and when" because they have their own place on the
#: page.
OWN_PLACE = {"title", "abstract", "keyword", "annote"}

#: The details a record of each type is expected to hold, for the "complete this record"
#: prompt.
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

#: The order identifiers are listed in on the reference page and the editor, and the
#: order the editor's add buttons offer them; any other kind follows.
IDENTIFIER_ORDER = (
    IdentifierType.DOI,
    IdentifierType.URL,
    IdentifierType.ISBN,
    IdentifierType.ISSN,
    IdentifierType.PMID,
    IdentifierType.PMCID,
)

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


class FieldLabels:
    """What the editor and the reference page call each field, for each reference type.

    A label is the field's own plain wording unless the type reads it differently: a
    journal article's container is its "Journal", a chapter's its "Book title". The
    tables above are data a subclass may extend.
    """

    LABELS = LABELS
    TYPE_LABELS = TYPE_LABELS
    TYPE_PLACEHOLDERS = TYPE_PLACEHOLDERS
    TYPE_ROLES = TYPE_ROLES

    @classmethod
    def label(cls, item_type: str, field: str) -> str:
        """Return the label *field* carries on a reference of *item_type*.

        Args:
            item_type: The stored item type value.
            field: A scalar field of ``Item``.

        Returns:
            The type's own wording when it has one, else the field's plain label,
            else the field name with its underscores read as spaces.
        """
        typed = cls.TYPE_LABELS.get(item_type, {})
        if field in typed:
            return str(typed[field])
        if field in cls.LABELS:
            return str(cls.LABELS[field][0])
        return field.replace("_", " ").capitalize()

    @classmethod
    def help_text(cls, field: str) -> str:
        """Return the line of help under *field*, or an empty string.

        Args:
            field: A scalar field of ``Item``.

        Returns:
            The help line, in words for a person rather than a CSL variable name.
        """
        return str(cls.LABELS.get(field, ("", ""))[1])

    @classmethod
    def placeholder(cls, item_type: str, field: str) -> str:
        """Return the placeholder showing the shape of an answer, or an empty string.

        Args:
            item_type: The stored item type value.
            field: A scalar field of ``Item``.

        Returns:
            The placeholder the type gives the field.
        """
        return str(cls.TYPE_PLACEHOLDERS.get(item_type, {}).get(field, ""))

    @classmethod
    def roles_for(cls, item_type: str) -> tuple[str, ...]:
        """Return the roles a reference of *item_type* usually credits.

        Args:
            item_type: The stored item type value.

        Returns:
            The roles, the first being the one a new contributor row starts with;
            ``author`` alone for a type the table does not name.
        """
        return cls.TYPE_ROLES.get(item_type, (NameRole.AUTHOR.value,))
