# Feature Specification: Cite and Export a Reference

**Feature Branch**: `014-cite-and-export`

**Created**: 2026-12-14

**Status**: Draft

**Serves**: G8 (render citations and bibliographies through a downstream CSL processor) · G4 (a full front end as an opt-in app built on django-mvp) · advances roadmap item R7 for a single reference · Issue #217

**Input**: A reader on a reference's page wants three things first: where to read it, how to cite it, and how to get it into their own reference manager. Today the page shows the stored record and offers none of the last two. A reader should be able to copy the reference's citation in the style they need (APA, Chicago author-date, Harvard, MLA, IEEE, Vancouver or Nature), and its in-text form such as "(Vaswani et al., 2017)" or "[1]", with one click, keeping italics when pasted into a word processor. A signed-in reader's chosen style should be remembered on every reference page. A reader should also be able to download the reference as BibTeX, RIS or CSL JSON. The look is settled on the prototype in #213 (branch `prototype-reference-pages`).

## Clarifications

### Session 2026-12-14 — intake

- Q: Who is this for, and what do they do? → A: Anyone who can open a reference's page, signed in or not. Today that is anyone: the reference page asks for no permission. They copy the reference's citation in one of seven styles, or its in-text form, or download the reference as a file for a reference manager.
- Q: Where does the citation appear? → A: In a preview bar along the foot of the window on the existing reference page, as on the prototype. It holds the style choice, the formatted citation with a copy button, and the in-text form with its own copy button. It is the only place on the page a citation is copied from.
- Q: Where are the downloads? → A: In an "Export" list in the reference page's existing sidebar, offering BibTeX, RIS and CSL JSON. It is the only place on the page they appear.
- Q: Which styles, and which one does a reader start in? → A: APA 7th edition, Chicago author-date, Harvard (Cite Them Right), MLA, IEEE, Vancouver and Nature, in that order. A reader with no remembered choice starts in APA.
- Q: Whose choice is remembered, and where? → A: A signed-in reader's, as one of their own preferences, so it follows them to every reference page, to another browser and to another device. Because it is one of their preferences, it can also be changed on the preferences page django-mvp already gives every signed-in person. A reader who is not signed in can switch styles on the page, and the choice is not kept.
- Q: Does the bar stay open? → A: The reader can fold it to its header and open it again. The browser remembers whether it was open, across pages and reloads, for that browser only. With nothing remembered it starts open on a wide screen and folded on a phone.
- Q: What is a style "copied with italics"? → A: The copy carries the citation as formatted text as well as plain text, so a word processor that accepts formatted text keeps the style's italics, and anywhere else receives the plain text.
- Q: Is the full reference page redesign part of this? → A: No. The title block, "Find it", the completion prompt and the related lists are issue #222, a later pull request. This feature adds the preview bar and the Export list to the page as it stands. The editor's use of the preview bar is issue #223.

### Session 2026-12-14 — clarification scan

Resolved from the intake context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: What does a numbered style copy? → A: Numbered styles (IEEE, Vancouver, Nature) number a reference list. One copied reference carries no list number; its in-text form is the number, such as "[1]".
- Q: What happens when a style has no in-text form, or a reference cannot be formatted in a style? → A: A style with no in-text form shows none, and nothing offers to copy one. A reference the style cannot format says so in the bar, in place of the citation; the other styles and the downloads still work.
- Q: What name does a downloaded file take? → A: The reference's citation key with the format's usual extension, made safe as a file name. A citation key that leaves nothing usable falls back to a generic name.
- Q: Does a reference's own text ever run as markup? → A: No. A title holding text that looks like markup appears as that text. Only the inline formatting the CSL specification defines for rich text (italic, bold, superscript, subscript, small caps) is drawn as formatting.
- Q: Where is a citation formatted? → A: On the server, by citeproc-py, the processor the constitution already names, with the seven CSL style files the package ships. The reference page arrives with the citation already formatted in the reader's style; switching style asks a view of `literature.ui` for the citation in the new style. citeproc-js, which a browser formatter would need, is licensed CPAL-1.0 or AGPL-3.0, and CPAL requires every site running it to display an attribution notice, a duty this MIT package would pass on to every project using it.
- Q: Does citing or exporting contact anyone? → A: No. The formatter, the seven styles and everything a download needs come from the site itself. Nothing is sent to an outside service, which keeps the README's statement that the package does not talk to external registries at runtime.
- Q: What language are citations written in? → A: The site's active language, where the style allows it and a CSL locale for that language exists; US English otherwise. The connecting words a style writes ("and", "et al.", "Retrieved from") come from that locale. The page's own text around the citation is translated as usual.
- Q: Does the page need JavaScript? → A: No, to read the citation in the reader's style and to download. Switching style without reloading, and copying with one click, need it.
- Q: What happens when saving a signed-in reader's choice fails? → A: The new style still applies on the page. The next page opens in the last style that was saved.
- Q: What does a stored choice that is no longer one of the seven do? → A: The reader starts in APA, as if nothing were stored.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A reader copies a reference's citation in the style they need (Priority: P1)

A reader on a reference's page picks a citation style, sees the reference formatted in it, and copies the citation, or its in-text form, with one click. A signed-in reader finds the style they last chose already picked on every reference page.

**Why this priority**: Citing is the reason most readers open a reference's page. It is the whole of what the issue asks for apart from the downloads, and the preview bar it builds is reused by the reference page redesign and the editor.

**Independent Test**: Open any reference's page in the demo, switch through the seven styles, copy the citation and the in-text form, and paste each into a document that accepts formatted text.

**Acceptance Scenarios**:

1. **Given** a reader on a reference's page with nothing remembered, **When** the page loads, **Then** the preview bar shows the reference formatted in APA, with a control to copy it, and the reference's in-text form with its own control to copy it.
2. **Given** a reader on a reference's page, **When** they choose another of the seven styles, **Then** the citation and the in-text form are redrawn in that style without the page reloading.
3. **Given** a citation in a style that sets part of it in italics, **When** the reader copies it and pastes it into a document that accepts formatted text, **Then** the pasted citation keeps those italics; pasted where only plain text is accepted, it arrives as the same citation in plain text.
4. **Given** a reader copies the citation or the in-text form, **When** the copy succeeds, **Then** the page confirms it in a way a screen reader announces.
5. **Given** a numbered style (IEEE, Vancouver or Nature), **When** the reader copies the citation, **Then** the copy carries no list number, and the in-text form is the style's number.
6. **Given** a style with no in-text form for this reference, **When** it is chosen, **Then** no in-text form is shown and nothing offers to copy one.
7. **Given** a reference holding only some of its details (no contributors, no date, or a date held only as text), **When** it is formatted, **Then** the citation is drawn from what the reference holds, in every one of the seven styles.
8. **Given** a style cannot format this reference, **When** it is chosen, **Then** the bar says the citation could not be drawn in that style, offers nothing to copy for it, and another style can still be chosen.
9. **Given** a signed-in reader who chooses a style, **When** they open another reference's page, sign in from another browser, or reload, **Then** that style is already chosen.
10. **Given** a signed-in reader on django-mvp's preferences page, **When** they open it, **Then** their citation style is among their preferences, and choosing another there changes the style every reference page opens in.
11. **Given** a reader who is not signed in, **When** they choose a style, **Then** it applies on this page, and the next reference page opens in APA.
12. **Given** a reader on any reference page, **When** they fold the preview bar, **Then** only its header remains, and the bar stays folded on the next reference page and after a reload in that browser, until they open it again; opening it is remembered the same way.
13. **Given** a browser with no remembered state for the bar, **When** a reference page opens, **Then** the bar is open on a wide screen and folded on a phone.
14. **Given** a keyboard or screen reader user, **When** they reach the bar's header, **Then** they can open and fold it from the keyboard, and its open or folded state is announced.
15. **Given** a long reference page, **When** the reader scrolls, **Then** the preview bar stays at the bottom edge of the window, and no part of the page's own content is left hidden behind it at the end of the page.

---

### User Story 2 - A reader downloads a reference for their reference manager (Priority: P2)

A reader on a reference's page downloads the reference as BibTeX, RIS or CSL JSON, to bring it into Zotero, Mendeley, EndNote or any other reference manager.

**Why this priority**: The second of the reader's two missing needs. It shares the formatter User Story 1 ships, so it comes second.

**Independent Test**: Open any reference's page in the demo, download each of the three files, and read each back through the package's own import.

**Acceptance Scenarios**:

1. **Given** a reader on a reference's page, **When** they look at the page's sidebar, **Then** an Export list offers BibTeX, RIS and CSL JSON.
2. **Given** a reader chooses one of the three, **When** the download completes, **Then** the browser saves a file in that format holding this one reference, named after its citation key with the format's usual extension, and the page confirms it in a way a screen reader announces.
3. **Given** a CSL JSON download, **When** it is imported back into the catalogue, **Then** the new reference's CSL JSON is equivalent to the original's, to the extent the package's round-trip guarantee covers.
4. **Given** a BibTeX or RIS download, **When** it is read by the package's own BibTeX or RIS import, **Then** the entry is accepted, with the reference's title, its contributors in credited order and its year.
5. **Given** a reference whose citation key holds characters a file name cannot carry, **When** it is downloaded, **Then** the file name is made safe, and falls back to a generic name when nothing usable is left.
6. **Given** a reader who is not signed in, **When** they use the Export list, **Then** every download works exactly as it does for a signed-in reader.

---

### Edge Cases

Each checked against `main` or the prototype as noted in `research.md`, *Assumptions checked*.

- The reference page on `main` asks for no permission, so a reader who is not signed in sees the preview bar and the Export list (User Story 1 scenario 11, User Story 2 scenario 6).
- `Item.title` may be blank on `main`. A reference with no title is still formatted from what it holds (User Story 1 scenario 7).
- `to_csl_json` places identifier types it does not know under `custom`. The CSL JSON download keeps them there; BibTeX and RIS carry what their own formats hold.
- A stored title containing `<script>` or other markup is shown as text in the citation and is never run (FR-008).
- A reference with forty or more contributors: the citation follows the style's own rule for shortening the list, and the bar keeps the page usable by scrolling the citation within it rather than growing to cover the window.
- Two references sharing one citation key (allowed on `main`, ADR 0023) download to files of the same name; nothing renames them, and the browser handles the clash as it does for any download.
- A signed-in reader whose stored style is not one of the seven starts in APA.
- Saving a signed-in reader's choice fails: the style still applies on the page; the next page opens in the last style saved.
- Without JavaScript, the page shows the citation in the reader's style and every download works; switching style and one-click copying are what need it.
- django-mvp's own footer row is replaced on the reference page by the preview bar, so the bar rests on the bottom edge of the window rather than above an empty footer.

## Requirements *(mandatory)*

### Functional Requirements

**Citing (User Story 1)**

- **FR-001**: The reference page MUST show a preview bar along the foot of the window, holding a choice of citation style, the reference formatted in the chosen style with a control that copies it, and the reference's in-text form in that style with a control that copies it.
- **FR-002**: The styles offered MUST be exactly these seven, in this order: APA 7th edition, Chicago author-date, Harvard (Cite Them Right), MLA, IEEE, Vancouver and Nature. APA is the style a reader starts in when no choice is remembered.
- **FR-003**: Citations MUST be formatted on the server by citeproc-py, from the reference's CSL JSON as `to_csl_json` produces it, using the CSL style files the package ships. The reference page MUST arrive with the citation and the in-text form already formatted in the reader's style. Changing the style MUST redraw both without reloading the page, by asking the formatting view (FR-026) for the new style.
- **FR-004**: Copying a citation MUST place it on the clipboard both as formatted text, keeping the style's italics and other inline formatting, and as plain text; where the browser cannot write formatted text, the plain text MUST still be copied.
- **FR-005**: A copied citation in a numbered style MUST carry no list number. A style with no in-text form for the reference MUST show none and offer nothing to copy for it.
- **FR-006**: A reference the chosen style cannot format MUST be reported in the bar in place of the citation, with nothing offered to copy for that style, while every other style and every download stays usable.
- **FR-007**: Every copy and every download MUST be confirmed to the reader in a way assistive technology announces politely.
- **FR-008**: No text held in a reference MAY run as markup on the page. Only the inline rich-text formatting the CSL specification defines (italic, bold, superscript, subscript, small caps) MAY be drawn as formatting; anything else in a reference's text MUST appear as text.
- **FR-009**: A signed-in reader's chosen style MUST be stored as one of their preferences, in a preference group named `citation` with one field, `style`, registered for the user model through django-object-preferences. A change of style on any reference page MUST be saved for the signed-in reader making it and for no one else, and only when it is one of the seven.
- **FR-010**: Every reference page a signed-in reader opens MUST start in their stored style. A stored value that is not one of the seven MUST be treated as nothing stored.
- **FR-011**: The `citation` group MUST appear on django-mvp's preferences page for every signed-in person, with no setup beyond what `literature.ui` already requires of a project.
- **FR-012**: A reader who is not signed in MUST be able to switch styles on the page; nothing MAY be stored for them.
- **FR-013**: The bar MUST fold to its header and open again from anywhere on its header, by pointer and by keyboard, announcing whether it is open. Whether it is open MUST be remembered in the browser (local storage) across pages and reloads. With nothing remembered, it MUST start open on a wide screen and folded on a phone.
- **FR-014**: The bar MUST be drawn in django-mvp's footer slot, the base template's `app.footer` block, and stay at the bottom edge of the window as the page scrolls, without covering the end of the page's content.
- **FR-015**: The preview bar MUST be a Cotton component under `literature/ui/templates/cotton/literature/`, so the reference page redesign (#222) and the editor (#223) draw the same bar. The citation formatting, copying and downloading MUST be one static module shipped by `literature.ui`, reusable by those pages and by the lookup feature (#218).

**Downloading (User Story 2)**

- **FR-016**: The reference page's sidebar MUST carry an Export list offering BibTeX, RIS and CSL JSON downloads of the reference. It is the only place on the page the downloads appear.
- **FR-017**: Each download MUST be served by a view of `literature.ui` from the same CSL JSON the citation is formatted from: CSL JSON as that data, as a one-element list; BibTeX and RIS written on the server from it, in a form the package's own BibTeX and RIS formats read back. The CSL JSON MUST carry the reference's `citation-key`; the BibTeX title and book title MUST carry each capitalised word in braces, except the first word and the first after a colon, so a reference manager does not lower-case them; the RIS dates MUST be written as `YYYY/M/D/`, with the month and day left empty where the date has none. Each download MUST work as an ordinary link, without JavaScript.
- **FR-018**: A downloaded file MUST be named after the reference's citation key, made safe as a file name, with the format's usual extension (`.bib`, `.ris`, `.json`), falling back to a generic name when the key leaves nothing usable.

**Across the feature**

- **FR-019**: Citing and exporting MUST contact no service outside the site.
- **FR-020**: The seven CSL style files MUST ship inside the package with their attribution and licence (CC BY-SA 3.0, from the CSL project) beside them.
- **FR-021**: Every text the feature shows, including confirmations, the folded and failure states, the style names that are words, and the Export list, MUST be translatable (Article VIII). The citation itself MUST be written in the site's active language where the style allows it and a CSL locale for that language exists, and in US English otherwise.
- **FR-022**: Without JavaScript, the reference page MUST show the citation and the in-text form in the reader's style, and every download MUST work; the rest of the page MUST render as it does today.
- **FR-023**: citeproc-py and django-object-preferences MUST be declared as direct dependencies of the `ui` extra, each with its justification, so `deptry` passes (Article VII): citeproc-py because it is the citation processor the constitution names, BSD-licensed and asking nothing of a site that runs it; django-object-preferences because it is the route django-mvp already uses for preferences. The core MUST gain no dependency.
- **FR-024**: The download view MUST be readable by whoever may read the reference page, MUST answer only BibTeX, RIS and CSL JSON, and MUST refuse any other format.
- **FR-025**: The demo's reference pages MUST show the preview bar and the Export list (Article XII), and the documentation for the reference page and for installing the UI MUST describe citing, exporting, the stored preference and the style files' licence (Article VI).
- **FR-026**: `literature.ui` MUST offer one formatting view, the single place a page asks for a citation: given a stored reference and one of the seven styles, it answers the citation as formatted text and as plain text, and the in-text form. It MUST be readable by whoever may read the reference page, and MUST refuse a style outside the seven. The reference page uses it here; the editor (#223) and the add page (#218) ask the same view for their previews, so its interface MUST leave room for them to send an unsaved reference's CSL JSON without changing what it answers.

### Key Entities

- **Citation style preference**: one preference group, `citation`, with one field, `style`, holding one of the seven style identifiers, stored on the signed-in person's user record through django-object-preferences. No new table and no migration in this package.
- **Reference (`Item`)**: unchanged. Its CSL JSON, as `to_csl_json` gives it, is what is formatted and downloaded.

## Rules this changes

None. Every line below was read against the stories and holds as written.

- **CONSTITUTION.md, *Architecture & stack constraints*, "Citation rendering"**: "`citeproc-py` or a governance-approved equivalent; bundled CSL style files are attributable to the CSL project and licensed accordingly." Followed: citations are formatted by citeproc-py, and the style files carry their attribution (FR-020).
- **CONSTITUTION.md, *Article V — Security & data-safety***: "Values rendered into output are escaped through Django's template layer." Followed: a reference's text is made inert before citeproc-py formats it and the formatted result is checked against the few tags a style writes, so the template layer receives only text and those tags (FR-008, D9).

- **README.md, *Scope & philosophy***, "Not a citation renderer in the core … added over time through a downstream CSL processor, never baked into the store." Holds: formatting happens in `literature.ui`, and the core is untouched.
- **README.md, *Scope & philosophy***, "Not an external-registry client." Holds: nothing in this feature contacts an outside service (FR-019).
- **README.md, *Scope & philosophy***, tie-break 2, "The core stays UI-free." Holds: the formatter, the styles and the preference live in `literature.ui` and its `ui` extra.
- **CONSTITUTION.md, *Architecture & stack constraints*, "UI"**: further front-end packages go in the `ui` extra under Article VII and through django-mvp's own integration where one exists. Followed: citeproc-py and django-object-preferences join the `ui` extra with their justifications (FR-023), and the preference goes through django-object-preferences, django-mvp's route for preferences.
- **CONSTITUTION.md, *Article III — Anti-Abstraction***: the preview bar is a component from the start because its second and third uses are in #222 and #223, specified together from the same prototype, which the article counts as present.
- **docs/adr/0013**, "No copyleft fixture enters this package": its decision covers test fixtures; the style files are package files, not fixtures. Its consequence that a vendored file's licence is checked and recorded next to it is followed (FR-020).
- **GOALS.md**: G8 is served as written; no goal changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every reference in the demo's seed data formats in all seven styles, with no style reporting that it could not be drawn.
- **SC-002**: On a demo reference page, a reader copies the citation in each of the seven styles with one action each, and the copied formatted text carries the italics the style sets.
- **SC-003**: A signed-in reader who chooses a style finds it already chosen on a different reference page, after a reload, and in a second browser session signed in as the same person; a reader who is not signed in finds APA on the next page.
- **SC-004**: The CSL JSON download of every reference in the demo's seed data, imported back, yields equivalent CSL JSON under the package's round-trip guarantee.
- **SC-005**: The BibTeX and RIS downloads of every reference in the demo's seed data are read by the package's own BibTeX and RIS imports with no entry refused, each keeping its title, its contributors in credited order and its year.
- **SC-006**: While a reader cites, copies and downloads on a demo reference page, neither the browser nor the server makes a request to any host other than the site.
- **SC-007**: With JavaScript turned off, a demo reference page shows the citation in the reader's style, and all three downloads work.
- **SC-008**: A reference whose stored title contains a script tag shows the tag as text in the citation and runs nothing.

## Boundary

- **The reference page redesign** (title block, "Find it" with "Read online", identifiers with copy buttons, the completion prompt, the abstract fold, related lists, the sidebar's sticking and alignment): issue #222. This feature adds only the preview bar and the Export list to the page as it stands on `main`.
- **The editor's live citation in the preview bar**: issue #223, which reuses this feature's bar and formatter.
- **Finding a reference by its identifier, and its results drawn as citations**: issue #218 (FS-015), which reuses this feature's formatter.
- **Exporting a list of references** (a search, a contributor's references, the whole catalogue): not part of this feature and not yet a feature.
- **Styles beyond the seven**, and a reader choosing a citation language other than the site's: not part of this feature.
- **Writing BibTeX or RIS as a public API of the core**: the downloads are written inside `literature.ui`. Offering those writers to developers, beside the import formats, is a later feature.
- **A page of its own for citation settings**: none is needed; the preference appears on django-mvp's existing preferences page.

## Assumptions

- A project using `literature.ui` has already set up django-mvp, which requires `object_preferences` in `INSTALLED_APPS` and a preferences field on the user model. So the `citation` group needs nothing further from the project.
- Readers' browsers support the asynchronous clipboard API; where formatted text cannot be written, plain text is (FR-004).
- citeproc-py formats every item type in the demo's seed data in each of the seven styles; the build confirms it (SC-001).
