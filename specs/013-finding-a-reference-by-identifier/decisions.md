# FS-013 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/015-find-by-identifier/spec.md (its Input's second paragraph, on the prototype; its Clarifications: the intake session's opening line and its three questions, and the clarification scan's five questions; and its "Rules this changes" section, with the "Checked and unchanged" paragraph)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/015-find-by-identifier/decisions.md (all of it: the opening and D1 to D25)

Each section below keeps its own D-number, and the D-, FR-, SC- and US-numbers it cites belong to old specification 015, finding a reference by its identifier, which is now this specification. Where the text says "this specification" or "the specification" it means that old specification. Where it names "`main`" it means this repository's main branch at the time. Bare issue and pull request numbers (#218) are this repository's. Article numbers refer to this repository's `CONSTITUTION.md`. The clarifications, which were 015's questions and answers, are kept under their topics with the session each came from, and its "Rules this changes" section under the topic it bears on. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## What the feature is, and who it is for

From 015, the opening of its decisions.

Every place the issue and the prototype were silent, and what this specification chose. Each was
resolved without asking, from the issue (#218), the prototype's recorded decisions (#213) and the
code on `main`.

From 015, clarification session 2026-12-14 (intake).

The interpretation below was written from the issue, the prototype and its recorded decisions, and taken as agreed. Every gap it fills is listed in `decisions.md`.

From 015.

### D1 — The two stories are one feature, with a third for the developer

Finding a reference to add and checking a stored record against its DOI use the same lookup, and
the prototype's split (#213, "How it is built") joins them in one specification. The settings a
site needs (a contact address, a per-user limit) are something a developer does, not an editor, so
they are a story of their own (Story 3) rather than scenarios under an editor's story: the
specification has to say who each part is for.
**ADR:** none — about how the work is divided into stories, nothing downstream inherits it

### D11 — No Python lookup API is promised

The lookup is built where the import formats live (`planning-notes.md`), but the specification
promises a developer nothing beyond the two settings. Whether the lookup is a documented public
API is a planning decision; if it becomes one, it is documented under Article VI.
**ADR:** none — promises nothing

## Who may look a reference up

From 015, clarification session 2026-12-14 (intake).

- Q: Who may look a reference up? → A: Anyone who may add a reference (on the add page) or change one (on the edit page). A visitor who is not signed in is sent to sign in, and a signed-in user with neither permission is refused, as every page that changes the catalogue already does.

From 015.

### D2 — Who may look up

The prototype's lookup asks for permission to add references, which would leave a user who may
change references but not add them unable to use the check on the edit page they can reach. The
specification allows a lookup to anyone holding either permission, each from the page that needs
it (FR-018). A visitor who is not signed in is sent to sign in and a user without permission is
refused, as every writing page already does (ADR 0036; checked on `main`: the add page answers 302
to the sign-in page for a visitor, 403 for a user without `add_item`, and the edit page answers 403
to a user holding only `add_item`).
**ADR:** none — follows ADR 0036, nothing new

### D16 — A lookup asks for the permission of the page it is made from

The add page's lookup asks for `literature.add_item` and the edit page's check for
`literature.change_item`, as two routes. A user with only one permission can reach only the page that
permission opens, so each route needs only its own (FR-018, D2).
**ADR:** none — follows D2 and ADR 0036

## Finding and adding

From 015, clarification session 2026-12-14 (intake).

- Q: What does "Add all" add when some results are flagged as already in the catalogue? → A: Every found result that is not flagged. A flagged result is added only by its own "add anyway" action, one at a time, so a batch never adds a duplicate the editor did not look at.

From 015, clarification session 2026-12-14 (clarification scan).

- Q: Is a pasted BibTeX or RIS entry read when the installation has removed that format from its configured formats? → A: No. The line says this site does not read that format, the same set the import page offers.

From 015.

### D3 — "Add all" leaves flagged results out

The prototype's "Add all" adds every found result with no duplicate warning and leaves the flagged
ones in the list. Kept: a batch never adds a reference the editor was warned about without looking
at it, and each flagged one is still addable on its own.
**ADR:** none — local to the add page

### D9 — Pasted BibTeX and RIS go through the configured formats

The issue says the package's own BibTeX and RIS readers. A site that removes a format from its
configured formats has said it does not read that format, and the import page already follows that
list; the add page follows it too, and says so on the line when a format is not read.
**ADR:** none — follows the import page's configured formats

### D10 — How a paste is split

As on the prototype: a paste that starts with a BibTeX or RIS entry is read as entries, one result
each; anything else is one identifier per line, and a repeated line gives one result. A paste
mixing the two reads every line as an identifier, so the BibTeX lines say they are not something
the page can look up. That keeps the rule simple to explain; nobody is expected to mix them.
**ADR:** none — recorded by the ADR for D12

### D15 — The server splits the paste and computes the differences

The prototype split a paste into lines and compared the form with the registry's record in the
browser. Here the server does both, so the rule that a paste starting with BibTeX or RIS is entries
and anything else is lines (D10), and every difference the check lists (FR-014), are written once
and tested in Python. The browser asks to split a paste, asks for each item one at a time so each
shows as looked up independently, and applies the rows it is given. What a person sees and does is
unchanged.
**ADR:** none — where a rule is computed, the behaviour is the spec's

## What the warning matches

From 015, clarification session 2026-12-14 (intake).

- Q: Which matches raise the "already in the catalogue" warning? → A: A stored reference with the same DOI (ignoring letter case and any link or `doi:` prefix), the same ISBN (ignoring hyphens and spaces), the same PubMed id, or exactly the same title (ignoring letter case and surrounding spaces). Looser matching is #214.

From 015.

### D4 — What the duplicate warning matches

The issue names DOI, ISBN, PubMed id and exact title. The prototype also compared titles with
punctuation and accents stripped, which is looser than "exact"; the specification does not, since
looser matching is #214 and the maintainer decided exact matching is enough for now (#213, 2026-12-12).
"Exact" still ignores what cannot make two references different: letter case in a DOI (DOIs are
case-insensitive, and `main` stores a DOI with the capitals it was given), hyphens and spaces in an
ISBN (`main` stores an ISBN as written), and letter case and surrounding spaces in a title. The
matching itself is built for the import pages (#221), which match DOI and title; this feature
extends it to ISBN and PubMed id rather than building a second one.
**ADR:** none — the matching rule is recorded by ADR 0038 and the code

### D14 — One matcher, extended by what it compares, not copied

`literature.duplicates` already matches a DOI and an exact title (ADR 0038). It gains the ISBN and the
PubMed id and a function that returns every match, not the earliest alone, because the warning links
to each. The import pages keep their behaviour: they ask for a DOI and a title only, since ADR 0038
and the import's scenarios say exactly that, and widening what an import flags is a change to those.
The add page asks for all four.
**ADR:** none — local to the matcher and its two callers

### D19 — The edge case about a reference being its own duplicate is dropped

The check against the DOI never shows a duplicate warning and the add page has no reference being
edited, so the edge case "the reference being edited is never reported as a duplicate of itself" had
nothing to apply to. It is removed from `spec.md`.
**ADR:** none — a deleted sentence.

## Checking a stored reference against its DOI

From 015, clarification session 2026-12-14 (clarification scan).

- Q: What does the comparison on the edit page compare against: the stored reference or the form as it stands? → A: The form as it stands, unsaved changes included, and the DOI currently typed in it. What the editor is looking at is what is compared.
- Q: When the registry has nothing for a field the form holds, is that a difference? → A: No. Only values the registry holds are compared, so checking never offers to empty a field.
- Q: Does applying a contributor list add to the form's list for that role or replace it? → A: It replaces that role's list, in the registry's order, and leaves other roles alone.

From 015.

### D5 — The comparison uses the form as it stands

The prototype compares with the form, not the stored record, and looks up the DOI currently in the
form. Kept: what the editor sees is what is compared, and a DOI just typed can be checked before
saving. Values the registry does not hold are never listed, so the check can only add or replace,
never empty.
**ADR:** none — local to the check against the DOI

### D6 — A contributor list is replaced, not merged

Applying a role's contributor list replaces that role's list in the registry's order, as the
prototype does. Merging two lists would need name matching, which the package deliberately does
not do (names are never merged).
**ADR:** none — local to the check against the DOI

## The limit, the day's cache and the contact address

From 015, clarification session 2026-12-14 (clarification scan).

- Q: What counts towards the per-user limit? → A: Every line that needs an outside service, whether or not the answer comes from the day's cache. A pasted BibTeX or RIS entry is read locally and never counts.

From 015.

### D7 — What counts towards the limit

Every line that needs an outside service counts, cached or not: the limit is then predictable from
what the editor did, and a site that wants a higher limit sets one. A pasted BibTeX or RIS entry is
read locally and does not count. The limit's default and period are chosen at planning and
documented; the specification does not fix a number.
**ADR:** none — local to this feature's limit

### D8 — A missing contact address warns, never blocks

The registries ask for a contact address, but Article X asks that defaults work out of the box.
Lookups run without one, and a system check warns when the front end is installed and the address
is unset, so a developer finds out before a registry throttles the site.
**ADR:** none — a system check warning, nothing downstream inherits it

### D18 — The lookup limit and the contact address

Settings, all optional, under `LITERATURE`: `LOOKUP_CONTACT` (a string: an address or a web page,
sent in the user agent), `LOOKUP_LIMIT` (a positive integer, default 60) and `LOOKUP_LIMIT_PERIOD`
(a positive integer of seconds, default 3600). The count is kept in the site's cache, per user, so a
site without a shared cache limits per process. The registries' own limits are well above 60 an hour
for one person pasting by hand; a site that imports more raises it.
**ADR:** none — configuration with defaults, nothing downstream inherits it.

### D20 — What the day's cache keeps

The cache holds a found record and a registry's definite "no such record" (a 404 or 410) for a day. It
never holds a timeout, a refused connection or a server error, so a registry that was briefly down is
asked again on the next paste. A cached answer still counts towards the limit (D7).
**ADR:** none — local to the lookup.

## Fetching an outside page safely

From 015.

### D17 — Outside pages are fetched with the standard library, connecting to the address that was checked

A page an editor names is fetched with `http.client`, one request at a time, redirects followed by
hand up to a cap. The host is resolved once, every address it resolves to is checked, and the
connection is made to that checked address, so a name that answers differently a second time (DNS
rebinding) cannot reach a private one. No new dependency is added: the front end already needs none
to read a page's tags (`html.parser`), and an HTTP client library would still need this connection
code to pin the address.
**ADR:** docs/adr/0043-lookups-contact-only-public-addresses-they-have-checked.md

## Where the lookup's code lives

From 015.

### D13 — The lookup lives in `literature.ui.lookup`, not a core module

The planning notes suggested `literature.lookup` beside `literature.importers`. Not adopted: the
README rule this feature rewrites says `literature.ui` looks a reference up, the core stays free of
anything that opens a connection, and nothing outside the front end needs the lookup (D11 promises no
Python API). The recognising, cleaning, fetching and source code sits in one package under
`literature/ui/lookup/`; the BibTeX and RIS reading still goes through the core's configured formats.
**ADR:** none — where the code sits, nothing downstream inherits it

## Reading a pasted line, and the project's rules this changed

From 015.

### D12 — A new ADR for reading pasted lines

ADR 0029 says the package never looks at a file to work out its format. Recognising a pasted line
from its content is the same act on a smaller input, so the specification records the exception in
an ADR rather than leaving the rule to be read narrowly. ADR 0039 (merged with the import pages, #232) supersedes ADR
0029 for files; this feature's ADR scopes that rule to uploaded files and records why
a pasted line is different: each result names what the line was read as, before anything is stored.
**ADR:** docs/adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md

From 015, its "Rules this changes" section.

1. **README.md, *Scope & philosophy*, "What it deliberately is not"**: "**Not an external-registry client.** It does not sync with CrossRef, PubMed, or similar services at runtime." becomes "**Not a sync client.** It never syncs with CrossRef, PubMed or similar services; `literature.ui` looks a reference up only when an editor asks." (FR-027)
2. **docs/adr/0029-the-format-is-chosen-never-detected.md**: "The reader chooses the format from a list. The package does not look at the file to work it out, and does not offer detection as an option." and "Nothing in the package may inspect an uploaded file's content to make a routing decision". The add page reads a pasted line and decides from its content whether it is a DOI, an ISBN, a BibTeX entry or an RIS entry. A new ADR of its own, "A pasted line is recognised from the line itself", naming ADR 0029 and ADR 0039, which supersedes it for uploaded files, records that the add page does so, that each result names what the line was read as so a wrong reading is visible before anything is stored, and that the rule on choosing a format (as ADR 0039 rewrote it) governs uploaded files only. (FR-028)

Checked and unchanged: GOALS.md (G3's headless core gains no front-end dependency; the lookup needs none); CONSTITUTION.md Article V (no secret is needed: the contact address is configuration, not a credential, and external input is treated as untrusted, FR-023), Article VII (any new runtime dependency the plan chooses is justified there), Article X (the new keys sit under `LITERATURE` and default so the site works out of the box), Article XII (the demo keeps rendering, FR-030); README tie-break principle 2 (the core stays UI-free); ADR 0009, CONTEXT.md's note that importing does not match stored records, and FR-029 of the import page's specification (old specification 011, now FS-014) were rewritten with the import pages (#232), which built the duplicate matching this feature reuses; docs/ROADMAP.md R5's "Out of scope: … any live sync with external registries" records a delivered item's boundary, and this feature adds no sync.

## Corrections while planning and building

From 015.

### D21 — What the design review changed

Applied to the plan and tasks: the pinned connection is tested through the real connection class; a record
whose identifiers the catalogue refuses is shown with those identifiers as rows, so adding it reports the problems
against their fields (scenario 8), and list-valued variables are reduced to their first entry; the per-user count is
a fixed window kept with `get` and `set`, since `incr` fails on the dummy, database and file caches; one total deadline
and every network failure mapped to a reason; each resolved address tried in turn; `64:ff9b::/96` and IPv4-compatible
addresses unwrapped; the three views are CSRF-protected; the DOI is quoted in the path; validators reused; browser
tests committed for the script's behaviour; the checks' messages come from `config`. Watch items carried into the build:
each add queues a flash message (Add all of ten shows ten), and each lookup's state is built by `from_csl`, which writes
and rolls back rows (one line in the lookup's docstring); the registry answer cap is 1 MiB, like a page's.
**ADR:** none — corrections to a plan.

### D22 — An organisation a registry names is stored as a literal name

Crossref gives an organisation author as `{"name": …}`; the catalogue's converter reads only `literal`, so a
result with such an author could not be added (the add answered 400 against the contributor's family name). The
cleaner now turns a name object that names an organisation and no person into `{"literal": …}`. The test that
said names are kept as they came (added with the cleaner earlier in this feature) now excludes that case, and a
test of its own covers it.
**ADR:** none — local to the cleaner.

### D23 — The tests that held the find and refill seams empty are replaced

`tests/test_ui/test_views.py` held two tests asserting the find seam and the refill seam are present and empty,
written so the seams would be noticed until this feature filled them. The seams now hold the find box and the
check button, so the tests are replaced by page tests that the box is there for a user who may add and absent
on the edit page, and that the button is in the refill seam on the edit page and absent on the add page.
**ADR:** none — a test written to wait for this feature.

### D24 — Linking a name by its spelling when several are stored

`get_or_create` on a name raised `MultipleObjectsReturned` once two stored names shared a spelling, which the
package allows (names are never merged), so looking up a DOI that was already stored twice answered 500. The
converter now links the earliest stored name with that spelling, as the duplicate matcher already names the
earliest stored reference. The importers share the converter and behave the same. A lookup also never answers 500:
a record the editor's state cannot be built from becomes a result saying it could not be read.
**ADR:** none — a correction in the converter's lookup of a name.

## The approved screens

From 015, the second paragraph of its Input.

The look is settled on the prototype recorded in #213: the add page's start screen and its results, and the comparison dialog on the edit page. This specification describes what those screens do; it does not redesign them.

From 015.

### D25 — Where the approved screens were followed

The find box, its results, the check button and the comparison dialog were measured against the approved
prototype at 390 and 1400 px and changed to match: the row of identifiers to try, the start screen's
headings, a card for each result with "Not this one" or "Remove", the order the prototype lists results in, the
looking-up card, the failure sentences, the source notes, the year in a duplicate's link, the "Add all" bar, no
message left waiting after adding in place, a flat list in the dialog with its hairlines, and the line after
applying. The dialog keeps an accessible name the prototype lacks.
**ADR:** none — a record of what was ported.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md) and [planning-notes.md](planning-notes.md)) that no longer matches, what the code does instead, and why where history shows it.

### Adding what was found

- **"Add all" stops at the first add the catalogue refuses** (intake: "Every found result that is not flagged"; scenario 11 and FR-008). `addAll` in `literature/ui/static/literature/item-form.js` adds the unflagged found results one after another and stops when one is refused, opening that one in the editor with its problems against their fields (`quickAdd`, `review`), so the results after it stay in the list. `tests/test_ui/test_editor.py::TestBrowserFindBox::test_add_all_stops_at_the_first_refused_add` holds it.
- **Adding in place leaves no message for the next page** (D21's watch item: "each add queues a flash message (Add all of ten shows ten)"). `quickAdd` in `literature/ui/static/literature/item-form.js` posts `{"state": ..., "quick": true}`, and the add page's JSON post then saves without queueing a message (FS-012), as D25 records. `tests/test_ui/test_editor.py::TestBrowserFindBox::test_adding_a_result_in_place_leaves_no_message_for_the_next_page` holds it.
- **A result the chosen style cannot draw is shown by its title** (FR-005: "Each found result MUST be shown as a formatted citation"). `LookupView.found` returns `drawn: false` with no citation when `CitationFormatter.format` gives `None`, and `find_result.html` then shows the record's title in place of the citation.
- **Results are drawn by the formatter inside the lookup view** (Assumptions in the old spec: "through the one formatting view that also accepts a reference that is not saved yet"; research, "The code on `main` after the three merges": `ItemCitationDraftView`). `LookupView.found` in `literature/ui/views.py` calls `CitationFormatter().format(csl, style, get_language())` itself, in the user's stored style (`CitationPreferences.style_for`); the draft view is the editor's live citation (FS-012).

### The warning

- **A title shorter than nine characters is never matched** (the old edge case "A title shorter than a few words that happens to equal a stored title still raises the warning"). `title_key` in `literature/duplicates.py` returns nothing for a title shorter than `MIN_TITLE_LENGTH` (9), as [ADR 0038](../../docs/adr/0038-an-import-flags-entries-the-catalogue-already-holds.md) records: such a title ("Preface") names no single reference. `tests/test_duplicates.py::TestFindMatches::test_a_title_short_of_the_floor_never_matches`. The matcher is FS-003's.

### The check against the DOI

- **The check sits in the identifiers section, on the edit page of a stored reference** (research, "The code on `main` after the three merges": "`data-editor-seam="refill"` in the header"). `item_form.html` draws `<c-literature.refill-button>` as the aside of the "Links and identifiers" section and `<c-literature.refill-dialog>` after the editor's other dialogs, both only when the page edits a stored reference (`{% if item %}`); the header holds no seam (`tests/test_ui/test_views.py::TestEditorPageEditPage::test_the_page_header_holds_no_refill_seam`). The button shows while the form holds a DOI row the editor's own check accepts (`refillDoi`), and the server answers a form with none with a sentence (`RefillView.doi_of`).
- **The look landed in four components with underscored names** (research, "Planning notes, answered": "`find-box.html` and `find-result.html`; the refill dialog to `refill-dialog.html`"). The files are `literature/ui/templates/cotton/literature/find_box.html`, `find_result.html`, `refill_button.html` and `refill_dialog.html`, used as `<c-literature.find-box>`, `<c-literature.find-result>`, `<c-literature.refill-button>` and `<c-literature.refill-dialog>`.

### The limit and the contact address

- **The count is kept with `add` and `incr`** (D21: "the per-user count is a fixed window kept with `get` and `set`, since `incr` fails on the dummy, database and file caches"). `over_limit` in `literature/ui/lookup/service.py` creates the period's key with `cache.add` and raises it with `cache.incr`, so two lookups at the same moment are both counted; under the dummy cache, which keeps nothing, `incr` raises and the lookup is never limited. `tests/test_ui/test_lookup/test_service.py::TestLimit::test_under_the_dummy_cache_a_lookup_answers_and_is_never_limited` and `::test_under_the_database_cache_the_count_is_kept_and_the_limit_applies`.
- **The contact address must also fit in a request header** (D18: "`LOOKUP_CONTACT` (a string: an address or a web page …)"). `contact` in `literature/ui/lookup/config.py` also refuses a string holding a character outside Latin-1 or a control character, which a header cannot carry.
- **The checks have identifiers of their own** (FR-025, FR-026, D8). `check_lookup_settings` in `literature/ui/checks.py`, registered by `LiteratureUIConfig.ready`, reports a wrong `LOOKUP_CONTACT`, `LOOKUP_LIMIT` or `LOOKUP_LIMIT_PERIOD` as the errors `literature_ui.E001`, `E002` and `E003`, carrying the message the setting's reader raises, and an unset or empty contact address as the warning `literature_ui.W001`. Django runs the checks before it serves or migrates, so an error stops the site.

### Where things were assumed to be

- **The add and edit pages were rebuilt first** (research, "Assumptions checked": "their state on `main` today is the tabbed form"). The pages are the one-page editor of https://github.com/FAIR-DM/django-literature/issues/223 (FS-012); the permission behaviour checked there is unchanged.
- **The lookup is a package inside the web interface** (planning notes, "Reference lookup": "Should become `literature.lookup` … with the view in `literature.ui`"). D13 settled it: the code is `literature/ui/lookup/` (`recognise.py`, `sources.py`, `fetch.py`, `clean.py`, `service.py`, `reasons.py`, `config.py`), and `literature.ui.lookup` exports `look_up` and `split_paste`; the comparison is `literature/ui/refill.py`.
