# FS-016: Upgrading from the `LiteratureItem` schema

**Serves**: G1 (Store bibliographic references as a normalized relational model of CSL JSON 1.0.2), G2 (Convert between CSL JSON and the model in both directions with round-trip fidelity)

Before its current models, `literature` stored each reference as one `LiteratureItem` row holding the reference's CSL JSON, with tags, collections and supplementary material beside it, under the same app label and with migrations `0001_initial` to `0004_alter_literatureitem_options`. The current models reuse two of those migration names, so `migrate` alone cannot move such a database. The `upgrade_literature` management command moves it in one transaction: it builds the current tables, converts every `LiteratureItem` from the CSL JSON it stored into an `Item` with the same primary key, citation key and timestamps, adds its tags to its keywords, points the project's own foreign keys at the new table and drops the old tables. Because every reference keeps its primary key, a project's own rows that cite a reference stay right without being rewritten. Where the current models have no place for something a reference holds, or a reference cannot be converted, the command stops before changing anything and names the references. A guide, `docs/developer/upgrading.md`, takes a developer through the steps around the command: pointing their own code and migrations at `Item`, running the command, then `migrate`, and tidying up.

## User stories

### US-1 — A developer moves a database off the `LiteratureItem` schema with one command — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a database that records `literature`'s `0004_alter_literatureitem_options` as applied, **When** `python manage.py upgrade_literature` runs, **Then** every `LiteratureItem` becomes an `Item` with the same primary key, carrying the title, container title, contributors in their order, dates and identifiers its stored CSL JSON held.
2. **Given** a row whose stored JSON carries a citation key of its own, **When** the command runs, **Then** the `Item` takes the row's citation key, not the JSON's.
3. **Given** a reference with tags and a `keyword` value in its JSON, **When** the command runs, **Then** its `keyword` holds the JSON's keywords followed by each tag not already among them, joined by commas.
4. **Given** a reference created and modified at known times, **When** the command runs, **Then** its `Item` keeps both times.
5. **Given** the command has run, **When** the migration history is read, **Then** the current `literature` migrations are recorded as applied, nothing of `literature` is left to migrate, the old migrations are no longer recorded and the old tables are gone.
6. **Given** the command has run, **When** a new reference is saved, **Then** it takes a primary key above every converted one, so a project's row can cite it.
7. **Given** a database not on the old schema, **When** the command runs, **Then** it reports "Nothing to upgrade: the database is not on the old schema." and changes nothing.
8. **Given** the command finishes, **When** its output is read, **Then** it reports how many references it upgraded and names each of the project's fields it pointed at the current reference table.
9. **Given** the literature tables live in a database other than `default`, **When** the command runs with `--database <alias>`, **Then** it upgrades that database.

### US-2 — A developer's own records keep citing the same references — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project row with a foreign key to a `LiteratureItem`, **When** the command runs, **Then** the row cites the `Item` with the same citation key, and its column's value is unchanged.
2. **Given** that foreign key, **When** the command has run, **Then** its database constraint names `literature_item`, not the old table.
3. **Given** a project table and column whose names together pass 31 characters, so that PostgreSQL shortens the old and the new constraint names to the same 63 characters, **When** the command runs, **Then** the constraint is moved without a clash, because the old constraint is dropped before the new one is created.

### US-3 — A developer is stopped before anything is lost or left half done — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reference that belongs to a collection, has supplementary material or has a file attached, **When** the command runs, **Then** it stops with an error naming that reference's citation key, saying nothing was changed and that `--discard-unconverted` upgrades without them, and the old tables and migration records are as they were.
2. **Given** the same database, **When** the command runs with `--discard-unconverted`, **Then** it upgrades every reference without its collections, supplementary material and file, reports how many references lost them, and leaves the files in storage.
3. **Given** a reference whose stored JSON cannot be converted, such as an ISSN failing its check digit or one field holding several ISSNs, **When** the command runs, **Then** it stops naming every such reference with its reason, and no current table is left behind.
4. **Given** a reference whose stored JSON holds a malformed value, such as a date written as a bare string, **When** the command runs, **Then** it stops naming that reference rather than failing with an unexplained error.

### US-4 — A developer follows the upgrade guide from their own code to a tidy database — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the guide, **When** a developer reads it, **Then** it says which releases it covers and which it does not (those on PyPI before 0.1.9), to back up and rehearse on a copy first, and the order of the steps: change the project's foreign keys, one-to-one and many-to-many fields from `literature.LiteratureItem` to `literature.Item`, rewrite the project's migrations' dependencies and `to=` references in place, check with `makemigrations --check`, install the current release, run `upgrade_literature`, then `migrate`, then `remove_stale_contenttypes`.
2. **Given** a project `ManyToManyField` without a `through` model, whose join table still names its column `literatureitem_id`, **When** the command runs before the column is renamed to `item_id` as the guide says, **Then** it stops and changes nothing.

## Behaviour

### What the command reads

- A database is on the old schema when its migration records hold `("literature", "0004_alter_literatureitem_options")` (`LEGACY_LAST_MIGRATION`).
- Each reference is read from `literature_literatureitem` in primary key order, its `item` column parsed as JSON. The row's `citation_key` replaces the JSON's `citation-key`; the row's `type` is used where the JSON has none. Tags come from `literature_literatureitem_keyword` joined to `literature_tag`, and are added to the JSON's `keyword`, which is split on commas and semicolons first.
- A reference has something the current models cannot hold when its `file` is set, it appears in `literature_literatureitem_collections`, or `literature_supplementarymaterial` names it.

### What the command writes

- Everything runs inside one transaction, with constraint checks off: the `literature` migration records are deleted, the current migrations are applied from an empty project state (so the project's own migrations, whose foreign keys to `Item` cannot resolve yet, are not loaded), each reference is converted by `from_csl_json(data, pk=pk)` (FS-002) in a savepoint of its own, the old rows' `created` and `modified` times are copied across, and the primary key sequence of `literature_item` is reset.
- Every managed model outside `literature` that the router lets migrate, including the join tables of many-to-many fields, has each foreign key to `Item` that carries a database constraint altered to no constraint and back, which drops the constraint on the old table and creates one on `literature_item`. Then the six old tables (`LEGACY_TABLES`) are dropped, link tables first.
- A conversion failure is a `ValidationError`, an `AttributeError`, a `TypeError` or a `ValueError`. Each is collected as "citation key: reason", and any at all roll the whole transaction back.
- The forms CSL JSON exporters such as Zotero write (a DOI as a `doi.org` link or with a `doi:` prefix, an ISSN without its hyphen, a name listed twice under one role) are accepted because `from_csl_json` accepts them (FS-002).

### The guide

- `docs/developer/upgrading.md` describes what the command does, what it stops on and how to correct a reference that cannot be converted (edit the JSON in the `item` column, or delete the row), then four steps: point the project's code at `Item`, rewrite the project's migrations in place (no new migration), install the current release and run `upgrade_literature` then `migrate`, and remove stale content types. It links the data model page for reading `Item` instead of the old `item` dictionary.

### Translation

- The command's help, option help, messages and errors are not marked for translation.

## Decisions

- **Primary keys are kept.** It is what lets a project's foreign key columns stay as they are: only the database constraint moves to the new table (https://github.com/FAIR-DM/django-literature/pull/168).
- **One transaction, or nothing.** Upgrading a real database is a one-off operation on valuable data, so the command either finishes or leaves the database as it found it, and the guide says to rehearse on a copy.
- **What has no place stops the upgrade unless the developer says otherwise.** Collections, supplementary material and attached files are dropped only with `--discard-unconverted`; files stay in storage.
- **The project's own code and migrations are the project's to change.** The command changes only `literature`'s tables and the constraints that name them; the guide says how to edit the rest, including renaming a many-to-many join column.
- **Only the `LiteratureItem` schema is covered.** Releases on PyPI before 0.1.9 had another schema (up to 0.1.5) or no migrations (0.1.6 and 0.1.7).

## Out of scope

- The models a reference is converted into: FS-001. The conversion itself, its `pk` argument and the identifier and name forms it accepts: FS-002.
- Moving a database between releases of the current models: each release's migrations and its changelog entry.

## Code

- `literature/management/commands/upgrade_literature.py` (`Command` with `add_arguments`, `handle`, `read_references`, `merge_keywords`, `read_unconverted`, `convert`, `carry_timestamps`, `repoint_foreign_keys`; `LEGACY_LAST_MIGRATION`, `LEGACY_TABLES`; options `--database`, `--discard-unconverted`)
- `literature/converters.py` (`from_csl_json` with `pk`)
- `tests/test_management/test_commands/test_upgrade_literature.py`, `tests/test_management/test_commands/conftest.py`, `tests/fixtures/legacy_schema.py` (`LEGACY_MIGRATIONS`, `LEGACY_OPERATIONS`, `LEGACY_TABLES`)
- Docs: `docs/developer/upgrading.md`, `CHANGELOG.md` (v0.3.0 Added, v0.3.1 and v0.3.2 Fixed)
