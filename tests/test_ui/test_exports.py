"""Tests for the writers behind the three downloads of one reference."""

import io
import json
from pathlib import Path

import pytest

from literature.converters import from_csl_json_list, to_csl_json
from literature.importers import BibTeXFormat, RISFormat, RISParser
from literature.importers.bibtex import ENTRY_TYPE_TABLE
from literature.importers.results import Outcome
from literature.importers.ris import REFERENCE_TYPE_TABLE
from literature.models import Item
from literature.ui.exports import BIBTEX_TYPES, RIS_TYPES, ItemExport

SEED = Path(__file__).resolve().parents[2] / "demo" / "seed" / "catalogue.json"
KINDS = ("bibtex", "ris", "csl-json")
AWKWARD = (
    r"Braces {and} \back\slash & ampersands, 100% of $5 #1 a_b ~ ^ "
    "café ß Ünïcode 日本語 \"quoted\" 'single'"
)


@pytest.fixture
def seed_csl(db):
    """Return the CSL JSON of every demo reference, read through the import."""
    from_csl_json_list(json.loads(SEED.read_text()))
    return [to_csl_json(item) for item in Item.objects.order_by("pk")]


def contributors(csl, role="author"):
    """Return the names of one role as comparable tuples, in credited order.

    A particle written ahead of a family name is the same person whether the
    source kept it in the family or on its own, so the two are joined.
    """
    return [
        (
            " ".join(
                filter(None, [name.get("non-dropping-particle"), name.get("family")])
            )
            or None,
            name.get("given"),
            name.get("literal"),
        )
        for name in csl.get(role, [])
    ]


def year_of(csl):
    issued = csl.get("issued") or {}
    parts = issued.get("date-parts")
    return parts[0][0] if parts else issued.get("literal")


def read_bibtex(text):
    """Return the CSL JSON of each entry the package's BibTeX reader finds."""
    reader = BibTeXFormat()
    return [reader.to_csl_json(raw) for raw in reader.parse(io.StringIO(text))]


def read_ris(text):
    """Return the CSL JSON of each entry the package's RIS reader finds."""
    reader = RISFormat()
    return [reader.to_csl_json(raw) for raw in RISParser().parse(io.StringIO(text))]


def reader_for(kind):
    return {"bibtex": read_bibtex, "ris": read_ris}[kind]


def sample(**overrides):
    csl = {
        "id": "Sample2020",
        "type": "article-journal",
        "title": "A title",
        "author": [{"family": "Alpha", "given": "Ada"}],
        "issued": {"date-parts": [[2020]]},
    }
    csl.update(overrides)
    return csl


class TestKinds:
    def test_the_closed_set_is_bibtex_ris_and_csl_json(self):
        assert tuple(ItemExport.kinds()) == KINDS

    def test_an_unknown_kind_is_refused(self):
        with pytest.raises(ValueError):
            ItemExport("endnote")

    @pytest.mark.parametrize(
        ("kind", "extension"),
        [("bibtex", ".bib"), ("ris", ".ris"), ("csl-json", ".json")],
    )
    def test_each_kind_has_its_extension(self, kind, extension):
        assert ItemExport(kind).extension == extension

    @pytest.mark.parametrize("kind", KINDS)
    def test_each_kind_has_a_content_type(self, kind):
        assert "/" in ItemExport(kind).content_type

    def test_every_bibtex_type_is_read_back_as_the_type_it_was_written_from(self):
        for csl_type, entry_type in BIBTEX_TYPES.items():
            assert ENTRY_TYPE_TABLE[entry_type].csl == csl_type

    def test_every_ris_type_is_read_back_as_the_type_it_was_written_from(self):
        for csl_type, ris_type in RIS_TYPES.items():
            assert REFERENCE_TYPE_TABLE[ris_type] == csl_type

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_a_type_the_reader_has_no_row_for_is_written_as_a_document(self, kind):
        (back,) = reader_for(kind)(ItemExport(kind).write(sample(type="review-book")))
        assert back["type"] == "document"


@pytest.mark.django_db
class TestSeedRoundTrip:
    def test_csl_json_reads_back_equivalent(self, seed_csl):
        for csl in seed_csl:
            text = ItemExport("csl-json").write(csl)
            (copy,) = from_csl_json_list(json.loads(text))
            assert to_csl_json(copy) == csl, csl["id"]

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_the_reader_accepts_every_entry(self, seed_csl, kind):
        export = ItemExport(kind)
        reader = {"bibtex": BibTeXFormat, "ris": RISFormat}[kind]()
        for csl in seed_csl:
            result = reader.import_file(io.StringIO(export.write(csl)), dry_run=True)
            outcomes = [entry.outcome for entry in result.entries]
            assert outcomes == [Outcome.CREATED], (csl["id"], result.entries)

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_title_contributors_year_and_key_survive(self, seed_csl, kind):
        export = ItemExport(kind)
        for csl in seed_csl:
            (back,) = reader_for(kind)(export.write(csl))
            assert back["title"] == csl["title"], csl["id"]
            assert contributors(back) == contributors(csl), csl["id"]
            assert contributors(back, "editor") == contributors(csl, "editor")
            assert year_of(back) == year_of(csl), csl["id"]
            assert back["citation-key"] == csl["id"]

    def test_translators_survive_on_a_book_in_ris(self, seed_csl):
        translated = [c for c in seed_csl if c.get("translator")]
        assert translated
        for csl in translated:
            (back,) = read_ris(ItemExport("ris").write(csl))
            assert contributors(back, "translator") == contributors(csl, "translator")


class TestCslJson:
    def test_is_a_one_item_list_with_non_ascii_kept(self):
        text = ItemExport("csl-json").write(sample(title="café"))
        assert json.loads(text) == [
            {**sample(title="café"), "citation-key": "Sample2020"}
        ]
        assert "café" in text

    def test_the_citation_key_is_kept_when_the_reference_has_one(self):
        text = ItemExport("csl-json").write(sample(**{"citation-key": "Own2020"}))
        assert json.loads(text)[0]["citation-key"] == "Own2020"

    def test_unknown_identifier_types_stay_under_custom(self, db):
        (item,) = from_csl_json_list(
            [
                {
                    "citation-key": "Odd",
                    "type": "book",
                    "title": "T",
                    "custom": {"WorldCat": "12345"},
                }
            ]
        )
        csl = to_csl_json(item)
        (loaded,) = json.loads(ItemExport("csl-json").write(csl))
        assert loaded["custom"] == {"WorldCat": "12345"}
        assert "WorldCat" not in {k for k in loaded if k != "custom"}


class TestAwkwardText:
    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_a_title_survives(self, kind):
        csl = sample(title=AWKWARD)
        (back,) = reader_for(kind)(ItemExport(kind).write(csl))
        assert back["title"] == AWKWARD

    @pytest.mark.parametrize(
        "title", ["AT&amp;T", "x &lt;y&gt;", "&#38;", "AT&T", "&#x26; {a}"]
    )
    def test_a_title_that_looks_like_an_entity_survives_in_bibtex(self, title):
        csl = sample(title=title)
        (back,) = reader_for("bibtex")(ItemExport("bibtex").write(csl))
        assert back["title"] == title

    def test_a_title_survives_in_csl_json(self):
        csl = sample(title=AWKWARD)
        (back,) = json.loads(ItemExport("csl-json").write(csl))
        assert back["title"] == AWKWARD

    def test_a_name_survives_in_bibtex(self):
        csl = sample(
            author=[
                {"family": "Müller & {Sons}", "given": "Jörg"},
                {"literal": "Group {A} & B"},
            ]
        )
        (back,) = read_bibtex(ItemExport("bibtex").write(csl))
        assert contributors(back) == contributors(csl)

    def test_a_key_that_is_not_a_bibtex_key_is_made_one(self):
        csl = sample(id="Smith 2020, {a}")
        (back,) = read_bibtex(ItemExport("bibtex").write(csl))
        assert back["title"] == "A title"
        assert " " not in back["citation-key"]
        assert "," not in back["citation-key"]

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_a_multiline_abstract_stays_one_entry(self, kind):
        csl = sample(abstract="First line.\n\nSecond line.")
        entries = reader_for(kind)(ItemExport(kind).write(csl))
        assert len(entries) == 1
        assert entries[0]["abstract"].split() == ["First", "line.", "Second", "line."]

    def test_a_line_break_in_a_title_stays_inside_one_ris_line(self):
        text = ItemExport("ris").write(sample(title="First\nsecond\r\nthird"))
        assert "TI  - First second third\r\n" in text


class TestDatesAndIdentifiers:
    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_a_full_date_keeps_its_precision(self, kind):
        csl = sample(issued={"date-parts": [[2021, 3, 9]]})
        (back,) = reader_for(kind)(ItemExport(kind).write(csl))
        assert back["issued"] == {"date-parts": [[2021, 3, 9]]}

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_a_literal_date_stays_literal(self, kind):
        csl = sample(issued={"literal": "in press"})
        (back,) = reader_for(kind)(ItemExport(kind).write(csl))
        assert back["issued"] == {"literal": "in press"}

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    def test_the_access_date_and_identifiers_survive(self, kind):
        csl = sample(
            accessed={"date-parts": [[2022, 5, 17]]},
            DOI="10.1000/xyz123",
            URL="https://example.org/a",
            ISSN="0028-0836",
        )
        (back,) = reader_for(kind)(ItemExport(kind).write(csl))
        assert back["accessed"] == csl["accessed"]
        for key in ("DOI", "URL", "ISSN"):
            assert back[key] == csl[key]

    @pytest.mark.parametrize("kind", ["bibtex", "ris"])
    @pytest.mark.parametrize("parts", [[["2020", "spring"]], [[None]], [["n.d."]]])
    def test_a_date_the_import_kept_as_raw_parts_is_written_without_error(
        self, kind, parts
    ):
        csl = sample(issued={"date-parts": parts})
        (back,) = reader_for(kind)(ItemExport(kind).write(csl))
        assert back["title"] == "A title"

    def test_a_reference_with_no_date_writes_no_date(self):
        csl = sample()
        del csl["issued"]
        for kind in ("bibtex", "ris"):
            (back,) = reader_for(kind)(ItemExport(kind).write(csl))
            assert "issued" not in back

    def test_a_full_date_writes_its_month_and_the_whole_date_in_bibtex(self):
        csl = sample(issued={"date-parts": [[2021, 3, 9]]})
        lines = ItemExport("bibtex").write(csl).splitlines()
        assert "  year = {2021}," in lines
        assert "  month = {3}," in lines
        assert "  date = {2021-03-09}," in lines


class TestBibtexFields:
    def test_a_chapter_names_its_container_a_book_title(self):
        csl = sample(type="chapter", **{"container-title": "The Book"})
        lines = ItemExport("bibtex").write(csl).splitlines()
        assert "  booktitle = {The {Book}}," in lines
        assert not [line for line in lines if "journal" in line]

    def test_a_suffix_follows_the_family_name(self):
        csl = sample(author=[{"family": "Smith", "given": "Ann", "suffix": "Jr."}])
        lines = ItemExport("bibtex").write(csl).splitlines()
        assert "  author = {Smith, Jr., Ann}," in lines

    @pytest.mark.parametrize(
        ("title", "written"),
        [
            ("Attention Is All You Need", "Attention {Is} {All} {You} {Need}"),
            (
                "Book Review: The theory of groups",
                "Book {Review}: The theory of groups",
            ),
            ("explosion/spaCy: v3 fixes", "explosion/{spaCy}: v3 fixes"),
            ("a Cross-Platform toolkit", "a {Cross}-{Platform} toolkit"),
            ("all lower case", "all lower case"),
        ],
    )
    def test_the_capitals_of_a_title_are_protected_with_braces(self, title, written):
        lines = ItemExport("bibtex").write(sample(title=title)).splitlines()
        assert f"  title = {{{written}}}," in lines
        (back,) = read_bibtex(ItemExport("bibtex").write(sample(title=title)))
        assert back["title"] == title

    def test_a_book_title_is_protected_and_a_journal_is_not(self):
        chapter = sample(type="chapter", **{"container-title": "Big Data Today"})
        lines = ItemExport("bibtex").write(chapter).splitlines()
        assert "  booktitle = {Big {Data} {Today}}," in lines
        article = sample(**{"container-title": "Big Data Today"})
        lines = ItemExport("bibtex").write(article).splitlines()
        assert "  journal = {Big Data Today}," in lines


class TestRisLayout:
    def test_the_entry_opens_with_its_type_and_ends_with_er(self):
        lines = ItemExport("ris").write(sample()).splitlines()
        assert lines[0].startswith("TY  - ")
        assert lines[-1].rstrip() == "ER  -"

    def test_contributors_are_written_in_credited_order(self):
        csl = sample(author=[{"family": "Zed", "given": "Z"}, {"family": "Abe"}])
        lines = ItemExport("ris").write(csl).splitlines()
        assert [line for line in lines if line.startswith("AU")] == [
            "AU  - Zed, Z",
            "AU  - Abe",
        ]

    def test_lines_end_with_carriage_return_and_line_feed(self):
        text = ItemExport("ris").write(sample())
        assert text.endswith("ER  - \r\n")
        assert text.count("\n") == text.count("\r\n")

    @pytest.mark.parametrize(
        ("parts", "written"),
        [
            ([[2021, 3, 9]], "2021/3/9/"),
            ([[2021, 3]], "2021/3//"),
            ([[2021]], "2021///"),
        ],
    )
    def test_a_date_is_written_to_the_precision_it_holds(self, parts, written):
        csl = sample(issued={"date-parts": parts})
        lines = ItemExport("ris").write(csl).splitlines()
        assert "PY  - 2021" in lines
        assert f"DA  - {written}" in lines
        (back,) = read_ris(ItemExport("ris").write(csl))
        assert back["issued"] == {"date-parts": parts}

    def test_a_conference_paper_names_its_proceedings_in_c3_and_reads_back(self):
        csl = sample(type="paper-conference", **{"container-title": "Proceedings"})
        lines = ItemExport("ris").write(csl).splitlines()
        assert lines[0] == "TY  - CONF"
        assert "C3  - Proceedings" in lines
        assert not [line for line in lines if line.startswith(("T2", "C2"))]
        (back,) = read_ris(ItemExport("ris").write(csl))
        assert back["type"] == "paper-conference"
        assert back["container-title"] == "Proceedings"
        assert year_of(back) == 2020

    def test_the_pages_of_an_article_are_written(self):
        lines = ItemExport("ris").write(sample(page="12-15")).splitlines()
        assert "SP  - 12-15" in lines


class TestFileName:
    @pytest.mark.parametrize("kind", KINDS)
    def test_a_plain_key_keeps_its_name_and_takes_the_extension(self, kind):
        export = ItemExport(kind)
        assert export.file_name("Shannon1948") == "Shannon1948" + export.extension

    @pytest.mark.parametrize(
        "key",
        ["10.1000/xyz 123", "a/b\\c", "../../etc/passwd", "Gómez López 2020", "x\ny"],
    )
    def test_awkward_keys_become_safe_names(self, key):
        name = ItemExport("bibtex").file_name(key)
        assert name.endswith(".bib")
        stem = name[: -len(".bib")]
        assert stem
        assert not set(stem) & set('/\\ \n\r\t:*?"<>|')
        assert ".." not in name

    def test_dots_inside_a_key_are_kept_out_of_the_extension_slot(self):
        assert ItemExport("ris").file_name("a.b.c").endswith(".ris")

    def test_a_leading_dot_is_not_kept_so_the_file_is_not_hidden(self):
        assert ItemExport("ris").file_name(".hidden") == "hidden.ris"

    @pytest.mark.parametrize("key", ["", "///", "   ", "...", "\\\\"])
    def test_a_key_of_only_unusable_characters_falls_back(self, key):
        assert ItemExport("csl-json").file_name(key) == "reference.json"
