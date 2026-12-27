# FS-011: Citing and exporting a reference

**Serves**: G8 (Render citations and bibliographies through a downstream CSL processor), G4 (Offer a full front end as an opt-in app built on django-mvp)

A reader on a reference's page wants to cite it and to get it into their own reference manager. A citation bar along the foot of the window draws the reference in one of seven styles (APA, Chicago author-date, Harvard, MLA, IEEE, Vancouver and Nature), with its in-text form such as "(Vaswani et al., 2017)" or "[1]", and copies either with one click, the citation keeping its italics when pasted into a word processor. A reader starts in APA; a signed-in reader's chosen style is kept with their preferences, so every reference page opens in it and django-mvp's preferences page offers it. The bar folds to its header, and the browser remembers whether it is open. An Export list in the page's sidebar downloads the reference as BibTeX, RIS or CSL JSON, named after its citation key, each read back by the package's own imports. Citations are formatted on the server by citeproc-py with style files the package ships, in the site's language where a CSL locale exists, so the page arrives with its citation drawn, works without JavaScript for reading and downloading, and sends nothing to any other site. A reference's own text never runs as markup. A developer can put the same bar on a page of their own and format a reference in any of the seven styles from code.

## User stories

### US-1 — A reader copies a reference's citation in the style they need — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reader on a reference's page with no style remembered, **When** the page loads, **Then** the citation bar shows the reference formatted in APA, with a button that copies it, and its in-text form with a button of its own.
2. **Given** a reader on a reference's page, **When** they choose another of the seven styles, **Then** the citation and the in-text form are redrawn in that style without the page reloading.
3. **Given** a citation in a style that sets part of it in italics, **When** the reader copies it and pastes it into a document that accepts formatted text, **Then** the italics are kept; pasted where only plain text is accepted, it arrives as the same citation in plain text.
4. **Given** a reader copies the citation or the in-text form, **When** the copy succeeds, **Then** the page confirms it in a message a screen reader announces politely.
5. **Given** a numbered style (IEEE, Vancouver or Nature), **When** the reader copies the citation, **Then** it carries no list number, and the in-text form is the style's number.
6. **Given** a style with no in-text form for this reference, **When** it is chosen, **Then** no in-text form is shown and nothing offers to copy one.
7. **Given** a reference holding only some of its details (no contributors, no date, or a date held only as text), **When** it is formatted, **Then** the citation is drawn from what it holds, in every one of the seven styles.
8. **Given** a style that cannot format this reference, **When** it is chosen, **Then** the bar says the citation could not be drawn in that style, offers nothing to copy for it, and another style can still be chosen.
9. **Given** a reference whose title holds markup, such as a script tag, **When** it is formatted, **Then** the markup is shown as text and runs nothing; only the formatting a style adds (italic, bold, superscript, subscript, small caps) is drawn.
10. **Given** a site running in a language for which a CSL locale ships, **When** a citation is drawn, **Then** the style's connecting words ("and", "et al.", "Retrieved from") are in that language, unless the style fixes its own. **Given** a language with no locale, **Then** they are in US English.
11. **Given** a signed-in reader who chooses a style, **When** they open another reference's page, reload, or sign in from another browser, **Then** that style is already chosen.
12. **Given** a signed-in reader on django-mvp's preferences page, **When** they open it, **Then** their citation style is among their preferences under "Citations", and choosing another there changes the style every reference page opens in.
13. **Given** a reader who is not signed in, **When** they choose a style, **Then** it applies on this page, nothing is stored for them, and the next reference page opens in APA.
14. **Given** a signed-in reader whose stored style is not one of the seven, **When** a reference page opens, **Then** it opens in APA.
15. **Given** a reader on any reference page, **When** they fold the bar, **Then** only its header remains, and it stays folded on the next reference page and after a reload in that browser until they open it again; opening it is remembered the same way.
16. **Given** a browser with nothing remembered for the bar, **When** a reference page opens, **Then** the bar is open on a wide screen and folded on a phone.
17. **Given** a keyboard or screen reader user, **When** they reach the bar's header, **Then** they can open and fold it from the keyboard, and whether it is open is announced.
18. **Given** a long reference page, **When** the reader scrolls, **Then** the bar stays at the foot of the window, and the end of the page's content is not hidden behind it.
19. **Given** a browser without JavaScript, **When** a reference page opens, **Then** the citation and the in-text form are shown in the reader's style.

### US-2 — A reader downloads a reference for their reference manager — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reader on a reference's page, **When** they look at its sidebar, **Then** an Export list offers BibTeX, RIS and CSL JSON, and it is the only place on the page that offers a download.
2. **Given** a reader chooses one of the three, **When** the download completes, **Then** the browser saves a file in that format holding this one reference, named after its citation key with `.bib`, `.ris` or `.json`, and the page confirms it in a message a screen reader announces.
3. **Given** a CSL JSON download, **When** it is imported back into the catalogue, **Then** the new reference's CSL JSON is equivalent to the original's, as far as the package's round trip promises (FS-002). It carries the citation key, and an identifier type with no field of its own stays under `custom`.
4. **Given** a BibTeX or RIS download, **When** it is read by the package's own BibTeX or RIS import (FS-004, FS-005), **Then** the entry is accepted with the reference's type, its title, its contributors in credited order and its year.
5. **Given** a citation key holding characters a file name cannot carry, **When** the reference is downloaded, **Then** the file name is made safe, and it is `reference` with the extension when nothing usable is left.
6. **Given** a reader who is not signed in, or a browser without JavaScript, **When** they use the Export list, **Then** every download works.
7. **Given** an address asking for any other kind of file, or for a reference that does not exist, **When** it is requested, **Then** the answer is a not-found.

### US-3 — A developer shows the citation bar on a page of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a page of the developer's own showing one reference, with `<c-literature.preview-bar>` in its `app.footer` block given `citation`, `style`, `styles`, `citation_url` and `style_url`, `<c-literature.toasts>` beside it and `literature/citation.js` loaded, **When** it is rendered, **Then** it draws the bar the reference page draws, redrawing the citation from `citation_url` when the style changes and posting the chosen style to `style_url`.
2. **Given** `STYLES`, `CitationFormatter().format(csl, style, language)` from `literature.ui.citations`, `CitationPreferences.style_for(user)` from `literature.ui.preferences`, and the routes `literature:item-citation` and `literature:citation-style`, **When** the developer fills the bar's attributes from them, **Then** the bar opens in the reader's style and remembers a signed-in reader's choice.
3. **Given** `literature:item-citation` for a stored reference and `?style=` one of the seven, **When** it is requested, **Then** it answers JSON holding the style, the entry as HTML and as text, the in-text form as HTML and as text (or `null`) and whether the style could draw it, to anyone who can open the reference page. **Given** any other style, **Then** the answer is a 400, and for a missing reference a 404.
4. **Given** `literature:citation-style` posted a `style`, **When** the user is signed in and the style is one of the seven, **Then** it is stored with their preferences and the answer is a 204. **Given** a user who is not signed in, **Then** nothing is stored. **Given** another style, **Then** the answer is a 400; a post without a CSRF token is refused, and only a post is answered.
5. **Given** `<c-literature.preview-card>` with the same attributes and `rail`, **When** it is rendered, **Then** it draws the same preview as a card for a side column.

### US-4 — A developer formats a reference in one of the seven styles from code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a reference as CSL JSON and one of the seven styles in `STYLES`, **When** the developer calls `CitationFormatter().format(csl, style, language)`, **Then** it returns a `Citation` holding the entry and the in-text form, each as HTML and as plain text, the in-text form `None` when the style has none.
2. **Given** a reference the style cannot draw, or one the processor raises on, **When** it is formatted, **Then** the answer is `None`, not an error. **Given** a style outside the seven, **Then** `ValueError` is raised.
3. **Given** a type the style has no rule for, such as a classic in Chicago author-date, **When** it is formatted, **Then** it is tried once as its CSL parent type (a classic as a book) before the answer is `None`.
4. **Given** text in the reference holding `<`, `>` or `&`, **When** it is formatted, **Then** it comes out as text, and output holding any tag a style could not have written is refused with `None`.
5. **Given** a Django language code, **When** the developer calls `locale_for(code)`, **Then** it returns the shipped CSL locale matching it exactly, ignoring case, a bare code's main dialect (`de` as de-DE, `en` as en-US), or en-US when none ships.

## Behaviour

### The bar on the reference page

- `ItemDetailView.get_context_data` (`literature/ui/views.py`) reads the reader's style with `CitationPreferences.style_for` and formats `to_csl_json(item)` in it with `CitationFormatter().format(…, get_language())`, adding `citation`, `style`, `styles` (`STYLES`), `citation_url` (`literature:item-citation`) and `style_url` (`literature:citation-style`). `item_detail.html` draws `<c-literature.preview-bar>` and `<c-literature.toasts>` in the `app.footer` block, replacing django-mvp's own footer row, and loads `literature/citation.js` (FS-009).
- `<c-literature.preview-bar>` (`preview_bar.html`) draws `<c-literature.preview-card>` (`preview_card.html`) inside django-mvp's `c-layout.footer`, sticky at the foot of the window. The card carries the style, the entry and the in-text form, each as HTML and as text, and the two addresses as data attributes. Its header ("Preview") is a button with `aria-expanded`, opened and folded by pointer, Enter or Space, and holds the style list. The citation sits in a region announced politely; when the style cannot draw it the card says "This style could not be drawn." and draws no copy button. The in-text row is drawn only when there is an in-text form.
- `literature/ui/static/literature/citation.js` registers `literatureCitation` and `literatureToasts` with Alpine. It reads the open state from local storage (`literature.preview.open`), open by default at 1024 px and wider, and stores each change. A change of style posts it to the style address (each post waits for the one before, and a failed one is ignored) and fetches the citation in the new style from the citation address, showing a skeleton while it waits and the failure message when the answer says the style could not draw it. Copy writes the entry as `text/html` and `text/plain` together through `ClipboardItem` where the browser supports it, else plain text, else a hidden text area; the in-text form is copied as plain text. Each copy, and each click on an Export link, sends a message to the toast list, which shows it for a moment in a region announced politely.
- The bar's own look is a handful of `literature-preview-*` classes defined in `literature/ui/tailwind/index.css`; a long citation, such as one with forty or more contributors in a style that names them all, scrolls within the bar (`literature-preview-citation`) rather than growing it. The daisyUI parts are django-mvp's components (`c-button`, `c-form.select`, `c-toast`, `c-alert`, `c-skeleton`, `c-icon`, `c-layout.footer`).

### Formatting

- `CitationFormatter.format` (`literature/ui/citations.py`) drops blank values, swaps `<`, `>` and `&` in every string for private-use characters (`make_inert`), and gives a missing id and type a default. It parses the style file from `literature/ui/static/literature/styles/` with the locale `locale_for` picks, unless the style sets its own `default-locale`, and runs citeproc-py once for the entry and the in-text form. An empty result is retried with the type's parent from `PARENT_TYPES`; any exception is logged and gives `None`. The stand-ins come back as `&lt;`, `&gt;` and `&amp;` (`restore`), and the output is refused unless `is_safe` finds only `i`, `b`, `sup`, `sub` and a span carrying only small caps. A numbered style (`NUMBERED`) loses its leading list number. `plain` gives the text.
- The formatter installs its own `StyleText`, `StyleSubstitute`, `StyleDate` and `StyleName` elements in each parse and adjusts the parsed copy (`adjust`, `polish`), so every style and reference follows the CSL rules citeproc-py leaves out: punctuation inside a closing quote where the locale says so, curly apostrophes inside words, the locale's date delimiter, one full stop after "et al.", a label's title case, a substituted title written once, names a style says not to initialise written in full, a literal date drawn only by the year part, date ranges in the locale's order, and title case by the specification's stop words (`TitleCase`, `stop-words.json`). The installed citeproc-py and the shipped style files are never changed.
- The seven style files come unchanged from the CSL project, with their licence (CC BY-SA 3.0) in `literature/ui/static/literature/styles/README.md` beside them, and ship in the wheel. Formatting, the locales and the styles come from the site itself; nothing is fetched from another host.

### Remembering the style

- `CitationPreferences` (`literature/ui/preferences.py`) registers the `citation` group, "Citations", with one field, `style`, choosing from `STYLES`, initially APA, on the project's user model through django-object-preferences; django-mvp's preferences page shows every registered group. `style_for` returns the stored style for a signed-in user when it is one of the seven, and APA otherwise.
- `CitationStyleView` (`literature:citation-style`) takes a POST with a CSRF token. A style outside the seven is a 400. For a signed-in user it changes and saves `user.preferences["citation"]`; a failed save is not caught. It answers 204.

### The citation as JSON

- `ItemCitationView` (`literature:item-citation`, `<int:pk>/citation/`) answers a GET. A style outside the seven is a 400 and a missing reference a 404. `CitationAnswerView.answer` returns `style`, `html`, `text`, `in_text`, `in_text_html` and `drawn`. Like the reference page, it asks for no permission. The editor's preview of a reference not saved yet posts to `ItemCitationDraftView` (`literature:item-citation-draft`), which answers in the same shape (FS-012) and asks for the add or the change permission (FS-006).

### Downloads

- The Export list in `item_detail.html`'s sidebar links the three kinds to `literature:item-export` (`<int:pk>/export/<str:kind>/`), each an ordinary link carrying its confirmation message.
- `ItemExportView.get` is a 404 for a kind outside `ItemExport.kinds()` (`bibtex`, `ris`, `csl-json`) and for a missing reference, and answers the file as an attachment with `content_disposition_header`, named by `ItemExport.file_name`: the citation key made safe by `get_valid_filename`, a leading dot dropped and dots kept out of the extension's place, else `reference`, with `.bib`, `.ris` or `.json`. Content types are `application/x-bibtex`, `application/x-research-info-systems` and `application/json`. It asks for no permission.
- `literature/ui/exports.py` writes each kind from `to_csl_json(item)`. `write_csl_json` writes a one-element list, keeping non-ASCII text. `write_bibtex` writes the entry by hand as the reverse of the BibTeX import's mapping: the type from `BIBTEX_TYPES` (else `misc`), the cite key made valid (`bibtex_key`), characters the reader would misread escaped (`escape_bibtex`, a brace as a numeric character reference), the capitalised words of a title and book title in braces apart from the first and the first after a colon (`protect_capitals`), authors and editors in credited order, the container in the field its type reads (`bibtex_container_field`), and the year, month, full date and access date (`bibtex_dates`), a range by its start. `write_ris` writes the reverse of the RIS import's mapping: the type from `RIS_TYPES` (else `GEN`), each value on one line, names in credited order (translators where the reader gives them a tag), dates as `2017/12/4/`, `1998/4//` or `2017///`, a conference paper's proceedings in `C3`, lines ending in carriage return and line feed, closed by `ER`.

### Translation

- The bar's words ("Preview", "Copy", "Copied", "In text", "This style could not be drawn.", the copy and download messages), the style labels that are words (Chicago, Harvard, Vancouver, Nature), the preference group and field labels and the Export list are translatable.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's planning notes: [planning-notes.md](planning-notes.md).

- **Citations are formatted on the server by citeproc-py** (ADR 0040). citeproc-js, which a browser formatter would need, is licensed CPAL-1.0 or AGPL-3.0, and CPAL would oblige every site to show an attribution notice. Formatting on the server also lets the page arrive with its citation drawn.
- **Seven styles, APA first.** The style files ship in the package with their CC BY-SA 3.0 licence.
- **Anyone who can read the reference page can cite and export it.** A signed-in reader's style is one of their preferences; a reader who is not signed in is not remembered.
- **Whether the bar is open is the browser's**, not a stored preference: it is how the page is laid out.
- **A reference's text never runs as markup.** It is made inert before formatting, and the output is checked against the few tags a style writes.
- **Citations follow the site's language** where a CSL locale for it ships, US English otherwise.
- **The formatter fills gaps in citeproc-py on its own parse**, never by changing the installed processor or the style files.
- **Downloads are written inside the web interface**, each the reverse of the matching import, so the package reads its own files back. They are named after the citation key and are not renamed when two keys clash.
- **Nothing leaves the site.** No request is made to another host while citing or exporting.

## Out of scope

- The reference page the bar and the Export list sit on: FS-009. Who may read it: FS-006.
- The editor's live citation, which draws the same preview for an unsaved reference: FS-012. The find box's results drawn as citations: FS-013.
- Converting to and from CSL JSON and its round trip: FS-002. Reading BibTeX and RIS: FS-004, FS-005.
- Exporting a list of references (a search, a contributor's references, the whole catalogue): not specified.
- Styles beyond the seven, and a reader choosing a citation language other than the site's: not specified.
- Offering the BibTeX and RIS writers to developers as a public API beside the import formats: not specified.

## Code

- `literature/ui/citations.py` (`CitationFormatter` with `locale_for`, `format`, `parse`, `install`, `adjust`, `polish`, `run`; `Citation`, `STYLES`, `NUMBERED`, `PARENT_TYPES`, `STYLES_PATH`, `STOP_WORDS_PATH`, `make_inert`, `drop_blanks`, `restore`, `is_safe`, `plain`, `TitleCase`, `StyleText`, `StyleSubstitute`, `StyleDate`, `StyleName`)
- `literature/ui/exports.py` (`ItemExport` with `kinds`, `write`, `file_name`; `write_bibtex`, `write_ris`, `write_csl_json`, `BIBTEX_TYPES`, `RIS_TYPES`, `GENERIC_NAME`, `escape_bibtex`, `protect_capitals`, `bibtex_key`, `bibtex_names`, `bibtex_container_field`, `bibtex_dates`, `ris_value`, `ris_name`, `ris_date`, `ris_lines`)
- `literature/ui/preferences.py` (`CitationPreferences` with `style_for`; `DEFAULT_STYLE`)
- `literature/ui/views.py` (`ItemDetailView.get_context_data`, `CitationAnswerView`, `ItemCitationView`, `CitationStyleView`, `ItemExportView`)
- `literature/ui/urls.py` (`literature:item-citation`, `literature:citation-style`, `literature:item-export`)
- Templates: `literature/ui/templates/cotton/literature/preview_bar.html` (`<c-literature.preview-bar>`), `preview_card.html` (`<c-literature.preview-card>`), `toasts.html` (`<c-literature.toasts>`); the bar and the Export list in `literature/ui/templates/literature/ui/item_detail.html`
- `literature/ui/static/literature/citation.js` (`literatureCitation`, `literatureToasts`); `literature/ui/static/literature/styles/` (the seven `.csl` files, `stop-words.json`, `stop-words-LICENSE.txt`, `README.md`); the `literature-preview-*` classes in `literature/ui/tailwind/index.css`
- `pyproject.toml` (citeproc-py and django-object-preferences in the `ui` extra, and their `deptry` module names)
- Tests: `tests/test_ui/test_citations.py`, `tests/test_ui/test_exports.py`, `tests/test_ui/test_preferences.py`, `tests/test_ui/test_views.py` (`TestItemCitationView`, `TestCitationStyleView`, `TestTheCitationArrivesDrawn`, `TestWhatTheBarOffersToCopy`, `TestTheBarsPlaceOnThePage`, `TestTheScriptsHooks`, `TestItemExportView`, `TestTheExportList`), `tests/test_ui/test_packaging.py` (the style files in the wheel), `tests/test_ui/test_templates.py` (`TestOwnClasses`)
- Docs: `docs/ui/catalogue.md` ("Cite a reference", "Export a reference"), `docs/ui/displaying.md` ("Show the citation bar on your own page"), `docs/ui/installation.md` (the `ui` extra's citeproc-py and django-object-preferences, "Licence of the citation styles"), `docs/reference/api/ui.md` (`literature.ui.citations`, `literature.ui.exports`, `literature.ui.preferences`), and `docs/adr/0040-citations-are-formatted-on-the-server-by-citeproc-py.md`
