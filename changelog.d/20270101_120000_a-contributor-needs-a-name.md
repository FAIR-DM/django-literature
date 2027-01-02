### Fixed

- A contributor with no family name, given name or literal can no longer be stored: `Name.full_clean()` and `Name.save()` raise a `ValidationError` saying a contributor needs a name. A CSL JSON record that carries an empty name object such as `{}` is refused whole, like a record with any other part that cannot be stored.
