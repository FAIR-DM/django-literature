# FS-014: Importing through the web interface

**Serves**: G5 (Import references from common bibliography formats such as BibTeX and RIS), G4 (Offer a full front end as an opt-in app built on django-mvp)

An editor with a file exported from their reference manager brings it into the catalogue without writing any code. From the Import button on the catalogue table they drop or choose a file, check the format the page suggests from the file's name, and see a review of every entry before anything is saved: each entry shown as the reference it describes, in the order the file holds them and numbered from one, saying whether it would be new, skipped or an error, and why wherever it was skipped or failed. Four counts sum up the file and narrow the list. An entry whose DOI or exact title the catalogue already holds is flagged and ticked to be left out, with a link to the stored reference, and the editor can untick it. They then add the references, and land on the catalogue with a message saying what was added and what was left out, or choose another file. An editor who wants no review can import in one step and read the same list afterwards. The file waits between the review and the confirmation in the project's storage, tied to the editor's own session, and nothing is kept about an import once it is done. Every file, however wrong, ends in a page that says what happened, never a server error. A developer can link to the import from their own navigation, add a suggestion for a format they configured, and decide where staged files are kept and for how long. The import itself is the package's import contract (FS-003), and who may import is FS-006's.

## User stories

### US-1 — An editor chooses a file and the format to read it as — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an editor on the catalogue table, **When** they read its toolbar, **Then** an Import button leads to the import page.
2. **Given** the import page, **When** it opens, **Then** it is headed "Import references" and offers a drop zone that also lets a file be chosen, one button for each format the installation has configured and nothing else, and how to export a file from Zotero, Mendeley, EndNote and Google Scholar.
3. **Given** a format configured after the package was installed, **When** the page is opened, **Then** its button is offered beside the shipped ones.
4. **Given** a file chosen or dropped whose name ends in `.bib` or `.bibtex`, or `.ris` or `.enw`, **When** the page reads its name, **Then** BibTeX, or RIS, is selected among the buttons, the page says the format was chosen from the file's name, and the editor can choose another button before anything is read.
5. **Given** a file whose name suggests no configured format, **When** it is chosen, **Then** no format is suggested for it, and the format buttons stay as they were.
6. **Given** a file and a format chosen, **When** the editor submits, **Then** the server reads the file as the format chosen, whatever the file's name or contents suggest.
7. **Given** the page before a file and a format are chosen, **When** its two submit buttons are read, **Then** both are disabled.

### US-2 — An editor reviews what a file would do before anything is saved — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a file and a format, **When** the editor chooses **Preview the import**, **Then** the browser ends at the preview's own address, and the catalogue is unchanged.
2. **Given** the preview, **When** it is read, **Then** it is headed "Review import", says beneath the heading that nothing has been saved yet, and carries no import form.
3. **Given** a file of several entries, **When** the preview is read, **Then** every entry appears exactly once, in the order the file holds them, numbered from one, and outcomes are exactly those a real import of the same file would report.
4. **Given** an entry, **When** its row is read, **Then** it shows the reference the entry describes (its title, up to three family names and "et al.", its year and where it appeared) and a badge saying New, Skipped or Error.
5. **Given** an entry with a citation key, given by the file or minted by the format, **When** its row is read on a wide screen, **Then** the key is shown beside the badge; **Given** an entry without a title, **Then** the key stands in for the title, and an entry with neither reads "Entry without a key" ("Untitled entry" once it links to the reference made): no key is invented for it.
6. **Given** a failed entry, **When** its row is read, **Then** it gives its reason, in a sentence a person can act on; **Given** a skipped entry with a reason, such as a BibTeX comment block or RIS header material, **Then** the reason appears in the same place.
7. **Given** a reason holding characters that mean something in markup, **When** it is shown, **Then** it is shown as text.
8. **Given** the preview, **When** its counts are read, **Then** they say how many entries are new, flagged, skipped and errors, and how many entries the file holds.
9. **Given** a file of four hundred entries, **When** the preview is read, **Then** every entry is on the one page.
10. **Given** the preview, **When** it is reloaded, **Then** it shows the same entries and outcomes and imports nothing.
11. **Given** the preview address with nothing staged for this session, **When** it is opened, **Then** the page says there is no file waiting to be imported and links to the import page, and nothing raises.
12. **Given** the preview address, **When** something is posted to it, **Then** it is refused as a method the address does not allow, not answered with a server error.
13. **Given** any of the import pages, **When** its breadcrumb is read, **Then** the step back is a link to the catalogue titled "Publications".

### US-3 — An editor narrows the review to one kind of entry — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the preview, **When** the editor presses one of the four counts, **Then** only entries of that kind remain listed, without a request to the server.
2. **Given** a narrowed list, **When** the editor presses the same count again or **Show all**, **Then** every entry returns.
3. **Given** a narrowed list, **When** the counts are read, **Then** they still describe the whole file.

### US-4 — An editor leaves out entries the catalogue already holds — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an entry whose DOI a stored reference holds, **When** the file is previewed, **Then** the entry is flagged, ticked to be left out, reads Skipped and links to that stored reference.
2. **Given** an entry whose title is exactly a stored reference's, ignoring case and the space around it, **When** the file is previewed, **Then** it is flagged in the same way; a title shorter than nine characters is never compared.
3. **Given** an entry the catalogue holds nothing like, or one it holds under another DOI or a retyped title, **When** the file is previewed, **Then** it is not flagged.
4. **Given** flagged entries, **When** the preview is read, **Then** an alert above the list says how many of them will be skipped and offers **Review them**, **Skip them all** and **Add them all**.
5. **Given** a flagged entry, **When** the editor unticks it, **Then** it reads New, is counted among the new entries and the references to be added, and the alert's number of skipped entries falls by one.
6. **Given** flagged entries, **When** the editor chooses **Skip them all**, or **Add them all**, **Then** every flagged entry is ticked, or unticked.
7. **Given** ticked entries, **When** the import is confirmed, **Then** they are not added, the rest are, and the message says how many were skipped as possible duplicates.
8. **Given** an unticked flagged entry, **When** the import is confirmed, **Then** a new reference is added and the stored one is unchanged: nothing is merged.
9. **Given** a confirmation carrying a position the file does not hold, or a value that is not a position, **When** it is carried out, **Then** that value leaves nothing out and the entries ticked are still left out.

### US-5 — An editor adds the reviewed references, or starts again — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the preview of a file that would add references, **When** its foot bar is read, **Then** it offers **Choose another file** and a button that adds the references and says how many, counting the entries unticked and not those left ticked.
2. **Given** every flagged entry left ticked and nothing else new, **When** the foot bar is read, **Then** the add button is disabled.
3. **Given** a file nothing in which could be added, such as one the chosen format cannot read, **When** the preview is read, **Then** it gives the format's own reason, offers no add button, and says nothing in the file can be added.
4. **Given** the preview, **When** the editor adds the references, **Then** they are not asked for the file again, the entries the preview reported as new and not ticked are the ones now in the catalogue, and the browser ends at the catalogue with one message saying how many references were added, how many were skipped as possible duplicates and how many could not be read.
5. **Given** a confirmed import, **When** it completes, **Then** the staged file is no longer held, and following the redirect again shows no message.
6. **Given** a file in which an entry fails after others were added, **When** the import is confirmed, **Then** the entries added stay added.
7. **Given** the preview, **When** the editor chooses **Choose another file**, **Then** the staged file is discarded and an empty import page opens.

### US-6 — An editor imports a file in one step, without a preview — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a file and a format, **When** the editor chooses **Import without a preview**, **Then** the references are created in that request, nothing is staged, and the page shows the finished import: headed "Import finished", saying how many references were added, skipped and could not be read.
2. **Given** the finished import, **When** it is read, **Then** it lists every entry as the preview does, each added entry linking to the reference made, nothing flagged, and no control that carries out the import again.
3. **Given** the finished import, **When** its foot is read, **Then** it offers **Back to the catalogue** and **Import another file**, which opens an empty import page.
4. **Given** an editor who previewed one file and then imports another in one step, **When** they confirm the earlier preview, **Then** nothing is imported and the message says there was nothing to confirm.
5. **Given** a plain submission of the import page, **When** neither button chose otherwise, **Then** the file is previewed, never imported in one step.

### US-7 — An editor is told when the file cannot be used — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the import page submitted with no file, **When** it is answered, **Then** the page is shown again saying a file is required beside the drop zone, and nothing is imported.
2. **Given** the import page submitted with no format, **When** it is answered, **Then** the page is shown again saying a format is required beside the format buttons, and nothing is imported.
3. **Given** an empty file, a file the chosen format cannot read, or a file whose bytes cannot be decoded, **When** it is submitted, **Then** a page reports it with a reason and no server error is raised.
4. **Given** a file the chosen format could not read, **When** the catalogue is opened afterwards, **Then** nothing was added to it.

### US-8 — An editor's preview can be confirmed only from their own session, once — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a preview, **When** its page is read, **Then** nothing on it names the staged file: the file's token and format are held in the editor's session, and the page carries only which preview it shows and the entries ticked.
2. **Given** a file staged by one session, **When** another session, or one that staged nothing, confirms, **Then** nothing is imported and the message says there was nothing to confirm.
3. **Given** an editor who previews a second file, **When** they confirm from a tab still showing the first preview, **Then** nothing is imported, the first file is no longer held, and the second preview can still be confirmed.
4. **Given** a confirmed import, **When** the same confirmation is posted again, **Then** nothing is imported.
5. **Given** a preview whose staged file has been swept, **When** it is confirmed, **Then** nothing is imported and the message says the staged file is no longer available.
6. **Given** the confirmation address, **When** it is opened rather than posted to, **Then** the browser is sent to the import page.

### US-9 — A developer offers the import from their own navigation — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project that includes `literature.ui.urls`, **When** the developer reverses `literature:item-import`, `literature:item-import-preview`, `literature:item-import-restart` and `literature:item-import-confirm`, **Then** each resolves to its import view.
2. **Given** a project serving the catalogue as cards (`CATALOGUE_VIEW`, FS-008), **When** the card list is drawn, **Then** it carries no Import button, and the developer links to `literature:item-import` from their own navigation; a project that mounts `LiteratureApp` gets **Import references** in its menu (FS-006).
3. **Given** a contributor's page, **When** it is drawn, **Then** it carries no Import button.

### US-10 — A developer gets a suggestion for a format they configured — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a format listed under `BIB_FORMATS` (FS-003), **When** the import page opens, **Then** its button is offered, labelled with the format's `label`.
2. **Given** `literature.ui.importing.FORMAT_EXTENSIONS` extended with a file-name ending mapped to that format's name, **When** an editor chooses a file with that ending, **Then** the format is suggested.
3. **Given** a file-name ending mapped to a format the installation has not configured, **When** the page is drawn, **Then** it carries no suggestion for it.
4. **Given** a file name and the configured format names, **When** the developer calls `suggest_format(filename, available)`, **Then** it returns the format the name's ending suggests, ignoring case, or `None` when the ending suggests nothing or names a format not configured.

### US-11 — A developer decides where staged files are kept and for how long — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project's default storage, **When** a file is staged, **Then** it is saved through Django's storage API under `literature-imports/`, named by a random token unrelated to the file's name or contents.
2. **Given** a staged file older than `literature.ui.staging.RETENTION_WINDOW` (24 hours), **When** anyone next opens or submits the import page, **Then** it is removed, and a younger one is kept.
3. **Given** two sweeps or a sweep and a confirmation at once, **When** a file is removed while the sweep walks the listing, **Then** the sweep completes without error.
4. **Given** `StagedUpload(storage)`, **When** the developer saves, opens, discards and sweeps through it, **Then** `open` returns a binary file or `None` for a token naming nothing staged, and `discard` of a token already gone does not raise.

### US-12 — A developer shows an import's entries on a page of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an `ImportResult` and the entries as `read_entries(format_class, handle)` returns them, **When** the developer builds `ImportReport(result, entries)`, **Then** `rows` holds one `ImportReportRow` per entry in file order, with its position counted from one, outcome, citation key or `None`, reason, the created reference's address, and an `EntrySummary`; `created`, `skipped`, `failed` and `total` are the result's counts.
2. **Given** `flag_duplicates=True` on a dry run's result, **When** the report is built, **Then** each entry the run would add that the catalogue already holds carries `duplicate_of`, and `flagged`, `flagged_positions` and `new` count and place them; after a real run nothing is flagged.
3. **Given** a format class and positions, **When** the developer imports with `leaving_out(format_class, positions, reason)`, **Then** the entries at those positions are reported skipped with that reason and their citation keys, and the rest import as the format does.
4. **Given** a file the format cannot read at all, **When** `read_entries` reads it, **Then** it returns an empty list; an entry it cannot convert is `None`.
5. **Given** `<c-literature.import-rows>` given `rows` (and `preview` for the ticks), inside an Alpine component supplying `show` and `skips`, **When** it is rendered, **Then** it draws the entries as the import pages do.

## Behaviour

### The pages and their addresses

| Page | URL name | View | Template |
|---|---|---|---|
| Import page (start) | `literature:item-import` (`import/`) | `ItemImportView` | `literature/ui/import_start.html` |
| Preview | `literature:item-import-preview` (`import/preview/`) | `ItemImportPreviewView` | `literature/ui/import_preview.html` |
| Choose another file | `literature:item-import-restart` (`import/restart/`), POST | `ItemImportRestartView` | none, redirects to the import page |
| Add the references | `literature:item-import-confirm` (`import/confirm/`), POST | `ItemImportConfirmView` | none, redirects to the catalogue |
| Finished import (one step) | the import page's own POST response | `ItemImportView.form_valid` | `literature/ui/import_report.html` |

Every one asks for `literature.add_item` (FS-006). The start and preview views are django-mvp `MVPFormView`s with `model = Item`, because `MVPFormView` raises without a model and the breadcrumb belongs under the catalogue; their breadcrumb links to the catalogue by its title, `CATALOGUE_TITLE`. The catalogue table draws the Import button after its filters in `literature/ui/item_table_page.html` when `directory.import_url` resolves: `ItemTableView` lists `import` in `directory`, routes it through `CRUD_VIEWS`, resolves it as a collection-level action in `get_url_kwargs` and shows it to holders of the add permission (`show_import_action = HasPermission(ADD_PERMISSION)`). The card list's template draws no Import button (FS-008).

### The import page

`ImportForm` (`literature/ui/forms.py`) is a plain form with `format`, a `ChoiceField` whose choices are read from `available_formats()` (FS-003) each time the form is built, `file`, a required `FileField`, and `skip_preview`, an optional `BooleanField`, off by default. `import_start.html` draws the file control as a drop zone and the format as a group of buttons, one per configured format. Its Alpine state suggests a format when a file is chosen or dropped, from the end of its lower-cased name against `format_extensions`, which `ItemImportView.get_context_data` builds from `FORMAT_EXTENSIONS` (`literature/ui/importing.py`: `.bib` and `.bibtex` to `bibtex`, `.ris` and `.enw` to `ris`), keeping only configured formats (ADR 0039). Nothing looks inside the file, and the server reads the format posted. Both submit buttons, **Preview the import** and **Import without a preview** (which posts `skip_preview`), are disabled until a file and a format are chosen. Field errors are drawn beside the drop zone and the format buttons. Two panels say how to export from four reference managers (`EXPORT_HELP`) and that nothing is saved until the preview is confirmed, that the preview leaves out entries the catalogue already holds unless unticked, with a link to add one reference at a time.

`ItemImportView.dispatch` sweeps abandoned staged files before every request. `form_valid` first discards whatever the session had staged (`discard_staging`), so both paths supersede an earlier preview. Without `skip_preview` it stages the file with `StagedUpload.save`, stores the token, the format name and a fresh random preview identifier in the session (`IMPORT_TOKEN_SESSION_KEY`, `IMPORT_FORMAT_SESSION_KEY`, `IMPORT_PREVIEW_SESSION_KEY`), and redirects to the preview. With it, it imports the upload with `get_format(name)().import_file(upload)`, reads the entries again with `read_entries`, and renders `import_report.html` in the same response.

### The preview

`ItemImportPreviewView` answers GET, HEAD and OPTIONS only (`http_method_names`), so a POST is a 405. Each GET opens the session's staged file, runs `import_file(handle, dry_run=True)` (FS-003), reads the entries with `read_entries`, and builds `ImportReport(result, entries, flag_duplicates=True)`; nothing about the result is stored, so a reload repeats the dry run and writes nothing. With nothing staged, or a file swept or discarded, it sets `nothing_staged` and draws a notice linking to the import page.

`import_preview.html` shows the title "Review import" and "This is what the file holds. Nothing has been saved yet.", four count buttons (new, flagged, skipped, errors) with `aria-pressed`, the number of entries, a **Show all** link while narrowed, the duplicates alert when anything is flagged, the entries through `<c-literature.import-rows preview>`, and a sticky foot bar (`literature-import-bar`, `literature-import-bar-wrap` in `literature/ui/tailwind/index.css`). The page's Alpine state holds `show`, the outcome listed, and `skips`, the positions ticked, starting as `flagged_positions`. The counts are rendered from the report; new and skipped are recomputed in the browser from `skips` as entries are ticked or unticked, so they always describe the whole file. Narrowing hides rows in the browser: every row is already on the page. The foot bar holds a form posting to the restart address and, when the report has anything to add, the confirm form carrying `ConfirmImportForm`'s hidden `preview` field; the add button says "Add N references" from the count not ticked and is disabled at zero. With nothing to add it says "Nothing in this file can be added." instead.

### The entries

`ImportReport` (`literature/ui/importing.py`) wraps one `ImportResult` and builds `rows` in file order, one `ImportReportRow` each: `position` (the entry's zero-based index plus one; the import contract counts from zero, the page from one), `outcome`, `citation_key` (the entry's handle, never invented), `reason`, `item_url` (the created item's `get_absolute_url()`), `summary` (an `EntrySummary` from `summarise`: the title, up to `BYLINE_NAMES` (3) family or literal names of the authors, else the editors, then "et al.", the year from the date parts or the date as written, and the container title, else the publisher) and `duplicate_of`. `read_entries` reads every entry a second time through the format's `parse` and `to_csl_json`, giving `None` for an entry that cannot be converted and an empty list for a file that cannot be read, because the import reports outcomes, not contents.

`<c-literature.import-rows>` (`literature/ui/templates/cotton/literature/import_rows.html`) draws an ordered list: the position, the title (a link to the created reference when there is one), the byline, year and container, else the citation key or "Entry without a key" ("Untitled entry" for an added one), the reason in the error colour for a failure and muted for a skip, and on the right a badge (New, or Added after an import; Skipped; Error) and, for an entry with a title, from the medium breakpoint up, the citation key, never cut short. Every value is escaped by the template. In a preview a flagged row carries a checkbox named `skip`, valued with its zero-based position and bound to the confirm form, whose badge reads Skipped while ticked and New while not, and a line "Already in the catalogue:" linking to the stored reference, shown while ticked.

### Entries already held

`ImportReport.duplicates` calls `find_duplicates(entries)` (`literature/duplicates.py`, FS-003: an exact DOI, else a title compared whole ignoring case and the surrounding space, never one under nine characters, the earliest stored reference named) and keeps only entries the dry run would create; a report built without `flag_duplicates` flags nothing. The alert's title says how many of the flagged entries will be skipped, kept current in the browser. `ConfirmImportForm.skip` is a `PositionsField`, which keeps only values of one to six digits and returns a set of integers. `ItemImportConfirmView` imports with `leaving_out(get_format(name), skip, _("Skipped: already in the catalogue."))`, a subclass of the format whose `import_entry` reports those positions as skipped with that reason and the entry's handle, and imports every other entry as the format does. Nothing is merged with a stored reference, and the import contract compares nothing itself (ADR 0038). Looser matching is https://github.com/FAIR-DM/django-literature/issues/214.

### Confirming and starting again

`ItemImportConfirmView` answers a GET by redirecting to the import page. On a POST it compares the posted `preview` with the session's; when they differ, or the session has none, it warns "There was nothing to confirm. The staged file is no longer available." and redirects to the catalogue, leaving the session's current preview in place. Otherwise it takes the token and format out of the session, opens the staged file (warning the same way when it is gone), imports it, discards it, and adds one success message joining "N references added", "N skipped as possible duplicates" when any ticked entries were left out, and "N couldn't be read" when any failed, then redirects to the catalogue. Entries are imported one at a time (FS-003), so those before a failure stay. `ItemImportRestartView` (POST) takes the token, format and preview identifier out of the session, discards the file and redirects to an empty import page.

### The finished import

`import_report.html` shows "Import finished", a sentence of the counts (added, skipped, couldn't be read), the entries through `<c-literature.import-rows>` without ticks, and **Back to the catalogue** and **Import another file**. Nothing is flagged, since the catalogue now holds each entry. It is the response to the POST, so a browser reload offers to submit the file again, as any server-rendered upload does; the page itself runs nothing.

### Staged files

`StagedUpload` (`literature/ui/staging.py`) stages through a Django storage, `default_storage` unless given another, under `directory` (`literature-imports`), never the storage root. `save` names the file by `get_random_string(43)` and returns the name the storage used; `open` returns the file opened for binary reading, or `None` when nothing is staged under the token; `discard` deletes it if present; `sweep` deletes every staged file whose modified time is older than `RETENTION_WINDOW` (`timedelta(hours=24)`), does nothing when the directory does not exist yet, and skips a name that stops resolving mid-sweep (`OSError`). Which session staged which file is held by the views, never by the token. A session stages one file at a time. The staged file lives where the project's default storage writes, so a project without a `MEDIA_ROOT` stages under its working directory; the demo sets one (FS-018).

### Limits

The preview and the import run in the request; there is no background job. The package sets no limit of its own on a file's size, and nothing inspects a file's type: the project's upload size, request timeout and access rules bound it (ADR 0030, FS-006). Nothing is stored about an import beyond the staged file: no history, no record of who imported what. Importing from code compares nothing (FS-003).

### Translation

Every word on the import pages is translatable: the headings and descriptions, the format and drop-zone labels, the export help, the notes, the counts and badges, the alert, the buttons, the messages after confirming, and the reasons the pages add ("Skipped: already in the catalogue."). `ImportForm`'s labels and help texts are `gettext_lazy`.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **An import previews first** (ADR 0028). The review is only useful while it can still change the outcome, and the import contract's dry run already reports exactly what a real run would. Importing in one step is offered and has to be asked for.
- **The file waits on disk, named by a random token held in the session, never in the page** (ADR 0028). A confirmation names which preview it confirms, so a stale tab imports nothing; the format travels with the staged file; abandoned files are swept after a judgement-call retention window of 24 hours, on every entry to the import page.
- **The preview is a page of its own, rebuilt from the staged file on every visit**, so it can be reloaded and needs no stored result. It carries no import form.
- **A confirmed import returns to the catalogue with a message**, not to a page of its own: the editor has just read every entry, and a page made of counts would be empty when reloaded.
- **Every entry is shown once, in file order, counted from one**, beside the contract's zero-based index, which stays as it is. The list is never paginated: it exists only on the page it is drawn on.
- **The format is suggested from the file's name and always shown**, never detected from the file's contents (ADR 0039, superseding ADR 0029). The choices are the installation's configured formats.
- **Entries the catalogue already holds are flagged and left out unless unticked, and never merged** (ADR 0038, superseding ADR 0009). Only an exact DOI or an exact title is compared.
- **The pages read the import contract and do not extend it**; a skipped entry's reason, the one change the pages needed, was made to the contract itself (FS-003, ADR 0027).
- **The import runs in the request, with no size limit of its own** (ADR 0030); the host bounds it.
- **The pages ask for the add permission** (ADR 0036, FS-006).
- **The card list carries no Import button**; a project serving it links to the route.

## Out of scope

- The import contract, the dry run, configured formats and `find_duplicates`: FS-003. Reading BibTeX and RIS, and the reasons those formats give: FS-004, FS-005.
- Who may import, the mounted app's menu and its Import references entry: FS-006.
- The catalogue table and card list the Import button sits on, and `CATALOGUE_VIEW`: FS-008.
- The add page's find box, which reads one pasted BibTeX or RIS entry: FS-013.
- The demo's walk through an import and its sample file: FS-018. The documentation site: FS-017.
- Updating a stored reference from an import: https://github.com/FAIR-DM/django-literature/issues/121. Looser matching of references already held: https://github.com/FAIR-DM/django-literature/issues/214.
- Importing in the background, an import history, and detecting a file's format from its contents: not specified.

## Code

- `literature/ui/views.py` (`ItemImportView` with `get_context_data`, `dispatch`, `discard_staging`, `form_valid`; `ItemImportPreviewView.get`; `ItemImportRestartView.post`; `ItemImportConfirmView` with `get`, `post`; `IMPORT_TOKEN_SESSION_KEY`, `IMPORT_FORMAT_SESSION_KEY`, `IMPORT_PREVIEW_SESSION_KEY`, `EXPORT_HELP`, `CRUD_VIEWS`; `ItemTableView` with `directory`, `show_import_action`, `get_url_kwargs`; `ItemListView` with `directory`, `show_import_action`, `get_url_kwargs`)
- `literature/ui/forms.py` (`ImportForm`, `ConfirmImportForm`, `PositionsField`, `POSITION_RE`)
- `literature/ui/importing.py` (`ImportReport` with `rows`, `duplicates`, `created`, `skipped`, `failed`, `total`, `flagged`, `flagged_positions`, `new`; `ImportReportRow`, `EntrySummary`, `summarise`, `read_entries`, `leaving_out`, `suggest_format`, `FORMAT_EXTENSIONS`, `BYLINE_NAMES`)
- `literature/ui/staging.py` (`StagedUpload` with `directory`, `save`, `open`, `discard`, `sweep`; `RETENTION_WINDOW`)
- `literature/ui/urls.py` (`literature:item-import`, `literature:item-import-preview`, `literature:item-import-restart`, `literature:item-import-confirm`)
- Templates: `literature/ui/templates/literature/ui/import_start.html`, `import_preview.html`, `import_report.html`, `item_table_page.html` (the Import button); `literature/ui/templates/cotton/literature/import_rows.html` (`<c-literature.import-rows>`); the `literature-import-bar` and `literature-import-bar-wrap` classes in `literature/ui/tailwind/index.css`
- Tests: `tests/test_ui/test_views.py` (`TestCatalogueImportAction`, `TestItemImportView`, `TestItemImportViewRejects`, `TestItemImportPreviewPage`, `TestItemImportRestart`, `TestItemImportConfirm`, `TestItemImportFlagsHeldEntries`, `TestItemImportSkipPreview`), `tests/test_ui/test_templates.py` (`TestImportFormPage`, `TestImportReportPage`, `TestImportCounts`, `TestImportPreviewTemplate`, `TestImportFormPageFieldErrors`, `TestImportRowsComponent`), `tests/test_ui/test_importing.py`, `tests/test_ui/test_staging.py`, `tests/test_ui/test_forms.py` (`TestImportForm`, `TestConfirmImportForm`, `TestConfirmImportFormSkip`), `tests/test_ui/test_urls.py` (`TestImportRouteReverses`, `TestImportPreviewAndRestartRoutesReverse`); `tests/test_ui/conftest.py` (`stage_import`, `preview_import`)
- Docs: `docs/ui/import-pages.md`, `docs/ui/catalogue.md` (the link to importing), `docs/reference/api/ui.md` (the import views, `literature.ui.forms`, `literature.ui.staging`, `literature.ui.importing`, `<c-literature.import-rows>`), `CONTEXT.md` (*import report*, *preview*, *staged file*), and `docs/adr/0028-an-import-previews-first-and-stages-its-file.md`, `0029-the-format-is-chosen-never-detected.md` (superseded), `0030-the-import-page-accepts-an-unbounded-upload-from-anyone.md`, `0038-an-import-flags-entries-the-catalogue-already-holds.md`, `0039-the-import-page-suggests-the-format-from-the-files-name.md`
