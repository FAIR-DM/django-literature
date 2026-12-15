# ADR 0040 — Citations are formatted on the server by citeproc-py

**Status:** accepted

## Context

The reference page offers a citation in seven styles and copies it with its italics. A browser could
format it with citation-js, which formats through citeproc-js. citeproc-js is licensed CPAL-1.0 or
AGPL-3.0. CPAL's Exhibit B requires every site that runs it to display a notice linking to
citationstyles.org, a duty this MIT-licensed package would pass on to every project that installs its
web interface. The constitution already names citeproc-py for citation rendering.

## Decision

**`literature.ui` formats a reference's CSL JSON on the server with citeproc-py**, using the seven CSL
style files the package ships in `literature/ui/static/literature/styles/`, each with its source and
CC BY-SA 3.0 licence beside it. citeproc-py and django-object-preferences are direct dependencies of
the `ui` extra; the core gains none.

`literature.ui.citations.CitationFormatter` is the one place a page asks for a citation. The reference
page arrives with the citation drawn, and a view of `literature.ui` answers the same formatter for
the style a reader switches to, so pages that format a reference that is not yet saved reuse it.

citeproc-py does not escape a reference's text. The formatter swaps `<`, `>` and `&` in every string of
the reference for private-use characters before formatting, swaps them back as entities afterwards, and
refuses output holding a tag other than the few a style writes (italic, bold, superscript, subscript,
small caps).

## Consequences

- No attribution notice is passed on to a project that uses the web interface, and nothing in a
  citation is fetched from outside the site.
- A reference is formatted by one code path, whatever page asks, and the page reads without JavaScript.
- A new style is a new CSL file in the package and one entry in `STYLES`.
- Changing the formatter's escaping means re-reading the guard above, not only the template layer.
