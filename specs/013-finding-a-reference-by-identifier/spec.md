# FS-013: Finding a reference by its identifier

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp)

Most people adding a reference already hold an identifier for it, and the registries behind those identifiers answer with the whole record. On the add page, an editor pastes a DOI (bare, as a link or with `doi:`), an ISBN, a PubMed id, an arXiv id, a web address, or a BibTeX or RIS entry, one or several, and sees each one found and drawn as a citation in their citation style, with what the line was read as. They add a result in one action, add every result at once, or open it in the editor filled in to check it first. A result the catalogue may already hold carries a warning linking to the stored reference, and is still addable. A line that finds nothing says why in a sentence. On the edit page of a stored reference with a DOI, an editor checks the form against the DOI registry: every difference is listed beside the registry's value, empty fields come ticked, and applying fills the form without saving. The server asks the registries only when an editor asks, contacts only public addresses it has checked, keeps each answer for a day and limits how often one editor may look up. A developer sets the contact address the requests carry and the limit, and the site checks those settings when it starts.

## User stories

### US-1 — An editor finds a reference by pasting the identifier they hold — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** an editor on the add page, **When** they paste a DOI, bare, as a doi.org or dx.doi.org link or with a `doi:` prefix, and choose Find, **Then** the reference the DOI registry holds for it is shown as a citation, with its reference type and a note naming the DOI it came from.
2. **Given** an arXiv id, bare, with an `arXiv:` prefix or as an arxiv.org link, **When** it is found, **Then** the reference comes from the DOI arXiv registers for it, with its arXiv page as its address.
3. **Given** an ISBN-10 or ISBN-13 whose check digit is right, with or without hyphens, spaces or an `ISBN` prefix, **When** it is found, **Then** the book comes from Open Library with the title, authors, publisher, place, year and page count Open Library holds, and the note says so.
4. **Given** a PubMed id, bare digits or with a `PMID` prefix, **When** it is found, **Then** the reference comes from NCBI and keeps its PubMed id; **when** PubMed lists a DOI for it that the registry knows, **Then** the record comes from the DOI registry and still keeps the PubMed id.
5. **Given** a web address (http, https, or starting `www.`), **When** it is found, **Then** the page's citation tags are read, else its Open Graph tags, else its title; a page whose tags name a DOI the registry knows is found through the registry; otherwise it is found with its address and today as the date it was accessed.
6. **Given** a BibTeX or RIS entry pasted, **When** it is found, **Then** it is read by the site's own format of that name with no outside service asked, and a paste holding several entries gives one result per entry.
7. **Given** several lines pasted, one per line, **When** the editor chooses Find, **Then** each line gets its own result, found or not, the last line first; a line repeated in the paste, or already listed and not failed, gives no second result.
8. **Given** one line still being looked up, **When** the others answer, **Then** it shows the line as typed, as being looked up, and the others are shown as they arrive, announced to a screen reader.
9. **Given** a found record carrying a registry's own type (Crossref's `journal-article`, `book-chapter`, `proceedings-article`, `posted-content`), bookkeeping (counts, licences, funders, reference lists) or markup in its title or abstract, **When** it is shown, **Then** it has the matching CSL type, holds only what the catalogue stores, and its text is plain and escaped.
10. **Given** an identifier anyone looked up in the past day, **When** an editor looks it up again, **Then** the answer comes from the site's cache and no outside service is asked.
11. **Given** one of the examples under the box (a DOI, an ISBN, an arXiv id and a PubMed id), **When** the editor chooses it, **Then** it fills the box and is found.

### US-2 — An editor adds what was found in one action, or every result at once — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a found result, **When** the editor chooses Add to catalogue, **Then** a reference is stored holding what the result showed, with a citation key made from its first author and year, and the result says it was added with a link to open it; no message is left for the next page.
2. **Given** a found result the catalogue's checks refuse (an identifier in a form the catalogue does not accept, say), **When** the editor adds it, **Then** nothing is stored and the editor opens filled in with it, the problems listed against their fields.
3. **Given** more than one found result, **When** the editor chooses Add all, **Then** the results not flagged as already held are added one after another, each saying it was added, and flagged results stay for the editor to decide one by one. **Given** a result in that run that the catalogue refuses, **Then** adding stops there and that result opens in the editor.
4. **Given** a result in the list, found or failed, **When** the editor removes it, **Then** it leaves the list and nothing is stored.

### US-3 — An editor opens a found reference in the editor to check it first — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a found result, **When** the editor chooses Check and edit first, **Then** the editor opens filled in with everything the result holds and a note over the form naming where it came from, and nothing is stored until they save.

### US-4 — An editor is warned when the catalogue may already hold a found reference — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a found result whose DOI matches a stored reference's ignoring letter case and any link or `doi:` prefix, whose ISBN matches ignoring hyphens and spaces, whose PubMed id matches, or whose title is a stored title written the same way apart from case and the space around it, **When** it is shown, **Then** it carries "Already in the catalogue:" with a link to each matching stored reference, named by its title and year.
2. **Given** a flagged result, **When** the editor chooses Add anyway, **Then** it is added as any result is.
3. **Given** a title shorter than nine characters, **When** a result holds it, **Then** it raises no warning by its title.

### US-5 — An editor is told why a line found nothing — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a line that finds nothing, **When** its result is shown, **Then** it shows the line as typed and one sentence saying why: it is not something the page can look up; no such DOI, arXiv paper, book or PubMed record; the service named did not answer; the page could not be opened or has no title to cite; the address points at a host the site will not contact; the entry could not be read; the site does not read that format; the record has no citation data; or the lookup limit is reached, with when to try again.
2. **Given** a web address that resolves, directly or after a redirect, to a private, loopback, link-local or other address that is not public, **When** it is looked up, **Then** no request is made to that address and the line says the address points at a host the site will not contact.
3. **Given** a page larger than the cap, or more redirects than the cap, **When** it is looked up, **Then** the line says the page could not be opened.
4. **Given** an editor at the lookup limit, **When** they ask for a line that needs an outside service, **Then** that line says the limit is reached and when to try again, and a pasted BibTeX or RIS entry is still read.
5. **Given** a BibTeX or RIS entry pasted on a site whose configured formats leave that format out, **When** it is looked up, **Then** the line says the site does not read that format.
6. **Given** a line of BibTeX among lines of DOIs, **When** the paste is found, **Then** that line says it is not something the page can look up.

### US-6 — An editor checks a stored reference against its DOI — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the edit page of a stored reference whose form holds a DOI the editor's own check accepts, **When** the editor looks at "Links and identifiers", **Then** "Check against the DOI" is offered, appearing and disappearing as the DOI becomes valid or not; on the add page, and on a form with no valid DOI, it is not.
2. **Given** the editor checks against the DOI, **When** the registry answers, **Then** a dialog lists every difference with the form's current value beside the registry's: the reference type, each field, each date, each identifier and each role's contributor list.
3. **Given** the list, **When** it is shown, **Then** each difference where the form is empty starts ticked and each where the form holds another value starts unticked; a value the registry does not hold is never listed, and a DOI in another letter case is no difference.
4. **Given** ticked differences, **When** the editor applies them, **Then** the form is filled in with the registry's values for exactly those, a taken contributor list replaces that role's list in the registry's order and leaves other roles alone, the editor is told how many were applied and that saving keeps them, and nothing is stored until they save.
5. **Given** a form that already holds everything the registry holds, **When** the editor checks, **Then** they are told everything matches and nothing is offered to apply.
6. **Given** unsaved changes, including a DOI typed and not yet saved, **When** the editor checks, **Then** the form as it stands and the DOI it now holds are what is compared.
7. **Given** a DOI the registry does not know, a registry that does not answer, or an editor at the lookup limit, **When** the editor checks, **Then** they are told why in a sentence and the form is unchanged.
8. **Given** the dialog, **When** it opens and closes, **Then** focus moves into it and back to the button, Escape closes it, and the window stays where it was.

### US-7 — An editor looks up only with the permission the page needs — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a visitor who is not signed in, **When** they ask for a lookup from the add page or a check against the DOI, **Then** they are sent to sign in.
2. **Given** a signed-in user without the add permission, **When** they ask for a lookup from the add page, **Then** they are refused; one holding only the add permission is answered.
3. **Given** a signed-in user holding the change permission and not the add permission, **When** they check a reference against its DOI, **Then** the check runs; one holding only the add permission is refused.

### US-8 — A developer sets the address a lookup gives and how often an editor may look up — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `LITERATURE["LOOKUP_CONTACT"]` set, **When** any lookup asks an outside service, **Then** the request's user agent names the package and carries that address; unset, it names the package alone.
2. **Given** `LITERATURE["LOOKUP_LIMIT"]` and `LITERATURE["LOOKUP_LIMIT_PERIOD"]` set, **When** an editor makes lookups that need an outside service, **Then** they are refused once they pass the limit within the period, a cached answer counting as a lookup, and each editor has their own count; unset, the limit is 60 an hour.
3. **Given** a changed setting, **When** the next lookup runs, **Then** it reads the new value.

### US-9 — A developer is told when a lookup setting is missing or wrong — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the web interface installed and no contact address set, or an empty one, **When** the site starts, **Then** the system check warns `literature_ui.W001`, naming `LOOKUP_CONTACT`, and lookups still work.
2. **Given** a contact address that is not a string or holds a character a request header cannot carry, a limit or period that is not an integer above zero (a bool, zero, a negative number, a float or a string), or a `LITERATURE` setting that is not a dict, **When** the site starts, **Then** it refuses to start with an error naming the key: `literature_ui.E001` for the contact address, `E002` for the limit and `E003` for the period.

### US-10 — A developer puts the find box or the DOI check on a page of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a page of the developer's own built inside the editor's Alpine component `literatureEditor`, with `editor_config` from the catalogue's views, **When** it draws `<c-literature.find-box />`, **Then** it gets the box, the examples and the results the add page shows, each result drawn by `<c-literature.find-result>`.
2. **Given** that page, **When** it draws `<c-literature.refill-button />` and `<c-literature.refill-dialog />`, **Then** it gets the check against the DOI the edit page shows.
3. **Given** a template of the same name earlier on the template search path, **When** the page is drawn, **Then** the developer's template is used.

## Behaviour

### The find box

- On the add page's start screen, above the type tiles, `item_form.html` draws `<c-literature.find-box>` for a user holding `literature.add_item` (FS-012 owns the page). The box is a textarea that grows with its text, a Find button, four examples to try and the hint "Several at once? Put one on each line."; Enter finds a single line that is not a BibTeX or RIS entry. Below it, a polite live region lists one `<c-literature.find-result>` per entry and, when more than one is found, a bar with "N found" and "Add all N".
- `find` in `literature/ui/static/literature/item-form.js` posts the paste to `LookupSplitView` (`literature:item-lookup-split`, `POST lookup/split/`), which answers `{"items": [{"text", "kind", "label", "typed"}]}` from `split_paste` and fetches nothing. The script then posts each item to `LookupView` (`literature:item-lookup`, `POST lookup/`) on its own, so each shows as looked up independently. A request the server does not answer at all shows "The lookup didn't answer. Check your connection and try again."
- `LookupView` answers `{"results": [...]}`: for a record found, `source`, `type`, `type_label`, `citation_html` (already escaped), `citation_text`, `drawn`, the editor's `state` and the stored references it may duplicate (`title`, `url`, `year`); for a line that found nothing, its reason's `code` and sentence. Each result's citation is formatted by `CitationFormatter` (FS-011) in the user's stored style (`CitationPreferences.style_for`) and the site's language; a record the style cannot draw shows its title instead. The state is read with `csl_state` (FS-012), inside a transaction that is rolled back; a record whose identifiers alone the catalogue refuses is read without them and gets each back as a plain row, so adding it reports the problem against its field; any other record that cannot be read is a result saying the entry could not be read. The view never answers 500 for a record.
- A result has a status: looking up, found, adding, added or failed. A found one shows its type, "From <source>", the citation, the warning when it has matches, and Add to catalogue (Add anyway when flagged), Check and edit first, and Not this one. An added one shows its title, "Added to the catalogue." and Open. A failed one shows the line as typed, the sentence and Remove.
- `quickAdd` posts `{"state": ..., "quick": true}` to the add page's own address, which saves it as the editor does and leaves no message for the next page (FS-012). A refused add opens the result with `review`, which loads its state into the editor with the source shown over the form (`load(state, source, true)`) and lists the problems. `addAll` adds the unflagged found results in turn and stops at the first refused.

### Recognising a line

- `recognise` in `literature/ui/lookup/recognise.py` trims a line and any trailing `.`, `,` or `;`, then tries, in order: a DOI (`normalize_doi`, then `validate_doi`; a doi.org address is a DOI), an arXiv id (`ARXIV_BARE_RE`, `ARXIV_LINK_RE`, version dropped), an ISBN (`IdentifierNormalizer.normalize_isbn`, `validate_isbn` checks the check digit), a PubMed id (`PMID` prefixed, or 5 to 9 bare digits, `validate_pmid`) and a web address (`https://` added to one starting `www.`). The first that matches wins; nothing else is something to look up. Each `Recognised` carries its kind, its value, a label naming what was found (an ISBN's says it is from Open Library) and the line as typed.
- `split_paste` reads a paste that starts with `@` or `TY  -` as one entry item for the whole paste, labelled "BibTeX entry" or "RIS entry"; anything else as one item per non-blank line, in order, a line repeating an earlier one's kind and value left out ([ADR 0042](../../docs/adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md)).

### Asking the sources

- `look_up(line, user)` in `literature/ui/lookup/service.py` reads a pasted entry at once, never counted. Any other line that is something to look up is counted against the user first (`over_limit`), then answered from the cache or its source (`ask`). Answers are kept in the site's default cache for a day (`ANSWER_SECONDS`) under a key made from the kind and a digest of the value, a DOI lower-cased first. A found record and a registry's "no such record" are kept; a timeout, a service that did not answer or a record with no citation data are not.
- `literature/ui/lookup/sources.py`: `doi` asks `https://doi.org/<DOI>` for CSL JSON (`CSL_ACCEPT`), the DOI quoted in the path, and refuses an answer with no title as having no citation data; `arxiv` asks the DOI `10.48550/arXiv.<id>` and sets the address to `https://arxiv.org/abs/<id>`; `isbn` asks Open Library's books API and builds a `book`; `pubmed` asks NCBI's esummary and, when the summary lists a DOI the registry knows, returns the registry's record with the PubMed id added, else builds an `article-journal` from the summary; `url` fetches the page, reads its tags with `PageTags` (`citation_*` first, then Open Graph, then `<title>`; at most `MAX_PAGE_NAMES` authors), hands a tag naming a DOI (`citation_doi`, `dc.identifier`, `prism.doi`) to the registry, and adds the final address and today as accessed; `entry` reads a paste with the configured format named `bibtex` or `ris` (`get_format`, FS-003), one record or reason per entry.
- `clean_csl` in `literature/ui/lookup/clean.py` keeps only the variables the catalogue stores, maps Crossref's types to CSL types for a Crossref record (`CROSSREF_TYPES`; a type the catalogue does not hold becomes `document`), reduces markup in the title, abstract and container title to plain text (a JATS abstract loses its section title), keeps the first entry of a list-valued ISSN, ISBN, title or container title, drops a `URL` that only repeats the DOI's address, and turns an organisation given as `{"name": …}` into a literal name.
- Every sentence is one of the fixed reasons in `literature/ui/lookup/reasons.py` (`NOT_LOOKUPABLE`, `NO_RECORD`, `UNREACHABLE`, `PAGE_UNOPENED`, `NO_TITLE`, `HOST_REFUSED`, `ENTRY_UNREADABLE`, `FORMAT_UNREAD`, `LIMIT_REACHED`, `NO_DATA`), each with a stable code. `Missed.sentence` names what was asked for when a registry has no such record (`NO_RECORD_FOR`), the service when it did not answer (`UNREACHABLE_FOR`), and how long to wait at the limit.

### Fetching safely

- Every outside request goes through `fetch` in `literature/ui/lookup/fetch.py`, with the standard library's `http.client`. Only `http` and `https` on ports 80 and 443 are fetched. The host is resolved once per hop, every address it resolves to must be public (`is_public`, unwrapping IPv4-mapped, IPv4-compatible and `64:ff9b::/96` addresses), and the connection is made to a checked address (`CheckedHTTPConnection`, `CheckedHTTPSConnection`), each tried in turn, so a name that answers differently a second time cannot reach a private one ([ADR 0043](../../docs/adr/0043-lookups-contact-only-public-addresses-they-have-checked.md)). Redirects are followed by hand, each checked again, up to `MAX_REDIRECTS` (5). A body is read up to `MAX_BYTES` (1 MiB), each step times out after `TIMEOUT` (10 s) and the whole fetch after `DEADLINE` (20 s). Every request carries the user agent `user_agent()` builds: the package and its version, and the contact address when one is set.

### The check against the DOI

- On the edit page of a stored reference, `item_form.html` draws `<c-literature.refill-button>` in the aside of "Links and identifiers" and `<c-literature.refill-dialog>` after the editor's other dialogs (FS-012 owns the page). The button shows while `refillDoi` is true. `refillFromDoi` opens the dialog and posts the form's state to `RefillView` (`literature:item-lookup-refill`, `POST lookup/refill/`).
- `RefillView` reads the state with `EditorState.from_value`, takes the first DOI row `validate_doi` accepts (`doi_of`; none gives "The form holds no valid DOI to check against."), looks it up with `look_up` (so it counts against the limit and uses the day's cache), reads the record with `csl_state` and answers `{"ok": true, "source", "rows"}` from `differences` in `literature/ui/refill.py`, or `{"ok": false, "message"}`. It stores nothing.
- `Differences.rows` lists the type, then each field (`GROUPS`), each date slot by its parts, each identifier type (a DOI compared ignoring case) and each contributor role (names compared as written), only where the record holds a value the form does not match, whitespace ignored. Each row carries `name`, `label`, `group`, `kind`, `current`, `found`, `value`, `empty` and `ticked`, ticked when the form's value is empty.
- The dialog shows a busy note, the server's sentence, "Everything matches what the registry holds." or the rows as one list with Now and Registry beside each, and an Apply button counting the ticked rows. `applyRefill` puts the ticked rows into the form (`applyRefillRow`: a held identifier is replaced, a role's rows are replaced by the registry's with no stored name record kept), marks the form unsaved, closes the dialog and says "N changes applied. Save to keep them."

### Who may look up

- `LookupSplitView` and `LookupView` (both `LookupTextView`) ask for `literature.add_item`, and `RefillView` for `literature.change_item`; each takes only a JSON post carrying a CSRF token, and a body that is not JSON or holds no text (or no state object) is a 400. A visitor who is not signed in is sent to sign in and a signed-in user without the permission is refused (ADR 0036, FS-006).

### The settings and their checks

- `literature/ui/lookup/config.py` reads `LITERATURE["LOOKUP_CONTACT"]` (`contact`, default `""`), `LOOKUP_LIMIT` (`limit`, default `DEFAULT_LIMIT`, 60) and `LOOKUP_LIMIT_PERIOD` (`period`, default `DEFAULT_PERIOD`, 3600 seconds) on every call, raising `ImproperlyConfigured` naming the key for a wrong value.
- `over_limit` counts in a fixed window per user: the key names the user and the current period, is created with `cache.add` and raised with `cache.incr`, and the answer past the limit is the seconds until the next period. Under the dummy cache nothing is counted and nothing is limited; without a shared cache each process counts its own.
- `check_lookup_settings` in `literature/ui/checks.py`, registered by `LiteratureUIConfig.ready` (`literature/ui/apps.py`), calls each reader: a raised error becomes `literature_ui.E001`, `E002` or `E003` with the reader's message, and an empty contact address the warning `literature_ui.W001`. The checks run only where `literature.ui` is installed.

### Translation

- Every reason, every label a recognised line carries, the find box's and the dialog's words, and the sentences the script shows (drawn by `<c-literature.editor-text>` and read by the script, FS-012) are translatable, as are the settings' error messages.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's planning notes: [planning-notes.md](planning-notes.md).

- **A pasted line is recognised from the line itself** (ADR 0042). Each result names what the line was read as, so a wrong reading is seen before anything is stored. Choosing the format of an uploaded file stays as ADR 0029 and ADR 0039 put it.
- **Lookups contact only public addresses they have checked** (ADR 0043), connecting to the checked address, with the standard library and no new dependency.
- **The package looks a reference up only when an editor asks.** It never syncs with a registry (README, "Not a sync client").
- **The lookup lives in the web interface** (`literature/ui/lookup/`), not the core, and promises no Python API.
- **One definition of "already held"**, FS-003's matcher, asked for DOI, ISBN, PubMed id and title here; matching is exact, and a warning never blocks.
- **"Add all" leaves flagged results out**, so a batch never adds a reference the editor was warned about without looking at it.
- **The check against the DOI compares the form as it stands**, lists only what the registry holds, ticks only what the form leaves empty, and stores nothing.
- **A contributor list is replaced, never merged**, since names are never matched to stored records.
- **Each page's lookup asks for the permission that page needs**: add on the add page, change on the edit page.
- **Every line that needs an outside service counts**, cached or not; a pasted entry never does. A missing contact address warns and never blocks.

## Out of scope

- The add and edit page that host the find box and the check, the editor's state and saving: FS-012.
- Finding what the catalogue already holds (`literature/duplicates.py`) and the configured import formats: FS-003. Reading BibTeX and RIS: FS-004, FS-005.
- Who may read and write, and installing the web interface: FS-006.
- Formatting citations and the citation styles: FS-011.
- Importing a whole file through the web interface: FS-014. Choosing a stored reference in a project's own form: FS-015.
- The demo's contact address and its walk through the add page: FS-018. The documentation site: FS-017.
- Looser duplicate matching (https://github.com/FAIR-DM/django-literature/issues/214). Keeping records in step with a registry, or checking a reference against anything but its DOI. Lookups through other services (Google Scholar, Semantic Scholar, library catalogues). Looking up without JavaScript.

## Code

- `literature/ui/lookup/__init__.py` (`look_up`, `split_paste`)
- `literature/ui/lookup/recognise.py` (`Recognised`, `recognise`, `split_paste`, `is_entry`, `entry_label`, `doi`, `arxiv`, `isbn`, `pubmed`, `url`, `ARXIV_BARE_RE`, `ARXIV_LINK_RE`)
- `literature/ui/lookup/service.py` (`look_up`, `ask`, `read_entry`, `over_limit`, `answer_key`, `Found`, `Missed`, `ANSWER_SECONDS`, `READERS`)
- `literature/ui/lookup/sources.py` (`doi`, `known_doi`, `arxiv`, `isbn`, `pubmed`, `summary_record`, `url`, `entry`, `PageTags`, `LookupFailed`, `CSL_ACCEPT`, `MAX_PAGE_NAMES`, `DOI_TAGS`)
- `literature/ui/lookup/fetch.py` (`fetch`, `hop`, `check_host`, `is_public`, `connect_checked`, `CheckedHTTPConnection`, `CheckedHTTPSConnection`, `user_agent`, `FetchFailed`, `Fetched`, `MAX_BYTES`, `MAX_REDIRECTS`, `TIMEOUT`, `DEADLINE`)
- `literature/ui/lookup/clean.py` (`clean_csl`, `CROSSREF_TYPES`, `plain_text`, `literal_name`, `csl_type`)
- `literature/ui/lookup/reasons.py` (`Reason`, `REASONS`, `NO_RECORD_FOR`, `UNREACHABLE_FOR`, and each reason)
- `literature/ui/lookup/config.py` (`contact`, `limit`, `period`, `DEFAULT_LIMIT`, `DEFAULT_PERIOD`)
- `literature/ui/refill.py` (`Differences`, `differences`)
- `literature/ui/checks.py` (`check_lookup_settings`, `SETTINGS`; check ids `literature_ui.E001`, `literature_ui.E002`, `literature_ui.E003`, `literature_ui.W001`), registered in `literature/ui/apps.py` (`LiteratureUIConfig.ready`)
- `literature/ui/views.py` (`LookupTextView`, `LookupSplitView`, `LookupView`, `RefillView`); `literature/ui/urls.py` (`item-lookup-split`, `item-lookup`, `item-lookup-refill`); `literature/ui/editor.py` (`EditorConfig.build`: `lookup_split_url`, `lookup_url`, `refill_url`)
- `literature/duplicates.py` (`find_matches`: FS-003's, used here)
- Templates: `literature/ui/templates/cotton/literature/find_box.html` (`<c-literature.find-box>`), `find_result.html` (`<c-literature.find-result>`), `refill_button.html` (`<c-literature.refill-button>`), `refill_dialog.html` (`<c-literature.refill-dialog>`); their place in `literature/ui/templates/literature/ui/item_form.html`
- `literature/ui/static/literature/item-form.js` (`find`, `lookup`, `fillEntry`, `quickAdd`, `addAll`, `review`, `remove`, `useExample`, `queryKey`, `refillDoi`, `refillFromDoi`, `applyRefillRow`, `applyRefill`)
- Settings: `LITERATURE["LOOKUP_CONTACT"]`, `LITERATURE["LOOKUP_LIMIT"]`, `LITERATURE["LOOKUP_LIMIT_PERIOD"]`
- Tests: `tests/test_ui/test_lookup/` (`test_recognise.py`, `test_sources.py`, `test_service.py`, `test_fetch.py`, `test_clean.py`, `test_reasons.py`, `test_config.py`), `tests/test_ui/test_refill.py`, `tests/test_ui/test_checks.py`, `tests/test_ui/test_views.py` (`TestLookupRoutesRequirePermission`, `TestLookupSplitView`, `TestLookupView`, `TestLookupResultsCanBeAdded`, `TestRefillView`, the find box and refill parts of `TestEditorPageStartScreen` and `TestEditorPageEditPage`), `tests/test_ui/test_editor.py` (`TestBrowserFindBox`, `TestBrowserRefill`, marked `e2e`), `tests/test_duplicates.py::TestFindMatches`
- Docs: `docs/ui/add-and-edit-form.md`, `docs/reference/api/ui.md` (the lookup views, `literature.ui.lookup.config`), `docs/ui/displaying.md` ("Put the find box on your own page", "Put the DOI check on your own page"), `docs/reference/settings.md` (`LOOKUP_CONTACT`, `LOOKUP_LIMIT`, `LOOKUP_LIMIT_PERIOD`, "System checks"), `README.md` ("Not a sync client"), `CONTEXT.md` (Lookup, Result, Contact address, Difference), and `docs/adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md`, `0043-lookups-contact-only-public-addresses-they-have-checked.md`
