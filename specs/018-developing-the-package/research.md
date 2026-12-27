# FS-018 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/007-runnable-demo-project/research.md (the whole file: its opening paragraph and R1 to R8)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/research.md (R8, no demo reference carried a language; also FS-008's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/research.md (R5, the demo walk could not post a file; FS-014 holds the rest of the file)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/research.md (R10, the RIS verification corpus and its licence; also FS-005's)

Each section below keeps the FR-, SC-, US-, D- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 007 (the runnable demo project), 010 (searching and filtering the catalogue), 011 (importing a file through the web interface) or 005 (importing RIS). A T-number names a task in that old specification's task list, its `tasks.md`; a D-number with a hyphen (D-1, D-8) or "the plan" refers to its `plan.md`; neither file is carried over. Where old text names another old specification's numbered item, such as 006's SC-008, the old specification is named by its number (006, browsing the catalogue); where it names an old specification as a whole by an FS number, the number is the current specification holding the same material. Bare issue numbers (#46) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`. Line references are to the tree as it was when each section was written. Text that no longer matches the code is kept as it was; "Where the code differs", at the end of [decisions.md](decisions.md), says what the code does now.

## How this research was done

From 007.

Phase 0. Each entry states the unknown, what was found in the codebase or the documentation, and
the resolution the plan builds on. Nothing here is speculative: every claim names the file it came
from.

## The demo project

From 007.

### R1 — What the demo project is today

`demo/` already exists and is tracked: `demo/__init__.py`, `demo/settings.py`, `demo/urls.py`. Its
settings install the core `literature` app and nothing else — no `literature.ui`, no django-mvp, no
`django.contrib.sites`. Its URL configuration mounts Django's admin and nothing else.
`manage.py` at the repository root already defaults `DJANGO_SETTINGS_MODULE` to `demo.settings`, so
the entry point exists and works today. `demo/db.sqlite3` is present locally and untracked
(`.gitignore` lines 63–67 cover `db.sqlite3` and `/*.sqlite3`).

**Resolution**: this feature grows the existing project rather than creating one. The gap is
everything above the admin: the front end is not installed, no data is loaded, and no command
starts it.

### R2 — What the demo's settings must contain

The README documents the complete install path for the front end at lines 93–220: the `ui` extra,
nine `INSTALLED_APPS` entries in a stated order (`mvp` before `crispy_tailwind`, because django-mvp
overrides a crispy-tailwind template and first-declared wins), `django.contrib.sites` with a
`SITE_ID`, `CurrentSiteMiddleware`, and a namespaced URL include. `tests/settings.py` is a working
instance of the same wiring and additionally documents three things the README's prose covers less
directly, each with the failure it prevents:

- `STATIC_URL` must be set: `mvp/base.html` loads its stylesheet with `{% static %}`
  unconditionally, and `django.contrib.staticfiles` being installed is not enough on its own.
- `EASY_ICONS` must configure a `default` renderer with `mvp.utils.BS5_ICONS`, or any page using
  `<c-icon>` — which `mvp/base.html` does — raises `ImproperlyConfigured`.
- `FLEX_MENUS` must declare the `sidebar` and `dock` renderers, or `mvp/base.html`'s chrome raises
  `ValueError` at render time.

**Resolution**: FR-002 requires the demo to wire the front end the way the documentation tells a
host to. The demo's settings follow the README's steps, and the three items above are part of what
a working install needs. Where the demo needs something the README does not state, the README is
the thing that is wrong — the discrepancy is fixed there rather than papered over in the demo, which
is what makes SC-010 checkable rather than aspirational.

### R4 — What the one command does, mechanically

The repository has no task runner. There is no `tasks.py`, no `Makefile`, and `pyproject.toml`
declares no script entry points — only `manage.py`, which already points at `demo.settings`.

**Resolution**: the one command is a Django management command, `python manage.py demo`, which
migrates, loads the seed and starts the server. It requires adding `demo` to the demo project's own
`INSTALLED_APPS` so Django discovers `demo/management/commands/`, which is ordinary Django project
structure and changes nothing about the package.

The loading half is split out as its own command, `seed_demo`, for one reason that matters: the
guard needs to seed without starting a server, and a guard that reaches into the internals of a
command built for humans is a guard that breaks when the human-facing command changes. Two commands,
one of which calls the other.

## The seed catalogue

From 007.

### R3 — How the seed catalogue is loaded

`literature/converters.py` exposes `from_csl_json(data: dict) -> Item` (line 404) and
`from_csl_json_list(data: list[dict]) -> list[Item]` (line 525), the package's own CSL JSON entry
points. The constitution's Article IX makes CSL JSON 1.0.2 the canonical interchange format and the
authoritative reference for item types, name variables and date variables.

The alternative is a Django fixture loaded with `loaddata`.

**Resolution**: the seed catalogue is a CSL JSON file loaded through `from_csl_json_list`. Three
reasons, in order of weight:

1. A CSL JSON file is the real thing. A DOI resolver hands out CSL JSON directly, so each seeded
   reference can be sourced rather than invented, which is what FR-009's "genuine published works"
   asks for and what a fixture would quietly make impossible to verify.
2. A fixture encodes primary keys, content-type ids and the exact current field set. It breaks on
   schema change in a way that looks like a demo failure rather than a stale fixture, and keeping it
   current is manual work at every migration. CSL JSON is defined by an external standard the
   package already tracks.
3. Loading through the package's own converter means the demo exercises an import path on every
   start, so the guard covers more of the package for free. Article XII asks the demo to demonstrate
   import as well as browsing, and this is the cheapest honest version of that.

The cost is real and worth stating: an importer bug now breaks the demo. For a regression guard that
is the desired direction.

### R8 — What the seed catalogue has to contain

`literature/choices.py` declares 45 CSL item types, 26 name roles, 6 date slots and 6 known
identifier types. `decisions.md` D1 settles that the seed covers a representative range rather than
one of each, and that exhaustive per-type rendering stays with 006's SC-008 in the test suite.

The store's shapes the seed must exercise, each traceable to a requirement:

| Shape | Requirement | Where it shows |
|---|---|---|
| A spread of item types | FR-010 | list and reference pages |
| Many contributors, and few | FR-011 | reference page |
| One contributor on several references, in different roles | FR-011 | contributor page |
| Year-only, full date, and a range | FR-012 | reference page |
| Identifiers of more than one type, one resolvable | FR-013 | reference page |
| A reference with no contributors, dates or identifiers | FR-014 | reference page's empty sections |
| Enough references to paginate | FR-015 | list page |

The list page's default order is the model's `-created`, which 006's D1 settled deliberately, so
the seeded order is load order. That matters for the smoke path only in that it must not assume a
particular reference is first.

From 010.

### R8 — No demo reference carries a language, so the language filter would render empty

`demo/seed/catalogue.json` holds 28 entries. Counted: thirteen distinct item types, twenty-four
distinct issued years, one entry with no issued date at all — and **zero entries carrying a
`language` value**.

**Consequence:** US-5's requirement that every filter offer more than one value is not met by the
current seed, so seeding language values is real work inside that story rather than a detail. A
second consequence for the same story: at a page size of 24 over 28 references, most filtered
results fit on one page, so the guard's "second page of a narrowed result" needs either more seed
entries or a narrowing that still leaves more than 24 — worth settling when the guard is written.

## The demo walk

From 007.

### R5 — How the guard starts the demo and what it asserts

Two candidate mechanisms:

- **Django's test client under `demo.settings`.** Reliable, fast, no ports. It does not exercise
  static file serving, WSGI handling, or the server actually starting — which is a meaningful part
  of what "the demo still starts" means, and precisely the layer `tests/settings.py` already covers
  from a different angle.
- **A real server plus real HTTP requests.** Exercises the whole path an evaluator walks. Costs a
  readiness poll and carries some flake risk.

**Resolution**: real HTTP against a real server. FR-021 is explicit that the guard's subject is the
project someone actually runs, and the test client stops one layer short of that. Article XII
independently asks CI to verify "the demo app migrates cleanly and its pages render". Flake is
managed by polling a readiness endpoint with a bounded timeout rather than sleeping.

Page addresses are reversed rather than hardcoded. `literature/ui/urls.py` namespaces its routes as
`literature` with names `item-list`, `item-detail` and `contributor-detail`, and both detail routes
take a primary key. 006's D2 settled that a reference page is addressed by primary key and never
by citation key, so the smoke path has to discover the keys of seeded records rather than assume
them.

Assertions come from the seed. Requesting a page and checking for a 200 is not enough: 006's
US-1 requires an empty catalogue to render an empty-state page successfully, so an unloaded seed
produces a green check over an empty demo. Each page is checked for content that can only be there
if the seed loaded — decided in `decisions.md` D3 and required by FR-019.

### R6 — Where the check is wired

All five of the repository's CI workflows are thin callers of the shared workflows at
`django-mvp/shared@v0.2.0` (`build.yml`, `tests.yml`, `docs.yml`, plus the release pair). There is
no shared demo workflow to call, and the demo is specific to this package rather than a concern
shared with other packages, so this is the repository's first workflow carrying its own job.

Two constraints carry over from the existing files:

- `tests.yml` and `build.yml` both filter by path on `push` and deliberately do **not** on
  `pull_request`, with a comment recording why: a path-filtered required check never reports on an
  out-of-scope pull request, and a required check that never reports blocks the merge. FR-022 puts
  the demo check under the same rule.
- `tests.yml` passes `poetry-install-args: '--extras ui'`, without which every `literature.ui` test
  is silently skipped. The demo job needs the same extra for the same reason, and here the failure
  would be louder — the front end simply would not install.

**Resolution**: a new repository-local workflow. Arming it as a required check in ruleset 19620991
is a repository-settings action and is recorded in `spec.md` as the maintainer's, not this branch's.

From 011.

### R5 — The demo walker cannot post a file

**Checked:** `demo/smoke.py:430-478`.

**Found:** every POST body is `urllib.parse.urlencode(fields)` with no content type, so the walker
can submit an ordinary form and nothing else. There is no multipart encoder anywhere in the
repository — no `FileField`, no `request.FILES`, no `SimpleUploadedFile` appears in the package,
the suite or the demo. This feature introduces the first file upload in the project.

**What the plan does:** adds a small multipart encoder to the walker beside the existing urlencoded
one, and a bibliography file under `demo/seed/` for it to submit. The encoder is tested the way
every other piece of the walker is tested — against markup the front end really renders, in
`tests/test_demo/test_smoke.py`.

## Keeping the demo out of the package

From 007.

### R7 — Whether the demo is already excluded from the distribution

`pyproject.toml` line 5 declares `packages = [{ include = "literature" }]`. Inspecting the built
sdist at `dist/django_literature-0.1.8.tar.gz` confirms its top level holds `LICENSE`, `PKG-INFO`,
`README.md`, `literature` and `pyproject.toml`, with nothing under `demo`.

**Resolution**: US-4's guarantee holds today by construction. The work is to make it checked rather
than incidental, so that a later change — a demo dependency added to the wrong group, a packaging
key edited — cannot quietly break it. `tests/test_ui/test_packaging.py` already exists as the home
for assertions whose subject is `pyproject.toml`, and it is already declared as a non-mirror path
in `pyproject.toml`'s test-layout settings.

## Test fixtures

From 005.

### R10 — The verification corpus exists, and it is CC0

**`asreview/citation-file-formatting`** (<https://github.com/asreview/citation-file-formatting>)
publishes RIS exports from twenty-five producers, licensed **CC0-1.0** — public domain, freely
vendorable as fixtures. It includes genuine `_baseline_endnote.ris`, `_baseline_scopus.ris` and
`_baseline_webofscience.ris`.

**This satisfies FR-030 for all three supported producers, so no producer falls back to a
documentation-built fixture.** The *Verification corpus* section records that outcome.

> **Corrected 2026-08-05 at T028 (decisions.md D36).** This entry originally read "**the same ten
> bibliographic records exported through twenty-five different producers**". That is not what the
> corpus publishes, and the error propagated into spec.md's *Verification corpus*, into
> `genuine/SOURCE.md`, and into T028's acceptance text, none of which could detect it because no
> task before T028 read across two producer files.
>
> Checked by DOI against every RIS baseline upstream carries: **one matched set of ten references**
> is exported through EndNote, Embase, EPPI-Reviewer, Mendeley, RefWorks and Zotero, all ten DOIs
> identical across those six. **Scopus and Web of Science publish different reference sets** — zero
> DOI, author or title overlap with the matched set or with each other. A separate 100-record
> medical `_baseline.ris` shares nothing with any of them.
>
> FR-030 is still satisfied: all three supported producers have a genuine export, and every
> producer-convention finding below rests on the right file. What fails is only the cross-producer
> **equivalence** claim SC-005 makes, and spec.md's *Verification corpus* now records how that is
> evidenced instead.

One limitation: every record in the EndNote baseline is `TY - JOUR`, so it evidences nothing about
the chapter-editor question. Genuine chapter records come from:

- Web of Science chapters with `ED`: `ESHackathon/CiteSource`, `vignettes/benchmark_data` — **GPL-3.0,
  not vendorable** (checked 2026-08-05, T002). `Search1_1.ris` does hold 24 `CHAP` records whose
  editors are `ED`, which is the confirmation R4 wanted, but the repository carries no separate data
  licence, so its files are GPL-3.0 like the rest of it.
- Scopus chapters and the mistyped-`JOUR` case: `tributetotobler/bibliotobler`, `data/scopus.ris` —
  **GPL-3.0, not vendorable** (checked 2026-08-05, T002). Its two `CHAP` records carry no editor tag
  at all, which is consistent with Scopus not exporting one.
- JabRef's importer fixtures, **MIT** — but they are hand-written parser-stress files
  (`kmptne`, `Testing Book Title`), not producer output, so they are not genuine under FR-030's own
  definition, and its Scopus fixture holds no chapter record. Checked 2026-08-05, T002.

Where a licence cannot be confirmed, the file is not vendored: the case it evidences is reproduced as
a constructed fixture and the *Verification corpus* section says so. **That is the outcome here** —
the chapter-with-editors case is `constructed/chapter_with_editors.ris`, in EndNote's shape
(decisions.md D28).

Producer fingerprints, for labelling fixtures:

- **Web of Science** — `AN - WOS:…`, `WE - Science Citation Index Expanded`, `J9`/`JI`, `PU`/`PI`/`PA`,
  a byte-order mark, no `UR` and no `DB`.
- **Scopus** — `DB - Scopus`, `N1 - Export Date:`, a `scopus.com/inward/record.uri` URL,
  `SN - NNNNNNNN (ISSN)`, `J2`, `C7`, a byte-order mark.
- **EndNote** — tags in alphabetical order, unindented multi-value continuation lines, `ST`, a
  trailing `ID`, no byte-order mark.

**Negative fixture:** `rispy`'s `example_wos.ris` is not RIS at all — it is Web of Science's native
tagged format under a `.ris` extension. It is the natural test for the "a file that is not RIS"
edge case, alongside a `.bib` file.
