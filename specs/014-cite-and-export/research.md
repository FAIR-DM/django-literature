# Research: Cite and Export a Reference

Written while specifying. The full investigation comes when the feature is built; this file holds
what the specification assumes already works, each checked on 2026-12-14.

## Assumptions checked

| Assumption | How it was checked | Result |
|---|---|---|
| The reference page is readable without signing in | Requested `literature:item-detail` with Django's test client and no user, on `main` at `7703e88` | 200; `ItemDetailView` carries no permission mixin |
| The reference page has a sidebar to hold the Export list | Read `literature/ui/templates/literature/ui/item_detail.html`; the same request | `c-mvp.page.side` labelled "Cite and find" renders |
| django-mvp's base template has a footer slot the bar can be drawn in | Read the installed django-mvp 0.52.0 `mvp/templates/mvp/base.html` | `{% block app.footer %}`, default content `c-layout.footer` with `c-app.footer`; rendered on the reference page |
| A project using `literature.ui` already has django-object-preferences set up | Read django-mvp 0.52.0: its metadata requires `django-object-preferences>=0.3.1,<0.4`; `mvp/checks.py` errors when `object_preferences` is not installed; its README asks for `PreferencesMixin` on the user model | Holds; the demo's user model carries the field (`demo/models.py`) |
| A registered preference group appears on django-mvp's preferences page | Read `mvp/views/preferences.py` (`AccountPreferencesView` shows every group registered for the user model); opened `/account/preferences/` on the prototype as `regular.user` | A "Citations" group with the seven styles is shown |
| The prototype shows the bar and the Export list to a reader who is not signed in | Requested a reference page on the prototype without a session | 200, bar and the three export controls present |
| `to_csl_json` gives what the formatter and the CSL JSON download need | Read `literature/converters.py` | Always holds `id` and `type`, omits blanks, orders names, puts unknown identifier types under `custom` |
| A reference may have no title | Read `literature/models.py` | `title` is `blank=True`; covered by User Story 1 scenario 7 |
| The package's own BibTeX and RIS formats are on by default, so SC-005 can be measured | Read `literature/importers/config.py` | `DEFAULTS` holds `BibTeXFormat` and `RISFormat`; the demo sets nothing |
| citeproc-py can format on the server, escapes a reference's text, and carries locales | Read the citeproc-py 0.13.1 wheel from PyPI: `citeproc/formatter/html.py`, `citeproc/data/locales/`, its metadata | `preformat` escapes with `html.escape`; 63 CSL locales ship, en-US and de-DE among them; requires Python 3.11 or later and `lxml`; BSD licence |
| citeproc-js's licence, which ruled out formatting in the browser | `npm view citeproc`; its CPAL text | `CPAL-1.0 OR AGPL`; CPAL's Exhibit B requires an attribution notice on every site running it |

Not checked now, for the build to confirm: that citeproc-py formats every type in
`demo/seed/catalogue.json` in each of the seven styles (SC-001), and that the BibTeX and RIS this
feature writes are read back by the package's own formats (SC-005).
