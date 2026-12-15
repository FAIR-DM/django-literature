"""Look a line up: count it, answer it from the cache or the source.

Not a public interface beyond :func:`look_up`. An editor's lookups are counted in a
fixed window and the answers are kept for a day, so a repeated identifier costs the
registry nothing.
"""

import hashlib
import math
import time
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from django.core.cache import cache
from django.utils import timezone
from django.utils.timesince import timeuntil
from django.utils.translation import gettext as _

from literature.ui.lookup import config, reasons, recognise, sources

ANSWER_SECONDS = 24 * 60 * 60
READERS = {
    "doi": sources.doi,
    "arxiv": sources.arxiv,
    "isbn": sources.isbn,
    "pubmed": sources.pubmed,
    "url": sources.url,
}

now = time.time


@dataclass(frozen=True)
class Found:
    """A line that found a record.

    Attributes:
        source: A short phrase naming what was asked, such as ``DOI 10.1000/x``.
        csl: The cleaned CSL record.
    """

    source: str
    csl: dict[str, Any] = field(compare=False)


@dataclass(frozen=True)
class Missed:
    """A line that found nothing.

    Attributes:
        reason: Why it found nothing.
        retry_after: For the limit, the seconds until the count restarts.
        kind: What was asked for, such as ``doi``; empty when not known.
        value: The identifier asked for, as recognised; empty when not known.
    """

    reason: reasons.Reason
    retry_after: int = 0
    kind: str = field(default="", compare=False)
    value: str = field(default="", compare=False)

    def sentence(self) -> str:
        """Return the reason as a sentence in the active language.

        Returns:
            The sentence, naming what was asked for when a registry has no such
            record, naming the service that did not answer, and when to try again
            for the limit.
        """
        if self.reason is reasons.NO_RECORD and self.kind in reasons.NO_RECORD_FOR:
            return str(reasons.NO_RECORD_FOR[self.kind]).format(value=self.value)
        if self.reason is reasons.UNREACHABLE and self.kind in reasons.UNREACHABLE_FOR:
            return str(reasons.UNREACHABLE_FOR[self.kind])
        if self.reason is not reasons.LIMIT_REACHED:
            return self.reason.sentence()
        moment = timezone.now()
        wait = timeuntil(moment + timedelta(seconds=self.retry_after), now=moment)
        return self.reason.sentence(when=_("in {wait}").format(wait=wait))


Outcome = Found | Missed


def over_limit(user) -> int:
    """Count one more lookup against ``user`` and say whether the limit is passed.

    The count is kept in the cache under the current period and raised with one
    ``incr``, so lookups made at the same moment are each counted. The dummy cache
    keeps nothing, so it never limits.

    Args:
        user: The signed-in user making the lookup.

    Returns:
        The seconds until the count restarts when the limit is passed, else 0.
    """
    period = config.period()
    moment = now()
    left = math.ceil(period - moment % period)
    key = f"literature-lookup-count:{user.pk}:{int(moment // period)}"
    cache.add(key, 0, timeout=left)
    try:
        used = cache.incr(key)
    except ValueError:
        return 0
    return left if used > config.limit() else 0


def answer_key(item: recognise.Recognised) -> str:
    """Return the cache key a lookup's answer is kept under.

    Args:
        item: What was recognised.

    Returns:
        The key, built from the kind and a digest of the value. A DOI is
        lower-cased first, since DOIs ignore case.
    """
    value = item.value.lower() if item.kind == "doi" else item.value
    digest = hashlib.sha256(value.encode()).hexdigest()
    return f"literature-lookup:{item.kind}:{digest}"


def ask(item: recognise.Recognised) -> Outcome:
    """Answer one identifier or address from the cache, or else from its source.

    A found record and a registry's definite "no such record" are kept for a day.
    A timeout, an unreachable service or any other failure is not.

    Args:
        item: What was recognised, of a kind with a source.

    Returns:
        The record found, or why none was.
    """
    key = answer_key(item)
    kept = cache.get(key)
    if kept is not None:
        if "csl" in kept:
            return Found(item.label, kept["csl"])
        return Missed(reasons.REASONS[kept["reason"]], kind=item.kind, value=item.value)
    try:
        record = READERS[item.kind](item.value)
    except (sources.fetch.FetchFailed, sources.LookupFailed) as failure:
        if failure.reason is reasons.NO_RECORD:
            cache.set(key, {"reason": failure.reason.code}, ANSWER_SECONDS)
        return Missed(failure.reason, kind=item.kind, value=item.value)
    cache.set(key, {"csl": record}, ANSWER_SECONDS)
    return Found(item.label, record)


def read_entry(item: recognise.Recognised) -> list[Outcome]:
    """Read a pasted entry locally, one outcome per entry.

    Args:
        item: A recognised ``entry``.

    Returns:
        A ``Found`` for each entry read, a ``Missed`` for each that could not be.
    """
    try:
        records = sources.entry(item.value)
    except sources.LookupFailed as failure:
        return [Missed(failure.reason)]
    return [
        Missed(record)
        if isinstance(record, reasons.Reason)
        else Found(item.label, record)
        for record in records
    ]


def look_up(line: str, user) -> list[Outcome]:
    """Look one line up for ``user``.

    A pasted entry is read here and never counted. Any other line that is
    something to look up is counted against the user, and past the limit nothing
    else runs. The count comes before the cache, so a cached answer counts.

    Args:
        line: A line or a whole pasted entry, as typed or pasted.
        user: The signed-in user making the lookup.

    Returns:
        The outcomes: one for a line, one per entry for a paste of entries.
    """
    text = line.strip()
    if recognise.is_entry(text):
        return read_entry(
            recognise.Recognised("entry", text, recognise.entry_label(text))
        )
    item = recognise.recognise(text)
    if not item.kind:
        return [Missed(reasons.NOT_LOOKUPABLE)]
    wait = over_limit(user)
    if wait:
        return [Missed(reasons.LIMIT_REACHED, retry_after=wait)]
    return [ask(item)]
