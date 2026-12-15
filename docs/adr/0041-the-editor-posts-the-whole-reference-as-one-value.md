# ADR-0041 — The editor posts the whole reference as one value

- **Status:** Accepted
- **Context date:** issue 223, `literature/ui/editor.py`
- **Supersedes:** [ADR 0032](0032-a-related-row-is-kept-by-being-rendered.md) and
  [ADR 0034](0034-a-date-slot-is-a-field-of-the-form.md), and in part
  [ADR 0031](0031-completion-suggests-a-spelling-never-a-record.md)

## Context

Adding and editing a reference was one Django form with a set of related rows for each contributor
role and one for identifiers, spread over four tabs. A person's work could be refused on a tab they
were not looking at. The page had to render every row of every set so that a save kept it
(ADR 0032), the dates were six form fields (ADR 0034), and the family-name suggestions were a
`<datalist>` of the first 2000 stored names in every page (ADR 0031).

## Decision

The editor page holds the reference in one value and posts it back as one value. The value is
plain JSON: the type, the citation key, every column of the reference, the contributors, the
identifiers and the dates. With its script the page posts `{"state": {...}}` as JSON and is
answered with the saved reference's address, or with every problem keyed by the part it belongs to
(`fields.title`, `contributors.2.family`, `dates.issued.end`). The page does not work without its
script. For a script or a test that posts a form, the same value in the form field `state` is read
too, and the page is drawn again with the problems and everything typed.

`literature.ui.editor.EditorState` reads the value, checks all of it and writes all of it in one
transaction. Nothing is written when any part is wrong. A save replaces the reference's contributor
and identifier rows with the value's rows, so those rows have new keys after every save, even when
nothing changed, and the reference's modified time moves. A date slot is updated in place, so its
row keeps its key.

The guarantees ADR 0032 and ADR 0034 gave, and how they hold now:

- **A stored value is never lost by a save that did not mean to remove it.** The page opens with every
  stored column, contributor, identifier and date in the value, so saving what the page opened
  with changes nothing. A contributor, an identifier or a date is removed only because the person
  removed it from the value.
- **A slot the page did not draw is left alone.** A date slot the value does not name keeps its
  stored date. A date held only as imported text keeps its text when its slot is cleared, and keeps
  it beside a date typed over it.
- **Parts the page does not offer are never written.** A name's citation-processor flags and a date's
  season, circa flag and raw parts are not in the value, so no save can change them.
- **A name record is never edited under another reference.** A row that changes a name record
  another reference also credits gets a record of its own. A record nothing else credits is
  updated in place. Entering a name never links to a stored record (ADR 0003, ADR 0017).

Suggestions for a contributor row's family name come from a request as the person types, answered
with spellings only: at most ten, "Family, Given" or an organisation's name, each once, never the
identifier of a record. The rule of ADR 0031 stands: completion suggests a spelling and never a
record. Only its mechanism changes, from a `<datalist>` carried in every page to a request.

## Consequences

- `ItemForm`, its contributor and identifier sets and the page layout built for them are removed
  (`literature.ui.forms.ItemForm`, `NameForm`, `ItemIdentifierForm`, `literature.ui.inlines`,
  `literature.ui.formlayout`).
- A project that replaced a piece of the old form replaces the editor's pieces instead; the page's
  parts are components that take the value's parts.
- The citation shown beside the form is asked for as the person types, from a view that formats a
  reference that is not saved yet and stores nothing.
- A caller that is not the page, such as an API, can post the same value. The checks and the write
  are the editor state's, not the page's.
- A hand-made post that leaves a column out saves that column as empty, as a form post did. The
  value is the whole reference, so what it leaves out it does not hold.

## What this rules out

- Saving part of a reference. A partial value is read as a complete one.
- A suggestion that carries an identifier, however it is drawn.
