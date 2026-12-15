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
        """Return the abbreviated month name of *partial* in the active language.

        Args:
            partial: A stored date with a month.

        Returns:
            The month's short name, such as "Dec".
        """
        return date_format(datetime.date(partial.year, partial.month, 1), "M")

    def single(self, partial) -> str:
        """Return one end of a date at the precision it was stored.

        Args:
            partial: A stored date: a year, a year and month, or a full date.

        Returns:
            The date as words: "4 Dec 2017", "Dec 2017" or "2017".
        """
        if partial.day:
            return f"{partial.day} {self.month(partial)} {partial.year}"
        if partial.month:
            return f"{self.month(partial)} {partial.year}"
        return str(partial.year)

    def span(self) -> str:
        """Return a date with an end, leaving out what both ends share.

        Returns:
            The range as words, such as "4-9 Dec 2017", "28 Nov - 3 Dec 2017" or
            "2017 - 2019".
        """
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
        """Return the date in words, or an empty string when it holds nothing.

        Returns:
            The range, the single date, or the imported text a date held only as text
            keeps; an empty string for none of them.
        """
        if self.begin and self.end:
            return self.span()
        if self.begin:
            return self.single(self.begin)
        return str(self.fallback)
