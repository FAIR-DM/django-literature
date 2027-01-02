# FS-005: Importing RIS

**Serves**: G5 (Import references from common bibliography formats such as BibTeX and RIS)

RIS is what Scopus and Web of Science hand back when a set of search results is downloaded, and what EndNote and most reference managers export. The package ships an RIS format, `RISFormat`, named `ris`, that a project gets without configuring anything. A developer hands it an open `.ris` file through the import contract (FS-003), and each entry becomes a catalogue item of the right kind, with its contributors in the roles and order the file gives, its dates at the precision the file states, and its identifiers. RIS has no cite key, so an entry's `ID` tag is taken as its citation key where it has one, and a key is minted from the entry's author, year and title where it does not. One format reads EndNote, Web of Science and Scopus exports alike, and files from producers it does not name, deciding everything from the tag itself and never from which tool wrote the file. A messy export still imports: values that can be recovered are recovered, values that cannot are kept, a tag the catalogue has no field for is kept on the item under `custom["ris"]`, and an entry is refused only when nothing can be built from it, with a reason. What each tag becomes is published as a page generated from the mapping tables.

## User stories

### US-1 — A developer imports a `.ris` file by naming the RIS format — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a well-formed `.ris` file, **When** the developer runs `get_format("ris").import_file(handle)`, **Then** the catalogue holds one item per entry, and every entry is reported as created, in the order the file lists them.
2. **Given** a project that sets no `BIB_FORMATS`, **When** it asks for the format named `ris`, **Then** it gets `RISFormat`, shipped alongside BibTeX.
3. **Given** the same file opened in binary mode and in text mode, **When** each is imported, **Then** the two give the same results.
4. **Given** an entry whose reference type has a CSL equivalent, **When** it is imported, **Then** the item carries that CSL type. **Given** a reference type with no CSL equivalent, **Then** the item is a generic `document` rather than the entry failing.
5. **Given** an entry with a title, an abstract, a short title, a volume, an issue, a language, a type of work, an edition, a publisher and a place of publication, **When** it is imported, **Then** each lands on its CSL variable.
6. **Given** an entry with `T2`, **When** it is imported, **Then** `T2` is the container title on an article or a chapter, and the series title on a book or a report. **Given** an entry with `SP`, **Then** it is the page, a whole range included, on an article, and the number of pages on a book or a thesis.
7. **Given** an entry listing several authors in repeated `AU` tags, **When** it is imported, **Then** the authors keep the order the file gives. **Given** an author written with no comma, such as an organisation, **Then** it is stored as one unparsed name rather than split into family and given names.
8. **Given** an entry with a publication year and no month, **When** it is imported, **Then** its issued date is stored to the year, with no month or day added.
9. **Given** an entry with a DOI and a web address, **When** it is imported, **Then** each is stored as an identifier of its own type.
10. **Given** a large file, **When** the developer reads one entry from the format's parser, **Then** the rest of the file has not been turned into entries yet.

### US-2 — A developer gets a citation key for every entry, stated by the file or minted from it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry with an `ID` tag, **When** it is imported, **Then** that value is the item's citation key, unchanged.
2. **Given** an entry with no `ID` tag, **When** it is imported, **Then** its citation key is the first author's family name, the year and the first word of the title that is not "a", "an" or "the", lowercased and run together.
3. **Given** an entry too sparse to mint from (no author family name, no year or no title word), **When** it is imported, **Then** its citation key is its position in the file, and the entry is not failed.
4. **Given** the same file imported twice, **When** the keys are compared, **Then** each entry has the same key both times.
5. **Given** any created entry, **When** the result is read, **Then** the entry is reported under the citation key stored on the item. **Given** a dry run, **Then** it is reported under the key that would have been stored.
6. **Given** two entries in one file that mint the same key, **When** they are imported, **Then** both are created and both carry that key.
7. **Given** an entry whose stated or minted key is longer than the citation key column, **When** it is imported, **Then** that entry alone fails with a reason naming the limit. **Given** a key exactly as long as the column, **Then** it is stored.
8. **Given** a file already imported once, **When** it is imported again with `import_file`, **Then** every entry is stored a second time, under the same key as the first time, because the import never compares an entry with what the catalogue holds.

### US-3 — A developer imports a messy export without losing a reference — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry whose DOI is written as a `https://doi.org/` or `dx.doi.org` address or carries a `doi:` label, **When** it is imported, **Then** the item carries the bare DOI, and the entry is created.
2. **Given** an entry whose `DO` or `UR` value is not a valid DOI or web address and cannot be made into one, **When** it is imported, **Then** the entry is created, the value is kept under `custom["ris"]`, and no identifier is stored for it.
3. **Given** an entry whose date cannot be read as a date, including numbers that make no calendar date, **When** it is imported, **Then** the text is kept as the date's literal value and the entry is created.
4. **Given** a date written month/day/year, such as `1/26/2023`, **When** it is imported, **Then** it is read as that date. **Given** a zero month or day, such as `2024/06/00`, **Then** the date stops at the part before it.
5. **Given** an abstract or title wrapped over several untagged lines, **When** it is imported, **Then** the lines are joined into one value with single spaces, whether or not they are indented. **Given** keywords or serial numbers continued on untagged lines under one `KW` or `SN` tag, **Then** each line is another value.
6. **Given** a file with Windows line endings, a byte-order mark, a single space before the dash, or blank lines between entries used inconsistently, **When** it is imported, **Then** it gives the same items as the same file written canonically.
7. **Given** an entry whose closing `ER` tag is missing, at the end of the file or before the next entry, **When** the file is imported, **Then** the entry is still recovered.
8. **Given** a value containing a vertical tab, a form feed, NEL or a Unicode line or paragraph separator, **When** it is imported, **Then** the character stays inside the value. Only CR, LF and CRLF end a line.
9. **Given** a file of several hundred entries mixing clean and malformed ones, **When** it is imported, **Then** every entry is accounted for once, and none is refused for something normalising would have resolved.

### US-4 — A developer is told what was skipped or refused in an RIS file, and why — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** material before the first `TY` tag, a banner or header lines whatever their shape, **When** the file is imported, **Then** it is reported as one skipped entry whose reason says it is header material, and no item is created. **Given** a file that opens with `TY`, **Then** no skipped entry is reported.
2. **Given** a block of tags with no `TY`, after the first entry, **When** the file is imported, **Then** that block alone is reported as failed with a reason naming the missing `TY`, and the other entries are stored.
3. **Given** an entry carrying a `TY` tag and no other tag, **When** it is imported, **Then** it is reported as skipped with a reason saying so, and no item is created. **Given** an entry with a second tag left empty, **Then** it is not skipped for this reason.
4. **Given** a file with RIS tag lines and no `TY` tag anywhere, as Scopus writes when the document type is left out of an export, **When** it is imported, **Then** the result reports the failure, naming the missing `TY`, rather than a successful import of nothing.
5. **Given** a file that is not RIS, such as a BibTeX file or a Web of Science native export saved as `.ris`, **When** it is imported, **Then** the result reports the failure, and nothing is raised.
6. **Given** a file whose bytes cannot be read as UTF-8, such as a Windows-1252 export with accented names, **When** it is imported, **Then** the result reports the failure, naming the encoding tried and the byte offset where reading stopped.
7. **Given** an empty file, **When** it is imported, **Then** the import succeeds with an empty result.
8. **Given** values shaped like SQL, HTML or script payloads, format-string gadgets, path traversal or control characters, **When** they are imported, **Then** they are stored as inert text, no file is opened and no network connection is made, and no file in the corpus makes the import raise.

### US-5 — A developer imports a Web of Science, Scopus or other producer's export the same way, without naming the producer — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the same ten references exported by EndNote and by Mendeley, and re-encoded in Scopus's and Web of Science's tag conventions, **When** each file is imported with no producer stated, **Then** the four give the same item types, contributors in the same order, the same issued dates at the same precision, and the same DOIs. **Given** the genuine export of any of these producers, **Then** every entry in it is created.
2. **Given** an entry whose contributor tag means different roles on different reference types, **When** it is imported, **Then** the role is resolved from the tag and the reference type together: `A2` is the editor on a chapter, a conference paper or a journal article and the series editor on a book or a report; `A3` is the editor on a book and the series editor on a chapter; `AU` is the editor on an edited book; `A4` is the translator where the RIS specification gives it that role.
3. **Given** a Web of Science entry naming its editors in `ED` tags, **When** it is imported, **Then** they are stored as editors in the order the file gives.
4. **Given** an `SN` value, **When** it is imported, **Then** it is stored as an ISSN or an ISBN by its own shape and check digit: Scopus's `(ISSN)` and `(ISBN)` notes are removed, its unhyphenated ISSN is hyphenated, values packed behind `; `, repeated `SN` tags and EndNote's continuation lines each count as one value, and a value with neither shape is kept under `custom["ris"]`. **Given** a report or a patent, **Then** `SN` is its number, not an identifier.
5. **Given** an entry with `PY` and `DA`, **When** it is imported, **Then** `PY` gives the year and a `DA` of the same year adds its month or day; a `DA` naming another year is ignored. **Given** Web of Science's year-less `DA`, such as `SEP 22` or `DEC`, **Then** it is joined to `PY`'s year, and a month range such as `JUL-DEC` is discarded. **Given** no `PY`, **Then** `Y1` gives the issued date. **Given** `Y2`, **Then** it is the access date.
6. **Given** an entry with several `DO` tags, as a Web of Science chapter carries its own DOI and its book's, **When** it is imported, **Then** the first by position is the DOI, and the others are normalised and kept.
7. **Given** a conference paper (`CONF`, `CPAPER`) with its proceedings in `C3` and no `T2`, **When** it is imported, **Then** `C3` is its container title. **Given** one with `T2` as well, **Then** `T2` is the container title and `C3` is kept. **Given** `C3` on another type, **Then** it is kept.
8. **Given** a Scopus book chapter exported as `TY - JOUR` with the book's editors in `A2`, **When** it is imported, **Then** it is stored as a journal article, as the file states, with those editors.
9. **Given** a file from a producer this package does not name, written with the tags EndNote, Web of Science and Scopus use (such as `AU`, `TI`, `T2`, `Y1`, `SN`, `DO`), **When** it is imported, **Then** those tags are read, the tags the format does not map are kept, and the entry is created.

### US-6 — A developer reads back every tag an entry carried that the catalogue has no field for — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry with tags that map to no CSL variable, **When** it is imported, **Then** each is readable afterwards from the item's `custom["ris"]` under its own tag: one value as a string, two or more as a list.
2. **Given** such an entry, **When** it is imported, **Then** it is reported as created like any other, with no extra outcome and no report per tag.
3. **Given** a second value of something the catalogue holds one of, such as a print and an electronic ISSN, two DOIs or a web address followed by a DOI resolver link, **When** it is imported, **Then** the first is stored and the rest are kept under `custom["ris"]`. **Given** a blank first occurrence of `DO`, `UR` or `SN`, **Then** the first populated one is stored.
4. **Given** a contributor tag with no role on the entry's reference type, such as `A2` on a thesis, **When** it is imported, **Then** its value is kept under `custom["ris"]`.
5. **Given** a kept value longer than 500 characters, **When** it is imported, **Then** the entry is created, the whole value is readable, and no identifier row is made for it.
6. **Given** every genuine export in the corpus, **When** it is imported, **Then** every tag of every entry is either mapped or readable under `custom["ris"]`.

### US-7 — A developer looks up what each RIS tag and reference type becomes — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the published mapping page `docs/reference/format-mapping/ris.md`, **When** it is compared with what the mapping tables generate, **Then** the two are the same, and every reference type and every tag row appears on it.
2. **Given** the page, **When** a developer reads it, **Then** it states how contributor roles depend on the reference type, which date tag wins, how `SN` is resolved, and how a citation key is minted.

### US-8 — A developer finds an entry's keywords, journal abbreviation and database on the item's own fields — **delivered**

Delivered in https://github.com/FAIR-DM/django-literature/pull/292

Issue: https://github.com/FAIR-DM/django-literature/issues/250

Tags whose CSL variable the catalogue stores are mapped to it, as the BibTeX format maps `keywords`.

**Acceptance scenarios**

1. **Given** an entry with several `KW` values, **When** it is imported, **Then** the item's `keyword` holds them, comma-separated, in the file's order, and `KW` is not also kept under `custom["ris"]`.
2. **Given** an entry with `J2`, **When** it is imported, **Then** the item's short container title is that value.
3. **Given** an entry with `DB`, **When** it is imported, **Then** the item's `source` is that value.
4. **Given** the mapping page, **When** it is read, **Then** it lists these rows.

### US-9 — A developer imports a file written with the original RIS specification's tags — **delivered**

Delivered in https://github.com/FAIR-DM/django-literature/pull/292

Issue: https://github.com/FAIR-DM/django-literature/issues/250

The original specification's authors, title, journal and abstract tags, which RefWorks, Ovid and CINAHL still write, are read like their 2011 counterparts.

**Acceptance scenarios**

1. **Given** an entry naming its authors in `A1` tags, **When** it is imported, **Then** they are stored as authors in the file's order, and a key minted for the entry uses the first of them.
2. **Given** an entry with `T1` and no `TI`, **When** it is imported, **Then** `T1` is its title.
3. **Given** an entry with `JF` and no `T2`, **When** it is imported, **Then** `JF` is its container title.
4. **Given** an entry with `N2` and no `AB`, **When** it is imported, **Then** `N2` is its abstract.
5. **Given** an entry carrying both a 2011 tag and its original counterpart, **When** it is imported, **Then** the 2011 tag wins and the other is kept under `custom["ris"]`, and the mapping page says so.

## Behaviour

### Reading a file

The parser, `RISParser`, accepts a binary or a text handle. Bytes are decoded as `utf-8-sig`, so a byte-order mark is absorbed, and a decoding failure raises `ParseError` naming the encoding and byte offset; a text read passes through. A line ends at CR, LF or CRLF and nowhere else. A tag line is two characters, a capital letter then a capital letter or digit, followed by up to two spaces, a dash and an optional space; the one-space variant real exports use is read like the specification's two-space form. An empty or whitespace-only file yields nothing. A file with no tag lines, or with tag lines and no `TY` anywhere, raises `ParseError`, which the import contract reports as the file's failure.

An entry opens at `TY` and closes at `ER`, or at the next `TY` when `ER` is missing, or at the end of the file. Everything before the first `TY` is header material, whatever its shape, and is yielded once as text when it is not blank. After the first entry, tag lines outside an entry are a block of their own, yielded as an entry with no `TY`, which then fails alone. Entries are yielded one at a time, in source order, each carrying its index and the line its `TY` was on.

An untagged line inside an entry is resolved by the tag it follows. After a repeatable tag (`AU`, `A1`, `A2`, `A3`, `A4`, `ED`, `KW`, `UR`, `SN`, `N1`) it is another value of that tag. After any other tag it continues the value, joined with one space. Indentation is not consulted.

### What an entry is reported as

`RISFormat.to_csl_json` skips header material with the reason "This is header material, not a record.", skips an entry whose only tag is `TY` (an empty second tag still counts as a tag), and fails an entry with no `TY` with a reason naming it. Everything else becomes CSL JSON and goes through the import contract's conversion (FS-002), which reports it as created, or as failed where the catalogue refuses it. A created entry is reported under the citation key stored on the item (`RISFormat.entry_created`); a skipped or failed one under the key `handle_for` computes, and header material under none.

### Reference types

`REFERENCE_TYPE_TABLE` maps every RIS reference type of the 2001 and 2011 specifications to a CSL type, adapted from citation-js's table; `GRNT` and `GRANT`, and `UNPD` and `UNPB`, are the two spellings of one type each. A type not in the table becomes `document`. A Scopus chapter typed `JOUR` is stored as a journal article: the type is never inferred from other tags.

### Fields, containers and pages

`FIELD_TABLE` maps `TI`, `AB`, `ST`, `VL`, `IS`, `LA`, `M3`, `ET`, `PB` and `CY` to `title`, `abstract`, `title-short`, `volume`, `issue`, `language`, `genre`, `edition`, `publisher` and `publisher-place`, taking the tag's first value, which counts as absent when blank. `T2` is `collection-title` on types that are their own container (`BOOK`, `EDBOOK`, `RPRT`, `ELEC`, `MAP`, `CLSWK`, `COMP`, `MULTI`, `UNPB`) and `container-title` elsewhere. On a conference paper (`CONF`, `CPAPER`) with no `T2`, `C3` is the container title. `SP` is `number-of-pages` on `BOOK`, `EBOOK`, `EDBOOK` and `THES`, and `page` elsewhere, taken as written, so `SP - 476-481` is a range. `EP` is not joined to `SP`; it is kept under `custom["ris"]`. The original specification's `T1`, `JF`, `JO`, `JA` and `N2`, and `KW`, `J2`, `DB` and `N1`, are not mapped; they are kept under `custom["ris"]`.

### Contributors

Names are read as `Family, Given`, with a suffix after a second comma. A name with no comma, or nothing before its comma, is stored as a literal. Roles come from `_contributor_role`, by tag and reference type: `AU` is the author, or the editor on `EDBOOK`; `ED`, Web of Science's editor tag, is the editor on every type; `A2` is the editor on `CHAP`, `ECHAP`, `CONF`, `CPAPER`, `ENCYC`, `DICT`, `SER`, `EBOOK`, `MUSIC`, `ANCIENT`, `BLOG` and `JOUR`, and the collection editor on the book-like types; `A3` is the editor on `BOOK` and the collection editor on `CHAP`, `CONF`, `SER`, `EBOOK`, `ADVS`, `MUSIC`, `SLIDE`, `SOUND` and `VIDEO`; `A4` is the translator on `BOOK`, `CHAP`, `ANCIENT`, `CLSWK`, `CTLG`, `DICT`, `EDBOOK`, `ENCYC` and `PAMP`. Each role keeps the file's order. A contributor tag with no role on the entry's type is kept under `custom["ris"]`. `TA` and `A1` are not read as contributors.

### Dates

Every date tag is read year first, `YYYY/MM/DD`, up to three numbers. A value whose last number has four digits and whose first has one or two is read month/day/year. A zero month or day ends the precision there. Numbers that make no calendar date are not a date. `PY` anchors `issued`. A `DA` that parses and has `PY`'s year gives its month or day; a `DA` with another year is ignored; a `DA` with no year (`DEC`, `SEP 22`) is joined to `PY`'s year, and a range or anything else is discarded. With no usable `PY`, `Y1` gives the date. Where neither gives a date, the text, `PY`'s first, is the date's `literal`. `Y2` is `accessed`, its text the literal where it does not parse. Nothing is padded to a month or a day the file does not state.

### Identifiers

`DO` and `UR` take the first populated value by position; DOIs pass through `IdentifierNormalizer.normalize_doi` first. A first value that does not validate is not stored, and it and every other value of the tag are kept under `custom["ris"]`. `SN` values are split into single values (repeated tags, `; ` packing, continuation lines), Scopus's `(ISSN)` or `(ISBN)` note is removed, and each is resolved by shape: an unhyphenated eight-character ISSN is hyphenated, then the value is checked with `validate_issn`, which verifies the check digit, then `validate_isbn`. The first ISSN and the first ISBN are stored; any other value, and any value of neither shape, is kept. On `RPRT` and `PAT`, the first `SN` is the CSL `number`. `C7`, the article number in Scopus and Web of Science, is not mapped to `number`.

### Citation keys

The citation key is the entry's first `ID` value, verbatim. Without one it is minted by `_mint_citation_key`: the first `AU` value's family name with punctuation removed, the issued year and the first title word, in any script, that is not "a", "an" or "the", lowercased and joined with no separator. An entry missing any of the three gets its index. Minting is deterministic. The key is stored exactly as it is, whether or not the catalogue already holds it (ADR 0023). A key longer than `Item.citation_key`'s `max_length`, read from the model, fails the entry with a reason naming the length and the limit.

### What is kept

Every tag that nothing above maps (`_unmapped`, read against `_consumed_tags` for the entry's type) is kept on the item under `custom["ris"]`, keyed by tag: one value as a string, two or more as a list. Surplus and unusable identifier values are kept the same way. Kept values always sit under the one `ris` key and never flat on `custom`, because the conversion turns each flat string on `custom` into an identifier row, capped at 500 characters and validated. Keeping values changes nothing in the report.

### Producers

There is no producer detection and no setting saying which tool wrote a file. EndNote is the primary support target, with Web of Science and Scopus supported secondarily; a file from any other producer is read by the same rules. The README states the boundary: the package reads the common producers as best it can, makes no promise that every variant imports perfectly, and grows through bug reports and feature requests.

### What the import is proved against

Tests read files in `tests/data/ris/`, so no test reaches the network. `genuine/` holds exports from EndNote, Mendeley, Scopus and Web of Science, all published under CC0-1.0 by `asreview/citation-file-formatting`; each carries a fingerprint only its producer writes, and `SOURCE.md` says where each came from. EndNote's and Mendeley's are the same ten references. Scopus's and Web of Science's hold other references, so equivalence for those two producers rests on `constructed/equivalence_scopus.ris` and `constructed/equivalence_webofscience.ris`: EndNote's ten references re-encoded in the tag order and encodings each producer's genuine file shows, with no identifier invented. They prove the parser reads those conventions to the same CSL, not that a genuine export would agree. Their genuine files carry every test of producer conventions. A chapter carrying its editors has no permissively licensed genuine export, so it rests on `constructed/chapter_with_editors.ris`, written in EndNote's shape. `constructed/` also holds one file per malformation, a file of several hundred entries, and hostile-value files; `negative/` holds a BibTeX file and a Web of Science native export under `.ris` names. A constructed file is never presented as genuine, and no copyleft file is vendored (ADR 0010, 0013, 0014; the fixture rules for the whole package are FS-018's).

### Untrusted input

File content is untrusted. Nothing in a `.ris` file causes code execution, file access or network access, and nothing in one makes the import raise: every malformation is reported through the result.

### Translation

Every reason the format gives, and its label, is wrapped in `gettext_lazy`.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The parser is hand-rolled, with no parsing library.** `rispy` drops a final entry with no `ER`, discards header material and a block with no `TY` without a word, drops repeated values and reads nothing from a file with a byte-order mark; its tables are used as a census only (ADR 0011).
- **Every entry gets a citation key from the format**: `ID` verbatim, else minted from the entry's content, else its position, so no entry is refused for want of a key (ADR 0008). The minting recipe is documented and is not configurable.
- **A key is stored exactly as stated or minted.** Nothing appends a suffix to a key the catalogue already holds; keeping keys distinct is the reader's concern (ADR 0023).
- **The report names the key as stored.** A minted key is in no file, so the only use of the reported key is finding the item afterwards.
- **Position, not shape, separates header material from a malformed entry.**
- **An untagged line is resolved by the tag it follows, never by indentation**, because EndNote uses unindented lines for more values and Web of Science indented ones for wrapped prose.
- **A file with RIS tags and no `TY` anywhere is a failure, not an empty success.**
- **One format reads every producer, and the package says what it does not promise.** No producer detection; EndNote primary, Web of Science and Scopus secondary; the boundary is in the README.
- **What the source states is stored, never corrected by inference**: Scopus's chapters typed `JOUR` stay journal articles; `TA` is not read as a contributor; `C7` is kept rather than competing with `SN` for `number`; a `DA` naming another year than `PY` is ignored.
- **The model's single-value limits are not widened.** The first value is stored and the rest kept.
- **Kept values nest under `custom["ris"]`**, never flat on `custom`.
- **The format owns its decoding and accepts a text or a binary handle** (ADR 0012, ADR 0026). A line ends only at CR, LF or CRLF.
- **A genuine fixture is one this project did not write; no copyleft fixture is vendored; equivalence is proved over the material that exists and labelled where it is constructed** (ADR 0010, 0013, 0014).
- **The import never compares an entry with what the catalogue holds.** Importing a file twice stores it twice; the import pages flag entries already held (ADR 0038, FS-014).

## Out of scope

- The import contract: `import_file`, `get_format`, `BIB_FORMATS`, results and outcomes, dry runs, a skipped entry's reason, adding a format, and finding what the catalogue already holds (`literature/duplicates.py`): FS-003.
- BibTeX and BibLaTeX, and the DOI normaliser shared with them: FS-004.
- Turning CSL JSON into an item and its related rows (`from_csl_json`): FS-002. The model, `Item.citation_key`, identifier types and their validators: FS-001.
- Importing through the web interface, the file's format suggested from its name, and flags for entries already held: FS-014.
- Downloading a reference as a `.ris` file: FS-011. Reading a pasted RIS entry in the add page's find box: FS-013.
- The documentation site and how the generated mapping pages are built: FS-017. The fixture rules for the whole package and the demo project: FS-018.
- Not planned: detecting the producer or the format from the file; a choice of citation-key style or regenerating keys; correcting a mistyped reference type from other tags; more than one identifier of a type or one date per slot; merging or de-duplicating references.

## Code

- `literature/importers/ris.py` (`RISFormat` with `name`, `label`, `parse`, `to_csl_json`, `handle_for`, `entry_created`; `RISParser` with `parse`, `REPEATABLE_TAGS`; `RISEntry` with `values`, `first`; `REFERENCE_TYPE_TABLE`, `FIELD_TABLE`, `CONFERENCE_TYPES`; `_contributor_role`, `_contributors`, `_name_to_csl`, `_ris_date_parts`, `_splice_year_less_da`, `_issued_date`, `_accessed_date`, `_sn_candidates`, `_sn_identifier`, `_identifiers`, `_consumed_tags`, `_unmapped`, `_add_preserved`, `_preserve`, `_mint_citation_key`, `_citation_key`, `_citation_key_max_length`, `_mapping_document`)
- `literature/importers/__init__.py` (`RISFormat`, `RISEntry`, `RISParser`), `literature/importers/config.py` (`DEFAULTS`)
- `literature/importers/normalizers.py` (`IdentifierNormalizer.normalize_doi`, shared with FS-004), `literature/validators.py` (`validate_doi`, `validate_issn`, `validate_isbn`, `validate_url`, FS-001's)
- `tests/test_importers/test_ris.py`; `tests/data/ris/genuine/` (with `SOURCE.md`), `tests/data/ris/constructed/` (with `README.md`), `tests/data/ris/negative/` (with `SOURCE.md`)
- Docs: `docs/reference/format-mapping/ris.md` (generated by `_mapping_document`), `README.md` ("Reading RIS"), `docs/developer/importing.md`, `CONTEXT.md` (*minted citation key*, *record*, *dialect*, *entry type*, *field*), and `docs/adr/0008-a-format-mints-a-citation-key-for-every-entry.md`, `0010-a-genuine-fixture-is-one-this-project-did-not-write.md`, `0011-the-ris-parser-is-hand-rolled.md`, `0012-a-format-owns-its-own-decoding.md`, `0013-no-copyleft-fixture-enters-this-package.md`, `0014-equivalence-is-proved-over-the-material-that-exists.md`, `0023-citation-key-uniqueness-is-the-readers-concern.md`, `0026-a-format-accepts-a-text-or-a-binary-handle.md`
