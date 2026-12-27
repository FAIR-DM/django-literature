# FS-015: The reference picker

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp), G3 (Run as a headless core with no UI required)

A project whose own models point at `Item` needs a way to choose a reference in a form: a dataset's data publication, the paper a review is about. A plain choice field lists the whole catalogue in one select, so the web interface ships a searchable picker instead. A developer declares `ReferenceField` for one reference or `ReferenceMultipleField` for several, on a plain form or through a model form's `Meta.field_classes`, and writes no view, route or script: both are django-tomselect fields whose default configuration points at a search route the catalogue already mounts. The person filling in the form types part of a title, a contributor's name, a citation key or a DOI and chooses from at most twenty matches a page, each named by its title, year and first contributor, those whose title or citation key starts with what was typed first. The search is the catalogue's own, open to anyone who can read the catalogue. A developer can restrict a picker with django-tomselect's conditions, and the form refuses a reference outside them whatever is submitted. The picker only chooses; it never creates a reference, and a project using the models alone gains nothing to configure.

## User stories

### US-1 — A developer adds a picker for one reference to their own form — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a plain form with `reference = ReferenceField()`, in a project with the catalogue mounted, **When** it is rendered, **Then** it draws a searchable control that asks the route `literature:item-autocomplete`, located by name under whatever prefix the catalogue is mounted at.
2. **Given** a model form for a model with a foreign key to `Item`, naming `ReferenceField` in `Meta.field_classes`, **When** it is built, **Then** the field is required unless the model field has `blank=True`, and an optional one can be cleared.
3. **Given** a form opened on an existing record, **When** it is rendered, **Then** the reference already chosen is drawn, named as the search names it.
4. **Given** a submitted primary key, **When** the form is cleaned, **Then** `cleaned_data` holds that `Item`; **given** a reference deleted before the form was submitted, **Then** the form refuses it with `invalid_choice` and nothing is saved.
5. **Given** the browser not running its scripts, **When** the form is submitted, **Then** the chosen reference is still carried and validated the same way.

### US-2 — A developer adds a picker for several references — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `ReferenceMultipleField` on a plain form, or named in `Meta.field_classes` for a many-to-many field to `Item`, **When** the person chooses several references and the form is saved, **Then** all of them are linked, and `cleaned_data` holds a queryset of them.
2. **Given** a saved record with references chosen, **When** it is opened for editing, **Then** every chosen reference is shown.
3. **Given** a reference already chosen, **When** the person chooses it again, **Then** it is not added twice; **given** one removed and the form saved, **Then** only the rest are linked.
4. **Given** a many-to-many field with `blank=True`, **When** the field is built, **Then** it is optional; without it, required. **Given** a submission naming a deleted reference, **Then** it is refused with `invalid_choice`.

### US-3 — A developer restricts which references a picker offers — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a picker with `config=TomSelectConfig(filter_by=Const("book", "type"))`, **When** the person searches for a title a book and an article share, **Then** only the book is offered.
2. **Given** a constant `filter_by` or `exclude_by`, including a list lookup such as `Const(["book", "article"], "type__in")`, **When** a form is submitted naming a reference outside it, **Then** the form refuses it with `invalid_choice` and nothing is saved; for the multiple field, one reference outside it refuses the whole submission.
3. **Given** two pickers with different restrictions on one page, **When** each is searched, **Then** each offers only its own set.
4. **Given** a condition that takes its value from another field of the same form, **When** the person changes that field, **Then** the search narrows; the form does not check it on submit.
5. **Given** a saved record whose chosen reference is outside its picker's restriction, **When** it is opened for editing, **Then** that reference is shown as chosen, and saving it unchanged is refused with `invalid_choice`.

### US-4 — A developer changes the picker's control settings — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a `TomSelectConfig`, or a dict of its settings, passed as `config`, **When** the field is built, **Then** it is merged over the default, so the search route and the fields the control reads stay unless the developer names others, and any django-tomselect setting (a placeholder, a most-items limit, a plugin) applies.
2. **Given** a config naming another search route, **When** the field is rendered, **Then** the control asks that route.

### US-5 — A person filling in a project's form finds the reference they mean by typing part of it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a picker and a catalogue, **When** the person types part of a reference's title, short, original or container title, its citation key, a contributor's family, given or organisation name, or any of its identifiers, **Then** that reference is offered; a DOI is found with or without a `https://doi.org/` address or a `doi:` label, in any letter case.
2. **Given** several words, **When** they are typed, **Then** a reference is offered when any word matches, as in the catalogue's own search.
3. **Given** two references with the same title in different years, **When** both are offered, **Then** each is named by its title, its year in brackets and its first contributor (the first author, else whoever is credited first); a reference with no title is named by its citation key, and what a reference lacks is left out.
4. **Given** a search matching more than twenty references, **When** the results are offered, **Then** at most twenty come at a time, more loading as the list is scrolled, those whose title or citation key starts with what was typed first, then by title, and a reference matching in several ways is offered once.
5. **Given** the picker opened with nothing typed, **When** it loads, **Then** the first references by title are offered, and typing narrows them from the first character.
6. **Given** text that matches nothing, or holds `%`, `_` or a quotation mark, **When** it is searched, **Then** the answer is an empty list or the characters are matched as themselves, never an error.
7. **Given** a visitor who is not signed in, **When** the picker searches, **Then** it is answered, as the catalogue list is.
8. **Given** the picker on every row of an inline formset, including a row added after the page loaded, **When** the person searches and chooses on each row, **Then** each row holds its own choice.

## Behaviour

### The fields

- `ReferenceField` and `ReferenceMultipleField` (`literature/ui/picker.py`) subclass django-tomselect's `TomSelectModelChoiceField` and `TomSelectModelMultipleChoiceField` through `ReferencePickerMixin`. Its `default_config` is a `TomSelectConfig` naming the URL `literature:item-autocomplete`, the value field `id`, the label field `label` and a minimum query length of 1; a `config` given as a `TomSelectConfig` or a dict is merged over it (`merge_configs`).
- `ReferencePickerMixin.clean` cleans as django-tomselect does, which checks a submission against the search view's whole queryset, then refuses with `invalid_choice` any chosen reference outside the config's constant `filter_by` and `exclude_by` conditions (`within_restriction`; a lookup ending `__in` or `__range` takes its value as a list). A condition sourced from another field is django-tomselect's alone. A `queryset=` and a model field's `limit_choices_to` are not used. django-tomselect draws a chosen reference from the search view's whole queryset, so one outside the restriction is still shown as chosen, and `clean` refuses it on submit.
- On a model form the fields are named in `Meta.field_classes`, so Django builds them from the model field and `required` follows its `blank`. A field declared as a model form attribute is used as written.

### The search

- `ReferenceAutocompleteView` (`literature/ui/views.py`), a subclass of django-tomselect's `AutocompleteModelView`, answers `GET autocomplete/` (`literature:item-autocomplete`) to anyone (`allow_anonymous`, `skip_authorization`), as the catalogue list is ([ADR 0022](../../docs/adr/0022-the-front-ends-pages-are-open.md)). It cuts the text to `SEARCH_TEXT_LIMIT` (200) and answers 400 with no results for text holding a NUL character, before any query.
- `search` filters with `ItemFilterSet.base_filters["q"]`, the catalogue's own search (`CatalogueSearchFilter` over `SEARCH_FIELDS`, FS-008, ADR 0025): any word may match, each word read as a DOI would be stored, case ignored, characters taken literally. It annotates a rank of 0 for a title or citation key that starts with the whole text; `order_queryset` orders by that rank, then title and primary key, or by title and primary key when nothing is typed. Pages hold `SEARCH_LIMIT` (20), and a requested page size is held to it.
- `hook_prepare_results` reads a page's references once with their credits and dates (`ReferencePage.with_credits`, FS-009) and answers each as `id` and `label`, the label from `item_label`; `prepare_label` names a chosen reference the same way, so a choice reads the same before and after saving. Labelling prefetched references makes no query.

### The control on the page

- The page loads the control's files by rendering the form's media (`{{ form.media }}`) and, to fit a daisyUI form, django-mvp-forms' `mvp_forms/tomselect.css`. The project lists `mvp_forms` and then `django_tomselect` in `INSTALLED_APPS` and adds `django_tomselect.middleware.TomSelectMiddleware`. django-tomselect's own script loads matches, shows the chosen references, starts the control on formset rows added later and drops a choice made twice.

### Installing

- django-tomselect arrives with the `ui` extra (FS-006). The fields and the search live in `literature.ui`; a project that installs only the models imports nothing of them and configures nothing (G3).

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The picker is a thin django-tomselect field** (ADR 0037). django-mvp-forms already draws django-tomselect's widgets, and django-tomselect brings the autocomplete view, the fields that find it by route name, the conditions and the script, so the package ships no widget or script of its own.
- **The fields and the search ship together.** Mounting the catalogue is the only wiring, and the fields find the search by route name, so the prefix never matters.
- **The picker searches with the catalogue's filter set** (ADR 0025), so picker and catalogue agree on what a text finds; ranking stays in the view because it is ordering.
- **The search answers anyone who can read the catalogue.** Every reference it can return is on the open list already; the guarantee a restricted picker needs is about writing, and the form checks it on the server.
- **A bounded page, best match first.** One letter would otherwise list most of a large catalogue, which is the problem the picker removes.
- **A restriction's constant conditions are checked again on submit**, because django-tomselect validates against its view's unrestricted queryset.
- **It chooses and never creates.** Creating a reference from another model's form, offering the add page when a search finds nothing, and a demo form were left out on 2026-10-26.
- **References only.** No picker for stored contributor records: choosing one would assert who a person is (FS-012).

## Out of scope

- Who may read and write, and installing the web interface with its `ui` extra: FS-006.
- Showing a chosen reference on a page (the reference component): FS-007.
- The catalogue's own search and filters, which the picker's search reuses: FS-008.
- Adding a reference: FS-012. Finding one by its identifier to add it: FS-013.
- A form in the demo project using the picker: FS-018 (none yet). The documentation site: FS-017.
- Creating a reference from inside another model's form, or from the picker when a search finds nothing. Choosing a stored contributor record.

## Code

- `literature/ui/picker.py` (`ReferenceField`, `ReferenceMultipleField`, `ReferencePickerMixin` with `default_config`, `clean`, `within_restriction`, `constant_value`; `item_label`)
- `literature/ui/views.py` (`ReferenceAutocompleteView` with `setup`, `get`, `search`, `order_queryset`, `prepare_label`, `hook_prepare_results`; `SEARCH_LIMIT`, `SEARCH_TEXT_LIMIT`)
- `literature/ui/urls.py` (`literature:item-autocomplete`)
- `literature/ui/filters.py` (`ItemFilterSet`, `CatalogueSearchFilter`, `SEARCH_FIELDS`: FS-008's, used here)
- `pyproject.toml` (django-tomselect in the `ui` extra)
- Tests: `tests/test_ui/test_picker.py` (`TestItemLabel`, `TestReferenceField`, `TestReferenceFieldOnAModelForm`, `TestReferenceMultipleField`), `tests/test_ui/test_views.py::TestReferenceAutocompleteView`
- Docs: `docs/ui/picker.md`, `docs/reference/api/ui.md` (`literature.ui.picker`), `CONTEXT.md` (reference picker), and `docs/adr/0037-the-reference-picker-is-a-django-tomselect-field.md`
