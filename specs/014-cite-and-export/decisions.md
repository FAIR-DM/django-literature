# Decisions: Cite and Export a Reference

Every place the issue was silent and this specification chose a reading. Each is self-resolved:
the maintainer handed the specification over and asked for no questions, so each records what was
ambiguous, what was chosen and why it is defensible.

## D1. The interpretation is taken as confirmed

**Ambiguous:** none in substance. The issue, the prototype on `prototype-reference-pages` and the
maintainer's decisions on issue #213 agree on what the feature does.
**Chosen:** a reader on a reference's page copies its citation in one of seven styles, or its
in-text form, and downloads it as BibTeX, RIS or CSL JSON; a signed-in reader's style is kept as a
preference. Two stories, one per thing a reader sets out to do: cite, and download. Remembering the
style, folding the bar and the failure states are scenarios under the first.
**Why:** the stories name the reader and what they do. Remembering a style is not something a person
sets out to do on its own; it is a setting of citing.

## D2. Anyone who can read the page can cite and export

**Ambiguous:** whether citing needs a sign-in.
**Chosen:** no. `ItemDetailView` on `main` asks for no permission (ADR 0036 put only writing behind
permissions), and the prototype shows the bar to a reader who is not signed in.

## D3. A reader who is not signed in is not remembered

**Ambiguous:** the issue says a *signed-in* reader's style is remembered, and says nothing about
anyone else.
**Chosen:** the choice applies on the page and is not kept; the next page opens in APA. This is what
the prototype does (`CitationStyleView` stores nothing for an anonymous request, `style_for` returns
APA).
**Why:** keeping it in the browser would be a second place a style is stored, which the issue did
not ask for. It can be added later as a scenario without changing anything here.

## D4. APA is the starting style

**Ambiguous:** which style a reader with nothing stored starts in.
**Chosen:** APA, the preference field's initial value on the prototype and the first style listed in
the issue.

## D5. The style can also be changed on django-mvp's preferences page

**Ambiguous:** the issue does not mention the preferences page.
**Chosen:** it is a scenario of User Story 1 (scenario 10, FR-011). Registering a group with
django-object-preferences puts it on django-mvp's preferences page for every signed-in person
(`AccountPreferencesView` shows every group registered for the user model). Checked on the
prototype: `/account/preferences/` shows a "Citations" group with the seven styles. No new page is
built; the page already exists.

## D6. The bar's folded state lives in the browser

**Chosen:** local storage, across pages and reloads; open on a wide screen and folded on a phone
when nothing is remembered. As the prototype does (`refPreviewOpen`, `refPreviewRemember`) and as
the maintainer decided on 2026-12-12 ("the preview bar remembers whether it is open").
**Why:** it is how the page is laid out, not something a person stores; the prototype says so.

## D7. Citations follow the site's language

**Ambiguous:** a site in another language. The issue says nothing; the prototype passes US English.
**Chosen:** the citation is written in the site's active language where the style allows it and a
CSL locale for that language exists, and in US English otherwise. The page's own text is translated
as usual.
**Why:** formatting moved to the server (D16), and citeproc-py 0.13.1 ships 63 CSL locales in its
wheel (`citeproc/data/locales/`), so following the language costs no bundled file and no request.
A site whose pages are in German and whose citations are in English reads as half-translated, which
Article VIII is written to prevent. A style that fixes its own language keeps it.

## D8. Nothing is fetched from outside the site

**Chosen:** FR-019, SC-006. The formatter and its locales come from citeproc-py, and the seven styles
from the package's own files.
**Why:** the README's *Scope & philosophy* says the package does not talk to external registries at
runtime, and FS-015 is the feature that rewrites that line for its own lookups, not this one.

## D9. A citation's markup is limited to what CSL defines

**Ambiguous:** the formatted citation is HTML, which the page has to draw as markup.
**Chosen:** FR-008, SC-008: a reference's text never runs as markup; only CSL's inline rich-text
formatting is drawn.
**Why:** Article V. citeproc-py's HTML formatter escapes the text it is given (`preformat` calls
`html.escape`), so its output carries only the formatting the style adds; the build proves it with a
reference whose title holds a script tag.

## D10. Downloaded files are named after the citation key

**Chosen:** the citation key, made safe as a file name, with `.bib`, `.ris` or `.json`; a generic
name when nothing usable is left. The prototype names files after the key and falls back to
"reference".
**Why:** the citation key is the reader's handle for a reference (CONTEXT.md). It is not unique
(ADR 0023), so two references may download to the same name; nothing renames them.

## D11. Numbered styles copy without a number

**Chosen:** as the prototype does (`format` strips a leading `[1]` or `1.`): one copied reference
is not a numbered list. The in-text form is the number.

## D12. Reading the citation and downloading need no JavaScript

**Chosen:** FR-022, SC-007. The page arrives with the citation formatted in the reader's style, and
each download is an ordinary link to a view. Switching style without a reload and one-click copying
need JavaScript.
**Why:** it follows from formatting on the server (D16) at no extra cost, and the reference page on
`main` renders without JavaScript today.

## D13. The bar replaces django-mvp's default footer row on the reference page

**Chosen:** the bar is drawn in the base template's `app.footer` block, whose default content is
django-mvp's own footer row (`mvp/templates/mvp/base.html`). The prototype does the same, and the
maintainer decided on 2026-12-12 that the bar sits on the bottom edge of the window, which a bar
inside the page content did not.

## D14. Success criteria are measured on the demo's existing seed data

**Chosen:** every success criterion is measured on the reference page this feature changes, over
`demo/seed/catalogue.json` (35 references), or on the downloads this feature produces. None depends
on a page another issue builds.

## D15. The roadmap link is R7, in part

**Ambiguous:** the issue's footer says `Roadmap: —`.
**Chosen:** the spec's header says the feature advances R7 for a single reference. R7 ("Citation
and bibliography rendering") covers items and reference lists; this feature renders one item, and
list export and bibliographies stay with R7.

## D16. Citations are formatted on the server by citeproc-py

**Ambiguous:** the issue decided on citation-js in the browser; that decision was reversed by the
maintainer on 2026-12-14, before the specification was approved.
**Chosen:** citeproc-py on the server, the processor CONSTITUTION.md already names, added to the `ui`
extra. The reference page arrives formatted; switching style asks one formatting view of
`literature.ui` (FR-026), which the editor (#223) and the add page (#218) reuse for their previews.
The look and what a reader can do are unchanged from the prototype.
**Why:** citation-js formats through citeproc-js, licensed CPAL-1.0 or AGPL-3.0. CPAL's Exhibit B
requires every site running it to display "citeproc-js implements the Citation Style Language" with a
link to citationstyles.org, a duty this MIT package would pass on to every project using it, and the
AGPL is stricter. citeproc-py is BSD-licensed. Formatting on the server also keeps the citation
inside Django's template layer (Article V, unchanged; citeproc-py's HTML formatter escapes a
reference's text), and drops the constitution rewrite the browser formatter needed.

## D17. BibTeX and RIS downloads are written inside `literature.ui`

**Ambiguous:** with citation-js gone, nothing in the package writes BibTeX or RIS. The package's
formats only read.
**Chosen:** the downloads are served by a view of `literature.ui`, which writes BibTeX and RIS from
the reference's CSL JSON in a form the package's own formats read back (SC-005). The writers are
internal to `literature.ui`, not a public API of the core.
**Why:** the stories are a reader's; no developer story asks to write these formats. Offering the
writers to developers beside the import formats is a developer-facing feature of its own, named
under the spec's *Boundary*. Keeping them internal leaves that open (Article III).
