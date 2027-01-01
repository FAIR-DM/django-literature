### Fixed

- A date the package could not read now survives a round trip through CSL JSON. `to_csl_json()` writes a date's `raw` text, including a date held only as `raw`, and `from_csl_json()` keeps the original `date-parts` when the end of a span is not numbers, so the export gives the span back as it was given.
