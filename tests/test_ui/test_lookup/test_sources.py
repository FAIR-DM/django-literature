"""Tests for ``literature/ui/lookup/sources.py``: each kind of line, from recorded answers."""

import pytest

from literature.ui.lookup import fetch, reasons, sources

DOI = "10.1093/gji/ggz376"
DOI_URL = f"https://doi.org/{DOI}"
CSL_ACCEPT = "application/vnd.citationstyles.csl+json"
ISBN = "9780262033848"
ISBN_URL = (
    "https://openlibrary.org/api/books?bibkeys=ISBN:9780262033848"
    "&format=json&jscmd=data"
)
PUBMED_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    "?db=pubmed&id={id}&retmode=json"
)


class TestDoi:
    def test_the_record_is_cleaned_and_keeps_its_doi(self, registry, recorded):
        registry.answer(DOI_URL, recorded("crossref_article"))

        found = sources.doi(DOI)

        assert found["DOI"] == DOI
        assert found["type"] == "article-journal"
        assert "reference" not in found
        assert registry.calls == [(DOI_URL, CSL_ACCEPT)]

    def test_a_list_valued_issn_and_container_title_come_out_as_one_value(
        self, registry, recorded
    ):
        registry.answer(DOI_URL, recorded("crossref_article"))

        found = sources.doi(DOI)

        assert found["ISSN"] == "0956-540X"
        assert found["container-title"] == "Geophysical Journal International"

    def test_a_dataset_from_another_registry_is_kept_as_a_dataset(
        self, registry, recorded
    ):
        registry.answer(
            "https://doi.org/10.1594/pangaea.807217", recorded("datacite_dataset")
        )

        found = sources.doi("10.1594/pangaea.807217")

        assert found["type"] == "dataset"
        assert found["abstract"] == "A collection <of> heat flow data."

    def test_a_doi_with_markup_characters_is_requested_encoded(
        self, registry, recorded
    ):
        encoded = "https://doi.org/10.1002/%28SICI%291099%3C1%3E2%23x"
        registry.answer(encoded, recorded("crossref_article"))

        sources.doi("10.1002/(SICI)1099<1>2#x")

        assert registry.urls == [encoded]

    def test_a_record_with_no_title_has_no_citation_data(self, registry, recorded):
        registry.answer(DOI_URL, recorded("crossref_article") | {"title": []})

        with pytest.raises(sources.LookupFailed) as raised:
            sources.doi(DOI)

        assert raised.value.reason is reasons.NO_DATA

    def test_an_answer_that_is_not_json_has_no_citation_data(self, registry):
        registry.answer(DOI_URL, "<html>not a record</html>")

        with pytest.raises(sources.LookupFailed) as raised:
            sources.doi(DOI)

        assert raised.value.reason is reasons.NO_DATA

    def test_an_unknown_doi_is_not_found(self, registry):
        with pytest.raises(fetch.FetchFailed) as raised:
            sources.doi(DOI)

        assert raised.value.reason is reasons.NO_RECORD

    def test_a_service_that_does_not_answer_could_not_be_reached(self, registry):
        registry.fail(DOI_URL, fetch.COULD_NOT_REACH)

        with pytest.raises(fetch.FetchFailed) as raised:
            sources.doi(DOI)

        assert raised.value.reason is reasons.UNREACHABLE


class TestArxiv:
    def test_the_doi_arxiv_registers_is_asked_for_and_the_abstract_address_added(
        self, registry, recorded
    ):
        registry.answer(
            "https://doi.org/10.48550/arXiv.2101.00001",
            recorded("datacite_dataset") | {"DOI": "10.48550/arxiv.2101.00001"},
        )

        found = sources.arxiv("2101.00001")

        assert registry.urls == ["https://doi.org/10.48550/arXiv.2101.00001"]
        assert found["URL"] == "https://arxiv.org/abs/2101.00001"
        assert found["DOI"] == "10.48550/arxiv.2101.00001"

    def test_an_unknown_id_is_not_found(self, registry):
        with pytest.raises(fetch.FetchFailed) as raised:
            sources.arxiv("2101.00001")

        assert raised.value.reason is reasons.NO_RECORD


class TestIsbn:
    def test_the_answer_is_a_book(self, registry, recorded):
        registry.answer(ISBN_URL, recorded("openlibrary_book"))

        found = sources.isbn(ISBN)

        assert found["type"] == "book"
        assert found["title"] == "Introduction to Algorithms: third edition"
        assert found["author"] == [
            {"family": "Cormen", "given": "Thomas H."},
            {"family": "Rivest", "given": "Ronald L."},
        ]
        assert found["publisher"] == "MIT Press"
        assert found["issued"] == {"date-parts": [[2009]]}
        assert found["ISBN"] == ISBN
        assert found["number-of-pages"] == "1292"
        assert found["URL"].startswith("https://openlibrary.org/books/")
        assert registry.calls[0][1] == "application/json"

    def test_a_sparse_answer_is_still_a_book(self, registry, recorded):
        registry.answer(ISBN_URL, recorded("openlibrary_sparse"))

        found = sources.isbn(ISBN)

        assert found == {
            "type": "book",
            "title": "Introduction to Algorithms",
            "ISBN": ISBN,
        }

    def test_an_empty_answer_is_not_found(self, registry, recorded):
        registry.answer(ISBN_URL, recorded("openlibrary_empty"))

        with pytest.raises(sources.LookupFailed) as raised:
            sources.isbn(ISBN)

        assert raised.value.reason is reasons.NO_RECORD

    def test_an_answer_that_is_not_json_has_no_citation_data(self, registry):
        registry.answer(ISBN_URL, "nope")

        with pytest.raises(sources.LookupFailed) as raised:
            sources.isbn(ISBN)

        assert raised.value.reason is reasons.NO_DATA

    def test_a_service_that_does_not_answer_could_not_be_reached(self, registry):
        registry.fail(ISBN_URL, fetch.TIMED_OUT)

        with pytest.raises(fetch.FetchFailed) as raised:
            sources.isbn(ISBN)

        assert raised.value.reason is reasons.UNREACHABLE


class TestPubmed:
    def test_a_summary_listing_a_doi_is_answered_by_the_doi_registry(
        self, registry, recorded
    ):
        registry.answer(PUBMED_URL.format(id="31402780"), recorded("pubmed_with_doi"))
        registry.answer(DOI_URL, recorded("crossref_article"))

        found = sources.pubmed("31402780")

        assert found["title"] == "A global heat flow compilation & map"
        assert found["DOI"] == DOI
        assert found["PMID"] == "31402780"

    def test_a_summary_without_a_doi_gives_a_record_with_the_pubmed_id(
        self, registry, recorded
    ):
        registry.answer(
            PUBMED_URL.format(id="12345678"), recorded("pubmed_without_doi")
        )

        found = sources.pubmed("12345678")

        assert found["type"] == "article-journal"
        assert found["title"] == "Heat flow from the continents"
        assert found["container-title"] == "Nature"
        assert found["author"] == [{"family": "Hooke", "given": "R"}]
        assert found["issued"] == {"date-parts": [[1998]]}
        assert found["PMID"] == "12345678"

    def test_a_listed_doi_the_registry_does_not_know_falls_back_to_the_summary(
        self, registry, recorded
    ):
        registry.answer(PUBMED_URL.format(id="31402780"), recorded("pubmed_with_doi"))

        found = sources.pubmed("31402780")

        assert found["PMID"] == "31402780"
        assert found["DOI"] == DOI
        assert found["title"] == "A global heat flow compilation and map"

    def test_a_doi_registry_that_does_not_answer_is_not_hidden_by_the_summary(
        self, registry, recorded
    ):
        registry.answer(PUBMED_URL.format(id="31402780"), recorded("pubmed_with_doi"))
        registry.fail(DOI_URL, fetch.TIMED_OUT)

        with pytest.raises(fetch.FetchFailed) as raised:
            sources.pubmed("31402780")

        assert raised.value.reason is reasons.UNREACHABLE

    def test_an_unknown_id_is_not_found(self, registry, recorded):
        registry.answer(PUBMED_URL.format(id="99999999"), recorded("pubmed_missing"))

        with pytest.raises(sources.LookupFailed) as raised:
            sources.pubmed("99999999")

        assert raised.value.reason is reasons.NO_RECORD

    def test_a_service_that_does_not_answer_could_not_be_reached(self, registry):
        registry.fail(PUBMED_URL.format(id="12345678"), fetch.COULD_NOT_REACH)

        with pytest.raises(fetch.FetchFailed) as raised:
            sources.pubmed("12345678")

        assert raised.value.reason is reasons.UNREACHABLE
