# FS-007 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/research.md (R3, what django-mvp's components cover and that a row of a list is a partial of the package's own, and R4, staying within django-mvp's utility classes: both also FS-006's)

Each section below keeps the FR-, SC-, US-, D- and T-numbers it cites as written, and they belong to old specification 006 (browsing the catalogue in an opt-in front end). A T-number names a task in its task list, `tasks.md`, which is not carried over. Article numbers refer to this repository's `CONSTITUTION.md`, except where the text names another project's constitution. Text that no longer matches the code is kept as it was; "Where the code differs", at the end of [decisions.md](decisions.md), says what the code does now.

## Composing a reference from django-mvp's components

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

### R4 — Staying in Tier 1 (no stylesheet)

`django-mvp/docs/styling.md` defines two tiers. Tier 1 uses the prebuilt
`mvp/static/css/django-mvp.css` and requires no build step, on the condition that templates use only
packaged components and the utility classes listed in `django-mvp/docs/utility-classes.md`. Reaching
for a utility outside that list, or an arbitrary value such as `w-[37px]`, silently produces
unstyled markup and forces Tier 2 — a Tailwind build, which means shipping a stylesheet and
breaking FR-008.

The allowlist is generous: display, flex, grid, gap, padding, margin, width/height, text size and
alignment, borders, radius, font weight, truncation, and daisyUI's semantic colour names as
`bg-`/`text-`/`border-` utilities.

**Two traps recorded because django-accounts-center hit them.** Colour utilities ship base-only with
no opacity modifiers, so `text-base-content/60` — which dac uses — is *not* in the allowlist. And
responsive variants exist only at `md:`, `lg:`, `xl:`. Anything else is Tier 2 by accident.

**Rule for this feature**: only classes named in `utility-classes.md`, no arbitrary values, no
opacity modifiers, no `sm:` or `2xl:` prefixes. This is checkable, and T-VERIFY-CSS makes it a test.
