# Data model

The data model is a direct relational translation of the
[CSL JSON 1.0.2 specification](https://github.com/citation-style-language/schema).

## Entity overview

```
Item ──< ItemName >── Name
  │
  ├──< ItemDate
  │
  └──< ItemIdentifier
```

| Model | CSL JSON equivalent | Purpose |
|---|---|---|
| {class}`~literature.models.Item` | Top-level item object | Scalar metadata fields (title, abstract, volume, etc.) |
| {class}`~literature.models.Name` | Name-variable object | A person or organization (family, given, literal) |
| {class}`~literature.models.ItemName` | Name-variable array entry | Associates a `Name` with an `Item` for a specific CSL role, with ordering |
| {class}`~literature.models.ItemDate` | Date-variable object | A structured date or date range for a specific CSL date slot |
| {class}`~literature.models.ItemIdentifier` | Top-level string identifier fields | A typed identifier (DOI, ISBN, ISSN, URL, PMID, PMCID) |

---

## `Item` — Bibliographic entry

**Table**: `literature_item` | **CSL JSON**: top-level item object

The `Item` model stores all scalar CSL JSON fields — strings, numbers, and booleans — as
database columns. Name variables (author, editor, etc.) are stored separately in `ItemName`.
Date variables are stored in `ItemDate`. Identifiers are stored in `ItemIdentifier`.

### Key fields

| Django field | CSL JSON field | Notes |
|---|---|---|
| `citation_key` | `citation-key` | Required; not unique; used as CSL `id` on export |
| `type` | `type` | Required; one of the 45 known {class}`~literature.choices.ItemType` values |
| `title` | `title` | |
| `container_title` | `container-title` | Journal, book series, etc. |
| `publisher` | `publisher` | |
| `volume`, `issue`, `page` | `volume`, `issue`, `page` | Number-like fields stored as strings per CSL JSON spec |
| `abstract` | `abstract` | TextField |
| `categories` | `categories` | JSONField — list of category strings |
| `custom` | `custom` | JSONField — arbitrary extra fields |

Five CSL JSON variables are not stored: `citation-label`, `citation-number`,
`first-reference-note-number`, `locator` and `year-suffix`. A citation processor assigns them for
one citation in one document, so they describe no reference. An import drops them, and an export
never writes them ([ADR 0035](../adr/0035-citation-processor-variables-are-not-stored.md)).

Every other scalar CSL JSON field is represented. See the
[full field listing](api/index.md) in the API reference.

### Citation key uniqueness

`citation_key` is **not** declared with `unique=True`, and nothing in the package keeps keys
distinct, so two references may carry the same key. See
[Why citation keys may repeat](../developer/references.md#why-citation-keys-may-repeat).

---

## `Name` — Person or organization

**Table**: `literature_name` | **CSL JSON**: name-variable object

A `Name` stores one person or organization. The same `Name` record can be linked to
many items in different roles.

| Django field | CSL JSON field | Notes |
|---|---|---|
| `family` | `family` | Family/surname |
| `given` | `given` | Given/first name |
| `literal` | `literal` | Full name as a single string (no family/given split) |
| `dropping_particle` | `dropping-particle` | e.g. "van" in Dutch names |
| `non_dropping_particle` | `non-dropping-particle` | |
| `suffix` | `suffix` | e.g. "Jr.", "III" |
| `comma_suffix` | `comma-suffix` | Place suffix after comma |
| `static_ordering` | `static-ordering` | Use western vs. eastern ordering |
| `parse_names` | `parse-names` | Instruct processor to parse name string |

:::{note}
A `Name` with only `literal` set (no `family`/`given`) represents an organization or
any contributor whose name cannot be split into structured parts. These are handled
correctly on both import and export.
:::

A `Name` needs at least one of `family`, `given` or `literal`. `full_clean()` and `save()`
both raise a `ValidationError` ("A contributor needs a name.") for one with none of them,
a part of only spaces counting as empty, so `Name.objects.create()` with no parts stores
nothing. A `Name` with only a `suffix`, a particle or a processor flag is refused too.
`bulk_create()` runs no validation, so call `full_clean()` yourself when you build names
in bulk.

---

## `ItemName` — Contributor link

**Table**: `literature_itemname` | **CSL JSON**: entry in a name-variable array

`ItemName` is the ordered through-model linking `Item` to `Name`. Contributor
ordering is preserved per `(item, role)` scope: the `order` field is numbered
independently within each role on an item, so reordering authors never disturbs
editors (see ADR-0005).

| Django field | CSL JSON concept | Notes |
|---|---|---|
| `item` | — | FK → `Item` |
| `name` | — | FK → `Name` |
| `role` | name-variable key | One of 26 {class}`~literature.choices.NameRole` values (e.g. `"author"`, `"editor"`) |
| `order` | position in array | Assigned per `(item, role)` on insert (see ADR-0005) |

**Constraint**: `UNIQUE(item, role, name)` — each person can appear at most once per
role per item.

---

## `ItemDate` — Bibliographic date

**Table**: `literature_itemdate` | **CSL JSON**: date-variable object

`ItemDate` represents a single CSL date-variable slot on an item. Each item can have
at most one date per slot (enforced by `UNIQUE(item, date_type)`).

| Django field | CSL JSON field | Notes |
|---|---|---|
| `item` | — | FK → `Item` |
| `date_type` | key name (e.g. `"issued"`) | One of 6 {class}`~literature.choices.DateType` values |
| `begin` | `date-parts[0]` | Start date as `PartialDate` (year-only, year-month, or full) |
| `end` | `date-parts[1]` | End date for ranges; null for single dates |
| `season` | `season` | Seasonal qualifier (e.g. `"Spring"`) |
| `circa` | `circa` | Approximate date flag |
| `literal` | `literal` | Free-text date fallback |
| `raw` | `raw` | A date string the source gave unparsed |
| `raw_date_parts` | `date-parts` | JSONField fallback when structured parsing is not possible |

### Date precision

`begin` and `end` are `PartialDateField` values from
[django-partial-dates](https://django-partial-dates.fairdm.org/), stored as `YYYY`, `YYYY-MM` or
`YYYY-MM-DD` text. The precision is preserved:

| CSL `date-parts` | Stored precision |
|---|---|
| `[[2019]]` | Year only |
| `[[2019, 8]]` | Year + month |
| `[[2019, 8, 16]]` | Full date |

---

## `ItemIdentifier` — Typed identifier

**Table**: `literature_itemidentifier` | **CSL JSON**: top-level string fields like `DOI`, `ISBN`

Each item can have at most one identifier of each type (enforced by `UNIQUE(item, type)`).

| Django field | Notes |
|---|---|
| `item` | FK → `Item` |
| `type` | Identifier type string; well-known values are {class}`~literature.choices.IdentifierType` |
| `value` | The identifier string |

**Known identifier types**: `DOI`, `ISBN`, `ISSN`, `PMID`, `PMCID`, `URL`.

All well-known types are validated at the model layer, on `save()` as well as
through `full_clean()`, so a direct `ItemIdentifier.objects.create(...)` cannot
store a malformed value:

| Type | Validation rule |
|---|---|
| `DOI` | Must match `10.\d{4,}/\S+` |
| `ISBN` | Valid ISBN-10 or ISBN-13 check digit |
| `ISSN` | Must match `\d{4}-\d{3}[\dX]` with a valid check digit |
| `URL` | Absolute URL with `http`, `https`, or `ftp` scheme |
| `PMID` | Numeric string |
| `PMCID` | `PMC` followed by digits, or a bare digit string |

A rejected `ISBN` distinguishes two failures: a value of the right shape whose check digit
does not match raises `invalid_isbn_checksum`, and a value that does not have ISBN-10's or
ISBN-13's shape at all raises `invalid_isbn`. `ISSN` does the same: a value of the right shape
whose check digit does not satisfy the standard's modulo-11 checksum raises
`invalid_issn_checksum`, and a value that does not match `\d{4}-\d{3}[\dX]` at all raises
`invalid_issn`.

Unknown identifier types are accepted without format validation. The CSL JSON import logs a
warning when it reads one from `custom`; the model logs nothing.

`bulk_create()` does not call `save()`, so it bypasses these checks. That is
Django's behaviour for every model. Call `full_clean()` yourself when you build
identifiers in bulk.

---

## CSL JSON item types

All 45 CSL JSON 1.0.2 item types are enumerated in {class}`~literature.choices.ItemType`.
Four use underscores rather than hyphens as defined in the specification:
`legal_case`, `motion_picture`, `musical_score`, `personal_communication`.

## CSL JSON name roles

All 26 CSL name-variable roles are enumerated in {class}`~literature.choices.NameRole`:
`author`, `chair`, `collection-editor`, `compiler`, `composer`, `container-author`,
`contributor`, `curator`, `director`, `editor`, `editorial-director`, `executive-producer`,
`guest`, `host`, `illustrator`, `interviewer`, `narrator`, `organizer`, `original-author`,
`performer`, `producer`, `recipient`, `reviewed-author`, `script-writer`,
`series-creator`, `translator`.
