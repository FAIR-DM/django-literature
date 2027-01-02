"""Tests for the RIS format (FS-005).

Corpus files live in ``tests/data/ris/``. See ``genuine/SOURCE.md`` for what each real export
carries and ``constructed/`` for the one file per malformation.
"""

import io
import re
from pathlib import Path

import pytest
from partial_dates import PartialDate, Precision

from literature.importers import available_formats, get_format
from literature.importers.base import BibFormat
from literature.importers.exceptions import EntryError, ParseError, SkipEntry
from literature.importers.results import Outcome
from literature.importers.ris import (
    REFERENCE_TYPE_TABLE,
    RISEntry,
    RISFormat,
    RISParser,
    _consumed_tags,
)
from literature.models import Item

DATA = Path(__file__).parent.parent / "data" / "ris"

#: Every genuine producer export in the corpus, discovered from the directory rather than listed,
#: so a fixture added later is swept by the corpus-wide tests instead of quietly sitting outside
#: them. Sorted for a stable parametrize id order.
GENUINE_FILES = sorted(
    f"genuine/{path.name}" for path in (DATA / "genuine").glob("*.ris")
)


def fixture(relative_path):
    """Open a corpus file for reading, in binary mode.

    ``RISParser`` decodes the file itself (``utf-8-sig``, with a translatable
    ``ParseError`` on failure) rather than trusting the caller's mode, so
    every RIS fixture is opened in binary — the same way a caller handing
    over an uploaded file would.
    """
    return (DATA / relative_path).open("rb")


def fixture_text(relative_path):
    """Open a corpus file in text mode, as a caller that already decoded it would.

    Plain ``utf-8``, not ``utf-8-sig``: a text handle must reach :class:`RISParser` with no
    BOM-stripping of its own.
    """
    return (DATA / relative_path).open(encoding="utf-8")


def entry(ty="JOUR", index=0, **single_tags):
    """Build one :class:`RISEntry` directly, without going through the parser.

    ``single_tags`` names lowercase RIS tags (``ty``, ``au`` become ``TY``, ``AU``); a value that
    is a list becomes one ``(tag, value)`` pair per element, in order, which is how a repeatable
    tag (``AU``, ``A2``, ``SN``, ...) carries more than one value (``RISEntry.values``). This
    mirrors ``tests/test_importers/test_bibtex.py``'s own ``entry()`` builder for the sibling
    format, adapted for RIS's ordered-tuple entry shape rather than BibTeX's field dict.
    """
    tags = [("TY", ty)]
    for tag, value in single_tags.items():
        # A leading underscore lets a caller name a tag that collides with a Python keyword
        # (``_is`` for RIS's ``IS``), the same way ``is_`` would for a trailing collision.
        name = tag.lstrip("_").upper()
        values = value if isinstance(value, list) else [value]
        tags.extend((name, v) for v in values)
    return RISEntry(tags=tuple(tags), index=index, start_line=1)


#: Fingerprints recorded for each genuine producer file,
#: checked byte-for-byte rather than assumed, so a corpus file silently
#: replaced by something else fails this test instead of every later one
#: that trusts it.
GENUINE_FINGERPRINTS = {
    "endnote.ris": (b"\nID  - ", b"\nKW  - article\nbiostratigraphy\n"),
    "scopus.ris": (
        b"DB  - Scopus",
        b"N1  - Export Date:",
        b"scopus.com/inward/record.uri",
    ),
    "webofscience.ris": (b"AN  - WOS:", b"WE  - Science Citation Index Expanded"),
    "mendeley.ris": (b"AU  - Boisvert, C\n", b"\nUR  - https://www.embase.com/"),
}

#: The files that hold the same ten references, confirmed by DOI (genuine/SOURCE.md). Not all
#: of ``GENUINE_FINGERPRINTS``: Scopus and Web of Science publish different reference sets upstream,
#: which is why the equivalence run reaches for ``constructed/equivalence_*.ris`` for those two.
GENUINE_MATCHED_SET = ("endnote.ris", "mendeley.ris")


class TestGenuineCorpus:
    def test_every_producer_file_is_present_and_non_empty(self):
        for name in GENUINE_FINGERPRINTS:
            content = (DATA / "genuine" / name).read_bytes()
            assert content, f"{name} is empty"

    def test_the_fingerprint_map_names_every_file_on_disk(self):
        assert set(GENUINE_FINGERPRINTS) == {
            path.name for path in (DATA / "genuine").glob("*.ris")
        }

    def test_every_producer_file_carries_its_fingerprint(self):
        for name, fingerprints in GENUINE_FINGERPRINTS.items():
            content = (DATA / "genuine" / name).read_bytes()
            for needle in fingerprints:
                assert needle in content, (
                    f"{name} is missing its fingerprint {needle!r}"
                )

    def test_scopus_and_webofscience_carry_a_byte_order_mark(self):
        for name in ("scopus.ris", "webofscience.ris"):
            content = (DATA / "genuine" / name).read_bytes()
            assert content.startswith(b"\xef\xbb\xbf"), (
                f"{name} should carry a byte-order mark"
            )

    def test_endnote_carries_no_byte_order_mark(self):
        content = (DATA / "genuine" / "endnote.ris").read_bytes()
        assert not content.startswith(b"\xef\xbb\xbf")

    def test_every_producer_file_holds_ten_entries(self):
        for name in GENUINE_FINGERPRINTS:
            content = (DATA / "genuine" / name).read_bytes()
            assert content.count(b"TY  - JOUR") == 10, name

    def test_the_matched_set_holds_the_same_dois_and_the_others_do_not(self):

        def dois(name: str) -> set[str]:
            text = (DATA / "genuine" / name).read_text(encoding="utf-8-sig")
            return {
                line[6:].strip().lower()
                for line in text.splitlines()
                if line.startswith("DO  - ")
            }

        matched = [dois(name) for name in GENUINE_MATCHED_SET]
        assert len(matched[0]) == 10
        assert all(other == matched[0] for other in matched[1:])
        for name in ("scopus.ris", "webofscience.ris"):
            assert not dois(name) & matched[0], (
                f"{name} unexpectedly shares the matched set"
            )


#: The full constructed corpus, named rather than discovered, so a file added or removed without
#: updating this set fails here instead of quietly shrinking what the corpus covers (see
#: test_bibtex.py's UNREADABLE_FIXTURES for the same convention).
CONSTRUCTED_FIXTURES = {
    "empty.ris",
    "missing_final_er.ris",
    "no_ty_anywhere.ris",
    "tag_block_no_ty_after_valid_entry.ris",
    "header_before_first_entry.ris",
    "byte_order_mark.ris",
    "crlf_line_endings.ris",
    "single_space_separator.ris",
    "wrapped_prose.ris",
    "endnote_multivalue_continuation.ris",
    "ty_only.ris",
    "truncated_final_entry.ris",
    "cp1252_encoded.ris",
    "long_unmapped_tag_value.ris",
    "bulk_several_hundred_entries.ris",
    "chapter_with_editors.ris",
    "equivalence_scopus.ris",
    "equivalence_webofscience.ris",
    "control_characters_in_values.ris",
    "injection_looking_values.ris",
}


class TestConstructedCorpus:
    def test_the_named_fixture_set_is_exactly_what_is_on_disk(self):
        on_disk = {p.name for p in (DATA / "constructed").glob("*.ris")}
        assert on_disk == CONSTRUCTED_FIXTURES

    def test_empty_file_is_truly_empty(self):
        assert (DATA / "constructed" / "empty.ris").read_bytes() == b""

    def test_missing_final_er_has_a_ty_and_no_er(self):
        content = (DATA / "constructed" / "missing_final_er.ris").read_text()
        assert content.count("TY  - ") == 1
        assert not any(line.startswith("ER") for line in content.splitlines())

    def test_no_ty_anywhere_has_tag_lines_but_no_ty(self):
        content = (DATA / "constructed" / "no_ty_anywhere.ris").read_text()
        assert "TY" not in content
        assert content.count(" - ") >= 2

    def test_tag_block_after_valid_entry_has_two_er_and_one_ty(self):
        content = (
            DATA / "constructed" / "tag_block_no_ty_after_valid_entry.ris"
        ).read_text()
        assert content.count("TY  - ") == 1
        assert content.count("ER  -") == 2

    def test_header_precedes_the_first_ty(self):
        content = (DATA / "constructed" / "header_before_first_entry.ris").read_text()
        assert content.index("Provider:") < content.index("TY  - ")

    def test_byte_order_mark_file_starts_with_a_bom(self):
        assert (
            (DATA / "constructed" / "byte_order_mark.ris")
            .read_bytes()
            .startswith(b"\xef\xbb\xbf")
        )

    def test_crlf_file_uses_crlf_throughout(self):
        content = (DATA / "constructed" / "crlf_line_endings.ris").read_bytes()
        assert b"\r\n" in content
        assert b"\n" not in content.replace(b"\r\n", b"")

    def test_single_space_separator_file_has_no_double_space_before_dash(self):
        content = (DATA / "constructed" / "single_space_separator.ris").read_text()
        assert "  - " not in content
        assert " - " in content

    def test_wrapped_prose_file_has_an_indented_continuation_line(self):
        content = (DATA / "constructed" / "wrapped_prose.ris").read_text()
        lines = content.splitlines()
        assert any(line.startswith("   ") for line in lines)

    def test_endnote_multivalue_file_has_unindented_continuation_lines(self):
        content = (
            DATA / "constructed" / "endnote_multivalue_continuation.ris"
        ).read_text()
        lines = content.splitlines()
        # "biostratigraphy" is a KW continuation line, unindented -- EndNote's own convention,
        # the opposite of the wrapped-prose fixture above.
        assert "biostratigraphy" in lines

    def test_ty_only_file_has_no_other_tag(self):
        content = (DATA / "constructed" / "ty_only.ris").read_text()
        tag_lines = [line for line in content.splitlines() if line.strip()]
        assert tag_lines == ["TY  - JOUR", "ER  -"]

    def test_truncated_file_has_a_complete_entry_and_an_incomplete_one(self):
        content = (DATA / "constructed" / "truncated_final_entry.ris").read_text()
        assert content.count("TY  - ") == 2
        assert content.count("ER  -") == 1

    def test_cp1252_file_is_not_valid_utf8(self):
        content = (DATA / "constructed" / "cp1252_encoded.ris").read_bytes()
        with pytest.raises(UnicodeDecodeError):
            content.decode("utf-8-sig")

    def test_long_unmapped_tag_value_exceeds_the_identifier_cap(self):
        content = (DATA / "constructed" / "long_unmapped_tag_value.ris").read_text()
        z9_line = next(line for line in content.splitlines() if line.startswith("Z9"))
        assert len(z9_line) > 500


class TestSubstitutedChapterFixture:
    def test_the_fixture_is_a_chapter_carrying_editors_and_a_book_title(self):
        content = (DATA / "constructed" / "chapter_with_editors.ris").read_text()
        assert content.count("TY  - CHAP") == 1
        assert content.count("A2  - ") == 2
        assert "T2  - " in content

    def test_the_fixture_follows_endnote_shape_rather_than_claiming_to_be_an_export(
        self,
    ):
        content = (DATA / "constructed" / "chapter_with_editors.ris").read_bytes()
        assert not content.startswith(b"\xef\xbb\xbf")
        assert b"\nID  - " in content

    def test_the_chapter_imports_with_its_editors_and_its_containing_book(self):
        with fixture("constructed/chapter_with_editors.ris") as handle:
            entries = list(RISFormat().parse(handle))
        assert len(entries) == 1
        csl = RISFormat().to_csl_json(entries[0])
        assert csl["type"] == "chapter"
        assert csl["container-title"] == "Handbook of Micropalaeontology"
        assert [editor["family"] for editor in csl["editor"]] == [
            "Vandenberghe",
            "Speijer",
        ]
        assert [author["family"] for author in csl["author"]] == ["Okada", "Bukry"]

    def test_bulk_file_holds_several_hundred_entries(self):
        content = (
            DATA / "constructed" / "bulk_several_hundred_entries.ris"
        ).read_text()
        assert content.count("TY  - ") == 500


#: The tolerant RIS tag-line grammar, duplicated so the corpus checks do not depend on
#: ``RISParser``.
_TAG_LINE_RE = re.compile(r"^[A-Z][A-Z0-9]\s{0,2}-\s?.*$")

NEGATIVE_FIXTURES = {"wos_native_tagged.ris", "bibtex_under_ris_name.ris"}


class TestNegativeCorpus:
    def test_the_named_fixture_set_is_exactly_what_is_on_disk(self):
        on_disk = {p.name for p in (DATA / "negative").glob("*.ris")}
        assert on_disk == NEGATIVE_FIXTURES

    def test_neither_file_is_empty(self):
        for name in NEGATIVE_FIXTURES:
            assert (DATA / "negative" / name).read_bytes(), name

    def test_neither_file_contains_a_line_matching_the_ris_tag_grammar(self):
        for name in NEGATIVE_FIXTURES:
            content = (DATA / "negative" / name).read_text(
                encoding="utf-8", errors="replace"
            )
            matching = [
                line for line in content.splitlines() if _TAG_LINE_RE.match(line)
            ]
            assert matching == [], f"{name} has RIS-tag-shaped lines: {matching!r}"

    def test_wos_native_carries_its_own_two_letter_tags_with_no_dash(self):
        content = (DATA / "negative" / "wos_native_tagged.ris").read_text()
        assert "FN Clarivate Analytics Web of Science" in content

    def test_bibtex_file_carries_bibtex_syntax(self):
        content = (DATA / "negative" / "bibtex_under_ris_name.ris").read_text()
        assert content.startswith("@article{")


class TestRISParserFraming:
    def test_yields_raw_tags_in_source_order(self):
        with fixture("constructed/missing_final_er.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert len(entries) == 1
        assert entries[0].tags == (
            ("TY", "JOUR"),
            ("AU", "Smith, J."),
            ("TI", "An entry whose closing ER tag was never written"),
            ("PY", "2020"),
        )

    def test_recovers_the_final_entry_when_er_is_missing(self):
        with fixture("constructed/missing_final_er.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert len(entries) == 1
        assert entries[0].values("TY") == ["JOUR"]

    def test_closes_at_the_next_ty_when_er_is_missing_mid_file(self):
        with fixture("constructed/truncated_final_entry.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert len(entries) == 2
        assert entries[0].values("TI") == [
            "A complete entry recovered before the truncation"
        ]
        assert entries[1].values("AU") == ["Jones,"]

    def test_entries_carry_their_index_in_source_order(self):
        with fixture("constructed/truncated_final_entry.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert [entry.index for entry in entries] == [0, 1]

    def test_the_first_entry_starts_at_line_one(self):
        with fixture("constructed/missing_final_er.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].start_line == 1

    def test_a_later_entry_starts_at_its_own_ty_line(self):
        with fixture("constructed/truncated_final_entry.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[1].start_line == 7

    def test_tolerates_the_single_space_separator_variant(self):
        with fixture("constructed/single_space_separator.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].values("TY") == ["JOUR"]
        assert entries[0].values("AU") == ["Smith, J."]

    def test_tolerates_a_byte_order_mark(self):
        with fixture("constructed/byte_order_mark.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert len(entries) == 1
        assert entries[0].values("TY") == ["JOUR"]

    def test_tolerates_crlf_line_endings(self):
        with fixture("constructed/crlf_line_endings.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert len(entries) == 1
        assert entries[0].values("PY") == ["2020"]

    def test_an_empty_file_yields_no_entries(self):
        with fixture("constructed/empty.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries == []


class TestRISParserEncoding:
    def test_decodes_utf8_sig_and_strips_the_bom(self):
        with fixture("constructed/byte_order_mark.ris") as handle:
            entries = list(RISParser().parse(handle))
        # A leftover BOM character would corrupt TY's own value; it doesn't.
        assert entries[0].values("TY") == ["JOUR"]

    def test_raises_parse_error_naming_the_encoding_and_offset_on_undecodable_bytes(
        self,
    ):
        with fixture("constructed/cp1252_encoded.ris") as handle:
            with pytest.raises(ParseError) as excinfo:
                list(RISParser().parse(handle))
        message = str(excinfo.value)
        assert "utf-8" in message
        assert "18" in message


class TestParseAcceptsEitherHandle:
    @pytest.mark.django_db
    def test_binary_and_text_handles_produce_the_same_entry_results(self):
        with fixture("constructed/crlf_line_endings.ris") as handle:
            binary_result = RISFormat().import_file(handle, dry_run=True)
        with fixture_text("constructed/crlf_line_endings.ris") as handle:
            text_result = RISFormat().import_file(handle, dry_run=True)

        def as_pairs(result):
            return [(e.outcome, e.handle) for e in result]

        assert as_pairs(binary_result) == as_pairs(text_result)
        assert binary_result.created, (
            "the fixture is expected to produce created entries"
        )


class TestRISParserStreaming:
    def test_consuming_one_entry_leaves_the_remainder_unread(self, monkeypatch):
        real_pattern = RISParser._TAG_RE
        calls = []

        class _CountingPattern:
            def match(self, line):
                calls.append(line)
                return real_pattern.match(line)

        monkeypatch.setattr(RISParser, "_TAG_RE", _CountingPattern())

        with fixture("constructed/bulk_several_hundred_entries.ris") as handle:
            generator = RISParser().parse(handle)
            first = next(generator)

        assert first.index == 0
        # 500 entries at 5 lines each is 2500 lines; consuming only the first entry must not have
        # scanned anywhere close to that -- this is what fails if parse() is ever rewritten to
        # build a list before yielding.
        assert len(calls) < 20, (
            f"scanned {len(calls)} lines to yield just the first entry"
        )


class TestContinuationLines:
    def test_a_scalar_tag_continuation_is_joined_with_a_single_space(self):
        with fixture("constructed/wrapped_prose.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].values("TI") == [
            "Tropical cyclones and the organization of mangrove forests: a review"
        ]

    def test_a_prose_tag_continued_across_several_lines_joins_them_all(self):
        with fixture("constructed/wrapped_prose.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].values("AB") == [
            "This abstract is written across several lines the way Web of Science wraps long "
            "prose, indented but not tagged, and must be read as one continuous value joined "
            "with spaces."
        ]

    def test_indentation_plays_no_part_in_the_scalar_join(self):
        with fixture("constructed/wrapped_prose.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert "   " not in entries[0].values("TI")[0]

    def test_a_repeatable_tags_continuation_lines_each_become_another_value(self):
        with fixture("constructed/endnote_multivalue_continuation.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].values("KW") == [
            "article",
            "biostratigraphy",
            "Colorado",
            "dinosaur",
        ]

    def test_a_second_repeatable_tag_in_the_same_entry_is_independent(self):
        with fixture("constructed/endnote_multivalue_continuation.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].values("SN") == ["1932-8494", "1932-8486"]

    def test_repeatable_continuation_lines_are_not_joined_into_one_value(self):
        with fixture("constructed/endnote_multivalue_continuation.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert "biostratigraphy" not in entries[0].values("KW")[0]

    def test_a_tag_before_and_after_the_continued_one_is_unaffected(self):
        with fixture("constructed/endnote_multivalue_continuation.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[0].values("TI") == [
            "A new specimen described from several untagged continuation lines"
        ]
        assert entries[0].values("PY") == ["2023"]


def _first_entry_csl(byte_content: bytes) -> dict:
    """Parse ``byte_content`` and map its first entry to CSL JSON, in one step."""
    return RISFormat().to_csl_json(next(RISParser().parse(io.BytesIO(byte_content))))


class TestSeparationTolerance:
    _CANONICAL_BOM_ENTRY = b"TY  - JOUR\nAU  - Smith, J.\nTI  - An entry whose file carries a byte-order mark\nPY  - 2020\nER  -\n"
    _CANONICAL_SINGLE_SPACE_ENTRY = b"TY  - JOUR\nAU  - Smith, J.\nTI  - An entry using the single-space separator variant\nPY  - 2020\nER  -\n"

    def test_crlf_line_endings_yield_the_same_csl_json_as_the_canonical_form(self):
        with fixture("constructed/crlf_line_endings.ris") as handle:
            csl = _first_entry_csl(handle.read())
        assert csl == _first_entry_csl(self._CANONICAL_BOM_ENTRY)

    def test_a_byte_order_mark_yields_the_same_csl_json_as_the_canonical_form(self):
        with fixture("constructed/byte_order_mark.ris") as handle:
            csl = _first_entry_csl(handle.read())
        assert csl == _first_entry_csl(self._CANONICAL_BOM_ENTRY)

    def test_single_space_separator_yields_the_same_csl_json_as_the_canonical_form(
        self,
    ):
        with fixture("constructed/single_space_separator.ris") as handle:
            csl = _first_entry_csl(handle.read())
        assert csl == _first_entry_csl(self._CANONICAL_SINGLE_SPACE_ENTRY)

    def test_wrapped_continuation_lines_join_into_the_field_they_belong_to(self):
        with fixture("constructed/wrapped_prose.ris") as handle:
            csl = _first_entry_csl(handle.read())
        assert (
            csl["title"]
            == "Tropical cyclones and the organization of mangrove forests: a review"
        )
        assert csl["container-title"] == "Annals of Botany"
        assert csl["abstract"].startswith(
            "This abstract is written across several lines"
        )
        # A continuation line correctly joined is not also mistaken for an unknown tag.
        assert "custom" not in csl

    def test_inconsistent_blank_lines_between_entries_still_yields_all_of_them(self):
        raw = (
            b"TY  - JOUR\nAU  - First, A.\nTI  - No blank line follows\nPY  - 2020\nER  -\n"
            b"TY  - JOUR\nAU  - Second, B.\nTI  - One blank line follows\nPY  - 2021\nER  -\n\n\n"
            b"TY  - JOUR\nAU  - Third, C.\nTI  - Two blank lines follow\nPY  - 2022\nER  -\n"
        )
        entries = list(RISParser().parse(io.BytesIO(raw)))
        assert [e.values("AU") for e in entries] == [
            ["First, A."],
            ["Second, B."],
            ["Third, C."],
        ]

    @pytest.mark.django_db
    def test_a_crlf_file_imports_as_one_created_entry(self):
        with fixture("constructed/crlf_line_endings.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result.created) == 1
        assert (
            result.created[0].item.title
            == "An entry whose file carries a byte-order mark"
        )

    @pytest.mark.django_db
    def test_a_byte_order_mark_file_imports_as_one_created_entry(self):
        with fixture("constructed/byte_order_mark.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result.created) == 1
        assert (
            result.created[0].item.title
            == "An entry whose file carries a byte-order mark"
        )

    @pytest.mark.django_db
    def test_a_single_space_separator_file_imports_as_one_created_entry(self):
        with fixture("constructed/single_space_separator.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result.created) == 1
        assert (
            result.created[0].item.title
            == "An entry using the single-space separator variant"
        )


class TestWholeFileOutcomes:
    def test_empty_file_succeeds_with_an_empty_result(self):
        with fixture("constructed/empty.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.ok
        assert list(result) == []

    def test_tag_lines_with_no_ty_anywhere_is_reported_as_a_failed_entry(self):
        with fixture("constructed/no_ty_anywhere.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 1
        assert result.entries[0].outcome == Outcome.FAILED
        assert "TY" in result.entries[0].reason

    def test_a_bibtex_file_under_a_ris_name_is_reported_as_a_failed_entry(self):
        with fixture("negative/bibtex_under_ris_name.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 1
        assert result.entries[0].outcome == Outcome.FAILED

    def test_a_wos_native_tagged_file_is_reported_as_a_failed_entry(self):
        with fixture("negative/wos_native_tagged.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 1
        assert result.entries[0].outcome == Outcome.FAILED

    def test_undecodable_bytes_are_reported_as_a_failed_entry_naming_the_encoding(self):
        with fixture("constructed/cp1252_encoded.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 1
        assert result.entries[0].outcome == Outcome.FAILED
        assert "utf-8" in result.entries[0].reason

    def test_header_material_is_reported_as_one_skipped_entry(self):
        with fixture("constructed/header_before_first_entry.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.entries[0].outcome == Outcome.SKIPPED

    def test_header_material_names_itself_as_the_reason(self):
        with fixture("constructed/header_before_first_entry.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.entries[0].reason is not None
        assert "header" in result.entries[0].reason.lower()

    def test_header_material_produces_no_item(self):
        with fixture("constructed/header_before_first_entry.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.entries[0].item is None

    def test_a_file_with_no_header_reports_no_skip_at_all(self):
        with fixture("constructed/missing_final_er.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.skipped == []

    def test_no_import_ever_raises_on_this_corpus(self):
        every_file = list((DATA / "constructed").glob("*.ris")) + list(
            (DATA / "negative").glob("*.ris")
        )
        for path in every_file:
            with path.open("rb") as handle:
                RISFormat().import_file(handle)  # must not raise


class TestMalformedEntryFailsAlone:
    def test_the_parser_yields_the_stray_block_as_its_own_entry(self):
        with fixture("constructed/tag_block_no_ty_after_valid_entry.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert len(entries) == 2
        assert entries[1].values("TY") == []
        assert entries[1].values("AU") == ["Jones, K."]
        assert entries[1].values("TI") == ["A second block with no TY tag of its own"]

    def test_the_stray_block_carries_the_next_index_and_its_own_start_line(self):
        with fixture("constructed/tag_block_no_ty_after_valid_entry.ris") as handle:
            entries = list(RISParser().parse(handle))
        assert entries[1].index == 1
        assert entries[1].start_line == 7

    def test_to_csl_json_raises_entry_error_naming_the_missing_ty(self):
        with fixture("constructed/tag_block_no_ty_after_valid_entry.ris") as handle:
            entries = list(RISParser().parse(handle))
        with pytest.raises(EntryError) as excinfo:
            RISFormat().to_csl_json(entries[1])
        assert "TY" in str(excinfo.value)

    @pytest.mark.django_db
    def test_the_good_entry_is_created_and_the_stray_block_is_reported_failed(self):
        with fixture("constructed/tag_block_no_ty_after_valid_entry.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 2
        assert result.entries[0].outcome == Outcome.CREATED
        assert result.entries[1].outcome == Outcome.FAILED
        assert "TY" in result.entries[1].reason

    @pytest.mark.django_db
    def test_the_good_entry_is_actually_stored(self):
        with fixture("constructed/tag_block_no_ty_after_valid_entry.ris") as handle:
            RISFormat().import_file(handle)
        assert Item.objects.count() == 1
        item = Item.objects.get()
        author = item.item_names.get(role="author").name
        assert author.family == "Smith"


class TestTyOnlySkipped:
    @pytest.mark.django_db
    def test_the_entry_is_reported_skipped_and_the_import_still_succeeds(self):
        with fixture("constructed/ty_only.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 1
        assert result.entries[0].outcome == Outcome.SKIPPED
        assert result.ok

    @pytest.mark.django_db
    def test_the_entry_stores_no_item(self):
        with fixture("constructed/ty_only.ris") as handle:
            RISFormat().import_file(handle)
        assert Item.objects.count() == 0

    def test_to_csl_json_raises_skip_entry_for_a_ty_only_entry(self):
        with pytest.raises(SkipEntry):
            RISFormat().to_csl_json(entry())

    @pytest.mark.django_db
    def test_the_entry_names_ty_as_the_reason(self):
        with fixture("constructed/ty_only.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.entries[0].reason is not None
        assert "TY" in result.entries[0].reason

    def test_a_tag_present_with_an_empty_value_is_not_ty_only(self):
        csl = RISFormat().to_csl_json(entry(ab=""))
        assert csl["type"]


@pytest.mark.django_db
class TestImportingTheSameFileTwice:
    def test_every_entry_is_stored_again_under_the_key_it_got_the_first_time(self):
        with fixture("genuine/scopus.ris") as handle:
            first = RISFormat().import_file(handle)
        keys_after_first = sorted(Item.objects.values_list("citation_key", flat=True))
        with fixture("genuine/scopus.ris") as handle:
            second = RISFormat().import_file(handle)

        created = len(first.created)
        assert created > 0
        assert len(second.created) == created
        assert Item.objects.count() == 2 * created
        assert sorted(Item.objects.values_list("citation_key", flat=True)) == sorted(
            keys_after_first * 2
        )


class TestRegistration:
    def test_is_a_bibformat(self):
        assert issubclass(RISFormat, BibFormat)

    def test_names_itself(self):
        assert RISFormat.name == "ris"
        assert RISFormat.label

    def test_reachable_from_the_importers_namespace(self):
        import literature.importers as importers

        assert importers.RISFormat is RISFormat

    def test_shipped_by_default(self):
        assert "ris" in available_formats()

    def test_bibtex_is_still_shipped_alongside_it(self):
        assert "bibtex" in available_formats()

    def test_resolvable_by_name(self):
        assert get_format("ris") is RISFormat

    def test_implements_the_stages_a_format_owns(self):
        assert not RISFormat.__abstractmethods__

    def test_imports_the_empty_file_fixture_when_resolved_by_name(self):
        with fixture("constructed/empty.ris") as handle:
            result = get_format("ris")().import_file(handle)
        assert result.ok
        assert list(result) == []


class TestReferenceTypeTable:
    @pytest.mark.parametrize(
        ("ris_type", "csl_type"), sorted(REFERENCE_TYPE_TABLE.items())
    )
    def test_every_listed_type_maps_to_its_csl_equivalent(self, ris_type, csl_type):
        assert RISFormat().to_csl_json(entry(ty=ris_type, ti="x"))["type"] == csl_type

    def test_an_unlisted_type_maps_to_the_generic_document(self):
        assert RISFormat().to_csl_json(entry(ty="ZZZZ", ti="x"))["type"] == "document"

    def test_grnt_and_grant_reach_the_same_csl_type(self):
        assert (
            RISFormat().to_csl_json(entry(ty="GRNT", ti="x"))["type"]
            == RISFormat().to_csl_json(entry(ty="GRANT", ti="x"))["type"]
        )

    def test_unpd_and_unpb_reach_the_same_csl_type(self):
        assert (
            RISFormat().to_csl_json(entry(ty="UNPD", ti="x"))["type"]
            == RISFormat().to_csl_json(entry(ty="UNPB", ti="x"))["type"]
        )


class TestCoreFieldMapping:
    def test_title_lands_on_title(self):
        csl = RISFormat().to_csl_json(entry(ti="A new specimen of Haplocanthosaurus"))
        assert csl["title"] == "A new specimen of Haplocanthosaurus"

    def test_abstract_lands_on_abstract(self):
        csl = RISFormat().to_csl_json(entry(ab="A specimen is described."))
        assert csl["abstract"] == "A specimen is described."

    def test_short_title_lands_on_title_short(self):
        csl = RISFormat().to_csl_json(entry(st="A new specimen"))
        assert csl["title-short"] == "A new specimen"

    def test_volume_lands_on_volume(self):
        assert RISFormat().to_csl_json(entry(vl="24"))["volume"] == "24"

    def test_issue_lands_on_issue(self):
        assert RISFormat().to_csl_json(entry(_is="1"))["issue"] == "1"

    def test_language_lands_on_language(self):
        assert RISFormat().to_csl_json(entry(la="English"))["language"] == "English"

    def test_type_of_work_lands_on_genre(self):
        assert RISFormat().to_csl_json(entry(m3="Erratum"))["genre"] == "Erratum"

    def test_edition_lands_on_edition(self):
        assert RISFormat().to_csl_json(entry(et="3rd"))["edition"] == "3rd"

    def test_publisher_lands_on_publisher(self):
        assert RISFormat().to_csl_json(entry(pb="Elsevier"))["publisher"] == "Elsevier"

    def test_city_lands_on_publisher_place(self):
        assert (
            RISFormat().to_csl_json(entry(cy="Amsterdam"))["publisher-place"]
            == "Amsterdam"
        )

    def test_an_absent_core_tag_leaves_no_key(self):
        csl = RISFormat().to_csl_json(entry(pb="A publisher"))
        assert not ({"title", "abstract", "volume", "issue"} & csl.keys())


class TestT2ContainerOrCollection:
    def test_t2_is_container_title_on_jour(self):
        assert RISFormat().to_csl_json(entry(ty="JOUR", t2="Anatomical Record"))[
            "container-title"
        ] == ("Anatomical Record")

    def test_t2_is_container_title_on_chap(self):
        assert RISFormat().to_csl_json(entry(ty="CHAP", t2="Handbook of Paleontology"))[
            "container-title"
        ] == ("Handbook of Paleontology")

    def test_t2_is_collection_title_on_book(self):
        assert RISFormat().to_csl_json(entry(ty="BOOK", t2="Topics in Geology"))[
            "collection-title"
        ] == ("Topics in Geology")

    def test_t2_is_collection_title_on_rprt(self):
        assert RISFormat().to_csl_json(entry(ty="RPRT", t2="Technical Report Series"))[
            "collection-title"
        ] == ("Technical Report Series")


class TestC3ProceedingsTitle:
    @pytest.mark.parametrize("ty", ["CONF", "CPAPER"])
    def test_c3_is_container_title_on_a_conference_paper_with_no_t2(self, ty):
        csl = RISFormat().to_csl_json(entry(ty=ty, c3="Proceedings of the Meeting"))
        assert csl["container-title"] == "Proceedings of the Meeting"
        assert "C3" not in csl.get("custom", {}).get("ris", {})

    def test_t2_stays_the_container_title_and_c3_is_kept_when_both_are_present(self):
        csl = RISFormat().to_csl_json(
            entry(ty="CONF", t2="Annual Meeting", c3="Proceedings of the Meeting")
        )
        assert csl["container-title"] == "Annual Meeting"
        assert csl["custom"]["ris"]["C3"] == "Proceedings of the Meeting"

    def test_c3_on_another_type_is_kept_rather_than_read_as_a_container(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", c3="An affiliation"))
        assert "container-title" not in csl
        assert csl["custom"]["ris"]["C3"] == "An affiliation"


class TestSPLocatorOrPageCount:
    def test_sp_is_the_page_locator_on_jour(self):
        assert RISFormat().to_csl_json(entry(ty="JOUR", sp="20"))["page"] == "20"

    def test_sp_can_carry_a_whole_range_on_jour(self):
        assert (
            RISFormat().to_csl_json(entry(ty="JOUR", sp="549-565"))["page"] == "549-565"
        )

    def test_sp_is_the_page_count_on_book(self):
        assert (
            RISFormat().to_csl_json(entry(ty="BOOK", sp="312"))["number-of-pages"]
            == "312"
        )

    def test_sp_is_the_page_count_on_thes(self):
        assert (
            RISFormat().to_csl_json(entry(ty="THES", sp="150"))["number-of-pages"]
            == "150"
        )


class TestContributors:
    def test_authors_keep_source_order(self):
        csl = RISFormat().to_csl_json(
            entry(au=["Boisvert, C.", "Curtice, B.", "Wedel, M."])
        )
        assert csl["author"] == [
            {"family": "Boisvert", "given": "C."},
            {"family": "Curtice", "given": "B."},
            {"family": "Wedel", "given": "M."},
        ]

    def test_a2_is_editor_on_a_chapter_like_type(self):
        csl = RISFormat().to_csl_json(entry(ty="CHAP", a2="Editor, Enid"))
        assert csl["editor"] == [{"family": "Editor", "given": "Enid"}]
        assert "collection-editor" not in csl

    def test_a2_is_collection_editor_on_a_book_like_type(self):
        csl = RISFormat().to_csl_json(entry(ty="BOOK", a2="Editor, Enid"))
        assert csl["collection-editor"] == [{"family": "Editor", "given": "Enid"}]
        assert "editor" not in csl

    def test_a3_inverts_to_editor_on_book(self):
        csl = RISFormat().to_csl_json(entry(ty="BOOK", a3="Editor, Enid"))
        assert csl["editor"] == [{"family": "Editor", "given": "Enid"}]

    def test_a3_is_collection_editor_on_chap(self):
        csl = RISFormat().to_csl_json(entry(ty="CHAP", a3="Editor, Enid"))
        assert csl["collection-editor"] == [{"family": "Editor", "given": "Enid"}]

    def test_au_is_editor_on_edbook(self):
        csl = RISFormat().to_csl_json(entry(ty="EDBOOK", au="Editor, Enid"))
        assert csl["editor"] == [{"family": "Editor", "given": "Enid"}]
        assert "author" not in csl

    def test_au_is_author_on_jour(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", au="Smith, J."))
        assert csl["author"] == [{"family": "Smith", "given": "J."}]

    def test_an_institutional_name_is_stored_as_a_literal(self):
        csl = RISFormat().to_csl_json(entry(au="World Wide Web Consortium"))
        assert csl["author"] == [{"literal": "World Wide Web Consortium"}]

    def test_no_contributor_tags_means_no_name_variable_keys(self):
        csl = RISFormat().to_csl_json(entry(pb="A publisher"))
        assert not ({"author", "editor", "collection-editor"} & csl.keys())


class TestProducerContributorConventions:
    def test_ed_is_editor_on_a_chapter(self):
        csl = RISFormat().to_csl_json(
            entry(ty="CHAP", ed=["Vandenberghe, J.", "Speijer, R."])
        )
        assert csl["editor"] == [
            {"family": "Vandenberghe", "given": "J."},
            {"family": "Speijer", "given": "R."},
        ]

    def test_ed_keeps_source_order_across_multiple_editors(self):
        csl = RISFormat().to_csl_json(entry(ty="CHAP", ed=["Second, B.", "First, A."]))
        assert [editor["family"] for editor in csl["editor"]] == ["Second", "First"]

    def test_a2_is_editor_on_jour_for_scopus_mistyped_chapters(self):
        csl = RISFormat().to_csl_json(
            entry(ty="JOUR", a2="Editor, Enid", m3="Book Chapter")
        )
        assert csl["editor"] == [{"family": "Editor", "given": "Enid"}]
        assert "collection-editor" not in csl

    def test_a4_is_translator_on_book(self):
        csl = RISFormat().to_csl_json(entry(ty="BOOK", a4="Translator, Tam"))
        assert csl["translator"] == [{"family": "Translator", "given": "Tam"}]

    def test_a4_is_translator_on_chap(self):
        csl = RISFormat().to_csl_json(entry(ty="CHAP", a4="Translator, Tam"))
        assert csl["translator"] == [{"family": "Translator", "given": "Tam"}]

    def test_a4_is_unmapped_on_a_type_outside_the_documented_set(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", a4="Translator, Tam"))
        assert "translator" not in csl


class TestDates:
    def test_py_alone_gives_year_precision(self):
        assert RISFormat().to_csl_json(entry(py="2024"))["issued"] == {
            "date-parts": [[2024]]
        }

    def test_da_refines_to_month_precision(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="2024/06"))
        assert csl["issued"] == {"date-parts": [[2024, 6]]}

    def test_da_refines_to_day_precision_with_no_padding(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="2024/06/24"))
        assert csl["issued"] == {"date-parts": [[2024, 6, 24]]}

    def test_da_with_a_disagreeing_year_is_not_used(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="2023/06"))
        assert csl["issued"] == {"date-parts": [[2024]]}

    def test_y1_supplies_issued_when_py_is_absent(self):
        csl = RISFormat().to_csl_json(entry(y1="2020/03/15"))
        assert csl["issued"] == {"date-parts": [[2020, 3, 15]]}

    def test_py_takes_precedence_over_y1(self):
        csl = RISFormat().to_csl_json(entry(py="2024", y1="1999"))
        assert csl["issued"] == {"date-parts": [[2024]]}

    def test_y2_is_the_access_date(self):
        csl = RISFormat().to_csl_json(entry(y2="2023/01/10"))
        assert csl["accessed"] == {"date-parts": [[2023, 1, 10]]}
        assert "issued" not in csl

    def test_no_date_tags_means_no_issued_or_accessed(self):
        csl = RISFormat().to_csl_json(entry(pb="A publisher"))
        assert not ({"issued", "accessed"} & csl.keys())

    def test_a_trailing_year_is_read_as_month_day_year(self):
        csl = RISFormat().to_csl_json(entry(y2="1/26/2023"))
        assert csl["accessed"] == {"date-parts": [[2023, 1, 26]]}

    def test_a_trailing_year_supplies_issued_through_y1(self):
        csl = RISFormat().to_csl_json(entry(y1="3/7/2020"))
        assert csl["issued"] == {"date-parts": [[2020, 3, 7]]}

    def test_a_trailing_year_da_refines_an_agreeing_py(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="6/24/2024"))
        assert csl["issued"] == {"date-parts": [[2024, 6, 24]]}

    def test_a_zero_month_or_day_is_unstated_precision(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="2024/06/00"))
        assert csl["issued"] == {"date-parts": [[2024, 6]]}

    @pytest.mark.django_db
    def test_a_month_day_year_access_date_is_stored(self):
        raw = "TY  - JOUR\nTI  - A title\nPY  - 2019\nY2  - 1/26/2023\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        item = result.created[0].item
        accessed = item.item_dates.get(date_type="accessed")
        assert accessed.begin == PartialDate.fromisoformat("2023-01-26")


class TestYearLessDASplicing:
    def test_a_month_only_da_splices_to_month_precision(self):
        csl = RISFormat().to_csl_json(entry(py="2016", da="DEC"))
        assert csl["issued"] == {"date-parts": [[2016, 12]]}

    def test_a_month_and_day_da_splices_to_day_precision(self):
        csl = RISFormat().to_csl_json(entry(py="2010", da="SEP 22"))
        assert csl["issued"] == {"date-parts": [[2010, 9, 22]]}

    def test_a_single_digit_day_is_not_padded(self):
        csl = RISFormat().to_csl_json(entry(py="2019", da="FEB 1"))
        assert csl["issued"] == {"date-parts": [[2019, 2, 1]]}

    def test_a_month_range_is_ambiguous_and_is_discarded(self):
        csl = RISFormat().to_csl_json(entry(py="1911", da="JUL-DEC"))
        assert csl["issued"] == {"date-parts": [[1911]]}

    def test_an_unrecognised_month_fragment_is_discarded(self):
        csl = RISFormat().to_csl_json(entry(py="2020", da="NOTAMONTH"))
        assert csl["issued"] == {"date-parts": [[2020]]}

    def test_still_distinguishes_a_disagreeing_full_da_per_d25(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="2023/06"))
        assert csl["issued"] == {"date-parts": [[2024]]}


class TestUnparseableDates:
    def test_an_unparseable_py_falls_back_to_literal(self):
        csl = RISFormat().to_csl_json(entry(py="n.d."))
        assert csl["issued"] == {"literal": "n.d."}

    def test_an_unparseable_py_with_no_rescuing_y1_falls_back_to_literal(self):
        csl = RISFormat().to_csl_json(entry(py="circa 1990s"))
        assert csl["issued"] == {"literal": "circa 1990s"}

    def test_an_unparseable_py_still_lets_a_parseable_y1_rescue_the_date(self):
        csl = RISFormat().to_csl_json(entry(py="n.d.", y1="2020/03/15"))
        assert csl["issued"] == {"date-parts": [[2020, 3, 15]]}

    def test_an_unparseable_y1_falls_back_to_literal_when_py_is_absent(self):
        csl = RISFormat().to_csl_json(entry(y1="unknown"))
        assert csl["issued"] == {"literal": "unknown"}

    def test_an_unparseable_y2_falls_back_to_literal(self):
        csl = RISFormat().to_csl_json(entry(y2="undated"))
        assert csl["accessed"] == {"literal": "undated"}

    @pytest.mark.parametrize(
        "value", ["26/1/2023", "2023/13/01", "2023/02/30", "1/2023"]
    )
    def test_a_value_that_is_no_calendar_date_falls_back_to_literal(self, value):
        csl = RISFormat().to_csl_json(entry(y2=value))
        assert csl["accessed"] == {"literal": value}

    def test_a_da_that_is_no_calendar_date_leaves_py_at_year_precision(self):
        csl = RISFormat().to_csl_json(entry(py="2024", da="2024/13/01"))
        assert csl["issued"] == {"date-parts": [[2024]]}

    @pytest.mark.django_db
    def test_an_unparseable_date_does_not_fail_the_entry(self):
        raw = "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - n.d.\nID  - smith-nd\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        assert result.created
        item = result.created[0].item
        issued = item.item_dates.get(date_type="issued")
        assert issued.literal == "n.d."
        assert issued.begin is None


class TestIdentifiers:
    def test_do_becomes_doi(self):
        assert (
            RISFormat().to_csl_json(entry(do="10.1002/ar.25520"))["DOI"]
            == "10.1002/ar.25520"
        )

    def test_do_is_normalized_through_the_shared_doi_normalizer(self):
        csl = RISFormat().to_csl_json(entry(do="https://doi.org/10.1002/ar.25520"))
        assert csl["DOI"] == "10.1002/ar.25520"

    def test_ur_becomes_url(self):
        csl = RISFormat().to_csl_json(entry(ur="https://www.embase.com/search?id=1"))
        assert csl["URL"] == "https://www.embase.com/search?id=1"

    def test_sn_that_looks_like_an_issn_becomes_issn(self):
        assert (
            RISFormat().to_csl_json(entry(ty="JOUR", sn="1932-8494"))["ISSN"]
            == "1932-8494"
        )

    def test_sn_that_looks_like_an_isbn_becomes_isbn(self):
        assert RISFormat().to_csl_json(entry(ty="BOOK", sn="978-0-306-40615-7"))[
            "ISBN"
        ] == ("978-0-306-40615-7")

    def test_sn_with_a_wrong_isbn_check_digit_resolves_to_neither_shape(self):
        csl = RISFormat().to_csl_json(
            entry(ty="BOOK", sn="978-0-306-40615-0")
        )  # wrong check digit
        assert not ({"ISSN", "ISBN"} & csl.keys())
        assert csl["custom"]["ris"]["SN"] == "978-0-306-40615-0"

    def test_sn_with_a_wrong_issn_check_digit_resolves_to_neither_shape(self):
        csl = RISFormat().to_csl_json(
            entry(ty="JOUR", sn="1742-2095")
        )  # wrong check digit
        assert not ({"ISSN", "ISBN"} & csl.keys())
        assert csl["custom"]["ris"]["SN"] == "1742-2095"

    def test_sn_on_rprt_is_a_report_number_not_an_identifier(self):
        csl = RISFormat().to_csl_json(entry(ty="RPRT", sn="NIST-8080"))
        assert csl["number"] == "NIST-8080"
        assert not ({"ISSN", "ISBN"} & csl.keys())

    def test_sn_on_pat_is_a_patent_number_not_an_identifier(self):
        csl = RISFormat().to_csl_json(entry(ty="PAT", sn="US1234567"))
        assert csl["number"] == "US1234567"
        assert not ({"ISSN", "ISBN"} & csl.keys())

    def test_no_identifier_tags_means_no_identifier_keys(self):
        csl = RISFormat().to_csl_json(entry(pb="A publisher"))
        assert not ({"DOI", "URL", "ISSN", "ISBN", "number"} & csl.keys())


class TestSNProducerEncodings:
    def test_a_repeated_sn_tag_stores_the_first_issn_and_preserves_the_second(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", sn=["1060-1503", "1470-1553"]))
        assert csl["ISSN"] == "1060-1503"
        assert csl["custom"]["ris"]["SN"] == "1470-1553"

    def test_a_repeated_sn_tag_stores_one_issn_and_one_isbn(self):
        csl = RISFormat().to_csl_json(
            entry(
                ty="CHAP",
                sn=["1932-6203", "978-0-306-40615-7", "1932-6203", "978-1-4028-9462-6"],
            )
        )
        assert csl["ISSN"] == "1932-6203"
        assert csl["ISBN"] == "978-0-306-40615-7"
        assert csl["custom"]["ris"]["SN"] == ["1932-6203", "978-1-4028-9462-6"]

    def test_scopus_inline_issn_annotation_is_stripped_and_hyphenated(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", sn="20411723 (ISSN)"))
        assert csl["ISSN"] == "2041-1723"
        assert "custom" not in csl

    def test_scopus_inline_isbn_annotation_is_stripped(self):
        csl = RISFormat().to_csl_json(entry(ty="BOOK", sn="9780306406157 (ISBN)"))
        assert csl["ISBN"] == "9780306406157"

    def test_the_annotation_never_ends_up_inside_the_stored_value(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", sn="20411723 (ISSN)"))
        assert "ISSN" not in csl["ISSN"]
        assert "(" not in csl["ISSN"]

    def test_scopus_packs_several_values_behind_a_semicolon(self):
        csl = RISFormat().to_csl_json(
            entry(ty="JOUR", sn="2041-1723 (ISSN); 9780306406157 (ISBN)")
        )
        assert csl["ISSN"] == "2041-1723"
        assert csl["ISBN"] == "9780306406157"
        assert "custom" not in csl

    def test_endnote_continuation_line_becomes_a_second_sn_value(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", sn=["1932-8494", "1932-8486"]))
        assert csl["ISSN"] == "1932-8494"
        assert csl["custom"]["ris"]["SN"] == "1932-8486"

    def test_a_value_that_resolves_to_neither_shape_is_preserved_not_stored(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", sn="not an identifier at all"))
        assert not ({"ISSN", "ISBN"} & csl.keys())
        assert csl["custom"]["ris"]["SN"] == "not an identifier at all"

    def test_sn_preservation_nests_under_the_single_ris_key(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", sn=["1060-1503", "1470-1553"]))
        assert set(csl["custom"].keys()) == {"ris"}


class TestDOIRecovery:
    def test_resolver_url_form_recovers_to_the_bare_doi(self):
        csl = RISFormat().to_csl_json(entry(do="https://doi.org/10.1002/ar.25520"))
        assert csl["DOI"] == "10.1002/ar.25520"

    def test_dx_doi_org_resolver_form_recovers_to_the_bare_doi(self):
        csl = RISFormat().to_csl_json(entry(do="http://dx.doi.org/10.1002/ar.25520"))
        assert csl["DOI"] == "10.1002/ar.25520"

    def test_doi_label_form_recovers_to_the_bare_doi(self):
        csl = RISFormat().to_csl_json(entry(do="doi:10.1002/ar.25520"))
        assert csl["DOI"] == "10.1002/ar.25520"

    @pytest.mark.django_db
    def test_a_resolver_url_doi_does_not_fail_the_entry(self):
        raw = "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - 2020\nDO  - https://doi.org/10.1002/ar.25520\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        assert (
            result.created[0].item.item_identifiers.get(type="DOI").value
            == "10.1002/ar.25520"
        )


class TestUnrescuableIdentifierPreservation:
    def test_a_doi_that_will_not_normalize_is_preserved_under_custom_ris(self):
        csl = RISFormat().to_csl_json(entry(do="not a doi at all"))
        assert "DOI" not in csl
        assert csl["custom"]["ris"]["DO"] == "not a doi at all"

    def test_a_url_that_will_not_validate_is_preserved_under_custom_ris(self):
        csl = RISFormat().to_csl_json(entry(ur="not a url at all"))
        assert "URL" not in csl
        assert csl["custom"]["ris"]["UR"] == "not a url at all"

    def test_preservation_nests_under_a_single_ris_key_not_flat(self):
        csl = RISFormat().to_csl_json(entry(do="not a doi at all"))
        assert set(csl["custom"].keys()) == {"ris"}
        assert "DO" not in csl["custom"]

    def test_a_valid_doi_is_not_preserved(self):
        csl = RISFormat().to_csl_json(entry(do="10.1002/ar.25520"))
        assert "custom" not in csl

    @pytest.mark.django_db
    def test_an_unrescuable_doi_still_leaves_the_entry_created(self):
        raw = "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - 2020\nDO  - not a doi at all\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        assert result.created
        item = result.created[0].item
        assert not item.item_identifiers.filter(type="DOI").exists()
        assert item.custom["ris"]["DO"] == "not a doi at all"

    @pytest.mark.django_db
    def test_no_itemidentifier_row_is_created_for_a_preserved_value(self):
        raw = "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - 2020\nDO  - not a doi at all\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        item = result.created[0].item
        assert not item.item_identifiers.filter(type="DO").exists()


class TestMultipleDOTags:
    def test_the_first_do_is_stored_as_the_doi(self):
        csl = RISFormat().to_csl_json(
            entry(do=["10.1002/ar.25520", "10.1038/s41467-024-46843-2"])
        )
        assert csl["DOI"] == "10.1002/ar.25520"

    def test_the_second_do_is_preserved(self):
        csl = RISFormat().to_csl_json(
            entry(do=["10.1002/ar.25520", "10.1038/s41467-024-46843-2"])
        )
        assert csl["custom"]["ris"]["DO"] == "10.1038/s41467-024-46843-2"

    def test_order_is_by_source_position_not_by_which_is_seen_last(self):
        csl = RISFormat().to_csl_json(
            entry(do=["10.1038/s41467-024-46843-2", "10.1002/ar.25520"])
        )
        assert csl["DOI"] == "10.1038/s41467-024-46843-2"
        assert csl["custom"]["ris"]["DO"] == "10.1002/ar.25520"

    def test_three_do_tags_preserve_the_two_surplus_as_a_list(self):
        csl = RISFormat().to_csl_json(
            entry(
                do=[
                    "10.1002/ar.25520",
                    "10.1038/s41467-024-46843-2",
                    "10.1186/s12862-024-02210-9",
                ]
            )
        )
        assert csl["DOI"] == "10.1002/ar.25520"
        assert csl["custom"]["ris"]["DO"] == [
            "10.1038/s41467-024-46843-2",
            "10.1186/s12862-024-02210-9",
        ]

    def test_surplus_values_are_normalized_the_same_way_as_the_first(self):
        csl = RISFormat().to_csl_json(
            entry(do=["10.1002/ar.25520", "https://doi.org/10.1038/s41467-024-46843-2"])
        )
        assert csl["custom"]["ris"]["DO"] == "10.1038/s41467-024-46843-2"

    def test_a_single_do_tag_is_unaffected(self):
        csl = RISFormat().to_csl_json(entry(do="10.1002/ar.25520"))
        assert csl["DOI"] == "10.1002/ar.25520"
        assert "custom" not in csl


class TestUnmappedTagPreservation:
    def test_an_unmapped_tag_is_retrievable_under_custom_ris(self):
        csl = RISFormat().to_csl_json(entry(n1="Export Date: 2024-01-01"))
        assert csl["custom"]["ris"]["N1"] == "Export Date: 2024-01-01"

    def test_preservation_nests_under_the_single_ris_key_not_flat(self):
        csl = RISFormat().to_csl_json(entry(n1="Export Date: 2024-01-01"))
        assert set(csl["custom"].keys()) == {"ris"}
        assert "N1" not in csl["custom"]

    def test_several_unmapped_tags_each_land_under_their_own_key(self):
        csl = RISFormat().to_csl_json(
            entry(c1="Custom one", ad="An address", c7="e12345")
        )
        assert csl["custom"]["ris"]["C1"] == "Custom one"
        assert csl["custom"]["ris"]["AD"] == "An address"
        assert csl["custom"]["ris"]["C7"] == "e12345"

    def test_a_repeated_unmapped_tag_becomes_a_list_of_two_or_more_values(self):
        csl = RISFormat().to_csl_json(entry(n1=["L2030246463", "2024-06-24"]))
        assert csl["custom"]["ris"]["N1"] == ["L2030246463", "2024-06-24"]

    def test_a_mapped_tag_is_never_swept_as_unmapped(self):
        csl = RISFormat().to_csl_json(entry(ti="A title"))
        assert "custom" not in csl

    @pytest.mark.parametrize(
        ("tag", "ref_type"),
        [
            ("A2", "THES"),
            ("A2", "DATA"),
            ("A3", "JOUR"),
            ("A3", "THES"),
            ("A4", "RPRT"),
            ("A4", "JOUR"),
        ],
    )
    def test_a_contributor_tag_with_no_role_on_this_type_is_preserved(
        self, tag, ref_type
    ):
        csl = RISFormat().to_csl_json(entry(ty=ref_type, **{tag.lower(): "Doe, Jane"}))
        assert csl["custom"]["ris"][tag] == "Doe, Jane"

    @pytest.mark.parametrize(
        ("tag", "ref_type", "role"),
        [
            ("A2", "CHAP", "editor"),
            ("A2", "BOOK", "collection-editor"),
            ("A3", "BOOK", "editor"),
            ("A3", "CHAP", "collection-editor"),
            ("A4", "BOOK", "translator"),
        ],
    )
    def test_a_contributor_tag_with_a_role_on_this_type_is_not_also_preserved(
        self, tag, ref_type, role
    ):
        csl = RISFormat().to_csl_json(entry(ty=ref_type, **{tag.lower(): "Doe, Jane"}))
        assert csl[role] == [{"family": "Doe", "given": "Jane"}]
        assert "custom" not in csl

    def test_c7_is_preserved_rather_than_mapped_to_number(self):
        csl = RISFormat().to_csl_json(entry(ty="JOUR", c7="e12345"))
        assert "number" not in csl
        assert csl["custom"]["ris"]["C7"] == "e12345"

    @pytest.mark.django_db
    def test_no_itemidentifier_row_is_created_for_a_preserved_unmapped_tag(self):
        raw = "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - 2020\nN1  - A note\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        item = result.created[0].item
        assert not item.item_identifiers.filter(type="N1").exists()
        assert item.custom["ris"]["N1"] == "A note"

    @pytest.mark.django_db
    def test_the_entry_is_reported_as_created_exactly_as_any_other(self):
        raw = "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - 2020\nN1  - A note\nDB  - Scopus\nER  -\n"
        result = RISFormat().import_file(_ris_bytes(raw))
        assert result.ok
        assert len(result) == 1
        assert len(result.created) == 1
        assert result.created[0].outcome == Outcome.CREATED


class TestSurplusIdentifierValues:
    def test_a_second_ur_value_is_preserved(self):
        csl = RISFormat().to_csl_json(
            entry(
                ur=[
                    "https://www.embase.com/search?id=1",
                    "https://dx.doi.org/10.1002/ar.25520",
                ]
            )
        )
        assert csl["URL"] == "https://www.embase.com/search?id=1"
        assert csl["custom"]["ris"]["UR"] == "https://dx.doi.org/10.1002/ar.25520"

    def test_a_third_ur_value_makes_the_surplus_a_list(self):
        csl = RISFormat().to_csl_json(
            entry(ur=["https://a.example", "https://b.example", "https://c.example"])
        )
        assert csl["URL"] == "https://a.example"
        assert csl["custom"]["ris"]["UR"] == ["https://b.example", "https://c.example"]

    def test_an_invalid_first_ur_with_a_surplus_preserves_both(self):
        csl = RISFormat().to_csl_json(
            entry(ur=["not a url at all", "https://b.example"])
        )
        assert "URL" not in csl
        assert csl["custom"]["ris"]["UR"] == ["not a url at all", "https://b.example"]

    def test_a_single_ur_tag_is_unaffected(self):
        csl = RISFormat().to_csl_json(entry(ur="https://www.embase.com/search?id=1"))
        assert csl["URL"] == "https://www.embase.com/search?id=1"
        assert "custom" not in csl

    def test_a_blank_first_do_does_not_discard_the_populated_second(self):
        csl = RISFormat().to_csl_json(entry(do=["", "10.1000/xyz123"]))
        assert csl["DOI"] == "10.1000/xyz123"
        assert "custom" not in csl

    def test_a_blank_first_ur_does_not_discard_the_populated_second(self):
        csl = RISFormat().to_csl_json(entry(ur=["   ", "https://b.example"]))
        assert csl["URL"] == "https://b.example"
        assert "custom" not in csl

    def test_a_blank_first_sn_does_not_discard_the_populated_second(self):
        csl = RISFormat().to_csl_json(entry(sn=["", "1932-8494"]))
        assert csl["ISSN"] == "1932-8494"

    @pytest.mark.django_db
    def test_genuine_endnotes_second_ur_value_is_now_preserved(self):
        with fixture("genuine/endnote.ris") as handle:
            RISFormat().import_file(handle)
        item = Item.objects.get(citation_key="889")
        assert item.item_identifiers.get(type="URL").value == (
            "https://www.embase.com/search/results?subaction=viewrecord&id=L2030246463&from=export"
        )
        assert item.custom["ris"]["UR"] == "http://dx.doi.org/10.1002/ar.25520"


class TestLongPreservedValueDoesNotFailTheEntry:
    @pytest.mark.django_db
    def test_the_entry_is_created_despite_a_preserved_value_over_500_characters(self):
        with fixture("constructed/long_unmapped_tag_value.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.ok
        assert len(result.created) == 1

    @pytest.mark.django_db
    def test_no_itemidentifier_row_is_created_for_the_long_value(self):
        with fixture("constructed/long_unmapped_tag_value.ris") as handle:
            result = RISFormat().import_file(handle)
        item = result.created[0].item
        assert not item.item_identifiers.filter(type="Z9").exists()

    @pytest.mark.django_db
    def test_the_full_value_is_retrievable_uncapped(self):
        with fixture("constructed/long_unmapped_tag_value.ris") as handle:
            result = RISFormat().import_file(handle)
        item = result.created[0].item
        assert len(item.custom["ris"]["Z9"]) > 500


class TestCitationKeys:
    def test_id_tag_becomes_the_citation_key_verbatim(self):
        csl = RISFormat().to_csl_json(entry(id="889"))
        assert csl["citation-key"] == "889"

    def test_no_id_mints_from_family_year_and_title_word(self):
        csl = RISFormat().to_csl_json(
            entry(au="Boisvert, C.", py="2024", ti="Description of a new specimen")
        )
        assert csl["citation-key"] == "boisvert2024description"

    def test_a_leading_stopword_is_skipped_for_the_title_word(self):
        csl = RISFormat().to_csl_json(
            entry(au="Smith, J.", py="2020", ti="The organization of forests")
        )
        assert csl["citation-key"] == "smith2020organization"

    def test_minting_is_deterministic(self):
        raw = entry(au="Wedel, M.", py="2024", ti="A review of sauropods")
        assert (
            RISFormat().to_csl_json(raw)["citation-key"]
            == RISFormat().to_csl_json(raw)["citation-key"]
        )

    def test_an_entry_too_sparse_to_mint_from_falls_back_to_its_index(self):
        csl = RISFormat().to_csl_json(
            entry(py="2024", ti="A title with no author", index=7)
        )
        assert csl["citation-key"] == "7"

    def test_handle_for_reports_the_same_key_as_to_csl_json(self):
        raw = entry(au="Boisvert, C.", py="2024", ti="Description of a new specimen")
        assert (
            RISFormat().handle_for(raw) == RISFormat().to_csl_json(raw)["citation-key"]
        )

    def test_an_overlong_verbatim_id_fails_the_entry_naming_the_limit(self):
        raw = entry(id="x" * 300)
        with pytest.raises(EntryError) as excinfo:
            RISFormat().to_csl_json(raw)
        assert "255" in str(excinfo.value)

    def test_an_overlong_minted_key_fails_the_entry_naming_the_limit(self):
        raw = entry(au=f"{'x' * 300},", py="2024", ti="Title")
        with pytest.raises(EntryError):
            RISFormat().to_csl_json(raw)

    def test_a_key_filling_the_column_is_accepted(self):
        key = "x" * 255
        assert RISFormat().to_csl_json(entry(id=key))["citation-key"] == key


def _ris_bytes(*entries):
    """Return a minimal ``.ris`` body, one entry per positional string."""
    return io.BytesIO("\n".join(entries).encode())


class TestReportedHandleIsTheStoredKey:
    _ONE_ENTRY = (
        "TY  - JOUR\nAU  - Smith, J.\nTI  - A title\nPY  - 2020\nID  - smith1\nER  -\n"
    )

    @pytest.mark.django_db
    def test_a_created_entry_reports_its_stored_citation_key(self):
        result = RISFormat().import_file(_ris_bytes(self._ONE_ENTRY))
        assert result.created[0].handle == "smith1"
        assert result.created[0].item.citation_key == "smith1"

    @pytest.mark.django_db
    def test_two_entries_sharing_a_key_both_keep_it(self):
        result = RISFormat().import_file(_ris_bytes(self._ONE_ENTRY, self._ONE_ENTRY))
        assert [e.handle for e in result.created] == ["smith1", "smith1"]
        assert list(Item.objects.values_list("citation_key", flat=True)) == [
            "smith1",
            "smith1",
        ]

    @pytest.mark.django_db
    def test_a_dry_run_still_reports_the_key_while_carrying_no_item(self):
        result = RISFormat().import_file(_ris_bytes(self._ONE_ENTRY), dry_run=True)
        assert result.created[0].handle == "smith1"
        assert result.created[0].item is None
        assert not Item.objects.exists()

    def test_delivered_by_overriding_entry_created(self):
        assert "entry_created" in RISFormat.__dict__
        assert RISFormat.entry_created is not BibFormat.entry_created


class TestUnnamedProducer:
    _UNNAMED_PRODUCER_FILE = (
        "TY  - JOUR\n"
        "AU  - Ovid, R.\n"
        "TI  - A generic bibliographic record\n"
        "Y1  - 2018/05\n"
        "SN  - 1234-5679\n"
        "DO  - 10.1000/xyz123\n"
        "ER  -\n"
    )

    @pytest.mark.django_db
    def test_the_entry_is_created(self):
        result = RISFormat().import_file(_ris_bytes(self._UNNAMED_PRODUCER_FILE))
        assert result.ok
        assert len(result.created) == 1

    @pytest.mark.django_db
    def test_the_spec_defined_tags_are_read(self):
        RISFormat().import_file(_ris_bytes(self._UNNAMED_PRODUCER_FILE))
        item = Item.objects.get()
        assert item.type == "article-journal"
        assert item.title == "A generic bibliographic record"
        assert item.item_identifiers.get(type="DOI").value == "10.1000/xyz123"
        assert item.item_identifiers.get(type="ISSN").value == "1234-5679"

    @pytest.mark.django_db
    def test_y1_supplies_the_issued_date_with_no_py_present(self):
        RISFormat().import_file(_ris_bytes(self._UNNAMED_PRODUCER_FILE))
        item = Item.objects.get()
        issued = item.item_dates.get(date_type="issued")
        assert (issued.begin.year, issued.begin.month) == (2018, 5)


class TestEquivalenceAcrossProducers:
    _FILES = {
        "endnote": "genuine/endnote.ris",
        "mendeley": "genuine/mendeley.ris",
        "scopus": "constructed/equivalence_scopus.ris",
        "webofscience": "constructed/equivalence_webofscience.ris",
    }

    def _import_all(self):
        """Import every corpus file through ``get_format("ris")`` with no producer argument.

        Returns ``{producer: {doi: Item}}``, so assertions compare by DOI rather than by position or
        citation key, which the corpus does not hold equal.
        """
        by_producer = {}
        for producer, relative_path in self._FILES.items():
            with fixture(relative_path) as handle:
                result = get_format("ris")().import_file(handle)
            assert result.ok, producer
            assert len(result.created) == 10, producer
            by_producer[producer] = {
                created.item.item_identifiers.get(type="DOI").value: created.item
                for created in result.created
            }
        return by_producer

    @pytest.mark.django_db
    def test_all_four_files_produce_the_same_ten_dois_with_no_producer_argument(self):
        by_producer = self._import_all()
        doi_sets = [set(items) for items in by_producer.values()]
        assert len(doi_sets[0]) == 10
        assert all(dois == doi_sets[0] for dois in doi_sets[1:]), by_producer.keys()

    @pytest.mark.django_db
    def test_entry_type_is_equivalent_across_all_four(self):
        by_producer = self._import_all()
        for doi in by_producer["endnote"]:
            types = {
                producer: items[doi].type for producer, items in by_producer.items()
            }
            assert len(set(types.values())) == 1, (doi, types)

    @pytest.mark.django_db
    def test_contributor_family_names_and_order_are_equivalent_across_all_four(self):
        by_producer = self._import_all()
        for doi in by_producer["endnote"]:
            families = {
                producer: [
                    item_name.name.family
                    for item_name in items[doi]
                    .item_names.filter(role="author")
                    .order_by("order")
                ]
                for producer, items in by_producer.items()
            }
            assert len({tuple(f) for f in families.values()}) == 1, (doi, families)

    @pytest.mark.django_db
    def test_issued_dates_and_their_precision_are_equivalent_across_all_four(self):
        by_producer = self._import_all()
        for doi in by_producer["endnote"]:
            dates = {}
            for producer, items in by_producer.items():
                issued = items[doi].item_dates.get(date_type="issued")
                dates[producer] = (issued.begin.year, issued.begin.precision)
            assert len(set(dates.values())) == 1, (doi, dates)

    @pytest.mark.django_db
    def test_doi_identifiers_are_equivalent_across_all_four(self):
        by_producer = self._import_all()
        for doi in by_producer["endnote"]:
            for producer, items in by_producer.items():
                assert items[doi].item_identifiers.get(type="DOI").value == doi, (
                    producer
                )

    @pytest.mark.django_db
    def test_issn_identifier_diverges_endnote_scopus_and_webofscience_carry_one_mendeley_none(
        self,
    ):
        by_producer = self._import_all()
        for doi in by_producer["endnote"]:
            issn = {
                producer: by_producer[producer][doi]
                .item_identifiers.get(type="ISSN")
                .value
                for producer in ("endnote", "scopus", "webofscience")
            }
            assert len(set(issn.values())) == 1, (doi, issn)
            assert (
                not by_producer["mendeley"][doi]
                .item_identifiers.filter(type="ISSN")
                .exists()
            ), doi

    @pytest.mark.django_db
    def test_initials_punctuation_diverges_between_endnote_and_mendeley(self):
        by_producer = self._import_all()

        def given_names(producer, doi):
            return [
                item_name.name.given
                for item_name in by_producer[producer][doi]
                .item_names.filter(role="author")
                .order_by("order")
            ]

        brownstein_doi = "10.1186/s12862-024-02210-9"
        assert given_names("endnote", brownstein_doi) == ["C. D."]
        assert given_names("mendeley", brownstein_doi) == ["C D"]
        assert given_names("scopus", brownstein_doi) == ["C. D."]
        assert given_names("webofscience", brownstein_doi) == ["C. D."]

        jalil_doi = "10.1038/s41598-024-53447-9"
        assert given_names("endnote", jalil_doi)[-1] == "N. E."
        assert given_names("mendeley", jalil_doi)[-1] == "N.-E."
        assert given_names("scopus", jalil_doi)[-1] == "N. E."
        assert given_names("webofscience", jalil_doi)[-1] == "N. E."


class TestEndToEnd:
    @pytest.mark.django_db
    def test_every_entry_is_created_in_source_order_with_its_own_id_as_the_citation_key(
        self,
    ):
        with fixture("genuine/endnote.ris") as handle:
            result = RISFormat().import_file(handle)

        assert result.ok
        assert len(result.created) == 10
        assert [e.handle for e in result.created] == [
            "889",
            "887",
            "884",
            "888",
            "885",
            "886",
            "882",
            "883",
            "881",
            "880",
        ]

    @pytest.mark.django_db
    def test_every_item_is_a_journal_article(self):
        with fixture("genuine/endnote.ris") as handle:
            RISFormat().import_file(handle)
        assert set(Item.objects.values_list("type", flat=True)) == {"article-journal"}

    @pytest.mark.django_db
    def test_the_first_entrys_authors_keep_source_order(self):
        with fixture("genuine/endnote.ris") as handle:
            RISFormat().import_file(handle)

        item = Item.objects.get(citation_key="889")
        authors = [
            item_name.name
            for item_name in item.item_names.filter(role="author").order_by("order")
        ]
        assert [(a.family, a.given) for a in authors] == [
            ("Boisvert", "C."),
            ("Curtice", "B."),
            ("Wedel", "M."),
            ("Wilhite", "R."),
        ]

    @pytest.mark.django_db
    def test_every_item_carries_a_year_precision_issued_date(self):
        with fixture("genuine/endnote.ris") as handle:
            RISFormat().import_file(handle)

        for item in Item.objects.all():
            issued = item.item_dates.get(date_type="issued")
            assert issued.begin.year == 2024
            assert issued.begin.precision == Precision.YEAR

    @pytest.mark.django_db
    def test_every_item_carries_a_doi_and_a_url_identifier(self):
        with fixture("genuine/endnote.ris") as handle:
            RISFormat().import_file(handle)

        item = Item.objects.get(citation_key="889")
        assert item.item_identifiers.get(type="DOI").value == "10.1002/ar.25520"
        assert item.item_identifiers.get(type="URL").value == (
            "https://www.embase.com/search/results?subaction=viewrecord&id=L2030246463&from=export"
        )

    @pytest.mark.django_db
    def test_every_item_carries_an_issn_identifier(self):
        with fixture("genuine/endnote.ris") as handle:
            RISFormat().import_file(handle)

        item = Item.objects.get(citation_key="889")
        assert item.item_identifiers.get(type="ISSN").value == "1932-8494"


class TestBulkAcceptance:
    @pytest.mark.django_db
    def test_every_entry_is_accounted_for_exactly_once(self):
        with fixture("constructed/bulk_several_hundred_entries.ris") as handle:
            result = RISFormat().import_file(handle)
        assert len(result) == 500
        assert sorted(e.index for e in result) == list(range(500))

    @pytest.mark.django_db
    def test_no_entry_is_refused_for_a_reason_normalization_resolves(self):
        with fixture("constructed/bulk_several_hundred_entries.ris") as handle:
            result = RISFormat().import_file(handle)
        assert result.failed == []
        assert len(result.created) == 500
        assert result.skipped == []

    @pytest.mark.django_db
    def test_the_created_count_matches_what_is_actually_stored(self):
        with fixture("constructed/bulk_several_hundred_entries.ris") as handle:
            result = RISFormat().import_file(handle)
        assert Item.objects.count() == len(result.created) == 500


class TestUnmappedTagCoverage:
    # Tags come from each fixture's own bytes and "mapped" from _consumed_tags(ref_type)
    # per entry, so no hand-kept list can let the sweep pass vacuously.

    @pytest.mark.django_db
    @pytest.mark.parametrize("relative_path", GENUINE_FILES)
    def test_every_tag_is_mapped_or_retrievable(self, relative_path):
        with fixture(relative_path) as handle:
            raw_entries = [
                e for e in RISParser().parse(handle) if isinstance(e, RISEntry)
            ]

        with fixture(relative_path) as handle:
            result = RISFormat().import_file(handle)
        assert result.ok, relative_path
        assert len(result.created) == len(raw_entries), relative_path

        items_by_index = {created.index: created.item for created in result.created}

        for raw in raw_entries:
            item = items_by_index[raw.index]
            preserved_keys = set((item.custom or {}).get("ris", {}).keys())
            tags = {tag for tag, _value in raw.tags}
            unaccounted = tags - _consumed_tags(raw.first("TY") or "") - preserved_keys
            assert not unaccounted, (relative_path, raw.index, sorted(unaccounted))


#: Every file in the corpus that is expected to fail cleanly or not at all -- every constructed
#: and negative fixture together, discovered from the two directories rather than hand-listed, the
#: same reasoning ``GENUINE_FILES`` above already applies to the genuine corpus.
_ALL_CORPUS_FILES = sorted(
    f"constructed/{p.name}" for p in (DATA / "constructed").glob("*.ris")
) + sorted(f"negative/{p.name}" for p in (DATA / "negative").glob("*.ris"))


class TestUntrustedInput:
    def test_the_module_reaches_nothing_outside_itself(self):
        source = (
            Path(__file__).parent.parent.parent / "literature" / "importers" / "ris.py"
        ).read_text(encoding="utf-8")
        for forbidden in (
            "subprocess",
            "socket",
            "urllib",
            "requests",
            "os.system",
            "eval(",
            "exec(",
            "pickle",
        ):
            assert forbidden not in source, forbidden

    def test_to_csl_json_opens_no_file(self, monkeypatch):
        def _forbidden_open(*args, **kwargs):
            raise AssertionError(
                f"conversion opened a file: args={args!r} kwargs={kwargs!r}"
            )

        monkeypatch.setattr("builtins.open", _forbidden_open)

        hostile = entry(
            ty="JOUR",
            ti="../../../../etc/passwd",
            ab="file:///etc/passwd",
            n1=["$(cat /etc/passwd)", "\\\\server\\share\\file"],
        )
        csl = RISFormat().to_csl_json(hostile)
        assert isinstance(csl, dict)

    def test_to_csl_json_makes_no_network_connection(self, monkeypatch):
        import socket

        def _forbidden_connect(*args, **kwargs):
            raise AssertionError("conversion attempted a network connection")

        monkeypatch.setattr(socket.socket, "connect", _forbidden_connect)

        hostile = entry(
            ty="JOUR",
            ur="http://169.254.169.254/latest/meta-data/",
            do="10.1000/attacker.example%2Fcallback",
            n1="ftp://attacker.example/exfil",
        )
        csl = RISFormat().to_csl_json(hostile)
        assert isinstance(csl, dict)

    def test_gadget_values_are_stored_as_inert_text(self, monkeypatch):
        import os
        import subprocess

        def _forbidden(*args, **kwargs):
            raise AssertionError("hostile content reached a subprocess/os primitive")

        monkeypatch.setattr(os, "system", _forbidden)
        monkeypatch.setattr(subprocess, "run", _forbidden)
        monkeypatch.setattr(subprocess, "Popen", _forbidden)

        gadget_title = "{0.__class__.__init__.__globals__[os].system('id')}"
        gadget_note = "'; DROP TABLE literature_item; --"
        csl = RISFormat().to_csl_json(entry(ty="JOUR", ti=gadget_title, n1=gadget_note))

        assert csl["title"] == gadget_title
        assert csl["custom"]["ris"]["N1"] == gadget_note

    @pytest.mark.parametrize(
        "hostile",
        [
            "(" * 5000,  # SN annotation-stripping regex, no closing paren to match
            "(ISSN)" * 2000,  # repeated close pattern for the same regex
            "9" * 5000,  # a very long run against the bare-ISSN-shape regex
            "a" * 50000,  # a very long plain value
            "O'Brien-" * 3000
            + ", J.",  # citation-key family-name punctuation-stripping regex
            "the " * 5000 + "Title",  # citation-key title-word stopword scan
        ],
    )
    def test_hostile_field_values_terminate(self, hostile):
        # Fails by timing out if a regex ever becomes quadratic.
        csl = RISFormat().to_csl_json(
            entry(ty="JOUR", au=f"{hostile[:50]}, J.", ti=hostile, sn=hostile)
        )
        assert isinstance(csl, dict)

    @pytest.mark.django_db
    @pytest.mark.parametrize("relative_path", _ALL_CORPUS_FILES)
    def test_every_corpus_file_fails_cleanly_or_not_at_all(self, relative_path):
        with fixture(relative_path) as handle:
            result = RISFormat().import_file(handle)
        assert all(e.outcome in set(Outcome) for e in result)
        assert all(e.reason for e in result.failed), relative_path

    @pytest.mark.parametrize(
        "separator",
        ["\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"],
        ids=[
            "vertical-tab",
            "form-feed",
            "file-sep",
            "group-sep",
            "record-sep",
            "nel",
            "line-sep",
            "para-sep",
        ],
    )
    def test_only_cr_lf_and_crlf_end_a_line(self, separator):
        # str.splitlines also breaks on characters no RIS producer ends a line with, which
        # would split a value and silently rejoin the halves with a space.
        source = f"TY  - JOUR\nTI  - Before{separator}after\nPY  - 2020\nER  - \n"
        entries = list(RISParser().parse(io.BytesIO(source.encode("utf-8"))))
        assert len(entries) == 1
        assert dict(entries[0].tags)["TI"] == f"Before{separator}after"

    def test_a_line_break_still_ends_a_line(self):
        for newline in ("\n", "\r\n", "\r"):
            source = (
                newline.join(["TY  - JOUR", "TI  - A title", "PY  - 2020", "ER  - "])
                + newline
            )
            entries = list(RISParser().parse(io.BytesIO(source.encode("utf-8"))))
            assert len(entries) == 1, newline
            assert dict(entries[0].tags)["TI"] == "A title", newline


class TestKeywordsAbbreviationAndDatabase:
    def test_several_kw_values_join_in_file_order(self):
        csl = RISFormat().to_csl_json(entry(kw=["fossils", "jurassic", "sauropod"]))
        assert csl["keyword"] == "fossils, jurassic, sauropod"

    def test_kw_is_not_also_kept_under_custom(self):
        csl = RISFormat().to_csl_json(entry(kw=["fossils", "jurassic"]))
        assert "ris" not in csl.get("custom", {})

    def test_blank_kw_values_are_left_out(self):
        csl = RISFormat().to_csl_json(entry(kw=["fossils", "  ", "jurassic"]))
        assert csl["keyword"] == "fossils, jurassic"

    def test_no_kw_leaves_no_keyword(self):
        assert "keyword" not in RISFormat().to_csl_json(entry(ti="A title"))

    def test_j2_is_the_short_container_title(self):
        csl = RISFormat().to_csl_json(entry(j2="J. Vert. Paleontol."))
        assert csl["container-title-short"] == "J. Vert. Paleontol."
        assert "ris" not in csl.get("custom", {})

    def test_db_is_the_source(self):
        csl = RISFormat().to_csl_json(entry(db="Scopus"))
        assert csl["source"] == "Scopus"
        assert "ris" not in csl.get("custom", {})

    @pytest.mark.django_db
    def test_the_stored_item_holds_all_three(self):
        data = (
            b"TY  - JOUR\nTI  - A title\nKW  - one\nKW  - two\nJ2  - J. Abbr.\n"
            b"DB  - EndNote\nER  - \n"
        )
        result = RISFormat().import_file(io.BytesIO(data))
        item = result.created[0].item
        assert item.keyword == "one, two"
        assert item.container_title_short == "J. Abbr."
        assert item.source == "EndNote"


class TestOriginalSpecificationTags:
    def test_a1_authors_are_stored_in_file_order(self):
        csl = RISFormat().to_csl_json(entry(a1=["Boisvert, C.", "Smith, J."]))
        assert [n["family"] for n in csl["author"]] == ["Boisvert", "Smith"]

    def test_a1_on_an_edited_type_is_an_editor(self):
        csl = RISFormat().to_csl_json(entry(ty="EDBOOK", a1=["Boisvert, C."]))
        assert [n["family"] for n in csl["editor"]] == ["Boisvert"]
        assert "author" not in csl

    def test_a_key_is_minted_from_the_first_a1(self):
        csl = RISFormat().to_csl_json(
            entry(a1=["Boisvert, C.", "Smith, J."], py="2024", t1="Description of it")
        )
        assert csl["citation-key"] == "boisvert2024description"

    def test_t1_is_the_title_without_ti(self):
        csl = RISFormat().to_csl_json(entry(t1="A new specimen"))
        assert csl["title"] == "A new specimen"
        assert "ris" not in csl.get("custom", {})

    def test_jf_is_the_container_title_without_t2(self):
        csl = RISFormat().to_csl_json(entry(jf="Journal of Things"))
        assert csl["container-title"] == "Journal of Things"
        assert "ris" not in csl.get("custom", {})

    def test_n2_is_the_abstract_without_ab(self):
        csl = RISFormat().to_csl_json(entry(n2="A specimen is described."))
        assert csl["abstract"] == "A specimen is described."
        assert "ris" not in csl.get("custom", {})

    def test_an_entry_in_the_original_tags_only_has_everything(self):
        csl = RISFormat().to_csl_json(
            entry(
                a1="Boisvert, C.",
                t1="A new specimen",
                jf="Journal of Things",
                n2="Described.",
                y1="2024///",
            )
        )
        assert csl["author"][0]["family"] == "Boisvert"
        assert csl["title"] == "A new specimen"
        assert csl["container-title"] == "Journal of Things"
        assert csl["abstract"] == "Described."
        assert csl["citation-key"] == "boisvert2024new"

    @pytest.mark.parametrize(
        ("modern", "original", "key", "csl_variable"),
        [
            ("ti", "t1", "T1", "title"),
            ("t2", "jf", "JF", "container-title"),
            ("ab", "n2", "N2", "abstract"),
        ],
    )
    def test_the_2011_tag_wins_and_the_original_is_kept(
        self, modern, original, key, csl_variable
    ):
        csl = RISFormat().to_csl_json(
            entry(**{modern: "Modern value", original: "Original value"})
        )
        assert csl[csl_variable] == "Modern value"
        assert csl["custom"]["ris"][key] == "Original value"

    def test_au_wins_over_a1_and_a1_is_kept(self):
        csl = RISFormat().to_csl_json(
            entry(au="Boisvert, C.", a1=["Smith, J.", "Jones, K."])
        )
        assert [n["family"] for n in csl["author"]] == ["Boisvert"]
        assert csl["custom"]["ris"]["A1"] == ["Smith, J.", "Jones, K."]

    def test_a_blank_2011_tag_does_not_hide_the_original(self):
        csl = RISFormat().to_csl_json(entry(ti="  ", t1="A new specimen"))
        assert csl["title"] == "A new specimen"


class TestEndPageJoinedToStartPage:
    def test_sp_and_ep_join_as_a_range(self):
        csl = RISFormat().to_csl_json(entry(sp="549", ep="565"))
        assert csl["page"] == "549-565"
        assert "ris" not in csl.get("custom", {})

    def test_a_range_already_in_sp_is_kept(self):
        csl = RISFormat().to_csl_json(entry(sp="549-565", ep="565"))
        assert csl["page"] == "549-565"

    def test_equal_pages_stay_a_single_page(self):
        assert RISFormat().to_csl_json(entry(sp="549", ep="549"))["page"] == "549"

    @pytest.mark.parametrize("ref_type", ["BOOK", "EBOOK", "EDBOOK", "THES"])
    def test_a_page_count_type_does_not_join(self, ref_type):
        csl = RISFormat().to_csl_json(entry(ty=ref_type, sp="312", ep="320"))
        assert csl["number-of-pages"] == "312"

    def test_ep_without_sp_is_kept_aside(self):
        csl = RISFormat().to_csl_json(entry(ep="565"))
        assert "page" not in csl
        assert csl["custom"]["ris"]["EP"] == "565"

    @pytest.mark.django_db
    def test_mendeley_and_endnote_give_the_same_pages(self):
        def pages(name):
            with fixture(f"genuine/{name}") as handle:
                result = RISFormat().import_file(handle)
            return {c.item.title: c.item.page for c in result.created}

        mendeley = pages("mendeley.ris")
        endnote = pages("endnote.ris")
        shared = [t for t in mendeley if endnote.get(t)]
        assert shared
        assert {t: mendeley[t] for t in shared} == {t: endnote[t] for t in shared}


class TestPublishedMapping:
    def test_the_document_on_disk_matches_the_tables(self):
        from literature.importers.ris import _mapping_document

        published = (
            Path(__file__).parent.parent.parent
            / "docs"
            / "reference"
            / "format-mapping"
            / "ris.md"
        ).read_text(encoding="utf-8")
        assert published == _mapping_document(), (
            "docs/reference/format-mapping/ris.md is stale — regenerate it from literature.importers.ris._mapping_document()"
        )

    def test_every_reference_type_row_appears(self):
        from literature.importers.ris import _mapping_document

        document = _mapping_document()
        for ris_type, csl_type in REFERENCE_TYPE_TABLE.items():
            assert f"`{ris_type}`" in document, ris_type
            assert f"`{csl_type}`" in document, csl_type

    def test_every_field_row_appears(self):
        from literature.importers.ris import FIELD_TABLE, _mapping_document

        document = _mapping_document()
        for tag, csl_key in FIELD_TABLE.items():
            assert f"`{tag}`" in document, tag
            assert f"`{csl_key}`" in document, csl_key
