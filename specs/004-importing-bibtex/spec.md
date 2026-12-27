# FS-004: Importing BibTeX and BibLaTeX

**Serves**: G5 (Import references from common bibliography formats such as BibTeX and RIS)

Researchers keep their libraries in BibTeX, the format nearly every reference manager and academic database exports. The package ships a BibTeX format, `BibTeXFormat`, named `bibtex`, that a project gets without configuring anything. A developer hands it an open `.bib` file through the import contract (FS-003), and each entry becomes a catalogue item of the right kind, with its contributors in the roles and order the file gives, its dates at the precision the file states, its identifiers, and the entry's cite key as its citation key. One format reads both dialects, classic BibTeX and BibLaTeX, and a file mixing them, without being told which it holds. `@string` macros are expanded and `crossref` inheritance is resolved, a parent defined further down the file included. A messy export still imports: values that can be recovered are recovered, values that cannot are kept, a field the catalogue has no place for is kept on the item under `custom["bibtex"]`, and an entry is refused only when nothing can be built from it, with a reason. What each entry type and field becomes is published as a page generated from the mapping tables.

## User stories

### US-1 — A developer imports a `.bib` file by naming the BibTeX format — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a well-formed `.bib` file, **When** the developer runs `get_format("bibtex")().import_file(handle)`, **Then** the catalogue holds one item per entry, and every entry is reported as created, in the order the file lists them.
2. **Given** a project that sets no `BIB_FORMATS`, **When** it asks for the format named `bibtex`, **Then** it gets `BibTeXFormat`, shipped alongside RIS.
3. **Given** the same file opened in binary mode and in text mode, **When** each is imported, **Then** the two give the same results.
4. **Given** an entry whose type has a CSL equivalent, **When** it is imported, **Then** the item carries that CSL type. **Given** an entry type with no CSL equivalent, such as BibLaTeX's `@set` or `@xdata` or a type the format does not know, **Then** the item is a generic `document` rather than the entry failing.
5. **Given** an entry with a title, a journal or book title, a volume, a number, pages, a publisher, an address, an edition, a series, a note, an abstract, keywords and a short title, **When** it is imported, **Then** each lands on its CSL variable.
6. **Given** an entry with several authors and an editor, **When** it is imported, **Then** each contributor is stored in their role, and the authors keep the order the file gives.
7. **Given** a name written "First von Last" or "von Last, First", with or without a suffix such as "Jr", **When** it is imported, **Then** it is split into given name, particle, family name and suffix. **Given** a name wrapped in its own braces, such as `{World Wide Web Consortium}`, **Then** it is stored as one unsplit name.
8. **Given** an entry with a year and no month, **When** it is imported, **Then** its issued date is stored to the year. **Given** a year and a month written as a number, an abbreviation or a full name, braced or bare, **Then** it is stored to the month. No day is added.
9. **Given** an entry with a DOI, an ISBN, an ISSN and a web address, in field names of any case (`doi`, `DOI`), **When** it is imported, **Then** each is stored as an identifier of its own type.
10. **Given** a file of 500 entries, **When** it is imported, **Then** every entry is stored and reported, numbered in file order.

### US-2 — A developer finds each imported entry by the cite key the file gave it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** any entry, **When** it is imported, **Then** its cite key is the item's citation key, unchanged.
2. **Given** a created entry, **When** the result is read, **Then** the entry is reported under its cite key, which is the citation key stored on the item. **Given** a dry run, **Then** it is reported under the same key.
3. **Given** two entries in one file under one cite key, **When** they are imported, **Then** both are created, both are reported under that key, and both items carry it.
4. **Given** an entry whose cite key is longer than the citation key column, **When** it is imported, **Then** that entry alone fails, with a reason naming the limit.

### US-3 — A developer imports a file whose entries draw on `@string` macros and `crossref` parents — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a file that defines `@string` macros and entries that use them, **When** it is imported, **Then** the entries carry the values the macros stand for.
2. **Given** an entry whose month is a bare month name, abbreviated (`jul`) or in full (`July`, as Crossref writes it), **When** the file is imported, **Then** the month is read and the rest of the file is not lost.
3. **Given** an entry whose `crossref` names a parent defined later in the file, as classic BibTeX requires, **When** it is imported, **Then** the entry takes the parent's fields where it states none of its own, and both entries are reported at their own place in the file.
4. **Given** a chain of `crossref` parents (a chapter, its book, the book's collection), **When** it is imported, **Then** the chapter takes fields from every level of the chain.
5. **Given** entries whose `crossref` values form a cycle, or an entry whose `crossref` names itself, **When** the file is imported, **Then** the import ends, and each entry is created with its own fields.
6. **Given** an entry whose `crossref` names an entry the file does not contain, **When** it is imported, **Then** the entry is created, and its `crossref` is kept under `custom["bibtex"]`.
7. **Given** an entry that writes the same field twice, **When** it is imported, **Then** the first value is used.

### US-4 — A developer imports a messy export without losing a reference — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry whose DOI is written as a `https://doi.org/` or `dx.doi.org` address, carries a `doi:` label, or both, in any case, **When** it is imported, **Then** the item carries the bare DOI, and the entry is created.
2. **Given** an ISBN carrying an `isbn:`, `ISBN-10:` or `ISBN-13:` label, **When** it is imported, **Then** the item carries the ISBN without the label.
3. **Given** names and titles written with LaTeX escapes (`Kr{\"u}ger`), **When** they are imported, **Then** the stored text holds the characters, and braces that only protect capitals are removed. **Given** a LaTeX command the decoder does not know, **Then** it is left as written rather than dropped.
4. **Given** a value carrying XML escaping, such as `Knowledge Discovery &amp; Data Mining` or a numeric character reference, **When** it is imported, **Then** the escaping is resolved. **Given** text that only looks like escaping, such as a bare `&`, `&not` or `&amp` with no semicolon, **Then** it is left exactly as written.
5. **Given** an identifier field whose value is still not a valid identifier of its type after cleaning, such as an ISBN with a wrong check digit or a DOI of "see the publisher website", **When** it is imported, **Then** the entry is created, no identifier of that type is stored, and the value is kept on the item as an identifier under the field's own name (`doi`, `isbn`).
6. **Given** a date that cannot be read as a structured date, such as `in press`, `Spring 1999--2000` or a date of the right shape that names no real day (`2024-13-45`), **When** it is imported, **Then** the text is kept as the date's literal value, and the rest of the entry is stored. **Given** `2024-02-29`, **Then** it is read as a date.
7. **Given** a language written as a name, such as `english`, `ngerman` or `british`, **When** it is imported, **Then** the item's language is its tag (`en`, `de`, `en-GB`). **Given** a value already written as a tag, **Then** it is kept. **Given** a name the format does not know, **Then** the entry is created and the value is kept under `custom["bibtex"]`, never cut short.
8. **Given** every file in the committed corpus, **When** each is imported, **Then** no entry is refused for something normalising would have resolved, and no stored value keeps a LaTeX escape the decoder recognises.

### US-5 — A developer is told what was skipped or refused in a BibTeX file, and why — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a file with `@comment` or `@preamble` blocks, **When** it is imported, **Then** each is reported as skipped with a reason naming the kind of block, no item is created for it, and the entries are stored.
2. **Given** an entry with no fields at all, such as `@misc{bare_minimum,}`, **When** the file is imported, **Then** it is reported as a skipped comment, and no item is created.
3. **Given** a file cut off in the middle of an entry, **When** it is imported, **Then** the entries before the cut are stored, and the cut-off remainder is reported as skipped.
4. **Given** a file with text and no BibTeX block in it, such as prose or an RIS file, **When** it is imported, **Then** the result reports the failure with the reason "No BibTeX entries found. Is this a BibTeX file?", and nothing is stored.
5. **Given** a file whose bytes cannot be read as UTF-8, such as a Latin-1 export, **When** it is imported, **Then** the result reports the failure, naming the encoding and the position where reading stopped.
6. **Given** a file nesting braces deeper than the parser can follow, **When** it is imported, **Then** the result reports one failure with a reason, and nothing is raised.
7. **Given** an empty file, or one holding only `@string` macros, **When** it is imported, **Then** the import succeeds with an empty result. **Given** a file holding only comments, **Then** nothing is created and the comment is reported as skipped.
8. **Given** values built to stress the reader, such as long runs of `&`, an enormous character reference, braces nested thousands deep or a very long value, **When** they are imported, **Then** the import finishes, and no file in the corpus makes it raise.

### US-6 — A developer imports a BibLaTeX export the same way, without naming the dialect — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a BibLaTeX entry with `journaltitle`, **When** it is imported, **Then** the item's container title is that value, as `journal` would give.
2. **Given** a BibLaTeX entry with a single `date` field, **When** it is imported, **Then** its issued date is stored at the precision the field states: a year, a year and month, or a full date.
3. **Given** an entry type only BibLaTeX has, such as `@online`, `@thesis`, `@report`, `@collection`, `@mvbook`, `@inreference`, `@dataset`, `@patent` or `@artwork`, **When** it is imported, **Then** it is stored as its CSL type, not as a generic document.
4. **Given** BibLaTeX's `location`, `langid`, `annotation` and `pagetotal`, **When** they are imported, **Then** they land on the place of publication, the language, the annotation and the number of pages.
5. **Given** an entry with `urldate`, **When** it is imported, **Then** it is the item's access date. **Given** a `urldate` that will not parse, **Then** its text is the access date's literal value.
6. **Given** a file whose entries mix classic and BibLaTeX field names, **When** it is imported with no dialect stated, **Then** every entry is read correctly.
7. **Given** an entry with a `date` and a `year` that disagree, or a `journaltitle` and a `journal` that disagree, **When** it is imported, **Then** the BibLaTeX field gives the stored value, whatever order the fields are written in, and the classic value is kept under `custom["bibtex"]`.
8. **Given** the same three references written once in each dialect, **When** both files are imported, **Then** the two sets of items have the same types, contributors in the same order, the same dates at the same precision, the same identifiers and the same container titles.

### US-7 — A developer reads back every field an entry carried that the catalogue has no field for — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry with fields that map to no CSL variable, such as the `file`, `owner` and `timestamp` a reference manager writes, or `key`, **When** it is imported, **Then** each is readable afterwards from the item's `custom["bibtex"]`, under its own field name.
2. **Given** such an entry, **When** it is imported, **Then** it is reported as created like any other, with no extra outcome and no report per field.
3. **Given** an entry with no such fields, **When** it is imported, **Then** the item carries no `custom["bibtex"]`.
4. **Given** two classic fields that name the same variable, such as `booktitle` and `journal`, or `institution`, `organization`, `publisher` and `school`, **When** the entry is imported, **Then** the first in the mapping table's order is stored, and each of the others is kept under `custom["bibtex"]`.
5. **Given** a field the format reads but could not use, such as a `month` with no `year`, a `month` it does not recognise (`Sept.`), a `month` beside a `year` of `in press`, or an `author` of `{}`, **When** the entry is imported, **Then** the field is kept under `custom["bibtex"]`.
6. **Given** an entry whose `crossref` resolved, **When** it is imported, **Then** its `crossref` is kept the same way as one that did not.
7. **Given** every file in the committed corpus, **When** each is imported, **Then** every field of every entry is either mapped or readable under `custom["bibtex"]`.

### US-8 — A developer looks up what each BibTeX entry type and field becomes — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the published mapping page `docs/reference/format-mapping/bibtex.md`, **When** it is compared with what the mapping tables generate, **Then** the two are the same, and every entry type and every field row appears on it, each naming its dialect.
2. **Given** the page, **When** a developer reads it, **Then** it states that an unlisted entry type becomes `document`, which fields give the issued and access dates, that a BibLaTeX `date` wins over `year` and `month`, and that a field with no row is kept with the record under `custom`.

## Behaviour

### Reading a file

`BibTeXFormat.parse` accepts a binary or a text handle. Bytes are decoded as `utf-8-sig`, so a byte-order mark is absorbed, and a decoding failure raises `ParseError` naming the encoding and byte offset; a text read passes through, and a text handle that cannot be decoded fails with the decoding error as its reason. A file with text in it and no BibTeX block anywhere (`@`, a name, then `{` or `(`) raises `ParseError` before parsing; an empty file yields nothing. The decoded text goes to `bibtexparser`'s `BibTexParser`, configured by `BibTeXFormat._parser` to expand `@string` macros, supply the month abbreviations, resolve `crossref` inheritance and keep entry types it does not know. The twelve full month names are added to its macros (`_MONTH_MACROS`), because a bare undefined macro would abort the whole file. The parser reads the whole file in one call; nesting past its recursion limit raises `ParseError` with "This file nests braces too deeply to read." The format then yields the entries one at a time in source order, and after them each preamble and comment, wrapped as `_NonRecord`. The import contract converts and stores each entry before the next (FS-003). A field written twice keeps its first value, which is the parser's own behaviour.

### What an entry is reported as

`BibTeXFormat.to_csl_json` skips a `@preamble` with "This is a @preamble block, not a bibliographic record." and a `@comment` with "This is a @comment block, not a bibliographic record." The parser reads a block with no fields, and the cut-off remainder of a truncated file, as comments, so these are skipped with the comment reason. Everything else becomes CSL JSON and goes through the import contract's conversion (FS-002), which reports it as created, or as failed where the catalogue refuses it, with the catalogue's reason. An entry is reported under its cite key (`BibTeXFormat.handle_for`); a comment or preamble under none. Comments and preambles are numbered after the last entry.

### Entry types

`ENTRY_TYPE_TABLE` maps every classic entry type and the BibLaTeX types to a CSL type, following Zotero's type map (`tests/data/csl-typeMap.xml`) where it states one, so `@artwork` is `graphic`, `@dataset` `dataset` and `@patent` `patent`. Each row names its dialect. BibLaTeX's `@set` and `@xdata` are left out on purpose, since neither is a record. A type not in the table becomes `document`.

### Fields

`FIELD_TABLE` maps the scalar fields to CSL variables, each row naming its dialect: among them `title`, `journal` and `journaltitle` and `booktitle` (container title), `volume`, `number` (issue), `pages`, `publisher`, `institution`, `organization` and `school` (publisher), `address` and `location` (place of publication), `edition`, `series`, `chapter`, `type` (genre), `howpublished` (medium), `note`, `annote` and `annotation`, `abstract`, `keywords`, `shorttitle`, `pagetotal`, `language` and `langid`. Every value is decoded (`_clean_text`): LaTeX escapes become characters through `bibtexparser`'s `latex_to_unicode`, which also removes capital-protecting braces and leaves a command it does not know as written, and then the five XML entities and decimal and hexadecimal character references are resolved, each needing its semicolon (`_unescape_entities`); nothing else is touched. The classic rows are read first, then the BibLaTeX rows, so a BibLaTeX value replaces its classic counterpart. Within one dialect the first field in table order that names a variable supplies it. A language is turned into a BCP 47 tag of at most ten characters (`_language_tag`, `_LANGUAGE_TAGS`); a value already written as a tag passes; anything else gives no language.

### Contributors

`author` and `editor` are split on `and` outside braces (`_split_name_list`). A name wrapped whole in one pair of braces is a literal (`_is_wrapped_literal`), checked before decoding because decoding removes braces. Any other name is decoded and split by `bibtexparser`'s `splitname`, in non-strict mode, into given name, particle (`non-dropping-particle`), family name and suffix. Each role keeps the file's order. A name list that gives no names, such as `{}`, gives no contributors.

### Dates

A BibLaTeX `date` decides `issued` on its own: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, checked against the calendar (`_parse_biblatex_date`); any other value, a range or an impossible day included, is the date's `literal`. Without `date`, a numeric `year` gives year precision and a recognised `month` (a number from 1 to 12, or an English month name or abbreviation) adds the month; a `year` that is not a number is the `literal` (`_issued_date`). `urldate` is `accessed`, read the same way as `date`, its text the literal where it does not parse. Nothing is padded to a month or a day the file does not state.

### Identifiers

`IDENTIFIER_FIELD_TABLE` maps `doi`, `isbn`, `issn` and `url` to `DOI`, `ISBN`, `ISSN` and `URL`. Each value is decoded and then normalised (`_clean_identifier`): a DOI through `IdentifierNormalizer.normalize_doi`, which strips a resolver prefix and a `doi:` label in any order, an ISBN through `IdentifierNormalizer.normalize_isbn`, which strips its label. The result is checked with `validate_identifier`, the same check every other write path uses. A value that passes is stored as that identifier. One that does not is written under its own field name on `custom` (`custom["doi"]`), which the conversion stores as an identifier row of that lower-case type. Such a row holds at most 500 characters, so a longer value that cannot be recovered fails its entry.

### What is kept

Every field the conversion did not use is kept on the item under `custom["bibtex"]`, keyed by field name (`_unmapped_fields`). What counts is what the conversion consumed, not what the tables list, so a field that names a variable another field already supplied, a month that reached no date, a language that gave no tag and a name list that gave no names are all kept. `crossref` and `key` are kept like any other field; empty values, `ENTRYTYPE`, `ID` and the parser's own keys starting with `_` are not. Kept fields sit under the one `bibtex` key, never flat on `custom`, because the conversion turns each flat string on `custom` into an identifier row. Keeping fields changes nothing in the report.

### What the import is proved against

Tests read files in `tests/fixtures/bibtex/`, so no test reaches the network; its `README.md` says what each file isolates. Most files are constructed, each isolating one malformation, with `clean_multi_type.bib` as the control. `real_crossref_classic.bib` is a genuine classic export, fetched from Crossref. `constructed_biblatex.bib` is not genuine: it follows the conventions of Zotero's and JabRef's BibLaTeX exporters, and is named to say so. `equivalence_classic.bib` copies three entries of the Crossref export byte for byte, and `equivalence_biblatex.bib` writes the same three references in BibLaTeX. `bulk_500_entries.bib` holds 500 generated entries. The files hold bibliographic metadata only. The fixture rules for the whole package are FS-018's (ADR 0010).

### Untrusted input

File content is untrusted. Decoding LaTeX is string substitution and never evaluates anything, the module imports nothing that reaches the network, other files or other processes, and nothing in a `.bib` file makes the import raise: every malformation is reported through the result.

### Translation

The format's label and every reason it gives are wrapped in `gettext_lazy`.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **`bibtexparser` 1.x reads the file, and only this module imports it**, so replacing it touches one class. The 2.x line was a beta when the feature was built; moving to it is open in issue 151.
- **Recovery is the format's job.** A value whose meaning can be recovered is normalised before the catalogue sees it, one that cannot is kept, and an entry is refused only when nothing can be built from it. The catalogue still refuses invalid identifiers; by the time it is asked, none are left.
- **One format reads both dialects, under one name.** A BibLaTeX file read as classic BibTeX would import with no journal and no date and be reported as created; two formats would ask a question the person importing cannot answer.
- **Where the dialects disagree, the BibLaTeX field wins**, by a rule in the code rather than by table order, and the overruled classic value is kept.
- **Unmapped fields are kept, not reported.** No outcome and no report per field is added; what was kept is read from the item.
- **Kept fields nest under `custom["bibtex"]`**, never flat on `custom`, so they are never mistaken for identifiers.
- **What is kept is decided by what the conversion used**, not by table membership.
- **`crossref` is resolved for parents in the same file**, forward references included; one that names no entry in the file is kept as an ordinary field.
- **A block with no fields is skipped, not stored.** The parser reads it as a comment, and working round that would mean patching its grammar or parsing the file by hand.
- **XML escaping is resolved by a rule narrow enough to leave prose alone**: the five XML entities and numeric character references, never HTML's named references.
- **A language is a tag or is kept, never cut short or guessed.**
- **A cite key is stored exactly as the file writes it.** Nothing appends a suffix to a key used twice (ADR 0023).
- **The import never compares an entry with what the catalogue holds.** Importing a file twice stores it twice; the import pages flag entries already held (ADR 0038, FS-014).
- **Acceptance rests on a committed corpus**: constructed files that each isolate one malformation, and genuine exports that carry what nobody thought to construct. The BibLaTeX export is constructed, and says so.

## Out of scope

- The import contract: `import_file`, `get_format`, `BIB_FORMATS`, results and outcomes, dry runs, a skipped entry's reason, adding a format, and finding what the catalogue already holds (`literature/duplicates.py`): FS-003.
- RIS, which shares the DOI and ISBN normalisers: FS-005.
- Turning CSL JSON into an item and its related rows (`from_csl_json`): FS-002. The model, `Item.citation_key`, identifier types and their validators: FS-001.
- Importing through the web interface, the format suggested from the file's name, and flags for entries already held: FS-014.
- Downloading a reference as a `.bib` file: FS-011. Reading a pasted BibTeX entry in the add page's find box: FS-013.
- The documentation site and how the generated mapping pages are built: FS-017. The fixture rules for the whole package: FS-018.
- Not planned: a separate format per dialect; detecting the format from the file; reading a `crossref` parent from another file; a choice of how cite keys are stored; merging or de-duplicating references.

## Code

- `literature/importers/bibtex.py` (`BibTeXFormat` with `name`, `label`, `_parser`, `parse`, `to_csl_json`, `handle_for`; `ENTRY_TYPE_TABLE`, `FIELD_TABLE`, `IDENTIFIER_FIELD_TABLE`, `NAME_FIELD_TABLE`, `_Mapped`, `_NonRecord`; `_MONTH_MACROS`, `_month_number`, `_unescape_entities`, `_clean_text`, `_IDENTIFIER_NORMALIZERS`, `_clean_identifier`, `_is_wrapped_literal`, `_split_name_list`, `_name_to_csl`, `_names_to_csl`, `_parse_biblatex_date`, `_issued_date`, `_LANGUAGE_TAGS`, `_language_tag`, `_unmapped_fields`, `_mapping_document`, `_BIBTEX_BLOCK_RE`)
- `literature/importers/__init__.py` (`BibTeXFormat`), `literature/importers/config.py` (`DEFAULTS`)
- `literature/importers/normalizers.py` (`IdentifierNormalizer.normalize_doi`, `IdentifierNormalizer.normalize_isbn`, shared with FS-005), `literature/validators.py` (`validate_identifier`, FS-001's)
- `pyproject.toml` (the `bibtexparser` dependency)
- `tests/test_importers/test_bibtex.py`; `tests/fixtures/bibtex/` (with `README.md`); `tests/data/csl-typeMap.xml`
- Docs: `docs/reference/format-mapping/bibtex.md` (generated by `_mapping_document`), `README.md` ("Reading BibTeX"), `docs/developer/importing.md`, `CONTEXT.md` (*cite key*, *dialect*, *entry type*, *field*), and `docs/adr/0010-a-genuine-fixture-is-one-this-project-did-not-write.md`, `0012-a-format-owns-its-own-decoding.md`, `0023-citation-key-uniqueness-is-the-readers-concern.md`, `0026-a-format-accepts-a-text-or-a-binary-handle.md`, `0027-a-skipped-entry-may-carry-a-reason.md`
