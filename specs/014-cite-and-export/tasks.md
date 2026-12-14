# Tasks — FS-014 Cite and Export a Reference

**Branch**: `014-cite-and-export` · **Plan**: [`plan.md`](plan.md) · **Research**: [`research.md`](research.md)

Every task is test-first (Article I). Test modules mirror the source tree: the formatter's in
`tests/test_ui/test_citations.py`, the writers' in `tests/test_ui/test_exports.py`, the preference's in
`tests/test_ui/test_preferences.py`, the views' in `tests/test_ui/test_views.py`. The two stories run
in order from one commit to the next because both edit `views.py`, `urls.py` and `item_detail.html`.
Documentation ships in the story that introduces each name.

## Phase 2: User Story 1 — A reader copies a reference's citation in the style they need (P1)

### Group 1 — Style files and formatting

- [ ] T001 [US1] — The two dependencies and the seven style files. `pyproject.toml` and `uv.lock` already
  list `citeproc-py` and `django-object-preferences` in the `ui` extra. Add
  `literature/ui/static/literature/styles/README.md` naming each file's source, the style it is, and
  the licence (CC BY-SA 3.0, from the CSL project), and confirm the seven `.csl` files are in the
  built package (`tests/test_ui/test_packaging.py`: the wheel holds the seven files and their README).
  Add `citeproc-py = "citeproc"` and `django-object-preferences = "object_preferences"` to deptry's `package_module_name_map` in `pyproject.toml`, and run deptry once with the extra not installed; it passes.

- [ ] T002 [US1] — `literature/ui/citations.py`: `STYLES` (labels that are words wrapped for translation), `NUMBERED`, and the `CitationFormatter` class with `locale_for` and `format`
  (plan P-1, P-2, P-3). Tests: every reference in `demo/seed/catalogue.json` formats in each of the
  seven styles (SC-001); a title holding `<script>x</script> & more` comes out with the characters as
  text and no tag but a style's own (SC-008; assert the parsed tags, not a string); a reference with
  only a title, with no contributors, with no date and with a date held as text formats in every style;
  an entry in IEEE, Vancouver and Nature carries no list number and a title starting with a digit in
  APA keeps it; the in-text form of APA names the author and year and of IEEE is `[1]`; a style with
  no in-text form gives none; a reference no style rule reaches gives `None`; `Beowulf` (type
  `classic`) formats in Chicago through the parent-type retry; a style outside the seven raises;
  German active language gives German connecting words for a reference with three authors where a
  locale exists, and a language with no locale gives English; `en-us`, `en` and `de` choose en-US, en-US and de-DE, never de-AT or en-GB; Nature under a German active language keeps its own locale; the same style object formatting two
  different references in turn gives the same output as two fresh ones. Mutation to try after: drop
  the placeholder swap and watch the script-tag test go red.

### Group 2 — The preference and the views

- [ ] T003 [US1] — First the test harness: under `tests/settings.py` only (not the core-only settings), a small test app with a user model on `mvp.models.PreferencesMixin` and its migration, set as `AUTH_USER_MODEL`, and `object_preferences` in `INSTALLED_APPS`; it sits outside `tests.host`, which the core-only boot test loads. Then `literature/ui/preferences.py` (plan P-4). Tests: the registry holds the `citation` group for the user model with the seven choices in order; the reading classmethod returns `apa` for an anonymous user, for a user with nothing stored and for a stored value that is not one of the seven, and the stored value otherwise; a change saved for one user affects no other user.
- [ ] T004 [US1] — `ItemCitationView`, `CitationStyleView` and their routes `item-citation` and
  `citation-style` (plan P-5). Tests: the citation view answers the JSON shape for an anonymous client
  (FR-024 for citing, scenario 11), 400 for a style outside the seven, 404 for a missing reference,
  `drawn` false with empty text for a reference no style reaches (scenario 8); the style view stores for
  a signed-in client and the next `ItemDetailView` response carries that style, stores nothing for an
  anonymous client and answers 204, answers 400 for a style outside the seven, refuses a POST without
  a CSRF token when the client enforces them; saving failing (`store_style` raising) still answers
  with the page's style unchanged. The number of queries of the citation view, `ItemDetailView` and `ItemExportView` does not grow with the number of contributors (needs `select_related("name")` in `literature/converters.py`).

### Group 3 — The bar on the reference page

- [ ] T005 [US1] — The preview bar and toasts components, `citation.js`, the reference page's context and
  `item_detail.html`'s footer block (plan P-7, P-8). Ported from the prototype's `_preview_bar.html`
  (detail mode), `_toasts.html` and `cite.js`, with the classes they use added to
  `literature/ui/tailwind/index.css`. Tests, on the rendered page: it holds the citation and the
  in-text form drawn in APA for an anonymous client and in the stored style for a signed-in client;
  the select offers the seven styles in order with the current one selected; the in-text copy control is
  absent when the style gives none and the failure text replaces the citation, with no copy control,
  when the reference cannot be drawn; the header is a button with `aria-expanded` and a name; the copy
  buttons have accessible names; the confirmation region is a polite live region; the page's content
  and the bar are drawn in the `app.footer` block and django-mvp's own footer row is not; the citation
  is in the response body (no script needed); `citation.js` and the toast component are on the page; a
  title with a script tag is escaped in the page. Guard tests that list templates, static files or
  classes (see the search in the brief) are updated only where they enumerate the new files. The script's behaviour in a browser is T011's.

### Group 4 — Documentation and the demo

- [ ] T006 [US1] — Documentation for citing: `CHANGELOG.md` *Added* and *Changed* entries, the README
  Features line, `docs/ui/catalogue.md`'s new section (everything the plan's Docs section lists for
  citing and the preference), `docs/ui/displaying.md` (the `c-literature.preview-bar` and `c-literature.toasts` components, their attributes and how a project's own page uses them), and `docs/ui/installation.md` (the two packages, no further setup, the
  style files' licence). Run `makemessages` for `literature/locale/en` and commit the catalogue.
- [ ] T007 [US1] — The demo's seed holds the prototype's five references so every success criterion is measured on them; main's seed already carries them, so this feature adds none. Test: the seed still imports and the demo's checks (`tests/test_demo`) pass.

### Group 7 — The browser pass

- [ ] T011 [US1] — The script's behaviour in headless Chrome, once, on a spare port with a copy of the data: switching style redraws both texts without reload and saves for a signed-in person; a copied citation puts `text/html` with the italic tags and `text/plain` on the clipboard; folding is remembered across a reload and starts folded at 390 px and open at 1280 px; the end of a long page is not hidden behind the bar; every request the page makes while switching style, copying and folding goes to the site's own host (SC-006); after a copy the live region's text has changed; with `ClipboardItem` removed from the page, a copy still puts `text/plain` on the clipboard.

### Group 8 — Differences from the approved look

- [ ] T012 [US1] — The Export list is drawn as the prototype draws it: a card with a 1 px border, a white
  background, an 8 px radius and 16 px padding on all sides, and its helper line in the muted text
  colour at full opacity. Named class in `literature/ui/tailwind/index.css`, listed in `OWN_CLASSES`.
- [ ] T013 [US1] — The preference group's title reads "Citations", and the group sits where django-mvp
  places a group registered earlier when the registry offers an order; where it offers none, the demo's
  order is recorded in `decisions.md`.
- [ ] T014 [US1] — Copying the in-text form puts plain text only on the clipboard, as the prototype does.
- [ ] T015 [US1] — The formatter's differences from the prototype's processor that a reader sees:
  punctuation placed inside a closing quote in US English, curly apostrophes inside words, the title
  repeated after the date for a web page, "in press" repeated, the missing space in Vancouver's date,
  the doubled full stop after "et al." in Nature, Chicago's date range, given names written in full
  where the prototype writes them in full, and "Trans." lower-cased. Each is traced to its cause in
  citeproc-py or the style file and fixed in the formatter where the fix is general; one that cannot be is
  listed in `decisions.md` with the rule that causes it.

### Group 9 — The four remaining citation differences

- [ ] T016 [US1] — The four citation differences decision D23 leaves are fixed: a reference with no author
  does not repeat its title, a literal date is not printed twice, a conference date range reads as a range,
  and a name with `initialize="false"` is written in full. Each is traced to the step in citeproc-py that
  causes it and fixed on the style as parsed in memory or by a subclass of the processor's element that
  the formatter installs for its own use, never by a patch of the installed package and never by editing a
  shipped style file.

### Group 10 — Review fixes

- [ ] T017 [US1] — A date given as a span of years, and any other date citeproc-py raises on, draws a
  citation or reports that the style cannot draw one, never a server error: the formatter's date handling
  joins a range with the date element's own join, and `CitationFormatter.format` answers `None` for any
  exception the processor raises.
- [ ] T018 [US1] — A date range whose shown parts do not differ still draws its date.
- [ ] T019 [US2] — The BibTeX writer escapes text that looks like an entity once, so it reads back.
- [ ] T020 [US2] — The BibTeX and RIS downloads answer a reference whose date the import stored as raw
  date-parts.
- [ ] T021 [US1] — The bar's in-text attributes are empty when a style has no in-text form; the `ui`
  extra requires citeproc-py 0.13.1 up to 0.14; two preference tests that pin wording or repeat the
  library are removed; the script chains its style saves so they cannot overlap.
- [ ] T022 [US1] — Records match the branch: `decisions.md` says the copy fallback and the
  no-outside-request check were checked once in a browser, and why parsing a style on every request,
  the open citation and export routes and the formatter's private-use characters are left as they are;
  `docs/ui/catalogue.md` says the CSL JSON download carries every stored CSL field, including those the page
  does not show.

### Group 11 — Title case follows CSL 1.0.2

- [ ] T023 [US1] — `text-case="title"` follows the CSL 1.0.2 title case rules in every style: the stop
  words of the specification's `stop-words.json` (including multi-word ones and the elided `d'`) stay
  lowercase unless first, last or after a colon, and each part of a hyphenated word is capitalised. Fixed
  inside `literature.ui` on the parsed style, never in the installed package.

### Group 12 — Review fixes for the title case rules

- [ ] T024 [US1] — A string written wholly in capitals is left as written, stop words included; a lone plain
  hyphen or dash between spaces counts like a colon; the stop words "v.", "vs." and "vis-à-vis" match; the
  title case code is one class rather than five module functions; the stop-word file is read as UTF-8; the
  docs and `decisions.md` say what the code does.

## Phase 3: User Story 2 — A reader downloads a reference for their reference manager (P2)

### Group 5 — The writers

- [ ] T008 [US2] — `literature/ui/exports.py`: the `ItemExport` class with the three writers and the file name (plan P-6). Tests: for every reference in the demo seed the CSL JSON text imported back through the
  package's CSL JSON import gives equivalent CSL JSON under the round-trip guarantee (SC-004); the
  BibTeX and RIS texts are read by the package's own BibTeX and RIS formats with no entry refused, and
  the entry keeps its title, its contributors in credited order and its year (SC-005); unknown
  identifier types stay under `custom` in the CSL JSON text; a title with braces, ampersands and
  non-ASCII letters survives each format; the file name method makes a key with slashes, spaces, dots
  and non-ASCII characters safe, keeps the format's extension, and falls back to a generic name for a
  key of only unusable characters.

### Group 6 — The download view and the Export list

- [ ] T009 [US2] — `ItemExportView` (reading its formats from `ItemExport`) and the `item-export` route, the Export section at the top of the
  reference page's sidebar, and the toast on a download click (plan P-5, P-7). Tests: each of the
  three formats answers 200 for an anonymous client with an attachment disposition, the file name from
  the citation key and the right content type; any other format answers 404; a missing reference
  answers 404; the body is the writer's output for that reference; the sidebar carries the three links
  in order BibTeX, RIS, CSL JSON, each an ordinary link to the route, and nothing else on the page links
  to a download; the links are present in the response for a client without JavaScript. In headless
  Chrome, once: a click on each link downloads one file and shows the confirmation, and every request made goes to the site's own host (SC-006).
- [ ] T010 [US2] — Documentation for exporting: the CHANGELOG entry, the `docs/ui/catalogue.md` text on the
  three downloads and their file names, and the README line extended to say it. Run `makemessages`.
