# Research: Find a Reference by Its Identifier

## Assumptions checked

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
