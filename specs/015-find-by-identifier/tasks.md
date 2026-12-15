# Tasks — FS-015 Find a Reference by Its Identifier

**Branch**: `015-find-by-identifier` · **Plan**: [`plan.md`](plan.md) · **Research**: [`research.md`](research.md)

Every task is test-first (Article I). Test modules mirror the source tree: `literature/ui/lookup/<module>.py`
is tested in `tests/test_ui/test_lookup/test_<module>.py`, `literature/ui/refill.py` in
`tests/test_ui/test_refill.py`, the views in `tests/test_ui/test_views.py`, the matcher in
`tests/test_duplicates.py`. No test reaches the network: the fetch function's resolver and connection
are the one seam a test replaces, and every source is tested on recorded answers in
`tests/data/lookup/`. The stories run in order from one commit to the next because they share
`views.py`, `urls.py`, `item_form.html`, `item-form.js` and the stylesheet. Documentation ships in
the story that introduces each name.

## Phase 2: User Story 3 — A developer sets how lookups identify themselves and how often an editor may look up (P3)

### Group 1 — The settings, their check and their documentation

- [ ] T001 [US3] — `literature/ui/lookup/config.py` and the package's `__init__.py` (plan P-10): `contact()`,
  `limit()`, `period()` read `LITERATURE["LOOKUP_CONTACT"]` (default empty), `["LOOKUP_LIMIT"]` (default 60) and
  `["LOOKUP_LIMIT_PERIOD"]` (default 3600) on every call. Tests: each default; a contact that is not a
  string, a limit or period that is not an integer above zero (a bool, zero, a negative, a float, a
  string) raises `ImproperlyConfigured` naming the key; `LITERATURE` that is not a dict raises naming
  `LITERATURE`; a value changed with `override_settings` is read at once.
- [ ] T002 [US3] — `literature/ui/checks.py`, registered when `literature.ui` is ready (plan P-10). Tests,
  through `django.core.checks.run_checks`: `literature_ui.W001` names `LOOKUP_CONTACT` when it is unset or
  empty and is absent when it is set; `literature_ui.E001`, `E002`, `E003` each carry the message `config` raises for
  `LOOKUP_CONTACT`, `LOOKUP_LIMIT` and `LOOKUP_LIMIT_PERIOD` given one wrong value, and are absent for valid values
  (the rules themselves are T001's).
- [ ] T003 [US3] — Documentation and the demo for the settings: `docs/reference/settings.md` (the three
  keys, type, default, what a wrong or missing one does, and the `literature_ui.W001` warning and `E001`–`E003` errors), `docs/ui/installation.md` (the contact address and the
  services a site must be able to reach), the demo's settings set `LOOKUP_CONTACT`, the `CHANGELOG.md`
  *Added* entry for the settings and the check. Test: the demo's checks pass with no warning
  (`tests/test_demo`).

## Phase 3: User Story 1 — An editor finds a reference by an identifier and adds it (P1)

### Group 2 — Recognising a line and cleaning a record

- [ ] T004 [US1] — `literature/ui/lookup/recognise.py` and `reasons.py` (plan P-1). Tests: every accepted
  form of each kind (a bare DOI, `doi:` prefix, doi.org and dx.doi.org links; arXiv bare, prefixed and as
  a link; ISBN-10 and ISBN-13 with hyphens, spaces and prefix, `X` check digit; PubMed bare and `PMID`
  prefix; `http`, `https` and `www.` addresses; a doi.org address as `doi`); an ISBN-shaped run with a bad
  check digit and a five-digit number below the PubMed floor are not an ISBN; a line of prose is
  unrecognised; a paste beginning with `@article{` and one beginning with `TY  -` are one `entry`
  item; a paste of three lines gives three items in order; a repeated line gives one; a paste mixing a BibTeX
  line among DOIs gives every line as a line; blank lines are dropped. Every reason in `reasons.py` is a
  translatable sentence and the reasons named by FR-010 are all present.
- [ ] T005 [US1] — `literature/ui/lookup/clean.py` (plan P-3). Tests on recorded records: Crossref's
  `journal-article`, `book-chapter`, `proceedings-article`, `posted-content` map to the matching CSL
  types; counts, licences, funders, reference lists and links are absent from the result; a title with
  `<i>` tags and an abstract in JATS come out as plain text with entities decoded; a record with an
  unknown key and one with no title do not raise; a name object, a date-parts date and a DOI are kept
  as they came. Mutation to try after: stop stripping tags and watch the markup test go red.

### Group 3 — The one outside request

- [ ] T006 [US1] — `literature/ui/lookup/fetch.py` (plan P-2). Tests with the resolver and connection
  factory replaced: each non-public address form listed in P-2 is refused without a connection being made;
  a host resolving to one public and one private address is refused; a public host redirecting to each
  non-public form is refused at the redirect; the connection is made to the checked address when a second
  resolution would answer differently; a sixth redirect, a body over the cap and a stalled read each stop with
  their own reason; a scheme other than http or https and a port other than 80 or 443 are refused;
  the request carries the user agent with the contact when set and without it when unset; a 6th hop, the total deadline (a body trickling in with the clock advanced past it), a resolver failure and a TLS
  failure each stop with their own reason; the real connection class opens its socket to the checked address, never
  the host name, wraps TLS with `server_hostname` equal to the host and sends `Host`; when the first address refuses
  the second is connected to; `64:ff9b::7f00:1`, `::127.0.0.1` and `100.64.0.1` are refused; a 404 and a 410
  give the not-found reason, other statuses the not-answered reason.

### Group 4 — The sources and the service

- [ ] T007 [US1] — `literature/ui/lookup/sources.py`, the registry sources (plan P-4): `doi`, `arxiv`,
  `isbn`, `pubmed`. Tests on recorded answers through the replaced fetch: a DOI answer is cleaned and keeps
  its DOI; a DOI with `<`, `>` and `#` is requested encoded; a Crossref record with a list-valued ISSN and container-title
  comes out with one value each; an arXiv id is asked for as the DOI arXiv registers and gains the arXiv address; an Open Library
  answer gives a book with title, authors, publisher, year and ISBN and one with fewer fields still gives a book; a
  PubMed summary with a DOI is answered by the DOI registry and keeps the PubMed id, one without gives a
  record from the summary with the PubMed id; a DOI whose answer holds no title finds nothing with the
  no-citation-data reason; an unknown DOI, ISBN and PubMed id each find nothing with the not-found reason; a service that
  does not answer gives the could-not-reach reason.
- [ ] T008 [US1] — `sources.py`, the page and the pasted entry (plan P-4): `url` and `entry`. Tests: a page
  with `citation_*` tags gives a record from them and one with only Open Graph from those and one with
  only a title from that; tags naming a DOI are answered by the DOI registry; a page with no title finds
  nothing, saying so; a page larger than the cap and a non-HTML answer find nothing, saying the page
  could not be opened; the accessed date is today; a BibTeX entry and an RIS entry are read by the
  configured format of that name with `fetch` never called (assert it is not); a paste of three entries
  gives three records; a format removed from `LITERATURE["BIB_FORMATS"]` gives the does-not-read-that-format
  reason; an entry that does not parse gives the could-not-read reason.
- [ ] T009 [US1] — `literature/ui/lookup/service.py` and the package's `look_up` and `split_paste` (plan
  P-5). Tests: a second ask for the same identifier, by a different user, makes no second outside request (SC-007) and the same DOI in another
  letter case shares the answer; a cached answer still counts towards the limit;
  a pasted entry never counts; at the limit the outcome is the limit reason naming when to try again
  and the source is not asked; a timeout is not cached and the next ask goes out again; a registry's
  not-found is cached; the count restarts in the next period; under the dummy cache a lookup still answers and is never limited; under the
  database cache the count is kept and the limit applies.

### Group 5 — The matcher and the views

- [ ] T010 [US1] — `literature/duplicates.py` (plan P-6). Tests: a DOI matches ignoring case and link or
  `doi:` prefix; an ISBN matches ignoring hyphens and spaces, with a stored `978-0-262-03384-8` found by
  `9780262033848`; a PubMed id matches; a title matches exactly ignoring case and surrounding spaces and
  one shorter than the floor never matches; `find_matches` returns every matching reference, each once,
  DOI matches before ISBN before PubMed id before title; `find_duplicates` still returns one match and
  never matches an ISBN or a PubMed id, so the import pages' tests pass unchanged.
- [ ] T011 [US1] — `LookupSplitView` and `LookupView` and their routes (plan P-7). Tests: a visitor is
  redirected to sign in and a signed-in user without `add_item` gets 403 on both; a user holding only
  `add_item` gets answers; a POST without the CSRF token is refused when the client enforces them; a body
  that is not JSON or has no `text` is 400; a split of three lines returns three items with their kinds; a record whose identifier the catalogue refuses (a list-valued ISSN left as is, an ISBN with a bad check digit) is shown with
  that identifier as a row and adding it posts back 400 with the problem against its field; a record with an unknown type is
  a missed result; a found
  result carries `state` with a citation key made from the first author and year, the citation as
  markup and text, the type label, the source label, and no duplicates when none match; a result that
  matches a stored reference by DOI, by ISBN, by PubMed id and by title carries a link to each; a
  record whose title is `<script>x</script>` comes out in the JSON as text with the tag removed; a
  missed result carries a reason code and a sentence; a pasted block of three entries gives three
  results; the stored style of the signed-in user draws the citation; for each recorded source answer (DOI, arXiv, ISBN, PubMed, page,
  BibTeX, RIS) the result's `state` posted as JSON to `literature:item-create` answers ok and `to_csl_json` of the stored
  reference has the result's title, type, DOI or ISBN and first author (SC-002).

### Group 6 — The page and the script

- [ ] T012 [US1] — The find box and a result as Cotton components, the seam and the stylesheet (plan P-8),
  ported from the prototype's `editor.html` start screen: `find_box.html`, `find_result.html`, the
  `data-editor-seam="find"` filled in `item_form.html` on the add page only, three URLs added to
  `EditorConfig.build()`, the classes the new markup writes added to `literature/ui/tailwind/index.css`.
  Tests on the rendered page: the box is on the add page for a user who may add and absent on the edit
  page; every control has an accessible name; the results region is a polite live region; the three URLs are in the
  editor's configuration. Escaping is T011's (fields come as text) and the formatter's. No test of wording or layout.
- [ ] T013 [US1] — `item-form.js`: `find`, `lookup`, `quickAdd`, `addAll`, `review`, `remove` on
  `literatureEditor` (plan P-8), ported from the prototype's `editor.js`. Each entry shows as looking
  up until its answer arrives, the others carrying on; a pasted line repeated is one entry; Add all adds
  every found entry that carries no warning, one after another; a failed add opens the editor filled in
  with the errors against their fields. `node --check` passes on the file; the editor's existing tests
  pass. Browser tests marked `e2e` in `tests/test_ui/test_editor.py`, with the lookup routes answered by recorded JSON
  through `page.route`: Add all posts only the unflagged results; a 400 from the add post opens the editor with the error at
  its field.

### Group 7 — Documentation for finding a reference

- [ ] T014 [US1] — Documentation: ADR 0042 and ADR 0043 with their rows in `docs/adr/index.md` (plan P-10,
  next free numbers on `origin/main`), the README's *Scope & philosophy* line and a Features line,
  `docs/ui/add-and-edit-form.md`'s section on finding a reference, `docs/ui/displaying.md` (the `c-literature.find-box` and `c-literature.find-result` components), `docs/reference/api/ui.md`, `CONTEXT.md`'s
  terms, the `CHANGELOG.md` *Added* entry for finding a reference, `makemessages` for `literature/locale/en`
  with the catalogue committed. Test: the documentation test and the ADR number check pass.

## Phase 4: User Story 2 — An editor checks a stored reference against its DOI (P2)

### Group 8 — The comparison and its view

- [ ] T015 [US2] — `literature/ui/refill.py` (plan P-9). Tests: a form with an empty field the record holds
  gives a ticked row; a differing field an unticked row; a field the record lacks gives no row, so
  nothing offers to empty one; a differing type, a date slot, an identifier type and each contributor
  role each give a row; a role's row carries the registry's names in order; an identical form and record give no
  rows; whitespace and a date's parts compare by value, not spelling.
- [ ] T016 [US2] — `RefillView` and its route (plan P-7). Tests: a user holding only `change_item`
  gets an answer and one holding only `add_item` gets 403; a visitor is redirected to sign in; a form
  with no valid DOI gets a sentence and no lookup is made; the DOI typed in the unsaved form is the one
  looked up; the check counts against the limit and at the limit says so; an unknown DOI, an unreachable
  registry each give a sentence; an identical record gives `rows` empty.

### Group 9 — The button, the dialog and the script

- [ ] T017 [US2] — The comparison dialog and the button as a Cotton component in
  `data-editor-seam="refill"`, `refillFromDoi` and `applyRefill` in `item-form.js` (plan P-8), classes in the
  stylesheet, ported from the prototype's refill dialog. Tests on the rendered page: the button is offered on
  the edit page and not on the add page, every control has an
  accessible name, the dialog's result region is a polite live region. The refill route writes nothing (`Item.objects.count()` unchanged after a call). Browser tests marked `e2e` in
  `tests/test_ui/test_editor.py` with the route answered by recorded JSON: applying replaces the chosen role's rows,
  fills ticked rows only, and makes no POST to the add or edit URL; the button shows and hides as the form's DOI becomes
  valid and invalid (SC-006).

### Group 10 — Documentation for the check

- [ ] T018 [US2] — Documentation: `docs/ui/add-and-edit-form.md`'s section on checking against the DOI,
  `docs/ui/displaying.md` (the `c-literature.refill-dialog` component),
  `CONTEXT.md`'s *Difference*, the `CHANGELOG.md` *Added* entry for the check and the README Features line.
  Test: the documentation test passes.

## Fixes found while building

- [ ] T019 [US1] — `clean_csl` keeps an organisation a registry gives as `{"name": …}` as a literal name, so a result
  with an organisation author can be added. Tests: the cleaner's own test, and the DOI and PubMed results added
  through `literature:item-create` (T011).

- [ ] T020 [US1] — Mutation pass over the tests this feature added: 58 breakages tried, 7 survivors strengthened, 4
  equivalent ones named.

## Differences from the approved look

### Group 11 — Finding a reference matches the approved screens

- [ ] T021 [US1] — The find box, its results, "Add all" and the note above the form read and sit as on the approved
  add page: the row of identifiers to try under the box; the start screen's heading, sub-heading and "or enter it
  yourself" divider; the box with a shadow and each result its own card below it; "Not this one" as an icon button on
  a found or possible-duplicate result and "Remove" on a failed one; the list in the order the approved page gives;
  the looking-up card with its grey bars and the line as typed; the Find button stretching beside a tall box; the
  "Add all" bar right-aligned under the cards; the buttons of a result not wrapping on a phone more than the approved
  page does; no scroll jump after removing or adding a result; the source note naming the registry ("from Open
  Library") and the note above the form worded as approved; the duplicate link carrying the year; adding a result in
  place leaves no "Added to the catalogue." message waiting on the next page. Tests on the rendered page and e2e
  tests for the behaviour (order, removal, scroll, no leftover message); nothing about wording or layout.
- [ ] T022 [US1] — A lookup never answers 500: a found record that makes the editor's state fail (two stored names with
  the same spelling, as after adding a duplicate anyway) gives the could-not-be-read sentence at worst, and the cause
  of that failure is fixed so the result is shown. Failure sentences say which kind of record is missing ("No DOI … is
  registered", ISBN, PubMed id) and the sentence for a line that is nothing to look up lists what can be pasted. A
  registry's `URL` that only repeats the DOI link, and the title element inside a JATS abstract, are not kept; an ISBN
  result carries no catalogue address in its citation; each source label names its registry and a pasted BibTeX or
  RIS entry is labelled by its format. Tests for each, at the cleaner, the source and the view.

### Group 12 — The check against the DOI matches the approved screens

- [ ] T023 [US2] — The "Check against the DOI" button sits where the approved page has it; the dialog is one flat list of
  rows with a hairline between rows, fits the window with Close and Apply visible without scrolling the page, opens
  without moving the page's scroll, keeps the accessible name it has; the line after applying reads "N changes
  applied. Save to keep them." Tests for what a test can say (the dialog is named, opening leaves the window's scroll
  where it was, Close and Apply are inside the viewport at 390 and 1280 px, the rows carry no group headings);
  nothing about wording of the rows or widths.

### Group 13 — The check button and the dialog's height

- [ ] T024 [US2] — "Check against the DOI" sits in the heading row of the "Links and identifiers" section, beside its
  heading, as on the approved edit page and as the specification says ("when the editor looks at the identifiers
  section"); the empty slot in the page header is removed. The dialog is as tall as the approved one (695 px at 1400
  wide, 715 px at 390). Tests: the button is in the identifiers section on the edit page and on neither the add page nor
  a form without a DOI; the dialog's height is measured at the browser pass, not asserted.

- [ ] T025 [US1] — A server that answers with `Connection: close`, as the registries do, is read to the end: the
  body is read through the answer itself, never through a connection that has already let its socket go. Test:
  an answer with that header comes back whole; checked once against the live registries.

### Group 14 — Three remaining differences from the approved screens

- [ ] T026 [US1] — A JATS abstract's paragraphs are joined with one space, as the approved page joins them. The note
  above the form after "Check and edit first" wraps as the approved note does on a phone (three lines for the ISBN
  note at 390 px, not two). A registry that does not answer is reported as "The DOI service did not answer. Try again in
  a moment." (the service named by the kind of line: DOI, ISBN, PubMed or arXiv). Tests for the abstract and the
  sentences; the note's wrapping is measured at the browser pass, not asserted.

### Group 15 — Review fixes

- [ ] T027 [US1] — The whole fetch stops at its deadline, whatever the server is sending: a timer shuts the connection's
  socket when the deadline passes, so the status line, the headers, the body and a chunked trailer are all cut, and
  the error that follows is reported as timed out. Test: a fake server that sends one byte per read while the clock
  advances stops with the timed-out reason; it fails when the timer is removed.
- [ ] T028 [US1] — Splitting a paste is linear in its lines (a set of lines already seen beside the list). Test: 20,000
  distinct lines split in well under a second.
- [ ] T029 [US1] — A web page's record holds at most 100 authors, so a page with thousands of author tags cannot make a
  lookup run thousands of queries; a registry's record is kept whole. Test: a page with more author tags than the limit
  gives exactly the limit; fails when the slice is removed. Documented on the lookup's reference page.
- [ ] T030 [US1] — The guide pages describe the shipped page: the check button in the identifiers section's heading
  row, the dialog's rows as one list, no `refillGroups`, and the signature of the body reader.
- [ ] T031 [US1] — The per-user count is taken atomically (`add` then `incr`), so a burst of lookups cannot pass the
  limit; the dummy cache, which cannot count, never limits. Test: two lookups whose reads would see the same count
  still count two; fails under get-then-set.
- [ ] T032 [US1] — The address check refuses `::ffff:0:0/96` embeddings of a private IPv4 address and `fec0::/10`. Tests:
  `::ffff:0:a00:1` and `fec0::1` are refused; each fails when its line is removed.
- [ ] T033 [US1] — A DOI, ISBN or PubMed lookup that fails in transport says the service did not answer, not that a page
  could not be opened; a contact address that cannot be sent in a request header (a character outside Latin-1, a
  control character) is refused at start-up naming the key. Tests for both.

### Group 16 — A review fix for the check against the DOI

- [ ] T034 [US2] — The check against the DOI compares DOIs ignoring letter case, so a stored `10.1000/ABC` is not offered
  a change to `10.1000/abc`. Test: such a pair gives no row.
