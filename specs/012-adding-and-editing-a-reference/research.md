# FS-012 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/008-add-edit-remove-references/research.md (the whole file: its opening paragraph; section 1, CSL publishes no item-type-to-variable mapping; section 2, what django-mvp's form stack provided; section 3, the repository's starting point)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/012-reference-contributors-dates/research.md (the whole file: its opening paragraph; R1 to R4, django-mvp's related-row machinery and what it lacked; R5, partial dates; R6, why date slots are a sibling mapping; R7, the identifier validators, which is also FS-001's. R5's library facts bear on the model too, whose validation is FS-001's)

Each section below keeps the FR-, SC-, US-, D- and T-numbers it cites as written, and they belong to the old specification named in its section's "From 0NN." line: 008 (adding, editing and removing references through the front end) or 012 (a reference's contributors, dates and identifiers on the same page). A T-number names a task in that old specification's task list, its `tasks.md`; a D-number with a hyphen (D-1, D-5) or "the plan" refers to its `plan.md`; neither file is carried over. An R-number refers to a section of 012's research, below. Where old text names another old specification as FS-0NN, the number has been changed to the current specification that holds the same material; 008 and 012 are both this specification, FS-012. Bare issue numbers (#47, #118) are this repository's issues; django-mvp's carry its name. Article numbers refer to this repository's `CONSTITUTION.md`. Line references are to the tree as it was when each section was written. Text that no longer matches the code is kept as it was; "Where the code differs", at the end of [decisions.md](decisions.md), says what the code does now.

## How this research was done

From 008.

What was checked rather than assumed, and what it settled. Two questions dominated: where a
type-to-field mapping can come from, and what the front-end toolkit already provides.

From 012.

Measurements taken against the code before planning. Every claim below was read out of a file or
run, not inferred. Line references are to the state of the tree on 2026-08-25.

## The item-type-to-field mapping

From 008.

### 1. CSL publishes no item-type-to-variable mapping, and the gap is deliberate

Checked directly against the sources rather than inferred.

**The schema has no type conditionals.** `csl-data.json` (v1.0.2,
`https://resource.citationstyles.org/schema/v1.0/input/json/csl-data.json`, MIT) declares `items`
with `properties` (103 flat), `required: ["type", "id"]` and `additionalProperties: false`. There is
no `if`/`then`, `allOf`, `anyOf`, `oneOf`, `dependencies` or `const` anywhere in the file, and `type`
is a plain enumerated string. Every property validates on every type.

**The specification separates the two concepts on purpose.** Appendix III lists types as a prose
glossary; Appendix IV lists variables grouped by data category (standard, number, date, name). Type
exists to drive `cs:choose` conditionals inside citation styles.

**Appendix III is thin as evidence.** Only 14 of the 45 types name any variable at all, and across
the whole appendix just nine distinct variables are named. Three prose patterns account for nearly
all of it:

- "If a `container-title` is present, the item is interpreted as …" — book, broadcast,
  motion_picture, report, song, webpage. A statement about containment semantics, not applicability.
- "The format … may be specified using `medium`" — book, figure, graphic.
- "Use `genre` to specify the type of …" — broadcast, speech, thesis.

**Appendix IV carries the denser signal.** Around 35 of its 98 variable definitions include an
example that implies a type, and the name variables cluster hardest: five point at broadcast
(`executive-producer`, `guest`, `host`, `producer`, `series-creator`), three at motion_picture
(`director`, `script-writer`, `performer`), two each at review and interview. Standard variables
carry the same signal for the legal cluster (`authority`, `jurisdiction`, `division`, `references`),
the archival cluster (`archive`, `archive_collection`, `archive_location`, `archive-place`) and the
map case (`scale`).

**The gap is acknowledged upstream and unresolved.** `citation-style-language/documentation` issue
43, "Request: List of relevant field types for each reference type", has been open since 22 April
2016 asking for exactly this. On the CSL Discourse thread "Clarifications about variables and types"
one maintainer calls a per-type guideline "extremely valuable" while CSL's co-creator argues against
type restrictions on principle. The documentation repository contains only `specification.rst`,
`primer.rst`, `translating-locale-files.rst` and an attic — no mapping artefact of any kind.

**Nothing usable is published under a licence this package can take.**

| Source | Licence | Why it fails |
|---|---|---|
| `csl-data.json` | MIT | No type dimension at all |
| CSL specification text | CC BY-SA 4.0 | Usable as cited evidence; carries no matrix |
| CSL style files | CC BY-SA 3.0 | Type conditions are about rendering, not applicability — in `apa.csl`, 113 of 114 type conditions sit inside macros, and both branches of a type split routinely render the same variable |
| citation-js | MIT | Type maps are source-format-to-CSL-type only; just 15 type guards touching 8 variables |
| Zotero schema | **none** | No `LICENSE` file, no statement, GitHub reports none — redistributing it means redistributing unlicensed material |
| z2csl | none | Same problem, plus stale at Zotero 6.0.10-beta.7 (July 2022) |
| Mendeley/Elsevier mapping | all rights reserved, explicitly excluding text and data mining | Disqualifying |

**Conclusion:** the package authors its own mapping. That is FR-004 and decision D1 in
`decisions.md`.

**Zotero is still useful as a plausibility check, without being copied.** Composing its schema
(`csl.types` → Zotero item types → fields and creator types → `csl.fields`/`csl.names`) yields a CSL
variable count per type: minimum 16 (`post`), maximum 35 (`chapter`), median 24, over the 32 CSL
types it covers. It omits 13 types entirely: `classic`, `collection`, `entry`, `event`, `figure`,
`musical_score`, `pamphlet`, `performance`, `periodical`, `regulation`, `review`, `review-book`,
`treaty`. So a defensible per-type set is roughly a quarter of the model's fields, not most of them,
and the thirteen gaps are precisely the types no external source can help with.

**Two corrections to carry.** The often-quoted "103 CSL variables" is the schema's property count and
includes `id`, `type`, `custom` and `categories`, none of which are bibliographic variables;
Appendix IV defines 98. And the two disagree on names — the schema's `part`, `printing` and
`supplement` are legacy forms of Appendix IV's `part-number`, `printing-number` and
`supplement-number`, while `license` and `editor-translator` are in the specification and absent from
the schema. This package's model follows the schema's names, which is worth stating wherever the
mapping is documented.

From 012.

### R6 — the type-to-field mapping cannot absorb date slots directly

`literature/ui/fieldgroups.py` holds three structures: `GROUPS` maps thirteen group names to tuples
of `Item` field names, `GROUP_LABELS` translates them, and `TYPE_GROUPS` maps each of the 45 item
types to the extra groups beyond an always-on baseline of `core` and `general`.

Four facts make "add the date slots to this mapping" the wrong shape:

1. `literature/ui/forms.py` builds `FORM_FIELDS` by flattening `GROUPS` and feeds it straight to
   `ItemForm.Meta.fields`. **A name in `GROUPS` that is not an `Item` column raises `FieldError` at
   class-definition time.** The date slots are rows in `ItemDate`, not columns on `Item`.
2. `tests/test_ui/test_fieldgroups.py` asserts the flattened `GROUPS` equals exactly `Item`'s scalar
   form fields. It exists so that a field added to the model later fails a test rather than
   vanishing from the form. Anything else added to `GROUPS` fails it immediately, correctly.
3. `field_group_context` in `literature/ui/views.py` resolves each group's names as
   `form[name]` — bound fields on `ItemForm`. A slot has no bound field there.
4. `groups_holding_values` reads `getattr(item, field_name, None)`. On a related name that returns a
   manager, which is never empty by its test, so any group naming one would be permanently visible.

**So the plan adds a sibling mapping in the same module rather than widening `GROUPS`** — see D-5.
The spec's FR-013 asks for the mapping "extended to cover date slots", and a second structure beside
the first, maintained under the same criteria and the same ADR, is that extension. Folding slots
into `GROUPS` is not.

ADR-0020 constrains how the new mapping is authored: every type entry carries a comment naming the
criterion that decided it, the evidence base is CSL's own appendices rather than any unlicensed
schema, and grouping is preferred to per-field lists because forty-five short lists can be argued
with and forty-five long ones cannot.

ADR-0021 constrains what it may do. Type scoping is presentation: the server never builds a
narrower form, every field is declared always and hidden client-side, so a hidden field keeps and
re-posts its value. That guarantee exists because `construct_instance` blanks a field the form
declares but the request omits. **Its stated revisit condition is a write path that is not the
rendered page — a partial update — and inline formsets over related rows are exactly that**, because
an omitted row means no row rather than a blanked column. The plan carries the guarantee into the
formsets explicitly rather than inheriting it: see D-6.

## What the form toolkit provided

From 008.

### 2. django-mvp already provides the whole form stack

Pinned version is what matters: `pyproject.toml` declares the `ui` extra as
`django-mvp (>=0.17,<1.0)` and `poetry.lock` resolves **0.17.0**, which is what the virtualenv has.
The local checkout of django-mvp is 0.18.0. Everything below was verified against the installed
0.17.0, and the files cited are byte-identical between the two.

**View bases** — `mvp/views/edit.py`: `MVPCreateView`, `MVPUpdateView`, `MVPDeleteView`, all
descending from `MVPModelFormBase` → `MVPFormBase(SuccessMessageMixin, BaseTemplateNameMixin,
NextURLMixin, PageObjectMixin)`. They take the ordinary Django `model` + `fields` or `form_class`,
plus `page_title`, `success_message`, `crud_views`, `directory`. Create and update render
`form_view.html`; delete renders `delete_view.html`, which extends it.

**`success_url` is mandatory here.** `MVPModelFormBase.get_success_url()` falls through next-URL →
`success_url` → `self.object.get_absolute_url()` → `ImproperlyConfigured`, and `Item` defines no
`get_absolute_url()`. `MVPDeleteView` does not consult `get_absolute_url()` at all and falls back to
the resolved `list` CRUD URL.

**`crud_views` is how a namespaced app wires its own routes.** The default names come from
`MVP_CONFIG["view_names"]` (`{model_name}-list`, `-detail`, `-create`, `-update`, `-delete`), and a
namespaced app overrides the dict on the view — which `literature/ui/views.py:104` already does for
`list` and `detail`, building a new dict rather than mutating the shared config. An action that is
not shown resolves to `None` harmlessly; an action that *is* shown with no matching route raises
`NoReverseMatch`, and inside `get_breadcrumbs()` that is an uncaught render-time 500. So the create,
update and delete names have to be added to every view's `crud_views` that shows them, not only to
the new views.

**Forms render through crispy-forms.** `cotton/form/render.html` uses `{% crispy form %}` when the
form carries a helper and `{{ form|crispy }}` otherwise. **`CRISPY_TEMPLATE_PACK` is not set in this
repository** — neither `tests/settings.py` nor `demo/settings.py` sets it — so it currently defaults
to `bootstrap4` while `crispy_tailwind` is installed. Nothing has noticed because the package renders
no forms yet. This feature is the first that would, so setting it to `tailwind` is part of the work.

**There is no fieldset, tabs, accordion or collapse component** anywhere in django-mvp 0.17.0's 85
cotton templates. What exists for grouping is `c-card` (title, icon, slots), `c-section` (title,
icon, level), `c-divider` and `c-group`. `c-form.render` renders a whole form in one crispy call, so
splitting a form into visible groups means either a crispy `FormHelper`/`Layout` or rendering
field-by-field. `form_view.html` exposes `before_form`, `formset`, `actions` and `after_form` blocks.

**Alpine is on every page.** In 0.17.0 it arrives as three deferred CDN tags from `mvp/base.html`;
in 0.18.0 it is bundled. Either way it is available without the consumer doing anything. django-mvp
uses it inline throughout (`x-data`, `x-show`, `x-transition`, `$persist`, `$watch`), and
`cotton/form/index.html` already opens a scope on the `<form>` element itself
(`x-data="{form: {}}"`), so markup inside the form's blocks can read and write `form.*` without
declaring its own scope. The one seam that does not exist: the item-type `<select>` is rendered by
crispy, so an `x-model` on it has to come from the form's widget attrs.

**Delete confirmation ships complete.** `delete_view.html` renders a warning alert, an optional
related-objects summary (`show_related_objects`), an optional type-to-confirm field
(`require_confirmation`, backed by `DeleteConfirmForm`), a protected-objects branch that suppresses
the delete button, and Back/Confirm actions. Nothing needs writing.

**Messages are wired.** `MVPFormBase` inherits `SuccessMessageMixin`, `MVPDeleteView.form_valid`
calls `messages.success` directly, and `mvp/base.html` renders `c-messages`. Both `demo/settings.py`
and `tests/settings_core.py` configure the app, middleware and context processor, so a `client.post`
in a test will not fail on `MessageFailure`.

**Do not design against `InlineFormSet`.** `MVPInlineCreateView`/`MVPInlineUpdateView` exist in
0.17.0 with the older `inline_*` attribute API; the checkout's `InlineFormSet` rewrite is a 0.18.0
breaking change. Irrelevant to this feature, which touches no related records, but worth stating so
a later feature does not read the wrong source.

From 012.

### R1 — django-mvp already carries the parent-plus-related-sets machinery

`mvp/views/inline.py` exposes `InlineFormSet`, `MVPInlineCreateView` and `MVPInlineUpdateView`. A
consumer declares `inlines = [SomeInline, AnotherInline]`, and the view builds one formset per
declaration against the same parent instance, validates them all with `all_valid`, and saves the
parent and every set inside one `transaction.atomic()` block, parent first.

Three properties matter for this feature, all of them things the spec asks for and none of which
have to be built here:

- **One transaction covering the parent and all three sets.** ADR-0005 and ADR-0008 in django-mvp
  record why: `ATOMIC_REQUESTS` cannot be assumed of a consuming project, so the view opens its own
  transaction. FR-033's "a rejected save leaves the catalogue exactly as it was" is this behaviour,
  not new work.
- **`all_valid` rather than `all`.** Its list comprehension defeats short-circuiting, so every set
  accumulates its errors instead of the first failure hiding the rest.
- **Errors survive re-rendering.** The constructed formsets are memoised on the view, so
  `form_invalid` re-renders the bound sets rather than discarding them. FR-033's second half —
  returning the form carrying what was entered — is also existing behaviour.

`min_num`/`max_num` are enforced per set, never against a page-wide total. Two declarations
resolving to the same prefix raise `ImproperlyConfigured` naming both classes; the three sets here
target three different relations, so the default per-relation prefixes are distinct.

**Version floor.** These classes are present from 0.19.1. The tabular layout is 0.19.3
(django-mvp/django-mvp#299, commit d80be75). The floor rises to 0.19.3 in this feature.

### R2 — the tabular layout is opted into in the template, not the view

`layout="tabular"` is an attribute on `<c-form.formset>`. There is no view-level equivalent:
`InlineFormSet` has no `layout` attribute, and django-mvp's own `form_view.html` renders every set
as `<c-form.formset :formset="inline" />` with no layout passed, which is the stacked default.

**Consequence for the plan:** the reference form template overrides the formset block and renders
the three sets by hand with `layout="tabular"`. This is a documented extension point, not a
workaround, and it introduces no component and no CSS.

What tabular renders: a heading row built from `empty_form.visible_fields()` excluding `DELETE`,
one column per field, each heading carrying the field's label, a required marker, and the field's
help text beneath. Column tracks are an inline `grid-template-columns` style because the column
count is only known at render time. Rows are separate grids, deliberately not a `<table>`. Below
the `sm` breakpoint the whole thing reverts to the stacked layout.

Per-row errors keep their stacked treatment on purpose: a field's error renders in its own cell
under the control, and the row's non-field errors render full width above the grid. An invalid row
is therefore taller than its neighbours. django-mvp's own comment on this is that an error breaking
no rhythm is an error nobody notices.

### R3 — adding and removing rows is provided; reordering is not

`mvp/static/js/formset.js` is 76 lines and registers two Alpine components. Adding clones a
`<template>`, replaces `__prefix__` with the running total, inserts the row and calls
`Alpine.initTree`. Removing sets `removed = true`, hides the row rather than detaching it — so a
removal survives an invalid submission — and binds the `DELETE` checkbox to that state through a
hidden input.

**Reordering has no support at all.** Searched for `can_order`, `ORDER`, `sortable`, `drag`,
`reorder`, `x-sort` and SortableJS across django-mvp's `mvp/`, `demo/`, `docs/` and `specs/`. There
are no drag handles, no up/down controls and no ORDER-aware markup. `@alpinejs/sort` was
deliberately removed from the bundle — the comment in `assets/js/index.js` says nothing in the
package used it and it cost a quarter of the built output, and that a project wanting `x-sort` adds
the plugin from its own base template.

Django's own `can_order` is reachable through the declaration's escape hatch,
`factory_kwargs = {"can_order": True}`, and django-mvp's formset documentation uses it as the
example of a setting with no shorthand. Nothing renders it specially, so an `ORDER` field appears as
an ordinary number input and becomes one more column heading.

**Decision this forces:** see plan D-4. Position is entered as a number, not dragged.

### R4 — nothing in django-mvp offers a filterable text input, and nothing needs to

Searched django-mvp for a combobox, autocomplete, typeahead, tag input or enhanced select:
`mvp/widgets.py` does not exist, `mvp/forms.py` is 27 lines holding one delete-confirmation form,
`mvp/static/js/` holds only the built bundle and `formset.js`, and `pyproject.toml`/`package.json`
name no Select2, Tom Select, Choices.js, Tagify or Fuse.js. `<datalist>` appears nowhere in the
repository. The bundled Alpine carries only `@alpinejs/persist`.

This looked like the feature's one external dependency. It is not, and the reason is the same
decision that made the completion field correct in the first place.

**A binding select would have needed a component. Completion needs an HTML element.** `<datalist>`
is native: a text input with an attached list of suggestions, filtered as the person types, where
accepting a suggestion writes its text into the input and nothing else happens. No record is
referenced, no identifier is posted, and a value not in the list is equally acceptable. That is
precisely the semantics D1 settled on, expressed in markup that ships with every browser and needs
no JavaScript, no styling and no library.

So the risk raised when the specification was approved does not bite. It would have bitten a design that
asked the person to choose a person.

## The repository's starting point

From 008.

### 3. The repository's own starting point

- `literature/ui/` has no `forms.py`, no POST handler, no `<form>`, no CSRF token. Every view is a
  `ListView` or `DetailView` subclass. This feature writes the first write path in the package.
- `Item` declares 64 fields — 60 scalar, plus `categories`, `custom`, `created` and `modified`.
  `fields = "__all__"` is not a viable form. (An earlier draft of this file said 89, which was a
  count of every field in `models.py` across all five models rather than `Item`'s own.)
- Six of those fields are processor-generated or cite-level rather than bibliographic —
  `citation_number`, `first_reference_note_number`, `year_suffix`, `citation_label`, `locator`, and
  arguably `citation_key` itself. A CSL processor assigns most of them. They are still storable and
  must stay reachable per FR-004a, but no item type has a case for offering them up front.
- `tests/` contains no POST test, no auth fixture, no `client.post` anywhere. The test patterns are
  pytest classes with the `db` and `client` fixtures passed per method, factories in
  `tests/factories.py`, and shared fixtures in `tests/conftest.py` plus `tests/test_ui/conftest.py`
  (`populated_item`).
- `tests/test_ui/test_architecture.py` asserts no core module imports `mvp`, `crispy_forms` or
  `literature.ui`. All form code belongs in the UI app.

## Dates

From 012.

### R5 — how a partial date reaches a form, and what it does not check

`django-partial-date` 1.3.2 is two files. `PartialDateField` **does not define `formfield()`**, so
it inherits Django's default and produces a plain `CharField` with a `TextInput`. Its
`get_internal_type()` returns `"DateTimeField"`, which affects the column only.

The grammar is one regex: `^(?P<year>\d{4})(?:-(?P<month>\d{1,2}))?(?:-(?P<day>\d{1,2}))?$`.
Verified against a live model form:

| Input | Result |
|---|---|
| `2019` | stored, year precision |
| `2019-03` | stored, month precision |
| `2019-03-14` | stored, day precision |
| `2019-3` | stored as `2019-03`, month precision |
| `19`, `2019/03`, `2019-03-14T00:00`, `2019-13`, `2019-02-30` | rejected |

So FR-014 — a year, a year and month, or a full date, with no precision declared beforehand — is
what a plain text input over this field already does. A stored value renders back as its canonical
string, so what is displayed re-parses to the same value at the same precision.

An unparseable value raises `ValidationError` from `to_python` during the model's `full_clean()`,
which a model form runs in `_post_clean`, so it surfaces as an ordinary field error. The message is
`'%(value)s' is not a valid date string (YYYY, YYYY-MM, YYYY-MM-DD)`.

**Two defects in the library to design around, both confirmed by running them:**

- The precision setter calls `self._date.replace(day=1)` without assigning the result. `date.replace`
  is pure, so it is a no-op: a `PartialDate` built at year precision from a full date keeps the full
  date on `.date` while formatting as the year alone. Anything comparing `.date` sees the
  untruncated value.
- `__ge__` compares `self.date >= other.date and self.precision >= other.precision`, which is not a
  total order across precisions: neither `PartialDate("2020") > PartialDate("2019-05")` nor its
  reverse is true. **A begin-before-end check must not use the comparison operators.**

**And the gap FR-016 has to fill.** `ItemDate` defines no `clean()` and no `save()`, and its `Meta`
carries only the `(item, date_type)` uniqueness constraint. The `end` field's help text says "Must
not be set without begin" and nothing enforces it: a model form with `begin` empty and `end` set
validates, as does an `end` earlier than its `begin`. The export side assumes the invariant — it
emits `end` only when `begin` is not `None` — so an end-without-begin row silently loses its `end`
on export. That is a live data-loss path this feature closes.

## Identifiers

From 012.

### R7 — the identifier validators, and why ISSN is out

`validate_identifier` dispatches on the type string through a plain dict keyed by the six
`IdentifierType` values, which are exact-case acronyms. A key that misses takes no validator at all,
which is how an unknown type is stored unchecked (ADR-0002). The lookup is therefore
**case-sensitive**: a type stored as `doi` is never validated today.

`ItemIdentifier` calls `validate_identifier` from both `clean()` and `save()`, so validation runs on
`full_clean()` and on every ordinary save. `bulk_create` bypasses it, deliberately and with a test
pinning that.

**ISBN separates cleanly.** `_isbn10_valid` and `_isbn13_valid` each begin with a standalone shape
regex and only then compute the checksum, returning `False` for both cases. The distinction exists
in the code and is thrown away one line before the `raise`. Recovering it changes no accepted or
rejected value. Two values in the existing invalid-value list are already commented as the
bad-check-digit case.

**ISSN does not separate, because there is nothing to separate.** `validate_issn` is one regex,
`^\d{4}-\d{3}[\dX]$`, and stops. The check character is named in the docstring and never verified,
so an ISSN of the right shape with a wrong check digit is **accepted today**. Distinguishing that
case means computing the checksum, which rejects values currently accepted — the one thing FR-029
and SC-005 forbid. `0000-000X` sits in the accepted-value test list and is not a valid ISSN by the
standard's arithmetic.

There is a second consumer to break: the RIS importer uses `validate_issn` and `validate_isbn` as
shape discriminators, routing an `SN` tag to whichever does not raise. Tightening ISSN moves where a
bad-check-digit value lands.

Hence the spec's refinement note, and issue #118.

**Messages.** All six are wrapped in `gettext_lazy`. No test in the repository asserts on message
text or on a `ValidationError` code for these validators — every negative test is a bare
`pytest.raises(ValidationError)`. The message change is therefore additive against the suite, and
the parametrised accepted/rejected value lists are the guard proving acceptance is unchanged.

**Where a message surfaces.** There is no form editing identifiers today, so the only current
surface is the import report: `_reason_for` joins `ValidationError.messages` and that string becomes
the report row's reason. Two importer paths swallow the message and use only raise-or-not — the
BibTeX identifier branch and the RIS `SN` discriminator — so neither is affected by wording.

**Translations.** One catalogue ships, `literature/locale/en/LC_MESSAGES/django.po`, every `msgstr`
empty, no `.mo` committed and no automation anywhere — no Makefile, no CI step, no pre-commit hook.
Changing a message breaks nothing at runtime, because gettext falls back to the source string, but
it leaves the catalogue stale with wrong line references. Regenerating is a manual
`django-admin makemessages -l en` and nothing will remind anyone, so it is an explicit task.
