# FS-011 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/014-cite-and-export/spec.md (its Clarifications: every intake and clarification-scan question, and the clarification scan's opening line; and its "Rules this changes" section)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/014-cite-and-export/decisions.md (all of it: the opening and D1 to D26)

Each section below keeps its own D-number, and the D-, FR-, SC-, US-, DR- and T-numbers it cites belong to old specification 014, citing and exporting a reference, which is now this specification. A DR-number names a finding of the design review of its plan, and a T-number a task in its task list; neither `plan.md` nor `tasks.md` is carried over. Where the text names "`main`" it means this repository's main branch at the time. Bare issue numbers (#222) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`. The clarifications, which were 014's questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## What the feature is, and who it is for

From 014, the opening of its decisions.

Every place the issue was silent and this specification chose a reading. Each is self-resolved:
the maintainer handed the specification over and asked for no questions, so each records what was
ambiguous, what was chosen and why it is defensible.

From 014, clarification session 2026-12-14 (intake).

- Q: Who is this for, and what do they do? → A: Anyone who can open a reference's page, signed in or not. Today that is anyone: the reference page asks for no permission. They copy the reference's citation in one of seven styles, or its in-text form, or download the reference as a file for a reference manager.

- Q: Is the full reference page redesign part of this? → A: No. The title block, "Find it", the completion prompt and the related lists are issue #222, a later pull request. This feature adds the preview bar and the Export list to the page as it stands. The editor's use of the preview bar is issue #223.

From 014.

### D1. The interpretation is taken as confirmed

**Ambiguous:** none in substance. The issue, the prototype on `prototype-reference-pages` and the
maintainer's decisions on issue #213 agree on what the feature does.
**Chosen:** a reader on a reference's page copies its citation in one of seven styles, or its
in-text form, and downloads it as BibTeX, RIS or CSL JSON; a signed-in reader's style is kept as a
preference. Two stories, one per thing a reader sets out to do: cite, and download. Remembering the
style, folding the bar and the failure states are scenarios under the first.
**Why:** the stories name the reader and what they do. Remembering a style is not something a person
sets out to do on its own; it is a setting of citing.
**ADR:** none — the reading of the issue, nothing downstream inherits it

### D2. Anyone who can read the page can cite and export

**Ambiguous:** whether citing needs a sign-in.
**Chosen:** no. `ItemDetailView` on `main` asks for no permission (ADR 0036 put only writing behind
permissions), and the prototype shows the bar to a reader who is not signed in.
**ADR:** none — follows ADR 0022, which already makes the front end's pages open

### D15. The roadmap link is R7, in part

**Ambiguous:** the issue's footer says `Roadmap: —`.
**Chosen:** the spec's header says the feature advances R7 for a single reference. R7 ("Citation
and bibliography rendering") covers items and reference lists; this feature renders one item, and
list export and bibliographies stay with R7.
**ADR:** none — a roadmap note

### D14. Success criteria are measured on the demo's existing seed data

**Chosen:** every success criterion is measured on the reference page this feature changes, over
`demo/seed/catalogue.json` (35 references), or on the downloads this feature produces. None depends
on a page another issue builds.
**ADR:** none — scopes this feature's success criteria

## Where the citation and the downloads appear

From 014, clarification session 2026-12-14 (intake).

- Q: Where does the citation appear? → A: In a preview bar along the foot of the window on the existing reference page, as on the prototype. It holds the style choice, the formatted citation with a copy button, and the in-text form with its own copy button. It is the only place on the page a citation is copied from.

- Q: Where are the downloads? → A: In an "Export" list in the reference page's existing sidebar, offering BibTeX, RIS and CSL JSON. It is the only place on the page they appear.

From 014.

### D13. The bar replaces django-mvp's default footer row on the reference page

**Chosen:** the bar is drawn in the base template's `app.footer` block, whose default content is
django-mvp's own footer row (`mvp/templates/mvp/base.html`). The prototype does the same, and the
maintainer decided on 2026-12-12 that the bar sits on the bottom edge of the window, which a bar
inside the page content did not.
**ADR:** none — local to the reference page

## The styles

From 014, clarification session 2026-12-14 (intake).

- Q: Which styles, and which one does a reader start in? → A: APA 7th edition, Chicago author-date, Harvard (Cite Them Right), MLA, IEEE, Vancouver and Nature, in that order. A reader with no remembered choice starts in APA.

From 014, clarification session 2026-12-14 (clarification scan).

Resolved from the intake context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: What does a numbered style copy? → A: Numbered styles (IEEE, Vancouver, Nature) number a reference list. One copied reference carries no list number; its in-text form is the number, such as "[1]".

From 014.

### D4. APA is the starting style

**Ambiguous:** which style a reader with nothing stored starts in.
**Chosen:** APA, the preference field's initial value on the prototype and the first style listed in
the issue.
**ADR:** none — a default of this feature's preference

### D11. Numbered styles copy without a number

**Chosen:** as the prototype does (`format` strips a leading `[1]` or `1.`): one copied reference
is not a numbered list. The in-text form is the number.
**ADR:** none — local to the formatter

### D18. A style with no rule for a type is tried once with the type's parent

**Ambiguous:** `Beowulf` in the demo's seed has the type `classic`, which Chicago author-date's file
has no rule for, so it formats to nothing. SC-001 asks that no seed reference fail in any style.
**Chosen:** the formatter retries once with the CSL parent of the type (`classic` as `book`) and reports
"could not be drawn" (FR-006) only when that also gives nothing. The stored type is never changed.
**Why:** the retry draws what the style would draw for the nearest type it knows, which is what a
reference manager does. The reader still gets FR-006's message for a reference no style rule reaches.
**ADR:** none — local to the formatter, nothing downstream inherits it.

## Remembering a reader's style

From 014, clarification session 2026-12-14 (intake).

- Q: Whose choice is remembered, and where? → A: A signed-in reader's, as one of their own preferences, so it follows them to every reference page, to another browser and to another device. Because it is one of their preferences, it can also be changed on the preferences page django-mvp already gives every signed-in person. A reader who is not signed in can switch styles on the page, and the choice is not kept.

From 014, clarification session 2026-12-14 (clarification scan).

- Q: What happens when saving a signed-in reader's choice fails? → A: The new style still applies on the page. The next page opens in the last style that was saved.

- Q: What does a stored choice that is no longer one of the seven do? → A: The reader starts in APA, as if nothing were stored.

From 014.

### D3. A reader who is not signed in is not remembered

**Ambiguous:** the issue says a *signed-in* reader's style is remembered, and says nothing about
anyone else.
**Chosen:** the choice applies on the page and is not kept; the next page opens in APA. This is what
the prototype does (`CitationStyleView` stores nothing for an anonymous request, `style_for` returns
APA).
**Why:** keeping it in the browser would be a second place a style is stored, which the issue did
not ask for. It can be added later as a scenario without changing anything here.
**ADR:** none — local to this feature

### D5. The style can also be changed on django-mvp's preferences page

**Ambiguous:** the issue does not mention the preferences page.
**Chosen:** it is a scenario of User Story 1 (scenario 10, FR-011). Registering a group with
django-object-preferences puts it on django-mvp's preferences page for every signed-in person
(`AccountPreferencesView` shows every group registered for the user model). Checked on the
prototype: `/account/preferences/` shows a "Citations" group with the seven styles. No new page is
built; the page already exists.
**ADR:** none — a consequence of using django-object-preferences

### D22. The citation group is headed "Citations" and sits where INSTALLED_APPS puts it

**Ambiguous:** the prototype lists the citation group before "Timezone and language"; the branch lists it after.
**Chosen:** the group's verbose name is "Citations", as the prototype's. Its place is not set here:
django-object-preferences lists a model's groups in registration order, with no priority or
position to give, and the order apps register in follows `INSTALLED_APPS`. The demo project's apps are not reordered.
**Why:** reordering `INSTALLED_APPS` for a heading's position would change app loading order, template
and static file precedence, for a look; a project that wants the group first lists the app first.
**ADR:** none — local to this package's preference group.

## Folding the bar

From 014, clarification session 2026-12-14 (intake).

- Q: Does the bar stay open? → A: The reader can fold it to its header and open it again. The browser remembers whether it was open, across pages and reloads, for that browser only. With nothing remembered it starts open on a wide screen and folded on a phone.

From 014.

### D6. The bar's folded state lives in the browser

**Chosen:** local storage, across pages and reloads; open on a wide screen and folded on a phone
when nothing is remembered. As the prototype does (`refPreviewOpen`, `refPreviewRemember`) and as
the maintainer decided on 2026-12-12 ("the preview bar remembers whether it is open").
**Why:** it is how the page is laid out, not something a person stores; the prototype says so.
**ADR:** none — local to the bar

## Copying with formatting

From 014, clarification session 2026-12-14 (intake).

- Q: What is a style "copied with italics"? → A: The copy carries the citation as formatted text as well as plain text, so a word processor that accepts formatted text keeps the style's italics, and anywhere else receives the plain text.

## Formatting on the server

From 014, clarification session 2026-12-14 (clarification scan).

- Q: Where is a citation formatted? → A: On the server, by citeproc-py, the processor the constitution already names, with the seven CSL style files the package ships. The reference page arrives with the citation already formatted in the reader's style; switching style asks a view of `literature.ui` for the citation in the new style. citeproc-js, which a browser formatter would need, is licensed CPAL-1.0 or AGPL-3.0, and CPAL requires every site running it to display an attribution notice, a duty this MIT package would pass on to every project using it.

- Q: Does citing or exporting contact anyone? → A: No. The formatter, the seven styles and everything a download needs come from the site itself. Nothing is sent to an outside service, which keeps the README's statement that the package does not talk to external registries at runtime.

- Q: Does the page need JavaScript? → A: No, to read the citation in the reader's style and to download. Switching style without reloading, and copying with one click, need it.

From 014.

### D16. Citations are formatted on the server by citeproc-py

**Ambiguous:** the issue decided on citation-js in the browser; that decision was reversed by the
maintainer on 2026-12-14, before the specification was approved.
**Chosen:** citeproc-py on the server, the processor CONSTITUTION.md already names, added to the `ui`
extra. The reference page arrives formatted; switching style asks one formatting view of
`literature.ui` (FR-026), which the editor (#223) and the add page (#218) reuse for their previews.
The look and what a reader can do are unchanged from the prototype.
**Why:** citation-js formats through citeproc-js, licensed CPAL-1.0 or AGPL-3.0. CPAL's Exhibit B
requires every site running it to display "citeproc-js implements the Citation Style Language" with a
link to citationstyles.org, a duty this MIT package would pass on to every project using it, and the
AGPL is stricter. citeproc-py is BSD-licensed. Formatting on the server also keeps the citation
inside Django's template layer (Article V, unchanged; the formatter makes a reference's text inert, D9), and drops the constitution rewrite the browser formatter needed.
**ADR:** docs/adr/0040-citations-are-formatted-on-the-server-by-citeproc-py.md

### D8. Nothing is fetched from outside the site

**Chosen:** FR-019, SC-006. The formatter and its locales come from citeproc-py, and the seven styles
from the package's own files.
**Why:** the README's *Scope & philosophy* says the package does not talk to external registries at
runtime, and FS-013 is the feature that rewrites that line for its own lookups, not this one.
**ADR:** none — restates the README's scope

### D12. Reading the citation and downloading need no JavaScript

**Chosen:** FR-022, SC-007. The page arrives with the citation formatted in the reader's style, and
each download is an ordinary link to a view. Switching style without a reload and one-click copying
need JavaScript.
**Why:** it follows from formatting on the server (D16) at no extra cost, and the reference page on
`main` renders without JavaScript today.
**ADR:** none — follows from ADR 0040

## The language of a citation

From 014, clarification session 2026-12-14 (clarification scan).

- Q: What language are citations written in? → A: The site's active language, where the style allows it and a CSL locale for that language exists; US English otherwise. The connecting words a style writes ("and", "et al.", "Retrieved from") come from that locale. The page's own text around the citation is translated as usual.

From 014.

### D7. Citations follow the site's language

**Ambiguous:** a site in another language. The issue says nothing; the prototype passes US English.
**Chosen:** the citation is written in the site's active language where the style allows it and a
CSL locale for that language exists, and in US English otherwise. The page's own text is translated
as usual.
**Why:** formatting moved to the server (D16), and citeproc-py 0.13.1 ships 63 CSL locales in its
wheel (`citeproc/data/locales/`), so following the language costs no bundled file and no request.
A site whose pages are in German and whose citations are in English reads as half-translated, which
Article VIII is written to prevent. A style that fixes its own language keeps it.
**ADR:** none — local to the formatter, nothing downstream inherits it

## A reference's text never runs as markup

From 014, clarification session 2026-12-14 (clarification scan).

- Q: Does a reference's own text ever run as markup? → A: No. A title holding text that looks like markup appears as that text. Only the inline formatting the CSL specification defines for rich text (italic, bold, superscript, subscript, small caps) is drawn as formatting.

From 014.

### D9. A citation's markup is limited to what CSL defines

**Ambiguous:** the formatted citation is HTML, which the page has to draw as markup.
**Chosen:** FR-008, SC-008: a reference's text never runs as markup; only the formatting a style adds
(italic, bold, superscript, subscript, small caps) is drawn. A tag typed into a title is shown as the
characters typed.
**Why:** Article V. citeproc-py's HTML formatter does not escape the text it is given (0.13.1): a title of `<script>x</script> & more` comes out
of the bibliography unchanged, and a tag typed into a title is not read as rich text either. So the
formatter protects the page itself: `<`, `>` and `&` in every string of the reference are swapped for
private-use characters before formatting, and swapped back as `&lt;`, `&gt;` and `&amp;` afterwards, so
the style's own tags are the only markup left, and the output is then checked against the allowed tags
and refused if anything else is in it. Private-use characters rather than escaping first, because a
style's case rules would otherwise turn `&amp;` into `&Amp;`.
**ADR:** none — kept in the formatter's module and its tests; its escaping rule is in ADR 0040.

## When a style cannot draw a reference

From 014, clarification session 2026-12-14 (clarification scan).

- Q: What happens when a style has no in-text form, or a reference cannot be formatted in a style? → A: A style with no in-text form shows none, and nothing offers to copy one. A reference the style cannot format says so in the bar, in place of the citation; the other styles and the downloads still work.

## Citation wording

From 014.

### D23. Citation wording where citeproc-py differs from citeproc-js

**Ambiguous:** differences between the formatted text and the approved prototype's, each traced to
citeproc-py or to the CSL JSON the converter gives.
**Chosen:** fixed in `literature/ui/citations.py`, on the parsed style in memory (never the shipped
`.csl` files) or on the text between tags, for every style and reference:
- a comma or full stop after a closing quote the style drew moves inside it when the locale's
  `punctuation-in-quote` is true. Closing quotes are marked in the parsed locale terms, so a quote
  in a reference's own text keeps its place;
- a straight apostrophe between two word characters is written as U+2019;
- Vancouver's date: citeproc-py joins the parts of a locale-defined date with the calling `cs:date`'s
  delimiter and ignores the locale date's own, so the calling date takes the locale's delimiter;
- Nature's `et al..`: the processor does not merge the term's full stop with the one that follows it,
  so the second is dropped after the locale's "et al." term;
- APA's `trans.`: `Label` applies its text case with no language, and title case then does nothing, so
  a label's `text-case="title"` is read as `capitalize-all` (a label is one term, or two joined by `&`).
- a reference with no author no longer repeats its title (APA, Chicago, Harvard, MLA). citeproc-py
  suppresses a substituted variable only for a `cs:substitute` child that names a variable, so a macro
  or a `cs:choose` child suppressed nothing. The formatter's own `cs:text` and `cs:substitute` elements
  note which variables the child drew and the substitute suppresses those;
- a name with `initialize="false"` is written in full (Chicago, MLA, and APA's container names).
  citeproc-py's `Name.initialize` ignores the attribute. The formatter's own `cs:name` leaves a full
  word as written and gives a word that is already an initial the style's `initialize-with`;
- a literal date (`issued` of `{"literal": "in press"}`) is drawn only by a date-part named `year`, as
  citeproc-js does. citeproc-py drew it in every `cs:date` it reached, so Chicago wrote the status and
  then the literal again through `source-date-issued-month-day`, whose date has month and day parts only.
  The date slot and the status slot are different places and still each write "in press", as the
  prototype's output does;
- a date range is drawn in the order of the locale's date parts, with the parts that differ written as
  `begin–end` in place. citeproc-py drew the differing parts first and then the shared ones, so the
  day part's suffix landed inside the range ("4,–9, December 2017"); the suffix of the last differing
  part is dropped on the begin side, giving "December 4–9, 2017".
- a range whose shown parts do not differ (2 to 5 January 2020 in a style that shows only the year)
  is drawn as its begin date, where citeproc-py drew nothing. Any error the processor raises on a
  reference gives "could not be drawn" (FR-006) rather than a server error.
- title case follows the CSL specification's rules for English items. citeproc-py lowercases a fixed
  list of 26 words, matches one word at a time and capitalises only the first part of a hyphenated
  word, so Chicago and MLA wrote "Rocks Under In-situ Conditions" and "Notte D'inverno". The formatter's
  own `cs:text` applies the specification's stop words (`stop-words.json`, shipped beside the styles, with
  entries of several words and the elided `d'`) and capitalises each part of a hyphenated word.
- a string written wholly in capitals is returned as written, where the specification would lowercase
  its stop words. Journal names and acronyms arrive in capitals in imported metadata, and citeproc-py
  has always left them alone. This departs from the specification on purpose;
- a hyphen standing alone between spaces counts like a colon or a dash, so the next word is
  capitalised ("PEP 20 - The Zen"). Plain text often writes a dash that way. This departs from the
  specification on purpose;
- a word that opens with a quotation mark is not capitalised (`"rocks"` stays as it is), as
  citeproc-py does, and is left so.

The elements are the formatter's own subclasses of the processor's, installed in the class lookup of
the parse the formatter makes for itself. The installed package and the shipped `.csl` files are
untouched.
**Why:** each is a rule of the CSL specification the processor leaves out, applied to every style and
reference.
**Revisit if:** citeproc-py implements these rules itself.
**ADR:** none — local to the formatter.

## Downloads

From 014, clarification session 2026-12-14 (clarification scan).

- Q: What name does a downloaded file take? → A: The reference's citation key with the format's usual extension, made safe as a file name. A citation key that leaves nothing usable falls back to a generic name.

From 014.

### D10. Downloaded files are named after the citation key

**Chosen:** the citation key, made safe as a file name, with `.bib`, `.ris` or `.json`; a generic
name when nothing usable is left. The prototype names files after the key and falls back to
"reference".
**Why:** the citation key is the reader's handle for a reference (CONTEXT.md). It is not unique
(ADR 0023), so two references may download to the same name; nothing renames them.
**ADR:** none — local to the download view

### D17. BibTeX and RIS downloads are written inside `literature.ui`

**Ambiguous:** with citation-js gone, nothing in the package writes BibTeX or RIS. The package's
formats only read.
**Chosen:** the downloads are served by a view of `literature.ui`, which writes BibTeX and RIS from
the reference's CSL JSON in a form the package's own formats read back (SC-005). The writers are
internal to `literature.ui`, not a public API of the core.
**Why:** the stories are a reader's; no developer story asks to write these formats. Offering the
writers to developers beside the import formats is a developer-facing feature of its own, named
under the spec's *Boundary*. Keeping them internal leaves that open (Article III).
**ADR:** none — local to the download writers

### D21. The BibTeX entry is written by hand

**Ambiguous:** the plan named `bibtexparser`'s writer for the BibTeX download.
**Chosen:** `literature/ui/exports.py` writes the entry itself, as it writes RIS. A literal brace in a
title is written as a numeric character reference, because the package's BibTeX reader decodes no
other spelling of one; BibTeX holds authors and editors only, and a date range is written as its start.
**Why:** `tests/test_importers/test_bibtex.py::TestContainment` keeps every module outside
`literature/importers/bibtex.py` from naming the library, so the writer cannot import it without
weakening that guard. The entry layout is the reverse of the reader's mapping either way.
**ADR:** none — local to the download writers.

## The bar's look and the prototype

From 014.

### D20. The bar's own classes are named, listed and guarded

**Ambiguous:** the prototype's bar uses classes the template guard rejects (a translucent blurred
background, an upward shadow, safe-area padding, arbitrary sizes) and daisyUI parts written as raw classes.
**Chosen:** daisyUI parts are drawn with the `c-button`, `c-form.select`, `c-toast`, `c-alert`,
`c-skeleton`, `c-icon` and `c-layout.footer` components, which produce the same classes. The remaining
concerns each get one `literature-` class defined in `literature/ui/tailwind/index.css`. The guard lists
exactly those names (`OWN_CLASSES`) and tests that each is defined there and that no template uses another.
**Why:** the prototype's look is kept while the guard keeps rejecting stray arbitrary values.
**Revisit if:** django-mvp's utility list gains these utilities.
**ADR:** none — local to this package's templates

### D26. What still differs from the approved prototype

A side-by-side measurement of the bar, the Export list, the preferences group and every style's citation
for the five reference screens, at 390 and 1400 px, signed in and out, leaves differences that are accepted
as they are:
- The Export card is 16 px narrower at 1400 px because the page's sidebar column is 320 px here and 336 px
  in the prototype. The sidebar's width belongs to the reference page redesign
  (https://github.com/FAIR-DM/django-literature/issues/222).
- The downloaded files are written by this package itself and read back by its own imports (D17, D21), so
  they differ from the prototype's in what the round trip needs. BibTeX indents with two spaces, orders
  its fields as the reader lists them, writes accented and typographic characters as they are rather than
  as LaTeX, and adds `abstract` and `language`. RIS keeps the year in `PY` on every type, including a
  conference paper and a date held only as text, and writes the date in `DA` on every type that has one;
  `review-book` has no RIS type of its own and is written as a generic entry, which reads back as a
  document, where the prototype's `BOOK` would read back as a book. The values of the other tags are the
  prototype's: `TY - CONF` for a conference paper, `DA` as `2017///`, `2016/6//` or `2016/2/11/`, and
  the proceedings title in `C3` for a conference paper, with no `T2`. The prototype's `C2` year is not
  written: `C2` is a custom field each reference manager reads differently, and the year is already in
  `PY` and `DA`. The package's own RIS reader reads `C3` back as the container title of a conference
  paper with no `T2`.
- The page's icon font comes from a CDN, as on every page django-mvp draws; it is not a request this
  feature makes.
- The order of the Citations group on the preferences page follows the project's `INSTALLED_APPS` (D22).
**ADR:** none — a record of measured differences, nothing downstream inherits it.

## Corrections while planning and after review

From 014.

### D19. Design review findings

Applied to the plan: a test project user model with preferences (DR-001); the preference group
registers itself and is read through django-object-preferences (DR-002, DR-003); contributor names are
fetched with the reference (DR-004); locales are matched exactly with citeproc-py's main dialects and a
style's own locale is kept (DR-005, DR-006); deptry's module map (DR-007); the no-outside-request check
(DR-008); one class per new module, per Article XIV (DR-009); translated style labels (DR-010); the
seed task no longer repeats the formatting test (DR-011); the copy fallback and live region
(DR-012) and the no-outside-request check (DR-008) were checked once by hand in a browser (T011), not
by automated tests. That check ran 40 checks that passed and found three things: the development
reload script, django-mvp's own icon font loaded from a CDN by the page shell, and an in-text-absent
state the seed data cannot reach.
**ADR:** none — plan corrections, nothing downstream inherits them.

### D24. Review findings left as they are

**Ambiguous:** four findings from the review that change nothing in the code.
**Chosen:** left as they are, each for its own reason:
- A style is parsed on every request, and its locale files are listed again each time (about 8 to
  110 ms of server time per citation). A parsed style cannot be shared between requests, because the
  formatter changes the parse after reading it. Revisit if page latency matters; the map of shipped
  locales can be cached first.
- The citation and export routes are open like the reference page and do not reuse its checks. A
  project that restricts the reference page restricts these routes with its own URL rules, which
  `docs/ui/installation.md` says in one sentence.
- Characters from the Unicode private-use block that a reference's text already holds are read as the
  formatter's own placeholders: three of them show as `<`, `>` and `&` and one is dropped. They cannot
  inject markup, because the output is checked and escaped afterwards.
**Why:** each costs less to leave than to change, and none can show a reader wrong markup or
wrong data.
**Revisit if:** citation requests become slow, or a project asks for the routes to follow the page's
access rules without its own URL configuration.
**ADR:** none — local to this package's citation views and formatter.

### D25. Two preference tests this feature wrote are removed

**Chosen:** the test that pinned the preference group's heading wording and the database-backed copy of a
guard test were removed from `tests/test_ui/test_preferences.py`, as the code review asked: the first
tests wording, which the testing standard lists as not tested, and the second repeats a check the style
reader's own unit test already makes. Both were written in this pull request; neither existed on main.
**ADR:** none — local to this feature's tests.

## The project's rules this feature follows

From 014, its specification's "Rules this changes" section.

### Rules this changes

None. Every line below was read against the stories and holds as written.

- **CONSTITUTION.md, *Architecture & stack constraints*, "Citation rendering"**: "`citeproc-py` or a governance-approved equivalent; bundled CSL style files are attributable to the CSL project and licensed accordingly." Followed: citations are formatted by citeproc-py, and the style files carry their attribution (FR-020).
- **CONSTITUTION.md, *Article V — Security & data-safety***: "Values rendered into output are escaped through Django's template layer." Followed: a reference's text is made inert before citeproc-py formats it and the formatted result is checked against the few tags a style writes, so the template layer receives only text and those tags (FR-008, D9).

- **README.md, *Scope & philosophy***, "Not a citation renderer in the core … added over time through a downstream CSL processor, never baked into the store." Holds: formatting happens in `literature.ui`, and the core is untouched.
- **README.md, *Scope & philosophy***, "Not an external-registry client." Holds: nothing in this feature contacts an outside service (FR-019).
- **README.md, *Scope & philosophy***, tie-break 2, "The core stays UI-free." Holds: the formatter, the styles and the preference live in `literature.ui` and its `ui` extra.
- **CONSTITUTION.md, *Architecture & stack constraints*, "UI"**: further front-end packages go in the `ui` extra under Article VII and through django-mvp's own integration where one exists. Followed: citeproc-py and django-object-preferences join the `ui` extra with their justifications (FR-023), and the preference goes through django-object-preferences, django-mvp's route for preferences.
- **CONSTITUTION.md, *Article III — Anti-Abstraction***: the preview bar is a component from the start because its second and third uses are in #222 and #223, specified together from the same prototype, which the article counts as present.
- **docs/adr/0013**, "No copyleft fixture enters this package": its decision covers test fixtures; the style files are package files, not fixtures. Its consequence that a vendored file's licence is checked and recorded next to it is followed (FR-020).
- **GOALS.md**: G8 is served as written; no goal changes.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md) and [planning-notes.md](planning-notes.md)) that no longer matches, what the code does instead, and why where history shows it.

### The page the bar sits on

- **The reference page has been redesigned around the bar and the Export list** (the intake answer under "What the feature is, and who it is for": "This feature adds the preview bar and the Export list to the page as it stands"; D26: "the page's sidebar column is 320 px here and 336 px in the prototype"). https://github.com/FAIR-DM/django-literature/issues/222 and https://github.com/FAIR-DM/django-literature/issues/237 rebuilt the page (FS-009). The Export list sits in the sidebar labelled "Cite and find", under Find it, and the sidebar column is `21rem` (336 px) in `literature/ui/templates/literature/ui/item_detail.html`, the prototype's width.
- **The copy button became a component** (research, "The planning notes, answered": "The copy button needs no component of its own"). The redesign added `<c-literature.copy-button>` and `literature/ui/static/literature/reference-page.js` (`literatureCopy`) for the identifiers, the citation key and Copy link; they confirm through the same toast list, `<c-literature.toasts>`, that the bar's copies use.

### The bar and the editor

- **The bar is two components, and the editor uses the second** (FR-015 and the planning notes' "The preview bar": a Cotton component whose interface "should leave room for the editor's without building it"). `<c-literature.preview-bar>` (`preview_bar.html`) draws `<c-literature.preview-card>` (`preview_card.html`) inside django-mvp's `c-layout.footer`, sticky at the foot of the window. `preview_card.html` has a `draft` mode, which draws an unsaved reference sent by the editor, and a `rail` mode, which draws it as a card in a side column; the edit page uses both (FS-012), with `literature/ui/static/literature/citation.js`.
- **An unsaved reference is answered by a second view** (FR-026 and the planning notes' "One formatting view for every page that shows a citation": "design its request so it can take either a stored reference or a reference's CSL JSON"). `ItemCitationView` (`literature:item-citation`) answers a stored reference, as built here. The editor's previews post CSL JSON to `ItemCitationDraftView` (`literature:item-citation-draft`), which shares `CitationAnswerView.answer` and so answers in the same shape, and which asks for the add or the change permission (FS-006). The lookup results of FS-013 are formatted by `CitationFormatter` inside `LookupView.found`.

### What a reader sees

- **The style list uses short names** (intake: "APA 7th edition, Chicago author-date, Harvard (Cite Them Right), MLA, IEEE, Vancouver and Nature"). `STYLES` in `literature/ui/citations.py` labels them APA, Chicago, Harvard, MLA, IEEE, Vancouver and Nature; the files are `apa.csl`, `chicago-author-date.csl`, `harvard-cite-them-right.csl`, `modern-language-association.csl`, `ieee.csl`, `vancouver.csl` and `nature.csl`.
- **The in-text form is copied as plain text** (the intake answer on copying with italics speaks of "the citation"). `copyInText` in `citation.js` passes no formatted text, so the in-text form reaches the clipboard as plain text only; the citation itself goes as formatted and plain text together (`copyRich`).
- **An unknown download kind is not found** (FR-024: the download view "MUST refuse any other format"). `ItemExportView.get` raises a 404 for a kind outside `ItemExport.kinds()`; an unknown style asked of `ItemCitationView` or posted to `CitationStyleView` is a 400.

### Writing the downloads

- **The BibTeX entry is written by hand** (research, "The planning notes, answered": "The BibTeX entry is built with `bibtexparser`'s writer from the reverse of the import mapping"). D21 settled it: `write_bibtex` in `literature/ui/exports.py` writes the entry itself.

### Checks made by hand

- **Two outcomes have no automated test** (D19: the copy fallback and live region "and the no-outside-request check … were checked once by hand in a browser"). No test in `tests/` asserts that citing, copying and downloading make no request to another host (SC-006), and the bar's style switch, copying and its open or folded start on the reference page run in no browser test; the remembered open or folded state is tested on the edit page only (`tests/test_ui/test_editor.py::TestBrowserLiveCitation::test_whether_the_bar_is_open_is_remembered_across_reloads`).
