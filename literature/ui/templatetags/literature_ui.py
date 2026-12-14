"""Template filters the catalogue's own components read."""

from django import template

from literature.ui import kinds
from literature.ui.contributors import name_text as read_name

register = template.Library()

#: How many names a reference card prints before it collapses the rest.
CARD_NAMES = 6


@register.filter
def name_text(name):
    """Return a name as a reader says it, given name first."""
    return read_name(name)


@register.filter
def type_variant(value):
    """Return the badge colour for a stored type."""
    return kinds.variant(value)


@register.filter
def type_icon(value):
    """Return the icon name for a stored type."""
    return kinds.icon(value)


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
