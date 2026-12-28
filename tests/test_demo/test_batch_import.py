"""Tests that the longer import sample the documentation offers is previewed as it promises.

Specified in FS-018 US-2 scenario 4.
"""

import json
from pathlib import Path

import pytest

from literature.converters import from_csl_json_list
from literature.importers import get_format
from literature.ui.importing import ImportReport, read_entries

SEED_DIRECTORY = Path(__file__).resolve().parent.parent.parent / "demo" / "seed"


@pytest.mark.django_db
class TestBatchImportSample:
    @pytest.fixture
    def report(self):
        entries = json.loads((SEED_DIRECTORY / "catalogue.json").read_text("utf-8"))
        from_csl_json_list(entries)
        format_class = get_format("bibtex")
        with (SEED_DIRECTORY / "batch-import-sample.bib").open("rb") as handle:
            result = format_class().import_file(handle, dry_run=True)
            handle.seek(0)
            read = read_entries(format_class, handle)
        return ImportReport(result, read, flag_duplicates=True)

    def test_the_preview_flags_the_entries_the_seeded_catalogue_already_holds(
        self, report
    ):
        flagged = {row.citation_key for row in report.rows if row.duplicate_of}

        # Matched by a DOI written as a link, by DOI, and by exact title.
        assert flagged == {"Watson1953", "He2016", "Shannon1948"}

    def test_the_preview_leaves_new_entries_and_a_reworded_title_unflagged(
        self, report
    ):
        unflagged = {row.citation_key for row in report.rows if not row.duplicate_of}

        # Brin1998 is the catalogue's paper with its title written slightly
        # differently: matching is on the exact title, so it is not caught.
        assert {"Pollack1993", "Lucazeau2019", "Turcotte2014", "Brin1998"} <= unflagged
