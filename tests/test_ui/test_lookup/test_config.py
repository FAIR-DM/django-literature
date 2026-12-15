"""Tests for ``literature/ui/lookup/config.py``: the settings a lookup reads."""

import pytest
from django.core.exceptions import ImproperlyConfigured

from literature.ui.lookup import config

INTEGER_KEYS = [
    ("LOOKUP_LIMIT", config.limit, 60),
    ("LOOKUP_LIMIT_PERIOD", config.period, 3600),
]


class TestDefaults:
    def test_nothing_set_gives_an_empty_contact(self, settings):
        del settings.LITERATURE

        assert config.contact() == ""

    @pytest.mark.parametrize(("key", "read", "default"), INTEGER_KEYS)
    def test_nothing_set_gives_the_default(self, settings, key, read, default):
        settings.LITERATURE = {}

        assert read() == default


class TestReadingAtOnce:
    def test_a_changed_contact_is_read_at_once(self, settings):
        settings.LITERATURE = {"LOOKUP_CONTACT": "a@example.org"}
        assert config.contact() == "a@example.org"

        settings.LITERATURE = {"LOOKUP_CONTACT": "b@example.org"}
        assert config.contact() == "b@example.org"

    @pytest.mark.parametrize(("key", "read", "default"), INTEGER_KEYS)
    def test_a_changed_integer_is_read_at_once(self, settings, key, read, default):
        settings.LITERATURE = {key: 5}
        assert read() == 5

        settings.LITERATURE = {key: 9}
        assert read() == 9


class TestWrongValues:
    @pytest.mark.parametrize("value", [None, 5, True, ["a@example.org"]])
    def test_a_contact_that_is_not_a_string_is_refused(self, settings, value):
        settings.LITERATURE = {"LOOKUP_CONTACT": value}

        with pytest.raises(ImproperlyConfigured, match="LOOKUP_CONTACT"):
            config.contact()

    @pytest.mark.parametrize(
        "value", ["Łukasz <l@example.org>", "a@example.org\r\nX: y"]
    )
    def test_a_contact_a_header_cannot_carry_is_refused(self, settings, value):
        settings.LITERATURE = {"LOOKUP_CONTACT": value}

        with pytest.raises(ImproperlyConfigured, match="LOOKUP_CONTACT"):
            config.contact()

    @pytest.mark.parametrize(("key", "read", "default"), INTEGER_KEYS)
    @pytest.mark.parametrize("value", [True, False, 0, -1, 1.5, 60.0, "60", None])
    def test_an_integer_that_is_not_above_zero_is_refused(
        self, settings, key, read, default, value
    ):
        settings.LITERATURE = {key: value}

        with pytest.raises(ImproperlyConfigured, match=key):
            read()

    @pytest.mark.parametrize("read", [config.contact, config.limit, config.period])
    def test_a_setting_that_is_not_a_dict_is_refused(self, settings, read):
        settings.LITERATURE = ["LOOKUP_CONTACT"]

        with pytest.raises(ImproperlyConfigured, match="LITERATURE must be a dict"):
            read()
