# `literature.ui`

The views a project routes to, and the search and filter definition behind them.

## `literature.ui.filters`

One module declares what the catalogue is searchable and filterable by, so both the
table and the card presentation narrow to the same set of references.

- `SEARCH_FIELDS` — the ORM paths a search matches: citation key, the three title
  fields, container title, every credited contributor's family, given and literal
  name, and every identifier's value. `ItemFilterSet.q` searches them with
  `CatalogueSearchFilter`, django-mvp's `SearchFilter` reading each word as a DOI would be
  stored. The catalogue and the reference picker's autocomplete view share it.
- `ItemFilterSet` — the search and the filters above every list of references: item type and
  language as tick lists of the values the page holds, each with how many, and the issued year as
  one From and To range (`year_from`, `year_to`). It lists every filter explicitly and pins
  `Meta.fields` to an empty list, so nothing is generated over fields the catalogue does not filter
  on. The filter form carries the layout that draws the toolbar: a joined search box and button,
  then a dropdown for each filter. A contributor is found through the search, which matches every
  credited name. The choices are counted over the queryset the filter set is given, so a
  contributor's page offers only the types that contributor is credited on.
- `ItemTableFilterSet` — `ItemFilterSet` plus a hidden `sort` field that carries the
  table's column order through the filter form, so applying a filter keeps the sort.
- `TickListFilter` — one or several stored values, any of which may match. Its field,
  `TickListField`, accepts any value, so an old address carrying a value the page holds none of
  narrows to nothing rather than being ignored. Its widget, `TickListWidget`, accepts either one
  stored value or several.
- `YearFilter` — one end of the year range. Its field is an integer from 1 to 9999, so a value that
  is not a year is ignored.
- `counted` and `language_name` — the tick lists' choices: the values a page holds with how many
  of each, and a language's name from its code.
- `annotate_issued` — annotates a queryset with `issued`, taken from the issued date
  slot. The year filter narrows on it and the table sorts on it.

To change what a project's catalogue filters on, subclass `ItemFilterSet` and
`ItemTableFilterSet` (or only the one whose view the project uses) and set the
subclass as the view's `filterset_class`.

Two decisions behind this module are recorded as ADRs: why the searched fields carry
no database index ([ADR 0024](../../adr/0024-the-catalogue-search-adds-no-index.md)),
and why the search and filter definition lives in exactly one place
([ADR 0025](../../adr/0025-one-definition-of-what-the-catalogue-narrows-by.md)).

```{eval-rst}
.. automodule:: literature.ui.filters
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.scopes` and `literature.ui.venues`

What a page about one contributor, journal or publisher says about its references, and the journal
and publisher pages themselves. Journals and publishers have no model: a journal is the "published
in" text of an article type, a publisher is the publisher text, both matched as stored ignoring case.

- `JOURNAL` and `PUBLISHER` — the two `VenueKind`s, each naming the stored text, its pages and its
  URL names (`literature:journal-index`, `literature:journal-detail`, `literature:publisher-index`,
  `literature:publisher-detail`).
- `VenueKind.q`, `VenueKind.url`, `VenueKind.venues_in` — the filter for the references a venue holds, the address of its page, and the venues a scope appeared in
  (`/journals/view/?name=...`).
- `name_text` and `spelling_q` (in `literature.ui.contributors`) write a name in reading order and
  find the records spelled exactly like it.
- `scope_summary`, `people_in`, `facet_url` — the counts a heading and a sidebar show,
  and the address of the JSON a sidebar picker searches (`literature:facets`).
- `VenueIndexView`, `VenueDetailView`, `FacetsView` — the index page, the page of one venue, and
  the picker's JSON.

```{eval-rst}
.. automodule:: literature.ui.scopes
   :members:
   :show-inheritance:
```

## `literature.ui.picker`

The reference picker for a project's own forms. `ReferenceField` chooses one reference and
`ReferenceMultipleField` chooses several. Both are django-tomselect model fields whose default
configuration points at the catalogue's autocomplete route, `literature:item-autocomplete`. A `config` passed to
either is merged over that default. Both inherit that default and the restriction check from
`ReferencePickerMixin`, which is not used on its own. They also refuse a chosen reference outside the configuration's
constant `filter_by` and `exclude_by` conditions. `item_label` names a reference the same way in the
control and in the search results: its title or citation key, its year and its first contributor.
How to use them is in
[The reference picker](../../ui/picker.md).

```{eval-rst}
.. automodule:: literature.ui.picker
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.citations`

`CitationFormatter` formats one reference, given as CSL JSON, in one of the seven bundled
citation styles listed in `STYLES`: APA, Chicago, Harvard, MLA, IEEE, Vancouver and Nature.
`format(csl, style, language=None)` returns a `Citation` holding the entry and the in-text
form, each as HTML and as plain text, or `None` when the style cannot draw the reference. A
style outside the seven raises `ValueError`. `locale_for(language_code)` picks the CSL locale
for the active language: the match is exact and ignores case, a bare code takes the main
dialect (`de` is de-DE, `en` is en-US), and a language with no shipped locale gives en-US.
`NUMBERED` names the three styles whose entries are numbered; a formatted entry carries no
number.

A reference's text is made inert before it is formatted (`make_inert`, with `drop_blanks` and
`restore` around it) and the output is refused unless `is_safe` finds only the tags a style
writes, so the HTML is safe to mark safe in a template. `plain` turns that HTML into text.

The formatter parses each style for itself and installs four elements of its own for that parse
(`StyleDate`, `StyleName`, `StyleSubstitute` and `StyleText`); the installed citeproc-py and the
style files are not changed. They apply five rules of the CSL specification that citeproc-py
leaves out, to every style and reference. A reference with no author does not repeat its title
in the slot the style gave it. A name carrying `initialize="false"` is written in full, and an
initial in it takes the style's `initialize-with`. A literal date such as "in press" is drawn
only by a date part for the year. A date range is drawn in the order of the locale's date
parts, so a conference held on 4 to 9 December 2017 reads "December 4–9, 2017" in Chicago.

Title case follows the Title Case Conversion rules of CSL 1.0.2 for English items, which are
those whose `language` is absent or begins with `en`, in a style whose `default-locale` is unset
or English (`TitleCase`). A stop word of the specification's list stays lowercase unless it is the
first or last word, follows a colon or follows a hyphen or dash standing alone, and each part of a
hyphenated word is capitalised, so "Thermal conductivity of rocks under in-situ conditions" reads
"Thermal Conductivity of Rocks under In-Situ Conditions". The list is `stop-words.json` beside the
style files, found at `STOP_WORDS_PATH`. Its entries may be several words ("according to"), a word
written with a full stop ("v.") or hyphens ("vis-à-vis"), which stay lowercase as written, or an
elided article (`d'`, so "d'inverno" stays lowercase). An item in another language, and a string
written wholly in capitals, are left as written.

The style files and their licence (CC BY-SA 3.0) are described in
`literature/ui/static/literature/styles/README.md`.

```{eval-rst}
.. automodule:: literature.ui.citations
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.exports`

`ItemExport` writes one reference, given as CSL JSON, as one of three downloads, called export
kinds: `bibtex`, `ris` and `csl-json`. `ItemExport.kinds()` returns the three identifiers, and
`ItemExport(kind)` refuses any other with `ValueError`. An instance holds the kind's
`extension` (`.bib`, `.ris`, `.json`) and `content_type`, `write(csl)` returns the file's
text, and `file_name(citation_key)` returns the reference's citation key made safe for a file
name with the extension added. A key with nothing usable left in it gives `reference`.

Each writer is the reverse of the matching import, so a file written here is read back by
`BibTeXFormat`, `RISFormat` or `from_csl_json` with the entry accepted, keeping its title, its
contributors in credited order and its year. The CSL JSON text is a list of the one item, and
an identifier type the package has no field for stays under `custom`. `BIBTEX_TYPES` and
`RIS_TYPES` list the CSL types each writer gives a type of its own; every other type is written
as a generic document. BibTeX holds author and editor, and RIS also a translator on the
reference types the reader gives one a tag, so other roles are not written to those two.

Each kind is an `ExportKind` of writer, extension and content type, and the writers are
plain functions that `ItemExport` calls: `write_bibtex`, `write_ris` and `write_csl_json`. The
BibTeX writer spells each character the reader would misread (`escape_bibtex`), makes the
citation key a valid cite key (`bibtex_key`), puts the capitalised words of a title and of a
book title in braces so a reference manager keeps them (`protect_capitals`; the first word and
the first after a colon stay as written), writes each name and name list in credited order
(`bibtex_name`, `bibtex_names`), picks the field a container title goes in
(`bibtex_container_field`) and writes the year, month, full date and access date
(`bibtex_dates`). The RIS writer puts each value on one line (`ris_value`), writes names
(`ris_name`) and dates (`ris_date`, as `2017/12/4/`, `1998/4//` or `2017///`), and lists a record's tag and value pairs (`ris_lines`).
Both read a date's numbers with `date_parts`.

```{eval-rst}
.. automodule:: literature.ui.exports
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.preferences`

`CitationPreferences` registers the `citation` preference group on the project's user model
with one choice, `style`, from the seven identifiers in `STYLES`; APA is the default. It is
stored with the rest of the person's preferences, so it also appears on django-mvp's
preferences page. `CitationPreferences.style_for(user)` returns the stored style, or `apa` for
anyone who is signed out, has nothing stored, or has a stored value outside the seven. The user
model needs a `preferences` field (`mvp.models.PreferencesMixin`) and `object_preferences`
must be in `INSTALLED_APPS`, as [Installation](../../ui/installation.md) describes.

```{eval-rst}
.. automodule:: literature.ui.preferences
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.views`

`ItemCitationView` answers `GET <pk>/citation/?style=<identifier>`, route name
`literature:item-citation`, with JSON holding `style`, `html`, `text`, `in_text`,
`in_text_html` and `drawn`. `drawn` is false, and the text empty, when the style cannot draw
the reference. Anyone who can read the reference page can read it. A style outside the seven
answers 400 and a missing reference 404. It formats in the active language.

`ItemExportView` answers `GET <pk>/export/<kind>/`, route name `literature:item-export`, with
the reference as a file download. `kind` is one of the identifiers `ItemExport.kinds()` returns:
`bibtex`, `ris` and `csl-json`. The response is an attachment named by
`ItemExport(kind).file_name(citation_key)`, carries that kind's content type, and holds the
text `ItemExport(kind).write(csl)` returns for the reference's CSL JSON. Anyone who can read the
reference page can read it. A kind outside the three answers 404, and so does a missing
reference. `ItemDetailView`'s sidebar links the three as plain links, in that order, and the
`literature/citation.js` script announces each click through the page's toast list using the
link's `data-downloaded` text.

`CitationStyleView` answers `POST citation-style/`, route name `literature:citation-style`,
with a `style` field. For a signed-in person it stores the style as their preference; for
anyone else it stores nothing. Either way it answers 204. A style outside the seven answers
400, and a request without a CSRF token is refused. `ItemDetailView` puts the reader's style
in its context as `style`, with the list of choices as `styles`.

`ItemCreateView` and `ItemUpdateView` serve the editor, one page for adding a reference and for
correcting one, as described in [Add and edit form](../../ui/add-and-edit-form.md). They share
`EditorMixin`, which holds the two settings a project changes, `show_help_text` and
`preview_position`, the context the page reads, and `submit()`, which reads the posted value,
checks it with `EditorState` and saves it. A post of `application/json` is answered with JSON; a
post of the form field `state`, which is for scripts and tests since the page's own form has no
such field, redirects to the saved reference, or draws the page again with the problems. `ItemCreateView` starts from the type tiles, or from the type in `?type=`. Both need
the permission [below](#permissions).

`ItemCitationDraftView` answers `POST citation/`, route name `literature:item-citation-draft`,
with the JSON `ItemCitationView` answers for a stored reference, for a reference that is not saved
yet: the body is `{"style": ..., "csl": {...}}`. It saves nothing, and a style outside the seven or
a `csl` that is not an object answers 400. `ItemCitationView` and `ItemCitationDraftView` share
`CitationAnswerView.answer()`, which builds the answer, so the two cannot drift apart.

`LookupSplitView` answers `POST lookup/split/`, route name `literature:item-lookup-split`, and
`LookupView` answers `POST lookup/`, route name `literature:item-lookup`. Both read the JSON body
`{"text": "..."}` through `LookupTextView`, answer 400 for a body that is not that, and need the add
permission. The first splits a paste into the lines to look up, fetching nothing, and answers
`{"items": [{"text", "kind", "label", "typed"}]}`, with an empty `kind` for a line that is nothing to
look up. `text` is what the line was read as and `typed` the line as it was written.
The second looks one item up and answers `{"results": [...]}`, one result for each record the item
gave. A record found is `{"ok": true, "source", "type", "type_label", "citation_html",
"citation_text", "drawn", "state", "duplicates": [{"title", "url", "year"}]}`: `state` is what the editor
holds for the record, the citation is drawn in the user's stored style, and `duplicates` are the
stored references that match on DOI, ISBN, PubMed id or title, each with the year it was issued
(`null` when it has none). An identifier the catalogue refuses
stays in `state["identifiers"]` as a row, so adding the result reports it against its field. A line
that found nothing, or a record that cannot be read, is `{"ok": false, "reason", "message"}`. Every
string is text, except `citation_html`, which is escaped markup. Nothing is stored.

`ItemNameSuggestionsView` answers `GET names/?q=<text>`, route name
`literature:item-name-suggestions`, with `{"names": [...]}`: up to `ItemNameSuggestionsView.LIMIT`
spellings, "Family, Given" or an organisation's name, of the stored names whose family name or name
starts with the text, ignoring case, each spelling once and in order. An answer is spelling only and
never carries a record's identifier ([ADR 0031](../../adr/0031-completion-suggests-a-spelling-never-a-record.md)).
Fewer than `ItemNameSuggestionsView.MIN_CHARACTERS` characters answer an empty list.

`ItemCitationDraftView` and `ItemNameSuggestionsView` use `AddOrChangePermissionMixin`, which admits
anyone holding the add or the change permission.

`ItemTableView` serves the catalogue as a table and `ItemListView` serves it as cards.
Either can back the catalogue route, chosen through the
[`CATALOGUE_VIEW` setting](../settings.md) — see [ADR 0033](../../adr/0033-the-catalogue-view-is-chosen-by-a-setting.md)
for why the choice is made this way rather than by routing.

`ReferenceAutocompleteView` is a django-tomselect `AutocompleteModelView` that answers the
reference picker's searches as JSON, at most `SEARCH_LIMIT` references at a time, each with its `id`
and `label`, under the route name `literature:item-autocomplete`. It is open to everyone, like the
catalogue list. Text containing a NUL character answers 400. No text answers the first page of
the catalogue by title.

`CatalogueListMixin` carries the card configuration the catalogue's cards and the
contributor, journal and publisher pages share — the model, the card template, the page
title and the prefetching a row needs. Each page chooses its own filter set.

`ItemTableView` draws the search box and every filter in its toolbar, and leaves out a
choice filter the catalogue holds nothing for, such as Language when no reference
records one. Its template, `literature/ui/item_table_page.html`, fills the toolbar with the filter form
and, after it, the Import button. `ItemListView`'s template draws the same filter toolbar and
no Import button.

`ItemImportView` serves the import page, reached from the Import action on the table
catalogue. It renders the format choice and file control on a `GET`. On a
valid `POST` it stages the uploaded file and redirects to the preview. Where the editor
chose Import without a preview it instead runs the chosen format immediately and
renders the report in that same response, which is the only path that still does.

`ItemImportPreviewView` serves the preview at an address of its own. It holds no result:
every `GET` reads the staged file back and runs the format over it again with
`dry_run=True`, so reloading the address reports the same outcomes and writes nothing
either time. It carries no import form. Each row carries its outcome, which the four
count buttons narrow the list by in the browser; the counts come straight off the report, so
they describe the whole file and never follow the narrowing. Reaching the address
with nothing staged sets `nothing_staged` in the context and renders a notice rather than
raising.

`ItemImportRestartView` discards the staged file, clears what the session held about it,
and redirects to an empty import form. It answers `POST` only.

`ItemImportConfirmView` carries out the import a preview described, then redirects to the
catalogue with a message stating the counts. It renders no template of its own and there
is no success page: the per-entry detail was on the preview, and the message here
confirms what that preview said would happen. It takes no file and no token from the
page, both coming from the reader's own session, so a request can only confirm a file
that same session staged. A confirmation naming a preview the session has since replaced,
or one whose file is gone, returns to the catalogue with a message saying there was
nothing to confirm and imports nothing. A `GET` has nothing to show without a prior
preview and redirects back to the import page.

The routes these views are reachable at, all within the `literature` namespace:

- `literature:item-import` — the format choice and file control.
- `literature:item-import-preview` — the preview page.
- `literature:item-import-restart` — discard the staged file and start again.
- `literature:item-import-confirm` — carry out the previewed import.

See [Importing a bibliography file](../../ui/import-pages.md) for what a
reader sees.

### Permissions

Every view that changes the catalogue uses Django's `PermissionRequiredMixin`, with
`permission_required` set to one of three module constants
([ADR 0036](../../adr/0036-writing-asks-for-a-model-permission.md)):

| Views | Constant | Permission |
|---|---|---|
| `ItemCreateView`, and the four import views | `ADD_PERMISSION` | `literature.add_item` |
| `ItemUpdateView` | `CHANGE_PERMISSION` | `literature.change_item` |
| `ItemCitationDraftView`, `ItemNameSuggestionsView` | `ADD_PERMISSION` or `CHANGE_PERMISSION` | `literature.add_item` or `literature.change_item` |
| `LookupSplitView`, `LookupView` | `ADD_PERMISSION` | `literature.add_item` |
| `ItemDeleteView` | `DELETE_PERMISSION` | `literature.delete_item` |

The list, detail and contributor views check nothing. Their Add, Import, Edit and Delete
actions are drawn through `HasPermission`, a callable `show_<action>_action` flag that
django-mvp calls with the request user, so a user sees only the actions their
permissions open. To apply a different rule, subclass the view and set
`permission_required`, or override `has_permission()`:

```python
from literature.ui.views import ItemDeleteView


class StaffOnlyDeleteView(ItemDeleteView):
    def has_permission(self):
        return self.request.user.is_staff
```

```{eval-rst}
.. automodule:: literature.ui.views
   :members:
   :undoc-members: False
   :show-inheritance:
```


## `literature.ui.reference_page`, `literature.ui.dates` and `literature.ui.links`

The reference page, `ItemDetailView`, puts one `ReferencePage` in its context as `reference`.
It works out what the page draws from the stored reference, reading what the view already
loaded through `ReferencePage.with_credits`: each credit with its name joined in, the dates and
the identifiers.

- `credits` is a `Credits`: `shown` the first eight authors, `hidden_count` how many more there
  are, `authors` all of them, and `others` one group per other role, editors first, each
  headed the way a title page says it ("Edited by", "Translated by"; see
  `ContributorGroups.TITLE_LABELS`, which a host project may override).
- `venue` says where it appeared as segments in the order a citation reads, each with a `kind`,
  its `text` and the `url` of the journal or publisher page where there is one.
- `identifiers` lists the identifiers DOI first, each with the `href` it leads to or `None`.
  `open_link` is the one "Read online" opens: the DOI, else a web address, else the first that
  links. A value is linked only when it is an `http` or `https` address, or a DOI, PubMed id,
  PubMed Central id or ISBN, which are linked through their resolvers; a value such as
  `javascript:` is shown as text and never followed.
- `timeline` lists the dates in the order a work happens, each said by `PlainDate`;
  `shows_timeline` is true only when there is more than one date to line up.
- `detail_sections` is the rest of the record under the headings of `DETAIL_SECTIONS`
  (Publication, Other titles, Original publication, Archive and holding, Legal and Physical),
  leaving out every section with nothing in it. A value of `None`, an empty string or `False`
  is not held.
- `completion` lists what a reference of its type usually holds and this one lacks, each with the
  `anchor` of the editor control that adds it, and `by_same_authors` and `in_same_journal` list
  related references. `by_same_authors` matches the first sixty authors (`RELATED_AUTHORS`),
  which keeps the query small for a reference with hundreds of them.

`PlainDate(item_date).text()` says one stored date the way a reader does: `4–9 Dec 2017`,
`Dec 2017`, `2017`, or the text a date was imported as. The `plain_date` template filter of
`literature_ui` calls it. The catalogue table's issued column does not: it writes the date as ISO 8601 (`2024-04-11`), so the column stays the same width from row to row.

`FieldLabels` in `literature.ui.fieldgroups` gives the label a field carries on a reference of a
type (a journal article's container is its "Journal", a chapter's its "Book title"), its line of
help, its placeholder, and the roles the type usually credits, the first being the one a new
contributor row starts with. A subclass changes the tables it reads.

```{eval-rst}
.. automodule:: literature.ui.reference_page
   :members:
   :undoc-members: False

.. automodule:: literature.ui.dates
   :members:
   :undoc-members: False

.. autoclass:: literature.ui.fieldgroups.FieldLabels
   :members:

.. automodule:: literature.ui.links
   :members:
   :undoc-members: False
```

## `literature.ui.editor`

A reference as the editor holds it is a `State`, a plain dict.

`EditorState` reads, checks and writes the reference the editor holds, as the plain dict
[Add and edit form](../../ui/add-and-edit-form.md#how-the-page-saves) describes. `EditorState.empty()`
is a reference nothing has been written into, `from_item()` a stored one, `from_csl()` a CSL JSON
record read with the package's own converter and stored nowhere, `from_post()` and `from_value()` a
posted value, read forgivingly. `validate()` answers every problem keyed by the path the page draws
it at, and `save()` writes a state `validate()` accepted, in one transaction. `blank_contributor()`
is an empty contributor row, `make_key()` makes the citation key from the first author and the year,
and `SCALAR_FIELDS` names the columns the editor sets. `csl_state()` is `EditorState.from_csl()` under
the name other code imports.

`EditorConfig.build()` returns what the page's script lays any type out by, as data `json_script`
can draw: the type groups for the type select, each column's label and help, the labels a type reads
differently, the fields each type leads with, the roles and date slots each type credits, the
common types, the identifier types (in `IDENTIFIER_ORDER`), the CSL JSON key each column is sent under, `limits` (how many
characters each text box takes, read from the model's columns) and `identifierPatterns` (the patterns a DOI,
PMID and PMCID must match, the validators' own, for the page's check as a value is typed). It reads the
labels and tables of `literature.ui.fieldgroups`; the words the script adds around them come from
the page's template. `literature.converters.django_field_to_csl_key()` gives a column's CSL JSON
key.

```{eval-rst}
.. automodule:: literature.ui.editor
   :members:
   :undoc-members: False
```

## `literature.ui.forms`

`ImportForm` is the format choice, the file control and `skip_preview`, which the page's Import without a preview button posts,
— a plain `forms.Form`, not a `ModelForm`, since nothing on it maps to `Item` directly. The format
resolves the file into entries and the entries into items, never this form. Its format choices are
read from `available_formats()` when the form is instantiated, not when the class is defined, so a
format configured after import time still appears. `skip_preview` is off by default, so a plain
submission previews rather than imports.

`ConfirmImportForm` names nothing the staged file can be found by. The file and the format it
was staged as are read from the session, never posted back. Its one hidden field names which
preview the page was describing, which is checked against the confirming session's own value —
a page still showing a preview that has since been replaced confirms nothing rather than
carrying out the later one. Carrying out a previewed import is a `POST` protected against
cross-site request forgery like any other.

```{eval-rst}
.. automodule:: literature.ui.forms
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.staging`

`StagedUpload` holds an uploaded file between a preview and the confirmation that carries
it out, since a browser will not re-populate a file input and asking for the file again
would defeat the point of previewing. It saves through Django's storage API, so a project
already configuring remote storage gets staging on it without further work, and it names
each file by a random token that carries no relationship to the file's own name or
contents.

Four operations: `save` stages a file and returns its token, `open` reads it back or
returns `None` where the token names nothing staged, `discard` removes it once the import
it was staged for has run, and `sweep` removes anything left behind by a preview that was
never confirmed. `RETENTION_WINDOW` is how long an abandoned staging survives a sweep,
24 hours by default.

Which reader staged which file is deliberately not this class's concern — the token lives
in the session, held by the view.

```{eval-rst}
.. automodule:: literature.ui.staging
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.importing`

`ImportReport` turns one `ImportResult` into what the import report page renders — `rows`, one
`ImportReportRow` per entry in source order, plus the same `created`, `skipped`, `failed` and
`total` counts the result already carries. `ImportReportRow` is the frozen row itself: a position
numbered from one, the entry's outcome, its citation key where the source supplies one, its reason
where it has one — a failure's, or a skip's own reason for what it recognised and set aside —
and the URL of the reference it created where it created one. Given the entries as CSL JSON
(`read_entries`), a row also carries an `EntrySummary` (title, byline, year and where it appeared),
and, for a preview built with `flag_duplicates`, the stored reference the entry already holds in
`duplicate_of`. `summarise` reads an entry's title, byline, year and venue for it, `suggest_format`
suggests a format from a file's name, and `leaving_out` returns a format that skips the entries at
given positions. `PositionsField` reads the positions the confirmation form carries. `ImportReport.flagged`, `flagged_positions` and `new` count and place those entries.

```{eval-rst}
.. automodule:: literature.ui.importing
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.tables`

`ItemTable` is the catalogue's table presentation — the columns `ItemTableView` renders,
and the ordering it sorts by.

```{eval-rst}
.. automodule:: literature.ui.tables
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.mounted`

`LiteratureApp` is the catalogue as a django-mvp mounted app. A project mounts it with
django-mvp's `mount()` and adds `literature.menu_item()` to its own menu; the catalogue's pages
then carry the catalogue's sidebar menu, `LiteratureMenu`.

```{eval-rst}
.. automodule:: literature.ui.mounted
   :members:
   :undoc-members: False
   :show-inheritance:
```

## `literature.ui.kinds`

How each reference type is drawn. `FAMILIES` groups the CSL types into seven families, each with a
label, a colour and an icon, and `TYPE_FAMILY` maps every type to its family. `family`, `variant`
and `icon` look a type up; `variant` and `icon` are the `type_variant` and `type_icon` template
filters.

```{eval-rst}
.. automodule:: literature.ui.kinds
   :members:
   :undoc-members: False
   :show-inheritance:
```

## Components

`<c-literature.import-rows>` draws an import report's entries as the references they describe, each with its
outcome as a badge, its reason where it has one and, in a preview, the tick that leaves a flagged
entry out. It takes `rows`, the report's `ImportReport.rows`, and `preview`. The preview page around
it supplies the Alpine state `show` (which outcome is listed) and `skips` (the positions ticked).

## `literature.ui.lookup.config`

Three functions read the lookup settings on every call, so a changed setting takes effect at once.
Each raises `ImproperlyConfigured` naming the key for a wrong value. They are not a public
interface: set the keys, described on the [settings page](../settings.md), and leave the functions
to the package.

- `contact()` — `LITERATURE["LOOKUP_CONTACT"]`, a string, empty when unset. A value that is not
  a string, or that `header_safe(value)` refuses (a character outside Latin-1 or a control
  character), raises `ImproperlyConfigured`.
- `limit()` — `LITERATURE["LOOKUP_LIMIT"]`, an integer above zero, 60 when unset.
- `period()` — `LITERATURE["LOOKUP_LIMIT_PERIOD"]`, an integer above zero in seconds, 3600 when
  unset.
- `positive_integer(key, default)` — the check `limit()` and `period()` share.

## `literature.ui.lookup.fetch`

The one request a lookup makes to a page an editor names. It is not a public interface and it uses
the standard library only. `fetch(url, accept, max_bytes)` returns a `Fetched` with the `body`, the
`content_type` and the `final_url`, or raises `FetchFailed`.

- Only `http` and `https`, and only ports 80 and 443. At most five redirects are followed, each
  one checked like the first request.
- The host is resolved once per request. Every address it answers with must be public: an address
  that is private, loopback, link-local, shared, unspecified or multicast refuses the host, as does
  an IPv6 address that embeds one (`::ffff:`, `::ffff:0:`, `64:ff9b::` and `::`-prefixed forms are judged as the
  IPv4 address inside), and as does a site-local address (`fec0::/10`). One refused address among several refuses the host, and nothing is
  connected.
- The connection goes to the checked address, never to the name a second time. The `Host` header
  and the TLS server name stay the host's.
- Each connect and read waits at most 10 seconds and the whole call at most 20, however slowly
  the server sends: a timer shuts the connection's socket down when the 20 seconds are up, so a
  status line, a header or a body sent a byte at a time stops there with `timed_out`. A body larger than
  `max_bytes` (1 MiB unless the caller gives less) is refused.
- `FetchFailed.cause` is one of `could_not_reach`, `could_not_open`, `timed_out`, `too_large`,
  `too_many_redirects`, `not_found` (a 404 or 410), `not_answered` (any other status) and
  `non_public`. `FetchFailed.reason` is the sentence from `reasons` the cause is shown as.
- The user agent is `django-literature/<version> (reference lookup; <contact>)`, the contact being
  `LOOKUP_CONTACT` and left out, with its separator, when unset.

The names in the module, in the order a request uses them:

- `resolve(host, port)` and `open_socket(address, timeout)` — the two calls that reach outside the
  process: the resolver and the socket factory. Tests replace these and the clock, `monotonic`.
- `check_host(host, port)` — resolves a host once and returns its addresses, or raises. It tests each
  with `is_public(address)`.
- `CheckedHTTPConnection` and `CheckedHTTPSConnection` — connection classes that connect to the
  checked addresses through `connect_checked(port, addresses, deadline)`, and open TLS for the
  host's name. `remaining(deadline)` raises `FetchFailed` once the deadline has passed.
- `hop(url, accept, max_bytes, deadline)` — one request without a redirect, reading the body with
  `read_body(response, max_bytes, deadline)`; `user_agent()` gives the header.
- `answer_from(connection, url, accept, max_bytes, deadline)` sends the request on a connected
  connection and reads the answer; `cut_connection(connection, expired)` returns the action that
  sets `expired` and shuts the connection's socket down.
- `start_timer(delay, action)` — runs `action` once after `delay` seconds on its own thread and
  returns the timer. `hop` uses it to shut the connection down at the deadline, and cancels it when
  the request ends. Tests replace it with a timer the fake clock runs.

## `literature.ui.lookup.recognise`, `reasons` and `clean`

Three modules prepare a lookup by identifier. They are not a public interface: the find box and its
views call them.

`recognise(line)` says what one line is: a `Recognised` with a `kind`, a `value` and a `label`. The
kinds are `doi`, `arxiv`, `isbn`, `pubmed` and `url`, and the kind is empty for a line that is none
of them. A `doi.org` address is a DOI, an `arxiv.org` address an arXiv id, and a `www.` address is
read as `https://`. An ISBN whose check digit fails and a bare number under five digits are not
recognised. The helpers `doi`, `arxiv`, `isbn`, `pubmed` and `url` each read one kind, and
`is_valid` runs a validator and says whether it accepted the value.

`split_paste(text)` turns a paste into the items to look up. A paste that starts with `@` or
`TY  -` is one `entry` item (`is_entry` decides); otherwise each non-blank line is an item, in
order, and a line repeating an earlier kind and value is left out. Each item also holds `typed`,
the line as it was written. `entry_label(text)` names the format of an entry paste, `BibTeX entry`
or `RIS entry`.

`reasons` holds the fixed reasons a line finds nothing. Each `Reason` has a stable `code` and a
translatable `message`; `Reason.sentence()` returns it as text. `LIMIT_REACHED` carries a `{when}`
blank: `LIMIT_REACHED.sentence(when="in 12 minutes")`. `REASONS` maps each code to its reason.

`clean_csl(record, source)` makes a registry's record ready to store. It keeps the variables the
catalogue stores (`stored_keys()`), so counts, licences, funders, reference lists and links are left
out. For a `"crossref"` record it maps Crossref's types to CSL types (`csl_type`): `journal-article`
becomes `article-journal`, `book-chapter` becomes `chapter`, `proceedings-article` becomes
`paper-conference` and `posted-content` becomes `article`. A type the catalogue does not hold
becomes `document`. `plain_text` reduces markup in the title, abstract and container title to
text, and `first_entry` reduces a list-valued ISSN, ISBN, title or container title to its first
entry, and `literal_name` keeps an organisation a registry gives as `{"name": …}` as a literal name.
`plain_text` also leaves out a JATS section title such as `SUMMARY`, and `repeats_doi_link(url, doi)`
says whether a `URL` is only the `doi.org` or `dx.doi.org` address of the record's own DOI; `clean_csl`
drops such a `URL`. A record with unknown keys or no title does not raise.

## `literature.ui.lookup.sources`

One function per kind of line, each returning a cleaned CSL record. The module is not a public
interface. Every request goes through `fetch.fetch`, and every answer is treated as untrusted data.
A function raises `fetch.FetchFailed` when a service does not answer or does not know the record,
and `LookupFailed` (with a `reason` from `reasons`) when the answer itself holds nothing to cite.

- `doi(value)` — asks `https://doi.org/<doi>` for CSL JSON, the DOI quoted in the path. The record
  always holds the DOI. An answer that is not a record, or has no title, is `NO_DATA`.
- `arxiv(value)` — asks for the DOI arXiv registers, `10.48550/arXiv.<id>`, and sets the arXiv
  abstract address as the `URL`.
- `isbn(value)` — asks Open Library for the book and returns a `book` with the title, authors,
  publisher, year, ISBN, page count and address it holds. A sparse answer gives a sparser book.
- `pubmed(value)` — asks NCBI's summary service. When the summary lists a DOI, the DOI registry
  answers and the record keeps the PubMed id; when that registry has no record, or none with a title,
  the record is built from the summary. A registry that does not answer is never hidden by the summary.
- `ask_registry(url, accept)` — the request `doi`, `isbn` and `pubmed` make. A failure that would
  read as an unopened page (a TLS error, a garbled or oversized answer, too many redirects) is
  reported as a service that did not answer, so only a web address says the page could not be opened.
- `known_doi(value)`, `read_json(body)`, `split_name(text)`, `year_of(text)` and `summary_record(...)`
  are the helpers those functions share.

`url(value)` and `entry(text)` read the two kinds that are not an identifier.

- `url(value)` fetches the page, which must be HTML, and reads its `citation_*` tags, then its Open
  Graph tags, then its `<title>`, with `html.parser`. A tag that names a DOI (`citation_doi`,
  `dc.identifier`, `prism.doi`) hands the lookup to the DOI registry, and the page's own tags are
  used when that registry has no record. Otherwise the record is a `webpage` (an article, thesis,
  report or conference paper when the `citation_*` tags say so) with the address and the day it was
  read as `accessed`. A page with no title is `NO_TITLE`. A page over the cap, one that is not
  HTML, and one that answers 404, 410 or an error status are `PAGE_UNOPENED`. `PageTags` is the
  parser. A page's `citation_author` tags give at most `MAX_PAGE_NAMES` (100) authors, the first
  hundred in page order, so a page cannot make a lookup write thousands of names. A registry's
  record is not cut: it is stored exactly as it is shown.
- `entry(text)` reads a paste that starts with `@` through the configured format named `bibtex`, and
  any other through the one named `ris`, making no outside request. It returns one record per entry;
  an entry that cannot be read is its `Reason` in that place, and a comment or header block is left
  out. A format removed from `LITERATURE["BIB_FORMATS"]` is `FORMAT_UNREAD`, and a paste in which
  nothing can be read is `ENTRY_UNREADABLE`.

## `literature.ui.lookup`, `service`

The package gives two entry points and is not a public interface: `look_up(line, user)` and
`split_paste(text)`, which is the function in `recognise`.

`look_up` answers one line for a signed-in user with a list of outcomes. A `Found` holds `source`, a
short phrase naming what was asked (`DOI 10.1093/gji/ggz376`), and `csl`, the cleaned record. A
`Missed` holds a `reason`, for the limit `retry_after` in seconds, and the `kind` and `value` that
were asked for; its `sentence()` is the reason as text, naming when to try again and, for a registry
with no such record, the identifier asked for. A `Found` for an ISBN names Open Library
(`ISBN 9780262033848, from Open Library`) and one for a pasted entry names its format
(`BibTeX entry` or `RIS entry`).

- A pasted entry is read locally, one outcome per entry, and is never counted.
- A line that is not something to look up is `NOT_LOOKUPABLE`, asks nobody and is not counted.
- Any other line is counted against the user in a fixed window of `LOOKUP_LIMIT_PERIOD` seconds,
  kept in the cache under `literature-lookup-count:<user pk>:<window>` with `add` and `incr`, so
  lookups made at once are each counted. Past `LOOKUP_LIMIT` the outcome is `LIMIT_REACHED` and no source is asked. The dummy cache keeps no
  count, so under it a lookup is never limited.
- The count comes before the cache, so an answer taken from the cache still counts.
- An answer is kept for a day under `literature-lookup:<kind>:<digest of the value>`, a DOI lower-cased
  first, so two users and two spellings of a DOI share it. A record and a registry's "no such record"
  are kept. A timeout, an unreachable service, a page that could not be opened and an answer with no
  citation data are not, so the next ask goes out again.
- `now` is the clock the window reads; `READERS` maps each kind to its function in `sources`.
- The steps of `look_up`: `over_limit(user)` counts the lookup and returns the seconds until the
  count restarts when the limit is passed, `answer_key(item)` names the cache key, `ask(item)` answers
  from the cache or the source, and `read_entry(item)` reads a paste. `Outcome` is `Found | Missed`.

## `literature.ui.refill`

These names are not a public interface; they are listed so every name the package defines has a page.

`differences(form_state, found_state)` compares the form as the editor holds it with the record the
DOI registry holds and returns one `Row` for each place they differ: the type, a field, a date, an
identifier type or a role's contributor list. Only a value the registry holds is compared, so no row
offers to empty a field. A row is ticked when the form's value is empty. `Differences` is the list the
function builds, and `RefillView` serves it as JSON to the editor's "Check against the DOI" action for
a user who may change references. It stores nothing. The editor's dialog fills the form with the rows a
person leaves ticked; see "Put the DOI check on your own page" in the displaying guide.
