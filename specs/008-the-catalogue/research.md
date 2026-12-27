# FS-008 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/009-tabular-catalogue-view/research.md (all of it: the opening, R1 to R11 and the amendments after design review)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/research.md (all of it: the opening and R1 to R11; R8, on the demo's seed, also bears on FS-018)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/research.md (R3, what django-mvp's packaged components cover, for the catalogue's pagination, empty state and per-row partial; also FS-006's, FS-007's and FS-009's. R6, the model surface the pages query, for the catalogue's declared order; also FS-009's and FS-010's)

Each section below keeps its own R-number, and the D-, FR-, SC- and US-numbers it cites belong to the old specification named in the section's "From 0NN." line: 006 is browsing the catalogue in an opt-in front end (its list is now this specification; its installation is FS-006, its reference page FS-009 and its contributor page FS-010), 009 is the tabular catalogue view and 010 searching and filtering the catalogue (both now this specification). Inside a section, an R-number names a section of the same old research file, all of which are in this file. A D-number refers to that specification's decisions, which are in [decisions.md](decisions.md); a D-number with a hyphen (D-4, D-5, D-14) refers to that specification's `plan.md`, which is not carried over (git keeps it), and a T-number names a task in its `tasks.md`, also not carried over. `#88` is this repository's issue about a sort lost on a page move; `#275` and `#279` in 010's R4 are django-mvp's issue and pull request. Articles are those of `CONSTITUTION.md`. The research was written while planning, in August 2026, against django-mvp 0.19, before later changes: the table now comes from django-mvp-tables, the column order changed, the search reaches identifiers, and the contributor, journal and publisher pages carry the filter toolbar. It is kept as it was, and decisions.md's "Where the code differs" says what the code does now.

## How this research was done

From 009.

What was checked in the source rather than assumed, and what each finding forces. Every claim below
was read out of the code named beside it; nothing here comes from documentation alone.

From 009, the opening of its amendments after design review.

Three of the eleven findings above were checked again and two of them were wrong in a way the
original wording hid. Both are recorded here rather than edited in place, because the shape of the
mistake is the useful part.

From 010.

Everything here is read from django-mvp at `origin/main` (v0.19.1, tagged 2026-08-19) and from this
repository's own tree, on 2026-08-20. Findings that change the plan are marked as such.

## The table and what a host installs for it

From 009.

### R1 — The dependency floor is django-mvp 0.19.0, not 0.17

`mvp.integrations.django_tables.views` has existed since django-mvp 0.13.0, but everything this
feature actually renders through arrived in **0.19.0** (tagged 2026-08-18, and on the package index):

| Behaviour | First released in |
|---|---|
| Import path `mvp.integrations.django_tables.views` | 0.13.0 |
| Full-screen table layout (`table_view.html` as a filled page) | 0.19.0 |
| `mvp-col-*` width classes and inferred column alignment | 0.19.0 |
| `table_actions` context key | 0.19.0 |
| Refusal of a view-level `order_by` | 0.19.0 |
| Action set without `sort` | 0.19.0 |

A 0.17 or 0.18 install imports fine and then renders the old card-in-a-scrolling-document layout,
with no `table_actions` key at all. The `ui` extra's floor rises from `>=0.17,<1.0` to `>=0.19,<1.0`.

**Consequence:** `tests/test_ui/test_packaging.py` asserts the extra's contents as an exact list, so
that assertion moves in the same change as the dependency. That is the test doing its job, not an
obstacle.

### R11 — Host projects must install `django_tables2`

Both `<c-addons.django-table>` and the mvp table template `{% load %}` the `django_tables2`
templatetag library, and Django resolves those only from installed apps. There is no
`DJANGO_TABLES2_*` setting anywhere in django-mvp, and no template-pack setting — the template is
chosen per table class through `Meta.template_name`.

**Consequence:** `django_tables2` joins `INSTALLED_APPS` in the test settings and the demo settings,
and the README's installation block — which a host copies verbatim — gains the same entry. This is
host configuration the package cannot supply for them, so it is documented rather than assumed.

`tests/test_ui/test_architecture.py` forbids the core importing any front-end root; `django_tables2`
is added to that list so the core stays provably free of it.

### R1, amended after design review — the width classes exist, but the default is not the safe one

R1 established that the mvp table ships `mvp-col-*` width classes. It did not establish what a
column gets when it names none, and the answer is not benign: `MVP_CONFIG["table"]["wrap"]` defaults
to `False`, so an unclassed cell renders `white-space: nowrap` with no maximum width. One long
container title then stretches its column until the table scrolls sideways. The free-text columns
name `mvp-col-wrap` with a maximum, the short ones name `mvp-col-shrink` on both `td` and `th`
(plan D-5).

**"The mechanism exists" is not "the default is right."** R1 confirmed availability and read as
though it had confirmed behaviour.

## Drawing the table's cells

From 009.

### R2 — `Item` has no `get_absolute_url()`, so `linkify=True` cannot be used

Grepped `literature/models.py`: no model defines `get_absolute_url`. The name appears only in three
comments in `literature/ui/views.py` explaining why `success_url` is mandatory on the write views.

django-tables2's `linkify=True` resolves the target through the record's `get_absolute_url()`, so it
would raise. Two ways out, and the second is rejected:

- **Chosen:** `linkify=("literature:item-detail", {"pk": A("pk")})` on the title column — the
  route name lives in the table class, inside `literature/ui/`.
- **Rejected:** adding `get_absolute_url()` to `Item`. It would hard-code the opt-in app's URL
  namespace into the headless core, which is the coupling Article X and the core/UI split exist to
  prevent. The core boots against a urlconf with no patterns at all
  (`tests/test_ui/test_boot.py`), so the method would raise `NoReverseMatch` in exactly the
  configuration the core is guaranteed to work in. Routing is `literature/ui/urls.py`'s contract and
  stays there.

### R3 — A cell whose value is empty never reaches its renderer

`django_tables2/rows.py:137-171`: the accessor is resolved first, and if the result is in the
column's `empty_values` — `(None, "")` by default — the cell short-circuits to the table's `default`
placeholder and **`render_<name>` is never called**.

This is the single sharpest edge in the whole feature, because it defeats the title fallback chain
in precisely the case the chain exists for: an item with `title = ""` renders the placeholder rather
than falling back to its short title. The same applies to any column with no model attribute behind
its name — the credited-names column and the edit column both resolve to nothing and would render
the placeholder.

**Consequence:** every column whose value is computed declares `empty_values=()`. This is the
library's own sanctioned pattern — `TemplateColumn` hardcodes it, `BooleanColumn` passes it.

### R3, amended after design review — right, and its consequence runs the other way too

R3's finding stands: a cell whose value is empty short-circuits and its renderer never runs, which is
why every computed column declares `empty_values=()`. The consequence R3 did not draw is that the
same switch is what makes the table's empty-value marker unreachable, so a column declaring it owns
its own empty case (plan D-4).

### R6 — An action column must declare `orderable=False` to be laid out correctly

`mvp/templatetags/mvp.py:187` identifies an action column by two signals together: no resolvable
model field **and** `orderable=False`. That combination gets `text-center`. A column with no
resolvable field that is still orderable gets no alignment at all, on the reasoning that its kind
cannot be determined. The edit column therefore declares `orderable=False` for layout as well as for
the reason the spec gives.

### R8 — The date partial is shared, and a Python-rendered column would silently fork it

`literature/ui/templates/literature/ui/date_value.html` carries the whole precision-and-range
rendering rule in one line and is included by both the catalogue row and the reference page. Its own
comment states the constraint: the two must not drift apart.

A `Column` with a Python `render_` method would reimplement that rule in a second place. The issued
column is therefore a `TemplateColumn` over a small wrapper that includes the same partial, so the
rule stays in one file and the guard against drift keeps working.

### R9 — The credited-names column must not touch the manager

`ManyToManyColumn` is unusable here: its default filter calls `.all()` on the relation, and
`rows.py` special-cases it with an `.exists()` check **per row** before rendering. Both defeat any
prefetch.

The column is a plain `Column` with a `render_` method reading a `Prefetch(..., to_attr=...)`
attribute, filtered in Python over the already-fetched list. Filtering through the manager
(`record.item_names.filter(...)`) would issue a query per row and is what the existing query-count
test is there to catch. The existing test asserting a constant query count across page sizes is
extended to the table rather than duplicated.

## Paging and the empty state

From 006.

### R3 — What the packaged components do and do not cover

Read from `django-mvp/mvp/templates/cotton/`, with parameters taken from each component's
`<c-vars>` line.

Covered outright:

- `<c-pagination :page_obj="page_obj" />` (`cotton/pagination/index.html`, vars
  `label page_obj page_window="5" use_icons show_first_and_last`) — the whole pagination control,
  including first/last and a numbered window. Nothing about paging needs writing.
- `<c-data-field label= value= help_text= missing="–" />` (`cotton/data_field.html`) — a labelled
  value with a fallback dash, which is the reference page's scalar-field unit.
- `<c-section title= icon= level="2" actions= />`, `<c-grid>`, `<c-container>`, `<c-card>`,
  `<c-badge>`, `<c-link>`, `<c-page.title>`, `<c-breadcrumbs>` — headings, grouping, chrome.
- `<c-page.list.empty icon= heading= message= />` — the empty state.

Not covered, and hand-written as ordinary Django partials composing the above:

- **Per-row markup.** The packaged list renders each object through `render_list_item`, a template
  tag pointed at a plain partial (`<app_label>/<model_name>_list_item.html`). There is no row or
  table-row component. This is by design, not a gap to file upstream.
- **The detail body.** `django-mvp/docs/adr/0001-detail-views-do-not-take-a-field-list.md` states
  that `MVPDetailView` renders no field markup deliberately and that the empty body "is the finished
  behaviour, not a placeholder". Composing `<c-data-field>` into a layout is the consumer's job.
- **A list of names.** Nothing renders a set of contributor names as text. Joining them is a `for`
  loop in a partial.

**No component gap qualifies for an upstream request.** Every absence above is a documented
extension point, not a missing component, so FR-009's escalation path stays unused and the
specification's *Component gaps* section stays empty. If that changes mid-implementation the
requirement's process applies unchanged.

From 009.

### R4 — Two feared breakages do not happen

Checked directly in `mvp/templates/table_view.html` rather than assumed from the layout change:

- **Pagination markup is unchanged.** The table page renders `<c-pagination :page_obj="page_obj" />`
  from Django's own `page_obj`, not django-tables2's paginator templates. The demo guard's exact
  literal `href="?page=2"` and the suite's assertion on it both survive.
- **The position line survives.** The same `Showing {start}-{end} of {total} {name_plural}`
  translation block is in the table footer, fed by `get_model_info()`, so the existing override that
  makes it read "publications" rather than "items" carries over untouched.

What does change: `MVPTableView` sets no `paginate_by` at all, where `MVPListView` sets 24. Left
alone the catalogue would silently become unpaginated and the whole footer bar would vanish, because
it renders under `{% if page_obj %}`. The table view sets `paginate_by` explicitly.

### R4, amended after design review — the pagination markup survives *because* it carries nothing

R4 checked that the pagination component and the position line both render on the table page, and
they do. What it did not check is whether a page link carries anything other than the page number.
It does not: the href is `?page=N`, an outright replacement of the query string, so a chosen sort is
discarded the moment the reader turns the page. The sort links on the same page do the opposite —
they preserve what is already there. Plan D-14 owns the fix, upstream.

**A survival check is not a behaviour check.** The finding "unchanged" was true and useless, and it
was true for the reason that makes the feature fail.

### R5 — The empty state is gated behind the table's own `empty_text`

On a list view the empty state renders unconditionally. On a table it renders only inside
`{% if table.empty_text %}` in `django_tables2/bootstrap5-mvp.html`, and only when the table class
names `Meta.template_name = "django_tables2/bootstrap5-mvp.html"` — without that, django-tables2
falls back to its own stock template and none of the mvp column, alignment or empty-state behaviour
applies.

**Consequence:** the table class sets both. The existing `empty_state_heading` /
`empty_state_message` on the view are then rendered by the mvp template as they are today.

From 010.

### R6 — The pagination fix is in 0.19.1, and the floor and the lock both move

`cotton/pagination/link.html` now renders `href="{% querystring page=page %}"`, replacing the
hard-coded `?page=N`. The change landed in commit `e413b36` and the only tag containing it is
`v0.19.1`.

This project's `poetry.lock` pins django-mvp `0.19.0`, and the `ui` extra's floor is `>=0.19,<1.0`.
Both move, and so do the two tests that pin the old address exactly — `tests/test_ui/test_views.py`
lines 119 and 340, each asserting `'href="?page=2"' in content`. The demo guard does **not** move:
`demo/smoke.py`'s `SECOND_PAGE_LINK_RE` was already written to tolerate other parameters either side
of `page=2`, in anticipation of this fix.

## The order of the catalogue and sorting by the issued date

From 006.

### R6 — The model surface the pages query

From `literature/models.py`, read for exact names rather than recalled:

| Traversal | Accessor |
|---|---|
| An item's contributors | `item.item_names` → `ItemName.name`, `.role`, `.order` |
| An item's dates | `item.item_dates` → `ItemDate.date_type`, `.begin`, `.end`, `.literal`, `.raw` |
| An item's identifiers | `item.item_identifiers` → `ItemIdentifier.type`, `.value` |
| A contributor's credits | `name.item_names` → `ItemName.item`, `.role` |

`ItemName` declares `related_name="item_names"` on **both** its foreign keys, so the same accessor
name works from either side. `ItemName.Meta.ordering = ["item", "role", "order"]`, and `order` is
assigned per `(item, role)` in `save()` (ADR-0005), which is exactly the grouping FR-022 asks for —
the reference page needs no ordering logic of its own.

`Item.Meta.ordering = ["-created"]` is the declared default FR-015 adopts. `Name` declares no
ordering, which matters for the contributor page: its item list orders by the *item's* `-created`,
not by anything on `Name`.

Indexes already present and load-bearing here: `ItemName` on `["name", "role"]` (the contributor
page's filter) and on `["item", "role", "order"]` (the reference page's grouping); `Item` on `type`,
`citation_key`, `title`.

**Iterating an item's non-empty scalar fields.** No helper exists. The idiom is written out three
times already (`literature/converters.py`, `tests/test_converters.py`, `tests/test_documentation.py`)
as `for field in item._meta.get_fields()` with `hasattr(field, "attname")` distinguishing concrete
scalars from relations, then a per-caller skip set. This feature extracts it once into
`literature/utils/fields.py` and uses it from the UI. It does **not** rewrite the three existing
callers: that is a refactor of working code outside this feature's scope, and touching
`converters.py` would set off the check that flags edits to existing code, for no requirement.

`verbose_name` is present and translated on every field, so FR-020's "human-readable label" is
`field.verbose_name` and needs nothing invented.

From 009.

### R7 — Sorting by the issued date needs an annotation, and NULL placement is ours to state

django-tables2 passes ordering keys to `QuerySet.order_by()` verbatim and does nothing about NULLs;
placement would be whatever the database defaults to, which differs between SQLite and PostgreSQL —
both of which this package supports. Since FR-018 requires undated references to be kept and ordered
consistently, the ordering is explicit rather than inherited:

- The queryset annotates the `issued` slot's start date through a `Subquery` on `ItemDate` filtered
  to `date_type="issued"`. A join-based filter is rejected: it risks row multiplication and
  interacts badly with the paginator's count query.
- An `order_issued` method on the table returns `(queryset, True)`, applying `nulls_last=True` in
  both directions, so undated references sit at the end whichever way the column is sorted.
- `ItemDate.begin` is already indexed individually (`itemdate_begin_idx`), and there is a composite
  index on `(item, date_type)`, so the subquery has index support without any model change.

From 010.

### R9 — The table already annotates the issued date; the card list does not

`ItemTableView.get_queryset()` annotates `issued` from a `Subquery` over `ItemDate` restricted to
the `issued` slot, deliberately avoiding a join so the paginator's count query stays correct and
rows are not multiplied. `ItemListView` has no such annotation.

**Consequence:** the year filter needs that annotation on both views if it is to be expressed the
same way for both, which is the shared-definition requirement (FR-023). The existing subquery is the
pattern to follow, and the reason not to reach for a join is already recorded in the table view's research (009's R7, in this file).

## Keeping the card list

From 009.

### R10 — The card's readability tests are pinned to the default route

`tests/test_ui/test_views.py` carries a `TestCatalogueListReadability` class of roughly a dozen
assertions written against the card at the catalogue route: the type badge, the pluralised role
headings, the abstract snippet and its truncation, the cite-key label, the `link-hover` class on
both links. All of them are about the **card**, and the card is not being removed.

**Consequence:** these tests move to the card view's own route rather than being deleted or loosened.
The test urlconf gains a second route serving the card view, which is also the honest test of FR-022
— it exercises the routing change the documentation tells a project to make. Deleting or weakening a
passing test to accommodate a change of default would be discarding the evidence that the card path
still works, at the exact moment the feature promises it does.

`tests/test_demo/test_seed.py` separately reads the card template off disk and asserts it truncates
the abstract, and reads `ItemListView.paginate_by`. Both keep working because the card view keeps its
name, its template and its page size.

From 010.

### R11 — One route, two views, chosen by a setting

`literature/ui/catalogue.py` resolves `LITERATURE["CATALOGUE_VIEW"]` per request, defaulting to
`ItemTableView`. Both presentations therefore serve the same URL, and the contributor page subclasses
`ItemListView`.

**Consequence:** the contributor page inherits from the card list, so whatever the card list gains,
the contributor page gains unless it is explicitly held back. FR-025 requires it unchanged, so the
shared definition must be something the contributor page does not switch on by inheriting.

## The search

From 010.

### R1 — The search is upstream already, and needs a field list and nothing else

`mvp/views/list.py` carries `SearchMixin`, which `MVPListViewMixin` composes through
`SearchOrderMixin`. Declaring `search_fields` is the whole integration:

- It reads `?q=`, strips it, and splits on whitespace.
- Each word is matched with `icontains` across every declared field path, combined with `OR`.
- ORM field paths are permitted, so `item_names__name__family` reaches contributors through the
  through-model.
- With `search_fields` unset or empty the mixin is a complete no-op, which is the state both
  catalogue views are in today — each names it out explicitly with a comment pointing at this issue.
- It puts `search_query` and `is_searchable` into the context.

**Consequence:** FR-002's field list is a literal declaration, not code to write. The spec's
case-insensitive-fragment requirement (FR-003) is what the mixin already does, so it is satisfied by
adopting it rather than by anything of ours.

### R4 — The search box only submits when a filterset is configured *(confirms upstream #275)*

`cotton/page/list/actions/search.html` renders its input and its submit button with
`form="filterForm"`. `filterForm` is declared in `cotton/page/list/actions/filter.html`, inside
`{% if filter %}` — a context key only `FilterView` sets. So a view with `search_fields` and no
filterset renders a search box wired to a form that does not exist, and typing into it does nothing.

**Consequence:** this feature is unaffected, because it configures a filterset on both views, and
that is why the search box can be adopted at all. It also fixes the shape of the design: **search
and filters are one form and one submit**, so a search term and every filter value travel together.
FR-015's composition falls out of the markup rather than needing arranging. Upstream PR #279 would
decouple them; it is open and unmerged, and this feature neither waits for it nor is broken by it.

## The filters

From 010.

### R2 — Filtering needs `django-filter`, a new dependency in the `ui` extra

`mvp/integrations/django_filters/views.py` imports `django_filters.views.FilterView` at module
import and raises a `missing_dependency` error if it is absent. django-mvp does not depend on
django-filter itself, and it is not installed in this project's environment today (`django_filters`
is missing; `django_tables2` is present).

**Consequence:** `django-filter` joins the `ui` extra, under Article VII — a stated justification,
`deptry` clean, and the core resolving none of it. It is the same shape as the django-tables2
addition the table view (now FS-008) made, and it satisfies the stack constraint that a front-end package is reached
through django-mvp's own integration where one exists: this one exists.

### R3 — The composition point is the mixin, and it is documented for exactly this

There is no `MVPFilteredTableView`. `MVPFilteredListView` is a two-line convenience class composing
`MVPListViewMixin` with `FilterView`, and `MVPListViewMixin`'s own docstring names the pattern:

> Subclass this directly (instead of `MVPListView`) when you need to compose with another base
> class (e.g. `FilterView`).

`MVPTableViewMixin` extends `MVPListViewMixin`, so the table's filtered form is
`MVPTableViewMixin, FilterView` by the same sanctioned route.

**Consequence, and it is the plan's central decision:** the card list becomes
`MVPFilteredListView`, the table becomes `MVPTableViewMixin, FilterView`. This is composition of
documented upstream extension points, not a workaround, so it does not fall under the standing rule
about not working around upstream defects. The absence of a ready-made filtered *table* class is a
convenience gap worth mentioning upstream, not a blocker, and nothing here forks upstream markup.

### R5 — Applying a filter drops the current sort *(finding — needs a decision in the plan)*

The filter form is `<c-form method="get" action=".">` carrying only the filterset's own fields plus
the search input. A GET form submission replaces the whole query string, so a sort held in `?sort=`
and a page held in `?page=` are both discarded when filters are applied.

Losing the page is right — a new filter should return to page one. Losing the sort is the same
defect class as #88, arriving from the opposite direction: the pagination links dropped the sort,
and now the filter form does.

**Consequence:** FR-018 and FR-019 are not fully satisfied by adopting the upstream components as
they stand. The durable fix belongs upstream — the filter form should carry the current sort as a
hidden field, exactly as the pagination link now carries the rest of the address.

**Superseded on the disposition, 2026-08-20:** no issue is filed, because that component is already
being worked on upstream. Plan D-7 settles what this feature ships instead — the hidden field on our
own filterset's form, with two abort conditions — and tasks T020 carries it.

### R10 — Contributor and multi-value filtering can multiply rows

Filtering across `item_names` traverses a to-many relation, so a reference crediting the same
contributor in two roles matches twice, and a multi-value filter matching two rows of a to-many
returns the item once per matching row. FR-011 and FR-005 both require the reference to appear once.

**Consequence:** the filtered queryset needs distinct results, and the plan must say where that
happens so it is not left to whichever view is written first. Note that it interacts with ordering
on an annotated column, which is exactly where a careless `.distinct()` starts producing surprises,
so it belongs in the shared definition with a test rather than in each view.

## Packaging

From 010.

### R7 — The packaging test pins the `ui` extra as an exact list

`tests/test_ui/test_packaging.py::test_the_ui_extra_is_exactly_the_front_end_packages` asserts the
extra's contents literally. Adding django-filter and raising the django-mvp floor both move that
assertion. That is the test doing its job, and it is the same move the table view (now FS-008) made.

## The demo's seed

From 010 (also FS-018's).

### R8 — No demo reference carries a language, so the language filter would render empty

`demo/seed/catalogue.json` holds 28 entries. Counted: thirteen distinct item types, twenty-four
distinct issued years, one entry with no issued date at all — and **zero entries carrying a
`language` value**.

**Consequence:** US-5's requirement that every filter offer more than one value is not met by the
current seed, so seeding language values is real work inside that story rather than a detail. A
second consequence for the same story: at a page size of 24 over 28 references, most filtered
results fit on one page, so the guard's "second page of a narrowed result" needs either more seed
entries or a narrowing that still leaves more than 24 — worth settling when the guard is written.
