# FS-018: Developing the package

**Serves**: G6 (Ship a runnable demo project that exercises the app and guards against regressions), G4 (Offer a full front end as an opt-in app built on django-mvp)

The repository carries what someone evaluating the package needs to see it working, and what a contributor needs to change it safely. A demo project, `demo/`, wires the web interface the way its installation page tells a project to, and serves it over a fixed catalogue of 40 genuine published references after a few documented commands on a fresh clone. One repeatable command, `seed_demo`, returns the demo to that catalogue and resets its sign-in accounts, one of which is an editor who may add, edit, delete and import references. On every pull request a check starts the demo through its own settings and URLs, and a script walks it over HTTP from the catalogue list, following links only: it searches, filters and pages the catalogue, opens a reference and a contributor, then signs in to add, correct, credit, date, identify and remove a reference and to preview and confirm an import. Each step asserts what the page shows, never a status code alone, so a demo that has quietly broken or emptied fails on the change that broke it. Nothing of the demo is published with the package. The test suite shares its material: factories and fixtures that build a record in a line, and import fixtures whose source is recorded beside them, genuine where a producer published one and constructed, and named so, where none can be used. The package ships an English translation catalogue to translate from. The pages under `docs/contributing/` say how to set up, test and check a change, and the standards it follows.

## User stories

### US-1 — A person evaluating the package starts the demo from a fresh clone and browses its catalogue — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a fresh clone with the dependencies installed (`uv sync`), **When** `npm install`, then `mvp_tailwind build`, `migrate`, `seed_demo` and `runserver` are run through `uv run python manage.py`, as `docs/ui/installation.md` and `docs/contributing/development-environment.md` document, **Then** the catalogue is served at `http://127.0.0.1:8000/catalogue/` over the seeded references.
2. **Given** the running demo, **When** its root address is opened, **Then** it redirects to the catalogue, and no page logs a failure to reverse a menu's `home` link.
3. **Given** the running demo, **When** a visitor who is not signed in follows a reference from the catalogue and a contributor from that reference, **Then** each page renders, and nothing asks them to sign in.
4. **Given** the running demo, **When** a reference's page is opened, **Then** it shows the citation bar and the Export list (FS-011).
5. **Given** the demo's settings, **When** `manage.py check --fail-level WARNING` runs, **Then** it reports nothing, including the lookups' contact address, which the demo sets (FS-013).
6. **Given** the `ui` extra not installed, **When** any management command runs with the demo's settings, **Then** it stops with one line naming the extra to install, rather than a traceback.
7. **Given** the demo's settings and its documentation, **When** they are read, **Then** they mark it as not a production configuration: `DEBUG` is on, the database is a local SQLite file built from source, and the secret key is committed.

### US-2 — A person evaluating the package signs in to the demo and writes to its catalogue — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a seeded demo, **When** they sign in at `/account/login/` as `editor.user` with the password `password`, **Then** the catalogue offers Add and Import, and a reference's page offers Edit and Delete.
2. **Given** the signed-in editor, **When** they add, correct and remove a reference, credit a contributor, set a date and add an identifier through the demo's pages, **Then** each completes and the catalogue reflects it (FS-012).
3. **Given** the signed-in editor, **When** they import `demo/seed/import-sample.bib`, **Then** two entries are created and one fails with a reason they can act on, a field over its length (FS-014).
4. **Given** the signed-in editor, **When** they import `demo/seed/batch-import-sample.bib`, **Then** the preview flags the entries the demo catalogue already holds.
5. **Given** a seeded demo, **When** someone signs in as `regular.user`, **Then** they see the catalogue as a reader does, with no way to write; `staff.user` and `super.user` sign in with the same password.

### US-3 — A contributor returns the demo to its seeded state with one command — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a demo database in any state, including one changed through its pages or its admin, **When** `seed_demo` runs, **Then** every reference and every contributor is deleted and the catalogue in `demo/seed/catalogue.json` is loaded again, so running it twice leaves the same number of references, not double.
2. **Given** a seed file holding different references from the last load, **When** `seed_demo` runs, **Then** only the new file's references are left.
3. **Given** a seed file one of whose entries does not load, **When** `seed_demo` runs, **Then** it exits non-zero naming how many of how many entries loaded and which failed, and the catalogue is exactly as it was before.
4. **Given** a seeded demo, **When** `seed_demo` runs again, **Then** `editor.user` still holds the add, change and delete permissions and can sign in, and the other accounts are reset to the known password with no permissions of their own.
5. **Given** `DEMO_DB_PATH` and `DEMO_SEED_PATH`, **When** a test or the workflow runs the demo's commands, **Then** they use those files instead of `demo/db.sqlite3` and `demo/seed/catalogue.json`.

### US-4 — A person evaluating the package browses a seed catalogue that shows what the pages can do — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the seeded demo, **When** the catalogue is opened, **Then** it is the table (FS-008), over references of at least ten different item types, spanning more than one page.
2. **Given** the seed, **When** its references are read, **Then** one carries eight or more contributors and one exactly two, and one contributor is credited on two references in two different roles.
3. **Given** the seed, **When** its dates are read, **Then** they include a year alone, a full date and a range.
4. **Given** the seed, **When** its identifiers are read, **Then** they are of more than one type, including a DOI.
5. **Given** the seed, **When** it is read, **Then** exactly one reference carries no contributors, no dates and no identifiers, so the pages' behaviour with nothing to show is on view.
6. **Given** the seed, **When** it is read, **Then** one abstract is long enough for the card to cut and some references carry none.
7. **Given** the seed, **When** its languages are read, **Then** they span several languages, and filtering to the most common one still leaves more than one page.

### US-5 — A contributor's pull request starts the demo the way the documentation does — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a pull request opened, updated or reopened, whatever files it touches, **When** its checks run, **Then** the `Demo` workflow installs the locked dependencies with the `ui` extra, runs `migrate` and `seed_demo` against a scratch database, starts `runserver --noreload`, waits for the catalogue to answer within 30 seconds, and runs `demo/smoke.py` against it.
2. **Given** a push to `main` touching `demo/`, `literature/`, `pyproject.toml`, `uv.lock` or the workflow, **When** it lands, **Then** the same workflow runs.
3. **Given** the demo's settings and URLs, **When** the workflow starts it, **Then** it uses `demo.settings` and `demo.urls`, never the test suite's settings, URLs or fixtures.
4. **Given** the workflow, **When** it finishes, passed or failed, **Then** it stops the server it started.

### US-6 — A contributor's pull request fails when a browsing page breaks or shows nothing of the seed — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the running demo, **When** the walk opens the catalogue and finds no link to a reference, **Then** it fails saying the seed did not load, even though the page answered.
2. **Given** the running demo, **When** the walk searches for the citation key `Shannon1948`, **Then** it fails unless that reference is listed and an unrelated one is not.
3. **Given** the running demo, **When** the walk filters to the type `dataset`, **Then** it fails unless the seed's one dataset is listed and an unrelated reference of another type is not.
4. **Given** the running demo, **When** the walk filters to the language `en` and follows the second-page link, **Then** it fails if the seed's Spanish-language reference appears on either page, which shows the filter was not applied or was lost on the move, or if the second page repeats a reference of the first.
5. **Given** the running demo, **When** the walk follows the catalogue's references in turn, **Then** it fails if a reference's page lacks the title the catalogue showed, or if no reference leads to a contributor page carrying the name it was credited under.
6. **Given** a page that redirects to a sign-in page, or answers with an error, **When** the walk reaches it, **Then** it fails.
7. **Given** a failing check, **When** the walk ends, **Then** it prints the address, the status and the first 500 characters of the page, and exits 1; a walk that passes prints what it walked and exits 0.

### US-7 — A contributor's pull request fails when writing through the demo breaks — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the running demo, **When** the walk reads the catalogue before signing in, **Then** it fails if Add or Import is offered.
2. **Given** the walk signed in as `editor.user`, **When** it adds a reference, **Then** it fails unless it lands on the reference's own page carrying its title and the catalogue lists it.
3. **Given** that reference, **When** the walk corrects its title, posting the whole reference back as the editor does, **Then** it fails unless the page shows the new title and still carries the citation key.
4. **Given** that reference, **When** the walk deletes it, **Then** it fails if the catalogue still lists it.
5. **Given** a reference of its own, **When** the walk credits a contributor, sets a date and adds an identifier, each in its own save, **Then** it fails on the step whose value the reference's page does not show afterwards, and removes the reference at the end.
6. **Given** the import page, **When** the walk previews `demo/seed/import-sample.bib`, **Then** it fails unless the preview has its own address, names the created entries and the failing entry `ImportFixtureGamma2022` with its own reason, offers to confirm and to restart, and the catalogue does not yet list the entries.
7. **Given** that preview, **When** the walk restarts and previews again, then confirms, **Then** it fails unless restarting lands on an empty form, and confirming lands on the catalogue with a message stating the counts and lists the imported references.

### US-8 — A project installing the package gets nothing of the demo — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the package's build declaration, **When** it is read, **Then** the wheel packages only `literature`, and the source distribution holds only `literature/`, `README.md` and `LICENSE`, so neither carries `demo/` or its seed.
2. **Given** a project installing the package, **When** its dependencies resolve, **Then** django-mvp arrives only through the `ui` extra, and nothing the demo alone needs (its live-reload tools) is resolved.

### US-9 — A contributor builds test records from the shared factories and fixtures — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `tests/factories.py`, **When** a test calls `ItemFactory()`, **Then** it receives a saved journal article with a citation key unique in the run; `NameFactory`, `ItemNameFactory`, `ItemDateFactory` and `ItemIdentifierFactory` build their rows, each creating the item or name it needs.
2. **Given** `UserFactory` and `CitationFactory`, **When** a test calls them, **Then** it receives a saved user with no permissions, and a saved citation in the test project's own app citing a new reference.
3. **Given** `tests/conftest.py`, **When** a test asks for `client`, **Then** it is signed in as an editor holding the add, change and delete permissions; `reader_client` is signed in with none and `anonymous_client` is not signed in.
4. **Given** any test, **When** it runs, **Then** uploaded and staged files go to a temporary directory, never into the repository.

### US-10 — A contributor tests an import against fixture files whose source is recorded — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `tests/fixtures/bibtex/` and `tests/data/ris/`, **When** a contributor reads their `README.md` and `SOURCE.md` files, **Then** each says which files are genuine exports, where they came from and under what licence, and which are constructed and why.
2. **Given** a genuine fixture, **When** its source is checked, **Then** it was written by its producer or published by a third party, not by this project, and carries bibliographic metadata only.
3. **Given** a case for which no genuine file may be used, because none exists or its licence is copyleft, **When** it is tested, **Then** it rests on a constructed fixture recorded as a substitute, never presented as genuine.
4. **Given** the genuine and constructed corpora, **When** the BibTeX and RIS acceptance tests run over them, **Then** they pass without the network (FS-004, FS-005).

### US-11 — A translator starts from the shipped English catalogue — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the package, **When** its locale directory is read, **Then** it holds `literature/locale/en/LC_MESSAGES/django.po`, carrying every message `makemessages -l en` finds in the package source.
2. **Given** `docs/contributing/translations.md`, **When** a translator reads it, **Then** it says where the English catalogue is and how to add a translation.

### US-12 — A contributor's change is checked to keep the translation catalogue buildable

Issue: https://github.com/FAIR-DM/django-literature/issues/253

**Acceptance scenarios**

1. **Given** a pull request, **When** its checks run, **Then** one runs `makemessages` over the package source and fails if it does not exit cleanly.

## Behaviour

### The demo project

- `demo/settings.py` is written out in full, wiring the web interface as `docs/ui/installation.md` documents: the apps in their stated order, `CurrentSiteMiddleware`, `PreferencesMiddleware`, `TomSelectMiddleware`, the context processor `mvp.context_processors.mvp_config`, `STATIC_URL`, `EASY_ICONS`, `FLEX_MENUS` (the `sidebar` renderer), the crispy template pack, `SITE_ID`, `MEDIA_ROOT` under `demo/media` for staged imports, and `LITERATURE = {"LOOKUP_CONTACT": "demo@example.org"}`. `AUTH_USER_MODEL` is `demo.User` (`demo/models.py`), Django's user with django-mvp's `PreferencesMixin`. `LOGIN_URL` is django-mvp's development sign-in and `LOGIN_REDIRECT_URL` the catalogue.
- The settings stop at import with one line when django-mvp cannot be imported. `django_browser_reload` and `django_watchfiles` are added only when installed (they come with the development tools, not the `ui` extra).
- `demo/urls.py` mounts the admin, `mvp.urls` (the development sign-in, sign-out and Account Center), the catalogue at `catalogue/` as django-mvp's main app (`LiteratureApp`, FS-006), and a `home` route redirecting the root to `literature:item-list`.
- `demo/templates/base.html` extends `mvp/base.html` and loads `demo/app.css`, which `mvp_tailwind build` writes from `demo/assets/tailwind.css` (`MVP_TAILWIND`), because django-mvp-tables ships its table rules only through that build.

### The seed and the accounts

- `seed_demo` (`demo/management/commands/seed_demo.py`) runs in one transaction: it deletes every `Item` and every `Name` (names are not reached by an item's cascade), reads the seed file as UTF-8, loads it through `from_csl_json_list` (FS-002), raises `CommandError` naming the entries that did not load when fewer load than the file holds, then resets the accounts (`seed_editor`, `seed_standard_accounts`) and removes an old `reader.user`. It is destructive by design.
- The seed is CSL JSON fetched from the works' DOIs, or assembled from public bibliographic records for works with none. Crossref's own type slugs were rewritten to CSL JSON values and one record's contributors corrected; no bibliographic fact was invented. The repository holds no database: the database is built from the seed (ADR 0019).
- `demo/seed/import-sample.bib` holds three entries, two that convert and one whose `address` is over `publisher_place`'s 255 characters, none sharing a key, title, type or language with the values the walk's narrowing checks name. `demo/seed/batch-import-sample.bib` is a longer file with entries the seed already holds.

### The demo walk

- `demo/smoke.py` uses the standard library only and runs against a live server: it knows one address, the catalogue list, and follows links from there. One cookie-carrying opener serves every request, so a form's CSRF cookie travels with its post. It reads the editor's whole state off the edit page and posts it back with one change (`editor_state`, `editor_post`), and posts the import file as `multipart/form-data` (`encode_multipart`). The import runs last, because it leaves references behind.
- Every check asserts on content the seed or the walk put there (ADR 0018). The walk changes the catalogue; a contributor runs `seed_demo` again afterwards.
- `tests/test_demo/test_smoke.py` tests the walk's patterns and helpers against markup the web interface really renders.

### What is published

- `pyproject.toml` declares the wheel's packages as `literature` and the source distribution's files as `/literature`, `/README.md` and `/LICENSE`. The `ui` extra holds the web interface's dependencies; the `dev` group installs the package with that extra and the shared development tools.

### Test material

- `tests/factories.py` holds one factory_boy factory per model, plus `UserFactory` and `CitationFactory` (for `tests.host.models.Citation`, the test project's model with a foreign key to `Item`). `tests/conftest.py` wraps them as fixtures (`item`, `name`, `item_name`, `item_date`, `item_identifier`) and holds `editor`, `client`, `reader_client`, `anonymous_client`, the temporary media root and the `e2e` and `slow` markers.
- Import fixtures live in `tests/fixtures/bibtex/` (with its `README.md`) and `tests/data/ris/genuine/`, `constructed/` and `negative/` (with `SOURCE.md` or `README.md`). A fixture is genuine when this project did not write it (ADR 0010). No copyleft-licensed file enters the repository; a case only such a file evidences is reproduced as a constructed fixture (ADR 0013). An equivalence across producers is proved over the genuine material that exists and, where none matches, over constructed files re-encoded from a genuine one, with no identifier invented (ADR 0014).

### The translation catalogue

- `literature/locale/en/LC_MESSAGES/django.po` is the English catalogue. `makemessages -l en` over the package source runs cleanly and finds the messages it holds. No check runs it on a change.

### The contributing pages

- `docs/contributing/` holds setting up a development environment (uv, the pre-commit hooks, running the demo), running the test suite, the code checks, the demo walk and the documentation build, the standards for tests, code documentation, Django code and documentation, the decision records and roadmap, translating, and recording a change as a file in `changelog.d/` with `uvx scriv create`.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The demo is the project an evaluator runs, and its check exercises that project.** It is an addition to the test suite, never a replacement, and never borrows the suite's settings or URLs.
- **The seed is a fixed, curated set of genuine references**, covering a representative range of types rather than all 45, so a page that changes appearance changed because the code changed.
- **Stock commands, no wrapper.** The documented path is Django's own commands plus `seed_demo`, which says what it destroys at the point it is typed.
- **The walk asserts on content, not on a status code** (ADR 0018), and reports on every pull request rather than filtering itself by path.
- **The repository holds data as source, never a built database** (ADR 0019).
- **Writing in the demo asks for a sign-in as an editor** (ADR 0036); reading stays open.
- **Genuine where a producer published it, constructed and named so where not** (ADR 0010, 0013, 0014).

## Out of scope

- The pages the demo serves and the walk checks: the catalogue (FS-008), a reference's page (FS-009), contributor, journal and publisher pages (FS-010), citing and exporting (FS-011), the editor (FS-012), the find box (FS-013), the import pages (FS-014). Installing the web interface: FS-006.
- A demo form using the reference picker: not built, by decision when the picker was specified (FS-015).
- What each import format makes of its fixtures: FS-003, FS-004, FS-005. Marking each feature's strings for translation: each feature's own spec.
- The documentation site and its build: FS-017.

## Code

- `demo/settings.py` (`DEMO_DB_PATH`), `demo/urls.py` (`home`), `demo/models.py` (`User`), `demo/templates/base.html`, `demo/assets/tailwind.css`, `demo/migrations/0001_initial.py`
- `demo/management/commands/seed_demo.py` (`Command`, `seed_editor`, `seed_standard_accounts`, `key_of`; `DEFAULT_SEED_PATH`, `EDITOR_USERNAME`, `EDITOR_PASSWORD`, `EDITOR_PERMISSIONS`; `DEMO_SEED_PATH`)
- `demo/seed/catalogue.json`, `demo/seed/import-sample.bib`, `demo/seed/batch-import-sample.bib`
- `demo/smoke.py` (`DemoWalk` with `run`, `walk_narrowed_catalogue`, `walk_to_contributor`, `walk_write_pass`, `walk_related_rows`, `walk_import`, `sign_in`, `get`, `post`, `fetch`, `fail`; `FormFieldParser`, `form_fields`, `editor_state`, `editor_post`, `encode_multipart`, `SmokeCheckFailed`, `main`)
- `.github/workflows/demo.yml` (job `smoke`, "Walk the demo")
- `manage.py`, `pyproject.toml` (`[tool.hatch.build.targets.wheel]`, `[tool.hatch.build.targets.sdist]`, the `ui` extra, the `dev` group)
- `tests/test_demo/test_checks.py`, `tests/test_demo/test_commands.py`, `tests/test_demo/test_seed.py`, `tests/test_demo/test_smoke.py`, `tests/test_demo/test_urls.py`, `tests/test_ui/test_packaging.py`
- `tests/factories.py`, `tests/conftest.py`, `tests/host/models.py`, `tests/accounts/models.py`, `tests/settings.py`, `tests/urls.py`
- `tests/fixtures/bibtex/` (`README.md`), `tests/data/ris/genuine/SOURCE.md`, `tests/data/ris/constructed/README.md`, `tests/data/ris/negative/SOURCE.md`
- `literature/locale/en/LC_MESSAGES/django.po`
- Docs: `docs/ui/installation.md` ("Try the demo project"), `docs/contributing/index.md`, `docs/contributing/development-environment.md`, `docs/contributing/tests-and-checks.md`, `docs/contributing/translations.md`, `docs/contributing/standards/testing.md`, `docs/contributing/standards/code-documentation.md`, `docs/contributing/standards/django.md`, `CONSTITUTION.md` (Article VIII, Article XII), `docs/adr/0010-a-genuine-fixture-is-one-this-project-did-not-write.md`, `docs/adr/0013-no-copyleft-fixture-enters-this-package.md`, `docs/adr/0014-equivalence-is-proved-over-the-material-that-exists.md`, `docs/adr/0018-a-guard-asserts-on-content-not-on-a-status-code.md`, `docs/adr/0019-the-repository-holds-data-as-source-never-as-a-built-database.md`, `docs/adr/0036-writing-asks-for-a-model-permission.md`
