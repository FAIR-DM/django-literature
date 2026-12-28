# Settings

django-literature reads one Django setting, `LITERATURE`, a dict whose keys are listed below. Every
key is optional.

```python
# settings.py
LITERATURE = {
    "BIB_FORMATS": [
        "literature.importers.bibtex.BibTeXFormat",
        "literature.importers.ris.RISFormat",
        "myproject.formats.EndNoteXMLFormat",
    ],
    "CATALOGUE_VIEW": "literature.ui.views.ItemListView",
    "LOOKUP_CONTACT": "library@example.org",
    "LOOKUP_LIMIT": 60,
    "LOOKUP_LIMIT_PERIOD": 3600,
}
```

`LITERATURE` itself must be a dict. Anything else raises `ImproperlyConfigured`.

## `BIB_FORMATS`

- **Type:** a list or tuple of dotted paths to `BibFormat` subclasses.
- **Default:** `["literature.importers.bibtex.BibTeXFormat", "literature.importers.ris.RISFormat"]`.
- **What it does:** declares the file formats the installation can import, through
  `literature.importers.available_formats()` and `get_format()` and on the front end's import form.
  Setting it replaces the default list, so a project that adds a format and keeps BibTeX and RIS
  lists all three.
- **What it accepts:** each path must import to a `BibFormat` subclass with a `name`. Paths are
  resolved on first read and cached. A path that does not import, or imports to something else,
  raises `ImproperlyConfigured` naming it, and so does a format that leaves a stage unimplemented
  or sets no `name`. A single path not wrapped in a list also raises `ImproperlyConfigured`.

## `CATALOGUE_VIEW`

- **Type:** a dotted path to a class-based view.
- **Default:** `"literature.ui.views.ItemTableView"`, the catalogue as a table.
- **What it does:** chooses the view the catalogue route, `literature:item-list`, serves. The other
  routes are unaffected. Requires the `literature.ui` app.
- **What it accepts:** `literature.ui.views.ItemListView` for the catalogue as cards, or a subclass
  of either view. It is read on each request. A path that is not a string, does not import, or is
  not a class-based view raises `ImproperlyConfigured` naming it.

## `LOOKUP_CONTACT`

- **Type:** a string, an email address or a web address.
- **Default:** `""`.
- **What it does:** the address a lookup by identifier gives the outside services it asks, in the
  user agent of each request, so a service can reach whoever runs the site if a request causes
  trouble. Requires the `literature.ui` app.
- **When it is wrong or unset:** a value that is not a string, or holds a character outside Latin-1 or
  a control character such as a line break (a request header cannot carry it), raises
  `ImproperlyConfigured` naming the key, and the system check reports it as `literature_ui.E001`. Unset or empty, the check reports the
  warning `literature_ui.W001`, which names the key.

## `LOOKUP_LIMIT`

- **Type:** an integer above zero.
- **Default:** `60`.
- **What it does:** how many lookups one editor may make in each `LOOKUP_LIMIT_PERIOD`. Requires the
  `literature.ui` app.
- **When it is wrong:** a bool, zero, a negative number, a float or a string raises
  `ImproperlyConfigured` naming the key, and the system check reports it as `literature_ui.E002`.

## `LOOKUP_LIMIT_PERIOD`

- **Type:** an integer above zero, in seconds.
- **Default:** `3600`, one hour.
- **What it does:** the length of the period `LOOKUP_LIMIT` counts over. Requires the `literature.ui`
  app.
- **When it is wrong:** a bool, zero, a negative number, a float or a string raises
  `ImproperlyConfigured` naming the key, and the system check reports it as `literature_ui.E003`.

## System checks

`literature.ui` registers one check on the three lookup keys. Django runs it before it serves or
migrates, so an error stops the site.

| Identifier | Level | Raised when |
|---|---|---|
| `literature_ui.W001` | Warning | `LOOKUP_CONTACT` is unset or empty. |
| `literature_ui.E001` | Error | `LOOKUP_CONTACT` is not a string, or holds a character a request header cannot carry (outside Latin-1, or a control character). |
| `literature_ui.E002` | Error | `LOOKUP_LIMIT` is not an integer above zero. |
| `literature_ui.E003` | Error | `LOOKUP_LIMIT_PERIOD` is not an integer above zero. |

An error carries the message the setting's own `ImproperlyConfigured` carries. When `LITERATURE` is
not a dict, each of the three errors is reported.
