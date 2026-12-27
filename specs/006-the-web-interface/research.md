# FS-006 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/research.md (its opening paragraph; R1 and R2, what a host must do to render the interface and the page shell; R3, R4 and R5, composing django-mvp's components, of which FS-007 also carries R3 and R4; R7, the test surface. R6, the model surface the pages query, is FS-008's, FS-009's and FS-010's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/002-django-admin-interface/research.md (the whole file: the bundled Django admin, removed from the core on 2026-07-24, kept as history)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/002-django-admin-interface/data-model.md (the whole file: the admin's configuration, kept as history)

Each section below keeps the FR-, SC-, US-, D- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 002 (the bundled Django admin, which no longer ships) or 006 (browsing the catalogue in an opt-in front end, whose installation and boundary are this specification's). A T-number names a task in that old specification's task list, its `tasks.md`; a D-number with a hyphen (D-1, D-4) or "the plan" refers to its `plan.md`; neither file is carried over. Article and Principle numbers refer to this repository's `CONSTITUTION.md`, except where the text names another project's constitution. Text that no longer matches the code is kept as it was; "Where the code differs", at the end of [decisions.md](decisions.md), says what the code does now.

## How this research was done

From 006.

Phase 0. Everything the plan rests on that was not already known, established by reading the
source rather than by assumption. Each finding names where it was read.

## Installing the web interface

From 006.

### R1 — What a project must do to render django-mvp components

django-mvp 0.17.0 is a django-cotton component library with a prebuilt stylesheet. A consuming
project needs, at minimum (`django-mvp/docs/getting-started.md`, cross-checked against the working
`django-mvp/demo/settings.py`):

- `INSTALLED_APPS`: `django.contrib.sites`, `django_cotton`, `easy_icons`, `flex_menu`, `mvp`,
  ~~`crispy_forms`, `crispy_tailwind`~~. `mvp` must precede `crispy_tailwind` where both are
  installed, because django-mvp ships a template override for a crispy-tailwind help-text template
  and app order decides which is found.
- The context processor `mvp.context_processors.mvp_config`, without which the app shell cannot
  resolve its layout configuration.
- ~~`CRISPY_ALLOWED_TEMPLATE_PACKS = ["tailwind"]` and `CRISPY_TEMPLATE_PACK = "tailwind"`.~~
- `django.contrib.staticfiles` with the app-directories finder, so the packaged stylesheet is found.
- `SITE_ID`, and `django.contrib.sites.middleware.CurrentSiteMiddleware` if the page-title suffix
  `mvp/base.html` renders from `{{ request.site.name }}` is to be non-empty.

**The crispy entries are struck out — D-1 removed their only caller.** They were justified below by
`list_view.html` loading `crispy_forms_tags`, and D-1 rules that nothing in this app references
`list_view.html`. In django-mvp, `crispy` appears in `list_view.html`, `cotton/form/render.html`,
`cotton/form/formset/row.html` and `tailwind/layout/help_text.html`, none of which is in the
`mvp/base.html` → `<c-app>` → `<c-page.*>` / `<c-pagination>` / `<c-data-field>` chain this app uses;
cotton resolves components lazily at render time, so an unreferenced component costs nothing. Two
fewer apps and two fewer settings in the host contract T023 documents.

They still arrive transitively as *packages*, just not as installed apps — django-mvp's
own `[project].dependencies` are `django>=5.2`, `django-cotton==2.6.1`, `django-flex-menus>=0.4.3`,
`django-easy-icons>=0.6`, `mergedeep`, `django-crispy-forms>=2.7`, `crispy-tailwind>=1.0.3`
(`django-mvp/pyproject.toml`). **Depending on `django-mvp` alone pulls the whole set**, so the
optional extra needs one entry, not seven.

**Consequence for FR-011 and the package floor.** django-mvp requires Django ≥ 5.2 and
`requires-python >=3.12`, while django-literature's core declares `django>=4.2` and supports 3.11.
The extra therefore narrows what a project installing it can run on; the core's own floor is
untouched. This is stated in the plan rather than resolved, because narrowing the core's floor to
match would break core-only consumers for the benefit of a feature they did not install.

### R2 — The `base.html` trap

`mvp/templates/page_view.html` — the template every packaged `MVP*View` falls back to — begins
`{% extends "base.html" %}`, an unqualified project-level name, not `mvp/base.html`. django-mvp's
own demo satisfies it with `demo/templates/base.html` containing `{% extends "mvp/base.html" %}`,
and the getting-started guide tells consumers to write one.

A package cannot rely on that. If `literature.ui`'s pages inherited the packaged `list_view.html` /
`detail_view.html` chain, a host that has not written its own `base.html` would get
`TemplateDoesNotExist` on every page, which fails FR-004 outright. A package shipping its own
top-level `base.html` is worse: it would silently become the fallback shell for the *host's* pages.

**Resolution**: `literature.ui` ships one namespaced base template,
`literature/ui/templates/literature/ui/base.html`, which extends `mvp/base.html` directly and
recomposes the page chrome from published components (`<c-container>`, `<c-page.content>`,
`<c-page.title>`, `<c-breadcrumbs>`). Every page template in the app extends that. Nothing in the
app extends `base.html`, `list_view.html`, or `detail_view.html`.

This also satisfies FR-010 rather than compromising it: the app deliberately does not inherit a
host's shell, which is exactly the stated trade — a UI complete on its own terms.

## Composing django-mvp's components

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

### R5 — The precedent, and how far it actually goes

django-accounts-center (https://github.com/django-mvp/django-accounts-center) is the composition precedent
among the packages built on django-mvp and its constitution Article XVII states the rule this feature inherited. Read
in full, it is a weaker precedent than expected for the view layer: dac defines exactly one view
(`AccountCenterView`, an `MVPTemplateView` subclass) and serves every other page through
django-allauth's own views with overridden templates. It has no list or detail views at all.

What it does establish and this feature copies:

- `[project.optional-dependencies]` keyed by sub-app name, in PEP 508 parenthesised form
  (`"django-mvp (>=0.17,<1.0)"`), which is the declaration style those packages share.
- A sub-app with its own `AppConfig` and an explicit `label`, its URLs included from the parent
  package's `urls.py` behind an `app_is_installed` check.
- `tests/test_architecture.py` as a real, enforced boundary test — the shape US-3 needs.
- Composition through `<c-card>`, `<c-badge>`, `<c-button>`, named `<c-slot>`s, and nothing local.

Where dac departs from the rule, and why this feature does not follow it: dac ships a built
`dac/static/css/dac.css` and one local cotton component. The stylesheet is a Tailwind build carrying
exactly two hand-written rules, both labelled with the upstream issue they wait on
(django-mvp#124, #125). This feature ships neither, because it has no Tier 2 need — see R4.

## Testing the web interface

From 006.

### R7 — Test surface

`tests/settings.py` installs the core only, `tests/urls.py` is `urlpatterns = []`, and the suite has
**no HTTP-layer test of any kind** — no `client` fixture use anywhere. This feature writes the
repo's first view tests. `pytest-django` is already available transitively, and `tests/factories.py`
already carries a factory per model with `SubFactory` wiring, so fixtures cost nothing new.

The suite runs under one `DJANGO_SETTINGS_MODULE`. Adding the UI apps to `tests/settings.py` is
therefore the only way UI tests run at all — which removes "the existing suite runs with the app
absent" as a *literal* reading of SC-009. See D-4 in the plan for how US-3 is proved instead.

`ruff` runs at `line-length = 120` in this repo (an explicit local override), `mypy` covers
`literature/` with the Django plugin and `disable_error_code = ["django-manager-missing"]`, which is
what keeps reverse accessors like `item.item_names` from erroring. `deptry` runs in CI and will see
a new optional dependency — the extra must be declared correctly or it fails the build job.

There is no `makemessages` check in this repo, despite an earlier note suggesting otherwise; i18n is
enforced by convention only. FR-007 is therefore verified by review and by a test asserting the
templates' strings are wrapped, not by CI.

## The bundled admin

From 002 (history: the admin was removed from the core on 2026-07-24).

### Research Task 1: CSL JSON Field Grouping for Admin Fieldsets

#### Problem

The `Item` model has ~50 scalar fields mirroring the CSL JSON 1.0.2 schema. These need to be organized into logical admin fieldsets so the change form is navigable. Infrequently used sections should start collapsed.

#### Research

The CSL JSON 1.0.2 schema organizes fields into several semantic categories:

1. **Identity fields**: `citation_key`, `type` — always required/important
2. **Title fields**: 11 title-related fields; most items use `title` and `container_title`
3. **Long-text fields**: `abstract`, `note`, `annote` — textarea content
4. **Publisher fields**: 4 publisher-related fields
5. **Event fields**: `event_title`, `event_place` — conference/event items only
6. **Numbering fields**: 16 fields for volume, issue, page, edition, etc.
7. **Status/metadata fields**: `status`, `medium`, `genre`, `language`
8. **Archive fields**: 12 fields for archival location and access
9. **Citation metadata fields**: 6 processor-generated or round-trip fields
10. **Keywords/free-form fields**: `keyword`, `categories`, `custom`
11. **Auto timestamps**: `created`, `modified` (not CSL JSON)

#### Decision: Fieldset Groupings

Based on frequency of use in typical bibliographic workflows:

**Always open (3 fieldsets):**

- **Identity & Type** — `citation_key`, `type` — core identity, always needed
- **Titles** — `title`, `title_short`, `container_title`, `container_title_short` — primary titles
- **Publication** — `publisher`, `publisher_place` — frequently entered

**Collapsed by default (8 fieldsets):**

- **Numbering** — volume, issue, page, edition, etc. — common for journals/books but many items don't use all fields
- **Additional Titles** — original_title, collection_title, volume_title, etc. — specialized
- **Content** — abstract, note, annote — long text, often imported not manually entered
- **Event** — event_title, event_place — only for conference papers/events
- **Original Publication** — original_publisher, original_publisher_place — rare
- **Archive & Location** — archive through scale/source — specialized academic/archival items
- **Citation Metadata** — journal_abbreviation through year_suffix — mostly processor-generated
- **Classification & Keywords** — language, genre, medium, status, keyword, categories, custom
- **Record Info** — created, modified (read-only)

#### Rationale

- Grouping follows CSL JSON semantic categories for intuitive discovery
- Titles are split into "core" (open) and "additional" (collapsed) to avoid overwhelming the form
- Publisher is split into primary (open) and original (collapsed) for the same reason
- Numbering fields are collapsed because their relevance varies by item type
- Citation metadata is collapsed because these are typically processor-generated
- Archive fields are collapsed since they're only relevant for specialized item types
- `number` field stays in the numbering section since it's used across many item types (report number, patent number, etc.)

#### Alternatives Considered

1. **Single fieldset per CSL JSON category** — Rejected: too many small open fieldsets
2. **All fields in one long form** — Rejected: unusable with 50+ fields
3. **Dynamic fieldsets based on item type** — Rejected: adds complexity beyond spec requirements; admin UX is not a high priority

### Research Task 6: Year Column and Year Filter for Item List View

#### Problem

Showing "year" in the Item list view and allowing users to filter by year is an extremely common bibliographic requirement. However, dates are stored in the related `ItemDate` model — not directly on `Item` — and different item types may use different date types (issued, event-date, accessed, etc.).

#### Research

**Storage format**: `PartialDateField` stores dates internally as a `DateTimeField` (the seconds component encodes precision: 0=year, 1=month, 2=day). This means standard Django ORM `__year` lookups work at the database level.

**Date type inconsistency**: CSL JSON defines 6 date types (issued, accessed, available-date, event-date, original-date, submitted). Different item types commonly use different "primary" dates:

- Journal articles, books, chapters → `issued`
- Conference papers → `issued` (publication) or `event-date` (presentation)
- Webpages → `issued` or `accessed`

However, `issued` is by far the most universally applicable — it maps to the concept of "publication year" which is what users expect when they see a "Year" column in any bibliography tool.

**Django admin approach**: Since the year lives in a related model, we need:

1. A `Subquery` annotation on the `Item` queryset to pull the issued year
2. A custom display method on `ItemAdmin` to render the annotated year
3. A custom `SimpleListFilter` to build year filter lookups from distinct issued years

#### Decision

Use the `issued` date type universally as the source for the "Year" column and year filter. Items without an issued date show blank and are excluded from year filter results.

**Implementation**:

- `get_queryset()` annotates `issued_year` via `Subquery(ItemDate.objects.filter(item=OuterRef('pk'), date_type='issued').values('begin__year')[:1])`
- Custom method `issued_year()` on `ItemAdmin` reads the annotation, with `admin_order_field = 'issued_year'` for sortability
- `IssuedYearFilter(SimpleListFilter)` queries distinct years from `ItemDate(date_type='issued')` for sidebar filter

#### Rationale

- "Issued" is the canonical publication date in CSL JSON and the most expected "Year" field
- Using a single date type is simpler and more predictable than trying to pick the "best" date per item type
- Items without an issued date (rare in practice) gracefully show empty rather than showing a confusing fallback
- The annotation approach avoids N+1 queries — year is fetched in the same query as the item list

#### Alternatives Considered

1. **Fallback chain** (issued → event-date → original-date → accessed) — Rejected: complex, unpredictable, and hard to explain to users which year they're seeing
2. **Denormalized year field on Item** — Rejected: would require a migration and keeping it in sync; violates the design of having dates in a separate model
3. **Show all date types in list view** — Rejected: clutters the list view with multiple date columns

### Research Task 2: Contributor Ordering in Admin

#### Problem

`ItemName` currently inherits from `models.Model` with a manual `order PositiveIntegerField`. The spec (FR-003) requires contributor rows to support ordering with up/down reorder buttons; drag-and-drop is explicitly out of scope.

#### Research

- `ItemName` inherits from `models.Model`, NOT from `OrderedModel`
- The `order` field is a plain `PositiveIntegerField(default=0)`
- `django-ordered-model` is already installed (required by `pyproject.toml` as a project dependency)
- [`OrderedTabularInline`](https://github.com/django-ordered-model/django-ordered-model#admin-integration) provides `move_up_down_links` — up/down arrow buttons that make AJAX calls to reorder rows; this is the correct ordering UI and satisfies FR-003
- `OrderedTabularInline` requires the through-model to inherit from `OrderedModel` or `OrderedModelBase`
- `OrderedModelBase` is the correct choice since `ItemName` **already has** an `order` field — use `order_field_name = "order"` to map to it, avoiding any schema change
- `order_with_respect_to = 'item'` scopes ordering within each item (all contributors, regardless of role, share a single position sequence within one item)
- Switching from `models.Model` to `OrderedModelBase` adds a custom manager, which Django migrations will detect — a new (non-destructive) migration is required
- The parent `ItemAdmin` must mix in `OrderedInlineModelAdminMixin` for the URL routes serving move AJAX calls to be registered
- FR-010 ("no Python dependencies beyond Django itself") is satisfied because `django-ordered-model` is already a project dependency — this uses existing infrastructure, not a new package

#### Decision

Update `ItemName` to inherit from `OrderedModelBase` with `order_field_name = "order"` and `order_with_respect_to = 'item'`. Use `OrderedTabularInline` + `OrderedInlineModelAdminMixin` in the admin.

**Admin inline pattern** (from django-ordered-model README):

```python
from ordered_model.admin import OrderedTabularInline, OrderedInlineModelAdminMixin


class ItemNameInline(OrderedTabularInline):
    model = ItemName
    fields = ("name", "role", "order", "move_up_down_links")
    readonly_fields = ("order", "move_up_down_links")
    ordering = ("order",)
    extra = 1


class ItemAdmin(OrderedInlineModelAdminMixin, admin.ModelAdmin):
    inlines = [ItemNameInline, ...]
```

#### Rationale

- Provides a proper ordering UX (up/down buttons) without drag-and-drop or manual number editing
- `OrderedModelBase` removes the need for users to type raw order integers
- No schema change required — just a manager addition
- `django-ordered-model` is already a declared dependency, so FR-010 is not violated
- `order_with_respect_to = 'item'` gives a flat global position sequence matching the flat inline presentation

#### Alternatives Considered

1. **Standard `TabularInline` with editable `order` field** — Rejected: unacceptable UX; users must manually enter integers with no feedback about the current sequence
2. **Custom JavaScript drag-and-drop** — Rejected: out of scope; FR-010 prohibits new admin-level packages
3. **`order_with_respect_to = ('item', 'role')`** — Considered: would scope ordering per (item, role) group, but the flat inline shows all contributors together, making per-group position integers confusing to users; flat per-item ordering is more intuitive

### Research Task 3: Django Admin Collapse Behavior

#### Problem

Confirm how `classes: ['collapse']` works for Django admin fieldsets.

#### Decision

Standard Django admin collapse is used. Fieldsets with `classes: ['collapse']` are rendered hidden by default with a toggle header. Clicking the header expands/collapses the content. This is built into Django's admin CSS and JavaScript — no additional dependencies needed.

Requirements:

- Fieldsets must have a non-None name for collapse to work properly
- Use `_("Fieldset Name")` for i18n compliance (Principle VII)
- Can combine with `wide` class: `classes: ['collapse', 'wide']`

### Research Task 4: Admin Registration and Test Settings

#### Problem

The current test settings (`tests/settings.py`) do not include `django.contrib.admin`, `django.contrib.auth`, or `django.contrib.contenttypes` in `INSTALLED_APPS`. Admin tests will need these.

#### Decision

Tests for the admin interface require a separate or augmented settings configuration that includes the Django admin dependencies. Options:

1. Add admin apps to the main test settings (may affect existing tests)
2. Use a `conftest.py` settings override for admin-specific tests

The simplest approach is to add the required apps to the existing test settings since they don't interfere with model tests and are needed by the spec assumption ("INSTALLED_APPS already includes admin/auth/contenttypes").

#### Rationale

Adding `django.contrib.admin`, `django.contrib.auth`, `django.contrib.contenttypes`, and `django.contrib.sessions` to test settings is non-destructive — existing model tests are unaffected. This also validates that the admin module loads correctly in an environment matching real-world usage.

### Research Task 5: Item `__str__` Method

#### Problem

The spec requires `Item.__str__` to display the title (truncated if long). Currently it returns `self.citation_key`.

#### Decision

Update `Item.__str__` to return the title truncated to a reasonable length (e.g., 80 characters), falling back to citation_key if no title is set. This satisfies FR-013.

#### Rationale

- Title is more human-readable than citation key in admin list views
- Truncation prevents excessively long strings in dropdowns and breadcrumbs
- Fallback to citation_key handles edge cases where title is empty

## The bundled admin's configuration

From 002's data model (history). The admin configuration it planned is described in "The bundled admin" above.

### Overview

This feature adds no new database models. It registers the existing five models
(`Item`, `Name`, `ItemName`, `ItemDate`, `ItemIdentifier`) in the Django admin
and configures their presentation. The "data model" for this feature is the
admin configuration layer — `ModelAdmin` classes, inlines, fieldsets, and
list/filter/search definitions.

### Entities (Admin Configuration)

#### ItemAdmin

**Registered model**: `Item`

**List view** (`list_display`):

- `title` — primary display column
- `type` — item type (choices display)
- `issued_year` — year extracted from the related "issued" `ItemDate` (custom column)
- `citation_key` — unique identifier

**Search** (`search_fields`):

- `title`
- `citation_key`

**Filters** (`list_filter`):

- `type` — sidebar filter by item type
- `IssuedYearFilter` — custom `SimpleListFilter` for year (see below)
- `publisher` — sidebar filter by publisher

**Sorting** (`ordering`):

- `-created` (default, matches model Meta)
- `issued_year` column is sortable via `admin_order_field` pointing to the annotated year

**Fieldsets** (12 sections):

| # | Fieldset Name | Fields | Collapsed |
|---|---------------|--------|-----------|
| 1 | Identity & Type | `citation_key`, `type` | No |
| 2 | Titles | `title`, `title_short`, `container_title`, `container_title_short` | No |
| 3 | Publication | `publisher`, `publisher_place` | No |
| 4 | Numbering | `volume`, `issue`, `page`, `page_first`, `number`, `number_of_pages`, `number_of_volumes`, `edition`, `version`, `chapter_number`, `collection_number`, `section`, `part`, `supplement`, `printing` | Yes |
| 5 | Additional Titles | `original_title`, `collection_title`, `volume_title`, `volume_title_short`, `part_title`, `reviewed_title`, `reviewed_genre` | Yes |
| 6 | Content | `abstract`, `note`, `annote` | Yes |
| 7 | Event | `event_title`, `event_place` | Yes |
| 8 | Original Publication | `original_publisher`, `original_publisher_place` | Yes |
| 9 | Archive & Location | `archive`, `archive_collection`, `archive_location`, `archive_place`, `authority`, `jurisdiction`, `call_number`, `dimensions`, `division`, `scale`, `source`, `references` | Yes |
| 10 | Citation Metadata | `journal_abbreviation`, `citation_label`, `citation_number`, `first_reference_note_number`, `locator`, `year_suffix` | Yes |
| 11 | Classification & Keywords | `language`, `genre`, `medium`, `status`, `keyword`, `categories`, `custom` | Yes |
| 12 | Record Info | `created`, `modified` | Yes (read-only) |

**Inlines** (3):

- `ItemNameInline` — contributors (via `OrderedTabularInline`; parent `ItemAdmin` must mixin `OrderedInlineModelAdminMixin`)
- `ItemDateInline` — dates
- `ItemIdentifierInline` — identifiers

---

#### NameAdmin

**Registered model**: `Name`

**List view** (`list_display`):

- `family` — family name
- `given` — given name
- `literal` — literal/institutional name

**Search** (`search_fields`):

- `family`
- `given`
- `literal`

**Fieldsets**: None (default single form with all fields)

---

#### ItemNameInline

**Model**: `ItemName` (through-model)
**Type**: `OrderedTabularInline` (from `ordered_model.admin`)
**Fields**: `name`, `role`, `order`, `move_up_down_links`
**Readonly fields**: `order`, `move_up_down_links`
**Extra rows**: 1
**Ordering**: `order` (ascending)

Note: The parent `ItemAdmin` MUST inherit `OrderedInlineModelAdminMixin` (before `admin.ModelAdmin`) so that the AJAX URL routes for move up/down are registered.

---

#### ItemDateInline

**Model**: `ItemDate`
**Type**: `TabularInline`
**Fields**: `date_type`, `begin`, `end`, `season`, `circa`, `literal`, `raw`
**Extra rows**: 1

Note: `raw_date_parts` is excluded from the inline — it's a JSON fallback field not meant for manual editing.

---

#### ItemIdentifierInline

**Model**: `ItemIdentifier`
**Type**: `TabularInline`
**Fields**: `type`, `value`
**Extra rows**: 1

### Model Changes Required

#### ItemName (base class change)

**Current**: `class ItemName(models.Model)`
**New**: `class ItemName(OrderedModelBase)` (from `ordered_model.models`)

Required additions to the class body:

```python
from ordered_model.models import OrderedModelBase


class ItemName(OrderedModelBase):
    # ... existing fields unchanged ...
    order_field_name = "order"  # maps to existing PositiveIntegerField
    order_with_respect_to = "item"  # ordering scoped per item (flat global position)
```

No schema change is required — the `order` field already exists. The change adds a custom `OrderedModelManager`, which Django migrations will detect; a new (non-destructive) migration must be generated with `makemigrations`.

The `class Meta.ordering = ["item", "role", "order"]` and existing index on `(item, role, order)` are preserved unchanged.

#### Item.**str**

**Current**: Returns `self.citation_key`
**New**: Returns `self.title` truncated to 80 characters, falling back to `self.citation_key` if title is empty.

This satisfies FR-013: "Item displays its title (truncated to a reasonable length)".

#### Migrations

One non-destructive migration is required: the `ItemName` base-class change from `models.Model` to `OrderedModelBase` causes Django to detect a new `OrderedModelManager` and generate a manager-only migration (no schema alteration — no columns are added, changed, or deleted). All other changes are admin configuration only.

---

#### Year Column & Filter Implementation

The "issued year" is stored in `ItemDate.begin` (a `PartialDateField`, stored as `YYYY`, `YYYY-MM` or `YYYY-MM-DD` text) where `date_type='issued'`. Extracting it for list display and filtering requires:

**List column (`issued_year`)**:

- Override `get_queryset()` on `ItemAdmin` to annotate each `Item` with the year from its related "issued" `ItemDate`
- Use `Subquery` to annotate: `issued_year = Subquery(ItemDate.objects.filter(item=OuterRef('pk'), date_type='issued').values('begin__year')[:1])`
- Note: `PartialDateField` registers `year`, `month` and `day` lookups, which read the stored text in the database
- Custom method on `ItemAdmin` reads the annotation; `admin_order_field = 'issued_year'` enables column sorting
- Items without an issued date display "—" (empty value display)

**Year filter (`IssuedYearFilter`)**:

- Custom `SimpleListFilter` subclass
- `lookups()`: queries distinct years from `ItemDate` where `date_type='issued'`, ordered descending
- `queryset()`: filters `Item.objects.filter(item_dates__date_type='issued', item_dates__begin__year=value)`
- Shows all years that have at least one item, most recent first

**UX consistency note**: The "issued" date type is used universally as the year source. While different item types may have different relevant dates (e.g., `event-date` for conferences), "issued" is the most common and the one users expect when they see "Year" in a bibliography. Items without an issued date simply show blank in the year column and are excluded from year filter results.

### Validation Rules

- All existing model-level validation (identifier validators on `ItemIdentifier.clean()`) is respected by the admin
- The `unique_name_per_role_per_item` constraint on `ItemName` prevents duplicate contributor assignments
- The `unique_date_type_per_item` constraint on `ItemDate` prevents duplicate date types
- The `unique_identifier_type_per_item` constraint on `ItemIdentifier` prevents duplicate identifier types

### State Transitions

N/A — No state machine or workflow. All models support standard CRUD.
