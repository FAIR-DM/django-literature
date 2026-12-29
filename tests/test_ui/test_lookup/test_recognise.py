"""Tests for ``literature/ui/lookup/recognise.py``: what a line or a paste is."""

import time

import pytest

from literature.ui.lookup.recognise import Recognised, recognise, split_paste

BIBTEX = "@article{key,\n  title = {A title},\n  year = {2020}\n}"
RIS = "TY  - JOUR\nTI  - A title\nER  - "
DOI = "10.1093/gji/ggz376"


class TestRecognise:
    @pytest.mark.parametrize(
        "line",
        [
            DOI,
            f"doi:{DOI}",
            f"DOI: {DOI}",
            f"https://doi.org/{DOI}",
            f"http://dx.doi.org/{DOI}",
            f"  {DOI}.  ",
        ],
    )
    def test_every_form_of_a_doi_gives_the_bare_doi(self, line):
        found = recognise(line)

        assert (found.kind, found.value) == ("doi", DOI)

    def test_a_doi_keeps_the_case_it_was_given(self):
        assert recognise("10.1000/AbC.DeF").value == "10.1000/AbC.DeF"

    @pytest.mark.parametrize(
        "line",
        [
            "2101.00001",
            "2101.00001v3",
            "arXiv:2101.00001",
            "arxiv: 2101.00001v2",
            "https://arxiv.org/abs/2101.00001",
            "http://www.arxiv.org/pdf/2101.00001v2",
        ],
    )
    def test_every_form_of_an_arxiv_id_gives_the_bare_id(self, line):
        found = recognise(line)

        assert (found.kind, found.value) == ("arxiv", "2101.00001")

    @pytest.mark.parametrize(
        ("line", "digits"),
        [
            ("9780306406157", "9780306406157"),
            ("978-0-306-40615-7", "9780306406157"),
            ("978 0 306 40615 7", "9780306406157"),
            ("ISBN 978-0-306-40615-7", "9780306406157"),
            ("isbn:0306406152", "0306406152"),
            ("ISBN-10: 0-306-40615-2", "0306406152"),
            ("080442957X", "080442957X"),
            ("0-8044-2957-X", "080442957X"),
            ("0-8044-2957-x", "080442957X"),
        ],
    )
    def test_every_form_of_an_isbn_gives_its_digits(self, line, digits):
        found = recognise(line)

        assert (found.kind, found.value) == ("isbn", digits)

    @pytest.mark.parametrize("line", ["9780306406158", "ISBN 0-306-40615-3"])
    def test_a_bad_check_digit_is_not_an_isbn(self, line):
        assert recognise(line).kind == ""

    @pytest.mark.parametrize(
        ("line", "value"),
        [("12345678", "12345678"), ("PMID 12345678", "12345678"), ("pmid:31", "31")],
    )
    def test_a_pubmed_id_gives_its_digits(self, line, value):
        found = recognise(line)

        assert (found.kind, found.value) == ("pubmed", value)

    def test_a_bare_number_below_the_floor_is_not_a_pubmed_id(self):
        assert recognise("1234").kind == ""

    @pytest.mark.parametrize(
        ("line", "value"),
        [
            ("https://example.org/a", "https://example.org/a"),
            ("http://example.org/a?b=1", "http://example.org/a?b=1"),
            ("www.example.org/a", "https://www.example.org/a"),
        ],
    )
    def test_a_web_address_is_a_url(self, line, value):
        found = recognise(line)

        assert (found.kind, found.value) == ("url", value)

    def test_a_doi_org_address_is_a_doi_and_an_arxiv_address_an_arxiv_id(self):
        assert recognise(f"https://doi.org/{DOI}").kind == "doi"
        assert recognise("https://arxiv.org/abs/2101.00001").kind == "arxiv"

    def test_other_pages_of_those_hosts_stay_addresses(self):
        assert recognise("https://doi.org/about").kind == "url"
        assert recognise("https://arxiv.org/list/hep-th/new").kind == "url"

    @pytest.mark.parametrize(
        "line",
        ["", "   ", "Smith 2020, a paper about rocks", "see 10.1093/gji/ggz376 here"],
    )
    def test_anything_else_is_unrecognised(self, line):
        found = recognise(line)

        assert found.kind == ""
        assert found.value == line.strip()

    def test_each_kind_has_a_label_with_its_value(self):
        assert DOI in recognise(DOI).label
        assert recognise("12345678").label.endswith("12345678")
        assert recognise("nonsense").label == ""

    def test_an_isbn_label_names_the_registry_that_answers(self):
        assert (
            recognise("9780262033848").label == "ISBN 9780262033848, from Open Library"
        )


class TestSplitPaste:
    @pytest.mark.parametrize(
        ("paste", "label"), [(BIBTEX, "BibTeX entry"), (RIS, "RIS entry")]
    )
    def test_an_entry_item_is_labelled_with_its_format(self, paste, label):
        assert split_paste(paste)[0].label == label

    def test_each_item_keeps_the_line_as_it_was_typed(self):
        items = split_paste("  978-0-262-03384-8 \nhello there")

        assert [item.value for item in items] == ["9780262033848", "hello there"]
        assert [item.typed for item in items] == ["978-0-262-03384-8", "hello there"]

    @pytest.mark.parametrize("paste", [BIBTEX, f"\n  {BIBTEX}", RIS])
    def test_a_bibtex_or_ris_paste_is_one_entry_item(self, paste):
        items = split_paste(paste)

        assert [item.kind for item in items] == ["entry"]
        assert items[0].value == paste.strip()

    def test_each_line_is_an_item_in_order(self):
        items = split_paste(f"{DOI}\n2101.00001\n12345678")

        assert [(i.kind, i.value) for i in items] == [
            ("doi", DOI),
            ("arxiv", "2101.00001"),
            ("pubmed", "12345678"),
        ]

    def test_a_repeated_line_is_kept_once(self):
        items = split_paste(f"{DOI}\nhttps://doi.org/{DOI}\n2101.00001\n{DOI}")

        assert [i.kind for i in items] == ["doi", "arxiv"]

    def test_the_cost_of_splitting_a_paste_grows_with_its_length_not_faster(self):
        def fastest(lines):
            text = "\n".join(f"10.1000/line{number}" for number in range(lines))
            runs = []
            for _ in range(3):
                started = time.perf_counter()
                items = split_paste(text)
                runs.append(time.perf_counter() - started)
                assert len(items) == lines
            return min(runs)

        # Four times the input takes about four times as long when each line is
        # handled once; a quadratic loop would take sixteen times as long.
        assert fastest(20_000) < 8 * fastest(5_000)

    def test_a_repeated_unrecognised_line_is_kept_once(self):
        assert len(split_paste("nonsense\nnonsense")) == 1

    def test_blank_lines_are_dropped(self):
        items = split_paste(f"\n\n{DOI}\n   \n\n2101.00001\n")

        assert len(items) == 2

    def test_a_bibtex_line_among_dois_is_a_line_that_is_not_recognised(self):
        items = split_paste(f"{DOI}\n@article{{key,\n2101.00001")

        assert [i.kind for i in items] == ["doi", "", "arxiv"]

    def test_an_empty_paste_gives_no_items(self):
        assert split_paste("  \n \n") == []

    def test_items_are_recognised_values(self):
        assert split_paste(DOI) == [recognise(DOI)]
        assert isinstance(split_paste(DOI)[0], Recognised)
