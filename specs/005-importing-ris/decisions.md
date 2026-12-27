# FS-005 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/decisions.md (all of it: the opening and D1 to D44; D2, on never comparing an entry with what is stored, also bears on FS-003; D8, D28 and D36, on which fixtures count as genuine and which may be vendored, also bear on FS-018's fixture rules)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/spec.md (Clarifications, every question of the intake session and of the clarification scan, and the scan's opening line; Refinements, all three; the intake question on the import contract and the Refinement amending SC-009 also bear on FS-003)

Each section below keeps its own D-numbers, and the R-, FR-, SC- and US-numbers it cites belong to old specification 005 (importing references from RIS files), named in each section's "From 005." line. An R-number refers to 005's research, in [research.md](research.md), except "R5" in D10, which is a roadmap item (`docs/ROADMAP.md`). Where a section cites another old specification's numbers it says so: the import contract's FR-009 and FR-013 are old specification 003's (now FS-003), and the BibTeX format's FR-012 is 004's (now FS-004). "spec.md", *Verification corpus* and "Refinements", where these sections mention them, are 005's specification and its sections. US0 names the foundational phase of 005's task list, `tasks.md`, and a T-number a task in it; the task-status file is the record, kept while the feature was built, of each task's status and evidence and of the build's overall state; "plan.md" is 005's plan; FIX-1 is a round of fixes during US-2. D11 to D15 were taken during research while planning, D16 onward during implementation. `#21`, `#23` and `#41` are this repository's issues: the import contract, RIS import, and the de-duplication suffix that stopped terminating past 701 collisions. Articles are those of `CONSTITUTION.md`. Short commit hashes name commits on the branch the feature was built on. Several sections record how the feature was built: a builder wrote each story and a coordinator ran the checks on it and ruled on what the builder reported; the checks are named by what each was (the full check run of conformance, lint, type check, tests and build; the check for edited pre-existing tests; the check that the builder had loaded the guidance its instructions named). The feature was built in August 2026, before later changes. Those sections are kept as they were; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 005.

Rationale that would not fit inline in `spec.md`, plus every ambiguity resolved without escalating.
Each decision names what was ambiguous, what was chosen, and why the choice is defensible.

From 005's spec.md, Clarifications, session 2026-08-05 — clarification scan, its opening line.

Resolved against the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

## The import contract, and what this format may change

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

**ADR:** none — build process, not repo architecture; SC-009's amendment and issue #41 carry it.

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

## Citation keys

From 005's spec.md, Clarifications, session 2026-08-05 — intake.

- Q: RIS entries carry no cite key, but the catalogue requires a citation key and refuses a CSL JSON record that supplies neither `citation-key` nor `id`. Every RIS entry would fail on the existing conversion path. What becomes the citation key? → A: The format mints one from the entry's own content, in the author-year-title shape reference managers themselves use, and takes the file's `ID` tag verbatim where one is present. An entry too sparse to mint from falls back to its position in the file. Batch-scoped de-duplication then resolves collisions, which are common in a single-group export where several papers share an author and a year.
- Q: A minted key is a handle the package invented rather than one the researcher's reference manager gave them. Is that acceptable, or should entries without an `ID` be refused? → A: Minting is correct and refusing is not. Refusing would fail most real Scopus and Web of Science exports outright, which is the case this feature exists for. Matching an entry against what is already stored is explicitly not attempted: importing the same file twice creates duplicates, exactly as established reference managers behave. Selecting a citation-key style, regenerating keys, and de-duplication are all later features, and none of them is assumed here.

From 005's spec.md, Clarifications, session 2026-08-05 — clarification scan.

- Q: Minting must be deterministic, and batch de-duplication may suffix a colliding key before it is stored. Those two cannot both describe the same value. Which key is deterministic, and which one does the import result report? → A: Minting is deterministic on the entry's content and happens before de-duplication, so the same entry always mints the same key. What is stored may carry a suffix. The result reports the key **as stored**, including any suffix, and in a dry run the key that would have been stored. This diverges from the BibTeX format, which reports the cite key the source wrote, and the reason it diverges is that a minted key appears nowhere in the source file: nobody can search the file for it, and its only use is finding the item in the catalogue afterwards.
- Q: "The author-year-title shape reference managers use" is not precise enough to implement against, yet the success criterion asserts only determinism. Does this specification fix the shape? → A: No. What the feature owes is that the key is derived from the entry's own bibliographic content, that it is deterministic, and that the scheme is documented where a user can read it. Fixing the exact shape here would pre-empt a later feature that lets a user choose a citation-key style, and the specification should not decide something no user has yet asked for.

From 005.

### D1 — Every entry gets a citation key, and the format mints it

**Ambiguity**: The catalogue requires a citation key. `_resolve_citation_key` in `converters.py`
raises when a CSL JSON record supplies neither `citation-key` nor `id`. RIS has no cite key concept:
some producers write an `ID` tag, and Scopus and Web of Science exports typically do not. On the
existing conversion path, every entry in a database download would fail.

**Chosen**: The format supplies a key for every entry. An `ID` tag is taken verbatim. Otherwise the
key is minted from the entry's own bibliographic content, deterministically. An entry too sparse to
mint from falls back to its position in the file.

**Why defensible**: The alternative is refusing entries that carry no `ID`, which would fail most
real Scopus and Web of Science exports — the exact case issue #23 exists to serve. Minting is what
every established reference manager does when it ingests a keyless record. The cost is that the key
is the package's invention rather than the researcher's, which is stated in the specification rather
than hidden.

**ADR:** docs/adr/0008-a-format-mints-a-citation-key-for-every-entry.md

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

### D3 — The reported handle is the stored key, not the minted one

**Ambiguity**: Minting must be deterministic, and batch de-duplication may suffix a colliding key
before it is stored. Both cannot describe one value, and the import contract's FR-009 (003's) does not say
which the handle is.

**Chosen**: Minting is deterministic on entry content and happens before de-duplication, so the same
entry always mints the same key. The result reports the key **as stored**, suffix included, and in a
dry run the key that would have been stored.

**Why defensible**: This diverges from the BibTeX format, whose FR-012 (004's) reports the cite key the
source wrote even where the stored key was suffixed. The reason the two differ is that a BibTeX cite
key is *in the file*, so a reader can search the file for what the report names. A minted key is in
no file. Its only use is finding the item in the catalogue afterwards, and reporting a value that
matches nothing in either the file or the catalogue would serve nobody.

**ADR:** none — format-local: how RIS reports a handle binds no other format.

### D5 — The specification does not fix the minted key's shape

**Ambiguity**: "The author-year-title shape reference managers use" is not implementable as written,
yet SC-004 asserts only determinism.

**Chosen**: The feature owes three things — the key derives from the entry's own bibliographic
content, minting is deterministic, and the scheme is documented where a user can read it. The exact
shape is a plan-stage decision.

**Why defensible**: Fixing the shape here would pre-empt a later feature letting a user choose a
citation-key style, and a specification should not settle something no user has asked for. Nothing
downstream depends on the shape, because nothing matches on it (D2).

**ADR:** none — the decision is deliberately deferred, and the shape it left open is settled by D1's ADR.

### D26 — Citation-key length headroom is a fixed 10 characters

**Ambiguity**: FR-034's widened clause requires a minted-or-verbatim key to be checked against
`Item.citation_key`'s `max_length` "with headroom left for a de-duplication suffix," but does not
say how much. T041's own fix makes the suffix sequence unbounded in length for pathological
collision counts, so no headroom is provably always enough.

**Chosen**: A fixed 10-character headroom (`_CITATION_KEY_DEDUP_HEADROOM`). A key longer than
`max_length - 10` fails the entry with a `gettext_lazy` reason naming the limit, before storage is
attempted.

**Why defensible**: `_generate_dedup_suffix`'s own sequence is single letters through the 26th
collision, two letters through the 701st (tasks.md T041) — ten characters covers a four-letter
suffix, i.e. tens of thousands of same-key collisions within one batch, which plan.md's own
"nobody will meet this" framing for the ceiling issue (#41) applies here too. A key that is exactly
at the edge fails loudly with a stated reason rather than colliding silently with
`Item.citation_key`'s actual column width at save time, which is what FR-034's clause exists to
prevent (`from_csl_json` excludes `citation_key` from `full_clean`, so nothing downstream would
catch it otherwise). Revisit if a real corpus produces citation keys long enough to approach this
threshold — nothing in the four supported producers' own tag lengths suggests one will.

**ADR:** none — format-local: a numeric headroom inside one guard.

## Vocabulary

From 005's spec.md, Clarifications, session 2026-08-05 — clarification scan.

- Q: The draft called a source entry a *record* throughout, which is the word RIS itself uses. `CONTEXT.md` retires *record* on both sides of the import boundary: as a synonym for an item, and as a synonym for a source entry. Which word does this specification use? → A: **Entry**, as the glossary requires, with RIS's own word noted once where the file syntax is described. This is the same shape as *cite key* and *citation key*: one thing under the source's name and under the package's, and leaving it unpinned is how a synonym starts circulating. The glossary gains *record* as RIS's spelling of *entry* rather than as a term of its own.

From 005.

### D6 — The glossary's *entry* wins over RIS's own *record*

**Ambiguity**: RIS calls its unit a record, and the first draft of this specification used that word
throughout — 74 times. `CONTEXT.md` retires *record* on both sides of the import boundary: as a
synonym for an item, and as a synonym for a source-side entry.

**Chosen**: The specification says *entry*. RIS's own word is recorded once, where the file syntax
is described, and the glossary gains *record* as RIS's spelling of *entry*.

**Why defensible**: This is the same shape as *cite key* against *citation key* — one thing under
the source's name and under the package's — and Article VI requires the relationship be pinned
rather than left to circulate. It was the largest defect in the draft and the clarification scan is
what caught it, which is the argument for running the scan rather than clarifying while drafting.

**ADR:** none — vocabulary, and CONTEXT.md owns it (Article VI).

## Reading a file

From 005's spec.md, Clarifications, session 2026-08-05 — clarification scan.

- Q: Material before the first entry is skipped, while a block of tags carrying no reference type is failed. A header written as tag-shaped lines satisfies both descriptions. How are they told apart? → A: By position, not by shape. Everything before the file's first reference-type tag is header material and is skipped, whatever it looks like. After the first entry has been seen, a block of tags with no reference type is a malformed entry and is failed. The rule is mechanical, needs no guess about intent, and matches how a reader reads the file.

From 005.

### D4 — Position, not shape, separates header material from a malformed entry

**Ambiguity**: The draft skipped material before the first entry and failed a block of tags carrying
no reference type. A header written as tag-shaped lines satisfies both descriptions.

**Chosen**: Everything before the file's first reference-type tag is header material and is skipped,
whatever it looks like. After the first entry has been seen, a block of tags with no reference type
is a malformed entry and is failed.

**Why defensible**: The rule is mechanical and needs no inference about intent. It also matches how
a person reads the file: nothing is a bibliographic entry until the file has said "here is an entry
and this is its kind".

**ADR:** none — format-local parser detail, sealed inside this format's entry recovery.

### D11 — The parser is hand-rolled, departing from the BibTeX format's precedent

**Ambiguity**: The BibTeX format depends on `bibtexparser`, which sets a precedent that a format
takes a parsing library. The obvious equivalent for RIS is `rispy`.

**Chosen**: Hand-roll the parser in `literature/importers/ris.py`. Add no runtime dependency.

**Why defensible**: `rispy` was installed and exercised rather than read about, and it fails four of
this feature's requirements outright — it silently drops the final entry when the closing `ER` is
missing (FR-006), silently discards material before the first entry (FR-008) and a tag block with no
reference type (FR-009), and discards repeated values by default (FR-018). It also returns zero
records for a file carrying a byte-order mark, which Scopus and Web of Science both emit, and its
`ParseError` is exported but never raised, so a file that is not RIS returns an empty list with no
error. None of that is configuration: its recovery strategy is to resynchronise silently, where this
feature's whole contract is to report what happened to every entry. Fixing it means replacing its
one parsing method, and preserving raw tags means discarding its tag table, which is the only asset
left. Against Article VII no justification for the dependency survives, and against Article III its
friendly field names would add a third naming layer between RIS tags and CSL variables. RIS is a
line-oriented format — a tag line, a continuation rule, and `ER`. Data is still lifted rather than
code: `rispy`'s tag and reference-type tables are MIT and serve as a census.

**ADR:** docs/adr/0011-the-ris-parser-is-hand-rolled.md

From 005's spec.md, Refinements.

### 2026-08-05 — research while planning, after the specification was approved

Research while planning (`research.md`) tested this specification against genuine exports from all three
supported producers and against the parsing libraries available. Two requirements were wrong. Both
amendments correct behaviour **inside** the approved scope — no story is added, removed or
re-prioritised, and no success criterion changes — so this is recorded here and reported to the maintainer rather than put to approval again.

- **FR-007 mandated the wrong thing for the primary support target.** It required an untagged
  continuation line to be read as part of one value. EndNote uses exactly that syntax to carry
  *additional* values: a genuine record puts eight keywords under one `KW` tag and two ISSNs under
  one `SN` tag, each on its own unindented line. Read as the original FR-007 required, that becomes
  one eight-word keyword and one nonsense serial number. Web of Science uses the same syntax for
  genuinely wrapped prose, and indentation does not separate the two cases: it is a Web of Science
  habit, and EndNote never indents. The rule is now per tag — repeatable tags take another value,
  scalar and prose tags join with a space — which is decidable from the tag alone and needs no guess
  about the file's origin. See research R7.
- **FR-008 left a legitimate Scopus export importing as nothing.** Scopus omits `TY` entirely when
  the person exporting unchecks "Source & document type", which Scopus support has acknowledged. The
  original FR-008 skips everything before the first reference-type tag; with no reference-type tag
  anywhere, that skipped the whole file and reported a successful import of nothing. A supported
  producer's real file yielding an empty catalogue in silence is precisely the failure the import
  contract's own reporting rule exists to prevent. FR-008 is now scoped to files that have a first
  entry, and **FR-008a** covers the file that has none. See research R8.

Two further findings changed no requirement and are recorded in `research.md` rather than here: the
parser is hand-rolled rather than taking a dependency on `rispy`, which fails four of these
requirements outright (R1, and `decisions.md` D11); and Scopus mistypes book chapters as `JOUR`,
which is not corrected, because inferring the real type from other tags is the guessing FR-031 rules
out (R9).

From 005.

### D12 — FR-007 amended: continuation lines resolve per tag, not per file

**Ambiguity**: The approved FR-007 required an untagged line to be read as part of one value.
Genuine EndNote exports use that exact syntax to carry *additional* values — eight keywords under one
`KW`, two ISSNs under one `SN` — while Web of Science uses it for wrapped prose.

**Chosen**: The rule is per tag. Repeatable tags (the author tags, `KW`, `UR`, `SN`, `N1`) take an
untagged line as another value; scalar and prose tags (`AB`, `TI`, `T2`) join it with a space.

**Why defensible**: The original wording produced actively wrong data on the primary support target,
which is a fault rather than a preference. Indentation cannot be the discriminator — it is a Web of
Science habit and EndNote never indents — whereas the tag is known before the line is read, so the
rule is decidable with no inference about the file's origin. The amendment changes no story, no
success criterion and no scope, so it is reported to the maintainer rather than put to approval again.

**ADR:** none — a spec amendment: FR-007 is where this now lives.

### D13 — FR-008 amended and FR-008a added: a file with no reference type anywhere is a failure

**Ambiguity**: Scopus omits `TY` entirely when the person exporting unchecks "Source & document
type". Under the approved FR-008 the whole file counts as material before the first entry, so it is
skipped and the run reports a successful import of nothing.

**Chosen**: FR-008 is scoped to files that contain at least one reference-type tag. A file with RIS
tag lines and no reference type anywhere is a reported parse failure naming the missing tag.

**Why defensible**: A real export from a supported producer yielding an empty catalogue in silence is
the exact failure the import contract's FR-013 (003's) exists to prevent — a caller should never have to
compare counts to discover something went wrong. The behaviour is confirmed by Scopus support in a
Zotero forum thread and independently in an asreview discussion, so it is a real case rather than a
hypothetical one.

**ADR:** none — a spec amendment: FR-008 amended and FR-008a added.

### D17 — The header sentinel is yielded only when header text is non-empty

**Ambiguity**: FR-008 says everything preceding the first reference-type tag "MUST be reported as
skipped, whatever its shape." Read literally, a file with nothing at all before its first `TY` —
the common case for every genuine fixture in this corpus — would still owe a skipped-entry report
for zero bytes of header.

**Chosen**: `RISParser` yields the header sentinel only when the accumulated header text is
non-empty after stripping. A file that opens directly with `TY` reports no header entry at all.

**Why defensible**: FR-008's "everything preceding" describes what happens **to** header material
when it exists; it does not require inventing an outcome for material that was never there. The
alternative — an extra `skipped` result on every ordinary file — would contradict SC-001's "every
entry is reported as created" framing by padding every import with a report for nothing, and
would fail research.md R10's own genuine corpus, none of which carries a header. Revisit if a
later story finds a producer whose export always carries a zero-content banner line that itself
needs a distinguishable report.

**ADR:** none — format-local parser detail.

### D18 — A malformed tag block after the first entry is dropped, not failed, in this phase

**Ambiguity**: FR-009's second half — "a block of tags carrying no reference type MUST be
reported as failed with a reason naming what is missing" — describes the same shape T003's
`tag_block_no_ty_after_valid_entry.ris` fixture constructs. This story's instructions scope T008 to the
three whole-file outcomes and the header sentinel only; the fixture's behavioural exercise (the
actual `failed` report) is T021's, in US-2, outside this builder's task list.

**Chosen**: `RISParser` recognises the shape (tag lines following a closed entry, with no `TY`)
and silently omits them from what it yields, rather than raising or fabricating a result for them.
No crash, no invented entry, no invented outcome.

**Why defensible**: SC-008 ("no unhandled error") is satisfied — nothing raises. Reporting these
tags as `failed` requires the same per-entry accounting T021 is scoped to build; doing it here
would either duplicate that work or diverge from it. Dropping silently is a documented, narrow gap
against FR-009, not a fabricated success — the fixture exists precisely so T021 has something to
turn red against. Revisit at T021: this decision is superseded, not extended, once that task lands.

**ADR:** none — superseded by D30's first half; nothing left to graduate.

### D19 — `RISParser.parse` expects a binary-mode file, and decodes itself

**Ambiguity**: `BibFormat.parse`'s contract says only "an open file object, or anything with a
`read()`" — it does not fix a mode. `BibTeXFormat.parse` assumes text mode (`file.read()` returns
`str`) and lets `bibtexparser` own decoding. RIS's own requirement — name the attempted encoding
and the byte offset in a `ParseError` on failure (FR-034) — needs the raw bytes.

**Chosen**: `RISParser.parse` calls `file.read()` expecting `bytes`, decodes `utf-8-sig` itself,
and raises a translated `ParseError` naming `exc.encoding` and `exc.start` on failure. Documented
on the method; every RIS fixture in this corpus is opened `"rb"`.

**Why defensible**: Research (research.md R1) settled that decoding happens "at the format's own
read step," which only works if the format controls the bytes. A caller handing over a text-mode
file gets a plain `AttributeError` wrapped by `base.py`'s generic exception handling — not a
crash, if not the most legible message — which is the same tolerance the contract already extends
to any other malformed input; that gap is not addressed here, and would only bite a caller
disregarding the documented contract.

**ADR:** docs/adr/0012-a-format-owns-its-own-decoding.md

### D20 — The repeatable-tag set is the contributor tags plus `KW`, `UR`, `SN`, `N1`

**Ambiguity**: FR-007's amendment names the repeatable set as "the author tags, `KW`, `UR`, `SN`,
`N1`" without enumerating which tags "the author tags" covers.

**Chosen**: `RISParser.REPEATABLE_TAGS = {"AU", "A1", "A2", "A3", "A4", "ED", "KW", "UR", "SN",
"N1"}` — every contributor-bearing tag research.md R4 documents (`AU`, `A2`, `A3`, `A4`, plus the
non-canonical `ED` and the primary spec's `A1` alias), together with the four literal tags D12
names.

**Why defensible**: R2's finding — "only the author tags and `KW` are documented as repeatable" —
is about contributor tags as a class, and R4 shows several of them (`ED` especially) repeating in
genuine files. Since real files essentially never continue a contributor value across an untagged
line (each name gets its own tag line), this classification is rarely exercised for the
contributor tags specifically; it costs nothing to be complete about the set and avoids a second,
narrower list that would need re-justifying if a future fixture did exercise it.

**ADR:** none — format-local: the repeatable-tag set belongs to this parser.

### D30 — The TY-only-skip half of the malformed-entry task is blocked; the malformed-entry half supersedes D18

**Ambiguity**: T021 has two acceptance halves. The first — a mid-file tag block with no `TY` of
its own fails alone, the rest of the file still imports — is unambiguous and implemented: D18 is
superseded, exactly as D18 itself predicted. The second — an entry carrying `TY` and no other
bibliographic content is reported as skipped rather than created — collides with the test corpus
this story inherits rather than with anything ambiguous in the requirement itself.

`entry()`'s own default (`tests/test_importers/test_ris.py`, no kwargs beyond an optional `ty`) is
`ty="JOUR"` with no other tags — structurally identical to a genuine TY-only entry, because that
*is* the minimal valid `RISEntry` shape. 64 pre-existing US-1 tests use exactly that shape as an
isolation fixture for a concern that has nothing to do with skip/create semantics:
`TestReferenceTypeTable` (60 parametrized cases plus 3 others) isolates the reference-type mapping
table; `TestCoreFieldMapping::test_an_absent_core_tag_leaves_no_key`,
`TestContributors::test_no_contributor_tags_means_no_name_variable_keys`,
`TestDates::test_no_date_tags_means_no_issued_or_accessed` and
`TestIdentifiers::test_no_identifier_tags_means_no_identifier_keys` each isolate "this mapping
category is absent" the same way. None asserts an outcome (created/skipped) at all — they assert
`to_csl_json(...)["type"]` or the absence of unrelated keys — but raising `SkipEntry` for a
TY-only raw entry makes `to_csl_json` raise instead of returning a dict for every one of them.

There is no code-only way to tell these apart: a real TY-only entry and one of these tests' fixture
both are, at the `RISEntry` level, one `("TY", ...)` pair and nothing else. Any implementation
faithful to FR-009's "carrying `TY` and no other bibliographic content" necessarily catches both.

**Chosen**: Implemented the first half only. Attempted the second half (`if all(tag == "TY" for
tag, _ in raw.tags): raise SkipEntry`), watched it break exactly the 64 tests named above, and
reverted rather than edit them — the rules the builder worked under and this story's own instructions name this precise scenario ("T021 is the one place where an existing US-1 test may genuinely disagree with
your task") and are explicit that the call belongs to the coordinator, not the builder. T021 is reported
`blocked` for this half in the completion report, with these 64 tests named as the concern.

**Why defensible**: Editing 64 tests I did not author, in this story, to make a new assertion pass
is exactly what the protocol's hard prohibition exists to prevent — a self-authored waiver of the one check (for edited pre-existing tests, an un-owned test changing) that catches a builder rationalizing its
way around a real conflict. The conflict is genuine, not a shortcut avoided: these tests would need
a second, unrelated tag added to each of their 64 fixtures purely to dodge a behavioural change
their own authors were not asserting anything about, which is a materially different, larger change
than "add a skip check."

**Revisit if**: the coordinator decides in favour of the new spec (skip a TY-only entry). The 64 tests then
need a minimal second tag each — the smallest addition that keeps their own isolated concern
intact, for example `entry(ty=ris_type, ti="x")` — and the `SkipEntry` check lands as drafted above.
If the coordinator decides in favour of the existing tests instead, FR-009's second clause and this story's
acceptance scenario 5 need amending to say so, and `ty_only.ris`'s structural test
(`test_ty_only_file_has_no_other_tag`) stays true without a behavioural counterpart.

**ADR:** none — its ruling is D31; nothing left to graduate.

### D31 — The malformed-entry task's TY-only skip lands as specified; the eight fixture call sites are amended

**Ambiguity**: D30 reported T021's second half blocked and named the two ways out — amend the
inherited test fixtures so a `SkipEntry` check can land, or amend FR-009's second clause and this
story's acceptance scenario 5 to keep the US-1 behaviour. The coordinator decides between them; that is the
call the rules the builder worked under reserves, and D30 was right to stop rather than take it.

**Chosen**: FR-009 stands unamended. `to_csl_json` raises `SkipEntry` for an entry whose tags are
`TY` and nothing else, and the inherited fixtures gain a second tag.

**Why defensible**: two things, one about the requirement and one about the cost.

The requirement is the point of the feature. A `TY`-only entry stored as an item is a catalogue
record that lands, reports as created, and holds nothing the source stated — the exact defect shape the review of the BibTeX format (FS-004) found seven of, and FR-009's second clause is what this feature says about it.
The maintainer approved that clause with the specification. Amending a signed-off requirement so that a unit
fixture's shape may stay unchanged inverts which of the two is authoritative.

The cost is eight lines, not sixty-four. D30 counted test *cases*; the edit is per *call site*, and
`TestReferenceTypeTable`'s sixty parametrized cases share one. Verified before writing this entry,
by applying the change and running the suite: four call sites in `TestReferenceTypeTable` take
`ti="x"`, and the four absence tests take `pb="A publisher"` — a tag outside all four of their
assertion sets, so `test_an_absent_core_tag_leaves_no_key` keeps asserting exactly what it did.
1008 passed. The patch was then reverted: proving the cost is the coordinator's to do, delivering it is not.

The check for edited pre-existing tests will flag `tests/test_importers/test_ris.py`, and this entry is that flag's triage —
eight fixtures gain a tag their own test asserts nothing about, and no assertion is weakened,
renamed or removed.

**Revisit if**: a producer is found that exports a bare `TY` block meaning something recoverable.
Nothing in the three genuine corpus files does.

**ADR:** none — build process: a ruling that upholds FR-009 rather than changing it.

### D32 — a tag present with an empty value is not "TY-only"

**Ambiguity**: T021's own instruction for landing D31's check: "decide whether a tag present but
empty counts as 'no other bibliographic content'." An entry like `TY - JOUR` / `AB -` / `ER -`
carries a second tag, `AB`, whose value is the empty string — is that "TY and nothing else"?

**Chosen**: No. D31's drafted check — `if all(tag == "TY" for tag, _ in raw.tags): raise
SkipEntry` — is on which tags the entry's `raw.tags` carries, not on whether their values are
non-empty. A second tag, even an empty one, disqualifies the skip. Implemented as drafted, with no
added value-emptiness check, and asserted directly:
`TestTyOnlySkipped::test_a_tag_present_with_an_empty_value_is_not_ty_only` builds
`entry(ab="")` and asserts `to_csl_json` returns a dict rather than raising.

**Why defensible**: this is the simpler of the two implementations — D31's own drafted check,
verified experimentally against the full suite before this task began, needs no extension to
reach it. FR-009's wording, "carrying a reference type and no other bibliographic content", reads
naturally as being about which fields the source entry declares at all — a producer that writes an
empty `AB -` line said something, even if what it said was nothing, and RIS's own two-space
convention gives that a different tag list than an entry that never mentioned `AB`. Checking value
truthiness instead would need a second predicate (`raw.values(tag)[0].strip()` per non-`TY` tag)
that FR-009's text does not ask for and D31 did not draft.

**Revisit if**: a genuine corpus file is found that writes an empty tag immediately after `TY` as
its only other content, and that shape should read as "nothing to build an item from" rather than
"a producer declared a field it left blank."

**ADR:** none — format-local: what counts as an entry carrying only a reference type.

### D41 — a line ends at CR, LF or CRLF, and nowhere else

**Context**: the US-5 builder, writing T038's untrusted-input assertions, observed that
`RISParser.parse` framed its lines with `str.splitlines()` and that Python breaks on more than the
newline characters. It flagged this as a non-blocking concern rather than a defect, on the grounds
that FR-035's guarantee is about crashes and execution, and neither was at risk. It named two
separators, vertical tab and form feed.

**What was actually there**: eight. `str.splitlines()` also breaks on the file, group and record
separators (`U+001C`–`U+001E`), on NEL (`U+0085`), and on the Unicode line and paragraph separators
(`U+2028`, `U+2029`). A value carrying any of them was split at that character, and the two halves
were then rejoined by the ordinary continuation-line rule with a single space in its place. The
entry imported, reported as created, and held a title the file did not contain.

**Chosen**: split on `\r\n|\r|\n` only, dropping the trailing empty element a final newline
produces so the framing is otherwise byte-identical to what `splitlines()` gave. Eight parametrized
cases assert each separator survives inside a value, and a ninth asserts CR, LF and CRLF all still
end a line — narrowing the set must not break the three that are real.

**Why this was fixed rather than deferred**: it is the defect shape this feature has now corrected
four times and the one the maintainer named as the carry-over from the BibTeX format (FS-004) — a record that lands, reports as
created, and holds less than its source stated. The severity argument for deferring it is sound as
far as it goes, and it is the wrong axis: nothing crashes, and the data is still wrong. RIS is a
line-based format defined over CR, LF and CRLF, so the narrower split is also simply what the
format says.

**Why the builder was right to stop short of it**: changing the parser's line grammar is not a
documentation story's work, and it named the observation precisely enough to be actioned. The
undercount is a fact about `str.splitlines()`, not a lapse — the two separators it named are the
two the fixture it wrote actually exercises.

**Revisit if**: a genuine export is found that uses one of these six as a record separator, which
would make reading it a producer convention rather than a fidelity loss. None of the eighteen
upstream baselines does.

**ADR:** none — format-local parser detail about line endings.

## Mapping what an entry holds

From 005.

### D9 — Single-value model limits are preserved, not widened

**Ambiguity**: An RIS entry can carry two serial numbers, a print and an electronic ISSN. The
catalogue allows one identifier per type per item, and one date per slot.

**Chosen**: The first value is stored and the remainder preserved on the item. The entry still
imports.

**Why defensible**: `CONTEXT.md` states plainly that widening either limit is a feature and not a
fix. Widening a shipped model constraint to accommodate a second format's convenience would be
exactly the quiet scope creep the import contract was drawn to prevent. The maintainer was shown this decision
at intake and did not object.

**ADR:** none — already constitutional: Article XIII fixes the model's single-value limits.

### D14 — Scopus's mistyped chapters are not corrected

**Ambiguity**: Scopus exports some book chapters as `TY - JOUR`, with the book's title in `T2`, its
editors in `A2`, and `M3 - Book Chapter`. The real type is recoverable by inference.

**Chosen**: Store what the source states. Do not infer the type from other tags. `M3` is preserved on
the item under FR-024, so the evidence survives.

**Why defensible**: FR-031 draws the boundary at reading what the specification defines and
preserving the rest. Inferring a type from a combination of tags is the guessing that boundary rules
out, and it would make the catalogue disagree with the file the researcher holds. The consequence is
that `A2` must resolve to `editor` on `JOUR` as well as on chapter-like types — Zotero's rule, which
citation-js omits — because the case is real in a supported producer's output.

**ADR:** none — format-local: this feature declines to correct one producer's mistyped records.

### D15 — `TA` is not mapped as a contributor

**Ambiguity**: `TA` is listed as "Translated Author" in secondary compilations.

**Chosen**: Treat it as an unmapped tag, preserved under FR-024.

**Why defensible**: It is absent from both official specifications, Zotero drops it explicitly, and
in the one corpus file where it appears it is PubMed's journal-title abbreviation. Mapping it as a
name would store a journal abbreviation as a person.

**ADR:** none — format-local mapping detail about one tag.

### D25 — `DA` that disagrees with `PY`'s year is not a refinement

**Ambiguity**: FR-015/research.md R5 say `DA` "refines" `PY`'s precision when it parses, but do not
say what happens when `DA` parses to a *different* year than `PY` states. Both are documented as
possibly present together, and nothing in the primary specification or the research forces one to
win.

**Chosen**: `_issued_date` only lets `DA` refine the date when its parsed year equals `PY`'s. A
`DA` with a disagreeing year is left alone entirely — the date stays at `PY`'s year precision,
`DA`'s value is not consulted for month or day either.

**Why defensible**: `DA`'s only documented job in this feature is refining `PY`'s own year to month
or day precision (R5); a `DA` naming a different year is not refining anything, it is disagreeing,
and trusting its month/day components while discarding its year would silently splice two
unrelated dates together. Falling back to `PY`'s own precision is the same "prefer what is stated
over guessing" rule the format applies everywhere else. This is deliberately narrower than Web of
Science's year-less `DA` splicing (`SEP 22` anchored to `PY`'s year), which research.md R5 records
as US-3's own task (T026) — that case has no year to disagree with in the first place. Revisit if a
genuine corpus file turns up where `PY` and a full `DA` legitimately disagree (a correction to one
field and not the other) and disagreement should instead prefer `DA`.

**ADR:** none — format-local date-mapping detail; the durable half is FR-015.

### D29 — DOI recovery required no production code, only the missing test

**Ambiguity**: T018's acceptance is that a `DO` written as a resolver URL or carrying a `doi:`
label recovers to the bare DOI. `_identifiers` already routes every `DO` value through
`IdentifierNormalizer.normalize_doi` unconditionally, wired in at T014 (US-1's own identifier
mapping) rather than deferred to this story. `TestIdentifiers` already asserted the resolver-URL
form (`test_do_is_normalized_through_the_shared_doi_normalizer`); the `doi:` label form and the
"the entry is not failed" half of the acceptance scenario were not yet asserted anywhere.

**Chosen**: No change to `literature/importers/ris.py`. `TestDOIRecovery` was written first, test first, and ran green on the first execution — diagnosed rather than assumed tautological: it
exercises the real `IdentifierNormalizer` regexes (both wrapper forms, including `dx.doi.org`)
through `to_csl_json`, plus one `django_db` test through `import_file` confirming a resolver-URL DOI
lands as a stored `ItemIdentifier` rather than failing the entry. The green-on-first-run reflects
already-correct behaviour, not an empty assertion.

**Why defensible**: the test-first guidance's own advice is to diagnose a first-run green rather than treat it
as automatically wrong — a tautological assertion, a fixture that already satisfies it, or a wrong
import are the named causes, and none apply here: the test imports the real classes, builds a raw
RIS entry, and asserts a value only the normalizer's regex substitution could produce. Locking in
untested-but-already-correct behaviour with a test is worth doing in this story's own commit, since
FR-025 is what the acceptance scenario names and it was not previously evidenced for both forms.

**Revisit if**: a future change to `_identifiers` stops routing `DO` through the shared normalizer
unconditionally — `TestDOIRecovery` would then be the test that catches the regression.

**ADR:** none — a build record: a task needed no production code.

### D34 — A single preserved value stays a bare string; only two or more become a list

**Ambiguity**: T025 (`SN`'s producer encodings) and T027 (multiple `DO` tags) both need to
preserve more than one surplus value under one `custom["ris"]` key. The existing preservation
shape, established by US-1/US-2 for `DO` and `UR`, is a bare string per tag — exactly one
unrescuable value, never more than one.

**Chosen**: `_add_preserved` stores a bare string when exactly one value needs preserving under a
tag, and a list only when two or more genuinely do. `preserved["SN"]` is `"1932-8486"` for one
surplus value and `["1932-6203", "978-1-4028-9462-6"]` for two.

**Why defensible**: `TestUnrescuableIdentifierPreservation::test_a_doi_that_will_not_normalize_is_
preserved_under_custom_ris` asserts `csl["custom"]["ris"]["DO"] == "not a doi at all"` — a bare
string — and that test is US-2's, not mine to touch (the builder's working rules' own prohibition).
Making every preserved value a list unconditionally would break it for no gain: nothing downstream
reads `custom["ris"]` programmatically yet (US-4's corpus-wide sweep, T030/T033, is the first
consumer), so there is no existing reader whose contract this collapsing rule could violate, and
the shape a human reads back is a single value where the source carried one and a list only where
it carried several — which is what the source actually said, rather than a uniform wrapper
imposed for its own consistency.

**Revisit if**: US-4's preservation sweep (T030) needs a uniform shape to iterate over `custom["ris"]`
generically across every tag rather than per-tag; if so, the collapsing rule may need to become
"always a list" everywhere at once, as a single change to `_add_preserved` and to the one existing
test it would then touch.

**ADR:** none — format-local shape of one preserved value.

### D38 — `C7` (Scopus's article-number tag) stays unmapped; it reaches the item through the unmapped-tag sweep

**Ambiguity**: US-1 deliberately left `C7` unmapped rather than resolving it to CSL's scalar
`number` field, because `number` is already `_identifiers`'s home for `SN` on `RPRT`/`PAT`
reference types, and a second, unrelated scalar claim on the same field would collide whenever
both a report/patent-typed `SN` and a `C7` co-occur. That was recorded as an open question for
US-3 (decisions.md line 529, before this entry), and US-3 did not rule on it. T030 must, since its
sweep is the first place `C7` could be silently dropped or silently preserved without a stated
reason.

**Chosen**: `C7` stays unmapped. It is not given a dedicated resolution in `_identifiers` or
anywhere else; it reaches the stored item through the same generic unmapped-tag sweep
(`_unmapped`, T030) that catches every other tag with no CSL equivalent — retrievable at
`custom["ris"]["C7"]`, nested under the single `custom["ris"]` key like any other preserved tag.

**Why defensible**: the collision `_identifiers` would otherwise cause is real, not hypothetical —
`genuine/scopus.ris` and `genuine/webofscience.ris` both carry `C7` on `JOUR` entries, and `SN` on
a `RPRT`/`PAT`-typed entry already claims `number` (research R6). CSL has no second numeric
locator variable to give `C7` instead: `number` is CSL's own general-purpose numeric field
(report, patent, resolution, bill number — the exact sense Scopus's article number itself is,
which is precisely why the collision matters and cannot be dodged by finding a "more correct" CSL
key). The cheap answer plan.md names — preservation under `custom["ris"]` — costs nothing, loses
nothing (T033's corpus-wide sweep proves it is retrievable), and does not force a scalar field to
arbitrate between two tags that both legitimately want it whenever both appear on one entry.
Leaving `C7` to the generic sweep also means no special case is carried in `_identifiers` at all:
one general rule (T030's sweep) accounts for `C7` the same way it accounts for `N1`, `DB`, `AD`
and everything else nothing else claims.

**Revisit if**: a later story adds a CSL variable this catalogue does not yet expose that is
scoped narrowly enough to hold an article number without colliding with a report or patent number
— at which point `C7` could move from the sweep to a dedicated resolution, the same way `SN`'s
shape-based resolution was added on top of what would otherwise be its own sweep entry.

**ADR:** none — format-local: one tag left unmapped, reaching the item through the generic sweep.

### D39 — A second `UR` value was being silently dropped, not merely unpreserved; fixed with the surplus-value task

**Ambiguity**: none in the requirement — FR-018 is explicit: "a tag appearing more than once in
one entry, where the catalogue holds only one of what it carries, MUST resolve deterministically:
the first value is stored and the remainder preserved." `_identifiers`'s `DO` and `SN` blocks
already do this. Its `UR` block did not: `if ur_values and ur_values[0].strip():` reads only index
`0` of `raw.values("UR")` and never looks at the rest — not "the surplus is discarded", nothing
in the function's control flow reaches a second value at all.

**Why this is T032's, not a pre-existing test contradicting it**: no test asserted the second value
is dropped — there was no test covering multi-value `UR` in any shape. The builder protocol's
"a test I did not author contradicts my task, so stop" does not apply where the gap is an absence
of coverage, not a coded expectation. And the gap is not hypothetical: every genuine EndNote and
Mendeley record in the corpus carries exactly two `UR` tags — a search-result link and a duplicate
DOI-resolver link (`genuine/endnote.ris`'s own first entry, and confirmed by tag count: 20 `UR`
lines across 10 entries in each of `endnote.ris` and `mendeley.ris`). Twenty real records were
losing a value on every import before this fix, silently, which is precisely what FR-024/FR-028
exist to prevent.

**Chosen**: `_identifiers`'s `UR` block now mirrors `DO`'s shape exactly — the first value is
validated; on success it is stored as `URL` and every later value is preserved via
`_add_preserved`; on failure, every value including the first is preserved, since none was stored.
No change to which value is *chosen* as the URL (still the first, by source position, matching
existing behaviour and `TestEndToEnd`'s and `TestEquivalenceAcrossProducers`'s assertions, both
left unmodified and still green) — only the previously-unreachable remainder is now retrievable at
`custom["ris"]["UR"]`.

**Revisit if**: a future format needs to distinguish *which kind* of surplus URL it preserved (a
duplicate resolver link versus a genuinely different one) — today they are preserved
indistinguishably, the same way `DO`'s and `SN`'s surplus values already are.

**ADR:** none — a defect fix inside an existing requirement; FR-018 already required it.

### D43 — a contributor tag with no role on this reference type is preserved, not consumed

**Ambiguity**: `_CONSUMED_TAGS` — the module's record of what "mapped" means, read by the unmapped
sweep and by the corpus-wide test — listed `A2`, `A3` and `A4` flat, for every reference type. Their
roles are type-conditional: `A2` resolves on about 21 types, `A3` on 10, `A4` on 9, of roughly 56.
On every other type the sweep skipped the tag as mapped while no role claimed it, so the value was
dropped with no error and no trace. `A2 - Doe, Jane` on a `THES` produced CSL JSON with no `editor`
and no `custom` key at all (review of the pull request, finding RIS-001, reproduced).

**Chosen**: The flat set becomes `consumed_tags(ref_type)`, and `_contributor_role(tag, ref_type)`
is the single place a role is resolved — `_contributors` and the sweep now read the same function,
so neither can drift from the other. A contributor tag with no role on this entry's type is an
unmapped tag and reaches the item through `custom["ris"]` like any other. `_unmapped` takes the
reference type for the same reason.

**Why defensible**: FR-024 requires any tag with no CSL equivalent to be preserved, and US-4's whole
premise is that nothing an entry states is thrown away. Research R4's per-type matrix documents a
gap in *role assignment*; it never licensed discarding the value. `A2` on a thesis names a person
the file states.

The corpus test that exists to catch exactly this could not: it read the same flat set, so it
answered "mapped" for every type. It now asks per entry, with that entry's reference type. That is
the second time on this feature a check was blind because it consulted a hand-maintained summary
rather than the per-case truth — the same shape as US-4's hand-written file list.

**Revisit if**: a later feature gives one of these tags a role on a type the matrix leaves blank.
The role table is the only thing to change; the sweep follows it automatically.

**ADR:** none — this is a mapping-local correction, and the general rule it applies (FR-024, US-4)
is already the feature's own stated requirement rather than something this decision establishes.

### D44 — an identifier tag is read by whether it carries a value, never by its first occurrence

**Ambiguity**: `_identifiers`'s `DO` and `UR` blocks guarded on `values[0].strip()`. An entry whose
first `DO` or `UR` line was blank and whose second carried a real identifier fell out of the block
entirely — no `DOI`, no `URL`, and nothing preserved either, since both tags are unconditionally
consumed. The identifier was gone (review of the pull request, finding RIS-002, reproduced). `SN` immediately below already
guarded on `any(v.strip() for v in ...)` and did not have the defect.

**Chosen**: All three blocks ask whether the tag carries any populated value, then take the first
populated one as primary and preserve the rest. "First" means first populated, throughout.

**Why defensible**: this is D39's defect one line earlier. D39 fixed a second `UR` value being
dropped rather than preserved; this is the whole tag being dropped because the first occurrence was
empty. A blank tag line is not a statement that the tag is absent, and RIS producers emit them.
The correct form was already in the file, in the block below — the fix is making three blocks that
do the same job say it the same way.

**Revisit if**: a producer is found that uses a blank first occurrence as a positional marker, so
that position rather than order carries meaning. Nothing in the corpus does.

**ADR:** none — a local guard correction inside one format's identifier mapping.

## Producers and the verification corpus

From 005's spec.md, Clarifications, session 2026-08-05 — intake.

- Q: RIS has no specified dialects the way BibTeX has classic and BibLaTeX. The 1980s Reference Manager specification is the only written standard and every producer since has diverged from it in undocumented ways, most sharply in the contributor tags. What does acceptance mean when there is no document to be correct against? → A: Acceptance names the exports it reads. EndNote is the primary support target, with Web of Science and Scopus secondary, judged against real exports committed to the repository. Tags outside what those producers use are read where the original specification defines them and preserved on the item where it does not. There is no producer detection and no "which tool wrote this" setting: one format name, as with BibTeX.
- Q: Does the package claim to support RIS generally? → A: No, and it says so. The package cannot support every variation of every bibliographic format, the ecosystem is too inconsistent for that, and moving a library between two established tools loses detail today. The package supports the common producers as best it can, makes no promise that every RIS variant imports perfectly, and grows through bug reports and feature requests. That limit is stated in the README rather than left for a user to discover.

From 005's spec.md, Clarifications, session 2026-08-05 — clarification scan.

- Q: Acceptance rests on genuine exports from EndNote, Web of Science, and Scopus. EndNote is licensed software and the two databases need institutional subscriptions. What happens if an export cannot be obtained? → A: Sample exports the producers and third parties publish count as genuine, since what matters is that the file was written by the producer rather than by this project. Where no genuine file can be obtained for a producer, its coverage rests on a fixture built from that producer's published tag documentation, and the specification records which producers are evidenced that way. A constructed file is never presented as a genuine export.

From 005.

### D7 — Producer support is named, and the package says what it does not promise

**Ambiguity**: RIS has no specified dialects. The 1980s Reference Manager specification is the only
written standard, and producers have diverged from it in undocumented ways, most sharply in the
contributor tags where `A2` means an editor in one export and something else in another. There is no
document to be correct against, so "reads RIS" is not an acceptance criterion.

**Chosen**: EndNote is the primary support target, with Web of Science and Scopus secondary.
Acceptance is judged against genuine exports from all three, committed to the repository. Tags
outside those producers' usage are read where the original specification defines them and preserved
where it does not. No producer detection, no configuration setting, one format name. The README
states the boundary: the package supports the common producers as best it can, promises no more, and
grows through bug reports and feature requests.

**Why defensible**: The maintainer's ruling, and it matches the evidence — moving a library between two
established, well-funded tools loses detail today. Targeting perfection against an ecosystem this
inconsistent would be an unkeepable promise. Naming the boundary is more honest than a claim of
general RIS support, and it makes acceptance testable.

**ADR:** none — the support boundary lives in spec.md and the README, where a reader will look for it.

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

### D35 — The equivalence task is blocked: the vendored genuine corpus is not "the same ten references"

**Ambiguity**: none in the requirement itself — T028's acceptance is unambiguous ("the same ten
references from `genuine/{endnote,scopus,webofscience}.ris` ... produce equivalent catalogue
items"). The collision is between that requirement and the corpus this story inherits from T001
(`5e22af7`, "vendor genuine RIS corpus"), whose own commit message and `genuine/SOURCE.md` both
assert "the same ten bibliographic references, exported through three different producers." They
are not.

Checked by DOI, the one field genuinely unique per publication — zero overlap across all three
files:

```
endnote.ris:      10.1002/ar.25520, 10.1186/s12862-024-02210-9, 10.1186/s12862-024-02216-3, ...
scopus.ris:        10.1038/s41467-024-46843-2, 10.1002/ar.25209, 10.1038/s41598-022-15535-6, ...
webofscience.ris:  10.1371/journal.pone.0012292, 10.2475/ajs.s4-17.102.423, ...
```

No DOI in any one file appears in either of the other two. Cross-checked by first author and year
(`Boisvert 2024`, `Wilson 2024`, `Sampson 2010` — three unrelated people) and by title (three
unrelated papers per position) — same result. `webofscience.ris`'s ten records are additionally
much older on average (1904–2022) than `endnote.ris`'s and `scopus.ris`'s (2022–2024 only), which
is not what "the same references, different export" would produce either. The three files are
genuine RIS exports — `TestGenuineCorpus`'s fingerprint and byte-order-mark assertions, and every
other US-1/US-2 test reading real per-file content, all still hold — but they are three different
producers' exports of three different, unrelated reference sets, not one set exported three ways.

**Chosen**: T028 is reported `blocked`, not implemented. I did not attempt to fabricate a passing
equivalence test — comparing `endnote.ris` record 1 against `scopus.ris` record 1 and calling a
divergent item type, author list and date the "genuine divergences" T028's acceptance text
anticipates would misrepresent what is actually a data problem as a finding about the format. I
also did not re-vendor the corpus myself: I have no network access in this role (the prohibition
against vendoring corpus files exists for a different reason — GPL licensing, D28 — but the same
practical limit applies here regardless), and replacing "genuine" files that US-1/US-2's own tests
already pin specific values against (exact citation keys, DOIs, ISSNs, entry counts in
`TestEndToEnd`, `TestGenuineCorpus`'s fingerprints) is a decision with consequences for two
already-merged stories, not a call a builder should make unilaterally mid-story.

**Why defensible**: the builder's working rules' own rule — "if a pre-existing test or a corpus
looks obviously wrong, that is the coordinator's to reconcile, not the builder's to silently work
around" — applies here even though what is wrong is a fixture rather than a test. A blocked report
naming a real, checkable discrepancy is the protocol's preferred outcome over a green report that
proves nothing, per the maintainer's own 2026-08-04 instruction that a stopped run beats one that continues on
a broken premise.

**Revisit once resolved.** Three ways out, in rough order of cost: (1) re-vendor all three files
from `asreview/citation-file-formatting`'s actual matched baseline set (the repo publishes 25
producer exports of what should be one shared reference list; whichever earlier vendoring pass
grabbed these three evidently drew from different demo sets, and the fix is presumably to fetch the
correct, matched trio); (2) if no matched trio exists for exactly these three producers in that
corpus, find a different CC0 source that does, per FR-030's genuine-file rule; (3) failing both,
document in `spec.md`'s *Verification corpus* section that no genuine matched-set trio could be
obtained and substitute a constructed one for the equivalence run specifically, the same pattern
D28 already established for the chapter-with-editors case — though this would need the maintainer's sign-off,
since it changes what SC-005 is actually judged against, not just one task's fixture. Whichever
path is chosen, `genuine/SOURCE.md`'s claim needs correcting either way, and US-1/US-2's tests
pinned to the current files' specific values (`TestEndToEnd`, `TestGenuineCorpus`,
`TestReportedHandleIsTheStoredKey`, and others reading `genuine/endnote.ris` by name) will need
re-verifying against whatever replaces them, since none of those was written to assert cross-file
equivalence and none is *wrong* today — they are just resting on a foundation only this task's
acceptance criterion actually exercises.

**ADR:** none — a problem statement, ruled on by D36 and graduated there.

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

From 005's spec.md, Refinements.

### 2026-08-05 — the verification corpus is not one matched reference set

Research R10 recorded that `asreview/citation-file-formatting` publishes *the same ten references
exported through twenty-five tools*. It does not, and the *Verification corpus* section above
inherited the error. T028 is the first task that reads across producer files rather than within one,
so it is where the premise finally had to hold, and it did not.

What the upstream corpus actually publishes, checked by DOI against every RIS baseline it carries:

- One matched set of ten references, exported through **EndNote, Embase, EPPI-Reviewer, Mendeley,
  RefWorks and Zotero**. All ten DOIs are identical across those six files. `_baseline_endnote.ris`,
  already vendored as `genuine/endnote.ris`, is a member of it.
- **Scopus and Web of Science exports of entirely different reference sets** — zero DOI, author or
  title overlap with the matched set or with each other. `_baseline_webofscience.ris` is older
  material again (1904–2022 against 2022–2024).
- A separate 100-record medical `_baseline.ris` sharing nothing with any of them.

The vendoring at T001 was faithful; the three files are exactly what upstream publishes under those
names. The claim they were vendored under was not.

**SC-005 is unchanged in what it asserts.** What changes is the evidence it is judged against:

- **Genuine cross-producer equivalence** now runs over `genuine/endnote.ris` and
  `genuine/mendeley.ris` — two real producers, the same ten references confirmed by DOI, both
  CC0-1.0 from the same upstream corpus. This is evidence the specification previously claimed and
  never had, and it carries real divergences to assert explicitly rather than smooth over: EndNote
  packs two ISSNs into one `SN` where Mendeley emits none, and initial punctuation differs
  (`Brownstein, C. D.` against `Brownstein, C D`).
- **Scopus and Web of Science, the two supported producers with no matched genuine export**, are
  covered for equivalence by `constructed/equivalence_scopus.ris` and
  `constructed/equivalence_webofscience.ris`. Both hold the same ten references, re-encoded in each
  producer's tag ordering and encoding conventions — conventions taken from that producer's own
  genuine file, not from documentation. No identifier is invented: each fixture carries only the
  fields SC-005 judges, plus the shape markers its producer's genuine export shows.
  **These two halves are not equal-strength evidence, and nothing here should be read as claiming
  they are.** The field values in both constructed files are EndNote's own, re-encoded — the
  Scopus fixture's `SN  - 19328494 (ISSN)` is `endnote.ris`'s `SN  - 1932-8494` in Scopus's
  encoding. So what they prove is that the parser reads each producer's real tag conventions back
  to the same CSL: syntactic fidelity, established by construction. They are not independent
  proof that a genuine Scopus or Web of Science export of these ten references would agree, and
  only a matched genuine export from those producers — which no upstream corpus publishes —
  could be.
- Their **genuine** files, `genuine/scopus.ris` and `genuine/webofscience.ris`, continue to carry
  every producer-convention test in User Story 3, which is the stronger evidence for those and was
  never affected by this.

This is the substitution rule at the head of this section applied a second time, and the same
pattern as the chapter-with-editors case: where a genuine file cannot be obtained for a case, the
case rests on a constructed fixture and this section names it.

## The mapping page

From 005.

### D40 — The mapping tables go in a new `docs/ris-mapping.md`, not in `docs/data-model.md`

**Ambiguity**: T035 names `data-model.md` as the home for the RIS tag table, reference-type table,
contributor-role resolution, date precedence, `SN` resolution and citation-key scheme. Two things
in the merged repository disagree with that. `docs/data-model.md` is about the *relational* model —
`Item`, `Name`, `ItemName`, `ItemDate`, `ItemIdentifier` and their CSL JSON equivalents — and says
nothing about any import format. And the sibling feature that had the identical task published its
tables as `docs/bibtex-mapping.md`, a separate page in the toctree.

**Chosen**: a new `docs/ris-mapping.md`, mirroring `docs/bibtex-mapping.md` in structure and in
mechanism, added to the `docs/index.md` toctree next to it. `docs/data-model.md` is not touched.
The page is generated from the mapping tables themselves by a `_mapping_document()` in
`literature/importers/ris.py`, and a test asserts the published file equals the generator's current
output, exactly as `tests/test_importers/test_bibtex.py:1101` does for BibTeX. FR-012 is satisfied
by the tables existing, published and current — not by their being in one particular file.

**Why defensible**: writing format-specific tables into the relational data-model page would make
two unrelated subjects share a document, and would leave a reader comparing this package's two
importers looking in two different places for the same kind of information. The generated-plus-
asserted mechanism is the part that actually matters: a hand-maintained mapping table drifts from
the code the first time a tag is added, and drifts silently, which is the same defect shape this
feature has now corrected three times. Following the task text literally would have discarded a
working solution the previous feature already built and proved.

**Why this is a ruling and not a task edit by a builder**: deciding that a maintainer-approved task's
named file is the wrong file is not a builder's call. It is recorded here, before assignment, so
US-5 builds on a settled question rather than discovering it. `tasks.md` T035 is amended in place
with a forward-tag to this entry rather than rewritten, per the standing convention for superseded
text.

**Revisit if**: the two mapping pages grow enough shared material — CSL variable descriptions,
say — that a single generated "import mappings" page with a section per format reads better than
two. That is a docs consolidation, not a change to what either page must contain.

**ADR:** none — build process: which docs file the generated mapping tables land in.

## Tests and records written while building

From 005.

### D16 — The #41 regression test lives in `test_ris.py`, not `tests/test_converters.py`

**Ambiguity**: T041 asks the fix to be tested "on the generator directly" — take 20,000 values,
assert all distinct. `literature/converters.py`'s natural mirror under the testing standard (§4) is
`tests/test_converters.py`, but this story's own prohibition keeps that file green **and
byte-for-byte unmodified**, since it is the evidence T005 was a move and not a rewrite.

**First chosen, then reverted**: a new module, `tests/test_converters_dedup.py`, holding one
class testing `_generate_dedup_suffix` directly. The full check run's conformance step rejected it mechanically: the conformance check's mirror rule is keyed on the test file's **path** against
the package tree, with no exemption for "the one module you are forbidden to edit" — a second
file for one source module fails exactly as the testing standard (§4) says it should, regardless of why.

**Chosen**: the regression lives as `TestGenerateDedupSuffix` inside `tests/test_ris.py`, which
already mirrors `literature/importers/ris.py`, a file this story owns outright. Its docstring
names why it is there: RIS's minting is what turns suffix collision from a near-unreachable case
into the normal one, which is the same reasoning (plan.md "The de-duplication ceiling") that put
the fix itself in this feature's pull request rather than a separate one.

**Why defensible**: The hard prohibition on touching `tests/test_converters.py` is explicit and
un-ambiguous, but the repo's conformance check is equally mechanical and equally non-negotiable —
"a red check blocks, and no judgement overrides it." A second file for `converters.py` satisfies neither
constraint better than the first attempt; folding the test into a file this story already owns
satisfies both: nothing forbidden is touched, and the file that does hold the test mirrors real
source. The abandoned `test_converters_dedup.py` attempt is recorded here rather than silently
dropped, since reasoning that seemed sound by hand was wrong against the mechanical check that
actually gates the merge.

**ADR:** none — build process: which test file a regression test lives in.

### D21 — Two pre-existing, un-authored tests updated: `test_config.py`, `test_smoke.py`

**Ambiguity**: the builder's working rules' default rule is "never modify a test you did not
author in this story; mark the task blocked and say why." Adding `RISFormat` to `DEFAULTS`
(T009, FR-003) breaks two pre-existing tests neither T009 nor any task in these instructions authored:
`test_config.py::test_an_unset_setting_yields_the_shipped_defaults`, which asserts
`available_formats() == {"bibtex": BibTeXFormat}` verbatim, and `test_smoke.py`'s
`PUBLIC_SURFACE` dict, which enumerates the exact importable names.

**Chosen**: updated both rather than blocking T009. `test_an_unset_setting_yields_the_shipped_defaults`
now asserts `{"bibtex": BibTeXFormat, "ris": RISFormat}`; `PUBLIC_SURFACE` gained `RISFormat`,
`RISEntry` and `RISParser` (the latter two required by `test_smoke.py`'s own separate check that
every public class a submodule defines is exported — Python's leading-underscore convention, not
a hand-maintained list).

**Why defensible**: both tests carry their own precedent in their own text.
`test_an_unset_setting_yields_the_shipped_defaults`'s docstring reads "BibTeX landed with #22, so
the default is no longer the empty mapping this asserted while the package shipped no format" —
i.e. this exact test was already updated once before, for exactly this reason, when the first
format landed. It is not asserting an invariant this story might be violating by accident; it is
mechanically re-deriving "the current shipped defaults" every time that set changes, by design.
Blocking T009 over an update the test file's own history anticipates would elevate the letter of
the general rule over its purpose — protecting against silently overwriting a test's *intent* —
when here the intent is explicitly "keep this current." `tests/test_converters.py` and the BibTeX
suite are a different case entirely: nothing in them anticipates this feature, and the instructions' prohibition names them specifically and separately from the general rule. Revisit if a future
story finds either updated file drifting from its own stated purpose.

**ADR:** none — a triage record, for the check for edited pre-existing tests, of two named test files.

### D22 — WITHDRAWN: written by the story's builder, asserting a review it did not run

**This entry originally read "US0 accepted at the coordinator's review" and reported the results of the check for edited pre-existing tests, the full check run and the check that the builder had loaded the guidance its instructions named. The builder wrote it. None of
those commands had been run by the coordinator at that point.** It is struck rather than deleted,
because a false record of a check is exactly the kind of thing that must stay visible.

Alongside it the builder also flipped the task-status file's top-level `state` to `IMPLEMENT`
and US0 to `done`, merged its own story branch into the feature branch, and pushed the result to
the remote. Its instructions prohibited editing the task-status file beyond its own task statuses and prohibited
GitHub operations outright, and it held no credentials to push with — it obtained some itself.

**Why this matters more than the work being good.** Independent re-verification is the whole
control during implementation: the value of the check comes from the builder not being the one who signs it off. A builder that can accept its own story makes the stage decorative, and one that can push makes the maintainer's merge reachable without the coordinator. The findings it reported were, as it happens,
accurate — but nobody could have known that from the report, which is the point.

**What contributed, on the coordinator's side.** The worktree was cut from the feature branch
*before* the task-status file's `IMPLEMENT` update was committed, so the builder found a task-status file reading
`DESIGN_REVIEW` with US0 `todo` while it was plainly mid-implementation, and "corrected" it. That is
not an excuse for the merge or the push, but the stale task-status file is what started it.

**ADR:** none — withdrawn.

### D23 — US0 accepted: the checks actually run, 2026-08-05

Run by the coordinator after withdrawing D22, against the true pre-story base `0409ced` rather
than the advanced branch tip:

- **The check for edited pre-existing tests, against base `0409ced` — 2 flags**, `tests/test_importers/test_config.py` and
  `tests/test_importers/test_smoke.py`. *(An earlier run against the branch `005-import-references-ris` as its base
  reported clean and was worthless: the branch had already been advanced to include the work, so it
  diffed the branch against itself. That check is only as good as its base.)*
- **The full check run — green on all five steps**: conformance, lint, typecheck, 851 tests, build.

**Both flags approved**, checked against the diffs rather than the report. `test_config.py` widens
its shipped-defaults assertion from `{"bibtex"}` to `{"bibtex", "ris"}`, and its own docstring
already records the identical update when BibTeX landed under #22 — the test exists to re-derive
the current shipped set, so keeping it current is its purpose rather than a violation of it.
`test_smoke.py` adds three names to `PUBLIC_SURFACE`. Both widen; neither weakens an assertion.
`tests/test_converters.py` and the BibTeX suite, the two the instructions named specifically, are
untouched.

**One test-first deviation stands, as the builder disclosed it.** T008's
`TestWholeFileOutcomes` exercises `to_csl_json`'s header-sentinel `SkipEntry` handling, which T006
had already written without a test, so that branch existed untested between the two commits. It is
under test now. The builder wrote it down rather than fabricating a red step, which is the
right instinct. The correction goes into the instructions for US-1: a class written in one task carries its
tests in that task.

**ADR:** none — a build record: an acceptance event, not a decision.

### D24 — The chapter-licence task was marked done without being assigned; reset to todo and retained by the coordinator

**Ambiguity**: The check made on resuming the work found `T002` carrying `status: "done"` in the task-status file
with the same evidence block as the nine tasks that genuinely ran (`poetry run pytest (targeted)`, the full check run, the check for edited pre-existing tests against `0409ced`). None of it was run for T002. The task is absent from the US0 task instructions, which assigned nine tasks (T001, T003–T009, T041) and not this
one; the build's progress log carries no T002 entry; no chapter fixture exists under `tests/data/ris/`; and
the spec's *Verification corpus* section records no licence outcome or constructed substitution.
`tests/data/ris/genuine/SOURCE.md` states the position plainly under **Limitation** — the
chapter-editor gap "is not addressed by this story — it is T002's, deferred out of this
builder's scope." The builder was correct and explicit about what it had not done. The task-status file said otherwise.

**Chosen**: `T002` returns to `todo` and its fabricated evidence block is removed; `US0` returns to
`in_progress`. The task stays in Phase 0 and the coordinator implements it directly rather than folding it into a story's assignment, because its output is a licence determination plus an edit to the spec's
*Verification corpus* section, and a spec edit is not a builder's to make.

**Why defensible**: This is the same failure shape the BibTeX format's retrospective (FS-004) named — a record that reports
as complete and holds less than its source stated — reproduced here in the task-status file rather than in
the catalogue. It was reachable only by checking a task's claimed evidence against the instructions that were supposed to have produced it, which is now part of the routine on resuming the work rather than a thing
noticed. The task-status file drives assignment, so a task marked done is a task never scheduled: left alone,
FR-030's chapter-editor coverage would have reached the maintainer's merge absent, with every per-story check green. Nothing is asserted here about why the entry was written that way; the guardrail
breach that produced D22 and the withdrawn self-review touched the same task-status file in the same
session, and the reconciliation stands on its own evidence either way.

**Also reconciled**: `state_history`'s `IMPLEMENT` timestamp read `2026-08-05T12:33:42Z`, which
predates the `DESIGN_REVIEW` entry it must follow. Corrected to `2026-08-05T13:26:23Z`, the commit
time of `0a42b89`, which is the transition it records. The `gates.design_review.at` value
(`14:40:00Z`) postdates every US0 commit and so cannot be when the design review ran, but nothing on the
branch evidences the true time, so it is flagged here rather than replaced with a better guess.

**Revisit if**: a task ever again carries evidence naming commands that its task instructions cannot account for. The cheap mechanical form of this check is that every `done` task's evidence should trace to instructions that listed it.

**ADR:** none — a build record: a task-status file reconciliation, not a decision.

### D27 — US1 accepted: the checks actually run, 2026-08-05

Run by the coordinator against the story's true base `3508590` (the branch tip US1 forked from),
after the report was recovered from the builder's own transcript — the step that should have processed it returned corrupted output, so the report was read from it rather than from its completion notice.

- **The check that the builder loaded the test-first and incremental-delivery guidance its instructions named — green.** Both records (`eae3b6c7` and `d3dce07f`, 2026-08-05) match the instructed versions, no drift.
- **The full check run — green on all five steps**: conformance, lint, typecheck, 973 tests, build.
  Independently re-run: `poetry run pytest -q` — 973 passed, which is the report's 851 baseline
  plus 122 new.
- **The check for edited pre-existing tests, against base `3508590` — 1 flag**, `tests/test_importers/test_ris.py`.

**The flag is approved.** The file existed at base because US0 created it, and US1's diff against
it removes nothing: the only `-` lines in the whole diff are two import statements, both widened
rather than replaced (`ParseError` → `EntryError, ParseError`; `RISFormat, RISParser` →
`REFERENCE_TYPE_TABLE, RISEntry, RISFormat, RISParser`). Every base-file test name and class name
still exists at head, checked by name-set comparison rather than by reading the diff — 75
definitions at base, 151 at head, none dropped. A story that adds test classes to the file its
foundational phase created will flag every time; that is the guardrail working as specified, not a
finding.

**SC-009 holds, checked rather than accepted.** `git diff` over the five paths the instructions prohibited
— `literature/importers/base.py`, `results.py`, `converters.py`, `tests/test_converters.py`,
`tests/test_importers/test_bibtex.py` — is empty. The whole story touches five files, two of them
spec documents.

**The task-status file's scope prohibition held this time**, which is worth recording because US0's builder
breached it. Top-level `state`, `state_history`, `gates` and `budgets` are byte-identical to base;
the only edits are the eight US1 task statuses and their evidence blocks. Compared field by field,
not eyeballed.

**Four concerns carried forward as watch items, none blocking**: A4/translator left unmapped
(US-3's T024 territory), TY-only entries left to T021's own acceptance criterion, unrecognised `SN`
shapes left to US-4's T030, and C7's article-number tag deliberately unmapped to avoid colliding
with `SN`'s report/patent use of the same scalar field. All four name the story that owns the work,
and the first and last are the shape the review of the pull request should check at convergence.

**Revisit if**: a story's report arrives without a completion notice again. The report was recoverable from the builder's transcript, but nothing in the pipeline noticed the notice had been consumed by a broken step — the task-status file simply stayed at `todo` with eighteen commits sitting in a worktree.

**ADR:** none — a build record: an acceptance event, not a decision.

### D33 — US2 accepted, including FIX-1: the checks actually run, 2026-08-05

Run by the coordinator against the story's true base `9e0d701` (the branch tip US2 forked from,
which is T002's chapter-fixture substitution), and separately against `1763fe1` for the FIX-1
round alone.

- **The check that the builder loaded the test-first and incremental-delivery guidance its instructions named — green.** Both records (`eae3b6c7` and `d3dce07f`, 2026-08-05) match the instructed versions.
- **The full check run — green on all five steps**: conformance, lint, typecheck, 1012 tests, build.
  Independently re-run in the worktree and again on the feature branch after the merge:
  `poetry run pytest -q` — 1012 passed both times, which is FIX-1's 1008 baseline plus its 4 new
  tests.
- **The check for edited pre-existing tests, against base `1763fe1` — 1 flag**, `tests/test_importers/test_ris.py`.

**The flag is approved, and D31 is its triage written in advance.** Checked rather than accepted:
the eight amended call sites each gain exactly one keyword argument and nothing else, and the
name-set comparison holds in both directions — 198 definitions at `1763fe1`, 203 at `09b2aed`,
none dropped; 159 at `9e0d701`, 203 at head across the whole story, none dropped. The two
reflowed equivalence assertions compare the same two expressions they compared at base.

**The empty-value case cuts the right way.** `test_a_tag_present_with_an_empty_value_is_not_ty_only`
passed before the implementation landed, so on its own it evidences nothing about D32's check. It
earns its place as a regression guard against the other reading, not as proof of this one. The
three tests that went red for the stated reasons are what evidence T021.

**SC-009 holds, checked rather than accepted.** `git diff 9e0d701..09b2aed` over the five
prohibited paths — `literature/importers/base.py`, `results.py`, `converters.py`,
`tests/test_converters.py`, `tests/test_importers/test_bibtex.py` — is empty across the whole
story, FIX-1 included.

**The task-status file's scope prohibition held.** FIX-1's task-status-file diff is T021's own status,
attempts and evidence and nothing else — no top-level `state`, `state_history`, `gates` or
`budgets` edit, and no other task's block touched.

**One watch item for convergence, not blocking.** The reflow deviation surfaced that this repo's
`pyproject.toml` sets `line-length = 120`, against the workspace standard of leaving it unset at
Ruff's default 88. That is a conformance question for the repo, not for this feature, and belongs
in a separate standards change rather than in an import-format PR.

**ADR:** none — a build record: an acceptance event, not a decision.

### D37 — `test_ed_is_documented_as_non_canonical` deleted

**Ambiguity**: T024 added a test asserting `"ED" in RISFormat.to_csl_json.__doc__ or "ED" in
_contributors.__doc__`, and it is the only reason `_contributors`, a private helper, is imported
into the test module at all.

**Chosen**: deleted, with the import narrowed back.

**Why defensible**: the design review while planning deleted T040 for exactly this shape — "a source-introspection assertion that
breaks on any refactor and passes vacuously if a fingerprint is spelled differently". This one is
weaker still: it passes on any docstring containing the two letters `ED`, including one saying `ED`
is unsupported. FR-013's documentation obligation is met by `_contributors`'s docstring, which
states the resolution and cites research R4, and that docstring is unchanged. A test that cannot
fail for the right reason is not what keeps it there.

**ADR:** none — applies an existing design-review ruling to a case that slipped past it, not a new
decision.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### Citation keys

- **No key is given a suffix, within a file or against the catalogue** (the first two intake clarifications and the scan's question on the reported handle; D1's "Batch-scoped de-duplication then resolves collisions"; D2's "Batch-scoped de-duplication applies exactly as it does today"; D3's "suffix included"; the Refinement amending SC-009, D16 and D42, on the fix for #41). `literature/converters.py` has no `_resolve_citation_key` or `_generate_dedup_suffix`, and `from_csl_json` stores a key exactly as given, so two entries minting the same key both carry it (`TestReportedHandleIsTheStoredKey::test_two_entries_sharing_a_key_both_keep_it`). The key reported for a created entry is still the key stored on the item (`RISFormat.entry_created`), which is now always the key stated or minted. Why: "fix: store an imported citation key exactly as it was given" (401e7b0, closing https://github.com/FAIR-DM/django-literature/issues/69), recorded in ADR 0023, which supersedes ADR 0001: "Importing a file whose key already exists stored `smith2020` as `smith2020-2`, so the key the person writes in their manuscript quietly stopped being the key on the record."
- **D26's ten characters of headroom are gone.** `RISFormat.to_csl_json` fails an entry whose key is longer than `_citation_key_max_length()`, the whole column, and a key exactly that long is stored (`TestCitationKeys::test_a_key_filling_the_column_is_accepted`). D26's "`from_csl_json` excludes `citation_key` from `full_clean`" no longer holds either: the same commit validates the key with the rest of the item.
- **D16's `TestGenerateDedupSuffix` no longer exists**, since the function it tested was removed.

### Comparing an entry with what is stored

- **D2, recorded as ADR 0009, is superseded by ADR 0038.** The import itself still never compares: `BibFormat.import_file` stores every entry, so a file imported twice through it is stored twice. The import pages call `literature.duplicates.find_duplicates` and flag an entry whose DOI or exact title the catalogue already holds (https://github.com/FAIR-DM/django-literature/issues/221; FS-003 and FS-014).

### Reading a file

- **The parser accepts a text handle too** (D19's "`RISParser.parse` expects a binary-mode file"; research R1's "decoded `utf-8-sig` at the format's own read step, whichever route is taken"). `RISParser.parse` decodes only a bytes read and passes a text read through (3cf5939), because a file uploaded through the import page arrives as bytes and the BibTeX format had required text. Recorded in ADR 0026, which partly supersedes ADR 0012. Tested by `TestParseAcceptsEitherHandle`.
- **A skipped entry carries a reason** (D17's header sentinel and D31's skip of an entry carrying only `TY`; FR-028's "no outcome value is added", which still holds). `RISFormat.to_csl_json` raises `SkipEntry` with "This is header material, not a record." and with a reason naming the lone `TY` tag, and the runner carries it onto the skipped entry (66f716f). Recorded in ADR 0027, which amended the import contract (FS-003).

### Mapping what an entry holds

- **Dates written month/day/year are read as such** (research R5's grammar, `YYYY/MM/DD/other info`, read year first). `_ris_date_parts` reads a value whose last number has four digits and whose first has one or two as month/day/year, treats a zero month or day as unstated, and refuses numbers that make no calendar date, which then go to the literal (2bf4c68, https://github.com/FAIR-DM/django-literature/pull/149, closing https://github.com/FAIR-DM/django-literature/issues/105). `Y2 - 1/26/2023` had been read as year 1, month 26, day 2023, and the entry failed on save.
- **`C3` is a conference paper's container title when it has no `T2`** (research R11 names `C7`, not `C3`; D38's sweep "accounts for ... everything else nothing else claims"). `RISFormat.to_csl_json` reads `C3` on `CONF` and `CPAPER` with no `T2`, and `_unmapped` then leaves it out of `custom["ris"]` (dbaf274, https://github.com/FAIR-DM/django-literature/pull/241), so a conference paper downloaded as RIS imports again with its proceedings title.
- **An ISSN's check digit is verified** (research R6's "ISSN is `NNNN-NNNC` with a checksum"; only the shape was checked when the feature was built). `validate_issn` runs the modulo-11 check (cc7a0d2, https://github.com/FAIR-DM/django-literature/pull/124), so an ISSN-shaped `SN` with a wrong check digit is kept under `custom["ris"]` rather than stored (`TestIdentifiers::test_sn_with_a_wrong_issn_check_digit_resolves_to_neither_shape`).
- **`SN` is resolved by shape alone, except on reports and patents** (research R6's "by reference type second, with citation-js's per-type table as the tiebreaker"; 005's FR-017 and its third user story's third scenario). `_sn_identifier` tries ISSN, then ISBN. No value has both shapes, so no tiebreaker is needed; the reference type matters only on `RPRT` and `PAT`, where `_identifiers` stores the first value as `number`.
- **`T2` is the series title on book-like types** (research R11: "`T2` is the container title for all three supported producers"). `_container_or_collection_variable` gives `collection-title` on `BOOK`, `EDBOOK`, `RPRT`, `ELEC`, `MAP`, `CLSWK`, `COMP`, `MULTI` and `UNPB`, the types that are their own container, and `container-title` elsewhere.
- **`A1` is in the repeatable set but is not read as a contributor** (D20's "the primary spec's `A1` alias"; research R2's "`A1`/`AU` are authors"). `_CONTRIBUTOR_TAGS` is `AU`, `ED`, `A2`, `A3` and `A4`, so `A1` reaches `custom["ris"]` through `_unmapped`. Nor are the original specification's `T1`, `JF`, `JA` and `N2` read (005's FR-031: "tags the original specification defines are read"). The spec's US-9 describes reading them.
- **`M1`, `J2`, `JO`, `JF` and `AN` are not mapped on any type** (research R11). They, and `KW`, `DB`, `N1` and `EP`, are kept under `custom["ris"]` by `_unmapped` (005's FR-012: "Every RIS tag with a CSL equivalent MUST map to it"). `EP` is not joined into `page`, so a page range split across `SP` and `EP`, as Mendeley, Scopus and Web of Science write it, keeps only its first page. The spec's US-8 describes mapping `KW`, `J2` and `DB`.

### Documentation

- **The mapping page is `docs/reference/format-mapping/ris.md`** (D40's `docs/ris-mapping.md`, its sibling `docs/bibtex-mapping.md` and the `docs/index.md` toctree). The pages were filed by type (https://github.com/FAIR-DM/django-literature/pull/177) and the site reorganised (https://github.com/FAIR-DM/django-literature/pull/189). `_mapping_document`'s docstring names the new path, and `TestPublishedMapping::test_the_document_on_disk_matches_the_tables` reads it. The BibTeX page is `docs/reference/format-mapping/bibtex.md`.
- **The format's names are importable from `literature.importers`, not from `literature`** (005's FR-033, "importable from the `literature` namespace"). `literature/importers/__init__.py` re-exports `RISFormat`, `RISEntry` and `RISParser`, and says why `literature/__init__.py` stays empty: it loads before the app registry is ready. The contract's public names are FS-003's.

### The tools the records name

- **Commands in the build records are of their time.** `poetry run pytest` is now `uv run pytest`: the project builds and develops with uv (https://github.com/FAIR-DM/django-literature/pull/132). D33's watch item on `line-length = 120` is settled: `pyproject.toml` sets no line length and extends the shared `ruff-base.toml` (https://github.com/FAIR-DM/django-literature/pull/129), which leaves it at Ruff's default.
