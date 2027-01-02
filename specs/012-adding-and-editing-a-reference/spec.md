# FS-012: Adding, editing and deleting a reference

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp)

An editor (someone holding the add, change or delete permission) enters a reference by hand, corrects one that is wrong and deletes one that does not belong, without a shell or the Django admin. Adding and editing are one page, the editor: the reference's type, title and citation key, its contributors in their roles and order, its dates, its identifiers, its abstract and keywords, and every other field, in six sections read top to bottom, saved together with one Save. The page asks for the type first and then offers the fields that type has, with every other field one step away; which fields lead is presentation only, so nothing stored is ever hidden or dropped by it. A contributor's name is completed from the spellings the catalogue holds and never linked to a stored record. An identifier is checked as it is typed and again when it is saved, and a mistyped check digit is named as such. While the editor types, the reference is cited in their citation style. Nothing is written unless the whole reference is accepted. Deleting asks first, on a page naming the reference, and never deletes a contributor. For a developer, the page posts the whole reference as one JSON value, and the same reading, checking and writing is available to their own code.

## User stories

### US-1 — An editor starts a new reference by choosing its type — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an editor holding the add permission on the catalogue, **When** they choose Add, **Then** the add page opens on a start screen that asks what kind of reference it is before anything else.
2. **Given** the start screen, **When** it is shown, **Then** it offers a tile for each common type (a journal article, a book, a chapter, a conference paper, a report, a thesis, a dataset, software and a web page), a select holding every other type grouped by kind of work, and a link to import a whole file instead.
3. **Given** a tile or a type from the select, **When** the editor chooses it, **Then** the form opens with that type chosen, one empty contributor row in the first role the type credits, and the title focused, and the page's address names the type.
4. **Given** the add page opened with `?type=` naming a type the package knows, **When** it is shown, **Then** the form opens directly with that type chosen and one empty contributor row in that type's first role. **Given** `?type=` naming anything else, **Then** the start screen is shown.
5. **Given** the form with a type chosen, **When** the editor presses Start over, **Then** they return to the start screen, after being asked first when anything was typed.

### US-2 — An editor enters a reference by hand and saves it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the form with a type, **When** the editor fills in what they know and saves, **Then** a reference is stored with exactly the values entered, and they arrive on its page with the message "Added to the catalogue.".
2. **Given** a form submitted with no type, **When** it is saved, **Then** nothing is stored and the type is named as needing a value.
3. **Given** a reference with only a type and a citation key, **When** it is saved, **Then** it is stored: contributors, dates, identifiers and every other field are optional, and its page shows none of them without error.
4. **Given** a citation key another stored reference already uses, **When** the form is saved, **Then** the reference is stored with that key unchanged, and nothing warns, refuses or alters it.
5. **Given** a contributor row or an identifier row left empty, **When** the form is saved, **Then** the row is left out rather than refused.
6. **Given** a value longer than its field can store, **When** the form is saved, **Then** nothing is stored and the field says what its limit is, and the field's box takes no more characters than the column holds.

### US-3 — An editor leaves the citation key to be made for them — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a key the editor has not typed, **When** they enter the first author and the issued date, **Then** the key follows them as the first author's family name (or an organisation's name) followed by the year, such as `Vaswani2017`, marked "automatic".
2. **Given** no contributor, **When** the key is made, **Then** it takes the first word of the title longer than three letters instead, followed by the year.
3. **Given** a key the editor types, **When** the reference is saved, **Then** that key is stored exactly as typed and no longer follows the author and year, until the editor chooses "make automatic".
4. **Given** a made key, **When** it would be longer than the citation key's column, **Then** the name part is cut short so the key fits with its year.

### US-4 — An editor is offered the fields a reference's type has, and can reach every other — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a chosen type, **When** the form is shown, **Then** the fields that type usually carries are laid out in "Where and when it appeared", the rest of the type's fields are under More details, and labels and placeholders follow the type (a journal article's container is its "Journal", a chapter's its "Book title").
2. **Given** More details, **When** it is folded, **Then** it shows a count of the fields filled in under it; **When** the editor turns on "Show fields other reference types use", **Then** every field of the reference is offered.
3. **Given** a stored reference holding a value in a field its type does not usually carry, **When** the form is shown, **Then** that field is shown with its value.
4. **Given** a change of type on a reference already holding values in fields the new type does not carry, **When** it is saved, **Then** those values are kept and stay visible.
5. **Given** any type, **When** the form is saved, **Then** every field remains storable: which fields are offered first never restricts what can be stored.
6. **Given** the page's wording, **When** it names the reference's type, **Then** it says "type", never "kind".

### US-5 — An editor corrects a reference that is wrong — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an editor holding the change permission on a reference's page, **When** they choose Edit, **Then** the form opens with that reference's current values and its stored type chosen.
2. **Given** a changed field, **When** the form is saved, **Then** the reference holds the new value, every other value is unchanged, and the editor arrives back on its page with the message "Saved.".
3. **Given** a reference saved with nothing changed, **When** its stored values are compared before and after, **Then** every value is identical, including text with leading or trailing whitespace and its contributors, identifiers and dates in value, role and order.
4. **Given** a reference holding content in `categories` or `custom`, **When** it is saved through the form, **Then** that content is unchanged; neither appears on the form.
5. **Given** the form, **When** the editor chooses Cancel, **Then** they return to the reference's page and nothing is saved.

### US-6 — An editor works on the whole reference on one page — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the add or edit form, **When** it is shown, **Then** it has six sections in this order, with no tabs: what it is, who made it, where and when it appeared, links and identifiers, abstract and keywords, and more details, the last folded.
2. **Given** a wide screen, **When** the form is shown, **Then** a rail beside it lists the sections with a tick on each one that has something in it, each leading to its section, and holds Save with a marker for unsaved changes, Cancel, and Delete where the editor may delete.
3. **Given** a form with one or more problems, **When** it is saved, **Then** nothing is stored, every problem is listed above the form with what it belongs to, each leads to its field (opening More details or a folded contributor list when that is where it is), and everything typed is still on the page.
4. **Given** unsaved changes, **When** the editor tries to leave the page, **Then** they are asked first; **given** none, **Then** they leave without being asked.
5. **Given** the form, **When** the editor presses Ctrl+S (Cmd+S on a Mac), **Then** the reference is saved as if Save had been pressed.
6. **Given** a browser without JavaScript, **When** the page is opened, **Then** it says that the page needs JavaScript to add or change a reference.

### US-7 — An editor sees how the reference will be cited as they type — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the form, **When** the editor types, **Then** a citation of the reference as it stands, in their chosen citation style, appears in a bar along the foot of the window, or in the rail where the view puts it there (on a phone, in a fold above the form).
2. **Given** a draft the server cannot draw yet, **When** the citation is asked for, **Then** the bar says to fill in a title and a name to see it.
3. **Given** the start screen, **When** it is shown, **Then** the citation bar is hidden until the form is.
4. **Given** the live citation, **When** it is drawn, **Then** nothing is saved by it.

### US-8 — An editor credits the people behind a reference, in their roles and order — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the form, **When** it is shown, **Then** the reference's contributors are one list in credited order, grouped by role, authors first and then editors, each row showing its role.
2. **Given** the contributors section, **When** it is shown, **Then** a button for each role the reference's type usually credits adds a row in that role at the end of that role's group, and "Other" adds a row whose role can be any of CSL JSON's 26 roles.
3. **Given** a row, **When** the editor moves it up or down, presses Alt and an arrow on its handle, or drags it on a wide screen, **Then** it moves within its role's group and never past it; **When** they change its role, **Then** it moves to the end of that role's group.
4. **Given** contributors reordered in one role, **When** the form is saved, **Then** the reference holds them in the new order, and every other role keeps its order.
5. **Given** a row, **When** the editor marks it an organisation, **Then** it takes one name exactly as it should be printed, and is stored by that name alone. **Given** a person, **Then** the family and given names are on the row, and the particles and suffix are set in the row's name details.
6. **Given** a row with no family name (or, for an organisation, no name), **When** the form is saved, **Then** nothing is stored and the row says it needs a name or should be removed.
7. **Given** a row the editor removes, **When** the form is saved, **Then** the reference no longer credits it, and the name record stays in the catalogue with its own page, even when nothing else credits it.
8. **Given** Enter pressed in a name box, **When** the row is the last, **Then** a new row in the same role is started; otherwise the next row's name box is focused.
9. **Given** more than twelve contributors, **When** the form is shown, **Then** the list folds after ten behind "Show all", and a row added or carrying a problem is always shown.

### US-9 — An editor adds another contributor in a role the reference already credits — **delivered**

Delivered in https://github.com/FAIR-DM/django-literature/pull/291

Issue: https://github.com/FAIR-DM/django-literature/issues/251

**Acceptance scenarios**

1. **Given** a reference crediting someone in a role its type does not usually credit, **When** the contributors section is shown, **Then** a button for that role is offered beside the type's own, and adds a row in that role.

### US-10 — An editor pastes an author list and gets a row for each name — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a list of names pasted into a family name box, one per line or separated by semicolons, "and", "&" or commas, **When** it is pasted, **Then** it becomes one row per name in the pasted order and the row's role, replacing the row pasted into, and the page says how many names were added.
2. **Given** "Paste a list of names", **When** the editor pastes into its dialog, **Then** the names are shown as they will be read before they are added, and an empty row does not stay above them.
3. **Given** one name written as "Family, Given" or "Given Family" pasted into an empty row, **When** it is pasted, **Then** it fills the family and given names, with a particle ("van", "de la") and a suffix ("Jr.") set apart, and a name such as a university, institute or consortium is read as an organisation.

### US-11 — An editor is offered spellings of names the catalogue holds, never its records — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** at least two characters typed into a family name box, **When** the editor pauses, **Then** up to ten spellings of stored names starting with that text are offered, "Family, Given" or an organisation's name, each once.
2. **Given** a spelling accepted, **When** it fills the row, **Then** it fills the family and given names with text only, and the reference is linked to no stored record.
3. **Given** a new row whose name matches a stored record exactly, **When** the form is saved, **Then** a name record of its own is created, and the stored record is unchanged and still credited on everything it was credited on.
4. **Given** the same name entered twice in one role, **When** the form is saved, **Then** it is stored as two records, and nothing warns.
5. **Given** a credited name corrected on this reference, **When** another reference also credits that name record, **Then** this row gets a name record of its own and the other reference is unchanged; **When** nothing else credits it, **Then** the record is corrected in place.
6. **Given** a row left as it was, **When** the form is saved, **Then** it keeps its name record, with every part the page does not offer.

### US-12 — An editor gives a reference its dates at the precision they have — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the form, **When** it is shown, **Then** the published date (`issued`) is offered in "Where and when it appeared" with the slots the type usually carries beside it (an event date for a conference paper, online first for a journal article), accessed is offered under the identifiers for a web page or post or once the reference has a URL, and the remaining slots are under More details.
2. **Given** a year alone, a year and month, or a full date, typed as `2019`, `2019-03`, `March 2019`, `4 Dec 2017` or `12/04/2017`, **When** it is read, **Then** it is stored at that precision, and a reference never gains a month or a day it was not given.
3. **Given** a readable date typed with a month, **When** it is shown, **Then** it is said back in words beside the field, such as "March 2019" for `2019-03`. **Given** an unreadable one, **Then** the field says how to write it, and the form cannot be saved until it is changed.
4. **Given** a date, **When** the editor adds an end date, **Then** the reference holds the span, each end at its own precision; **When** they remove the end date, **Then** it holds the start alone.
5. **Given** an end with no start, or an end before its start, **When** the form is saved, **Then** nothing is stored and the date says which.
6. **Given** a stored date in a slot the type does not lead with, **When** the form is shown, **Then** that slot is shown with its date.
7. **Given** a stored date that an import kept only as text, **When** the form is shown, **Then** the text is shown in place of the date; typing a date over it stores the date, and clearing the slot keeps the text.
8. **Given** a date cleared, **When** the form is saved, **Then** the reference holds no date in that slot, and every other slot is unchanged.
9. **Given** the accessed date, **When** the editor chooses "today", **Then** today's date is filled in.

### US-13 — An editor gives a reference its identifiers, and is told plainly when one is wrong — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the form, **When** it is shown, **Then** the reference's identifiers are rows of a type and a value, in the order DOI, URL, ISBN, ISSN, PMID, PMCID and then any other type.
2. **Given** the links and identifiers section, **When** it is shown, **Then** a button for each known type the reference does not hold yet adds a row of that type, and "Other" adds a row whose type the editor types.
3. **Given** a value of a known type, **When** it is typed, **Then** it is checked as it is typed with the message beside its row, and checked again when the form is saved.
4. **Given** an ISBN or ISSN of the right shape whose check digit does not match, **When** it is checked, **Then** the message says the check digit does not match, apart from the message for a value of the wrong shape.
5. **Given** a type the editor typed that matches a known type in other casing, such as `isbn`, **When** the form is saved, **Then** it is stored as the known type and checked as one.
6. **Given** a type the package does not know, such as arXiv, **When** the form is saved, **Then** the identifier is stored exactly as typed, unchecked.
7. **Given** a second identifier of a type the reference already holds, **When** the form is saved, **Then** nothing is stored and that row says the reference already has an identifier of that type.
8. **Given** a DOI pasted as a `doi.org` address or with `doi:`, **When** it leaves the box, **Then** it is trimmed to the bare DOI, and a valid DOI or URL row links to what it names.
9. **Given** an identifier removed, **When** the form is saved, **Then** the reference no longer holds it.
10. **Given** a stored identifier the server accepts, **When** the form is saved unchanged, **Then** the page's own check never blocks the save.

### US-14 — An editor enters keywords as tags — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the keywords box, **When** the editor types a keyword and presses Enter or a comma, **Then** it becomes a tag, and a keyword already present in other casing is not added twice.
2. **Given** an empty keywords box, **When** the editor presses Backspace, **Then** the last tag is removed.
3. **Given** tags, **When** the form is saved, **Then** they are stored as the one keyword string CSL JSON keeps, and a stored keyword string left alone is stored unchanged.

### US-15 — An editor arrives at the field a link on the reference page names — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an edit page opened with `#field-<name>`, `#date-<slot>` or `#identifier-<type>`, **When** it opens, **Then** the named field is opened (from More details if that is where it is), scrolled to and focused, and an identifier row of a known type the reference does not hold yet is added for it.
2. **Given** `#contributors-<role>`, **When** the page opens, **Then** a row is added in that role and its family name box is focused.
3. **Given** a fragment naming nothing the page holds, **When** the page opens, **Then** nothing is added.

### US-16 — An editor deletes a reference that does not belong — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an editor holding the delete permission on a reference's page or on its edit form, **When** they choose Delete, **Then** a confirmation page names the reference by its type, year, title and citation key, says how many contributor credits, dates and identifiers go with it and that the contributors themselves stay, and nothing has been removed yet.
2. **Given** the confirmation page, **When** the editor declines, **Then** the reference is untouched and they return to its page (or to a `?back` address on this site that the link carried).
3. **Given** the confirmation page, **When** the editor confirms, **Then** the reference and its contributor credits, dates and identifiers are removed, and they arrive at the catalogue with the message "Reference deleted.".
4. **Given** a deleted reference's contributors, **When** the deletion completes, **Then** every one of their name records still exists, and the page of one credited on nothing else renders, listing nothing.
5. **Given** the only reference in the catalogue deleted, **When** the deletion completes, **Then** the catalogue shows that it holds nothing yet.
6. **Given** a reference that does not exist, **When** its delete page is asked for, **Then** the answer is not found.
7. **Given** the catalogue, **When** the editor looks for a way to delete several references at once, **Then** there is none: one reference is deleted per confirmation.

### US-17 — A developer turns off the help text and moves the live citation — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `ItemCreateView` or `ItemUpdateView` with `show_help_text = False`, as a class attribute or an `as_view()` argument, **When** the page is shown, **Then** the line of help under each field is left out.
2. **Given** `preview_position = "rail"`, **When** the page is shown, **Then** the live citation sits in the rail beside the form instead of the bar along the foot of the window.
3. **Given** the subclass mounted at the `item-create` or `item-update` route name, **When** the catalogue and the reference page link to adding or editing, **Then** they reach it.

### US-18 — A developer saves a reference by posting it whole as one JSON value — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `{"state": {...}}` posted as `application/json` to the add or edit page, **When** every part is accepted, **Then** the reference, its contributors, its identifiers and its dates are written together and the answer is `{"ok": true, "pk": ..., "url": ..., "title": ...}`.
2. **Given** a state with problems, **When** it is posted, **Then** nothing is written and the answer is 400 with `{"ok": false, "errors": {...}}`, each problem keyed by the part it belongs to, such as `type`, `fields.title`, `contributors.2.family`, `identifiers.0.value` or `dates.issued.end`, every problem at once.
3. **Given** a part of the wrong shape (a number where text belongs, a list where an object belongs), text the database cannot store, or more than 500 contributors or 100 identifiers, **When** it is posted, **Then** it is reported as a problem at its path and never raises an error.
4. **Given** the same state in the form field `state` of an ordinary form post, **When** it is accepted, **Then** the answer redirects to the reference with the success message; **when** it has problems, **Then** the page is drawn again with them and everything posted.
5. **Given** a JSON post carrying `"quick": true`, **When** it is accepted, **Then** no success message is left for the next page.
6. **Given** a post that leaves a column out, **When** it is saved, **Then** that column is saved as empty: the state is the whole reference.

### US-19 — A developer reads, checks and writes a reference with the editor state in their own code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `EditorState.empty(type)`, `EditorState.from_item(item)` or `EditorState.from_value(posted)`, **When** it is called, **Then** it returns the state as the page holds it: the type, the citation key and whether it is made automatically, every column, the contributors, the identifiers and the dates by slot.
2. **Given** a state, **When** `EditorState.validate(state)` is called, **Then** it returns every problem keyed by its path, empty when the state can be saved, and writes nothing.
3. **Given** a state `validate` accepted, **When** `EditorState.save(state)` or `EditorState.save(state, item)` is called, **Then** it creates or updates the reference in one transaction and returns it; a part the model refuses writes nothing.
4. **Given** a CSL JSON record, **When** `EditorState.from_csl(record)` or `literature.ui.editor.csl_state(record)` is called, **Then** it returns a state with an automatic citation key and no row pointing at a stored name record, and stores nothing.

### US-20 — A developer replaces a piece of the editor — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project template at the path of one of the editor's components (`cotton/literature/editor_*.html`) or of `literature/ui/item_form.html`, earlier on the template search path, **When** the page is drawn, **Then** the project's template is used, taking the same part of the state.
2. **Given** `EditorConfig.build()`, **When** a project's own script needs to lay out a type, **Then** it gets plain data: the type groups, each field's label and help, the labels and placeholders each type reads its fields by, the fields each type leads with, the roles each type credits, the date slots, the identifier types and their patterns, the CSL JSON key of each field and the length each box takes.

## Behaviour

### The start screen

- `ItemCreateView` (`literature:item-create`, `add/`) opens with `mode` `"start"` and an empty state. `?type=` naming a value of `ItemType` opens it with `mode` `"edit"`, that type, and one blank contributor row in `FieldLabels.roles_for(type)[0]`. Any other `type` is ignored.
- The tiles are `COMMON_TYPES` (`literature/ui/fieldgroups.py`), each drawn by `<c-literature.editor-type-tile>` with its family's icon and colour (`literature/ui/kinds.py`, FS-007). The select lists every type grouped by kind of work (`EditorConfig.select_groups`). Choosing a type sets `?type=` in the address without reloading.
- Above the tiles, for a user holding `literature.add_item`, the start screen carries the find box, which finds a reference by its identifier and flags a result the catalogue already holds; that is FS-013's, using FS-003's check. Below them, "Import a whole file instead" links to `literature:item-import` (FS-014).

### The page

- `ItemUpdateView` (`literature:item-update`, `<int:pk>/update/`) opens the reference its address names, and answers not found for a reference that does not exist.
- One template, `literature/ui/item_form.html`, serves adding and editing, with the page script `literature/ui/static/literature/item-form.js` (the Alpine component `literatureEditor`). The page hands its script three JSON documents through `json_script`: the state (`literature-editor-state`), the problems the server found (`literature-editor-errors`) and the layout tables (`literature-editor-config`, `EditorConfig.build()`).
- The six sections are `<c-literature.editor-section>` blocks: *What it is* (type, citation key, title), *Who made it* (contributors), *Where and when it appeared* (the main dates and the fields the type leads with), *Links and identifiers* (identifiers, and the accessed date), *Abstract and keywords*, and *More details* (`<c-literature.editor-more>`, folded, with its count).
- The rail (`<c-literature.editor-rail>`) lists the sections with a tick on each that has something in it, and holds Save ("Add to catalogue" or "Save changes") with an unsaved marker, Cancel and Delete. On a phone a save bar (`<c-literature.editor-savebar>`) holds them, and "Delete this reference" sits under the form. Delete is drawn only when the view passes a `delete_url`, which `ItemUpdateView` does for a user holding `literature.delete_item`; `ItemCreateView` never does. Cancel goes to the catalogue when adding and to the reference when editing.
- Problems are listed by `<c-literature.editor-problems>` above the form, each named by what it belongs to (the field's label, "Contributor 3", the identifier's type, the date slot) and linked to its field; a problem with no field is listed by its message alone. Opening a problem opens whatever hides its field. A removed row is announced, and focus moves to the next row's remove button, else the previous one's, else the add buttons (`<c-literature.toasts>`).
- Leaving with unsaved changes asks first (`beforeunload`), and Ctrl+S or Cmd+S saves, both only while the form is shown. The page needs JavaScript; without it a notice says so.
- The page checks, before posting, that a type is chosen, that each identifier of a known type has its shape (and an ISBN's or ISSN's check digit), and that each date can be read. Everything else is the server's to check.

### Fields and the type

- The state holds every scalar column of `Item` except `id`, `type`, `citation_key`, `categories`, `custom`, `created` and `modified` (`EditorState.SCALAR_FIELDS`), on every page, whatever the type. Which are drawn is the script's choice: the type's leading fields (`PRIMARY`, else the type's groups' fields among the script's main fields) in *Where and when it appeared*; `title`, `abstract`, `keyword` and `annote` in their own places (`OWN_PLACE`); the rest of the type's groups (`TYPE_GROUPS`, `GROUPS`, always with `general` and `titles`) and any field holding a value under *More details*; every field when "Show fields other reference types use" is on.
- `GROUPS`, `GROUP_LABELS`, `TYPE_GROUPS` and `TYPE_DATE_SLOTS` are the package's own type-to-field mapping, covering all 45 types, each type's entry carrying a comment naming the criterion that decided it (ADR 0020). The mapping decides what is offered first, never what can be stored (ADR 0021). `FieldGroups.groups_for` and `FieldGroups.fields_for` read it.
- Labels, help and placeholders come from `FieldLabels` (`label`, `help_text`, `placeholder`, `TYPE_LABELS`, `TYPE_PLACEHOLDERS`). `show_help_text` on the view decides whether the help line is drawn.
- A save writes every column of the state, so a field the page did not draw is saved with the value it opened with. `categories`, `custom`, a name's citation-processor flags (`comma_suffix`, `static_ordering`, `parse_names`) and a date's season, circa flag and raw parts are not in the state, so no save writes them (ADR 0041). Text is kept exactly as typed (`EditorState.columns_form` turns off stripping), so a value with edge whitespace survives a save unchanged.

### The citation key

- While `citation_key_auto` is true, the key is made by `EditorState.make_key` on the server and by the script as the editor types: the family name (or organisation name) of the first author, else of the first contributor, else the first word of the title longer than three letters, else `ref`, with accents removed, non-alphanumerics dropped and an all-capitals word recapitalised, followed by the year of the issued date's start, and cut to fit `Item.citation_key`'s column. A post whose flag is true, or whose key is empty, has its key replaced by the made one.
- Typing in the key box sets `citation_key_auto` to false; "make automatic" sets it back. A key is stored as given, and two references may share one (ADR 0023). `EditorState.from_item` opens a stored reference with its key as the editor's own.

### Contributors

- A contributor row in the state holds `id` (the name record it stands for, or `None`), `role`, `org`, and `family`, `given`, `literal`, `non_dropping_particle`, `dropping_particle` and `suffix`. `EditorState.from_item` lists authors, then editors, then the other roles in the order `NameRole` lists them, each in its credited order.
- The role buttons are `FieldLabels.TYPE_ROLES` for the type, the first being the role a new add page starts with; "Other" adds a row in the `contributor` role with its role select focused. The role select offers the type's roles first and the rest under "Other roles". Rows stay grouped by role (`RoleGroups` in the script). Each row (`<c-literature.editor-contributor-row>`) holds its drag handle (wide screens), its place, role, name boxes, organisation toggle, name details (`<c-literature.editor-dialogs>`, the particles and the suffix), move up and down, and remove.
- `EditorState.contributor_errors` refuses a person with no family name, an organisation with no name, a role outside `NameRole`, a name part longer than its column, and more than `MAX_CONTRIBUTORS` (500) rows.
- `EditorState.save_contributors` replaces the reference's credits with the state's rows in order, numbering `order` from zero within each role. A row whose `id` names a record this reference credited, left unchanged, keeps that record. A changed row keeps and updates its record when no other reference credits it, and otherwise gets a new one. A row with no `id` always gets a new record (`EditorState.new_name`), as does a second row in one role naming a record already credited in it. An organisation is stored by `literal` alone, a person with `literal` empty (`EditorState.name_parts`). Removing a row never deletes a `Name`.
- Pasting splits names with the script's `NameParser`: a list is split on new lines, semicolons, "and" or "&", or commas (pairing "Doe, J., Roe, R." as two names). A name keeps a particle from its list (`van der`, `de la`, `von`, …) as the non-dropping particle and a suffix (`Jr.`, `III`) apart, and a name with a word such as university, institute, society, consortium or collaboration is an organisation.

### Name suggestions

- `ItemNameSuggestionsView` (`literature:item-name-suggestions`, `GET names/?q=`) answers `{"names": [...]}`: the distinct spellings of `Name` records whose family name or literal starts with the text, case-insensitively, as "Family, Given", the family name alone, or the literal, ordered, at most `LIMIT` (10), and none for fewer than `MIN_CHARACTERS` (2). The text is read up to 200 characters and taken literally. The answer never carries a record's id (ADR 0031, ADR 0041).
- The script asks after a pause of a quarter of a second, keeps only the latest answer, and offers the spellings through the family name box's suggestion list. Accepting "Family, Given" splits it into the two boxes.

### Dates

- The state's `dates` maps a `DateType` slot to `{"begin", "end", "text"}`; `text` is a stored date's literal, or its raw text when it has no start. A slot the state does not name is left alone by a save.
- Shown in *Where and when it appeared*: `issued` (labelled "Published") and the type's slots from `TYPE_DATE_SLOTS`, except `accessed`, plus any slot holding a date other than accessed, submitted and original-date. `accessed` is shown in *Links and identifiers* for `webpage`, `post` and `post-weblog`, when it holds a date, or once a URL row holds a value, with a "today" link. Every other slot is under More details. Slot labels are `DATE_LABELS`. Each date is `<c-literature.editor-date>`.
- The script's `DateReader` reads `YYYY`, `YYYY-MM`, `YYYY-MM-DD` (with `-`, `/` or `.`), `DD.MM.YYYY` or `DD/MM/YYYY`, and a month name or its abbreviation in the page's language or English with a year and optionally a day, and says a date with a month back in words in the page's language. The server reads the start and end with `PartialDate.fromisoformat` (`EditorState.parse_date`).
- `EditorState.date_errors` reports a start or end that cannot be read, an end with no start ("An end date needs a start date.") and an end before its start ("The end date is before the start date."), comparing the dates' starts.
- `EditorState.save_dates` updates a slot's `ItemDate` in place, so it keeps its key. A slot with neither start nor end loses its date: the row is deleted, or kept with its start and end emptied when it holds a literal, raw text or raw date parts. One date per slot is the model's limit (ADR 0004).

### Identifiers

- `EditorState.from_item` lists identifiers in `IDENTIFIER_ORDER` (DOI, URL, ISBN, ISSN, PMID, PMCID), any other type after them. The add buttons are the known types the state does not hold; choosing one already held focuses its row. Each row is `<c-literature.editor-identifier-row>`.
- `EditorState.identifier_kind` matches a typed type to a known one regardless of case. `EditorState.identifier_errors` ignores a row with no value, reports a value with no type, a second row of a type ("This reference already has a DOI identifier."), a type or value longer than its column, and a value `validate_identifier` refuses, with the validator's own message (FS-001); and refuses more than `MAX_IDENTIFIERS` (100) rows. A DOI is normalised with `normalize_doi` before it is checked and stored.
- The script's `IdentifierChecker` checks a value as it is typed: a DOI, PMID and PMCID against the server's own patterns (`IDENTIFIER_PATTERNS`), an ISBN's and ISSN's shape and check digit, a URL's scheme. It is never stricter than the server for a value the server accepts. A valid DOI or URL row links to the DOI's address or the URL.
- `EditorState.save_identifiers` replaces the reference's identifiers with the state's rows that hold a value.
- On the edit page, the section also carries the check against the reference's DOI (`<c-literature.refill-button>`, `<c-literature.refill-dialog>`), which is FS-013's.

### Keywords

- `<c-literature.editor-keywords>` draws `fields.keyword` as tags. The script splits it on commas and semicolons, adds a typed keyword on Enter or a comma unless it is already there in any case, removes the last on Backspace in an empty box, and writes the tags back joined by ", ". A keyword string the editor does not touch is posted, and stored, as it was.

### The live citation

- The script publishes the state as CSL JSON (`toCsl`) whenever it changes. The bar (`<c-literature.preview-bar draft>`, or `<c-literature.preview-card rail draft>` when `preview_position` is `"rail"`) asks `ItemCitationDraftView` (`literature:item-citation-draft`, `POST citation/`) for the citation in the reader's style, which formats `{"style": ..., "csl": {...}}` as a stored reference's citation is formatted and stores nothing. It answers 400 for a body that is not a JSON object, a style outside the seven or a record that is not an object, and refuses a post without a CSRF token. Formatting, the styles and the bar are FS-011's. It carries no copy buttons.

### Saving

- `EditorMixin.submit` reads a JSON post's `state` with `EditorState.from_value`, or the form field `state` with `EditorState.from_post` (text that is not JSON reads as an empty state). `from_value` keeps only what the state holds: anything else is dropped, a column the post leaves out is empty, and a part of the wrong shape or text holding a NUL character or a lone surrogate reads as empty and is reported under its path. `EditorState.validate` gathers every problem (`column_errors` from a `ModelForm` over `Item`'s columns, `contributor_errors`, `identifier_errors`, `date_errors`, and the malformed parts).
- `EditorState.save` writes the reference, then its contributors, identifiers and dates, in one `transaction.atomic()` block; a `ValidationError` there is answered as a problem keyed `""`, and nothing is written. Contributor and identifier rows get new keys on every save and the reference's modified time moves, even when nothing changed.
- A JSON post is answered `{"ok": true, "pk", "url", "title"}` or 400 `{"ok": false, "errors"}`; a body nested past what can be read is a bad request. A form post redirects to `Item.get_absolute_url()` or draws the page again with `posted_state` and `posted_errors`. The success message is "Added to the catalogue." when adding and "Saved." when editing, left out for a JSON post with `"quick": true` (the find box adding a result in place, FS-013). The script sends the state without its empty rows and names the server's problems by the rows as they are on the page.

### Deleting

- `ItemDeleteView` (`literature:item-delete`, `<int:pk>/delete/`) draws `literature/ui/item_confirm_delete.html`, which extends django-mvp's `delete_view.html` with a card naming the reference and a warning counting its credits, dates and identifiers. Declining returns to a `?back` address on this host, else to the reference. Confirming deletes the `Item`, which cascades to its `ItemName`, `ItemDate` and `ItemIdentifier` rows, never a `Name`, and redirects to the catalogue (`success_url = "list"`) with "Reference deleted.". Deletion works on one reference; nothing deletes several.
- The reference page draws Edit and Delete for a user holding the permission behind each (FS-009); the catalogue's Add is FS-008's.

### Who may use it

- Adding asks for `literature.add_item`, editing for `literature.change_item` and deleting for `literature.delete_item`; the name suggestions and the live citation take either the add or the change permission. A visitor who is not signed in is sent to sign in, and a signed-in user without the permission is refused (ADR 0036, FS-006).

### Translation

- Every sentence the script shows is drawn, translated, by `<c-literature.editor-text>` in the page and read by the script, which writes no wording of its own; labels come translated in `EditorConfig.build()`. Every string in the editor's Python and templates is translatable. `tests/test_ui/test_views.py::TestEditorPageTranslatedSentences` checks that every sentence the script asks for is on the page.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **The editor posts the whole reference as one value** (ADR 0041, superseding ADR 0032 and ADR 0034 and in part ADR 0031). One page, one Save, one list of problems; a stored value is kept by being in the value the page opened with, and nothing is written unless all of it is accepted.
- **One page of six sections, no tabs.** A problem is never on a part of the page the editor is not looking at, and the reference is one thing to the person entering it.
- **The type-to-field mapping is the package's own** (ADR 0020). CSL publishes none, and the nearest real one carries no licence. It is presentation only (ADR 0021), so a disputed entry is a form asking in an odd order, never a reference that cannot be recorded.
- **Changing the type discards nothing**, and a field holding a value is always shown.
- **Completion suggests a spelling, never a record** (ADR 0031). Nothing in CSL JSON tells two same-named people apart, so the page never asks the editor to decide it; where identity is ambiguous, the recoverable error is a duplicate.
- **A name record is never edited under another reference.** A changed row gets a record of its own when anything else credits the old one.
- **A citation key is stored as given**, and its uniqueness is the reader's concern (ADR 0023). The key is made from the first author and the year until the editor types one.
- **`categories`, `custom`, a name's processor flags and a date's season, circa flag and raw parts stay off the page**, so no save can change them.
- **An imported date kept only as text is shown and kept**, so it can be repaired rather than sitting unreachable in the record.
- **A mistyped check digit is named as one.** The ISBN and ISSN messages tell a wrong character from a wrong shape (the ISSN check digit has been verified since issue 118).
- **One reference per deletion**, behind a confirmation naming it.

## Out of scope

- Storing references, the identifier validators and their messages, and the model's own checks on dates and names: FS-001. Reading a CSL JSON record into a reference: FS-002. Finding what the catalogue already holds: FS-003.
- Who may read and write, and installing the web interface: FS-006. The reference card and the type colours and icons: FS-007. The catalogue and its Add action: FS-008. A reference's page, its Edit and Delete actions and its prompts to complete the record: FS-009. A contributor's page: FS-010. Formatting citations, the citation styles and the citation bar: FS-011. The find box on the add page and the check against a DOI on the edit page: FS-013. Importing a file through the web interface: FS-014. The reference picker: FS-015.
- The demo's walk through adding, editing and deleting, and through crediting, dating and identifying: FS-018. The documentation site: FS-017.
- Joining contributor records that name the same person (https://github.com/FAIR-DM/django-literature/issues/112). More than one identifier of a type, or one date per slot widened. Deleting several references at once. Detecting two people editing one reference at once.

## Code

- `literature/ui/editor.py` (`EditorState`: `SCALAR_FIELDS`, `NAME_TEXT`, `MAX_CONTRIBUTORS`, `MAX_IDENTIFIERS`, `empty`, `from_item`, `from_csl`, `blank_contributor`, `from_post`, `from_value`, `text`, `flag`, `mapping`, `rows`, `row_id`, `make_key`, `columns_form`, `validate`, `column_errors`, `contributor_errors`, `column_limit`, `length_problem`, `identifier_kind`, `identifier_errors`, `parse_date`, `date_errors`, `save`, `name_parts`, `new_name`, `save_contributors`, `save_identifiers`, `save_dates`; `EditorConfig`: `build`, `limits`, `select_groups`; `csl_state`)
- `literature/ui/views.py` (`EditorMixin`: `show_help_text`, `preview_position`, `editor_context`, `submit`; `ItemCreateView`, `ItemUpdateView`, `ItemDeleteView`, `ItemCitationDraftView`, `ItemNameSuggestionsView`, `AddOrChangePermissionMixin`, `CRUD_VIEWS`)
- `literature/ui/urls.py` (`item-create`, `item-update`, `item-delete`, `item-name-suggestions`, `item-citation-draft`)
- `literature/ui/fieldgroups.py` (`GROUPS`, `GROUP_LABELS`, `TYPE_GROUPS`, `TYPE_DATE_SLOTS`, `FieldGroups`, `TYPE_ROLES`, `LABELS`, `TYPE_LABELS`, `TYPE_PLACEHOLDERS`, `PRIMARY`, `OWN_PLACE`, `IDENTIFIER_ORDER`, `COMMON_TYPES`, `DATE_LABELS`, `FieldLabels`)
- `literature/ui/templates/literature/ui/item_form.html`, `item_confirm_delete.html`
- `literature/ui/templates/cotton/literature/`: `editor_section.html`, `editor_type_tile.html`, `editor_field.html`, `editor_contributor_row.html`, `editor_dialogs.html`, `editor_date.html`, `editor_identifier_row.html`, `editor_keywords.html`, `editor_more.html`, `editor_problems.html`, `editor_rail.html`, `editor_savebar.html`, `editor_text.html`, `toasts.html`
- `literature/ui/static/literature/item-form.js` (`literatureEditor`, `literatureEditorStatus`, `DateReader`, `NameParser`, `IdentifierChecker`, `RoleGroups`, `CitationKey`, exposed as `window.LiteratureEditor`)
- `literature/validators.py` (`IDENTIFIER_PATTERNS`, `normalize_doi`, `validate_identifier`: FS-001's, used here)
- Tests: `tests/test_ui/test_editor.py` (`TestEditorState…`, `TestEditorConfig`, and the browser tests `TestBrowser…`, marked `e2e`), `tests/test_ui/test_views.py` (`TestItemCreateView`, `TestItemUpdateView`, `TestCSLRoundTrip`, `TestItemDeleteView`, `TestItemNameSuggestionsView`, `TestItemCitationDraftView`, `TestEditorPageStartScreen`, `TestEditorPageEditPage`, `TestEditorPageSwitches`, `TestEditorPageDelete`, `TestEditorPageTranslatedSentences`), `tests/test_ui/test_fieldgroups.py`
- Docs: `docs/ui/add-and-edit-form.md`, `docs/reference/api/ui.md` (`literature.ui.editor`, the editor views), and `docs/adr/0020-the-item-type-field-mapping-is-ours.md`, `0021-type-scoping-is-presentation-never-storage.md`, `0023-citation-key-uniqueness-is-the-readers-concern.md`, `0031-completion-suggests-a-spelling-never-a-record.md`, `0032-a-related-row-is-kept-by-being-rendered.md`, `0034-a-date-slot-is-a-field-of-the-form.md`, `0041-the-editor-posts-the-whole-reference-as-one-value.md`
