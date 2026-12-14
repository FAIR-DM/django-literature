"""Tests for ``literature/ui/dates.py``: a date said the way a reader says it."""

import pytest

from literature.choices import DateType
from literature.ui.dates import PlainDate
from tests.factories import ItemDateFactory

D = "\N{EN DASH}"


@pytest.mark.django_db
class TestPlainDate:
    @pytest.mark.parametrize(
        ("begin", "end", "said"),
        [
            ("2017", "", "2017"),
            ("2017-12", "", "Dec 2017"),
            ("2017-12-04", "", "4 Dec 2017"),
            ("2017-12-04", "2017-12-09", f"4{D}9 Dec 2017"),
            ("2017-11-30", "2017-12-02", f"30 Nov {D} 2 Dec 2017"),
            ("2016-12-04", "2017-12-09", f"4 Dec 2016 {D} 9 Dec 2017"),
            ("2017", "2019", f"2017 {D} 2019"),
        ],
    )
    def test_says_a_date_at_the_precision_it_was_stored(self, begin, end, said):
        item_date = ItemDateFactory(begin=begin, end=end or None)
        item_date.refresh_from_db()
        assert PlainDate(item_date).text() == said

    def test_a_date_held_only_as_text_says_that_text(self):
        item_date = ItemDateFactory(
            date_type=DateType.ISSUED, begin=None, literal="in press"
        )
        item_date.refresh_from_db()
        assert PlainDate(item_date).text() == "in press"

    def test_a_date_with_nothing_in_it_says_nothing(self):
        item_date = ItemDateFactory(begin=None)
        item_date.refresh_from_db()
        assert PlainDate(item_date).text() == ""
