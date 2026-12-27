# FS-013 research

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/015-find-by-identifier/research.md (all of it: Assumptions checked, The code on `main` after the three merges, What already exists, Planning notes answered)

Each section below keeps its own heading, and the D-, FR-, SC- and US-numbers it cites belong to old specification 015, finding a reference by its identifier, which is now this specification; its decisions are in [decisions.md](decisions.md). A P-number (P-8) names an item of its plan, which is not carried over. Where the text names "`main`" it means this repository's main branch at the time, and a short commit hash (7703e88) a commit of this repository. Bare issue numbers (#223) are this repository's issues. Text that no longer matches the code is kept as it was; decisions.md, under "Where the code differs", says what the code does now.

## Assumptions checked

From 015.

Checked on `main` at 7703e88 before the specification was written, with the test settings
(`tests.settings`) and a test database.

- **The add page is routed and asks for permission to add.** `literature:item-create` at
  `/catalogue/add/`: a visitor is redirected (302) to `/accounts/login/?next=/catalogue/add/`, a
  signed-in user without `literature.add_item` gets 403, and one holding it gets 200.
- **The edit page asks for permission to change.** `literature:item-update` answers 403 to a user
  holding only `literature.add_item`. So a lookup that requires only the add permission would be
  unreachable from the edit page's check for an editor who may change but not add (decisions D2).
- **Both formats read pasted text.** `available_formats()` lists `bibtex` and `ris` by default
  (`LITERATURE["BIB_FORMATS"]` default). `parse()` on a text handle holding one BibTeX entry, and
  one holding one RIS entry, each give one entry, and `to_csl_json()` returns its title.
- **How identifiers are stored.** An `ItemIdentifier` of type ISBN is stored as written,
  `978-0-262-03384-8`, hyphens kept; a DOI is stored with its letter case, `10.1000/ABC`. A DOI
  written as a link is refused at the model (`validate_doi`); only the CSL JSON converter strips the
  `doi.org` prefix (`normalize_doi`). Duplicate matching therefore has to compare DOIs ignoring
  case and ISBNs ignoring hyphens and spaces (FR-009).

The add and edit pages are rebuilt by #223 before this feature; their state on `main` today is the
tabbed form, so the permission behaviour above is what #223 keeps (ADR 0036), not the layout.

## The code on `main` after the three merges (2026-12-15)

From 015.

- **Citations are drawn on the server.** `literature.ui.citations.CitationFormatter().format(csl,
  style, language)` returns an object with `html`, `text` and `in_text`, or `None` when no style rule
  reaches the record. `ItemCitationDraftView` already answers a CSL JSON record that is not saved, for
  anyone who may add or change a reference. A result is drawn by the same formatter, so no citation
  library runs in the browser (ADR 0040).
- **The duplicate matcher exists.** `literature.duplicates.find_duplicates(entries)` matches a DOI and
  an exact title and returns the earliest stored reference for each entry. The import pages call it.
  It has no ISBN, no PubMed id and returns one match, not every match.
- **The editor has its seams.** `item_form.html` holds `data-editor-seam="find"` above the type tiles
  and `data-editor-seam="refill"` in the header. `literatureEditor.load(state, source)` replaces the
  whole state, marks it unsaved and shows the source above the form. `csl_state(csl)` and
  `EditorState.from_csl` turn CSL JSON into the state the editor posts; `EditorState.make_key(state)`
  makes the citation key; `EditorState.validate(state)` returns the problems by field path.
- **Saving.** A JSON post of `{"state": ...}` to the add page answers `{"ok": true, "pk", "url",
  "title"}` or 400 with `{"ok": false, "errors": {...}}`. One add of a found result is that post.
- **Permissions.** `ItemCreateView` asks for `literature.add_item`; `ItemUpdateView` for
  `literature.change_item`; `AddOrChangePermissionMixin` admits either. A visitor who is not signed in
  is redirected, a signed-in user without the permission gets 403.
- **Settings.** `LITERATURE` keys are read where they are used and checked when the site starts
  (`literature.importers.config`, `literature.ui.catalogue`), each naming the key it refuses.
- **Imports of pasted text.** `available_formats()` lists the configured formats by name; each has
  `parse()` on a text handle and `to_csl_json()`.
- **Dependencies installed already.** `requests` and `beautifulsoup4` are present as transitive
  packages; neither is named by the package, and `deptry` would flag using them. The standard library
  (`http.client`, `ipaddress`, `socket`, `html.parser`) covers everything this feature needs.

## What already exists

From 015.

| Piece | Where the search stopped |
|---|---|
| Formatting a result as a citation | This repo: `literature.ui.citations.CitationFormatter` (FS-011). |
| Turning CSL JSON into editor state | This repo: `literature.ui.editor.csl_state` and `EditorState.from_csl`. |
| The citation key of a found result | This repo: `EditorState.make_key`. |
| Checking and storing a found result | This repo: `EditorState.validate` and `EditorState.save` through the add page's JSON post. |
| Reading a pasted BibTeX or RIS entry | This repo: the configured formats, `literature.importers.config.available_formats`. |
| Matching a stored reference | This repo: `literature.duplicates`, extended. |
| Cleaning and checking a DOI, an ISBN, a PubMed id | This repo: `literature.validators` (`normalize_doi`, `validate_doi`, `validate_isbn`, `validate_pmid`) and `IdentifierNormalizer.normalize_isbn`. |
| Add-or-change permission | This repo: `AddOrChangePermissionMixin` and `ADD_PERMISSION`, `CHANGE_PERMISSION` in `literature.ui.views`. |
| Per-user limit and the day's cache | Django: the cache framework (`django.core.cache`). |
| A system check | Django: the system check framework. |
| A cache key safe for any identifier | Django: `hashlib` over the recognised value. |
| Fetching a page, redirects by hand, a size cap | The standard library: `http.client`; no installed package pins the checked address. |
| Deciding whether an address is public | The standard library: `ipaddress` (`is_global` and the loopback, link-local, multicast, reserved, unspecified and private properties). |
| Reading a page's meta tags | The standard library: `html.parser.HTMLParser`. |
| Reducing markup to text | Django: `django.utils.html.strip_tags`, `html.unescape`. |
| The find box, results and dialog's look | The prototype: `editor.html`, `editor.js` and `index.css`, ported (plan P-8). |
| Writing the matching Python for ISBN and PubMed | New code, inside the one matcher. |
| Recognising a line, the sources, the cleaning of a registry's record | New code: no installed package reads these registries; the rules are the prototype's, rebuilt test-first. |
| Comparing the form with the registry's record | New code. |

## Planning notes, answered

From 015. Each answers a note in [planning-notes.md](planning-notes.md) by its name.

- **Prototype.** Adopted. Read whole; the screens and decisions are the agreed design and the plan's
  P-8 names each piece ported and where it lands.
- **The look this feature ports.** Adopted. The start screen's find box and results go to
  `literature/ui/templates/cotton/literature/find-box.html` and `find-result.html`; the refill dialog
  to `refill-dialog.html`; the behaviour to `item-form.js` as new methods of the same component.
- **Reference lookup (`literature.lookup`).** Not adopted as a core module: the lookup sits in
  `literature.ui.lookup` because the rewritten README rule says the front end looks a reference up and
  the core opens no connection (decisions D13).
- **Editor state.** Adopted: `csl_state`, `EditorState.validate`, `save` and `make_key` are reused.
- **Citation formatting.** Adopted: FS-011's server-side formatter draws each result.
- **Duplicate matching.** Adopted and extended in the one matcher (D14).
- **Sources.** Adopted as decided in the issue; every source goes through one fetch function that
  checks the address, the size, the redirects and the time.
- **Security lens at review.** Adopted: the review applies the security checks; the address checks are
  tested without touching the network.
