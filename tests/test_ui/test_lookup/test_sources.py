"""Tests for ``literature/ui/lookup/sources.py``: each kind, on recorded answers."""

import datetime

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

    def test_a_registry_record_keeps_every_author(self, registry, recorded):
        count = sources.MAX_PAGE_NAMES + 50
        record = recorded("crossref_article") | {
            "author": [{"family": f"Name{n}", "given": "G"} for n in range(count)]
        }
        registry.answer(DOI_URL, record)

        found = sources.doi(DOI)

        assert len(found["author"]) == count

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
        assert "URL" not in found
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


PAGE = "https://example.org/articles/heat"
HTML = "text/html; charset=utf-8"


def today_parts():
    """Return today's date as CSL date parts."""
    today = datetime.date.today()
    return {"date-parts": [[today.year, today.month, today.day]]}


class TestTransportFailure:
    @pytest.mark.parametrize(
        ("read", "value", "url"),
        [
            (sources.doi, DOI, DOI_URL),
            (sources.isbn, ISBN, ISBN_URL),
            (sources.pubmed, "12345678", PUBMED_URL.format(id="12345678")),
        ],
    )
    def test_a_registry_that_gives_no_page_did_not_answer(
        self, registry, read, value, url
    ):
        registry.fail(url, fetch.COULD_NOT_OPEN)

        with pytest.raises(fetch.FetchFailed) as raised:
            read(value)

        assert raised.value.reason is reasons.UNREACHABLE


class TestUrl:
    def test_citation_tags_give_the_record(self, registry, recorded_text):
        registry.answer(PAGE, recorded_text("page_citation.html"), HTML)

        found = sources.url(PAGE)

        assert found["title"] == "Heat flow across the shelf"
        assert found["type"] == "article-journal"
        assert found["author"] == [
            {"family": "Lovelace", "given": "Ada"},
            {"family": "Babbage", "given": "Charles"},
        ]
        assert found["container-title"] == "Journal of Shelf Studies"
        assert found["volume"] == "12"
        assert found["page"] == "101-118"
        assert found["issued"] == {"date-parts": [[2021, 5, 14]]}
        assert found["URL"] == PAGE
        assert registry.calls[0][1].startswith("text/html")

    def test_a_page_with_many_author_tags_keeps_only_the_first_hundred(self, registry):
        tags = "".join(
            f'<meta name="citation_author" content="Name{number}, Given">'
            for number in range(sources.MAX_PAGE_NAMES + 50)
        )
        title = '<meta name="citation_title" content="A title">'
        page = f"<html><head>{title}{tags}</head></html>"
        registry.answer(PAGE, page, HTML)

        found = sources.url(PAGE)

        assert len(found["author"]) == sources.MAX_PAGE_NAMES == 100
        assert found["author"][0] == {"family": "Name0", "given": "Given"}

    def test_open_graph_alone_gives_a_webpage(self, registry, recorded_text):
        registry.answer(PAGE, recorded_text("page_opengraph.html"), HTML)

        found = sources.url(PAGE)

        assert found["type"] == "webpage"
        assert found["title"] == "Why shelves are warm"
        assert found["container-title"] == "Field Notes"
        assert found["author"] == [{"family": "Hopper", "given": "Grace"}]
        assert found["issued"] == {"date-parts": [[2022, 2, 3]]}
        assert found["accessed"] == today_parts()

    def test_a_title_alone_gives_a_webpage(self, registry, recorded_text):
        registry.answer(PAGE, recorded_text("page_title_only.html"), HTML)

        found = sources.url(PAGE)

        assert found == {
            "type": "webpage",
            "title": "Notes on a & b",
            "URL": PAGE,
            "accessed": today_parts(),
        }

    def test_citation_tags_keep_the_day_the_page_was_read(
        self, registry, recorded_text
    ):
        registry.answer(PAGE, recorded_text("page_citation.html"), HTML)

        assert sources.url(PAGE)["accessed"] == today_parts()

    def test_tags_naming_a_doi_are_answered_by_the_doi_registry(
        self, registry, recorded_text, recorded
    ):
        registry.answer(PAGE, recorded_text("page_doi_tag.html"), HTML)
        registry.answer(DOI_URL, recorded("crossref_article"))

        found = sources.url(PAGE)

        assert registry.urls == [PAGE, DOI_URL]
        assert found["DOI"] == DOI
        assert found["title"] == "A global heat flow compilation & map"

    def test_a_doi_the_registry_does_not_know_falls_back_to_the_page(
        self, registry, recorded_text
    ):
        registry.answer(PAGE, recorded_text("page_doi_tag.html"), HTML)

        found = sources.url(PAGE)

        assert found["title"] == "A global heat flow compilation"
        assert found["URL"] == PAGE

    def test_a_page_with_no_title_has_no_title_to_cite(self, registry, recorded_text):
        registry.answer(PAGE, recorded_text("page_no_title.html"), HTML)

        with pytest.raises(sources.LookupFailed) as raised:
            sources.url(PAGE)

        assert raised.value.reason is reasons.NO_TITLE

    def test_an_answer_that_is_not_html_could_not_be_opened(self, registry):
        registry.answer(PAGE, b"%PDF-1.7", "application/pdf")

        with pytest.raises(sources.LookupFailed) as raised:
            sources.url(PAGE)

        assert raised.value.reason is reasons.PAGE_UNOPENED

    @pytest.mark.parametrize(
        "cause", [fetch.TOO_LARGE, fetch.NOT_FOUND, fetch.NOT_ANSWERED]
    )
    def test_a_page_over_the_cap_or_one_that_gives_no_page_could_not_be_opened(
        self, registry, cause
    ):
        registry.fail(PAGE, cause)

        with pytest.raises((fetch.FetchFailed, sources.LookupFailed)) as raised:
            sources.url(PAGE)

        assert raised.value.reason is reasons.PAGE_UNOPENED

    def test_a_host_the_site_will_not_contact_is_refused(self, registry):
        registry.fail(PAGE, fetch.NON_PUBLIC)

        with pytest.raises(fetch.FetchFailed) as raised:
            sources.url(PAGE)

        assert raised.value.reason is reasons.HOST_REFUSED


BIBTEX = """@article{one, title={First}, author={Lovelace, Ada}, year={2020}}
@book{two, title={Second}, author={Babbage, Charles}, year={1864}}
@misc{three, title={Third}, year={2001}}"""
RIS = """TY  - JOUR
TI  - A risky title
AU  - Lovelace, Ada
PY  - 2019
ER  - """
BIB_FORMATS = ["literature.importers.bibtex.BibTeXFormat"]


class TestEntry:
    def test_a_bibtex_entry_is_read_without_an_outside_request(self, registry):
        found = sources.entry(BIBTEX.splitlines()[0])

        assert [record["title"] for record in found] == ["First"]
        assert registry.calls == []

    def test_a_ris_entry_is_read_without_an_outside_request(self, registry):
        found = sources.entry(RIS)

        assert [record["title"] for record in found] == ["A risky title"]
        assert registry.calls == []

    def test_a_paste_of_three_entries_gives_three_records(self, registry):
        found = sources.entry(BIBTEX)

        assert [record["title"] for record in found] == ["First", "Second", "Third"]

    def test_a_format_the_site_removed_is_not_read(self, registry, settings):
        settings.LITERATURE = {"BIB_FORMATS": BIB_FORMATS}

        with pytest.raises(sources.LookupFailed) as raised:
            sources.entry(RIS)

        assert raised.value.reason is reasons.FORMAT_UNREAD

    def test_an_entry_that_does_not_parse_could_not_be_read(self, registry):
        with pytest.raises(sources.LookupFailed) as raised:
            sources.entry("@ this is not an entry")

        assert raised.value.reason is reasons.ENTRY_UNREADABLE

    def test_one_bad_entry_among_good_ones_is_one_reason_in_its_place(self, registry):
        paste = (
            RIS + "\nTY  - JOUR\nAU  - Nobody\nER  - \n" + RIS.replace("risky", "last")
        )

        found = sources.entry(paste)

        assert [
            item["title"] if isinstance(item, dict) else item for item in found
        ] == [
            "A risky title",
            reasons.ENTRY_UNREADABLE,
            "A last title",
        ]
