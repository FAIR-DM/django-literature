"""A stored date said the way a reader says it."""

import datetime

from django.utils.formats import date_format

DASH = "\N{EN DASH}"


class PlainDate:
    """One ``ItemDate`` as plain words: "4-9 Dec 2017", "Dec 2017", "2017".

    A range keeps what its two ends share, so a span inside one month names the month
    once. A date held only as text says that text.

    Args:
        item_date: The stored date to say.
    """

    def __init__(self, item_date):
        self.begin = item_date.begin
        self.end = item_date.end
        self.fallback = item_date.literal or item_date.raw or ""

    @staticmethod
    def month(partial) -> str:
        """Return the abbreviated month name of *partial* in the active language."""
        return date_format(datetime.date(partial.year, partial.month, 1), "M")

    def single(self, partial) -> str:
        """Return one end of a date at the precision it was stored."""
        if partial.day:
            return f"{partial.day} {self.month(partial)} {partial.year}"
        if partial.month:
            return f"{self.month(partial)} {partial.year}"
        return str(partial.year)

    def span(self) -> str:
        """Return a date with an end, leaving out what both ends share."""
        begin, end = self.begin, self.end
        both_full = begin.day and end.day
        if both_full and begin.year == end.year:
            if begin.month == end.month:
                return f"{begin.day}{DASH}{end.day} {self.month(begin)} {begin.year}"
            return (
                f"{begin.day} {self.month(begin)} {DASH} "
                f"{end.day} {self.month(end)} {begin.year}"
            )
        return f"{self.single(begin)} {DASH} {self.single(end)}"

    def text(self) -> str:
        """Return the date in words, or an empty string when it holds nothing."""
        if self.begin and self.end:
            return self.span()
        if self.begin:
            return self.single(self.begin)
        return str(self.fallback)
