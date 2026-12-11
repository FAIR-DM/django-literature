# Prototype: django-mvp 0.50 upgrade and restyle

Branch `prototype-mvp-upgrade`. A reference, never merged.

## The idea

Move django-literature to the latest django-mvp, django-mvp-tables and
django-mvp-forms, read what each release added, deprecated and removed, and
restyle the catalogue's pages to fit the new components.

## Versions

| Package | Before | After |
|---|---|---|
| django-mvp | 0.48.0 | 0.50.0 |
| django-mvp-tables | 0.2.0 | 0.3.0 |
| django-mvp-forms | 0.11.3 | 0.11.5 |

The branch installs django-mvp 0.50.0 and django-mvp-tables 0.3.0 from their
git tags, because their PyPI uploads had failed, and overrides
django-mvp-tables' `django-mvp<0.49` cap. The real upgrade needs a
django-mvp-tables release that accepts django-mvp 0.50.

## What the releases change for this package

- django-mvp 0.48 removed the mobile dock: the demo's `"dock"` renderer entry is gone.
- django-mvp 0.48 added mounted apps (`mvp.mounted.MountedApp`), with this package as its worked example.
- django-mvp 0.49 moved a list page's Add button into the title's actions slot.
- django-mvp 0.50 builds a project's Tailwind stylesheet from every app that names one on its AppConfig (`tailwind_css`).
- django-mvp-tables 0.3 added `ChoiceBadgeColumn`, `BadgesColumn` and `IconColumn`.
- django-mvp-forms 0.11.4 added toolbar dropdowns for list filters; 0.11.5 names its own Tailwind stylesheet.

## What was built

| Area | Change | Files |
|---|---|---|
| Reference types | 40-odd CSL types fall into seven families, each with one colour and one icon | `literature/ui/kinds.py` |
| Catalogue table | Title first with the citation key under it; Type as a coloured badge (`ChoiceBadgeColumn`); "Container title" renamed "Published in" | `literature/ui/tables.py`, `templates/literature/ui/table_title.html` |
| Reference page | Type and year as the eyebrow in the family colour, byline and venue as the lead, details in bordered cards, citation key, identifiers and dates in a side panel (`c-mvp.page.side`) that stacks under the content on a phone | `templates/literature/ui/item_detail.html`, `views.py` |
| Import page | The alert was split into three columns (an alert lays out each child as a column); now one block with a heading and a list | `templates/literature/ui/import_form.html` |
| Delete page | A summary card of the reference and one sentence counting the credits, dates and identifiers deleted with it, in place of three lists of "related records" | `templates/literature/ui/item_confirm_delete.html`, `views.py` |
| Page titles | "Add a reference", "Edit reference", "Delete reference"; the delete page's breadcrumb starts at Publications, not "Items" | `views.py` |
| Mounted app | `LiteratureApp` with its own sidebar menu: Publications, Add a reference, Import references | `literature/ui/mounted.py`, `demo/urls.py` |
| Sign-in and Account Center | The demo includes `mvp.urls`, so django-mvp's sign-in, sign-out and Account Center are served and the shell shows its sign-in button. `LOGIN_URL` is `account_login`, not the admin login. The seed adds `regular.user` (no permission), `staff.user` and `super.user` beside `editor.user` | `demo/urls.py`, `demo/settings.py`, `demo/management/commands/seed_demo.py` |
| Tailwind | The package names `tailwind/index.css` on its AppConfig; the demo builds `demo/static/css/app.css` with `manage.py mvp_tailwind build` | `literature/ui/apps.py`, `literature/ui/tailwind/index.css`, `demo/assets/`, `demo/templates/base.html`, `demo/settings.py` |

Seed: `python manage.py seed_demo` (35 references; `editor.user`, `regular.user`, `staff.user` and `super.user`, password `password`).

## The look

Screens, signed in as `editor.user`, at 390 and 1280 px:

- `/catalogue/` the table
- `/catalogue/1/` a reference
- `/catalogue/add/`, `/catalogue/1/update/` the form
- `/catalogue/import/`
- `/catalogue/1/delete/`

## Decided on my own

- Type colours by family, not by type.
- The reference page is `PageWidth.WIDE` so the side panel fits beside the content.
- Delete names what goes with the reference as counts, since credits, dates and identifiers are parts of it.
- The catalogue is mounted as the demo's main app.
- `demo/templates/base.html` is the one template override, and it replaces only the `styles` block, as django-mvp's styling guide prescribes for a project with its own stylesheet. The rest of the shell is django-mvp's.

## Faked or skipped

- Family icons are Bootstrap Icons in a pack the project has to list in `EASY_ICONS` (`literature.ui.kinds.ICONS`); the real build should decide whether the package registers them itself.
- The built `demo/static/css/app.css` is committed so the dev server needs no Node; the real build decides whether it is built in CI instead.
- Tests are not updated: the table's column order and page titles changed.

## Shared pieces

- `kinds.variant` / `kinds.icon` feed both the table badge and the reference page eyebrow.

## What it replaces

- The `"dock"` renderer in the demo settings.
- The prebuilt `django-mvp.css` link in the demo.
