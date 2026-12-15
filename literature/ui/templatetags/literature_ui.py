"""Template filters the catalogue's own components read."""

from django import template

from literature.ui import kinds
from literature.ui.contributors import name_text
from literature.ui.dates import PlainDate

register = template.Library()
register.filter("name_text", name_text)
register.filter("type_variant", kinds.variant)
register.filter("type_icon", kinds.icon)


@register.filter
def plain_date(item_date):
    """Return a stored date in plain words: "4\u20139 Dec 2017", "Dec 2017" or "2017".

    Args:
        item_date: An ``ItemDate``.

    Returns:
        The date at the precision it was stored, or the text it was imported as.
    """
    return PlainDate(item_date).text()


#: How many names a reference card prints before it collapses the rest.
CARD_NAMES = 6


@register.filter
def highlighted_after_card_names(names, highlight):
    """Return the highlighted names a card cuts off, each with its place in the list.

    Args:
        names: Every name credited on the reference, in order.
        highlight: Primary keys of the names to set in bold.

    Returns:
        ``(position, name)`` pairs for the highlighted names past the card's limit.
    """
    highlight = highlight or []
    return [
        (position, name)
        for position, name in enumerate(names, start=1)
        if position > CARD_NAMES and name.pk in highlight
    ]
