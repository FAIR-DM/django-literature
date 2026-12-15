"""Tests for ``literature/ui/lookup/reasons.py``: why a line finds nothing."""

import pytest
from django.utils.functional import Promise

from literature.ui.lookup import reasons

NAMED_BY_THE_SPEC = [
    "not_lookupable",
    "no_record",
    "unreachable",
    "page_unopened",
    "no_title",
    "host_refused",
    "entry_unreadable",
    "format_unread",
    "limit_reached",
    "no_data",
]


class TestReasons:
    def test_every_reason_the_spec_names_exists(self):
        assert sorted(reasons.REASONS) == sorted(NAMED_BY_THE_SPEC)

    def test_each_reason_has_its_own_stable_code(self):
        for code, reason in reasons.REASONS.items():
            assert reason.code == code

    @pytest.mark.parametrize("code", NAMED_BY_THE_SPEC)
    def test_each_message_is_a_translatable_sentence(self, code):
        message = reasons.REASONS[code].message

        assert isinstance(message, Promise)
        assert str(message).strip()

    def test_each_kind_of_line_has_a_sentence_for_a_service_that_did_not_answer(self):
        assert sorted(reasons.UNREACHABLE_FOR) == [
            "arxiv",
            "doi",
            "isbn",
            "pubmed",
            "url",
        ]
        for message in reasons.UNREACHABLE_FOR.values():
            assert isinstance(message, Promise)
            assert str(message).strip()

    def test_the_limit_sentence_carries_when_to_try_again(self):
        sentence = reasons.LIMIT_REACHED.sentence(when="in 12 minutes")

        assert "in 12 minutes" in sentence

    def test_a_sentence_without_a_blank_reads_as_it_is(self):
        reason = reasons.NO_RECORD

        assert reason.sentence() == str(reason.message)
