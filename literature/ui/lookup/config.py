"""The settings a lookup reads, each checked on every call."""

from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _

DEFAULT_LIMIT = 60
DEFAULT_PERIOD = 3600


def read(key: str, default: Any) -> Any:
    """Return ``LITERATURE[key]``, or ``default`` when it is not set.

    Args:
        key: The key under ``LITERATURE``.
        default: The value when the key is absent.

    Returns:
        The configured value, unchecked.

    Raises:
        ImproperlyConfigured: ``LITERATURE`` is not a dict.
    """
    configured = getattr(settings, "LITERATURE", {})
    if not isinstance(configured, dict):
        raise ImproperlyConfigured(
            _(
                "LITERATURE must be a dict, not {actual}; '{key}' is a key inside it."
            ).format(actual=type(configured).__name__, key=key)
        )
    return configured.get(key, default)


def positive_integer(key: str, default: int) -> int:
    """Return ``LITERATURE[key]`` as an integer above zero.

    Args:
        key: The key under ``LITERATURE``.
        default: The value when the key is absent.

    Returns:
        The configured integer.

    Raises:
        ImproperlyConfigured: The value is not an integer above zero. A bool,
            a float and a string are refused.
    """
    value = read(key, default)
    if type(value) is not int or value < 1:
        raise ImproperlyConfigured(
            _(
                "LITERATURE['{key}'] must be an integer above zero, "
                "not {actual}: {value!r}"
            ).format(key=key, actual=type(value).__name__, value=value)
        )
    return value


def header_safe(value: str) -> bool:
    """Say whether a request header can carry ``value``.

    Args:
        value: The text for a header.

    Returns:
        True when every character is printable and within Latin-1, the encoding
        HTTP headers are sent in.
    """
    try:
        value.encode("latin-1")
    except UnicodeEncodeError:
        return False
    return value.isprintable()


def contact() -> str:
    """Return the address a lookup gives the services it asks.

    Returns:
        ``LITERATURE["LOOKUP_CONTACT"]``, or an empty string when unset.

    Raises:
        ImproperlyConfigured: The setting is not a string, or holds a character
            a request header cannot carry: one outside Latin-1 or a control one.
    """
    value = read("LOOKUP_CONTACT", "")
    if not isinstance(value, str):
        raise ImproperlyConfigured(
            _(
                "LITERATURE['LOOKUP_CONTACT'] must be a string, not {actual}: {value!r}"
            ).format(actual=type(value).__name__, value=value)
        )
    if not header_safe(value):
        raise ImproperlyConfigured(
            _(
                "LITERATURE['LOOKUP_CONTACT'] must hold only printable "
                "Latin-1 characters: {value!r}"
            ).format(value=value)
        )
    return value


def limit() -> int:
    """Return how many lookups one editor may make in a period.

    Returns:
        ``LITERATURE["LOOKUP_LIMIT"]``, or 60 when unset.

    Raises:
        ImproperlyConfigured: The setting is not an integer above zero.
    """
    return positive_integer("LOOKUP_LIMIT", DEFAULT_LIMIT)


def period() -> int:
    """Return the length in seconds of the period the limit counts over.

    Returns:
        ``LITERATURE["LOOKUP_LIMIT_PERIOD"]``, or 3600 when unset.

    Raises:
        ImproperlyConfigured: The setting is not an integer above zero.
    """
    return positive_integer("LOOKUP_LIMIT_PERIOD", DEFAULT_PERIOD)
