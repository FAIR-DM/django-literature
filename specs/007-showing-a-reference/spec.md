# FS-007: Showing a reference

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp)

The web interface shows a reference in two ways that any page can use. The reference component, `<c-literature.item>`, shows one reference from the item alone the way a reference list does: its title, who made it, its type, the year it was issued, where it appeared and its DOI. A developer drops it into a page of their own, such as the publications related to a dataset, sets its heading level and links, and adds lines under it. The reference card, `<c-literature.item-card>`, is the card every list of references in the catalogue draws: the catalogue's card list, a contributor's page, a journal's or publisher's page and a reference page's related lists. A reader recognises a reference from it without opening it, and the whole card opens the reference. On a contributor's page the card sets that contributor's name in bold and names the roles they held. Both mark a reference's type with one of seven families, each with its own colour and icon, so a reader tells an article from a book, a dataset or a web page at a glance. A developer changes the catalogue's card by overriding one template. Neither draws anything the item does not hold.

## User stories

### US-1 — A developer shows a stored reference on a page of their own — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a stored reference, **When** the developer renders `<c-literature.item :item="reference" />`, **Then** it shows the title linking to the reference's page, each author linking to their contributor page, the item type, the year it was issued, where it appeared and its DOI linking to `https://doi.org/`.
2. **Given** a journal article with a volume, an issue and pages, **When** it is rendered, **Then** where it appeared reads as the journal in italics followed by "vol.", "no." and "pp.". **Given** a reference in no journal or book that has a publisher, **Then** the publisher is shown instead.
3. **Given** a reference with no authors and one or more editors, **When** it is rendered, **Then** the editors are shown, followed by "(ed.)" or "(eds.)". **Given** a reference with authors, **Then** its editors are left out.
4. **Given** a reference with more than ten authors, **When** it is rendered, **Then** the first ten are named and the rest are shortened to "et al.".
5. **Given** a reference holding only a title, **When** it is rendered, **Then** only the title is shown, with no empty labels or separators. **Given** a reference with no title, **Then** its citation key stands in.

### US-2 — A developer fits the component to their page — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `level="4"`, **When** the component is rendered, **Then** the title is an `h4`. Without it, the title is an `h3`.
2. **Given** `href`, **When** the component is rendered, **Then** the title links there instead of to the reference's page.
3. **Given** `:link="False"`, **When** it is rendered in a project that does not mount the catalogue's URLs, **Then** it renders with no links and no error.
4. **Given** `:abstract="True"`, **When** it is rendered, **Then** the first thirty words of the abstract are shown under the reference. Without it, no abstract is shown.
5. **Given** content between the opening and closing tags, **When** it is rendered, **Then** that content is shown under the reference.

### US-3 — A developer lists many references without a query per reference — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** references loaded with their credits and names, dates and identifiers prefetched, as `ReferencePage.with_credits` does and `docs/ui/displaying.md` shows, **When** each is rendered with the component, **Then** the rendering makes no database query.
2. **Given** references loaded without the prefetch, **When** they are rendered, **Then** the component still renders each.

### US-4 — A reader recognises a reference from its card in any list — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a list of references in the catalogue, **When** the reader looks at a card, **Then** it shows the year it was issued, a badge with its type, its citation key, its title in the reading face, its authors given name first (its editors when it has no authors), where it appeared with volume, issue and pages or else its publisher, the first two lines of its abstract and a DOI button.
2. **Given** a reference with more than six names, **When** its card is drawn, **Then** the first six are named and the rest are counted ("and 4 more").
3. **Given** a reference with no year that carries a status, such as "in press", **When** its card is drawn, **Then** the status stands where the year would be. **Given** a reference with no title, **Then** its citation key stands in.
4. **Given** a card, **When** the reader follows it anywhere outside its links, **Then** the reference's page opens. Each name opens that contributor's page, and the DOI button opens the DOI.
5. **Given** a long abstract, **When** the card is drawn, **Then** only a snippet of it is shown.

### US-5 — A developer draws the card in a list of their own, marking a contributor — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `<c-literature.item-card :item="reference" />`, **When** it is rendered, **Then** it draws the card the catalogue draws.
2. **Given** `highlight` holding the primary keys of names on the reference, **When** it is rendered, **Then** those names are set in bold and the others are not. **Given** a highlighted name past the sixth, **Then** it is still named, with its place ("name 9").
3. **Given** `roles`, **When** it is rendered, **Then** each label is shown as a badge.
4. **Given** `:abstract="False"`, **When** it is rendered, **Then** the abstract is left out.

### US-6 — A reader tells kinds of reference apart at a glance — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** references of different types, **When** their cards, table rows or pages are drawn, **Then** each type's badge carries its family's colour and icon: articles, books, reports and theses, data and software, web, media, and legal and standards.
2. **Given** each of the types the catalogue stores, **When** its family is asked for, **Then** it belongs to one of the seven, and no two families share a colour or an icon.
3. **Given** a type the families do not list, **When** its badge is drawn, **Then** it takes the reports and theses family's colour and icon.

### US-7 — A developer changes the catalogue's card — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a project template at `literature/ui/item_list_item.html`, **When** the catalogue's card list, a contributor's page or a journal's or publisher's page is drawn, **Then** each reference is drawn with the project's template instead of the package's.

## Behaviour

### The reference component

- `literature/ui/templates/cotton/literature/item.html` declares `item`, `href`, `link=True`, `level="3"`, `abstract=False` and `class`, and renders `{{ slot }}` last. It draws no card or border, so it fits a card, a list row or a table cell.
- The title is `item.title`, else `item.citation_key`, linking to `href` or else `item.get_absolute_url`. Names come from `item.authors`, else `item.editors`, ten at most, each linking to `literature:contributor-detail`. The type is `get_type_display()`, then `item.year`, then `container_title` with `vol.`, `no.` and `pp.` from `volume`, `issue` and `page`, or else `publisher`. The DOI is `item.doi_url`. `item.authors`, `editors`, `year` and `doi_url` read the prefetched relations (FS-001).
- The abstract, when asked for, is `truncatewords:30`.

### The reference card

- `literature/ui/templates/cotton/literature/item_card.html` declares `item`, `highlight=None`, `roles=None` and `abstract=True`. From medium width the year (or the status) stands in a column at the side, and from large width the DOI button stands at the right. Below medium width the year joins the badge row, and below large width the DOI button is not drawn.
- Names are written by the `name_text` filter, given name first and an organisation as its literal (`literature/ui/contributors.py`). Six are named, then `highlighted_after_card_names` adds each highlighted name past the sixth with its place, then "and N more" counts the rest.
- The whole card is one link, the title's, stretched over the card. The names and the DOI button sit above it and are links of their own.
- Where it appeared is `container_title`, then `volume` with `(issue)`, then `page`, or else `publisher`. The abstract is cut to forty words and clamped to two lines.
- Every list of references renders `literature/ui/item_list_item.html` for each row, which draws the card with the row's `highlighted_name_pks` and `highlighted_roles`. Only a contributor's page sets them (FS-010). The views that list references share `CatalogueListMixin.list_item_template`. The reference page's related lists draw the card directly (FS-009).

### Type families

- `literature/ui/kinds.py` maps every type to a family in `TYPE_FAMILY`, and each family in `FAMILIES` to a label, a daisyUI colour and an icon django-mvp's icon set names. `family()` returns `"report"` for a type it does not list. `variant()` and `icon()` give the colour and icon, and the template filters `type_variant` and `type_icon` (`literature/ui/templatetags/literature_ui.py`) expose them.
- `<c-literature.type-badge>` (`type_badge.html`) draws a type as a soft badge in its family's colour with its icon. `prominent` draws the larger badge of a reference page's heading (FS-009). The table's Type column (FS-008) and the editor's type tiles (FS-012) use the same mapping.

### Translation

- The component's and card's words ("et al.", "(ed.)", "vol.", "and N more", "name N", "Citation key", "DOI") and the family labels are translatable, the counted ones with plural forms.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **One card for every list.** The catalogue's card list, contributor, journal and publisher pages and the reference page's related lists draw the same card, so a change to what an entry shows reaches every list (https://github.com/FAIR-DM/django-literature/issues/219).
- **A list entry carries the citation key.** It is the handle a reader already uses, and often the only thing telling two similar entries apart.
- **The component works from the item alone.** A developer passes one reference and needs to know nothing of how the catalogue's views prepare a row.
- **Types are coloured by family, not one colour each.** A reader scanning a list needs to tell an article from a book or a dataset at a glance, not to learn forty colours.
- **Components that show the package's own records are composed from django-mvp's.** They are not design components of their own (FS-006).

## Out of scope

- The pages that use the card: the catalogue (FS-008), a reference's page and its related lists (FS-009), contributor, journal and publisher pages (FS-010). The citation bar on a project's own page: FS-011. The find box and the DOI check on a project's own page: FS-013. The reference picker: FS-015.
- Installing the web interface and the rules every page's look follows: FS-006.

## Code

- `literature/ui/templates/cotton/literature/item.html` (`<c-literature.item>`)
- `literature/ui/templates/cotton/literature/item_card.html` (`<c-literature.item-card>`)
- `literature/ui/templates/cotton/literature/type_badge.html` (`<c-literature.type-badge>`)
- `literature/ui/templates/literature/ui/item_list_item.html`
- `literature/ui/kinds.py` (`FAMILIES`, `TYPE_FAMILY`, `family`, `variant`, `icon`)
- `literature/ui/templatetags/literature_ui.py` (`type_variant`, `type_icon`, `name_text`, `highlighted_after_card_names`)
- `literature/ui/contributors.py` (`name_text`)
- `literature/ui/views.py` (`CatalogueListMixin.list_item_template`)
- `literature/ui/reference_page.py` (`ReferencePage.with_credits`)
- Docs: `docs/ui/displaying.md` (the component, a list of references, the card, changing the catalogue's card)
