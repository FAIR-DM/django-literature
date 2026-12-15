# Add and edit form

Adding a reference and correcting one are one page, the editor. It keeps the whole reference in
one value and posts it back as one value, so there is one place to look at it, one Save and one
list of what is wrong. The page needs JavaScript; the view also takes the same value as a plain
form post, which is what a test or a script sends. Why a reference's type decides which fields
are shown is explained [below](#why-the-page-shows-different-fields-for-each-type).

## The page

Six sections read from top to bottom, with no tabs:

| Section | What it holds |
|---|---|
| What it is | The type, the title and the citation key |
| Who made it | The contributors, in credited order, grouped by role |
| Where and when it appeared | The fields the type reads first, such as the journal, volume and pages for an article, and the dates |
| Links and identifiers | One row for each identifier |
| Abstract and keywords | The abstract and the keywords as tags |
| More details | Every other field, folded, with a count of the ones filled in |

Problems are listed above the form, each linking to its field, and everything typed stays where it
is. Leaving the page with unsaved changes asks first. On a wide screen a rail beside the form
lists the sections with a tick on each one that has something in it, and holds the Save button
with a marker for unsaved changes, then Cancel and Delete. Ctrl+S saves. The live citation sits in
a bar along the foot of the window, or in the rail when the view says so.

### Adding

Adding starts from tiles for the common types: a journal article, a book, a chapter, a conference
paper, a report, a thesis, a dataset, software and a web page. Choosing one opens the editor with
that type chosen and one empty contributor row. The same page opens directly with a type through
`?type=`, which takes any value of `literature.choices.ItemType`:

```python
from django.urls import reverse

reverse("literature:item-create") + "?type=book"
```

A `type` that is not a reference type is ignored and the tiles are shown.

### Finding a reference by its identifier

The start screen opens with a box above the tiles for anyone who may add a reference. Paste into
it what you have and press Find, or Enter for a single line:

- a DOI, bare (`10.1038/nature14539`) or as a `doi.org` address;
- an ISBN, with a correct check digit;
- a PubMed id, or an arXiv id or `arxiv.org` address;
- a web address, with or without `https://`;
- a BibTeX or RIS entry, one or several.

Put one on each line to find several at once. Each line is read from the line itself, so there is
nothing to choose first ([ADR 0042](../adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md)).

Under the box, four examples (a DOI, an ISBN, an arXiv id and a PubMed id) fill it and find it when
clicked. The newest line's result is listed first.

Each result is shown as a citation in your chosen style, with a badge for the type and a line
saying what the line was read as and where the record came from ("DOI 10.1093/gji/ggz376"), so a
wrong reading is visible before anything is stored. Nothing is stored by finding.

- **Add to catalogue** stores the result as it is, and the result then shows a link to the stored
  reference. A result the catalogue refuses, for instance an identifier of the wrong shape, opens
  in the editor with the problem against its field.
- **Add all** appears when more than one result was found and stores them one after another. It
  leaves out every result carrying a warning.
- **Check and edit first** opens the result in the editor, to correct it before saving. Nothing is
  stored until you save.
- **Not this one** (the cross at the end of a result) drops it from the list, and so does **Remove**
  on a line that found nothing.

A result gets a warning when the catalogue already holds a reference with the same DOI, ISBN or
PubMed id, or with exactly the same title. The warning links to each such reference. The result
can still be added, as "Add anyway".

A line that finds nothing gives one sentence saying why. The reasons are:

- That doesn't look like a DOI, ISBN, PubMed or arXiv id, a web address, or a BibTeX or RIS entry.
- No record for the identifier: "No DOI 10.1000/x is registered", "No book with ISBN ... was found",
  "No PubMed record ... was found" or "No arXiv paper ... was found".
- The service could not be reached or did not answer. The sentence names the service for a
  DOI ("The DOI service did not answer"), an ISBN (Open Library), a PubMed id (PubMed), an arXiv
  id (arXiv) and a web address ("The page did not answer"), each with "Try again in a moment."
  Any other line reads "The service could not be reached or did not answer."
- The page could not be opened.
- The page has no title to cite.
- The address points at a host this site will not contact.
- The entry could not be read.
- This site does not read that format.
- The lookup limit is reached; try again in a stated time.
- The record has no citation data.

Each person may look up a limited number of lines in a period (60 in an hour unless the project
sets `LOOKUP_LIMIT` and `LOOKUP_LIMIT_PERIOD`). A pasted BibTeX or RIS entry is read on the server
and never counted. An answer from a service is kept for a day, so finding the same DOI again, by
anyone, asks nobody; it still counts against the limit. A web address is fetched only from a
public address, and only after every address its host names has been checked
([ADR 0043](../adr/0043-lookups-contact-only-public-addresses-they-have-checked.md)). A page's
author tags give its first 100 authors and no more; a registry's record keeps all of its
authors. Like the rest
of the page, the box needs JavaScript. The settings are on the
[settings page](../reference/settings.md).

### Checking a reference against its DOI

On a stored reference's edit page, a "Check against the DOI" button appears beside the heading of the "Links and identifiers" section while
the form holds a valid DOI, and goes again if the DOI is edited into something that is not one. It
is not on the add page, and it is offered only to someone who may change references
(`literature.change_item`). To fill in what the registry knows:

1. Press **Check against the DOI**. The dialog asks the registry about the DOI the form holds as it
   stands, so unsaved changes count, and so does a DOI typed but not yet saved.
2. Read the list. Every difference between the form and the registry's record has a tick, the
   form's current value struck through beside the registry's, and sits under its heading: type and
   title, a group of fields, dates, identifiers or people. Differences are found in the reference
   type, in each field, in each date, in each identifier and in each role's list of contributors.
3. Tick the ones to take and press **Apply**. The dialog says how many were applied and closes.
4. Save the form as usual.

A difference where the form is empty starts ticked. A difference where the form holds another value
starts unticked, so the registry never overwrites what someone wrote unless they choose it.

A value the registry does not hold is never listed, so checking never offers to empty a field.
Applying puts only the ticked values into the form and marks it unsaved: nothing is stored until
you save. A contributor list taken for a role replaces that role's rows with the registry's, in the
registry's order, and leaves the other roles alone.

When the form already holds everything the registry holds, the dialog says everything matches and
offers no Apply.

A check can fail, and then the dialog says why and the form is left as it was. The reasons are
those of finding a reference by its DOI: the registry has no record of the DOI, the registry could
not be reached or did not answer, the record has no citation data or could not be read, or the
lookup limit is reached. A check is a lookup, so it counts against the same limit as a line found
on the add page, and the registry's answer is kept for a day in the same way.

### Fields follow the type

Labels and fields follow the reference's type: a journal article's container is its "Journal", a
chapter's its "Book title". "Show fields other reference types use" shows every field. A field
that already holds a value is shown whatever the type.

### Contributors

One list in credited order, grouped by role. Role buttons add a row for each role the type usually
credits (an editor and a translator for a book, a director and a producer for a film), and "Other"
reaches the rest of CSL JSON's 26 name roles. Each row has its controls inline: move up and down
(and drag, within a role, on a wide screen), organisation, name details for the particles and the
suffix, and remove. Pasting a whole author list into a row splits it into rows.

- **Required.** A row needs a family name, or an organisation name when it is an organisation.
  Roles are credited per role: moving a row changes its place among that role's rows only.
- **Completion.** Typing a family name asks the server for spellings that start with the text:
  at most ten, "Family, Given" or an organisation's name, once each. Accepting one fills in the
  text. Nothing identifies a stored record, so a row is always saved as a name record of its own.
  Correcting a credited name creates a new record when another reference credits the old one, and
  updates the record when nothing else does. See
  [Why a contributor is never linked to an existing record](#why-a-contributor-is-never-linked-to-an-existing-record).
- **Removing.** Removing a row removes the reference's credit only. The name record stays in the
  catalogue with its own page, even when it is credited on nothing.

### Dates

Each of CSL JSON's six date slots is typed and said back in plain words: "March 2019" for what
was typed as `2019-03`.

| Slot | CSL JSON slot |
|---|---|
| Submitted | `submitted` |
| Published | `issued` |
| Online first | `available-date` |
| Event date | `event-date` |
| First published | `original-date` |
| Accessed | `accessed` |

- **Precision.** A date is a year, then optionally a month, then optionally a day. A year alone
  stores a year-only date. A stored date is shown at the precision it was entered at.
- **End dates.** A date can take an end date, which can be removed again. The two ends can hold
  different precisions. An end date without a start, or one before its start, is refused with a
  message.
- **Which slots are shown.** Published is always shown. The slots typical for the type are shown
  beside it: Online first for a journal article, Accessed for a web page, Event date for a
  conference paper. A slot that already holds a value is always shown, and changing the type
  never drops a date.
- **Imported text.** A date imported as text that could not be read as a date shows that text in
  place of the date. Typing a date over it stores the date, and the text stays in the record
  either way.
- **Clearing.** Emptying a slot removes its date and touches no other slot. Text kept from an
  import stays.

### Identifiers

One row for each identifier: a type and a value.

- **Type.** The six known types are DOI, ISBN, ISSN, URL, PMID and PMCID. A known type typed in
  another case, `isbn` for `ISBN`, is the same type. Any other type, such as arXiv or Handle, can
  be typed in and is stored as typed.
- **Order.** Identifiers are listed, and the add buttons offered, in the order DOI, URL, ISBN,
  ISSN, PMID, PMCID (`IDENTIFIER_ORDER` in `literature.ui.fieldgroups`); any other type follows.
  Saving keeps that order.
- **One of each type.** A reference holds at most one identifier of each type. A second of a type
  it already holds is refused with a message on that row.
- **Checking.** A value of a known type is checked against that type's shape as it is typed and
  again when it is saved. A value of any other type is stored unchecked.

### Keywords and the citation key

Keywords are tags, stored as the one string CSL JSON keeps. The citation key is made from the
first author's family name and the year of the issued date, `Vaswani2017`, until someone types
their own. Another reference may hold the same key
([ADR 0023](../adr/0023-citation-key-uniqueness-is-the-readers-concern.md)).

## How the page saves

The page posts the reference as one JSON value, the state:

```json
{
  "type": "article-journal",
  "citation_key": "Vaswani2017",
  "citation_key_auto": true,
  "fields": {"title": "Attention is all you need", "container_title": "NeurIPS"},
  "contributors": [{"id": null, "role": "author", "org": false, "family": "Vaswani",
                    "given": "Ashish", "literal": "", "non_dropping_particle": "",
                    "dropping_particle": "", "suffix": ""}],
  "identifiers": [{"type": "DOI", "value": "10.5555/3295222.3295349"}],
  "dates": {"issued": {"begin": "2017-12", "end": "", "text": ""}}
}
```

`fields` holds every column of the reference besides the type and the key. A `contributors` row
with `org` true is an organisation and is stored by `literal` alone. `dates` is keyed by CSL JSON
slot, and a slot the value does not name keeps whatever it holds.

`citation_key_auto` says whether the key is made from the first author and the year. When it is
`true`, or when a post leaves it out, the key the post carries is replaced by the made one, so a
post that means to keep its own key sends `"citation_key_auto": false` with it. The page needs the
flag to keep a key someone typed and still follow the author and year while the key is automatic.

With its script the page posts `{"state": {...}}` as `application/json` to its own address. The
answer is `200` with `{"ok": true, "pk": ..., "url": ..., "title": ...}` and the reference is
saved, or `400` with `{"ok": false, "errors": {...}}`, each error keyed by the part it belongs to
(`type`, `citation_key`, `fields.title`, `contributors.2.family`, `identifiers.0.value`,
`dates.issued.end`) and nothing saved. A value of the wrong shape, a name part or identifier longer
than its column, and a post with more than 500 contributors or 100 identifiers are refused the same
way. The page's own form has no `state` field and does not work without its script. For a script
or a test that posts a form, the same value in the form field `state` is read too: a problem
draws the page again with the errors and everything typed, and a save redirects to the reference
with a message ("Saved." or "Added to the catalogue."), which the reference page shows.
A JSON post that also carries `"quick": true`, as the find box sends when it adds a result in place,
queues no message, since the person stays on the add page.

The reference, its contributors, its identifiers and its dates are written in one transaction, so
anything refused stores nothing. Adding needs the `literature.add_item` permission and editing
needs `literature.change_item`.

`literature.ui.editor.EditorState` does the reading, checking and writing, so a caller that is not
the page can use it:

```python
from literature.ui.editor import EditorState

state = EditorState.empty("book")
state["fields"]["title"] = "A title"
state["citation_key"] = "Doe2020"
state["contributors"] = [{**EditorState.blank_contributor(), "family": "Doe"}]

assert EditorState.validate(state) == {}   # {path: message}, empty when it can be saved
item = EditorState.save(state)             # the new Item; pass one to update it

EditorState.from_item(item)                # a stored reference as a state
EditorState.from_post(json_text)           # a posted value, read forgivingly
```

`EditorState.from_csl(record)` reads a CSL JSON record into a state without storing anything, for a
page that fills the editor from a record it found. `literature.ui.editor.csl_state` is the same
function under the name other code imports.

### What the view takes

`ItemCreateView` and `ItemUpdateView` take two settings, as class attributes or `as_view()`
arguments:

- `show_help_text`, `True` by default, draws the line of help under each field. Set it to `False`
  for a team that knows the fields well.
- `preview_position` is `"footer"` by default, the live citation in a bar along the foot of the
  window, or `"rail"` for the side column. The live citation shows what the server draws for
  what is typed so far, even an empty draft; "Fill in a title and a name to see it." appears only
  when the server cannot draw it. It carries no Copy buttons: those belong to the reference page.

```python
from literature.ui import views


class CompactItemCreateView(views.ItemCreateView):
    show_help_text = False
    preview_position = "rail"
```

Mount it in place of the packaged route, under the same name:

```python
path("add/", CompactItemCreateView.as_view(), name="item-create")
```

The editor's own words are in its templates, so they translate with the rest of the page. The page
reads these context keys, which a subclass can extend in `get_context_data()`: `editor_state`,
`editor_errors`, `editor_config`, `show_help_text`, `preview_position`, `item` (`None` when adding),
`mode` (`"start"` for the tiles, `"edit"`), `common_types`, `cancel_url`, `delete_url` (empty when the
person may not delete, and when adding), `styles`, `style`, `name_suggestions_url`, `preview_url`
and `page_title`.

### Replacing a piece

The page is the template `literature/ui/item_form.html` and a set of Cotton components under
`literature/ui/templates/cotton/literature/` whose names start `editor_`, each taking the part of
the value it draws. To change one, provide a template of the same name earlier on the template
search path, or give the view a `template_name` of your own. A script that needs another kind of
type layout reads `editor_config`, which `literature.ui.editor.EditorConfig.build()` returns as
plain data: the type groups, each field's label and help, the type-specific labels, the fields
each type leads with, the roles each type credits, the date slots, the identifier types and the
CSL JSON key each field is sent under.

### Name suggestions and the live citation

Two routes serve the page, both asking for the add or the change permission:

- `literature:item-name-suggestions`, `GET names/?q=<text>`, answers `{"names": [...]}` as
  described above. Text that matches nothing, or fewer than two characters, answers an empty list.
- `literature:item-citation-draft`, `POST citation/`, takes `{"style": "<one of the seven>",
  "csl": {...CSL JSON...}}` and answers what `GET <pk>/citation/` answers for a stored reference,
  formatted in the active language. It saves nothing. A style outside the seven, or a `csl` that is
  not an object, answers 400, and a request without a CSRF token is refused.

## Why the page shows different fields for each type

The page scopes a reference to the fields its type typically carries: choosing "Journal Article"
shows a different set of fields than choosing "Map". This section covers where that mapping comes
from, what it does and does not decide, and how to raise a disagreement with it.

### It is presentation only, never storage

Nothing about which fields a reference *can* hold depends on this mapping. Every scalar field of
`Item` is in the state on every page, always, and every value already stored survives a save
regardless of which fields the current type's groups happen to show. The mapping only decides
which fields are visible without asking. A field a reference's type does not usually carry is one
click away behind "Show fields other reference types use", and any field already holding a value
is shown automatically even if the current type would not otherwise offer it.

### CSL JSON has no such mapping

The [CSL JSON 1.0.2 specification](https://github.com/citation-style-language/schema) validates
every field against every type. There is no rule anywhere in its schema that ties a variable to a
particular item type. The specification text itself (Appendix III, item types, and Appendix IV,
variables) names a type for only a handful of variables, and no published source (from the
specification's own maintainers to any citation-management tool surveyed while this mapping was
built) offers a complete, reusable type-to-field table under a license this project can draw on.

This mapping is `literature.ui`'s own artefact, authored rather than derived, and every entry in
`literature/ui/fieldgroups.py` carries a one-line comment naming the reasoning that put it there.

### How a group is assigned to a type

Core and General are shown for every reference. Every other group is shown only for the types it is
assigned to, and the assignment follows a fixed set of criteria: evidence from the CSL
specification text first, then a small number of narrower rules for cases the specification does
not name directly. The full per-type assignment, with the criterion behind each one recorded beside
it, lives in `literature.ui.fieldgroups`.

[Zotero's](https://www.zotero.org/) own item-type schema was used only as a plausibility check on
the *size* of each type's resulting set, never as a source: it carries no published license, and
nothing in this mapping is copied from it.

### Disagreeing with an entry

If a type's group assignment looks wrong, the comment beside that type in
`literature.ui.fieldgroups` names the reasoning it followed. An issue naming the type and the part
of that reasoning that does not hold is a more useful starting point than the mapping's conclusion
on its own, since it is the reasoning a change would have to revisit.

### Attribution

The CSL specification text cited above is licensed
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) by the Citation Style Language
project.

## Why a contributor is never linked to an existing record

A contributor is stored as a name record, credited on a reference in a role. Entering a
contributor on this page never links to a record the catalogue already holds. How names and roles
are modelled is recorded in [ADR 0003](../adr/0003-names-are-role-neutral-and-shared.md).

### Completion is a spelling aid, not a link

As you type a family name, the page asks for names the catalogue already holds. Accepting one
fills in the text exactly as typing it would. Nothing about the reference is linked to the record
the suggestion came from: the answer carries spellings and never a record's identifier, and what
gets stored is a new record carrying that text. The same holds when a credited name is corrected.
No other reference's contributor list changes because of an edit on this one.

A stored name carries no identifier of its own, so nothing in it can tell two people who share a
spelling apart. A control that appeared to join two entries into one would be asserting something
the catalogue has no way to know. Where identity is ambiguous, a second record is the recoverable
choice: it can be joined later, once someone looks at the evidence and decides. Linking to the
wrong person's record cannot be undone the same way. The decision is recorded in
[ADR 0031](../adr/0031-completion-suggests-a-spelling-never-a-record.md), and
[ADR 0041](../adr/0041-the-editor-posts-the-whole-reference-as-one-value.md) records how the page
asks for the spellings.

### Duplicates accumulate, and that is expected

Because entering a contributor never reuses a stored record, crediting the same person on many
references leaves many records behind: one per reference, not one per person. Importing a file
already does the same. Entering references by hand adds no new kind of problem. The same
accumulation happens one row at a time instead of one file at a time.

Joining records that turn out to name the same person is tracked as
[issue 112](https://github.com/FAIR-DM/django-literature/issues/112). The page does not do it.
