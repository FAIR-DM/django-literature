"""Tests for ``literature/ui/checks.py``: the lookup settings, checked at start-up."""

import pytest
from django.apps import apps
from django.core import checks
from django.core.exceptions import ImproperlyConfigured

from literature.ui.lookup import config

VALID = {
    "LOOKUP_CONTACT": "editor@example.org",
    "LOOKUP_LIMIT": 10,
    "LOOKUP_LIMIT_PERIOD": 60,
}


def lookup_messages():
    """Return the checks' messages that carry a ``literature_ui`` identifier."""
    return [
        m
        for m in checks.run_checks(app_configs=[apps.get_app_config("literature_ui")])
        if m.id.startswith("literature_ui.")
    ]


def ids():
    return [m.id for m in lookup_messages()]


class TestContactWarning:
    @pytest.mark.parametrize("literature", [{}, {"LOOKUP_CONTACT": ""}])
    def test_an_unset_or_empty_contact_warns_naming_the_key(self, settings, literature):
        settings.LITERATURE = literature

        (message,) = lookup_messages()

        assert message.id == "literature_ui.W001"
        assert isinstance(message, checks.Warning)
        assert "LOOKUP_CONTACT" in message.msg

    def test_a_set_contact_gives_no_message(self, settings):
        settings.LITERATURE = VALID

        assert ids() == []


class TestWrongValues:
    @pytest.mark.parametrize(
        ("key", "wrong", "check_id", "read"),
        [
            ("LOOKUP_CONTACT", 5, "literature_ui.E001", config.contact),
            ("LOOKUP_LIMIT", 0, "literature_ui.E002", config.limit),
            ("LOOKUP_LIMIT_PERIOD", True, "literature_ui.E003", config.period),
        ],
    )
    def test_one_wrong_value_is_one_error_carrying_the_configs_message(
        self, settings, key, wrong, check_id, read
    ):
        settings.LITERATURE = {**VALID, key: wrong}
        with pytest.raises(ImproperlyConfigured) as raised:
            read()

        (message,) = lookup_messages()

        assert message.id == check_id
        assert isinstance(message, checks.Error)
        assert message.msg == str(raised.value)

    def test_a_setting_that_is_not_a_dict_is_an_error_for_each_key(self, settings):
        settings.LITERATURE = ["LOOKUP_CONTACT"]

        assert ids() == [
            "literature_ui.E001",
            "literature_ui.E002",
            "literature_ui.E003",
        ]

    def test_a_wrong_contact_gives_no_warning_as_well(self, settings):
        settings.LITERATURE = {**VALID, "LOOKUP_CONTACT": None}

        assert ids() == ["literature_ui.E001"]
