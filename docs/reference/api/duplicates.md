# `literature.duplicates`

Finding the references the catalogue already holds. The import pages call it to flag entries, and a
project's own pages can call it for the same answer.

```python
from literature.duplicates import find_duplicates

held = find_duplicates([{"DOI": "https://doi.org/10.1093/gji/ggz376"}, {"title": "A new title"}])
# {0: <Item: ...>}: the first entry is held already; the second is not
```

An entry is held already when a stored reference has the same DOI, or the same title. A DOI is
compared as the catalogue stores one (without its `https://doi.org/` address or `doi:` label),
ignoring case. A title is compared whole, ignoring case (a capital outside ASCII included, on every database) and the space around it, and a title shorter
than `MIN_TITLE_LENGTH` is never compared. When a DOI and a title name different references the
DOI wins, and among several references that match, the earliest stored is named. A fixed number of
queries answers any number of entries. Nothing is merged: the answer is the stored reference, to show beside the
entry. The decision is recorded in [ADR 0038](../../adr/0038-an-import-flags-entries-the-catalogue-already-holds.md).

`find_matches` answers the wider question: every stored reference an entry matches, as a list per
entry. It compares the four kinds in `DEFAULT_KINDS`, DOI first, then ISBN, PubMed id and title, and
`kinds` names the ones to compare. Each reference is listed once, and the earliest stored comes first
within a kind. An ISBN is compared without hyphens and spaces on both sides, so a stored
`978-0-262-03384-8` is found by `9780262033848`. A fixed number of queries per kind answers any number of entries.
`find_duplicates` is the first match of `find_matches` on DOI and title only, so the import pages
never match an ISBN or a PubMed id.

```python
from literature.duplicates import find_matches

matches = find_matches([{"ISBN": "978-0-262-03384-8", "title": "Introduction to Algorithms"}])
# {0: [<Item: ...>, ...]}: every stored reference that shares the ISBN or the title
```

`doi_key`, `isbn_key`, `pubmed_key` and `title_key` are the keys it compares: the DOI as stored, the
ISBN as digits and `X`, the PubMed id and the trimmed case-folded title, each an empty string when an
entry has nothing to compare. `held_by_identifier` and `held_by_title` are the queries behind
them: each returns the stored references by comparable form, earliest stored first.

```{eval-rst}
.. automodule:: literature.duplicates
   :members:
   :show-inheritance:
```
