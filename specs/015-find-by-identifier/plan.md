# Implementation Plan: Find a Reference by Its Identifier

**Branch**: `015-find-by-identifier` · **Spec**: [`spec.md`](spec.md) · **Research**: [`research.md`](research.md)

## Summary

`literature.ui` gains a package, `literature.ui.lookup`, that recognises what a pasted line is, asks the
registry behind it, cleans the record it gets and hands back CSL JSON. Three small views serve it to
the editor: one splits a paste into the lines to look up, one looks one line up for the add page, one
checks the form against its DOI for the edit page. The add page shows each result as a citation drawn
by the formatter FS-014 built, with a warning from the duplicate matcher the import pages built, which
is extended in place. A found result is stored through the add page's own JSON post or opened in the
editor through `load(state, source)`. The find box, the results and the comparison dialog are ported
from the approved prototype into the two seams the editor left for them. A web address is fetched
only from a public address, checked and then connected to. Nothing is added to the dependencies.

## Technical Context

- **Language/Version**: Python ≥3.12, Django 5.2 / 6.0 / 6.1.
- **New dependencies**: none. Fetching uses `http.client` and `ipaddress`; page tags are read with
  `html.parser`; the answer cache and the limit use Django's cache (decisions D17, D18).
- **Storage**: none. No model, no migration. A day's answers and the per-user count live in the cache.
- **Testing**: pytest-django. No test touches the network: the fetch function takes the resolver and
  the connection from one module-level seam the tests replace, and every source is tested against
  recorded answers kept under `tests/data/lookup/`. The script's behaviour is driven in headless
  Chrome and the pages compared with the prototype before review.
- **Constraints**: no request to a non-public address, redirects included (FR-019); every answer
  untrusted and escaped (FR-023); every message translatable; the core imports nothing new.

## Constitution Check

- **I Test-first**: every task names its tests first.
- **II Simplicity, III Anti-abstraction**: one fetch function, one recogniser, one cleaner, one matcher;
  no client library, no plugin registry for sources.
- **V Security**: the address checks are tested for each address form and after each redirect; the
  contact address is configuration, not a credential.
- **VI Documentation**: the Docs section below.
- **VII Dependencies**: none added.
- **VIII i18n**: every sentence a result can carry is a translated string chosen from a fixed set of
  reasons, never built from a registry's text.
- **X Settings**: three keys under `LITERATURE`, optional, defaulted, validated naming the key.
- **XII Demo**: the demo sets a contact address and its add page keeps rendering.

## Project Structure

### Source code

```text
literature/ui/lookup/
├── __init__.py        # the package's one entry point: look_up(), split_paste()
├── config.py          # LOOKUP_CONTACT, LOOKUP_LIMIT, LOOKUP_LIMIT_PERIOD, read and checked
├── recognise.py       # what a line is; how a paste is split
├── reasons.py         # the fixed set of reasons a line finds nothing, each one sentence
├── fetch.py           # the one outside request: address checks, pinning, caps, user agent
├── clean.py           # a registry's record down to what describes the reference
├── sources.py         # doi, arxiv, isbn, pubmed, url, pasted entry
└── service.py         # the cache, the limit, the order of work for one line
literature/ui/refill.py            # differences(form_state, found_state) -> rows
literature/ui/checks.py            # the missing-contact warning, the setting errors
literature/ui/views.py             # LookupSplitView, LookupView, RefillView
literature/ui/urls.py              # lookup/split/, lookup/, lookup/refill/
literature/duplicates.py           # ISBN, PubMed id, every match (extended)
literature/ui/templates/cotton/literature/find_box.html
literature/ui/templates/cotton/literature/find_result.html
literature/ui/templates/cotton/literature/refill_dialog.html
literature/ui/templates/literature/ui/item_form.html   # fills the two seams
literature/ui/static/literature/item-form.js           # find, lookup, quickAdd, addAll, review, refill
literature/ui/tailwind/index.css                       # classes the new markup and script write
docs/adr/0042-a-pasted-line-is-recognised-from-the-line-itself.md
docs/adr/0043-lookups-contact-only-public-addresses-they-have-checked.md
tests/test_ui/test_lookup/…        # one module per source module
tests/test_ui/test_refill.py
tests/test_duplicates.py           # extended
tests/data/lookup/                 # recorded answers
```

### Where the prototype's look lands

| Prototype | Lands in |
|---|---|
| `editor.html`: the start screen's find box (textarea, "Find" button, the hint line) | `cotton/literature/find_box.html`, placed in `data-editor-seam="find"` |
| `editor.html`: one result (found with its citation, source note and type badge; possible duplicate with its link and "Add anyway"; failed with its sentence; looking-up; added; remove) and the list's "Add all" bar | `cotton/literature/find_result.html`, rendered by the box |
| `editor.html`: the refill dialog (rows with a tick, the current value struck through beside the registry's, "Everything matches", "Apply") and the button that opens it | `cotton/literature/refill_dialog.html` and a button in `data-editor-seam="refill"` |
| `editor.js`: `find`, `lookup`, `quickAdd`, `addAll`, `review`, `remove` | `item-form.js`, as methods of `literatureEditor` beside `load` |
| `editor.js`: `refillFromDoi`, `diff`, `applyRefill` | `refillFromDoi` and `applyRefill` in `item-form.js`; `diff` is `literature/ui/refill.py` (decisions D15) |
| `tailwind/index.css`: the classes the above write | `literature/ui/tailwind/index.css`, only the ones not already there |

## Design decisions

### P-1 — Recognising a line (`recognise.py`)

`recognise(line) -> Recognised(kind, value, label)` with kind one of `doi`, `arxiv`, `isbn`,
`pubmed`, `url`, `entry`, or `Recognised("", line, "")` for anything else. Order, first match wins: a
doi.org or dx.doi.org link or a `doi:` prefix or a bare `10.nnnn/…` → `doi` (value without the link or
prefix); an arxiv.org link or `arXiv:` prefix or the bare new-style id → `arxiv`; an `ISBN` prefix or a
10- or 13-digit run (hyphens, spaces allowed) whose check digit passes `literature.validators` →
`isbn` (value digits only); a `PMID` prefix or a bare run of 5–9 digits → `pubmed`; `http://`,
`https://` or `www.` → `url` (a doi.org address is a `doi`, an arxiv.org address an `arxiv`).
`split_paste(text) -> list[Recognised]`: text whose first non-blank characters are `@` (BibTeX) or
`TY  -` (RIS) is one `entry` item for the whole paste, the format read later; anything else is one item
per non-blank line, a repeated line (same kind and value) kept once, in order (D10). The label is the
sentence part shown on a result ("DOI 10.1093/gji/ggz376"). A DOI is cleaned with `literature.validators.normalize_doi` and checked with `validate_doi`; an ISBN with
`IdentifierNormalizer.normalize_isbn` and `validate_isbn`; a PubMed id with `validate_pmid` once its
`PMID` prefix is removed. New patterns are written only for arXiv ids and web addresses. A `www.`
address is fetched as `https://`. A DOI keeps the letter case it was given and is lower-cased only for
the cache key. Prototype `detect` and `split_input` are the reference for the patterns, rebuilt
test-first.

### P-2 — The one outside request (`fetch.py`)

`fetch(url, accept, max_bytes) -> Fetched(body, content_type, final_url)`. One redirect loop done by
hand, at most 5 redirects, only `http` and `https`, ports 80 and 443 only, a 10 s timeout on every
connect and read and one total deadline of 20 s for the whole call, checked before each connect and
between chunk reads, after which the call stops with the timed-out reason; the body is read in chunks and refused past `max_bytes` (1 MiB for a page, 256 KiB for a
registry answer). For each hop: the host is resolved once with `socket.getaddrinfo` (through the
module's `resolve` seam), every address returned is tested with `ipaddress`: only an address whose
`is_global` is true and that is not multicast is allowed, an IPv4-mapped, a `64:ff9b::/96` and an
IPv4-compatible (`::/96`) IPv6 address is tested as the IPv4 address it embeds, and one non-public address among several refuses the host. The connection is
then made to the checked addresses in the order `getaddrinfo` gave them, the next when one refuses,
within the deadline, by a connection class whose `connect` uses that address (the
`Host` header and the TLS server name stay the host's), so the name is never resolved a second time.
The user agent is `django-literature/<version> (reference lookup; <contact>)`, the contact from `LOOKUP_CONTACT` and left out when it is unset. Every `OSError` (including `ssl.SSLError` and `socket.gaierror`), `http.client.HTTPException`,
`ValueError` and `UnicodeError` raised while resolving, connecting, sending or reading becomes the one
exception class below, with the could-not-reach or could-not-open reason. Failures
raise one exception class carrying a reason from `reasons.py`: non-public host, too many redirects, too
large, timed out, not answered, not found (a 404 or 410 from a registry), other status. Tests replace
`resolve` and the connection factory, never a socket: a name that resolves to 127.0.0.1, 10.0.0.1,
169.254.169.254, `::1`, `fe80::1`, `fc00::1`, `0.0.0.0`, `::ffff:127.0.0.1` `64:ff9b::7f00:1`, `::127.0.0.1`, `100.64.0.1` and a decimal or hex IPv4
spelling (resolved by the resolver, not parsed by us) is refused; a public name that redirects to each
of those is refused at the redirect; the connection is made to the address that was checked even when
a second resolution would answer differently; the real connection class, with its socket-creation
seam replaced, opens its socket to the checked address and never to the host name, wraps TLS with
`server_hostname` equal to the host and sends the host in `Host`; when the first address refuses the
second is connected to; 6 redirects, an oversize body, a body that trickles in past the deadline, a
resolver failure and a TLS failure each stop with their own reason.

### P-3 — Cleaning a record (`clean.py`)

`clean_csl(record, source) -> dict`: maps Crossref's own types (`journal-article`,
`book-chapter`, `proceedings-article`, `posted-content`, `monograph`, `reference-book`,
`dissertation`, `report`, `dataset` and the rest the prototype's table lists) to CSL types; keeps only
the CSL variables the catalogue stores (`literature.converters` knows them: the variables Article IX
stores), dropping counts, licences, funders, reference lists, links and every key the catalogue does
not store; reduces JATS and HTML in title, abstract and container-title to plain text with
`strip_tags` and `html.unescape`, collapsing whitespace; reduces each list-valued variable the catalogue stores as one value (ISSN, ISBN,
title, container-title) to its first entry; limits nothing else (the catalogue's own
checks run when the result is stored, FR-023). Returns the cleaned record; never raises on a record
with unknown keys.

### P-4 — The sources (`sources.py`)

One function per kind, each taking the recognised value and returning cleaned CSL JSON or raising the
fetch exception with a reason:

- `doi`: `GET https://doi.org/<doi>`, the path built with `urllib.parse.quote(doi, safe="/")`, with `Accept: application/vnd.citationstyles.csl+json`, then
  `clean_csl`. A record with no title finds nothing: "has no citation data".
- `arxiv`: the DOI arXiv registers, `10.48550/arXiv.<id>`, through `doi`; the arXiv abstract address
  is added as `URL`.
- `isbn`: Open Library `https://openlibrary.org/api/books?bibkeys=ISBN:<digits>&format=json&jscmd=data`
  → CSL `book` with title, authors, publisher, year, ISBN, page count and URL where held.
- `pubmed`: NCBI `esummary.fcgi?db=pubmed&id=<id>&retmode=json`; the DOI it lists, when it lists one,
  goes through `doi`, and the PubMed id is added to the record either way.
- `url`: `fetch` the page (HTML only), read `citation_*` tags, then Open Graph, then `<title>` with
  `html.parser`; a tag naming a DOI goes through `doi`; otherwise a `webpage` with `URL` and `accessed`
  set to today. A page with no title finds nothing.
- `entry`: the configured format whose `name` is `bibtex` or `ris` (from the first characters) reads
  the paste with its `parse` and `to_csl_json`; a format the site removed gives the reason "this site
  does not read that format"; an entry it cannot read gives "could not be read". No `fetch` is reached.
- Unrecognised: the reason "not something the page can look up".

Each source's tests run on recorded answers under `tests/data/lookup/` (a Crossref article with JATS in
the abstract, a DataCite dataset, an Open Library book, a PubMed summary with and without a DOI, a page
with each tag family, one with only a title, one with none).

### P-5 — The cache, the limit and the order of work (`service.py`)

`look_up(line, user) -> list[Outcome]`, an `Outcome` being `Found(source, csl)` or `Missed(reason)`.
For a line: recognise it; an `entry` is read locally and returns one `Found` per entry, uncounted. Any
other kind: count it against the user in a fixed window (cache key `literature-lookup-count:<user pk>:<int(now // period)>`,
`count = cache.get(key, 0) + 1` then `cache.set(key, count, timeout=period - now % period)`, no `incr`, so every
cache backend behaves alike and the dummy cache never limits); past `LOOKUP_LIMIT` the outcome is
`Missed` with the limit reason and the time left (`period - now % period`), and nothing else runs. Otherwise the answer comes from
the cache (`literature-lookup:<kind>:<sha256 of value>`, a day) or from the source; a `Found` and a
registry's definite not-found are cached, a timeout or an unreachable service never is (decisions
D20). Counting is before the cache lookup, so a cached answer counts (FR-021).

### P-6 — The matcher (`literature/duplicates.py`)

`find_matches(entries, kinds=DEFAULT_KINDS) -> dict[int, list[Item]]` returns every stored reference
that matches, DOI first, then ISBN, then PubMed id, then title, each reference once, earliest stored
first inside a kind. `kinds` names which of `doi`, `isbn`, `pubmed`, `title` are compared. `find_duplicates`
keeps its signature and meaning and is the first match of `find_matches` with `("doi", "title")`, so
the import pages change in no way. New keys: `isbn_key` (the ISBN without hyphens and spaces, upper-
cased) and `pubmed_key`; ISBN and PubMed are matched through `ItemIdentifier` with the
`IdentifierType` values the catalogue stores, the ISBN compared with hyphens and spaces stripped in the
database (`Replace`) so `978-0-262-03384-8` matches `9780262033848`.

### P-7 — The views and routes (`literature/ui/views.py`, `urls.py`)

All three are POST only, decorated with `method_decorator(csrf_protect, name="dispatch")` as
`ItemCitationDraftView` is, JSON in and out, and answer 400 for a body that is not the
shape described.

- `LookupSplitView`, `literature:item-lookup-split`, `lookup/split/`, permission `literature.add_item`:
  `{"text"}` → `{"items": [{"text", "kind", "label"}]}`. Nothing is fetched.
- `LookupView`, `literature:item-lookup`, `lookup/`, permission `literature.add_item`: `{"text"}` (one
  item) → `{"results": [...]}`, one per outcome. A found result is
  `{"ok": true, "source": label, "type", "type_label", "citation_html", "citation_text", "drawn",
  "state", "duplicates": [{"title", "url"}]}` where `state` is `csl_state(csl)` (which already sets the citation key), `citation_html` is `CitationFormatter().format(...)`
  in the user's stored style and the active language (the formatter returns `None` for a record no style
  reaches: `drawn` false, the title shown instead), and `duplicates` come from `find_matches` with all
  four kinds. When `csl_state` refuses a record only because of its identifiers, the state is built from the record
without its identifier variables and those identifiers are appended as plain rows to
`state["identifiers"]`, so the result is shown and `EditorState.validate` reports them against their
fields when it is added (scenario 8). A record still refused (an unknown type, a malformed record) is a
missed one with the could-not-be-read reason. A missed one is `{"ok": false, "reason": <code>, "message": <sentence>}`. Both are HTTP 200.
- `RefillView`, `literature:item-lookup-refill`, `lookup/refill/`, permission `literature.change_item`:
  `{"state"}` (the form as it stands) → the DOI is read from the state's identifiers; none valid →
  `{"ok": false, "message": …}`; otherwise `look_up` the DOI (it counts against the limit) and answer
  `{"ok": true, "source", "rows": [...]}` from `refill.differences`.
- A visitor who is not signed in is redirected to sign in and a user without the permission gets 403,
  from `PermissionRequiredMixin` as the editor's own views do (FR-018).

### P-8 — The page and the script

`item_form.html` renders `<c-literature.find-box />` inside `data-editor-seam="find"` only when adding
(`item` is empty) and the user holds `add_item`, and a "Check against the DOI" button plus
`<c-literature.refill-dialog />` inside `data-editor-seam="refill"` only when editing. Both are shown
only through Alpine bindings of `literatureEditor` (`v-if`-style `x-show` on `hasDoi` for the button,
which reads the identifiers in the state: the editor already validates a DOI with its own function;
the button uses that same one). The component's URLs come from `editor_config` (three added keys), not
from attributes. The script methods are the prototype's, written against `main`'s state shape: `find()`
posts the paste to the split URL and adds one entry per item with a pending look; `lookup(entry)` posts
the item and replaces the entry with its results (an `entry` item may become several); `quickAdd(entry)`
posts `{state}` to the add page's own URL and on `ok` marks the entry added with the link, on a 400
calls `review(entry, errors)`; `addAll()` adds every found, unflagged entry, one after another;
`review(entry, errors)` calls `load(entry.state, source)` and puts the errors where the editor puts a
failed save (the editor's own error state; `load` is the one door in); `remove(entry)` drops it.
`refillFromDoi()` posts `{state: this.payload()}`, shows the rows; `applyRefill()` sets each ticked
row's value into the state through the editor's own setters for fields, dates, identifiers and a
role's contributors, counts them and shows how many, then marks the form unsaved as `load` does.
Every text the script shows is in the templates (the editor's rule, ADR 0041). Cotton components,
never `{% include %}`.

### P-9 — The comparison (`literature/ui/refill.py`)

`differences(form_state, found_state) -> list[Row]` with a row for the type, each field, each date
slot, each identifier type and each contributor role, only for values the found record holds. A row is
`{"name", "label", "group", "current", "found", "empty", "ticked", "kind"}` where `ticked` is true
exactly when the form's value is empty, a contributor role's `current` and `found` are the names in
order as text, and `found` carries the value to set (for a role, the list of contributor rows to put
in place of that role's). Values compare after trimming; a date compares as its parts. Nothing is
listed for a value the found record lacks (FR-014).

### P-10 — The ADRs and the settings check

- ADR 0042 (FR-028): a pasted line is recognised from the line itself; names ADR 0029 and ADR 0039; each
  result names what the line was read as; the rule on choosing a format governs uploaded files only.
  The number is the next one free on `origin/main` when the branch is pushed for the merge gate and is
  re-read after every rebase (`origin/main` holds up to 0041 today).
- ADR 0043 (decisions D17): lookups contact only public addresses they have checked, and connect to the
  checked address.
- `checks.py`: `literature_ui.W001` when `literature.ui` is installed and `LOOKUP_CONTACT` is unset or
  empty, naming the key; `literature_ui.E001`–`E003`, each the message of the `ImproperlyConfigured` that `config.contact()`,
  `limit()` or `period()` raises for a wrong value, so the validation is written once, in `config.py`.
  Django runs checks before it serves or migrates, so a bad value stops the site. The checks are
  registered by the `literature_ui` app and their identifiers carry its label (`literature_ui.W001`,
  `literature_ui.E001`–`E003`).

### P-11 — Order of the stories

US3 first (the settings the fetch reads), then US1, then US2. US1 in six groups: recognising and
cleaning; the fetch; the sources and the service; the matcher and the views; the page and the script;
documentation. US2 in three: the comparison and its view; the button, dialog and script; documentation.
Documentation ships in the story that introduces each name. US2 builds on US1's commit because both
edit `views.py`, `urls.py`, `item_form.html`, `item-form.js` and the stylesheet.

## Docs

Read against the constitution's *Quality bar* ("Every public API change updates README + CHANGELOG in
the same PR"; i18n clean; demo renders). This pull request carries all of it and none is left to a
release.

- `CHANGELOG.md`, under `[Unreleased]`: *Added* finding a reference by an identifier on the add page
  (what can be pasted, the citation shown, the warning, adding one or all, the reasons a line finds
  nothing), the check against the DOI on the edit page, the three `LITERATURE` keys with their
  defaults, the system check; *Changed* nothing a project must act on.
- `README.md`: the *Scope & philosophy* line as the spec's "Rules this changes" gives it, and one line
  in the Features list.
- `docs/reference/settings.md`: `LOOKUP_CONTACT`, `LOOKUP_LIMIT`, `LOOKUP_LIMIT_PERIOD`, each with its
  type, default and what happens when it is wrong or unset.
- `docs/ui/add-and-edit-form.md`: finding a reference by an identifier (what can be pasted, the
  result, adding and checking first, the warning, the reasons a line finds nothing, the limit and the
  day's cache, that a web address is fetched only from a public address), and the check against the
  DOI (what it compares, the ticks, applying without saving).
- `docs/ui/installation.md`: the contact address and that lookups need the site to reach doi.org,
  openlibrary.org, eutils.ncbi.nlm.nih.gov and the pages an editor names.
- `docs/reference/api/ui.md`: the `literature.ui.lookup` names that are documented. None is promised as
  public API (D11): the module docstrings say so, and the page lists the settings only.
- `CONTEXT.md`: *Lookup*, *Result*, *Difference*, *Contact address*.
- `docs/adr/`: 0042 and 0043 and their rows in `docs/adr/index.md`.
- `literature/locale/en`: `makemessages` run, catalogue committed.
- `demo`: the settings set `LOOKUP_CONTACT`.

## Complexity Tracking

None. The one structure beyond the obvious is the checked-address connection in `fetch.py`, which is
the point of FR-019 and is recorded by ADR 0043.
