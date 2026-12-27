# FS-009 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/research.md (R3, what django-mvp's packaged components cover, for the reference page's body and its labelled values; also FS-006's, FS-007's and FS-008's. R6, the model surface the pages query, for a reference's contributors, dates and identifiers and the scalar-field helper; also FS-008's and FS-010's)

Each section below keeps its own R- or D-number, and the D-, FR-, SC-, US- and T-numbers it cites belong to the old specification named in the section's "From 0NN." line: 006 is browsing the catalogue in an opt-in front end (its reference page is now FS-009, its contributor, journal and publisher pages FS-010, its installation FS-006, its reference component and card FS-007 and its list FS-008). A T-number names a task in that specification's task list, `tasks.md`, and a plan D-number a decision in its `plan.md`; neither file is carried over. Bare issue numbers (#45) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`. Text that no longer matches the code is kept as it was; [decisions.md](decisions.md), under "Where the code differs", says what the code does now.

## What the page is drawn with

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

## What the page reads from the store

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
