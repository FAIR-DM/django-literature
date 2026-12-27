# FS-014 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/spec.md (its header's two refinement lines; and its Clarifications: every question of the 2026-08-24 intake session and of the clarification scan, with the scan's opening line; the scan's questions on entries already stored and on whether the feature changes the import contract are also FS-003's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/decisions.md (the opening, and D1 to D14 and D16 to D34; D5, D6, D8, D10, D18, D21 and D22 are also FS-003's, and D9 and D12 also FS-006's, and are worded here as those specifications word them. D15, on the demo's sample file, is FS-018's)

Each section below keeps its own D-number, and the D-, FR-, SC-, US-, AS- and T-numbers it cites belong to old specification 011, importing a bibliography file through the front end, which is now this specification. An AS-number is an acceptance scenario of the story the section is about (AS-12 is the fourth story's twelfth, the unreadable file that offers no confirmation). A T-number names a task in 011's task list, and "Phase 1" to "Phase 10" are that list's phases; "this phase" is the phase a section was written in. Neither `plan.md` nor `tasks.md` is carried over (git keeps them), and "spec.md" means 011's own specification. Several sections record how the feature was built: each phase was built from its own task instructions, and its work was checked again before it was accepted (conformance, lint, type check, tests, the documentation build, and a check, "the guardrail", that flags any edit to a test that existed on the main branch before the work began). "Convergence" is the step where the separately built phases were brought together on one branch and checked as a whole. Research numbers (R1 to R7) are 011's, now in [research.md](research.md). "Spec 005's D19" is decision D19 of old specification 005, importing RIS, now in FS-005's decisions. Bare issue numbers (#107) are this repository's issues, and django-mvp/django-mvp#293 is django-mvp's. Articles are those of this repository's `CONSTITUTION.md`. In the shared sections, old specification 003 is the import contract (FS-003), 004 importing BibTeX (FS-004), 005 importing RIS (FS-005), 008 adding and editing references (FS-012), and 009 and 010 the catalogue's table and its search (FS-008). The clarifications, which were 011's questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 011, the opening of its decisions.

Rationale too long to sit inside `spec.md`, plus every ambiguity resolved without escalating. The
spec stands alone; this file explains why it says what it says.

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

## The import runs in the request, and nothing about it is kept

From 011's spec.md, Clarifications, session 2026-08-24 — intake.

- Q: Does the outcome report need to survive the page, or is it enough to render it once on the response? → A: Once is enough. Nothing about the run is stored, there is no record to return to, and re-importing the file is how the same report is seen again. A persisted import record would mean a model, a list page and a retention decision, and none of that is what the issue asks for.
- Q: Does the import run while the reader waits, or in the background? → A: In the request. Background imports are a later feature with their own specification, and building the waiting version first is what makes the background version worth having.

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: A run that fails partway leaves the entries before the failure stored. Does the reader learn that? → A: The report shows it, because every entry appears with its own outcome — the created ones are created whatever happened after them. The documentation states it as well, since it is the one thing about the import a reader could reasonably assume the other way.

From 011.

### D2 — Nothing about the run is stored

**Ambiguous:** whether the report is a rendering that exists once, or a stored import record the
reader can return to.

**Chosen:** it exists once. No model, no table, no history.

**Why defensible:** an import record is a different feature with its own requirements that nobody
has stated — who may see whose imports, how long they are kept, whether the file itself is kept,
what happens to a record whose references were later deleted. Every one of those is a decision, and
adding a model to this feature would take all of them silently and by default. The issue asks for
the reader to see what became of every entry, which the response satisfies.

The cost is real and worth naming: a reader who navigates away loses the report, and re-running the
import to see it again creates the references a second time, because nothing is de-duplicated
(D5). That is why the report is one page rather than paginated (D4) and why the import page warns
about repeat imports before the reader submits.

If an import history is wanted later it arrives as its own issue, and it can be built without
disturbing anything here — the contract already returns the whole result, so storing it is additive.

**ADR:** `docs/adr/0028-an-import-previews-first-and-stages-its-file.md` — graduated. Its Consequences section carries this rule, including the one narrowing that previewing forced on it.

### D11 — FR-023 is narrowed to the guarantee that can be kept

**Ambiguous:** the specification required that reloading the report not re-run the import. Planning
established that this cannot hold at the same time as FR-031, which stores nothing about the run.

**Chosen:** the report is rendered on the response to the upload. FR-023 now says that one
submission imports the file once and that the report page carries no control that runs it again.

**Why defensible:** the wider guarantee needs the result to survive between two requests, so that
the upload can redirect to a report fetched with an ordinary GET. That means the session. A report
of several hundred entries does not fit a signed-cookie session, so the package would be requiring
its host to run a database or cache session backend — and Article X says a host adopting this
package makes no structural changes to accommodate it. A reusable app does not get to impose that.

What is left is what every server-rendered upload in Django does, including Django's own admin: the
result renders on the POST response, and a reader who reloads meets the browser's resubmission
prompt. The prompt is the browser's, it is familiar, and it asks before doing anything.

This is a criterion written at specification time that implementation reality narrowed before any
code existed, which is what the planning stage is for. It changes no scope, so it does not go back
for the maintainer's approval of the specification; it is raised in the summary of the plan instead, where the maintainer can object
at no cost.

If an import history is built later (D2), the redirect becomes available for free, because the
result would then have somewhere to live that is not the session.

**ADR:** none — superseded by D16 within the same build. What the report page guarantees is recorded in ADR-0028.

## Where the editor lands after an import

From 011's spec.md, Clarifications, session 2026-08-24 — intake.

- Q: The issue's closing sentence allows two landings — a report page, or a redirect to the catalogue carrying a summary message. Which? → A: Always the report page. A summary message on the catalogue is exactly the count the issue rules out, so the redirect is not a variant of the requirement, it is the failure the requirement names.

From 011.

### D1 — The reader always lands on a report, never on the catalogue with a message

**Ambiguous:** the issue's closing sentence offers two landings — a report page, or a redirect back
to the catalogue carrying a message summarising the import.

**Chosen:** always the report page.

**Why defensible:** the same issue's preceding sentence rules the redirect out. "Rather than
guessing from a count" is a requirement that the reader be able to see which entries failed and
why, and a flash message on the catalogue is a count. The two sentences only look like a choice
because the second one lists the shapes a response can take; read against the first, the redirect
is not an acceptable variant of the requirement, it is the outcome the requirement exists to
prevent. Confirmed with the maintainer at intake.

A conditional redirect — report on failures, redirect on a clean run — was the obvious middle and
was rejected too. It makes the interface's behaviour depend on the data, so a reader who has only
ever imported clean files never learns the report exists, and the first time they meet it is the
first time something went wrong. It also gives the demo's guard two paths to walk instead of one.

**ADR:** none — the issue itself ruled out the alternative in its own text, so there is no reasoning here a later reader would come looking for. The landing is described where the page is documented.

### D31 — A carried-out import returns the reader to the catalogue, not to a page of its own

**Ambiguous:** nothing. D30 gave the confirmed import a success page of its own. The maintainer paused the work
to weigh that choice rather than build it, and settled on the redirect.

**Chosen:** confirming redirects to the catalogue, carrying a message that states what was created.
There is no success page and no success address. FR-052 amended, FR-053 reversed, FR-011 amended
because its original wording forbade this ending.

**Why defensible:** the success page had one piece of content — a sentence built from counts — and it
came from the messages framework, which consumes a message on read. Reloading it would leave a page
with nothing on it, which is a page shipped broken on second use. Holding the counts somewhere they
survive a reload means storing a result, which is the thing this design has avoided since D16.

The content was not worth that. Every per-entry detail was on the preview, which the reader has just
read and acted on — that is what the preview is for. What they want next is their catalogue with the
new references in it, and importing another file is one click away in the toolbar this feature added.
Redirecting to the catalogue with a message is Django's own convention for a completed write and is
what this app's create and edit flows already do.

This does reinstate the shape rejected at intake, where a redirect with a summary message was refused
because a count is not a report. That objection held then and does not now: it was aimed at a design
where the count was the *only* thing the reader ever saw. With the preview in front of it, the count
is a confirmation of something already read in full.

**FR-011 is amended rather than struck** because its subject changed. It was written when the import
ran first and the report described what had happened; the preview makes the report come first. What
it was protecting — that nobody learns the outcome from a bare number — is now protected by FR-045 to
FR-050, so the clause forbidding the redirect was defending a door that had moved.

**ADR:** none. The feature-level record is D30 and this refines it; nothing outside this feature
depends on where a confirmed import lands.

## Reaching the import page

From 011's spec.md, Clarifications, session 2026-08-24 — intake.

- Q: Where is the entry point? The original description put a button on every page of the front end. → A: An action in the catalogue table's toolbar, not a global control. The catalogue is where someone is when they decide to add references to it.

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: The catalogue has two presentations — the table it serves by default and the card list a project can route to instead. Does the import action appear on both? → A: On the table only, at the end of its toolbar row after the filters. The card list renders django-mvp's list page as it ships, with no template of the package's own over it, so it carries the create action and nothing more. The import page keeps its named route, so a project serving the card list can still link to it from its own navigation.

From 011.

### D7 — Both catalogue presentations carry the action

**Ambiguous:** The maintainer named the table's toolbar. The package serves two catalogue presentations — the
table by default, and a card list a project can route to instead.

**Chosen:** both, from one definition of the action.

**Why defensible:** FS-008 settled this exact fork for search and filtering, and the reasoning
transfers without modification: a project that chooses the card presentation must not silently lose
a capability, or a documented routing choice becomes a trap. Giving the import to the table alone
would mean a project reading the routing setting had no way to know it was also giving up importing.

Naming the table rather than both is how the entry point was described, not a boundary that was
drawn — the table is what the package serves by default, so it is what "the catalogue" means in
conversation. Raised in the summary put to the maintainer for approval of the specification, so it can be vetoed if that reading is wrong.

**ADR:** none — it follows a precedent set for search and filtering in the previous feature, and the reasoning lives with that precedent rather than being restated per action.

### D14 — "import" is taught to `get_url_kwargs()` as a collection-level action

**Ambiguous:** research.md R2 and the plan both settle on carrying the import URL through
`CRUD_VIEWS` / `directory` / `show_import_action` — django-mvp's own mechanism — but neither names
what `CRUDDirectoryMixin.get_url_kwargs()` actually does with an action it does not recognise.

**Chosen:** `ItemListView` and `ItemTableView` each override `get_url_kwargs()` to return `{}` for
`"import"`, the same as the base class already does for `"list"` and `"create"`.

**Why defensible:** measured directly against the installed package
(`CRUDDirectoryMixin.get_url_kwargs()`, `mvp/views/detail.py`): `if action in {"list", "create"}:
return {}` — anything else falls through to `dict(self.kwargs) or None`. On a list view `self.kwargs`
is always `{}` (no URL captures the route needs), so `dict({}) or None` is `None`, and
`resolve_crud_url("import")` returns `None` before it ever reverses anything. Without this override
`directory.import_url` never resolves and the toolbar action's `{% if directory.import_url %}` never
renders — not a cosmetic gap, the whole seam this feature adds. The override is the narrowest fix:
one `if`, delegating everything else to `super()`, on the two views that show the action — never on
`CatalogueListMixin`, which the contributor page also composes and must not gain either the action
or the URL (hazards, T114).

The one test this forces a second look at is `tests/test_ui/test_urls.py`'s own
`TestCRUDViewsReverse::test_every_action_the_view_shows_reverses`, which mirrors the same
"collection-level actions take no pk" rule as a hardcoded `{"list", "create"}` set, independently of
`get_url_kwargs()`. That set gains `"import"` too, in the same commit as this decision — not a
weakened assertion (it still reverses every shown action with the right kwargs), a corrected mirror
of a rule that genuinely has a third member now. Flagged in the report on the finished task
rather than silently folded in, since the task instructions name only one shipped test as sanctioned to edit.

**Revisit if:** a future action joins `directory` that is genuinely object-level but not yet routed
under a `pk` — the two-branch shape here (`{}` vs `dict(self.kwargs) or None`) would need a third
case rather than a second hardcoded name.

**ADR:** none — how one upstream mechanism is configured. It constrains nothing beyond the two views that override it.

## Choosing the format

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: Which formats does the reader choose from? → A: Whichever formats the installation has configured, read at the time the page is rendered. Today that is BibTeX and RIS. A project that configures a third format sees it in the list without any change to the front end, because the front end asks the configuration rather than carrying its own list.
- Q: What happens when the chosen format does not match the attached file — RIS chosen, a `.bib` file attached? → A: The import runs and the format reports the whole file as one failed entry with its own reason, which already names the mismatch in words a reader can act on. The front end does not sniff the file, and it does not second-guess the reader's choice.

From 011.

### D6 — The format is chosen, never sniffed

**Ambiguous:** the front end could detect the format from the file's extension or its first bytes
rather than asking.

**Chosen:** the reader chooses. The front end does not look at the file.

**Why defensible:** The maintainer specified the choice at intake, and the reasons hold independently.
Detection is a guess that fails silently in the one case that matters: a file whose extension or
opening lines suggest one format while its body is another gets imported as the wrong thing, and
what comes back is entries reported as created and quietly wrong. FS-004 made the same argument
when it refused to read BibLaTeX as classic BibTeX, and reached the same conclusion — a refusal a
reader can act on beats a silent misreading.

When the choice is wrong, the format itself says so in words already written for that purpose
("No BibTeX entries found. Is this a BibTeX file?"), reported through the ordinary report rather
than as an error. So the mismatched case is already handled, by the layer that knows.

The choices offered are read from the installation's configured formats rather than listed in the
front end, so a project that adds a format gets it in the interface for free and this feature never
has to be revisited to add one.

**ADR:** `docs/adr/0029-the-format-is-chosen-never-detected.md` — graduated.

## What a format's `parse` accepts

From 011.

### D10 — The two formats are made to agree on what a file handle is, before any front-end work

**Ambiguous:** the import contract documents `import_file`'s argument as "an open file object, or
anything with a `read()`". Planning established that the two shipped formats mean different things
by it, and that a browser upload satisfies only one of them.

**Chosen:** both formats accept either a text or a binary handle, decoding bytes themselves. It is
the first task of the build, ahead of everything front-end.

**Why defensible:** the measurements are in `research.md` R1 and they are unambiguous — BibTeX
requires text and fails on bytes with `TypeError: cannot use a string pattern on a bytes-like
object`; RIS requires bytes and fails on text with `AttributeError: 'str' object has no attribute
'decode'`. Neither raises to the caller, because the runner catches everything, so each arrives as a
report of one failed entry whose reason names a Python type error. Django hands a view bytes,
always. So without this fix the feature ships a BibTeX path that fails every file with a reason the
reader cannot act on, which is precisely the outcome the report exists to prevent.

The alternative — the view decoding for BibTeX and not for RIS — was rejected on three counts. It
contradicts ADR 0012, which puts decoding with the format on the grounds that only the format knows
its own encoding conventions. It contradicts FR-010, which keeps any reading path out of the front
end. And it breaks for any third format a project configures, which FR-005 explicitly supports; the
front end would be carrying a table of handle types it cannot possibly keep current.

The spec forbids changing the import contract, any model or any converter (FR-028). A format's
`parse` is none of the three, and what changes is not the contract's shape but a documented input
type that two implementations already disagreed about. The change is additive in both directions:
every existing caller keeps working, because each format continues to accept what its own tests
already pass it.

RIS is the one that was right. It owns its decoding and raises a `ParseError` a reader can act on
when the bytes are not decodable. BibTeX gains the same step, with the same error, which is why
this reads as bringing one format up to the other rather than as a new behaviour.

Raised on the tracker in its own right, so the defect has a record that does not depend on anyone
reading this feature's specification.

**ADR:** `docs/adr/0026-a-format-accepts-a-text-or-a-binary-handle.md` — graduated.

### D13 — `RISParser`'s own docstring is amended in place, superseding spec 005's D19

**Decision:** `RISParser.parse`'s class docstring, which stated "Expects `file` opened in
**binary** mode" and cited spec 005's `decisions.md` D19 for why, is rewritten in place (T004) to
say what T004 actually implements: either mode is accepted, a binary read is decoded here as
before, and a text read passes through unchanged. It now names D10 as superseding D19 rather than
silently disagreeing with it.

**Why:** D19 is a real, still-true record of spec 005's own reasoning — RIS's decoding needs the
raw bytes to name an encoding and a byte offset on failure, which is exactly what T004 preserves
for the binary path. Leaving the docstring as "expects binary" after T004 lands would make the one
piece of documentation next to the code actively wrong, which is worse than the stale-but-harmless
module comment elsewhere in `ris.py` claiming "no RIS-to-CSL mapping yet" (unrelated to this task
and out of this phase's scope to fix). D19 itself is not edited — it lives in a different spec's
`decisions.md`, outside this phase's file scope (prohibitions), and it is not wrong about what it
records; it is superseded by a later decision, which is a fact this phase's own D10 already states
in prose. This entry is what makes that supersession discoverable from the code side, not just the
spec-011 side.

**Revisit if:** a third format is added whose own decoding failure needs something a text handle
cannot supply — at that point the "text read passes through unchanged" half of D10 may need its
own carve-out, and D19's original reasoning is the place to start.

**ADR:** none — a docstring brought onto a decision recorded elsewhere (D10, ADR-0026). The supersession is annotated in the file itself, which is where a reader of that class meets it.

## What the report shows

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: The result identifies each entry by a zero-based index. Is that what the reader sees? → A: No. The report counts entries from one, which is how a person counts them in a file, and shows the citation key beside the position wherever the format carries one. The zero-based index stays what it has always been, an identifier in the result the code hands back. This is a deliberate divergence and is written down so nobody later "corrects" one to match the other.
- Q: The issue rules out guessing from a count. Does the report show counts at all? → A: Yes, alongside the per-entry list, never instead of it. How many were created, skipped and failed is the first thing a reader wants; which ones failed and why is the thing they cannot get anywhere else.
- Q: Is the report grouped by outcome, or in the order the entries appear in the file? → A: Source order, so a reader can follow it against the file they submitted. Failed entries are distinguishable within that order rather than lifted out of it.
- Q: A four-hundred-entry file produces a four-hundred-row report. Is the report paginated? → A: No. The report exists once, so a second page of it would be a page the reader cannot return to. It is one page however long the file was.
- Q: `CONTEXT.md` defines *import result* and *entry result* but has no term for the page that renders them. → A: The page is the **import report**, and the glossary gains it as the front end's rendering of an import result. It is a new thing rather than a new word for an existing one, so it does not collide with the synonyms the glossary already retires.

From 011.

### D3 — The report counts entries from one, the contract counts from zero

**Ambiguous:** the import contract identifies every entry result by a zero-based index, deliberately
and for good reason. The report shows entries to a person.

**Chosen:** the report numbers the first entry as one. The contract keeps its zero-based index
unchanged.

**Why defensible:** these are two different jobs. The contract's index is an identifier in a
returned data structure, where zero-based is the convention of the language it is returned in and
matches the position in the list it is returned as. The report's number is a counting word offered
to a reader who is looking at their own file: nobody scrolling a `.bib` export calls the first entry
"entry zero". Aligning them would mean either making the code awkward or making the interface wrong.

This is written down because it is exactly the kind of inconsistency a later reader will find and
"fix" in one direction or the other, restoring the problem. Neither number is a mistake. The
divergence is the decision.

**ADR:** none — a presentation choice at the boundary between a machine-readable contract and a page a person reads. Both numbering schemes are documented where each is used.

### D4 — The report is one page, however long the file was

**Ambiguous:** a four-hundred-entry file produces a four-hundred-row report, which in any other
listing in this package would be paginated.

**Chosen:** no pagination.

**Why defensible:** pagination assumes the pages can be returned to. This report cannot be — it is
not stored (D2), so a second page would have to be reachable only from the first, in one session,
and a reader who reloaded or navigated would lose all of it including the part they had already
read. A long single page is honest about what the report is. It also keeps the thing a reader
most needs, the failed entries, reachable by searching the page in their browser rather than by
walking pages hunting for them.

**ADR:** none — presentation, and revisitable the moment a report becomes something a reader can return to.

### D17 — What the report looks like, settled by use rather than by specification

**Ambiguous:** the specification said what the report must contain and left its presentation open.
Reading a real one showed the difference.

**Chosen:** outcomes render as colour-coded badges. The way back to the catalogue is a button with a
backward arrow, beside a second button that returns to an empty form. The form sits above the results
on the report page, divided from them, so another file can be submitted without navigating away. Where
the file could not be read at all, the submit control reads *Retry* and stays disabled until the
attached file changes.

**Why defensible:** these are the maintainer's, from using the pages, and that is the right source for them — a
specification can require that failures be distinguishable (FR-019) without being able to say what
makes them so on a screen. The one with reasoning worth keeping is the disabled Retry: re-submitting a
file the format could not read produces the identical failure, so a control that invites it is
inviting a wasted round trip. Requiring the attachment to change before the control activates makes the
page say what the reader has to do differently.

Keeping the form on the report page also removes the tension D11 recorded. FR-023's second half — that
the report carry no control re-running the import — was the best available answer when the report was a
dead end. It now carries one deliberately, and the preview is what makes running it again safe.

**ADR:** none — presentation. What a page looks like is settled by reading a real one and changes with the page. It commits nothing structural that a later reader would need the reasoning for.

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: Does the feature change the import contract, any model, or ship a migration? → A: None of the three. It is a front-end path onto a contract that already returns everything the report needs. If something the report requires turns out to be missing from the result, that is a finding raised as its own issue rather than a contract change smuggled in here.

From 011.

### D8 — The front end reads the contract and does not extend it

**Ambiguous:** whether anything the report needs is missing from what the import contract returns.

**Chosen:** nothing is. The feature adds no reading path, changes no converter, and ships no
migration.

**Why defensible:** the contract was written to be exactly this — FS-003 settled the shared import
surface before any format existed, so that adding a format was a mapping exercise rather than a new
public API, and it fixed per-entry outcome reporting as the point of the whole thing. The result
carries an outcome, a position, a handle where the syntax offers one, a reason on every failure, and
the created object. That is the report's every column.

FS-005 set the precedent for what happens if that turns out to be wrong: RIS was positioned as the
proof of the contract, with the rule that a format unable to ship without changing the contract
raises a finding as its own issue rather than amending in place. The same rule applies here, and it
is written into the spec's assumptions so that whoever meets a genuine gap raises it rather than
widening this feature to cover it.

**ADR:** none — a scope statement about this feature, not a commitment beyond it. The contract it declines to extend is documented in its own right.

## A skipped entry's reason

From 011.

### D18 — A skipped entry may carry a reason

**Ambiguous:** the import contract sets a reason if and only if an entry failed, and actively raises if
a skipped entry carries one. So a format that knows exactly why it skipped something has nowhere to
put it, and the report shows a row with no key and no explanation.

**Chosen:** a skipped entry may carry a reason, and both shipped formats supply one. A created entry
still may not.

**Why defensible:** the contract's rule was a reasonable reading of "a reason explains a problem", and
using it showed the reading was too narrow. Skipping is not a failure but it is still something the
reader did not ask for, and every skip in the package has a specific, nameable cause the format
already knows: a comment or preamble block, header material before the first record, a fragment
carrying no type. Withholding it produces a row that a reader cannot act on or even interpret, which
is the outcome the whole feature exists to prevent.

This changes the import contract, which FR-028 forbade, so FR-028 is amended rather than worked
around. The change is additive: a reason on a skipped entry is a field that was previously always
absent, no existing caller can be reading it, and the invariant that a created entry carries none is
untouched. Raised on the tracker in its own right so the contract change has a record that does not
depend on anyone reading this feature's specification.

The alternative — the front end supplying its own words for a skipped row — was rejected outright. It
would mean the interface inventing an explanation the importer never gave, which is worse than saying
nothing.

**ADR:** `docs/adr/0027-a-skipped-entry-may-carry-a-reason.md` — graduated.

### D21 — A pre-existing test in test_base.py is left red by ADR-0027, and reported rather than fixed

**Ambiguous:** nothing in this phase's own instructions, whose list of risks names exactly one shipped test as
sanctioned to edit (`test_results.py::TestEntryResult::test_reason_belongs_only_to_failure`) and say
of any other: stop and report it, do not edit it.
`tests/test_importers/test_base.py::TestReporting::test_skipped_is_distinguishable_from_failed`
constructs `SkipEntry("a comment")` through the generic test double `make_echo_format` and asserts
`result.skipped[0].reason is None`. ADR-0027 carries a `SkipEntry`'s message onto the skipped entry's
reason in exactly the code path (`BibFormat.import_entry`'s conversion-stage handling) this test
exercises, so the assertion is now false: the reason reads `"a comment"`.

There is no way to carry a format's `SkipEntry` message through that shared runner method without
also carrying this test double's — the runner does not, and should not, distinguish a real format
from a test one. Widening `import_entries`'s separate reader-stage handling (the one path that could
have been left untouched) would not have helped: this test's `"skip"` kind raises from `to_csl_json`,
not from `parse`, and neither shipped format raises `SkipEntry` from `parse` at all.

**Chosen:** report the failure, its cause and its file and line, without editing it. The same
guardrail D20 records — a failing pre-existing test is evidence about intent the code may be
contradicting — applies here, and this phase's own instructions withheld authorization to resolve it.

**Why defensible:** the same reasoning D20 gives for why an edit *can* be correct also gives the
condition under which it is not this phase's to make: the intent genuinely changed, at a decision
recorded before this phase touched any code (ADR-0027, issue #107) — but the phase that discovers a
casualty of a sanctioned change is not automatically the phase authorized to adjudicate it, and this
one's instructions said so explicitly. `test_skipped_is_distinguishable_from_failed`'s own assertion is not
wrong about what it once verified — a skip never carrying a reason — it is only wrong about the
contract now, and updating a test to match a contract it predates is exactly the kind of correction
that wants a record and someone reviewing it with the authority this phase was not given.

**Revisit when:** whoever reviews this phase either grants the edit (bringing the test's assertion
onto the amended contract, the same move D20 already made once) or decides the reader-stage path
should carry a reason too, in which case the fix travels together with this test's update.

**ADR:** none — a hand-off inside one build, superseded by D22 the same day. Nothing durable survives it.

### D22 — D21 resolved: both stages carry a skip's reason, and the pre-existing test is brought onto the amended contract

**Ambiguous:** D21's own two-way question, left open for review.

**Chosen:** both of its branches, because they turned out to be the same answer.

`import_entries`'s reader-stage handler now carries a `SkipEntry`'s message through `_skip_reason`,
exactly as `import_entry`'s conversion-stage handler does, and the existing test covering that path
(`test_skipentry_from_the_reader_is_a_skip_not_an_escape`, which already supplied the message
`"trailing junk"`) now asserts it arrives. `test_skipped_is_distinguishable_from_failed`'s final
assertion moves from `reason is None` to the reason its own double supplies.

**Why defensible:** an asymmetry between the two stages is not a smaller change than removing it —
it is a permanent one. It would mean the contract answering "may a skipped entry name what was
skipped?" with "depends which stage recognised it", a distinction the report cannot show and a
reader has no way to interpret. Nothing in the amendment the maintainer approved draws that line: #107 is about
a skipped row being readable, and where in the runner the format raised is an implementation detail
of the format. The one-line widening removes a documented deviation instead of adding one.

The test edit is the move D20 already made and D21 correctly declined to make unilaterally. Its
assertion was true about the contract that preceded ADR-0027 and is false about the amended one;
the test's stated purpose — FR-011, a recognised non-record is not reported as an error — is carried
by its other four assertions, all untouched, and the invariant that a created entry carries no
reason is still asserted in `test_results.py`.

**Verified:** the full suite is green at 1,813 tests, including both edited tests and the widened
reader-stage assertion.

**ADR:** `docs/adr/0027-a-skipped-entry-may-carry-a-reason.md` — graduated. Its Consequences section records both places a format can raise a skip and the two tests it reconciled.

## Entries the catalogue already holds

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: Nothing already stored is compared by the import contract, so importing the same file twice produces two sets of references. What do the import pages do? → A: They flag an entry whose DOI or exact title the catalogue already holds, ticked to be left out unless the reader unticks it, and merge nothing (ADR 0038).

From 011.

### D5 — No duplicate detection, and the import page says so

**Ambiguous:** a reader importing a file they have imported before gets the references twice, and
the interface is the first place anyone would expect that to be caught.

**Chosen:** it is not caught. The import page states plainly, before the reader submits, that a
repeated import creates the references again.

**Why defensible:** the package has settled this twice and refused both times — ADR 0009 states
that no import compares an incoming entry against anything already stored, and ADR 0023 removed
even the batch-scoped collision handling that survived the first decision. `Item.citation_key` is
indexed and deliberately not unique. Acquiring detection in the front end would mean the same file
imported from the interface behaved differently from the same file imported from code, which is a
worse outcome than either behaviour on its own, and it would do it without the decision ever being
taken.

Warning is not detection and costs nothing. It converts a surprise into an informed action, which
is the whole of what the front end can honestly offer here.

**ADR:** `docs/adr/0009-an-import-never-matches-against-stored-items.md` — graduated there already, before this feature. What this decision adds is that the page says so, which is interface text.

## Previewing first, and the staged file

From 011's spec.md, its header.

**Refined**: 2026-08-24 — a preview step, the presentation of the report, and a reason on skipped entries. The maintainer, in session, after using the shipped pages. See `decisions.md` D16-D18.

From 011.

### D16 — Importing previews by default, and the staged file lives on disk

**Ambiguous:** nothing, at specification time. FR-030 forbade a preview and FR-031 stored nothing.
The maintainer reversed both after using the shipped pages, on the grounds that a report which arrives after
the fact cannot change anything.

**Chosen:** submitting the form runs a dry run and reports it as a preview; a control on that page
carries out the import it described. A checkbox on the form skips the preview. The submitted file is
staged on disk between the two requests.

**Why defensible:** the report is the feature. Its whole value is telling a reader what a file did to
their catalogue, and a reader who can only learn that afterwards is left undoing it by hand — with no
duplicate detection (D5) to help them, because a re-import after a bad one doubles the damage. The
importer already supports exactly this: a dry run runs every stage and reports identically inside a
transaction that is rolled back, and it was built at the same time as the contract for this purpose.
The front end was declining to use a capability the core already had.

The cost is that FR-031 no longer holds literally. A file has to survive between the preview and the
confirmation, because a browser will not re-populate a file input and asking a reader to re-attach a
file to confirm it defeats the point of previewing. This is staging, not a record: it is one file, it
is removed when the import it was staged for is carried out, and abandoned ones are swept. No history
of imports is kept and D2 stands unchanged.

django-import-export solves the same problem the same way, and reading its implementation is what
settled the design. Three things in it are not copied and are the reason this is worth writing down:

- **The staged file's identity lives in the session, not in the page.** Its confirm form posts the
  temp filename back as a hidden field, and `process_import` checks only that the requester has import
  permission — which returns true for any admin user unless a setting is configured. Anyone holding a
  name can confirm someone else's staged upload. Here the name is never in the page at all, so a
  request can only confirm what its own session staged. That is FR-042, and it costs nothing.
- **The format is carried with the staged file, not re-read from the confirmation.** Theirs takes the
  format and resource from the confirming POST, so what commits is not guaranteed to be what was
  previewed.
- **Abandoned stagings are swept.** Their `remove()` is called in one place and not in a `finally`, so
  a preview that errors, or that the reader walks away from, leaves the file behind indefinitely.

Their exposure is bounded by the admin being staff-only. Ours would not be — this front end has no
permission model at all (D9) — so the same design without those three changes would be worse here
than it is there.

**ADR:** `docs/adr/0028-an-import-previews-first-and-stages-its-file.md` — graduated.

### D19 — The staging retention window is a judgement call, recorded rather than derived

**Ambiguous:** FR-043 requires that a staged file left behind by an unconfirmed preview eventually be
swept, but names no figure for how long it may sit first.

**Chosen:** 24 hours, as `literature/ui/staging.py`'s `RETENTION_WINDOW` module constant.

**Why defensible:** no requirement or clarification session settled a number, so this is implementation
judgement rather than a reading of the spec, and is recorded here rather than
left as an unexplained constant. A day is long enough that a reader who previews a file and is
interrupted — a phone call, the end of a shift — can still come back and confirm it before it is gone,
and short enough that the unauthenticated, unbounded upload endpoint D12 already accepts does not
accumulate staged files on disk indefinitely between sweeps, which only run on entry to the import view
(T507).

**Revisit if:** a host reports either edge in practice — staged files disappearing before a reader
returns to confirm them, or disk use from abandoned previews becoming a real cost — at which point the
figure itself is what to change, not the mechanism.

**ADR:** none — a value, not a decision. The window is a module-level constant a project can change. ADR-0028 records that it is a judgement call, which is the part worth keeping.

### D28 — A confirmation names which preview it is confirming

**Ambiguous:** nothing in the specification. A review of the refinement found the gap, and it
contradicts a property ADR-0028 states in its own words.

A session stages one file at a time, and previewing again replaces what came before. So a reader who
previews one file, then previews another — a second tab, or going back and submitting again — leaves
the first page still on screen, still showing the first preview and its confirmation control.
Following it imported the *second* file. The page said one thing and the import did another, which is
the precise failure previewing exists to prevent, and it fails the guarantee that what commits is
what was previewed.

**Chosen:** each preview is issued a short random identifier. The session holds the one it last
produced, the page names the one it is describing, and a confirmation is carried out only where the
two agree. A confirmation naming a superseded preview reports that there is nothing to confirm and
imports nothing. It pops nothing and discards nothing while doing so — the reader's live preview is
still theirs to confirm, and a stale tab must not take it from them. A superseded preview's file is
discarded the moment it is superseded, rather than lingering for the retention window.

**Why defensible:** this is the one hidden field the design was careful not to have, so it needs the
distinction stated. `django-import-export` posts the staged file's *name* back, and its check is a
permission that returns true for any admin user, so whoever holds a name can confirm the upload it
refers to. This identifier names nothing on disk. It is checked against the confirming session's own
value, so it reaches nothing on its own, and possessing one grants exactly what possessing a random
string grants. The token itself is still never rendered.

`ConfirmImportForm`'s test asserted "no fields at all", which was a proxy for the real rule — nothing
on this page may name the staged file — and stopped tracking it the moment a field that names nothing
was added. It now asserts the rule: no field called file, token, name, filename, path, format or
resource, and the one field it does carry is hidden and optional.

**ADR:** `docs/adr/0028-an-import-previews-first-and-stages-its-file.md` — graduated. Its Decision
section already claimed this property. It now says how it is kept.

### D29 — The sweep tolerates a file removed from under it

**Ambiguous:** nothing. A review found it.

`sweep()` listed the staging directory and then asked each name for its age. Every entry to the
import page sweeps, so two readers arriving at once walk the same listing, and a confirmation
discards from under it. `FileSystemStorage.get_modified_time` is `os.path.getmtime`, which raises for
a name that has stopped resolving — so the loser of that race got a 500 on an ordinary page load.

**Chosen:** a name that stops resolving mid-sweep is skipped. Whatever removed it did to it exactly
what this loop was about to do.

**Why defensible:** the caught exception is `OSError` around the age check and the delete together,
not a check-then-act guard, because a guard would leave the same window one call later. Nothing else
in the loop can raise it. Proved with a test that removes the file between the listing and the check
and requires the sweep to complete.

**ADR:** none — a race in one loop, fixed where it was. It commits nothing a later reader needs the
reasoning for beyond the comment on the line.

### D34 — The one-step path supersedes an earlier preview, and the preview page refuses a submission

**Ambiguous:** nothing. Two defects the review reproduced, both fixed here.

**The first is a duplicate import.** D28 settled that previewing again supersedes whatever came
before, and that a superseded preview's file is discarded the moment it is superseded. The one-step
path never did this: its branch returns after rendering the report, above the code that discards.
So a reader who previewed one file, changed their mind, and imported a different file directly was
left with the first preview still reachable and still offering to confirm. Confirming it imported
that first file on top of the one they had just carried out. Reproduced end to end: after staging A
and one-step importing B, the catalogue held B, the preview address still rendered A's report, and
confirming it left the catalogue holding both.

The test that should have caught it asserted the session held no staged token, but only ever ran
from a clean session, so it proved nothing about supersession.

**The second is a server error on a public address.** The preview view overrides only its read
handler and inherited a submission handler from its base class, which answers by looking for a
success address the view has no reason to define. A submission to the preview address therefore
raised rather than being refused. Nothing in the interface submits there — confirming and restarting
each have their own address — which is why no test found it.

**Chosen:** the discard becomes one method both submission paths call, so supersession is a property
of submitting rather than of one branch remembering to do it. It also clears the format and preview
keys, which the old code left behind. The preview page declares that it reads and does not write, so
a submission is refused with the status that means so.

**Why defensible:** each fix has a test written against the reproduction and watched fail first. The
supersession test stages a file, previews it, imports something else in one step, and then confirms
the stale preview — it fails against the code as it stood and passes after.

**Revisit when:** never for these two. The pattern worth carrying: a guarantee stated in one decision
and implemented in one branch of a fork is not implemented, and a test that exercises only the empty
case cannot tell you which.

**ADR:** none — defects fixed against behaviour already recorded in D28.

## The preview as a page of its own

From 011's spec.md, its header.

**Refined again**: 2026-08-24 — the preview becomes a page in its own right, with its own address, and loses the form. The maintainer, in session, after using the preview. See FR-045 to FR-055 and `decisions.md` D30, as amended the same day by D31: a carried-out import returns the reader to the catalogue rather than to a page of its own. `plan.md` and `tasks.md` carry the cascade.

From 011.

### D30 — The preview and the success page each get their own address, and the preview loses the form

**Ambiguous:** nothing. D16 put the preview and the report on the import form's own address, rendered
in the response to the upload, and D17 put the form above the results on that page. Using it, the maintainer
found the form on the preview confusing, and asked for both pages to become pages in their own right.

**Chosen:** submitting the form redirects to a preview address. The preview carries no form: a title,
a description, a warning when any entry was skipped or failed, a control that narrows the table by
outcome, the table, and one row of three controls — back to the catalogue, restart, and confirm.
Confirming redirects to a success address stating what was created, with two controls.

**Why defensible:** the form was there to save a reader a navigation, and it cost them the ability to
tell what the page was for. A page showing what a file *would* do, that also carries the control for
submitting a *different* file, is asking the reader to hold two things at once — and the two controls
sit inches apart. *Restart import* replaces it and says what it does.

The change is worth more than the shape, though, because it removes something the earlier design was
working around. D11 narrowed FR-023 because the report was rendered in the response to the upload, so
a reload re-submitted it; D17 then had to make a second run safe rather than prevent it. With the
preview at its own address the upload is a redirect, so reloading the preview re-reads the staged
file and re-runs the dry run, which changes nothing and stores nothing. The problem D11 conceded is
simply gone, and the same holds for the success page.

What makes this possible without storing a result is that the staged file already exists (D16). The
preview is reconstructible from it on an ordinary GET, so the address is real rather than a token for
a one-shot render. Nothing new is stored to support the redirect. The success page carries only its
counts, through the messages framework the interface already renders.

The outcome filter is client-side and deliberately so: every row is already on the page (D4 — the
report is never paginated), so narrowing is showing and hiding, and a request would fetch data the
browser is holding. django-mvp has no such component, so this package ships one rather than reaching
for a dependency to hide rows.

**Also fixed here, because it is the same page furniture:** the breadcrumb back to the catalogue. The
import page rendered it as plain text, which is what the maintainer reported. Checking the neighbouring pages
showed the create page has the mirror defect — its breadcrumb links, but reads the model's plural
name rather than the catalogue's own title. Only the reference page had both halves right. All of
them now do, which is FR-055.

### D32 — The outcome filter is built, and the counts do not move with it

**Ambiguous:** whether the filter earns its place. I argued it is worth having on a long file and
noise on a short one, and asked. The maintainer settled it: build it.

**Chosen:** built as specified in D30 — client-side, radio inputs in daisyUI's filter idiom, shipped
as a Cotton component here because django-mvp defines none. One addition, FR-049a: the counts above
the table keep describing the whole file while the table is narrowed.

**Why defensible:** the counts are the only thing on the page that says how big the file was. If they
tracked the filter, a reader narrowing to failures would see "3 failed" beside three rows and have no
way to tell three-of-four from three-of-four-hundred — and worse, a hidden row and a missing row look
identical. Keeping them fixed makes the narrowing visibly a view of something larger. This is the one
condition worth spending a requirement on, and it is cheap: the counts are rendered server-side and
the filter never touches them.

The component stays small deliberately. daisyUI's filter is radio inputs and CSS, so this is a
handful of lines with no behaviour of its own beyond hiding rows. If it grows past that it has stopped
being worth its keep.

### D33 — The reshape dropped AS-12's guard, and it is put back on the page that now owns it

**Ambiguous:** nothing was ambiguous. This is a regression the reshape introduced and the tests that
would have caught it were removed in the same commit.

Acceptance criterion 12 says a preview of a file the chosen format cannot read reports the format's
own reason and *offers no confirmation*. `import_report.html` carried that as
`{% if preview and report.created %}`, with the criterion cited on the line above, and D24 had
already refused to let the guarantee decay: when the page gained a form of its own and
`"<form" not in content` stopped tracking it, both tests were rewritten to assert the absence of the
confirm action itself rather than dropped.

Moving the preview onto its own page (D30) rebuilt the foot from scratch and rendered the confirm
control unconditionally on anything staged. `TestItemImportPreview` was replaced by
`TestItemImportPreviewPage`, whose successor for the unreadable-file case asserts only that the
report counts a failure — so the page offered a control that would import nothing, and no test said
otherwise.

**Chosen:** the `report.created` guard returns, on the preview page, with the criterion cited beside
it as before. A file that reads as a total failure now ends with restart and the way back to the
catalogue, and nothing else.

**Why defensible:** verified against a rendered page rather than by reading the template — a BibTeX
import of a RIS file reaches the preview, and the confirm action is absent from the markup while
restart remains. The test fails against the template as the reshape left it and passes after the
guard returns.

**Revisit when:** never for this criterion. The wider lesson belongs to whoever reviews a phase that
rewrites a page wholesale: a replaced test class is not a superset of the one it replaces, and each
guarantee the old class held needs its successor named rather than assumed.

**ADR:** none — a defect fixed against a criterion already recorded.

## Who may import, and how large a file may be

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

## Tests and records written while building

From 011.

### D20 — Four shipped tests are brought onto the refined default, with reasoning

**Ambiguous:** nothing in the specification. Four tests written for the original design assert what
FR-038 makes false by construction: three that a plain submission writes to the catalogue
(`TestItemImportView`'s BibTeX, created-row-link and mixed-file cases) and one that the report page
carries no form (`TestImportReportPage`). No implementation of the refinement can satisfy them.

**Chosen:** the three view tests now tick the skip-preview control, so they exercise the path that
still imports in one step and keep asserting what a real import does to the catalogue. The
report-page tests do the same, so the class reads a report rather than a preview. The no-form
assertion is replaced by one that the page is not a preview.

**Why defensible:** the guardrail on editing a shipped test exists because a failing test is usually
evidence about intent that the code is contradicting. Here the intent is what changed, and it changed
with the maintainer's approval: FR-030 was reversed and FR-023's second half retired (D16, D17), both recorded in
`spec.md` before any of this phase's code was written. The tests are not weakened — every assertion
they made is still made, against the path that still behaves that way — and the behaviour they used
to cover as the default is covered as the default by `TestItemImportPreview`, `TestItemImportConfirm`
and `TestItemImportSkipPreview`. The phase that wrote the refinement was not sanctioned to touch
them and correctly stopped and reported instead; the edit is made here, deliberately and with this
record, rather than inside the phase that had the motive to make them pass.

**ADR:** none — reconciliation of existing tests with a decision recorded elsewhere (D16, ADR-0028). The reasoning a later reader needs is in that record, not in the edits it forced.

### D23 — Two pre-existing tests in test_views.py are left red by the Phase 7 refinement, reported rather than fixed

**Ambiguous:** nothing in Phase 7's own task instructions, whose prohibitions name the same rule D20/D21 already
established: a shipped test going red is reported with its file, its line and what it asserts, and
is not edited to make this phase's own change pass.

T703/T704 put the upload form above the report's results (decisions.md D17) whenever the page's
`form` context variable is the one `ItemImportView` supplies — the preview state, and an ordinary
report reached by skipping the preview. Two tests written before D17 assert the opposite of exactly
that:

- `tests/test_ui/test_views.py:1699`
  (`TestItemImportPreview::test_a_preview_of_a_file_the_chosen_format_cannot_read_offers_no_confirmation`)
  asserts `"<form" not in content` for a preview whose file could not be read at all (AS-12: nothing
  would be created by confirming). That is precisely FR-023a's Retry scenario — the one D17 names as
  the item in this refinement with reasoning behind it — so the page now carries the upload form,
  its submit control reading *Retry*.
- `tests/test_ui/test_views.py:1791`
  (`TestItemImportSkipPreview::test_the_report_describes_what_was_imported_rather_than_what_would_be`)
  asserts `"<form" not in content` for the ordinary report a skip-preview submission produces. D17
  draws no exception for that path — "the form sits above the results on the report page" is the
  report page's own presentation now, not conditioned on how the report was reached — so this page
  carries the form too, reading *Import*.

**Chosen:** report both failures, their cause and their file and line, without editing either. The
same guardrail D20 and D21 record applies here: a failing pre-existing test is evidence about intent
the code may be contradicting, and the intent here changed at a decision recorded before this
phase's own code was written (D17, the maintainer's own reading of the shipped report). But the phase that
discovers a casualty of a sanctioned change is not the phase authorized to adjudicate it — its own
task instructions withheld that authorization, in the same words D21's did.

**Why defensible:** both tests are not wrong about what they once verified — a report page carrying
no control that re-runs the import. They are only wrong about the contract now. D20 already made the
matching edit once, for this same `TestImportReportPage` class, at a convergence step outside the
phase that motivated it; the correct move here is the same one, deferred the same way.

**A gap this same constraint leaves, named rather than silently accepted:** `ItemImportConfirmView`
never hands this template a `form` shaped like `ImportForm` — its own `form` is `ConfirmImportForm`,
which declares no fields, so `{% if form.fields.file %}` (the guard `import_report.html` uses to tell
the two apart without a new context flag) is false for every report that view produces, including the
`nothing_to_confirm` state, and including an ordinary report reached by confirming a preview — the
default path through this feature end to end. That report shows the back-to-catalogue and
empty-import-form buttons (FR-021), so a reader can always start a new import, but does not show the
upload form D17 describes sitting above the results. Closing this gap needs `ItemImportConfirmView`
to hand the template a real `ImportForm()`, which is `literature/ui/views.py`, out of this phase's
prohibited scope (prohibitions: "Do not change literature/ui/views.py... If a template genuinely
cannot reach something it needs, report that rather than changing the view").

**Revisit when:** whoever reviews this phase decides whether to bring the two tests onto the amended
contract (the move D20 made), and separately whether `ItemImportConfirmView` should hand the report
template an unbound `ImportForm()` alongside `ConfirmImportForm()` so the upload form's presence stops
depending on which of the two views rendered the page.

**ADR:** none — a hand-off inside one build, settled by D24. Nothing durable survives it.

### D24 — Both of D23's deferrals settled at convergence, and a third defect found beside them

**Ambiguous:** D23 raised two questions and withheld both from the phase that found them: whether the
two red tests come onto the amended contract, and whether `ItemImportConfirmView` should hand the
report template an upload form of its own. Convergence is the step D20's precedent names for
settling them.

**Chosen, in three parts:**

1. **The report template no longer sniffs `form` to tell the two forms apart.** Both views pass an
   explicit `import_form`: `ItemImportView` passes the submission it has just read, so the format the
   reader chose stays selected, and `ItemImportConfirmView` passes an unbound `ImportForm()`. Only
   `nothing_to_confirm` renders without one, and a test pins that. Without this, the report reached
   by confirming a preview — the default path end to end — was the one report with no way to import
   another file from it, which is the opposite of what D17 was approved to do.
2. **Both red tests keep their subject and lose their proxy.** Each asserted `"<form" not in content`
   to mean *no confirm control*. The intent still holds; the proxy stopped tracking it the moment the
   page gained a form of its own. Each now asserts the absence of the confirm action itself, so what
   the test is about is what it reads.
3. **`<c-group breakpoint="md">` configures nothing.** The component declares `row`, `collapse`,
   `wrap`, `class` and `gap`; Cotton writes an undeclared attribute straight through to the rendered
   `<div>`, where it is invalid HTML and lays nothing out. Both button rows stacked vertically at
   every width. Fixed to `collapse` in `import_report.html` and in `item_form.html`, which carried the
   same mistake from its own phase, with a rendered-output guard on each page.

**Why defensible:** all three were verified against a running demo rather than by inspection — the
report page's markup was read back from a live import, which is how the third was found at all. Each
fix carries a test that fails against the defect it removes.

**Revisit when:** the import contract carries a parse-failure marker through `EntryResult`, which
would let the Retry state be exact rather than inferred from `report.total == report.failed == 1`
(D23's own remaining note, still open and still harmless).

**ADR:** none — implementation of decisions already recorded (D16, D17). The context variable it introduces is documented on the page that ships, not in a record of why.

### D25 — Phase 8: what "the glossary's own test" meant, and a stale docstring found but not fixed

**Ambiguous:** the task instructions for documenting this refinement said to add *preview* and *staged file* to
`CONTEXT.md` "if and only if the glossary's own test says they are terms this package now uses,"
and to "read that test before deciding." No file in the repository is a runnable test of glossary
membership — `CONTEXT.md` carries no pytest coverage of its own vocabulary.

**Chosen:** read "the glossary's own test" as the standard `CONTEXT.md` states about itself, in its
own opening comment: it is "drafted at onboarding from the source code (the authoritative
reference)." Applied literally — grepped `literature/ui/staging.py`, `views.py` and `forms.py` for
both terms — and both are the code's own words, not language invented for a reader: `StagedUpload`,
`RETENTION_WINDOW`'s docstring, `ItemImportView`'s `preview=` keyword and its `_render_report`
argument, `ImportForm.skip_preview`'s label. Both entries were added on that basis (T804).

**Why defensible:** a literal pytest interpretation would have blocked the task on a file that does
not exist, which is not what "read that test" was asking for — the phrase reads more naturally as
pointing at the glossary's own documented inclusion rule than at an undiscovered fixture. If a
runnable glossary test is later added, this decision is what it should be checked against.

**A second, unrelated finding from the same verify-rather-than-assume instruction, reported rather
than fixed:** `literature/ui/importing.py`'s `ImportReportRow.reason` docstring still reads "Why the
entry failed, or `None` for anything that did not" — true before ADR-0027 and false since, because a
skipped entry may carry one too (D18). `docs/api/ui.md`'s own paragraph carried the identical stale
phrase and was corrected in T803, since that file is this phase's to edit. The docstring in
`literature/ui/importing.py` is not: this phase's prohibitions name `literature/` off limits, "This
phase is documentation only." Reported here with file and line rather than edited, the same move
D21 and D23 made for a casualty of a sanctioned change this phase did not cause and was not
authorised to adjudicate.

**Revisit when:** whoever reviews this phase decides whether to correct
`ImportReportRow.reason`'s docstring to match the amended contract (the same edit T803 already made
to its public restatement).

**ADR:** none — a reading of one instruction inside one build, plus a defect report. Neither constrains anything after this branch.

### D26 — The documentation check was red on a name the phase's own change introduced

**Ambiguous:** Phase 8 reported its documentation verified by diffing Sphinx's warning set against a
clean baseline and finding it unchanged. That is a real check and it is not this repo's
documentation check, which asks a different question: does every public name the branch adds appear
on a page? Sphinx was content because `automodule` renders `OutcomeColumn`'s docstring; the check was
not, because a docstring is not a page.

**Chosen:** `docs/api/ui.md` describes `OutcomeColumn` in its own right — that it is a template
column, so the badge is escaped by a template rather than marked safe in Python, that the badge
wraps the outcome's own label rather than replacing it, and that the mapping is a class attribute a
project can subclass. Verified against the class rather than written from the phase's summary of it:
the first draft claimed a project "can subclass it to map the outcomes differently" without naming
how, which is advice a reader cannot act on.

**Also fixed here:** `ImportReportRow.reason`'s docstring still read "Why the entry failed", stale
since a skipped entry could carry one (D22). Phase 8 found it and could not touch it — `literature/`
was outside its scope — and reported it rather than leaving it silent, which is what let it be fixed
one step later instead of shipping.

**Why defensible:** the check is the repo's own and it is machine-checked, so this is not a judgement
call about how much documentation is enough. Two prose corrections went in beside it: a semicolon
joining two independent clauses in `README.md`, and a "now carries a reason too" in the walkthrough,
which is changelog voice in a page a reader arrives at with no memory of what it used to do.

**ADR:** none — a check failure and its fix. What a public name needs is already the repo's documented standard; this is compliance with it, not a decision about it.

### D27 — Triage of the branch's twelve pre-existing-test flags

**Ambiguous:** the guardrail flags every modification to a test that existed at `origin/main` and
pauses for triage rather than blocking. Twelve flags stand on this branch. Approving them wholesale
because "the specification changed" is exactly the reasoning the guardrail exists to interrupt.

**Chosen:** approved, each against the record that already explains it. Eleven are files, and every
edit inside them falls into one of three groups already argued in this log: tests that asserted the
one-step import was the default, when the maintainer's own refinement made previewing the default (D19, D20);
tests that held a skipped entry to "may not carry a reason", when the contract was amended to let it
(D22); and two that asserted no `<form>` on the report page as a proxy for no confirmation control,
narrowed to read for the control itself when the page gained a form of its own (D24). No assertion
was deleted, weakened or broadened in any of them — each was moved onto the amended contract and
still fails if that contract is broken.

The twelfth is a false positive. The check scans added lines for `# assert`, meaning an assertion
commented out to silence it. It matched a prose comment that wraps onto a line beginning
"# asserted." — `tests/test_ui/test_views.py:670`, the tail of a sentence explaining why the
assertion below it gained a member. Read the line above before believing this one; the pattern
cannot tell a commented-out assertion from a sentence about one.

**Why defensible:** the whole suite is green at 1,834 tests with no skip, no xfail and no lowered
coverage floor, and each of the three groups has a decision record written before the edits, not
after them.

**ADR:** none — triage of a guardrail's flags against decisions already recorded. The false positive it names is a limit of the check, worth reporting upstream rather than recording here.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it. Most of the import pages were redesigned in https://github.com/FAIR-DM/django-literature/issues/221, which also added the flags for entries already held.

### The import page

- **Skipping the preview is a button, not a checkbox** (D16: "A checkbox on the form skips the preview"; D20 and D27 on the skip-preview control being ticked; the clarifications' "skip box"). `import_start.html` offers two submit buttons, **Preview the import** and **Import without a preview**; the second posts `skip_preview`. `ImportForm.skip_preview` is still an optional `BooleanField`, off by default, but the page draws no checkbox for it. Both buttons are disabled until a file and a format are chosen.
- **The format is suggested from the file's name** (D6: "the reader chooses. The front end does not look at the file", and the clarification scan's first two questions, ADR 0029). ADR 0039 superseded ADR 0029 in https://github.com/FAIR-DM/django-literature/issues/221: the page's script selects the format the end of the file's name suggests, from `format_extensions`, which `ItemImportView.get_context_data` builds from `FORMAT_EXTENSIONS` in `literature/ui/importing.py`, filtered to the configured formats. The suggestion is always shown and can be changed. The server still reads only the posted format, and nothing reads the file's contents to choose one. `suggest_format` in the same module does the same lookup in Python and is public, but the page does not call it.
- **The page no longer warns that a repeated import creates the references again** (D2: "why the import page warns about repeat imports before the reader submits"; D5: "The import page states plainly, before the reader submits, that a repeated import creates the references again"). ADR 0038 superseded ADR 0009 in https://github.com/FAIR-DM/django-literature/issues/221: the preview flags entries whose DOI or exact title the catalogue already holds (`ImportReport.duplicates`, `find_duplicates`), and the page's "Good to know" panel says so instead. The import contract itself still compares nothing (FS-003).
- **The Import button is on the table only** (D7: "Both catalogue presentations carry the action"; research R2's plan of "a `page.actions` block override" on the card list; D14's override of `get_url_kwargs` on "the two views that show the action"). The clarification scan settled it for the table alone, as FR-002 says, before the feature shipped. `item_table_page.html` draws the button after the filter form, in its own `page.toolbar` block (v0.4.4 had moved it before the Filters button; the toolbar's redesign put it after them again). `item_list_page.html` replaces the card list's toolbar with `<c-literature.filter-toolbar>` and draws no Import button. `ItemListView` still lists `import` in `directory`, sets `show_import_action` and overrides `get_url_kwargs` for it, but nothing on its page uses them; that is put forward in an issue.
- **The import page is headed "Import references" and helps the editor find a file**, which no section above describes: a drop zone, the format as buttons, and how to export from Zotero, Mendeley, EndNote and Google Scholar (`EXPORT_HELP` in `literature/ui/views.py`).

### The report and the preview

- **The report is a list of references, not a table** (research R4: "an `ImportReportTable` over presentation rows"; D17's colour-coded badges in a table; D24's `<c-group breakpoint="md">` fix in `import_report.html`; D26 on `OutcomeColumn`; D30 and D32 on the outcome filter as "radio inputs in daisyUI's filter idiom, shipped as a Cotton component"). `literature.ui.tables.OutcomeColumn`, `ImportReportTable` and the `<c-filter>` component were removed in v0.6.0 (https://github.com/FAIR-DM/django-literature/issues/221). `<c-literature.import-rows>` (`literature/ui/templates/cotton/literature/import_rows.html`) draws an ordered list, and the four counts on the preview are buttons that set the page's Alpine state `show`, which each row's `x-show` reads.
- **Each entry is shown as the reference it describes** (research R7: the citation key is "the report's every column"; FR-015's citation key column). `read_entries` reads the file a second time through the format's own `parse` and `to_csl_json`, and `summarise` gives each row a title, byline, year and container; the citation key is drawn small beside the badge, and only from the medium breakpoint up (`hidden md:block` in `import_rows.html`) when the entry has a title, so on a phone such a row shows no key. The import result is still what decides each outcome.
- **The preview's foot has two controls, and the way back to the catalogue is the breadcrumb** (D30: "one row of three controls — back to the catalogue, restart, and confirm", and "a warning when any entry was skipped or failed"). `import_preview.html` ends with **Choose another file** and **Add N references**, or "Nothing in this file can be added."; its only alert is the one for flagged entries. The page is headed "Review import" (it was "Preview import").
- **The finished import's way back is a plain button** (FR-021's "button carrying a backward arrow"). `import_report.html` ends with **Back to the catalogue** and **Import another file**, and is headed "Import finished" with one sentence of counts.
- **No page passes an upload form to the report** (D24, part 1: "Both views pass an explicit `import_form`"). D30 removed the form from the preview, and the finished import carries none (`TestImportReportPage::test_carries_no_import_form_of_its_own`); no view sets `import_form`.
- **The preview's new and skipped counts follow the ticks** (D32: "the counts are rendered server-side and the filter never touches them"). They still never follow the filter, as D32 requires. Since the flags were added, the new and skipped counts and the add button's number are recomputed in the browser from the entries ticked (`skips` in `import_preview.html`), so they describe what confirming will do to the whole file.

### Confirming

- **A confirmed import's message counts what was left out and what failed** (D31: "a message that states what was created"). `ItemImportConfirmView.post` joins "N references added", "N skipped as possible duplicates" and "N couldn't be read".
- **A confirmation also carries the entries ticked** (D28: "the one field it does carry is hidden and optional"). `ConfirmImportForm` has the hidden `preview` field and `skip`, a `PositionsField` of the flagged positions left ticked, which the confirm view passes to `leaving_out`.

### Who may import

- **Every import page asks for `literature.add_item`** (D9, D12; D16's and D28's "this front end has no permission model at all"; ADR 0022 and ADR 0030's "reachable by whoever can reach the catalogue"). ADR 0036 superseded ADR 0022: `ItemImportView`, `ItemImportPreviewView`, `ItemImportRestartView` and `ItemImportConfirmView` use `PermissionRequiredMixin` with `ADD_PERMISSION`, and the Import button is drawn only for holders of it (FS-006). The size half of D12 and ADR 0030 stands.

### The contract under the pages

- **Both formats accept a text or a binary handle, and a skipped entry may carry a reason** (D10, D18, D21, D22). Both hold as decided and are FS-003's: ADR 0026 and ADR 0027. `RISParser`'s docstring (`literature/importers/ris.py`) says it accepts a binary or a text handle, as D13 required, though it no longer names D10 and spec 005's D19.

### Where the documentation lives

- **`docs/api/ui.md` is now `docs/reference/api/ui.md`** (D25, D26), after the documentation was restructured. It no longer describes `OutcomeColumn`, which is gone, and describes `<c-literature.import-rows>` instead. `ImportReportRow.reason`'s docstring says a skip's reason too, as D26 made it.
