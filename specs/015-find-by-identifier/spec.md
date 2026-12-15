# Feature Specification: Find a Reference by Its Identifier

**Feature Branch**: `015-find-by-identifier`

**Created**: 2026-12-14

**Status**: Draft

**Serves**: G4 (a full front end as an opt-in app built on django-mvp) · Issue #218

**Input**: Adding a reference today means typing every field. Most people adding a reference already hold an identifier for it, and the registries behind those identifiers answer with the whole record: doi.org content negotiation returns CSL JSON, the format this package stores. An editor should be able to paste a DOI (bare or as a link), an ISBN, a PubMed id, an arXiv id, a web address, or a BibTeX or RIS entry, see the reference it names as a citation, and add it in one click, or check and edit it first in the editor, filled in. Several can be pasted at once, one per line, and added together. When the catalogue already holds a reference with the same DOI, ISBN, PubMed id or exact title, the editor is warned with a link to it, and can still add it. A line that finds nothing says why. An editor looking at a stored reference that has a DOI should also be able to check it against the DOI registry: every field, date, identifier and contributor list that differs is listed beside the registry's value, empty fields come ticked, and applying fills the form without saving.

The look is settled on the prototype recorded in #213: the add page's start screen and its results, and the comparison dialog on the edit page. This specification describes what those screens do; it does not redesign them.

## Clarifications

### Session 2026-12-14 — intake

The interpretation below was written from the issue, the prototype and its recorded decisions, and taken as agreed. Every gap it fills is listed in `decisions.md`.

- Q: Who may look a reference up? → A: Anyone who may add a reference (on the add page) or change one (on the edit page). A visitor who is not signed in is sent to sign in, and a signed-in user with neither permission is refused, as every page that changes the catalogue already does.
- Q: What does "Add all" add when some results are flagged as already in the catalogue? → A: Every found result that is not flagged. A flagged result is added only by its own "add anyway" action, one at a time, so a batch never adds a duplicate the editor did not look at.
- Q: Which matches raise the "already in the catalogue" warning? → A: A stored reference with the same DOI (ignoring letter case and any link or `doi:` prefix), the same ISBN (ignoring hyphens and spaces), the same PubMed id, or exactly the same title (ignoring letter case and surrounding spaces). Looser matching is #214.

### Session 2026-12-14 — clarification scan

- Q: What does the comparison on the edit page compare against: the stored reference or the form as it stands? → A: The form as it stands, unsaved changes included, and the DOI currently typed in it. What the editor is looking at is what is compared.
- Q: When the registry has nothing for a field the form holds, is that a difference? → A: No. Only values the registry holds are compared, so checking never offers to empty a field.
- Q: Does applying a contributor list add to the form's list for that role or replace it? → A: It replaces that role's list, in the registry's order, and leaves other roles alone.
- Q: What counts towards the per-user limit? → A: Every line that needs an outside service, whether or not the answer comes from the day's cache. A pasted BibTeX or RIS entry is read locally and never counts.
- Q: Is a pasted BibTeX or RIS entry read when the installation has removed that format from its configured formats? → A: No. The line says this site does not read that format, the same set the import page offers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An editor finds a reference by an identifier and adds it (Priority: P1)

An editor on the add page pastes one or more identifiers they already hold and sees each one found, shown as a citation. They add a found reference to the catalogue in one action, add every found reference at once, or open the editor filled in with it to check it first. They are warned when the catalogue already holds the same reference, and told why a line found nothing.

**Why this priority**: Adding by identifier is the reason for the feature: it turns typing a whole record into pasting one line. Delivered alone, it is already useful.

**Independent Test**: As an editor, open the add page, paste a DOI, a DOI link, an ISBN, a PubMed id, an arXiv id, a web address, a BibTeX entry and an RIS entry (answers from the outside services recorded), confirm each is shown as a citation saying where it came from, add one in one action, add the rest together, open one in the editor, and paste a line that is not an identifier and one the registry does not know.

**Acceptance Scenarios**:

1. **Given** an editor on the add page, **When** they paste a DOI, bare or written as a doi.org link or with a `doi:` prefix, and ask for it to be found, **Then** the reference the DOI registry holds for it is shown as a formatted citation with its reference type and a note naming the DOI it came from.
2. **Given** an editor on the add page, **When** they paste an arXiv id (bare, with an `arXiv:` prefix, or as an arxiv.org link), **Then** the reference is found through the DOI arXiv registers for it and shown with a link to its arXiv page.
3. **Given** an editor on the add page, **When** they paste a valid ISBN-10 or ISBN-13, with or without hyphens or an `ISBN` prefix, **Then** the book is found through Open Library and shown with its title, authors, publisher and year where Open Library holds them.
4. **Given** an editor on the add page, **When** they paste a PubMed id (bare digits, or with a `PMID` prefix), **Then** the reference is found through NCBI and keeps its PubMed id; when PubMed lists a DOI for it, the record comes from the DOI registry instead and still keeps the PubMed id.
5. **Given** an editor on the add page, **When** they paste a web address, **Then** the page's citation meta tags are read, then its Open Graph tags, then its title; a page whose tags name a DOI is found through the DOI registry; otherwise it is found as a web page with its address and the date it was accessed set to today.
6. **Given** an editor on the add page, **When** they paste a BibTeX or RIS entry, **Then** it is read by the site's own format of that name and shown as a citation, with no outside service asked; a pasted block holding several entries gives one result per entry.
7. **Given** a found result, **When** the editor adds it in one action, **Then** a reference is stored holding what the result showed, with a citation key made from its first author and year, and the result changes to say it was added with a way to open the stored reference.
8. **Given** a found result that would not pass the catalogue's checks (an identifier in a form the catalogue refuses, say), **When** the editor adds it in one action, **Then** nothing is stored, and the editor opens filled in with the problems listed against their fields.
9. **Given** a found result, **When** the editor chooses to check and edit it first, **Then** the editor opens filled in with everything the result holds and a note saying where it came from, and nothing is stored until they save.
10. **Given** several lines pasted at once, one identifier per line, **When** the editor asks for them to be found, **Then** each line gets its own result, found or not, and the same line pasted twice gives one result.
11. **Given** more than one found result, **When** the editor adds all, **Then** every found result not flagged as already in the catalogue is added, each result says it was added, and flagged results stay where they are for the editor to decide one by one.
12. **Given** a found result whose DOI, ISBN or PubMed id matches a stored reference's, or whose title is exactly a stored reference's title, **When** it is shown, **Then** it carries a warning linking to each matching stored reference, and the editor can still add it.
13. **Given** a pasted line that finds nothing, **When** the result is shown, **Then** it says why in a sentence: not something the page can look up; no such DOI, ISBN or PubMed record; the service could not be reached or did not answer; the page could not be opened or has no title to cite; the address points at a host the site will not contact; the entry could not be read; the site does not read that format; or the editor has reached the lookup limit for now.
14. **Given** a result in the list, **When** the editor removes it, **Then** it leaves the list and nothing is stored.
15. **Given** a web address that resolves, directly or through a redirect, to a private, loopback or link-local address, **When** the editor asks for it to be found, **Then** no request is made to that address and the line says the address cannot be looked up.
16. **Given** a reference looked up by anyone in the past day, **When** an editor looks the same identifier up again, **Then** the answer comes from the cache and no outside service is asked again.
17. **Given** an editor who has reached the lookup limit, **When** they ask for a line that needs an outside service, **Then** that line says they have reached the limit and when they can try again, and a pasted BibTeX or RIS entry is still read.
18. **Given** a visitor who is not signed in, or a signed-in user without permission to add a reference, **When** they reach the add page or ask for a lookup, **Then** the visitor is sent to sign in and the user is refused, as the add page already does.

---

### User Story 2 - An editor checks a stored reference against its DOI (Priority: P2)

An editor on the edit page of a reference that has a DOI compares what the form holds with what the DOI registry holds, sees every difference, chooses which of the registry's values to take, and has the form filled in with them, to review and save as usual.

**Why this priority**: It keeps existing records complete and correct, but it builds on the lookup Story 1 delivers and matters less than adding references in the first place.

**Independent Test**: As an editor, open the edit page of a stored reference with a DOI whose stored record lacks some fields the registry holds and disagrees on others (registry answer recorded), check it against the DOI, confirm the empty fields are ticked and the disagreements are not, apply, confirm the form shows the taken values and nothing is stored until Save. Then check a reference whose record matches the registry.

**Acceptance Scenarios**:

1. **Given** the edit page of a reference whose form holds a valid DOI, **When** the editor looks at the identifiers section, **Then** an action to check against the DOI is offered; on a form with no valid DOI, and on the add page, it is not.
2. **Given** the editor checks against the DOI, **When** the registry answers, **Then** every difference is listed with the form's current value beside the registry's: the reference type, each field, each date, each identifier, and each role's contributor list.
3. **Given** the list of differences, **When** it is shown, **Then** each difference where the form is empty starts ticked, and each where the form holds a different value starts unticked.
4. **Given** a value the registry does not hold, **When** the comparison is made, **Then** it is not listed, so checking never offers to empty a field.
5. **Given** ticked differences, **When** the editor applies them, **Then** the form is filled in with the registry's values for exactly those, a taken contributor list replaces that role's list in the registry's order, the editor is told how many were applied and that saving keeps them, and nothing is stored until they save.
6. **Given** the form already holds everything the registry holds, **When** the editor checks against the DOI, **Then** they are told everything matches and nothing is offered to apply.
7. **Given** the form has unsaved changes, including a DOI typed but not yet saved, **When** the editor checks against the DOI, **Then** the comparison uses the form as it stands and the DOI it now holds.
8. **Given** the registry does not know the DOI, cannot be reached, or the editor has reached the lookup limit, **When** the editor checks against the DOI, **Then** they are told why in a sentence and the form is unchanged.
9. **Given** a signed-in user who may change references but not add them, **When** they check against the DOI, **Then** the check runs; a user who may do neither cannot reach the edit page, as now.

---

### User Story 3 - A developer sets how the site's lookups identify themselves and how often an editor may look up (Priority: P3)

A developer running a site with the front end sets the contact address that every lookup's requests carry, as the registries ask, and may change how many lookups one editor can make in a period.

**Why this priority**: The lookups work with the defaults; setting the contact address makes a site a well-behaved client of the registries, and changing the limit is a refinement some sites need.

**Independent Test**: Set the contact address in the `LITERATURE` setting, make a lookup with outgoing requests recorded, and confirm the requests carry it. Remove it and confirm the site starts with a warning naming the setting. Lower the limit and confirm an editor is told they have reached it at the new count.

**Acceptance Scenarios**:

1. **Given** a contact address set under the `LITERATURE` setting, **When** any lookup asks an outside service, **Then** the request's user agent names the package and carries that address.
2. **Given** the front end installed and no contact address set, **When** the site starts, **Then** a system check warns that lookups will run without a contact address and names the setting; lookups still work.
3. **Given** a per-user limit set under the `LITERATURE` setting, **When** an editor makes lookups that need an outside service, **Then** they are refused once they pass that limit within its period, and the default limit applies when none is set.
4. **Given** a setting value of the wrong type (an address that is not a string, a limit that is not a positive number), **When** the site starts, **Then** it refuses to start with an error naming the key, as the other `LITERATURE` keys do.

---

### Edge Cases

- **A paste that starts with a BibTeX or RIS entry** is read as entries, one result per entry; any other paste is read one line per identifier, so a line of BibTeX among DOIs says it is not something the page can look up.
- **A DOI in another letter case** than the stored one still raises the "already in the catalogue" warning: DOIs are case-insensitive, and the catalogue stores the DOI as it was given (checked on `main`: `10.1000/ABC` is stored with its capitals).
- **An ISBN stored with hyphens** (`978-0-262-03384-8`, stored as written on `main`) matches the same ISBN found without them.
- **A title shorter than a few words** that happens to equal a stored title still raises the warning: the match is exact, and the warning never blocks.
- **A DOI that the registry answers with no citation data** finds nothing, saying the DOI has no citation data.
- **A web address on doi.org** is looked up as the DOI it names, not as a web page.
- **A web page with no title** finds nothing, saying it has no title to cite.
- **A web address whose page is larger than the cap, or which redirects more often than the cap**, finds nothing, saying the page could not be opened.
- **A found record with a type the registry names in its own vocabulary** (Crossref's `journal-article`, `book-chapter`, `proceedings-article`, `posted-content`) is shown and stored as the matching CSL type.
- **A found record carrying a registry's bookkeeping** (counts, licences, funders, reference lists) keeps only what describes the reference; the rest is not shown and not stored.
- **Text and markup in a found record** (an abstract in JATS markup, a title with HTML tags) is shown and stored as plain text, and everything shown is escaped.
- **A lookup that has not answered** shows the line as being looked up; the others carry on independently.
- **The add page without JavaScript**: the page needs JavaScript, as the redesigned editor already does (#223).

## Requirements *(mandatory)*

### Functional Requirements

**Finding and adding (Story 1)**

- **FR-001**: The add page MUST accept, in one box, a DOI (bare, as a doi.org or dx.doi.org link, or with a `doi:` prefix), an ISBN-10 or ISBN-13 (check digit verified, hyphens, spaces and an `ISBN` prefix allowed), a PubMed id (bare or with a `PMID` prefix), an arXiv id (bare, with an `arXiv:` prefix, or as an arxiv.org link), a web address (http, https, or starting `www.`), or one or more BibTeX or RIS entries.
- **FR-002**: The system MUST recognise which of those a pasted line is from the line itself, and show on each result where it came from.
- **FR-003**: DOIs MUST be found through doi.org content negotiation asking for CSL JSON (Crossref, DataCite and the other registration agencies it serves); arXiv ids through the DOI arXiv registers for each; ISBNs through Open Library; PubMed ids through NCBI's summary service, and through the DOI registry when PubMed lists a DOI; web addresses through the page's citation meta tags, then Open Graph tags, then its title, and through the DOI registry when the tags name a DOI.
- **FR-004**: A pasted BibTeX or RIS entry MUST be read by the configured format of that name and MUST NOT contact any outside service; when the site's configured formats do not include it, the line MUST say so.
- **FR-005**: Each found result MUST be shown as a formatted citation, with its reference type and its source.
- **FR-006**: A found result MUST be addable in one action, storing exactly what the result holds with an automatically made citation key; when it fails the catalogue's checks, nothing is stored and the editor MUST open filled in with the problems listed against their fields.
- **FR-007**: A found result MUST open the editor filled in with everything it holds, with a note naming its source, storing nothing until the editor saves.
- **FR-008**: Several lines pasted at once MUST each get their own result, with repeated lines shown once, and the editor MUST be able to add every found result not flagged as already in the catalogue in one action.
- **FR-009**: A found result MUST carry a warning, linking to each matching stored reference, when a stored reference has the same DOI (ignoring letter case and any link or `doi:` prefix), the same ISBN (ignoring hyphens and spaces), the same PubMed id, or exactly the same title (ignoring letter case and surrounding spaces). The warning MUST NOT prevent adding the result. This reuses the duplicate matching merged with the import pages (ADR 0038) and extends that one matcher to ISBNs and PubMed ids and to every match; the import pages keep matching a DOI and a title only.
- **FR-010**: A line that finds nothing MUST say why in one sentence, distinguishing at least: not something the page can look up; no such record; the service could not be reached or did not answer; the page could not be opened; the page has no title to cite; the address points at a host the site will not contact; the entry could not be read; the format is not read by this site; the lookup limit is reached.
- **FR-011**: The editor MUST be able to remove any result from the list without storing anything.
- **FR-012**: A found record MUST be shown and stored using CSL item types, with registry-specific types mapped to their CSL equivalents, registry bookkeeping left out, and markup in titles and abstracts reduced to plain text.

**Checking against the DOI (Story 2)**

- **FR-013**: The edit page MUST offer a check against the DOI whenever the form holds a valid DOI, and MUST NOT offer it on the add page or on a form without one.
- **FR-014**: The check MUST compare the form as it stands with the registry's record and list every difference in the reference type, each field, each date, each identifier and each role's contributor list, each with the form's value beside the registry's. Values the registry does not hold MUST NOT be listed.
- **FR-015**: Differences where the form is empty MUST start ticked; differences where the form holds another value MUST start unticked.
- **FR-016**: Applying MUST fill the form with the registry's value for every ticked difference, a contributor list replacing that role's list in the registry's order, say how many were applied, and MUST NOT store anything.
- **FR-017**: When nothing differs, the check MUST say everything matches and offer nothing to apply; when the check fails, it MUST say why and leave the form unchanged.

**Safeguards (Stories 1 and 2)**

- **FR-018**: A lookup MUST be available only to a signed-in user holding permission to add references (from the add page) or to change them (from the edit page). A visitor who is not signed in MUST be sent to the project's sign-in page, and a user without the permission refused.
- **FR-019**: A web address MUST be fetched only when every address it resolves to, including after each redirect, is a public one: private, loopback, link-local and other non-public addresses MUST be refused without being contacted. The size of a fetched page and the number of redirects MUST be capped, and every outside request MUST time out.
- **FR-020**: Every request to an outside service MUST carry a user agent naming the package and, when set, the site's contact address.
- **FR-021**: Lookups MUST be limited per user over a period; every line that needs an outside service counts, whether or not it is answered from the cache, and a pasted BibTeX or RIS entry does not.
- **FR-022**: A lookup's answer MUST be cached for a day, shared across users, so the same identifier is not asked for again within that day.
- **FR-023**: Everything a found record holds MUST be treated as untrusted input: escaped wherever it is shown, and validated by the catalogue's own checks before it is stored.

**Configuring lookups (Story 3)**

- **FR-024**: The `LITERATURE` setting MUST gain an optional key for the contact address and an optional key for the per-user lookup limit and another for the period it is counted over, each documented on the settings page with its default.
- **FR-025**: When the front end is installed and no contact address is set, a system check MUST warn, naming the key; lookups MUST still work.
- **FR-026**: A value of the wrong type for either key MUST stop the site from starting with an error naming the key, as the existing `LITERATURE` keys do.

**Documentation and the rules this changes**

- **FR-027**: The README's *Scope & philosophy* line MUST be rewritten as given under [Rules this changes](#rules-this-changes).
- **FR-028**: A new ADR of its own, numbered after the last ADR on `main` when it is written, MUST record that the add page recognises what a pasted line is from the line itself, as given under [Rules this changes](#rules-this-changes). It MUST name ADR 0029 and ADR 0039, which supersedes it for uploaded files.
- **FR-029**: The front end's documentation MUST describe finding a reference by its identifier, the warning, the reasons a line finds nothing and the check against the DOI; the settings page MUST document both new keys; `CONTEXT.md` MUST gain the feature's terms; the changelog MUST list the feature.
- **FR-030**: The demo project MUST set a contact address, and its pages MUST keep rendering with the feature in place.

### Key Entities

- **Lookup**: one pasted line (or one BibTeX or RIS entry) and its outcome: the reference found, with where it came from and any stored references it matches; or the reason it found nothing. Nothing about a lookup is stored in the database; its answer is held in the cache for a day.
- **Difference**: one place where the form on the edit page and the DOI registry's record disagree (the reference type, a field, a date slot, an identifier type, or one role's contributor list), with both values and whether the editor takes the registry's.
- **Item**, **Name**, **ItemName**, **ItemDate**, **ItemIdentifier**: unchanged. A found reference is stored through them exactly as a reference typed in the editor is.

## Rules this changes

1. **README.md, *Scope & philosophy*, "What it deliberately is not"**: "**Not an external-registry client.** It does not sync with CrossRef, PubMed, or similar services at runtime." becomes "**Not a sync client.** It never syncs with CrossRef, PubMed or similar services; `literature.ui` looks a reference up only when an editor asks." (FR-027)
2. **docs/adr/0029-the-format-is-chosen-never-detected.md**: "The reader chooses the format from a list. The package does not look at the file to work it out, and does not offer detection as an option." and "Nothing in the package may inspect an uploaded file's content to make a routing decision". The add page reads a pasted line and decides from its content whether it is a DOI, an ISBN, a BibTeX entry or an RIS entry. A new ADR of its own, "A pasted line is recognised from the line itself", naming ADR 0029 and ADR 0039, which supersedes it for uploaded files, records that the add page does so, that each result names what the line was read as so a wrong reading is visible before anything is stored, and that the rule on choosing a format (as ADR 0039 rewrote it) governs uploaded files only. (FR-028)

Checked and unchanged: GOALS.md (G3's headless core gains no front-end dependency; the lookup needs none); CONSTITUTION.md Article V (no secret is needed: the contact address is configuration, not a credential, and external input is treated as untrusted, FR-023), Article VII (any new runtime dependency the plan chooses is justified there), Article X (the new keys sit under `LITERATURE` and default so the site works out of the box), Article XII (the demo keeps rendering, FR-030); README tie-break principle 2 (the core stays UI-free); ADR 0009, CONTEXT.md's note that importing does not match stored records, and FS-011 FR-029 were rewritten with the import pages (#232), which built the duplicate matching this feature reuses; docs/ROADMAP.md R5's "Out of scope: … any live sync with external registries" records a delivered item's boundary, and this feature adds no sync.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An editor holding a DOI adds its reference to the catalogue on the add page with one paste and one action, with no field typed by hand.
- **SC-002**: Every one of the accepted kinds of input (DOI, DOI link, ISBN, PubMed id, arXiv id, web address, BibTeX entry, RIS entry) finds its reference on the add page from a recorded answer, and the stored reference matches the citation that was shown.
- **SC-003**: Every pasted line on the add page ends as either a found result or a sentence saying why it found nothing: none is left silent or unexplained.
- **SC-004**: On the add page, a result matching a stored reference by DOI, ISBN, PubMed id or exact title is warned about in every case tested, and is still addable.
- **SC-005**: No request is made to a private, loopback or link-local address from a lookup on the add page, for every address form tested, redirects included.
- **SC-006**: On the edit page, applying the registry's values changes nothing stored until the editor saves, and a reference whose record matches the registry is reported as matching with nothing to apply.
- **SC-007**: Within a day, looking the same identifier up a second time on the add page makes no second outside request.

## Assumptions

- The redesigned add and edit page (#223, merged as #233, ADR 0041) is in place, with its editor state (a reference as one value, validated and saved in one step), its automatic citation key, and its start screen for adding by hand; this feature adds the find box, its results and the comparison dialog to it.
- Citation formatting on the server (FS-014, ADR 0040) is merged first and is what draws each result as a citation, through the one formatting view that also accepts a reference that is not saved yet.
- The duplicate matching merged with the import pages (#232, ADR 0038) is what raises the warning. It matches a DOI and an exact title, so this feature extends that one matcher to ISBNs and PubMed ids and to every matching stored reference, and the import pages keep matching a DOI and a title only.
- The site's default cache is what holds a day's answers; a site without a shared cache gets a cache per process, which is still correct, only less effective.
- The outside services named here stay free and need no key. A source that later needs a key reads it from the environment (Article V).

## Boundary

- **Looser duplicate matching** (similar titles, author and year) is #214.
- **Importing a file** is the import pages (#221); pasting several BibTeX or RIS entries here adds them one result at a time, not as an import with a report.
- **Keeping records in step with a registry** on a schedule, or checking a reference against anything but its DOI (its ISBN, its PubMed id) is not part of this feature, and no page for it is added.
- **A lookup through other services** (Google Scholar, Semantic Scholar, library catalogues) is not part of this feature.
- **Looking up without JavaScript** is not offered: the editor needs it (#223).
