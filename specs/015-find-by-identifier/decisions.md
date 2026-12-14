# Decisions: Find a Reference by Its Identifier

Every place the issue and the prototype were silent, and what this specification chose. Each was
resolved without asking, from the issue (#218), the prototype's recorded decisions (#213) and the
code on `main`.

## D1 — The two stories are one feature, with a third for the developer

Finding a reference to add and checking a stored record against its DOI use the same lookup, and
the prototype's split (#213, "How it is built") joins them in one specification. The settings a
site needs (a contact address, a per-user limit) are something a developer does, not an editor, so
they are a story of their own (Story 3) rather than scenarios under an editor's story: the
specification has to say who each part is for.

## D2 — Who may look up

The prototype's lookup asks for permission to add references, which would leave a user who may
change references but not add them unable to use the check on the edit page they can reach. The
specification allows a lookup to anyone holding either permission, each from the page that needs
it (FR-018). A visitor who is not signed in is sent to sign in and a user without permission is
refused, as every writing page already does (ADR 0036; checked on `main`: the add page answers 302
to the sign-in page for a visitor, 403 for a user without `add_item`, and the edit page answers 403
to a user holding only `add_item`).

## D3 — "Add all" leaves flagged results out

The prototype's "Add all" adds every found result with no duplicate warning and leaves the flagged
ones in the list. Kept: a batch never adds a reference the editor was warned about without looking
at it, and each flagged one is still addable on its own.

## D4 — What the duplicate warning matches

The issue names DOI, ISBN, PubMed id and exact title. The prototype also compared titles with
punctuation and accents stripped, which is looser than "exact"; the specification does not, since
looser matching is #214 and the maintainer decided exact matching is enough for now (#213, 2026-12-12).
"Exact" still ignores what cannot make two references different: letter case in a DOI (DOIs are
case-insensitive, and `main` stores a DOI with the capitals it was given), hyphens and spaces in an
ISBN (`main` stores an ISBN as written), and letter case and surrounding spaces in a title. The
matching itself is built for the import pages (#221), which match DOI and title; this feature
extends it to ISBN and PubMed id rather than building a second one.

## D5 — The comparison uses the form as it stands

The prototype compares with the form, not the stored record, and looks up the DOI currently in the
form. Kept: what the editor sees is what is compared, and a DOI just typed can be checked before
saving. Values the registry does not hold are never listed, so the check can only add or replace,
never empty.

## D6 — A contributor list is replaced, not merged

Applying a role's contributor list replaces that role's list in the registry's order, as the
prototype does. Merging two lists would need name matching, which the package deliberately does
not do (names are never merged).

## D7 — What counts towards the limit

Every line that needs an outside service counts, cached or not: the limit is then predictable from
what the editor did, and a site that wants a higher limit sets one. A pasted BibTeX or RIS entry is
read locally and does not count. The limit's default and period are chosen at planning and
documented; the specification does not fix a number.

## D8 — A missing contact address warns, never blocks

The registries ask for a contact address, but Article X asks that defaults work out of the box.
Lookups run without one, and a system check warns when the front end is installed and the address
is unset, so a developer finds out before a registry throttles the site.

## D9 — Pasted BibTeX and RIS go through the configured formats

The issue says the package's own BibTeX and RIS readers. A site that removes a format from its
configured formats has said it does not read that format, and the import page already follows that
list; the add page follows it too, and says so on the line when a format is not read.

## D10 — How a paste is split

As on the prototype: a paste that starts with a BibTeX or RIS entry is read as entries, one result
each; anything else is one identifier per line, and a repeated line gives one result. A paste
mixing the two reads every line as an identifier, so the BibTeX lines say they are not something
the page can look up. That keeps the rule simple to explain; nobody is expected to mix them.

## D11 — No Python lookup API is promised

The lookup is built where the import formats live (`planning-notes.md`), but the specification
promises a developer nothing beyond the two settings. Whether the lookup is a documented public
API is a planning decision; if it becomes one, it is documented under Article VI.

## D12 — A new ADR for reading pasted lines

ADR 0029 says the package never looks at a file to work out its format. Recognising a pasted line
from its content is the same act on a smaller input, so the specification records the exception in
an ADR rather than leaving the rule to be read narrowly. The import pages run (#221) rewrites ADR
0029 for files in parallel; this feature's ADR scopes that rule to uploaded files and records why
a pasted line is different: each result names what the line was read as, before anything is stored.
