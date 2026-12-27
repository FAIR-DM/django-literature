# FS-001 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/spec.md (its Clarifications, from all four sessions, except the 2026-04-08 question on missing required fields and the analysis remediation's first question, which are FS-002's alone; its scope note; the correction note under FR-020; the superseded note in its `ItemName` key entity. The questions on citation keys, date ranges, round-trip tests, item types, unknown identifier types and the eager-`gettext` rule are also FS-002's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/data-model.md (quoted only in "Where the code differs", where it no longer matches the code; what it settled is folded into the spec's Behaviour and the file is not carried over)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/012-reference-contributors-dates/spec.md (from its Clarifications, the intake session's fourth question and the clarification scan's last question; the refinement of 2026-08-25; the assumption on the identifier message change. All are also FS-012's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/012-reference-contributors-dates/decisions.md (D7 and D11; both also FS-012's)

Each section below keeps the D-, FR-, SC-, US- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 001 (the CSL JSON data model and its conversion) and 012 (editing a reference's contributors, dates and identifiers). A T-number names a task in that old specification's task list, its `tasks.md`. An R-number refers to that old specification's research, in [research.md](research.md). "Principle I", "Principle VII" and "Constitution v2.1.1" name `CONSTITUTION.md` as it was when 001 was written; translation is now its Article VIII. 001 had no `decisions.md`: its decisions are the questions and answers of its clarification sessions, kept below under their topics with the session each came from. `#118` is this repository's issue https://github.com/FAIR-DM/django-literature/issues/118. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## How the data is stored

From 001, clarification session 2026-04-08.

- Q: How should CSL JSON fields be stored — flat table, JSON overflow, or normalized relational models? → A: Separate `Name` model for name-variables (linked via `NameThrough` with a role type field); separate `Date` model for date-variables (linked via `DateThrough` with a slot name field); separate `Identifier` model for identifiers (DOI, ISBN, ISSN, etc.); scalar/string/number CSL fields remain as columns on `Item`.

From 001, clarification session 2026-04-09.

- Q: Does the `Date` model need to handle CSL JSON date ranges (two date-parts arrays), or only single-date precision? → A: Range support required — `Date` stores both start and end date-parts (either may be partial/absent); normalizes to a structured datetime/date field when full precision allows; otherwise stores the raw date-parts array as a `JSONField` fallback.

## Contributor order

From 001, its key entity `ItemName`.

- **ItemName**: Through-model linking `Item` to `Name`. Records the CSL name-variable role (`NameRole` choices) and position order within that role on that item. ~~Extends `django-ordered-model`'s `OrderedModel` with `order_with_respect_to = ("item", "role")`.~~ **[Superseded by ADR-0005, 2026-07-24]** The `(item, role)` ordering intent stands, but the mechanism changed: `django-ordered-model` cannot scope by the non-FK `role` field, so ordering is now assigned in `ItemName.save()` on a plain `PositiveIntegerField`.

## Item types

From 001, clarification session 2026-04-08.

- Q: Should the `type` field enforce the known CSL type list or allow any string? → A: Strictly enforce the known CSL type list; importing an item with an unrecognised type MUST raise a validation error and the item MUST NOT be stored.

From 001, clarification session 2026-04-09 (analysis remediation).

- Q: Should round-trip tests cover all 45 CSL item types, not just 3? → A: Yes — SC-002 requires "all item types." T006 (choices completeness) and T013 (round-trip) were extended to cover all 45 types.

## Citation keys

From 001, clarification session 2026-04-09.

- Q: What is the correct role of the CSL JSON `id`, `citation-key`, and `citation-label` fields, and how should `citation_key` be modelled? → A: Research against the CSL 1.0.2 specification and schema confirmed three distinct fields: (1) **`id`** — a processor-internal session-scoped lookup key, required by the CSL JSON schema for citeproc to call `retrieveItem()`; carries no inherent bibliographic meaning. (2) **`citation-key`** — the BibTeX entrykey-style reference handle used in `\cite{...}` / `[@key]` in-document syntax; defined in CSL 1.0.2 Appendix IV as "identifier of the item in the input data file (analogous to BibTeX entrykey)". (3) **`citation-label`** — a processor-generated output label (e.g. "Ferr78"), not a storage field. Our `citation_key` field maps to CSL `citation-key`. `citation_key` is REQUIRED, db-indexed, and unique enforced at application level (not a DB UNIQUE constraint) to support multi-library/multi-tenant deployments. On import, `citation-key` is preferred; `id` is used as a fallback if `citation-key` is absent; both absent → validation error. On export, the CSL `id` field is populated from `citation_key`.

From 001, clarification session 2026-04-08.

- Q: When importing a CSL JSON item whose citation key already exists, what should happen? → A: Always create a new record; if the citation key conflicts, automatically append a letter suffix to make it unique (e.g. Smith2009 → Smith2009b → Smith2009c). Overwriting existing data is explicitly not supported.

## Identifier types and their validation

From 001, clarification session 2026-04-08.

- Q: Should the `Identifier` model's type field enforce a fixed choices list or allow any string? → A: Fixed choices for well-known identifier types (DOI, ISBN, ISSN, PMID, URL, etc.); allow any string for custom/unknown types with a warning but no rejection.

From 001, clarification session 2026-04-09.

- Q: What mechanism should surface the warning when an unknown identifier type is encountered? → A: Django logging — emit `logger.warning(...)` via `logging.getLogger(__name__)`; no changes to importer return signature.

From 001, clarification session 2026-04-09 (analysis remediation).

- Q: Should identifier value format validation be in scope for this feature? → A: Yes — Constitution Principle I mandates that invalid identifiers MUST NOT be silently stored. FR-020 was added explicitly covering DOI, ISBN, ISSN, URL, PMID, PMCID format validators at the model layer (Django validators on `ItemIdentifier.value`). SC-006 tracks the measurable outcome.

From 001, the correction note under FR-020.

*Corrected 2026-08-03.* This requirement previously specified Django validators attached to the `ItemIdentifier.value` field, and required PMCID values to be numeric. Neither could hold. A field validator receives only the value, so it cannot dispatch on the sibling `type` field, and attaching one to `value` would apply the same rule to every identifier type. The numeric-only PMCID rule also contradicted the canonical NCBI form (`PMC2728067`), which the package's own model tests already stored.

From 012, the intake session's fourth question.

- Q: How far does "an identifier that gets rejected should say what is wrong with it" go? → A: As far as there is something to say. ISBN and ISSN carry a check digit, so a value of the right shape with one character mistyped can be told apart from a value of the wrong shape, and that is the commonest real error — a transcription slip, and the case where being shown a well-formed example helps least. DOI, URL, PMID and PMCID carry no check digit and have nothing further to diagnose, so their messages stay as they are. Nothing about what is accepted or rejected changes.

From 012, the clarification scan's last question.

- Q: Does this feature change what the identifier validators accept? → A: No. It changes only what a rejection says. A value accepted today is accepted afterwards and a value rejected today is rejected afterwards, with the ISBN and ISSN messages distinguishing two failures that currently share one message.

From 012, the refinement under its clarifications.

**Refined 2026-08-25 — the check-digit distinction covers ISBN alone.**

The intake session settled that ISBN and ISSN would both distinguish a mistyped character from a
wrong shape, on the understanding that both carry a check digit. They do, in the standards. The
package does not act on the ISSN one: `validate_issn` matches `^\d{4}-\d{3}[\dX]$` and stops, so
the check character is recognised as a character and never verified. An ISSN of the right shape
with a wrong check digit is accepted today.

Distinguishing that case therefore means computing the check digit, which turns values the
catalogue currently accepts into rejections — the one thing FR-029 and SC-005 forbid. The test
suite makes it concrete: `0000-000X` sits in the accepted list and is not a valid ISSN by the
standard's own arithmetic. Reordering the RIS importer's `SN` routing is a second consequence,
since it uses this validator as a shape discriminator.

So ISBN keeps the distinction and ISSN does not, and the gap it exposes is filed separately as
**#118** — verifying the ISSN check digit is a change to what the catalogue accepts and deserves
its own decision rather than arriving inside a feature about form messages.

From 012, its assumptions.

- **The identifier message change is diagnosis only, and covers ISBN.** Nothing about which values pass becomes looser or stricter. The existing validator tests are the guard on that, and they are expected to pass unchanged — which is exactly why ISSN is excluded, since verifying its check digit would move values out of the accepted set. That gap is #118.

From 012.

### D7 — How far the identifier diagnosis goes

**Settled at intake, with the depth delegated.** Every rejection currently returns one message per
kind, giving the shape and an example. The case that is not served is a value of the right shape
with one character mistyped, which fails on a check digit and is the commonest real error — a
transcription slip. It is also the case where an example helps least, because the person's value
already looks like the example.

ISBN and ISSN carry check digits, so those two can distinguish a wrong shape from a wrong
character. DOI, URL, PMID and PMCID carry none, and inventing further diagnosis for them would mean
guessing at what the person meant. Their messages stay as they are (FR-028).

Two bounds on the change, both load-bearing:

- **It is diagnosis only.** No value that passes today fails afterwards and no value that fails
  today passes. The existing validator tests are the guard, and they are expected to pass untouched
  (FR-029, SC-005).
- **It stays at the model layer.** The validators are core, and a project that never installs the
  front end should get the same diagnosis. This is the one part of the feature that is not
  front-end work (FR-037), and it is why the spec cites G7 alongside G4.

**ADR:** none — scopes one set of messages. The durable half, that this is diagnosis only and stays at the model layer, is stated as FR-028 and FR-029 and guarded by the validator tests.

### D11 — The check-digit distinction covers ISBN alone

**Taken at planning, and it narrows what the approved specification said.** The intake session
settled that ISBN and ISSN would both tell a mistyped character from a wrong shape, on the
understanding that both are check-digit types. They are, in the standards. This package acts on only
one of them: `validate_issn` matches a shape and stops, so an ISSN of the right shape with a wrong
check digit is accepted today.

Distinguishing that case means computing the check digit, which turns accepted values into
rejections. FR-029 and SC-005 forbid exactly that, and the suite makes it concrete — `0000-000X` sits
in the accepted-value list and is not a valid ISSN by the standard's arithmetic. A second consumer
would move too: the RIS importer routes an `SN` tag by which of the two validators does not raise.

ISBN separates cleanly and no value moves, so ISBN keeps the distinction. The ISSN gap is real and is
filed as #118, where a change to what the catalogue accepts can be decided on its own terms rather
than arriving inside a feature about form messages.

**ADR:** none — a scope narrowing whose gap is filed as #118. The reasoning belongs with that issue, where a change to what the catalogue accepts can be judged on its own terms.

## Translation

From 001, clarification session 2026-04-09 (i18n).

- Q: Should `locale/` directory bootstrapping (creating the `en` `.po` catalog and ensuring `makemessages` runs cleanly) be included in this feature's scope? → A: Yes — include `locale/` setup in this feature. Create `literature/locale/en/LC_MESSAGES/`, run `makemessages` to generate the initial `django.po` stub, and commit it alongside this feature's Python i18n changes. This satisfies Principle VII's requirement that the package ships a `locale/` directory from the first i18n-compliant feature onward.
- Q: Should the test suite include an i18n integration test that activates a non-English locale and asserts translated strings are returned? → A: No — testing Django's translation machinery is not required; Django and upstream packages cover that behaviour. The i18n requirement is strictly a code-authoring discipline: all user-facing strings MUST use `gettext` or `gettext_lazy` wrappers. Correct wrapper usage is enforced via code review and `makemessages` clean runs, not runtime locale-activation tests.
- Q: Should importer/serializer validation error strings (defined inside function bodies) use eager `gettext` or lazy `gettext_lazy`? → A: Eager `gettext` (`from django.utils.translation import gettext as _`) for strings defined and raised inside function bodies, since the locale is already active at call time. `gettext_lazy` is reserved for strings evaluated at module/class import time (model `verbose_name`, field `help_text`, `choices` labels, etc.).
- Q: Should `choices` labels for identifier types (DOI, ISBN, ISSN, etc.) be wrapped with `gettext_lazy` even though they are language-invariant acronyms? → A: No — pure acronym labels (all-caps strings like `"DOI"`, `"ISBN"`, `"ISSN"`, `"URL"`) are exempt from `gettext_lazy` wrapping, as they do not vary across languages. Mixed or descriptive labels (e.g., `"Call Number"`, `"PubMed ID"`) MUST still be wrapped.
- Q: Should the constitution's Principle VII Testing sub-section (which mandates a locale-activation integration test) be amended to match the project-level decision that runtime i18n testing is not required? → A: Yes — amend constitution to v2.1.1 (PATCH). Replace the locale-activation integration test requirement with a `makemessages` clean-run CI gate and code-review enforcement. The spec clarification is the correct stance; the constitution must stay consistent.

## Scope when the spec was written

From 001, its scope note.

> **Scope note**: The admin interface originally described in the input has been removed from this feature. A dedicated CRUD/admin interface will be addressed in a subsequent spec once the normalized data model is fully established.

From 001, clarification session 2026-04-09.

- Q: Should the Django admin interface be included in this feature's scope? → A: No — admin is removed from this spec entirely. The normalized data model makes a basic admin non-trivial; a dedicated CRUD/admin interface will be specified separately in a later feature.

## Tests

From 001, clarification session 2026-04-09.

- Q: Should round-trip tests cover all CSL JSON date forms, or a representative subset? → A: All forms must be supported and tested — year-only, year-month, full year-month-day, single-date range, and partial-range each require dedicated round-trip tests.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it. 001's `data-model.md` (https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/data-model.md) is not carried over. What it settled is in the spec's Behaviour, and where it differs from the code it is named here.

### Contributor order

- **No ordering library** (001's research R3 and R9, the `ItemName` key entity above, and `data-model.md`'s "Extends `ordered_model.models.OrderedModel`" and `order_with_respect_to`). `ItemName` extends `django.db.models.Model`, and `ItemName.save()` (`literature/models.py`) gives a new row `max(order) + 1` within its own `(item, role)`, from zero. `order` is not editable. Why: `django-ordered-model` accepts only foreign keys in `order_with_respect_to`, so it could only number contributors across the whole item, and its `default=0` saved every row at zero. It was removed in "fix(models): scope contributor ordering per (item, role); drop django-ordered-model" (3c7255f, migration `0002_alter_itemname_order`), recorded in `docs/adr/0005-contributor-ordering-scoped-in-model.md`. ADR 0003's decision, which still names `django-ordered-model` for the ordered position, predates that.

### Dates

- **django-partial-dates, stored as text** (001's research R2 and R8: "`django-partial-date` (ktowen/django_partial_date)", "Database representation: `DateTimeField` internally, with seconds used to encode precision level"). `ItemDate.begin` and `ItemDate.end` are `partial_dates.PartialDateField`s from django-partial-dates, stored as `YYYY`, `YYYY-MM` or `YYYY-MM-DD` text. Why: "django-partial-date has had no release since January 2022". "Replace django-partial-date with django-partial-dates" (41e5f4b) changed the fields, and migration `0005_convert_itemdate_partial_dates` converted the stored timestamps in place, keeping each date's precision.
- **The span rule is enforced on every save** (`data-model.md`: "`end` must not be set when `begin` is null"). `ItemDate.clean()` refuses an end with no start and an end before its start, and `ItemDate.save()` calls it, so `objects.create()` cannot skip it. The second half was added with the editor (012's FR-016, FS-012).
- **No warning for a date holding nothing** (`data-model.md`: "At least one of `begin`, `literal`, or `raw` should be set (soft validation — warn, don't reject)"). The model neither warns nor refuses.

### Citation keys

- **A key is stored as given and need not be unique** (001's research R5, "Uniqueness enforced at application level" and "duplicates resolved by letter suffix"; the clarifications of 2026-04-08 and 2026-04-09 under "Citation keys" above; FR-005). `Item.citation_key` is indexed and not unique, its help text says "Need not be unique", and nothing in the package checks it. Why: storing `smith2020` under another key meant the key a person had written in their manuscript was no longer the key on the record. "fix: store an imported citation key exactly as it was given" (401e7b0, https://github.com/FAIR-DM/django-literature/issues/69) removed the suffix, and `docs/adr/0023-citation-key-uniqueness-is-the-readers-concern.md` supersedes ADR 0001.

### The fields an item holds

- **The five variables a citation processor assigns have no column** (001's research R1 lists `citation-label`, `citation-number`, `first-reference-note-number`, `locator` and `year-suffix` among the item's fields, and `data-model.md` counted them among its scalars). Removed by https://github.com/FAIR-DM/django-literature/pull/150 (migration `0004_remove_citation_processor_variables`), recorded in `docs/adr/0035-citation-processor-variables-are-not-stored.md`: they describe one citation in one document, not a reference.
- **`call-number` is a column, not an identifier** (001's research R4: "`call-number` is stored as identifier type `call-number`"). `Item.call_number` holds it, and the CSL JSON import maps `call-number` to it (FS-002). It is not one of `IdentifierType`'s six.
- **Smaller differences from `data-model.md`.** `Name` has no `Meta.ordering` (it planned `family, given`). `ItemName.role` is `CharField(30)` (it planned 25). Every model's primary key is a `BigAutoField`, from `LiteratureConfig.default_auto_field`. `data-model.md`'s rule that a name needs a family, given or literal part is not enforced. That is the spec's US-9.

### Identifier validation

- **One dispatcher called from `clean()` and `save()`, not field validators** (001's analysis-remediation answer: "Django validators on `ItemIdentifier.value`"). The correction note under FR-020, above, gives why. `ItemIdentifier.clean()` and `ItemIdentifier.save()` call `validate_identifier` (`literature/validators.py`). The `save()` half came in "fix(models): validate identifier format on save, not only full_clean" (06d299d), because a direct `objects.create()` stored an unchecked value.
- **The ISSN check digit is verified** (012's refinement of 2026-08-25, FR-028, D11, research R7 and its assumption: "`validate_issn` is one regex … and stops", "`0000-000X` sits in the accepted-value test list"). `_issn_valid` computes the modulo-11 check after the shape matches, and `validate_issn` raises `invalid_issn_checksum` for a wrong check digit and `invalid_issn` for a wrong shape, the same distinction ISBN makes. `0000-000X` is no longer in the accepted list. Why: https://github.com/FAIR-DM/django-literature/issues/118, "The ISSN check digit is never verified", decided on its own terms as D11 asked, and fixed by https://github.com/FAIR-DM/django-literature/pull/124. This changed which values are accepted, after 012 was built.
- **Messages and codes are now asserted** (012's research R7: "No test in the repository asserts on message text or on a `ValidationError` code"). `TestISBNChecksumDistinction` and `TestISSNChecksumDistinction` (`tests/test_validators.py`) assert the two codes of each.
- **A form now edits identifiers** (012's research R7: "There is no form editing identifiers today, so the only current surface is the import report"). The editor shows each message beside its row, and it matches a typed type to a known one regardless of case (FS-012). The model's lookup is still case-sensitive.
- **The input normalisers** `normalize_doi` and `normalize_issn` were added after 012, in "Accept doi.org links, unhyphenated ISSNs and repeated names when converting CSL JSON" (efdc55a). The model never calls them.

### Translation

- **One message raised inside a function uses `gettext_lazy`** (001's i18n answer: eager `gettext` "for strings defined and raised inside function bodies"). `parse_date_parts` (`literature/utils.py`) wraps its "is not a valid date" message with `gettext_lazy`. The converters use eager `gettext` as decided. The validators build their messages inside function bodies with `gettext_lazy`, which FR-018 listed with the import-time strings.
- **No `makemessages` check runs on a change** (001's i18n answer amending the constitution: "Replace the locale-activation integration test requirement with a `makemessages` clean-run CI gate"; Article VIII). No workflow in `.github/workflows/` runs `makemessages`. The shipped catalogue `literature/locale/en/LC_MESSAGES/django.po` exists. Both are FS-018's.

### Scope

- **The admin interface was built and removed** (001's scope note: "A dedicated CRUD/admin interface will be addressed in a subsequent spec"). It was built after 001, then removed from the core on 2026-07-24. No admin ships (FS-006), and a reference is added and edited on the web interface's editor (FS-012).
