"""Tests for ``literature/ui/lookup/clean.py``: a registry record, cleaned."""

import pytest

from literature.choices import ItemType
from literature.ui.lookup.clean import clean_csl

DROPPED = [
    "indexed",
    "reference-count",
    "references-count",
    "is-referenced-by-count",
    "license",
    "funder",
    "reference",
    "link",
    "relation",
    "content-domain",
    "created",
    "deposited",
    "member",
    "prefix",
    "score",
    "subject",
    "short-container-title",
    "source",
]


class TestTypes:
    @pytest.mark.parametrize(
        ("crossref_type", "csl_type"),
        [
            ("journal-article", "article-journal"),
            ("book-chapter", "chapter"),
            ("proceedings-article", "paper-conference"),
            ("posted-content", "article"),
            ("monograph", "book"),
            ("reference-book", "book"),
            ("dissertation", "thesis"),
            ("report", "report"),
            ("dataset", "dataset"),
        ],
    )
    def test_a_crossref_type_becomes_the_matching_csl_type(
        self, recorded, crossref_type, csl_type
    ):
        record = recorded("crossref_article") | {"type": crossref_type}

        assert clean_csl(record, "crossref")["type"] == csl_type

    def test_a_csl_type_is_kept(self, recorded):
        record = recorded("datacite_dataset") | {"type": "article-journal"}

        assert clean_csl(record, "datacite")["type"] == "article-journal"

    def test_a_type_the_catalogue_does_not_hold_becomes_document(self, recorded):
        record = recorded("crossref_article") | {"type": "peer-review-thing"}

        cleaned = clean_csl(record, "crossref")

        assert cleaned["type"] == "document"
        assert cleaned["type"] in ItemType.values


class TestWhatIsKept:
    def test_counts_licences_funders_references_and_links_are_absent(self, recorded):
        cleaned = clean_csl(recorded("crossref_article"), "crossref")

        assert [key for key in DROPPED if key in cleaned] == []

    def test_a_key_the_catalogue_does_not_store_is_absent(self, recorded):
        cleaned = clean_csl(recorded("datacite_dataset"), "datacite")

        assert "unknown-registry-key" not in cleaned
        assert "id" not in cleaned

    def test_names_dates_and_doi_are_kept_as_they_came(self, recorded):
        record = recorded("crossref_article")

        cleaned = clean_csl(record, "crossref")

        assert [a for a in cleaned["author"] if "family" in a] == [
            a for a in record["author"] if "family" in a
        ]
        assert cleaned["issued"] == {"date-parts": [[2019, 11, 1]]}
        assert cleaned["DOI"] == "10.1093/gji/ggz376"
        assert cleaned["volume"] == "219"
        assert cleaned["publisher"] == "Oxford University Press (OUP)"

    def test_an_organisation_given_as_name_is_kept_as_a_literal_name(self, recorded):
        record = recorded("crossref_article")
        record["author"] = [
            {
                "name": "The Heat Flow Consortium",
                "sequence": "first",
                "affiliation": [],
            },
            {"family": "Lee"},
        ]

        cleaned = clean_csl(record, "crossref")

        assert cleaned["author"] == [
            {"literal": "The Heat Flow Consortium"},
            {"family": "Lee"},
        ]

    def test_the_record_given_is_not_changed(self, recorded):
        record = recorded("crossref_article")

        clean_csl(record, "crossref")

        assert record == recorded("crossref_article")


class TestPlainText:
    def test_tags_in_a_title_are_removed_and_entities_decoded(self, recorded):
        cleaned = clean_csl(recorded("crossref_article"), "crossref")

        assert cleaned["title"] == "A global heat flow compilation & map"

    def test_a_jats_abstract_is_plain_text(self, recorded):
        cleaned = clean_csl(recorded("crossref_article"), "crossref")

        assert "<" not in cleaned["abstract"]
        assert "Heat flow in the upper crust & mantle." in cleaned["abstract"]
        assert "A second paragraph." in cleaned["abstract"]

    def test_a_jats_abstract_keeps_a_blank_line_between_paragraphs(self, recorded):
        cleaned = clean_csl(recorded("crossref_article"), "crossref")

        assert "mantle.\n\nA second paragraph." in cleaned["abstract"]

    def test_a_jats_abstract_does_not_keep_its_section_title(self, recorded):
        cleaned = clean_csl(recorded("crossref_article"), "crossref")

        assert cleaned["abstract"].startswith("Heat flow in the upper crust")

    @pytest.mark.parametrize(
        "url",
        [
            "http://dx.doi.org/10.1093/gji/ggz376",
            "https://doi.org/10.1093/gji/ggz376",
            "https://dx.doi.org/10.1093/GJI/ggz376",
            "http://doi.org/10.1093/gji/ggz376",
        ],
    )
    def test_a_url_that_only_repeats_the_doi_link_is_dropped(self, recorded, url):
        cleaned = clean_csl(recorded("crossref_article") | {"URL": url}, "crossref")

        assert "URL" not in cleaned
        assert cleaned["DOI"] == "10.1093/gji/ggz376"

    @pytest.mark.parametrize(
        "record",
        [
            {"URL": "https://example.org/paper"},
            {"URL": "https://doi.org/10.1000/another"},
            {"URL": "https://doi.org/10.1093/gji/ggz376", "DOI": ""},
        ],
    )
    def test_any_other_url_is_kept(self, recorded, record):
        cleaned = clean_csl(recorded("crossref_article") | record, "crossref")

        assert cleaned["URL"] == record["URL"]

    def test_an_abstract_with_escaped_markup_is_decoded_once(self, recorded):
        cleaned = clean_csl(recorded("datacite_dataset"), "datacite")

        assert cleaned["abstract"] == "A collection <of> heat flow data."


class TestListValues:
    def test_a_list_valued_variable_is_reduced_to_its_first_entry(self, recorded):
        cleaned = clean_csl(recorded("crossref_article"), "crossref")

        assert cleaned["ISSN"] == "0956-540X"
        assert cleaned["container-title"] == "Geophysical Journal International"

    def test_an_empty_list_leaves_the_variable_out(self, recorded):
        record = recorded("crossref_article") | {"ISSN": [], "container-title": []}

        cleaned = clean_csl(record, "crossref")

        assert "ISSN" not in cleaned
        assert "container-title" not in cleaned


class TestNeverRaises:
    def test_a_record_with_no_title_comes_back_without_one(self, recorded):
        record = recorded("datacite_dataset")
        del record["title"]

        cleaned = clean_csl(record, "datacite")

        assert "title" not in cleaned
        assert cleaned["DOI"] == "10.1594/pangaea.807217"

    @pytest.mark.parametrize("title", [None, "", [], "   ", 7])
    def test_an_empty_or_odd_title_is_left_out(self, recorded, title):
        record = recorded("datacite_dataset") | {"title": title}

        assert "title" not in clean_csl(record, "datacite")

    def test_an_empty_record_gives_an_empty_one(self):
        assert clean_csl({}, "crossref") == {}


class TestSourceDecidesTheTypeTable:
    def test_crossref_types_are_mapped_only_for_a_crossref_record(self, recorded):
        record = recorded("datacite_dataset") | {"type": "journal-article"}

        assert clean_csl(record, "datacite")["type"] == "document"
