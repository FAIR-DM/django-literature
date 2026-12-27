# FS-012 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/008-add-edit-remove-references/spec.md (its Clarifications: the intake session's three questions, on access control (which FS-006 also carries), on the type coming first and on the citation key; the clarification scan's opening line and its eight questions)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/008-add-edit-remove-references/decisions.md (its opening paragraph; D1 to D15 and "Planning inputs (not requirements)". D4, no access control, is also FS-006's. D16, the demo walk's cookie jar, is FS-018's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/012-reference-contributors-dates/spec.md (its Clarifications: the intake session's four questions, the clarification scan's opening line and its nine questions, and the refinement note "the check-digit distinction covers ISBN alone". The fourth intake question, the scan's last question and the refinement note are also FS-001's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/012-reference-contributors-dates/decisions.md (its opening paragraph; D1 to D17 and D19. D7 and D11 are also FS-001's. D18, the demo's flows and guard, is FS-018's)

Each section below keeps the FR-, SC-, US-, D- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 008 (adding, editing and removing references through the front end) or 012 (a reference's contributors, dates and identifiers on the same page). A T-number names a task in that old specification's task list, its `tasks.md`; a D-number with a hyphen (D-1, D-6) or "the plan" refers to its `plan.md`; neither file is carried over. An R-number refers to 012's research, in [research.md](research.md). Where old text names another old specification as FS-0NN, the number has been changed to the current specification that holds the same material; 008 and 012 are both this specification, FS-012. Bare issue numbers (#47, #112) are this repository's issues; django-mvp's carry its name. Article numbers refer to this repository's `CONSTITUTION.md`. The old specifications' clarifications, which were their questions and answers, and 012's refinement note are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 008.

Rationale too long to sit inside `spec.md`, plus every ambiguity resolved without escalating. The
spec stands alone; this file explains why it says what it says.

From 008, clarification session 2026-08-13 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

From 012.

Rationale too long to inline in `spec.md`, plus every ambiguity resolved without escalating.
The spec stands alone; this file records why.

From 012, clarification session 2026-08-25 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

## One page for the whole reference

From 012, clarification session 2026-08-25 (intake).

- Q: Are these three edited as part of the reference form, or as their own actions on the reference's page? → A: As part of one page, so one save covers the whole reference and backing out discards the whole edit. Someone entering a book from the copy in front of them has the authors, the year and the ISBN to hand, and a page that takes the title but sends them back for the authors has split one act into two for no reason they can see. The page is six sections read top to bottom, with no tabs, so a problem is never on a part of the page the person is not looking at.

From 012.

### D2 — The three collections live on the reference form

**Settled at intake.** The alternative was actions on the reference's page, each taking effect
immediately. The deciding case is creating a reference by hand: someone working from the book in
front of them has the authors, the year and the ISBN together, and a form that takes the title and
then sends them back for the authors has split one act into two for no reason visible to them.
Correction runs the same way — an imported reference with a mangled author list and a wrong year is
one repair, not three.

The cost is a larger form, on top of the type-scoped scalar fields FS-012 already put there. The maintainer
noted that established reference managers commonly divide a form of this size across tabs and that
this may suit the package later. Recorded as an assumption rather than designed for: nothing here
forecloses it, and a single form is the straightforward starting point.

**ADR:** none — a layout choice for one form, re-decidable per form. The tabs question the maintainer raised is carried in the specification as an assumption, which is where a later reader needs it.

From 008.

### D11 — `item_form.html` overrides `page.content` in full, not just `formset`/`actions`

**Decision:** `form_view.html`'s own `{% block page.content %}` invokes `<c-form :form-obj="form"
:formset="formset" ...>` unconditionally, and `cotton/form/index.html` renders `<c-form.render
:form="form_obj" />` whenever `form_obj` is truthy — before `{{ slot }}` (which is where
`{% block formset %}`'s content lands). That call dumps the *whole* form through crispy in one shot,
which is exactly the mechanism plan.md D-3 says this template avoids ("rendering the form group by
group rather than through one `c-form.render` call"). Overriding only `formset`/`actions` (the blocks
`form_view.html` exposes) cannot prevent it — the auto-render sits outside every block `form_view.html`
declares. `item_form.html` therefore overrides `{% block page.content %}` in full, invoking its own
`<c-form title="..." icon="..." method="post" action="...">` **without** `:form-obj`, so
`<c-form.render />` never fires, and puts the grouped markup in the default slot instead. `before_form`,
`formset`, `actions` and `after_form` are re-declared as nested blocks inside this override, so a
future template extending `item_form.html` still has the same seams to hook.

Every value the grouped rendering needs (`showAll`, `typeGroups`, `forcedGroups`) is set as a property
of `form` — `form.showAll`, not a bare `showAll` — because `cotton/form/index.html` opens exactly one
`x-data="{form: {}}"` scope on the `<form>` element, and D-3 says no second scope is declared.
Alpine's expression evaluator runs `x-init`/`x-model` bodies through a JS `with(scope) { ... }`; a bare
identifier that is not already a property somewhere in that scope chain does not become a new
reactive property on assignment — in non-strict mode it silently becomes an implicit global instead.
`form.showAll = false` is a direct property write on an object (`form`) that already exists in scope,
which does not depend on `with`'s binding-lookup at all, and reads back correctly through `x-model`
and `x-show` because Alpine's reactive wrapper proxies nested objects on first access.

**Why defensible:** verified directly, not assumed — `tests/test_ui/test_views.py::TestItemCreateView`
posts through the rendered page and asserts on the response's actual behaviour (redirect target,
stored values, guarded groups), which would not pass against a page silently double-rendering the
form or a state variable that leaked to `window` instead of Alpine's reactive scope.

**Revisit if:** django-mvp ships a version of `form_view.html` that gates `<c-form.render />` behind
its own block, or exposes a `page.content` seam narrower than the whole block — either would let this
template go back to overriding only `formset`/`actions`, which is less to keep in sync with upstream.

**ADR:** none — a template mechanic local to this page; ADR 0021 records the guarantee it serves.

## Who may write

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
Flagged when the specification was put for approval.

**ADR:** docs/adr/0022-the-front-ends-pages-are-open.md

## The type comes first, and the type-to-field mapping

From 008, clarification session 2026-08-13 (intake).

- Q: An item carries around seventy scalar fields, and which of them mean anything depends on which of the forty-five item types was chosen — `page` and `volume` matter for a journal article and are noise on a dataset. Does someone adding a reference meet all seventy? → A: No. The item type is chosen first and the form is then scoped to the fields that apply to that type, with the remainder reachable rather than absent. A field already holding a value is always shown whatever the type, so an import can never hide data behind the type mapping.

From 008, clarification session 2026-08-13 (clarification scan).

- Q: What happens when someone edits a reference and changes its item type, and fields already holding values no longer apply to the new type? → A: The values stay and remain visible. Type scoping decides what is offered on a blank form, never what is kept. A change of type that silently discarded stored bibliographic content would be exactly the failure Article XI exists to prevent, and the person is better placed than the software to decide whether a now-off-type value is wrong.

- Q: Where does the mapping from item type to applicable fields come from? → A: The package authors and owns it, because nothing publishes one. CSL 1.0.2 treats item type and variable set as orthogonal: `csl-data.json` declares all 103 properties flat with no conditional on `type`, so any variable validates on any type; the specification lists variables by data category rather than by type, and uses type only to drive conditionals inside citation styles; neither reference processor carries a table. The nearest published mapping is Zotero's schema, which is machine-readable and maintained but covers 32 of the 45 types, omits 29 CSL variables, reverses ambiguously in eleven places, and — decisively — carries no licence at all, so vendoring it would mean redistributing unlicensed material. What makes authoring our own defensible rather than reckless is that the mapping is presentation only: it decides which fields are offered first, never which can be stored, so a debatable entry is a form that asks in a slightly odd order rather than a reference that cannot be recorded. The specification's Appendix III carries advisory prose about types and variables that gives the editorial work a starting point.

From 008.

### D1 — The type-to-field mapping is authored here, not derived

**Ambiguous:** the intake session settled that the form is scoped to the fields that apply to the
chosen item type. It did not say where the package learns which fields those are.

**Chosen:** the package authors the mapping itself, carries it as one readable artefact covering
all forty-five types, and states what each type's set was decided from.

**Why defensible:** there is nothing to derive from. Checked directly rather than assumed:

- `csl-data.json` (v1.0.2, MIT) declares 103 properties flat under `items.properties`, with
  `type` as a plain enumerated string. There is no `if`/`then`, `allOf`, `oneOf`, `dependencies`
  or `const` anywhere that references `type`. Any variable validates on any item type.
- The specification lists variables in Appendix IV by data category — standard, number, date,
  name — and types in Appendix III as a prose glossary. Type exists to drive `cs:choose`
  conditionals inside citation styles. Appendix III's per-type prose is advisory and runs the
  other way: the presence of `container-title` on a `book` *reinterprets* the item as republished
  in a collection rather than restricting it.
- Neither reference processor carries a table. citeproc-js has zero occurrences of
  `article-journal` in its bundle and its own documentation points readers elsewhere;
  citeproc-py ingests arbitrary keys with no type gating.
- The nearest published mapping is Zotero's schema, and it fails on three counts before the
  licence question: 32 of 45 CSL types covered, 29 CSL 1.0.2 variables absent, and eleven
  CSL-variable-to-Zotero-field pairs that reverse ambiguously. Then the licence question, which is
  decisive on its own: `github.com/zotero/zotero-schema` carries no `LICENSE` file and the GitHub
  API reports no licence, so vendoring it means redistributing unlicensed material. The Zotero
  client being AGPL does not extend to the schema repo by assertion. The same applies to z2csl,
  the community mapping both Zotero's and citeproc-js's docs point at, which is additionally four
  years stale.

**What keeps the cost bounded:** the mapping governs presentation and nothing else (FR-004a). It
decides which fields a blank form offers first; every scalar field stays storable on every type,
and no stored value is ever dropped for being off-type. A disputed entry produces a form that asks
in an odd order, never a reference that cannot be recorded. That is what makes an editorial
artefact acceptable where a data constraint would not be.

**Cost accepted:** the mapping joins the package's public surface and will attract issues arguing
individual entries. Raised when the specification was put for approval as the decision most worth vetoing.

**ADR:** docs/adr/0020-the-item-type-field-mapping-is-ours.md

### D3 — Changing an item type never discards values

**Ambiguous:** if the form is scoped by type, what happens to populated fields when the type
changes to one they do not belong to?

**Chosen:** the values stay, and stay visible (FR-014, FR-010).

**Why:** the alternative is a silent delete triggered by a dropdown, which is the exact shape
Article XI exists to prevent. The person is better placed than the mapping to judge whether a
now-off-type value is wrong, and they cannot judge it if they cannot see it. This also protects
imported data, which routinely carries fields the mapping would not have offered.

**ADR:** docs/adr/0021-type-scoping-is-presentation-never-storage.md

### D9 — C4 and C5's sub-cases, a note from implementing the mapping

**Decision:** D-1's criteria 4 (`numbering`) and 5 (`original`) name no worked examples, unlike
criteria 1–3. `literature/ui/fieldgroups.py` applies them through three stated sub-cases rather than
a single per-type judgement call each: C4a (a periodical article, published with its own
volume/issue/page — `article`, `article-journal`, `article-magazine`, `article-newspaper`), C4b
(embedded in a paginated host — `chapter`, `entry`, `entry-dictionary`, `entry-encyclopedia`,
`paper-conference`, `review`, `review-book`), C4c (identified by an official/report number — `bill`,
`hearing`, `legal_case`, `legislation`, `regulation`, `treaty`, `patent`, `standard`, `report`). C5
is applied only where republication or translation by a different publisher is ordinary for the type
itself, not merely possible for an instance of it — `book` and `classic`.

**Why:** naming the sub-case is what T003 asks the per-type comment to do ("naming the criterion
that decided it"), and a bare "C4" or "C5" on nine and two types respectively would not distinguish
why a periodical article and a legal filing both count as "numbered" for different reasons. The
sub-cases are visible in `fieldgroups.py`'s own comment block above `TYPE_GROUPS`, so this entry
records that they exist and why, not what they are — that would drift out of sync with the code.

**Revisit if:** a type is added or reclassified and its C4/C5 status is unclear from the three
sub-cases as stated — that is a sign the sub-cases themselves need a fourth case rather than a
one-off exception on the new type.

**ADR:** none — an implementation note on how one criterion was applied, superseded in substance by D12's re-derivation.

### D12 — The mapping's re-derivation applies plan.md D-1's full itemized C2 evidence, not only the named defect list

**Decision:** T030's defect paragraph names 11 types needing `container` plus `software` needing
`publication`. Its own instruction, though, is to "re-run the whole per-type assignment against the
corrected criteria... every type, not only the ones named above — the named ones are the symptom,
the criterion misreading is the cause." Reading plan.md D-1 point 2 in full (not just the sentence
quoted in the defect paragraph) surfaces the same misreading pattern in three more places: the
paragraph's closing sentence names four clusters (`legal`/`review`/`event`/`physical`) the first
pass evidently treated as the complete list, but the paragraph's itemized evidence ahead of that
sentence separately states `chapter-number` names song, `number-of-volumes`/`ISBN` name "the
book-like types", and `authority`/`jurisdiction`/`division` name patent *in addition to* the named
legal-types cluster — patent itself is not one of legal_case/legislation/bill/hearing/regulation/
treaty, so it needed the itemized reading and never got it. `song`, `book` and `patent` therefore
gained `numbering`, `numbering` and `legal` respectively, on the same evidentiary basis as the
container fix, with their own failing tests added first.

**Why defensible:** this is the same defect, not a new one — a partial reading of the same paragraph
of evidence, corrected by reading the whole of it, exactly as the task instructs. No group was
removed, no existing test weakened, and each addition has its own red-then-green test naming the
exact plan.md clause it rests on.

**Consequence:** `book`'s resolved field count (36) exceeds the stated 16–35 plausibility band by
one. That band is a check against Zotero's coverage, not a rule Zotero's schema is entitled to
enforce here — Zotero's own schema does not surface an equivalent of `number-of-volumes` for its
book type, so a set the criteria produce correctly can still sit outside a check built from a
different source's coverage. Documented in place in `TYPE_GROUPS`' own comment rather than trimmed
to fit the band.

**Revisit if:** a later pass finds plan.md D-1's itemized list names still more types this
re-derivation did not catch — check against the full text of point 2, not this decision's summary
of it, since the summary is necessarily lossy.

**ADR:** none — the correction is recorded in plan D-1 and in the mapping's own comments; ADR 0020 states the resulting rule.

## What the form never touches

From 008, clarification session 2026-08-13 (clarification scan).

- Q: An item carries two JSON fields, `categories` and `custom`, which exist to round-trip data the conversion boundary owns. Do they appear on the form? → A: No, and editing a reference must leave them exactly as they were. They hold content whose shape the person editing has no way to reason about, and a text box containing raw JSON is a way to lose data rather than a way to edit it. Preserving them untouched is a requirement, not a side effect of leaving them off the form.

From 008.

### D2 — `categories` and `custom` stay off the form and must survive it

**Ambiguous:** both are scalar-ish fields on the item, so a form covering "the reference's own
scalar record" would nominally include them.

**Chosen:** neither appears on the form, and a save must leave both exactly as they were (FR-013).

**Why:** they carry structured content the conversion boundary owns, in a shape the person editing
has no way to reason about. A textarea holding raw JSON is a way to lose data, not a way to edit
it. The requirement is written as preservation rather than omission because leaving a field off a
form is not by itself a guarantee it survives — a form that rebuilds the record rather than
updating it would drop them silently, and Article XI treats losing stored bibliographic content as
the failure to design against.

**ADR:** none — the preservation guarantee it states is recorded architecturally in ADR 0021; which two fields sit behind it is a detail of this form and nothing downstream inherits it.

From 012, clarification session 2026-08-25 (clarification scan).

- Q: A contributor record holds nine fields — family, given, two particles, suffix, literal, and three flags a citation processor reads. Which does a person meet? → A: Family and given plainly, with the particles, the suffix and the organizational form reachable rather than laid out, exactly as the scalar fields and the date slots are treated. The three flags — `comma_suffix`, `static_ordering`, `parse_names` — are signals to a downstream citation processor, and a person entering a reference has no basis on which to set them. They stay off the form and are preserved unchanged, the same treatment FS-012 gave `categories` and `custom`.

From 012.

### D3 — Which parts of a contributor a person meets

**Self-resolved.** A contributor record holds nine fields. Presenting all nine is exactly the raw
structure the issue objects to, and three of them —
`comma_suffix`, `static_ordering`, `parse_names` — are signals to a downstream citation processor
about how to render a name. A person entering a reference has no basis on which to set them and no
way to see what setting them would do.

Resolved by two precedents already in the package rather than by a new rule:

- FS-012 kept `categories` and `custom` off the form and required them preserved exactly, because
  they hold content whose shape the person editing cannot reason about. The processor flags are the
  same case, so they get the same treatment (FR-010).
- FS-012 presented the fields that apply and made the rest reachable. Family and given are what a
  person has; particles, suffix and the unparsed form are what some names need. Same shape (FR-009).

**ADR:** none — applies a rule FS-012 already established (present what applies, keep the rest reachable, never declare what the person editing cannot reason about) to one further record.

## The citation key

From 008, clarification session 2026-08-13 (intake).

- Q: The citation key is required, and nothing outside the RIS importer produces one. Does the person type it, and what happens when it collides with a key already stored? → A: The person types it, and a collision is not the software's problem. A citation key is a handle for writing bibliographies, and keeping keys distinct is the same kind of concern in every other reference manager: something the person creates deliberately and resolves themselves. Nothing here warns, refuses, or rewrites. The store's own de-duplication on the import path contradicts this and is tracked separately as issue #69; this feature does not depend on that being fixed first.

From 008.

### D5 — Citation-key collisions are not handled at all

**Settled at intake by the maintainer:** nothing warns, refuses, or rewrites. A citation key is a
handle for writing bibliographies, and keeping keys distinct is the person's business, as in every
other reference manager.

**Consequence worth stating:** the import path contradicts this. `_resolve_citation_key` in
`converters.py` looks a key up across the whole store and appends a numeric suffix until it finds
a free one, so an imported `smith2020` can land as `smith2020-2`. `CONTEXT.md` documents that
de-duplication as a contract. Both are wrong under this posture and are tracked as issue #69,
which resolves separately. This feature does not depend on that landing first: the create form
stores what it is given either way.

**ADR:** docs/adr/0023-citation-key-uniqueness-is-the-readers-concern.md — which supersedes ADR 0001.

## What a reference needs

From 008, clarification session 2026-08-13 (clarification scan).

- Q: Is a reference valid with nothing but an item type and a citation key? → A: Yes. Contributors, dates and identifiers are optional, and the catalogue and reference pages render an item whose related collections are empty. Requiring more would make a reference with only its type and key impossible to record.

From 008.

### D7 — A reference with no contributors is valid

Forced by the split with #48, which owns contributors, dates and identifiers. Between this feature
and that one the interface can create a reference nobody is credited on. Acceptable because the
catalogue and reference pages already render an item whose related collections are empty, and
because requiring a contributor would make this feature undeliverable until #48 lands.

## Where each flow starts and ends, and removing a reference

From 008, clarification session 2026-08-13 (clarification scan).

- Q: Where does each flow start, and where does it end? → A: Adding starts from the catalogue page and ends on the new reference's own page. Correcting and removing start from the reference's page; correcting ends there too, and removing ends back at the catalogue.

- Q: Can several references be removed at once? → A: No. Removal acts on one reference, behind a confirmation that names it. Selecting many rows and acting on them together is a different interaction with a different failure mode, and no issue in R6 asks for it.

- Q: Removing a reference cascades to its contributor links, dates and identifiers. What happens to the contributor records themselves? → A: They survive. A `Name` is shared across items and role-neutral, so deleting the reference removes that item's claim on the contributor and never the contributor. A contributor left credited on nothing keeps their own page, which then lists nothing.

From 008.

### D6 — One reference per removal

**Ambiguous:** nothing in the request rules on acting over many references at once.

**Chosen:** removal takes one reference behind a confirmation naming it (FR-022).

**Why:** selecting rows and acting on them together is a different interaction with a different
failure mode — a mis-click removes a set rather than an item, and a confirmation page cannot name
what is going in any useful way. No issue in R6 asks for it. It stays available as its own request
if the need turns out to be real.

**ADR:** none — one interaction on one page, reversible by adding the other; no future work is constrained by it.

### D10 — The first story registers only the create route; update/delete wait for their own stories

**Decision:** `tasks.md` T008 reads "Add the three routes to `literature/ui/urls.py`", and T007's own
test asks that every action in every view's `crud_views` reverses. Taken literally, both would need
`literature:item-update` and `literature:item-delete` registered now, alongside `literature:item-create`.
This story covered only Phase 1 and Phase 2 (US-1) — `ItemUpdateView` (T017) and
`ItemDeleteView` (T020) are separate stories' own tasks, built on their own branches. `path()`
needs a real callable at import time, so registering those two routes now would mean either writing
stub view classes for stories not in this one, or the routes 500ing on import. Neither is this
story's to do. `literature/ui/urls.py` gains only `add/ → item-create` here; T007's test (T007 in
`tests/test_ui/test_urls.py`) checks, per view, every action the view's own `show_<action>_action`
flags actually mark shown, rather than every key an eventually-shared `CRUD_VIEWS` dict happens to
carry. `CRUD_VIEWS` itself (`literature/ui/views.py`) is still defined with all five actions, matching
D-6's end state, and assigned to `ItemListView`/`ItemCreateView` now — safe, because neither view's
code path ever calls `resolve_crud_url("update")` or `("delete")`.

**Why defensible:** no functional guarantee is weakened. The specific failure D-6/T007 exist to
prevent — an action a view *shows* with no resolvable route, raising `NoReverseMatch` inside
`get_breadcrumbs()` — cannot occur from this story's diff, because nothing this story ships ever
shows "update" or "delete". Building placeholder view classes to satisfy the literal test text would
be scope creep into T017/T020, and duplicating work across branches is worse than a route arriving
one story later than `tasks.md`'s single-session phrasing assumed.

**Revisit if:** the US-2 or US-3 story's instructions do not already say to add its own route
alongside its view — if they don't, that is a gap in those instructions, not something to patch here.

**ADR:** none — sequencing between two stories in one feature, resolved before the feature ships.

### D13 — The edit story sets `show_update_action` but not `show_delete_action` on `ItemDetailView`

**Decision:** tasks.md's T018 text reads `show_update_action = show_delete_action = True`. Only
`show_update_action` was set. `directory` still names `["update", "delete"]`, matching tasks.md and
`MVPDetailView`'s own default, and `crud_views = CRUD_VIEWS` still carries a `"delete"` key — neither
of those two is the part left out.

**Why:** the note the US2 story inherited from US1 is explicit that `item-delete` is US-3's own task,
not this story's: "US1 deliberately did not register item-update or item-delete because their views
did not exist... Registering item-update is yours; item-delete belongs to US3." `ItemDeleteView` does
not exist on this branch and no route named `literature:item-delete` is registered.
`CRUDDirectoryMixin.resolve_crud_url()` (django-mvp) only calls Django's `reverse()` for an action
once `show_action()` — reading `show_<action>_action` — returns `True`; it returns `None` first for
every action whose flag is unset or falsy. Setting `show_delete_action = True` here, with no matching
route, would make every single GET to the reference page raise `NoReverseMatch` from
`ItemDetailView.get_context_data()` (`CRUDDirectoryMixin.get_directory()` iterates the whole
`directory` list unconditionally) — not a partial degradation, a 500 on every existing
`TestItemDetailView`/`TestReferencePageReadability` test and on the page itself. Leaving the flag
unset costs nothing at this action's own call sites: `resolve_crud_url("delete")` still returns
`None` safely (the `show_action()` check runs before `reverse()`, not after), so the key's presence
in `crud_views`/`directory` is inert until US-3 sets the flag.

**Consequence:** T018's own instruction to "Extend `TestItemDetailView` with a test that the Edit and
Delete actions render and point at the right routes" is only partly done — one test was added,
asserting the Edit action's href. No Delete-action test was added, since there is nothing for it to
assert yet (the button does not render, correctly, because `show_delete_action` is unset).

**Why defensible:** the instructions that scoped this story's files and tasks are more specific than
tasks.md's general text on exactly this point, and following tasks.md literally here would ship a
broken reference page — verified, not assumed: `NoReverseMatch` is `CRUDDirectoryMixin`'s documented
behaviour for a shown action with no matching route ("A shown action whose route does not exist
raises `NoReverseMatch` rather than dropping the link, so the misconfiguration surfaces").

**Revisit if:** US-3 lands `ItemDeleteView` and its route — at that point `show_delete_action = True`
becomes safe to set on `ItemDetailView`, and the Delete-action test tasks.md's T018 describes belongs
there, not here.

**ADR:** none — sequencing between two stories, resolved when US-3 registered the route.

### D14 — The delete story blocked at the time of writing: the delete confirmation page could not render

**Decision:** `ItemDeleteView`, its route and `ItemDetailView.show_delete_action = True` are
implemented exactly as T020 and plan.md D-7 specify. `TestItemDeleteView`'s three GET-rendering
scenarios (confirmation renders, decline returns to the reference, an inherited `?back` is honoured)
still fail — not from anything wrong in `ItemDeleteView`, but because django-mvp's `delete_view.html`
cannot be compiled at all under this repository's current settings. `TestItemDeleteView`'s four other
scenarios (POST removal and cascade, `Name` survival, empty-state, 404) and every other new/extended
test (`TestItemDetailView`'s delete-action render test, `TestDeleteRouteReverses`,
`TestCRUDViewsReverse` with `ItemDeleteView` added) pass, because none of them render that template.

**Root cause, verified directly, not assumed:**

```
$ DJANGO_SETTINGS_MODULE=tests.settings poetry run python -c "
from django.template.loader import get_template
get_template('cotton/form/render.html')"
django.template.exceptions.TemplateSyntaxError: crispy tag's template_pack argument
should be in ('uni_form', 'bootstrap3', 'bootstrap4')
```

That call carries no view, no request, no form — the template alone fails to *compile*.
`cotton/form/render.html` (installed `mvp` package) reads:

```
{% if form.helper %}
  {% crispy form %}
{% else %}
  {{ form|crispy }}
{% endif %}
```

Django's template parser compiles **both** branches of an `{% if %}` at first-compile time,
regardless of which branch a given render will take — `do_if` calls `parser.parse(("elif", "else",
"endif"))` immediately, which is what invokes crispy-forms' `{% crispy %}` tag compiler
(`do_uni_form`) unconditionally. `do_uni_form` (`crispy_forms/templatetags/crispy_forms_tags.py:242`)
initialises `template_pack` to `get_template_pack()` — this repo's `CRISPY_TEMPLATE_PACK = "tailwind"`
(plan.md D-5) — whether or not the tag was given an explicit pack argument, and always validates it
against `CRISPY_ALLOWED_TEMPLATE_PACKS`, which defaults to `("uni_form", "bootstrap3", "bootstrap4")`
when unset. Neither `tests/settings.py` nor `demo/settings.py` sets it. `"tailwind"` is therefore
never a valid pack, and the template cannot compile — not intermittently, not only when `form.helper`
is truthy, always.

**Why plan.md D-5's own text is what let this through:** D-5 states "the `CRISPY_ALLOWED_TEMPLATE_PACKS`
assertion beside it stays, because that setting is only consulted when the `{% crispy %}` tag is given
an explicit pack argument, which `cotton/form/render.html` does not do." That is the claim the probe
above disproves: `do_uni_form` validates the *default* pack from `get_template_pack()` exactly the same
way it validates an explicit one — the `if template_pack is not None` guard is true either way, since
`template_pack` is seeded from `get_template_pack()` before any explicit-argument parsing runs. Nothing
caught this at plan time because no page rendered a form through `<c-form :form-obj="...">` until now —
`item_form.html` (US-1, D11) deliberately avoids that exact path for an unrelated reason (grouped
rendering, D-3), and `delete_view.html` is the first template in this feature that does not.

**Why this is not mine to fix:** the mechanical fix is `CRISPY_ALLOWED_TEMPLATE_PACKS = ("tailwind",)`
(or a tuple including it) in `tests/settings.py` and `demo/settings.py` — both outside the files this
story could change, and `tests/test_ui/test_smoke.py` carries a pre-existing, not-mine-to-modify assertion
(`assert not hasattr(settings, "CRISPY_ALLOWED_TEMPLATE_PACKS")`) that a same-file fix would have to
contradict. The other route — writing `literature/ui/templates/literature/ui/item_delete.html` to route
around the broken upstream template — is exactly what plan.md D-7 and the story's instructions both say not to do
("django-mvp's `delete_view.html` renders the whole confirmation page... Write no template"), and
`literature/ui/templates/` was outside the story's files regardless. No attribute on `MVPDeleteView` changes which
branch of `cotton/form/render.html` gets *compiled* — only which one runs, and the crash happens before
either runs.

**Consequence:** T020 ships `ItemDeleteView`, the route and the detail-page flag/test as specified, and
is reported `blocked` rather than `done` — three of `TestItemDeleteView`'s seven scenarios stay red
until a settings change lands that this story's scope cannot make.

**Revisit if:** a follow-up (settings-scoped) change sets `CRISPY_ALLOWED_TEMPLATE_PACKS` to include
`"tailwind"` in both settings modules, corrects plan.md D-5's mistaken claim, and updates
`test_smoke.py`'s assertion under its own Article I decision record — at that point the three blocked
scenarios need no further code change, only a re-run.

**ADR:** none — a finding, resolved by D15; the resulting configuration requirement lives beside the setting itself.

### D15 — The crispy allowlist, and why two stories passed over the same defect

*Resolves D14, which was written while the story was blocked and is left in place as the finding.*

**Found by US-3, by reproduction rather than inference:** `get_template("cotton/form/render.html")`
raises `TemplateSyntaxError: crispy tag's template_pack argument should be in ('uni_form',
'bootstrap3', 'bootstrap4')` with no request, no view and no form involved.

**Cause:** the `{% crispy %}` tag validates the resolved template pack against
`CRISPY_ALLOWED_TEMPLATE_PACKS` when the template is *compiled*, not when it is rendered. The
default allowlist does not contain `tailwind`, so every template carrying the tag fails to compile
— whatever arguments the tag is given, and whichever branch of a surrounding `{% if %}` would run.

**Why US-1 and US-2 did not hit it:** `item_form.html` overrides `page.content` in full and passes
no `:form-obj`, precisely so `cotton/form/render.html` never fires. The create and update pages
therefore never compile it. The delete page renders django-mvp's own `delete_view.html` unmodified,
per D-7, and that is the first template in the feature to reach the tag.

**Fixed on the feature branch rather than in the story**, because both settings modules are outside
US-3's editable scope and writing a replacement delete template — the only in-scope alternative — is
exactly what D-7 says not to do. `CRISPY_ALLOWED_TEMPLATE_PACKS = ["tailwind"]` now sits beside
`CRISPY_TEMPLATE_PACK` in `tests/settings.py` and `demo/settings.py`, matching what django-mvp's own
demo does, and `tests/test_ui/test_smoke.py`'s second stale assertion is dropped under the same
Article I decision as the first.

**The part worth keeping.** The claim this corrects came from the design review and I wrote it
into the plan without reproducing it. It was specific, plausible and cited real source lines, and it
was wrong — the review read the code path for an explicit pack argument and generalised. A design
review is evidence, not a verdict, and a claim about *when* a check fires is exactly the kind that
costs three minutes to run and a story to discover.

**ADR:** none — a configuration requirement of a dependency this package already declares, and it
lands in the settings modules with its reason beside it.

## Building the page from components

From 008, clarification session 2026-08-13 (clarification scan).

- Q: Does this feature build any form widget or styling of its own? → A: The editor is built from components of this package, each self-contained so that swapping one for a django-mvp-forms component later is a small change. A gap in django-mvp's own set is still raised upstream rather than solved locally, and a local bridge is temporary and comes out when a django-mvp release carries the component.

From 008.

### Planning inputs (not requirements)

Recorded here so they reach planning without being mistaken for statements about what the feature does.

- **Alpine.js is available and is the preferred mechanism for type scoping** (maintainer,
  2026-08-13). django-mvp ships it, so showing and hiding the form's field sets on a change of
  item type belongs in the browser rather than in a server round trip.
- **The form stack is already present.** django-mvp ships create, update and delete view bases, and
  both settings modules already install crispy-forms and crispy-tailwind. FR-026's no-custom-
  components rule points the same way: compose what is there. *(Corrected at the design review: the apps are
  installed but `CRISPY_TEMPLATE_PACK` is not set, which raises `AttributeError` on the first form
  render — see plan D-5.)*
- **The detail view's inherited CRUD link names are currently unnamespaced.** `ItemDetailView`
  overrides `crud_views` with only `list` and `detail` under the `literature:` namespace, so any
  inherited create/update/delete link would fail to reverse. Wiring the new views is where that
  gets settled.
- **The architecture test is a live constraint.** `tests/test_ui/test_architecture.py` asserts no
  core module imports `mvp`, `crispy_forms` or `literature.ui`. Form code lives in the UI app.

**ADR:** none — a consequence of where #47 and #48 were split, and it stops being true when #48 lands.

### D8 — Design-review outcome (2026-08-13)

One design review, three lenses, one round. Thirteen findings, three verified high, all applied as edits
to `plan.md` and `tasks.md`; the itemised list is at the end of `tasks.md`. Nothing was carried as a
watch item, because every finding was cheap enough to fix at plan time — which is the stage working
as intended.

The three that would have cost a rework cycle if they had surfaced against a diff:

- **Every `show_<action>_action` defaults to `False`.** Listing an action in `directory` renders no
  button without its flag, and a CRUD shorthand in `success_url` silently degrades to a literal
  relative redirect. Every entry point and every landing page in the plan depended on flags the plan
  never mentioned.
- **django-mvp's stock submit buttons post `default_next=list`, and that is consulted before
  `success_url`.** Every save through the rendered page would have landed on the catalogue instead of
  the reference. The tests as first written would not have caught it, because a test posting a bare
  field dict never sends the parameter the button does.
- **Nothing seeded the Alpine scope from the server.** `cotton/form/index.html` opens
  `x-data="{form: {}}"` with an empty object, so `x-model` on the type select would have written
  undefined over the stored item type on every edit page, and the group guard would have thrown on a
  blank create page.

The security lens produced no finding. The review confirmed D-3's no-loss guarantee holds as a data
claim and supplied the limit now written into D-3: it is structural for the rendered page, not for
the endpoint, because any POST omitting a field still blanks it.

It also caught that `plan.md` and `research.md` both said `Item` has 89 fields. That was a count of
every field in `models.py` across all five models. `Item` declares 64, of which 60 reach the form.
Neither conclusion the figure was cited for changes at 60.

**ADR:** none — this is a record of one review round, not a decision anything downstream inherits.

## Contributors

From 012, clarification session 2026-08-25 (intake).

- Q: When someone adds a contributor, do they pick from the contributors the catalogue already holds, or does a fresh record get created every time? → A: The field completes from the stored names, and a new record is created every time regardless. Accepting a completion asserts how the name is spelled, never who the person is. A field that bound the reference to a stored record would put an identity judgement in front of someone who is reading a name off a PDF, at the one moment they are least equipped to make it, and they would take the first plausible match without knowing they had decided anything. Nothing in the record can tell two same-named people apart — CSL JSON carries no author identifier — so the interface must not act as though something can. This extends ADR-0009 and ADR-0017 from reading to entry rather than carving an exception out of them. Joining records that do name the same person is a feature in its own right, filed as #112.

From 012, clarification session 2026-08-25 (clarification scan).

- Q: Does reordering contributors require a change to the stored data model? → A: No. A contributor's position is numbered within its role, assigned when the link is first stored, and the interface sets it explicitly when the order changes. Nothing is added, widened or constrained, and no migration is introduced.

- Q: What happens when the same contributor name is entered twice in the same role on one reference? → A: It is stored. Each entry creates its own record, so nothing collides, and the interface does not decide that two identically-spelled contributors are one person — on entry any more than on a page. It is very likely a slip, but the same reasoning that governs the completion field governs this: the software does not conclude identity, and a duplicate is the recoverable direction.

- Q: Does removing a contributor from a reference delete the contributor? → A: No, for the same reason removing a reference does not. A contributor record is shared and role-neutral, so removing it from a reference removes that reference's claim on it and never the record. A contributor left credited on nothing keeps their own page, which then lists nothing.

- Q: Can contributors be reordered across roles — an editor moved above an author? → A: No. Positions are numbered independently within each role, so reordering acts inside one role and never disturbs another. There is no single combined list to reorder, and presenting one would imply an ordering the store does not hold.

From 012.

### D1 — Completion, not selection

**Settled at intake.** The obvious design for a contributor field is a searchable select over the
stored names: type a few letters, pick the matching contributor, and the reference links to that
record. It was the first thing proposed and it was wrong.

The failure is not in the widget, it is in what the widget asks. Selecting a stored record asserts
that this reference's contributor is the same person as that record's. The person doing it is
reading a name off a PDF and thinking about the reference, and they will take the first plausible
match — not out of carelessness, but because the interface presented it as the ordinary action and
gave them no reason to think a judgement was being made. When two stored records carry the same
name and belong to different people, that judgement is wrong roughly half the time, invisibly.

Nothing in the record can prevent it. A contributor holds family, given, particles, suffix,
an unparsed form, and three flags a citation processor reads. CSL JSON 1.0.2 defines no author
identifier — there is no ORCID field, no identity of any kind — so two same-named people are two
byte-identical records and no presentation of them can be made to disambiguate.

The alternative considered was to create a record every time and offer no completion at all. That
is correct and tiresome, and the tiresomeness is real: a person maintaining a library retypes the
same collaborator repeatedly.

**Completion resolves it because the two costs turn out to be separable.** A binding select buys
keystrokes and costs correctness. Completion buys the same keystrokes and costs nothing, because
accepting completed text is the same act as typing it. What gets stored is identical either way.

Consequences, accepted:

- Duplicate records accumulate and the interface never offers a way down. This is already the
  catalogue's condition — imports produce duplicates freely, which is precisely why ADR-0017
  exists — so the feature does not introduce it, it declines to solve it here. #112 does.
- Someone who genuinely wants one shared record for a contributor cannot get one through this
  interface. That is where a merge belongs, with every credit visible and a person deciding.
- The error direction is deliberate. A duplicate is recoverable: a merge can join two records
  later and the evidence for the merge is still present. Crediting the wrong person's record is
  not: that record then holds two people's work and unpicking it means re-deciding every credit
  on it individually, with nothing recording which were wrong. **Where identity is ambiguous,
  make the recoverable error.**

This extends ADR-0009 (an import never matches against stored items) and ADR-0017 (identical
stored names are not merged) from reading to entry. Both say the package does not decide two
records describe the same thing. A binding select would have been an exception to that on the one
surface where the consequence is permanent.

This warrants an ADR of its own, proposed at planning, since it governs the write side of the
whole front end rather than this feature alone.

**ADR:** docs/adr/0031-completion-suggests-a-spelling-never-a-record.md

### D5 — Reordering needs no model change

**Self-resolved.** A contributor's position is numbered within its `(item, role)` group and
assigned when the link is first stored (ADR-0005). It is marked non-editable, which excludes it
from generated forms but places no restriction on what the interface may write. Reordering
therefore means the view assigns positions explicitly, and no field is added, widened or
constrained (FR-039).

Reordering across roles was rejected: positions are numbered independently per role, so there is no
single combined list, and presenting one would imply an ordering the catalogue does not hold.

**ADR:** none — a finding that an existing model decision (ADR-0005) already permits what the interface needs. It adds no rule and changes no field.

### D9 — Same name twice in one role

**Self-resolved.** Each entry creates its own record, so nothing collides with the constraint that
keeps one contributor from appearing twice in a role. It is very likely a slip. It is stored anyway
and nothing warns, for D1's reason: the software does not conclude that two identically-spelled
contributors are one person, and a duplicate is the recoverable direction.

**ADR:** none — a direct consequence of ADR-0031, listed there among what that decision rules out.

### D12 — A native element, not a component

The contributor name field is an HTML `<datalist>`: a text input with attached suggestions, where
accepting one writes its text and nothing else happens.

This was expected to be the feature's one external dependency. django-mvp ships no combobox,
autocomplete or enhanced select, and the standing rule sends a gap upstream rather than solving it
locally, so it was carried, when the specification was approved, as the one risk depending on another repository.

It turned out not to bite, and the reason is worth keeping: **a binding select would have needed a
component, and completion needs an element.** D1 chose completion because binding puts an identity
judgement in front of someone unequipped to make it. That the same choice also removed the
dependency is not a coincidence — the simpler semantics were the correct ones, and simpler semantics
needed less machinery.

**ADR:** docs/adr/0031-completion-suggests-a-spelling-never-a-record.md — recorded there as part of the decision itself, since a control that posts an identifier would be a different decision rather than a different rendering of this one.

### D13 — Reordering is by number, and the affordance is filed upstream

Contributors are reordered by changing a position number, through Django's own formset ordering.
django-mvp has no reordering support and deliberately dropped the Alpine sort plugin from its
bundle, so a drag affordance would mean writing a component this package is not allowed to write.

Recorded rather than left as a silent limitation, because it is the part of this feature a person
will notice and ask about. A drag affordance is raised with django-mvp; when a release carries one,
this becomes a template change and nothing else.

**ADR:** none — a limitation of the toolkit release this package builds on, not a rule to carry forward. It is raised upstream and becomes a template change when a release carries the affordance.

### D15 — The contributor set renders through the packaged component

**Self-resolved.** T009 reached the role headings a 26-role, one-page list needs by copying
`cotton/form/formset/index.html` into `item_form.html` and editing the copy — its Alpine
initialisation, its management-form handling, its column-heading grid, its template filters and its
script tag, all duplicated. That is django-mvp's own internal surface, forked. It had already
drifted: the copy switched its headings at `md` while the packaged row it wraps switches to a grid
at `sm`, so between those widths the columns rendered with no headings and no field label either —
the row's own label is already `sr-only` at that width.

T012a removes the fork. The set renders through `<c-form.formset layout="tabular" />`, exactly as
the date and identifier sets do. `ContributorInline.sort_forms()` stays — it is the base class's own
display hook, not a fork, and it is what keeps one role's rows adjacent so their positions still
read as a coherent sequence. No heading is missed: each row's own role field is its first column and
names the role directly.

Per-row grouping (a heading marking where one role's rows end and the next begin) and a row-level
disclosure (folding the particles, the suffix and the unparsed name out of the row's own columns)
are both genuine gaps in the packaged component, not something this feature can build without
forking it again. Both are raised with django-mvp — django-mvp/django-mvp#306 for the grouping hook
and django-mvp/django-mvp#307 for the disclosure. Until a release carries the disclosure, the
particles, the suffix and the unparsed name ship as ordinary columns.

**ADR:** none — a correction returning this repository to the packaged component. The rule it restores, that the package does not fork its toolkit, already governs.

## Dates

From 012, clarification session 2026-08-25 (intake).

- Q: Does the person meet all six CSL date slots, or just the reference's date? → A: Just the reference's date. `issued` is presented plainly, and the other five slots are reachable rather than laid out — the shape FS-012 settled for the scalar fields. Which slots lead is decided by extending the package's existing item-type-to-field mapping to cover them, so a webpage offers `accessed` up front and a book does not. Six labelled boxes would be the model leaking onto the page, which is what this issue objects to.

From 012, clarification session 2026-08-25 (clarification scan).

- Q: A stored date may hold a season, a circa flag, a literal date, or the unparsed material an import kept when it could not normalize one. What happens to those? → A: They are never silently dropped. A date the form saves preserves every part of it the form did not offer. Following FS-012's rule that a field already holding a value is always shown, a date already carrying a literal or unparsed content shows it, so an imported date that could not be read can be repaired rather than being invisible and unreachable.

From 012.

### D4 — Stored date content the form does not offer

**Self-resolved.** A date holds a season, a circa flag, a literal form, an unparsed string, and the
raw date parts an import kept when it could not normalize the value. Preserving them is
straightforward (FR-017) and follows FS-012's no-loss guarantee.

The interesting case is the import fallback. When an import cannot read a date it keeps the
original material rather than discarding it, so the catalogue holds dates whose only content is
unparsed. If the form does not show that content, those dates are invisible and unreachable
through the interface — the person sees a reference with no date, and the thing that would let
them fix it is sitting in the record where they cannot get at it.

FS-012 already settled the rule that resolves this: a field already holding a value is always
shown, whatever the type mapping says. Applied to dates it makes an unreadable imported date
repairable, which is a large part of what this feature is for (FR-018).

**ADR:** docs/adr/0032-a-related-row-is-kept-by-being-rendered.md — the always-render rule this relies on is one of that record's three parts.

### D16 — A settled date slot is disabled, not hidden

**Self-resolved.** D-6 (plan.md) describes a settled row's slot as "a hidden input beside the slot's
plain-language label." `cotton/form/formset/row.html` renders a form's hidden fields ahead of its
tabular grid, in their own loop, never inside it — a genuine `HiddenInput` for `date_type` would
therefore drop out of the grid entirely on a settled row, while `formset_columns()` still derives the
grid's column count from `empty_form` (T015a's added-row template, where the slot stays a live
choice and so stays in the grid). A settled row would then render one field short of its own row's
column count, and `begin`/`end` would shift left under the wrong headings — a tabular set has no
column left empty for a field a row does not carry.

`ItemDateForm` sets `date_type.disabled = True` on a settled row instead (T013's own docstring).
Django reads a disabled field's value from `initial`, never from the submission, which is the same
guarantee a hidden input gives — the slot cannot be changed by anything posted — while the field
stays visible for `visible_fields()`'s own purposes, so it keeps its column and the row lines up with
every other one. The rendered control is a `<select>` the person cannot open, showing the slot's own
plain-language label as its one selected option — CSL vocabulary is not offered, which is what the
hidden-input wording was protecting against.

This is not filed upstream: nothing about the packaged component needs to change for it, since a
disabled field renders through the same `as_crispy_cell` path as any other and needs no template of
its own.

**ADR:** none — a workaround for one gap in the packaged component's tabular layout, and gone the day a release closes it.

### D19 — A constraint the set polices is excluded from the row's own check

**Self-resolved, when the stories were combined, from a failure only the test matrix saw.** Both duplicate-slot
sets pass on Django 5.2 and failed on Django 6.0, on exactly one case each: clearing a slot's value
and adding a row naming that same slot in one submission. The row doing the adding was refused for
colliding with the row being removed.

The cause is a change in where the constraint is checked, not in what it means. Django 5.2 validates
a model's constraints inside `Model.full_clean()` during `_post_clean`, with the row's own field
exclusions already applied, and the constraint is skipped there because it names the parent link,
which is not one of the row's fields. Django 6.0 splits that into a separate `validate_constraints()`
call on the form, which recomputes its exclusions and does check the constraint.

Either way the row is the wrong party to ask. A row validates one instance against the database as
it stands at that moment, so it cannot see that the row currently holding the slot is flagged for
removal — the removal has not happened yet, and the stored row is still there to be found. Only the
set knows which of its rows are being kept. That is why Django's own cross-row uniqueness check
skips forms flagged for deletion, and it is the same reason `ItemDateFormSet.clean()` and
`ItemIdentifierFormSet.clean()` already do the check themselves, with the message D-8 asked for.

`SetPolicedConstraintMixin` (`literature/ui/forms.py`) therefore excludes one field of the
set-policed constraint from the row's own check. Excluding any single field of a constraint skips
that constraint and leaves every other constraint on the model still validated, so a check
constraint added later is unaffected. The database constraint stays as the final backstop, and the
save order makes the replacement safe: a formset deletes its existing rows before inserting new
ones.

Worth noting for its own sake: this was invisible to every local run, because the lock file pins one
Django version and the matrix tests two.

**ADR:** none — it restores an existing decision's behaviour across a framework change rather than
settling anything new. What it protects, that a slot's value can be replaced in one submission, is
already D-8's.

## Identifiers

From 012, clarification session 2026-08-25 (intake).

- Q: How far does "an identifier that gets rejected should say what is wrong with it" go? → A: As far as there is something to say. ISBN and ISSN carry a check digit, so a value of the right shape with one character mistyped can be told apart from a value of the wrong shape, and that is the commonest real error — a transcription slip, and the case where being shown a well-formed example helps least. DOI, URL, PMID and PMCID carry no check digit and have nothing further to diagnose, so their messages stay as they are. Nothing about what is accepted or rejected changes.

From 012, clarification session 2026-08-25 (clarification scan).

- Q: What happens when someone adds a second identifier of a type the reference already carries — a second ISBN? → A: It is refused, with a message saying the reference already holds an identifier of that type. One identifier per type per reference is a current design limit rather than an oversight, and widening it is a separate feature. The refusal names the limit rather than reporting a database error.

- Q: Does this feature change what the identifier validators accept? → A: No. It changes only what a rejection says. A value accepted today is accepted afterwards and a value rejected today is rejected afterwards, with the ISBN and ISSN messages distinguishing two failures that currently share one message.

From 012, refinement of 2026-08-25.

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

From 012.

### D6 — The identifier limits are inherited, and a refusal explains itself

**Self-resolved.** One identifier per kind per reference is a documented design limit rather than
an oversight, and `CONTEXT.md` records that widening it is a feature rather than a fix. Someone
adding a second ISBN nevertheless has to be told something, and a database constraint error is not
it. The refusal names the limit (FR-030).

**ADR:** none — inherits a limit `CONTEXT.md` already documents and settles the wording of one refusal.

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

### D8 — A person-named kind that matches a known one

**Self-resolved.** Identifier kinds are deliberately open: an unknown kind is stored rather than
rejected, and bypasses format checking (ADR-0002). Meeting that contract in a form creates a gap —
someone who types `isbn` instead of choosing ISBN from the offered set gets an unchecked
identifier, and nothing tells them the check they expected did not happen.

Resolved by matching a typed kind against the known set other than by casing and treating it as
that kind (FR-025). This is an identity assertion, and it is worth naming as one given D1 rejects a
much weaker one. The difference is what is being asserted about: a kind is drawn from a fixed,
enumerated, six-member set the package defines, where `isbn` and `ISBN` cannot denote different
things. A person's name is drawn from an open set where identical spellings routinely do.

**ADR:** none — the boundary it draws against D1 is recorded in ADR-0031's closing note, which is where a reader meeting the question will be.

### D11 — The check-digit distinction covers ISBN alone

**Taken at planning, and it narrows what was approved with the specification.** The intake session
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

### D17 — The identifier kind's completion list is a per-row `<datalist>`, not a page-level one

**Self-resolved, at T022.** FR-023 asks for the six known identifier kinds to be offered while a
kind outside that set stays nameable — the same shape D1/D12 solved for a contributor's name with a
native `<datalist>`. Unlike a contributor's name, the six kinds are not read from the catalogue: they
are `IdentifierType`'s own fixed values, known at import time and identical on every row.

That difference is what settles where the `<datalist>` lives. The contributor list has to be a
page-level element in its own template (`contributor_datalist.html`, T008) because the formset's
`__prefix__` cloning would otherwise rewrite a copy embedded in the row itself, and because its
options come from a queryset the view supplies through the page's own context — one query, not one
per row. Neither reason applies here: the six options need no query and no per-page context, so
`IdentifierKindWidget` (`literature/ui/forms.py`) renders its own `<datalist>` as a sibling of its
`<input>`, keyed off that input's own id. Every row already carries a unique id from the formset's
own numbering (`id_item_identifiers-0-type`, `-1-type`, ...), including one cloned client-side from
`__prefix__`, so a sibling `<datalist>` keyed the same way is cloned right along with it rather than
being left orphaned the way a page-level element embedded in a row would be.

The plan's own file list (`plan.md`, Project Structure) names no second datalist template for this
feature, which is consistent with this reading — a second template was never the right shape for a
static, six-item list. Still native HTML, still no component, still nothing filed upstream: FR-038
is satisfied the same way D1/D12 satisfied it.

**ADR:** none — a placement choice following from the mechanism ADR-0031 fixes. It establishes nothing the next reader needs told separately.

## A rejected save leaves nothing behind, and nothing is lost by a save

From 012, clarification session 2026-08-25 (clarification scan).

- Q: If a save fails validation after contributors have been entered, is anything left behind in the catalogue? → A: No. Nothing is written until the whole edit succeeds. A rejected save leaves the store exactly as it was — no orphaned contributor records from an attempt that never completed — and returns the form with what was entered still in it.

From 012.

### D10 — A rejected save leaves nothing behind

**Self-resolved.** Contributors are new records, so a naive implementation creates them while
processing the form and orphans them when validation fails elsewhere. The catalogue would then
accumulate contributor records credited on nothing, from saves that never happened, with no way for
anyone to tell them from real ones.

Required explicitly (FR-033) rather than left to the implementation: nothing is written until the
whole edit succeeds, and a rejected save returns the form carrying what was entered.

---

*Decisions below were taken at planning, after the measurements in `research.md`. The design
reasoning behind each is in `plan.md`; what is recorded here is the decision itself.*

**ADR:** none — required in the specification as FR-033 and asserted directly by a test. It asks the framework for a guarantee it already provides rather than establishing a new one.

### D14 — The no-loss guarantee is carried into the view

ADR-0021 holds that the server never builds a narrower form, so a hidden field keeps and re-posts its
value and no stored content is discarded by a change of item type. It names its own revisit
condition: a write path that is not the rendered page.

Inline formsets over related rows are that condition. An omitted scalar field is blanked, which is
why the guarantee took the shape it did; an omitted row is simply not there, which is a different
failure with a different fix. So the guarantee is upheld explicitly — a slot holding a value is
always rendered, the parts of a date the form does not offer are never declared and so never
written, and removal is explicit through the formset rather than implied by absence.

**ADR:** docs/adr/0032-a-related-row-is-kept-by-being-rendered.md

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### One page for the whole reference

- **The page is no longer a Django form with sets of related rows.** 008's research section 2 (`MVPCreateView`, `MVPUpdateView`, crispy-forms, the Alpine scope `cotton/form/index.html` opens), D8, D10, D11 and D13, and 012's R1 to R4, D12, D13, D15, D16, D17 and D19 describe an `ItemForm` rendered group by group with inline formsets for contributors, dates and identifiers. Issue 223 replaced it (ADR 0041, which supersedes ADR 0032 and ADR 0034 and in part ADR 0031): the page holds the whole reference in one value and posts it back as JSON, and `literature.ui.editor.EditorState` reads, checks and writes it in one transaction. `ItemForm`, `NameForm`, `ItemIdentifierForm`, the inline sets, `literature.ui.inlines` and `literature.ui.formlayout` are gone; `literature/ui/forms.py` holds only the import forms. `ItemCreateView` is `PermissionRequiredMixin`, `EditorMixin` and django-mvp's `MVPFormView` (with an empty `forms.Form`), and `ItemUpdateView` is the same mixins over `MVPDetailView` (`literature/ui/views.py`). `item_form.html` overrides `page.content-wrapper` and draws the page from the package's own `editor_*` components; it renders no form through crispy, so 008's D11 override of `page.content` is gone with the form.
- **The four tabs are gone.** ADR 0041 records that the page had come to be spread over four tabs, where a problem could sit on a tab the person was not looking at, which is the possibility 012's D2 left open ("established reference managers commonly divide a form of this size across tabs"). The page is one form of six sections with no tabs, as both old specifications' later text (008's FR-034, 012's second intake answer) says.
- **The no-loss guarantee moved into the value.** 012's D14 and ADR 0032 upheld it by always rendering a slot holding a value, declaring nothing the form does not offer, and deleting a row only through the formset's own flag. Now the page opens with every stored column, contributor, identifier and date in the value, so saving what it opened with changes nothing; a contributor, identifier or date is removed only when the person removes it from the value; and a name's processor flags and a date's season, circa flag and raw parts are not in the value at all (`EditorState.from_item`, `EditorState.save`). ADR 0021's limit still holds for a hand-made post: a column it leaves out is saved as empty.
- **Contributor and identifier rows are replaced on every save.** `EditorState.save_contributors` and `save_identifiers` delete the reference's rows and write the value's, so the rows have new keys after every save and the reference's modified time moves even when nothing changed; values, roles and order are unchanged (008's US2 scenario 7, 012's FR-034). A date slot is updated in place (`save_dates`).

### Who may write

- **Writing asks for a model permission** (008's D4: "the write pages are open, exactly as the read pages are"). ADR 0036 superseded ADR 0022: `ItemCreateView` asks for `literature.add_item`, `ItemUpdateView` for `literature.change_item`, `ItemDeleteView` for `literature.delete_item`, and the editor's two helper routes for either of the first two (`AddOrChangePermissionMixin`). The demo signs in to write. 008's first clarification already says so at the source commit. FS-006 holds the rule.

### The type comes first, and the type-to-field mapping

- **The mapping's criteria are defined in the old planning files.** 008's D1, D9 and D12 and 012's R6 point at plan.md D-1 (the criteria C1 to C6 and their sub-cases C2a and C4a to C4c) and D-5 (DC1 to DC6), and the comments beside each entry of `TYPE_GROUPS` and `TYPE_DATE_SLOTS` in `literature/ui/fieldgroups.py` cite those codes and those files. ADR 0020 states the six type-group criteria in order without their codes; the date-slot criteria are written down nowhere else.
- **The scalar fields number 53, not 60** (008's research section 3: "`Item` declares 64 fields — 60 scalar"; D8). Migration `0004` dropped the processor-generated fields `citation_label`, `citation_number`, `first_reference_note_number`, `locator` and `year_suffix` (ADR 0035, FS-001), so 008's note that six fields are "processor-generated or cite-level" now applies to `citation_key` alone. `EditorState.SCALAR_FIELDS` holds the 53 columns the page sets.
- **Which fields lead is decided in the page's script**, from `PRIMARY`, `TYPE_GROUPS`, `GROUPS` and `OWN_PLACE` handed over by `EditorConfig.build()` (`literature/ui/static/literature/item-form.js`, `primaryRows`, `moreGroups`), not by hiding groups of a rendered Django form (008's planning inputs, D11). The guarantees of ADR 0021 hold: every field stays storable, a field holding a value is shown, a change of type keeps values.
- **The date-slot mapping is not wired as a set of rows.** 012's R6 and D16 describe a sibling mapping that pre-filled an inline set of date rows; after ADR 0034 each slot became a field, and after ADR 0041 a slot of the value. `TYPE_DATE_SLOTS` decides which slots the script shows beside the published date (`mainDates`).

### What the form never touches

- **As decided.** `categories` and `custom` are not in `EditorState.SCALAR_FIELDS` and no save writes them; a name's `comma_suffix`, `static_ordering` and `parse_names` are not in a contributor row. One thing changed: 012's intake answer and FR-006 had every contributor entered as a new record. Under ADR 0041 a row left as it was keeps its record, so its flags stay; a changed row keeps and updates its record when nothing else credits it, and gets a new record (without flags) when something does (`EditorState.save_contributors`).

### The citation key

- **The key is made for the person until they type one** (008's intake answer: "The person types it", and D5). 008's US1 scenario 9 and FR-041, added with the redesigned page, made the key from the first author's family name and the issued year until the person types their own (`EditorState.make_key`, `citation_key_auto`). A typed key is stored exactly as typed, and collisions are still not handled (ADR 0023).
- **The import path no longer rewrites a colliding key** (D5: "`_resolve_citation_key` in `converters.py` ... appends a numeric suffix"). Issue 69 is closed and `_resolve_citation_key` no longer exists; ADR 0023 records that the import path was brought into line.

### Where each flow starts and ends, and removing a reference

- **The delete page has a template of its own** (008's plan D-7 and D14: "Write no template"). `literature/ui/templates/literature/ui/item_confirm_delete.html` extends django-mvp's `delete_view.html` and adds a card naming the reference and a warning counting its credits, dates and identifiers, in place of `show_related_objects`' list. `ItemDeleteView` still sets `show_related_objects = True`.
- **The crispy template pack is `daisyui`, not `tailwind`** (008's research section 2, D14, D15: `CRISPY_TEMPLATE_PACK = "tailwind"` and `CRISPY_ALLOWED_TEMPLATE_PACKS = ["tailwind"]`). `tests/settings.py` and `demo/settings.py` set both to `daisyui`, as `docs/ui/installation.md` documents (FS-006). The editor no longer renders through crispy at all; the catalogue's filter form does (FS-008), and django-mvp's own delete page template is drawn under the same settings.
- **The Edit and Delete actions are drawn by permission.** 008's D8 and D13 set `show_update_action` and `show_delete_action` to `True`; they are now `HasPermission(CHANGE_PERMISSION)` and `HasPermission(DELETE_PERMISSION)` on `ItemDetailView`, and the editor's rail draws Delete only when `ItemUpdateView` passes a `delete_url`.
- **django-mvp is pinned far later** (008's research section 2: "`django-mvp (>=0.17,<1.0)` ... resolves 0.17.0"; 012's R1: "The floor rises to 0.19.3"). The `ui` extra declares `django-mvp (>=0.50.0,<0.53)` and `django-mvp-forms (>=0.11.5,<0.13)` (`pyproject.toml`).

### Building the page from components

- **The page's layout and its typed row sets are built in this package** (008's scan answer and FR-026: "A gap in django-mvp's own set is still raised upstream rather than solved locally"). The section cards, the rail, the unsaved marker, the save bar and the role and identifier buttons are the package's own components (`editor_section.html`, `editor_rail.html`, `editor_savebar.html`, `editor_contributor_row.html`, `editor_identifier_row.html`). They are asked for upstream as https://github.com/django-mvp/django-mvp-forms/issues/318 and https://github.com/django-mvp/django-mvp-forms/issues/319, both open, and replacing the local copies once a release carries them is https://github.com/FAIR-DM/django-literature/issues/224.

### Contributors

- **Contributors are reordered by moving and dragging, not by a number** (012's R3 and D13: "Position is entered as a number, not dragged"; D15's ordinary columns). Each row has move up and down buttons, Alt and an arrow on its handle, and a drag handle on a wide screen, all kept within the row's role (`moveContributor`, `handleKey`, `dragStart`, `dragOver` and `RoleGroups` in `item-form.js`). `EditorState.save_contributors` numbers each role's `order` from the value's order. The particles and the suffix are set in a name details dialog (`editor_dialogs.html`), not in columns of the row. django-mvp/django-mvp#306 and #307, raised for the formset, are closed, and the formset is no longer used.
- **Suggestions come from a request, not a `<datalist>` of stored names** (012's R4 and D12; ADR 0031's mechanism). The page asks `ItemNameSuggestionsView` (`literature:item-name-suggestions`) as the person types and gets at most ten spellings, never a record's id (ADR 0041). The family name box still shows them through a `<datalist>` the script fills (`literature-known-names` in `item_form.html`).
- **The identifier type is typed or chosen with buttons, not from a per-row `<datalist>`** (012's D17, `IdentifierKindWidget`, which no longer exists). The page offers a button for each known type the reference does not hold and an "Other" row whose type is typed.

### Dates

- **A date is a slot of the value, not a row of a set or a pair of form fields** (012's D16 and D19, and ADR 0034's `ItemForm` fields). `ItemDateForm`, `ItemDateFormSet`, `DateInline` and `SetPolicedConstraintMixin` are gone. One date per slot needs no duplicate-slot check: the value's `dates` is keyed by slot (`EditorState.date_errors`, `save_dates`).
- **`ItemDate` checks its own start and end now** (012's R5: "`ItemDate` defines no `clean()`"). `ItemDate.clean()` in `literature/models.py` requires a start for any end and an end no earlier than it (FS-001); the editor reports both before saving (`EditorState.date_errors`).
- **The page reads more than ISO dates** (012's R5 grammar table). The script's `DateReader` also reads day-month-year with dots or slashes and month names, and sends the server an ISO partial date, which `EditorState.parse_date` reads with `PartialDate.fromisoformat`.

### Identifiers

- **The ISSN check digit is verified** (012's refinement note, D11, R7, FR-028 and the fourth intake answer as narrowed: "ISBN keeps the distinction and ISSN does not"). Issue 118 was closed on 2026-09-14: `validate_issn` (`literature/validators.py`, `_issn_valid`) computes the check digit and reports a wrong one apart from a wrong shape (`invalid_issn_checksum`), so `0000-000X`, once in the accepted-value list, is refused. The page's own check (`IdentifierChecker.issn` in `item-form.js`) does the same.
- **The editor does not restore an ISSN's hyphen.** `EditorState.identifier_errors` and `save_identifiers` normalise a DOI with `normalize_doi` but not an ISSN with `normalize_issn`, so `00280836` is refused with "Enter a valid ISSN" though the page's own check marks it valid; the CSL JSON import restores the hyphen (`literature/converters.py`).
- **Where a message surfaces** (012's R7: "There is no form editing identifiers today, so the only current surface is the import report"). The editor shows a refused identifier's message on its row, both from the page's own check as it is typed and from the server's when it is saved.
