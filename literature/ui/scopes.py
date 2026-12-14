"""What a page about one contributor, journal or publisher says about its references.

A contributor, a journal and a publisher each scope the catalogue to the references
they hold. Journals and publishers have no model: a journal is the "published in" text
of the article types and a publisher is the publisher text, matched as stored, ignoring
case, so the same journal written two ways is two pages.
"""

from dataclasses import dataclass
from urllib.parse import urlencode

from django.db.models import Count, Max, Min, Q
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from literature.choices import ItemType
from literature.models import Item, ItemName, Name
from literature.ui import kinds
from literature.ui.contributors import name_text
from literature.ui.filters import annotate_issued

#: The item types whose "published in" text names a journal.
JOURNAL_TYPES = (
    ItemType.ARTICLE,
    ItemType.ARTICLE_JOURNAL,
    ItemType.ARTICLE_MAGAZINE,
    ItemType.ARTICLE_NEWSPAPER,
    ItemType.REVIEW,
    ItemType.REVIEW_BOOK,
)


@dataclass(frozen=True)
class VenueKind:
    """One kind of venue: which stored text names it and how its pages are addressed.

    Attributes:
        slug: The kind's name in addresses and picker requests.
        field: The ``Item`` field whose text names a venue of this kind.
        title: The heading of the kind's index page.
        singular: What one venue of this kind is called.
        lead: The sentence under the index page's heading.
        icon: The icon beside the venue's heading.
        index_name: The URL name of the index page.
        detail_name: The URL name of one venue's page.
    """

    slug: str
    field: str
    title: str
    singular: str
    lead: str
    icon: str
    index_name: str
    detail_name: str


JOURNAL = VenueKind(
    slug="journal",
    field="container_title",
    title=_("Journals"),
    singular=_("Journal"),
    lead=_(
        "Every journal, magazine and newspaper the catalogue's articles appeared in."
    ),
    icon="document",
    index_name="literature:journal-index",
    detail_name="literature:journal-detail",
)
PUBLISHER = VenueKind(
    slug="publisher",
    field="publisher",
    title=_("Publishers"),
    singular=_("Publisher"),
    lead=_("Every publisher, institution and repository named in the catalogue."),
    icon="bookmark",
    index_name="literature:publisher-index",
    detail_name="literature:publisher-detail",
)
VENUE_KINDS = {kind.slug: kind for kind in (JOURNAL, PUBLISHER)}


def venue_q(kind, name=None):
    """Return the filter for the references one kind of venue holds.

    Args:
        kind: The ``VenueKind``.
        name: One venue's stored text, matched ignoring case. Every venue of the kind
            when omitted.

    Returns:
        A ``Q`` over ``Item``.
    """
    scope = Q(type__in=JOURNAL_TYPES) if kind is JOURNAL else Q()
    if name is None:
        return scope & ~Q(**{kind.field: ""})
    return scope & Q(**{f"{kind.field}__iexact": name})


def venue_url(kind, name):
    """Return the address of one venue's page."""
    return reverse(kind.detail_name) + "?" + urlencode({"name": name})


def scope_summary(items):
    """Summarise the references a page is about, for its heading and its bars.

    Args:
        items: The ``Item`` queryset the page lists.

    Returns:
        ``count``, the first and last ``years`` an issued date begins in (``None`` when
        no reference carries one) and ``types``, one entry per type held, most first,
        with its label, count, share of the whole and badge colour.
    """
    members = Item.objects.filter(pk__in=items.order_by().values("pk"))
    years = annotate_issued(members).aggregate(
        first=Min("issued__year"), last=Max("issued__year")
    )
    held = list(members.values("type").annotate(n=Count("pk")).order_by("-n", "type"))
    count = sum(row["n"] for row in held)
    labels = dict(ItemType.choices)
    return {
        "count": count,
        "first_year": years["first"],
        "last_year": years["last"],
        "types": [
            {
                "label": labels.get(row["type"], row["type"]),
                "count": row["n"],
                "percent": round(100 * row["n"] / count),
                "variant": kinds.variant(row["type"]),
            }
            for row in held
        ],
    }


def facet_url(of, scope, value, **extra):
    """Return the address of the JSON a sidebar picker searches.

    Args:
        of: What to list: ``"people"``, ``"journal"`` or ``"publisher"``.
        scope: What the list is within: ``"contributor"``, ``"journal"`` or
            ``"publisher"``.
        value: The scope's key: a name's primary key, or a venue's stored text.
        **extra: Further query parameters.

    Returns:
        The picker's address.
    """
    query = urlencode({"of": of, "scope": scope, "value": value, **extra})
    return reverse("literature:facets") + "?" + query


def people_in(items, exclude=()):
    """Count the names credited on ``items``, most credited first.

    Each name record is its own entry: names are never merged (ADR 0017).

    Args:
        items: The ``Item`` queryset to look within.
        exclude: Primary keys of the names to leave out.

    Returns:
        ``(name, count)`` pairs, ``count`` being the references the name is credited on.
    """
    credited = (
        ItemName.objects.filter(item__in=items.order_by().values("pk"))
        .exclude(name__in=exclude)
        .values("name")
        .annotate(held=Count("item", distinct=True))
    )
    held = {row["name"]: row["held"] for row in credited}
    names = [(name, held[name.pk]) for name in Name.objects.filter(pk__in=held)]
    return sorted(names, key=lambda pair: (-pair[1], name_text(pair[0])))


def venues_in(items, kind):
    """Count the venues of ``kind`` that ``items`` appeared in, most held first.

    Venues spelled alike but for case are one, shown as the spelling that sorts last.

    Args:
        items: The ``Item`` queryset to look within.
        kind: The ``VenueKind`` to list.

    Returns:
        ``(name, count)`` pairs.
    """
    rows = (
        Item.objects.filter(pk__in=items.order_by().values("pk"))
        .filter(venue_q(kind))
        .annotate(venue_key=Lower(kind.field))
        .values("venue_key")
        .annotate(held=Count("pk"), spelled=Max(kind.field))
        .order_by("-held", "venue_key")
    )
    return [(row["spelled"], row["held"]) for row in rows]
