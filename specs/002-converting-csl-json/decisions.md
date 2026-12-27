# FS-002 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/spec.md (from its Clarifications: the questions on citation keys, required fields, item types, unknown identifier types, dates and round-trip tests, the eager-`gettext` rule, and the analysis remediation's first and third questions. All but the required-fields question and the first remediation question are also FS-001's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/data-model.md (its "Date Import Logic", "Date Export Logic" and "CSL JSON Identifier Mapping", quoted only in "Where the code differs", where they no longer match the code; the file is not carried over)

Each section below keeps the D-, FR-, SC-, US- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 001 (the CSL JSON data model and its conversion). A T-number names a task in that old specification's task list, its `tasks.md`. An R-number refers to that old specification's research, in [research.md](research.md). Translation, which the rule on `gettext` below concerns, is Article VIII of `CONSTITUTION.md`. 001 had no `decisions.md`: its decisions are the questions and answers of its clarification sessions, kept below under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## Citation keys on import and export

From 001, clarification session 2026-04-09.

- Q: What is the correct role of the CSL JSON `id`, `citation-key`, and `citation-label` fields, and how should `citation_key` be modelled? → A: Research against the CSL 1.0.2 specification and schema confirmed three distinct fields: (1) **`id`** — a processor-internal session-scoped lookup key, required by the CSL JSON schema for citeproc to call `retrieveItem()`; carries no inherent bibliographic meaning. (2) **`citation-key`** — the BibTeX entrykey-style reference handle used in `\cite{...}` / `[@key]` in-document syntax; defined in CSL 1.0.2 Appendix IV as "identifier of the item in the input data file (analogous to BibTeX entrykey)". (3) **`citation-label`** — a processor-generated output label (e.g. "Ferr78"), not a storage field. Our `citation_key` field maps to CSL `citation-key`. `citation_key` is REQUIRED, db-indexed, and unique enforced at application level (not a DB UNIQUE constraint) to support multi-library/multi-tenant deployments. On import, `citation-key` is preferred; `id` is used as a fallback if `citation-key` is absent; both absent → validation error. On export, the CSL `id` field is populated from `citation_key`.

From 001, clarification session 2026-04-08.

- Q: When importing a CSL JSON item whose citation key already exists, what should happen? → A: Always create a new record; if the citation key conflicts, automatically append a letter suffix to make it unique (e.g. Smith2009 → Smith2009b → Smith2009c). Overwriting existing data is explicitly not supported.

## Required fields and unknown item types

From 001, clarification session 2026-04-08.

- Q: Should the `type` field enforce the known CSL type list or allow any string? → A: Strictly enforce the known CSL type list; importing an item with an unrecognised type MUST raise a validation error and the item MUST NOT be stored.

- Q: What should the importer do when required CSL JSON fields are missing? → A: Raise a validation error immediately, report which field is missing, and reject the item. No auto-generation or partial storage. See Session 2026-04-09 for the full `citation-key` / `id` field semantics.

From 001, clarification session 2026-04-09 (analysis remediation).

- Q: Should US2 Acceptance Scenario 5 describe storage or rejection of unknown item types? → A: Rejection only — FR-015 is authoritative. US2 Scenario 5 was rewritten to match: an unknown `type` raises a `ValidationError` and the item is NOT stored.

## Unknown identifier types

From 001, clarification session 2026-04-08.

- Q: Should the `Identifier` model's type field enforce a fixed choices list or allow any string? → A: Fixed choices for well-known identifier types (DOI, ISBN, ISSN, PMID, URL, etc.); allow any string for custom/unknown types with a warning but no rejection.

From 001, clarification session 2026-04-09.

- Q: What mechanism should surface the warning when an unknown identifier type is encountered? → A: Django logging — emit `logger.warning(...)` via `logging.getLogger(__name__)`; no changes to importer return signature.

## Dates and the round trip

From 001, clarification session 2026-04-09.

- Q: Does the `Date` model need to handle CSL JSON date ranges (two date-parts arrays), or only single-date precision? → A: Range support required — `Date` stores both start and end date-parts (either may be partial/absent); normalizes to a structured datetime/date field when full precision allows; otherwise stores the raw date-parts array as a `JSONField` fallback.

- Q: Should round-trip tests cover all CSL JSON date forms, or a representative subset? → A: All forms must be supported and tested — year-only, year-month, full year-month-day, single-date range, and partial-range each require dedicated round-trip tests.

From 001, clarification session 2026-04-09 (analysis remediation).

- Q: Should round-trip tests cover all 45 CSL item types, not just 3? → A: Yes — SC-002 requires "all item types." T006 (choices completeness) and T013 (round-trip) were extended to cover all 45 types.

## Translation

From 001, clarification session 2026-04-09 (i18n).

- Q: Should importer/serializer validation error strings (defined inside function bodies) use eager `gettext` or lazy `gettext_lazy`? → A: Eager `gettext` (`from django.utils.translation import gettext as _`) for strings defined and raised inside function bodies, since the locale is already active at call time. `gettext_lazy` is reserved for strings evaluated at module/class import time (model `verbose_name`, field `help_text`, `choices` labels, etc.).

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it. 001's `data-model.md` (https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/data-model.md), whose "Date Import Logic", "Date Export Logic" and "CSL JSON Identifier Mapping" planned the conversion, is not carried over. Where it differs from the code it is named here.

### Citation keys

- **A key is stored as given, never suffixed** (001's research R5 and the clarifications under "Citation keys on import and export" above: "duplicates resolved by letter suffix (`Smith2009` → `Smith2009b`)"; FR-005, FR-007). `_citation_key` (`literature/converters.py`) takes `citation-key`, else `id`, and `from_csl_json` stores it unchanged. `_resolve_citation_key` and `_generate_dedup_suffix` are gone. Why: the suffix changed the key a person had written in their manuscript. "fix: store an imported citation key exactly as it was given" (401e7b0, https://github.com/FAIR-DM/django-literature/issues/69), recorded in `docs/adr/0023-citation-key-uniqueness-is-the-readers-concern.md`, which supersedes ADR 0001.
- **Export writes `id` only.** `to_csl_json` writes the citation key as `id`, as FR-007 decided, and writes no `citation-key`. The comment beside `"citation_key"` in `_DJANGO_TO_CSL` still says it is "exported as both".

### Dates

- **`raw` is neither parsed nor exported** (001's research R7: "Use `python-dateutil` for parsing CSL JSON `raw` date strings"; `data-model.md`'s import step 2, "Attempt parse with python-dateutil → `begin`", and export step 4, "If `raw` set and nothing else → emit raw"). python-dateutil is not a dependency. `_import_date_variable` stores `raw` as given and never reads a date from it. `to_csl_json` never writes it, so a date held only as `raw` is lost on export. That is the spec's US-5, not built.
- **An end date that cannot be read is dropped** (`data-model.md`'s import step 1c: "If parsing fails → store original in `raw_date_parts`"). Only a start that is not numbers keeps the array in `raw_date_parts`. An end that is not numbers leaves `end` empty and keeps nothing. Also the spec's US-5.
- **A date whose numbers name no date refuses the record.** `parse_date_parts` raises `ValidationError` for a month 13 rather than returning `None`. The change came with "Replace django-partial-date with django-partial-dates" (41e5f4b): "an impossible range end would have been dropped without a word".

### Identifiers

- **`call-number` is a scalar** (001's research R4: "plus `call-number` is stored as identifier type `call-number`"). It maps to `Item.call_number` like any other scalar.
- **Every string under `custom` becomes an identifier** (`data-model.md` planned only the export direction: "Unknown types are placed in the `custom` object"). `from_csl_json` stores each string value under `custom` whose key is not a known type as an `ItemIdentifier`, and logs the warning 001's clarification of 2026-04-09 decided, as well as keeping `custom` whole on the item. The RIS format nests its kept values under `custom["ris"]` to stay clear of it (`literature/importers/ris.py`).
- **A DOI and an ISSN are normalised before they are checked.** `normalize_doi` strips a resolver prefix and `normalize_issn` restores the hyphen, added in "Accept doi.org links, unhyphenated ISSNs and repeated names when converting CSL JSON" (efdc55a). The same change credits a name repeated in one role once.

### Names

- **An imported name is credited to a stored name of the same spelling.** 001 says nothing about it. `_import_name_variable` credits the earliest stored `Name` whose six text parts match, and creates a name only when none does. `tests/test_converters.py::TestFromCslJson::test_name_find_or_create` pins it, and ADR 0003 reads it as names being shared.

### What survives the trip

- **The processor variables are dropped** (001's research R1 counts them among the fields, and FR-008 required every field to survive). Since https://github.com/FAIR-DM/django-literature/pull/150, `from_csl_json` drops `citation-label`, `citation-number`, `first-reference-note-number`, `locator` and `year-suffix`, and `to_csl_json` never writes them (`docs/adr/0035-citation-processor-variables-are-not-stored.md`). Article IX's round-trip guarantee was narrowed to the variables that describe a reference.
- **A record refused partway stays partly stored.** 001's FR-007 required "reject the item without storing anything" for a missing `type` or key, and that holds because both are checked before anything is written. `docs/developer/importing.md` says more: "Each record is stored with its contributors, dates and identifiers in one transaction, so a record that fails stores nothing". `from_csl_json` opens no transaction, so a record refused at a name, a date or an identifier leaves its item behind, and `from_csl_json_list` leaves it while logging that it skipped the record. The file import is not affected, because the import runner wraps each entry in `transaction.atomic()` (`literature/importers/base.py`, FS-003).
