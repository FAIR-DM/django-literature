### Fixed

- `from_csl_json()` imports a date whose `date-parts` start is not numbers and whose end is, such as `[["spring"], [1999, 6]]`, instead of refusing the whole record. The original `date-parts` are kept in `raw_date_parts` and exported as given, and no end date is stored.
