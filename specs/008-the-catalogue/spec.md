# FS-008: The catalogue

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp)

The catalogue is the web interface's list of every stored reference, at the `literature:item-list` route, and the page a reader starts from. By default it is a table, one row per reference: its title, citation key, authors, where it was published, when it was issued and its type, newest first, a page of 24 at a time, sortable by every column but the authors. A project that wants a public reading list rather than a tool for managing one names the card list in the `LITERATURE` setting instead, and the same route then serves the references as cards. Both carry the same toolbar: one search box that matches part of a title, a citation key, a contributor's name or an identifier, in any case, and dropdowns that narrow by type, issued year and language. Search, filters, sort and page all live in the address, so they survive a page move and a bookmark. What the catalogue is searched and filtered by is declared once, in `literature.ui.filters`, and the contributor, journal and publisher pages use the same toolbar over the references they list. Beside it sits the small JSON answer those pages' sidebars search.

## User stories

### US-1 — A reader browses the catalogue as a table — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a catalogue holding references, **When** a reader opens the catalogue, **Then** each reference is one row, and the columns are, in order, title, citation key, authors, published in, issued and type.
2. **Given** a reference with a title, **When** its row is read, **Then** the title cell shows the title and links to the reference's page.
3. **Given** a reference with no title, **When** its row is read, **Then** the title cell shows its short title, else its original title, else its volume title, else its citation key, and still links to the reference.
4. **Given** a reference with authors, **When** its row is read, **Then** the authors cell names them in their credited order, each linked to their contributor page. **Given** one with no authors but editors, **Then** the editors fill the cell.
5. **Given** a reference with more than three authors, **When** its row is read, **Then** the first three are named, followed by "and 1 other" or "and N others".
6. **Given** a reference with an issued date, **When** its row is read, **Then** the issued cell shows it at the precision stored, `2024`, `2024-04` or `2024-04-11`, a range as its two ends joined by a dash, and a date held only as text as that text. Another date slot never appears there.
7. **Given** a reference with no contributors, no issued date or no container title, **When** its row is read, **Then** that cell shows an empty-value marker, not nothing.
8. **Given** a reference, **When** its row is read, **Then** the type cell shows the type's translated label as a coloured badge.
9. **Given** a stored title or name holding markup, **When** its row is drawn, **Then** it is shown as text, never run as markup.
10. **Given** a catalogue that has never been sorted, **When** it is opened, **Then** the references most recently added come first.
11. **Given** more than 24 references, **When** the catalogue is opened, **Then** one page of 24 is shown with where in the catalogue the reader is and links to the other pages, and the next page shows the next rows under the same headings. **Given** a page number past the end, **Then** the answer is a not-found.
12. **Given** an empty catalogue, **When** it is opened, **Then** it says the catalogue holds nothing yet, rather than showing an empty table.
13. **Given** a page of references, **When** it is drawn, **Then** the number of database queries does not grow with the number of rows.

### US-2 — A reader sorts the catalogue by a column — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the title, citation key, published in, issued or type heading, **When** the reader follows it, **Then** the whole catalogue, not only the page shown, is reordered by that column. **When** they follow the same heading again, **Then** the order reverses.
2. **Given** the authors heading, **When** the reader looks at it, **Then** it offers no sort, and an address asking to sort by it changes nothing.
3. **Given** references some of which have no issued date, **When** the catalogue is sorted by issued date either way, **Then** every reference is still listed, the undated ones last.
4. **Given** a sort by type, **When** the order is read, **Then** it follows the stored CSL type, not the translated label.
5. **Given** two references with the same value in the sorted column, **When** the reader pages through, **Then** each appears on exactly one page.
6. **Given** a sort, **When** the reader moves to the next page, **Then** the sort still applies.

### US-3 — A reader finds a reference by searching for what they remember of it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the catalogue, **When** it is opened, **Then** a search box and its button sit at the start of the toolbar.
2. **Given** a reference whose citation key, title, short title, original title or container title contains a fragment, **When** the reader searches for it, **Then** the reference is among the results.
3. **Given** a reference crediting a contributor in any role whose family name, given name or literal name (an organisation, or a name never split into parts) contains a fragment, **When** the reader searches for it, **Then** the reference is among the results, once.
4. **Given** a reference holding an identifier, **When** the reader searches for it, **Then** the reference is among the results. **Given** a DOI typed with its `https://doi.org/` address or `doi:` label, in any case, **Then** the reference holding the bare DOI is found.
5. **Given** a fragment typed in another case than it is stored, **When** it is searched, **Then** it still matches.
6. **Given** a fragment found only in a reference's abstract or keywords, **When** it is searched, **Then** that reference is not among the results.
7. **Given** a fragment holding `%` or `_`, or a single character, **When** it is searched, **Then** it is matched as the literal text. **Given** a search of only spaces, **Then** the whole catalogue is shown.
8. **Given** several words, **When** they are searched, **Then** a reference matching any word in any of the searched fields is among the results, once.
9. **Given** a search that matches, **When** the results are shown, **Then** the page says how many references matched.
10. **Given** a search that matches nothing, **When** the results are shown, **Then** the page says no publications match and to try other words or fewer filters, keeps the search box and the filters, and does not say the catalogue is empty.
11. **Given** a search in force, **When** the box is cleared, **Then** the whole catalogue returns.
12. **Given** a search over many references, **When** a page of results is drawn, **Then** the number of queries does not grow with the number of results.

### US-4 — A reader narrows the catalogue by type, year and language — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a catalogue holding references, **When** it is opened, **Then** a Type and a Year dropdown follow the search box, and a Language dropdown once any reference records a language. **Given** a catalogue in which no reference records a language, or one holding nothing, **Then** the Language, or the Type, dropdown is left out.
2. **Given** the Type or Language dropdown, **When** it is opened, **Then** it lists as ticks the values the listed references hold, most held first, each with how many hold it: a type by its translated label, a language by its name, or by its code when the code has no name.
3. **Given** one type ticked, **When** the results are shown, **Then** only references of that type appear. **Given** two ticked, **Then** references of either appear.
4. **Given** a From year, a To year or both, **When** the results are shown, **Then** every result's issued date begins within the range, a date that is a year alone and a range beginning in that year included, and a reference with no issued date is left out.
5. **Given** a language ticked, **When** the results are shown, **Then** every result holds that stored language value.
6. **Given** two filters, or a filter and a search, **When** the results are shown, **Then** every result satisfies all of them, and the page says how many matched.
7. **Given** filters in force, **When** the page is read, **Then** the ticked values stay ticked, and each filter in force is named with a link that removes it alone; on the card list, a Clear filters link removes them all.
8. **Given** a value no listed reference holds, such as a type or a year nothing has, **When** it is applied, **Then** the page says nothing matched, without an error and without showing the whole catalogue.
9. **Given** a year that is not a number or lies outside 1 to 9999, or an address key the toolbar does not know, **When** the page is opened, **Then** that value alone is ignored, every other filter and the search still apply, and nothing raises an error.
10. **Given** a blank type in the address (`?type=`), **When** the page is opened, **Then** no type filter is in force.
11. **Given** a reference crediting the same contributor in two roles, **When** a filter or search matches it, **Then** it appears once.

### US-5 — A reader keeps the search, filters and sort while paging, and can come back to them — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a search, filters or a sort whose results span several pages, **When** the reader follows the link to another page, **Then** each of them is still in force, together, and the page is the next page of that result.
2. **Given** a search and a filter in force, **When** the reader sorts by a column heading, **Then** both survive and the sort applies to what they narrowed.
3. **Given** a sort in force, **When** the reader changes a filter, **Then** the sort survives, and it is not counted or shown as a filter.
4. **Given** a catalogue narrowed by a search, filters and a sort, **When** its address is bookmarked and opened again, **Then** the same references come back in the same order.

### US-6 — A reader browses a catalogue shown as cards — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

On a site that chose the card list (US-8).

**Acceptance scenarios**

1. **Given** a catalogue shown as cards, **When** a reader opens it, **Then** each reference is the reference card every list uses (FS-007), the most recently added first, 24 to a page, and the whole card opens the reference.
2. **Given** a catalogue shown as cards, **When** it is opened, **Then** it carries the same search box and the same Type, Year and Language dropdowns as the table, then how many references match and, when a filter is in force, a Clear filters link.
3. **Given** the same search and the same filters, **When** they are applied to the table and to the cards, **Then** both list the same references.
4. **Given** a search or a filter on the cards spanning several pages, **When** the reader moves to another page, **Then** it is still in force.
5. **Given** a sort in the address and no filter, **When** the cards are opened, **Then** no filter is shown as applied.
6. **Given** more references than fit on a page, a page number past the end, or an empty catalogue, **When** the cards are opened, **Then** they page, answer not-found or say the catalogue holds nothing, as the table does.

### US-7 — A reader searches the names, journals or publishers listed beside a page — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

The sidebars of a contributor's, a journal's and a publisher's page (FS-010) search this list as the reader types.

**Acceptance scenarios**

1. **Given** a journal or a publisher, **When** its people are asked for, **Then** the answer lists every name credited on its references, the most credited first, each with how many of its references credit it and a link to the contributor's page.
2. **Given** a contributor, **When** their co-contributors are asked for, **Then** the contributor themself is left out. **Given** the request widened to the records spelled alike, **Then** the references of every record spelled the same way are counted, and the records stay separate entries.
3. **Given** a contributor or a publisher, **When** its journals are asked for, **Then** the answer lists the journals its references appeared in, most first, each with how many and a link to the journal's page. **Given** a journal, **Then** its publishers are listed the same way.
4. **Given** some text, **When** the list is narrowed by it, **Then** only rows whose label contains it, ignoring case, remain.
5. **Given** more than eight rows, **When** the list is asked for, **Then** it answers eight, the total count and the address of the next eight.
6. **Given** a request naming nothing it can list or no scope it knows, a contributor that does not exist or a contributor key that is not a number, **When** it is made, **Then** the answer is a not-found.

### US-8 — A developer chooses whether the catalogue is a table or cards — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project that sets nothing, **When** the catalogue route is opened, **Then** the table is served.
2. **Given** `LITERATURE = {"CATALOGUE_VIEW": "literature.ui.views.ItemListView"}`, **When** the catalogue route is opened, **Then** the cards are served, with paging, the Add action and the toolbar, and nothing copied out of the package.
3. **Given** a dotted path to a subclass of either view, such as one with a different page size or a narrower queryset, **When** the catalogue route is opened, **Then** that view is served.
4. **Given** the setting changed, as `override_settings` does, **When** the next request arrives, **Then** it is served by the newly named view, and every other route still reverses and resolves.
5. **Given** `LITERATURE` that is not a dict, a `CATALOGUE_VIEW` that is not a string, a path that does not import, or a path that is not a class-based view, **When** the catalogue route is opened, **Then** `ImproperlyConfigured` is raised naming the setting and the value.
6. **Given** either presentation, **When** the developer looks for the card view, **Then** `ItemListView` is importable from `literature.ui.views` and routable on its own; the contributor, journal and publisher pages list cards whichever is chosen.
7. **Given** a user who does not hold `literature.add_item`, **When** they open either presentation, **Then** neither Add nor Import is shown.

### US-9 — A developer changes what the catalogue is searched and filtered by — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the package's views, **When** a developer reads where the search fields and filters are declared, **Then** they find them once, in `literature.ui.filters` (`SEARCH_FIELDS`, `ItemFilterSet`, `ItemTableFilterSet`), and every list of references, and the reference picker's search (FS-015), points at that definition.
2. **Given** a subclass of `ItemFilterSet` (and of `ItemTableFilterSet` for the table) set as a view's `filterset_class`, **When** the catalogue is opened, **Then** it searches and filters by the subclass's definition.
3. **Given** a filter set built over a narrower queryset, such as one contributor's references, **When** its type and language choices are read, **Then** they count only that queryset's references, each reference once.
4. **Given** `ItemTable` used in a developer's own view, **When** its rows are drawn, **Then** it reads the `contributors` and `item_dates` prefetches the developer's queryset supplies, and a row without them shows an empty-value marker instead of querying per row.

## Behaviour

### The route and the two presentations

The catalogue is the `literature:item-list` route, at the root of the web interface's URLs, and it is the one route whose view a project chooses. `catalogue` in `literature/ui/catalogue.py` serves each request through `catalogue_view_class()`, which reads `LITERATURE["CATALOGUE_VIEW"]` per request, defaulting to `DEFAULT_CATALOGUE_VIEW` (`literature.ui.views.ItemTableView`), and checks the setting's shape, the path's import and that it names a class-based view, raising `ImproperlyConfigured` with a translated message otherwise. All routes share one `include()` and namespace, so the view is chosen behind the name rather than by routing (ADR 0033). `ItemListView` stays public and documented, and nothing is deprecated.

Both views title the page "Publications" (`CATALOGUE_TITLE`) and name the collection "publications" mid-sentence (`CATALOGUE_NAME_PLURAL`, through `get_model_info`). Both declare Add and Import as directory actions shown only to a user holding `literature.add_item` (`HasPermission(ADD_PERMISSION)`); the pages they lead to check the permission themselves (FS-006). The table draws Import at the end of its toolbar (`item_table_page.html`); the card list draws Add but no Import (FS-014 US-9). The catalogue's own pages are open to everyone (ADR 0022, FS-006).

### The table

`ItemTableView` (`literature/ui/views.py`) is django-mvp-tables' `MVPTableView` over `ItemTable` (`literature/ui/tables.py`), 24 rows a page (`paginate_by`), rendered through `literature/ui/item_table_page.html`, which extends `table_view.html` and fills only its `page.toolbar` block with the filter form and the Import button. Its queryset prefetches the author- and editor-role `ItemName` rows with their names onto `contributors` and every `ItemDate`, so a page costs the same number of queries whatever its length. `ItemTable` declares no model and no fields, so django-tables2 adds no columns of its own, and uses django-mvp-tables' `django_tables2/bootstrap5-mvp.html` template, which draws the view's empty state ("Nothing in the catalogue yet") when the catalogue is empty; `Meta.default` is the empty-value marker "—".

The columns, in `Meta.sequence` order:

- **Title** (`title`): `render_title` takes the first of `title`, `title_short`, `original_title`, `volume_title` and `citation_key` and renders `table_title.html`, a link to `Item.get_absolute_url()`. `empty_values=()` makes an empty title reach the chain. It sorts on `title`.
- **Citation key** (`citation_key`), set in a monospaced face.
- **Authors** (`contributors`): `ContributorsColumn`, a `TemplateColumn` over `table_contributors.html`. It takes the author-role names from the prefetch, or the editor-role names when there are none, passes the first three and the count of the rest, and the template links each name to `literature:contributor-detail` and adds "and N others" (singular for one) as a translated plural. It does not sort.
- **Published in** (`container_title`).
- **Issued** (`issued`): `IssuedColumn` picks the `issued` slot from the prefetched dates and `table_issued.html` prints `begin`, or `begin` and `end` joined by an en dash, as stored ISO text, else the literal or raw text, else the marker. It sorts through `order_issued`.
- **Type** (`type`): django-mvp-tables' `ChoiceBadgeColumn`, the translated label as a badge coloured and given an icon by `literature.ui.kinds` (FS-007), left-aligned.

Free-text columns wrap within a maximum width and the short ones shrink (`mvp-col-wrap`, `mvp-col-max-*`, `mvp-col-shrink`), so a long title or journal does not push the table sideways. Every value is escaped by its template.

### Order and sorting

With no sort, the catalogue follows `Item.Meta.ordering`, newest first (`-created`); neither the table nor the cards set an order of their own, and `MVPTableView` refuses a view-level `order_by`. The table sorts through django-tables2's `sort` query parameter. Each sortable column's `order_by` ends on `pk`, so ties have one total order on every database. `order_issued` orders by the `issued` annotation with `nulls_last=True` in both directions, because SQLite and PostgreSQL place nulls differently. The annotation comes from `annotate_issued`, a `Subquery` of the `issued` slot's `begin` (a join would multiply rows and corrupt the paginator's count), which `ItemFilterSet.filter_queryset` adds whenever the filter set is bound, as it is whenever the address carries any parameter, a sort included. The stored partial date sorts in date order, a year before its months. The type sort follows the stored CSL type value, not the label, so its order is the same in every language.

### The search and the filters

`ItemFilterSet` (`literature/ui/filters.py`) is the definition every list of references uses (ADR 0025). `q` is a `CatalogueSearchFilter` over `SEARCH_FIELDS`: citation key, title, short title, original title, container title, each contributor's family, given and literal name in any role, and each identifier's value. It is django-mvp's `SearchFilter`: the text is split on whitespace, each word matched as a case-insensitive fragment (`icontains`) across every path, and the matches combined with OR; `CatalogueSearchFilter` first reads each word as `IdentifierNormalizer.normalize_doi` stores a DOI and drops a word that was only a prefix. Abstracts and keywords are not searched. `filter_queryset` returns distinct references, because the paths through contributors and identifiers can match one reference more than once.

`type` and `language` are `TickListFilter`s: any ticked value may match. Their choices come from `counted()`, over the queryset the filter set is given, so a page offers only what it lists: each stored value with how many distinct references hold it, most held first (a language's ties broken by the newest reference holding it), a type labelled with its translated label and a language with `language_name` (Django's name for the code's first subtag, else the code). An empty language is never offered. `TickListField` accepts any value, so an address carrying a value the page holds none of narrows to nothing rather than being dropped; `TickListWidget` takes a bare value or a list and drops blank entries. `year_from` and `year_to` are `YearFilter`s on `issued__year` (`gte` and `lte`), integers from 1 to 9999; an invalid one is left out of the form's cleaned data and so ignored, while the search and the other filters still apply. Filters combine with each other and with the search by AND. The filters add no database index (ADR 0024).

`ItemFilterSet.toolbar` builds the crispy-forms helper that draws the form, `filterForm`, as the toolbar: a joined search box ("Search titles, names, DOIs") and Search button, then a `ToolbarDropdown` for Type when it has choices, one for Year (From and To joined), and one for Language when it has choices. `ItemTableFilterSet` adds `sort`, a hidden field drawn inside the form that does nothing to the queryset but carries the table's sort through a filter submission; `ItemTableView.get_active_filters` leaves it out of the applied filters. On the table, django-mvp-tables lists each filter in force as a refinement with a link that removes it, and its footer states the position; on the cards, `<c-literature.filter-toolbar>` adds "N references" and a Clear filters link. A search or filter that matches nothing draws django-mvp's no-match state, "No publications match", with the toolbar kept.

### Where the state lives

The search, the filters, the sort and the page are all query parameters (`q`, `type`, `year_from`, `year_to`, `language`, `sort`, `page`). django-mvp's pagination links keep the rest of the address and change only `page`; the sort links keep the search and filters; the filter form carries the sort. So any combination survives a page move, a sort and a change of filter, and a bookmark reopens the same result.

### The cards

`ItemListView` is django-mvp's `MVPListView` with `CatalogueListMixin`, the card configuration it shares with the contributor, journal and publisher pages: `list_item_template` `literature/ui/item_list_item.html` draws each reference as `<c-literature.item-card>` (FS-007), and `get_queryset` prefetches what a card reads through `ReferencePage.with_credits`. It pages 24 at a time (django-mvp's default), draws `literature/ui/item_list_page.html`, which puts `<c-literature.filter-toolbar>` in `page.toolbar` and empties `page.refinements` and `page.side`, and adds `result_count`, the number matched across every page. Its empty state is the table's.

### The sidebar lists

`FacetsView` (`literature/ui/venues.py`), at `literature:facets` (`facets/`), answers the JSON the contributor, journal and publisher pages' sidebar pickers search; `facet_url` (`literature/ui/scopes.py`) builds its address. `scope` is `contributor`, `journal` or `publisher` and `value` the scope's key: a name's primary key (`same=1` widens it to every name spelled alike, `spelling_q`) or a venue's stored text, matched as `VENUE_KINDS` matches it. `of` is `people` (`people_in`: each name record credited on the scope's references, most credited first, ties by the newest reference, leaving out the scope's own names) or `journal` or `publisher` (the venue kind's `venues_in`, most first). `q` keeps rows whose label contains it, ignoring case; `page` pages through eight at a time. The answer is `count`, `next` (the next page's address, or `null`) and `results`, each with a `label`, a `url` and a `count`. A request it cannot answer is a 404.

### Translation

The column headings, the empty-value marker, the "and N others" plural, the filter labels and placeholders, the Search button, the "N references" count and Clear filters, the empty-state heading and message, `CATALOGUE_TITLE`, `CATALOGUE_NAME_PLURAL` and the `ImproperlyConfigured` messages of `catalogue_view_class` are translatable. A type is shown by its translated label and a language by Django's translated name.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The table is the default, the cards stay**, chosen by the `CATALOGUE_VIEW` setting behind one route name, not by routing (ADR 0033). Nothing is deprecated.
- **The catalogue is newest first until the reader sorts it**, by the store's declared order; an issued-date order would need rulings on partial dates that the sort makes once.
- **The title column is a fallback chain that ends at the citation key**, so the link is never an empty-value marker, even where that repeats the key.
- **The authors cell is authors, else editors, three of them, then a translated count**, each name linked to its page.
- **Every column sorts except the authors**, which has no single value; the type sorts by its stored value; undated references sort last both ways; every sort ends on the primary key.
- **The search matches the fields a reference is identified by**, as case-insensitive fragments: citation key, titles, container title, contributors' names and identifiers, never abstracts or keywords.
- **No index** (ADR 0024): an ordinary index cannot serve a fragment search, and a trigram index would make the package need a database extension.
- **Values within a filter widen, filters narrow**, and the choices are the values the listed references hold, counted.
- **A value nothing holds says nothing matched; a value a filter cannot take is ignored.** Neither raises an error or falls back to the whole catalogue.
- **The year filter reads the `issued` slot** and leaves out references without one.
- **One definition of what the catalogue narrows by, for every list** (ADR 0025); a project subclasses it.
- **All state is in the address**, so a page move, a sort, a filter change and a bookmark keep it.
- **Presentation only**: no model, field or migration.

## Out of scope

- Installing the web interface, the page shell, who may read and who may write, and the core installed without it: FS-006.
- The reference card, type families, colours and icons, and showing a reference on a project's own page: FS-007.
- A reference's own page: FS-009.
- The contributor, journal and publisher pages themselves, their sidebars and the journal and publisher indexes: FS-010.
- Citing and exporting: FS-011. Adding, editing and deleting a reference: FS-012. Importing a file through the web interface: FS-014. The reference picker: FS-015.
- The documentation site: FS-017. The demo's catalogue, its seed references and the guard that walks a search, a filter and a page move: FS-018.
- Joining contributor records that name the same person, asked for in https://github.com/FAIR-DM/django-literature/issues/112: not specified.
- Not planned: choosing which columns appear or in what order; a relevance ranking; a separate contributor filter; full-text search over abstracts or keywords.

## Code

- `literature/ui/catalogue.py` (`DEFAULT_CATALOGUE_VIEW`, `catalogue_view_class`, `catalogue`; the `LITERATURE` setting's `CATALOGUE_VIEW` key)
- `literature/ui/views.py` (`CatalogueListMixin` with `get_queryset`, `get_model_info`, `get_context_data`; `ItemListView`; `ItemTableView` with `get_queryset`, `get_model_info`, `get_active_filters`; `HasPermission`, `ADD_PERMISSION`, `CRUD_VIEWS`, `CATALOGUE_TITLE`, `CATALOGUE_NAME_PLURAL`)
- `literature/ui/tables.py` (`ItemTable` with `render_title`, `order_issued`; `ContributorsColumn`, `IssuedColumn`)
- `literature/ui/filters.py` (`SEARCH_FIELDS`, `CatalogueSearchFilter`, `annotate_issued`, `TOOLBAR_SEARCH_CLASSES`, `TickListWidget`, `TickListField`, `TickListFilter`, `YearFilter`, `language_name`, `counted`, `ItemFilterSet` with `toolbar`, `filter_queryset`; `ItemTableFilterSet` with `toolbar`, `filter_sort`)
- `literature/ui/venues.py` (`FacetsView`), `literature/ui/scopes.py` (`facet_url`, `people_in`, `VENUE_KINDS`)
- `literature/ui/urls.py` (`literature:item-list`, `literature:facets`)
- Templates: `literature/ui/templates/literature/ui/item_table_page.html`, `item_list_page.html`, `item_list_item.html`, `table_title.html`, `table_contributors.html`, `table_issued.html`; `literature/ui/templates/cotton/literature/filter_toolbar.html` (`<c-literature.filter-toolbar>`)
- `pyproject.toml` (the `ui` extra's django-mvp-tables, django-tables2 and django-filter)
- Tests: `tests/test_ui/test_views.py` (`TestItemListView`, `TestCatalogueListReadability`, `TestTheCardListStaysAvailable`, `TestTheCardListFiltersAndSearches`, `TestBothPresentationsReturnTheSameReferences`, `TestItemTableView`, `TestCatalogueImportAction`, `TestCatalogueSearch`, `TestCatalogueFilters`, `TestCatalogueFilterComposition`, `TestCatalogueFilterVisibility`, `TestCatalogueFilterValidation`, `TestCatalogueOrdering`, `TestCatalogueStateSurvivesAPageMove`, `TestCatalogueStateSurvivesAPageMoveOnTheCardList`, `TestCatalogueStateSurvivesAChangeOfSort`, `TestCatalogueStateSurvivesAChangeOfFilter`, `TestCatalogueStateSurvivesReopeningTheAddress`), `tests/test_ui/test_tables.py`, `tests/test_ui/test_filters.py`, `tests/test_ui/test_catalogue.py`, `tests/test_ui/test_venues.py` (`TestFacetsView`), `tests/test_ui/test_scopes.py` (`TestPeopleIn`, `TestVenuesIn`, `TestFacetUrl`), `tests/test_ui/test_architecture.py` (`TestSearchAndFilterAreDeclaredOnce`); `tests/urls.py` (the `item-list-cards` route)
- Docs: `docs/ui/catalogue.md` ("Choose the table or the cards", "Search and filter"), `docs/reference/settings.md` (`CATALOGUE_VIEW`), `docs/reference/api/ui.md` (`literature.ui.filters`, the views), `docs/ui/installation.md` (`django_tables2`, `django_filters`, `mvp_tables`), `CONTEXT.md` (*catalogue*), and `docs/adr/0024-the-catalogue-search-adds-no-index.md`, `0025-one-definition-of-what-the-catalogue-narrows-by.md`, `0033-the-catalogue-view-is-chosen-by-a-setting.md`
