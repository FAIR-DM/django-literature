# FS-011 planning notes

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/014-cite-and-export/planning-notes.md (all of it)

These are the maintainer's notes for research and planning, kept in his words and in their order under topics. Issue numbers (#222) are this repository's issues, and a D-number belongs to old specification 014, citing and exporting a reference, which is now this specification; its decisions are in [decisions.md](decisions.md). `main` is this repository's main branch at the time. How each note was answered is in [research.md](research.md), under "The planning notes, answered", and what the code does now in decisions.md, under "Where the code differs".

## Where the feature comes from

From 014.

Notes for research and planning. Each is answered by name when the feature is built.

**Prototype.** This feature comes from the prototype on branch `prototype-reference-pages`, recorded
in its `PROTOTYPE.md`: it is "2. Cite and export a reference" under *Features*, and the first row of
*How it is built*. The screens and the maintainer's decisions on issue #213 (mirrored under
*Decisions* in `PROTOTYPE.md`) are agreed. Served on the project's development server; sign in as `editor.user` or
`regular.user`, password `password`. The screens to compare are the reference pages listed under
*Screens* ("Attention Is All You Need", the 41-name heat-flow compilation, "PEP 20 – The Zen of
Python", the "in press" thermal-conductivity paper, "If on a Winter's Night a Traveler"), at phone
and desktop width, signed in and not.

## What is built and reused

From 014.

**Citation formatting (engine, styles, copy, download):** `cite.js` `format`, `exportAs`, `copyRich`, `download`; used by the cite card, the editor preview and the add results. Should become a static module shipped by `literature.ui` and a Cotton component for the card. This feature builds it; the editor change and the lookup feature reuse it.

**Copy button and toasts:** `cite.js` `refCopy`, `refToasts`; `_toasts.html`. Check django-mvp's `c-mvp.messages` first; a copy-button component.

**The preview bar** is reused by the reference page (#222) and the editor (#223), so it is a Cotton
component from the start. The prototype's `_preview_bar.html` has a `mode` of "detail" and
"editor"; this feature builds the reference page's use, and the component's interface should leave
room for the editor's without building it.

**The look this feature ports.** Port means copy across and clean to the repo's standards, never
redraw from `main`'s components. The plan names each file and where it lands:

| Prototype file | Lands in `main` as |
|---|---|
| `reference_pages/templates/reference_pages/_preview_bar.html` | A Cotton component under `literature/ui/templates/cotton/literature/` |
| `reference_pages/templates/reference_pages/_toasts.html` | django-mvp's offering if one exists (`c-mvp.messages`, `c-toast`), else a partial |
| `reference_pages/static/reference_pages/cite.js` | `literature/ui/static/literature/`, keeping `copyRich`, `refCopy`, `refToasts` and the bar's fold; `format` becomes a request to the formatting view, and `exportAs` and `download` become links to the download view |
| `reference_pages/static/reference_pages/vendor/styles/*.csl` | Shipped in the package, with their attribution |
| `reference_pages/static/reference_pages/vendor/citation.min.js` | Not ported: formatting is done on the server by citeproc-py |
| The classes these use from `reference_pages/tailwind/index.css` | `literature/ui/tailwind/index.css` |
| The Export section of `reference_pages/templates/reference_pages/detail.html` | The existing sidebar of `literature/ui/templates/literature/ui/item_detail.html` |
| `reference_pages/preferences.py`, `CitationStyleView` and `style_for` in `reference_pages/views.py` | `literature.ui` |

## Formatting

From 014.

**Decided already.** Citations are formatted on the server by citeproc-py, the processor the
constitution names, added to the `ui` extra under Article VII with that justification (decided
2026-12-14, replacing the issue's citation-js: citeproc-js, which citation-js formats through, is
CPAL-1.0 or AGPL-3.0, and CPAL's Exhibit B would require every site running it to display an
attribution notice). The seven CSL styles ship in the package with their attribution (CC BY-SA 3.0,
from the CSL project). The preference goes through django-object-preferences, which django-mvp
already uses for its preferences; it is a new dependency of the `ui` extra under Article VII, with
that justification. The look and what a reader can do are as on the prototype.

**One formatting view for every page that shows a citation.** Switching style on the reference
page asks a view of `literature.ui` for the citation in the new style (FR-026). The editor (#223)
and the add page (#218) will ask the same view for their live previews, of a reference that is not
saved yet, so the view is the one formatting entry point they reuse: design its request so it can
take either a stored reference or a reference's CSL JSON, and answer the formatted citation, its
plain text and its in-text form the same way for both. Accepting posted CSL JSON from anyone runs
the processor on input the site did not store: decide its size limit and who may call it when the
first of those features needs it, and leave the reference page's path open to every reader.

**Vancouver.** The prototype vendors six style files and takes Vancouver from citation-js's built-in
templates. With citeproc-py, the seventh ships as the CSL project's `vancouver.csl` beside the other
six.

**Citation language.** The citation follows the site's active language where a CSL locale exists for
it (citeproc-py 0.13.1 ships 63) and the style allows it, US English otherwise (`decisions.md` D7).

## Downloads and the stored style

From 014.

**BibTeX and RIS writers.** Nothing in the package writes BibTeX or RIS today. The download view
writes them from the reference's CSL JSON, inside `literature.ui`, in a form the package's own
formats read back (SC-005). Look at the reverse of each format's read mapping
(`literature/importers/bibtex.py`, `literature/importers/ris.py`) before writing a mapping of its own.

**Where the preference is read.** The prototype reads the stored style in the view (`style_for`) and
saves a change through its own view. Check whether django-object-preferences or django-mvp already
offers a way to save one field of a group from the page before adding a view.

## Documentation

From 014.

**Documentation pages this touches** (Article VI): `docs/ui/displaying.md` (the reference page),
`docs/ui/installation.md` (the `ui` extra, the preference, citeproc-py, and the style files' licence),
`docs/developer/exporting.md` if it describes what a reader can download, the README's *Features*
list, and the CHANGELOG.
