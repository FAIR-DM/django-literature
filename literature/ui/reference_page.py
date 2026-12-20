"""What a reference's own page is made of, worked out from the stored reference."""

import re
from functools import cached_property
from itertools import groupby

from django.db.models import Prefetch, Q
from django.utils.translation import gettext_lazy as _

from literature.choices import DateType, IdentifierType, NameRole
from literature.models import Item, ItemName, Name
from literature.ui.contributors import ContributorGroups, spelling_q
from literature.ui.dates import PlainDate
from literature.ui.fieldgroups import (
    DATE_LABELS,
    EXPECTED,
    IDENTIFIER_ORDER,
    FieldLabels,
)
from literature.ui.links import web_url
from literature.ui.scopes import JOURNAL, JOURNAL_TYPES, PUBLISHER
from literature.utils import doi_url

#: How many authors the title block names before it counts the rest.
BYLINE_NAMES = 8

#: How many characters an abstract runs to before the page folds it, about fifteen
#: lines.
ABSTRACT_FOLD = 900

#: How many references each related list holds.
RELATED_LIMIT = 6

#: How many of a reference's authors "More by these authors" matches on. Each
#: spelling adds a term to one query, so the bound keeps a reference with
#: hundreds of authors under the database's limit on expression depth.
RELATED_AUTHORS = 60

#: The rest of the record, under the headings a reader would look for. A field the
#: title block draws as well (status) is listed where a reader expects to find it.
DETAIL_SECTIONS = (
    (
        _("Publication"),
        (
            "edition",
            "number",
            "genre",
            "medium",
            "version",
            "status",
            "number_of_pages",
            "number_of_volumes",
            "chapter_number",
            "page_first",
            "collection_title",
            "collection_number",
            "section",
            "part",
            "supplement",
            "printing",
        ),
    ),
    (
        _("Other titles"),
        (
            "title_short",
            "original_title",
            "container_title_short",
            "journal_abbreviation",
            "volume_title",
            "volume_title_short",
            "part_title",
            "reviewed_title",
            "reviewed_genre",
        ),
    ),
    (_("Original publication"), ("original_publisher", "original_publisher_place")),
    (
        _("Archive and holding"),
        (
            "archive",
            "archive_collection",
            "archive_location",
            "archive_place",
            "call_number",
            "source",
        ),
    ),
    (_("Legal"), ("authority", "jurisdiction", "division", "references")),
    (_("Physical"), ("dimensions", "scale")),
)

#: The order a work's dates are told in.
TIMELINE_ORDER = (
    DateType.SUBMITTED,
    DateType.AVAILABLE_DATE,
    DateType.ISSUED,
    DateType.EVENT_DATE,
    DateType.ORIGINAL_DATE,
    DateType.ACCESSED,
)


class Credits:
    """The people a reference credits: its byline and the other roles under it.

    Args:
        item: The reference, loaded through :meth:`ReferencePage.with_credits`.
    """

    def __init__(self, item):
        self.links = list(item.item_names.all())

    @cached_property
    def authors(self):
        """Return every author, in credited order."""
        return [link.name for link in self.links if link.role == NameRole.AUTHOR]

    @cached_property
    def author_pks(self):
        """Return the primary keys of the authors, for a card to set in bold."""
        return [name.pk for name in self.authors]

    @property
    def shown(self):
        """Return the authors the title block names."""
        return self.authors[:BYLINE_NAMES]

    @property
    def hidden_count(self):
        """Return how many authors the title block counts instead of naming."""
        return max(len(self.authors) - BYLINE_NAMES, 0)

    @cached_property
    def others(self):
        """List the contributors who are not authors, grouped by role.

        Editors come first, then the rest in the order the roles are declared.

        Returns:
            One ``{"role", "label", "names"}`` group per role other than author.
        """
        rank = {role: place for place, role in enumerate(NameRole.values)}
        rank[NameRole.EDITOR] = -1
        rest = sorted(
            (link for link in self.links if link.role != NameRole.AUTHOR),
            key=lambda link: (rank.get(link.role, len(rank)), link.order),
        )
        groups = []
        for role, links in groupby(rest, key=lambda link: link.role):
            names = [link.name for link in links]
            groups.append(
                {
                    "role": role,
                    "label": ContributorGroups.title_label(role, len(names)),
                    "names": names,
                }
            )
        return groups


class ReferencePage:
    """The parts of a reference's page that are worked out rather than stored.

    Every part reads what the reference's own page already loaded through
    :meth:`with_credits`.

    Args:
        item: The reference the page is about.
    """

    def __init__(self, item):
        self.item = item

    @cached_property
    def credits(self):
        """Return the reference's :class:`Credits`."""
        return Credits(self.item)

    @cached_property
    def venue(self):
        """Return where it appeared as ``{"kind", "text", "url"}`` segments.

        The order is the one a citation reads: the journal or book, its volume, issue
        and pages, the publisher, then the event. ``url`` is the venue's own page, or
        empty when the segment has none.
        """
        item = self.item
        segments = []
        if item.container_title:
            url = JOURNAL.url(item.container_title) if self.is_journal else ""
            segments.append(
                {"kind": "container", "text": item.container_title, "url": url}
            )
        numbering = self.numbering
        if numbering:
            segments.append({"kind": "numbering", "text": numbering, "url": ""})
        publisher = ", ".join(
            part for part in (item.publisher, item.publisher_place) if part
        )
        if publisher:
            url = PUBLISHER.url(item.publisher) if item.publisher else ""
            segments.append({"kind": "publisher", "text": publisher, "url": url})
        event = ", ".join(part for part in (item.event_title, item.event_place) if part)
        if event:
            segments.append({"kind": "event", "text": event, "url": ""})
        return segments

    @property
    def is_journal(self):
        """Return whether the reference's container is a journal or similar."""
        return self.item.type in JOURNAL_TYPES

    @property
    def numbering(self):
        """Return the volume, issue and pages as one short phrase."""
        item = self.item
        parts = []
        if item.volume:
            parts.append(_("Vol. %(volume)s") % {"volume": item.volume})
        if item.issue:
            parts.append(_("no. %(issue)s") % {"issue": item.issue})
        if item.page:
            several = re.search("[-\N{EN DASH}]", item.page)
            label = _("pp. %(page)s") if several else _("p. %(page)s")
            parts.append(label % {"page": item.page})
        return ", ".join(str(part) for part in parts)

    @cached_property
    def identifiers(self):
        """Return the identifiers as ``{"type", "value", "href"}``, DOI first.

        ``href`` is where the identifier leads, or ``None`` when it leads nowhere a
        reader could safely follow: a value is linked only when it is a web address,
        or a kind this class knows where to resolve.
        """
        rows = [
            {
                "type": identifier.type,
                "value": identifier.value,
                "href": self.href_for(identifier),
            }
            for identifier in self.item.item_identifiers.all()
        ]
        rank = {kind: place for place, kind in enumerate(IDENTIFIER_ORDER)}
        return sorted(rows, key=lambda row: rank.get(row["type"], len(rank)))

    @staticmethod
    def href_for(identifier):
        """Return where *identifier* leads, or ``None``.

        Args:
            identifier: A stored identifier.

        Returns:
            The address of the identifier's page: the value itself when it is a web
            address, else where its type is resolved. ``None`` for a type with none.
        """
        href = web_url(identifier.value)
        if href is not None:
            return href
        if identifier.type == IdentifierType.DOI:
            return doi_url(identifier.value)
        if identifier.type == IdentifierType.PMID:
            return f"https://pubmed.ncbi.nlm.nih.gov/{identifier.value}/"
        if identifier.type == IdentifierType.PMCID:
            return f"https://www.ncbi.nlm.nih.gov/pmc/articles/{identifier.value}/"
        if identifier.type == IdentifierType.ISBN:
            digits = re.sub("[^0-9Xx]", "", identifier.value)
            return f"https://openlibrary.org/isbn/{digits}"
        return None

    @cached_property
    def open_link(self):
        """Return the identifier "Read online" opens, or ``None`` when none links.

        The DOI when there is one, else a web address, else the first identifier with
        somewhere to go.
        """
        linked = [row for row in self.identifiers if row["href"]]
        for kind in (IdentifierType.DOI, IdentifierType.URL):
            for row in linked:
                if row["type"] == kind:
                    return row
        return linked[0] if linked else None

    @cached_property
    def timeline(self):
        """Return the reference's dates as ``{"slot", "label", "text"}``, in order."""
        rank = {slot: place for place, slot in enumerate(TIMELINE_ORDER)}
        dates = sorted(
            self.item.item_dates.all(),
            key=lambda item_date: rank.get(item_date.date_type, len(rank)),
        )
        return [
            {
                "slot": item_date.date_type,
                "label": DATE_LABELS.get(
                    item_date.date_type, item_date.get_date_type_display()
                ),
                "text": PlainDate(item_date).text(),
            }
            for item_date in dates
        ]

    @property
    def shows_timeline(self):
        """Say whether the reference holds more than one date to line up.

        Returns:
            ``True`` when the timeline has more than one entry.
        """
        return len(self.timeline) > 1

    @cached_property
    def detail_sections(self):
        """Lay out the rest of the record under headings.

        The sections and their order are :data:`DETAIL_SECTIONS`. A section with no
        value to show is left out; a value of ``None``, an empty string or ``False``
        counts as not held.

        Returns:
            The sections as ``{"label", "rows"}`` dicts, in order.
        """
        sections = []
        item = self.item
        for label, names in DETAIL_SECTIONS:
            rows = [
                (FieldLabels.label(item.type, name), getattr(item, name))
                for name in names
                if getattr(item, name) not in (None, "", False)
            ]
            if rows:
                sections.append({"label": label, "rows": rows})
        return sections

    @property
    def abstract_is_long(self):
        """Return whether the abstract is long enough to start folded."""
        return len(self.item.abstract) > ABSTRACT_FOLD

    @cached_property
    def keywords(self):
        """Return the keywords, which the record stores as one separated string."""
        return [
            keyword.strip()
            for keyword in re.split("[,;]", self.item.keyword or "")
            if keyword.strip()
        ]

    @cached_property
    def completion(self):
        """Return what a reference of this type usually holds and this one lacks.

        Each is ``{"label", "anchor"}``: the ``anchor`` is the id of the control in the
        editor that adds it. Where two things would each do (``DOI|URL``), the
        reference is complete when it holds either, and one prompt names both.
        """
        prompts = []
        for wanted in EXPECTED.get(self.item.type, []):
            keys = wanted.split("|")
            if any(self.holds(key) for key in keys):
                continue
            prompts.append(
                {
                    "label": " / ".join(str(self.prompt_label(key)) for key in keys),
                    "anchor": self.anchor_for(keys[0]),
                }
            )
        return prompts

    @cached_property
    def held(self):
        """Return the roles, identifier types and date slots the reference holds."""
        return {
            "roles": {link.role for link in self.item.item_names.all()},
            "identifiers": {
                identifier.type
                for identifier in self.item.item_identifiers.all()
                if identifier.value
            },
            "dates": {
                item_date.date_type
                for item_date in self.item.item_dates.all()
                if item_date.begin or item_date.literal or item_date.raw
            },
        }

    def holds(self, key):
        """Return whether the reference holds *key* (a role, date, id or field).

        Args:
            key: A contributor role, a date slot, an identifier type or a column name.

        Returns:
            Whether something is stored under *key*.
        """
        if key in NameRole.values:
            return key in self.held["roles"]
        if key in DateType.values:
            return key in self.held["dates"]
        if key in IdentifierType.values:
            return key in self.held["identifiers"]
        return bool(getattr(self.item, key, ""))

    def prompt_label(self, key):
        """Return what the prompt calls *key*.

        Args:
            key: A contributor role, a date slot, an identifier type or a column name.

        Returns:
            The words for it: the plural of a role, a date's name, the identifier type
            itself, or the column's label for this reference's type.
        """
        if key in NameRole.values:
            return ContributorGroups.role_label(key, 2)
        if key in DateType.values:
            return _("%(date)s date") % {"date": DATE_LABELS.get(key, key)}
        if key in IdentifierType.values:
            return key
        return FieldLabels.label(self.item.type, key)

    @staticmethod
    def anchor_for(key):
        """Return the id of the editor control that adds *key*.

        Args:
            key: A contributor role, a date slot, an identifier type or a column name.

        Returns:
            The id the edit page gives the control, for a link to open it there.
        """
        if key in NameRole.values:
            return f"contributors-{key}"
        if key in DateType.values:
            return f"date-{key}"
        if key in IdentifierType.values:
            return f"identifier-{key}"
        return f"field-{key}"

    @cached_property
    def by_same_authors(self):
        """Find other references crediting an author spelled the same way.

        Names are never merged (ADR 0017), so this matches on spelling, ignoring case.
        Only the first :data:`RELATED_AUTHORS` authors are matched, so a reference
        with thousands of authors asks the database for a bounded number of
        spellings.

        Returns:
            The other references, as a list.
        """
        spellings = Q(pk__in=[])
        for name in self.credits.authors[:RELATED_AUTHORS]:
            spellings |= spelling_q(name)
        names = Name.objects.filter(spellings)
        return list(
            self.with_credits(
                Item.objects.filter(
                    item_names__name__in=names, item_names__role=NameRole.AUTHOR
                )
            )
            .exclude(pk=self.item.pk)
            .distinct()
            .order_by("-modified")[:RELATED_LIMIT]
        )

    @cached_property
    def in_same_journal(self):
        """Return other references in the same container, leaving out those above."""
        if not self.item.container_title:
            return []
        listed = [related.pk for related in self.by_same_authors]
        return list(
            self.with_credits(
                Item.objects.filter(container_title__iexact=self.item.container_title)
            )
            .exclude(pk__in=[self.item.pk, *listed])
            .order_by("-modified")[:RELATED_LIMIT]
        )

    @staticmethod
    def with_credits(queryset):
        """Prefetch what a reference card draws.

        Args:
            queryset: A queryset of references.

        The names come joined to their credits in one query rather than prefetched
        by id: a prefetch by id lists every name in one condition, which SQLite
        refuses once a reference has around a thousand authors.

        Returns:
            The queryset with the names, dates and identifiers a card reads loaded.
        """
        return queryset.prefetch_related(
            Prefetch("item_names", queryset=ItemName.objects.select_related("name")),
            "item_dates",
            "item_identifiers",
        )
