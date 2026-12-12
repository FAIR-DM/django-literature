from django import template

register = template.Library()


@register.filter
def lookup(mapping, key):
    """mapping[key], or an empty value."""
    try:
        return mapping.get(key) or ""
    except AttributeError:
        return ""


@register.filter
def name_text(name):
    if name.literal and not name.family:
        return name.literal
    return " ".join(p for p in (name.given, name.non_dropping_particle, name.family, name.suffix) if p)


@register.filter
def type_variant(value):
    from literature.ui import kinds

    return kinds.variant(value)


@register.filter
def type_icon(value):
    from literature.ui import kinds

    return kinds.icon(value)


@register.filter
def highlighted_after(names, highlight):
    """The highlighted names past the sixth, each with its place in the list."""
    highlight = highlight or []
    return [(i + 1, n) for i, n in enumerate(names) if i >= 6 and n.pk in highlight]
