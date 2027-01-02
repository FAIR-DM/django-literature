# FS-001: Storing references

**Serves**: G1 (Store bibliographic references as a normalized relational model of CSL JSON 1.0.2), G7 (Validate known identifier types at the model layer)

A reference is an `Item`, a relational form of one CSL JSON 1.0.2 item. Each scalar CSL variable has its own column on the item, and its kind is one of the 45 CSL item types. Its contributors, dates and identifiers are related records. A contributor is a `Name`, shared and role-neutral, and is credited on an item in a role and at a position within that role through `ItemName`. A date is an `ItemDate` in one of the six CSL date slots, holding as much precision as the source gives and keeping what it cannot read. An identifier is an `ItemIdentifier` of any type. DOI, ISBN, ISSN, URL, PMID and PMCID are checked for their format whenever one is saved, and a check-digit slip in an ISBN or ISSN is reported apart from a value of the wrong shape. A developer stores references through the ordinary Django ORM, finds them by type, contributor, identifier or date, and reads the values a page usually shows (its address, DOI, DOI link, year, authors and editors) without a query per reference. A citation key is stored exactly as it is given and need not be unique. Converting a reference to and from CSL JSON is FS-002.

## User stories

### US-1 — A developer stores a reference of any CSL JSON item type — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** each of the 45 CSL JSON 1.0.2 item types, **When** an item of that type is created with a citation key and saved, **Then** it is read back with the same type and citation key.
2. **Given** an item created with any of its scalar fields filled (title, container title, publisher, volume, issue, page, language, abstract, keyword and the rest), **When** it is read back, **Then** every value is as it was written.
3. **Given** a value CSL JSON allows as a string or a number, such as a volume or `number-of-pages` written `xii + 340`, **When** it is stored, **Then** it is held as text.
4. **Given** an item whose type is not one of the 45, **When** it is validated with `full_clean()`, **Then** it is refused with a `ValidationError` on `type`.
5. **Given** an item with `categories` (a list of strings) and `custom` (any key-value object), **When** it is read back, **Then** both are as they were written.
6. **Given** several items, **When** they are read with no ordering stated, **Then** the most recently created comes first, and each carries when it was created and last changed.

### US-2 — A developer credits a reference's contributors in a role and an order — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an item and two names, **When** each is credited as an author, **Then** the item holds them as authors in the order they were credited.
2. **Given** an item with authors and an editor, **When** another author is credited, **Then** it takes the next position among the authors, and the editor's position is unchanged: positions are numbered from zero within each role.
3. **Given** a name, **When** it is credited on one item as author and as editor, **Then** both credits are stored. **When** it is credited twice in the same role on the same item, **Then** the second is refused.
4. **Given** an organisation, or a name to print exactly as written, **When** it is stored with only `literal`, **Then** it is stored without family or given parts.
5. **Given** a name with every CSL name part (family, given, both particles, suffix, literal and the three processor flags), **When** it is read back, **Then** every part is as written.
6. **Given** a name credited on several items, **When** one item is deleted, **Then** its credits go with it and the name stays, credited on the others.

### US-3 — A developer stores a reference's dates at the precision the source gives — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a date known to the year, the month or the day, **When** it is stored in a slot, **Then** it is read back at that precision and gains nothing it was not given.
2. **Given** a date that spans a period, **When** a start and an end are stored, each at its own precision, **Then** both are read back.
3. **Given** a date with an end and no start, or an end before its start, **When** it is saved, through `full_clean()` or a direct `save()`, **Then** it is refused with a `ValidationError`.
4. **Given** an item that already holds a date in one slot, **When** a second date is stored in the same slot, **Then** it is refused. A date in another slot is stored beside it.
5. **Given** a date the source gave only as text, a season, an approximate flag or date parts that could not be read, **When** it is stored, **Then** `literal`, `raw`, `season`, `circa` and `raw_date_parts` keep it as given.

### US-4 — A developer stores a reference's identifiers, of any type — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a well-formed DOI, ISBN, ISSN, PMID, PMCID or URL, **When** it is stored on an item, **Then** it is read back with its type and value.
2. **Given** an identifier of a type the package does not know, such as `arXiv`, **When** it is stored, **Then** it is kept as given, with no format check.
3. **Given** an item that already holds an identifier of one type, **When** a second of the same type is stored, **Then** it is refused: an item holds at most one identifier per type.
4. **Given** a type written in a different case from a known one, such as `doi`, **When** it is stored, **Then** it is treated as a type the package does not know, and its value is not checked.

### US-5 — A developer is refused a malformed identifier when it is saved — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a DOI, ISBN, ISSN, URL, PMID or PMCID whose value does not have its type's format, **When** it is saved, through `full_clean()`, `objects.create()` or an instance's `save()`, **Then** it is refused with a `ValidationError` whose message says what the format should be, and nothing is written.
2. **Given** an ISBN of ISBN-10's or ISBN-13's shape whose check digit does not match, **When** it is saved, **Then** it is refused with the code `invalid_isbn_checksum` and a message saying the check digit does not match. **Given** a value of neither shape, **Then** the code is `invalid_isbn` and the message gives an example.
3. **Given** an ISSN of the shape `NNNN-NNNX` whose check digit does not satisfy the standard's modulo-11 sum, **When** it is saved, **Then** it is refused with the code `invalid_issn_checksum`. **Given** a value not of that shape, **Then** the code is `invalid_issn`.
4. **Given** a PMCID written `PMC2728067` or `2728067`, **When** it is saved, **Then** it is accepted.
5. **Given** a stored identifier, **When** its value is changed to a malformed one and saved, **Then** the change is refused.
6. **Given** identifiers written with `bulk_create()`, **When** they are saved, **Then** no format check runs, as with every Django model's `bulk_create()`.

### US-6 — A developer stores a citation key exactly as it is given — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an item whose citation key another item already holds, **When** it is saved, **Then** it is stored under that key, unchanged, and nothing warns or refuses.
2. **Given** a citation key, **When** items are looked up by it, **Then** the lookup is indexed and may return more than one item.
3. **Given** a citation key longer than 255 characters, **When** the item is validated, **Then** it is refused.

### US-7 — A developer finds references by type, contributor, identifier or date — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** stored items of several types, **When** they are filtered by `type`, **Then** only items of that type are returned.
2. **Given** items crediting several names, **When** they are filtered through `item_names` by a name's parts and a role, **Then** only items crediting that name in that role are returned.
3. **Given** items with identifiers, **When** `ItemIdentifier` is looked up by type and value, **Then** the item holding it is reached.
4. **Given** items with dates, **When** they are filtered through `item_dates` by slot and by a bound on `begin`, **Then** only items with a date in that slot within the bound are returned.

### US-8 — A developer reads the values a page usually shows about a reference — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an item with a DOI identifier, **When** `doi` and `doi_url` are read, **Then** they are the DOI and its `https://doi.org/` address. **Given** an item with none, **Then** both are `None`.
2. **Given** an item with an issued date, **When** `year` is read, **Then** it is that date's year. **Given** no issued date, or one held only as text such as "in press", **Then** it is `None`.
3. **Given** an item with authors and editors, **When** `authors`, `editors` or `names_in_role(role)` is read, **Then** each is the names in that role in their stored order, and an empty list for a role nobody holds.
4. **Given** a list of items loaded with their identifiers, dates and credits prefetched, **When** these values are read for every item, **Then** no further query is made.
5. **Given** a project that mounts the web interface's URLs, **When** `get_absolute_url()` is called, **Then** it is the reference's own page, addressed by primary key. Without those URLs it raises `NoReverseMatch`.

### US-9 — A developer is refused a contributor who has no name — **delivered**

Delivered in https://github.com/FAIR-DM/django-literature/pull/286

Issue: https://github.com/FAIR-DM/django-literature/issues/248

**Acceptance scenarios**

1. **Given** a name with no family, given or literal part, **When** it is validated or saved, **Then** it is refused with a `ValidationError` saying a contributor needs a name, and nothing is written.
2. **Given** a name with any one of family, given or literal, **When** it is saved, **Then** it is stored.

## Behaviour

### The item

- `Item` (`literature/models.py`) has a `BigAutoField` primary key (`LiteratureConfig.default_auto_field`), a required `citation_key` (`CharField(255)`, `db_index=True`, not unique) and a required `type` (`CharField(30)`, `choices=ItemType.choices`, indexed). Every other scalar CSL variable is its own column: titles, publisher and place, event, numbering (`volume`, `issue`, `page`, `page_first`, `number`, `number_of_pages`, `number_of_volumes`, `edition`, `version`, `chapter_number`, `collection_number`, `section`, `part`, `supplement`, `printing`), archive fields, `language`, `journal_abbreviation`, `keyword` and the rest. All are blank by default.
- CSL variables that accept a string or a number are `CharField`s, so a value such as `xii + 340` is kept. `abstract`, `note`, `annote`, `references` and `keyword` are `TextField`s. `categories` and `custom` are `JSONField`s and the only JSON columns on the item.
- `title`, `container_title`, `publisher`, `citation_key` and `type` are indexed. `created` and `modified` are set automatically, and `Meta.ordering` is `-created`. `__str__` is the title cut to 80 characters with an ellipsis, or the citation key when there is no title.
- The five variables a citation processor assigns (`citation-label`, `citation-number`, `first-reference-note-number`, `locator`, `year-suffix`) have no column (ADR 0035, migration `0004_remove_citation_processor_variables`).
- `ItemType` (`literature/choices.py`) holds the 45 CSL JSON 1.0.2 types. Four keep the underscores the schema gives them (`legal_case`, `motion_picture`, `musical_score`, `personal_communication`), and the rest use hyphens. `type` is checked against them by `full_clean()`. A direct `save()` does not run that check.
- Every scalar field is storable on every item type. Which fields a form leads with for a type is presentation, decided by the web interface's field groups (ADR 0020, 0021; FS-012).

### Contributors

- `Name` holds the CSL name parts: `family`, `given`, `dropping_particle`, `non_dropping_particle`, `suffix`, `literal`, and the processor flags `comma_suffix`, `static_ordering` and `parse_names`. It carries no role and no position, may be a person or an organisation, and is shared by every item and role that credits it (ADR 0003). It is indexed on `(family, given)`. `__str__` is "family, given", else the literal, else `Name #<pk>`. `Name.clean()` refuses a name with no `family`, `given` or `literal`, a part of only spaces counting as empty, with a `ValidationError` saying a contributor needs a name. `Name.save()` calls `clean()`, so a direct `save()` or `objects.create()` cannot skip the rule, and `bulk_create()` still can. A `Name` stored before the rule can hold no part, and keeps showing as `Name #<pk>`.
- Two `Name` records with identical parts are separate records, and nothing in the model joins them (ADR 0017). How a CSL JSON import finds a name to credit is FS-002's. The editor makes a new record for every contributor added on its page (FS-012).
- `ItemName` links an item to a name in a `role` (`NameRole`, 26 CSL name variables) at an `order` that is not editable. `ItemName.save()` gives a new row the next position in its own `(item, role)` sequence, `max(order) + 1`, starting at zero, unless an order is passed. Deleting a credit leaves a gap, which ordering ignores (ADR 0005). It is unique on `(item, role, name)` (`unique_name_per_role_per_item`) and indexed on `(item, role, order)` and `(name, role)`. `Meta.ordering` is `item, role, order`.
- Deleting an item or a name deletes its credits. Deleting an item never deletes a name.

### Dates

- `ItemDate` holds one date in one `date_type` slot (`DateType`: `accessed`, `available-date`, `event-date`, `issued`, `original-date`, `submitted`), at most one per slot on an item (`unique_date_type_per_item`, ADR 0004).
- `begin` and `end` are django-partial-dates `PartialDateField`s, stored as `YYYY`, `YYYY-MM` or `YYYY-MM-DD` text, so each keeps its own precision (migration `0005_convert_itemdate_partial_dates`). `begin` is a single date or a span's start, and `end` is a span's end. Both are indexed.
- `ItemDate.clean()` refuses an `end` with no `begin`, and an `end` that starts before its `begin`. It accepts an end equal to the start and a span of mixed precision, and compares values still held as text. `ItemDate.save()` calls `clean()`, so a direct `save()` or `objects.create()` cannot skip the rule.
- `season`, `circa`, `literal`, `raw` and `raw_date_parts` keep what the source gave beyond a readable date, so no source date is lost when it is stored. `__str__` is "slot: begin", else "slot: literal", else the slot.

### Identifiers

- `ItemIdentifier` holds a `type` (`CharField(50)`, no `choices`) and a `value` (`CharField(500)`). Any type string is stored. `IdentifierType` lists the six known types (DOI, ISBN, ISSN, PMID, PMCID, URL) for lookup, documentation and validation only (ADR 0002). It is unique on `(item, type)` (`unique_identifier_type_per_item`), so an item cannot hold an ISBN-10 and an ISBN-13 at once. It is indexed on `(item, type)`, `(type, value)` and `value`.
- `ItemIdentifier.clean()` and `ItemIdentifier.save()` both call `validate_identifier(type, value)` (`literature/validators.py`). It looks the type up, case-sensitively, among the six known types and runs that type's validator. A type it does not find has no validator, so `doi` is stored unchecked.
- The validators: `validate_doi` (`^10\.[0-9]{4,}/\S+$`, code `invalid_doi`), `validate_isbn` (hyphens and spaces ignored; ISBN-10 or ISBN-13 shape, then check digit; codes `invalid_isbn_checksum` and `invalid_isbn`), `validate_issn` (`NNNN-NNNX`, then the modulo-11 check; codes `invalid_issn_checksum` and `invalid_issn`), `validate_url` (Django's `URLValidator` with `http`, `https` and `ftp`; code `invalid_url`), `validate_pmid` (digits 0–9 only; `invalid_pmid`), `validate_pmcid` (`PMC` and digits, or digits; `invalid_pmcid`). Each raises one translatable message and carries the value in `params`.
- `normalize_doi` strips a `https://doi.org/`, `http://dx.doi.org/` or `doi:` prefix, and `normalize_issn` restores the hyphen of an eight-character ISSN. Neither is called by the model. The CSL JSON import (FS-002) calls both before saving; the editor (FS-012) and the identifier lookup (FS-013) call `normalize_doi` only. `IDENTIFIER_PATTERNS` gives the DOI, PMID and PMCID patterns to a page that checks a value as it is typed (FS-012). They are written with `[0-9]` rather than `\d`, so Python and a browser agree.
- `bulk_create()` runs no validation. The reference documentation says to call `full_clean()` when building identifiers in bulk.

### Citation keys

- A citation key is stored exactly as given. Nothing in the package warns about a key another item holds, refuses it or rewrites it (ADR 0023, superseding ADR 0001). A key is a handle for a person's manuscript, so keeping keys distinct is the reader's business. A reference's own page is addressed by primary key for that reason (ADR 0015; FS-009).

### Reading what a page shows

- `Item.doi` is the value of the item's DOI identifier, and `Item.doi_url` is `literature.utils.doi_url` of it (FS-002). `Item.year` is the year of the issued date's `begin`. `Item.names_in_role(role)`, `Item.authors` and `Item.editors` give names in stored order. Each reads `item_identifiers.all()`, `item_dates.all()` or `item_names.all()`, so a queryset prefetching those relations answers it with no query per item.
- `Item.get_absolute_url()` reverses `literature:item-detail` with the primary key. It resolves only where the web interface's URLs are mounted (FS-006).

### Translation

- Every model's `verbose_name` and `verbose_name_plural`, every field's `verbose_name` and `help_text`, the descriptive labels of `ItemType`, `NameRole` and `DateType`, and every validator message use `gettext_lazy`. The acronym labels of `IdentifierType` are not wrapped, as language-invariant. Each `Item` field's `help_text` names the CSL JSON variable it holds.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **A relational model of CSL JSON, named as CSL names things.** Scalar variables are columns, and names, dates and identifiers are related models. A JSON blob is used only for `custom` and `categories`.
- **The item type is a closed list, and identifier types are open.** A type outside CSL's 45 is refused. An identifier type the package does not know is kept without a check, so nothing a source carries is lost (ADR 0002).
- **A name is role-neutral and shared, and role and position belong to the credit** (ADR 0003). The model never decides that two identical names are one person (ADR 0017).
- **Contributor order is numbered per `(item, role)` in `ItemName.save()`**, with no ordering library (ADR 0005).
- **One date per slot, at the precision given, with fallbacks for what cannot be read** (ADR 0004). One identifier per type per item. Widening either is a feature, not a fix.
- **A citation key is stored as given and need not be unique** (ADR 0023).
- **Known identifiers are checked at the model layer on every save**, so every write path applies the same rules (G7). A check-digit slip is reported apart from a wrong shape, for ISBN and ISSN alike.
- **The variables a citation processor assigns are not stored** (ADR 0035).

## Out of scope

- Converting a reference to and from CSL JSON, the round trip, and the date and DOI helpers in `literature/utils.py`: FS-002.
- Importing a bibliography file, and finding what the catalogue already holds (`literature/duplicates.py`): FS-003 to FS-005.
- Installing the store without the web interface: FS-006.
- The editor, its form for contributors, dates and identifiers, its messages for a second identifier of one type and for a span, matching a typed identifier type to a known one regardless of case, and which fields a type leads with: FS-012.
- Upgrading from the earlier `LiteratureItem` schema: FS-016.
- The documentation site, the generated API pages and docstring coverage: FS-017. The shipped translation catalogue and the test fixtures and factories: FS-018.
- Joining two records that name the same person (https://github.com/FAIR-DM/django-literature/issues/112). More than one identifier of a type, or more than one date in a slot, on one item. An author identifier such as ORCID, which CSL JSON does not carry.

## Code

- `literature/models.py` (`Item` with `doi`, `doi_url`, `year`, `names_in_role`, `authors`, `editors`, `get_absolute_url`; `Name`; `ItemName` with `save`; `ItemDate` with `clean`, `save`; `ItemIdentifier` with `clean`, `save`; constraints `unique_name_per_role_per_item`, `unique_date_type_per_item`, `unique_identifier_type_per_item`)
- `literature/choices.py` (`ItemType`, `NameRole`, `DateType`, `IdentifierType`)
- `literature/validators.py` (`validate_identifier`, `validate_doi`, `validate_isbn`, `validate_issn`, `validate_url`, `validate_pmid`, `validate_pmcid`, `normalize_doi`, `normalize_issn`, `IDENTIFIER_PATTERNS`)
- `literature/migrations/0001_initial.py`, `0002_alter_itemname_order.py`, `0003_alter_item_citation_key.py`, `0004_remove_citation_processor_variables.py`, `0005_convert_itemdate_partial_dates.py`
- Docs: `docs/developer/references.md`, `docs/reference/data-model.md`, `docs/reference/api/models.md`, `docs/reference/api/choices.md`, `docs/reference/api/validators.md`, `CONTEXT.md` (Item, citation key, Name, ItemName, ItemDate, ItemIdentifier, Identifier validation), and `docs/adr/0001-citation-key-unique-per-import-batch.md`, `0002-open-identifier-types.md`, `0003-names-are-role-neutral-and-shared.md`, `0004-one-date-per-slot-partial-dates.md`, `0005-contributor-ordering-scoped-in-model.md`, `0017-identical-stored-names-are-not-merged.md`, `0020-the-item-type-field-mapping-is-ours.md`, `0023-citation-key-uniqueness-is-the-readers-concern.md`, `0035-citation-processor-variables-are-not-stored.md`
