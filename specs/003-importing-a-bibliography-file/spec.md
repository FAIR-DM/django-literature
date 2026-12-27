# FS-003: Importing a bibliography file

**Serves**: G5 (Import references from common bibliography formats such as BibTeX and RIS)

Every bibliography format the package reads does the same job: take a file, turn its entries into stored references, and say what became of each one. The import contract settles that job once, so adding a format means writing how a file is split into entries and how one entry is written as CSL JSON, and nothing else. A developer looks a format up by name with `get_format`, calls `import_file` on an open file, and gets back an import result with one entry result per entry, in file order: created, skipped or failed, each with its position, the file's own name for it where the format has one, and a reason wherever it failed or the format said why it skipped it. An entry is stored whole or not at all, a bad entry never stops the rest, and nothing in a file makes the call raise. The same call runs as a dry run that reports exactly what would happen and leaves the catalogue as it was. The formats an installation reads are declared in the `LITERATURE` setting; BibTeX and RIS ship and need no configuration. Beside the contract sits one definition of what the catalogue already holds, `literature.duplicates`, which the import pages and the add page call; the import itself never compares an entry with what is stored.

## User stories

### US-1 — A developer imports a file and learns what became of every entry — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a file whose entries all convert cleanly, **When** the developer runs `get_format(name)().import_file(handle)`, **Then** the catalogue holds a reference for each entry, and the result reports each one as created, carrying the stored item.
2. **Given** a file in which one entry cannot be converted, **When** it is imported, **Then** the other entries are still stored, and the result reports that entry as failed, with a reason and its position in the file.
3. **Given** a format that has a name of its own for each entry, such as a BibTeX cite key, **When** the file is imported, **Then** every entry result carries that name beside its position, a failed entry's included.
4. **Given** a file holding something the format recognises that is not a reference, such as a comment block, **When** it is imported, **Then** the result reports it as skipped, and nothing is stored for it.
5. **Given** any file, **When** it is imported, **Then** the result holds one entry result for each entry the format found, each once, in the order the file holds them, numbered from zero.
6. **Given** a completed import, **When** the developer reads the result, **Then** `created`, `skipped` and `failed` list the entry results with each outcome, `ok` says whether nothing failed, and no count of inputs has to be compared with a count of stored references to find out.
7. **Given** a project that silences the importer's log, **When** an entry fails, **Then** the failure and its reason are still in the result.
8. **Given** a format that yields its entries one at a time, **When** a file is imported, **Then** each entry is stored before the next is asked for.
9. **Given** a file imported once, **When** the same file is imported again from code, **Then** every entry is stored a second time: the import does not compare an entry with what the catalogue holds.

### US-2 — A developer imports a messy file, and nothing in it escapes the result — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry whose reference is acceptable but one of whose contributors, dates or identifiers is refused, whether by validation or by the database, **When** the file is imported, **Then** nothing from that entry is stored, it is reported as one failure, and the entries after it are stored.
2. **Given** a file the format cannot read at all, **When** it is imported, **Then** the result holds one failed entry, at position 0, with the format's reason, and nothing is raised. This holds whether the format reads entries one at a time or reads the whole file when asked to begin.
3. **Given** a file that stops being readable after some entries, such as a truncated file, **When** it is imported, **Then** the entries read before that point are stored and reported, and the failure is reported at the next position.
4. **Given** an empty file, or one holding nothing but comments, **When** it is imported, **Then** the import succeeds, the catalogue is unchanged, and the result reports nothing failed.
5. **Given** an entry whose CSL JSON the conversion cannot handle, such as a date given as a string or a contributor list given as a number, or a format with a bug in it, **When** the file is imported, **Then** that entry alone fails, and its reason names the kind of error, such as `KeyError: author`.
6. **Given** a format whose reading of the file breaks partway with an unexpected error, **When** the file is imported, **Then** the entries before it are kept, and the failure is reported, naming the kind of error.
7. **Given** an entry whose own name in the file cannot be read, **When** it is imported, **Then** the entry is stored and reported as usual, without a name.
8. **Given** a refusal from validation, **When** it becomes a reason, **Then** it reads as the validation message, not as a list of messages in brackets. **Given** an error raised with no message, **Then** the reason still names the kind of error.
9. **Given** a project whose database router writes literature models to another database, **When** a file is imported, **Then** every entry's transaction runs on that database.

### US-3 — A developer rehearses an import without changing the catalogue — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a file holding entries that would be created, **When** the developer runs `import_file(handle, dry_run=True)`, **Then** the result reports them as created, and the catalogue holds nothing new afterwards, whether or not the caller is already inside a transaction.
2. **Given** a file holding an entry that would fail, **When** it is rehearsed, **Then** the failure and its reason appear exactly as in a real run, and the entries after it are still evaluated, after a database-level failure too.
3. **Given** any result, **When** the developer reads it, **Then** `dry_run` says whether it came from a rehearsal.
4. **Given** a rehearsal of a file, **When** the same file is then imported for real, **Then** the two results report the same outcomes for the same entries.
5. **Given** a rehearsal, **When** a created entry is read, **Then** it carries no item, since nothing it describes was kept.
6. **Given** a project whose database router writes literature models to another database, **When** a file is rehearsed, **Then** nothing is stored on that database, and a real run still stores there.

### US-4 — A developer is told why an entry was skipped — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a format that skips an element and says why, **When** the file is imported, **Then** the skipped entry carries that reason.
2. **Given** a format that recognises something that is not a reference while still reading the file, **When** the file is imported, **Then** it is reported as skipped with the format's reason, at the next position, and the entries before it are kept.
3. **Given** a format that skips an element without saying why, **When** the file is imported, **Then** the entry is reported as skipped with no reason.
4. **Given** a created entry, **When** its result is read, **Then** it carries no reason. **Given** a failed entry, **Then** it always carries one, never an empty one.
5. **Given** a BibTeX `@comment` or `@preamble` block, or RIS header material or an entry carrying only its type, **When** the file is imported, **Then** the skipped entry's reason names what it was (FS-004, FS-005).
6. **Given** a reason written as a lazy translation, **When** the entry result is built, **Then** it holds the reason as text in the language active at that moment.

### US-5 — A developer chooses which formats the installation reads — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project that sets nothing, **When** the developer calls `available_formats()`, **Then** it returns `bibtex` and `ris`, the formats the package ships.
2. **Given** a format's dotted path listed under `BIB_FORMATS` in the `LITERATURE` setting, **When** the formats are read, **Then** it is in the mapping under its `name`, with its `label`, and the list replaces the shipped default.
3. **Given** a configured name, **When** the developer calls `get_format(name)` and imports with it, **Then** that format runs, and the result's `format_name` is its name.
4. **Given** a name nothing is configured under, **When** the developer calls `get_format`, **Then** `UnknownFormat` is raised, naming the formats that are configured, or saying that none are.
5. **Given** a listed path that does not import, is not a `BibFormat` subclass, leaves a stage unimplemented or sets no `name`, **When** the formats are first read, **Then** `ImproperlyConfigured` is raised, naming that path.
6. **Given** `LITERATURE` written as a list, or `BIB_FORMATS` written as one string, **When** the formats are first read, **Then** `ImproperlyConfigured` is raised, naming the type and the value. **Given** a tuple of paths, **Then** it is accepted.
7. **Given** the formats read once, **When** they are read again, **Then** nothing is imported a second time, and the caller cannot change the mapping. **Given** the setting changed, as `override_settings` does, **Then** the next read reflects it.

### US-6 — A developer adds a format by writing two stages — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a `BibFormat` subclass with a `name`, a `label`, `parse` and `to_csl_json`, **When** its path is listed in the setting, **Then** it can be named, rehearsed and imported like a shipped format, with the per-entry transaction, the dry run and the result coming from `BibFormat`.
2. **Given** a subclass missing `parse` or `to_csl_json`, **When** it is instantiated, **Then** Python refuses it. Every other method is an ordinary method with a working default.
3. **Given** a format that does not override `handle_for`, **When** a file is imported, **Then** its entries carry no name. **Given** one that does, **Then** they carry the name it returns.
4. **Given** a format that raises `EntryError` from `parse` or `to_csl_json`, **When** the file is imported, **Then** the entry fails with the error's message as its reason. **Given** `SkipEntry`, **Then** it is skipped (US-4).
5. **Given** a subclass that overrides `import_entry` or `get_result`, **When** a file is imported, **Then** only that step changes. **Given** `import_entries`, `import_entry` or `get_result` called on its own, **Then** it does its one step.
6. **Given** an open file handle, text or binary, **When** it is passed to `import_file`, **Then** it reaches the format's `parse` unchanged: the contract never opens or decodes a file.
7. **Given** a format whose `label` is a lazy translation, **When** the format is defined and listed, **Then** the label is accepted as it is.

### US-7 — A developer finds which entries the catalogue already holds — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** CSL JSON entries, one carrying a DOI a stored reference holds, written with or without its `https://doi.org/` address or `doi:` label, in any case, **When** the developer calls `find_duplicates(entries)`, **Then** the result maps that entry's position to the stored reference.
2. **Given** an entry whose title a stored reference holds, written the same way apart from case and the space around it, **When** it is checked, **Then** it is held already. **Given** a title that is only part of a stored one, or shorter than nine characters, **Then** it matches nothing.
3. **Given** an entry whose DOI names one stored reference and whose title names another, **When** it is checked, **Then** the DOI's is named. **Given** several references matching the same way, **Then** the earliest stored is named.
4. **Given** a list with `None` in place of an entry a format could not read, **When** it is checked, **Then** that position matches nothing, and the other entries keep their positions.
5. **Given** any number of entries, **When** they are checked, **Then** two queries answer them all, and none is made when no entry has anything to compare.
6. **Given** entries, **When** the developer calls `find_matches(entries)`, **Then** each entry's position maps to every stored reference it matches, by DOI, then ISBN compared without hyphens and spaces, then PubMed id, then title, each reference once, the earliest stored first within each kind, with one query per kind. **Given** `kinds`, **Then** only those kinds are compared.
7. **Given** an entry whose ISBN or PubMed id a stored reference holds and nothing else, **When** `find_duplicates` checks it, **Then** it matches nothing.

## Behaviour

### The workflow

`BibFormat` (`literature/importers/base.py`) is an abstract base class. A subclass supplies `parse(file)`, which yields raw entries one at a time in file order, and `to_csl_json(raw)`, which turns one raw entry into a CSL JSON dict; `handle_for(raw)` returns the file's own name for an entry and defaults to `None`. `name` is the machine name the setting and `get_format` use, never translated; `label` may be a lazy translation. `import_file(file, *, dry_run=False)` is the one documented call. It hands `import_entries` the private generator `_parsed`, which calls `parse` only when first iterated, so a `parse` that reads the whole file at once fails inside the loop that reports failures. `import_entries` numbers the entries from zero as it consumes them and calls `import_entry` for each; when the iterator itself raises, the entries already read are kept, a `SkipEntry` is reported as skipped and anything else as failed, at the position the iterator stopped at, and the file ends there. `import_entry` reads the handle in its own `try` (an error costs the handle and is logged), calls `to_csl_json` (a `SkipEntry` becomes a skip; any other exception a failure), then stores the CSL JSON with `from_csl_json` (FS-002) inside a savepoint (`transaction.atomic`), where any exception becomes a failure. `get_result` builds the `ImportResult`, and `entry_created`, `entry_skipped` and `entry_failed` build one entry result each. Every one of these is an ordinary method a subclass may override; one that replaces `import_entry` or `import_file` takes on keeping the per-entry and dry-run guarantees itself (ADR 0006, ADR 0007). The import pages use exactly this: they override `import_entry` to report entries a reader chose to leave out as skipped (FS-014).

### What an import reports

`ImportResult` (`literature/importers/results.py`) is a frozen dataclass holding `entries` (one `EntryResult` per entry found, in file order), `dry_run` and `format_name`, which `get_result` always sets to the format's `name`. It iterates over its entries, its length is their number, and `created`, `skipped`, `failed` and `ok` read over them. `EntryResult` is frozen and holds `outcome`, `index` (zero-based, assigned by the contract, never by the format), `handle`, `item` and `reason`. `Outcome` is a `TextChoices` of `CREATED`, `SKIPPED` and `FAILED`, with translated labels and no value for an update. `EntryResult.__post_init__` refuses a failed entry with no reason or a blank one and a created entry with any reason; a skipped entry may carry one or not (ADR 0027). A reason is turned into text when the result is built, so a lazy translation is resolved in the language active then. `item` is the stored `Item` on a real run's created entry and `None` everywhere else, a dry run's created entries included. A file that cannot be read at all comes back as one failed entry at position 0.

### Reasons

`_reason_for` turns an exception into the reason a person fixing the file reads. A `ValidationError` gives its messages joined with "; ". The message of an `EntryError`, `ParseError` or `ValidationError` is used as written; any other exception's message is prefixed with its type ("KeyError: author"), and an exception with no message gives its type and "(no further detail)". `_skip_reason` passes a `SkipEntry` message through, stripped, or gives `None`. Every caught exception is also logged with its traceback on the `literature.importers.base` logger; the log is never the only place a failure appears.

### Transactions

Each entry is stored in its own savepoint, so a failure, at validation or at the database, leaves nothing of that entry behind and leaves the outer transaction usable for the next entry. A dry run wraps the whole loop in one `transaction.atomic` and marks it for rollback at the end; nothing else in the workflow depends on `dry_run` apart from dropping `item` from created entries. Every transaction names the database `router.db_for_write(Item)` chooses, so a project that routes literature models elsewhere gets its rehearsal rolled back on the database its writes went to. A dry run holds one transaction open for the length of the file. `from_csl_json` called directly, outside the contract, has no transaction of its own (FS-002).

### Exceptions

`ImporterError` (`literature/importers/exceptions.py`) is the root. `SkipEntry` (message optional), `EntryError` and `ParseError` are how a format signals one entry or one file to its own workflow, which turns each into an outcome; none reaches the caller of `import_file`. `UnknownFormat` is raised by `get_format`, holds the requested `name` and the sorted `available` names, and its message names them or says none are configured. Messages are built from translatable templates.

### Configured formats

`literature/importers/config.py` reads `LITERATURE["BIB_FORMATS"]`, a list or tuple of dotted paths; when it is unset, `DEFAULTS` gives `BibTeXFormat` and `RISFormat` (FS-004, FS-005). `_resolve` checks that `LITERATURE` is a dict and `BIB_FORMATS` a list or tuple (a string is refused by name), then imports each path and checks that it is a `BibFormat` subclass with no unimplemented stage and a non-empty `name`, raising `ImproperlyConfigured` naming the path otherwise. `available_formats()` returns the result as a read-only mapping of name to class, resolved on first read and cached; `_reset_cache_on_setting_change`, connected to `setting_changed`, drops the cache when `LITERATURE` changes. Two paths with the same `name` are not detected: the later one wins. `get_format(name)` returns the class or raises `UnknownFormat`. The import pages list the same mapping (FS-014), and the add page's find box uses `get_format` to read a pasted entry (FS-013).

### Adding a format

A format is a `BibFormat` subclass with a `name`, a `label`, `parse` and `to_csl_json`, listed in `BIB_FORMATS` alongside the shipped formats it should keep. It receives the file handle untouched, text or binary, and decodes it itself (ADR 0012, ADR 0026); it raises `ParseError` when the file cannot be read, `EntryError` for a bad entry and `SkipEntry` for something that is not a reference, with a reason where it can give one. It supplies a citation key for every entry it hands over (ADR 0008, see FS-005). `docs/developer/importing.md` walks through one.

### What the catalogue already holds

`literature/duplicates.py` compares CSL JSON entries with stored references and changes nothing. `find_matches(entries, kinds=DEFAULT_KINDS)` compares, in the order of `DEFAULT_KINDS`, the DOI as the catalogue stores one and lower-cased (`doi_key`, through `IdentifierNormalizer.normalize_doi`), the ISBN without hyphens and spaces, upper-cased, on both sides (`isbn_key`), the PubMed id trimmed (`pubmed_key`) and the title trimmed and lower-cased, never when shorter than `MIN_TITLE_LENGTH` (9) (`title_key`). `held_by_identifier` and `held_by_title` make one query per kind, earliest stored first. It returns, for each position that has any, every matching reference once. The entry's side is lowered in Python and the stored side by the database's `Lower`, so on SQLite, whose `LOWER` changes only ASCII letters, a title holding a capital outside ASCII ("Über …") matches nothing, even written the same way. `find_duplicates(entries)` is the first match of `find_matches` on DOI and title only. `None` stands for an entry that could not be read. The import pages call `find_duplicates` to flag entries (FS-014), and the add page calls `find_matches` to list references a looked-up record may duplicate (FS-013). `BibFormat.import_file` calls neither (ADR 0038).

### Public names

`literature/importers/__init__.py` re-exports the contract's names, `BibFormat`, `EntryError`, `EntryResult`, `ImportResult`, `ImporterError`, `Outcome`, `ParseError`, `SkipEntry`, `UnknownFormat`, `available_formats` and `get_format`, beside the shipped formats' names, and its `__all__` lists exactly those. `literature/__init__.py` stays empty, since it loads before the app registry is ready. `literature.duplicates` is imported as a module.

### Untrusted input

File content is untrusted. The contract never opens a path and never evaluates anything a file holds; it passes the handle to the format, and no exception raised while reading, converting or storing an entry reaches the caller.

### Translation

`Outcome` labels, `UnknownFormat` messages and the `ImproperlyConfigured` messages are `gettext_lazy`; the reason templates in `_reason_for` are translated when the reason is built.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The contract was settled before any format existed**, as a seam through a pipeline whose second half, CSL JSON to an item, already existed. CSL JSON is the pipeline's currency, not one format among many.
- **Three outcomes, every one reachable**: created, skipped, failed. No "updated": nothing compares an entry with what is stored.
- **An entry is stored whole or not at all, by default** (ADR 0006): a savepoint per entry, around `from_csl_json`, which is itself unchanged.
- **Every exception becomes an outcome, by default** (ADR 0007). The reason names the type of an exception the contract does not know, and the traceback is logged.
- **The result is the reporting channel**; logging is additive.
- **An entry is identified by its position, plus the file's own name for it where the format has one.** The position is assigned by the contract.
- **A file that cannot be read is one failed entry at position 0**, not an empty result plus a separate error.
- **A skipped entry may carry a reason** (ADR 0027), from either place a format can skip; a created entry never does.
- **A dry run is the real run inside a transaction that is rolled back**, so its outcomes are observed, not predicted, and a dry run's created entries carry no item.
- **The workflow is ordinary, overridable methods on `BibFormat`.** The base class works when its instructions are followed and does not police what a subclass does instead. There is no module-level `import_file`.
- **Formats are a setting, not a registry**: dotted paths resolved on first read, the shape of the setting checked as well as each entry.
- **The caller names the format.** The contract never detects one; the import page suggests one from the file's name (ADR 0029, superseded by ADR 0039, FS-014).
- **A format owns its decoding and accepts a text or a binary handle** (ADR 0012, ADR 0026).
- **The import never compares an entry with what the catalogue holds** (ADR 0038, superseding ADR 0009). What "already held" means is defined once, in `literature.duplicates`, for the pages that ask: an exact DOI or an exact title, and nothing is merged.
- **The public names live in `literature.importers`**, not at the top level of `literature`.
- **No throughput target.** Memory grows with the number of entries reported, not with the whole converted file.

## Out of scope

- Reading BibTeX and BibLaTeX: FS-004. Reading RIS, and how a format mints a citation key: FS-005.
- Turning CSL JSON into an item, and `from_csl_json_list`: FS-002. The model, citation keys and identifier validation: FS-001.
- Importing through the web interface: the preview, the staged file, the import report, flags for entries already held, the format suggested from the file's name: FS-014. Who may import: FS-006.
- The add page's find box, which recognises a pasted BibTeX or RIS entry, reads it with the configured format and lists references it may duplicate: FS-013.
- Downloading a reference as a file: FS-011.
- The documentation site and its generated pages: FS-017. The demo and the test fixtures: FS-018.
- Updating a stored reference from an import, asked for in https://github.com/FAIR-DM/django-literature/issues/121: not specified.
- Looser matching of references already held, such as a retyped title: https://github.com/FAIR-DM/django-literature/issues/214.
- Not planned: detecting a file's format inside the contract; merging an entry into a stored reference; a throughput target; a module-level import function.

## Code

- `literature/importers/base.py` (`BibFormat` with `name`, `label`, `parse`, `to_csl_json`, `handle_for`, `import_file`, `_parsed`, `import_entries`, `import_entry`, `get_result`, `entry_created`, `entry_skipped`, `entry_failed`; `_reason_for`, `_skip_reason`)
- `literature/importers/results.py` (`Outcome`, `EntryResult`, `ImportResult` with `created`, `skipped`, `failed`, `ok`)
- `literature/importers/exceptions.py` (`ImporterError`, `SkipEntry`, `EntryError`, `ParseError`, `UnknownFormat`)
- `literature/importers/config.py` (`DEFAULTS`, `_resolve`, `available_formats`, `get_format`, `_reset_cache_on_setting_change`; the `LITERATURE` setting's `BIB_FORMATS` key)
- `literature/importers/__init__.py` (`__all__`)
- `literature/duplicates.py` (`MIN_TITLE_LENGTH`, `DEFAULT_KINDS`, `doi_key`, `title_key`, `isbn_key`, `pubmed_key`, `held_by_identifier`, `held_by_title`, `find_matches`, `find_duplicates`)
- `tests/test_importers/test_base.py`, `test_results.py`, `test_exceptions.py`, `test_config.py`, `test_smoke.py`, `conftest.py`; `tests/test_duplicates.py`; `tests/settings_core.py` (the `secondary` database alias the router tests use)
- Docs: `docs/developer/importing.md` ("Import a bibliography file in code", "Add an import format"), `docs/reference/settings.md` (`BIB_FORMATS`), `docs/reference/api/importers.md`, `docs/reference/api/duplicates.md`, `CONTEXT.md` (*format*, *configured formats*, *entry*, *outcome*, *import result / entry result*, *dry run*, and the synonyms *provider*, *record*, *status*), and `docs/adr/0006-an-imported-entry-is-atomic.md`, `0007-the-import-runner-catches-everything.md`, `0008-a-format-mints-a-citation-key-for-every-entry.md`, `0009-an-import-never-matches-against-stored-items.md` (superseded), `0012-a-format-owns-its-own-decoding.md`, `0026-a-format-accepts-a-text-or-a-binary-handle.md`, `0027-a-skipped-entry-may-carry-a-reason.md`, `0029-the-format-is-chosen-never-detected.md` (superseded), `0038-an-import-flags-entries-the-catalogue-already-holds.md`
