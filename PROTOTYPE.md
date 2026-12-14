# Prototype: the reference page, and adding and editing a reference

Record: [issue 213](https://github.com/FAIR-DM/django-literature/issues/213).

This branch redesigns the three pages people use most after the catalogue itself: a reference's
own page, the add page and the edit page. It is a working reference, never merged. Every screen
listed under [The look](#the-look) is what the rebuild ports into `main`.

The prototype lives in its own Django app, `reference_pages/`, mounted ahead of the catalogue at
the catalogue's own addresses (`demo/urls.py`), so every link in the catalogue opens the new pages.
The package's own views and templates are untouched on this branch.

Seed: `python manage.py seed_reference_pages_prototype` reloads the demo catalogue and adds five
references that exercise the edge cases (see [Screens](#screens)). Sign in as `editor.user` to
add and edit, or as `regular.user` to read. The password is `password`.

## Principles, and where they come from

1. **Start from what the person already has.** Reference managers build a record from an
   identifier rather than a form: Zotero's "Add Item by Identifier" takes a DOI, ISBN, PMID or
   arXiv id ([Zotero documentation](https://www.zotero.org/support/adding_items_to_zotero)), and
   Paperpile and Mendeley do the same. DOI content negotiation answers CSL JSON directly, the
   format this package stores ([DOI Content Negotiation](https://citation.crosscite.org/docs.html)).
   So adding is paste-first, and typing by hand is the fallback.
2. **One page, read top to bottom, no tabs.** Tabs hide fields and the errors in them, and suit
   content a person switches between rather than fills in
   ([NN/g, Tabs, Used Right](https://www.nngroup.com/articles/tabs-used-right/);
   [NN/g, Website Forms Usability](https://www.nngroup.com/articles/web-form-design/)). Problems are
   listed above the form, each linking to its field
   ([GOV.UK Design System, Error summary](https://design-system.service.gov.uk/components/error-summary/)).
3. **Show what this kind of reference needs, in its own words.** A journal article asks for a
   "Journal", a chapter for a "Book title", a thesis for a "University". Zotero scopes its item
   pane the same way; the package's own type groups (`literature/ui/fieldgroups.py`) stay the
   fallback for the less common types.
4. **Show the result while it is being made.** The editor draws the citation as it will be
   printed, in the reader's chosen style, and checks identifiers as they are typed
   ([NN/g, inline validation](https://www.nngroup.com/articles/errors-forms-design-guidelines/)).
5. **A reference page answers the reader's three questions first: where do I read it, how do I
   cite it, how do I get it into my own manager.** Google Scholar's Cite dialog, Zenodo's "Cite as"
   box and the Crossref citation formatter all lead with a formatted citation, a style choice and
   BibTeX/RIS export.
6. **Contributors are one list, in credited order, with a role on each row,** as in Zotero's
   creator list, and a whole author list can be pasted at once. Entering a name still never links
   to a stored record ([ADR 0031](docs/adr/0031-completion-suggests-a-spelling-never-a-record.md)).

## Features

Each entry is a new way for someone to work with the catalogue. Changes to the pages that already
exist follow under [Changes to existing pages](#changes-to-existing-pages).

### 1. Find a reference to add

An editor pastes a DOI (bare or as a link), an ISBN, a PubMed id, an arXiv id, a web address, or a
BibTeX or RIS entry, and the reference is found and shown as a citation.

Stories:
- Paste one identifier, see the citation, and add it to the catalogue in one click.
- Paste several, one per line, and add every one found with "Add all".
- Choose "Check and edit first" to open the editor filled in, with a note saying where it came from.
- See a warning, with a link, when the catalogue already holds a reference with the same DOI, ISBN,
  PubMed id or title. The warning never blocks: "Add anyway" stays available.
- Get a sentence saying why a line found nothing (not an identifier, no such DOI, service down).

Screens: `/catalogue/add/` (start screen and results).
Built in: `reference_pages/lookup.py` (detection and sources), `LookupView` and `duplicates_of` in
`reference_pages/views.py`, the start screen of `editor.html`, `find`, `lookup`, `quickAdd`,
`addAll`, `review` in `editor.js`.
Sources: doi.org content negotiation (Crossref, DataCite; arXiv through its DataCite DOI), Open
Library (ISBN), NCBI esummary (PubMed, through the DOI when listed), a page's `citation_*` meta
tags then Open Graph (web addresses), and the package's own BibTeX and RIS formats.
Models: none. Depends on: the editor state (`reference_pages/state.py`). Build first: everything
else that looks a reference up reuses it.

### 2. Cite and export a reference

Anyone reading a reference page copies its citation in a chosen style, or downloads it for a
reference manager.

Stories:
- Read the citation formatted in APA, Chicago (author-date), Harvard (Cite Them Right), MLA, IEEE,
  Vancouver or Nature, and switch between them.
- Copy it with one click, from the card or from "Copy citation" beside the title. The copy keeps
  italics when pasted into a word processor.
- Copy the in-text form, such as "(Vaswani et al., 2017)" or "[1]".
- Download BibTeX, RIS or CSL JSON.
- A signed-in reader's style is remembered on every reference page (a user preference).

Screens: the "Cite" card on any reference page. Built in: `reference_pages/static/reference_pages/cite.js`
(citation-js with the CSL styles in `static/reference_pages/vendor/`), `CitationStyleView`, and
`reference_pages/preferences.py`.
Models: one preference group, `citation`, on the user, through django-object-preferences, which
the demo already uses for django-mvp's own preferences. Depends on: nothing.

### 3. Check a record against its DOI

An editor compares a stored reference with what the DOI registry holds and takes what is missing.

Stories:
- "Check against the DOI" on the edit page lists every field, date, identifier and contributor list
  that differs, the current value struck through beside the registry's.
- Empty fields are ticked, conflicts are not, and "Apply" fills the form without saving.
- "Everything matches" when nothing differs.

Screens: the edit page of any reference with a DOI. Built in: `refillFromDoi`, `diff` and
`applyRefill` in `editor.js`, the refill dialog in `editor.html`. Depends on: feature 1's lookup.

## Changes to existing pages

### The reference page (`FS-006`)

- A title block: the kind of reference and year, the title in a serif face, the full byline with
  every name linked (the first eight, then "and 33 more"), other roles under it ("Translated by",
  "Edited by"), and where it appeared on one line.
- Four actions as plain buttons, no menu: "Read online", "Edit", "Copy link" and "Delete". On a
  wide screen the sidebar reads: "Find it" with "Read online" as its primary button, then
  "Export", then Edit, Copy link and Delete as one row of small buttons under a thin line. On a
  phone they are a row under the title (`_detail_actions.html`). Menus use horizontal dots wherever the prototype has one.
- A preview bar along the foot of the window, the same as the editor's (`_preview_bar.html`): the
  citation in a chosen style with Copy, and the in-text form with its own copy button. It is the
  only place to copy a citation. The header folds it, and the browser remembers whether it is
  open or folded across pages and reloads (local storage; it is layout, not something stored for
  the person).
- "Complete this record", for editors only: what a reference of this kind usually holds and this
  one lacks, each as a button that opens the editor on that field (`#field-page`,
  `#identifier-DOI`, `#date-accessed`, `#contributors-editor`).
- The abstract set for reading, folded after about fifteen lines with "Read the whole abstract".
- Keywords as tags; a timeline of the dates it holds (Submitted, Online first, Published, Event)
  in plain words, such as "4–9 Dec 2017"; the rest of the record under plain headings.
- "Export" in the sidebar: BibTeX, RIS and CSL JSON downloads, the only place they appear.
- "Find it": each identifier linked (DOI, PubMed, PMC, Open Library for ISBNs) with a copy button,
  and the citation key.
- "More by these authors" (same spelling, since names are never merged) and "Also in <journal>",
  both drawn with the reference card.
- The journal and the publisher in the title block link to their pages.
- The sidebar (cite card, identifiers) starts level with the title and sticks to the top of the
  window as the page scrolls, as the editor's rail does.
- On a phone, the order is title, actions, completion prompt, abstract, cite card, identifiers,
  then the rest.

### The add and edit pages (`FS-008`)

- One page in six sections: What it is, Who made it, Where and when it appeared, Links and
  identifiers, Abstract and keywords, More details (folded, with a count of filled fields).
- A rail beside it on a wide screen: the sections with a tick for each one filled, and Save with
  an unsaved-changes marker and Ctrl+S.
- The page title sits above the form and the rail, so the rail starts level with the first card.
- The rail ends with a large Save, then Cancel and Delete side by side, Cancel first. Delete stays at the foot of
  the form on a phone, where there is no rail.
- The live citation sits in a bar along the foot of the window, the bar itself full width and its
  content in the form's column. It is called "Preview"; pressing anywhere on its header opens or
  folds it, and folded it shows the header alone. It was first so long author lists and
  titles read easily, with a style picker and a fold. On a phone it starts folded to one line, with
  Save and Cancel under it. It is drawn in django-mvp's own footer slot, `{% block app.footer %}`
  (the shell's footer row, `c-layout.footer`), made sticky, so it rests on the bottom edge of the
  window. A bar inside the page content stopped short of the edge: the shell always draws that
  footer row (24 px, empty here) under the page, and the page wrapper adds `mb-16`. The bar reads
  the editor's state through `Alpine.$data`, and its Save button submits the form by `form=`.
  The side-rail version is kept: `preview_position = "rail"` on the view
  draws it in the rail instead.
- `show_help_text = False` on the view hides the line of help under each field.
- Add by hand starts from nine tiles for the common types, and a list of every other type.
- Fields and labels follow the reference type (`reference_pages/layout.py`), and "Show fields other
  reference types use" shows the rest. Labels say "type", never "kind": "Reference type", "Thesis
  type", "Report type". A field holding a value is always shown.
- Contributors: one list with a role on each row, typical roles first. Under the list, a dashed
  button for each role the type usually credits (Author, Editor and Translator for a book; Chair
  and Organizer, not Author, for an event), then "Other", which adds a row with its role picker
  focused. A new row joins the end of its role's group, so a third author lands under the second.
  The roles each type offers are this prototype's own table (`layout.py` `TYPE_ROLES`, all 45
  types, from the CSL role definitions; a thesis credits its author alone).
- Each row holds the drag handle (wide screens), the role, the names, then inline: person or
  organisation, particles and suffix (a dot when set), move up, move down, remove. Up and down are
  needed for accessibility: WCAG 2.2 success criterion 2.5.7 (Dragging Movements, level AA) asks
  for a way to reorder with a single pointer and no drag.
- Rows stay grouped by role. A thin line separates one group from the next, move up and down stop
  at the group's edge, dragging only lands within the group, and changing a row's role moves it to
  the end of that role's group.
- A date with an end date has "remove end date" beside it. Move up and down, drag on a
  wide screen, Alt+arrow keys from the handle. Enter in the last row starts the next. A person or
  an organisation per row. Particles and suffix in a small dialog, a dot marking a row that has
  them. Pasting a whole author list into a name box, or into "Paste a list of names", splits it
  into rows ("Family, Given", "Given Family", particles such as "van", suffixes such as "Jr.",
  organisations). A list of more than twelve folds after ten rows behind "Show all"; a row added
  or with a problem always shows.
- Dates are typed, not picked: "2017", "2017-12", "4 Dec 2017", "December 2017", "12/04/2017" are
  read and said back ("4 December 2017"). "add end date" makes a span. "Accessed" sits with the
  links and appears once there is a link, with "today".
- Identifiers: a row per identifier with its kind, buttons for the kinds not yet present, and any
  other kind typed in. DOIs, ISBNs and ISSNs are checked as they are typed, check digits included;
  a DOI pasted as a link is trimmed to the DOI.
- Keywords as tags: Enter or a comma adds one, Backspace removes the last.
- The citation key is made from the first author and the year (Vaswani2017) until someone types
  their own; "make automatic" hands it back.
- Problems are listed above the form, each linking to its field, and everything typed stays.
  Leaving with unsaved changes asks first.

### The import pages (`FS-011`)

- Start: a drop zone (or choose a file), the format picked from the file's name and shown as two
  buttons to change it, "Preview the import" and "Import without a preview". Beside it, how to get
  the file out of Zotero, Mendeley, EndNote and Google Scholar, and a link to the add page for one
  or two references.
- Review import (title and breadcrumb): four counts, "N new", "N flagged", "N skipped",
  "N errors", that filter the list when pressed (pointer cursor), then "14 entries"; each entry shown as its reference (title, names, year, journal)
  rather than its citation key, with the reason when it can't be read and a link to the
  reference the catalogue already holds; a bar at the foot with "Add N references" and "Choose
  another file".
- Each entry's badge reads New, Skipped or Error. A flagged entry has a tick beside its badge, on
  by default: ticked it reads Skipped and shows "Already in the catalogue: …"; unticked it reads New
  and the note goes. An alert with a title ("3 of 3 possible duplicates will be skipped") holds
  "Review them", "Skip them all" and "Add them all" at its start. The title is drawn by hand with
  the markup daisy-cotton's `c-alert` gains from its next release (its `title` prop is merged but
  not released); the port uses the prop. "Add N references" counts what will
  really be added, and confirming leaves the ticked entries out (`ImportConfirmView`, which skips
  them by position while the rest import as before) and says how many were left out.
- Finished (import without a preview): the same list, each entry linking to what was made.

### Journals and publishers (new pages, no new models)

- `/catalogue/journals/` and `/catalogue/publishers/`: every journal (the "published in" text of
  the article types) or publisher in the catalogue, with how many references each holds, searchable,
  in the sidebar menu.
- `/catalogue/journals/view/?name=…` and `/catalogue/publishers/view/?name=…`: one journal or
  publisher, matched on its stored text ignoring case. Its references as cards with the filters, and
  a sidebar: abbreviations and ISSN, reference types, frequent contributors and the publishers (or
  journals) it appears with, each a nav picker.
- `reference_pages/venues.py`. The same journal written two ways is two pages; joining them would
  need a stored name, which this deliberately does not add.

### The contributor page (`FS-006`)

- A heading with the name's initials (or an organisation mark), the name, and how many references
  over which years.
- The filters in a toolbar of django-mvp-forms toolbar dropdowns (`reference_pages/filters.py`,
  `ReferenceFilterSet`), full-size buttons in line with the search: the search and its button
  joined (`Join` with a `StrictButton`); Type and Language as ticks listing only the values the
  references on the page hold, each with its count; Year as From – To in one joined row (`Join`
  with `HTML("–")`) stretched to the panel's full width, placeholders and no labels. Each opens a panel with Apply and Clear. The
  journal and publisher pages use the same toolbar, and so do the publications table
  (`table_page.html`, which keeps the chosen column order through a hidden `sort` field,
  `ReferenceTableFilterSet`) and the catalogue's card list (`card_list_page.html`). Both catalogue
  views are pointed at these in `reference_pages/apps.py`. django-mvp's list view is told only
  about the search (`toolbar_filters = ["q"]`), because it refuses toolbar fields it cannot draw
  itself, such as a number. (A Tom Select list was tried for Type and
  Language and set aside: with the handful of values a contributor or journal has, a search box
  over a short list was more control than the choice needs.)
- A sidebar: "Credited as" with counts, "Reference types" as bars, "Frequent co-contributors" and
  "Published in" ("Co-contributors" on the contributor page, "Contributors" on a journal or
  publisher page) as django-mvp nav pickers (searchable, "Show more"), fed by one JSON view
  (`FacetsView`, `/catalogue/x/facets/`). No Add button. When other name
  records have exactly the same spelling it says so, and "Include their references" widens the
  list to them; names are still never merged.
- References as a new card (`templates/cotton/refpages/card.html`, `<c-refpages.card>`), used by
  every list of references: the contributor, journal and publisher pages, the catalogue's card
  list and the reference page's related lists. It shows the citation key beside the type: year at
  the side, type badge, any role other than author as a badge, the title in the serif reading
  face, the names with this contributor in bold (named even when past the sixth, "name 12"),
  where it appeared, two lines of abstract, and a DOI link. The whole card opens the reference.
- The staging, dry run and confirmation are the catalogue's own views
  (`reference_pages/importing.py` subclasses them); only the pages are new. Entries are read a
  second time through their format to show each reference.

## How it is built

The maintainer approved this split on 2026-12-14. Two features, each with its own specification, and
five pieces of work on existing specifications, delivered as two pull requests.

| Order | Work | Issue | Specification | Holds |
|---|---|---|---|---|
| 1 | Feature: cite and export a reference (feature 2 above) | https://github.com/FAIR-DM/django-literature/issues/217 | new, FS-014 | Citation formatting, copy button, preview bar, the `citation` preference |
| 1, beside it | Reference card and filter toolbar on every list; contributor page | https://github.com/FAIR-DM/django-literature/issues/219 | FS-006, FS-009, FS-010 | Reference card, filter toolbar |
| 1, same pull request | Journal and publisher pages | https://github.com/FAIR-DM/django-literature/issues/220 | adds a story to FS-006 | |
| 1, same pull request | Import pages; flag entries the catalogue already holds | https://github.com/FAIR-DM/django-literature/issues/221 | adds a story to FS-011; supersedes ADR 0009 and ADR 0029 | Duplicate matching |
| 2, after both above | Reference page | https://github.com/FAIR-DM/django-literature/issues/222 | FS-006 | Plain dates |
| 2, same pull request | Add and edit as one page | https://github.com/FAIR-DM/django-literature/issues/223 | FS-008, FS-012 | Editor state, type-aware labels, name parser, form layout, typed row set |
| 3 | Feature: find a reference by its identifier (features 1 and 3 above, as two stories) | https://github.com/FAIR-DM/django-literature/issues/218 | new, FS-015 | Reference lookup |

The form layout and the typed row set stay in this package for now: moving them into
django-mvp-forms first would take three releases. They are filed there as
https://github.com/django-mvp/django-mvp-forms/issues/318 and
https://github.com/django-mvp/django-mvp-forms/issues/319, and swapping the local copies out is
https://github.com/FAIR-DM/django-literature/issues/224.

Rules rewritten by the pull request named:

- README, *Scope & philosophy*: "Not an external-registry client. It does not sync with CrossRef,
  PubMed, or similar services at runtime." becomes "Not a sync client. It never syncs with
  CrossRef, PubMed or similar services; `literature.ui` looks a reference up only when an editor
  asks." (FS-015)
- CONSTITUTION, *Architecture & stack constraints*: "Citation rendering: `citeproc-py` or a
  governance-approved equivalent" becomes "citation-js in the browser, shipped by
  `literature.ui`". (FS-014)
- ADR 0009 and FS-011 FR-029: an import flags entries whose DOI or exact title the catalogue
  already holds and leaves them out unless unticked; nothing is merged. (issue 221)
- ADR 0029: the format is suggested from the file's name, always shown, and can be changed before
  anything is read. (issue 221)
- FS-010 FR-025: the contributor, journal and publisher pages carry the filter toolbar. (issue 219)

Settled for the rebuild (from "Faked or skipped"): the editor needs JavaScript; citation-js ships
as a trimmed bundle and the seven CSL styles ship in the package with their attribution; web
address lookups refuse private, loopback and link-local addresses and cap size and redirects;
lookups send a user agent with a contact address from a setting, are limited per user and cached
for a day; names complete from the server; the editor's text lives in templates; removing
`ItemForm` is listed as breaking in the changelog. Looser duplicate matching
(https://github.com/FAIR-DM/django-literature/issues/214) and exporting a list of references are
not part of this build.

## Shared pieces

Before building any of these, check whether this repo or an installed package already has it.

| Piece | Where it occurs | What it should become | Built by, reused by |
|---|---|---|---|
| Citation formatting (engine, styles, copy, download) | `cite.js` `format`, `exportAs`, `copyRich`, `download`; used by the cite card (`detail.html`), the editor preview (`editor.js` `renderPreview`) and the add results (`editor.js` `lookup`) | A static module shipped by `literature.ui` and a Cotton component, `<c-literature.cite :item=...>`, for the card | Feature 2 builds it; the editor change and feature 1 reuse it |
| Reference lookup | `lookup.py`; `LookupView`; called from the add page and the refill dialog | `literature.lookup` (a module beside `literature.importers`), with the view in `literature.ui` | Feature 1 builds; feature 3 reuses |
| Editor state (a reference as one JSON value, validated and saved in one transaction) | `state.py` `item_state`, `csl_state`, `validate_state`, `save_state` | The edit page's form layer, replacing `ItemForm` and its inlines | The editor change builds; feature 1 reuses `csl_state` |
| Type-aware labels and fields | `layout.py` `LABELS`, `TYPE_LABELS`, `PRIMARY`, `EXPECTED`; read by the editor and the reference page | Extend `literature/ui/fieldgroups.py`, which already holds the type mapping | The editor change |
| Plain dates | `views.py` `human_date`; `editor.js` `parseDate`, `describeDate` | Replace `literature/ui/templates/literature/ui/date_value.html`; a template filter | The reference page change |
| Name parsing | `editor.js` `parseName`, `parseNames`; `lookup.py` `split_name` | One parser; the Python side could serve the paste box too | The editor change |
| Copy button and toasts | `cite.js` `refCopy`, `refToasts`; `_toasts.html` | Check django-mvp's `c-mvp.messages` first; a copy-button component | Feature 2 |
| Form page layout: section cards, the side rail with section links and ticks, Save with the unsaved marker, Ctrl+S, Cancel, the footer bar | `editor.html` rail and footer; `editor.js` `sectionDone`, `go`, `dirty`, Ctrl+S handler | **django-mvp-forms** (the maintainer wants it there for other projects' complex forms): a form view layout with these parts, `show_help_text` and `preview_position`-style options | The editor change ports it here first; a separate django-mvp-forms feature makes it shared |
| Typed row set with suggested types (identifiers: a row per item, a dashed button for each type not yet present, "Other") | `editor.html` "Links and identifiers"; `editor.js` `addIdentifier`, `missingIdentifierTypes`; the contributor role buttons use the same look | **django-mvp-forms**: a formset widget with a fixed list of suggested kinds of row (useful in FairDM) | Same |
| Reference card | `templates/cotton/refpages/card.html`; the contributor page's list | Could replace `literature/ui/item_list_item.html` on the catalogue's card list too | The contributor change |
| Contributor reordering | `editor.js` `moveContributor`, `dragStart`, `dragOver` | `c-mvp.reorder` (django-mvp) was looked at: it reorders server-drawn rows and moves the DOM an Alpine list owns. Check whether it can carry editable rows before keeping a hand-written one | The editor change |

## Duplication to remove

- Two date inputs (`_date_field.html`) drawn from one partial three ways (main, accessed, other);
  fine as one component.
- `detail.html`'s detail sections and `literature/ui/fields.py` `field_sections` group fields twice.
- Role headings in `layout.py` `ROLE_PLURAL` beside `literature/ui/contributors.py`.
- Field labels in `layout.py` beside the models' `verbose_name`s.
- The cite card and the editor rail each draw a style picker.

## The look

Every file that makes what was approved. Port means copy across and clean to the repo's
standards, never redraw from `main`'s components.

| File | What it draws | Lands in `main` as | Ported by |
|---|---|---|---|
| `reference_pages/templates/reference_pages/detail.html` | The reference page | `literature/ui/templates/literature/ui/item_detail.html` | Reference page change |
| `reference_pages/templates/reference_pages/editor.html` | Add start screen, editor, its dialogs | `literature/ui/templates/literature/ui/item_form.html` and partials | Editor change (the start screen by feature 1, the refill dialog by feature 3) |
| `reference_pages/templates/reference_pages/_field.html` | One field | A partial or Cotton component | Editor change |
| `reference_pages/templates/reference_pages/_date_field.html` | One typed date, with its end | A Cotton component | Editor change |
| `reference_pages/templates/reference_pages/_toasts.html` | Copy and download confirmations | Whatever django-mvp already offers, else a partial | Feature 2 |
| `reference_pages/static/reference_pages/editor.js` | The editor's behaviour | `literature/ui/static/literature/item-form.js` | Editor change, features 1 and 3 |
| `reference_pages/static/reference_pages/cite.js` | Citation formatting, copy, export | `literature/ui/static/literature/` | Feature 2 |
| `reference_pages/static/reference_pages/vendor/` | citation-js and seven CSL styles | See [Faked or skipped](#faked-or-skipped) | Feature 2 |
| `reference_pages/templates/reference_pages/import_start.html`, `import_preview.html`, `import_report.html`, `_import_rows.html` | The import pages | `literature/ui/templates/literature/ui/import_*.html` | Import change |
| `reference_pages/templates/reference_pages/contributor.html`, `_reference_card.html`, `_type_badge.html`, `templates/cotton/refpages/card.html`, `templatetags/refpages.py` | The contributor page and the card | `literature/ui/templates/literature/ui/` and a `literature.item-card` component | Contributor change |
| `reference_pages/templates/reference_pages/_preview_bar.html` | The preview bar on the reference page and the editor | A Cotton component in `literature/ui/templates/cotton/literature/` | FS-014 |
| `reference_pages/templates/reference_pages/_detail_actions.html` | The reference page's action buttons | Part of `item_detail.html` | Reference page change |
| `reference_pages/templates/reference_pages/_filter_toolbar.html`, `table_page.html`, `card_list_page.html`, `filters.py` | The filter toolbar on every list | `literature/ui/templates/literature/ui/` and `literature/ui/filters.py` | Contributor change |
| `reference_pages/templates/reference_pages/venue_index.html`, `venue.html`, `_side_picker.html`, `venues.py` | The journal and publisher pages | `literature/ui/templates/literature/ui/` and `literature/ui/venues.py` | Venue pages |
| `reference_pages/tailwind/index.css` | Classes the templates and scripts write | `literature/ui/tailwind/index.css` | Whichever lands first |

### Screens

Addresses as seeded by `seed_reference_pages_prototype` on a fresh database; primary keys move
when it runs again, so the title says which reference to open. Check each at 390 px and 1400 px,
as `editor.user` and as `regular.user`.

| Screen | Reference | Shows |
|---|---|---|
| Reference page, full | Attention Is All You Need | Conference paper, event date span, DOI, cite card |
| Reference page, long | A global compilation of continental heat flow… | 41 names (fold), organisation author, long abstract, keywords, timeline, related |
| Reference page, sparse | PEP 20 – The Zen of Python | No names, completion prompt |
| Reference page, text date | Thermal conductivity of sedimentary rocks… | "in press" status, date held as text |
| Reference page, other roles | If on a Winter's Night a Traveler | Translator, original title and date |
| Edit page | Any of the above, `/update/` | Type-aware fields, contributors, identifiers |
| Edit page, refill | Deep learning, `/update/`, "Check against the DOI" | The comparison dialog |
| Add, start | `/catalogue/add/` | Find box, tiles |
| Add, results | `/catalogue/add/` with `10.1093/gji/ggz376`, then a list | Found, duplicate, failed |
| Add, by hand | `/catalogue/add/?type=thesis` | Thesis labels and placeholders |
| Add, by hand, event | `/catalogue/add/?type=event` | Chair and Organizer buttons, no Author |
| Import, start | `/catalogue/import/` | Drop zone, format buttons |
| Import, review | `/catalogue/import/` with `demo/seed/batch-import-sample.bib` | 13 entries and a comment: 8 new, 3 flagged (DOI as a link, DOI, exact title), 1 near-duplicate exact matching misses, 1 error (a place of publication too long to store) |
| Journals | `/catalogue/journals/`, then Earth System Science Data | Index (no link across to publishers), journal page, pickers |
| Publishers | `/catalogue/publishers/` | Index, publisher page |
| Contributor | Lena Larsen (credited on two references, 12th of 41 on one) | Sidebar, toolbar, cards, bold name past the sixth |

## Data model

No new tables. One preference group (`citation`, field `style`) on the user model through
django-object-preferences; owned by feature 2. The editor writes the existing `Item`, `Name`,
`ItemName`, `ItemDate` and `ItemIdentifier`.

## Decisions

The maintainer's decisions and rejections, dated, as recorded on [issue 213](https://github.com/FAIR-DM/django-literature/issues/213).

- 2026-12-12: The add page is accepted as built.
- 2026-12-12: The live citation moves from the side rail to a full-width bar along the foot of the page; the rail version is kept for later.
- 2026-12-12: "Type", never "kind", in every label.
- 2026-12-12: A view setting shows or hides help text.
- 2026-12-12: The contributor rows stay as they are (editing inline). Showing each name as text and editing it in a dialog was considered and set aside for now.
- 2026-12-12: Role buttons match the dashed identifier buttons, follow the reference type, and end with "Other"; a new row joins its role's group.
- 2026-12-12: The form layout (side rail, section links, unsaved marker, Ctrl+S, Cancel) and the typed row set should become options in django-mvp-forms.
- 2026-12-12: The import pages are redesigned to match.
- 2026-12-12: The editor's footer citation must sit on the bottom edge of the window.
- 2026-12-12: Each reference type needs a complete list of the roles it typically credits.
- 2026-12-12: An end date can be removed again.
- 2026-12-12: Contributor rows are grouped by role, with a divider between groups and no moving across them.
- 2026-12-12: Possible duplicates in an import are each ticked to be left out, and can be unticked one by one.
- 2026-12-12: The reference page's sidebar aligns with the title and sticks to the top.
- 2026-12-12: The contributor page is redesigned: filters, a sidebar about the contributor, and a new reference card.
- 2026-12-12: The editor's preview bar spans the full width, is called "Preview", folds to its header, and opens from anywhere on the header.
- 2026-12-12: Delete moves into the rail under a large Save, beside Cancel; the rail aligns with the first card.
- 2026-12-12: The reference page gets the same preview bar; "Copy citation" leaves the toolbar; "Read online" replaces "Read at publisher"; "In text"; exports appear once; action menus use horizontal dots.
- 2026-12-12: Every list of references uses the reference card.
- 2026-12-12: Journals and publishers get pages, without models, addressed by a query parameter.
- 2026-12-12: Contributor sidebar: "Frequent co-contributors" and "Published in", as nav pickers with search; no Add button.
- 2026-12-12: Filters use django-mvp-forms toolbar dropdowns: a year range, Tom Select lists that stay open.
- 2026-12-12: Editor: space under the last card; Cancel before Delete. Row controls stay inline as they were, up and down included (needed for WCAG 2.5.7); a row menu was tried and rejected.
- 2026-12-12: The preview bar remembers whether it is open.
- 2026-12-12: Reference page: no actions menu; Read online, Edit, Copy link and Delete as buttons, a row on a phone. On a wide screen the stack at the top of the sidebar was replaced: Read online heads Find it, Export follows, and Edit, Copy link and Delete sit in a small row at the end.
- 2026-12-12: Filters: full-size buttons, a joined search, Year as one joined From – To row; Type and Language without Tom Select.
- 2026-12-14: The Year filter's From – To row fills the full width of its panel.
- 2026-12-12: The card shows the citation key. "Co-contributors", not "Frequent co-contributors".
- 2026-12-12: No link across between the journals and publishers indexes.
- 2026-12-12: Import: "Review import"; counts "new", "flagged", "skipped", "errors", in line and clickable-looking; "N entries" alone; badges New / Skipped beside the tick, the duplicate note hidden once unticked; the alert's buttons at its start.
- 2026-12-12: Every list of references uses the same filter toolbar, the publications table included.
- 2026-12-12: Exact DOI and title matching is enough for now; looser matching is https://github.com/FAIR-DM/django-literature/issues/214.

## Faked or skipped

| What | The rebuild has to | Feature |
|---|---|---|
| The editor needs JavaScript: it posts one JSON value | Decide whether the page must work without it, and if so post ordinary fields | Editor change |
| citation-js loads as one 2.9 MB file on first use | Bundle only `@citation-js/core` with the CSL, BibTeX and RIS plugins, or format on the server | Feature 2 |
| The seven CSL style files are CC BY-SA 3.0, vendored into the app | Decide whether they ship in the package, are fetched, or are left to the project | Feature 2 |
| A web address is fetched from the server with no check on where it points | Refuse private, loopback and link-local addresses, cap size and redirects | Feature 1 |
| Lookups run inside the request, 12 s timeout each, cached for a day in the default cache, no rate limit; no contact address in the user agent | A polite user agent with a contact address (Crossref asks for one), a limit per user, and a sensible cache | Feature 1 |
| Duplicates are matched by DOI, ISBN, PubMed id and exact title only | Decide whether that is enough | Feature 1 |
| Drag to reorder needs a mouse; touch uses the buttons | Check `c-mvp.reorder`, test with a screen reader | Editor change |
| The editor's own text is in the script, not translated | Move it into templates or a catalogue for translation | Editor change |
| Every stored family name is sent with the page for completion (up to 2,000) | Complete from the server as the person types | Editor change |
| A date held only as text is kept when left blank, and replaced when a date is typed | Confirm against `docs/ui/add-and-edit-form.md` "Imported text" | Editor change |
| Possible duplicates are found by DOI and exact title only (looser matching: https://github.com/FAIR-DM/django-literature/issues/214), and left out by position in the file | Match more loosely if needed; the confirmation leaves entries out by position, so the staged file must not change between preview and confirm (it can't today) | Import change |
| The contributor sidebar counts are worked out on every page view, with no caching | Fine at catalogue sizes seen so far; cache or precompute if not | Contributor change |
| The format is suggested from the file's name (the package's own rule is that the format is chosen, never detected) | Confirm this reading of that rule: the person still sees and can change the choice | Import change |
| There is no way to export a set of references (a list, a search, a contributor's work); each reference exports alone | A list-level export in BibTeX, RIS and CSL JSON | Not yet a feature |
| Journals and publishers are matched on their stored text, so spelling variants are separate pages | Accept, or add a stored name later | Venue pages |
| No tests, no documentation | Written with the features | All |

## What it replaces

- `literature/ui/templates/literature/ui/item_detail.html` and `literature/ui/fields.py`
  `field_sections`: replaced by the new reference page.
- `literature/ui/forms.py` `ItemForm`, `literature/ui/inlines.py` (one contributor formset per
  role, the identifier formset), `literature/ui/formlayout.py` (the tabbed crispy layout),
  `literature/ui/templates/literature/ui/item_form*.html`, `contributor_datalist.html` and
  `literature/ui/static/literature/item-form.js`: replaced by the editor. `ItemForm` may be imported
  by projects, so removing it is a breaking change for the package's release notes.
- `docs/ui/add-and-edit-form.md` (it describes the four tabs) and parts of `docs/ui/displaying.md`.
- No tables are dropped and no data moves.
