# Importing

Django Literature imports references from CSL JSON, BibTeX and RIS. CSL JSON is read by the
converters, record by record. BibTeX and RIS files are read by import formats, which report what
happened to every entry. People using the web interface can also import a file from the
catalogue, as described in [Importing a file](../ui/import-pages.md). New formats
can be added.

## Import CSL JSON

Pass a record to `from_csl_json()`:

```python
from literature.converters import from_csl_json

csl = {
    "id": "Jennings2019",
    "type": "article-journal",
    "title": "A new compositionally based thermal conductivity model",
    "author": [
        {"family": "Jennings", "given": "S"},
        {"family": "Hasterok", "given": "D"},
    ],
    "issued": {"date-parts": [[2019, 8, 16]]},
    "DOI": "10.1093/gji/ggz376",
}

item = from_csl_json(csl)
```

To give the new item a primary key it already had elsewhere, as when moving references from
another store, pass `pk`:

```python
item = from_csl_json(csl, pk=42)
```

Each record is stored with its contributors, dates and identifiers in one transaction, so a record
that fails stores nothing, whether you call it for one record or through `from_csl_json_list()`. `from_csl_json()` raises `ValidationError` when:

- `type` is absent or not a known CSL item type,
- both `citation-key` and `id` are absent or blank,
- an identifier value fails its format check, such as a malformed DOI,
- a contributor has none of `family`, `given` or `literal`, such as an empty `{}` name object.

```python
from django.core.exceptions import ValidationError

try:
    item = from_csl_json({"type": "article-journal"})  # no id or citation-key
except ValidationError as exc:
    print(exc.messages)
```

To import a list, pass it to `from_csl_json_list()`. It skips a record it cannot store, logs a
warning for it, and returns the items it did store:

```python
import json

from literature.converters import from_csl_json_list

with open("references.json") as f:
    items = from_csl_json_list(json.load(f))
```

The citation key is stored as given, even when another reference already has it. See
[Why citation keys may repeat](references.md#why-citation-keys-may-repeat).

## Import a bibliography file in code

Look the format up by name with `get_format()`, then import the file. Rehearse first with
`dry_run=True`: every stage runs and nothing is written.

```python
from literature.importers import get_format

with open("library.bib") as handle:
    preview = get_format("bibtex")().import_file(handle, dry_run=True)

if preview.ok:
    with open("library.bib") as handle:
        result = get_format("bibtex")().import_file(handle)
```

Every entry the file held is in the result, under `created`, `skipped` or `failed`. One unreadable
entry does not stop the rest of the file:

```python
print(f"{len(result.created)} stored, {len(result.failed)} could not be read")

for entry in result.failed:
    label = entry.handle or f"entry {entry.index}"
    print(f"  {label}: {entry.reason}")
```

A name that is not configured raises `UnknownFormat`. How BibTeX and RIS fields land in the models
is listed in the format mapping for [BibTeX](../reference/format-mapping/bibtex.md) and
[RIS](../reference/format-mapping/ris.md).

## Add an import format

1. Subclass `BibFormat`, and give it a `name` and a `label`:

   ```python
   from django.utils.translation import gettext_lazy as _

   from literature.importers import BibFormat, SkipEntry


   class EndNoteXMLFormat(BibFormat):
       name = "endnote-xml"
       label = _("EndNote XML")

       def parse(self, file):
           yield from iter_records(file)

       def handle_for(self, raw):
           return raw.label

       def to_csl_json(self, raw):
           if raw.is_note:
               raise SkipEntry(_("not a bibliographic entry"))
           return csl_json_from_record(raw)
   ```

   `parse()` yields the file's entries one at a time, and `to_csl_json()` turns one entry into a
   CSL JSON record. `handle_for()` is optional: override it when entries have names of their own,
   such as a cite key. Raise `SkipEntry` for something recognised that is not a reference, and
   `EntryError` for an entry that cannot be read.

2. Add its dotted path to the `BIB_FORMATS` key of the `LITERATURE` setting. The list replaces the
   default, so keep the formats you still want:

   ```python
   # settings.py
   LITERATURE = {
       "BIB_FORMATS": [
           "literature.importers.bibtex.BibTeXFormat",
           "literature.importers.ris.RISFormat",
           "myproject.formats.EndNoteXMLFormat",
       ],
   }
   ```

`get_format("endnote-xml")` now returns the class, and the import page offers its label. The
format gets the whole workflow from `BibFormat`: the loop, the per-entry transaction, the dry run
and the report. Each step is an ordinary method that can be overridden. What that takes on is
recorded in [ADR 0006](../adr/0006-an-imported-entry-is-atomic.md) and
[ADR 0007](../adr/0007-the-import-runner-catches-everything.md). The setting is described in
[Settings](../reference/settings.md), and the classes in
[`literature.importers`](../reference/api/importers.md).
