### Fixed

- A CSL JSON record refused at an identifier, a date or a name no longer leaves its reference stored: `from_csl_json()` and `from_csl_json_list()` store the whole record or nothing.
- An identifier of an unknown type that was imported from `custom` is held once. Removing it from a reference now removes it from the CSL JSON download too, and the upgrade drops the copy that earlier imports left in `custom`.
- A BibTeX entry whose `doi`, `isbn`, `issn` or `url` holds a value that cannot be recovered is imported whatever its length, with the value kept under `custom["bibtex"]` beside the entry's other kept fields. Previously a value over 500 characters failed the whole entry, and a shorter one was stored as an identifier of type `doi`, `isbn`, `issn` or `url`.
- `upgrade_literature` keeps the row's reference type over the type in the stored JSON, as the upgrade guide says.
