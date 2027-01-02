# FS-002: Converting to and from CSL JSON

**Serves**: G2 (Convert between CSL JSON and the model in both directions with round-trip fidelity), G1 (Store bibliographic references as a normalized relational model of CSL JSON 1.0.2)

CSL JSON 1.0.2 is the package's interchange format. A developer exports a stored reference with `to_csl_json()` and gets a dict ready for citeproc-js, Pandoc or any other CSL processor. They create a reference from one CSL JSON record with `from_csl_json()`, or from a list of records with `from_csl_json_list()`, which skips a record it cannot store and logs why. A record keeps everything that describes the reference across the trip: export it and import it again, or import it and export it again, and the values come back. The only exceptions are the five variables a citation processor assigns, which describe one citation rather than a reference and are never stored. An import refuses a record with no type, an unknown type, or neither a `citation-key` nor an `id`. It checks every row against the model before saving it. It stores the citation key exactly as given, and accepts a DOI written as a doi.org address and an ISSN written without its hyphen. Two helpers turn one CSL date-parts array into a partial date and a bare DOI into its doi.org address. How a reference is stored is FS-001, and importing a BibTeX or RIS file, which goes through `from_csl_json()`, is FS-003 to FS-005.

## User stories

### US-1 — A developer exports a stored reference as CSL JSON — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a saved item, **When** `to_csl_json(item)` is called, **Then** the dict holds `id`, set to the citation key, and `type`, whatever else the item holds.
2. **Given** an item with blank fields, **When** it is exported, **Then** a blank field is left out rather than written as an empty string, `null` or `false`.
3. **Given** an item with contributors in several roles, **When** it is exported, **Then** each role is a list of name objects in the stored order within that role, and each name object holds only the parts that are filled.
4. **Given** an item with a DOI, ISBN, ISSN, PMID, PMCID or URL, **When** it is exported, **Then** each is a top-level key. **Given** an identifier of any other type, **Then** it is written under `custom`, beside whatever `custom` the item holds.
5. **Given** an item with a date at year, month or day precision, or a span, **When** it is exported, **Then** the slot holds `date-parts` with one array per end, each as long as its precision, and the date's `literal`, `season` and `circa` when set.
6. **Given** an item whose date could not be read when it was imported and was kept as its date parts, **When** it is exported, **Then** those date parts are written back as they were.
7. **Given** an item with `categories` or `custom`, **When** it is exported, **Then** both are written as stored.

### US-2 — A developer creates a reference from a CSL JSON record — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a record with a known `type` and a `citation-key`, **When** `from_csl_json(record)` is called, **Then** a saved item is returned with its scalar fields, contributors, dates and identifiers stored.
2. **Given** a record with no `citation-key` and an `id`, **When** it is imported, **Then** the `id` is the citation key. **Given** both, **Then** `citation-key` is used.
3. **Given** a record with no `type`, a `type` outside the 45, or neither a `citation-key` nor an `id`, **When** it is imported, **Then** it is refused with a `ValidationError` naming the problem, and nothing is stored.
4. **Given** a record whose citation key another item already holds, **When** it is imported, **Then** it is stored under that key unchanged, however many times the key repeats.
5. **Given** a value written as a number where CSL JSON allows a string or a number, **When** it is imported, **Then** it is stored as text. **Given** the deprecated keys `shortTitle` and `event`, **Then** they are stored as `title_short` and `event_title`.
6. **Given** a name written as a plain string, **When** it is imported, **Then** it is stored as a literal name. **Given** the same name twice in one role, **Then** it is credited once, and the names after it keep their order.
7. **Given** a date as `date-parts`, **When** it is imported, **Then** each end is stored at its precision. **Given** date parts that are not numbers, **Then** they are kept in `raw_date_parts`. **Given** a start that is not numbers and an end that is, **Then** the whole `date-parts` array is kept in `raw_date_parts` with no `end`, and the export gives it back as given. **Given** numbers that name no date, such as month 13, **Then** the record is refused with a `ValidationError`.
8. **Given** a DOI written as a `https://doi.org/`, `http://dx.doi.org/` or `doi:` address, **When** it is imported, **Then** it is stored bare. **Given** an ISSN of eight characters with no hyphen, **Then** it is stored hyphenated. **Given** a value that is still malformed after that, **Then** the record is refused.
9. **Given** a string value under `custom` whose key is not a known identifier type, **When** the record is imported, **Then** it is stored as an identifier of that type, with a warning logged, and that key is left out of the stored `custom`, so the value is held once. Other `custom` keys are stored as given.
10. **Given** a record carrying `citation-label`, `citation-number`, `first-reference-note-number`, `locator`, `year-suffix` or a key CSL JSON does not define, **When** it is imported, **Then** that value is not stored.
11. **Given** a primary key passed as `pk=`, **When** the record is imported, **Then** the item is given that primary key.
12. **Given** a record with a value longer than the item field that holds it, such as a citation key over 255 characters, **When** it is imported, **Then** it is refused with a `ValidationError` naming the field, and nothing is stored.
13. **Given** a record with a contributor that has no `family`, `given` or `literal`, such as `{}`, **When** it is imported, **Then** it is refused with a `ValidationError` saying a contributor needs a name, and nothing is stored.

### US-3 — A developer imports a list of CSL JSON records, skipping the ones that cannot be stored — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a list of valid records, **When** `from_csl_json_list(records)` is called, **Then** every record is stored and the items are returned in input order.
2. **Given** a list in which some records are refused with a `ValidationError`, **When** it is imported, **Then** the others are stored and returned, and a warning naming each refusal is logged.
3. **Given** a record that raises anything other than a `ValidationError`, **When** the list is imported, **Then** that error is raised to the caller rather than skipped.

### US-4 — A developer round-trips a reference through CSL JSON without losing what describes it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a stored item with every scalar field, contributors in several roles with every name part, dates in several slots and identifiers of known and unknown types, **When** it is exported and the result imported, **Then** the new item holds the same values, citation key included.
2. **Given** an item of each of the 45 types, **When** it is exported and imported again, **Then** the type and citation key are unchanged.
3. **Given** a date of each form (year, year and month, full date, a span, a span whose ends differ in precision), **When** it is exported and imported again, **Then** it comes back at the same precision.
4. **Given** a CSL JSON record, **When** it is imported and exported again, **Then** the result is the same record, less the five variables a citation processor assigns.

### US-5 — A developer round-trips a date the package could not read, without losing it — **delivered**

Delivered in https://github.com/FAIR-DM/django-literature/pull/288

Issue: https://github.com/FAIR-DM/django-literature/issues/249

A date that arrived as the source's own text, or whose end could not be read, is part of what describes the reference, and the store keeps it. Its export should give it back.

**Acceptance scenarios**

1. **Given** a record whose date carries only `raw`, such as `{"raw": "Spring 1999"}`, **When** it is imported and exported again, **Then** the exported date carries the same `raw`.
2. **Given** a record whose date-parts span has a readable start and an end that is not numbers, **When** it is imported and exported again, **Then** the end is not lost: the original date parts come back as they were given.
3. **Given** a date with a readable start and `raw` text as well, **When** it is exported, **Then** both are written.

### US-6 — A developer converts one CSL date or one DOI with the package's helpers — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** one date-parts array of one, two or three numbers, or of strings of digits, **When** `parse_date_parts` is called, **Then** it returns a partial date at that precision, and ignores any parts beyond the third.
2. **Given** an empty array, `None` or parts that are not numbers, **When** it is called, **Then** it returns `None`. **Given** numbers that name no date, **Then** it raises `ValidationError`.
3. **Given** a bare DOI, **When** `doi_url` is called, **Then** it returns the `https://doi.org/` address with the DOI as its path, escaped so markup cannot leave the path. **Given** a value not shaped like a DOI, or `None`, **Then** it returns `None`.
4. **Given** a model field name, **When** `django_field_to_csl_key` is called, **Then** it returns the CSL JSON key: the mapped name for the fields CSL writes differently, such as `journalAbbreviation`, `archive_location` and `citation-key`, and the name with hyphens for the rest.

## Behaviour

### Exporting

- `to_csl_json(item)` (`literature/converters.py`) starts from `{"id": item.citation_key, "type": item.type}`. Every other concrete scalar field that is not `None`, `""` or `False` is written under `django_field_to_csl_key(name)`. `citation-key` itself is not written, only `id`. String-or-number variables are written as the strings they are stored as, which CSL JSON accepts.
- Names are read through `ItemName` ordered by `role, order`. Each is written by `_name_to_dict`, which leaves out empty parts and writes the processor flags only when set. A name with nothing filled, which only a record stored before FS-001 US-9 can be, is left out.
- Identifiers of the six known types become top-level keys. Every other identifier is added to a copy of `item.custom` and written as `custom`, an identifier overriding a key of the same name already in `custom`. `custom` is left out when empty.
- A date writes `date-parts` from `raw_date_parts` when they are held, else from `begin` (and `end`) by precision, followed by `literal`, `season`, `circa` and `raw` when set, so a date held only as `raw` is written as `raw` alone (US-5). A slot with nothing to write is left out.

### Importing one record

- `from_csl_json(data, *, pk=None)` refuses a missing or empty `type`, and a `type` outside `ItemType.values`, before anything is written. `_citation_key` takes `citation-key`, else `id` as a string, and refuses a record with neither. The key is stored as given (ADR 0023). The error messages use eager `gettext`.
- Scalars: every key that is not a name, date or known-identifier variable, `type`, `citation-key`, `id`, `shortTitle` or `event` is mapped by `_csl_key_to_django_field` and stored if `Item` has that field. A number becomes a string. `categories` and `custom` are stored as given. `shortTitle` and `event` fill `title_short` and `event_title` when the current keys are absent. Keys with no field, including the five processor variables, are dropped (ADR 0035). The item is checked with `full_clean()` and saved.
- Names: `_import_name_variable` takes each role in turn. It reads a string as a literal name, looks for the earliest stored `Name` with the same six text parts and credits that one, or creates a new name with the processor flags from the record. A name object with no `family`, `given` or `literal` is refused with a `ValidationError` (FS-001 US-9), so the record stores nothing. A name the item already credits in that role is not credited again, and the positions after it close up. Each name and credit is checked with `full_clean()`.
- Dates: `_import_date_variable` reads the first date-parts array into `begin` and the second into `end` through `parse_date_parts`. A start that is not numbers keeps the whole `date-parts` array in `raw_date_parts`, and the end is then not read, so no `end` is stored even when it is numbers. An end that is not numbers keeps the whole array in `raw_date_parts` too, so the export gives it back as it arrived (US-5). `season`, `circa`, `literal` and `raw` are stored as given, and the date is checked with `full_clean()`. `raw` is not parsed into a date.
- Identifiers: each of the six known top-level keys with a value is stored. A DOI goes through `normalize_doi` and an ISSN through `normalize_issn` first, and each identifier is checked with `full_clean()`, so a malformed value raises `ValidationError` (FS-001).
- Each string value under `custom` whose key is not a known type is stored as an `ItemIdentifier` of that type, and logged with `logger.warning("Unknown identifier type …")`. Those keys are left out of the stored `item.custom`, so removing the identifier removes the value from the export too. A non-string value stays in `custom` only. The RIS format nests the values it keeps under `custom["ris"]` for this reason (FS-005).
- `from_csl_json` runs inside `transaction.atomic()` on the database `Item` is routed to (a savepoint inside the file import's own transaction). A record refused at its type, its citation key, an item field, a name, a date or an identifier stores nothing, and `from_csl_json_list` skips it leaving nothing behind (FS-003).
- `pk=` gives the new item a chosen primary key, which `upgrade_literature` uses to keep the keys a site's other tables point at (FS-016).

### Importing a list

- `from_csl_json_list(data)` calls `from_csl_json` for each record in order. It catches only `ValidationError`, logs `"Skipping invalid CSL JSON item: …"` at warning level, and returns the stored items. Any other exception propagates.

### Helpers

- `parse_date_parts(date_parts)` (`literature/utils.py`) returns a django-partial-dates `PartialDate` from up to three parts, `None` for an empty or non-numeric array, and raises `ValidationError` ("… is not a valid date.") when the numbers name no date.
- `doi_url(value)` returns `"https://doi.org/" + quote(value, safe="/:;()._-")` for a value starting `10.` and holding a `/`, and `None` otherwise. The scheme and host are fixed. `Item.doi_url` uses it (FS-001), and so do the web interface's pages.
- `django_field_to_csl_key(field_name)` maps a model field to its CSL key. The editor uses it to name fields by their CSL variable (FS-012).

### Translation

- Messages raised inside the converters use eager `gettext`, since the language is active when they are raised. The message `parse_date_parts` raises uses `gettext_lazy`. Log messages are not translated.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **`citation-key` is preferred on import and `id` is the fallback. On export `id` carries the citation key.** `id` is a processor's lookup key for one session, and `citation-key` is the handle a person writes in a manuscript.
- **A key is stored as given, never suffixed or refused** (ADR 0023, superseding the suffix rule of ADR 0001).
- **A record with no type, an unknown type or no usable key is refused, never stored in part or with an invented value.** An identifier type the package does not know is stored with a warning, never refused (ADR 0002).
- **Known identifiers go to top-level keys, and the rest round-trip through `custom`.**
- **Round-trip fidelity covers every variable that describes a reference.** The five a citation processor assigns are dropped on import and never written (ADR 0035).
- **Conversion lives in its own module, not on the models,** so it can be tested on its own.

## Out of scope

- How a reference is stored, and the identifier checks the import relies on: FS-001.
- The import contract, its report and dry run, and running each entry in a transaction: FS-003. BibTeX and RIS: FS-004 and FS-005.
- The web interface's downloads and formatted citations, which call `to_csl_json` (FS-011), and its lookups, which build a record to import (FS-013).
- Upgrading from the earlier `LiteratureItem` schema with `from_csl_json(…, pk=…)`: FS-016.
- Reading a CSL JSON file from disk or from a web page. Parsing a `raw` date string into a structured date. CSL XML. Rendering citations, which a downstream CSL processor does (G8).

## Code

- `literature/converters.py` (`to_csl_json`, `from_csl_json`, `from_csl_json_list`, `django_field_to_csl_key`, `_citation_key`, `_import_name_variable`, `_import_date_variable`, `_name_to_dict`, `_csl_key_to_django_field`, `_partial_date_to_parts`)
- `literature/utils.py` (`parse_date_parts`, `doi_url`)
- Docs: `docs/developer/exporting.md`, `docs/developer/importing.md` (its CSL JSON section), `docs/reference/api/converters.md`, `docs/reference/api/utils.md`, `CONTEXT.md` (CSL JSON, Conversion / round-trip fidelity), and `docs/adr/0002-open-identifier-types.md`, `0023-citation-key-uniqueness-is-the-readers-concern.md`, `0035-citation-processor-variables-are-not-stored.md`
