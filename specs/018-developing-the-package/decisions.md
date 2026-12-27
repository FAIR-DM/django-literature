# FS-018 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/007-runnable-demo-project/spec.md (its Clarifications: the intake session's two questions, the clarification scan's opening line and its five questions)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/007-runnable-demo-project/decisions.md (the whole file: its opening paragraph and D1 to D15)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/008-add-edit-remove-references/decisions.md (D16, the demo walk's shared cookie jar; FS-012 holds the rest of the file)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/spec.md (from its Clarifications, the clarification scan's question on the demo's guard; also FS-008's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/decisions.md (D22, how the walk reaches a second page; also FS-008's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/decisions.md (D15, the failing entry of the demo's import file; FS-014 holds the rest of the file)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/012-reference-contributors-dates/decisions.md (D18, the demo's related-row flows and their walk; FS-012 holds the rest of the file)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/013-reference-picker/decisions.md (D4, no demo form for the picker; also FS-015's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/004-import-references-bibtex/spec.md (from its Clarifications, the clarification scan's opening line and its question on what acceptance is judged against; also FS-004's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/004-import-references-bibtex/decisions.md (D6, acceptance on a committed corpus, and D9, one half of the corpus not genuine; both also FS-004's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/spec.md (from its Clarifications, the clarification scan's opening line and its question on genuine exports that cannot be obtained; also FS-005's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/decisions.md (D8, D28 and D36, what counts as a genuine fixture, the copyleft substitution and the equivalence corpus; all also FS-005's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/001-csl-json-data-model/spec.md (from its Clarifications, the i18n session's first and last questions, on shipping the catalogue and on checking it; both also FS-001's)

Each section below keeps the FR-, SC-, US-, D- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 007 (the runnable demo project), 008 (adding, editing and removing references), 010 (searching and filtering the catalogue), 011 (importing a file through the web interface), 012 (a reference's contributors, dates and identifiers), 013 (the reference picker), 004 (importing BibTeX), 005 (importing RIS) or 001 (the CSL JSON data model). A T-number names a task in that old specification's task list, its `tasks.md`; a D-number with a hyphen (D-8, D-9, D-11) or "the plan" refers to its `plan.md`; neither file is carried over. An R-number refers to that old specification's research, in [research.md](research.md) where it is carried. Where old text names another old specification's numbered item, such as 006's SC-008, the old specification is named by its number (006, browsing the catalogue); where it names an old specification as a whole by an FS number, the number is the current specification holding the same material. Bare issue numbers (#46) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`; "Principle VII" and "Constitution v2.1.1" name it as it was when 001 was written, and translation is now its Article VIII. The old specifications' clarifications, which were their questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 007.

Rationale that would not fit inline in `spec.md`, plus every ambiguity resolved without escalating.
Each decision names what was ambiguous, what was chosen, and why the choice is defensible.

From 007, clarification session 2026-08-12 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

## Starting the demo

From 007, clarification session 2026-08-12 (clarification scan).

- Q: Does "one documented command" include installing the project's dependencies? → A: No. Installing dependencies is the step a clone of any Python project already requires and the repository already documents. The promise begins after it: from there, ~~one command creates the database, loads the seed catalogue and serves the front end~~ *(refined 2026-08-12 — the composite command was removed at the maintainer's instruction; the documented path is `migrate`, `seed_demo`, `runserver`, see decisions.md D15)*, with nothing else to run and nothing else to read. The part this answer settles — that dependency installation is a precondition rather than part of the demo's own steps — is unchanged.

- Q: Does the repository keep a pre-built demo database? → A: No. The repository holds the reference data as source, and the start command builds the database from it. A committed database is a binary nobody can review, drifts from the migrations silently, and would make the seed catalogue two things that can disagree.

From 007.

### D2 — "One command" begins after dependency installation
**Ambiguity**: The issue promises "one documented command" from a standing start. Whether that
command is expected to also install the project's dependencies was not stated, and a Python project
cannot run anything before its environment exists.

**Chosen**: Installing dependencies is a documented precondition. The one-command promise covers
everything after it — database, migrations, seed load, server.

**Why defensible**: A clone of any Python project begins with installing its dependencies, the
repository already documents how, and the environment manager owns that step rather than the
project. Folding it into the demo's command would mean the demo either duplicates instructions that
already exist elsewhere in the repository or takes over environment management for a contributor
who has their own way of doing it. What the issue is actually asking for is that no *undocumented*
or *unsequenced* step stands between a clone and a served page, and that holds: after the install
every project already performs, there is exactly one thing to run and one address to open.

**ADR:** none — a scope boundary for one feature's documentation, inherited by nothing.

### D4 — No committed database
**Ambiguity**: A demo project can ship a pre-built database so that starting it is instant, and the
repository currently carries an untracked `demo/db.sqlite3` left over from development.

**Chosen**: The repository holds the reference data as source; the start command builds the
database from it (FR-007). The database file stays out of version control, as it already is.

**Why defensible**: A committed database is a binary that cannot be reviewed, cannot be diffed, and
drifts from the migrations the moment a migration lands without someone remembering to rebuild it —
a drift that would show up as the demo failing to start on a fresh clone while working for everyone
who has the stale file. It also makes the seed catalogue two artifacts that can disagree, and the
guard would then have to choose which one it trusts. Building from source on start costs a few
seconds and removes the whole class of problem. It is also what makes FR-004's promise — that
running the command returns the demo to the seeded state — implementable at all.

**ADR:** docs/adr/0019-the-repository-holds-data-as-source-never-as-a-built-database.md — it
constrains what the repository may carry, not just what this feature builds.

### D8 — The missing-'ui'-extra guard lives in `demo/settings.py`, not in `demo.py`
**Ambiguity**: T009 asks `python manage.py demo` to "fail with a plain message naming the missing
extra when literature.ui is not installed, rather than dying inside Django's app loading," and
names `demo/management/commands/demo.py` as the file to write.

**Chosen**: The guard is a `try/except ImportError` around `import mvp` at the top of
`demo/settings.py`, printing a one-line message and calling `sys.exit(1)` — not code inside
`demo.py`'s `handle()`.

**Why defensible**: `django.core.management.ManagementUtility.execute()` calls `django.setup()` —
which imports every `INSTALLED_APPS` entry, including `mvp`, `django_cotton`, `easy_icons`,
`flex_menu`, `crispy_forms` and `crispy_tailwind` — unconditionally, before `fetch_command()` even
locates and imports `demo.py`. I read the installed Django 5.2 source
(`django/core/management/__init__.py:353-417`) to confirm this ordering. A missing dependency
therefore crashes before any code in `demo.py` runs; nothing written there can intercept it. The
only point early enough is settings-module load, which `execute()` reaches (via
`settings.INSTALLED_APPS`) before calling `django.setup()`. `mvp` is the canary because it is the
first `ui`-only package the front end genuinely needs (README.md) and is a hard dependency of every
other one; catching it there is the earliest point at which a plain, one-line message can be shown
instead of a raw `ModuleNotFoundError` traceback surfacing from deep inside app loading. This
guard applies to every management command, not just `demo` — which is correct given T001 already
requires the `ui` apps to be unconditional in `INSTALLED_APPS`: no command works without them.

**Revisit if**: `demo/settings.py` ever needs to run without the `ui` extra for a legitimate reason
(e.g. a future core-only demo mode) — at that point the apps and the guard both need to become
conditional together, not just the guard.

**ADR:** none — where one guard lives inside one project's settings module; nothing downstream
inherits it.

### D9 — The demo declares a `home` route, and the README documents that the shell needs one
**Ambiguity**: T001–T004 wire the demo to the front end "exactly as README.md documents it" and
T004 asks for the README to be corrected for anything that wiring showed to be missing. Following
the README exactly produces a demo whose root address returns 404 and which writes
`Could not reverse URL for view 'home' in menu item 'home'` to stderr on every page render. The
US1 report flagged the warning as a non-blocking concern for triage rather than treating it as
the drift T004 exists to catch.

**Chosen**: `demo/urls.py` declares `path("", RedirectView.as_view(pattern_name="literature:item-list"),
name="home")`, and README.md's front-end install steps gain the `home` route as a documented step
before the section's "That is every step" claim. `tests/test_demo/test_urls.py` covers all three
observable halves: `home` reverses, the root redirects to the catalogue, and a real page render
logs no reversal failure.

**Why defensible**: django-mvp's `MobileFooterMenu` declares a menu item with `view_name="home"`
(`mvp/menus.py:146`), and the shell renders the sidebar and dock on every page it serves. Every
project using the shell therefore has to supply that route, which makes its absence from the
README's install steps a documentation defect rather than a demo-only omission — precisely the
demo-versus-documentation drift SC-010 names, found the way SC-010 predicts it would be, by wiring
a real project against the documented path. Leaving it as a triage note would have shipped a demo
whose first-tried address 404s and whose navigation carries a dead button, and left the next
project following the README to rediscover both. `tests/urls.py` has the same gap, which is why
the suite stayed green throughout: it renders pages under a URLconf that also never declares
`home`, so no existing test could have caught this.

**Watch**: the reversal warning is written to stderr by django-flex-menus and fails no render, so
only an explicit check catches a regression. The third test asserts on a rendered 200 rather than
on the absence of a message alone — a request that dies before reaching a template logs no warning
either, which is how the first draft of that test passed against the unfixed code.

**ADR:** none — the route is a fact about the demo project, and the documentation gap it exposed
is fixed in place rather than governed.

### D15 — The composite `demo` command is removed; the documented path is three stock commands
**Ambiguity**: None at specification time. FR-003 asked for "one documented command", and T009
delivered `demo/management/commands/demo.py` wrapping `migrate`, `seed_demo` and `runserver`.

**Chosen**: The command is deleted. The documented path is `python manage.py migrate`, then
`python manage.py seed_demo`, then `python manage.py runserver`. The maintainer's instruction,
2026-08-12, after running the demo: the wrapper is unnecessary overhead, and asking someone to run
the seed command explicitly before serving is not too much.

**Why defensible**: the wrapper carried no logic of its own beyond ordering three stock commands
and turning off the autoreloader. Against that, it cost a file, a test class, a line in the CI
workflow and a name that collides with the project package. It also hid the destructive step: a
reader who runs `manage.py demo` has no reason to expect their admin edits to be discarded,
whereas `seed_demo` says what it does at the point they type it. The one-command promise was a
convenience the specification inferred from the issue's phrasing, not a requirement the issue
defended, and the maintainer owns that call.

**Consequences applied**: `spec.md` FR-003, FR-004, SC-001, User Story 1's narrative, independent
test and scenarios 1, 3 and 5 are refined in place with a dated note; the clarification-scan answer
that restated the one-command reading is struck through rather than deleted. The missing-`ui`-extra
guarantee moves off the deleted command's test onto `migrate` — the guard was always in
`demo/settings.py` (D8), so it holds for every step rather than for one composite command. The
held-back CI workflow patch runs the three commands in place of the one. The README's demo section
documents the sequence and states that `seed_demo` is destructive.

**What this gives up, recorded honestly**: the design review's SPEC-001 finding was that no check
ever ran the single documented command. That finding dissolves rather than regresses — there is no
composite command left to go untested — but the shape of the risk survives: the CI guard now runs
the same three commands the README lists, and if the README and the workflow drift apart nothing
notices. SC-010 is the standing check on that, and it is a human reading rather than a machine one.

**ADR:** none — a product call on one project's demo, inherited by nothing.

## Who signs in

From 007, clarification session 2026-08-12 (clarification scan).

- Q: Does starting the demo require creating an account, and does the admin the demo already mounts stay? → A: No account, and yes it stays. The front end's pages are open, which FS-006 already settled, so browsing needs no sign-in and the documented start creates no user. The admin stays mounted as it is today for anyone who wants to poke at the data, and reaching it is not part of the documented path.

From 007.

### D5 — The demo stays open and creates no account; the admin stays as it is
**Ambiguity**: The demo project mounts Django's admin today. Whether the documented start should
create a superuser, and whether browsing should sit behind a login, was unstated.

**Chosen**: No account is created and no page requires a sign-in (FR-005). The admin mount stays
exactly as it is and is not part of the documented path.

**Why defensible**: FS-006 settled that the front end's pages are open by default, with a host that
wants them protected wiring the include behind its own protection, so a demo that demanded a login
would misrepresent the thing it demonstrates. Creating a superuser would also add a second step to
a one-step promise, or else bake a fixed credential into the repository — a pattern worth avoiding
even in a project explicitly labelled as not production. Leaving the admin mounted costs nothing,
was already true before this feature, and gives anyone who wants to alter the demo's data a way to
do it without the demo advertising it.

**ADR:** none — it restates FS-006's access decision for the demo, deciding nothing new.

## The seed catalogue

From 007, clarification session 2026-08-12 (intake).

- Q: Is "a catalogue of real references" a small fixed curated set that ships in the repository and is loaded when the demo starts — genuine published works rather than generated filler, chosen to cover the item types and the shapes that make the pages interesting, on the order of twenty to thirty items and thereafter stable — or should the demo be populated at a scale where volume itself is part of what is shown? → A: The former. Fixed, curated, stable, so a page that changes appearance changed because the code changed.

From 007, clarification session 2026-08-12 (clarification scan).

- Q: The store carries 45 CSL item types, which a catalogue of twenty to thirty items cannot hold one of each. Does the seed catalogue have to cover every type? → A: No. It carries a representative range — the types a research literature collection actually contains — and coverage of all 45 stays where it already lives, in the test suite, which 006's SC-008 already requires to render every one of them. A demo that exists to be looked at is not the right place to assert an exhaustive matrix, and making it one would trade the curated set the intake session asked for against a checklist nobody reads.

From 007.

### D1 — The seed catalogue covers a representative range of item types, not all 45
**Ambiguity**: The intake session settled on a curated set on the order of twenty to thirty
references, chosen to "cover the item types the package supports". The store carries 45 CSL item
types (`literature/choices.py`), so the two halves of that sentence cannot both hold literally: a
set of that size cannot carry one of each and still leave room for the contributor, date and
identifier shapes the same session asked for.

**Chosen**: A representative range — the item types a research literature collection actually
contains — rather than one of every type. Exhaustive coverage stays where it already lives.

**Why defensible**: The exhaustive matrix is already a delivered guarantee somewhere better suited
to it. 006's SC-008 requires every one of the catalogue's item types to render on both pages,
and the test suite holds that assertion today. Repeating it in the demo would buy no new coverage
while spending the demo's entire budget on a checklist nobody browses, and it would push the
curated set past the point where anyone reviews the data as data. The demo's job is to be looked
at. A catalogue of 45 near-identical stub records is worse at that job than twenty-five real ones
spanning the types a reader recognises, and the intake session asked for the second thing. Where
the two readings conflict, the one that serves the stated purpose wins.

**ADR:** none — the specification states the requirement (FR-010) and the reasoning is local to
this feature.

### D7 — `seed_demo` reads its catalogue path from `DEMO_SEED_PATH`, mirroring the demo settings' `DEMO_DB_PATH`
**Ambiguity**: tasks.md T006 requires a test proving that running `seed_demo` "against a catalogue
holding different items leaves only the seeded ones" — i.e. the test must run the command twice
against two different catalogue contents. `seed_demo` (T008) always loads a fixed file,
`demo/seed/catalogue.json`. Overwriting that tracked file from a test, even temporarily, mutates a
repository file mid-run with no safe rollback if the test aborts, and neither `tasks.md` nor
`plan.md` names a parameter for the catalogue path.

**Chosen**: `seed_demo` reads its catalogue path from the `DEMO_SEED_PATH` environment variable,
defaulting to `demo/seed/catalogue.json` — the same shape T001 already established for
`DEMO_DB_PATH`, for the identical reason: a destructive command needs a way for a test to point it
at a scratch file instead of the tracked one. With no variable set, `python manage.py seed_demo`
and `python manage.py demo` behave exactly as if the path were hardcoded.

**Why defensible**: This is a narrower instance of the exact problem T001 already solved for the
database file, solved the same way, so it introduces no new pattern. It touches only
`demo/management/commands/seed_demo.py` (T008's own file) and costs the production path nothing —
the default is unchanged. The alternative (mutating and restoring `demo/seed/catalogue.json` inside
the test) was rejected because a test that dies mid-run would leave the tracked seed file
corrupted, which is worse than one extra environment variable.

**Revisit if**: a later story gives `seed_demo` a `--file` CLI argument for a different reason: at
that point `DEMO_SEED_PATH` should be folded into it rather than the project carrying both.

**ADR:** none — an implementation detail of one management command, mirroring a convention the
sibling command already set.

### D10 — Crossref's CSL content-negotiation export carries its own type slugs, not CSL JSON 1.0.2 values

**Ambiguity**: T012 asked for the curated catalogue to be sourced live via DOI content negotiation
(`curl -sLH 'Accept: application/vnd.citationstyles.csl+json' https://doi.org/<doi>`), which the
task list names as the intended path over hand-writing records. Fetching real
Crossref-registered DOIs this way returns `"type"` values that are Crossref's own internal
taxonomy — `journal-article`, `proceedings-article`, `monograph`, `book-chapter` — not the matching
CSL JSON 1.0.2 values `literature.choices.ItemType` accepts (`article-journal`, `paper-conference`,
`book`, `chapter`). The response's `Content-Type` header does read
`application/vnd.citationstyles.csl+json`, and every other field (title, author, issued,
container-title, DOI) is standard CSL; only `type` carries the mismatch. `from_csl_json_list` would
skip every one of these entries with a `ValidationError` and log them as unrecognised, which
`seed_demo` (T008) turns into a non-zero exit — the catalogue would fail to load at all rather than
merely mis-render.

**Chosen**: normalise `type` against `literature.choices.ItemType` after fetching, keeping every
other field from the negotiated response unedited. The mapping used:
`journal-article` → `article-journal`, `proceedings-article` → `paper-conference`,
`monograph` → `book`, `book-chapter` → `chapter`. DataCite-registered DOIs (the Zenodo and PANGAEA
entries) did not need this — their `type` values (`dataset`, `software`, `thesis`) already match
CSL JSON 1.0.2 directly. One Zenodo software record (`Montani2023`, spaCy) also carried a
duplicated contributor and unsplit full names under `family` rather than `literal` — corrected the
same way, by editing the fetched data rather than discarding the record.

**Why defensible**: the alternative was to treat every Crossref-sourced record as unusable and
fall back to hand-writing CSL JSON from scratch, which is the very practice T012's "source real
CSL JSON rather than writing records by hand" instruction exists to avoid — the risk it guards
against is invented bibliographic *facts* (a title, an author, a date that doesn't correspond to a
real work), not a container-level classification field that Crossref's own transform endpoint gets
wrong. Every substantive fact in each corrected entry — title, authorship, venue, date, identifier
— is exactly what the DOI resolved to; only the CSL type slug was rewritten to the value CSL JSON
1.0.2 (and this package) actually defines, checked against `ItemType.values` for every entry before
the file was committed.

**Watch**: a handful of entries have no DOI at all — a classic text with no assigned identifier
(the catalogue's intentionally bare reference), two trade books whose publishers didn't register a
DOI, a PEP, a blog post, and an encyclopedia entry. These were assembled from public bibliographic
records (Open Library ISBN lookups for the books, the live pages for the PEP and the encyclopedia
entry) rather than DOI content negotiation, since content negotiation has nothing to return for a
work that was never assigned a DOI.

**ADR:** none — a data-curation note about one upstream export format, already covered as a
principle by ADR-0010.

From 010.

### D22 — The guard reaches page 2 by filtering to the dominant language; the seed grows to make that a real narrowing

**T027 (plan.md D-11) asks which of two routes the guard takes to a second page of a narrowed
result**, at a page size of 24: either the demo's search narrows to something broader than 24 of the
(then) 28 references, or the seed grows so a genuine filter still clears a page.

**A search broad enough to leave 25+ of 28 references is a narrowing in name only.** It would move
the pagination link and pass the guard, but it demonstrates nothing about the feature — a reader
watching the demo would see almost the whole catalogue and no evidence the search filtered anything.
FR-033 asks the guard to exercise a search, a filter and a page move *over a narrowed result*, and a
28-of-28-minus-a-few result does not meet that bar.

**Chosen:** grow the seed and make the language filter the one that reaches page 2. T026 already
tags 26 of the (now 31) references `"en"`, dominant by a wide margin over the four other language
values (`de`, `fr`, `es`, `ja`) the remaining five carry. Filtering to `en` leaves 26 references —
more than the 24-item page, so a reader following the rendered "page 2" link lands on a real second
page of 2 references, of a set genuinely narrowed by language. `test_filtering_to_the_dominant_language_still_leaves_more_than_one_page`
(`tests/test_demo/test_seed.py`) pins the invariant — dominant-language count exceeds
`ItemListView.paginate_by`, read from the view rather than typed out — so a later shrink of the seed
fails there rather than surfacing as a mystifying guard failure in `demo/smoke.py`.

Language is the natural filter for this, over type or contributor: a real catalogue is dominated by
one language, T026 is already rewriting this same file for language values, and no single item type
in the seed clears 24 (the largest, `article-journal`, sits at 11 — measured before T026, confirmed
unchanged after, since none of the three new entries are `article-journal`).

**Why defensible:** every pre-existing assertion in `tests/test_demo/test_seed.py` still passes
(T026's own record); the three added entries are realistic CSL JSON of the same shape as the ones
already there — a French relativity paper, a Spanish novel, a Japanese novel — not filler rows built
to pad a count.

**Revisit if:** the seed's item-type distribution changes such that some other filter clears 24 on
its own — at that point the guard could exercise that filter instead without the seed needing this
much language skew, though there is no reason to change it while the language route already works.

**ADR:** none — how the demo's own check reaches a second page, local to the demo data.

## The demo walk

From 007, clarification session 2026-08-12 (intake).

- Q: The test suite already renders the front end's pages, but it does so under `tests/settings.py`, a second wiring maintained alongside the demo project's own. Is the guard's purpose that it exercises the *demo project's* settings, URL configuration and data loading end to end — catching a demo that has drifted from the package while every test stays green — or did you mean something broader that also stands in for the front-end tests? → A: The former. The guard's subject is the project an evaluator actually runs. It is an addition to the test suite, not a replacement for any part of it.

From 007, clarification session 2026-08-12 (clarification scan).

- Q: What must the guard actually confirm, given "its pages still render"? → A: That every page the front end serves is reached through the demo project's own URL configuration over the seeded catalogue, responds successfully, and carries content from the seed rather than an empty shell. A page that returns a success code while rendering nothing of the catalogue is a page that has broken in the way this guard exists to catch.

From 007.

### D3 — The guard asserts on rendered content, not on a status code
**Ambiguity**: "Its pages still render" admits a weak reading — every page returns a success
response — and a strong one.

**Chosen**: Each page must respond successfully *and* carry content from the seed catalogue
(FR-019).

**Why defensible**: The weak reading passes on the exact failure the guard exists to catch. A
catalogue list that finds no items renders perfectly well and returns 200: 006's US-1 requires
an empty catalogue to render an empty-state page rather than an error, so an unloaded or
silently-failed seed produces a healthy-looking green check over a demo that shows nothing. The
same holds for a reference page rendering its record with every section empty. Asserting on a
status code alone would leave the guard reporting on Django's ability to return a response, which
nobody doubts, rather than on the demo's ability to show a catalogue, which is the thing that
breaks. This is the general shape of a check that must be tested against the defect it exists to
catch, which SC-007 makes an explicit obligation rather than an intention.

**ADR:** docs/adr/0018-a-guard-asserts-on-content-not-on-a-status-code.md — every later feature
that extends the demo guard inherits this, so it outlives the feature that found it.

### D6 — The guard reports on every pull request rather than filtering by path
**Ambiguity**: The repository's other workflows filter by path on pushes to the default branch. The
natural instinct is to run the demo check only when something the demo depends on changes.

**Chosen**: The check reports on every pull request (FR-022).

**Why defensible**: This is a lesson the repository has already recorded. `tests.yml` carries an
explicit comment on exactly this point: a path-filtered required check never reports on an
out-of-scope pull request, and a required check that never reports blocks the merge outright. The
demo check is intended to be armed as required, so it inherits the same constraint. Beyond the
mechanics, the set of things the demo depends on is wider than it looks — the package, the front
end, the seed data, the dependency lock, the documented install steps — and a path filter is a
list of guesses about that set which goes stale silently. Arming the check as required in the
branch ruleset is the maintainer's action, noted as an assumption rather than delivered here.

**ADR:** none — a single workflow's trigger configuration, changeable without consequence
elsewhere.

### D11 — The break chosen to prove the guard also turns a pre-existing test red, and the demo's shell offers no narrower one

**Ambiguity**: tasks.md T014 names removing `EASY_ICONS` from `demo/settings.py` as "the cheapest
real example" to prove the guard against (plan.md D-8), and its acceptance criterion is that "the
full test suite still passes" while the guard fails. Making the break and running the suite shows
that is not so: `tests/test_demo/test_urls.py::TestDemoUrls::test_no_page_render_logs_a_menu_reversal_failure`
(landed by D9, part of US1) also spawns a subprocess under `demo.settings` and asserts a real
`Client().get("/catalogue/", ...)` returns 200 without exception — the same call `EASY_ICONS`'s
removal breaks, for the same reason (icons render in the shell chrome on every page). That test
goes red alongside the guard; the suite is not fully green while the break is in place.

I looked for a `demo/settings.py`-only break that the guard's content checks would catch but that
test would not, and could not find one. Every setting that affects rendering visibly enough for
`demo/smoke.py` to notice — `INSTALLED_APPS`, `MIDDLEWARE`, `TEMPLATES`, `ROOT_URLCONF`,
`EASY_ICONS`, `FLEX_MENUS`, `SITE_ID` — is consumed by `mvp/base.html`'s shell chrome (nav, icons,
site name), which every page renders identically, including the catalogue list `test_urls.py`
already exercises. A setting that does not touch the shell (`TIME_ZONE`, `USE_I18N`,
`DEFAULT_AUTO_FIELD`) does not break visibly either, so it would not turn the guard red. T017 is
licensed to edit `demo/settings.py` only, so a break isolated to a page `test_urls.py` does not
visit (a reference or contributor page) was not available within scope.

**Chosen**: Run T017 with the named break anyway, capture both real outcomes — the guard's failing
output and the suite's `1 failed, 1343 passed` — and record the overlap here rather than picking a
break that avoids it artificially or silently reporting a fully-green suite that was not observed.
Reverted immediately; verified with `git diff`/`git status` before moving on.

**Why defensible**: SC-007's demonstration is still real — a wiring break that leaves every
existing fixture untouched (`tests.settings` never loads `demo`, D-10) does fail the guard, which
is the capability SC-007 asks for. What's false is the narrower T017 wording that the *whole* suite
stays green for *this specific* break: one pre-existing test happens to render the same page
through the same subprocess mechanism, for a different stated reason (catching a menu-reversal
warning, not settings drift), and catches this break as a side effect. That is a fact about the
current test suite's coverage, not a defect introduced by this story, and prohibits me from
"fixing" it by editing that test (out of scope, not authored here) or by picking a different break
just to make the report read clean.

**Watch**: if a future story adds a `demo/settings.py`-only break scenario, check whether
`test_urls.py`'s render-any-page assertion already covers it before treating the guard's catch as
novel.

**ADR:** none — evidence recorded for one task's acceptance, superseded by its own addendum.

#### D11 addendum — a break that does satisfy both clauses (added when the stories were combined)

D11's search was constrained to `demo/settings.py`, which T017 licensed. Widening it by one file
finds the demonstration T017's wording asks for. Removing the `call_command("seed_demo")` line from
`demo/management/commands/demo.py` — that is, breaking the one documented command's seeding step —
was run when the stories were combined, with these observed results:

- The guard fails: `demo/smoke.py` reports `/catalogue/ [200]: no reference link on the catalogue
  list — the seed did not load`, exit 1. The page itself is healthy and returns 200, so this is the
  FR-019 scenario, not a crash.
- The full suite stays green: `1344 passed`. `TestDemoCommand` asserts only the missing-`ui`-extra
  failure message, and no test anywhere asserts that `manage.py demo` seeds, so nothing in `tests/`
  observes the break.

Reverted immediately; `git status` and `git diff` clean before committing.

This is the stronger demonstration on its own terms as well as its wording: the break is in the
command that FR-003 makes the feature's headline requirement, and the thing the guard catches is
exactly the drift the whole story exists for — a demo that no longer shows anything while every
test passes. D11's finding about `EASY_ICONS` stands as recorded and remains true; the correction is
to the choice of break, not to the first reading of the overlap. `tasks.md` T017's named example
is superseded by this one.

### D12 — the guard's workflow file cannot land on this branch

**Ambiguity**: US3 delivers `.github/workflows/demo.yml`, and the branch is pushed by an app
installation that does not hold the `workflows` permission. GitHub rejects the push outright:
`refusing to allow a GitHub App to create or update workflow .github/workflows/demo.yml`.

**Chosen**: The file is kept off the branch and applied separately under maintainer credentials.
It is written, `actionlint`-clean and simulated end to end locally, and is preserved verbatim as a
patch outside the repository. 006's CI change (its T005) was handled the same way.

**Why defensible**: the automation's lack of `workflows` write is deliberate — workflow files
define the checks its own work must pass, so an identity that can rewrite them can disable its own
checks. Widening the permission to land a guard would defeat the guard.

**Consequence for this PR**: SC-007's demonstration and the guard script itself are on the branch
and verified; the workflow that runs it in CI arrives with the maintainer's push, and arming it as
a required check in the branch ruleset is a repository-settings action either way.

**ADR:** none — this is a repeat of a recorded standing policy, not a new decision.

From 008.

### D16 — Changing `test_smoke.py`'s cookie-jar monkeypatch is in scope for the write walk

**Ambiguous:** `tests/test_demo/test_smoke.py`'s `TestUnauthenticatedWalk` predates this story and is
not a test I authored — the general rule is never to modify a test I did not write.

**Chosen:** updated its two tests to monkeypatch `urllib.request.OpenerDirector.open` instead of the
module-level `urllib.request.urlopen`, with no change to what either test asserts.

**Why defensible:** plan.md D-9 requires the write pass to reuse one cookie jar across the whole
walk — a CSRF cookie set while GETting a form page has to still be attached on the POST back to it,
which two independent `urlopen` calls cannot do. `DemoWalk._get` therefore now reads through
`self.opener` (an `OpenerDirector` built in `__init__`), and the two tests that stub the HTTP layer
have to stub the thing that layer now is, or they no longer test what `_get` actually calls. This is
the same class of change T001 made to this file's sibling assertions, under the same rule
(constitution Article I): a pre-existing test may change when a recorded decision requires it, and
the decision has to be on record rather than improvised. D-9 is that decision; this entry is the
record for the second test file it touches. Both tests keep their names, their fixtures and their
exact assertions — `test_a_redirect_to_a_login_page_fails_the_check` still expects
`SmokeCheckFailed` with `"login page"` in the message, `test_a_page_served_without_a_login_returns_its_body`
still expects the fetched body back unchanged.

**Revisit if:** never, short of the walk dropping the shared-opener requirement entirely.

**ADR:** none — a test mechanism this story's own design required; nothing downstream inherits it.

From 010, clarification session 2026-08-20 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: The demo's guard pins a pagination link's exact address, and the upstream fix changes that address. What happens to it? → A: The guard's expectation moves with the fix, and the guard grows to walk a search and a filter, so that a page move that loses them fails the build.

From 011.

### D15 — The fixture's failing entry fails on an oversized `address`, not an unmapped type

**Ambiguous:** T301 asks for "at least one [entry] that does not" convert, without saying what
should make it fail. Several shapes were available: an unrecognised BibTeX entry type, a malformed
identifier, an unresolvable date.

**Chosen:** the failing entry (`ImportFixtureGamma2022`) is a well-formed `@article` whose `address`
field is 331 characters — over `Item.publisher_place`'s 255-character limit (`literature/models.py`).

**Why defensible:** every other shape recovers rather than fails. An unrecognised entry type maps to
the CSL `document` fallback (`ENTRY_TYPE_TABLE`, `bibtex.py`) rather than failing the entry; a
malformed DOI or ISBN is preserved under `custom` rather than raising (`bibtex.py`
`to_csl_json`'s identifier branch); an unparseable date falls to CSL's `literal` slot. The only path
that reaches `EntryResult.FAILED` for BibTeX is `Item.full_clean()` raising inside
`from_csl_json` (`literature/importers/base.py::import_entry`) — a value that maps cleanly to a
Django field but does not fit it. `address` (→ `publisher-place` → `Item.publisher_place`,
`max_length=255`) is a plain scalar field with no cleaning step of its own, so an oversized value
is the shortest path to a real, uncontrived failure: something a real `.bib` export could plausibly
carry (a full institutional address line) and something the importer cannot recover from, reported
as `"Ensure this value has at most 255 characters (it has 331)."` — a reason a reader can act on,
which is what `walk_import` (T304) asserts against.

Confirmed by running the fixture through `BibTeXFormat().import_file()` directly against a migrated
test database before writing `walk_import`: two entries `CREATED`, the leading `%`-comment header
`SKIPPED` (bibtexparser's own handling of text outside any entry, harmless to the report), and
`ImportFixtureGamma2022` `FAILED` with exactly that reason.

**Revisit if:** a future importer contract adds field-level cleaning for every scalar (not only
identifiers), at which point an oversized `address` might also start recovering rather than failing,
and the fixture would need a different failure shape.

**ADR:** none — the shape of one test fixture, chosen so its failure is about a field limit rather than about a mapping this package deliberately does not enforce.

From 012.

### D18 — The three flows were already reachable; only the guard and the demo's own doc needed work

**Self-resolved, at T027.** FR-042 asks the demo's seeded catalogue to reach crediting a
contributor, dating a reference and identifying a reference by following links from pages it
already serves. `item_form.html` has rendered all three related-row sets since T005, and the demo
mounts `literature.ui.urls` with no wrapping authentication (`tests/test_demo/test_smoke.py`'s
`TestPatternPrefix`) — the catalogue's own Add and Edit links already lead to a page carrying every
field the three flows need. T027 is therefore a finding, not a build task: no view, template or URL
changed, and `tests/test_demo/test_smoke.py::TestRelatedRowFieldsOnTheEditPage` asserts the finding
rather than a new capability, probed by removing the inline-formset loop from `item_form.html` and
watching it fail before restoring the loop untouched.

T028's guard is `DemoWalk.walk_related_rows` (`demo/smoke.py`), added beside `walk_write_pass`
rather than folded into it: each of the three additions is its own POST against a reference the
walk creates and removes for itself, so a broken flow is named on its own step (SC-008) instead of
one submission where a second flow's success could mask the first's failure. Wired into `run()`
after `walk_write_pass` for the same reason `walk_write_pass` itself runs before `walk_import` —
`walk_import` is the one step that deliberately leaves references behind, and every check ahead of
it depends on the catalogue still holding only what the seed put there.

T030's "docs/ gains the demo's coverage" turned out to mean no new docs/ page: the three flows
already have their own how-to pages (`docs/crediting-contributors.md`, `docs/dating-a-reference.md`,
`docs/identifying-a-reference.md`, all landed by T012/T019/T026 and already in `docs/index.md`'s
table of contents), and the demo's own coverage has always lived in README.md's "Try it: the demo
project" section, not in `docs/` — the precedent T010 and T024 set for the import feature. That
section's own paragraph is what T030 updated, naming the three flows and linking each to its how-to
page, the same way it already named Add/Edit/Delete/Import.

**ADR:** none — a finding about what earlier stories had already built, plus a note of where the demo's own coverage lives. Nothing to carry forward.

## Keeping the demo out of the package

From 007.

### D13 — FR-024 is a closed set, not a list of forbidden package names

**Ambiguity**: FR-024 forbids "anything existing only for the demo" from reaching an installing
project. No such package exists today — `demo/` imports nothing beyond `literature` and Django —
so there is no name to deny, and a denylist written against an empty set guards nothing.

**Chosen**: pin both dependency lists to their exact current contents. Any addition to
`[project] dependencies` or to the `ui` extra fails the assertion, whatever the newcomer is for.

**Why defensible**: the requirement is about a category, not a package, and a closed set is the
only form that covers a category whose members are not yet known. It also needs no fixture data
and no maintenance of a name list that would go stale the first time someone invented a new way
to depend on something.

**Consequence**: a legitimate new runtime dependency fails this test and the author has to add it
to the assertion. That is the intended cost — it makes widening the package's dependency surface
a deliberate, reviewed edit rather than a line nobody notices in a diff. The class name and
docstring say so, so the failure is self-explaining.

**ADR:** none — a test-design choice inside one story, with no consequence outside the module
it lives in.

### D14 — the `packages` declaration is verified as a proxy, and the proxy was checked

**Ambiguity**: US4's acceptance scenario says the *built distribution* is inspected. T019 asserts
on `pyproject.toml` instead. An assertion about a declaration is only as good as the claim that
the declaration determines the artefact, and no test in the suite makes that claim.

**Chosen**: keep the assertion where it is — a test that shells out to `poetry build` costs
seconds on every run and needs a build backend wherever the suite runs — and check the proxy once,
directly, when the stories were combined.

**Evidence**: built both artefacts on the merged branch. The wheel holds `literature/` and its
dist-info; the sdist holds `literature/`, `pyproject.toml`, `README.md`, `LICENSE`, `PKG-INFO`.
Neither carries `demo/` or `demo/seed/catalogue.json`. Adding `{include = "demo"}` to the
declaration and rebuilding put `demo/__init__.py`, both management commands and
`demo/seed/catalogue.json` into the wheel. The declaration determines the artefact, and the
assertion catches the edit that would change it.

**Consequence**: SC-009 is demonstrated rather than inferred. If the build backend or its
configuration ever changes, this check is the one to repeat.

**ADR:** none — a verification method applied once at convergence, not a rule anything follows.

## The picker and the demo

From 013.

### D4 — No offer to add, and no demo form

**Decided at review, 2026-10-26.** The draft carried two further stories: offering the catalogue's
add page when a search finds nothing, and a form in the demo project using both pickers. Both
were taken out at the specification's review as not wanted for now. A search that finds nothing
says so and offers nothing further.

Leaving the demo out departs from the constitution's Article XII, which keeps the demo current
when integration patterns change. The picker is covered by the package's own tests and its
documentation instead, and adding it to the demo is a later change.

**ADR:** none — a scope decision for this feature, recorded here.

## Test fixtures and where they come from

From 004, clarification session 2026-08-04 (clarification scan).

Resolved against the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: "No entry is refused for a reason that normalization resolves" cannot be measured against an unnamed body of files, and the roadmap asks for tests over representative real-world files. What establishes it? → A: A corpus committed to the repository: fixture files built to reproduce the malformations real exports contain, plus a genuine export per dialect from a mainstream reference manager, carrying only bibliographic metadata and nothing personal. Acceptance is judged against that committed corpus, so it is reproducible and needs no network. Bibliographic metadata is factual and raises no licensing question.

From 004.

### D6 — Acceptance rests on a committed corpus

A criterion reading "no entry is refused for a reason normalization resolves" cannot be measured
against an unnamed body of files, and the roadmap asks for tests over representative real-world
files without saying where those come from.

Resolved as a corpus committed to the repository: constructed fixtures isolating one malformation
each, a genuine export per dialect from a mainstream reference manager, and one file large enough
that a whole-file conversion would be visible.

Neither kind of file is sufficient alone. Constructed fixtures only ever test the malformations
somebody thought of, which is the weakness that makes real exports worth having. Real exports on
their own make a failure hard to localise. Together they give a reproducible corpus that needs no
network, where a failure points at the rule it broke. Bibliographic metadata is factual, and
stripping anything personal out of an export leaves nothing raising a licensing or privacy question.

### D9 — One half of the real corpus is not genuine

The specification asks for a genuine export per dialect. The classic BibTeX half is genuine:
`real_crossref_classic.bib` came from Crossref by content negotiation, and it earned its place
immediately by carrying quirks nobody would have constructed, uppercase `ISSN` and `DOI` field names,
bare `month=July` macros, `&amp;` entities in titles, and real Unicode en-dashes in page ranges.

The BibLaTeX half is not. Producing a genuine Zotero or JabRef export needs the tool, which is not
available here, so `constructed_biblatex.bib` is written to follow those exporters' conventions and
is named to say so rather than claiming provenance it lacks. The fixtures README states it plainly.

Recorded rather than quietly accepted, because it is a real gap in the acceptance evidence: the whole
argument for real exports is that they carry what nobody thought to construct, and a constructed file
cannot do that by definition. Replacing it with a genuine export is worth doing whenever one can be
supplied.

From 005, clarification session 2026-08-05 (clarification scan).

Resolved against the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: Acceptance rests on genuine exports from EndNote, Web of Science, and Scopus. EndNote is licensed software and the two databases need institutional subscriptions. What happens if an export cannot be obtained? → A: Sample exports the producers and third parties publish count as genuine, since what matters is that the file was written by the producer rather than by this project. Where no genuine file can be obtained for a producer, its coverage rests on a fixture built from that producer's published tag documentation, and the specification records which producers are evidenced that way. A constructed file is never presented as a genuine export.

From 005.

### D8 — A genuine export is one the project did not write


**Ambiguity**: Acceptance rests on genuine exports, but EndNote is licensed software and both
databases need institutional subscriptions.

**Chosen**: Files the producers or third parties publish count as genuine, because what matters is
that the producer's own code wrote the file. Where no genuine file can be obtained for a producer,
its coverage rests on a fixture built from that producer's published tag documentation, and the
*Verification corpus* section records which producer that applies to.

**Why defensible**: It keeps the criterion honest in both directions. A constructed file is never
presented as a genuine export, so the corpus never overstates what has been proven, and the feature
is not blocked on a subscription the project may not hold.

**ADR:** docs/adr/0010-a-genuine-fixture-is-one-this-project-did-not-write.md

### D28 — The chapter-with-editors case is substituted: both genuine sources are GPL-3.0


**Ambiguity**: T002 asked for the licences of the two corpora holding genuine chapter records to be
checked, and the case vendored where the licence permits or reproduced as a constructed fixture
otherwise. Neither outcome was recorded, and research.md R10 carried both entries as "licence to be
confirmed".

**Checked 2026-08-05**:

- `ESHackathon/CiteSource` — **GPL-3.0**. Its `vignettes/benchmark_data/Search1_1.ris` holds 24
  `CHAP` records whose editors are `ED`, which is the confirmation R4 wanted for Web of Science's
  non-canonical tag. The repository declares no separate data licence, so the fixtures are GPL-3.0
  along with the R package.
- `tributetotobler/bibliotobler` — **GPL-3.0**. Its `data/scopus.ris` holds two `CHAP` records, and
  neither carries an editor tag of any kind, which is consistent with Scopus not exporting one.
- `JabRef/jabref` — **MIT**, and R10 named it as a fallback. Its RIS fixtures are hand-written
  parser-stress files (`kmptne`, `Testing Book Title`) rather than producer output, so they are not
  genuine under FR-030's own definition, and its Scopus fixture carries no chapter record.
- The vendored CC0 corpus — all twenty-five baselines scanned, every `TY` is `JOUR` or `EJOUR`. The
  gap is the corpus's, not the EndNote file's alone.

**Chosen**: Neither GPL-3.0 file is vendored, because this package ships under MIT and copyleft
fixtures would carry their terms into the distribution. The case is reproduced as
`tests/data/ris/constructed/chapter_with_editors.ris`, in EndNote's shape — alphabetical tags after
`TY`, unindented `KW` continuation lines, a trailing `ID`, no byte-order mark — because EndNote is
the producer whose genuine file leaves the gap. `spec.md`'s *Verification corpus* section, the
constructed corpus README and `genuine/SOURCE.md` all record the substitution, and R10's two
unconfirmed bullets now carry their determinations.

**Why defensible**: FR-030 anticipated exactly this and says what to do — a constructed file is
never presented as a genuine export, and the specification records what rests on one. The mapping the
fixture exercises comes from the format's published reference-type matrix (research R4), not from a
licensed file, so nothing of the GPL corpora is reproduced here beyond the fact, checkable by anyone,
that Web of Science writes `ED` and Scopus writes no editor tag. Reading a licensed file to confirm
which tag a producer emits is not redistribution of it.

**Also settled**: US-1's `A2`-as-editor-on-`CHAP` mapping is now exercised against a chapter for the
first time. It was previously asserted only through synthesised single entries, since the genuine
corpus has no chapter in it.

**Revisit if**: a permissively-licensed genuine chapter export turns up — a Zotero or Mendeley
export under CC0 or MIT would do. The fixture is then replaced by the real file and this section
loses its substitution note. Also revisit if `ED` support (T024) needs a Web of Science chapter of
its own: the same reasoning applies, and it needs its own constructed fixture rather than the
GPL file.

**ADR:** docs/adr/0013-no-copyleft-fixture-enters-this-package.md

### D36 — The equivalence task's corpus: genuine equivalence where it exists, constructed where it does not


**Ambiguity**: D35 reported T028 blocked and was right to. The three files T028 names do not hold
the same references. Verified independently before ruling: zero DOI overlap across
`genuine/{endnote,scopus,webofscience}.ris`, reproduced by fetching all eighteen RIS baselines
`asreview/citation-file-formatting` publishes and comparing every pair by DOI and by normalised
title.

That check also settled which of D35's three exits is available, and none of them was quite right.

**What upstream actually publishes.** One matched set of ten references, exported through **EndNote,
Embase, EPPI-Reviewer, Mendeley, RefWorks and Zotero** — all ten DOIs identical across those six
files. **Scopus and Web of Science publish different reference sets**, sharing nothing with the
matched set or with each other. A separate 100-record medical `_baseline.ris` shares nothing with
any of them. Repo licence confirmed CC0-1.0 at the same time.

So D35's exit (1), re-vendor a matched trio, is impossible for these three producers rather than
merely unattempted — and the vendoring at T001 was faithful. What was wrong is research.md R10, and
`5e22af7`'s commit message repeated R10's claim rather than making its own.

**Chosen**: SC-005 stands unchanged in what it asserts. Its evidence is rebuilt in two halves.

- **Genuine cross-producer equivalence** over `genuine/endnote.ris` and a newly vendored
  `genuine/mendeley.ris` — two real producers, the same ten references confirmed by DOI, both CC0
  from the same corpus. This is evidence the specification claimed while planning and never actually had.
  It carries real divergences for T028 to assert explicitly: EndNote packs two ISSNs into one `SN`
  where Mendeley emits none, and initial punctuation differs (`Brownstein, C. D.` against
  `Brownstein, C D`).
- **Scopus and Web of Science**, the two supported producers with no matched genuine export, covered
  by `constructed/equivalence_scopus.ris` and `constructed/equivalence_webofscience.ris`. Both were
  derived mechanically from `genuine/endnote.ris`'s ten records, carrying only the fields SC-005
  judges, re-encoded in each producer's conventions **taken from that producer's own genuine file**
  rather than from documentation. No identifier is invented: neither fixture carries a Scopus record
  URI or a `WOS:` accession number, because those would have to be fabricated rather than re-encoded.

**Why defensible**: this is D28's substitution rule applied a second time, and the rule is the
specification's own — where a genuine file cannot be obtained for a case, the case rests on a
constructed fixture and *Verification corpus* names it. Two things make it stronger than a bare
substitution. The genuine half now exists where before there was none, so the change raises the
evidence SC-005 rests on rather than lowering it. And the constructed half is deliberately narrow:
it proves that Scopus's and Web of Science's **encodings** do not change the result, which is the
only thing a constructed file can honestly prove, while their **genuine** files keep carrying every
producer-convention test in T024–T027, which is the stronger evidence and was never in question.

The alternative — amending SC-005 to name only producers with matched genuine exports — was
rejected. It would drop the two producers this feature exists for from the one criterion that tests
producer-agnosticism, to accommodate a corpus limitation, and SC-005 was approved by the maintainer.

**Corrected in the same change**: research.md R10 (the source of the error), spec.md *Verification
corpus* and its Refinements entry, `genuine/SOURCE.md`, `constructed/README.md`, and T028's own
acceptance text. Nothing already merged breaks — US-1 and US-2 pin values from `genuine/endnote.ris`
and the negative corpus, and this change only adds files.

**ADR:** docs/adr/0014-equivalence-is-proved-over-the-material-that-exists.md

*(This verdict was first written as a declination — "a corpus correction, not a design decision" —
and is corrected here. The correction to `genuine/SOURCE.md` is indeed local, but the rule that
resolved it is not: what an equivalence claim may rest on when the genuine material is only partly
matched binds every future corpus in this package, and the construction rules that keep it from
becoming circular are not obvious. It is the same rule ADR-0013 states for a licence-blocked case,
applied a second time, which is itself the evidence that it generalises.)*

## The translation catalogue

From 001, clarification session 2026-04-09 (i18n).

- Q: Should `locale/` directory bootstrapping (creating the `en` `.po` catalog and ensuring `makemessages` runs cleanly) be included in this feature's scope? → A: Yes — include `locale/` setup in this feature. Create `literature/locale/en/LC_MESSAGES/`, run `makemessages` to generate the initial `django.po` stub, and commit it alongside this feature's Python i18n changes. This satisfies Principle VII's requirement that the package ships a `locale/` directory from the first i18n-compliant feature onward.

- Q: Should the constitution's Principle VII Testing sub-section (which mandates a locale-activation integration test) be amended to match the project-level decision that runtime i18n testing is not required? → A: Yes — amend constitution to v2.1.1 (PATCH). Replace the locale-activation integration test requirement with a `makemessages` clean-run CI gate and code-review enforcement. The spec clarification is the correct stance; the constitution must stay consistent.

## Where the code differs

What the code on the default branch does where the text above says otherwise. Each point names the decision or section it qualifies.

### Starting the demo

- **The documented steps are more than the three stock commands** (007's FR-003, D2 and D15). `docs/ui/installation.md` ("Try the demo project") and `docs/contributing/development-environment.md` ("Run the demo project") list `npm install` and `python manage.py mvp_tailwind build` before `migrate`, `seed_demo` and `runserver`, all through `uv run`. The demo's stylesheet is built from every installed app that names a Tailwind stylesheet (`demo/templates/base.html` overrides django-mvp's `styles` block; `MVP_TAILWIND` in `demo/settings.py`), because django-mvp-tables ships its table rules only that way. The `Demo` workflow (`.github/workflows/demo.yml`) runs `migrate`, `seed_demo` and `runserver --noreload` and builds no stylesheet; the walk reads markup, not styles.
- **The steps are documented in two places, not one, and not in the README** (007's FR-008, User Story 1 scenario 5; R2, D9 and D15 name the README). Both pages above carry them. The workflow's comment still points at the README (https://github.com/FAIR-DM/django-literature/issues/191).
- **The `demo` command is gone** (R4, D8, D11's addendum). D15 removed it; the missing-`ui`-extra stop lives in `demo/settings.py` and holds for every command, tested through `migrate` (`tests/test_demo/test_commands.py::TestMissingUIExtra`). The message names both `pip install django-literature[ui]` and `uv sync --extra ui`.
- **The `home` route's step is on the web interface's installation page**, not in the README (D9): `docs/ui/installation.md` documents `path("", RedirectView.as_view(pattern_name="literature:item-list"), name="home")` and why the shell needs it. `demo/urls.py` declares it after mounting the catalogue with django-mvp's `mount("catalogue/", literature, main=True)`, `literature` being a `LiteratureApp()` (`literature/ui/mounted.py`), beside `mvp.urls` (the development sign-in and the Account Center) and the admin. `FLEX_MENUS` declares only the `sidebar` renderer: django-mvp 0.48 removed the mobile dock (R2 lists `sidebar` and `dock`).
- **The demo has its own user model** (R1): `demo/models.py` `User` adds django-mvp's `PreferencesMixin`, and `AUTH_USER_MODEL = "demo.User"`. Live reload (`django_browser_reload`, `django_watchfiles`) is installed only when the development tools are.

### Who signs in

- **Writing asks for a sign-in, and the seed step creates accounts** (007's FR-005, scan Q4 and D5; 008's US-4 scenario 4 and FR-033; 012's US-4 scenario 4 and FR-044). ADR 0036 settled that writing asks for a model permission. `seed_demo` (`demo/management/commands/seed_demo.py`) creates or resets `editor.user`, holding `add_item`, `change_item` and `delete_item` (`seed_editor`), and `regular.user` with no permission, `staff.user` and `super.user` (`seed_standard_accounts`), all with the password `password`. Reading still needs no account. The walk signs in through django-mvp's development sign-in, `/account/login/` (`LOGIN_URL = "account_login"`; `demo/smoke.py` `SIGN_IN_PATH`, `DemoWalk.sign_in`), not through the admin, which stays mounted. The comment on `EDITOR_USERNAME` still says the admin's login page is the demo's only one.

### The seed catalogue

- **The seed has grown** (D22's 31 references; 010's R8 counted 28 with no language). `demo/seed/catalogue.json` holds 40 references of 13 item types, 36 carrying a language: 32 English and one each in German, French, Spanish and Japanese. `tests/test_demo/test_seed.py` pins its shape, including that filtering to the dominant language still leaves more than the catalogue's 24-per-page (`ItemListView.paginate_by`).

### The demo walk

- **The workflow is on the default branch and installs with uv** (R6, D12). `.github/workflows/demo.yml` runs `uv sync --locked --extra ui` on Python 3.13, seeds a scratch database through `DEMO_DB_PATH`, waits for the catalogue with a bounded 30-second poll and runs `demo/smoke.py`. The other workflows call the shared workflows at `django-mvp/shared` v0.8.0, and the test suite installs the front end through the `dev` dependency group, which includes the `ui` extra, rather than through an extras argument.
- **Pushes to `main` are path-filtered** (007's FR-017 asks for every change landing on the default branch): the workflow runs on a push only when `demo/`, `literature/`, `pyproject.toml`, `uv.lock` or the workflow itself changed. Pull requests are not filtered (FR-022, D6). Unlike the shared workflows, it does not skip draft pull requests.
- **The walk does more than browse**: from the catalogue list it checks a search, a filter and a page move over a narrowed result (`walk_narrowed_catalogue`), a reference page and a contributor page (`walk_to_contributor`), that a visitor not signed in is offered no Add or Import action, then signs in and creates, corrects and removes a reference (`walk_write_pass`), credits a contributor, dates and identifies a reference (`walk_related_rows`) and previews and confirms an import of `demo/seed/import-sample.bib` (`walk_import`). It does not open the citation bar or the downloads of a reference page, the find box, a journal's or publisher's page, or the picker.
- **Test names moved** (008's D16, 012's D18). `DemoWalk._get` is now `DemoWalk.get`, reading through `DemoWalk.fetch` and the shared opener. The two tests D16 names are in `tests/test_demo/test_smoke.py::TestLoginRedirect`, no longer `TestUnauthenticatedWalk`. `TestRelatedRowFieldsOnTheEditPage` is gone. The how-to pages D18 names (`docs/crediting-contributors.md`, `docs/dating-a-reference.md`, `docs/identifying-a-reference.md`) were folded into `docs/ui/add-and-edit-form.md` when the documentation was reorganised (https://github.com/FAIR-DM/django-literature/issues/188), and the demo's own section moved from the README to the two pages named above.
- **Re-running the walk on the same database is not supported**: `walk_import` leaves its two references behind, as 011's D15 and the comment in `import-sample.bib` say, and `docs/contributing/tests-and-checks.md` tells a contributor to run `seed_demo` again after a walk.

### Keeping the demo out of the package

- **The build backend is hatchling, not Poetry** (R7, D14). `pyproject.toml` declares `[tool.hatch.build.targets.wheel] packages = ["literature"]` and the sdist includes `/literature`, `/README.md` and `/LICENSE`. `tests/test_ui/test_packaging.py::TestOnlyLiteratureIsPackaged` asserts the wheel's declaration.
- **The closed-set test D13 describes is not in the suite.** `tests/test_ui/test_packaging.py::TestDjangoMVPIsOptOnly` asserts that django-mvp is declared only in the `ui` extra; nothing pins the dependency lists to their exact contents.

### Test fixtures

- **The fixtures are where the text says.** `tests/fixtures/bibtex/` holds `real_crossref_classic.bib` (genuine) and `constructed_biblatex.bib` (constructed, named so), described in its `README.md`; `tests/data/ris/genuine/` holds `endnote.ris`, `mendeley.ris`, `scopus.ris` and `webofscience.ris` with `SOURCE.md`; `tests/data/ris/constructed/` holds `chapter_with_editors.ris` and the two equivalence files among the constructed fixtures listed in its `README.md`; `tests/data/ris/negative/` holds the files that are not RIS, with `SOURCE.md`.

### The picker and the demo

- **Still no demo form uses the picker** (013's D4): nothing in `demo/` uses `literature.ui.picker`.

### The translation catalogue

- **No check runs `makemessages` on a change** (001's i18n answer amending the constitution; Article VIII asks for it). No workflow in `.github/workflows/` runs it. Run by hand over the package source on this branch, `makemessages -l en` exits cleanly and leaves the shipped catalogue `literature/locale/en/LC_MESSAGES/django.po` with the same messages.
