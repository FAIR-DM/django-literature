# ADR-0038 — An import flags entries the catalogue already holds

- **Status:** Accepted
- **Context date:** issue #221, `literature/duplicates.py`
- **Supersedes:** [ADR 0009](0009-an-import-never-matches-against-stored-items.md)

## Context

ADR 0009 refused every comparison of an incoming entry with what is stored, so importing a file
twice made every reference twice. The import pages now show each entry as the reference it
describes, and a person reading that list can see at a glance that the catalogue already holds an
entry. Leaving that unsaid, and adding a second copy, is the most common way a catalogue gets
cluttered.

## Decision

The import pages flag an entry whose DOI, or whose title written exactly the same way, a stored
reference already holds. A flagged entry that a preview would add starts out ticked to be left out:
it reads Skipped and links to the stored reference. Unticking it makes it read New, and confirming
adds it as a new reference. Confirming says how many entries were left out.

**Nothing is merged.** A flagged entry is never combined with, or written over, the stored
reference. The stored reference is only linked to.

The comparison lives in `literature.duplicates.find_duplicates`, a function of CSL JSON entries,
so the add page can offer the same check on a reference typed or looked up by hand. It matches a
DOI as the catalogue stores one, ignoring case, and a title whole, ignoring case and the space
around it. A title shorter than nine characters, too short to name one reference ("Preface"), is never matched on.

Looser matching, such as a title with a typo, is not attempted (#214).

## Consequences

- The import contract does not change. `BibFormat.import_file` still compares nothing, so an import
  run from code behaves as before and stores every entry it reads. The comparison is made by the
  pages, between the dry run and the confirmation.
- The preview costs two more queries however long the file is.
- A reader who knows an entry is a different reference with the same title can untick it, and
  nothing stops two references holding the same DOI by hand.
- Because only an exact DOI or an exact title is compared, an entry the catalogue holds under a
  different DOI or a retyped title is added without a flag.
