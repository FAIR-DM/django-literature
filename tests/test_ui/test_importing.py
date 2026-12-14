"""Tests for ``literature/ui/importing.py``: the import report adapter."""

import pytest
from django.urls import reverse

from literature.importers import get_format
from literature.importers.base import BibFormat
from literature.importers.exceptions import EntryError
from literature.importers.results import EntryResult, ImportResult, Outcome
from literature.models import Item
from literature.ui.importing import (
    BYLINE_NAMES,
    ImportReport,
    ImportReportRow,
    leaving_out,
    read_entries,
    suggest_format,
    summarise,
)
from tests.factories import ItemFactory, ItemIdentifierFactory


@pytest.mark.django_db
class TestImportReport:
    def test_one_row_per_entry_in_source_order(self):
        result = ImportResult(
            entries=[
                EntryResult(outcome=Outcome.SKIPPED, index=0),
                EntryResult(outcome=Outcome.SKIPPED, index=1),
                EntryResult(outcome=Outcome.SKIPPED, index=2),
            ]
        )
        rows = ImportReport(result).rows
        assert [row.position for row in rows] == [1, 2, 3]

    def test_position_is_the_entrys_index_plus_one(self):
        result = ImportResult(entries=[EntryResult(outcome=Outcome.SKIPPED, index=4)])
        row = ImportReport(result).rows[0]
        assert row.position == 5

    def test_outcome_is_carried_through_unchanged(self):
        result = ImportResult(
            entries=[
                EntryResult(outcome=Outcome.CREATED, index=0, item=ItemFactory()),
                EntryResult(outcome=Outcome.SKIPPED, index=1),
                EntryResult(outcome=Outcome.FAILED, index=2, reason="a reason"),
            ]
        )
        rows = ImportReport(result).rows
        assert [row.outcome for row in rows] == [
            Outcome.CREATED,
            Outcome.SKIPPED,
            Outcome.FAILED,
        ]

    def test_citation_key_present_where_the_entry_has_a_handle(self):
        result = ImportResult(
            entries=[EntryResult(outcome=Outcome.SKIPPED, index=0, handle="Doe2024")]
        )
        row = ImportReport(result).rows[0]
        assert row.citation_key == "Doe2024"

    def test_citation_key_absent_where_the_entry_has_none(self):
        # Never invented for an entry whose source carried none.
        result = ImportResult(
            entries=[EntryResult(outcome=Outcome.SKIPPED, index=0, handle=None)]
        )
        row = ImportReport(result).rows[0]
        assert row.citation_key is None

    def test_reason_present_only_on_failures(self):
        result = ImportResult(
            entries=[
                EntryResult(
                    outcome=Outcome.FAILED, index=0, reason="could not be parsed"
                ),
                EntryResult(outcome=Outcome.CREATED, index=1, item=ItemFactory()),
                EntryResult(outcome=Outcome.SKIPPED, index=2),
            ]
        )
        failed, created, skipped = ImportReport(result).rows
        assert failed.reason == "could not be parsed"
        assert created.reason is None
        assert skipped.reason is None

    def test_a_skipped_entrys_reason_is_carried_through(self):
        result = ImportResult(
            entries=[
                EntryResult(outcome=Outcome.SKIPPED, index=0, reason="a @comment block")
            ]
        )
        row = ImportReport(result).rows[0]
        assert row.reason == "a @comment block"

    def test_a_created_row_carries_the_url_of_its_item(self):
        item = ItemFactory()
        result = ImportResult(
            entries=[EntryResult(outcome=Outcome.CREATED, index=0, item=item)]
        )
        row = ImportReport(result).rows[0]
        assert row.item_url == reverse("literature:item-detail", kwargs={"pk": item.pk})

    @pytest.mark.parametrize(
        "entry",
        [
            EntryResult(outcome=Outcome.SKIPPED, index=0),
            EntryResult(outcome=Outcome.FAILED, index=0, reason="broken"),
        ],
        ids=["skipped", "failed"],
    )
    def test_a_non_created_row_carries_no_item_url(self, entry):
        result = ImportResult(entries=[entry])
        row = ImportReport(result).rows[0]
        assert row.item_url is None

    def test_the_created_skipped_and_failed_counts_match_the_results_own(self):
        result = ImportResult(
            entries=[
                EntryResult(outcome=Outcome.CREATED, index=0, item=ItemFactory()),
                EntryResult(outcome=Outcome.CREATED, index=1, item=ItemFactory()),
                EntryResult(outcome=Outcome.SKIPPED, index=2),
                EntryResult(outcome=Outcome.FAILED, index=3, reason="x"),
            ]
        )
        report = ImportReport(result)
        assert report.created == len(result.created)
        assert report.skipped == len(result.skipped)
        assert report.failed == len(result.failed)
        assert report.total == len(result)


class TestImportReportRow:
    def test_is_a_frozen_dataclass(self):
        row = ImportReportRow(
            position=1,
            outcome=Outcome.SKIPPED,
            citation_key=None,
            reason=None,
            item_url=None,
        )
        with pytest.raises(AttributeError):
            row.position = 2


class TestSuggestFormat:
    @pytest.mark.parametrize(
        ("filename", "expected"),
        [
            ("library.bib", "bibtex"),
            ("LIBRARY.BIBTEX", "bibtex"),
            ("export.ris", "ris"),
            ("endnote.enw", "ris"),
            ("my.refs.bib", "bibtex"),
            ("notes.txt", None),
            ("no-extension", None),
        ],
    )
    def test_reads_the_end_of_the_name_only(self, filename, expected):
        assert suggest_format(filename, {"bibtex", "ris"}) == expected

    def test_never_suggests_a_format_the_installation_has_not_configured(self):
        assert suggest_format("library.bib", {"ris"}) is None


class TestSummarise:
    def test_names_the_authors_by_family_name(self):
        csl = {"author": [{"family": "Vaswani"}, {"family": "Shazeer"}]}
        assert summarise(csl).byline == "Vaswani, Shazeer"

    def test_cuts_a_long_author_list_with_et_al(self):
        csl = {"author": [{"family": f"F{n}"} for n in range(BYLINE_NAMES + 2)]}
        assert summarise(csl).byline == "F0, F1, F2 et al."

    def test_falls_back_to_the_editors_when_there_are_no_authors(self):
        csl = {"editor": [{"literal": "The Editors"}]}
        assert summarise(csl).byline == "The Editors"

    def test_an_entry_with_no_names_has_an_empty_byline(self):
        assert summarise({"author": [{}], "title": "T"}).byline == ""

    def test_reads_the_year_from_the_date_parts(self):
        assert summarise({"issued": {"date-parts": [[2019, 8]]}}).year == "2019"

    def test_reads_a_date_written_as_text_as_written(self):
        assert summarise({"issued": {"literal": "in press"}}).year == "in press"

    def test_where_it_appeared_is_the_container_else_the_publisher(self):
        assert summarise({"container-title": "Nature", "publisher": "X"}).container == (
            "Nature"
        )
        assert summarise({"publisher": "Wiley"}).container == "Wiley"

    def test_an_empty_entry_summarises_to_empty_text(self):
        summary = summarise({})
        assert (summary.title, summary.byline, summary.year, summary.container) == (
            "",
            "",
            "",
            "",
        )


class TestReadEntries:
    def test_reads_each_entry_as_csl_json_in_file_order(self, tests_data):
        with (tests_data / "publication.bib").open("rb") as handle:
            entries = read_entries(get_format("bibtex"), handle)
        assert [entry["DOI"] for entry in entries] == ["10.1093/gji/ggz376"]

    def test_an_entry_the_format_cannot_convert_is_none(self):
        class Flaky(BibFormat):
            name = "flaky"
            label = "Flaky"

            def parse(self, file):
                yield from ("good", "bad", "good")

            def to_csl_json(self, raw):
                if raw == "bad":
                    raise EntryError("no")
                return {"title": raw}

        assert read_entries(Flaky, None) == [{"title": "good"}, None, {"title": "good"}]

    def test_a_file_that_cannot_be_read_at_all_has_no_entries(self, tmp_path):
        path = tmp_path / "broken.ris"
        path.write_bytes(b"\xff\xfe not a bibliography")
        with path.open("rb") as handle:
            assert read_entries(get_format("ris"), handle) == []


@pytest.mark.django_db
class TestLeavingOut:
    @pytest.fixture
    def sample(self, tests_data):
        return (
            tests_data.parents[1] / "demo" / "seed" / "import-sample.bib"
        ).read_bytes()

    def test_the_entries_left_out_are_skipped_with_the_reason_and_the_rest_import(
        self, sample, tmp_path
    ):
        path = tmp_path / "sample.bib"
        path.write_bytes(sample)
        with path.open("rb") as handle:
            result = leaving_out(get_format("bibtex"), [1], "Left out.")().import_file(
                handle
            )
        outcomes = {entry.index: entry.outcome for entry in result}
        assert outcomes[1] == Outcome.SKIPPED
        assert outcomes[0] == Outcome.CREATED
        assert result.entries[1].reason == "Left out."
        assert Item.objects.count() == 1

    def test_an_entry_left_out_keeps_its_handle(self, sample, tmp_path):
        path = tmp_path / "sample.bib"
        path.write_bytes(sample)
        with path.open("rb") as handle:
            result = leaving_out(get_format("bibtex"), [0], "Left out.")().import_file(
                handle
            )
        assert result.entries[0].handle == "ImportFixtureAlpha2024"

    def test_leaving_out_nothing_imports_everything(self, sample, tmp_path):
        path = tmp_path / "sample.bib"
        path.write_bytes(sample)
        with path.open("rb") as handle:
            result = leaving_out(get_format("bibtex"), [], "Left out.")().import_file(
                handle
            )
        assert len(result.created) == 2


@pytest.mark.django_db
class TestImportReportOfEntries:
    @staticmethod
    def preview_of(*csl, flag=True, outcomes=None):
        outcomes = outcomes or [Outcome.CREATED] * len(csl)
        result = ImportResult(
            entries=[
                EntryResult(
                    outcome=outcome,
                    index=index,
                    reason="No." if outcome == Outcome.FAILED else None,
                )
                for index, outcome in enumerate(outcomes)
            ],
            dry_run=True,
        )
        return ImportReport(result, list(csl), flag_duplicates=flag)

    def test_each_row_carries_what_its_entry_says_it_is(self):
        report = self.preview_of(
            {"title": "A Title Of Length", "issued": {"date-parts": [[2020]]}}
        )
        assert report.rows[0].summary.title == "A Title Of Length"
        assert report.rows[0].summary.year == "2020"

    def test_an_entry_the_catalogue_holds_is_flagged_with_the_stored_reference(self):
        stored = ItemIdentifierFactory(value="10.1000/held").item
        report = self.preview_of({"DOI": "10.1000/held"}, {"DOI": "10.1000/new"})
        assert [row.duplicate_of for row in report.rows] == [stored, None]
        assert (report.flagged, report.flagged_positions) == (1, [0])

    def test_an_entry_that_would_not_be_added_is_never_flagged(self):
        ItemFactory(title="A Title Of Length")
        report = self.preview_of(
            {"title": "A Title Of Length"},
            outcomes=[Outcome.FAILED],
        )
        assert report.flagged == 0

    def test_nothing_is_flagged_after_an_import(self):
        ItemFactory(title="A Title Of Length")
        report = self.preview_of({"title": "A Title Of Length"}, flag=False)
        assert report.flagged == 0

    def test_a_report_built_without_the_entries_has_no_summaries(self):
        result = ImportResult(entries=[EntryResult(outcome=Outcome.SKIPPED, index=0)])
        row = ImportReport(result).rows[0]
        assert (row.summary, row.duplicate_of) == (None, None)
