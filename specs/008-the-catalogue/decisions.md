# FS-008 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/009-tabular-catalogue-view/spec.md (Clarifications: all six questions of the 2026-08-19 intake session and all nine of the clarification scan)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/009-tabular-catalogue-view/decisions.md (all of it: the opening and D1 to D12)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/spec.md (Clarifications: all six questions of the 2026-08-20 intake session and all eleven of the clarification scan; the scan's question on the demo's guard also bears on FS-018)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/010-search-and-filter-catalogue/decisions.md (all of it: the opening and D1 to D22; D22, on the demo's guard, also bears on FS-018)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/spec.md (Clarifications: the intake question on paging, the clarification scan's opening line, and the scan's questions on the list's order and on what a list entry carries, the opening line and the last question also FS-007's; the "Component gaps" section, on the table page's template, also FS-006's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/decisions.md (D1, the list's order; D3, a list entry carries the citation key, also FS-007's)

Each section below keeps its own D-number, and the FR-, SC-, US- and T-numbers it cites belong to the old specification named in its "From 0NN." line: 006 is browsing the catalogue in an opt-in front end (its list is now this specification; its installation is FS-006, its card FS-007, its reference page FS-009 and its contributor page FS-010), 009 is the tabular catalogue view and 010 searching and filtering the catalogue (both now this specification). Where old text named another old specification as FS-0NN and meant a feature, the number has been changed to the current specification that holds it; where it names an old specification's own requirement or test ("009's FR-025"), the bare old number stays. 009's FR-025 and 010's FR-025 are different requirements. A D-number with a hyphen (D-2, D-3, D-5, D-7, D-11) or "plan.md" refers to that specification's plan, and a T-number to a task in its `tasks.md` (US0 is the work done before a feature's first story); neither is carried over (git keeps them). "spec.md", "research.md" and "decisions.md" inside a section are that old specification's own files; its research is in [research.md](research.md) and its decisions are here. The clarifications, which were each specification's questions and answers, are kept under their topics with the session each came from. Bare issue numbers (#49, #81, #88, #96) are this repository's issues; django-mvp's carry its name. Articles are those of `CONSTITUTION.md`. Several sections record how the search and filters were built: a builder took each story from its own task instructions, a coordinator ruled on what the builder reported, and a test that existed before the story could be changed only on a recorded decision. These were written in August 2026, before later changes. They are kept as they were; "Where the code differs", at the end, says what the code does now.

## How these decisions were taken

From 009 and 010 (the same words open both decision files).

Rationale too long to sit inside `spec.md`, plus every ambiguity resolved without escalating. The
spec stands alone; this file explains why it says what it says.

From 006, 009 and 010, the opening of each clarification scan (2026-08-11, 2026-08-19 and 2026-08-20; the same words in all three).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

## What the catalogue lists, and in what order

From 006, clarification session 2026-08-11 (intake).

- Q: The search feature (#49) ends with "move through the results in a predictable order", which reads as though paging belongs there. But a list that renders every reference on one page is unusable from the first realistic catalogue. Does paging ship here or wait? → A: Here. The list is paginated in one fixed default order. Text search, filtering, and any reader-chosen ordering are #49's.

From 006, clarification session 2026-08-11 (clarification scan).

- Q: Intake fixed "one default order" and floated newest issued date first. An issued date lives in a related record, is partial by nature, and may be a range or absent entirely. Which order does the list use? → A: The catalogue's existing default, most recently added first, which is what the store already declares. An issued-date order would have to rule on how a year-only date sorts against a full date, where a range sits, and where an item with no issued date goes. Those are reader-visible rulings this feature has no reason to make, #49 has to make anyway when it offers a choice of order, and making them twice is how a package ends up with two orders that disagree. This narrows the intake answer, which named the order only as an example.

- Q: What does a list entry have to carry? → A: Enough to recognise the reference without opening it — its title, its item type, its contributors in the order and roles stored, its issued date at the precision stored, and its citation key. The citation key is included because it is the handle a reader already uses to refer to an item, and it is the one thing a list of similar titles can be told apart by. *(Widened after this spec landed — an entry now also carries a snippet of the abstract, truncated. See issue #65 and FR-013's note. The set named here stays what an entry must carry; the abstract was added because "recognise the reference without opening it" is exactly what a reader cannot do from a title alone when the titles are unfamiliar, which is this answer's own test.)*

From 006.

### D1 — The list orders by most recently added, not by issued date
**Ambiguity**: Intake settled that the list ships with one fixed order and named "newest issued date
first" as an example rather than a ruling. An issued date is not a field on the item: it is an
`ItemDate` in the `issued` slot, backed by partial-date fields, so it may be a year alone, a
year and month, a full date, or a range with a `begin` and an `end` — and an item may carry no
issued date at all.

**Chosen**: The catalogue's declared default order, most recently added first, which is what the
store already orders by.

**Why defensible**: Ordering by issued date forces a set of reader-visible rulings this feature has
no reason to make — whether a year-only 1998 sorts before or after a full date in 1998, which end of
a range a range sorts on, and whether items with no issued date collect at the top or the bottom.
Issue #49 owns reader-chosen ordering and will have to answer all three when it offers a choice. A
package that answers them once here and again there ends up with two orders that disagree, and the
disagreement surfaces as a reader noticing the list reshuffles when they touch a control. Reusing
the store's own declared default keeps one answer in the package, and costs nothing a reader asked
for: nobody has requested an issued-date order, and #49 is where they would get it.

**ADR:** none — the specification states the order, and issue #49 owns reader-chosen ordering when it lands.

### D3 — A list entry carries the citation key
**Ambiguity**: Whether the citation key belongs in the list at all, or only on the reference page.

**Chosen**: It appears on both.

**Why defensible**: It is the handle a reader already uses to refer to an item, and it is often the
only thing distinguishing two entries in a catalogue holding several editions or several papers by
the same authors in the same year. Leaving it to the reference page means the reader has to open
candidates one at a time to find the one they meant.

**ADR:** none — a presentation choice the specification carries as FR-013.

From 009, clarification session 2026-08-19 (clarification scan).

- Q: What is the catalogue's order before the reader sorts it? → A: Newest first, which is what it is today. The change of presentation is not an occasion to change what the page shows first.

## The table's columns

From 009, clarification session 2026-08-19 (intake).

- Q: Issue #81 asks for an edit control on each row. Does the table carry one? → A: No. A row's title opens the reference's own page, and editing is reached from there through the edit action FS-012 put on that page. The table introduces no access control of its own either way, which is what FS-012 settled for the write pages.

- Q: An item carries ten title fields. Does the title column amalgamate them by falling back down a chain until it finds a value, or by composing a cell out of more than one of them — the item's own title above the thing it appeared in, as most reference managers show it? → A: A fallback chain in one column. The container is its own column rather than part of the title cell.

- Q: The four named columns are citation key, title, issued date and authors, with others open for discussion. → A: Two more: item type, because a catalogue mixes 45 kinds of thing and a book and a dataset are otherwise indistinguishable in a row, and container title, because with the title column reduced to a fallback chain the journal or book a reference appeared in would appear nowhere on the page.

- Q: A `Name` carries no role — the role lives on `ItemName`, across 26 of them — so an "authors" column has to say which roles it means. → A: The item's author-role contributors, falling back to its editor-role contributors when it has no authors, so an edited volume does not show an empty cell.

From 009, clarification session 2026-08-19 (clarification scan).

- Q: Which title fields make up the fallback chain, and what does a cell show when an item carries none of them? → A: The item's own title, then its short title, then its original title, then its volume title, and finally the citation key. The card already falls back from title to citation key, so the chain extends established behaviour rather than inventing one. Ending at the citation key duplicates a column in the rare case where an item has no title at all, and that is the better trade: the title cell is what links to the reference, and a link whose text is an empty-value marker cannot be read or clicked with confidence.

- Q: The card links every contributor name to that contributor's page, and FS-010 made a contributor's own page a deliverable reachable from the catalogue. Do names in a table cell stay linked? → A: Yes. Dropping the link would quietly withdraw a reachability guarantee an earlier feature established, in the same release that makes the table the default page.

- Q: A row is one line by default, and an item may credit forty contributors. What does the authors cell do with a long list? → A: It shows the first three credited names and states, in a translatable string, that more are credited. An unbounded list either destroys the row's height or is clipped by the browser at whatever character the column happens to end on, and neither is a column anyone can scan.

From 009.

### D1 — The title chain ends at the citation key, duplicating a column

**Ambiguous:** intake settled that the title column is a fallback chain rather than a composed
cell. It did not say which of the ten title fields are in the chain, in what order, or what a cell
shows when a reference carries none of them.

**Chosen:** the reference's own `title`, then `title_short`, then `original_title`, then
`volume_title`, then `citation_key`. A cell that reaches the end of the chain shows the citation
key, which is also the row's first column.

**Why defensible:** the chain runs from the most specific statement of what the thing is called to
the least, and stops before the fields that name something other than the item itself.
`container_title`, `collection_title` and `part_title` name the thing the reference sits inside,
not the reference; `reviewed_title` names a different work altogether. Putting any of them in the
chain would print a journal's name in the title column of an article that happens to have lost its
own title, which is worse than an honest fallback.

The duplication at the end is deliberate and is the lesser of two faults. The title cell is what
links to the reference — that is the convention the card already sets, and the one every reference
manager follows — so the cell can never be allowed to render as an empty-value marker: a link whose
visible text is a dash is not something a reader can read, click with confidence, or reach by
keyboard with any idea of where it goes. The card already does exactly this, falling back from
`title` to `citation_key` in one step, so the chain extends established behaviour rather than
inventing one. The case is rare — a reference with no title of any kind is a badly-formed import —
and when it happens the row reads as the same handle twice, which is legible, rather than as a
row that cannot be opened.

**ADR:** none — a presentation choice local to one column of one table; nothing downstream inherits it.

### D2 — Contributor names in a cell stay linked

**Ambiguous:** whether the authors column carries plain text or the links the card carries.

**Chosen:** each name links to that contributor's page, as on the card.

**Why defensible:** 006's US-4 (the contributor page, now FS-010) made a contributor's page a deliverable, and the catalogue list is
where a reader gets to one. Serving the table by default while dropping the links would withdraw a
reachability guarantee an earlier feature established, in the same release, without saying so. The
demo's guard reaches a contributor page by following links rather than by constructing an address,
so the withdrawal would surface as a broken walk rather than as a decision anyone took.

**ADR:** none — preserves a guarantee an earlier feature already established; adds no new rule.

### D3 — Three names, then a translatable indication of more

**Ambiguous:** a row is one line by default and a reference may credit dozens of contributors.

**Chosen:** the first three credited names in stored order, then a translatable string stating that
more are credited.

**Why defensible:** the alternatives are worse in both directions. An unbounded list either makes
one row as tall as the page or is clipped by the browser mid-name, and where it clips depends on
the column width, so the same catalogue reads differently on two screens. A single name loses the
distinction between a sole-authored paper and a collaboration, which is information a reader scans
for. Three is what reference managers settle on and is enough to recognise a paper by its team.

The indication is a translated string rather than the Latin *et al.* set in the template: Article
VIII is non-negotiable and a hard-coded user-visible string is a blocking review comment. A locale
that does not use the Latin abbreviation gets its own wording.

**ADR:** none — a display cap on one cell, changeable without consequence elsewhere.

## Sorting

From 009, clarification session 2026-08-19 (intake).

- Q: Column ordering is deferred as aspirational, but click-to-sort is a different thing and is the default behaviour of a table. Does the reader get sortable column headers, or a fixed order with sorting left to #49? → A: Sortable headers ship with this feature. What is deferred is the reader choosing which columns appear and in what order they sit.

From 009, clarification session 2026-08-19 (clarification scan).

- Q: Which columns can the reader sort by? → A: Citation key, item type, title, container title and issued date. The authors column declares itself unsortable: it is assembled from a through-model across two roles and has no single value to order on. A column that appears sortable and then orders on something other than what it displays is worse than one that does not offer it.

- Q: Sorting by item type — does it order by what the reader sees or by what is stored? → A: By the stored CSL type. The displayed label is translated, so ordering by it would put the catalogue in a different order in each language and could not be done in the database. This is stated in the spec rather than left as a surprise.

From 009.

### D4 — Two columns declare themselves unsortable rather than sorting on something else

**Ambiguous:** intake settled that headers sort. It did not say which of the seven columns do.

**Chosen:** citation key, item type, title, container title and issued date sort. Authors and the
edit control do not.

**Why defensible:** the authors cell is assembled from `ItemName` rows across two roles, with a
fallback between them, and truncated at three. There is no single stored value it corresponds to,
so any ordering offered on it would be ordering by something the reader cannot see — most likely
the first contributor's family name, which is not what the cell shows for a reference credited to
editors, and not what it shows at all when the fallback fires. A heading that offers a sort and
then reorders by an invisible key is a worse outcome than a heading that offers none, because the
reader has no way to discover the discrepancy. The edit column holds a control rather than data.

The title column is the borderline case and is included. It sorts on `title`, which is what the
cell shows for every reference that has one; the divergence is confined to the same rare
badly-formed references D1 covers, where the cell is showing a fallback. That is a narrow and
explicable divergence rather than a systematic one.

**ADR:** none — which columns sort is a property of this table, re-decided per table.

### D5 — Item type sorts by the stored value, and the docs say so

**Ambiguous:** whether sorting by item type follows the reader's alphabet or the store's.

**Chosen:** the stored CSL type value. The documentation states it.

**Why defensible:** the displayed label is translated, so ordering by it would produce a different
catalogue order in each language and could not be done in the database in any case — it would mean
pulling every row into memory to sort it, which contradicts FR-012 and stops being viable at
exactly the catalogue size a table exists to serve. The stored order is stable, and CSL's type
names are close enough to their English labels that the result reads as alphabetical to an English
reader. Saying so in the documentation is what turns a surprise into a documented behaviour.

**ADR:** none — real and durable, but its reach is one column and it is stated in the documentation where a reader meets it, which is where it is useful.

## The table becomes the default, and the card list stays

From 009, clarification session 2026-08-19 (intake).

- Q: The contributor page is built as a subclass of the catalogue list and is the second place in the front end that lists items. Does it become a table too? → A: No. It stays as it is, on cards.

From 009, clarification session 2026-08-19 (clarification scan).

- Q: What does "becomes the package default" mean for a project already running the front end? → A: The route the package already documents for the catalogue serves the table after upgrading. The card list is not removed, deprecated or hidden: it stays a public view class a project routes to instead, and the contributor page goes on using it. A project that wants what it had makes a one-line routing change.

From 009.

### D7 — Nothing is deprecated when the default changes

**Ambiguous:** what "becomes the package default" means for a project already serving the card
list.

**Chosen:** the documented catalogue route serves the table after upgrading. The card view stays
public, documented and used — the contributor page goes on rendering cards — and a project that
wants the previous page changes one line of routing.

**Why defensible:** Article X makes this a package embedded in someone else's project, and the
front end's routing is theirs to own: URL patterns are optional and namespaced, and a host includes
them at a prefix it chooses. That is what makes a change of default recoverable in one line rather
than a fork. Deprecating the card view would say the opposite of what issue #81 asks for, and the
contributor page keeps a live user inside the package, so the card path stays exercised by the
suite rather than surviving only as a documented promise nobody runs.

**ADR:** docs/adr/0033-the-catalogue-view-is-chosen-by-a-setting.md

## The table's own controls

From 009, clarification session 2026-08-19 (clarification scan).

- Q: The table view arrives with a search box and filters among its default actions. Whose are they? → A: The search and filter feature's (010, now also this specification), which owns making a large catalogue findable (#49) and puts the search box and the filters in the table's toolbar. This feature adds no means of choosing which columns appear or in what order they sit.

From 009.

### D6 — The search and filter controls are switched off explicitly

**Ambiguous:** the table view arrives with search, filter and create among its default controls,
and this feature ships only create.

**Chosen:** the excluded controls are named and switched off, not left to whatever the underlying
default happens to be.

**Why defensible:** this is the pattern the current catalogue already follows — `ItemListView` sets
`search_fields = None` and `order_by = None` explicitly, with a comment naming #49 as the owner, so
that a later change to a default cannot resurrect a control the feature excluded. The reasoning
carries over unchanged: an upstream release that adds a control to the default set would otherwise
put an unspecified, untested, unfinished search box on the package's default page.

**ADR:** none — applies a pattern `ItemListView` already established; the novel part is the boundary with #49, which the spec owns.

From 006, its "Component gaps" section (also FS-006's).

### Component gaps

FR-009 requires that any component built locally because django-mvp has none is recorded here, with the upstream request it was filed under, so it can be removed when a django-mvp release carries the component.

One template stands in for something django-mvp does not yet offer, filed upstream as django-mvp/django-mvp#579:

- `literature/ui/templates/literature/ui/item_table_page.html` — redraws the `page.panel` block of django-mvp-tables' `table_view.html` as it ships, adding the Import action at the end of the toolbar row and drawing the hidden sort field inside the filter form.

django-mvp's table page offers no block in the toolbar row under the title, so the only way to put Import at the end of that row is to redraw the row. The card list renders django-mvp's `list_view.html` with no template of the package's own over it. The redrawn block is deleted when django-mvp's table page offers a block in that row.

## What the feature leaves alone

From 009, clarification session 2026-08-19 (clarification scan).

- Q: Does the feature change any model, add a field or ship a migration? → A: No. Every column reads something the store already holds, and the feature is presentation only.

From 009.

### D9 — Presentation only: no model, no field, no migration

**Ambiguous:** whether any column needs something the store does not hold.

**Chosen:** none does.

**Why defensible:** checked column by column. Citation key, title, short title, original title,
volume title and container title are scalar fields on `Item`. Item type is `Item.type` against
`ItemType`. The credited names are `ItemName` rows carrying role and position, which Article XI
already requires stay relational and queryable. The issued date is the `ItemDate` occupying the
`issued` slot, at most one per reference by construction. Ordering by issued date reads that
related row rather than a denormalized copy, so no field is added to make a sort cheap.

**ADR:** none — a scope statement about what this feature does not touch, not a decision with downstream consequences.

From 010, clarification session 2026-08-20 (clarification scan).

- Q: Does the feature change any model, add a field, or ship a migration? → A: None of the three. With indexing withdrawn there is nothing left that would touch the database schema.

## Dependencies, and how the table was first built

From 009.

### D8 — The stack constraint on front-end packages is lifted, on this branch

**The situation:** the constitution's stack constraints named django-mvp as the one adopted UI
layer and said in terms that "no further third-party form/table/filter/JS package is prescribed;
adopting another is a constitutional amendment". Governance then said amendments are never made
mid-feature. Adding the table package this feature needs therefore required a second pull request
before this one could proceed.

**Chosen:** the restriction is removed rather than satisfied. Front-end additions to the `ui`
extra now sit under Article VII's ordinary dependency discipline — a stated justification,
`deptry` clean — keeping the two conditions that were doing the real work: the core never gains a
front-end dependency, and django-mvp's own integration is the route in where one exists. The
amendment is carried on this branch, with the constitution moving to 4.0.0, and is declared in the
pull request's description.

**Why defensible:** the bar was heavier than the decision it governed. The package being added is
one the adopted UI layer already integrates with and is only reachable through that integration,
so admitting it changes nothing about what governs the interface — it is the mechanism django-mvp
prescribes for exactly this, not a competing way to do something django-mvp already does. Routing
that through a constitutional amendment made the constitution the bottleneck for every interface
feature, and a rule paid mostly in process is a rule that gets worked around rather than followed.

The governance clause changed with it, from a prohibition to a disclosure rule. What the
prohibition protected against is a branch quietly widening a rule it is judged against, and
requiring the amendment to be declared in the pull request's description addresses that directly.
The prohibition instead forced a separate pull request carrying one paragraph, which buys the same
protection at the cost of a second review cycle.

**Whose call:** the maintainer's, made explicitly at spec sign-off ("Remove that constraint from the
constitution with this PR. That is too restrictive."). The governance clause amendment is the part
resolved here rather than asked: leaving it in place while amending under it would have made the
change self-contradicting on its own terms.

**ADR:** none — it is a constitution amendment, recorded in `memory/constitution.md` with its own Sync Impact Report. A second record would be the same decision in two places, disagreeing eventually.

### D10 — The first phase of tasks was done directly, not handed to a separate builder

Three mechanical tasks — a dependency bump, a lock regeneration, and one settings entry in two
files — with no design content between them. Handing them to a separate builder in a working copy of its own would have cost more
than it saved, and the plan's design decisions were already settled. Recorded here because doing tasks
directly is the exception, not the default.

**ADR:** none — a choice internal to how this build was carried out; invisible in the package.

### D11 — The app's pass-through `base.html` was deleted, not carried forward

Not a decision so much as an instruction coming due. The file existed because django-mvp routed
every packaged page through an unqualified `base.html` and shipped no default, so an installable app
could not reach the packaged chain in a project that had written none. Its own comment named the
condition for its removal: "It is deleted the moment django-mvp ships a default of its own
(django-mvp#219)."

That issue closed on 2026-08-12 and the default shipped in django-mvp 0.18. Raising the floor to
0.19 for the table layout therefore also satisfied the pass-through's deletion condition, and the
suite said so immediately — a template test failed because django-mvp's own `base.html` now wins
the lookup.

The file is gone. Its tests are not: what they guaranteed was that the packaged chain resolves for a
project with no `base.html` of its own, and that a project which has one still wins. Both are still
asserted, now against django-mvp's default rather than ours. The floor this package declares is what
guarantees the replacement is present.

**ADR:** none — the execution of an instruction the deleted file already carried, and the behaviour change is in the CHANGELOG where an adopter meets it.

### D12 — `deptry` is red between declaring django-tables2 and importing it

The foundational phase declares the dependency; the first module that imports it arrives with the
first story. In between, `deptry` reports DEP002 — declared but unused — which is correct and
temporary. It is left red rather than silenced with an ignore entry that would have to be found and
removed a day later. The checks at the end of the story are where it must be green.

**ADR:** none — a transient state between declaring a dependency and importing it; gone by the story's exit.

## What the search matches

From 010, clarification session 2026-08-20 (intake).

- Q: An item carries around sixty scalar fields, so "searching its text" needs a defined set. Does the search reach the abstract and the keywords, or stay on the fields that identify a reference? → A: Stay on identity. Citation key, the three title fields the row already falls back through, container title, and contributor names. Abstract and keyword text are excluded: a search over long text is a different capability with different infrastructure behind it, and including it would trade a fast, predictable lookup for a slow scan.

From 010, clarification session 2026-08-20 (clarification scan).

- Q: Does the search match whole words or fragments, and does case matter? → A: Case-insensitive fragments. Someone hunting a half-remembered reference types part of a title or a surname, not its exact form, and a whole-word match would fail on the hyphenated and possessive forms bibliographic titles are full of.

- Q: Contributor names are stored across several parts — family, given, particles, suffix, and a literal for organizations. Which does a search match? → A: Family name, given name, and the literal that holds organizational and unparsed names. Particles and suffixes are matched only as part of those where they are stored inline. Omitting the literal would make every organization in the catalogue unfindable by name.

From 010.

### D2 — Case-insensitive fragments, not whole words

**Ambiguous:** the spec says the search matches text; it did not say whether a term matches a whole
word, a prefix, or any fragment, or whether case matters.

**Chosen:** a fragment appearing anywhere in a value, without regard to case.

**Why defensible:** bibliographic titles are full of hyphenation, possessives, parenthetical
subtitles and non-English orthography, and a whole-word match fails on all of them — someone
searching `ocean` would miss "Palaeo-ocean". A prefix match is worse for names, since a reader
searching a hyphenated or particled surname rarely types its first character. Case-insensitivity is
not a choice so much as the absence of a reason: nobody hunting a reference intends the difference
between `Smith` and `smith`. The cost is the one D1 describes, and paying it knowingly is better
than a fast search that does not find things.

**ADR:** none — the search semantics this feature ships, stated for a reader in the README; nothing downstream inherits the choice.

### D3 — Contributor names match on family, given and literal

**Ambiguous:** a `Name` stores its parts separately — family, given, two particle fields, a suffix,
and a literal for organizations and unparsed names. Which parts a search reaches was not settled.

**Chosen:** family name, given name, and literal.

**Why defensible:** those are the three fields that carry a name a reader would type. The literal
matters most and is easiest to overlook: every organizational author in the catalogue — an agency,
a survey, a consortium — is stored there and nowhere else, so omitting it would leave a whole class
of contributor unfindable by name while appearing to work. Particles and suffixes are excluded as
search targets of their own because nobody searches for `van` or `Jr`, and where a particle is
stored inline in a family name it is matched anyway as part of that value.

**ADR:** none — a field list inside the shared search definition, documented where it is declared.

## No index

From 010, clarification session 2026-08-20 (intake).

- Q: Are the fields the search reaches indexed? → A: Not today. Indexing them was asked for at intake and then withdrawn when the specification was reviewed for approval, once it was established that an ordinary index cannot serve this search — see the scan below. The feature adds none.

From 010, clarification session 2026-08-20 (clarification scan).

- Q: The searched fields were to be indexed. A single-column index does not serve a substring match — a query looking for a fragment anywhere inside a value cannot use an ordinary index, so adding one would cost write time and a migration and change no query. What does "indexed" have to mean here? → A: Nothing: the feature adds no index at all. Raised when the specification was reviewed for approval, with the alternative, which is a database-specific index requiring an extension on PostgreSQL and having no equivalent on SQLite, and settled there — a package that needs a database extension to stay usable is a different package, and this feature is not the occasion to make it one. The filters are the same answer for a different reason: they narrow through foreign keys the framework already indexes, or through columns with too few distinct values for a planner to use one. Nothing about search speed is claimed anywhere, so nothing has to be qualified.

From 010.

### D1 — The feature ships no index, and that is the decision

**Ambiguous:** intake asked for the searched fields to be indexed if they were not already. It did
not say what indexing means for the kind of search this feature performs, and the answer turned out
to change the requirement rather than refine it.

**Chosen:** no index. Raised when the specification was reviewed for approval, with what the alternative would actually
cost, and withdrawn there.

**Why defensible:** an ordinary index on a text column orders that column's values, so it serves a
query anchored at the start of a value and cannot serve one looking for a fragment anywhere inside
it. This feature's search is deliberately the second kind — a reader types part of a surname or
part of a title, not its opening characters — so `db_index=True` on the title fields would add a
migration, add write cost on every import of every reference, and change no query plan. It would
also be invisible: nothing fails, the search is exactly as slow as before, and the repository ends
up carrying something that looks like diligence and is decoration.

What would genuinely serve a fragment search is backend-specific and expensive in a way that has
nothing to do with query time. On PostgreSQL it is a trigram index, which means requiring a
database extension; on SQLite, which the test suite and the demo run on, there is no equivalent at
all. A package that needs an extension installed to stay usable at scale is a different package
from one that does not, and turning this one into that is a decision in its own right, not a
detail of a search feature. So it is not taken here.

The filters reach the same answer by a different route. They narrow through the foreign keys
linking contributors and dates to an item, which the framework already indexes, and through item
type and language, whose handful of distinct values across a catalogue give a planner little reason
to use an index even where one exists. There is nothing left worth adding.

The honesty requirement that came with the original reading is dropped with it: the feature claims
nothing anywhere about how fast a search is, so there is nothing to qualify. If the catalogue does
outgrow this, the answer is a real one — a dedicated text-search facility — and it arrives as its
own piece of work with its own decision about what the package requires of its host.

**Watch item, recorded so the first slow-catalogue report is not diagnosed from scratch.** The cost
of a search scales with the length of the query as well as with the size of the catalogue. A term is
split on whitespace and every word is matched against every one of the eight field paths, three of
which reach contributors through a join, so a ten-word query issues eighty fragment comparisons
across joined tables and then deduplicates. The result page stays bounded — pagination sees to that
— but the scan does not, and nothing the reader can type is capped. This is the accepted consequence
of the decision above and needs no work here. If it ever bites, the answer is the dedicated
text-search facility named above, not a limit on how much someone is allowed to type.

**ADR:** docs/adr/0024-the-catalogue-search-adds-no-index.md

## The filters

From 010, clarification session 2026-08-20 (intake).

- Q: The issue names item type, contributor and year. Contributor is awkward — thousands of references carry thousands of contributors, and there is already a contributor page answering "everything this person is credited on". Is that the filter set? → A: Item type, issued year and language. A contributor is found by searching their name: the search already matches every contributor's family, given and literal name in any role, and it combines with the filters, so "articles from 2019 by Darwin" is a search and two filters. A separate contributor filter would be a second text box running the same match. The set is not meant to be exhaustive and is expected to grow as needs appear.

From 010, clarification session 2026-08-20 (clarification scan).

- Q: An item can carry six date slots, and its dates are partial. What does the year filter mean? → A: The year of the `issued` slot, which is the date the table already shows and the one a reference is commonly cited by. A year-only date qualifies, as does the year a range begins in. A reference carrying no issued date is not returned when a year is chosen. The filter offers the years the catalogue's issued dates fall in, newest first, so a reader picks a year rather than typing one.

- Q: `language` is a free-text field with no fixed vocabulary, so its values are whatever the imported data carries. What does the filter offer? → A: The distinct values present in the catalogue, shown as stored. Inventing a display vocabulary would mean mapping arbitrary strings onto a list this package does not own, and a value that appears in no reference is not worth offering.

- Q: How do several filters, and several values within one filter, combine? → A: Choosing more than one value within a filter widens the result to any of them; filters combine with each other and with the search to narrow it. That is what a reader means by "articles or chapters, from 2019".

- Q: What does the reader see when a search or a filter returns nothing? → A: A message saying nothing matched, distinct from the message shown when the catalogue itself is empty, with the search and filter controls still present so the reader can change them. Emptying the page of its own controls strands the reader on a dead end.

- Q: What happens to a filter value in the address bar that no longer exists in the catalogue, or was never valid? → A: It narrows to nothing and says so. It never raises an error, and it never falls back to the unfiltered catalogue, which would show a reader a full page they did not ask for and let them believe it was the result.

From 010.

### D4 — The year filter reads the `issued` slot, and excludes references without one

**Ambiguous:** an item can carry six date slots, and each is partial — a year alone, a year and
month, a full date, or a range. "Year" was not pinned to a slot or a precision.

**Chosen:** the year of the `issued` date. A year-only date qualifies. A range qualifies for the
year it begins in. A reference carrying no issued date is not returned when a year is chosen.

**Why defensible:** `issued` is the date a reference is cited by, the one the table already shows,
and the only one of the six a reader means by "from 2019" without saying so. Accepting year-only
dates is not a concession but the common case: a large share of imported references carry nothing
finer. Excluding undated references follows from what the filter says — a reader asking for 2019 is
asserting something about the date, and a reference with no date does not satisfy it. Sorting made
the opposite choice for undated references, keeping them in the result rather than dropping them,
and the two are consistent: an ordering must account for every reference it orders, while a filter
exists to leave things out.

**ADR:** none — one filter's own matching rule, stated in the README and pinned by its tests.

### D5 — The language filter offers what the catalogue holds

**Ambiguous:** `language` is a free-text field with no `choices`, so its values are whatever the
imported data carried — `en`, `en-GB`, `eng`, `German`, or nothing at all.

**Chosen:** the filter offers the distinct values present in the catalogue, shown as stored, and
treats values differing by case or region subtag as distinct.

**Why defensible:** the alternative is mapping arbitrary strings onto a controlled list of
languages, which means this package adopting a vocabulary it does not own, guessing at values it
cannot parse, and hiding from the reader that their data is inconsistent. Showing what is stored is
honest, needs no vocabulary, and makes an inconsistent import visible as two entries in a filter
rather than invisible behind a normalization. If normalizing language values is worth doing, it is
an import concern and its own piece of work.

**ADR:** none — one filter's own source of choices, carried by the filter class's docstring.

### D6 — Values within a filter widen, filters narrow

**Ambiguous:** how several filters combine, and how several values within one filter combine, was
not stated.

**Chosen:** more than one value within a filter returns references matching any of them; filters
combine with each other and with the search so that a result satisfies all of them.

**Why defensible:** it is what the words mean when read aloud. "Articles or chapters, from 2019"
is one filter widened and another applied, and the opposite convention — requiring a reference to
carry two item types at once — would return nothing, always. This is also the near-universal
convention in faceted search, so a reader arrives already knowing it.

**ADR:** none — the composition rule the README states for a reader; it follows from the filter classes chosen.

### D7 — An invalid or empty filter says nothing matched, rather than falling back

**Ambiguous:** what happens when the address carries a filter value that no reference has, or one
that was never valid — a hand-edited address, a stale bookmark, a language deleted from the
catalogue.

**Chosen:** it narrows to nothing and says so. Never an error, and never a silent fall back to the
unfiltered catalogue.

**Why defensible:** the failure mode of falling back is that a reader is shown a full page they did
not ask for with no indication that their filter was discarded, and reasonably reads it as the
result. That is the same fault as the pagination defect this feature closes: state silently
dropped, with a plausible page in its place. Raising an error is the other extreme and punishes a
reader for a stale bookmark. Reporting no matches is true in both cases — nothing in the catalogue
matches what was asked for — and leaves the controls on the page so the reader can change it.

**ADR:** none — this feature's own behaviour on bad input, stated in the README and covered by tests.

### D12 — The `issued` annotation keeps `PartialDateField` as its output field

The year filter needs `issued__year`, and `annotate_issued()`'s `Subquery` draws from
`ItemDate.begin`, a `PartialDateField` (`django-partial-dates`). The annotation's output field is
inferred from that column, so it keeps the field's own `year` transform, which reads the first four
characters of the stored text in SQL. `YearFilter` takes its choices from the same transform.

**Why:** the stored text sorts in date order, a year before its months and a month before its days,
so `ItemTable.order_issued`'s `F("issued")` needs nothing further, and a year-only date and a date
inside a range beginning that year both match the same `issued__year` value.

### D19 — `type` becomes a `MultipleChoiceFilter`; a widget, not a test edit, absorbs the mismatch

**Ambiguous:** T014 (FR-014) needs one filter that widens to more than one chosen value.
`decisions.md` D6 already names the worked example — "articles or chapters, from 2019" — so `type`
is the filter, but no task states the mechanism, and the task instructions' own prohibitions name only T013's
language choices and T016's validation as the plausible cases for a `filters.py` change, not this.

**Discovered before committing to it:** converting `type` from `django_filters.ChoiceFilter` to
`MultipleChoiceFilter` breaks `tests/test_ui/test_filters.py::TestItemFilterSetType::test_narrows_to_the_chosen_type`,
a file this story's own scope does not include. That test constructs `ItemFilterSet(data={"type":
ItemType.BOOK}, ...)` with a plain `dict` and a bare stored value — the same call the single-value
filter took — and `forms.SelectMultiple.value_from_datadict()` only calls `.getlist()` (always a
list) against a real `QueryDict`; against a plain `dict` it falls back to `.get()` and returns the
bare value, which `MultipleChoiceField.to_python()` rejects as "not a list." A real HTTP request
never hits this: `self.request.GET` is always a `QueryDict`. Confirmed by running that file, read-only,
before touching `filters.py`.

**Chosen:** `ScalarOrListSelectMultiple(forms.SelectMultiple)`, the `type` filter's own widget,
wraps a bare string in a one-item list. `tests/test_ui/test_filters.py` needed no change and none was
made; the tests in `tests/test_ui/test_filters.py` stayed green throughout, confirmed after
the widget landed. Also caught in the same task: the same widget's naive form let `?type=` (an
explicit empty value, the old single-value filter's own no-op) become a list holding one empty
string, which `MultipleChoiceField.validate()` — unlike `ChoiceField.validate()` — rejects outright,
turning "clear the filter" into an empty catalogue under `strict`. The widget also drops blank
entries from the list it returns, restoring the old no-op.

**Why defensible:** the widget only adds acceptance of a bare scalar and drops blanks — it does not
change what a real list of values does, and it was written to keep an out-of-scope test passing
unmodified by construction, not to weaken any assertion. This is additive input handling on the
filter's own public surface, not the "special-case production code to make a test pass" the task instructions'
prohibitions rule out, which is about narrowing what a test proves, not widening what a filter
accepts. `literature/ui/filters.py` changing outside the two named-plausible cases is stated here and when the story is handed over, per the prohibition's own instruction.

**Revisit if:** a second multi-value filter is added — `ScalarOrListSelectMultiple` is written
generically enough to reuse, but has exactly one caller today, so it stays where `type` declares it
rather than moving to a shared module speculatively.

**ADR:** none — a widget local to one filter, with the reason carried in the widget's docstring.

## One definition for both presentations

From 010, clarification session 2026-08-20 (intake).

- Q: There are two public list views — the table the package now serves by default, and the card list a project can route to instead. Which one gets search and filtering? → A: Both, from one shared definition of what is searchable and filterable, each rendering the controls in its own idiom. A project that prefers cards must not silently lose the ability to find things.

From 010.

### D8 — One definition of what is searchable, used by both presentations

**Ambiguous:** intake settled that both the table and the card list get the feature. It did not say
whether they share a definition or each carry their own.

**Chosen:** one definition, used by both.

**Why defensible:** two definitions drift, and the drift is silent — a field added to the table's
search and not the card list's produces two catalogues that disagree about what exists, with
nothing failing. The spec makes the agreement testable (FR-023, and the story that compares the two
results) rather than trusting it to review.

**ADR:** docs/adr/0025-one-definition-of-what-the-catalogue-narrows-by.md

### D20 — `ItemTableView` gains its own `get_context_data()` for `applied_filters`/`applied_filter_count`

**Ambiguous:** T015 (FR-016) asks for what django-mvp's own `applied_filters`/`applied_filter_count`
supply, on the table route. No task states that `ItemTableView` does not already carry them.

**Discovered before writing a test:** confirmed directly that an unfiltered *and* a filtered request
both left `response.context["applied_filters"]` at `None`. The two keys are added by
`MVPFilteredListView.get_context_data()` (`mvp/integrations/django_filters/views.py`), a class this
view does not inherit from — plan.md D-2 composes `ItemTableView` as `MVPTableViewMixin, FilterView`
directly, since no filtered-table equivalent of `MVPFilteredListView` exists. The upstream template
(`cotton/page/list/actions/filter.html`) itself does exactly what it should; it was simply never
given the two keys it reads.

**Chosen:** `ItemTableView.get_context_data()`, four lines, computes the same two keys
`MVPFilteredListView.get_active_filters()` does, read from `self.filterset.form.cleaned_data`. Not
multiple inheritance from `MVPFilteredListView` alongside `MVPTableViewMixin`: both already override
`get_context_data()` and (indirectly, via `MVPListViewMixin`) `get_queryset()`, and resolving that
diamond for four lines of benefit is the abstraction the simplicity rule for incremental delivery asks to be
justified, not assumed.

**Why defensible:** this is our own view gaining a small, self-contained method — no django-mvp
template touched, no fork, no upstream behaviour changed. The upstream template's own contract
(populate these two keys, get a badge) is met exactly, just from a second call site.

**Revisit if:** a second `MVPTableViewMixin, FilterView` view is added elsewhere in this package —
at that point the four lines are worth lifting into a small mixin of their own, which today would be
a base class for one class, the exact premature abstraction that rule warns against.

**ADR:** none — a context key mirrored from the dependency, superseded in part by D21.

### D21 — The applied-filters exclusion of `sort` moves into one shared function

**Discovered before writing T022's own test:** `ItemListView` becoming `MVPFilteredListView` (plan.md
D-2) hands the card list `MVPFilteredListView.get_context_data()`
(`mvp/integrations/django_filters/views.py`), and that upstream method counts every non-empty entry
of `filterset.form.cleaned_data` — exactly the bug D20 already found and corrected on the table. The
hidden `sort` field (`ItemFilterSet.sort`, plan.md D-7) would be counted again, on the card list this
time, and `mvp/templates/cotton/page/list/actions/filter.html` would badge a sort with no filter in
force.

**Chosen:** the exclusion `ItemTableView.get_context_data()` wrote for itself under D20 is extracted
into `get_active_filters(filterset)` in `literature/ui/filters.py` — the module D-1 already names as
the one place a shared definition lives — and both `ItemListView.get_context_data()` and
`ItemTableView.get_context_data()` call it. Not two copies of one exclusion, which is exactly the
duplication FR-023 exists to prevent.

**Why defensible:** this is a production change T022 itself mandates, not a deviation from it — the
finding was known before T022's first test was written. `ItemListView.get_context_data()` still calls
`super()` first (so `MVPFilteredListView`'s own pagination/grid/context wiring runs unchanged) and
only overwrites the two keys the upstream method got wrong for this form.

**Revisit if:** upstream's own `get_active_filters()` grows a way to declare a field as
ordering-only rather than filter-only — at that point this package's own exclusion could be deleted
in favour of it.

**ADR:** none — an extraction inside this feature's own module; the shared function documents itself.

## The contributor page

From 010, clarification session 2026-08-20 (clarification scan).

- Q: The contributor page is the third place in the front end that lists items. Does it get search and filtering? → A: No. It stays as it is, which is the same boundary the table view (009) drew when it left that page on cards.

From 010.

### D9 — The contributor page stays as it is

**Ambiguous:** the contributor page is the third place in the front end that lists items, and it is
built on the card list this feature is adding search to.

**Chosen:** it is unchanged, and offers neither search nor filters.

**Why defensible:** the page exists to answer one question — everything this person is credited on
— and a reader who has arrived there has already narrowed the catalogue by contributor. Searching
within it is a different feature with no demand behind it yet. This is the same boundary the table view (009)
drew when it left the contributor page on cards while the catalogue became a table, and holding the
boundary in the same place twice is worth more than the small convenience of moving it.

Unchanged to a reader is not unchanged in the code: the page subclasses the catalogue today, and the
catalogue is becoming a filtered view. Keeping the page as it is therefore means taking it off that
inheritance and giving it the catalogue's configuration directly, which plan D-6 sets out. Turning
the controls back off from underneath a filtered ancestor is not available — it generates a filterset
over the whole model and raises.

**ADR:** none — a scope boundary, and the mechanism that holds it is recorded in ADR 0025.

## Keeping the search, the filters and the sort across pages

From 010, clarification session 2026-08-20 (intake).

- Q: The table view (009, now also this specification) already gave the table bidirectional sorting from its column headings, so the issue's third clause — moving through results in a predictable order — looks served. Does this feature add an ordering surface, or does ordering enter only as the requirement that a sort survives a search and a filter? → A: The latter. No new ordering controls and no relevance ranking. Sorting stays the column headings, and this feature must compose with it.

- Q: Issue #88 records that a chosen sort is discarded on a page change, because pagination links replace the whole query string. The upstream fix has now shipped. Does this feature absorb #88, or does it stay a separate issue? → A: Absorb it. This feature has to raise the same dependency floor regardless, because filtering discarded on page two is the defect the feature exists to remove.

From 010.

### D10 — #88 is absorbed rather than left open

**Ambiguous:** #88 is a separate open issue against the same roadmap item, describing the same
defect this feature must not ship into.

**Chosen:** this feature raises the dependency floor and updates the demo guard, and closes #88.

**Why defensible:** #88's entire remaining content is those two changes, and this feature has to
make both regardless, because filtering discarded on a page move is precisely the defect the
feature exists to remove. Leaving it open would leave a sibling issue describing a floor this
branch has already raised. The maintainer confirmed the fold at intake.

**ADR:** none — issue housekeeping settled at intake, with no consequence for the code.

### D11 — 0.19.1's pagination change reaches further than research R6 found, and this story does not chase it

**Discovered during US0/T006**, not anticipated at planning. R6 identified one change in the
0.19.0 → 0.19.1 diff: the pagination link template, fixing #88. The release also rewrites
`MVPTableView`'s pagination end to end — `mvp/integrations/django_tables/views.py`'s
`paginate_queryset()` now returns the queryset whole (`return None, None, queryset, False`) rather
than the sliced page Django's `ListView` used to hand it, on the reasoning (from the installed
package's own docstring) that a `django_tables2.Table` is a second paginator over the same rows,
and slicing twice means the row query and every prefetch run again for the second slice.

**Ambiguous:** whether to fix this now, given it breaks two tests this story did not touch and
whose files (`literature/ui/views.py`, `tests/test_ui/test_views.py`) it is not scoped to write.

**Chosen:** confirmed, not fixed, here. `TestItemListView::test_page_holds_no_more_than_paginate_by_items_whatever_the_catalogue_size[literature:item-list]`
and `TestItemTableView::test_paging_to_the_next_page_renders_the_next_rows_under_the_same_headings`
now fail: both assert `len(response.context["object_list"])` directly against the table route, and
`object_list` is no longer sliced — only `context["table"]`'s own page is, and only that page
drives what actually renders (`test_pagination_states_position_and_offers_navigation`, asserting
the rendered `"1-24 of 30"` position line and the `page=2` link, still passes; confirmed by pinning
django-mvp back to 0.19.0 and back, reproducing and clearing
the two failures on the version alone). Nothing this story owns reads `object_list` off the table
route the way these two tests do, so no task here is blocked by it.

**Why defensible:** the floor bump is R2's own requirement (django-filter's `FilterView` needs it)
independent of #88, and 0.19.1 is still the correct floor — reverting to 0.19.0 to dodge this would
leave #88 open again for no gain, since the object_list change is orthogonal to the link fix. The
two failing tests belong to the story that next touches `ItemTableView` (US-1/T008, which composes
it with `FilterView`) or to whichever one first reads `object_list` off that route rather than the
table's own page — reported when T006 was handed over, for that story to inherit knowingly.

**Revisit if:** US-1/T008 (or whichever story next edits `ItemTableView`) does not already carry a
fix for these two tests — confirm before the test run that story starts from is trusted.

**ADR:** none — a finding about a dependency release, local to this branch's planning.

### D13 — The page-2 link already carries the sort at 0.19.1; the standing xfail reads an escaped href

**Discovered while reviewing US0's completion**, which reported that
`TestCatalogueOrdering::test_sort_survives_following_the_rendered_link_to_page_2` (the strict xfail
tracking #88) had not flipped to XPASS on the raised floor, and left it uninvestigated as outside
the story's scope. It is in scope for this feature, because closing #88 is one of the things the
feature promises.

**What is actually true.** Rendered from a request carrying `?sort=-citation_key`, the pagination
component's numbered link to page 2 emits
`href="?sort=-citation_key&amp;page=2"` — measured, not inferred. The upstream fix is present and
working: `{% querystring page=page %}` preserves the rest of the address. The test still fails
because `rendered_page_link()` returns the href verbatim out of the markup, `&amp;` and all, and the
test client then parses that as two parameters named `sort` and `amp;page`. No `page` parameter
reaches the view, page one comes back a second time, and its first row is not less than the first
page's last row.

The helper was written when the emitted href was the bare `?page=2` of the defect it documents, so
no ampersand ever appeared in it and unescaping was never needed. The fix that made #88 go away is
also what first put an entity in that string.

**Chosen:** unescape the href in `rendered_page_link()` (`html.unescape`) and remove the xfail
marker from that test in the same commit. US-3/T017 owns both, and the marker is `strict=True`, so
the suite goes red the moment the helper is corrected — which is the marker doing its job.

**Why defensible:** the assertion, the fixture and the intent of the test are all untouched. What
changes is one line of a helper that was decoding the page's markup incorrectly, and the removal of
a marker whose own stated condition ("flips green once the fix lands and the `ui` floor carries it")
is now met. No pre-existing assertion is weakened to reach it.

**Consequence for T017 and T018, and it is the useful half of this entry.** Every existing test that
follows a rendered pagination link is measuring through this helper, so a search or filter surviving
a page move would fail the same way for the same reason and look like a defect in this feature.
Correct the helper first, then write those tests.

**ADR:** none — a test instrument detail, superseded by the guard the demo story rewrote.

### D14 — US-1 inherits the two `object_list` failures D11 reports, and reinstruments them

**Confirmed at D11's own revisit condition.** Both failures are reproduced at `cc4f638`, and the
cause is exactly as D11 records: at 0.19.1 `MVPTableViewMixin.paginate_queryset()` returns the
queryset whole and republishes `paginator`, `page_obj` and `is_paginated` from the table's own page,
so on the table route `response.context["object_list"]` is the catalogue rather than one page of it.
Upstream states the intent in the method's own docstring — one queryset, one slice, and the sorted
page is the table's — so this is a deliberate contract change, not a defect to report.

**Chosen:** US-1/T008 reinstruments both tests onto the table's own page
(`response.context["table"].page.object_list`), which is where every other assertion about rendered
rows on that route already reads from, and where the count the reader sees comes from. The card-list
route keeps reading `object_list`, which still means a page there.

**Why defensible:** each test's subject is unchanged — a page holds no more than `paginate_by`
references, and page two renders the next rows under the same headings. Only the instrument moves,
from a context variable that no longer describes the rendered page to the one that does. Reading a
stale variable and calling the mismatch a regression would be the actual error.

**ADR:** none — a story-level record of which pre-existing tests moved and why.

## Turning the search and filters on in the table

From 010.

### D15 — Composing the table with the filters stopped: turning search and filter on breaks two pre-existing tests of the table (009) that neither D14 nor any task names

**Discovered during US-1/T008**, by implementing the task exactly as written (`ItemTableView`
composed as `MVPTableViewMixin, FilterView` with `search_fields = SEARCH_FIELDS` and
`filterset_class = ItemFilterSet`, the `actions` override dropped so the mixin's own
`["search", "filter", "create"]` applies) and running the full suite against it. Two tests in
`tests/test_ui/test_views.py::TestItemTableView`, both written for the table (009) and neither named by D14,
fail as a direct and unavoidable consequence:

- `test_carries_no_search_box_filter_control_or_column_chooser` — asserts
  `response.context["table_actions"] == ["create"]`, `'name="q"' not in content` and
  `"filterModal" not in content`. Its own comment cites 009's FR-025 (a different requirement
  under that number than this feature's FR-025, which is about the contributor page). This test is
  009's lock on the exact decision D-3 reverses — search and filter switched off, with a test
  guarding that an upstream default could not turn them back on. This feature turning them on by
  design is exactly what trips it.
- `test_column_headers_appear_in_the_required_order` — asserts the six column-header strings appear
  in the rendered page in ascending order of position. `ItemFilterSet.type` is
  `django_filters.ChoiceFilter(label=_("Type"))` (`literature/ui/filters.py`), and the filter
  modal's form (`mvp`'s `cotton/page/list/actions/filter.html`, rendered inside `page.actions`,
  ahead of the table) renders that label as literal text `"Type"` before the table's own "Type"
  column header — confirmed directly: `content.index("Type")` lands inside the modal, earlier than
  `content.index("Citation key")`, which only the table emits.

Both are outside `tests/test_ui/test_views.py`'s D14 allowance and outside every prohibition's
"untouchable" carve-out has an exception for. Confirmed the blast radius is exactly these two beyond
the two D14 already covers: the full test suite, 4 failed / 1628 passed / 1 xfailed,
no other file affected (`test_tables.py`, `test_templates.py`, `test_filters.py`,
`test_contributors.py` all still green).

**Chosen:** not fixed here. The builder reverted the production change to
`literature/ui/views.py` rather than land a state where an untouchable pre-existing test is red, and
reports T008 blocked rather than done. T009–T012 all depend on T008's composition existing to be
meaningfully written against, so none were attempted.

**Why defensible:** both tests assert the literal absence of the thing this story exists to add.
`test_carries_no_search_box_filter_control_or_column_chooser`'s premise — search and filter are off
— is the 009 decision D-3 explicitly documents as being reversed. Neither test can stay as
written and true at the same time as T008's acceptance criteria; editing either without a
decision from whoever directed the build would be exactly the "special-case code to make a test pass" the
test-first rules of the build prohibit, in the other direction (special-casing the test rather than the code).

**Revisit if:** the maintainer decides how these two retire — most likely `test_carries_no_search_box_filter_control_or_column_chooser`
is replaced by an assertion of what search/filter now look like on this route (its useful half,
"no column chooser," has no test of its own once the rest is rewritten), and
`test_column_headers_appear_in_the_required_order` is scoped to the table body/headers rather than
the whole rendered page, or the filter form's field order is changed so "Type" is not the first
label a raw substring search finds. Once a decision lands, T008 restarts from here — the production
diff above is not preserved (it was reverted), but the change itself is small and was proven to work
for everything D14 and T008's own acceptance ask of it.

**ADR:** none — a record of a stop during implementation, resolved by D16.

### D16 — D15 resolved: both tests are rewritten, one because its premise is reversed and one because its instrument is wrong

**Decided at the D15 block**, after verifying both findings first-hand rather than accepting the
report. `cotton/page/list/actions/filter.html` renders `filter.form` inline through `c-form`, inside
`page.actions`, which `cotton/page/list/index.html` emits before the body — so every filter label is
literal text on the page ahead of the table, and `ItemFilterSet.type`'s label is `"Type"`. The
column-order finding follows from the upstream markup, not from anything this feature chose.

**Chosen — `test_carries_no_search_box_filter_control_or_column_chooser` is rewritten, not scoped.**
009's FR-025 asserts the absence of exactly what this feature's own FR-001 and FR-009 to FR-013
add, over a signed-off specification. That text is annotated as superseded in place in
`specs/009-tabular-catalogue-view/spec.md`, with its last clause — no column chooser — left standing
as the only part still true. The test follows the requirement: it becomes
`test_carries_search_and_filter_but_no_column_chooser`, asserting `table_actions` equals
`["search", "filter", "create"]` exactly, that `name="q"` and `filterModal` are both present, and
that no column chooser is. It is a closed assertion in both directions, so it still catches an
upstream default widening the surface — the guarantee the table (009) wrote it for is kept, pointed at the
list this feature specifies rather than the one it replaced.

**Chosen — `test_column_headers_appear_in_the_required_order` keeps its subject and moves its
instrument**, exactly as D14 moved the two `object_list` assertions. It reads the table's own header
row rather than the whole rendered page. A page-wide substring search was only ever a proxy for
"the table's columns sit in this order", and it stopped being a faithful one the moment anything
else on the page emitted a matching word. The assertion is not weakened: all six headers must still
be present, and still in that order.

**Why this is mine to decide and not the maintainer's.** It is a conflict between two of my own specification
documents, where the later one owns the problem and was signed off knowing it reversed the earlier.
Nothing about the feature the maintainer approved changes. Had the conflict been with a test asserting
something outside the specification's reach, the answer would have been the opposite.

**Not chosen:** reordering `ItemFilterSet`'s fields so `"Type"` is not the first label found. That
fixes the symptom by constraining an unrelated design surface, and the next label collision would
break the test again.

**ADR:** none — resolves D15 by superseding a clause of the earlier spec in place, which is recorded there.

### D17 — Composing the table with the filters stopped again: a third untouchable pre-existing test breaks on the correctly-typed shared `issued` annotation

**Discovered during US-1/T008's second attempt**, resuming after D16's ruling on D15. Implementing
D16's two rewritten tests plus plan D-2/D-3's composition (`ItemTableView(MVPTableViewMixin,
FilterView)`, `search_fields = SEARCH_FIELDS`, `filterset_class = ItemFilterSet`) requires removing
the view's own inline `issued` `Subquery` per plan D-5 ("the annotation moves into the shared
definition and both views carry it") — leaving it in place double-annotates the same alias once
`ItemFilterSet.filter_queryset()` (T007) also annotates it.

Wiring the filterset into the view (rather than instantiating it directly, as `test_filters.py` does)
also surfaced a second, latent bug: `FilterMixin.get_filterset_kwargs()`'s default is `"data":
self.request.GET or None`, and an empty `QueryDict` on a bare, param-less request is falsy, so it
resolves to `None` and the filterset stays unbound. `FilterSet.qs` only calls `filter_queryset()` —
and with it `annotate_issued()` — when bound, so a bare `/catalogue/` load carried no `issued`
annotation at all, contradicting plan D-5's own stated intent ("this runs whether
`annotate_issued()` was called by a caller already or not ... regardless of whether a year was
requested"). Fixed with a view-level override, `ItemTableView.get_filterset_kwargs()`, always passing
`self.request.GET` as `data` — a `QueryDict` `is not None` even when empty — rather than touching
`filters.py`.

With both of those in place, `TestItemTableView::test_the_queryset_annotates_issued_matching_the_items_own_issued_date`
fails, named by neither D14 nor D16's amendment. Confirmed: `AssertionError: assert
datetime.datetime(2020, 5, 1, 0, 0, 2, tzinfo=datetime.timezone.utc) == 2020-05-01` — the annotated
`.issued` is now a raw `datetime` (seconds-encoding the day precision, per D12) rather than the
`PartialDate` the pre-existing test compares it to. Root cause: T007/D12 explicitly typed
`annotate_issued()`'s `Subquery` as `output_field=DateTimeField()`, deliberately overriding the
inferred `PartialDateField` so `issued__year` resolves — a decision already committed and out of this
story's reach (`filters.py` is prohibited). The view's own inline annotation, before T008, carried no
explicit `output_field`, so Django inferred `PartialDateField` from the source expression and
`.issued` round-tripped back to a `PartialDate`, which is what the test was written against. Routing
the view through the shared `annotate_issued()` — exactly as D-5 instructs — is what first exposes
that D12's typing choice and this pre-existing test's assumption disagree. The sibling test,
`test_the_issued_annotation_is_none_for_a_reference_with_no_issued_date`, is unaffected only because
`None == None` holds regardless of type.

Confirmed the blast radius is exactly this one test beyond the four D14/D16 already cover: with the
full T008 change in place, the tests in `tests/test_ui/test_views.py`, `tests/test_ui/test_filters.py` and
`tests/test_ui/test_tables.py` — 1 failed (this one) / 250 passed, 1 xfailed; every D14/D16 test and
everything else in those three modules green.

**Chosen:** not fixed here. Reverted the production change and the D16-authorized test rewrites
(in `literature/ui/views.py` and `tests/test_ui/test_views.py`) rather than land a state where
an untouchable pre-existing test is red, and report T008 blocked again. T009–T012 depend on T008's
composition existing to be meaningfully written against, so none were attempted this time.

**Why defensible:** `test_the_queryset_annotates_issued_matching_the_items_own_issued_date` is
outside every prohibition's untouchable carve-out — the four named by D14 and D16's amendment are the
complete set. Neither the `get_filterset_kwargs` fix nor the annotation removal is optional: both
follow directly from plan D-2/D-3/D-5 and are necessary for a correct T008 regardless of this one
test. Editing the test without a decision from whoever directed the build would be the same category of error D15 already
stopped for, and changing `annotate_issued()`'s output field to dodge the discrepancy would mean
re-opening D12's already-settled, evidence-backed reasoning (`gte`/`lt` returns wrong rows silently)
from a file this story cannot touch.

**Revisit if:** the maintainer decides how this one retires — most likely by the same D14/D16
pattern: reinstrumenting the test to assert against what the annotation now actually is (a `datetime`,
per D12), rather than `PartialDate` equality. Once a decision lands, T008 restarts from here — the
production diff (the D-2/D-3/D-5 composition plus the `get_filterset_kwargs` fix) is not preserved
(it was reverted, exactly as D15's was), but it is proven to satisfy every acceptance criterion T008,
D14 and D16 ask of it, plus this one.

**ADR:** none — a record of a stop during implementation, resolved by D18.

### D18 — The `issued` annotation is a raw column value; the test that compares it to a `PartialDate` is reinstrumented

**Ruling on D17.** Verified first-hand rather than taken from the report: `annotate_issued()` on a
reference whose issued date is `2020-05-01` returns
`datetime.datetime(2020, 5, 1, 0, 0, 2, tzinfo=UTC)`, while `ItemDate.begin` reads back as
`PartialDate('2020-05-01')`, and the two compare unequal. D12's `output_field=DateTimeField()` is
what makes the annotation skip `PartialDateField`'s own conversion on the way out.

**D12 stands.** Its alternative was tried and returns wrong rows silently, which is worse than an
error. Nothing in this feature justifies reopening it.

**What the annotation is for.** Two consumers, both internal: `ItemTable.order_issued()` sorts on the
column, and `filter_issued_year()` narrows on it. Nothing renders it — `IssuedColumn` reads the
issued slot off the record's prefetched `item_dates` and hands it to the shared `date_value.html`
partial, precisely so the precision-and-range rule lives in one place. Confirmed in
`literature/ui/tables.py`. So the annotation's Python type is invisible to a reader of the
catalogue, and no user-facing behaviour turns on it.

**Chosen:** reinstrument `TestItemTableView::test_the_queryset_annotates_issued_matching_the_items_own_issued_date`
to compare the annotation's date component against the issued slot's calendar date, rather than
comparing a `datetime` to a `PartialDate`. The test's subject is unchanged and still discriminating:
the reference in it also carries an `accessed` date of `2021-01-01`, so an annotation drawing from
the wrong date slot still fails. Only the instrument moves — the same pattern as D14 and D16, and
for the same reason: a pre-existing test written against an implementation detail that this feature
legitimately changes.

**Two production changes are in scope and required, not deviations.** Both follow from plan D-5 and
neither is stated as its own task, which is why the last attempt had to reason its way to them:

1. `ItemTableView.get_queryset()` drops its own inline `issued` `Subquery`. The annotation moves into
   the shared definition; leaving the view's copy double-annotates the same alias.
2. `ItemTableView.get_filterset_kwargs()` binds the filterset with `self.request.GET` unconditionally.
   `FilterMixin`'s default is `self.request.GET or None`, and an empty `QueryDict` is falsy, so a
   param-less request left the filterset unbound and `filter_queryset()` — and with it the `issued`
   annotation the sort needs — never ran. The fix lives in the view, not in `filters.py`.

**Standing authority for the rest of this story.** A pre-existing test may be reinstrumented, without
stopping, when all three hold: the production change forcing it is mandated by the plan or this
file; the test's *subject* survives unchanged; and only its instrument moves. Each instance gets its
own entry here and is named when the story is handed over. A test whose **subject** conflicts with this
feature is still a stop — that is the case D16 ruled on, and it stays mine to rule on.

**Revisit if:** a consumer ever needs to render the `issued` annotation. It is a raw column value
whose seconds component encodes the source date's precision, so rendering it directly would show a
fabricated day and month for a year-only date. Read the `ItemDate` row, as `IssuedColumn` does.

**ADR:** none — a test instrument moving to follow a type stated in D12's own docstring.

## The demo's guard

From 010, clarification session 2026-08-20 (clarification scan) (also FS-018's).

- Q: The demo's guard pins a pagination link's exact address, and the upstream fix changes that address. What happens to it? → A: The guard's expectation moves with the fix, and the guard grows to walk a search and a filter, so that a page move that loses them fails the build.

From 010 (also FS-018's).

### D22 — The guard reaches page 2 by filtering to the dominant language; the seed grows to make that a real narrowing

**T027 (plan.md D-11) asks which of two routes the guard takes to a second page of a narrowed
result**, at a page size of 24: either the demo's search narrows to something broader than 24 of the
(then) 28 references, or the seed grows so a genuine filter still clears a page.

**A search broad enough to leave 25+ of 28 references is a narrowing in name only.** It would move
the pagination link and pass the guard, but it demonstrates nothing about the feature — a reader
watching the demo would see almost the whole catalogue and no evidence the search filtered anything.
FR-033 asks the guard to exercise a search, a filter and a page move *over a narrowed result*, and a
28-of-28-minus-a-few result does not meet that bar.

**Chosen:** grow the seed and make the language filter the one that reaches page 2. T026 already
tags 26 of the (now 31) references `"en"`, dominant by a wide margin over the four other language
values (`de`, `fr`, `es`, `ja`) the remaining five carry. Filtering to `en` leaves 26 references —
more than the 24-item page, so a reader following the rendered "page 2" link lands on a real second
page of 2 references, of a set genuinely narrowed by language. `test_filtering_to_the_dominant_language_still_leaves_more_than_one_page`
(`tests/test_demo/test_seed.py`) pins the invariant — dominant-language count exceeds
`ItemListView.paginate_by`, read from the view rather than typed out — so a later shrink of the seed
fails there rather than surfacing as a mystifying guard failure in `demo/smoke.py`.

Language is the natural filter for this, over type or contributor: a real catalogue is dominated by
one language, T026 is already rewriting this same file for language values, and no single item type
in the seed clears 24 (the largest, `article-journal`, sits at 11 — measured before T026, confirmed
unchanged after, since none of the three new entries are `article-journal`).

**Why defensible:** every pre-existing assertion in `tests/test_demo/test_seed.py` still passes
(T026's own record); the three added entries are realistic CSL JSON of the same shape as the ones
already there — a French relativity paper, a Spanish novel, a Japanese novel — not filler rows built
to pad a count.

**Revisit if:** the seed's item-type distribution changes such that some other filter clears 24 on
its own — at that point the guard could exercise that filter instead without the seed needing this
much language skew, though there is no reason to change it while the language route already works.

**ADR:** none — how the demo's own check reaches a second page, local to the demo data.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### The table's columns

- **The title comes first, and the container column is headed "Published in"** (009's intake answer naming the columns and their order; FR-002 as 009's US1 scenario 1 reads it, "citation key, item type, title, container title, authors and issued date"). `ItemTable.Meta.sequence` in `literature/ui/tables.py` is title, citation key, authors (`contributors`), published in (`container_title`, `verbose_name=_("Published in")`), issued, type. The type cell is a coloured badge with an icon (`ChoiceBadgeColumn` from django-mvp-tables, coloured through `literature.ui.kinds`, FS-007). Why: https://github.com/FAIR-DM/django-literature/pull/212, which restyled the catalogue ("The catalogue table shows the title first", in its changelog entry). `docs/ui/catalogue.md` still lists the columns in the old order; that is put forward in an issue.
- **There is no edit column** (D4's "seven columns" and "the edit control"; research R3's and R6's edit column). The table has six columns and no row control. Why: https://github.com/FAIR-DM/django-literature/pull/144, "Put the catalogue's filters in the table toolbar and drop the row edit column". A reference is edited from its own page (FS-009, FS-012), as 009's first intake answer said.
- **`Item` has a `get_absolute_url()`, and the title cell uses it** (research R2, which found none and chose `linkify=` on the column). `Item.get_absolute_url` in `literature/models.py` reverses `literature:item-detail` and raises `NoReverseMatch` where the web interface's URLs are not mounted (FS-001). `ItemTable.render_title` renders `literature/ui/table_title.html`, which links to `record.get_absolute_url`. Why: https://github.com/FAIR-DM/django-literature/pull/162, "give Item its address, DOI and year". The core still boots with no URL patterns; only the method raises.
- **Every sort ends on the primary key** (not in the material above). Each sortable column's `order_by` ends on `pk`, and `ItemTable.order_issued` adds `"pk"` after the issued date, so tied rows have one order and a reference never appears on two pages or none (`TestEverySortIsTotal` in `tests/test_ui/test_tables.py`).
- **The issued cell prints the stored date itself** (research R8 and 010's D18, on a shared `date_value.html` partial). There is no `date_value.html`. `literature/ui/templates/literature/ui/table_issued.html` prints the issued slot's `begin`, or `begin` and `end` joined by an en dash, as the stored ISO text (`2024`, `2024-04`, `2024-04-11`), else the date's literal or raw text, else the empty-value marker. Why: https://github.com/FAIR-DM/django-literature/pull/238 ("table dates"). The docstring of `IssuedColumn` still says it hands the date to the `plain_date` filter in `literature.ui.dates`; that is put forward in an issue.
- **The credited-names cell is a template column** (research R9's "plain `Column` with a `render_` method"). `ContributorsColumn` is a `TemplateColumn` over `literature/ui/templates/literature/ui/table_contributors.html`; its `get_context_data` reads the `contributors` prefetch that `ItemTableView.get_queryset` attaches (`Prefetch(..., to_attr="contributors")`) and passes the first three names and a count of the rest, so a name is escaped by the template. The remainder reads "and 1 other" or "and N others".
- **The table template comes from django-mvp-tables** (research R5's `django_tables2/bootstrap5-mvp.html` in django-mvp). `ItemTable.Meta.template_name` names the same template, now shipped by django-mvp-tables (`mvp_tables`), which a host lists in `INSTALLED_APPS` above `mvp`.

### What the table is built on

- **The dependency floors moved on** (research R1's django-mvp 0.19, 010's research R6 and FR-020's 0.19.1, research R2's django-filter joining the extra). The `ui` extra in `pyproject.toml` asks for django-mvp `>=0.50.0,<0.53`, django-mvp-tables `>=0.3.1,<0.5`, django-tables2 `>=3.0,<4` and django-filter `>=26.1,<27`. `ItemTableView` subclasses `mvp_tables.views.MVPTableView`, not `mvp.integrations.django_tables.views`. A host lists `django_tables2`, `django_filters` and `mvp_tables` in `INSTALLED_APPS` (`docs/ui/installation.md`).
- **The constitution is `CONSTITUTION.md`** (D8's `memory/constitution.md`). The repository has no `memory/` folder.
- **The table's rows are read from the table's own page** (010's D11 and D14). Tests read `response.context["table"].page.object_list` on the table route.

### The search

- **The search also matches identifiers, and reads a DOI however it is typed** (010's intake answer on the searched fields, FR-002 and FR-004 as it reads them, D3; research R1, where declaring `search_fields` is the whole integration). `SEARCH_FIELDS` in `literature/ui/filters.py` adds `item_identifiers__value` to the eight paths 010 named, and `CatalogueSearchFilter` reads each word as `IdentifierNormalizer.normalize_doi` would store it, so `https://doi.org/10.…` or `doi:10.…` finds the reference holding the bare DOI. Abstracts and keywords are still not searched. Why: https://github.com/FAIR-DM/django-literature/pull/163, the reference picker (FS-015), whose search shares `ItemFilterSet` with the catalogue. `docs/ui/catalogue.md` still leaves identifiers out of what the search matches; that is put forward in an issue.
- **The search is a filter of the filter set, not the view's `search_fields`** (research R1, R4). `ItemFilterSet.q` is a `CatalogueSearchFilter(fields=SEARCH_FIELDS)` (django-mvp's `mvp.filters.SearchFilter`), and neither view sets `search_fields`. The search box and its button are part of the filter form, so research R4's point holds: a search term and every filter travel in one form.

### The filters

- **The filters are toolbar dropdowns, and Type and Language are tick lists counted over the page** (010's clarification answers on the year and language filters; D19's `MultipleChoiceFilter` and `ScalarOrListSelectMultiple`; D15's and D16's filter modal; the year filter that offered "the years the catalogue's issued dates fall in, newest first"). `ItemFilterSet` declares `type` and `language` as `TickListFilter` (field `TickListField`, widget `TickListWidget`), whose choices `counted()` builds from the queryset the filter set is given, most held first, each with how many; and the year as `year_from` and `year_to`, two `YearFilter`s on `issued__year` taking an integer from 1 to 9999. `ItemFilterSet.toolbar` builds the crispy-forms helper that draws the form as a joined search box and button, then one `ToolbarDropdown` per filter, leaving out Type or Language when it has no choices. There is no filter modal. Why: https://github.com/FAIR-DM/django-literature/pull/232, closing https://github.com/FAIR-DM/django-literature/issues/219; its changelog entry names `LanguageFilter`, `TypeFilter`, `YearChoiceField` and `ScalarOrListSelectMultiple` as replaced and the single `issued_year` parameter as gone. 010's spec text was amended in the same change.
- **A language is shown by its name** (010's clarification answer and D5, "shown as stored"). `language_name` gives Django's name for the stored code's first subtag (`en-GB` → "English"), or the code itself when Django has none; the filter still narrows on, and counts by, the stored value. Two values differing only by region are therefore two entries with the same label, which hides the difference D5 wanted visible; that is put forward in an issue. Why the name: https://github.com/FAIR-DM/django-literature/pull/232.
- **The hidden `sort` field is on the table's filter set only** (010's research R5 and D21, which put `sort` on `ItemFilterSet` and a shared `get_active_filters(filterset)` function in `filters.py`). `ItemTableFilterSet` adds `sort` and draws it inside the form; `ItemFilterSet`, used by the card list and the contributor, journal and publisher pages, has none. There is no shared function: `ItemTableView.get_active_filters` drops `sort` from django-mvp's own count, and the card list uses django-mvp's unchanged.
- **The table view has no `get_context_data` or `get_filterset_kwargs` of its own** (D17, D18, D20). django-mvp-tables supplies the applied filters, `refinements` with a link that removes each, and `result_count`. The filter set is bound only when the address carries a parameter, so the `issued` annotation that `ItemFilterSet.filter_queryset` adds arrives with any sort, search or filter, and an unsorted, unfiltered page needs none (`test_the_queryset_annotates_issued_matching_the_items_own_issued_date` requests `?sort=issued`).
- **The `issued` annotation is a `PartialDate`** (D17's and D18's account of an `output_field=DateTimeField()` and a raw `datetime`). `annotate_issued` builds a plain `Subquery` over `ItemDate.begin` with no `output_field`, so the field is inferred as D12 describes, and the test compares the annotation with the stored `begin` directly.
- **The xfail on the page-2 sort test is gone** (D13). `test_sort_survives_following_the_rendered_link_to_page_2` runs unmarked.

### Which pages carry the toolbar

- **The contributor, journal and publisher pages carry the toolbar** (010's clarification answer that the contributor page stays as it is, its US4 scenario 6 and D9; research R11's last paragraph; 009's intake answer and D7 on the contributor page as the card list's live user). `ContributorDetailView` and `VenueDetailView` set `filterset_class = ItemFilterSet` and draw `<c-literature.filter-toolbar>`, with the type and language choices counted over the page's own references (FS-010). `ContributorDetailView` no longer subclasses `ItemListView`: both it and `ItemListView` take the card configuration from `CatalogueListMixin`. Why: https://github.com/FAIR-DM/django-literature/pull/232 (issues 219 and 220); 010's FR-025 was rewritten in that change, and its other wording was not. The docstring of `CatalogueListMixin` still says subclassing `ItemListView` "would hand the contributor page a search box and filters it must not have"; that is put forward in an issue.
- **The card list draws its own toolbar** (010's FR-009 at the time, a panel opened as a drawer). `literature/ui/templates/literature/ui/item_list_page.html` fills `page.toolbar` with `<c-literature.filter-toolbar>`, which adds how many references match and a Clear filters link, and empties `page.refinements` and `page.side`.

### The table page's template

- **The table page fills a block rather than redrawing the panel** (006's "Component gaps": `item_table_page.html` "redraws the `page.panel` block … adding the Import action at the end of the toolbar row and drawing the hidden sort field inside the filter form", filed as django-mvp/django-mvp#579). `literature/ui/templates/literature/ui/item_table_page.html` extends `table_view.html` and fills only `page.toolbar`, with the filter form and the Import button. The hidden sort field is drawn by `ItemTableFilterSet.toolbar`. django-mvp/django-mvp#579 is closed. The card list's page is `item_list_page.html`, a template of the package's own over `list_view.html` (006's section says it has none).
- **Add and Import are shown only to someone who may add** (009's FR-019 and its assumption that the read pages are open). `ItemTableView` and `ItemListView` show the `create` and `import` directory actions through `HasPermission(ADD_PERMISSION)`; the pages they open check `literature.add_item` themselves (ADR 0036, FS-006).

### What the documentation says

- **The documentation does not say that the type sort follows the stored type** (009's FR-017 and its US2 scenario 7, D5's "the documentation states it"). Neither `docs/ui/catalogue.md` nor `docs/reference/api/ui.md` says so; that is put forward in an issue.
