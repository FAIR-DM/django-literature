"""Tests for ``literature/ui/lookup/service.py``: count, cache and order of work."""

import pytest
from django.core.cache import cache
from django.core.management import call_command

from literature.ui import lookup
from literature.ui.lookup import fetch, reasons, service

DOI = "10.1093/gji/ggz376"
DOI_URL = f"https://doi.org/{DOI}"
BIBTEX = "@article{one, title={First}, author={Lovelace, Ada}, year={2020}}"


class Clock:
    """A clock the test moves."""

    def __init__(self, value):
        self.value = value

    def __call__(self):
        return self.value


@pytest.fixture(autouse=True)
def fresh_cache():
    cache.clear()


@pytest.fixture
def clock(monkeypatch):
    """Replace the service's clock with one set to the start of a period."""
    fake = Clock(7200.0)
    monkeypatch.setattr(service, "now", fake)
    return fake


@pytest.fixture
def limited(settings):
    """Allow two lookups in a period of one hundred seconds."""
    settings.LITERATURE = {"LOOKUP_LIMIT": 2, "LOOKUP_LIMIT_PERIOD": 100}


@pytest.fixture
def crossref(registry, recorded):
    """Make the DOI registry answer for ``DOI``."""
    registry.answer(DOI_URL, recorded("crossref_article"))
    return registry


class TestLookUp:
    def test_a_found_record_comes_with_the_label_of_what_was_asked(
        self, crossref, editor
    ):
        (outcome,) = service.look_up(DOI, editor)

        assert isinstance(outcome, service.Found)
        assert outcome.source == "DOI 10.1093/gji/ggz376"
        assert outcome.csl["DOI"] == DOI

    def test_a_line_that_is_nothing_to_look_up_says_so_and_asks_nobody(
        self, registry, editor
    ):
        (outcome,) = service.look_up("hello there", editor)

        assert outcome == service.Missed(reasons.NOT_LOOKUPABLE)
        assert registry.calls == []

    def test_a_failure_is_the_reason_it_carries(self, registry, editor):
        registry.fail(DOI_URL, fetch.COULD_NOT_REACH)

        (outcome,) = service.look_up(DOI, editor)

        assert outcome == service.Missed(reasons.UNREACHABLE)

    def test_the_package_gives_the_two_entry_points(self):
        assert lookup.look_up is service.look_up
        assert [item.kind for item in lookup.split_paste("2101.00001\nhello")] == [
            "arxiv",
            "",
        ]


class TestCache:
    def test_a_second_user_asking_for_the_same_identifier_makes_no_second_request(
        self, crossref, editor, other_user
    ):
        service.look_up(DOI, editor)
        (outcome,) = service.look_up(DOI, other_user)

        assert isinstance(outcome, service.Found)
        assert crossref.urls == [DOI_URL]

    def test_the_same_doi_in_another_letter_case_shares_the_answer(
        self, crossref, editor
    ):
        service.look_up(DOI, editor)
        service.look_up(DOI.upper(), editor)

        assert crossref.urls == [DOI_URL]

    def test_a_registrys_not_found_is_kept(self, registry, editor):
        service.look_up(DOI, editor)
        (outcome,) = service.look_up(DOI, editor)

        assert outcome == service.Missed(reasons.NO_RECORD)
        assert registry.urls == [DOI_URL]

    @pytest.mark.parametrize("cause", [fetch.TIMED_OUT, fetch.COULD_NOT_REACH])
    def test_a_service_that_did_not_answer_is_asked_again(
        self, registry, editor, recorded, cause
    ):
        registry.fail(DOI_URL, cause)
        service.look_up(DOI, editor)
        registry.answer(DOI_URL, recorded("crossref_article"))

        (outcome,) = service.look_up(DOI, editor)

        assert isinstance(outcome, service.Found)
        assert len(registry.calls) == 2

    def test_an_answer_with_no_citation_data_is_asked_again(
        self, registry, editor, recorded
    ):
        registry.answer(DOI_URL, recorded("crossref_article") | {"title": []})
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)

        assert len(registry.calls) == 2

    def test_an_entry_is_read_without_an_outside_request(self, registry, editor):
        (outcome,) = service.look_up(BIBTEX, editor)

        assert isinstance(outcome, service.Found)
        assert outcome.csl["title"] == "First"
        assert outcome.source == "BibTeX entry"
        assert registry.calls == []


class TestMissedSentence:
    @pytest.mark.parametrize(
        ("line", "value"),
        [
            (DOI, DOI),
            ("9780262033848", "9780262033848"),
            ("PMID: 25079775", "25079775"),
            ("2101.00001", "2101.00001"),
        ],
    )
    def test_a_missing_record_names_what_was_asked_for_each_time_it_is_asked(
        self, registry, editor, line, value
    ):
        (first,) = service.look_up(line, editor)
        (kept,) = service.look_up(line, editor)

        assert first.reason is kept.reason is reasons.NO_RECORD
        assert value in first.sentence()
        assert value in kept.sentence()

    def test_a_record_missing_for_a_kind_with_no_sentence_of_its_own_reads_generally(
        self,
    ):
        missed = service.Missed(reasons.NO_RECORD, kind="url", value="https://x.org")

        assert missed.sentence() == reasons.NO_RECORD.sentence()

    @pytest.mark.parametrize(
        ("kind", "name"),
        [
            ("doi", "DOI"),
            ("isbn", "Open Library"),
            ("pubmed", "PubMed"),
            ("arxiv", "arXiv"),
            ("url", "page"),
        ],
    )
    def test_a_service_that_did_not_answer_is_named_by_the_kind_of_line(
        self, kind, name
    ):
        missed = service.Missed(reasons.UNREACHABLE, kind=kind)

        assert name in missed.sentence()
        assert missed.sentence() != reasons.UNREACHABLE.sentence()

    def test_a_service_that_did_not_answer_for_an_unknown_kind_reads_generally(self):
        missed = service.Missed(reasons.UNREACHABLE)

        assert missed.sentence() == reasons.UNREACHABLE.sentence()

    def test_an_unreachable_registry_is_named_when_asked_again_and_again(
        self, registry, editor
    ):
        registry.fail(DOI_URL, fetch.COULD_NOT_REACH)

        (outcome,) = service.look_up(DOI, editor)

        assert outcome.kind == "doi"
        assert "DOI" in outcome.sentence()


class TestLimit:
    def test_at_the_limit_the_source_is_not_asked_and_the_time_left_is_given(
        self, crossref, editor, clock, limited
    ):
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)
        calls = len(crossref.calls)
        clock.value += 30

        (outcome,) = service.look_up("2101.00001", editor)

        assert outcome == service.Missed(reasons.LIMIT_REACHED, retry_after=70)
        assert len(crossref.calls) == calls

    def test_a_cached_answer_still_counts(self, crossref, editor, clock, limited):
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)

        (outcome,) = service.look_up(DOI, editor)

        assert outcome.reason is reasons.LIMIT_REACHED
        assert crossref.urls == [DOI_URL]

    def test_lookups_that_read_the_same_count_are_both_counted(
        self, crossref, editor, clock, limited, monkeypatch
    ):
        real = service.cache

        class StaleReads:
            def __getattr__(self, name):
                return getattr(real, name)

            def get(self, key, default=None):
                if key.startswith("literature-lookup-count"):
                    return 0
                return real.get(key, default)

        monkeypatch.setattr(service, "cache", StaleReads())
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)

        (outcome,) = service.look_up(DOI, editor)

        assert outcome.reason is reasons.LIMIT_REACHED

    def test_each_user_has_their_own_count(
        self, crossref, editor, other_user, clock, limited
    ):
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)

        (outcome,) = service.look_up(DOI, other_user)

        assert isinstance(outcome, service.Found)

    def test_a_pasted_entry_never_counts(self, crossref, editor, clock, limited):
        for _attempt in range(5):
            service.look_up(BIBTEX, editor)

        (outcome,) = service.look_up(DOI, editor)

        assert isinstance(outcome, service.Found)

    def test_a_line_that_is_nothing_to_look_up_never_counts(
        self, crossref, editor, clock, limited
    ):
        for _attempt in range(5):
            service.look_up("hello", editor)

        (outcome,) = service.look_up(DOI, editor)

        assert isinstance(outcome, service.Found)

    def test_the_count_restarts_in_the_next_period(
        self, crossref, editor, clock, limited
    ):
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)
        clock.value += 100

        (outcome,) = service.look_up(DOI, editor)

        assert isinstance(outcome, service.Found)

    def test_the_sentence_fills_in_when_to_try_again(
        self, crossref, editor, clock, limited
    ):
        service.look_up(DOI, editor)
        service.look_up(DOI, editor)
        (outcome,) = service.look_up(DOI, editor)

        assert "{" not in outcome.sentence()

    def test_under_the_dummy_cache_a_lookup_answers_and_is_never_limited(
        self, crossref, editor, clock, limited, settings
    ):
        settings.CACHES = {
            "default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}
        }

        outcomes = [service.look_up(DOI, editor)[0] for _attempt in range(4)]

        assert all(isinstance(outcome, service.Found) for outcome in outcomes)
        assert len(crossref.calls) == 4

    def test_under_the_database_cache_the_count_is_kept_and_the_limit_applies(
        self, crossref, editor, clock, limited, settings, db
    ):
        settings.CACHES = {
            "default": {
                "BACKEND": "django.core.cache.backends.db.DatabaseCache",
                "LOCATION": "lookup_cache",
            }
        }
        call_command("createcachetable", verbosity=0)

        outcomes = [service.look_up(DOI, editor)[0] for _attempt in range(3)]

        assert [type(outcome) for outcome in outcomes] == [
            service.Found,
            service.Found,
            service.Missed,
        ]
