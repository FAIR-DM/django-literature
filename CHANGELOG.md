# Changelog

All notable changes to this project are documented in this file. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

<!-- scriv-insert-here -->

## [v0.6.1] - 2026-12-28

### Changed

- Pull request checks skip draft pull requests, and skip the test suite when only documentation or a release changed. Changes are recorded as files in `changelog.d/` instead of lines in `CHANGELOG.md`; run `uvx scriv create` to add one.

- The `ui` extra accepts django-mvp 0.53.

- Tested with django-partial-dates 0.1.2 and django-mvp-tables 0.4.1.

## [v0.6.0] - 2026-12-21

### Fixed

- The BibTeX download protects the capitals of a title, so a reference manager does not lower-case them: `Attention {Is} {All} {You} {Need}`. A chapter's or conference paper's book title is protected the same way.
- The CSL JSON download carries the reference's `citation-key`.
- The RIS download writes a conference paper as `TY - CONF` with its proceedings in `C3`, and writes every date in `DA` as `YYYY/M/D/` (`2017///`, `1998/4//`, `2024/4/11/`).
- The RIS import reads a conference paper's proceedings title from `C3` when the record has no `T2` (`TY - CONF` and `TY - CPAPER`), so a downloaded conference paper imports again with its proceedings title.
- A reference with more than about a thousand authors opens on SQLite with Django 5.2. The reference page, the catalogue and the other pages that show names load each credit with its name joined in, rather than prefetching `item_names__name`, which lists every name in one condition that SQLite refuses.
- The catalogue table's Issued column writes dates as `2024-04-11`, so the column keeps its width from row to row.
- The citation preview is 15.2 px on a wide screen, and the import preview's foot bar has rounded top corners and sits inside the page's width there.
- The editor shows the text a date is held as, such as "in press", as the empty Published box's placeholder.

### Added

- Finding a reference by its identifier. The add page has a box that reads a pasted DOI, ISBN, PubMed id, arXiv id, web address, or BibTeX or RIS entry, one or several (one on each line). Each result is shown as a citation saying what the line was read as and where the record came from, with a warning, and a link, when the catalogue already holds a reference with the same DOI, ISBN, PubMed id or exact title. A result is added on its own, with Add all (which leaves flagged results out), or opened with "Check and edit first". A line that finds nothing says why: not something to look up, no such record, a service that did not answer, a page that could not be opened or has no title, an address the site will not contact, an entry that could not be read, a format the site does not read, the limit reached, or a record with no citation data. Each person has a limit on lookups (`LOOKUP_LIMIT` in `LOOKUP_LIMIT_PERIOD` seconds), and an answer is kept for a day. `c-literature.find-box` and `c-literature.find-result` draw it. The page needs JavaScript.
- Checking a reference against its DOI. A stored reference's edit page offers "Check against the DOI" while the form holds a valid DOI. It compares the form as it stands, unsaved changes included, with the registry's record and lists every difference in the type, each field, each date, each identifier and each role's contributors, the form's value beside the registry's. Empty fields start ticked and differing ones do not, a value the registry does not hold is never listed, and applying fills the form without saving, a taken contributor list replacing that role's list in the registry's order. It needs `literature.change_item` and counts against the lookup limit. `literature:item-lookup-refill` serves it, and `c-literature.refill-button` and `c-literature.refill-dialog` draw it.
- A pasted line is recognised from the line itself ([ADR 0042](docs/adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md)), and a web address is fetched only from a public address that has been checked ([ADR 0043](docs/adr/0043-lookups-contact-only-public-addresses-they-have-checked.md)). A chosen format still governs uploaded files.
- Three `LITERATURE` keys for finding a reference by its identifier: `LOOKUP_CONTACT`, the address lookups give the services they ask (default empty), `LOOKUP_LIMIT`, how many lookups an editor may make in a period (default 60), and `LOOKUP_LIMIT_PERIOD`, the period in seconds (default 3600). A system check warns with `literature_ui.W001` when the contact is unset and reports a wrong value as `literature_ui.E001`, `E002` or `E003`.
- The reference page is redesigned. It opens on a title block (type and year, the title in a serif face, every author linked with the first eight named and the rest counted, other roles under them, and where it appeared with the journal and publisher linked). The sidebar starts level with the title and stays in view: "Find it" with "Read online" and each identifier linked and copyable, "Export", and Edit, Copy link and Delete as a row of small buttons, which on a phone sit under the title. Below it: "Complete this record" for editors, the abstract folded after about fifteen lines, keywords as tags, a timeline of the dates in plain words such as "4–9 Dec 2017" when there is more than one, the rest of the record under plain headings (Publication, Other titles, Original publication, Archive and holding, Legal, Physical), and "More by these authors" and "Also in <journal>" as reference cards. The citation bar along the foot of the window remembers in the browser whether it is folded.
- `c-literature.copy-button`, `c-literature.detail-actions`, `c-literature.complete-record` and `c-literature.abstract-fold` components, with `literature/reference-page.js`, and `literature.ui.reference_page.ReferencePage`, `literature.ui.dates.PlainDate` and the `plain_date` filter.
- A reference's page ends in a citation bar that draws the reference in one of seven styles: APA, Chicago, Harvard, MLA, IEEE, Vancouver and Nature. Changing the style redraws the citation without leaving the page, and a button copies it with its italics intact, as formatted text and as plain text together. Beside it sits the in-text form, such as (Vaswani et al., 2017) or [1], with its own copy button. Each copy is confirmed with a short message at the foot of the window.
- The page arrives with the citation already drawn, so reading it needs no JavaScript. Nothing is sent to an outside service: the citations are made on your server from the stored reference.
- The bar can be folded. Whether it is open is remembered in the reader's browser, and it starts open on a wide screen and folded on a narrow one.
- A signed-in reader's chosen style is remembered with their preferences, under "Citation" on django-mvp's preferences page. Anyone else starts in APA.
- `c-literature.preview-bar` and `c-literature.toasts` components, for a project's own page to draw the same bar and its confirmations, with `literature/citation.js` carrying their behaviour.
- An Export list at the top of a reference page's sidebar offers BibTeX, RIS and CSL JSON downloads. Each is an ordinary link, so it works without JavaScript, to the new `literature:item-export` route at `<pk>/export/<kind>/`; the file is named from the citation key. Anyone who can read the page can download, and a click shows "downloaded" in the same message list the copies use.
- The `ui` extra installs citeproc-py and django-object-preferences.
- The seven citation style files ship under `literature/ui/static/literature/styles/`, unchanged from the Citation Style Language project, under the Creative Commons Attribution-ShareAlike 3.0 licence. The rest of the package stays MIT licensed.
- The demo's catalogue holds five more references, among them a conference paper with a DOI, a 41-name compilation with an organisation author, a reference with no names, a paper in press and a translated novel, to try the bar against.
- Adding and editing a reference is one page of six sections, read top to bottom with no tabs: what it is, who made it, where and when it appeared, links and identifiers, abstract and keywords, and more details. Problems are listed above the form, each linking to its field, and everything typed stays. Leaving with unsaved changes asks first, and Ctrl+S saves. Adding starts from tiles for the common types, or from `?type=<value>` in the address. A date typed is read back as "4 December 2017", identifiers and their add buttons are listed DOI, URL, ISBN, ISSN, PMID, PMCID, the live citation shows what the server draws even for an empty draft, and a save lands on the reference with "Saved." or "Added to the catalogue.". The page needs JavaScript.
- The editor posts the whole reference as one value, as JSON (the form field `state` is read too, for scripts and tests), and `literature.ui.editor.EditorState` reads, checks and saves it in one transaction: `empty()`, `from_item()`, `from_csl()`, `from_post()`, `validate()` and `save()`. `EditorConfig.build()` returns what the page lays any type out by, and `csl_state()` reads a CSL JSON record into the editor without storing anything. [ADR 0041](docs/adr/0041-the-editor-posts-the-whole-reference-as-one-value.md) records the design.
- `ItemCreateView` and `ItemUpdateView` take `show_help_text` and `preview_position` (`"footer"` or `"rail"`), as class attributes or `as_view()` arguments.
- A contributor's name completes from the server as the person types: `literature:item-name-suggestions`, `GET names/?q=`, answers up to ten spellings and never a record's identifier. It needs the add or the change permission.
- `literature:item-citation-draft`, `POST citation/`, formats a reference that is not saved yet, in the shape `literature:item-citation` answers, for the editor's live citation. It saves nothing and needs the add or the change permission.
- The editor is built from `c-literature` components, each usable on its own page inside the editor's Alpine component: `editor-section`, `editor-field`, `editor-date`, `editor-contributor-row`, `editor-identifier-row`, `editor-keywords`, `editor-more`, `editor-rail`, `editor-savebar`, `editor-type-tile`, `editor-problems`, `editor-dialogs` and `editor-text`, which holds every sentence the script shows, translated. `literature/item-form.js` registers the Alpine component `literatureEditor`; its `load(state, source)` replaces the whole reference with one produced elsewhere and marks it unsaved.
- `c-literature.preview-bar` takes four more optional attributes, `draft`, `draft_url`, `cancel_url` and `save_label`, to draw the editor's citation of what is typed so far, with Cancel and Save under it on a phone. Its card is now the component `c-literature.preview-card`, which also draws in the editor's rail.

### Changed

- The footer row of a reference's page is the citation bar.
- `<c-literature.item-card>`, one card for every list of references: the catalogue's card list, a contributor's page, and the journal and publisher pages. It shows the year, a type badge, the citation key, any role the contributor held other than author, the title, the names (the contributor in bold even past the sixth), where the reference appeared, two lines of the abstract and a link to the DOI, and the whole card opens the reference. `literature/ui/item_list_item.html` now draws it.
- Journal and publisher pages. `Journals` and `Publishers` in the catalogue's menu list every journal (the "published in" text of an article type) and publisher with how many references each holds, searchable. `journals/view/?name=...` and `publishers/view/?name=...` show one, matched on its stored text ignoring case: its references as cards with the filter toolbar, and a sidebar with abbreviations and ISSN, reference types, frequent contributors and the publishers or journals it appears with. The journal and the publisher on a reference's page link to them. No model is added.
- The import pages flag an entry whose DOI or exact title the catalogue already holds. A flagged entry is ticked to be left out, reads Skipped and links to the stored reference; unticking it adds it as a new reference. Confirming says how many were left out. Nothing is merged. `literature.duplicates.find_duplicates` makes the comparison and is public, for a project's own pages. [ADR 0038](docs/adr/0038-an-import-flags-entries-the-catalogue-already-holds.md) replaces ADR 0009.
- The import start page suggests the format from the file's name (`.bib`, `.bibtex`, `.ris`, `.enw`), always shows it, and lets the reader change it before anything is read. [ADR 0039](docs/adr/0039-the-import-page-suggests-the-format-from-the-files-name.md) replaces ADR 0029.
- Saving a reference from the editor writes its contributors, identifiers and dates with it in one transaction, and a save that changes nothing leaves every stored value as it was, though its contributor and identifier rows are written afresh. A date slot the page did not draw keeps its date. The citation key is made from the first author and the year until someone types one.
- Name completion no longer carries the first 2000 stored names in every page. [ADR 0041](docs/adr/0041-the-editor-posts-the-whole-reference-as-one-value.md) replaces ADR 0032 and ADR 0034, and the mechanism of ADR 0031; its rule that a suggestion is a spelling and never a record stands.
- `literature.converters.django_field_to_csl_key` is public.
- The demo's walk creates, corrects and removes a reference, and credits a contributor, dates a reference and identifies one, through the editor's posted value.
- A DOI, PMID or PMCID is valid only when its digits are 0-9, so the editor's check as a value is typed and the server's agree. The editor refuses text holding a NUL character or a lone surrogate, in any column, name part, identifier or key, with a message at its own field, and reads a posted flag or text that is not what the editor sends as a problem instead of guessing. Name suggestions count distinct spellings, so duplicates never hide a later name.
- The lock file, used for development and CI, moves to django-mvp 0.52.1 and sphinx-daisyui 0.4.0

### Changed

- **Breaking:** the filters above the catalogue are one toolbar of dropdowns on the table, the card list and the contributor, journal and publisher pages. Type and Language are tick lists of the values the page holds, each with how many; the issued year is a From and To range, `year_from` and `year_to`, replacing the single `issued_year`. A bookmarked address with `issued_year` no longer narrows. `LanguageFilter`, `TypeFilter`, `YearChoiceField` and `ScalarOrListSelectMultiple` are replaced by `TickListFilter`, `TickListField`, `TickListWidget` and `YearFilter`.
- The contributor page is redesigned. It is headed by the contributor's initials, name and the years of their references, carries the filter toolbar, and has a sidebar with the roles they are credited as, their reference types, their co-contributors and the journals they appeared in. When other name records are spelled exactly the same it says so and offers **Include their references**; names are still never merged.
- The import pages are redesigned: a drop zone, format buttons with how to export from Zotero, Mendeley, EndNote and Google Scholar, a review list that shows each entry as its reference with four counts that filter it, and a bar at the foot with the number of references to add. The finished list links each added entry. The preview's "Preview import" title is now "Review import".
- The catalogue's menu lists Journals and Publishers after Import references.

### Removed

- **Breaking:** `literature.ui.fields.field_sections` and `literature/ui/fields.py` are removed, and the reference page's context no longer carries `field_sections`, `byline`, `other_contributors`, `numbering`, `publisher`, `identifiers`, `journal_url` or `publisher_url`; they are on one `reference` object (`literature.ui.reference_page.ReferencePage`). `literature/ui/date_value.html` is replaced by the `plain_date` filter, which says dates as "4–9 Dec 2017" rather than in ISO form.
- `literature.ui.tables.OutcomeColumn` and `ImportReportTable`, and the `<c-filter>` component: the import report is a list of references, not a table.
- **Breaking:** `literature.ui.forms.ItemForm` and everything only it used: `NameForm`, `ItemIdentifierForm`, `KeywordsField`, `OpenChoiceField`, `StoredPartialDateField`, `SetPolicedConstraintMixin`, `CreatableSelect`, `CreatableSelectMultiple`, `keyword_choices`, `FORM_FIELDS` and `CONTRIBUTOR_NAMES_DATALIST_ID`. A project that imported `ItemForm` posts the editor's state to `EditorState` instead.
- **Breaking:** `literature.ui.inlines` (`ContributorFormSet`, `ContributorInline`, `CONTRIBUTOR_INLINES`, `ItemIdentifierFormSet` and `IdentifierInline`) and `literature.ui.formlayout` (`ItemFormLayout`, `DATE_SLOTS`, `date_field_name`, `FIELD_LABELS`, `FIELD_HELP`, `SECTION_ORDER`, `TYPE_CHOICE_GROUPS` and the helpers beside them).
- **Breaking:** `ItemCreateView` and `ItemUpdateView` are no longer django-mvp create and update views over a `form_class` and `inlines`, and their context no longer holds `form`, `inlines`, `problems` or the `type_groups_json` family. The pages read `editor_state`, `editor_errors`, `editor_config` and the keys [Add and edit form](docs/ui/add-and-edit-form.md) lists. A project that subclassed them to change the form changes the editor's components or `EditorState` instead.
- `field_group_context`, `form_problems`, `contributor_datalist_context`, `TYPE_GROUPS_JSON`, `TYPE_DATES_JSON`, `TYPE_ROLES_JSON` and `ITEM_INLINES` in `literature.ui.views`, `literature.ui.contributors.stored_contributor_names`, `FieldGroups.groups_holding_values` and `literature.ui.fieldgroups.ROLE_ORDER`, and the tabbed form's templates and scripts, including the contributor-name datalist.

## [v0.5.0] - 2026-12-14

### Added

- `literature.ui.mounted.LiteratureApp` declares the catalogue as a django-mvp mounted app, with its own sidebar menu: Publications, Add a reference and Import references. Mount it with `mount("literature/", LiteratureApp())` from `mvp.mounted`, and add its entry to your own menu with `AppMenu.append(literature.menu_item())`. Including `literature.ui.urls` directly still works.
- The catalogue's app config names a Tailwind stylesheet (`tailwind_css`), so a project that builds its own stylesheet with django-mvp's `mvp_tailwind build` picks up every class the catalogue writes.

### Changed

- django-mvp 0.52, django-mvp-forms 0.12 and django-mvp-tables 0.4 are allowed.
- **Breaking:** the catalogue table needs your project's own stylesheet. django-mvp-tables 0.3.1 puts its table rules into the stylesheet `python manage.py mvp_tailwind build` writes, and no longer ships a file of its own, so a page that loads only django-mvp's prebuilt stylesheet draws the table unstyled. The installation guide's step 5 and the demo show the setup.
- Requires django-mvp 0.50 (`>=0.50.0,<0.51`), django-mvp-forms 0.11.5 (`>=0.11.5,<0.12`), django-mvp-tables 0.3.1 (`>=0.3.1,<0.4`), and django-flex-menus 0.4.7 (`>=0.4.7,<0.5`), which the catalogue's menu imports directly.
- The catalogue table shows the title first. The item type is a coloured badge with an icon, one colour for each kind of reference (articles, books, reports and theses, data and software, web, media, legal and standards), and the container title column is headed "Published in".
- The reference page shows the item type and year above the title, the contributors and where it was published under it, and its details in cards. The citation key, identifiers and dates sit in a side panel beside the details on a wide screen and under them on a narrow one.
- The import page explains the preview in one notice instead of three columns.
- The delete page shows the reference being deleted and says how many contributor credits, dates and identifiers go with it, instead of listing them as separate records.
- The add, edit and delete pages are titled "Add a reference", "Edit reference" and "Delete reference", and the delete page's breadcrumb starts at Publications.
- The demo builds its stylesheet with `python manage.py mvp_tailwind build` (`npm install` first), serves django-mvp's development sign-in and Account Center, sends visitors who are not signed in there instead of to the admin, and seeds `regular.user`, `staff.user` and `super.user` beside `editor.user`, all with the password `password`.

### Removed

- The `"dock"` renderer from the demo, the test settings and the installation guide: django-mvp 0.48 removed the mobile dock.

## [v0.4.4] - 2026-12-10

### Changed

- Requires django-mvp 0.48 (`>=0.48.0,<0.49`), django-mvp-forms 0.11.3 (`>=0.11.3,<0.12`) and django-mvp-tables 0.2 (`>=0.2.0,<0.3`). The catalogue table's Import button now sits before the Filters button, in the toolbar's actions slot, and a filter field's id starts `id_filter_`.

## [v0.4.3] - 2026-12-02

### Changed

- Requires django-mvp 0.45 (`>=0.45.2,<0.46`) and django-mvp-tables 0.1 (`>=0.1.2,<0.2`). django-mvp 0.43 moved the table page into django-mvp-tables, which the `ui` extra now installs. Add `mvp_tables` to `INSTALLED_APPS` directly above `mvp`. The demo does this.

## [v0.4.2] - 2026-12-02

### Changed

- Requires django-mvp 0.42 (`>=0.42.0,<0.43`).

## [v0.4.1] - 2026-11-29

### Changed

- Requires django-mvp 0.41 (`>=0.41.0,<0.42`) and django-mvp-forms 0.11 (`>=0.11.2,<0.12`). The catalogue's card list is drawn with django-mvp's card parts, because 0.41 removed the old card component. Add `mvp_layout` directly after `mvp` in `INSTALLED_APPS`: the card loads its template tags. django-mvp 0.41 also stores each person's timezone and language on the user model: add `object_preferences` to `INSTALLED_APPS`, `mvp.middleware.PreferencesMiddleware` directly below `AuthenticationMiddleware`, and `mvp.models.PreferencesMixin` to your user model. The demo does all three.

## [v0.4.0] - 2026-11-02

### Changed

- **Dates are stored with django-partial-dates in place of django-partial-date, which has had no
  release since January 2022.** `ItemDate.begin` and `ItemDate.end` are now text columns holding
  `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, and migration `0005` converts existing rows in place, keeping
  every date at its precision. To upgrade:
  - Apply the migration to a copy of your data first. It runs on PostgreSQL and SQLite only, and it
    stops before changing anything if a column holds a value django-partial-date never writes, such
    as a timestamp your own code stored. [Correct a refused value](https://django-partial-dates.fairdm.org/developer/moving-from-django-partial-date.html#correct-a-refused-value)
    says how to fix one.
  - `begin` and `end` now hold a `partial_dates.PartialDate`. Import it from `partial_dates`. Build
    one with `PartialDate(2019, 8)` or `PartialDate.fromisoformat("2019-08")`, because
    `PartialDate("2019-08")` no longer works. `.date` is now `.start`, and `.precision` is a
    `partial_dates.Precision` member instead of 0, 1 or 2.
  - A date given as text must be zero-padded: `"2019-8"` is refused.
  - A migration in your own project that names `partial_date.fields` keeps working only while you
    still have django-partial-date installed, because it is no longer installed with this package.
- This package now needs Python 3.12 or later and Django 5.2 or later, as django-partial-dates does.
- The documentation is reorganised into a homepage, a developer guide, a web interface section,
  reference and contributing, and every page has a new address.

## [v0.3.2] - 2026-10-28

### Fixed

- **`upgrade_literature` and `from_csl_json()` accept the identifier and author forms that Zotero
  exports carry.** A DOI written as a `doi.org` or `dx.doi.org` link, or with a `doi:` prefix, is
  stored as the bare DOI. An ISSN written without its hyphen is stored with it when its check digit
  is valid. A name listed twice under one role is stored once instead of refusing the reference.
  Values that are not DOIs, or ISSNs that fail their check digit, are still refused.

## [v0.3.1] - 2026-10-27

### Fixed

- **`upgrade_literature` no longer fails on PostgreSQL when a project's foreign key has a long
  name.** It added the foreign key to `literature_item` before the one to the old table was gone,
  and PostgreSQL cuts both constraint names to the same 63 characters, so the command stopped with
  "constraint … already exists" and changed nothing. A table and column whose names together pass
  31 characters, such as `dataset_datasetliteraturerelation.literature_item_id`, was enough. The
  old constraint is now dropped first.
- The README's links to the BibTeX and RIS mapping pages lead to the published documentation.

## [v0.3.0] - 2026-10-27

### Added

- `python manage.py upgrade_literature` moves a database from the old `LiteratureItem` schema
  (migrations `0001_initial` to `0004_alter_literatureitem_options`) to the current models in one
  transaction. Every reference keeps its primary key, its tags join its keywords, and the host
  project's foreign keys to `Item` are pointed at the new table. See
  [Upgrading from the `LiteratureItem` schema](docs/developer/upgrading.md).
- `from_csl_json()` takes a keyword-only `pk`, the primary key to give the new `Item`.
- `ReferenceField` in `literature.ui.picker` lets a project's own form choose one reference by
  searching the catalogue, with a JSON search route, `literature:item-autocomplete`, behind it. It is a
  django-tomselect field whose default points at that route, so any django-tomselect setting can be
  passed in its `config`. Opening it shows the first references by title, and typing narrows them.
  See
  [The reference picker](docs/ui/picker.md).
- `ReferenceMultipleField` in `literature.ui.picker` lets a project's own form choose several
  references the same way, for a plain form or a `ManyToManyField` to `Item`.
- A reference field is restricted with django-tomselect's `filter_by` and `exclude_by`. A submission
  naming a reference outside a constant condition is refused with `invalid_choice`.
- `django-tomselect` joins the `ui` extra. Add `django_tomselect` to `INSTALLED_APPS` after
  `mvp_forms`, and `django_tomselect.middleware.TomSelectMiddleware` to `MIDDLEWARE`.
- `Item.get_absolute_url()` returns the reference's page in the catalogue, `literature:item-detail`.
  It resolves only where `literature.ui.urls` is mounted.
- `Item.doi`, `Item.doi_url` and `Item.year` give a reference's DOI, its `https://doi.org/` link and
  the year of its issued date, or `None`. They read prefetched `item_identifiers` and `item_dates`
  when a queryset has them.
- `<c-literature.item :item="reference" />` shows one reference on a project's own page: its
  title, its authors (or its editors when it has none), its type, year and where it appeared, and
  its DOI. It takes `level`, `href`, `link` and `abstract`, and anything between its tags is shown
  under the reference. See
  [Displaying references](docs/ui/displaying.md).
- `Item.authors`, `Item.editors` and `Item.names_in_role(role)` give the names credited in a role,
  in their stored order. They read prefetched `item_names__name` when a queryset has it.

### Changed

- **The documentation is filed by type**, under `docs/how-to/`, `docs/reference/` and
  `docs/explanation/`, each with its own index, and the site's navbar leads to the three. The usage guide is
  split into one how-to guide per task, the three pages on the add and edit form are one reference
  page, and the import page is a how-to guide and a reference page. Every page has a new address.
  The section on the Django admin, which the package no longer ships, is gone. A how-to guide is
  titled with its verb, "Import CSL JSON" rather than "How to import CSL JSON".
- **The documentation is built with fairdm-docs**, in the PyData Sphinx Theme, and builds locally with
  `uv run fairdm-docs build`.
- **The catalogue card is the reference component in a card**, with the abstract and the citation
  key. It names up to ten authors, or the editors when there are no authors, and the year, where it
  used to list every contributor role and the issued date in full. The type is text beside the year
  rather than a badge.
- **The contributor page lists the same card as the catalogue.** It no longer shows the roles the
  contributor held on each reference. `literature/ui/contributor_item.html` is removed.
- **The catalogue's search also matches identifiers.** A reference is found by its DOI, ISBN or any
  other identifier, and a DOI is found with or without a `https://doi.org/` address or `doi:` label
  in front. The reference picker uses the same search.
- **The catalogue's write pages require Django's model permissions.** Adding a reference and every
  import page require `literature.add_item`, editing requires `literature.change_item`, and
  deleting requires `literature.delete_item`. A visitor who is not signed in is sent to
  `LOGIN_URL`, and a signed-in user without the permission is refused. The Add, Import, Edit and
  Delete actions are shown only to users holding the permission behind them. Until now any visitor
  could add, change, delete and import references. Grant the permissions to the users or groups
  that maintain your catalogue. The read pages stay open.
- The demo's `seed_demo` creates an `editor.user` account, password `password`, which signs in
  through the admin and holds the three permissions.
- `doi_url` moved from `literature.ui.links` to `literature.utils`, and
  `literature.ui.fields.issued_year` is removed in favour of `Item.year`.
- `literature.utils` is a module rather than a package. Import `parse_date_parts` from
  `literature.utils` instead of `literature.utils.date`.

## [v0.2.0] - 2026-10-25

### Changed

- **The add and edit form is laid out in four tabs.** Reference holds the type, citation key,
  title, the sections the chosen type uses, the dates, and the abstract and keywords. Contributors,
  Identifiers and More (notes, annotation, alternate titles, source and call number) follow. Every
  section is a collapsible panel. A form sent back with errors lists every error above the tabs,
  each linking to its field and opening the tab that holds it. Labels and help text are written for
  the person filling the form in, in place of the model's CSL notes, and the Container section is
  now headed "Published in", on the reference page too.
- **Contributors are entered one list per role.** Authors are always listed, the roles the item
  type usually credits are listed beside them, and "Show other roles" lists the rest. Rows move up
  and down with buttons instead of a position number, and an organisation, a name's particles and
  its suffix are entered in the row's name details.
- **Each date slot is a field of the form.** Submitted, Published, Available online, Event date,
  Originally published and Accessed each have a year, month and day control, shown when the item
  type uses the slot or the slot holds a date. Emptying one removes that date.
- **Keywords are entered as tags**, with every keyword the catalogue already uses offered for reuse.
  They are still stored as one comma-separated string.
- **The identifier type is a choice** of the six known types, and any other type can still be typed
  in and is stored as typed.
- `literature.ui.forms.ItemDateForm`, `literature.ui.inlines.ItemDateFormSet` and
  `literature.ui.inlines.DateInline` are removed, and `literature.ui.inlines.ContributorInline` is
  now the base of one set per role, `CONTRIBUTOR_INLINES`. `NameForm` no longer declares `role`.
- django-mvp 0.31.0 or later is required, for django-mvp-forms 0.8.0's collapsible fieldsets.

- **The reference page leads with the citation.** It opens with the type and year, the authors,
  any other contributors by role, and where the work was published. Below come the abstract,
  the identifiers and dates, then the remaining fields under the same headings as the edit form.
  The page is titled with the full title rather than one cut at 80 characters, and sits in
  django-mvp's medium page width. A DOI stored without its resolver now links to `doi.org`.
  `literature.ui.fields.scalar_fields` is replaced by `field_sections`, and the page's context
  carries `field_sections`, `byline` and `other_contributors` in place of `scalar_fields` and
  `contributor_groups`.

- **The front end needs django-mvp 0.30.1 or later.** The `ui` extra now asks for
  `django-mvp (>=0.30.1,<1.0)`. The catalogue's search and filters share one definition. On the
  table they sit together in the toolbar, and on the card list the filters open in a drawer from a
  Filters button. Applying a filter or moving to another page updates the list without reloading
  it. Forms render through
  django-mvp-forms in place of crispy-tailwind. A filter value that cannot be read, such as a year
  that is not a number, is now ignored for that filter alone, where it used to empty the list.

  **To upgrade a project that installs `django-literature[ui]`:**

  - Remove `crispy_tailwind` from `INSTALLED_APPS` and add `mvp_forms` after `crispy_forms`.
  - Add `daisy_cotton` directly after `mvp`.
  - Set `CRISPY_TEMPLATE_PACK = "daisyui"` and `CRISPY_ALLOWED_TEMPLATE_PACKS = ["daisyui"]`.
  - Run `pip install --upgrade "django-literature[ui]"`. `django-mvp-forms` and `daisy-cotton`
    arrive with django-mvp.
  - A project that subclasses `ItemListView` or `ItemTableView` sets `filterset_class` to its own
    filterset, since `search_fields` is gone. `literature.ui.filters.get_active_filters` is gone
    too: the views report the filters in force themselves.

  The README lists the full set of settings.

- The package is built with hatchling instead of poetry-core, and developed with uv instead of
  Poetry. The wheel contains the same files as before. The source distribution does too, plus the
  repository's `.gitignore`, which hatchling includes so that a build from it leaves out the same
  files.

### Fixed

- `import literature.ui` no longer raises `ImportError` on a fresh install of
  `django-literature[ui]`. The extra's floor allowed django-mvp releases that no longer export
  `MVPInlineCreateView`, so a new install resolved one of them (#133). The floor is now 0.30.1 and
  the reference form uses django-mvp's own create and update views.
- An RIS date written month/day/year, such as `Y2  - 1/26/2023`, is read as that date. It was read
  year first, as year 1, month 26, day 2023, and the entry failed to import (#105). A date tag
  whose numbers make no calendar date now falls back to the date's literal text, and a zero month
  or day is read as unstated.

### Added

- Django 6.1 is supported, and tested on every change alongside 5.2 and 6.0.

- **Importing a bibliography file through the front end.** The table catalogue carries an Import
  action at the end of its toolbar, after the filters, that opens a page to choose a configured
  format and attach a file. The card list has no Import action; a project serving it links to the
  `literature:item-import` route from its own navigation. Submitting it previews by default: the file is set aside and you land on a preview page at
  its own address, saying plainly that nothing has been imported yet and showing the report a real
  import would produce. It gives the counts — how many entries would be created, skipped and
  failed — and one row per entry in source order, numbered from one, each outcome a colour-coded
  badge, with a reason on every failure and on every skip, and a link to the reference a created
  row would produce. A row of buttons above the table narrows it to one outcome and back again
  without reloading the page or fetching anything, and the counts above those buttons go on
  describing the whole file however far the table is narrowed. The preview is worked out from the
  file afresh each time it is opened, so reloading it changes nothing and imports nothing.

  The preview ends with three controls: back to the catalogue, restart, and confirm. Restarting
  throws the file away and opens an empty import form. Confirming carries out the import and
  returns you to the catalogue with a message stating what was created, rather than to a result
  page of its own — the per-entry detail was on the preview you have just read. Where the chosen
  format could not read the file at all, nothing would be created by confirming, so the preview
  offers no confirmation and leaves only restart and the way back.

  A previewed file is held on disk only until it is confirmed, or swept automatically after 24
  hours if it never is. Its identity lives in the browser session rather than on the page, so a
  confirmation can only ever complete what that same session staged, and one whose staged file is
  already gone says so plainly and imports nothing. Reaching the preview address with nothing set
  aside says the same rather than showing an empty page.

  Ticking the skip-preview checkbox on the form imports in one step instead. That path lands on a
  report of what was imported, carrying the same counts and the same row per entry, and ending
  with a button back to the catalogue and a second that opens an empty import form.

  The format is chosen, never detected from the file. Nothing checks whether a file has already
  been imported, so importing the same file twice creates the references twice, and the page warns
  of this before you submit. A failure partway through the file leaves the entries already created in
  place. The page carries no permission check of its own and imposes no size limit of its own on
  the file it accepts, the same as every other page in the front end.

- **Searching and filtering the catalogue.** Both the table and the card presentation carry a
  search box and three filters — item type, issued year and language — reading from one shared
  definition, so a narrowed catalogue returns the same references whichever route serves it. On
  the table every filter sits in the toolbar beside the search box. On the card list they open in a
  drawer from a Filters button, at every screen width.

  Item type takes several types at once. Year offers the years the catalogue's issued dates fall
  in, newest first, and Language the language values the catalogue holds. The table leaves a filter
  out of its toolbar when the catalogue holds nothing for it to offer, such as Language when no
  reference records one. There is no contributor filter: the search box already finds a reference
  by any credited contributor's name, in any role.

  The search box matches a fragment, case-insensitively, against a reference's citation key, its
  title, short title and original title, the container it appeared in, and every credited
  contributor's name. It does not reach the abstract or the keywords: that text runs much longer,
  and searching it well needs different infrastructure than a fast, predictable lookup over a
  handful of short fields.

  Choosing more than one value within a single filter widens what it accepts; a search term and a
  filter, or two different filters, narrow further. A filter value that matches nothing, such as a
  year no reference was issued in, returns no results rather than falling back to the whole
  catalogue or raising an error.

  A search, every filter, the chosen sort and the current page all live in the address, so moving to
  another page, changing the sort, or bookmarking the address and reopening it later keeps every one
  of them in force.

  New runtime dependency, in the `ui` extra only: `django-filter`. A core-only install, or a project
  that has not opted into the front end, resolves neither it nor django-mvp.

### Fixed

- A chosen sort no longer resets when moving to another page of the catalogue. The pagination links
  used to replace the whole query string, dropping a sort along with everything else in it; the
  django-mvp version this release requires preserves it instead, closing
  [#88](https://github.com/FAIR-DM/django-literature/issues/88).

- BibTeX imports no longer fail on every file uploaded through a browser. `BibTeXFormat.parse`
  required a text handle and raised an internal `TypeError` on the bytes every upload actually is;
  it now decodes a binary handle itself, the way `RISFormat` already did, and `RISFormat` now
  accepts a text handle the same way in return — both formats accept either, closing
  [#104](https://github.com/FAIR-DM/django-literature/issues/104).

- **An ISSN's check digit is now verified, not just its shape.** An ISSN of the right
  `NNNN-NNNX` form but with a mistyped final character used to be stored as though it were
  sound; it is now checked against the standard's own modulo-11 checksum, the same way an
  ISBN's check digit already was, and a mismatch is told apart from a value that is the wrong
  shape entirely, closing [#118](https://github.com/FAIR-DM/django-literature/issues/118).

### Changed

- **A skipped entry in an import report may now show why.** A `@comment` or `@preamble` block in a
  BibTeX file, and header material or a reference-type-only record in an RIS file, each name what
  they were in the report's reason column — the same column a failed entry's reason already uses.
  Previously a skipped entry never carried a reason at all, however specific a cause the format
  actually had, and the report showed a row with no citation key and no explanation. A created entry
  still never carries one (issue #107).

- **The catalogue serves as a table by default.** `literature.ui`'s catalogue page used to be a list
  of cards; a project installing the front end with no configuration now gets a row per reference —
  citation key, item type, title, the journal or book it appeared in, its credited names and its
  issued date — with a sort on every column heading but the credited names. A row's title opens the
  reference's page, where it is edited. Paging, the page size, the empty state and the Add action are
  unchanged.

  The card presentation the package served before is still there, reachable the same way, and still
  what the contributor page's own configuration is drawn from. A project that prefers cards for its
  own catalogue restores the previous page with a settings key,
  `LITERATURE = {"CATALOGUE_VIEW": "literature.ui.views.ItemListView"}`, which also takes a project's
  own subclass of either view. Nothing is deprecated and nothing needs to be copied out of the
  package to do it.

  Sorting the table by item type orders by the type's stored value rather than by its translated
  label, since the label reads differently in every language the catalogue is served in and the order
  behind it should not.

  New runtime dependency, in the `ui` extra only: `django-tables2`. A core-only install, or a project
  that has not opted into the front end, resolves neither it nor django-mvp.

### Removed

- **`Item` no longer has the five fields a citation processor assigns**: `citation_label`,
  `citation_number`, `first_reference_note_number`, `locator` and `year_suffix`. They describe one
  citation in one document, not a reference. Migration `0004` drops the columns and the values they
  held. CSL JSON import no longer keeps `citation-label`, `citation-number`,
  `first-reference-note-number`, `locator` or `year-suffix`, and export no longer writes them, so a
  file carrying them comes back without them. The Processor-generated group is gone from
  `literature.ui.fieldgroups.GROUPS` and from the reference page.
- The one-line `base.html` `literature.ui` used to ship. django-mvp now ships a default of its own,
  which was the stated condition for dropping this one. A project with its own `base.html` is
  unaffected, and a project with none still gets a working shell.

## [v0.1.9] - 2026-08-14

### Changed

- **An imported citation key is stored exactly as it was given.** Importing a reference whose key
  the catalogue already held used to store it under a different key: `smith2020` became
  `smith2020b`, so the key someone had written in their manuscript was no longer the key on the
  record. Nothing rewrites a key now, and nothing warns about a collision. Two references may
  share a key, and keeping keys apart is the reader's business, as it is in every other reference
  manager.

  A key may now use the whole 255-character column. Ten characters used to be held back to leave
  room for a suffix, so a long key could be refused for want of space that nothing needed.

  Code reading `Item.objects.get(citation_key=...)` should move to `filter()`: a duplicate key was
  already possible through the interface's own forms, and is now possible through an import too.

### Added

- **Adding, editing and removing a reference through the front end.** `literature.ui` gains three
  pages, reachable from the catalogue list and a reference's own page: add a reference by hand,
  correct one, and remove one behind a confirmation that lists what goes with it.

  One form serves all three. It scopes itself to the chosen reference type: picking "Journal
  Article" reveals a different set of fields than picking "Map", with a toggle to show every field
  regardless. Nothing is ever lost by narrowing or widening that view: every field stays part of the
  form and keeps whatever value it already holds, whether or not its group is currently shown, and
  correcting one field leaves every other field exactly as it was. The type-to-field mapping behind
  this is the package's own, documented at `docs/field-groups.md`.

  These pages carry no permission check, the same as the read-only ones. Restricting them to
  particular users is left to the host project. Installing them needs `CRISPY_TEMPLATE_PACK =
  "tailwind"` and `CRISPY_ALLOWED_TEMPLATE_PACKS = ["tailwind"]` in settings, now documented in
  `README.md`'s install steps.

  The bundled demo exercises all three pages: `demo/smoke.py`, the script that walks the demo as a
  regression guard, now creates, corrects and removes a reference over HTTP as part of its walk.

- A standard contract for importing bibliographic files, at `literature.importers`. A `BibFormat`
  subclass supplies two stages — turning a file into entries, and expressing one entry as CSL
  JSON — and gets the rest of the workflow for free: `import_file(file, dry_run=False)` returns a
  report holding one outcome per entry the file contained. Every format is invoked the same way and
  returns the same shape, so a caller handles nothing specific to the file's syntax. The workflow's
  other steps (`import_entries`, `import_entry`, `get_result`) are ordinary, overridable methods, so
  a format with an unusual need may replace any of them deliberately.

  Importing is per entry. An entry that cannot be stored is reported individually with a reason and
  its position in the file, and the entries after it are still imported — one unreadable entry
  from 2011 no longer blocks a four-hundred-entry library. Each entry's fate is one of `created`,
  `skipped`, or `failed`, where *skipped* means the format recognised the element but it is not a
  bibliographic record. Nothing is dropped to a log message and left out of the report.

  An entry is atomic by default: it lands with its contributors, dates, and identifiers, or nothing
  from it is stored at all.

  `import_file(..., dry_run=True)` rehearses the whole thing. Every stage genuinely runs, so the
  outcomes are observed rather than predicted, and the catalogue is untouched when it finishes.

  Which formats an installation can read is declared in settings, under the namespaced `LITERATURE`
  key (`LITERATURE = {"BIB_FORMATS": ["path.to.Format", ...]}`), and the configured set can be
  enumerated through `available_formats()`, so code that accepts an uploaded file can list what
  this installation reads without knowing anything about the individual formats. Defaults to the
  formats this package ships, so the built-in behaviour needs no configuration.

  RIS follows, and adding a format means supplying a `BibFormat`
  subclass with a parser and a conversion to CSL JSON, then listing its dotted path in
  `LITERATURE["BIB_FORMATS"]` — the import workflow, the reported result, and the code that builds
  an `Item` all stay as they are.

- **Reading BibTeX files.** The first format behind that contract, shipped and enabled by default,
  so `get_format("bibtex")` works with no settings at all.

  One format reads both dialects: classic BibTeX, which publisher export links and academic
  databases emit, and BibLaTeX, which current Zotero and JabRef write. Someone exporting a library
  has no way to know which they were given, and a BibLaTeX file read as classic BibTeX would
  produce records with no journal and no date that still reported as created.

  It recovers before it refuses. A DOI carrying a resolver URL or a `doi:` label is normalized to
  the bare identifier, LaTeX-encoded text becomes the characters it represents, XML escaping left
  over from a publisher's pipeline is resolved, a language name becomes a language tag, and a date
  of the right shape but no calendar meaning is kept as written rather than failing its entry.
  `@string` macros are expanded and `crossref` inheritance is resolved, including a forward
  reference and including a cycle, which is reported rather than followed.

  Nothing a source entry states is thrown away. A field this package maps to no CSL variable — the
  `file`, `owner` and `timestamp` bookkeeping reference managers write into every export — is kept
  on the item under `custom["bibtex"]` and can be read back. This adds no new import outcome and no
  per-field reporting: an entry carrying unmapped fields is reported exactly like one without them.

  New runtime dependencies: `bibtexparser` (and its own `pyparsing`).

  `from_csl_json` and `from_csl_json_list` behave exactly as before for callers using them
  directly. The import contract calls the first of these and does not modify either.
