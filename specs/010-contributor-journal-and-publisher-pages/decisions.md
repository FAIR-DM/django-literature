# FS-010 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/spec.md (from its Clarifications: the clarification scan's opening line and its question on a contributor's own page, reversed; the question asked when the specification was approved, which added the page)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/decisions.md (D4, a contributor has a page of their own; D7, identical stored names are not merged; D15, the credit row extends the catalogue row, also FS-007's; D18, the contributor page is a list view)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/spec.md (from its Clarifications: the clarification scan's question on search and filters on the contributor page; also FS-008's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/decisions.md (D9, the contributor page stays as it is; also FS-008's)

Each section below keeps its own R- or D-number, and the D-, FR-, SC-, US- and T-numbers it cites belong to the old specification named in the section's "From 0NN." line: 006 is browsing the catalogue in an opt-in front end (its reference page is now FS-009, its contributor, journal and publisher pages FS-010, its installation FS-006, its reference component and card FS-007 and its list FS-008), and 010 is searching and filtering the catalogue (now FS-008). A T-number names a task in that specification's task list, `tasks.md`, and a plan D-number a decision in its `plan.md`; neither file is carried over. Bare issue numbers (#45) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`. The clarifications, which were each old specification's questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## A contributor has a page of their own

From 006, clarification session 2026-08-11 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: A contributor is stored as a shared record across items, so a page listing everything one contributor worked on is a short step from here. Is it in scope? → A: ~~No. The request names one list and one reference page, and no sibling issue in R6 owns a contributor-centred view.~~ *(Reversed when the specification was approved — see that session below.)*

From 006, clarification session 2026-08-11 (specification approval).

- Q: Does the feature cover a contributor's own page, reachable by browsing to a name and showing everything they worked on? → A: Yes, added when the specification was approved, on the maintainer's instruction. A contributor's name on a reference page becomes a link to that contributor's page, which lists the items they contributed to and the role they held on each. It is a browsing destination reached by navigation, distinct from filtering the catalogue by contributor, which stays with #49. This reverses the scan's answer above, which had ruled it out as unrequested scope.

From 006.

### D4 — A contributor has a page of their own
**Reversed when the specification was approved, 2026-08-11.** The original decision is kept below, because the
reasoning that produced it is what the reversal answers.

~~**Chosen**: Out of scope. Contributors are shown on the reference page and are not themselves
navigable. The request names one list and one reference page, and no sibling issue in R6 owns a
contributor view, so building it here is new scope rather than a slice of agreed scope, and it would
set the boundary against #49's filtering by contributor without that feature having a say.~~

**Ambiguity**: A `Name` is stored shared across items, so a page collecting everything one
contributor worked on is a small step from the reference page. The scan ruled it out as unrequested.
When the specification was put to him for approval, the maintainer asked for it directly, which settles the "unrequested" half of that
reasoning and leaves the boundary question against #49 open.

**Chosen**: In scope, as User Story 4. A contributor's name on a reference page links to that
contributor's page, which shows the name as stored and the items they are credited on with the role
they held on each, paginated and ordered as the catalogue is.

**Why defensible**: The boundary against #49 holds, and it is a difference in kind rather than a line
drawn for convenience. This page is a destination reached by following a link from a reference the
reader is already looking at, and it answers a question the store can answer directly, since
contributors are stored once and shared. #49 is a query surface: text search over the catalogue and
facets the reader chooses, of which contributor is one. The two can coexist without either owning
the other, and #49 may later link into these pages rather than reimplementing them.

Priority P4 rather than P3: it is the only story none of the others depend on, so it is the last
built and the cheapest to lose if the build is cut short. The opt-in guarantee stays at P3 because it
is a property that has to hold from the moment the app exists, and adding surface before it is
verified is how it gets lost.

**ADR:** none — a scope decision, settled when the specification was approved and recorded there.

### D18 — The contributor page is a list view, not a detail view that paginates

**Ambiguity**: US-4 built the contributor page as an `MVPDetailView` of `Name` that assembled a
`Paginator` by hand and set `page_obj`, `grid_config`, `list_item_template` and `empty_state` into
the context itself, because a detail view does not mix in django-mvp's list machinery. Raised in the
final review before merging: the view reproduced logic django-mvp already owns.

**Chosen**: `ContributorDetailView` subclasses `ItemListView`. The page is the catalogue filtered to
one contributor's credits, so pagination, page size, the empty state, the grid configuration and the
not-found on an out-of-range page all arrive with `MVPListView`. What remains is the part the base
class cannot know: the contributor is the page's subject, and each row carries the roles that
contributor held. `contributor_detail.html` is deleted; the page renders through `item_list.html`.

**Why defensible**: FR-036 requires the list to paginate and order exactly as the catalogue does.
Inheriting the catalogue view states that, where the hand-built version restated it and could drift
from it — the page size was already being read off `ItemListView` to stop exactly that. Around fifty
lines of view code and one template go with it, and every acceptance test for the page passes
unchanged, including the two-roles case, the past-the-end 404, the missing-contributor 404 and the
empty state.

**Cost named**: the counted line above the list now reads "Showing 1-3 of 3 references" rather than
"3 credited references", because the template is shared. No requirement names that wording.

**ADR:** none — a view composed from the app's own catalogue view, inside this app.

## Names are never merged

From 006.

### D7 — Identical stored names are not merged
**Ambiguity**: The contributor page makes the store's lack of name de-duplication visible for the
first time. Two `Name` records holding the same family and given values are two records, so a person
imported from two different files has two pages, each showing half their work.

**Chosen**: The interface reports the store. Identical names keep separate pages, and no attempt is
made to decide that two records are the same person.

**Why defensible**: Merging is authorship disambiguation, which is a research problem in its own
right and one that established reference managers get wrong regularly. Guessing it inside a browse
page would make the interface assert something the catalogue does not hold, and the reader would
have no way to see that a merge had happened or to correct it. Reporting the store keeps the page
honest, and it leaves de-duplication available as a feature that can be specified properly, with the
maintainer deciding what evidence justifies a merge.

**ADR:** docs/adr/0017-identical-stored-names-are-not-merged.md

## One card in every list, the contributor's page included

From 006.

### D15 — The credit row extends the catalogue row rather than restating it

**Ambiguity**: FR-034 requires a credit row on the contributor page to carry what a catalogue entry
carries. US-4 delivered that by copying `item_list_item.html` into `contributor_item.html` and adding
the roles line, which satisfies the requirement on the day and lets the two drift apart on any later
day.

**Chosen**: `contributor_item.html` extends `item_list_item.html` and fills one block with the roles
line. The catalogue row is defined once.

**Why defensible**: the requirement is that the two stay the same, so inheritance states it rather
than a convention restating it. Twenty duplicated lines went with it, and a change to what a
catalogue entry shows now reaches the contributor page by construction. Applied when the stories were combined, with
the full suite green before and after.

**ADR:** none — one template extending another, inside this app.

## Search and filters on the contributor page

From 010, clarification session 2026-08-20 (clarification scan), which opens with the same line as 006's scan, quoted above.

- Q: The contributor page is the third place in the front end that lists items. Does it get search and filtering? → A: No. It stays as it is, which is the same boundary the table view (009, now FS-008) drew when it left that page on cards.

From 010.

### D9 — The contributor page stays as it is

**Ambiguous:** the contributor page is the third place in the front end that lists items, and it is
built on the card list this feature is adding search to.

**Chosen:** it is unchanged, and offers neither search nor filters.

**Why defensible:** the page exists to answer one question — everything this person is credited on
— and a reader who has arrived there has already narrowed the catalogue by contributor. Searching
within it is a different feature with no demand behind it yet. This is the same boundary the table view (009, now FS-008)
drew when it left the contributor page on cards while the catalogue became a table, and holding the
boundary in the same place twice is worth more than the small convenience of moving it.

Unchanged to a reader is not unchanged in the code: the page subclasses the catalogue today, and the
catalogue is becoming a filtered view. Keeping the page as it is therefore means taking it off that
inheritance and giving it the catalogue's configuration directly, which plan D-6 sets out. Turning
the controls back off from underneath a filtered ancestor is not available — it generates a filterset
over the whole model and raises.

**ADR:** none — a scope boundary, and the mechanism that holds it is recorded in ADR 0025.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### The contributor page

- **The page carries the catalogue's search and filters** (010's clarification answer under "Search and filters on the contributor page" and its D9: "it is unchanged, and offers neither search nor filters"). Since https://github.com/FAIR-DM/django-literature/pull/232 (issues https://github.com/FAIR-DM/django-literature/issues/219 and https://github.com/FAIR-DM/django-literature/issues/220), `ContributorDetailView` (`literature/ui/views.py`) sets `filterset_class = ItemFilterSet` and draws `<c-literature.filter-toolbar>`, and the Type and Language choices count only the references the page lists (FS-008). The docstring of `CatalogueListMixin` still says subclassing `ItemListView` "would hand the contributor page a search box and filters it must not have".
- **A list view of its own, not the catalogue's** (D18: "`ContributorDetailView` subclasses `ItemListView` … `contributor_detail.html` is deleted; the page renders through `item_list.html`"). `ContributorDetailView` is `CatalogueListMixin` and django-mvp's `MVPListView`, the card configuration `ItemListView` also takes, so it pages and orders as the catalogue's card list does (24 a page, newest first). It renders `literature/ui/templates/literature/ui/contributor_page.html`, not `item_list.html`, because the page has a heading and a sidebar of its own (issue 219). D18's cost, the counted line, now reads "N references" in the filter toolbar. The page is headed by `<c-literature.page-heading>`: the initials (an organisation, a literal with no family name, takes a mark instead), what kind of record it is, the name in reading order (`name_text`) and how many references over which years (`scope_summary`, `literature/ui/scopes.py`). The sidebar shows "Credited as" with a count for each role, the reference types as bars (`<c-literature.type-bars>`), and "Co-contributors" and "Published in" as searchable lists (`<c-literature.side-picker>`) fed by `literature:facets` (FS-008).
- **The credit row is the card, given props** (D15: "`contributor_item.html` extends `item_list_item.html` and fills one block with the roles line"). `contributor_item.html` is gone. Every list renders `item_list_item.html`, which draws `<c-literature.item-card>` (FS-007) with the row's `highlighted_name_pks` and `highlighted_roles`; `ContributorDetailView.get_context_data` sets both on each reference of the page, so the contributor's names are in bold and each role other than author is a badge.
- **Records spelled alike are counted and can be joined in** (D7: "Identical names keep separate pages, and no attempt is made to decide that two records are the same person"). That still holds, and the page now says how many other records are spelled exactly the same (`ContributorDetailView.same_spelling`, through `spelling_q`), and "Include their references" (`?same=1`) widens the list, the heading and the sidebar to them. The records are never merged (ADR 0017, ADR 0031).

### Journals and publishers

- **A journal's or publisher's page does not page as the catalogue does** (006's US6, which gives these pages "the same filter toolbar as the catalogue", and FR-036, which ties only the contributor page to the catalogue's paging). `VenueDetailView.paginate_by` is 20 (`literature/ui/venues.py`), where the catalogue's card list and the contributor page take 24, and the index pages list 40 a page (`INDEX_PAGE_SIZE`) with Previous and Next links.
- **The menu entries are the mounted app's** (006's FR-046: "each an entry in the catalogue's menu"). Journals and Publishers are entries of `LiteratureMenu` (`literature/ui/mounted.py`), the menu a project gets by mounting `LiteratureApp`. A project that includes `literature.ui.urls` itself draws its own menu.
