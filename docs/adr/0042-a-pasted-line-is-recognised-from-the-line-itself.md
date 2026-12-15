# ADR-0042 — A pasted line is recognised from the line itself

- **Status:** Accepted
- **Context date:** `literature/ui/lookup/recognise.py`, the find box on the add page
- **Scope:** [ADR 0029](0029-the-format-is-chosen-never-detected.md), as
  [ADR 0039](0039-the-import-page-suggests-the-format-from-the-files-name.md) rewrote it, still
  governs uploaded files. This decision is about a pasted line and replaces neither.

## Context

The add page has a box that finds a reference from what an editor pastes: a DOI, an ISBN, a PubMed
id, an arXiv id, a web address, or a BibTeX or RIS entry. Asking the editor to pick the kind from a
list first would make them name what the line already says, and a pasted DOI, a `doi.org` link and
`10.1038/nature14539` are the same thing written three ways.

ADR 0029 chose the format from a list because detection that looks inside an uploaded file fails
silently: a file that opens like one format and is another is read as the wrong thing and reported
as imported. A pasted line is different in the way that matters. It is short, the editor sees it
as typed, and nothing is stored until they choose to add the result.

## Decision

The page recognises the kind from the line itself. A DOI, an arXiv id, an ISBN with a correct check
digit, a PubMed id and a web address each have a shape of their own, and a paste that starts with
`@` or `TY  -` is an entry. A line that matches none of them is not something to look up, and the
page says so without asking anyone.

Every result names what the line was read as ("DOI 10.1093/gji/ggz376") and where the record came
from, beside the citation it draws. A line read as the wrong kind is therefore visible before
anything is stored, and the editor can remove the result or correct the line.

This rule applies to what is pasted into the find box only. An uploaded file's format is still
chosen on the import page and never read from the file's content, and the file's name still only
suggests it (ADR 0039).

## Consequences

- A line that two kinds could claim is read as the one with the stricter shape. An ISBN whose check
  digit fails and a bare number under five digits are not recognised, so they are not mistaken for
  an identifier.
- Recognition decides only which service is asked. It never stores anything, and what a service
  answers is treated as untrusted data.
- A new kind of identifier is a new shape in the recogniser and a new source, and nothing else on
  the page changes.
