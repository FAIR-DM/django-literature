# Planning notes: Find a Reference by Its Identifier

Notes for research and planning, one per paragraph. The build answers each by name.

**Prototype.** This feature comes from the prototype on branch `prototype-reference-pages`, recorded in #213. Read its `PROTOTYPE.md` whole: this feature is "1. Find a reference to add" and "3. Check a record against its DOI" under Features, joined as two stories of one feature, and its row in "How it is built". Its screens and the decisions under "Decisions" are agreed; the build ports them.

**The look this feature ports.** The add page's start screen and results and the refill dialog in `reference_pages/templates/reference_pages/editor.html`, and `find`, `lookup`, `quickAdd`, `addAll`, `review`, `refillFromDoi`, `diff`, `applyRefill` in `reference_pages/static/reference_pages/editor.js`, landing in `literature/ui/templates/literature/ui/item_form.html` (and partials) and `literature/ui/static/literature/item-form.js` as the editor change leaves them. The plan names each; the design review fails a plan that redraws a screen the prototype already has.

**Reference lookup.** `lookup.py`; `LookupView`; called from the add page and the refill dialog. Should become `literature.lookup` (a module beside `literature.importers`), with the view in `literature.ui`. This feature builds it.

**Editor state.** `state.py` `item_state`, `csl_state`, `validate_state`, `save_state`; built by the editor change (#223), reused here.

**Citation formatting.** Built by FS-014, reused here for the results.

**Duplicate matching.** Built by #221, reused here.

**Sources, decided in the issue.** doi.org content negotiation (Crossref, DataCite; arXiv through its DataCite DOI), Open Library (ISBN), NCBI esummary (PubMed), a page's `citation_*` meta tags then Open Graph (web addresses), and the package's own BibTeX and RIS formats. Web addresses are fetched only when they resolve to a public host: private, loopback and link-local addresses refused, size and redirects capped. Every request carries a user agent with a contact address from a setting; lookups are limited per user and cached for a day. Duplicates are matched exactly; looser matching is #214. The prototype's `fetch` checks none of the address, size or redirect rules, sends no contact address and sets no limit ("Faked or skipped" in `PROTOTYPE.md`).

**Security lens at review.** This feature touches signing in and who may change records, and fetches addresses an editor types, so the security lens applies at review.
