# The catalogue

The web interface's catalogue lists every stored reference, with a page for each reference and each
contributor, and pages to add, edit, delete and import references. It is live as soon as the
web interface's URLs are mounted, as described in [Installing the web interface](installation.md).

## Choose the table or the cards

By default the catalogue is a table: one row per reference, showing its title, citation key,
authors, where it was published in (the journal or book it appeared in), its issued date and its
type, in that order. Every column but the authors can be sorted. The type column sorts by the
stored type value, not the label shown, so the order is the same in every language and is not the
alphabetical order of the labels. A row's title opens the reference's page.

A project building a public reading list rather than a tool for managing one can show the
catalogue as cards instead, one reference per card:

```python
# settings.py
LITERATURE = {
    "CATALOGUE_VIEW": "literature.ui.views.ItemListView",
}
```

The value is a dotted path, so a subclass of either view, with a column added, a different page
size or a narrower queryset, can be named here instead. The route keeps the name
`literature:item-list` either way. A contributor's page, a journal's and a publisher's always list references as cards. The
setting is described in [Settings](../reference/settings.md).

## Search and filter

Both presentations carry a search box and three filters, from one shared definition, so a narrowed
catalogue returns the same references whichever view serves it. The contributor, journal and
publisher pages carry the same toolbar over the references they list. It is a joined search box and
button, then a dropdown for each filter, then how many references match and a link to clear the
filters.

The search box matches part of a word, in any case, against a reference's citation key, its title,
short title and original title, the journal or book it appeared in, every contributor's name and
the value of every identifier. A DOI typed with its `https://doi.org/` address or a `doi:` label
in front finds the reference that stores the bare DOI. It does not search abstracts or keywords.

The filters narrow on:

- **Type**: the kind of reference, such as an article, a book or a dataset, as a tick list of the
  types the page holds, each with how many. Several can be ticked.
- **Year**: one From and To row. A reference with no issued date never matches.
- **Language**: the languages the page holds, ticked in the same way.

A filter with nothing to offer is left out: a catalogue that records no language has no Language
dropdown. Several values in one filter widen it: an article or a book. A search and a filter, or two
filters, narrow it: an article, published from 2019. There is no contributor filter. To find
everything a person is credited on, search their name or follow their name to their page.

The search, the filters, the sort and the page are all held in the address, so a bookmarked
catalogue reopens exactly as it was.

## Add, edit and delete references

The catalogue carries an **Add** action, and a reference's page carries **Edit** and **Delete**.
Adding and editing are one page with six sections, top to bottom:

- **What it is**: the type, the title and the citation key.
- **Who made it**: the contributors, grouped by role, in credited order.
- **Where and when it appeared**: the fields the type reads first, and the dates.
- **Links and identifiers**: a DOI, an ISBN, a URL and any other identifier.
- **Abstract and keywords**.
- **More details**: every other field, folded.

Adding starts from tiles for the common types. Choosing a type shows the fields, dates and roles
that kind of reference usually carries, with a control to show the rest. Nothing is dropped by
choosing a narrower type. Why the page works this way is explained in
[Add and edit form](add-and-edit-form.md#why-the-page-shows-different-fields-for-each-type), and
every part of it is described in [Add and edit form](add-and-edit-form.md).

To import references from a file instead, see
[Importing a file](import-pages.md).

## Read a reference

A reference's page opens on a title block: the reference's type and year, its title, every author
(the first eight, then "and 33 more" with a control that shows the rest), the other roles under
them ("Edited by", "Translated by" and so on), and where it appeared on one line. The journal and the publisher link to their pages.

On a wide screen the sidebar starts level with the title and stays in view as the page scrolls:

- **Find it** lists each identifier with a copy button, linked where it leads somewhere (a DOI,
  a PubMed or PubMed Central id, an ISBN through Open Library, any web address), and the citation
  key. **Read online** is its main button and opens the DOI, else a web address, else the first
  identifier that links; it is absent when none does. An identifier that is not a web address is
  never made a link.
- **Export** downloads the reference ([Export a reference](#export-a-reference)).
- **Edit**, **Copy link** and **Delete** are a row of small buttons. Edit and Delete appear only
  to someone holding the permission ([Control who can change the catalogue](#control-who-can-change-the-catalogue)).
  On a phone the same buttons are a row under the title.

Under the title come, in this order on a phone: for an editor, **Complete this record**; the
abstract, folded after about fifteen lines; the keywords as tags; a timeline of the dates the
reference holds in plain words, such as "4–9 Dec 2017"; the rest of the record under headings;
and lists of more by the same authors and of what else appeared in the same journal, drawn with
the [reference card](displaying.md#show-a-reference-as-a-card). The timeline is drawn only when
the reference holds more than one date. A date held only as text, such as "circa 1922", is shown
as that text in the timeline; when it is the reference's only date, no timeline is drawn and it
appears in the citation.

**Complete this record** tells an editor what a reference of its type usually holds and this one
lacks: a journal article without a DOI or pages, a book without a publisher or an ISBN. Each is a
button that opens the editor on that field. Readers never see it.

The related lists match authors on how their name is spelled, ignoring case: names are never
merged, so two records spelled alike count as one author here and two people nowhere else.

Four components draw the page's own pieces, and a project's own page can use them:
`<c-literature.copy-button>` (a button that copies a value, or the page's address, and confirms in
the toast list), `<c-literature.detail-actions>` (Read online, Edit, Copy link and Delete),
`<c-literature.complete-record>` (the prompt) and `<c-literature.abstract-fold>` (an abstract
folded after about fifteen lines). Load `literature/reference-page.js` for the copy buttons.

## Cite a reference

A reference's page ends in a citation bar. It draws the reference in one of seven styles, in this
order: APA, Chicago, Harvard, MLA, IEEE, Vancouver and Nature. Choose a style from the list in the
bar and the citation is redrawn in place.

- **Copy** puts the citation on the clipboard as formatted text and as plain text together, so
  pasting into a word processor keeps the italics and pasting into a plain field gives the words.
  A short message at the foot of the window confirms it.
- **In text** shows how the reference is cited inside a sentence, such as (Vaswani et al., 2017) in
  APA or [1] in IEEE, with its own copy button.
- **Fold the bar** with its header. The bar starts open on a wide screen and folded on a narrow one,
  and the choice is remembered in your browser.
- **The chosen style is remembered.** For a signed-in reader it is stored with their preferences,
  under "Citations" on django-mvp's preferences page, and every reference then opens in it. Anyone
  who is not signed in starts in APA.

The page arrives with the citation already drawn, so it can be read without JavaScript. Drawing,
redrawing and copying happen on your server and in the reader's browser, and nothing leaves the
site. A reference a style cannot draw shows a short message in place of the citation.

## Export a reference

The reference page's sidebar, under Find it, has an Export list with three buttons: BibTeX, RIS and
CSL JSON. Each is an ordinary link that downloads the reference as a file, so it works without
JavaScript, and it is the only place the page offers a download. Where JavaScript runs, a click
also shows a short message at the foot of the window, such as "RIS downloaded".

| Button   | File                      | Content type                          |
| -------- | ------------------------- | ------------------------------------- |
| BibTeX   | the citation key and `.bib`  | `application/x-bibtex`                |
| RIS      | the citation key and `.ris`  | `application/x-research-info-systems` |
| CSL JSON | the citation key and `.json` | `application/json`                    |

A file is named after the reference's citation key, made safe for a file name. A key with nothing
usable left in it gives `reference.bib`, `reference.ris` or `reference.json`. Anyone who can read
the reference page can download its files, and each file is read back by the matching import.
The CSL JSON file carries every stored CSL field, including fields the page does not show, to
anyone who can open the page.

The download is served at `<pk>/export/<kind>/`, route name `literature:item-export`, where
`kind` is `bibtex`, `ris` or `csl-json`. Any other kind, or a reference that does not exist,
answers 404.

## Control who can change the catalogue

Each page that changes the catalogue requires a model permission:

| Page | Permission |
|---|---|
| Add, Import | `literature.add_item` |
| Edit | `literature.change_item` |
| Delete | `literature.delete_item` |

A visitor who is not signed in is sent to your `LOGIN_URL`, and a signed-in user without the
permission is refused. An action is only shown to users who hold its permission. Grant the three
permissions to a group for the people who maintain the catalogue.

The catalogue list, reference pages and contributor pages are open to everyone. To apply another
rule, subclass the view and set `permission_required` or override `has_permission()`.

## Contributors, journals and publishers

A contributor's name on a reference opens their page: a heading with their initials, name and the
years of their references, the list of references with the filter toolbar, and a sidebar with the roles
they are credited as, their reference types as bars, their co-contributors and the journals they
appeared in. Names are never merged, so when other name records are spelled exactly the same the
sidebar says so, and **Include their references** widens the list to them.

The journal and the publisher on a reference open their own pages. **Journals** and **Publishers** in
the catalogue's menu list every one with how many references it holds, searchable by name. A journal
is the "published in" text of an article type and a publisher is the publisher text, matched as
stored, ignoring case, so the same journal written two ways is two pages. Neither has a record of its
own.
