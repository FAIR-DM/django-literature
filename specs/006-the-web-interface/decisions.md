# FS-006 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/spec.md (from its Clarifications: the intake questions on django-mvp's components, which FS-007 also carries, and on whether the pages need a sign-in; the specification approval's question on how django-mvp reaches a host. Its "Component gaps" section)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/decisions.md (its opening paragraph; D5, D6, D8, D9, D10, D11, D12, D13, D14, D16, D17, D19, D20. D6 is also FS-007's and D9 also FS-009's. D1 is FS-008's, D2 FS-009's, D3 FS-007's and FS-008's, D4, D7 and D18 FS-010's, D15 FS-007's and FS-010's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/008-add-edit-remove-references/spec.md (its first clarification, on access control: the permission share of 008, whose other material is FS-012's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/008-add-edit-remove-references/decisions.md (D4, no access control, superseded: shared with FS-012)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/decisions.md (D9 and D12, who may import and the open upload: shared with FS-014)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/002-django-admin-interface/spec.md (the whole specification of the bundled Django admin, removed from the core on 2026-07-24: its status note, input, clarifications, stories, requirements, success criteria and assumptions, kept as history)

Each section below keeps the D-, FR-, SC-, US- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 002 (the bundled Django admin), 006 (browsing the catalogue in an opt-in front end), 008 (adding, editing and removing references) or 011 (importing a file through the front end). A T-number names a task in that old specification's task list, its `tasks.md`; a D-number with a hyphen (D-1, D-4) or "the plan" refers to its `plan.md`; an R-number refers to its research, in [research.md](research.md). Where old text names another old specification as FS-0NN, the number has been changed to the current specification that holds the same material. Bare issue numbers (#45, #49) are this repository's issues; django-mvp's carry its name. Article and Principle numbers refer to this repository's `CONSTITUTION.md`, except where the text names another project's constitution. The old specifications' clarifications, which were their questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 006.

Rationale that would not fit inline in `spec.md`, plus every ambiguity resolved without escalating.
Each decision names what was ambiguous, what was chosen, and why the choice is defensible.

## The web interface is opt-in

From 006, clarification session 2026-08-11 (specification approval).

- Q: How does django-mvp reach a host without the core acquiring a front-end dependency? → A: As an optional extra the package declares. Installing the core alone resolves no front-end package; a host that wants the interface installs the extra and adds the app. This is what makes "opt-in" a property of the dependency graph rather than a convention.

From 006.

### D5 — Opt-in is enforced by the dependency graph, not by convention
**Ambiguity**: "Opt-in" could mean only that a host chooses whether to add the app to
`INSTALLED_APPS`, with django-mvp installed either way.

**Chosen**: django-mvp arrives through an optional extra. A core-only install resolves no front-end
package.

**Why defensible**: The README's second tie-break principle is that the core stays UI-free so that
"embedding the core never drags in the UI stack", and the R6 deliverable is a core "carrying no
front-end dependency". A convention-only separation satisfies neither: the host still pays the
install, the transitive dependency still appears in its lock file and its vulnerability surface, and
the separation degrades silently the first time something in the core imports from the app. Making
it a dependency-graph property means US3 can be verified mechanically rather than reviewed by eye.

**ADR:** docs/adr/0016-the-front-end-arrives-through-an-optional-extra.md

### D9 — The scalar-field helper ships inside the UI app, not the core
**Ambiguity**: The helper that walks an item's non-empty scalar fields duplicates an idiom already
in-line in three places in the core, which reads as an argument for putting it in `literature/utils/`.

**Chosen**: `literature/ui/fields.py`, beside its only caller. The three in-line copies stay as they
are, and deduplicating them stays a follow-up.

**Why defensible**: The deduplication is the only thing that would justify a core module, and the
same decision declines to do it — so the core would gain a module shipped to every core-only
consumer with one caller inside an optional app. That contradicts FR-006, which exists to keep this
feature out of the core entirely, and Article III, which forbids indirection without a present second
use. If the three copies are ever unified, the helper moves to `utils/` then, with the second caller
that earns it.

**ADR:** none — where one helper file sits, with one caller, inside the boundary ADR-0016 already draws.

## Installing it: the documented steps and the page shell

From 006.

### D8 — SC-002 states documented steps, not "one app" *(amended after the design review, 2026-08-11)*
**Ambiguity**: The specification as approved said the host adds ~~one app~~ and gets a working
interface with ~~no further configuration~~. Planning research then established what django-mvp
actually requires of a host: `django.contrib.sites`, `django.contrib.staticfiles`, `django_cotton`,
`easy_icons`, `flex_menu` and `mvp` in `INSTALLED_APPS`, the `mvp_config` context processor, `SITE_ID`
and the sites middleware. As written, SC-002 and User Story 3's third acceptance scenario were not
achievable and no task could carry them.

**Chosen**: Both restate the host's step as *following the documented install steps*, and T023 makes
the README the single place those steps live. The guarantee that survives is the one the criterion
was written to protect: the host writes no view, no template, no URL pattern and no styling. FR-004
is clarified in the same pass — it means the app introduces no settings of its own, not that its
dependencies install themselves.

**Why defensible**: The alternative is an app that configures its host, by mutating `INSTALLED_APPS`
or shipping a settings module for it to import. That is worse than the documentation it replaces: it
takes decisions away from the project that owns them, it is invisible where a reader looks for it,
and it makes an embeddable package non-embeddable — the opposite of Article X. The criterion was
measuring the wrong thing, so the criterion is what changed.

**Recorded for veto**: this amends text approved when the specification was approved. The scope, the pages and
the guarantee are unchanged.

**ADR:** none — an amendment to this feature's own success criterion, recorded in the specification it amends.

### D10 — `literature/ui/urls.py` binds placeholder views, not `literature.ui.views`
**Ambiguity**: T006 (foundational) creates `literature/ui/urls.py` with three named, reversible
routes. The views those routes name — `ItemListView`, `ItemDetailView`, `ContributorDetailView` —
are built later, one per story, in `literature/ui/views.py`, which the foundational phase does not
create (the prohibition on writing view classes here exists precisely so a later story does not
collide with content this phase already wrote). `path()` needs a real callable at import time,
so the routes cannot name a module or symbol that does not exist yet.

**Chosen**: each route binds to `django.views.generic.View` — a real, working, but content-free
Django class, not one from this feature. The route names, patterns and namespace are final;
nothing in this file names a symbol from `literature.ui.views`. When US-1, US-2 and US-4 add their
real view classes, each story's own task should update its one corresponding `path()` line to
point at it — a single-line, non-conflicting edit across three independent branches, not a shared
symbol three stories would otherwise define independently (the actual "merge conflict when
the branches are combined" the views.py/tests_views.py prohibition is guarding against).

**Why defensible**: `reverse()` only needs the URLconf to load and the pattern names to exist; it
never invokes the view. Django's own generic `View` is the cheapest table-stakes callable that
satisfies that without inventing a bespoke deferred-import mechanism or writing anything that
looks like this feature's actual view logic. The alternative — a small lazy-dispatch wrapper that
imports `literature.ui.views` at request time instead of import time — would remove the follow-up
edit entirely, but at the cost of a mechanism nothing else in this codebase uses and that solves a
problem only if the four stories are built on four independent branches off the same base
commit rather than sequentially from each other's accepted work; either way, three one-line edits
to already-distinct routes is a cost worth accepting over speculative machinery for an unconfirmed
detail of how the stories were scheduled (Article III).

**Revisit if**: a later story's developer finds `literature/ui/urls.py` unexpectedly conflicts
across two of US-1/US-2/US-4's branches when they are combined — that would mean the "single-line,
non-conflicting edit" assumption above was wrong, and the lazy-dispatch alternative should be
built instead.

**ADR:** none — a sequencing device for the build; the routes bind their real views now and nothing downstream inherits it.

### D19 — The two page templates are recorded as stand-ins, not accepted as ours *(superseded by D20, 2026-08-12)*

**Ambiguity**: raised in the final review before merging — `literature/ui/base.html` reproduces django-mvp's
`page_view.html`, and `item_list.html` reproduces the body of its `list_view.html`, so the app looks
like it is rewriting templates the dependency already ships.

**Chosen**: both stay, and both are now listed under the specification's *Component gaps* with the
upstream request that retires them (django-mvp#219).

**Why defensible**: the packaged chain is unreachable from a reusable app, not merely inconvenient.
`page_view.html` extends the unqualified `base.html`, which django-mvp does not ship — with
django-mvp's own documented apps all installed, `get_template("base.html")` raises
`TemplateDoesNotExist` while `get_template("mvp/base.html")` resolves. That name is the host
project's own file, so extending the chain would require every host to write one, which is exactly
what SC-002 forbids. Shipping a top-level `base.html` of our own would resolve project-wide and
displace the host's. Composing the frame from django-mvp's own components is what its
getting-started guide tells an app to do.

**Corrected 2026-08-12**: an earlier draft of this decision named a second obstacle, that
`list_view.html` loads `crispy_forms_tags`. crispy-forms and crispy-tailwind are hard dependencies
of django-mvp and are listed in its own setup steps, so the only thing this repository had wrong was
its own install list, which now carries them. `list_view.html` compiles once they are installed and
fails at render on `base.html` alone.

**Cost named**: about thirty lines that will drift from django-mvp when either template is improved
there. The exit is upstream and filed, not a promise to remember.

**ADR:** none — a temporary stand-in tracked in the specification, with a filed exit.

### D20 — The app ships a pass-through `base.html` and uses django-mvp's own page templates

**Supersedes D19.** D19 kept two page templates of our own and named the upstream chain unreachable.
The maintainer's ruling in the final review before merging: django-mvp routes everything through `base.html`
deliberately, so asking it for a package-qualified chain is the wrong request — the right one is a
default `base.html`, which he is raising upstream himself. Meanwhile this app supplies that default.

**Chosen**: `literature/ui/templates/base.html` holds a single `{% extends "mvp/base.html" %}` and
nothing else. `literature/ui/base.html` and `literature/ui/item_list.html` are deleted. The catalogue
list and the contributor page render through django-mvp's `list_view.html`, and the reference page
extends `detail_view.html` instead of a base of ours. `crispy_forms` and `crispy_tailwind` join the
documented `INSTALLED_APPS`, because `list_view.html` loads `crispy_forms_tags`; both are django-mvp's
own hard dependencies, so nothing extra is installed.

**Why defensible**: the duplication D19 recorded as debt is gone rather than tracked — around thirty
lines that would have drifted from django-mvp are now django-mvp's to maintain, and any improvement
to its list or detail page arrives here on a version bump. The objection D19 raised against this
shape, that a top-level `base.html` displaces the host's, is answered by what the file is rather than
by argument: a project's own template directory is searched before any app's, so a project that has a
`base.html` keeps it, and the file defines no block, so a project that overrides it inherits nothing
invisible. Both properties are held by tests, not by comments.

**Cost named**: the app now claims the `base.html` name for a project that has none, which is
documented in the README under its own heading rather than left for a reader to discover. The
counted line above a list reads "Showing 1-1 of 1 items", django-mvp's own wording keyed on the
model's plural, where our template said "references".

**Exit**: delete the file when django-mvp ships a default `base.html` (django-mvp#219). Nothing else
changes when it does.

**ADR:** none — a stop-gap with a filed exit, recorded in the specification's Component gaps.

## Composing django-mvp's components

From 006, clarification session 2026-08-11 (intake).

- Q: django-accounts-center runs under a standing rule: it writes no custom components and no custom CSS, composes django-mvp components only, and a gap in django-mvp's component set goes upstream rather than being solved locally. Does this app inherit that rule? → A: Yes. The built-in components are the default. A need for something custom is raised before it is built and may become an upstream request; a local implementation is a temporary bridge only, and it comes out when a django-mvp release carries the component.

From 006.

### D6 — A local component is a bridge, and the specification tracks it
**Ambiguity**: The composition rule inherited from django-accounts-center forbids custom components,
but the maintainer's answer at intake allows filling a gap locally until an upstream django-mvp release carries
the component. Without a record, a temporary bridge is indistinguishable from the custom component
the rule exists to prevent, and it survives by being forgotten.

**Chosen**: FR-009 requires the need to be raised before anything is built, the gap to be filed
upstream, and every local stand-in to be listed in the specification's *Component gaps* section with
its upstream request.

**Why defensible**: It keeps the rule enforceable without blocking the work on an upstream release
cycle. The section is empty at specification time, so its contents at merge are exactly the debt
this feature took on, named and with a stated exit — which is the standing requirement that
technical debt is deliberate and its cost named, rather than accumulated by accident.

**ADR:** none — the binding rule (django-mvp is the one adopted UI layer) now lives in the constitution's UI clause, and the tracking mechanism is this specification's FR-009.

From 006, its specification's "Component gaps" section.


FR-009 requires that any component built locally because django-mvp has none is recorded here, with the upstream request it was filed under, so it can be removed when a django-mvp release carries the component.

One template stands in for something django-mvp does not yet offer, filed upstream as django-mvp/django-mvp#579:

- `literature/ui/templates/literature/ui/item_table_page.html` — redraws the `page.panel` block of django-mvp-tables' `table_view.html` as it ships, adding the Import action at the end of the toolbar row and drawing the hidden sort field inside the filter form.

django-mvp's table page offers no block in the toolbar row under the title, so the only way to put Import at the end of that row is to redraw the row. The card list renders django-mvp's `list_view.html` with no template of the package's own over it. The redrawn block is deleted when django-mvp's table page offers a block in that row.

## Who may read and who may write

From 006, clarification session 2026-08-11 (intake).

- Q: Do the browse pages require anyone to be signed in? → A: No. They are open by default, and a host wanting the catalogue behind authentication wires the URL include behind its own protection, exactly as it would for any embedded app. Gating and its configuration are a later specification's problem.

From 008, clarification session 2026-08-13 (intake).

- Q: The browse pages are open — no sign-in, no permission check, and the demo's guard actively asserts that no page redirects to a login. Writing is a different proposition, since the same posture means anyone who can reach the URL can delete a reference. Does this feature introduce access control? → A: Yes. The read pages stay open, and each write page requires the matching model permission: `literature.add_item` to add, `literature.change_item` to edit and `literature.delete_item` to delete. A visitor who is not signed in is sent to sign in, a signed-in user without the permission is refused, and the Add, Edit and Delete actions are offered only to a user who holds the permission behind them (FR-024, ADR-0036).

From 008.

### D4 — No access control, recorded as a decision rather than an omission

**Settled at intake by the maintainer:** the write pages are open, exactly as the read pages are.
The package is developed for one person managing their own library, and permissions arrive as the
package matures.

**Recorded here because the consequence is larger than the read-side equivalent.** The open browsing
pages (FS-008 to FS-010) let an anonymous visitor see the catalogue; these let one empty it. The demo ships that way
too, and its guard asserts no page redirects to a login, so the openness is actively tested rather
than merely untested. Access control for the front end currently has no issue and no roadmap item.
Flagged when the specification was approved.

**ADR:** docs/adr/0022-the-front-ends-pages-are-open.md

From 011.

### D9 — Permissions are not introduced, and that is flagged rather than assumed

**Ambiguous:** import is the most consequential write the front end offers, and nothing in the front
end checks permissions.

**Chosen:** no permission checks, matching FS-012 for creating, editing and deleting references —
but stated in the spec rather than left implicit, and raised in the summary put to the maintainer for approval.

**Why defensible:** the precedent is unambiguous and recent. FS-012 shipped create, edit and delete
with no permission model, the table view and search (both now FS-008) left it alone, and a package that gates one write path
and not the others is more confusing than one that gates none — a host reading the code would
reasonably conclude the ungated paths were an oversight. Access control for the front end is a
feature in its own right, and taking it here, for one view, would prejudge how it works everywhere
else.

What makes this worth a decision rather than a silent inheritance is the size of the difference. A
create form adds one reference at a time; an import adds a file's worth, and a reader who reaches
the page can fill a catalogue in one action. If the maintainer wants the front end gated, this is the feature
where the cost of not having it is highest, so that summary names it as a point to veto.

**ADR:** `docs/adr/0022-the-front-ends-pages-are-open.md` — graduated there already. This decision applies that rule to the most consequential page and says so in the specification rather than inheriting it silently.

### D12 — The unauthenticated, unbounded upload is accepted and written down

**Ambiguous:** nothing, in the sense of a choice left open — but this feature opens the project's
first file-upload boundary, and the specification approved both halves of what that means without
naming the combination.

**Chosen:** no change to the design. The two assumptions stand as approved: nothing in the front end
checks permissions, so the import page is reachable by whoever can reach the catalogue, and the
package imposes no size limit of its own on the submitted file. FR-007 additionally forbids the
front end inspecting the file, so an extension or content-type allowlist is ruled out by
requirement, not by choice. What changes is that the documentation says so plainly rather than
leaving a reader to infer it.

**Why defensible:** the endpoint grants no privilege the already-open create page does not. What it
adds is throughput — one anonymous request now parses a caller-sized file in the worker and can
create thousands of references and their related rows, where the create page makes one. That is a
real difference in kind of exposure, and it is the host project's own upload size, request timeout
and access rules that bound it, because a reusable app cannot bound them for its host without
imposing the structural assumptions Article X rules out.

Recorded rather than fixed, because both halves are approved specification text. Changing either
means amending the specification and putting it back to the maintainer, not something planning may
take on its own.

**ADR:** `docs/adr/0030-the-import-page-accepts-an-unbounded-upload-from-anyone.md` — graduated.

## Translation

From 006.

### D16 — The reader-text guard ignores template comments

**Ambiguity**: the i18n guard (T021) flags any literal prose left in a shipped template outside
`{% translate %}`. It strips template tags, variables, HTML and entities, but not `{# … #}`
comments, so a comment explaining a template to the next contributor read as untranslated
reader-facing text.

**Chosen**: comments are stripped first, and a test proves prose inside one is not flagged.

**Why defensible**: the template engine never renders a comment, so there is no reader to translate
it for. The guard's own bar — "text a reader sees" — was what it failed to apply. Surfaced by the
cleanup after the stories were combined, which added the first comment to a shipped template.

**ADR:** none — a correction inside this feature's own test guard.

## Building and testing the web interface

From 006.

### D11 — The URL configuration was built before the test mount that uses it
**Ambiguity**: the task list orders tasks `T001`–`T006` that way, and T004's own task text ("mount
the app in tests/urls.py at a prefix") depends on `literature/ui/urls.py` existing, which T006
creates. T006's acceptance ("each name reverses... under the mounted prefix") does not, in turn,
depend on T004: it builds its own throwaway `ROOT_URLCONF` via `override_settings`, so it never
needed T004's mount to exist. The dependency runs one way.

**Chosen**: implemented T006 before completing T004, each still as its own complete, independently
green, independently committed slice with its own tests — the task boundaries and acceptance
criteria are unchanged, only the order they were executed and committed in.

**Why defensible**: both tasks belong to this same story (US0); there is no cross-story boundary
here of the kind the prohibitions protect (US-1/US-2/US-3/US-4 never touch either file). The
"risk first" rule for incremental delivery is to resolve a task other tasks depend on before the tasks that
depend on it, which is exactly this case.

**Revisit if**: never — this is a within-story execution-order note, not a standing rule.

**ADR:** none — a within-story execution-order note.

### D12 — `tests/test_ui/conftest.py` ships one populated-item fixture, not a bespoke `client`
**Ambiguity**: T004 directs this file to hold "the client and item fixtures T009, T013 and T020
share, so no story owns them" — but those three tasks belong to US-1, US-2 and US-4, built
after this story, and their own task text (read only for this sequencing question, per the note in
the task-status file) does not specify what either fixture needs to look like.

**Chosen**: one `populated_item` fixture — a saved `Item` with one `ItemName`, one `ItemDate` and
one `ItemIdentifier`, wrapping the four factories `tests/conftest.py` already exposes individually.
No bespoke `client` fixture: pytest-django's own `client` fixture (a plain `django.test.Client`)
is already available to every test in the tree without redeclaration, and the three routes it
would hit (`literature:item-list`, `literature:item-detail`, `literature:contributor-detail`) need
nothing session-specific — the pages are open by default (intake, question 4).

**Why defensible**: `populated_item` is the one composition every one of the three pages plausibly
renders against (a row with a contributor, a date and an identifier, not a bare item), built from
existing factories rather than a new one. Declaring a `client` fixture that only re-wraps
`django.test.Client()` with no added behaviour is the redundant abstraction the simplicity-first rule for
incremental delivery rules out.

**Revisit if**: US-1, US-2 or US-4's own developer finds this fixture does not match what their
task actually needs (a different combination of related records, or a genuine reason for a
non-default client) — flagged as a concern when this story was handed over, to be confirmed
before those stories began, since "no story owns them" only holds if what is here is actually
sufficient.

**ADR:** none — a test-fixture choice local to this feature's test package.

### D13 — Two test-infrastructure files created ahead of the task that names them
**Ambiguity**: two of this story's test files have no natural single-task owner. `tests/test_ui/__init__.py`
is T004's stated deliverable (testing standard §4), but T002 is the first task that needs
`tests/test_ui/` to exist as a collectible package, three tasks earlier. `tests/test_ui/test_templates.py`
is where T003's own base-template test lives (no source module to mirror it against — the
`literature/ui/templates.py` that would satisfy `check_mirror` does not exist and should not), but
the same filename is T025's (Phase 5, not this story) declared deliverable for the utility-class
allowlist and i18n guard.

**Chosen**: `tests/test_ui/__init__.py` created at T002, a one-line docstring; T004's own commit
does not recreate it. `tests/test_ui/test_templates.py` created at T003 holding only
`TestBaseTemplate`; the list in `pyproject.toml` of test files that need not mirror a source module declares it there, as a one-entry
list. T025 extends both the file (a new `Test*` class) and the declared list (two more entries)
when it lands — it does not create either from scratch, and its own task text should be read with
that in mind.

**Why defensible**: both files are needed by an earlier task than the one that names them as its
own deliverable, and nothing about creating them early conflicts with what the naming task still
needs to do — T004 still adds `conftest.py` to an already-existing package; T025 still adds its two
guards to an already-existing module. Waiting would have meant either inventing a temporary empty
package/file only to fill it in later, or blocking T002/T003 on a task three-to-nineteen slots
ahead of them for no benefit.

**Revisit if**: T025's developer finds the existing `test_templates.py` content or the existing
entry in that list unexpected — this decision is exactly the context for why both are already
there.

**ADR:** none — a file-creation ordering note local to this build.

### D14 — The type-check plugin reads the core-only settings
**Ambiguity**: T005 unblocked the test job by installing the `ui` extra in CI, and the test matrix
went green. The Code Quality job then failed with `Error constructing plugin instance of
NewSemanalDjangoPlugin`. The two jobs are separate reusable workflows, and only the test one accepts
an install argument — the shared build workflow declares no `poetry-install-args` input at all, so
the extra cannot be passed to it from this repo.

**Chosen**: `[tool.django-stubs] django_settings_module` points at `tests.settings_core` rather than
`tests.settings`.

**Why defensible**: django-stubs calls `django.setup()`, so every app in the settings module's
`INSTALLED_APPS` has to be importable. `tests.settings` installs `literature.ui`, whose dependency
arrives through an optional extra that job does not install, so the plugin could not construct and
the whole job went red — including the parts that have nothing to do with this feature.

Nothing is lost by checking against the core-only settings. The plugin uses the settings module to
resolve model metadata, and `literature.ui` declares no models. django-mvp resolves to `Any` either
way: it ships no `py.typed`, and `ignore_missing_imports` is already set for the whole project.

The alternative was adding a `poetry-install-args` input to the shared build workflow and cutting a
release of it. That is the more general fix, since any package adopting an optional UI extra meets
this, but it is a change to another repository and a release cadence this feature does not own — and
it would still leave the type check depending on an optional dependency, which is the thing worth
avoiding. Pointing the plugin at the core settings makes the type check independent of the extra,
which is what it should have been.

**ADR:** none — a build-configuration choice local to this repo, with nothing downstream inheriting it.

### D17 — Two changed test-support files, flagged after the stories were combined, are accepted

**Ambiguity**: The check for weakened tests flags `tests/settings.py` and `tests/urls.py` as pre-existing
test files this branch modified, which is the guard against a change weakening tests it cannot pass.

**Chosen**: both accepted.

**Why defensible**: neither is a test. `tests/settings.py` moved its whole body verbatim into the new
`tests/settings_core.py` and now imports from it before appending the UI stack, so the core-only
settings a core-only boot test needs exist as their own module; nothing was removed. `tests/urls.py`
gained the four-line mount the app is served from. No assertion was changed, relaxed or deleted
anywhere in the diff, and the file-by-file diff is in the pull request for confirmation.

**ADR:** none — a triage note for this build.

## The bundled admin

From 002 (history). Its status note and input:

> **Superseded (2026-07-24).** The bundled, in-core Django admin described here was removed from the installable core because it conflicts with the headless-core scope: the core ships no management surface (see the README *Scope & philosophy* section and `GOALS.md` G3). Reference management returns as part of the opt-in front end. This spec is kept as history of what was built.

**Input**: User description: "A fully functional Django admin interface for managing bibliographic data in django-literature. Administrators can create, view, edit, and delete literature items through the standard Django admin site, with contributors (authors, editors, translators, etc.) organised by role rather than mixed together in a single list. The interface groups the large number of CSL JSON fields into logical sections to keep the form manageable. List views support searching and filtering by common criteria. All models are accessible and the interface requires no additional dependencies beyond Django itself."

From 002, clarification session 2026-04-10.


- Q: Should the admin interface be accessible to non-superuser staff users with standard Django model-level permissions, or restricted to superusers only? → A: Standard Django model permissions — any `is_staff` user with the relevant `add`/`change`/`delete` permissions can access.
- Q: What should the display string (`__str__`) for each model show in list links and inline dropdowns? → A: `Item` shows title (truncated if long); `Name` shows "Family, Given" (falling back to literal name if family name absent).
- Q: How should contributors (ItemName) be presented on the Item form — flat inline or separate per-role sections — and must ordering be supported? → A: Single flat inline with a role column; the inline MUST support up/down reorder buttons (`move_up_down_links` via django-ordered-model's `OrderedTabularInline`) to change contributor position; drag-and-drop JavaScript is out of scope.
- Q: Should static admin UI strings (verbose names, fieldset headings, inline labels) be wrapped with `gettext_lazy`? → A: Yes — all static admin UI strings MUST use `gettext_lazy`, consistent with the existing model field convention.
- Q: Should the names of the Item fieldset sections be specified in this spec? → A: Deferred — specific section names and field assignments are to be determined during the research and planning phase.

From 002: the admin as it was specified.

### User Scenarios & Testing *(mandatory)*

#### User Story 1 - Create and Edit a Literature Item (Priority: P1)

An administrator opens the Django admin site and creates a new bibliographic entry for a journal article. They fill in the title, publication type, and key metadata organised into field groups (Identity, Titles, Publication Details, etc.), then save. Later they open the saved record and correct the volume number.

**Why this priority**: CRUD for the `Item` model is the foundational capability; every other story depends on it. An item list with a working change form delivers immediately usable value.

**Independent Test**: Can be fully tested by logging into admin, navigating to Literature > Items, creating a record, saving, reopening, editing, and saving again — all without any other model being registered.

**Acceptance Scenarios**:

1. **Given** an authenticated admin user, **When** they navigate to the Items list, **Then** they see a table with columns for title, type, and issue date.
2. **Given** the Item add form is open, **When** the user fills required fields and clicks Save, **Then** the record appears in the list view.
3. **Given** an existing Item, **When** the user changes a field and clicks Save, **Then** the updated value is persisted.
4. **Given** the Item change form, **When** it loads, **Then** the many CSL JSON fields are visually grouped into multiple labelled fieldset sections.

---

#### User Story 2 - Manage Contributors by Role (Priority: P2)

An administrator editing a literature item needs to assign multiple contributors — an author, two editors, and a translator — each with the correct role. Rather than wading through a flat list of all 26 role types, the contributor section presents names organised by their role.

**Why this priority**: Contributors are the most common related data on a bibliographic item; making their management clear is a primary usability requirement.

**Independent Test**: Can be tested independently by confirming that the Item change form includes inline contributor rows, each with a role selector, and that saved contributors can be re-opened showing the correct role assignment.

**Acceptance Scenarios**:

1. **Given** an Item change form, **When** the user scrolls to the Contributors section, **Then** they see a single flat inline table where each row has a name field and a role dropdown.
2. **Given** a contributor row, **When** the user selects role "Author" and saves, **Then** the contributor is saved with the Author role.
3. **Given** multiple contributors with different roles saved on one item, **When** the item is reopened, **Then** all contributors are shown with their correct roles.
4. **Given** the contributor inline, **When** the user adds a new row and leaves it empty, **Then** the empty row is ignored on save.
5. **Given** multiple contributors on an item, **When** the user uses the reorder buttons (up/down) to change a contributor's position and saves, **Then** the new order is persisted and reflected when the item is reopened.

---

#### User Story 3 - Manage Dates and Identifiers Inline (Priority: P3)

An administrator adds an issued date (year/month) and a DOI identifier to a literature item without leaving the item form.

**Why this priority**: Dates and identifiers complete the core bibliographic record. They are separate models but always edited in the context of a single item.

**Independent Test**: Can be tested by confirming that the Item change form contains inline sections for dates and identifiers, and that saving entries in those sections correctly stores related `ItemDate` and `ItemIdentifier` records.

**Acceptance Scenarios**:

1. **Given** an Item change form, **When** the user adds an issued date using the date inline, **Then** the date is saved as a related `ItemDate` record with the correct date type.
2. **Given** an Item change form, **When** the user adds a DOI using the identifier inline, **Then** the identifier is saved as a related `ItemIdentifier` record with type "doi".
3. **Given** existing dates and identifiers on an item, **When** the item is reopened, **Then** all related dates and identifiers are displayed in their respective inline sections.

---

#### User Story 4 - Search and Filter the Items List (Priority: P4)

An administrator browsing a growing literature collection needs to find all journal articles published by a specific publisher, or search by title keyword, without exporting data.

**Why this priority**: Discovery support is essential for usability once the collection grows beyond a handful of records.

**Independent Test**: Can be tested independently by verifying that the list view includes a search box that filters by title/author and that sidebar filters for item type and publisher are present and functional.

**Acceptance Scenarios**:

1. **Given** items in the database, **When** the admin types a title keyword in the search box, **Then** only matching items are displayed.
2. **Given** items of multiple types, **When** the admin selects a type filter (e.g., "Journal Article"), **Then** only items of that type are shown.
3. **Given** items with various publishers, **When** the admin applies a publisher filter, **Then** only items from that publisher are shown.
4. **Given** items with various issued years, **When** the admin selects a year from the year filter sidebar, **Then** only items with that issued year are shown.

---

#### User Story 5 - Access and Manage Names (Priority: P5)

An administrator needs to review and deduplicate shared `Name` records (persons/entities used across multiple items as contributors).

**Why this priority**: Name records are a shared resource — direct admin access is needed for deduplication and correction, but it is less urgent than item-level operations.

**Independent Test**: Can be tested independently by confirming the Names model is registered in admin with a list view showing family and given name, and a search capability.

**Acceptance Scenarios**:

1. **Given** name records in the database, **When** the admin navigates to Literature > Names, **Then** a list shows each name's family name and given name.
2. **Given** the Names list, **When** the admin searches by family name, **Then** matching records are returned.
3. **Given** an existing Name, **When** the admin edits the given name and saves, **Then** the change is persisted.

---

#### Edge Cases

- What happens when an item has no contributors? The item saves successfully; the contributor inline shows as empty.
- What happens when a contributor name record is shared across multiple items and the name is edited? The change propagates to all linked items since the name is a foreign-key relationship.
- What happens when an admin tries to delete a Name record that is referenced by ItemName rows? The admin should show an appropriate warning about cascading deletes before confirming.
- What happens when there are no items in the database? The list view shows an empty state with a prompt to add the first record.
- What happens when the user enters an invalid partial date? Validation feedback is shown inline before the record is saved.

### Requirements *(mandatory)*

#### Functional Requirements

- **FR-001**: The admin interface MUST register all five models — `Item`, `Name`, `ItemName`, `ItemDate`, and `ItemIdentifier` — so they are accessible from the Django admin site. `Item` and `Name` are registered as standalone `ModelAdmin` entries; `ItemName`, `ItemDate`, and `ItemIdentifier` are registered as tabular inlines on the `Item` change form.
- **FR-002**: The `Item` change form MUST organise its fields into multiple named fieldset sections that group related CSL JSON fields together; the specific section names and field assignments are to be determined during the planning phase based on model analysis.
- **FR-003**: `ItemName` (contributor) records MUST be editable as a single flat inline on the `Item` change form, with each row showing the name, the role dropdown, and up/down reorder buttons (`move_up_down_links` from django-ordered-model's `OrderedTabularInline`); row order MUST be persisted on save.
- **FR-004**: `ItemDate` records MUST be editable inline on the `Item` change form, with each row showing the date type and date value.
- **FR-005**: `ItemIdentifier` records MUST be editable inline on the `Item` change form, with each row showing the identifier type and value.
- **FR-006**: The `Item` list view MUST display columns for title, type, and issued year at minimum.
- **FR-007**: The `Item` list view MUST support full-text search across title and citation key.
- **FR-008**: The `Item` list view MUST support sidebar filtering by item type, publisher, and issued year.
- **FR-009**: The `Name` list view MUST display family name and given name, and support search by those fields.
- **FR-010**: The admin interface MUST introduce no **new** third-party Python packages beyond Django itself; use of `django-ordered-model` is permitted as it is already a declared project dependency.
- **FR-011**: All registered models MUST support the standard Django admin CRUD operations (create, read, update, delete).
- **FR-012**: The `Item` list view MUST support sorting by title and issued year.
- **FR-013**: Each model MUST have a human-readable string representation: `Item` displays its title (truncated to a reasonable length); `Name` displays "Family, Given" falling back to the literal name field when family name is absent.
- **FR-014**: All static admin UI strings — including `ModelAdmin` verbose names, fieldset headings, and inline section labels — MUST be wrapped with `gettext_lazy` to support translation, consistent with the existing codebase convention.

#### Key Entities

- **Item**: A single bibliographic entry. Contains all scalar CSL JSON fields (title, type, publisher, volume, issue, page, etc.) plus related contributors, dates, and identifiers.
- **Name**: A reusable person or entity record (family name, given name, literal name, suffix, etc.). May appear on multiple items in different roles.
- **ItemName**: Through-model linking a `Name` to an `Item` with an ordered role assignment (one of 26 CSL name-variable roles: author, editor, translator, etc.).
- **ItemDate**: A typed date record linked to an `Item` (e.g., issued, accessed, submitted) stored as a partial date supporting year-only, year-month, and full date precision.
- **ItemIdentifier**: A typed identifier record linked to an `Item` (e.g., DOI, ISBN, ISSN, PMID, URL, arXiv ID).

### Success Criteria *(mandatory)*

#### Measurable Outcomes

- **SC-001**: An administrator can create a fully populated literature item — including title, type, contributors, a date, and an identifier — in a single admin session without navigating away from the item form.
- **SC-002**: The item list view returns filtered results within the same page-load time as an unfiltered list, ensuring search and filter do not introduce noticeable delay.
- **SC-003**: All five models appear in the Django admin index without any additional configuration step beyond installing the app.
- **SC-004**: An administrator can locate a specific item by title keyword using the search box without needing to scroll through an unfiltered list.
- **SC-005**: The Item change form is navigable without horizontal scrolling at standard desktop viewport widths, confirming that field grouping keeps the layout manageable.

### Assumptions

- The admin interface grants access to any Django `is_staff` user who holds the standard model-level `add`, `change`, and `delete` permissions for each literature model; no custom permission logic is required. Superusers retain full access by default.
- The application's `INSTALLED_APPS` already includes `django.contrib.admin`, `django.contrib.auth`, and `django.contrib.contenttypes` as required by the standard Django admin.
- The `PartialDateField` from `django-partial-dates` renders an acceptable default widget in the admin without custom widget overrides.
- Bulk-action operations beyond the Django default (delete selected) are out of scope for this feature.
- Import/export functionality (CSL JSON round-trip) is out of scope; this feature covers only manual data entry and editing through the admin form.
- Contributor ordering on `ItemName` is managed via django-ordered-model's `OrderedTabularInline`, which provides up/down move buttons (`move_up_down_links`) directly in the inline row; custom drag-and-drop JavaScript is out of scope. The `ItemName` model must inherit from `OrderedModelBase` for this integration to work.
- The `Name` model is managed in its own admin section; inline creation of new `Name` records within the `Item` contributor inline is a convenience enhancement that may be deferred.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### The bundled admin

- **No admin ships.** 002's stories, FR-001 to FR-014 and its research and data model describe a `literature/admin.py` that registered `Item` and `Name` with `ItemNameInline`, `ItemDateInline`, `ItemIdentifierInline`, `IssuedYearFilter` and twelve fieldsets. "chore: remove the bundled Django admin from the core" (16d5a54, 2026-07-24) deleted `literature/admin.py` and `tests/test_admin.py` and took `django.contrib.admin` out of the test settings, because a core that registers a management surface contradicts G3 and the README's *Scope & philosophy* ("Not a bundled admin"). Nothing in `literature/` calls `admin.site.register`. The demo project installs `django.contrib.admin` for its own user accounts and registers no reference model in it (`demo/settings.py`, `demo/urls.py`).
- **Where the admin's jobs went.** Entering and correcting a reference with its contributors, dates and identifiers on one page is the web interface's editor (FS-012), whose field groups (`literature/ui/fieldgroups.py`, `GROUPS`) and type scoping (ADR 0021) replace the admin's fieldsets. Listing, searching, sorting and filtering by type and year is the catalogue (FS-008). Who may write is a model permission, as 002's first clarification had it, now asked by the web interface's own pages (ADR 0036, below). Reviewing and merging `Name` records (002's US5) has no page: names are never merged (ADR 0017), and joining records that name the same person is open as https://github.com/FAIR-DM/django-literature/issues/112.
- **Contributor order is numbered per role, not per item, and django-ordered-model is not used.** 002's research Task 2 and data model made `ItemName` an `OrderedModelBase` with `order_with_respect_to = "item"`. `ItemName` (`literature/models.py`) is a plain `models.Model` whose `save()` numbers `order` within each `(item, role)` (ADR 0005), and django-ordered-model is not among the package's dependencies (`pyproject.toml`). ADR 0005 notes that the admin's reorder widget was never used, so dropping the dependency lost nothing.
- **The `__str__` rules of 002's FR-013 hold** (`Item.__str__` the title cut to 80 characters or the citation key, `Name.__str__` "family, given" or the literal). They are the model's (FS-001).
- **The "Citation Metadata" fieldset's processor fields are gone from the model**: `citation_label`, `citation_number`, `first_reference_note_number`, `locator` and `year_suffix` were dropped in migration `0004` (ADR 0035, FS-001).

### Opt-in and the core's floors

- **The extra no longer narrows the Python and Django a project can run** (006's R1: "django-mvp requires Django ≥ 5.2 and `requires-python >=3.12`, while django-literature's core declares `django>=4.2` and supports 3.11"). The core itself now requires `django>=5.2` and Python 3.12 or later (`pyproject.toml`, `dependencies` and `requires-python`), so both floors are the same. `docs/ui/installation.md` still says a project on an older Python or Django "keeps the core and cannot install the extra".
- **The extra names ten packages, not one** (R1: "the optional extra needs one entry, not seven"). `[project.optional-dependencies] ui` in `pyproject.toml` lists django-mvp, django-mvp-forms, django-mvp-tables, django-flex-menus, django-crispy-forms, django-tables2, django-filter, django-tomselect, citeproc-py and django-object-preferences. Its comment says why: django-mvp brings its own form, icon and component packages, and the others are named because `literature.ui` imports them directly, which `deptry` requires to be declared. The guarantee D5 and ADR 0016 record holds: the core's `dependencies` name none of them (`tests/test_ui/test_packaging.py`), no core module imports them (`tests/test_ui/test_architecture.py`), and the core boots and passes its checks without them (`tests/test_ui/test_boot.py`).
- **The scalar-field helper does not exist under either name** (R6, D9: `literature/utils/fields.py`, then `literature/ui/fields.py`). The reference page lays out its fields through `literature/ui/fieldgroups.py` and `literature/ui/reference_page.py` (FS-009). D9's boundary, nothing of the interface in the core, holds.

### Installing it

- **The documented steps are longer** (R1's list, D8's "`django.contrib.sites`, `django.contrib.staticfiles`, `django_cotton`, `easy_icons`, `flex_menu` and `mvp`"). `docs/ui/installation.md` lists seventeen apps in a set order (adding `django_tables2`, `django_filters`, `mvp_tables`, `mvp_layout`, `daisy_cotton`, `crispy_forms`, `mvp_forms`, `django_tomselect` and `object_preferences`), the `daisyui` crispy template pack, `EASY_ICONS`, `FLEX_MENUS`, django-mvp's `PreferencesMiddleware` and `PreferencesMixin` on the user model, and django-tomselect's middleware. The crispy entries R1 struck out are back: crispy-forms renders the catalogue's filter form (`item_table_page.html` loads `crispy_forms_tags`); the editor (FS-012) no longer renders through it.
- **The host builds a stylesheet and writes a `base.html` that links it** (SC-002 and 006's US3 scenario 3: "without writing a view, a template, a URL pattern or a line of styling"). Since django-mvp-tables 0.3.1 stopped shipping a stylesheet of its own, a page that loads only django-mvp's prebuilt stylesheet draws the catalogue table unstyled (CHANGELOG, v0.5.0, "Breaking"). Step 5 of `docs/ui/installation.md` has the project run `python manage.py mvp_tailwind build` and link the result from the `styles` block of its own `base.html`. The host still writes no view and no URL pattern.
- **No `base.html` ships** (R2, D19, D20). The one-line pass-through D20 added was removed once django-mvp shipped a default `base.html` of its own (django-mvp#219, closed), as D20's exit said (CHANGELOG, v0.4.4). `tests/test_ui/test_templates.py::TestTheBaseTemplateIsNoLongerOurs` holds the guarantee: the app ships no `base.html`, the packaged chain resolves for a project with none, and a project's own wins. The reference page extends django-mvp's `detail_view.html`, the card list, contributor and journal and publisher pages its `list_view.html`, and the table page django-mvp-tables' `table_view.html`.
- **The routes name their real views** (D10). `literature/ui/urls.py` binds each route to its view class; the placeholder `View` is gone.
- **The package now has settings of its own**, all under `LITERATURE` as Article X requires (FR-004: "The app MUST introduce no configuration of its own"). `CATALOGUE_VIEW` picks the catalogue's presentation (ADR 0033, FS-008), and `LOOKUP_CONTACT`, `LOOKUP_LIMIT` and `LOOKUP_LIMIT_PERIOD` govern lookups, checked by `literature_ui.W001` and `E001` to `E003` (FS-013). Each has a working default: a project that sets none gets working pages, with one warning about the contact address.
- **A second way to mount the interface**, as a django-mvp mounted app with its own menu (`literature/ui/mounted.py`, `LiteratureApp`), was added in v0.5.0. Including `literature.ui.urls` still works.

### Composing django-mvp's components

- **The app ships a Tailwind source of its own** (FR-008: "The app MUST NOT ship a stylesheet of its own"; R4's Tier 1 rule; SC-007; and `CONTEXT.md`'s *UI app*: "the UI app ships no styling of its own"). `LiteratureUIConfig.tailwind_css` names `literature/ui/tailwind/index.css`, which django-mvp's `mvp_tailwind build` imports into the project's own stylesheet. It tells the build which classes the templates write and defines `literature-*` rules for the citation bar and its confirmations, each of which a utility class cannot say (a translucent background, a blur, an arbitrary size or a width at the small breakpoint). No built stylesheet ships. `tests/test_ui/test_templates.py::TestOwnClasses` requires every `literature-*` class a template uses to be defined there.
- **The utility-class guard admits opacity modifiers and state prefixes** (R4: "no opacity modifiers, no `sm:` or `2xl:` prefixes"). `is_allowed_utility_class` in `tests/test_ui/test_templates.py` allows classes such as `text-base-content/60`, `hover:border-primary/50` and `line-clamp-2`, which the templates use, and still rejects `sm:` and `2xl:` and anything not listed. The project builds its stylesheet with Tailwind (above), so those classes are styled.
- **The package draws its own records through components of its own** (R3: "No component gap qualifies for an upstream request"; FR-008's "MUST NOT define design components of its own"). `literature/ui/templates/cotton/literature/` holds the reference component, the reference card and the type badge (FS-007), the editor's parts (FS-012), the find box and DOI check (FS-013), the citation bar (FS-011) and others, each composed from django-mvp's components, which FR-008 allows for "a component that composes django-mvp's components to show the package's own records".
- **The Component gaps entry is closed.** The table page's template, `literature/ui/templates/literature/ui/item_table_page.html`, no longer redraws `page.panel`: it fills django-mvp-tables' `page.toolbar` block with the filter form and the Import button. django-mvp/django-mvp#579 was closed on 2026-10-22.

### Who may read and who may write

- **Writing asks for a model permission** (006's intake answer "They are open by default", FR-027 "Every page MUST be read-only", FR-028 "The pages MUST be reachable without authentication and the app MUST NOT impose a permission check of its own"; 008's D4 and 011's D9 and D12, which applied ADR 0022 to the write pages). 006's read-only boundary ended when the add, edit, delete and import pages were built (FS-012, FS-014). ADR 0036 superseded ADR 0022: `ItemCreateView` and every import view ask for `literature.add_item`, `ItemUpdateView` for `literature.change_item` and `ItemDeleteView` for `literature.delete_item` (`literature/ui/views.py`, `PermissionRequiredMixin`, `ADD_PERMISSION`, `CHANGE_PERMISSION`, `DELETE_PERMISSION`). The editor's helper routes, the unsaved citation (`ItemCitationDraftView`) and name suggestions (`ItemNameSuggestionsView`), take either the add or the change permission (`AddOrChangePermissionMixin`). The read pages stay open, as 006 decided, and restricting them is still the host's.
- **The open upload is bounded by the add permission.** 011's D12 and ADR 0030 accepted an upload "from anyone who can reach" the import page. ADR 0036 put the import pages behind `literature.add_item`. The package still sets no size limit of its own.
- **008's first clarification already states the permission rule** at the source commit. It had said the write pages were open, against its own FR-024, until https://github.com/FAIR-DM/django-literature/pull/241 rewrote it (https://github.com/FAIR-DM/django-literature/issues/236, closed). It is kept above as it reads now.
- **The demo signs in to write** (008's clarification: "the demo's guard actively asserts that no page redirects to a login"). The demo seeds an editor account and its walk signs in through django-mvp's development sign-in before it adds, edits, deletes or imports (`demo/smoke.py`, `sign_in`; FS-018). ADR 0036 still says the demo "signs in through its admin".

### Building and testing the web interface

- **The suite tests the pages over HTTP throughout** (R7: "the suite has **no HTTP-layer test of any kind**"). `tests/settings.py` installs the interface; `tests/settings_core.py` and `tests/urls_core.py` are the core-only settings and URLs `tests/test_ui/test_boot.py` boots in a subprocess, which is how US3 is proved (R7, D-4 in the plan).
- **The test client is signed in by default** (D12: "No bespoke `client` fixture"). Since ADR 0036, `tests/conftest.py` overrides pytest-django's `client` with one signed in as an editor holding the three permissions, beside `reader_client` (signed in, no permissions) and `anonymous_client`. `populated_item` is still in `tests/test_ui/conftest.py`, with fixtures the later stories added.
- **The type check reads the core-only settings**, as D14 decided (`[tool.django-stubs] django_settings_module = "tests.settings_core"` in `pyproject.toml`).
