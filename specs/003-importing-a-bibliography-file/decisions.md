# FS-003 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/003-import-contract/decisions.md (all of it: the opening and D1 to D30; there is no D17, which the old file itself deleted, as D28 explains)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/003-import-contract/spec.md (Clarifications, all five questions of the 2026-08-03 session; Refinements, the 2026-08-04 maintainer review with its three changes)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/003-import-contract/data-model.md (the opening, "The entry, and why it is not a class", and the paragraphs of "Outcome", "EntryResult", "ImportResult", "BibFormat" and "Configured formats" that give reasons; its tables are folded into the specification's Behaviour)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/004-import-references-bibtex/spec.md (Clarifications, the intake question on whether the format changes the import contract; also FS-004's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/004-import-references-bibtex/decisions.md (D8, on the contract's `label` annotation, and D10, on the contract's tests of the shipped formats; also FS-004's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/spec.md (Clarifications, the intake question on whether the format changes the import contract; Refinements, the amendment of SC-009; also FS-005's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/decisions.md (D2, on never comparing an entry with what is stored, D10, on a defect in the contract being a finding, and D42, on the contract check when the feature was finished; also FS-005's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/spec.md (Clarifications, clarification scan: the questions on what the import pages do with entries already stored and on whether the feature changes the import contract; also FS-014's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/011-import-bibliography-file/decisions.md (D5, D6, D8, D10, D18, D21 and D22: duplicate detection, the format chosen, the contract not extended, the file handle, and a skipped entry's reason; also FS-014's)

Each section below keeps its own D-number, and the FR-, SC-, US- and T-numbers it cites belong to the old specification named in its "From 0NN." line: 003 is the import contract (now this specification, FS-003), 004 importing BibTeX (now FS-004), 005 importing RIS (now FS-005) and 011 the import page (now FS-014). 003's US1, US2 and US3 are its three stories: importing a file, the dry run and discovering formats. In 003's material, "research.md R2" (or R5) is a section of 003's research, now in [research.md](research.md); a bare "R5" ("R5 says", "R5 names", "R5's concern") is roadmap item R5 in `docs/ROADMAP.md`, importing from common bibliography formats. "spec.md", "plan.md", "tasks.md", "data-model.md" and "contracts/importers.md" are that old specification's own files; the clarifications and refinements are here, the data model's reasons are here and its tables in the specification's Behaviour, and the plan, the task list and the contract document were not carried over (git keeps them). A T-number names a task in that specification's `tasks.md`; "Phase 7" is 003's seventh phase of tasks (T024 to T031), the maintainer's rework, and "this phase" in 011's D21 and D22 is a phase of 011's task list. "The foundational phase" (004) and US0 (005) are the tasks that came before a feature's first story. Several sections record how a feature was built: a builder took each story from its own task instructions, and a coordinator re-ran the automated checks on it (conformance, lint, type check, tests, build, and a check that flags any edit to a test that existed before the story) and ruled on what the builder reported. "Convergence" is the step where the separately built stories were brought together on one branch and checked as a whole. `#21`, `#22`, `#23`, `#41` and `#107` are this repository's issues: the import contract, BibTeX import, RIS import, the de-duplication suffix that stopped terminating past 701 collisions, and a skipped entry with no explanation. Articles are those of `CONSTITUTION.md`. `runner.py`, `registry.py`, `register()`, `Format` and `FormatAlreadyRegistered` are names from before the rework and no longer exist. The features were built in August 2026, before later changes. Those sections are kept as they were; "Where the code differs", at the end, says what the code does now.


## How these decisions were taken

From 003.

Rationale too long to sit inline in `spec.md`, plus every point resolved without escalation.
Maintainer decisions are marked as such. Everything else was resolved from the intake
discussion and the governing documents, and is open to veto when the specification was approved.

From 003's data-model.md, its opening.

Phase 1. **No database models and no migration.** Every object here is in-memory and exists for the
duration of one import. The stored side of the feature is the existing `Item` and its related
records, reached through `from_csl_json` and not changed.

## The contract comes before any format

From 003.

### D1 — The contract lands ahead of any concrete format

**Maintainer decision.**

Article III bars a base class or indirection without a present, concrete second use, and R5 says
the contract "ships together with the first importer rather than ahead of it". Issue #21 says the
opposite: that the surface is settled "before the first format arrives". Both were written the
same day, and the contradiction was raised at intake.

Resolved in favour of the contract landing first. The reasoning that makes it consistent with
Article III rather than an exception to it: the workflow is four stages and only the first two are
format-specific. Converting CSL JSON into an `Item` is existing, exercised code with real callers
today. So the contract is not a speculative wrapper around nothing. It is a seam drawn through a
pipeline whose downstream half already exists, with two concrete formats (#22, #23) queued
immediately behind it.

An alternative was considered and rejected: routing the existing CSL JSON conversion through the
new contract as its first registered format, so that something real used it on day one. Rejected
because CSL JSON is this feature's *intermediate representation*, not one format among many.
Registering it as a format would put the pipeline's own currency on the same footing as the file
syntaxes that convert into it, which is exactly the conceptual muddle the contract exists to
prevent.

## Vocabulary

From 003's spec.md, Clarifications, session 2026-08-03.

- Q: The feature introduces vocabulary (format, entry, outcome, import result) that `CONTEXT.md` does not carry, and "provider" and "record" are already circulating as informal synonyms. Is pinning that vocabulary part of this feature? → A: Yes. The glossary gains the new terms and the synonyms to avoid, in the same change, as Article VI requires of any public API addition.

From 003.

### D2 — Terminology

Self-resolved. The maintainer asked for the most appropriate terms rather than nominating any.

| Term | Meaning | Rejected alternatives |
|---|---|---|
| **format** | A plug-in for one file syntax | *provider* (says nothing about what is provided), *importer* (conflates the syntax with the act of importing) |
| **entry** | One record as it appears in a source file, before it becomes an `Item` | *record*, since `CONTEXT.md` already retires "Record" as a synonym for an item, and reusing it for the source-side unit would collide with that |
| **outcome** | The fixed vocabulary value on an entry result | *status* (suggests something that changes over time) |
| **import result** / **entry result** | The report for a run, and for one entry within it | — |

`django-import-export` was the model raised at intake, and its `Format` concept maps cleanly (this
package's own class was later renamed to `BibFormat`, T024, to avoid colliding with that same
`django-import-export` name plus `django.utils.formats`/`str.format`). Its
`Resource` concept deliberately does **not** come across: a `Resource` exists so a caller can
configure how records map onto a model, and here that mapping is fixed by CSL JSON and not the
caller's to change.

### D7 — The glossary is updated in the same change

Self-resolved. The feature introduces four terms `CONTEXT.md` does not carry, and two informal
synonyms ("provider", "record") are already circulating. Article VI requires public API changes to
ship their documentation in the same PR, and `CONTEXT.md` is the file that stops vocabulary
drifting between specs. Leaving it to a follow-up is how a glossary goes stale.

## An entry is stored whole, one at a time

From 003's spec.md, Clarifications, session 2026-08-03.

- Q: Per-entry importing was settled at intake, but is a *single* entry atomic? An entry produces an `Item` plus its related `ItemName`, `ItemDate`, and `ItemIdentifier` records, so a failure part-way through could leave a half-built item. → A: Yes, an entry is all-or-nothing. It lands complete or not at all, and a failure while building its related records stores nothing from that entry. The outcome vocabulary has no value meaning "partially created", and a half-built item would be exactly the kind of unqueryable, corrupted record Article XI exists to prevent. Per-record was agreed at the file level. It does not extend below the entry.
- Q: What data volume must an import handle, and is there a throughput target? → A: No throughput target. The roadmap's concern is correct handling of messy files, and any number set here would be invented. The one constraint that matters is that memory grows with the number of entries reported, not with a fully materialised conversion of the whole file held at once.

From 003.

### D3 — An entry is atomic

> **Graduated to [ADR-0006](../../docs/adr/0006-an-imported-entry-is-atomic.md)** at convergence. That is the standing record. This entry is kept as the working note it came from.

Self-resolved. Per-entry importing was settled at intake at the *file* level: one bad entry does
not stop the others. That leaves the level below unaddressed, because a single entry produces an
`Item` plus related `ItemName`, `ItemDate`, and `ItemIdentifier` rows, and a failure part-way
through could leave an item stripped of its contributors.

An entry is therefore all-or-nothing. Two reasons: the outcome vocabulary has no value that could
honestly describe a partial result, and Article XI treats bibliographic data as valuable and hard
to recreate, which a silently half-built item directly undermines. It is also the more useful
behaviour, because a wholly absent entry can be re-imported after the source is fixed, whereas
a partial one has to be found and repaired by hand.

### D6 — No throughput target

Self-resolved. R5's concern is correct handling of messy real-world files, not speed, and any
latency or throughput figure written here would be invented rather than derived from a requirement.

The one property worth constraining is memory: an import must not need a fully converted copy of
the whole file at once. Memory grows with the number of entries reported, which is unavoidable
given that the result accounts for every entry, and that growth is accepted.

### D11 — Reproducing the IntegrityError from research.md R2 needs a validation bypass

Self-resolved, during US1 implementation (T006).

research.md R2's probe demonstrated the transaction/savepoint mechanics using a raw
`ItemIdentifier.objects.create()` call that bypasses `full_clean()`. Reproducing a *real*
`IntegrityError` (rather than the `ValidationError` `full_clean()` normally raises first) through
the actual, unmodified `from_csl_json()` turns out to be structurally impossible from CSL JSON
content alone: every identifier write in that function is `full_clean()`-then-`save()`,
sequentially, and `full_clean()`'s `validate_unique()` already queries the database — so a second
identifier of a type already written for the same item is refused *before* it reaches the database,
every time. Confirmed empirically (a two-identifier probe against the real models) before writing
the test, rather than assumed.

Two things had to combine to reach the database at all, both confined to the test:

1. `DuplicateCustomIdentifier`, a `dict` subclass whose `.items()` yields the same key twice —
   something no real CSL JSON parse could ever produce (a Python `dict` cannot hold a duplicate
   key), standing in for two entries reaching `ItemIdentifier.save()` for the same `(item, type)`.
2. `bypass_identifier_validation`, a `monkeypatch`-scoped no-op for `ItemIdentifier.full_clean`,
   confined to the one test that asks for it — needed because even with (1), the *second* write's
   `full_clean()` would still catch the collision as a `ValidationError` before it reached the
   database.

Neither touches `converters.py` or any production code; both are test-only constructs, verified to
produce a genuine `sqlite3.IntegrityError` end to end through the unmodified `from_csl_json()`
before being used in `test_runner.py`. The alternative — treating research.md R2's probe as
sufficient on its own and only testing the `ValidationError` partial-failure path in T010 — was
rejected because the task explicitly asks for the `IntegrityError` path, and research.md itself
frames the two exception types as "neither can be assumed to be the only one": the runner's
`except (ValidationError, IntegrityError)` around the per-entry savepoint (`runner.py`) needs a test
that actually exercises the second branch, not only the first.

**Revisit if**: a future format-specific test needs the same trick — at that point this pairing is
worth promoting from `tests/test_importers/conftest.py` to a shared test-support module, since
duplicating the `monkeypatch` + fake-dict combination per format would be exactly the copy-paste
Article II discourages.

### D20 — Every transaction names the alias the models are written on

Self-resolved, at convergence review.

`transaction.atomic()` and `transaction.set_rollback(True)` both default to the `default` alias,
while `from_csl_json` writes through whichever alias `DATABASE_ROUTERS` picks for `Item`. This
package is a reusable app, so that routing is the installing project's choice. Where the two differ,
a dry run opened a transaction on an idle connection, set the rollback flag on that connection, and
let every write commit on the other one — reporting `dry_run=True` alongside a list of created
entries while permanently storing all of them. The caller had no signal at all.

Both calls, and the per-entry savepoint, now pass `using=router.db_for_write(Item)`. Covered by
`TestDryRunFollowsTheRouter`, which runs against a second database alias with a router sending
`literature` models to it. Removing either `using=` turns it red.

## Every entry is reported

From 003's spec.md, Clarifications, session 2026-08-03.

- Q: How does an entry result identify which entry in the file it refers to? "Enough positional information" was left unquantified. → A: By its zero-based index among the entries the format found, always present, plus a source handle the format supplies where the syntax offers one, such as a BibTeX cite key or an RIS record number. The index alone locates an entry mechanically, but "entry 47 failed" is close to useless to someone holding a 400-entry file, and the source's own key is what they will search for.
- Q: Does the existing log-a-warning behaviour survive, given the requirement that failures not be log-only? → A: The result is the reporting channel and every failure appears there. Logging may continue alongside it for operator visibility but is never the only place a failure surfaces. The existing `from_csl_json_list` keeps its current behaviour for callers using it directly, since this feature does not change that function's contract.

From 003.

### D4 — An entry is identified by index, plus a source handle where one exists

Self-resolved. The draft said "enough positional information", which is not testable.

An index is always available and is enough to locate an entry mechanically, but on its own it
serves a person badly: "entry 47 of 400 failed" gives them nothing to search for. Where the format
has a handle of its own, such as a BibTeX cite key or an RIS record number, that handle is what
its owner recognises, so it is carried too. It is optional because not every syntax has one, and requiring it
would push formats into inventing identifiers.

### D5 — The result is the reporting channel, and logging is additive

Self-resolved. Today `from_csl_json_list` skips invalid items with a `logger.warning` and returns
only the successes, which is the exact failure R5 names: a caller can tell something went wrong
only by comparing counts.

Every failure now appears in the returned result. Logging alongside it is permitted for operator
visibility but is never the sole channel. `from_csl_json_list` itself keeps its current behaviour
for callers using it directly. This feature does not change that function's contract, and
changing it would be a breaking change to a published API for no gain here.

### D12 — The entry stays runner-local; `EntryError` is caught wherever a format raises it

**Decided at:** US1 convergence review.

Two things the US1 implementation shipped as tasks.md and plan.md asked for, both wrong on review.

**The `Entry` dataclass is removed.** T008 called for it and data-model.md described it, but nothing
in the workflow builds one — a format is handed `raw` and returns CSL JSON, and a caller gets back
an `EntryResult` that already carries the index and the handle. That leaves a public frozen
dataclass that no caller ever constructs or receives, which is the abstraction without a present
concrete use Article III bars, and exactly the kind of accumulation this feature exists to prevent.
The index, handle, and raw entry stay as three locals in the runner's loop. data-model.md is amended
to describe them as facts that travel with an entry rather than as a class.

**`EntryError` raised from `parse` no longer escapes.** exceptions.py and contracts/importers.md both
document `EntryError` as coming from `parse` as well as from `to_csl_json`, but the runner caught it
only around the convert stage, so a format that recognises a bad entry while reading the file raised
straight through `import_file` — against FR-014, which says bad file content is reported and never
raised. It is now caught alongside `ParseError`: the generator is finished either way, so the
failure is recorded against the next index and the entries already recovered are kept.

`handle_for` moved inside the same block for the same reason. It reads the same untrusted content as
`to_csl_json` (FR-023), so an entry whose handle cannot be read is now reported as a failure without
a handle rather than ending the run.

Both are covered by regression tests that were confirmed to fail against the pre-fix runner.

### D18 — The per-entry net catches every exception, not the three the contract names

> **Graduated to [ADR-0007](../../docs/adr/0007-the-import-runner-catches-everything.md)** at convergence. That is the standing record. This entry is kept as the working note it came from.

Self-resolved, at convergence review.

A review of the finished branch found that `import_file` could still be escaped. The runner caught
`SkipEntry`, `EntryError` and `ValidationError` around converting, and `ValidationError` and
`IntegrityError` around storing. `from_csl_json` raises neither of the latter for several shapes of
plausible CSL JSON: `{"issued": "2020"}` — a date variable as a string rather than an object —
reaches `.get()` on a string and raises `AttributeError`, and `{"author": 42}` raises `TypeError`.

Reproduced before changing anything. With three entries where the middle one carries a string date,
`import_file` raised `AttributeError`, entry one was already committed, entry three was never
attempted, and the caller received no `ImportResult` at all. That is FR-013, FR-014 and FR-023
failing together, in the exact case the contract exists for, and a format cannot prevent it: FR-003
gives it no route to the stage that fails, and `to_csl_json`'s only obligation is to return a dict.

Both `except` clauses are now `except Exception`. The cost is real and worth naming: a genuine bug
in a format, or in this package, is reported as a failed entry rather than crashing loudly. Two
things keep that honest. The reason names the exception type when it is not one the contract knows
(`KeyError: author`), so a bug does not masquerade as bad file content. And every one of them is
logged with `exc_info=True`, so the traceback is still there for whoever goes looking. This is what
`django-import-export` does for the same reason.

**Revisit if**: `from_csl_json` ever becomes strict about the shape of its input and raises
`ValidationError` for everything malformed — the narrow net would then be defensible again, though
a format with a bug would still escape it.

### D19 — `handle_for` is its own block, and an unreadable handle costs only the handle

Self-resolved, at convergence review.

The US1 review moved `handle_for` inside the block that turns a bad entry into a result, on the
grounds that it reads the same untrusted content (FR-023). That stopped it ending the run, and
introduced a worse fault: it shares the block with `to_csl_json`, so whatever `handle_for` raises is
routed as though the conversion had raised it. A `SkipEntry` out of `handle_for` reported a perfectly
good bibliographic record as "recognised, deliberately not stored" and stored it nowhere, with no
reason attached — the silent drop this whole contract exists to remove. An `EntryError` failed a
record because its *name* was unreadable.

`handle_for` now has its own `try`. Anything it raises costs the handle and nothing else: the entry
is converted, stored and reported as usual, with `handle=None` and a logged warning.

From 003's data-model.md.

### The entry, and why it is not a class

One bibliographic record as it appears in a source file, before it becomes an `Item`. Three facts
travel with it through one import:

| Fact | Type | Notes |
|---|---|---|
| index | `int` | Zero-based position among the entries the format found. Assigned by `import_entries`, not the format, so no format can get the numbering wrong (FR-009) |
| handle | `str \| None` | The source's own name for this entry, where the syntax has one: a BibTeX cite key, an RIS record number. `None` when it does not (FR-009) |
| raw | `object` | Whatever the format's parser produced for this entry. Opaque to the workflow, passed back to the format's convert stage |

`raw` is deliberately untyped. It is a private handoff between a format's two stages, and typing it
would mean inventing a common intermediate that every format has to squeeze into for no benefit —
the common intermediate is CSL JSON, one stage later.

**These three are runner-local, not a public `Entry` class.** An earlier draft of this document gave
them one. Nothing constructs it: a format receives `raw` and returns CSL JSON, and what a caller
gets back is an `EntryResult` that already carries the index and the handle. A public dataclass no
caller ever builds or receives is the abstraction without a concrete use that Article III forbids,
so it was removed at US1 convergence (decision D12).

### Outcome

Three values, every one reachable at merge. `UPDATED` and equivalents are deliberately absent —
they need matching against stored records, which decision D9 puts out of scope, and an unreachable
value is the speculation Article III forbids. Adding one later does not change the shape.

### EntryResult

**Invariant:** `outcome is FAILED` if and only if `reason is not None`. Worth asserting in tests,
since a failure without a reason is exactly the silent drop this feature exists to remove.

### ImportResult

Convenience reads over `entries`, so callers do not re-derive them and every caller counts the same
way: `created`, `skipped`, `failed` (the entry results with that outcome) and `ok` (nothing
failed).

A whole-file parse failure (FR-014) is reported as an `ImportResult` carrying a single
`EntryResult` at index 0 with outcome `FAILED` and the parser's reason. The alternative — an empty
result plus a separate error field — gives the caller two places to look for the same news, and
every caller then has to remember both.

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

## Rehearsing an import

From 003.

### D8 — Dry run is in scope

**Maintainer decision**, taken after the feature statement was first proposed without it.

It changes the contract's shape rather than sitting on top of it, since a format must be able to
run every stage and report every outcome without anything being written. That is why it belongs in
this feature instead of being added later against a surface that did not anticipate it.

### D13 — `item=None` on a dry run's created entries is not the rehearsal-specific branch the task instructions warn against

Self-resolved, during US2 implementation (T015).

The task instructions for T015 say: "There must be no rehearsal-specific branch beyond that transaction
... If you find yourself writing `if dry_run:` around conversion or storage logic, that is the
wrong design." The implementation does contain one `if dry_run` — `item=None if dry_run else item`
on the line that builds a `CREATED` `EntryResult` — which reads at first glance like exactly that.

It is not the same thing. The warning is about *execution*: a format's `to_csl_json` and
`from_csl_json` must genuinely run on a dry run rather than being skipped or faked, which is what
makes a rehearsal's outcomes observed instead of predicted. `item=None` does not skip anything —
`from_csl_json` still runs, still returns a real (in-memory) `Item`, and the local `item` variable
still holds it. The branch only decides what the *caller* is handed back afterwards, and
data-model.md and plan.md's "Design in brief" point 3 require exactly this: exposing the rolled-back
instance would hand back an object that looks saved and is not, since its rows do not survive
`set_rollback(True)`. Doing this unconditionally (never returning `item`) was rejected because it
would break FR-007's contract for a real run, where the caller does need the stored `Item`.

**Revisit if**: a future story needs the in-memory (never persisted) `Item` from a dry run for some
purpose — at that point this decision is what to reopen, not the transaction wrapping.

### D14 — The outer transaction is a `contextlib.nullcontext()` swap, not two loop bodies

Self-resolved, during US2 implementation (T015).

The two ways to make the outer `transaction.atomic()` conditional on `dry_run` are: write the loop
twice, once inside the `atomic()` block and once without, or wrap a single copy of the loop in
`transaction.atomic() if dry_run else contextlib.nullcontext()`. The first was rejected outright —
duplicating the four-stage loop is the direct opposite of "the same code path", and any later change
to the loop would need to be made twice and kept in sync by hand, which is exactly the copy-paste
Article II exists to prevent. `contextlib.nullcontext()` costs nothing at runtime and keeps
`import_file` at one loop, one set of savepoints, one place the workflow is described.

**Worth recording for whoever adds a format next (raised in this story's report, not a defect):**
research.md R5 already flags that a dry run holds one transaction open for the length of the file,
which is a long transaction on PostgreSQL for a large import. Implementing T015 confirms the
mechanism carries no additional cost beyond that already-known one — the per-entry savepoints nest
inside the outer transaction exactly as research.md R2 predicted, verified here by
`test_a_database_level_failure_inside_a_dry_run_does_not_poison_the_rest` in `test_dry_run.py`, so a
database-level failure on entry *N* of a dry run still lets entry *N+1* be reported as created. No
new interaction was found; this is a pointer back to R5 for the reader of this file, not a new
finding.

**Revisit if**: a real format's import volume makes the long-open dry-run transaction a practical
problem — the fix is a caller-side decision (chunking, a row-count cap before offering a dry run),
not a change to this mechanism.

### D15 — The dry-run guarantee is tested at the transaction level a real caller runs at

Self-resolved, during review of US2.

Every dry-run test T014 wrote runs under non-transactional `django_db`, so the test itself holds a
transaction open and the runner's outer `transaction.atomic()` is a nested savepoint. Django's
`Atomic.__exit__` handles a rollback-marked savepoint block by calling `savepoint_rollback`; at the
outermost level it instead unsets `in_atomic_block` and calls `connection.rollback()`. Those are two
different branches, and a real caller in autocommit only ever takes the second — the one nothing in
the suite covered. The mechanism does work there (verified by probe, then kept as a test), but "we
never checked" and "it works" are not the same claim, and the whole point of the feature is that a
rehearsal writes nothing.

`TestDryRunOutsideATestTransaction` covers both directions under `django_db(transaction=True)`: a
dry run leaves the row counts unchanged, and a real run commits. The first was confirmed to fail
when `transaction.set_rollback(True)` is removed.

**Revisit if**: the flush-per-test cost of `transaction=True` becomes noticeable — the answer is to
keep these two and refuse more, not to drop them.

## Which formats an installation reads

From 003.

### D10 — Detecting a file's format is out of scope

**Maintainer decision.** The caller names the format. Enumerating the registered set is in scope,
which is what lets a caller stay ignorant of the individual formats. Working out which format
a given file holds is guesswork over extensions and content, cannot be tested honestly with no real
formats registered, and is best decided wherever files are accepted from users.

### D21 — Registration refuses a format that has not implemented every stage

Self-resolved, from the independent review round.

`register()` already checked that a candidate is a `BibFormat` subclass with a usable `name`, on the
stated principle that programmer error belongs at registration rather than inside somebody's import
run. It did not check that the subclass implements `parse` and `to_csl_json`. A half-written format
therefore registered cleanly and was enumerable, and the first sign of the omission was a raw
`TypeError: Can't instantiate abstract class ...` from inside `import_file` — a failure mode outside
the exception vocabulary the contract documents, raised a long way from the mistake that caused it.

`register()` now rejects any class with outstanding `__abstractmethods__`, naming the ones missing.
Covered by `test_a_format_missing_a_stage_is_refused_and_names_the_stage`, which goes red if the
check is removed.

### D26 — `config.py` keeps D21's abstractmethod-completeness check, ported from registration to resolution

Self-resolved, during T028.

D21 added a check to `register()`: a `Format` subclass with outstanding `__abstractmethods__` was
refused at registration, naming the missing stage, rather than registering cleanly and failing later
with a raw `TypeError` from inside `import_file`. T028's instructions only name two failure modes for a
settings entry — "does not import" and "is not a `BibFormat` subclass" — and does not mention a
half-written subclass.

The check is kept anyway, moved into `_resolve()`. The failure mode D21 was written to prevent has
not gone away: a `BibFormat` subclass can still pass `issubclass(format_class, BibFormat)` while
leaving `parse` or `to_csl_json` unimplemented, and the first sign would again be a bare `TypeError`
from `get_format(name)()` deep inside a caller's import run, outside the exception vocabulary the
contract documents. Dropping the check here would be a silent regression against a defect this
package already fixed once, not a simplification — Article III's target is unearned abstraction, not
a completeness check whose defect is on record. Covered by
`test_a_format_missing_its_required_stages_fails_naming_the_entry` in `test_config.py`.

**Revisit if**: this proves to duplicate work `import_string` or Python's own `ABCMeta` already do
cheaply enough that the explicit check is redundant — it is not today, since neither raises until
instantiation.

### D27 — A settings entry's own name collision is not detected

Self-resolved, during T028.

`register()` refused a second format claiming a name already taken (the old FR-020), because the
registry was mutable global state that any installed package could write to, and a silent collision
there meant "the wrong parser ran" days later with nothing at fault-time to point at. `LITERATURE["BIB_FORMATS"]`
is a list the host project writes itself, in one place, under its own control — there is no second
package racing to register into the same namespace. Two entries resolving to the same `name` now
overwrite in list order (last one wins), which is `dict`'s ordinary behaviour and not special-cased.

Not tested, and deliberately so: adding a check here would be validating a configuration mistake a
host project would catch immediately by testing its own settings, which is not this package's job to
guard (Article III — no behaviour is added without a present need, and the old need, third-party
packages writing into shared mutable state, no longer exists in the settings-based design).

**Revisit if**: a real installation reports this surprising in practice — the fix is a length check in
`_resolve()` before the loop returns, naming both colliding paths.

### D30 — The shape of the `LITERATURE` setting is validated, not only its contents

**2026-08-04, independent review of the reworked branch.**

`_resolve()` exists to turn a misconfiguration into an `ImproperlyConfigured` that names what is
wrong, rather than letting it surface later as a raw exception a long way from the setting that
caused it. It did that for every *entry* in the list and for none of the two ways the container
itself is plausibly written wrongly. Both reproduced with probes before anything was changed:

- `LITERATURE = ["myapp.formats.BibTeXFormat"]` — the wrapper dict forgotten. Most Django list
  settings are bare lists, so this is the likeliest slip of the two. `getattr(...).get(...)` raised
  `AttributeError: 'list' object has no attribute 'get'`, which is exactly the failure mode the
  module's own docstring says it is here to prevent.
- `LITERATURE = {"BIB_FORMATS": "myapp.formats.BibTeXFormat"}` — one format, written without the
  list. A string is iterable, so the loop walked it character by character and raised
  `ImproperlyConfigured: 't' in LITERATURE['BIB_FORMATS'] could not be imported`. The right
  exception class, describing a setting nobody wrote.

Both are now checked before the loop, naming the actual type and value. `str` and `bytes` are
rejected explicitly rather than by absence, since both satisfy a bare iterability test; `tuple` is
accepted alongside `list`, because rejecting a string must not also reject the other obvious way of
writing a fixed sequence.

This is validation of the host's configuration, not of a subclass's behaviour, so it does not
reopen the maintainer's ruling on incorrect-usage prevention (D28). What a developer does inside
their own format stays their business — a setting this package reads is its own to interpret.

**Regression tests:** `TestAMisshapenSettingFailsAtFirstRead`. Checked against the old code: restoring the
one-line `getattr(...).get(...)` fails those two tests and only those two, with the other 496 green.

From 003's data-model.md.

### Configured formats

Not a registry. Declared under the namespaced `LITERATURE` Django setting
(`LITERATURE = {"BIB_FORMATS": ["path.to.Format", ...]}`), resolved and cached on first read, keyed
by `BibFormat.name`.

- `get_format(name)` — imports and returns the class configured under `name`, or raises
  `UnknownFormat` naming what *is* configured (FR-019).
- `available_formats()` — the configured set, so a caller can ask what exists without knowing what
  it will get back (FR-017).

Resolution fails at first read, naming the offending entry, for a path that does not import or that
resolves to something other than a usable `BibFormat` subclass (spec.md FR-017 scenario 5). The
cache is invalidated on Django's `setting_changed` signal, so `override_settings` and the `settings`
test fixture behave.

**Empty until #22.** Defaults to the formats this package ships — currently none — so the built-in
behaviour needs no configuration (Article X, FR-020). When BibTeX arrives, a host project lists its
dotted path in `LITERATURE["BIB_FORMATS"]`.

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

## The maintainer's rework of the surface

From 003's spec.md, Refinements.

### 2026-08-04 — maintainer review of the implementation

Three changes to the agreed shape, raised by the maintainer after reading the branch and agreed in
session. Nothing in the feature's purpose or its user stories changed; the surface it presents did.

1. **`Format` became `BibFormat`.** `Format` is too generic for a shared namespace, where it reads
   against `django.utils.formats`, `str.format`, and the unrelated `Format` in `django-import-export`.
   Article X requires the public surface not to collide with common Django structures.

2. **The workflow moved onto the class as overridable methods.** It had been a module-level function
   in `runner.py`, deliberately outside the class so a format could not change the stages it does not
   own. The maintainer's ruling: *"It's not up to us to try and prevent novel use cases that another
   developer might try to invent. All we need to do is provide a base class that will get the job done
   if you follow instructions."* So `import_file`, `import_entries`, `import_entry` and `get_result`
   are ordinary methods, `runner.py` is gone, and the guarantees this spec describes are what the base
   class **does by default** rather than what it prevents. FR-003 and FR-006 are reworded to say so.

3. **The registry became a setting.** `LITERATURE = {"BIB_FORMATS": [...]}` replaces the decorator and
   the module-level mapping. The registry had a hazard of its own making — a format was invisible
   until something imported its module, which needed a decision record to explain — plus mutable
   global state with no test-isolation or thread-safety story. A setting is resolved on read, lets the
   host control what is active, and is what Article X already asks for. FR-017 to FR-020 are rewritten
   and `FormatAlreadyRegistered` is removed.

From 003.

### D16 — `import_file` sets `format_name` on a by-name run, though the instructions for running an import by name did not say to

Self-resolved, during US3 implementation (T018).

`ImportResult.format_name` has existed since T004 (US1) with the docstring "the registered name
used, when the import was run by name" and the matching row in data-model.md's `ImportResult`
table, but nothing set it to anything but its `None` default, since no story before this one could
run an import by name at all. T018's task instructions list resolving a `str` through `get_format` and
letting `UnknownFormat` propagate, and does not mention this field.

Left unset, `format_name` would be a documented field that permanently reads `None` — the exact
kind of contract the data model states but the code never keeps. Since setting it is the one-line
natural completion of "run by name" (`format_name = format if isinstance(format, str) else None`,
threaded through to the `ImportResult(...)` call already being touched for `dry_run` in D14), and
the field's own docstring already commits to this behaviour, this is treated as the contract
(data-model.md) filling a gap the task instructions left rather than a disagreement to escalate. Covered by
`test_result_records_the_name_used` and `test_result_format_name_is_none_when_a_class_was_passed_directly`
in `test_registry.py`.

**Revisit if**: a future story wants `format_name` to reflect the resolved class's `name` even when
a `BibFormat` subclass was passed directly (today it stays `None` in that case, matching "when the
import was run by name" read literally) — that would be a new, separate decision, not a correction
of this one.

### D24 — `import_file` has no module-level counterpart; a caller reaches it through an instance

Self-resolved, during T026.

The maintainer's ruling said `import_file`, `import_entries`, `import_entry` and `get_result` "are
ordinary methods" and that `runner.py` is gone. That leaves open whether a convenience module-level
`import_file(file, format, dry_run=False)` should also remain, resolving `format` and delegating to
an instance. FR-001, FR-005 and FR-018 do not disambiguate on their own: "one documented way to
import," "without referring to anything specific to the file's format," and "runnable by naming a
configured format" are all satisfiable either way.

Resolved against keeping a module-level function. `runner.py` housed the whole module-scoped call,
string-vs-class resolution included; deleting the module and saying the workflow "moved onto the
class" reads as replacing that call shape, not duplicating it under the same name in two places. A
caller now writes `get_format("bibtex")().import_file(handle)` — the name passed to `get_format` is
still a string, so FR-005 and FR-018 hold, and there is exactly one documented way to run an import
(FR-001) rather than a function and a method doing the same thing under the same name at two import
paths, which is its own source of "which one is *the* entry point" confusion.

**Revisit if**: the class-then-instantiate-then-call shape proves awkward for callers in practice — a
convenience wrapper could be reintroduced later without touching `BibFormat` itself.

### D25 — `ImportResult.format_name` is always the format's own name, not sometimes `None`

Self-resolved, during T026.

D16 recorded that `format_name` stayed `None` unless an import was run by resolving a string name
through the (then) registry, because a `Format` subclass passed directly to the old module-level
`import_file` gave the runner nothing but the class itself — no name was ever looked up. That
distinction no longer exists: every import now starts from a `BibFormat` instance calling
`self.import_file(...)` on itself, and every such instance already knows its own `name`. There is no
longer a "class passed directly, so no name was resolved" case to distinguish from "name resolved
through `get_format`" — `get_format("bibtex")()` and `BibTeXFormat()` are now the same kind of value
at the point `import_file` runs, just reached two different ways.

`get_result` sets `format_name=self.name` unconditionally. `test_result_format_name_is_none_when_a_class_was_passed_directly`
(`tests/test_importers/test_registry.py`) is dropped rather than kept and weakened, because it
asserted a distinction the new call shape has no way to reproduce — there is no `import_file(file,
format_class)` call left to pass a bare class to.
`test_result_records_the_name_used` continues to cover the field, now asserting what is always true
rather than one of two cases.

**Revisit if**: a future need arises to distinguish "resolved through settings" from "held directly
by the caller" — under the current shape both are the same `instance.import_file(...)` call, so the
distinction would have to be threaded through explicitly; nothing on the instance carries it today.

### D28 — The Phase 7 rework in one place, and why D17 is deleted rather than superseded

**Maintainer decision**, recorded here as the summary T030 asks for.

Three changes, agreed in session on 2026-08-04 after the maintainer read the branch, reasoned about
individually in spec.md's *Refinements* section and D24–D27 above. Together:

1. **`Format` → `BibFormat`** — a name collision risk in a shared namespace (`django.utils.formats`,
   `str.format`, `django-import-export`'s own `Format`). T024.
2. **The workflow moved onto the class as ordinary, overridable methods** — `import_file`,
   `import_entries`, `import_entry`, `get_result`, plus the `entry_created`/`entry_skipped`/
   `entry_failed` helpers. `runner.py` is deleted. The base class's job is to work correctly when
   its two required stages are supplied, not to prevent a subclass from replacing anything else.
   T025, T026.
3. **The registry became a setting** — `LITERATURE = {"BIB_FORMATS": [...]}` replaces
   `register()`/`FormatAlreadyRegistered`/module-level mutable state. `registry.py` is deleted,
   replaced by `config.py`. T027, T028.

**D17 is deleted, not amended or marked superseded.** It recorded a real hazard of the registry
design: a format was invisible until something imported the module defining it, because
registration was a side effect of import. That hazard has no equivalent once formats are declared
by dotted path in a setting — `import_string` imports the path itself as part of resolving
`available_formats()`/`get_format()`, so there is no long-way-round through "did something import
this module yet". Keeping D17 with a note pointing at this entry would leave a decision on record
whose entire premise no longer applies, which is a worse kind of stale than an outdated ADR: an ADR
still describes a real mechanism with a changed default, but D17 describes a mechanism, decorator
registration, that does not exist in this codebase at all after T028. Deleting it is the honest
record; a `git log` on this file recovers it if the reasoning is ever wanted again.

**Why three changes in one phase rather than three specs.** All three were raised together by the
maintainer from one reading of the finished branch, all three are refinements to a feature not yet
released (CHANGELOG.md's entry is still under `[Unreleased]`), and none depends on the others being
staged separately — T024 is a pure rename, T026 depends on T024 only for import paths, T028 depends
on neither. Splitting them into three specs would mean three plans, three sets of research/data-
model/contracts documents describing the same feature at three different snapshots, for changes that
were decided together and reviewed together. One phase, numbered tasks continuing from where the earlier phases
left off (T024–T031), keeps the history legible as one rework rather than three.

### D29 — `import_file` defers the `parse` call so an eager parser is reported, not raised

**2026-08-04, review of the T024–T031 rework.**

The rework moved the workflow onto `BibFormat` and, in doing so, moved the `self.parse(file)` call
out of the `try` that protects it. In `runner.py` the call sat inside the loop's `try` (`for raw in
fmt.parse(file):`); after T026 it was evaluated in `import_file` as the argument to
`import_entries`, which is outside every `try` in the class.

Nothing caught it, because every test format in the suite implements `parse` as a generator, and a
generator function does not execute a line of its body until first iterated — so its `ParseError`
was still raised inside `import_entries`. A format that parses the whole file up front raises when
`parse` is *called*, and that exception escaped `import_file` to the caller. Reproduced with a probe
before changing anything: FR-014 ("never raises for bad file content") held only for formats that
happened to be written as generators, which is the shape our test doubles use and not the shape most
third-party bibliography parsers force on a real one. #22's `parse` around `bibtexparser.load()`
would have hit it.

`import_file` now calls a small private generator, `_parsed`, that does `yield from self.parse(file)`
— deferring the call to the first `next()`, which happens inside `import_entries`'s `try`. Both
shapes of `parse` now report an unreadable file identically. The alternative, changing
`import_entries` to take the file and call `parse` itself, would have kept the fix in a documented
method but changed a signature that spec.md, data-model.md, contracts/importers.md and the T025
tests all name.

This is not a retreat from the maintainer's ruling on override-prevention. FR-014 is a promise the
contract makes about bad *file content*, which the ruling did not touch; nothing here constrains what
a subclass may replace.

**Regression test:** `test_a_format_that_parses_the_whole_file_up_front_reports_rather_than_raises`.
Checked against the old code: restoring the direct `self.parse(file)` call fails that test and only that test.

From 003's data-model.md.

### BibFormat

Only `parse` and `to_csl_json` are abstract; a format that implements those two gets correct
behaviour from everything else. A subclass that overrides one of the provided methods takes on
whatever guarantee that method existed to provide — see ADR-0006 and ADR-0007's amendments for the
two guarantees this applies to (per-entry atomicity, and catching every exception).

## What an import does not compare

From 003.

### D9 — De-duplication against stored records is out of scope

**Maintainer decision.**

Deciding when two records describe the same reference is its own problem, involving identifier
matching, disagreement between sources, and a policy on what wins. It has nothing to do with file
formats, and folding it in would make the contract carry a judgement the roadmap never asked for.

The contract still leaves room for it: because an entry's fate is one value from a fixed vocabulary
rather than a pass/fail flag, a later feature that can make that judgement reports its decisions as
*skipped* without reopening the shape settled here. Note the current behaviour this implies:
importing the same file twice today produces two copies of every entry, with citation keys
de-duplicated only within a single run.

From 005.

### D2 — No matching against stored items, and no de-duplication


**Ambiguity**: Minting a key from content invites the question of whether a matching key should be
treated as the same reference.

**Chosen**: No. Importing the same file twice produces two sets of items. Batch-scoped
de-duplication applies exactly as it does today and is a collision-resolution mechanism, not a
matching one.

**Why defensible**: Established tools do not match either — importing the same citation into JabRef
ten times yields ten entries. The package's purpose is a simple management interface that integrates
with Django, not reference-management magic nobody asked for. De-duplication, user-selectable key
styles, key regeneration, and import from URLs are all plausible later features, and none of them is
foreclosed by this decision.

**ADR:** docs/adr/0009-an-import-never-matches-against-stored-items.md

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

From 011's spec.md, Clarifications, session 2026-08-24 — clarification scan.

- Q: Nothing already stored is compared by the import contract, so importing the same file twice produces two sets of references. What do the import pages do? → A: They flag an entry whose DOI or exact title the catalogue already holds, ticked to be left out unless the reader unticks it, and merge nothing (ADR 0038).

## The contract held for the formats and pages built on it

From 004's spec.md, Clarifications, session 2026-08-04 — intake.

- Q: Does this feature change anything about how the import contract behaves? → A: No. It supplies the two stages a format owns and takes the rest as given. Atomicity, per-entry reporting, ordering, dry runs, and the configured-format lookup are the contract's behaviour, already delivered and tested under issue #21, and this feature is verification that the seam was drawn in the right place rather than an occasion to move it.

From 004.

### D8 — The contract's `label` annotation forbade the translation Article VIII requires

Found during the foundational phase, by mypy, the first time a real format tried to translate its own
label. `BibFormat` declared `label: ClassVar[str]`, so `gettext_lazy` was a type error, and
`gettext_lazy` is what Article VIII makes non-negotiable for human-readable strings. The package
already had the convention in hand: `Outcome` labels are lazy, and `test_results.py` asserts they are
`Promise` instances.

Widened to `ClassVar[str | Promise]` in `literature/importers/base.py`. A type annotation only.
Nothing about the contract's behaviour changes, so FR-002 holds, and no test of the contract changed.

Worth naming because it is the shape of defect a first concrete implementation exists to find. The
contract shipped verified against a test-only format whose label was a plain literal, so nothing
exercised the annotation until a format that respects Article VIII arrived.

### D10 — Two pre-existing tests modified, and why it is not a regression being papered over

The check for edited pre-existing tests flags two files, and both flags are correct: `tests/test_importers/test_config.py`
and `tests/test_importers/test_smoke.py` were written before this feature and were changed by it. The
default reading of that signal is that an implementation broke a test and edited the test instead of
the code, so the justification belongs on the record rather than in a commit message alone.

Neither test failed because behaviour regressed. Both asserted, correctly at the time, that the
package ships no format of its own.

`test_an_unset_setting_yields_the_shipped_defaults` asserted `available_formats() == {}`. Its own
docstring said the package "ships no format of its own **yet**", and what it tests is the mechanism,
that an unset setting yields the shipped defaults rather than an error. The assertion now names
`bibtex`. The test is stronger than before, because there is finally a real default for it to check.

`test_all_lists_exactly_the_documented_surface` compares `__all__` against a hand-maintained map of
public names to modules, deliberately in both directions. Adding `BibTeXFormat` to `__all__` without
adding it to that map is exactly what the guard exists to catch, and it caught it. Updating the map
is the guard working, not the guard being silenced.

The distinction that matters: a test asserting *behaviour this feature changed* would be evidence
that the feature is wrong. These assert *inventory* the feature is supposed to change.

From 005's spec.md, Clarifications, session 2026-08-05 — intake.

- Q: Does this feature change the import contract? → A: No. It supplies the two stages a format owns and inherits the rest, exactly as the BibTeX format does. The roadmap places the proof of the contract here, and a proof can come out either way: if RIS cannot be delivered without changing the contract, that is a finding raised as its own issue, not a widening folded quietly into this feature.

From 005.

### D10 — The contract is inherited, and a defect in it is a finding rather than a fix


**Ambiguity**: R5 says the second format is what proves the seam was drawn in the right place. A
proof can come out either way, and the BibTeX specification's equivalent clarification said only
that the contract was not to be moved.

**Chosen**: This feature changes nothing in the contract's public surface. Where it cannot be
delivered without a change, that is raised as its own issue (FR-005) and recorded against SC-009.

**Why defensible**: It keeps the roadmap's claim falsifiable. A feature permitted to quietly widen
the contract it is meant to test would prove nothing, and one forbidden from reporting a genuine
defect would hide it. Separating the two — no silent change, and a visible finding — is what makes
the proof mean something.

From 005's spec.md, Refinements.

### 2026-08-05 — SC-009 amended, on the maintainer's instruction

SC-009 was written to keep one claim falsifiable: that the import contract delivered under #21 was
drawn in the right place, proven by a second real format needing nothing added to it. Its final
sentence over-reached, and while planning it was read as "no line of `base.py`, `results.py` or
`converters.py` may change".

Applied that way it split a two-line defect fix — a de-duplication suffix generator that stops
terminating past 701 collisions (#41) — into its own branch, review and merge cycle, and made this
feature depend on that merge. A loop that terminates is not a widening of the contract. It changes no
public behaviour and concedes nothing about where the seam was drawn, so the criterion it was
supposedly protecting was never at risk.

The amendment separates the two cases the original sentence conflated. **Widening or reshaping** any
of those modules to suit this format is still recorded as its own issue and kept out of this feature,
because that is the thing that would falsify the claim. **A defect fix that changes none of their
public behaviour** may land here, with its own issue for traceability. #41 is now fixed under T041 in
this feature's pull request, which also keeps the work of one feature in one pull request rather than several.

**One precision on "changes none of their public behaviour", added at review.** Read absolutely it
is not quite true of #41: past 701 collisions on one base key the old generator repeated suffixes
already taken, so the resolving loop never returned, and the fix's whole purpose is to change that
outcome. What it changes is a call that never completed. For every batch the old code could
complete — including all 701 values `tests/test_converters.py` pins, unmodified on this branch —
the two are identical. That is the sense the criterion is judged in: no behaviour any caller could
observe moved.

From 005.

### D42 — The contract check run at the PR exit: the contract held, and the check's own wording did not


**Ambiguity**: T039 asks for confirmation that the branch "touches **no** file under the import
contract — `base.py`, `results.py`, `converters.py`". Run against the whole feature diff
(`git diff main...HEAD`), that check fails: `converters.py` carries 12 insertions and 6 deletions.
Every story's own range showed it unchanged, because the change is T041's and T041 landed in Phase 0.

**Chosen**: The contract check passes and T039's wording is amended in place, forward-tagged rather
than deleted. What was actually verified:

- **`base.py` and `results.py` — empty diff across the whole feature.** Nothing was added to the
  import contract for this format to work.
- **`converters.py` — T041 only.** `_generate_dedup_suffix` becomes an odometer over increasing
  lengths so the sequence never repeats, which is what stops `_resolve_citation_key` looping forever
  past 701 items sharing a base key (issue #41). The first 701 values are unchanged, and
  `tests/test_converters.py` — which pins them — is byte-for-byte unmodified, which is the evidence
  that no public behaviour moved.
- **`tests/test_converters.py` and `tests/test_importers/test_bibtex.py` — byte-for-byte unmodified**,
  and green: full suite 1071 passing, the full check run green on all five steps.
- **Two flags from the check for edited pre-existing tests, both approved**: `test_config.py` widens its shipped-formats assertion from
  `{"bibtex"}` to `{"bibtex", "ris"}`, and `test_smoke.py` adds three names to `PUBLIC_SURFACE`. Both
  widen, neither weakens, and both are the same shape D23 approved for US0.
- **Every human-readable failure reason is `gettext_lazy`-wrapped** (FR-034): five sites in `ris.py`,
  checked individually rather than by counting. `makemessages` is a CI-side check on this repo — no
  local `gettext` — so that half of T039 is confirmed by the CI run on the pull request, and the PR
  body says so rather than claiming a local pass.

**Why defensible**: SC-009 was amended on the maintainer's instruction on 2026-08-05 precisely to distinguish
widening the contract from fixing a defect inside it, and T041 was restored to this pull request under
that amendment. T039's wording predates the amendment. Leaving the literal text in place would have
one of two outcomes, both wrong: a failing check on work the maintainer explicitly asked to land here, or a quiet pass
that ignores the criterion's own words. The criterion's intent — this format widened nothing — is what
was tested, and it holds.

**Revisit if**: a later feature changes `converters.py` for its own convenience. The distinction only
survives if "defect fix" keeps meaning a fix whose pinned behaviour is unchanged.

**ADR:** none — this is a run-time verification record for one criterion on one feature, and nothing
downstream inherits it. The durable half is already SC-009's amendment in `spec.md`.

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

## Tests and records written while building

From 003.

### D22 — Two pre-existing files under `tests/` are modified, both additively

Self-resolved, at convergence. The check for edited pre-existing tests flags any change to a test file that existed at
the base, so both are approved here in the record rather than left as unexplained flags.

`tests/settings.py` gains a second database alias. The dry-run tests route `literature` models away
from `default` through a `DATABASE_ROUTERS` setting, which is the only way to catch a transaction
opened on a different connection than the writes (D20). No existing setting changed.

`tests/test_documentation.py` adds `literature.importers` to the modules whose public symbols it
walks. The docstring check is meant to cover the package's public surface, so a new public module has
to be in that list or the check silently stops applying to the largest thing this feature adds.

Neither weakens an assertion. Nothing else under `tests/` that predates this branch is modified.

### D23 — Three test modules folded into the module of their subject

Self-resolved, at convergence, on a failing conformance check.

Constitution Article X requires the test tree to mirror the source tree, and the conformance check
enforces it: `test_dry_run.py`, `test_public_surface.py` and `test_converters_unchanged.py` each
mirrored no source module, since there is no `dry_run.py`, `public_surface.py` or
`converters_unchanged.py` to mirror. The rule's own remedy is to move a cross-cutting test into the
module of its subject as another `Test*` class.

- The dry-run tests move into `tests/test_importers/test_runner.py`. A dry run is a mode of
  `import_file`, not a second code path.
- The `from_csl_json_list` warning pin moves into `tests/test_converters.py`, whose subject it
  always was.
- The public-surface tests move into `tests/test_importers/test_smoke.py`. Their subject is the
  package `__init__`, which no test module can mirror by path, and `test_smoke.py` is the
  package-level module the rule already exempts by name.

Every test moves unchanged and the suite count is identical either side of the move. The alternative
was declaring the three in the conformance check's list of non-mirror paths, which is reserved
for tests whose subject is not a Python module at all — all three of these have one.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### The workflow and its names

- **The workflow is on `BibFormat`, and the setting replaced the registry** (D11's and D12's `runner.py` and "the runner"; D16's module-level `import_file(file, format, dry_run=False)` and its `format_name = format if isinstance(format, str) else None`; D21's `register()`; D22's and D23's `test_runner.py` and `test_registry.py`; research R5's "the runner consumes it"). `literature/importers/base.py` holds `BibFormat.import_file`, `import_entries`, `import_entry` and `get_result`, `literature/importers/config.py` holds `available_formats` and `get_format`, and there is no `runner.py` or `registry.py`. The tests D11 to D23 name are in `tests/test_importers/test_base.py` (`TestDryRun`, `TestDryRunOutsideATestTransaction`, `TestDryRunFollowsTheRouter`, `TestResilience`) and `tests/test_importers/test_config.py`. Why: the maintainer's rework (the Refinements and D28).
- **`format_name` is always the format's own name** (D16; 003's data model, whose `ImportResult` table first said "the registered name used, when the import was run by name"). `BibFormat.get_result` sets `format_name=self.name` on every run, as D25 decided. The docstring of `ImportResult` in `literature/importers/results.py` still reads "The registered name used, when the import was run by name"; that is put forward in an issue.
- **The second database alias is in `tests/settings_core.py`** (D22's "`tests/settings.py` gains a second database alias"). `tests/settings_core.py` defines the `secondary` alias that `TestDryRunFollowsTheRouter` routes literature models to.
- **`literature.importers` is walked by the documentation test in a loop over the package's modules** (D22's "adds `literature.importers` to the modules whose public symbols it walks"). `tests/test_documentation.py` imports `importers` beside `models`, `converters`, `choices` and `utils` and walks all five.
- **The contract document is not carried over** (D12's "contracts/importers.md"; the docstring of `BibFormat`, "The full contract is `specs/003-import-contract/contracts/importers.md`", and the docstring of `tests/test_importers/conftest.py`). The contract is described by this specification and by `docs/developer/importing.md`.

### What a result carries

- **A skipped entry may carry a reason** (003's FR-010 and FR-011 as D12 and D19 read them; the data model's invariant "`outcome is FAILED` if and only if `reason is not None`" and its `reason` row "Set when and only when `outcome` is `FAILED`"; 004's D10 and 005's D42, which describe the contract before it). `EntryResult.__post_init__` refuses a failed entry without a reason and a created entry with one, and accepts a skipped entry either way; `BibFormat.import_entry` and `BibFormat.import_entries` carry a `SkipEntry`'s message onto the skipped entry through `_skip_reason`. Why: 011's D18 and D22, https://github.com/FAIR-DM/django-literature/issues/107, recorded in ADR 0027. `CONTEXT.md`'s *import result / entry result* still says a reason is present "when and only when it failed"; that is put forward in an issue.
- **A blank reason counts as no reason** (the data model's invariant, "`reason is not None`"). `EntryResult.__post_init__` refuses a failed entry whose reason is empty or only whitespace, and `_reason_for` in `base.py` never returns an empty reason: a `ValidationError` gives its messages joined with "; ", and an exception with no message gives its type and "(no further detail)".
- **A `SkipEntry` raised while the file is read is a skip** (D12, which catches `EntryError` from `parse` alongside `ParseError` and says nothing of a skip there). `BibFormat.import_entries` reports a `SkipEntry` from the iterator as a skipped entry at the next position, with its reason, and ends the file (`test_skipentry_from_the_reader_is_a_skip_not_an_escape`). Why: 011's D22, ADR 0027.
- **A failure while reading the file is caught whatever its type** (D12's "caught alongside `ParseError`"). `BibFormat.import_entries` catches `Exception` around the loop and names the type of one the contract does not know (`test_a_format_whose_reader_has_a_bug_ends_the_file_and_is_reported`), as D18 decided for the per-entry stages (ADR 0007).

### What ships

- **BibTeX and RIS ship and are configured by default** (D1's "No concrete format ships here"; the data model's "**Empty until #22.** Defaults to the formats this package ships — currently none"; 004's D10, whose test names one format). `DEFAULTS` in `literature/importers/config.py` lists `literature.importers.bibtex.BibTeXFormat` and `literature.importers.ris.RISFormat`, and `test_an_unset_setting_yields_the_shipped_defaults` asserts both (FS-004, FS-005). `CONTEXT.md`'s *configured formats* still says "currently none, so an empty set"; that is put forward in an issue.
- **A format accepts a text or a binary handle** (011's research R1 table, where BibTeX needs text and RIS bytes; 011's D10 states the change as it was planned). `BibTeXFormat.parse` decodes a bytes read as `utf-8-sig` and `RISFormat`'s reader lets a text read pass through; the docstring of `BibFormat.import_file` says it accepts "an open file object in text or binary mode, or anything with a `read()` returning `str` or `bytes`", and `TestHandleReachesParseUnchanged` passes both kinds of handle. Recorded in ADR 0026.
- **There is a web interface, and it calls the contract** (the assumption that nothing here assumes a view, a form or an upload; D10's "wherever files are accepted from users, which does not exist yet"). The import pages run `get_format(name)().import_file(handle, dry_run=True)` for the preview and again to import (`literature/ui/views.py`), and list `available_formats()` in the import form (`literature/ui/forms.py`) (FS-014). The add page's find box reads a pasted entry with `get_format` (`literature/ui/lookup/sources.py`, FS-013).
- **Export exists, outside the contract** (the assumption that the workflow is expected to run in reverse later). A reference page offers downloads (`literature/ui/exports.py`, FS-011); they do not go through `BibFormat`.

### Choosing a format

- **The import page suggests the format from the file's name** (D10; 011's D6 and its "The front end does not look at the file"; ADR 0029). The reader still confirms or changes the choice, and nothing reads the file's content to decide. Why: ADR 0039, which supersedes ADR 0029 (FS-014). The contract itself is unchanged: `import_file` runs the format it is called on, and the caller names it through `get_format`.

### Comparing with what is stored

- **The import pages flag entries the catalogue already holds** (D9's "Deciding when two records describe the same reference is its own problem … folding it in would make the contract carry a judgement"; 005's D2; 011's D5, "it is not caught. The import page states plainly … that a repeated import creates the references again"; ADR 0009). `literature.duplicates.find_duplicates` compares entries with stored references on an exact DOI or an exact title, and the import pages call it between the dry run and the confirmation, ticking a flagged entry to be left out and linking it to the stored reference (`literature/ui/importing.py`, `ImportReport.duplicates`). Nothing is merged. Why: https://github.com/FAIR-DM/django-literature/issues/221, recorded in ADR 0038, which supersedes ADR 0009. `BibFormat.import_file` still compares nothing, so importing a file twice from code stores it twice, as D9 says. D9's prediction holds: the pages report a left-out entry as *skipped* by overriding `import_entry` (`leaving_out` in `literature/ui/importing.py`), with no change to the contract.
- **A wider comparison serves the add page** (ADR 0038's "a function of CSL JSON entries, so the add page can offer the same check"). `find_matches` compares DOI, ISBN, PubMed id and title and returns every match; the add page's find box lists them (`literature/ui/views.py`, FS-013). `find_duplicates` is its DOI-and-title, first-match form.
- **The docstring of `literature/duplicates.py` cites the import page's old specification number** ("Finding the references the catalogue already holds (FS-011, #221)"). The module is this specification's.

### Citation keys

- **No citation key is given a suffix** (the edge case "colliding keys within a single import are given distinguishing suffixes"; the assumption that "Batch-scoped citation-key de-duplication" is inherited; D9's "citation keys de-duplicated only within a single run"; 005's D2, "Batch-scoped de-duplication applies exactly as it does today"; 005's D42 on `_generate_dedup_suffix` and `_resolve_citation_key`). `from_csl_json` in `literature/converters.py` stores a key exactly as given, and neither `_generate_dedup_suffix` nor `_resolve_citation_key` exists. Why: https://github.com/FAIR-DM/django-literature/issues/69, recorded in ADR 0023, which supersedes ADR 0001 (FS-001).

### Public names

- **The names are importable from `literature.importers`** (003's FR-021 and 005's FR-033, "importable from the `literature` namespace"). As research R3 decided, `literature/__init__.py` is empty and `literature/importers/__init__.py` re-exports the contract's names and the shipped formats' (`BibTeXFormat`, `RISFormat`, `RISEntry`, `RISParser`), with `__all__` checked by `TestPublicSurface` in `tests/test_importers/test_smoke.py`.

### Transactions

- **There is a transaction in the package, in the contract only** (research R4's "with **no transaction anywhere in the package**" and ADR 0006's context). `BibFormat.import_file` and `BibFormat.import_entry` open them; `from_csl_json` in `literature/converters.py` still has none, so a direct caller can still be left with an item stored without a related row that failed, as ADR 0006's consequences say (FS-002).
