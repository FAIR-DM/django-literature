# Implementation Plan: Cite and Export a Reference

**Branch**: `014-cite-and-export` · **Spec**: [`spec.md`](spec.md) · **Research**: [`research.md`](research.md)

## Summary

`literature.ui` gains a preview bar along the foot of the reference page and an Export list in its
sidebar. A function formats a reference's CSL JSON in one of seven bundled CSL styles with
citeproc-py; the reference page arrives with the citation drawn, and a small view answers the same
function for the style a reader switches to. A signed-in reader's style is one field of a
`citation` preference group. Three download links serve the reference as BibTeX, RIS or CSL JSON,
written from the same CSL JSON. The bar is a Cotton component and its behaviour one static script,
so the reference page redesign (#222), the editor (#223) and the lookup (#218) reuse both. The look is
ported from the prototype on `prototype-reference-pages`, not redrawn.

## Technical Context

- **Language/Version**: Python ≥3.12, Django 5.2 / 6.0 / 6.1.
- **New dependencies** (the `ui` extra, Article VII): `citeproc-py (>=0.9,<1)`, the citation
  processor the constitution names, BSD-licensed, asking nothing of a site that runs it;
  `django-object-preferences (>=0.3.1,<0.4)`, the route django-mvp already uses for preferences, named
  directly because `literature.ui` imports it. The core gains none. Both are already in `pyproject.toml`
  and `uv.lock` on this branch.
- **Storage**: none. No model, no migration.
- **Testing**: pytest-django. The formatter, the writers and the views by test; the script's
  behaviour driven once in headless Chrome and the pages checked at 390 and 1280 px before review.
- **Constraints**: nothing leaves the site (FR-019); no JavaScript needed to read the citation or to
  download (FR-022); everything the feature shows is translatable (FR-021).

## Constitution Check

- **I Testing**: test-first per task; modules mirror the tree (`tests/test_ui/test_citations.py` and
  the like). **III Anti-abstraction**: the bar is a component because #222 and #223 use it (the
  spec's *Rules this changes*). **V Security**: a reference's text is made inert before formatting and
  the output checked (D9, P-2). **VI Documentation**: the pages named under Docs ship with the story
  that introduces each name. **VII Dependencies**: two added to the `ui` extra, each justified above,
  `deptry` clean. **VIII i18n**: every shown string is wrapped; JavaScript receives its strings from
  the template. **X Embeddable**: nothing a models-only install sees. **XII Demo**: the demo's
  reference pages show the bar and the list; its seed gains the five prototype references.

## Project Structure

### Source code

| File | Change |
|---|---|
| `literature/ui/citations.py` | New. `STYLES`, and one class, `CitationFormatter`, holding formatting, locale choice and the text guard. |
| `literature/ui/exports.py` | New. One class, `ItemExport`, carrying for each of the three downloads its writer, extension and content type, and the file name. |
| `literature/ui/preferences.py` | New. The registered `citation` group, with a classmethod reading the stored style. django-object-preferences loads the module itself. |
| `literature/converters.py` | `select_related("name")` on the contributor query, so a reference's CSL JSON costs a fixed number of queries. |
| `tests/settings.py` and a test-only app | A user model on `PreferencesMixin` as `AUTH_USER_MODEL`, and `object_preferences` installed, for the test project only. |
| `pyproject.toml` | deptry's package-to-module map gains `citeproc` and `object_preferences`. |
| `literature/ui/views.py` | `ItemCitationView`, `CitationStyleView`, `ItemExportView`; `ItemDetailView` context. |
| `literature/ui/urls.py` | Routes `item-citation`, `citation-style`, `item-export`. |
| `literature/ui/templates/cotton/literature/preview-bar.html` | New component, ported from the prototype's `_preview_bar.html` (detail mode). |
| `literature/ui/templates/cotton/literature/toasts.html` | New component, ported from `_toasts.html`, on `c-toast` and `c-alert`. |
| `literature/ui/templates/literature/ui/item_detail.html` | Export list in the sidebar (from the prototype's Export section); the bar and the toasts in `app.footer`; the script. |
| `literature/ui/static/literature/citation.js` | New. Ported from `cite.js`: `copyRich`, the copy flash, the toast list, the bar's fold and its remembered state; `format` is a request to the formatting view; downloads are links. |
| `literature/ui/static/literature/styles/*.csl` and `README.md` | The seven style files and their attribution and licence. |
| `literature/ui/tailwind/index.css` | The classes the prototype's bar and Export list use that `main` does not yet write. |
| `demo/seed/catalogue.json` | None: the demo's seed on main already holds the five prototype references. |
| `docs/ui/catalogue.md`, `docs/ui/installation.md`, `README.md`, `CHANGELOG.md` | See Docs. |
| `literature/locale/en/LC_MESSAGES/django.po` | `makemessages` over the new strings. |

### Where the prototype's look lands

| Prototype | Lands as |
|---|---|
| `_preview_bar.html` (detail mode) | `cotton/literature/preview-bar.html`; the `editor` mode is #223's and is left out. |
| `_toasts.html` | `cotton/literature/toasts.html` (django-mvp's `c-mvp.messages` renders server messages and cannot show a copy the browser just made). |
| `cite.js` | `static/literature/citation.js`. |
| `vendor/styles/*.csl`, plus Vancouver | `static/literature/styles/`. |
| `vendor/citation.min.js` | Not ported. |
| The Export section of `detail.html` | The sidebar of `item_detail.html`, as links. |
| The classes from `reference_pages/tailwind/index.css` | `literature/ui/tailwind/index.css`. |
| `preferences.py`, `CitationStyleView`, `style_for` | `literature/ui/preferences.py` and `views.py`. |

## Design decisions

### P-1 — The style list

`STYLES` is the seven `(identifier, label)` pairs in the spec's order, the identifiers being the
style files' names without `.csl`, the labels the prototype's (APA, Chicago, Harvard, MLA, IEEE,
Vancouver, Nature); the labels that are words are wrapped for translation and acronyms stay bare. One constant feeds the formatter, the preference's choices, the select and the
views' refusal of anything else. `NUMBERED` names the three numbered styles.

### P-2 — The formatter

`CitationFormatter.format(csl, style, language=None)` returns `Citation(html, text, in_text_html, in_text)` or
`None` when the style cannot draw the reference. Steps:

1. Copy the CSL JSON, drop blank values, ensure `id` and `type`; swap `<`, `>` and `&` in every
   string for private-use characters (D9).
2. Load the style from the packaged file (parsed once per style and locale if a measured parse is slow
   and a second item through the same parsed style gives the same output as a fresh one; otherwise
   parse per call), with the locale from P-3 (none passed when the style carries its own default locale, so Nature keeps its British English), and format the one item with citeproc-py's HTML formatter.
3. A style that returns nothing for the type is tried once more with the type's CSL parent
   (`classic` as `book`; D18). Nothing still → `None`.
4. Swap the characters back as `&lt;`, `&gt;`, `&amp;`. Refuse (`None`, logged) any output holding a
   tag other than `i`, `b`, `sup`, `sub`, or `span` carrying only the small-caps style.
5. Strip the list number from `NUMBERED` styles' entry. Join the in-text form's pieces. Plain text is
   the HTML with tags removed and entities decoded.

A reader's text never reaches the page except through this function's output and Django's `|safe`
on a result that step 4 has checked.

### P-3 — The language

`CitationFormatter.locale_for(language_code)` matches the active Django language to a locale file
citeproc-py ships, exactly and ignoring case. A bare language code takes the main dialect from
citeproc-py's own `locales.json` (`de` as de-DE, `en` as en-US). Only shipped files are chosen; anything
else gives US English (D7).

### P-4 — The preference

`literature/ui/preferences.py` registers the `citation` group for the user model with one choice field
`style`, initial `apa`. A classmethod on the form reads the stored style: the stored identifier when the
person is signed in and it is one of the seven, `apa` otherwise. The writer is django-object-preferences'
own `user.preferences.change("citation", style=...)` then `save()`, called from `CitationStyleView`.

### P-5 — The views

- `ItemCitationView`: `GET <pk>/citation/?style=<id>` answers JSON `{"style", "html", "text",
  "in_text", "in_text_html", "drawn"}` for a stored reference, readable by anyone who can read the
  reference page. A style outside the seven answers 400. The formatting function takes a CSL JSON dict,
  so a later view that takes posted CSL JSON answers the same shape.
- `CitationStyleView`: `POST citation-style/` with `style`; stores it for a signed-in person and does
  nothing for anyone else; 400 for a style outside the seven; CSRF protected.
- `ItemExportView`: `GET <pk>/export/<format>/` with `format` one of `bibtex`, `ris`, `csl-json`;
  anything else is a 404; a reader who can read the reference page can use it; the response is an
  attachment named by `export_filename` (FR-018, D10).

### P-6 — The writers

`ItemExport` is one class: for each of `bibtex`, `ris` and `csl-json` it holds the writer, the extension and the content type, and `ItemExportView` reads its closed set of formats from it. The CSL JSON writer is `json.dumps([csl], indent=2, ensure_ascii=False)`. The BibTeX writer (by hand, D21) builds
one entry with `bibtexparser`'s writer, the reverse of the import mapping in
`literature/importers/bibtex.py`. The RIS writer writes tag lines, the reverse of
`literature/importers/ris.py`. Both are tested by reading the file back through the package's own
format for every reference in the demo seed (SC-004, SC-005).

### P-7 — The page

`ItemDetailView` adds the reader's style, the style list, the formatted citation and the two URLs to the
context. `item_detail.html` writes `<c-literature.preview-bar>` and `<c-literature.toasts />` in the
`app.footer` block, the Export section at the top of the sidebar, and loads `citation.js`. The bar's
markup arrives with the citation and the in-text form drawn and the body visible; the script only folds
it, so a page without JavaScript still shows both (FR-022).

### P-8 — The script

`citation.js` is one Alpine component for the bar and one small toast list. Text it shows (copied,
downloaded, could not draw) arrives as `data-` attributes the template translated. The fold state is
read and written to local storage under one key, defaulting to open at 1024 px and wider (D6). A style
change asks `ItemCitationView`, redraws the citation and the in-text form, then posts to
`CitationStyleView` without waiting on it; a failed save leaves the redrawn page as it is (spec,
clarification scan). Copy writes `text/html` and `text/plain` together through the clipboard API,
falling back to plain text. No class the script writes is absent from the templates: the stylesheet
build does not read `static/` (`literature/ui/tailwind/index.css`).

### P-9 — Order of the stories

US1 first, in four groups: formatter and style files; preference and views; the component, script and
page; the demo seed. US2 second: the writers, then the view and the Export list. Documentation ships in
the story that introduces each name. US2 builds on US1's commit, because both edit `views.py`,
`urls.py` and `item_detail.html`.

## Docs

Read against the constitution's *Quality bar*: every public API change updates the README and the
CHANGELOG in the same pull request, so this pull request carries both. Not left to a release.

- `CHANGELOG.md`, under `[Unreleased]`: *Added* the preview bar and Export list on the reference page,
  the `citation` preference, `ui` extra gaining citeproc-py and django-object-preferences, the style
  files' licence; *Changed* the footer row of the reference page is the bar.
- `README.md`, the Features list: one line for citing and exporting a reference.
- `docs/ui/catalogue.md`: a section on the reference page's preview bar and Export list: the seven
  styles, copying with italics, the remembered style and the preferences page, the folded bar, the
  three downloads and their file names, and that nothing leaves the site.
- `docs/ui/installation.md`: the `ui` extra's two new packages, that the `citation` group needs no setup
  beyond the preferences field django-mvp already asks for, and the style files' licence (CC BY-SA 3.0).
- `literature/ui/static/literature/styles/README.md`: each style's source, version and licence.

## Complexity Tracking

None beyond the bar being a component, which the spec's *Rules this changes* covers.
