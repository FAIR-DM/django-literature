# Planning notes: Cite and Export a Reference

Notes for research and planning. Each is answered by name when the feature is built.

**Prototype.** This feature comes from the prototype on branch `prototype-reference-pages`, recorded
in its `PROTOTYPE.md`: it is "2. Cite and export a reference" under *Features*, and the first row of
*How it is built*. The screens and the maintainer's decisions on issue #213 (mirrored under
*Decisions* in `PROTOTYPE.md`) are agreed. Served on port 8013; sign in as `editor.user` or
`regular.user`, password `password`. The screens to compare are the reference pages listed under
*Screens* ("Attention Is All You Need", the 41-name heat-flow compilation, "PEP 20 – The Zen of
Python", the "in press" thermal-conductivity paper, "If on a Winter's Night a Traveler"), at phone
and desktop width, signed in and not.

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
| `reference_pages/static/reference_pages/cite.js` | `literature/ui/static/literature/` |
| `reference_pages/static/reference_pages/vendor/styles/*.csl` | Shipped in the package, with their attribution |
| `reference_pages/static/reference_pages/vendor/citation.min.js` | Replaced by the trimmed bundle (core plus the CSL, BibTeX and RIS plugins) |
| The classes these use from `reference_pages/tailwind/index.css` | `literature/ui/tailwind/index.css` |
| The Export section of `reference_pages/templates/reference_pages/detail.html` | The existing sidebar of `literature/ui/templates/literature/ui/item_detail.html` |
| `reference_pages/preferences.py`, `CitationStyleView` and `style_for` in `reference_pages/views.py` | `literature.ui` |

**Decided already, in the issue.** citation-js ships as a trimmed bundle (core plus the CSL, BibTeX
and RIS plugins), not the 2.9 MB file. The seven CSL styles ship in the package with their
attribution (CC BY-SA 3.0, from the CSL project). The preference goes through
django-object-preferences, which django-mvp already uses for its preferences; it is a new dependency
of the `ui` extra under Article VII, with that justification.

**Vancouver.** The prototype vendors six style files and takes Vancouver from citation-js's built-in
templates (`BUILT_IN` in `cite.js`). The issue says the seven styles ship in the package: decide
whether the seventh is the CSL project's `vancouver.csl` or the plugin's built-in, and record why.

**The citation processor's licence.** citation-js's CSL plugin is MIT, but it depends on
`citeproc` (citeproc-js), whose npm metadata gives its licence as `CPAL-1.0 OR AGPL-1.0`. The
trimmed bundle includes it. Research confirms what shipping it inside an MIT package requires
(attribution, source availability, the declared licence metadata) and records it beside the bundle
(FR-020).

**How the bundle is built.** The repository has a `package.json` for the Tailwind build only. Decide
whether the trimmed bundle is built in this repository from pinned npm packages (with the build
command documented and the output committed) or taken from a published build, and how it is
updated later.

**Where the preference is read.** The prototype reads the stored style in the view (`style_for`) and
saves a change through its own view. Check whether django-object-preferences or django-mvp already
offers a way to save one field of a group from the page before adding a view.

**Documentation pages this touches** (Article VI): `docs/ui/displaying.md` (the reference page),
`docs/ui/installation.md` (the `ui` extra, the preference, the bundled files and their licences),
`docs/developer/exporting.md` if it describes what a reader can download, the README's *Features*
list, and the CHANGELOG.
