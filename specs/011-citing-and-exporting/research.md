# FS-011 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/014-cite-and-export/research.md (all of it: the opening, Assumptions checked, Findings from running the processor, What already exists, Planning notes answered)

Each section below keeps its own heading, and the D-, FR-, SC-, US-, DR- and T-numbers it cites belong to old specification 014, citing and exporting a reference, which is now this specification. A DR-number names a finding of the design review of its plan, and a T-number a task in its task list; neither `plan.md` nor `tasks.md` is carried over. Where the text names "`main`" it means this repository's main branch at the time. Bare issue numbers (#222) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`. Text that no longer matches the code is kept as it was; [decisions.md](decisions.md), under "Where the code differs", says what the code does now.

## What the specification assumed, checked

From 014.

Written while specifying. The full investigation comes when the feature is built; this file holds
what the specification assumes already works, each checked on 2026-12-14.

### Assumptions checked

| Assumption | How it was checked | Result |
|---|---|---|
| The reference page is readable without signing in | Requested `literature:item-detail` with Django's test client and no user, on `main` at `7703e88` | 200; `ItemDetailView` carries no permission mixin |
| The reference page has a sidebar to hold the Export list | Read `literature/ui/templates/literature/ui/item_detail.html`; the same request | `c-mvp.page.side` labelled "Cite and find" renders |
| django-mvp's base template has a footer slot the bar can be drawn in | Read the installed django-mvp 0.52.0 `mvp/templates/mvp/base.html` | `{% block app.footer %}`, default content `c-layout.footer` with `c-app.footer`; rendered on the reference page |
| A project using `literature.ui` already has django-object-preferences set up | Read django-mvp 0.52.0: its metadata requires `django-object-preferences>=0.3.1,<0.4`; `mvp/checks.py` errors when `object_preferences` is not installed; its README asks for `PreferencesMixin` on the user model | Holds; the demo's user model carries the field (`demo/models.py`) |
| A registered preference group appears on django-mvp's preferences page | Read `mvp/views/preferences.py` (`AccountPreferencesView` shows every group registered for the user model); opened `/account/preferences/` on the prototype as `regular.user` | A "Citations" group with the seven styles is shown |
| The prototype shows the bar and the Export list to a reader who is not signed in | Requested a reference page on the prototype without a session | 200, bar and the three export controls present |
| `to_csl_json` gives what the formatter and the CSL JSON download need | Read `literature/converters.py` | Always holds `id` and `type`, omits blanks, orders names, puts unknown identifier types under `custom` |
| A reference may have no title | Read `literature/models.py` | `title` is `blank=True`; covered by User Story 1 scenario 7 |
| The package's own BibTeX and RIS formats are on by default, so SC-005 can be measured | Read `literature/importers/config.py` | `DEFAULTS` holds `BibTeXFormat` and `RISFormat`; the demo sets nothing |
| citeproc-py can format on the server, escapes a reference's text, and carries locales | Read the citeproc-py 0.13.1 wheel from PyPI: `citeproc/formatter/html.py`, `citeproc/data/locales/`, its metadata | `preformat` escapes only the style's own literal text, not a reference's values (run on 2026-12-14: a title holding a script tag comes out unescaped); 63 CSL locales ship, en-US and de-DE among them; requires Python 3.11 or later and `lxml`; BSD licence |
| citeproc-js's licence, which ruled out formatting in the browser | `npm view citeproc`; its CPAL text | `CPAL-1.0 OR AGPL`; CPAL's Exhibit B requires an attribution notice on every site running it |

Not checked now, for the build to confirm: that citeproc-py formats every type in
`demo/seed/catalogue.json` in each of the seven styles (SC-001), and that the BibTeX and RIS this
feature writes are read back by the package's own formats (SC-005).

## Running the processor

From 014.

### Findings from running the processor (2026-12-14)

- **citeproc-py formats the whole seed.** Every one of the 35 references in `demo/seed/catalogue.json`
  formats in all seven styles with the style files in `literature/ui/static/literature/styles/`,
  except `Beowulf` (type `classic`) in Chicago author-date, which comes back empty because that
  style's file has no rule for the type. The formatter retries once with the type CSL treats as
  its parent (`classic` as `book`) before reporting that the style cannot draw the reference
  (`decisions.md` D18).
- **A reference's text is not escaped.** See D9; the formatter swaps `<`, `>` and `&` for private-use
  characters before formatting and checks the output's tags afterwards.
- **The in-text form is sometimes a list of strings, not one string.** Join it before use.
- **Numbered styles glue the number to the entry** (`[1]C. E. Shannon, ...`, `1.Shannon CE. ...`),
  with no wrapping element to drop. The number is removed from IEEE, Vancouver and Nature by a
  pattern at the start of the entry, applied only to those three styles so an entry in another style
  that happens to begin with a number is left alone.
- **Vancouver.** The CSL project's Vancouver is `nlm-citation-sequence` ("NLM/Vancouver: Citing
  Medicine 2nd edition (citation-sequence)"); the file is stored as `vancouver.csl` and keeps its own
  identifier and licence line.
- **django-mvp has what the toast and the footer need.** `c-toast` and `c-alert` (daisy-cotton) draw
  the confirmation; `c-layout.footer` in the `app.footer` block draws the bar's frame. `c-mvp.messages`
  renders Django messages from the server and cannot show a copy the browser has just made, so the
  confirmation is its own small component built from `c-toast` and `c-alert`.

## What already exists

From 014.

### What already exists

| Piece | Where the search stopped |
|---|---|
| Formatting a reference in a CSL style | An installed package: citeproc-py, added to the `ui` extra (D16). |
| The seven CSL style files | A maintained package's data: the CSL project's files, shipped in `literature/ui/static/literature/styles/` with their licence beside them. |
| CSL JSON of one reference | This repo: `literature.converters.to_csl_json`. |
| BibTeX text | New code: the package's BibTeX reader is the only module allowed to name `bibtexparser` (`TestContainment`), so the entry is written by hand as the reverse of `literature/importers/bibtex.py` (`decisions.md` D21). |
| RIS text | New code: nothing installed writes RIS and the package's reader is hand-rolled (ADR 0011). The tag order and mapping are the reverse of `literature/importers/ris.py`. |
| Storing a signed-in reader's style | An installed package: django-object-preferences, through the `PreferencesMixin` field django-mvp already requires on the user model. |
| The preferences page entry | An installed package: django-mvp's `AccountPreferencesView` shows every registered group. |
| The footer slot for the bar | An installed package: django-mvp's `app.footer` block and `c-layout.footer`. |
| The confirmation toast | An installed package: daisy-cotton's `c-toast` and `c-alert`; the list that shows and expires them is new code. |
| Fold, remember and copy as formatted text | New code: no package offers it. Alpine is already loaded by django-mvp's base template. |
| A file name made safe | Django: `django.utils.text.get_valid_filename`. |
| An attachment response | Django: `HttpResponse` with `Content-Disposition`, `django.utils.http.content_disposition_header`. |

## The planning notes, answered

From 014.

### Planning notes, answered

- **Citation formatting (engine, styles, copy, download):** adopted, as the formatting module, the
  formatting view, the script and the download view in `plan.md`. `format` becomes a request to the
  formatting view; `exportAs` and `download` become links to the download view.
- **Copy button and toasts:** adopted. `c-mvp.messages` was checked and does not fit (above);
  `c-toast` and `c-alert` do. The copy button needs no component of its own: the preview bar holds
  its two buttons and #222's identifier copy buttons can use the same script and toast.
- **The preview bar is a Cotton component from the start:** adopted. Its interface takes the
  citation, the style, the style list and the two URLs, and nothing about the reference page, so the
  editor's use can add a second source for the citation without changing the markup's frame.
- **The look this feature ports:** adopted as the plan's file table. The prototype's `detail` mode of
  `_preview_bar.html` is ported; its `editor` mode is #223's and is not built.
- **Decided already (citeproc-py, the seven styles, django-object-preferences):** adopted as written.
- **One formatting view for every page that shows a citation:** adopted. The formatting is a plain
  function over a CSL JSON dict, so a view that takes posted CSL JSON can be added without changing
  what it answers. This feature's view takes a stored reference and nothing else.
- **Vancouver:** adopted; the file is the CSL project's.
- **Citation language:** adopted (D7).
- **BibTeX and RIS writers:** adopted. The BibTeX entry is built with `bibtexparser`'s writer from
  the reverse of the import mapping; RIS is written by hand from the reverse of the RIS mapping.
- **Where the preference is read:** checked. django-object-preferences keeps a person's preferences
  on `user.preferences`, read as `user.preferences["citation"]` and written with `change` then
  `save`, so a small view saves one field; neither package offers a page-level save of one field.
- **Documentation pages this touches:** adopted as listed in `plan.md`'s Docs section.
