# FS-009 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/spec.md (from its Clarifications: the intake question on whether the page is the whole record; the clarification scan's opening line and its question on what addresses a reference's page)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/decisions.md (D2, a reference page is addressed by primary key; D9, the scalar-field helper ships inside the UI app, also FS-006's)

Each section below keeps its own R- or D-number, and the D-, FR-, SC-, US- and T-numbers it cites belong to the old specification named in the section's "From 0NN." line: 006 is browsing the catalogue in an opt-in front end (its reference page is now FS-009, its contributor, journal and publisher pages FS-010, its installation FS-006, its reference component and card FS-007 and its list FS-008). A T-number names a task in that specification's task list, `tasks.md`, and a plan D-number a decision in its `plan.md`; neither file is carried over. Bare issue numbers (#45) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`. The clarifications, which were 006's questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## The whole record on one page

From 006, clarification session 2026-08-11 (intake).

- Q: The request names contributors, dates and identifiers on the reference page, but an item also stores every scalar CSL field of its own — publisher, volume, page, container title, abstract, and the rest. Is the page the whole record or a minimal one? → A: The whole record. The scalar fields are shown as a labelled set alongside the three related collections, and a field the item does not carry is omitted rather than rendered blank.

## How a reference's page is addressed

From 006, clarification session 2026-08-11 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: What addresses a single reference's page? → A: The item's primary key. A citation key is explicitly not globally unique — the store resolves collisions per import batch by suffixing — so it cannot address a page without inventing a uniqueness the model does not have. The citation key is displayed on both pages and never used to address one.

From 006.

### D2 — A reference page is addressed by primary key, never by citation key
**Ambiguity**: The citation key is the human-facing handle for an item and the obvious candidate for
a readable URL.

**Chosen**: The primary key addresses the page. The citation key is displayed on both pages and
never used to address one.

**Why defensible**: `CONTEXT.md` is explicit that a citation key is indexed but **not** globally
unique — uniqueness is resolved per import batch, with `from_csl_json` suffixing collisions. Two
items may therefore share a key across batches. Addressing a page by it would either resolve to an
arbitrary one of several items or require a uniqueness the model does not have and this feature has
no mandate to add. Readable URLs are a real want, but they are a change to the store's key
semantics, which is a feature of its own.

**ADR:** docs/adr/0015-a-reference-page-is-addressed-by-primary-key.md

## Where the field helper lives

From 006.

### D9 — The scalar-field helper ships inside the UI app, not the core
**Ambiguity**: The helper that walks an item's non-empty scalar fields duplicates an idiom already
in-line in three places in the core, which reads as an argument for putting it in `literature/utils/`.

**Chosen**: `literature/ui/fields.py`, beside its only caller. The three in-line copies stay as they
are, and deduplicating them stays a follow-up.

**Why defensible**: The deduplication is the only thing that would justify a core module, and the
same decision declines to do it — so the core would gain a module shipped to every core-only
consumer with one caller inside an optional app. That contradicts FR-006, which exists to keep this
feature out of the core entirely, and Article III, which forbids indirection without a present second
use. If the three copies are ever unified, the helper moves to `utils/` then, with the second caller
that earns it.

**ADR:** none — where one helper file sits, with one caller, inside the boundary ADR-0016 already draws.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### What the page is made of

- **A title block, a sidebar and sections, not a labelled set beside three collections** (the intake answer under "The whole record on one page": "The scalar fields are shown as a labelled set alongside the three related collections"; R3: `<c-data-field>` "is the reference page's scalar-field unit"). The page was redesigned in https://github.com/FAIR-DM/django-literature/issues/222 and brought to the agreed prototype in https://github.com/FAIR-DM/django-literature/issues/237. `literature/ui/templates/literature/ui/item_detail.html` opens on a title block (a type badge, the year, the status, the language, the title, the authors, the other roles, where it appeared), keeps a sidebar labelled "Cite and find" (Find it, Export, and Edit, Copy link and Delete), then draws the abstract, the keywords, a timeline, the details under headings, two lists of related references and a line saying when the reference was added and last changed. No `<c-data-field>` is used: the details are a grid of labels and values. The page's own pieces are components of the package (`<c-literature.abstract-fold>`, `<c-literature.complete-record>`, `<c-literature.copy-button>`, `<c-literature.detail-actions>`), the type badge is FS-007's and the citation bar along the foot is FS-011's.
- **The worked-out parts live in one class.** `ReferencePage` (`literature/ui/reference_page.py`), put in the context as `reference` by `ItemDetailView.get_context_data`, works out the byline (`Credits`), where it appeared (`venue`), the identifiers and "Read online" (`identifiers`, `open_link`), the timeline, the detail sections, the keywords, the completion prompt and the related lists, all from what `ReferencePage.with_credits` prefetched.

### Fields and their labels

- **No scalar-field helper** (R6: "This feature extracts it once into `literature/utils/fields.py`"; D9: "`literature/ui/fields.py`, beside its only caller"). Neither file exists. `ReferencePage.detail_sections` reads the field names listed in `DETAIL_SECTIONS` (Publication, Other titles, Original publication, Archive and holding, Legal, Physical) and leaves out a value of `None`, an empty string or `False`, and a section left with nothing. The title block's fields, the abstract, the keywords, the note and the annotation are drawn by name in the template. `categories` (a list) and `custom` (key-value pairs) are not drawn; they travel in the CSL JSON download (FS-011).
- **A label follows the reference's type** (R6: "FR-020's 'human-readable label' is `field.verbose_name`"). `FieldLabels.label(item.type, name)` (`literature/ui/fieldgroups.py`) gives the label the field carries on that type, so a journal article's container is its "Journal" and a chapter's its "Book title".

### Contributors

- **Authors are a byline and the other roles a title-page line** (R6: "`ItemName.Meta.ordering = ["item", "role", "order"]` … the reference page needs no ordering logic of its own"). `Credits` takes the author-role credits in their stored order for the byline, naming eight (`BYLINE_NAMES`) and counting the rest behind "and N more". `Credits.others` groups the other roles with editors first, then in the order `NameRole` declares them, each in its stored order and introduced as a title page says it ("Edited by", "Translated by": `ContributorGroups.TITLE_LABELS`, `literature/ui/contributors.py`). That ordering is the page's own, not the store's.

### Dates

- **A timeline only when there are two dates or more** (006's US2 scenario 4: "each date is said in plain words … and the text as imported"). `ReferencePage.timeline` says each date with `PlainDate` (`literature/ui/dates.py`), in the order of `TIMELINE_ORDER`, and `shows_timeline` draws it only when there is more than one. A reference whose one date is its issued date shows that year in the title block (`Item.year`, which reads only the issued date); a single date held only as text, such as "circa 1922", has no year and is not drawn on the page. `docs/ui/catalogue.md` says a date held only as text "is not drawn on the page", which is true only when it is the reference's one date.

### Identifiers

- **More identifiers are followable than the first version linked** (006's FR-024: a resolvable location, and a DOI through `https://doi.org/`). `ReferencePage.href_for` links a value that `web_url` (`literature/ui/links.py`) accepts as an `http` or `https` address, a DOI through `https://doi.org/`, a PubMed id through PubMed, a PubMed Central id through PubMed Central and an ISBN through Open Library. Identifiers are listed DOI first (`IDENTIFIER_ORDER`), and each has a copy button.

### Related references

- **Six each, newest change first, matched on the first sixty authors** (006's FR-055 names neither a number nor an order). `ReferencePage.by_same_authors` matches the first sixty authors (`RELATED_AUTHORS`) on spelling with `spelling_q`, and both it and `in_same_journal` (the same container text, ignoring case) hold at most six references (`RELATED_LIMIT`), most recently changed first. The sixty-author bound came after a reference with more than a thousand authors failed to open on SQLite (`test_a_reference_with_more_than_a_thousand_authors_opens`).

### Who sees what

- **The edit prompts follow a permission, not a sign-in** (006's US2 scenario 7: "a signed-in editor"). `ItemDetailView.get_context_data` sets `can_edit` and `can_delete` from `literature.change_item` and `literature.delete_item` (ADR 0036, FS-006). With `can_edit` the page draws "Complete this record", Edit, and, when there is no abstract, "No abstract yet" with a link that opens the editor on it; with `can_delete` it draws Delete.
