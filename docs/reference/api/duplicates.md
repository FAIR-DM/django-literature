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
ignoring case. A title is compared whole, ignoring case and the space around it, and a title shorter
than `MIN_TITLE_LENGTH` is never compared. When a DOI and a title name different references the
DOI wins, and among several references that match, the earliest stored is named. Two queries answer
any number of entries. Nothing is merged: the answer is the stored reference, to show beside the
entry. The decision is recorded in [ADR 0038](../../adr/0038-an-import-flags-entries-the-catalogue-already-holds.md).

`doi_key` and `title_key` are the two keys it compares: the DOI as stored and the trimmed lower-cased title,
each an empty string when an entry has nothing to compare.

```{eval-rst}
.. automodule:: literature.duplicates
   :members:
   :show-inheritance:
```
