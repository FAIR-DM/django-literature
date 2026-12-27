# FS-007 decisions

Built from:

- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/spec.md (from its Clarifications: the clarification scan's opening line and its question on what a list entry carries, both also FS-008's; the intake question on django-mvp's components, also FS-006's)
- https://github.com/FAIR-DM/django-literature/blob/dbaf274a0616476cdec0c474f12edbb17ed4b45c/specs/006-browse-reference-catalogue/decisions.md (D3, a list entry carries the citation key, also FS-008's; D6, a local component is a bridge, also FS-006's; D15, the credit row extends the catalogue row, also FS-010's)

Each section below keeps the D-, FR-, SC-, US- and T-numbers it cites as written, and they belong to old specification 006 (browsing the catalogue in an opt-in front end). A T-number names a task in its task list, `tasks.md`, which is not carried over. Bare issue numbers (#65) are this repository's issues. Article numbers refer to this repository's `CONSTITUTION.md`, except where the text names another project's constitution. The clarifications, which were 006's questions and answers, are kept under their topics with the session each came from. Text that no longer matches the code is kept as it was; "Where the code differs", at the end, says what the code does now.

## What a reference shows in a list

From 006, clarification session 2026-08-11 (clarification scan).

Resolved from the intake session's context rather than escalated. Fuller rationale is in `decisions.md`.

- Q: What does a list entry have to carry? → A: Enough to recognise the reference without opening it — its title, its item type, its contributors in the order and roles stored, its issued date at the precision stored, and its citation key. The citation key is included because it is the handle a reader already uses to refer to an item, and it is the one thing a list of similar titles can be told apart by. *(Widened after this spec landed — an entry now also carries a snippet of the abstract, truncated. See issue #65 and FR-013's note. The set named here stays what an entry must carry; the abstract was added because "recognise the reference without opening it" is exactly what a reader cannot do from a title alone when the titles are unfamiliar, which is this answer's own test.)*

From 006.

### D3 — A list entry carries the citation key
**Ambiguity**: Whether the citation key belongs in the list at all, or only on the reference page.

**Chosen**: It appears on both.

**Why defensible**: It is the handle a reader already uses to refer to an item, and it is often the
only thing distinguishing two entries in a catalogue holding several editions or several papers by
the same authors in the same year. Leaving it to the reference page means the reader has to open
candidates one at a time to find the one they meant.

**ADR:** none — a presentation choice the specification carries as FR-013.

## One card for every list

From 006.

### D15 — The credit row extends the catalogue row rather than restating it

**Ambiguity**: FR-034 requires a credit row on the contributor page to carry what a catalogue entry
carries. US-4 delivered that by copying `item_list_item.html` into `contributor_item.html` and adding
the roles line, which satisfies the requirement on the day and lets the two drift apart on any later
day.

**Chosen**: `contributor_item.html` extends `item_list_item.html` and fills one block with the roles
line. The catalogue row is defined once.

**Why defensible**: the requirement is that the two stay the same, so inheritance states it rather
than a convention restating it. Twenty duplicated lines went with it, and a change to what a
catalogue entry shows now reaches the contributor page by construction. Applied when the stories were combined, with
the full suite green before and after.

**ADR:** none — one template extending another, inside this app.

## Built from django-mvp's components

From 006, clarification session 2026-08-11 (intake).

- Q: django-accounts-center runs under a standing rule: it writes no custom components and no custom CSS, composes django-mvp components only, and a gap in django-mvp's component set goes upstream rather than being solved locally. Does this app inherit that rule? → A: Yes. The built-in components are the default. A need for something custom is raised before it is built and may become an upstream request; a local implementation is a temporary bridge only, and it comes out when a django-mvp release carries the component.

From 006.

### D6 — A local component is a bridge, and the specification tracks it
**Ambiguity**: The composition rule inherited from django-accounts-center forbids custom components,
but the maintainer's answer at intake allows filling a gap locally until an upstream django-mvp release carries
the component. Without a record, a temporary bridge is indistinguishable from the custom component
the rule exists to prevent, and it survives by being forgotten.

**Chosen**: FR-009 requires the need to be raised before anything is built, the gap to be filed
upstream, and every local stand-in to be listed in the specification's *Component gaps* section with
its upstream request.

**Why defensible**: It keeps the rule enforceable without blocking the work on an upstream release
cycle. The section is empty at specification time, so its contents at merge are exactly the debt
this feature took on, named and with a stated exit — which is the standing requirement that
technical debt is deliberate and its cost named, rather than accumulated by accident.

**ADR:** none — the binding rule (django-mvp is the one adopted UI layer) now lives in the constitution's UI clause, and the tracking mechanism is this specification's FR-009.

## Where the code differs

Checked against the code at the source commit. Each item names the material above (and in [research.md](research.md)) that no longer matches, what the code does instead, and why where history shows it.

### The card every list uses

- **Lists draw a card, not the reference component** (006's FR-013 as first written and its requirement coverage: "FR-013 makes the catalogue's own entries use the same component"). Since https://github.com/FAIR-DM/django-literature/issues/219, every list of references draws `<c-literature.item-card>` (`literature/ui/templates/cotton/literature/item_card.html`) through `literature/ui/templates/literature/ui/item_list_item.html`: the catalogue's card list, a contributor's page, a journal's or publisher's page (each a `CatalogueListMixin` view in `literature/ui/views.py` and `literature/ui/venues.py`), and the reference page's "More by these authors" and "Also in" lists (`item_detail.html`). `<c-literature.item>` (`item.html`) is for a project's own pages. `docs/ui/displaying.md` still opens by saying the component "is the same component the catalogue's own card list uses".
- **What an entry carries.** The clarification under "What a reference shows in a list" names the title, item type, contributors "in the order and roles stored", the issued date "at the precision stored" and the citation key, and its note adds a snippet of the abstract. The card shows the issued year (or the status, such as "in press", when there is no year), a type badge, the citation key, the title, the first six authors (the editors when there are none), "and N more" for the rest, where it appeared, two lines of the abstract and a DOI button. It shows a role other than author only for the contributor whose page it is, as badges (`roles`). Other roles and the full date are on the reference page (FS-009). D3's citation key is on the card.
- **The contributor page's row is the same card, given props** (D15: "`contributor_item.html` extends `item_list_item.html` and fills one block with the roles line"). `contributor_item.html` is gone. `item_list_item.html` passes the card `highlight` (the contributor's names, set in bold even past the sixth, with their place) and `roles` from the row, which `ContributorDetailView` annotates. One template for every list, as D15 wanted.

### Styling

- **The card uses classes R4 ruled out** (R4: "no opacity modifiers"; "`text-base-content/60` … is *not* in the allowlist"). `item_card.html` writes `text-base-content/60`, `hover:border-primary/50`, `line-clamp-2` and `after:absolute after:inset-0`. The project now builds its own stylesheet with Tailwind, which the catalogue's `literature/ui/tailwind/index.css` feeds (FS-006), and the allowlist in `tests/test_ui/test_templates.py` admits these classes.
- **Types are coloured by family.** Neither R3 nor R4 knew of it. `literature/ui/kinds.py` puts the CSL types in seven families, each with a daisyUI colour and an icon django-mvp's icon set names, and `<c-literature.type-badge>` draws a type with them. The same mapping colours the table's Type column (`literature/ui/tables.py`, FS-008), the editor's type tiles (FS-012) and the reference page's heading (FS-009). It came with the catalogue redesign (CHANGELOG, v0.5.0).
