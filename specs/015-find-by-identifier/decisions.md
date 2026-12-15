# Decisions: Find a Reference by Its Identifier

Every place the issue and the prototype were silent, and what this specification chose. Each was
resolved without asking, from the issue (#218), the prototype's recorded decisions (#213) and the
code on `main`.

## D1 — The two stories are one feature, with a third for the developer

Finding a reference to add and checking a stored record against its DOI use the same lookup, and
the prototype's split (#213, "How it is built") joins them in one specification. The settings a
site needs (a contact address, a per-user limit) are something a developer does, not an editor, so
they are a story of their own (Story 3) rather than scenarios under an editor's story: the
specification has to say who each part is for.
**ADR:** none — about how the work is divided into stories, nothing downstream inherits it

## D2 — Who may look up

The prototype's lookup asks for permission to add references, which would leave a user who may
change references but not add them unable to use the check on the edit page they can reach. The
specification allows a lookup to anyone holding either permission, each from the page that needs
it (FR-018). A visitor who is not signed in is sent to sign in and a user without permission is
refused, as every writing page already does (ADR 0036; checked on `main`: the add page answers 302
to the sign-in page for a visitor, 403 for a user without `add_item`, and the edit page answers 403
to a user holding only `add_item`).
**ADR:** none — follows ADR 0036, nothing new

## D3 — "Add all" leaves flagged results out

The prototype's "Add all" adds every found result with no duplicate warning and leaves the flagged
ones in the list. Kept: a batch never adds a reference the editor was warned about without looking
at it, and each flagged one is still addable on its own.
**ADR:** none — local to the add page

## D4 — What the duplicate warning matches

The issue names DOI, ISBN, PubMed id and exact title. The prototype also compared titles with
punctuation and accents stripped, which is looser than "exact"; the specification does not, since
looser matching is #214 and the maintainer decided exact matching is enough for now (#213, 2026-12-12).
"Exact" still ignores what cannot make two references different: letter case in a DOI (DOIs are
case-insensitive, and `main` stores a DOI with the capitals it was given), hyphens and spaces in an
ISBN (`main` stores an ISBN as written), and letter case and surrounding spaces in a title. The
matching itself is built for the import pages (#221), which match DOI and title; this feature
extends it to ISBN and PubMed id rather than building a second one.
**ADR:** none — the matching rule is recorded by ADR 0038 and the code

## D5 — The comparison uses the form as it stands

The prototype compares with the form, not the stored record, and looks up the DOI currently in the
form. Kept: what the editor sees is what is compared, and a DOI just typed can be checked before
saving. Values the registry does not hold are never listed, so the check can only add or replace,
never empty.
**ADR:** none — local to the check against the DOI

## D6 — A contributor list is replaced, not merged

Applying a role's contributor list replaces that role's list in the registry's order, as the
prototype does. Merging two lists would need name matching, which the package deliberately does
not do (names are never merged).
**ADR:** none — local to the check against the DOI

## D7 — What counts towards the limit

Every line that needs an outside service counts, cached or not: the limit is then predictable from
what the editor did, and a site that wants a higher limit sets one. A pasted BibTeX or RIS entry is
read locally and does not count. The limit's default and period are chosen at planning and
documented; the specification does not fix a number.
**ADR:** none — local to this feature's limit

## D8 — A missing contact address warns, never blocks

The registries ask for a contact address, but Article X asks that defaults work out of the box.
Lookups run without one, and a system check warns when the front end is installed and the address
is unset, so a developer finds out before a registry throttles the site.
**ADR:** none — a system check warning, nothing downstream inherits it

## D9 — Pasted BibTeX and RIS go through the configured formats

The issue says the package's own BibTeX and RIS readers. A site that removes a format from its
configured formats has said it does not read that format, and the import page already follows that
list; the add page follows it too, and says so on the line when a format is not read.
**ADR:** none — follows the import page's configured formats

## D10 — How a paste is split

As on the prototype: a paste that starts with a BibTeX or RIS entry is read as entries, one result
each; anything else is one identifier per line, and a repeated line gives one result. A paste
mixing the two reads every line as an identifier, so the BibTeX lines say they are not something
the page can look up. That keeps the rule simple to explain; nobody is expected to mix them.
**ADR:** none — recorded by the ADR for D12

## D11 — No Python lookup API is promised

The lookup is built where the import formats live (`planning-notes.md`), but the specification
promises a developer nothing beyond the two settings. Whether the lookup is a documented public
API is a planning decision; if it becomes one, it is documented under Article VI.
**ADR:** none — promises nothing

## D12 — A new ADR for reading pasted lines

ADR 0029 says the package never looks at a file to work out its format. Recognising a pasted line
from its content is the same act on a smaller input, so the specification records the exception in
an ADR rather than leaving the rule to be read narrowly. ADR 0039 (merged with the import pages, #232) supersedes ADR
0029 for files; this feature's ADR scopes that rule to uploaded files and records why
a pasted line is different: each result names what the line was read as, before anything is stored.
**ADR:** docs/adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md

## D13 — The lookup lives in `literature.ui.lookup`, not a core module

The planning notes suggested `literature.lookup` beside `literature.importers`. Not adopted: the
README rule this feature rewrites says `literature.ui` looks a reference up, the core stays free of
anything that opens a connection, and nothing outside the front end needs the lookup (D11 promises no
Python API). The recognising, cleaning, fetching and source code sits in one package under
`literature/ui/lookup/`; the BibTeX and RIS reading still goes through the core's configured formats.
**ADR:** none — where the code sits, nothing downstream inherits it

## D14 — One matcher, extended by what it compares, not copied

`literature.duplicates` already matches a DOI and an exact title (ADR 0038). It gains the ISBN and the
PubMed id and a function that returns every match, not the earliest alone, because the warning links
to each. The import pages keep their behaviour: they ask for a DOI and a title only, since ADR 0038
and the import's scenarios say exactly that, and widening what an import flags is a change to those.
The add page asks for all four.
**ADR:** none — local to the matcher and its two callers

## D15 — The server splits the paste and computes the differences

The prototype split a paste into lines and compared the form with the registry's record in the
browser. Here the server does both, so the rule that a paste starting with BibTeX or RIS is entries
and anything else is lines (D10), and every difference the check lists (FR-014), are written once
and tested in Python. The browser asks to split a paste, asks for each item one at a time so each
shows as looked up independently, and applies the rows it is given. What a person sees and does is
unchanged.
**ADR:** none — where a rule is computed, the behaviour is the spec's

## D16 — A lookup asks for the permission of the page it is made from

The add page's lookup asks for `literature.add_item` and the edit page's check for
`literature.change_item`, as two routes. A user with only one permission can reach only the page that
permission opens, so each route needs only its own (FR-018, D2).
**ADR:** none — follows D2 and ADR 0036

## D17 — Outside pages are fetched with the standard library, connecting to the address that was checked

A page an editor names is fetched with `http.client`, one request at a time, redirects followed by
hand up to a cap. The host is resolved once, every address it resolves to is checked, and the
connection is made to that checked address, so a name that answers differently a second time (DNS
rebinding) cannot reach a private one. No new dependency is added: the front end already needs none
to read a page's tags (`html.parser`), and an HTTP client library would still need this connection
code to pin the address.
**ADR:** docs/adr/0043-lookups-contact-only-public-addresses-they-have-checked.md

## D18 — The lookup limit and the contact address

Settings, all optional, under `LITERATURE`: `LOOKUP_CONTACT` (a string: an address or a web page,
sent in the user agent), `LOOKUP_LIMIT` (a positive integer, default 60) and `LOOKUP_LIMIT_PERIOD`
(a positive integer of seconds, default 3600). The count is kept in the site's cache, per user, so a
site without a shared cache limits per process. The registries' own limits are well above 60 an hour
for one person pasting by hand; a site that imports more raises it.
**ADR:** none — configuration with defaults, nothing downstream inherits it.

## D19 — The edge case about a reference being its own duplicate is dropped

The check against the DOI never shows a duplicate warning and the add page has no reference being
edited, so the edge case "the reference being edited is never reported as a duplicate of itself" had
nothing to apply to. It is removed from `spec.md`.
**ADR:** none — a deleted sentence.

## D20 — What the day's cache keeps

The cache holds a found record and a registry's definite "no such record" (a 404 or 410) for a day. It
never holds a timeout, a refused connection or a server error, so a registry that was briefly down is
asked again on the next paste. A cached answer still counts towards the limit (D7).
**ADR:** none — local to the lookup.

## D21 — What the design review changed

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

## D22 — An organisation a registry names is stored as a literal name

Crossref gives an organisation author as `{"name": …}`; the catalogue's converter reads only `literal`, so a
result with such an author could not be added (the add answered 400 against the contributor's family name). The
cleaner now turns a name object that names an organisation and no person into `{"literal": …}`. The test that
said names are kept as they came (added with the cleaner earlier in this feature) now excludes that case, and a
test of its own covers it.
**ADR:** none — local to the cleaner.

## D23 — The tests that held the find and refill seams empty are replaced

`tests/test_ui/test_views.py` held two tests asserting the find seam and the refill seam are present and empty,
written so the seams would be noticed until this feature filled them. The seams now hold the find box and the
check button, so the tests are replaced by page tests that the box is there for a user who may add and absent
on the edit page, and that the button is in the refill seam on the edit page and absent on the add page.
**ADR:** none — a test written to wait for this feature.

## D24 — Linking a name by its spelling when several are stored

`get_or_create` on a name raised `MultipleObjectsReturned` once two stored names shared a spelling, which the
package allows (names are never merged), so looking up a DOI that was already stored twice answered 500. The
converter now links the earliest stored name with that spelling, as the duplicate matcher already names the
earliest stored reference. The importers share the converter and behave the same. A lookup also never answers 500:
a record the editor's state cannot be built from becomes a result saying it could not be read.
**ADR:** none — a correction in the converter's lookup of a name.

## D25 — Where the approved screens were followed

The find box, its results, the check button and the comparison dialog were measured against the approved
prototype at 390 and 1400 px and changed to match: the row of identifiers to try, the start screen's
headings, a card for each result with "Not this one" or "Remove", the order the prototype lists results in, the
looking-up card, the failure sentences, the source notes, the year in a duplicate's link, the "Add all" bar, no
message left waiting after adding in place, a flat list in the dialog with its hairlines, and the line after
applying. The dialog keeps an accessible name the prototype lacks.
**ADR:** none — a record of what was ported.
