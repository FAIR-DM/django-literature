# FS-015 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/013-reference-picker/spec.md (its Clarifications: the intake session's eight questions, and the clarification scan's opening line and nine questions)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/013-reference-picker/decisions.md (all of it: the opening and D1 to D10)

Each section below keeps its own D-number, and the D-, FR-, SC- and US-numbers it cites belong to old specification 013, a reference picker for a project's own forms, which is now this specification. Where the text says "this spec" or "the specification" it means that old specification. Bare issue numbers (#159) are this repository's issues, and article numbers refer to this repository's `CONSTITUTION.md`. The clarifications, which were 013's questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## What the picker is, and who it is for

From 013, the opening of its decisions.

Rationale too long to inline in `spec.md`, plus every ambiguity resolved without putting it to the maintainer.
The spec stands alone. This file records why.

From 013, clarification session 2026-10-26 (intake).

- Q: Who is this for, and what do they do? → A: A developer whose own model points at `Item` declares one field on their form. The people using that form type part of a title, a contributor's name, a citation key or a DOI, and choose from the references that match, instead of scrolling a list of the whole catalogue. A form editing an existing record opens with its current choice already in the picker.
- Q: Can the picker choose several references? → A: Yes. There is a single-choice field and a multiple-choice field, so a many-to-many link to `Item` is served as well as a foreign key.
- Q: Can the picker create a reference that is not in the catalogue yet? → A: No. It chooses from what exists. Creating a reference from inside another model's form puts a reference's whole entry form inside someone else's, which is a different feature.
- Q: How does each option identify its reference? → A: By its title, its year and its first contributor, enough to tell two similar titles apart.
- Q: What does a developer have to wire up? → A: Nothing beyond what mounting the catalogue already does. The search is part of the catalogue's routes, so a project that has mounted the catalogue has the search.

From 013.

### D5 — The fields and the search ship together

**Resolved in the clarification scan.** A field that needed the developer to mount a search
route of their own would fail SC-001 and leave every project writing the same URL entry. The
search is part of the catalogue's routes, so mounting the catalogue, which a project using the
front end already does, is the only wiring (FR-009). The fields find it by route name, so a
project's choice of prefix never matters.

**ADR:** none — follows from the catalogue's existing route ownership.

## What a search matches

From 013, clarification session 2026-10-26 (intake).

- Q: What does a search match? → A: The title, the citation key, a contributor's family name or organisational (literal) name, and the DOI.

From 013, clarification session 2026-10-26 (clarification scan).

Resolved from the intake session's context rather than put to the maintainer. Fuller rationale is in `decisions.md`.

- Q: Someone pastes a DOI with its resolver in front of it (`https://doi.org/10.…`). Does it match? → A: Yes. A DOI is matched in the form the package stores it, so the same reference is found whether the resolver, the `doi:` prefix or neither is pasted, and whatever the letter case.

From 013.

### D3 — DOIs match as stored

**Resolved in the clarification scan.** People copy DOIs from wherever they meet them: a
`https://doi.org/` link, a `doi:` citation, or the bare form. The package already normalises a
stored DOI (`Item.doi`, issue #159), so the search normalises what was typed the same way before
comparing (FR-005). Matching only the exact stored text would make the pasted link, the form
most likely to arrive, the one that fails.

**ADR:** none — local to the search, reusing the existing normaliser.

### D10 — The picker searches with the catalogue's filter set

**Decided before merging, 2026-10-27, at the maintainer's direction.** The autocomplete view had
its own matching code beside `ItemFilterSet`, which ADR 0025 says must be the one definition of what
the catalogue is searchable by. The view now searches with `ItemFilterSet.q`, and what the picker
needed that the catalogue lacked was added there, so both gain it:

- identifiers are searched (`item_identifiers__value`), so a DOI or an ISBN finds its reference
- `CatalogueSearchFilter` reads each word as a DOI would be stored, so a pasted resolver address
  or `doi:` label still matches

The search now follows the catalogue's rule that any word typed may match, rather than the whole
text. Ranking a title or citation key that starts with the whole text first stays in the view,
because it is ordering, not filtering. The route moved to `autocomplete/`, named
`literature:item-autocomplete`.

**ADR:** none — applies ADR 0025, which already records the rule.

## Who may search

From 013, clarification session 2026-10-26 (intake).

- Q: Who may search? → A: Whoever may read the catalogue list, which today is anyone. ADR 0036 left reading open and put only writing behind permissions, and a search returns nothing the list does not already show.

From 013, clarification session 2026-10-26 (clarification scan).

- Q: The search route answers anyone. Can a restricted picker be used to read references outside its restriction, by calling the search directly? → A: Every reference is already readable on the open catalogue list, so a direct call can reveal nothing new. What must hold is the narrower guarantee: a picker never offers, and its form never accepts, a reference outside its restriction, whatever is submitted.

From 013.

### D1 — The search answers anyone

**Resolved in the clarification scan.** The search follows the catalogue list's read rule
(FR-010), which ADR 0036 left open. Restricting the search alone would protect nothing: every
reference it can return is already on the open list, with more detail than an option label
carries. A project that wants the catalogue private closes reading, and the search follows.

The guarantee a restricted picker does need is about writing, not reading: a form must never
save a reference outside its picker's restriction, whatever is submitted (FR-013). That is
checked when the form validates, on the server, so a hand-crafted request cannot get round it.

**ADR:** none — follows ADR 0036's read rule, which already records the decision.

## How many results, in what order, and when

From 013, clarification session 2026-10-26 (clarification scan).

- Q: How many matches does one search return? → A: A bounded number, with the most relevant first: a reference whose title or citation key starts with what was typed comes before one that merely contains it. Someone who does not see what they want types more. A search that returned the whole catalogue for one letter would recreate the problem this feature removes.
- Q: When does searching begin? → A: As soon as the picker is opened: an empty box offers the first page of the catalogue by title, and typing narrows it from the first character.

From 013.

### D2 — A bounded result, best match first

**Resolved in the clarification scan.** One letter typed into a catalogue of thousands matches
most of it. Returning every match recreates the full list the feature exists to replace, and
paging a picker's results is a poor substitute for typing one more letter. So a search returns a
bounded number (FR-007), and references whose title or citation key starts with what was typed
come before those that only contain it, because a person typing the start of a title is the
commonest case. The bound itself is a planning decision.

**ADR:** none — a local search behaviour, nothing downstream inherits it.

## Behaving as any form field does

From 013, clarification session 2026-10-26 (clarification scan).

- Q: A reference chosen in the picker is deleted before the form is submitted. What happens? → A: The form reports that the chosen reference no longer exists, as any choice field does for a value that has gone, and nothing is saved.
- Q: Is the picker required? → A: It follows the form field's own `required`, as any field does. On a model form it follows the model field, so an optional link gives an optional picker that can be cleared.
- Q: The same picker appears on every row of an inline formset. Does each row work on its own? → A: Yes. Each row searches and chooses independently, including rows added on the page after it loaded.
- Q: The project mounts the catalogue under a prefix of its own choosing. Does the picker still find its search? → A: Yes. The picker locates the search by its route name, never by a fixed path.
- Q: Does a models-only install gain anything it must now configure or install? → A: No. The picker lives in the opt-in front end, and a project using only the models is untouched.

## Restricting a picker, and building it on django-tomselect

From 013, clarification session 2026-10-26 (intake).

- Q: Can a developer restrict which references a picker offers? → A: Yes, with the filter and exclude conditions django-tomselect fields already take, for example "only references whose type is book". The same conditions decide what a submitted form accepts.

From 013.

### D6 — Design review applied in full

**Resolved at design review.** The review asked for two blocking changes and nine smaller ones, and
all eleven were cheap enough to apply to the plan rather than carry as watch items:

- The select draws its chosen options from one query for the chosen keys, never by walking the
  field's queryset, which would label the whole catalogue on every render.
- On a model form the picker is named through `Meta.field_classes`, so Django builds it from the
  model field and `required` and `limit_choices_to` follow the model.
- The restriction key is a digest of the restriction, so a page view does not write a new cache
  entry each time, and one class holds both directions of it.
- The DOI clause reuses the importers' `IdentifierNormalizer.normalize_doi` and drops out when
  nothing is left, so a bare prefix does not match every DOI.
- A non-integer submitted value redraws with an error, and a link outside the restriction opens
  showing its reference.

**ADR:** none — local to this feature's implementation, recorded in `plan.md`.

### D7 — Restriction through a cache key, replaced

**Replaced by D9.** The first build kept a restricted picker's query in Django's cache under a
signed key, so the shared search route could search only that restriction. Rebuilding on
django-tomselect removed it: the restriction now travels as django-tomselect's own filter
conditions, and no cache is used.

**ADR:** none — superseded before merge; D9's ADR records the design that shipped.

### D8 — The package's own picker script, removed

**Replaced by D9.** The first build carried its own script to wire Tom Select's remote loading,
and a fix to it from the browser check. Rebuilding on django-tomselect removed the script: that
package's own script loads the matches and shows the chosen references.

**ADR:** none — superseded before merge.

### D9 — The picker is a thin django-tomselect field

**Decided before merging, 2026-10-26, at the maintainer's direction.** The first build drew the
control with django-mvp-forms' plain Tom Select widget and wrote its own script, widget and
restriction mechanism around it. django-mvp-forms already supports django-tomselect, which ships an
autocomplete view, model choice fields that point at a view by URL name, filter and exclude
conditions, and its own script. So:

- `ReferenceField` and `ReferenceMultipleField` subclass django-tomselect's
  `TomSelectModelChoiceField` and `TomSelectModelMultipleChoiceField`. Their only addition is a
  default config naming the package's search view, so one declaration still works (SC-001).
- The search route is a subclass of django-tomselect's `AutocompleteModelView`, carrying the
  matching, ranking, bound, label and open access this spec settled (D1–D3).
- A restriction is django-tomselect's `filter_by` / `exclude_by` config (FR-012). django-tomselect
  validates a submission against its view's unfiltered queryset, so the fields also apply the
  config's constant conditions when they clean a value, and the form refuses a reference outside
  them (FR-013, SC-004).
- Names: "reference" is used in the front end's public names, because that is the word the pages
  and docs use for an item. `Item` stays the model's name.

**ADR:** docs/adr/0037-the-reference-picker-is-a-django-tomselect-field.md

## What was left out

From 013.

### D4 — No offer to add, and no demo form

**Decided at review, 2026-10-26.** The draft carried two further stories: offering the catalogue's
add page when a search finds nothing, and a form in the demo project using both pickers. Both
were taken out at the specification's review as not wanted for now. A search that finds nothing
says so and offers nothing further.

Leaving the demo out departs from the constitution's Article XII, which keeps the demo current
when integration patterns change. The picker is covered by the package's own tests and its
documentation instead, and adding it to the demo is a later change.

**ADR:** none — a scope decision for this feature, recorded here.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### The control and the search route

- **django-tomselect draws the control and loads the matches** (R1, R2, R4 and R6, and D6's widget items). D7 to D9 replaced the first build before merging. `ReferenceField` and `ReferenceMultipleField` in `literature/ui/picker.py` subclass django-tomselect's `TomSelectModelChoiceField` and `TomSelectModelMultipleChoiceField` through `ReferencePickerMixin`, whose `default_config` names the route `literature:item-autocomplete`, the value field `id`, the label field `label` and a minimum query length of 1. The package ships no widget, no script and no cache key for the picker, and Tom Select is not loaded from a CDN: the page renders the form's media (`{{ form.media }}`) and, to fit a daisyUI form, django-mvp-forms' `mvp_forms/tomselect.css` (`docs/ui/picker.md`).
- **The route is `literature:item-autocomplete` and answers in django-tomselect's shape** (R3: "A route named `literature:item-search` returning JSON … `{"results": [{"value": <pk>, "text": <label>}, …]}`, at most 20 entries"). `ReferenceAutocompleteView` in `literature/ui/views.py`, a subclass of django-tomselect's `AutocompleteModelView`, answers at `autocomplete/`. Each result carries `id` and `label` (`hook_prepare_results`, labelling a page's references with one bulk read), and the answer is paged: at most `SEARCH_LIMIT` (20) a page, with further pages loaded as the list is scrolled. A requested page size is held to 20 (`tests/test_ui/test_views.py::TestReferenceAutocompleteView::test_a_requested_page_size_cannot_exceed_the_search_limit`).
- **The text is cut to 200 characters, and a NUL character is refused** (not in the old specification). `ReferenceAutocompleteView.setup` cuts the text to `SEARCH_TEXT_LIMIT` (200), and `get` answers 400 with no results, before any query, for text holding a NUL character.

### What a search matches

- **The picker searches with the catalogue's own search** (intake: "The title, the citation key, a contributor's family name or organisational (literal) name, and the DOI"; FR-004; R3: "typing 'Smith 2021' into a picker should narrow, not widen"). D10 settled it. `ReferenceAutocompleteView.search` filters with `ItemFilterSet.base_filters["q"]`, `CatalogueSearchFilter` in `literature/ui/filters.py` over `SEARCH_FIELDS`, so a reference is offered when any word typed appears in its title, short title, original title or container title, its citation key, a contributor's family, given or literal name, or any of its identifiers. Each word is read as a DOI would be stored (`IdentifierNormalizer.normalize_doi`), so a resolver address or a `doi:` label still finds the bare DOI, and a word that is only such a prefix searches nothing. The ranking of a title or citation key that starts with the whole text stays in the view.

### The label

- **The first contributor is the first author by credited order, else the first credited** (R5: "The first contributor is the first `ItemName` by role then `order`, preferring `author`"). `item_label` in `literature/ui/picker.py` sorts the reference's credits by `order` alone, takes the first author, and when there is no author the first credit in that order, whatever its role.

### What a restriction is

- **A restriction is `filter_by` and `exclude_by`, never the field's queryset** (D6: "On a model form the picker is named through `Meta.field_classes`, so Django builds it from the model field and `required` and `limit_choices_to` follow the model"; R4: "The field's `queryset` is the restriction"). `required` still follows the model field. A `queryset=` passed to the field and a model field's `limit_choices_to` are not used: the search view decides what is offered, the config's conditions narrow it, and `ReferencePickerMixin.clean` refuses a submitted reference outside the constant conditions (`within_restriction`). A condition that takes its value from another form field narrows the search only; the form does not check it on submit (`docs/ui/picker.md`).

### Who may search

- **The open-read rule is cited as ADR 0022** (D1, intake Q6 and R3 cite ADR 0036 for "reading open"). `ReferenceAutocompleteView` sets `allow_anonymous` and `skip_authorization`, and its docstring cites [ADR 0022](../../docs/adr/0022-the-front-ends-pages-are-open.md), the decision that the front end's pages are open; [ADR 0036](../../docs/adr/0036-writing-asks-for-a-model-permission.md) puts writing behind model permissions (FS-006).

### What was left out

- **The demo still has no form using the picker** (D4). No form in `demo/` declares `ReferenceField` or `ReferenceMultipleField`; the departure from Article XII that D4 records stands.
