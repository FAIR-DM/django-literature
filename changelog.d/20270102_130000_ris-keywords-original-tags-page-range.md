### Fixed

- The RIS import stores an entry's keywords (`KW`), journal abbreviation (`J2`) and database (`DB`) on the reference's own fields, so they are no longer only kept under `custom["ris"]`.
- The RIS import reads the original RIS specification's `A1`, `T1`, `JF` and `N2` tags for authors, title, journal and abstract when an entry has no `AU`, `TI`, `T2` or `AB`. The 2011 tag wins where an entry carries both, and the other is kept under `custom["ris"]`.
- The RIS import joins an entry's end page (`EP`) to its start page, so `SP  - 549` with `EP  - 565` is stored as the page range `549-565` rather than `549`.
