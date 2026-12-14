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
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

from literature.choices import ItemType
from literature.models import Item, Name
from literature.ui import kinds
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
        types: The item types whose text names a venue of this kind, or ``None`` for
        any.
    """

    slug: str
    field: str
    title: str | Promise
    singular: str | Promise
    lead: str | Promise
    icon: str
    index_name: str
    detail_name: str
    types: tuple[str, ...] | None = None

    def q(self, name=None):
        """Return the filter for the references this kind of venue holds.

        Args:
            name: One venue's stored text, matched ignoring case. Every venue of the
                kind when omitted.

        Returns:
            A ``Q`` over ``Item``.
        """
        scope = Q() if self.types is None else Q(type__in=self.types)
        if name is None:
            return scope & ~Q(**{self.field: ""})
        return scope & Q(**{f"{self.field}__iexact": name})

    def url(self, name):
        """Return the address of one venue's page."""
        return reverse(self.detail_name) + "?" + urlencode({"name": name})

    def venues_in(self, items, search="", *, newest_first=False):
        """Count the venues of this kind that ``items`` appeared in, most held first.

        Venues spelled alike but for case are one, shown as the spelling that sorts
        last.

        Args:
            items: The ``Item`` queryset to look within.
            search: Keep only the venues whose text holds this, ignoring case.
            newest_first: Break ties by the newest reference each venue holds, not by
                its text.

        Returns:
            ``(name, count)`` pairs; ties are in alphabetical order.
        """
        rows = (
            Item.objects.filter(pk__in=items.order_by().values("pk"))
            .filter(self.q())
            .filter(**{f"{self.field}__icontains": search})
            .annotate(venue_key=Lower(self.field))
            .values("venue_key")
            .annotate(held=Count("pk"), spelled=Max(self.field), newest=Max("created"))
            .order_by("-held", "-newest" if newest_first else "spelled", "spelled")
        )
        return [(row["spelled"], row["held"]) for row in rows]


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
    types=JOURNAL_TYPES,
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
        ``(name, count)`` pairs, ``count`` being the references the name is credited on. Ties
        are in the order the names appear on the newest references first.
    """
    names = (
        Name.objects.filter(item_names__item__in=items.order_by().values("pk"))
        .exclude(pk__in=exclude)
        .annotate(
            held=Count("item_names__item", distinct=True),
            newest=Max("item_names__item__created"),
            first_credit=Min("item_names__pk"),
        )
    )
    ranked = sorted(
        names,
        key=lambda name: (-name.held, -name.newest.timestamp(), name.first_credit),
    )
    return [(name, name.held) for name in ranked]
