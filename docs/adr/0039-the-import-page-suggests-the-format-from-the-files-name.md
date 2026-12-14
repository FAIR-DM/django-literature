# ADR-0039 — The import page suggests the format from the file's name

- **Status:** Accepted
- **Context date:** issue #221, `literature/ui/importing.py`
- **Supersedes:** [ADR 0029](0029-the-format-is-chosen-never-detected.md)

## Context

ADR 0029 made the reader choose the format from a list, because detection that looks inside a file
fails silently: a file that opens like one format and is another is imported as the wrong thing and
reported as created. Choosing every time, though, makes the reader tell the page what their own
file's name already says.

## Decision

The import page suggests the format from the end of the file's name (`.bib` and `.bibtex` for
BibTeX, `.ris` and `.enw` for RIS) the moment a file is chosen. The suggestion is always shown, as
the selected one of the buttons that name every configured format, and the reader can change it
before anything is read. A name that says nothing, or names a format the installation has not
configured, suggests nothing.

Nothing looks inside the file to decide. The server reads the format the reader submitted, never the
file's name or content, so a wrong suggestion left alone is reported by the format itself ("No BibTeX
entries found. Is this a BibTeX file?") as before.

## Consequences

- The suggestion is made in the browser from a list of extensions the page carries, filtered to the
  configured formats. A project that adds a format gets it in the buttons, and gets a suggestion for it
  only if it extends `literature.ui.importing.FORMAT_EXTENSIONS`.
- A reader who does not know what their file is still has to find out. That cost falls on the one
  person who can resolve it.
- Nothing in the package may inspect an uploaded file's content to make a routing decision, which
  also rules out a content-type allowlist on the upload (ADR 0030).
