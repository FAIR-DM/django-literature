### Fixed

- `upgrade_literature` now stops before changing anything when a many-to-many join table still has a `literatureitem_id` column, or when a row links to a record that does not exist, and names the table. A failure later in the upgrade on SQLite no longer leaves the new tables and migration records beside the old ones.
