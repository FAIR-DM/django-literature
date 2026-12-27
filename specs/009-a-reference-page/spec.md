# FS-009: A reference's page

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp)

A reference's page holds everything the catalogue stores about one reference, and is where a reader goes to read it, find it and cite it. It is addressed by the reference's primary key, never by its citation key, which is not unique. It opens on a title block: the type and year, the title in the reading face, the authors (the first eight, then a count with a control that shows the rest), the other roles under them as a title page names them, and where it appeared on one line, with the journal and the publisher linked to their pages. Beside it on a wide screen, and under it on a phone, "Find it" lists the identifiers, each linked where it leads somewhere and with a copy button, and the citation key, with "Read online" as the main button. Below come the abstract, folded when it is long, the keywords as tags, a timeline of the dates in plain words, the rest of the record under plain headings, and lists of more by the same authors and of what else appeared in the same journal. A field the reference does not hold is not shown at all. Someone who may change references is also told what a reference of this type usually holds and this one lacks, each item opening the editor on that field. A developer can use the page's pieces, and the class that works out what the page shows, on a page of their own.

## User stories

### US-1 — A reader opens a reference's page and sees what it is at a glance — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a stored reference, **When** a reader opens its page, **Then** the page opens on a title block: a badge with the reference's type, the year it was issued, its status and its language where it holds them, and its title in the reading face. The page's title is the reference's full title.
2. **Given** a reference with no title, **When** its page is opened, **Then** its citation key stands in for the title.
3. **Given** a reference with authors, **When** its page is opened, **Then** the authors are named in their credited order, given name first, each linking to their contributor page (FS-010).
4. **Given** a reference with more than eight authors, **When** its page is opened, **Then** the first eight are named and the rest are counted ("and 33 more"), and the reader can show them all and fold them again.
5. **Given** a reference with contributors in other roles, **When** its page is opened, **Then** they follow under the authors, editors first, each role introduced as a title page introduces it ("Edited by", "Translated by") or else by the role's name, each group in its stored order and each name linked to its contributor page.
6. **Given** a reference with a container, a volume, an issue, pages, a publisher or an event, **When** its page is opened, **Then** where it appeared is one line: the container in italics, "Vol.", "no.", "p." for one page or "pp." for a range, the publisher and its place, then the event and its place.
7. **Given** an article with a journal and a publisher, **When** its page is opened, **Then** the journal links to its journal page and the publisher to its publisher page (FS-010). **Given** the title of the book a chapter sits in, **Then** it is not linked.
8. **Given** a title holding markup, **When** the page is drawn, **Then** it is shown as text.
9. **Given** an address naming no stored reference, **When** it is requested, **Then** the answer is a not-found.
10. **Given** a reference of any of the catalogue's types, or one with no contributors, no dates and no identifiers, **When** its page is opened, **Then** it renders, leaving out the parts it holds nothing for.

### US-2 — A reader reads everything else the catalogue holds about a reference — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reference with an abstract, **When** its page is opened, **Then** the abstract is shown under the title block in the reading face. **Given** an abstract longer than about fifteen lines, **Then** it starts folded, with a control that reads the whole of it and one that folds it again.
2. **Given** a reference with keywords, **When** its page is opened, **Then** each keyword is a tag.
3. **Given** a reference holding more than one date, **When** its page is opened, **Then** a timeline lists them in the order a work happens (Submitted, Online first, Published, Event date, First published, Accessed), each in plain words at the precision stored ("2017", "Dec 2017", "4 Dec 2017"), a range as a range ("4–9 Dec 2017"), and a date held only as text as that text. **Given** one date or none, **Then** no timeline is drawn.
4. **Given** a reference holding fields beyond the title block, **When** its page is opened, **Then** each is shown under "Details", grouped under Publication, Other titles, Original publication, Archive and holding, Legal and Physical, each under the label the field carries on this reference's type. A note and an annotation each have a heading of their own.
5. **Given** a field the reference does not hold, **When** its page is opened, **Then** neither the field nor its label appears, and a group with nothing in it is left out.
6. **Given** any reference, **When** its page is opened, **Then** it ends by saying when the reference was added and when it was last changed.

### US-3 — A reader finds where to read a reference and copies what identifies it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reference with identifiers, **When** its page is opened, **Then** "Find it" lists each with its type, including a type the store does not recognise, the DOI first, followed by the citation key.
2. **Given** an identifier that is an `http` or `https` address, a DOI, a PubMed id, a PubMed Central id or an ISBN, **When** it is listed, **Then** it links to the address, to `https://doi.org/`, to PubMed, to PubMed Central or to Open Library. **Given** any other value, including a `javascript:` or `data:` address, **Then** it is shown as text and never linked.
3. **Given** an identifier or the citation key, **When** the reader presses its copy button, **Then** the value is copied and the page confirms it in a message a screen reader announces.
4. **Given** a reference with an identifier that links, **When** its page is opened, **Then** "Read online" opens the DOI, else a web address, else the first identifier that links. **Given** none that links, **Then** there is no "Read online".
5. **Given** any reference, **When** the reader presses "Copy link", **Then** the page's address is copied and confirmed.
6. **Given** a wide screen, **When** the page is opened, **Then** the sidebar starts level with the title and stays in view as the page scrolls, with "Read online" as Find it's main button and Edit, Copy link and Delete as a row of small buttons at its foot. **Given** a phone, **Then** Read online, Edit, Copy link and Delete are a row of buttons under the title, followed by the prompt to complete the record, the abstract, the keywords, Find it and Export, and then the rest.

### US-4 — A reader finds more by the same authors and more from the same journal — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reference whose authors are credited on other references, **When** its page is opened, **Then** "More by these authors" ("More by this author" for one) lists up to six of those other references as reference cards (FS-007), the most recently changed first, with this reference's authors set in bold.
2. **Given** another name record spelled the same as one of the authors, ignoring case, **When** the related references are found, **Then** that record's references count too, since names are never merged and are matched on spelling. Only the first sixty authors are matched.
3. **Given** a reference with a container, **When** its page is opened, **Then** "Also in" with the container's name lists up to six other references with the same container text, ignoring case, leaving out this reference and those the author list already holds.
4. **Given** a reference with no container, or nothing related, **When** its page is opened, **Then** that list is not drawn.
5. **Given** a reference with more than a thousand authors, **When** its page is opened, **Then** it opens.

### US-5 — An editor sees what a record lacks and opens the editor on it — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** someone holding `literature.change_item` and a reference lacking what its type usually holds, such as a journal article without a DOI or pages, **When** they open its page, **Then** "Complete this record" lists each missing detail as a button that opens the editor on that field.
2. **Given** a detail that either of two things satisfies, such as a DOI or a web address, **When** the reference holds either, **Then** it is not asked for, and otherwise one button names both.
3. **Given** someone holding `literature.change_item` and a reference with no abstract, **When** they open its page, **Then** "No abstract yet" is shown with a link that opens the editor on the abstract.
4. **Given** a reader without `literature.change_item`, **When** they open the page, **Then** none of these is shown (FS-006).

### US-6 — A developer uses the reference page's pieces on a page of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `<c-literature.copy-button>` with a `value`, a `label` and a `copied` message, `<c-literature.toasts>` beside it and `literature/reference-page.js` on the page, **When** the button is pressed, **Then** the value is copied, the button shows a tick for a moment and the message appears in the toast list. **Given** no `value`, **Then** the page's address is copied.
2. **Given** `<c-literature.detail-actions>` with `read_url`, `edit_url` and `delete_url`, **When** it is rendered, **Then** it draws Read online, Edit, Copy link and Delete, leaving out each whose address is empty. **Given** `compact`, **Then** it draws the small buttons of the sidebar's row and no Read online.
3. **Given** `<c-literature.complete-record>` with `prompts`, `edit_url` and `type_label`, **When** it is rendered, **Then** each prompt is a button to the editor's address with the prompt's anchor.
4. **Given** `<c-literature.abstract-fold>` with `body` and `long`, **When** it is rendered, **Then** the abstract is drawn, folded with its controls when `long` is set.

### US-7 — A developer works out what a reference's page shows in a view of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reference loaded through `ReferencePage.with_credits`, **When** a developer builds `ReferencePage(item)`, **Then** `credits`, `venue`, `identifiers`, `open_link`, `timeline`, `shows_timeline`, `detail_sections`, `keywords`, `abstract_is_long`, `completion`, `by_same_authors` and `in_same_journal` give what the page draws, reading the prefetched rows.
2. **Given** a stored date, **When** the developer calls `PlainDate(item_date).text()` or the `plain_date` template filter, **Then** it is said the way the page says it, and an empty date gives an empty string.
3. **Given** a stored value, **When** the developer calls `web_url(value)`, **Then** it returns the value only when it is an `http` or `https` address, and `None` for anything else, including a value that does not parse.

## Behaviour

### The page and its address

- `ItemDetailView` (`literature/ui/views.py`) serves `literature:item-detail` at `<int:pk>/`. It is django-mvp's `MVPDetailView` with the wide page width, titled by `get_page_title` with the full title, else the citation key, and its breadcrumb links back to the catalogue. Its queryset is `ReferencePage.with_credits`, so the page's queries do not grow with the number of contributors. A primary key with no reference is a 404 (ADR 0015).
- `get_context_data` puts a `ReferencePage` in the context as `reference`, the year, the type's badge colour and icon (FS-007), `can_edit` and `can_delete` from `literature.change_item` and `literature.delete_item`, and what the citation bar opens with (FS-011).
- `literature/ui/templates/literature/ui/item_detail.html` extends django-mvp's `detail_view.html`. On a wide screen it is two columns, the sidebar (`aria-label` "Cite and find") sticky beside the content. On a phone the sidebar's sections join the content's flow by CSS order: the title block with its row of `<c-literature.detail-actions>`, the completion prompt, the abstract, the keywords, Find it and Export, the timeline, the details, the related lists and the line saying when the reference was added and last changed. The citation bar fills the `app.footer` block and the toasts sit beside it (FS-011).

### The title block

- The badge is `<c-literature.type-badge prominent>` (FS-007), then `Item.year`, the status as a warning badge and the language code. The title is `title`, else `citation_key`.
- `Credits` (`literature/ui/reference_page.py`) reads the prefetched credits once. `authors` keeps the author-role names in credited order. The template names eight (`BYLINE_NAMES`) and puts the rest behind "and N more" and "show fewer". `others` groups every other role, editors first, then in `NameRole`'s declared order, each group in stored order and headed by `ContributorGroups.title_label` (`literature/ui/contributors.py`): a phrase from `TITLE_LABELS` ("Edited by", "Translated by", "Book by", "Series edited by", "Directed by", "Illustrated by", "Compiled by", "Curated by", "Reviewed work by", "With contributions by"), else the role's singular or plural heading from `ROLE_LABELS`, else the stored role. Names are written by `name_text`, given name first and an organisation as its literal.
- `ReferencePage.venue` gives the segments of where the reference appeared in the order a citation reads them: the container, the numbering ("Vol. 12, no. 3, pp. 1–9", `numbering`), the publisher with its place and the event with its place. The container links to its journal page only when the type is one of `JOURNAL_TYPES` (`is_journal`); the publisher links to its publisher page (FS-010).

### Below the title

- `<c-literature.abstract-fold>` draws the abstract. `abstract_is_long` is true past 900 characters (`ABSTRACT_FOLD`), about fifteen lines.
- `keywords` splits the stored `keyword` text on commas and semicolons, dropping blanks.
- `timeline` sorts the dates by `TIMELINE_ORDER` and labels each from `DATE_LABELS` (`literature/ui/fieldgroups.py`), else the slot's display name. `PlainDate` (`literature/ui/dates.py`) says a date at its precision, keeps what a range's two ends share ("4–9 Dec 2017", "30 Nov – 2 Dec 2017", "2017 – 2019") and falls back to the literal, then the raw text. `shows_timeline` draws it only for more than one date, so a single date held only as text is not drawn on the page.
- `detail_sections` walks `DETAIL_SECTIONS`, labels each field with `FieldLabels.label(item.type, name)` and leaves out a value of `None`, an empty string or `False`, and a section with nothing in it. Note and annotation are drawn after the sections, keeping their line breaks. `categories` and `custom`, a list and a set of key-value pairs, are not drawn; the CSL JSON download carries them (FS-011).
- The closing line gives `created` and `modified`.

### Finding and copying

- `identifiers` lists each identifier as its type, value and `href`, sorted by `IDENTIFIER_ORDER` with unknown types last. `href_for` returns the value when `web_url` (`literature/ui/links.py`) accepts it, an address on `doi_url` for a DOI, on PubMed for a PubMed id, on PubMed Central for a PubMed Central id and on Open Library for an ISBN with its hyphens removed, and `None` otherwise. `web_url` allows only the `http` and `https` schemes (`LINKABLE_SCHEMES`) and returns `None` for anything that does not parse.
- `open_link` is the DOI, else the URL identifier, else the first identifier with an `href`.
- `<c-literature.copy-button>` and Copy link in `<c-literature.detail-actions>` use `literatureCopy` from `literature/ui/static/literature/reference-page.js`, which writes to the clipboard (falling back to a hidden text area) and sends the message to the toast list `<c-literature.toasts>` (FS-011), whose region is announced politely.
- Find it is drawn when the reference has an identifier or a citation key. Read online sits in Find it on a wide screen and in the row under the title on a phone.

### Related references

- `by_same_authors` builds one condition from `spelling_q` for each of the first sixty authors (`RELATED_AUTHORS`), finds the references crediting any matching name as an author, leaves out this reference and takes six (`RELATED_LIMIT`), most recently modified first. `in_same_journal` takes up to six with the same `container_title`, ignoring case, leaving out this reference and those already listed. Both load what a card draws through `with_credits`, whose names are joined to their credits in one query so a reference with a thousand authors does not exceed SQLite's limit on a condition.
- Each related reference is drawn as `<c-literature.item-card>` (FS-007), the authors' list with `highlight` set to this reference's authors.

### Prompts for editors

- `completion` reads `EXPECTED` (`literature/ui/fieldgroups.py`) for the reference's type. Each entry is a role, a date slot, an identifier type or a field, or two joined by `|`, either of which satisfies it (`holds`). A missing entry becomes a prompt labelled by `prompt_label` and pointing at the editor's control by `anchor_for` (`contributors-<role>`, `date-<slot>`, `identifier-<type>`, `field-<name>`). `<c-literature.complete-record>` draws them for someone with `can_edit`.
- With `can_edit` and no abstract, the page draws "No abstract yet" and "Add one", linking to the editor's `#field-abstract`.

### Translation

- Every heading, label, button, message and count on the page is translatable: "Find it", "Read online", "Export", "Details" and its group names, "Timeline", "Abstract", "Read the whole abstract", "and N more", "More by this author" and "More by these authors" as plural forms, "Also in", "Complete this record" and its sentence, the copy messages, the date labels and the role phrases.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **A reference's page is addressed by its primary key** (ADR 0015). A citation key is not unique, so it never addresses a page; the key is shown on the page and copied from it.
- **The page is the whole record, and only what the record holds.** A field the reference does not hold is absent, label included, so a journal article does not show a shelf of empty legal and map fields.
- **Authors first, as a byline; every other role as a title page names it.** Eight authors are named and the rest counted behind a control.
- **An identifier is linked only where it safely leads somewhere**: a web address on an allowlist of schemes, or a kind with a known resolver. Anything else is text.
- **Related references are matched on spelling**, because names are never merged (ADR 0017); the match is bounded to sixty authors so a very large author list still opens.
- **The completion prompt is for editors only.** It names what the type usually holds and opens the editor on it; a reader never sees it.
- **The page is read-only.** Editing and deleting are reached from it (FS-012); who may do either is FS-006's.

## Out of scope

- Installing the web interface, the page shell, and who may read and who may write: FS-006.
- The type badge, the reference card the related lists draw and showing a reference on a project's own page: FS-007.
- The catalogue that lists references: FS-008.
- A contributor's, a journal's and a publisher's page, which the page's names, journal and publisher link to: FS-010.
- The citation bar along the foot of the page and the Export list in its sidebar: FS-011.
- Editing and deleting a reference: FS-012. Checking it against its DOI: FS-013.
- Readable addresses made from the citation key: not specified (ADR 0015 says why).

## Code

- `literature/ui/views.py` (`ItemDetailView` with `get_queryset`, `get_page_title`, `get_context_data`; `HasPermission`, `CHANGE_PERMISSION`, `DELETE_PERMISSION`)
- `literature/ui/reference_page.py` (`ReferencePage` with `credits`, `venue`, `is_journal`, `numbering`, `identifiers`, `href_for`, `open_link`, `timeline`, `shows_timeline`, `detail_sections`, `abstract_is_long`, `keywords`, `completion`, `held`, `holds`, `prompt_label`, `anchor_for`, `by_same_authors`, `in_same_journal`, `with_credits`; `Credits` with `authors`, `author_pks`, `shown`, `hidden_count`, `others`; `BYLINE_NAMES`, `ABSTRACT_FOLD`, `RELATED_LIMIT`, `RELATED_AUTHORS`, `DETAIL_SECTIONS`, `TIMELINE_ORDER`)
- `literature/ui/contributors.py` (`ContributorGroups` with `ROLE_LABELS`, `TITLE_LABELS`, `title_label`, `role_label`; `name_text`, `spelling_q`)
- `literature/ui/dates.py` (`PlainDate`), `literature/ui/links.py` (`web_url`, `LINKABLE_SCHEMES`), `literature/ui/fieldgroups.py` (`FieldLabels.label`, `DATE_LABELS`, `EXPECTED`, `IDENTIFIER_ORDER`)
- `literature/ui/templatetags/literature_ui.py` (`plain_date`, `name_text`)
- `literature/ui/urls.py` (`literature:item-detail`)
- Templates: `literature/ui/templates/literature/ui/item_detail.html`; `literature/ui/templates/cotton/literature/abstract_fold.html` (`<c-literature.abstract-fold>`), `complete_record.html` (`<c-literature.complete-record>`), `copy_button.html` (`<c-literature.copy-button>`), `detail_actions.html` (`<c-literature.detail-actions>`)
- `literature/ui/static/literature/reference-page.js` (`literatureCopy`)
- Tests: `tests/test_ui/test_views.py` (`TestItemDetailView`, `TestReferencePageVenueLinks`, `TestItemDetailViewQueries`, `TestWriteLinksFollowPermission`), `tests/test_ui/test_reference_page.py`, `tests/test_ui/test_contributors.py`, `tests/test_ui/test_dates.py`, `tests/test_ui/test_links.py`
- Docs: `docs/ui/catalogue.md` ("Read a reference"), `docs/reference/api/ui.md` (`literature.ui.reference_page`, `literature.ui.dates` and `literature.ui.links`), and `docs/adr/0015-a-reference-page-is-addressed-by-primary-key.md`
