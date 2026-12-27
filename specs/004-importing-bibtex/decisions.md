# FS-004 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/004-import-references-bibtex/decisions.md (all of it: the opening and D1 to D26, both versions of D18 included; D8, on the import contract's `label` annotation, and D10, on the contract's tests of the shipped formats, also bear on FS-003; D6 and D9, on the committed corpus and which of its files are genuine, also bear on FS-018's fixture rules)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/004-import-references-bibtex/spec.md (Clarifications, every question of the intake session and of the clarification scan, and the scan's opening line; Refinements, all three; the intake question on the import contract also bears on FS-003, and the scan's question on the corpus also bears on FS-018)

Each section below keeps its own D-number, and the FR-, SC- and US-numbers it cites belong to old specification 004 (importing references from BibTeX files), named in each section's "From 004." line. Where a section cites the import contract's numbers (its FR-024, "the contract's own clarification"), they are old specification 003's, now FS-003. "spec.md", "research.md", "plan.md", *Verification corpus*, "Refinements" and "edge case", where these sections mention them, are 004's own specification, research and plan and their sections: the research is in [research.md](research.md), the clarifications and refinements are here, and the plan and the task list were not carried over (git keeps them). A T-number names a task in 004's `tasks.md`, and "the foundational phase" the tasks that came before the first story. R5 and R6 are roadmap items (`docs/ROADMAP.md`): R6 was the web interface, which now exists, and importing through it is FS-014. `#21`, `#22` and `#23` are this repository's issues: the import contract, BibTeX import and RIS import. Articles are those of `CONSTITUTION.md`. Several sections record how the feature was built: a builder wrote each story from its own instructions, and a coordinator re-ran the automated checks on it (conformance, lint, type check, tests, build, and a check that flags any edit to a test that existed before the story) and ruled on what the builder reported. "Convergence" is the step where the separately built stories were brought together on one branch and checked as a whole; the independent review in D26 read that branch. The feature was built in August 2026, before later changes. Those sections are kept as they were; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 004.

Rationale too long to sit inline in `spec.md`, plus every point resolved without escalation.
Maintainer decisions are marked as such. Everything else was resolved from the intake discussion
and the governing documents, and is open to veto when the specification was approved.

From 004's spec.md, Clarifications, session 2026-08-04 — clarification scan, its opening line.

Resolved against the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

## The import contract, and what this format may change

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

## Who calls the format

From 004's spec.md, Clarifications, session 2026-08-04 — clarification scan.

- Q: The stories are written around a researcher who "runs an import", but this feature ships no interface, and the roadmap places the front end at R6. Who actually calls it? → A: A developer, or an administrator acting for the researcher, exactly as in the import contract's own stories. The researcher is who the feature is for and whose library and judgement decide whether it succeeded, but the caller is someone working in code until R6 exists. The stories name both rather than conflating them.

From 004.

### D5 — Who actually calls this

The stories were drafted around a researcher running an import, while the feature ships no
interface and the front end is roadmap item R6.

Resolved by naming the caller as a developer, or an administrator acting for the researcher, which
is what the import contract's own stories say throughout. The researcher stays in the stories as the
person the feature is for and whose library decides whether it succeeded. Conflating the two would
have made the acceptance scenarios read as though an interface were in scope.

## Recovering before refusing

From 004's spec.md, Clarifications, session 2026-08-04 — intake.

- Q: A record that is otherwise sound but carries one value the catalogue rejects, a DOI written as `https://doi.org/10.1234/abc` being the common case, fails entirely under the import contract's atomicity rule. Is that the intended behaviour for a real library? → A: No. Cleaning an entry before it is imported is the format's job, and this format recovers as much as it can before rejecting anything. A value whose intended meaning is recoverable is normalized, and a value that is genuinely unusable goes to preservation rather than costing the record. Rejection is the last resort, not the first response to a formatting difference.

From 004.

### D1 — Recovery is the format's job

**Maintainer decision.**

The import contract makes an entry atomic, and Article IX forbids storing an invalid known-type
identifier. Put together, a record carrying `doi = {https://doi.org/10.1234/abc}` fails outright
and stores nothing, even where every other field in it is sound. Publisher and database exports
write DOIs that way constantly, so the rule protecting data integrity was also the rule that would
cost a researcher a large part of their library on first contact with the package.

Resolved by cleaning an entry before the catalogue ever sees it. A value whose intended meaning can
be recovered is normalized on the way in, a value that cannot be recovered is preserved instead of
discarded, and an entry is refused only when nothing is left to build a record from. The maintainer
put it plainly: cleaning belongs to the format subclass, and rejection is a last resort.

What makes this consistent with both rules rather than an exception to either: the catalogue still
refuses invalid identifiers, because by the time it is asked there are none left to refuse.
Atomicity is untouched, because recovery happens before the entry is built rather than by relaxing
what a built entry may contain.

One consequence is worth stating plainly, because it looks like a defect from the outside. Failure
becomes rare for BibTeX. That is the intent. It is also why the preservation rule in D3 carries more
weight than it first appears: without it, "this entry did not fail" would be indistinguishable from
"this entry was quietly emptied".

### D13 — Where a value US2 cannot rescue is allowed to land

US2 is required to preserve a value it cannot normalize into something the catalogue accepts
(FR-019), and US4 owns preservation of unmapped fields generally (FR-022, FR-023). The two meet at
the same slot, CSL `custom`, which raised the question of whether US2 may write there at all before
US4 exists.

It may, for the narrow case only. A cleaned value that still fails validation is written under its
own source field name in `custom`, one field at a time, at the point the failure is detected. What
US2 must not do is build the general sweep — walking every field of an entry and preserving whatever
had nowhere else to go — because that is US4's mechanism and duplicating it would leave two
implementations of the same rule to reconcile at convergence.

The alternative, making US2 fail such an entry and letting US4 rescue it later, was rejected. It
would land a state where a messy export refuses entries it is supposed to accept, and the story
would be reported complete with its own acceptance criterion unmet.

Unparseable dates are not this case. `ItemDate` already carries `literal` and `raw` for a date that
cannot be structured (FR-020), so those go to the model's own fallback rather than to `custom`.

### D14 — Decoding a name runs after the wrapped-literal check, not before

Found while implementing T023. `_is_wrapped_literal` decides whether a name is an unsplit
institutional literal (`{World Wide Web Consortium}`) by looking for exactly one surviving brace
pair once the parser has stripped the field's own outer delimiter. `latex_to_unicode` strips every
brace in a string as part of decoding it (that is what removes capitalization-protecting braces,
FR-018). Running decode first would remove the very braces the literal check depends on, so a
brace-wrapped institutional name would silently fall through to `splitname` instead and come out
split into given/family parts that do not exist.

Resolved by keeping the order fixed: check for the wrapped-literal shape on the raw name first,
then decode — either the literal's inner text, or the whole name before `splitname` runs on it.
Both paths decode eventually, so FR-018 holds for institutional names too; only the sequencing
matters. Worth recording because the two operations look independent (one about brace *meaning*,
the other about brace *removal*) until you notice they share the same character.

### D15 — ISBN normalization has no fixture, so it mirrors the DOI shape it was asked to match

T023 asks for "per-field normalization for DOI and ISBN", but FR-017 only names DOI by case, and
the committed corpus carries no malformed-ISBN fixture — every ISBN in the corpus already validates
once hyphens are stripped, which `validate_isbn` already does on its own.

Resolved by giving ISBN the same shape of normalization as DOI, a label strip
(`isbn:`, `isbn-10:`, `isbn-13:`, case-insensitive) ahead of validation, on the reasoning that a
label pasted in front of an otherwise-valid identifier is the one malformation shape FR-017
demonstrates and ISBN is exactly as likely to carry as DOI. It is speculative in the absence of a
concrete case: revisit if a real ISBN fixture (an existing export, or one built once a malformation
is observed) turns out to need something this does not cover.

The validation this normalization feeds is not reimplemented here. `_clean_identifier` produces a
value; whether that value earns its top-level CSL key or goes to `custom` (D13) is decided by
`literature.validators.validate_identifier`, the same function `ItemIdentifier.clean()` and
`.save()` call on every other write path. Reusing it rather than checking the DOI/ISBN shape
independently in `bibtex.py` is what keeps "valid" meaning one thing.

### D16 — The ISBN normalizer had no test that could fail, so US2 verification added one

Found in verification, not by the story. Coverage read 96% on `bibtex.py` with `_normalize_isbn`
counted as covered, because every clean ISBN in the corpus passes through it. Covered is not
tested: no assertion ever asked it to strip anything, so deleting its body would have kept the
suite green. That is the shape D15 already flagged as speculative, one step worse — speculative
*and* unfalsifiable.

Resolved by pinning the behaviour on a constructed entry (`ISBN-13: 0-201-13447-0`) rather than a
new fixture, since a fixture would also enter the `TestCorpusRecovery` sweep and assert nothing
extra there. Confirmed the test is a real check by removing `isbn` from `_IDENTIFIER_NORMALIZERS`
and re-running: the labelled value fails validation and lands in `custom` instead of `ISBN`.
D15's revisit-if stands unchanged — this makes the current behaviour falsifiable, it does not make
it evidence-based.

### D23 — XML character escaping is resolved, by a rule narrow enough to leave prose alone

Raised at convergence (FR-031). The genuine Crossref export in the corpus writes `Knowledge
Discovery &amp; Data Mining` as a `booktitle` — its text passed through an XML pipeline upstream of
the `.bib` file — and it was stored with the entity intact.

Considered and rejected: `html.unescape`, the obvious answer. It resolves the roughly two thousand
HTML5 named references, and does so without requiring the closing semicolon, so `Rules &not to be
broken` becomes `Rules ¬o be broken` and `AT&T &amp` becomes `AT&T &`. Corrupting ordinary
bibliographic prose is a worse failure than leaving an entity unresolved, because the entity is at
least visibly wrong.

What landed recognises the five entities XML predefines and decimal or hexadecimal character
references, each requiring its semicolon, and nothing else. That is exactly what an XML pipeline
emits. Tests assert both directions: the escaping resolves, and four shapes that only look like
escaping are left untouched.

### D25 — A language is normalized to a tag, or preserved; never truncated and never a guess

Raised at convergence (FR-032). `Item.language` holds a BCP 47 tag in ten characters. BibLaTeX's
`langid` states a babel language name, `english` or `ngerman`, and classic `language` is written
both ways. Copying the name across would store a value the field does not hold, and a name longer
than ten characters would fail `full_clean` and take the whole entry with it — the outcome intake
ruled out.

`_LANGUAGE_TAGS` maps the babel and polyglossia names to tags, and a value already written as a tag
passes through. Anything else is left unconsumed, which under D22 preserves it. Only unambiguous
names are in the table: `english` says nothing about which English, so it is `en` rather than a
choice between `en-GB` and `en-US`, while `british` and `american` do say and map accordingly.

## Two dialects, one format

From 004's spec.md, Clarifications, session 2026-08-04 — intake.

- Q: "BibTeX" names two dialects in practice. Classic BibTeX is what publisher export links emit, and BibLaTeX is what current Zotero and JabRef emit by default, with different field names and entry types. Does this feature read both? → A: Both, unified under one format name. Someone importing does not know which dialect their reference manager wrote, and requiring them to find out is the adoption barrier this feature exists to remove. A BibLaTeX file read as classic BibTeX would produce entries with no journal and no date, reported as created and quietly wrong, which is worse than a refusal.

From 004.

### D2 — One format reads both dialects

**Maintainer decision.**

"BibTeX" names two things. Classic BibTeX is what publisher export links and Google Scholar emit.
BibLaTeX is what current Zotero and JabRef emit by default, sharing the file syntax but disagreeing
on field names and entry types. The issue did not distinguish them, and no sibling issue covers
BibLaTeX, so it was either inside this feature or nowhere.

Resolved as one format under one name, reading both. What decided it was the failure mode of the
alternative. A BibLaTeX file read by a classic-only reader does not error. It yields entries with no
container title and no date, reports every one of them as created, and leaves the researcher to find
the damage months later. Refusing the file outright would be better than that. Reading it properly
is better than either, and the cost is a larger field and type mapping, which is a table rather than
a design problem.

Two registered formats, `bibtex` and `biblatex`, was considered and rejected. It hands the
researcher a question they have no way to answer, since reference managers do not announce which
dialect they wrote, and the whole point of the feature is that an existing library imports in one
step.

### D17 — Where the dialects disagree, the BibLaTeX field wins

FR-024 requires the direction to be picked and documented, not discovered by whichever field a
parser happens to process last. Two shapes carry the same information twice: BibLaTeX's `date`
against classic `year`/`month`, and BibLaTeX's `journaltitle` against classic `journal`.

Resolved as BibLaTeX wins both times, on two grounds rather than one. First, expressiveness:
`date` can state a precision — a full day — that a bare `year`/`month` pair has no field for at
all, so where they disagree, `date` is not just different but more informative; preferring the
field that can say more is preferring the field more likely to be current. Second, BibLaTeX's own
documentation treats `journal`, `year` and `month` as legacy fields it accepts for backward
compatibility, mapped internally onto their BibLaTeX equivalents rather than standing as equals to
them — so a file carrying both is a file where the newer field is the one the dialect itself
considers authoritative, not a file where the two conventions were both freshly and equally
intended.

The alternative, classic-wins, was considered and rejected for the same reason the maintainer
rejected two registered formats in D2: it would resolve a conflict by trusting the older
convention over the one the exporting tool most likely wrote last, which is backwards from what a
researcher migrating between reference managers would expect.

Two mechanisms carry the rule, one per shape. `_issued_date` checks `date` before it looks at
`year` at all — a `date` field decides the result on its own once it is present, whether or not it
parses, so it is never combined with a disagreeing `year`/`month` (`literature/importers/bibtex.py`).
`to_csl_json`'s field loop runs `FIELD_TABLE` twice, once per dialect, classic first — so where two
keys target the same CSL variable, the BibLaTeX pass's assignment is the one still standing when
the loop ends. The second mechanism was chosen over letting `FIELD_TABLE`'s own insertion order
decide it, even though alphabetical order happens to put `journaltitle` after `journal` and would
have produced the same result by coincidence: an accident of key spelling is not a documented rule,
and it would silently invert if the table were ever resorted or the biblatex key renamed. Confirmed as a real check, not restated table order, by reversing the two passes and watching
`TestPrecedence.test_conflicting_journaltitle_and_journal_resolve_to_journaltitle` fail.

### D18 — Three BibLaTeX entry types the table was missing, and the test that was holding them out

Resolved at verification; the account of how it arose is kept below. `artwork`, `dataset` and
`patent` are now in `ENTRY_TYPE_TABLE`, mapped to `graphic`, `dataset` and `patent`, and the US1
test that had been using them as examples of an unmappable type now uses `set`, `xdata` and the
empty string instead.

The story was right to escalate rather than edit a test it did not own, and right that the two
types belong in the table. What the escalation could not see is that the repo already holds the
evidence for all three: `tests/data/csl-typeMap.xml` is Zotero's own map, and it states
`artwork` → `graphic`, `dataset` → `dataset` and `patent` → `patent`. So three of the four values
the US1 test offered as types with no CSL equivalent have a documented one, in a file sitting in
this repository. The examples were the defect, not the table.

The replacements are chosen so this cannot recur. `set` and `xdata` are the two entry types the
module docstring already commits to never mapping — one groups other entries, the other only
lends fields to them — so no future story can make the test fail by extending BibLaTeX coverage
correctly. `dataset` mapping to `document` would have been a poor thing to ship from a package in
a research-data ecosystem.

### D18 (original) — Two BibLaTeX entry types left out of the table to avoid a test collision

BibLaTeX's own entry-type list (`3.1 Entry Types`) includes `dataset` and `patent`, both with
direct CSL equivalents (`dataset`, `patent`) and no classic-BibTeX equivalent, so both are
otherwise exactly the shape of type T028 was extending `ENTRY_TYPE_TABLE` to cover.

Neither is in the table. US1's `TestEntryTypes.test_an_unrecognised_type_maps_to_document_rather_than_failing`
parametrizes over `["artwork", "dataset", "patent", ""]` as its own examples of a type with no CSL
mapping, and `tests/fixtures/bibtex/unknown_entry_type.bib` carries a `@dataset` entry for the same
reason. Adding either type to the table would not be wrong BibLaTeX coverage — it is exactly the
coverage this story exists to add — but it would flip a pre-existing, correct assertion to false,
and the prohibition on modifying a test this story does not own is explicit about the alternative:
mark it a concern rather than take the change.

Left out rather than worked around. The type list without them still covers every type the story's instructions name by name (`online`, `thesis`, `report`, `collection`, `mvbook`, `inreference`) plus a dozen
more from the same manual section, so the gap costs two types out of a large table, not the
feature's substance. Recorded as a concern for the maintainer: `dataset` and `patent` genuinely
belong in `ENTRY_TYPE_TABLE`, and closing the gap means either choosing different example types for
the US1 test (a change to a test this story does not own) or accepting that those two types will
keep mapping to `document` until a later story is free to make that call.

### D19 — The equivalence test was comparing each record with itself

`TestDialectEquivalence.test_the_equivalence_pair_produce_equivalent_records` is SC-005's evidence:
import the same three references once per dialect and assert the two sets of records match. It
passed, and it proved nothing.

Both sides resolved their records with `Item.objects.get(citation_key=e.handle)`, where `handle` is
the cite key the source file used. Both files use the same three cite keys, and `citation_key` is
unique per import batch rather than unique in the database, so the second import's rows are stored
de-collided — `LeCun_2015` from the classic file, `LeCun_2015b` from the BibLaTeX one. The lookup
by `handle` therefore returned the classic row on both sides, and every assertion in the loop
compared a record with itself. Deleting the whole BibLaTeX mapping would have left it green.

`EntryResult` already carries the stored `Item`, so both sides now read `e.item` off their own
result and never look a record up by name. A `pk` disjointness assertion sits ahead of the
comparison so the two sides can never silently become one again.

Two checks of the test, since a passing test is what caused this in the first place. Removing
`journaltitle` from `FIELD_TABLE` fails it on `container-title`; forcing `_parse_biblatex_date` to
return `None` fails it on the issued date. Both were reverted.

One assertion was added beyond SC-005's four stated criteria: `container_title`. The pair differs
in exactly two ways, `journal` against `journaltitle` and `year`/`month` against `date`, and
without that assertion the first of the two could break with this test still green — which is the
same failure D19 exists to fix, one level down.

### D24 — The three BibLaTeX fields D21 left unmapped are mapped, and five more with them

Supersedes D21's deferral. D21 was right to leave `langid`, `location` and `urldate` unmapped inside
US4, whose tasks named preservation and not the mapping tables, and right to record them rather than
fix them as a drive-by. Convergence is where they belong, and the case for mapping them is the case
the feature was grilled on at intake: a BibLaTeX file read with a thin field mapping produces
records that are created, reported as created, and quietly missing what the source stated. A book
whose `location` went to bookkeeping has no place of publication.

`FIELD_TABLE` gains `location` (publisher-place), `langid` (language), `annotation` (annote) and
`pagetotal` (number-of-pages) as BibLaTeX dialect entries, and `abstract`, `keywords`, `language`
and `shorttitle`, which both dialects write and neither table carried. `urldate` is FR-033 and is
handled with the dates rather than in the table, since it builds a date variable. Each pair with a
classic counterpart inherits D17's precedence rule with no new code, because that rule was written
to hold for every present and future pair rather than for `journal`/`journaltitle` alone.

## Keeping what has no field

From 004's spec.md, Clarifications, session 2026-08-04 — intake.

- Q: Source fields that no bibliographic standard defines are preserved rather than discarded. Does the import result also have to report which fields were preserved? → A: No. "Not dropped in silence" means not discarded, and preservation on the record satisfies it. Per-entry reporting keeps the vocabulary the import contract defines, this feature adds no per-field reporting channel, and someone who wants to know what was preserved reads the record. Adding one would mean reopening a contract that shipped days earlier for a need nobody has stated.

From 004.

### D3 — Preservation without reporting

**Maintainer decision.**

The issue asks that nothing be "dropped in silence", which can mean not discarded or can mean
actively reported. The two readings cost very different amounts: the second needs new vocabulary in
an import contract that shipped days earlier.

Resolved as not discarded. Unmapped fields are preserved on the record and per-entry reporting is
left exactly as the contract defines it. The roadmap deliverable already said as much, asking that
unresolved source fields be "preserved through the model's fallback slots rather than discarded",
and CSL defines `custom` for this purpose. A per-field reporting channel would mean reopening a
settled contract on behalf of a need nobody has stated. Nothing is foreclosed by waiting, either: if
that need does appear, the preserved data is already on the record to build the report from.

### D20 — Preservation nests under one `bibtex` key rather than spilling flat

**Maintainer decision, settled before implementation.**

`from_csl_json` turns every top-level string value in CSL `custom` whose key is not a known
identifier type into an `ItemIdentifier` row, with a logged warning (FS-002, converters.py). US4's instructions flagged this before T032 was written: writing `file`, `owner` and `timestamp` in at the top
level of `custom` would file each of them as an identifier of the catalogue record — plainly wrong,
and something that would flood the log on every real library a researcher imports.

Resolved by nesting. `custom` carries one key, `bibtex`, whose value is a dict of every field this
importer maps nowhere (`_unmapped_fields`, `literature/importers/bibtex.py`). A dict value is not a
string, so `from_csl_json`'s identifier-promotion loop skips it outright, `item.custom` stores it
whole, and `to_csl_json` (the model-to-CSL direction) merges it back out unchanged since it only
ever `dict.update`s `item.custom` into the result. The round trip holds with no change to
`converters.py`, which the story's instructions ruled out reopening, and the nesting also states
where the fields came from — a flat spill under each field's own bare name would not.

This leaves US2's narrow preservation (D13) untouched and correct: a value cleaning could not
rescue is still written as a top-level string under its own type in `custom`, and it still becomes
an `ItemIdentifier` row, which is what D13 intended for that one case. The two mechanisms write to
the same dict but never collide — no field this importer maps to a CSL identifier type is ever also
in `_unmapped_fields`'s output, since table membership is exactly what excludes a key from it.

### D21 — `crossref` is preserved by the same rule whether or not it resolves, and three BibLaTeX fields the corpus sweep surfaced are left unmapped

Not raised at intake. `_unmapped_fields` classifies a field as unmapped by checking table
membership, not by asking whether `crossref` inheritance succeeded, so an entry whose `crossref`
resolved and one whose `crossref` named a missing parent are preserved identically — there is no
branch for the unresolvable case named in acceptance scenario 3, because the general rule already
covers it. Considered and rejected: a special case that preserves `crossref` only when it fails to
resolve, which would have required the sweep to know something FR-015's inheritance step already
decided, duplicating a fact rather than reading the same field it left behind on the entry either
way.

Running that classification against the whole committed corpus for T033 (SC-006) surfaced three
BibLaTeX fields with no entry in `FIELD_TABLE`: `constructed_biblatex.bib` carries `langid`,
`location` and `urldate`. `location` in particular is BibLaTeX's current name for what classic
BibTeX calls `address` — `FIELD_TABLE` already maps `address` to `publisher-place` — so a case can
be made that `location` belongs in the table as `address`'s BibLaTeX-dialect pair, the same shape as
`journal`/`journaltitle`.

Left unmapped rather than added here. Extending `FIELD_TABLE` is FR-007/FR-023's territory — US1's
and US3's mapping work, already reviewed and merged — not FR-025/FR-026's, which this story owns.
All three are preserved correctly under `custom["bibtex"]`, so SC-006 holds regardless of whether
`location` ever gains a direct mapping; nothing here is a functional gap, only an opportunity a
later mapping story is free to take. Recorded as a concern for the maintainer rather than taken as a
drive-by fix, on the same reasoning D18 gives for not reaching into a table a story's own tasks
don't name.

### D22 — Preservation is decided by what conversion consumed, not by what the mapping tables promise

Raised at convergence, verifying US4. `_unmapped_fields` classified a field as mapped by looking it
up in `FIELD_TABLE`, `NAME_FIELD_TABLE` or `IDENTIFIER_FIELD_TABLE`. Table membership is a promise
that conversion *might* use a field, not a record that it did. Three cases already broke the
promise: a `month` with no `year` builds no date, an `author` of `{}` parses to no name, and — once
FR-032 landed — a `language` this importer cannot resolve to a tag maps nowhere. All three were
classified as mapped and dropped. `to_csl_json` now accumulates a `consumed` set as it goes and
`_unmapped_fields` reads that, so preservation follows what happened.

Considered and rejected: naming the three cases as exceptions in the table lookup. It fixes the
three known ones and leaves the class open, and the class is exactly the one FR-025 exists to close.

One case remains where a source value does not survive, and it is deliberate rather than an
oversight: when an entry carries both spellings of a dialect pair with disagreeing values, D17 gives
the BibLaTeX one precedence and the classic value is discarded. The field is consumed, so it is not
preserved. That is what FR-024 settled and this decision does not reopen it — the value was not
lost, it was overruled by a rule the spec states.

While fixing this, `{}` as a whole name-list was found to produce a contributor row carrying an
empty literal name. Now returns no name at all, which sends the field to preservation.

## Macros, cross-references and reading the file once

From 004's spec.md, Clarifications, session 2026-08-04 — intake.

- Q: BibTeX's `crossref` field lets an entry inherit fields from another entry in the same file, so a chapter can take its book's publisher and year. Ignoring it produces records that are incomplete without saying so. Is inheritance in scope? → A: Yes, where the referenced parent is in the same file. Ignoring it silently is the same failure as reading a BibLaTeX file as classic BibTeX: a record that lands looking complete while missing fields the source actually supplied. A `crossref` pointing at an entry the file does not contain is preserved as an ordinary unmapped field, since nothing can be resolved from it.

From 004's spec.md, Clarifications, session 2026-08-04 — clarification scan.

- Q: Reading a file's entries one at a time and resolving `crossref` contradict each other. Classic BibTeX requires a cross-referenced entry to appear *after* every entry referencing it, so the parent a child needs has not been read yet when the child is converted. Which requirement gives way? → A: Neither. The format establishes the file's `@string` macros and its cross-reference targets before converting anything, and converts entries against that. What an import holds in memory is then bounded by the macros and cross-reference parents a file defines rather than by the number of entries in it, which is the constraint that actually mattered, and the order entries are reported in is untouched. The cost is that the source must be readable more than once, which holds for a path and for an uploaded file alike, and is stated as a requirement rather than left as an assumption about the caller. *(Superseded 2026-08-04 — see Refinements. The parsing library does both within one load, so there is no second pass and no cost to the caller. The reasoning is kept because it is why FR-004 read as it did.)*

From 004.

### D4 — `crossref` inheritance, and what it costs streaming

Not raised at intake. The clarification scan found that the spec required both one-at-a-time
consumption and `crossref` inheritance, and that classic BibTeX requires a cross-referenced entry to
appear *after* every entry referencing it. A forward reference is therefore the normal case, and
converting strictly in one forward pass cannot resolve inheritance at all. Two requirements in the
same document contradicted each other.

Resolved by keeping inheritance in scope for parents in the same file, and having the format
establish a file's `@string` macros and cross-reference targets before it converts anything. An
unresolvable `crossref` is preserved as an ordinary unmapped field, since there is nothing to
resolve it against.

The requirement that actually mattered was never "read the file exactly once". It was that memory
must not grow with the size of the file, which is close to how the contract's own clarification
worded it. Bounding what is held to a file's macros and cross-reference parents keeps that promise,
because neither scales with entry count. Reporting order is unaffected, since entries are still
converted in the order they occur.

The cost was that the source must be readable more than once. **Superseded when the plan was approved,
2026-08-04**: the parsing library expands macros and resolves cross-references inside one load, so
there is no second pass and the cost never materialised. FR-005 was removed and FR-004 restored to
the import contract's scope. What survives of this decision is that inheritance is in scope and that
an unresolvable `crossref` is preserved rather than failed.

Holding entries with unresolved cross-references until their parent turns up was considered and
rejected. It preserves single-pass reading but breaks source-order reporting, because everything
after a pending entry has to queue behind it, and a file whose first entry carries a `crossref`
would buffer in its entirety.

From 004's spec.md, Refinements.

### 2026-08-04 — planning found FR-004 stricter than the contract it inherits from

Two changes, agreed with the maintainer when the plan was approved. Nothing in the feature's purpose, its user
stories, or its acceptance changed. One requirement was reworded and one was removed.

The parsing library chosen at planning (`research.md`) expands `@string` macros and resolves
`crossref` inheritance inside a single load of the file. That exposed two problems with requirements
written before the library was chosen.

**FR-004 was stricter than #21.** The import contract's FR-024 requires that an import not
materialise the whole file's *converted* content before storing any entry. FR-004 had tightened that
to all content, including parsed source text, which the contract never settled and which was not
argued on its merits when the specification was approved. Reworded to the contract's scope. Converted content is where
the cost actually lives, an `Item` with its contributors, dates and identifiers per entry, and that
stays streamed.

**FR-005 was removed.** It required the source to be readable more than once, which existed solely to
pay for the original FR-004. With no second pass it asks something of the caller that nothing needs.
Its edge case went with it.

The number FR-005 is retired rather than reused, so FR-006 onward keep the identifiers the story
issues and the task list already cite.

From 004.

### D11 — Two things `bibtexparser` needed help with, found while implementing US1

Not raised at intake or planning; both surfaced empirically while writing `to_csl_json` against the
committed corpus.

**Bare full month names abort the whole file's parse.** `real_crossref_classic.bib` writes
`month=July` — a bare, unquoted macro reference, which is Crossref's own convention. `bibtexparser`'s
`common_strings` defines the three-letter abbreviations (`jan`…`dec`) as macros, so `month=May` and
`month=Oct` happen to resolve (they coincide with their own abbreviation), but `july` is not a
three-letter abbreviation and is therefore an undefined macro. With `interpolate_strings=True` this
raises `UndefinedString` while loading the file, which is not one entry failing — it is the entire
`bibtexparser.load()` call raising, which aborts parsing before a single entry is yielded. Resolved
by extending the parser's own macro table with the twelve full month names
(`literature/importers/bibtex.py:_MONTH_MACROS`) before loading. This is macro *resolution*, the same
thing `common_strings` already does for abbreviations — FR-013's territory — not a value cleanup: no
already-parsed field content is altered, and nothing here reaches into US2. The alternative,
disabling `interpolate_strings` and resolving macros field-by-field with a fallback, was rejected as
solving a one-line problem with an architecture-level change to how every field is read.

**A zero-field entry is not parsed as an entry at all.** `sparse_entry.bib` — `@misc{bare_minimum,}` —
is built to exercise spec.md's edge case: "An entry with no fields at all beyond its type and cite
key... Sparse is not invalid." `bibtexparser` 1.4.4's grammar requires at least one `field` inside an
entry (`field_list` is `pp.DelimitedList(field)`, which needs one or more matches), so a zero-field
entry fails to match the `entry` rule and falls through to `implicit_comment` instead — the whole
`@misc{bare_minimum,}` block is silently reclassified as a comment. It never reaches `parse()` as an
entry, so no cite key, no type, nothing for `to_csl_json` to map: the file imports as one skipped
element rather than one stored item.

This is a real gap between the corpus and the parsing library research.md chose, not a mapping defect
this story's tasks (T007–T020) can fix. Two ways to close it were considered and rejected for this
story: patching `bibtexparser`'s private pyparsing grammar (`BibtexExpression.entry`) to accept zero
fields, which reaches past a documented public API into implementation detail of a "maintenance
mode" dependency (research.md); or pre-scanning the raw source text for this shape before handing it
to the parser, which is exactly the hand-written parsing research.md rejected for the whole feature.
Recorded as a concern rather than worked around. `TestBlocks.test_a_zero_field_entry_is_swallowed_as_a_comment_by_the_parser`
asserts the actual (skipped, not created) behaviour, so a future fix has a red test to turn green
rather than a silent gap.

From 004's spec.md, Refinements.

### 2026-08-04 — an entry with no fields cannot be stored, and is reported instead

One edge case amended. No requirement, user story or acceptance criterion changed.

The spec said an entry carrying nothing but a type and a cite key would be stored, on the reasoning
that those two values are all the catalogue asks for. That reasoning still holds for the catalogue.
It does not hold for the file, because such an entry never arrives as an entry: the parsing library
chosen at planning treats a block with no fields as a comment, so there is no type and no cite key
to store by the time any of this feature's code runs. The full mechanism is in D11.

Closing the gap would mean either reaching into the library's private grammar or pre-scanning the
raw text for this one shape, which is the hand-written parsing the plan rejected for the feature as
a whole. Neither is worth it for a shape no reference manager emits — an export always carries at
least a title.

So the behaviour is now stated as it is: such a block is reported as skipped. That keeps the promise
the feature actually rests on, which is that nothing disappears without being reported, and it costs
a stored record that would have held no bibliographic content anyway. A test pins the current
behaviour, so if the parser is ever replaced the gap surfaces as a failing test rather than as
silence.

## Vocabulary

From 004's spec.md, Clarifications, session 2026-08-04 — clarification scan.

- Q: The requirement to add vocabulary to `CONTEXT.md` does not say which terms, where the import contract's equivalent named its own. Which are they? → A: Entry type, field, and dialect, plus cite key — and cite key matters most, because the glossary already defines *citation key* for `Item.citation_key`. They are the same value arriving under two names, one the source's and one the model's, and leaving that unpinned is how a synonym starts circulating.

From 004.

### D7 — The synonym this feature would otherwise start

The requirement to add vocabulary to `CONTEXT.md` did not name the terms, where the import
contract's equivalent did.

Resolved as entry type, field, dialect, and cite key. Cite key is the one that matters. BibTeX calls
it a cite key, the model calls it a citation key, and they are the same value under two names.
Leaving that unpinned is exactly how a synonym starts circulating, which is what the glossary's
*Synonyms to avoid* convention exists to prevent.

## The verification corpus

From 004's spec.md, Clarifications, session 2026-08-04 — clarification scan.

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

## Convergence and the independent review

From 004's spec.md, Refinements.

### 2026-08-04 — convergence added three requirements, from defects no story could see

Three requirements added (FR-031, FR-032, FR-033). No existing requirement, user story or acceptance
criterion changed.

Each came from checking the merged feature against the committed corpus rather than against a
story's own acceptance, and each has the same shape: an entry is created, reported as created, and
stored holding less than the source stated. That shape is invisible to a story, because every story
here was scoped to one behaviour and each one's acceptance passes.

**FR-031, source escaping.** The genuine Crossref export in the corpus writes `Knowledge Discovery
&amp; Data Mining` in a container title, because its text passed through an XML pipeline before it
reached a `.bib` file. It was stored with the entity intact. That is the same defect as an undecoded
`Kr{\"u}ger`, which FR-018 already rules out, so it belongs in the spec on the same reasoning: it is
recoverable from the value alone. The requirement's second sentence matters as much as its first,
and D23 records why.

**FR-032, normalize or preserve.** `langid = {english}` is a language name; the catalogue's language
field holds a tag of at most ten characters. Storing the name would have failed the entry on length
for a long enough name, and truncating it would have stored a wrong value silently. Neither is
acceptable, and the answer already existed in two places in this spec — FR-017's recover-what-you-
can and FR-025's preserve-what-you-cannot — so this states the general rule those two are instances
of.

**FR-033, access date.** BibLaTeX's `urldate`. `@online` entries are what a reader reaches for the
BibLaTeX dialect to describe, and the date of retrieval is most of what distinguishes one from an
undated web reference. The model has held an access date since before this feature.

From 004.

### D26 — What the independent review found, and how each was answered

Raised at convergence by an independent review of the merged branch against the spec, the
constitution and the corpus. Every finding below was reproduced before it was acted on. They are
recorded together because they share one shape: each is a record that lands, reports as created,
and holds less than its source stated — the failure this feature was grilled on at intake and the
one its own tests were least able to see, because each story's acceptance passed.

**Values silently overwritten.** Several classic fields legitimately name one CSL variable —
`booktitle` and `journal` are both a container title, and `institution`, `organization`,
`publisher` and `school` are all a publisher. The mapping loop assigned into a plain dict, so the
last one read won and every other value vanished, counted as mapped by the very `consumed` set D22
introduced to prevent exactly that. Conversion now records which source field supplied each
variable: that one is consumed, and any other field naming it is not, so it reaches preservation
with its value intact. Within a dialect the first in table order wins, which is stated in the code
because nothing else stated it. Across dialects D17 still gives BibLaTeX precedence — but
precedence decides which value is *stored*, and it never made the other one disposable, so the
overruled classic value is now preserved too.

**A month that reached no date.** `_issued_date` consumed `year`, `month` and `date` as a block
whenever it produced anything. A `month` of `Sept.` — a real abbreviation this importer does not
recognise — contributes nothing to `issued` and was dropped anyway, as was a `month` beside a
`year` of `in press`. It now reports which fields it actually used.

**A date of the right shape and no calendar meaning.** `2024-13-45` matched the pattern BibLaTeX
documents, produced date-parts the catalogue rejects, and failed the whole entry — its title, its
authors and its identifiers, over one field. Shape is now checked against the calendar, and a date
that names no real day takes the `literal` slot every other unresolvable date takes. `2024-02-29`
still parses; `2024-02-30` does not.

**An access date that could not be resolved** went to generic preservation while an unresolvable
publication date went to the model's date-literal slot. The model has that slot for every date
type. There was no reason for the two to differ, and they no longer do.

**A DOI wearing both wrappers.** `doi:https://doi.org/10.1234/x` had only its label stripped,
because the URL pattern is anchored and the label was in front of it. The value then failed
validation and landed in preservation, fully recoverable and not recovered. Normalization now
repeats until the value stops changing.

**A file that is not BibTeX at all.** `bibtexparser` answers "is this BibTeX?" by falling through
to its comment rule, so a RIS file under a `.bib` name parsed without complaint, imported nothing,
and reported one skipped comment. Someone who picked the wrong format learned almost nothing. The
file's text is now checked for any BibTeX block before parsing, and one with content and none is
reported as unreadable with a reason. Two cases are deliberately not that: an empty file, which
states nothing, and a file whose blocks begin with `@`, which is BibTeX the parser declined to read
as an entry rather than a file of another kind. Considered and rejected: deciding from the parsed
blocks rather than the raw text — `@comment{...}` is stored with its wrapper already stripped, so a
legitimate comments-only file was misread as not BibTeX.

The related edge case is left as it is. A truncated file's unreadable remainder is reported as
skipped rather than failed, because the parser reclassifies it as a comment before any of this
code runs — the same mechanism D11 documents. The spec's edge-case wording is amended to match.
What the feature promises is that nothing disappears without being reported, and a report is what
this is.

**Braces nested past the parser's own recursion limit** raised `RecursionError` out of the parse
and logged a traceback of some three thousand lines. The whole file is lost either way, because the
parser reads all of it before yielding anything, and that is inherent to a whole-file parser rather
than something this module can recover from. What it can do is report it as one unreadable file
with a reason a person can act on, which it now does.

**A name list of `{}`** produced a contributor row carrying an empty literal name. It now produces
no name, which leaves the field unconsumed and therefore preserved.

**Documentation the branch had not updated.** `README.md` still said no format ships and
`CHANGELOG.md` still said the default format list was empty, both false as of this branch, which
Article VI does not allow. Both now describe what shipped. The README gains a section on reading
BibTeX, and the mapping page it links is generated from the tables.

**FR-012 and a duplicate cite key.** Two entries in one file under one key: both are reported
against the key the file wrote, and the second is stored under a de-collided key, because a citation
key is unique per import batch. The spec asserted the reported handle and the stored citation key
are the same value without qualification. They are the same value except here, and the report is
right to name what the source said. Recorded rather than changed, and now tested.

**Untested corpus files.** `bulk_500_entries.bib` was committed so a whole-file conversion would be
visible and nothing had ever opened it; `duplicate_cite_keys.bib`, `not_bibtex.bib` and
`truncated.bib` were only swept generically. Each now has a test that names it. SC-004 gains the
corpus-wide sweep its siblings SC-002 and SC-006 already had.

**FR-016's rule was undocumented.** A field written twice keeps its first occurrence. That is the
parser's own behaviour, and a rule nothing states is a rule nobody can rely on. It is now in the
module.

## Tests and records written while building

From 004.

### D12 — Two US1 verification flags, triaged

Both raised by re-running the automated checks against the story's base rather than by reading the builder's report, which is the point of re-running them.

**The check for edited pre-existing tests fired, and the change is legitimate.** `tests/test_importers/test_bibtex.py`
existed before this story (the skeleton commit created it with the registration and handle tests),
so every later edit to it trips the modified-pre-existing-test check by design. The diff is additive:
five test classes added, and the only pre-existing lines touched are two import statements that grew
to cover the names the new tests use. No assertion was weakened, no test removed, none skipped or
marked expected-to-fail. Approved rather than escalated, on the evidence of the diff.

Worth noting for later stories, since all four write to this one file and each will trip the same
flag: the check cannot tell an addition from a weakening when both land in a file that already
existed, which is a consequence of the single-test-module layout the maintainer asked for when the plan was approved. The layout is still right — the constitution requires test modules to mirror the source
tree — so the answer is that each story's flag gets triaged on its diff, not that the flag is
switched off.

**The lint check is red on a file no story task touched.** `tests/fixtures/bibtex/real_crossref_classic.bib`
was committed without a trailing newline in the foundational phase, which the repo's commit hooks
would have fixed had they run on it. `ruff` does not look at `.bib` files, so the builder's own lint step was clean and the failure only appears under the full hook chain. Fixed in place. The
general lesson is a known one, that a local check run can differ from CI: a story that
runs the linter directly rather than the repo's configured hook chain is checking less than the
pipeline will.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### Citation keys

- **No cite key is given a suffix, within a file or against the catalogue** (004's edge case on duplicate cite keys, "colliding keys are given distinguishing suffixes within the batch"; the qualification of FR-012 recorded in D26's "FR-012 and a duplicate cite key"; the assumption that batch-scoped citation-key de-duplication is inherited). `from_csl_json` in `literature/converters.py` stores a key exactly as given, so two entries in one file under one cite key are both created, both reported under that key and both stored with it (`TestCiteKeyCollision::test_both_entries_are_stored_and_both_keep_the_key_the_file_wrote`). The reported handle and the stored citation key are therefore the same value without exception, which is what FR-012 first said. Why: "fix: store an imported citation key exactly as it was given" (401e7b0, closing https://github.com/FAIR-DM/django-literature/issues/69), recorded in ADR 0023, which supersedes ADR 0001.

### Reading a file

- **The format accepts a binary handle as well as a text one** (research's decision to let the parsing library own reading; ADR 0012's "The BibTeX format assumes text mode"). `BibTeXFormat.parse` decodes a bytes read as `utf-8-sig` and raises `ParseError` naming the encoding and the byte offset where decoding stopped; a text read passes through (1096d53), because a file uploaded through the import page arrives as bytes and every BibTeX upload had failed (https://github.com/FAIR-DM/django-literature/issues/104). Recorded in ADR 0026. Tested by `TestParseAcceptsEitherHandle`. The file is decoded by the format and handed to `bibtexparser.loads`, not read by `bibtexparser.load()` as D11 describes.
- **A skipped element carries a reason** (FR-014 and FR-026; D3's "per-entry reporting is left exactly as the contract defines it"). `BibTeXFormat.to_csl_json` raises `SkipEntry` with "This is a @comment block, not a bibliographic record." or "This is a @preamble block, not a bibliographic record.", and the runner carries the reason onto the skipped entry (66f716f). The zero-field entry of D11 and the cut-off remainder of a truncated file reach the format as comments, so they are skipped with the comment reason. Recorded in ADR 0027, which amended the import contract (FS-003). No outcome value was added, so FR-026 still holds.
- **Comments and preambles are reported after every entry, not at their place in the file** (research's "they can be yielded explicitly"; FR-004's "the order they are reported in MUST follow the order they occur in the source", which speaks of entries). `bibtexparser` keeps `@comment` and `@preamble` blocks in their own lists, so `BibTeXFormat.parse` yields the file's entries in source order and then its preambles and comments, each with an index after the last entry's. Entries keep their source order.
- **A `crossref` cycle ends without being reported** (FR-015's "report it", 004's edge case "a cycle is reported rather than hanging the import"). `bibtexparser`'s `add_missing_from_crossref` stops on a cycle and on a self-reference, and each entry is created with its own fields and its `crossref` kept under `custom["bibtex"]`; nothing in the result says a cycle was met (`TestCrossref::test_a_cycle_terminates_and_each_entry_still_imports_with_its_own_fields`). A created entry has no reason to carry the report in, and FR-026 rules out adding an outcome; the two requirements are put to the maintainer in an issue.

### Recovering values

- **The DOI and ISBN normalizers live in `literature/importers/normalizers.py`** (D15's and D16's `_normalize_isbn` in `bibtex.py`; D26's "Normalization now repeats until the value stops changing"). They were moved into `IdentifierNormalizer` so the RIS format could share them (3e83c83); `_IDENTIFIER_NORMALIZERS` in `bibtex.py` maps `doi` to `IdentifierNormalizer.normalize_doi` and `isbn` to `IdentifierNormalizer.normalize_isbn`. `normalize_doi` strips a resolver prefix and a `doi:` label in up to four passes, which covers every combination of the two wrappers.
- **An identifier value that cannot be recovered fails its entry when it is longer than 500 characters** (FR-019, "MUST NOT cause its entry to fail"; D13's narrow preservation, "written under its own source field name in `custom`"; D20's "it still becomes an `ItemIdentifier` row"). `BibTeXFormat.to_csl_json` writes such a value flat on `custom` under its field name (`custom["doi"]`), and `from_csl_json` turns every flat string on `custom` into an `ItemIdentifier` row whose `value` holds at most 500 characters, so a longer value fails `full_clean` and the whole entry with it. A shorter one is stored as an identifier row of the lower-case type `doi`, `isbn`, `issn` or `url`, as D13 intended. Put forward as a defect in an issue.

### Dependencies and names

- **The package has three runtime dependencies** (research's "two runtime dependencies, `django` and `django-partial-date`", and "Onboarding dropped `python-dateutil` and `citeproc-py` as unused"). `pyproject.toml` declares `django`, `django-partial-dates` and `bibtexparser (>=1.4.4,<2)`. `citeproc-py` came back in the `ui` extra, for formatting citations (ADR 0040, FS-011). Moving to `bibtexparser` 2.x is open in https://github.com/FAIR-DM/django-literature/issues/151.
- **The format's name is importable from `literature.importers`, not from `literature`** (FR-027, "importable from the `literature` namespace"). `literature/importers/__init__.py` re-exports `BibTeXFormat`, and says why `literature/__init__.py` stays empty: it loads before the app registry is ready. The contract's public names are FS-003's.
- **D10's pre-existing tests now name both shipped formats.** `test_an_unset_setting_yields_the_shipped_defaults` in `tests/test_importers/test_config.py` asserts `{"bibtex": BibTeXFormat, "ris": RISFormat}`.

### Documentation

- **The mapping page is `docs/reference/format-mapping/bibtex.md`** (D26's "the mapping page it links is generated from the tables"). `_mapping_document` writes it, its docstring names that path, and `TestPublishedMapping::test_the_document_on_disk_matches_the_tables` reads it. The pages were filed by type (https://github.com/FAIR-DM/django-literature/pull/177) and the site reorganised (https://github.com/FAIR-DM/django-literature/pull/189).

### Callers and neighbouring features

- **The caller is no longer only a developer** (the scan's question "who actually calls it", D5, and the assumption "No user interface"). The web interface exists: an editor imports a `.bib` file through the import pages (FS-014), and the add page's find box reads a pasted BibTeX entry (FS-013). Both call this format. The format itself still knows nothing of either.
- **Importing the same file twice still stores it twice** (the assumption "De-duplication against already-stored records is out of scope"). `BibFormat.import_file` never compares an entry with what the catalogue holds; the import pages flag an entry whose DOI or exact title the catalogue already holds (ADR 0038, `literature.duplicates.find_duplicates`, FS-003 and FS-014).
- **BibTeX export exists** (the assumption "Export is out of scope"). A reference page offers a BibTeX download (`literature/ui/exports.py`, FS-011).
