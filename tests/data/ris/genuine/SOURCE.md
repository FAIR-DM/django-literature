# Genuine RIS corpus

Test files for the RIS format. Acceptance is judged against this directory, so the result is
reproducible and no test reaches the network (FS-005, "What the import is proved against").

Every file below is published by **`asreview/citation-file-formatting`**
(<https://github.com/asreview/citation-file-formatting>) under **CC0-1.0** — public domain,
freely vendorable. Retrieved 2026-08-05 (FS-005 research.md R10). A file the producer or a third
party publishes counts as genuine; a file this project constructs does not (FS-005, "What the import
is proved against"; decisions.md D8).

None is byte-identical to what its export tool wrote today — producers change their export format
over time — but each is what its named producer actually emitted, which is what "genuine" means
here. The repo's own formatting hooks additionally trimmed trailing whitespace (a trailing space
after `ER  -`'s empty value) and a final blank line on vendoring; neither touches a tag or a value,
so nothing evidenced by these files changed.

## Which files hold the same references

**They are not all the same references.** This directory's first version said they were, following
FS-005 research.md R10, and that was wrong — corrected for FS-005 US-5 (decisions.md D36,
"What the import is proved against"). Checked by DOI against every RIS baseline upstream publishes:

| File | Reference set |
| --- | --- |
| `endnote.ris` | The matched ten. Upstream exports the same ten references through EndNote, Embase, EPPI-Reviewer, Mendeley, RefWorks and Zotero — all ten DOIs identical across the six. |
| `mendeley.ris` | The matched ten, same DOIs as `endnote.ris`. Vendored for FS-005 US-5 so cross-producer equivalence rests on genuine files. |
| `scopus.ris` | Its own ten references. Zero DOI, author or title overlap with the matched set or with `webofscience.ris`. |
| `webofscience.ris` | Its own ten again, and older material (1904–2022 against 2022–2024). |

So `scopus.ris` and `webofscience.ris` carry every producer-convention test in FS-005 US-5, which
is what they are strongest evidence for, and equivalence across those two producers rests on
`../constructed/equivalence_{scopus,webofscience}.ris` instead.

## `endnote.ris`

Source: `_baseline_endnote.ris`. EndNote is the primary support target (FS-005 decisions.md D7).

Fingerprint (FS-005 research.md R10): tags within an entry in alphabetical order, unindented
multi-value continuation lines (`KW`, `SN`), a trailing `ID` tag, no byte-order mark.

## `mendeley.ris`

Source: `_baseline_mendeley.ris`. Not a supported producer — vendored because it is a genuine export
of the same ten references `endnote.ris` holds, which is what FS-005 US-5's equivalence run needs
and what no supported-producer pair supplies.

Fingerprint: initials without punctuation (`Boisvert, C`, `Brownstein, C D`), no `SN` at all, two
`UR` tags where the second is the DOI resolver. The divergences from `endnote.ris` are genuine and
are asserted explicitly rather than smoothed over (FS-005 US-5).

## `scopus.ris`

Source: `_baseline_scopus.ris`.

Fingerprint: `DB  - Scopus`, `N1  - Export Date:`, a `scopus.com/inward/record.uri` URL,
`SN  - NNNNNNNN (ISSN)` annotated inline, `C7` (article number), a byte-order mark.

## `webofscience.ris`

Source: `_baseline_webofscience.ris`.

Fingerprint: `AN  - WOS:…`, `WE  - Science Citation Index Expanded`, `J9`/`JI`, no `UR` and no
`DB`, a byte-order mark.

## Limitations

Every record in the EndNote baseline is `TY - JOUR`, so it evidences nothing about the
chapter-editor question (FS-005 research.md R10, R4). The same is true of all twenty-five baselines
in the upstream corpus, and the two corpora that do publish genuine chapter records are GPL-3.0,
which this MIT-licensed package cannot redistribute. That case therefore rests on
`../constructed/chapter_with_editors.ris` instead, and FS-005's "What the import is proved against"
section records the substitution (FS-005 decisions.md D28).
