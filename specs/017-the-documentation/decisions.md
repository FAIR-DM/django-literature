# FS-017 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/005-import-references-ris/decisions.md (D40, where the generated mapping tables are published; also FS-005's, whose page it is)

The section below keeps the FR-, US- and T-numbers it cites as written, and they belong to old specification 005 (importing RIS), named in its "From 005." line. A T-number names a task in its task list, `tasks.md`, which is not carried over. The page paths it names (`docs/ris-mapping.md`, `docs/bibtex-mapping.md`, `docs/data-model.md`, `docs/index.md`) are the paths of the time; "Where the code differs", at the end, says where the pages are now.

## Generated pages

From 005.

### D40 — The mapping tables go in a new `docs/ris-mapping.md`, not in `docs/data-model.md`


**Ambiguity**: T035 names `data-model.md` as the home for the RIS tag table, reference-type table,
contributor-role resolution, date precedence, `SN` resolution and citation-key scheme. Two things
in the merged repository disagree with that. `docs/data-model.md` is about the *relational* model —
`Item`, `Name`, `ItemName`, `ItemDate`, `ItemIdentifier` and their CSL JSON equivalents — and says
nothing about any import format. And the sibling feature that had the identical task published its
tables as `docs/bibtex-mapping.md`, a separate page in the toctree.

**Chosen**: a new `docs/ris-mapping.md`, mirroring `docs/bibtex-mapping.md` in structure and in
mechanism, added to the `docs/index.md` toctree next to it. `docs/data-model.md` is not touched.
The page is generated from the mapping tables themselves by a `_mapping_document()` in
`literature/importers/ris.py`, and a test asserts the published file equals the generator's current
output, exactly as `tests/test_importers/test_bibtex.py:1101` does for BibTeX. FR-012 is satisfied
by the tables existing, published and current — not by their being in one particular file.

**Why defensible**: writing format-specific tables into the relational data-model page would make
two unrelated subjects share a document, and would leave a reader comparing this package's two
importers looking in two different places for the same kind of information. The generated-plus-
asserted mechanism is the part that actually matters: a hand-maintained mapping table drifts from
the code the first time a tag is added, and drifts silently, which is the same defect shape this
feature has now corrected three times. Following the task text literally would have discarded a
working solution the previous feature already built and proved.

**Why this is a ruling and not a task edit by a builder**: deciding that a maintainer-approved task's
named file is the wrong file is not a builder's call. It is recorded here, before assignment, so
US-5 builds on a settled question rather than discovering it. `tasks.md` T035 is amended in place
with a forward-tag to this entry rather than rewritten, per the standing convention for superseded
text.

**Revisit if**: the two mapping pages grow enough shared material — CSL variable descriptions,
say — that a single generated "import mappings" page with a section per format reads better than
two. That is a docs consolidation, not a change to what either page must contain.

**ADR:** none — build process: which docs file the generated mapping tables land in.

## Where the code differs

What the code on the default branch does where the text above says otherwise.

### Generated pages

- **The mapping pages moved** (005's D40). The documentation was filed by page type and then reorganised around a homepage and sections (https://github.com/FAIR-DM/django-literature/issues/188). The two pages are now `docs/reference/format-mapping/bibtex.md` and `docs/reference/format-mapping/ris.md`, listed by `docs/reference/format-mapping/index.md` under the Reference section, not in `docs/index.md`'s table of contents. The relational data model page is `docs/reference/data-model.md`.
- **The tests follow the pages.** `tests/test_importers/test_bibtex.py::TestPublishedMapping::test_the_document_on_disk_matches_the_tables` and `tests/test_importers/test_ris.py::TestPublishedMapping::test_the_document_on_disk_matches_the_tables` compare each page with `_mapping_document()` in `literature/importers/bibtex.py` and `literature/importers/ris.py`; the docstrings of both say how to regenerate the page.
