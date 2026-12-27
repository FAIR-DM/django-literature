# FS-010: Contributor, journal and publisher pages

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp)

A reader who recognises a name, a journal or a publisher on a reference follows it to everything the catalogue holds under it. A contributor's page lists every reference a name record is credited on, in any role, as the catalogue's reference cards with that contributor in bold and their other roles named, headed by their initials, their name and the span of years, with a sidebar of the roles they are credited as, their reference types, and their co-contributors and journals as searchable lists. Names are never merged: when other records are spelled exactly the same, the page says how many and lets the reader include their references, and each record keeps its own page. A journal's or publisher's page lists the references holding that text, with a sidebar of its abbreviations and ISSN, its types, its frequent contributors and the publishers or journals it appears with. Journals and publishers are not stored: a journal is the "published in" text of an article type, a publisher is the publisher text, matched as stored ignoring case, so the same journal written two ways is two pages. Index pages list every journal and every publisher with how many references each holds. Every one of these pages carries the catalogue's search and filters over the references it lists. A developer can use what these pages count in code of their own.

## User stories

### US-1 — A reader follows a contributor's name to everything they are credited on — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a contributor's name on a reference's page (FS-009), a reference card (FS-007) or a row of the catalogue's table (FS-008), **When** the reader follows it, **Then** that contributor's page opens.
2. **Given** a contributor credited on several references, **When** their page is opened, **Then** each reference is listed as the reference card every list uses, with this contributor's name in bold and each role they hold on it other than author named on the card.
3. **Given** a contributor holding two roles on one reference, **When** their page is opened, **Then** the reference appears once.
4. **Given** a contributor credited on more references than fit on one page, **When** their page is opened, **Then** the list pages as the catalogue's card list does, 24 at a time, the most recently added first, with the same navigation, and a page number past the end is a not-found.
5. **Given** a contributor credited on thousands of references, **When** their page is opened, **Then** it holds one page of them, and the number of database queries does not grow with how many there are.
6. **Given** a person, **When** their page is opened, **Then** it is headed by their initials, the word "Contributor", their name given name first, and how many references over which years ("12 references · 1998–2021"). **Given** an organisation or a name stored unsplit, **Then** the name is shown as the store holds it, and an organisation is marked by an icon and the word "Organisation".
7. **Given** a contributor credited on nothing, **When** their page is opened, **Then** it renders and says they are not credited on anything yet.
8. **Given** an address naming no stored contributor, **When** it is requested, **Then** the answer is a not-found.
9. **Given** a contributor's page, **When** its breadcrumb is read, **Then** it links to the catalogue and then names the contributor.

### US-2 — A reader learns who a contributor is in the catalogue — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a contributor's page, **When** its sidebar is read, **Then** "Credited as" lists each role they hold with how many references credit them in it, most first.
2. **Given** a contributor's page, **When** its sidebar is read, **Then** "Reference types" shows each type their references fall into as a bar with its count, coloured by the type's family (FS-007).
3. **Given** a contributor credited alongside other names, **When** the reader searches "Co-contributors", **Then** the list shows the other names credited on these references, the most credited first, each with its count and linking to its contributor page, eight at a time with more on request.
4. **Given** a contributor whose references appeared in journals, **When** the reader searches "Published in", **Then** the list shows those journals, most first, each with its count and linking to its journal page.
5. **Given** a contributor with no co-contributors or no journal, **When** the sidebar is drawn, **Then** that list is left out.

### US-3 — A reader sees the records spelled like a contributor's and can include their references — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** other name records spelled exactly the same, every part alike ignoring case and an organisation by its literal, **When** the contributor's page is opened, **Then** the sidebar says how many there are and that they may or may not be the same person.
2. **Given** that notice, **When** the reader follows "Include their references", **Then** the list, the heading and the sidebar widen to every record spelled alike, "Co-contributors" counts over all their references and leaves every one of those records out, and "Show this record's references only" takes the page back.
3. **Given** two records holding the same name, **When** either page is opened without including the other, **Then** it lists only its own record's references. Neither record is merged into the other, and each keeps its own page.
4. **Given** a name holding only a given name, or no part at all, **When** records spelled alike are looked for, **Then** it is not counted as spelled like every other such name.

### US-4 — A reader narrows the references on a contributor's, journal's or publisher's page — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a contributor's, a journal's or a publisher's page, **When** it is opened, **Then** it carries the catalogue's toolbar: the search box and the Type, Year and Language dropdowns (FS-008), how many references match and, when a filter is in force, Clear filters.
2. **Given** that toolbar, **When** its Type or Language dropdown is opened, **Then** it offers only the values this page's references hold, each counted over them.
3. **Given** a search or a filter, **When** it is applied, **Then** only this page's references that match are listed.
4. **Given** a journal's or publisher's page, **When** the toolbar is submitted, **Then** the page stays on that journal or publisher. **Given** a contributor's page widened to the records spelled alike, **Then** it stays widened.

### US-5 — A reader follows a journal or a publisher to everything it holds — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a journal or a publisher on a reference's page (FS-009) or on an index page, **When** the reader follows it, **Then** its page opens.
2. **Given** a journal's page, **When** it is opened, **Then** it lists, as reference cards, the references of an article type whose "published in" text is the journal's, ignoring case, 20 at a time. **Given** a publisher's page, **Then** it lists the references of any type whose publisher text is the publisher's, ignoring case.
3. **Given** the same journal written two ways beyond case, **When** each is followed, **Then** they are two pages.
4. **Given** a journal's or publisher's page, **When** it is opened, **Then** it is headed by a mark, the word "Journal" or "Publisher" linking to its index, the name (a journal's in italics), and how many references over which years, and its breadcrumb runs from the catalogue through the index to the name.
5. **Given** a page asked for with no name, or for text no reference holds, **When** it is requested, **Then** the answer is a not-found.
6. **Given** a journal or publisher holding many references, **When** its page is drawn, **Then** the number of database queries does not grow with how many it holds.

### US-6 — A reader learns about a journal or a publisher from its sidebar — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a journal's page, **When** its sidebar is read, **Then** "Abbreviated as" lists the short titles and journal abbreviations its references carry, and "ISSN" the ISSNs they carry. **Given** a publisher's page, **Then** no abbreviation is shown.
2. **Given** a journal's or publisher's page, **When** its sidebar is read, **Then** "Reference types" shows the types it holds as bars, and "Contributors" is a searchable list of the names credited on its references, the most credited first.
3. **Given** a journal whose references name a publisher, **When** its sidebar is read, **Then** "Publishers" is a searchable list of them, most first, and a publisher's page lists its journals the same way. **Given** none, **Then** that list is left out.

### US-7 — A reader browses every journal or every publisher — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the journals index, **When** it is opened, **Then** it lists every journal of the catalogue's articles, magazines and newspapers with how many references it holds, most first. A book's title is not a journal. Spellings that differ only in case are one row.
2. **Given** the publishers index, **When** it is opened, **Then** it lists every publisher text of any type of reference in the same way.
3. **Given** either index, **When** the reader searches it, **Then** only the names holding the text, ignoring case, remain, with how many were found.
4. **Given** more than forty, **When** an index is opened, **Then** it pages forty at a time with Previous and Next, keeping the search.
5. **Given** a row, **When** the reader follows it, **Then** that journal's or publisher's page opens. Neither index links to the other.
6. **Given** an empty catalogue or a search matching nothing, **When** an index is opened, **Then** it renders and says nothing matches.
7. **Given** a project that mounts the catalogue as a django-mvp app (FS-006), **When** its menu is read, **Then** Journals and Publishers are entries.

### US-8 — A developer works out what a page about a contributor, journal or publisher says — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `JOURNAL` or `PUBLISHER` from `literature.ui.scopes`, **When** the developer calls `q(name)`, **Then** it filters `Item` to the references that venue holds, the name matched whole and ignoring case, never as a wildcard or a part. **Given** `q()`, **Then** it filters to every reference holding a venue of that kind. `url(name)` gives the venue's page.
2. **Given** a queryset of references, **When** the developer calls `venues_in(items, search)`, **Then** it returns each venue of that kind those references appeared in with how many, most first, spellings alike but for case as one.
3. **Given** a queryset of references, **When** the developer calls `scope_summary(items)`, **Then** it returns how many references there are, counted once each, the first and last year an issued date begins in (none when no reference holds one) and each type held, most first, with its label, count, share and badge colour.
4. **Given** a queryset of references, **When** the developer calls `people_in(items, exclude)`, **Then** it returns each name record credited on them with how many references credit it, most first, records spelled alike as separate entries and the excluded names left out.
5. **Given** a `Name`, **When** the developer calls `name_text(name)` or `spelling_q(name)` (`literature.ui.contributors`), **Then** they get the name in reading order, or the filter that finds every record spelled exactly like it.

## Behaviour

### The contributor page

- `ContributorDetailView` (`literature/ui/views.py`) serves `literature:contributor-detail` at `contributors/<int:pk>/`. It is `CatalogueListMixin` with django-mvp's `MVPListView`, the card configuration the catalogue's card list uses (FS-008): each reference drawn by `literature/ui/item_list_item.html` as `<c-literature.item-card>`, prefetched by `ReferencePage.with_credits`, 24 a page in the store's order, newest first, and a page past the end a 404. `contributor` resolves the `Name` once and is a 404 when there is none. The page is titled with `name_text`, else `str(name)`, and its breadcrumb links to the catalogue.
- `get_queryset` filters the catalogue to the references crediting the page's name records (`name_pks`) and makes them distinct, so a reference held under two roles appears once.
- `get_context_data` sets `highlighted_name_pks` (the page's name records) and `highlighted_roles` (the labels of every role other than author they hold on it) on each reference of the page, which the card draws as bold names and role badges (FS-007). It adds the heading's initials (the given and family names' first letters, else the name's first letter), `is_organisation` (a literal with no family name) and its label, the `summary` from `scope_summary`, `credited_as` (each role with the distinct references credited in it, most first), whether there are co-contributors and journals, the two picker addresses from `facet_url`, and the count of records spelled alike.
- `literature/ui/templates/literature/ui/contributor_page.html` extends django-mvp's `list_view.html`. It draws `<c-literature.page-heading>` with the initials or the organisation's icon, `<c-literature.filter-toolbar>` in `page.toolbar`, and the sidebar ("About this contributor"): "Credited as", `<c-literature.type-bars>`, `<c-literature.side-picker>` for "Co-contributors" and "Published in", and the notice about records spelled alike. Its empty state reads "Not credited on anything yet". The directory offers Add to someone holding `literature.add_item` (FS-006).

### Records spelled alike

- `same_spelling` finds the other records matching `spelling_q` (`literature/ui/contributors.py`): every part (family, given, the two particles, suffix, literal) equal ignoring case, a blank part matching only a blank part, and a record with no part at all matching nothing. `?same=1` (`including_same`) adds them to `name_pks`, so the list, the summary, "Credited as" and the pickers (`same=1` on their addresses) widen; the filter form carries it as a hidden field. Records are never merged (ADR 0017, ADR 0031).

### The journal and publisher pages

- `literature/ui/scopes.py` defines a `VenueKind` for each: `JOURNAL` reads `container_title` on the types in `JOURNAL_TYPES` (journal, magazine and newspaper articles, a generic article, a review and a book review), `PUBLISHER` reads `publisher` on any type. `q` matches a name with `iexact`, `url` addresses its page with `?name=`, and `venues_in` groups by the lower-cased text, counts, and shows each group as the spelling that sorts last, most held first, ties by name or, with `newest_first`, by the newest reference.
- `VenueDetailView` (`literature/ui/venues.py`) serves `literature:journal-detail` (`journals/view/`) and `literature:publisher-detail` (`publishers/view/`), its `kind` set in `literature/ui/urls.py`. It is `CatalogueListMixin` with `MVPListView`, 20 a page, with no directory actions. `venue` reads `?name=` and is a 404 when blank; `get_queryset` is a 404 when no reference holds it. `get_context_data` adds the `summary`, a journal's abbreviations (`container_title_short` and `journal_abbreviation`, sorted), the ISSN identifiers, the other kind and whether any reference holds one, and the picker addresses; the filter form carries the name as a hidden field.
- `literature/ui/templates/literature/ui/venue_page.html` draws `<c-literature.page-heading>` with the kind's icon, the kind linking to its index and a journal's name in italics, the toolbar, and the sidebar: "Abbreviated as" and "ISSN", `<c-literature.type-bars>`, a "Contributors" picker and, when held, the other kind's picker.

### The index pages

- `VenueIndexView` serves `literature:journal-index` (`journals/`) and `literature:publisher-index` (`publishers/`). It lists `venues_in` over the whole catalogue, narrowed by `?q=`, forty a page (`INDEX_PAGE_SIZE`), with the total found. `literature/ui/templates/literature/ui/venue_index.html` heads it with the kind's title and lead sentence, draws the search form, each venue as a row linking to its page with a count badge, Previous and Next, and "Nothing matches." when the page is empty.
- `LiteratureMenu` (`literature/ui/mounted.py`) carries "Journals" and "Publishers" entries beside "Publications", for a project that mounts `LiteratureApp`.

### The heading and sidebar pieces

- `<c-literature.page-heading>` draws a mark slot, the kind (a link when `kind_href` is given), the name and "N references" with the first and last year, one year when they are equal, from `scope_summary`.
- `<c-literature.type-bars>` draws one bar per type with its label and count, as a progress bar in the type's family colour.
- `<c-literature.side-picker>` is django-mvp's `c-nav-picker` fed by a `literature:facets` address: a search box, the rows as links with counts, "None found" when empty and a control for more. What `literature:facets` answers is FS-008's (US-7).

### Translation

- The headings, sidebar labels, notices, the empty states, the index titles and lead sentences, "Search", "Previous" and "Next", and the counts ("N references", "N found", the records spelled alike) are translatable, the counts with plural forms. A role is shown by its translated label and a type by its translated label.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **A contributor has a page of their own**, reached by following a name. It is a destination, not a filter over the catalogue, and it is addressed by the name record's primary key, because a stored name is not unique (ADR 0015).
- **Names are never merged** (ADR 0017). Records spelled exactly alike are counted and can be included on request; deciding that two records are one person is not attempted.
- **The contributor page is the catalogue's card list narrowed to one name**, so it pages, orders and draws its cards as the catalogue does.
- **Journals and publishers are text, not records.** A journal is the "published in" text of an article type, a publisher the publisher text, matched as stored ignoring case. No model is added.
- **Every list of references carries the same toolbar**, with choices counted over what the page lists.
- **Presentation only**: no model, field or migration.

## Out of scope

- Installing the web interface, the page shell and the mounted app, and who may read: FS-006.
- The reference card and type families: FS-007.
- The catalogue, its toolbar and the JSON the sidebar lists search (`literature:facets`): FS-008.
- A reference's own page, where the names, journal and publisher are linked from: FS-009.
- Joining contributor records that name the same person, asked for in https://github.com/FAIR-DM/django-literature/issues/112: not specified.
- Storing journals or publishers as records of their own: not planned.

## Code

- `literature/ui/views.py` (`ContributorDetailView` with `contributor`, `same_spelling`, `including_same`, `name_pks`, `get_queryset`, `get_page_title`, `get_breadcrumbs`, `get_context_data`; `CatalogueListMixin`)
- `literature/ui/venues.py` (`VenueIndexView`, `VenueDetailView` with `venue`, `get_queryset`, `get_breadcrumbs`, `get_context_data`; `INDEX_PAGE_SIZE`)
- `literature/ui/scopes.py` (`VenueKind` with `q`, `url`, `venues_in`; `JOURNAL`, `PUBLISHER`, `VENUE_KINDS`, `JOURNAL_TYPES`, `scope_summary`, `people_in`, `facet_url`)
- `literature/ui/contributors.py` (`name_text`, `spelling_q`)
- `literature/ui/mounted.py` (`LiteratureMenu`)
- `literature/ui/urls.py` (`literature:contributor-detail`, `literature:journal-index`, `literature:journal-detail`, `literature:publisher-index`, `literature:publisher-detail`)
- Templates: `literature/ui/templates/literature/ui/contributor_page.html`, `venue_page.html`, `venue_index.html`; `literature/ui/templates/cotton/literature/page_heading.html` (`<c-literature.page-heading>`), `type_bars.html` (`<c-literature.type-bars>`), `side_picker.html` (`<c-literature.side-picker>`)
- Tests: `tests/test_ui/test_views.py` (`TestContributorDetailView`, `TestReferencePageVenueLinks`, `TestWriteLinksFollowPermission`), `tests/test_ui/test_venues.py` (`TestVenueIndexView`, `TestVenueDetailView`), `tests/test_ui/test_scopes.py`, `tests/test_ui/test_contributors.py` (`TestNameText`, `TestSpellingQ`), `tests/test_ui/test_mounted.py`
- Docs: `docs/ui/catalogue.md` ("Contributors, journals and publishers"), `docs/reference/api/ui.md` (`literature.ui.scopes` and `literature.ui.venues`), `docs/adr/0017-identical-stored-names-are-not-merged.md`, `docs/adr/0031-completion-suggests-a-spelling-never-a-record.md`
