# FS-006: The web interface

**Serves**: G4 (Offer a full front end as an opt-in app built on django-mvp), G3 (Run as a headless core with no UI required)

`literature.ui` is an opt-in Django app that gives a project a complete web interface over its references: the catalogue, a page for each reference, contributor, journal and publisher, pages to add, edit, delete and import references, lookups by identifier, and a reference picker and display components for the project's own pages. A developer installs the `ui` extra, adds the apps and settings the documented steps list, builds their stylesheet, and includes `literature.ui.urls` at a prefix of their choosing, or mounts the catalogue as a django-mvp app with its own menu. They write no view, template or URL pattern. A project that installs only the core gets none of it: no front-end package is resolved, and no core module imports from the app. Anyone may read. Every page that changes the catalogue asks for the Django model permission for what it does, sends a visitor who is not signed in to sign in, refuses a signed-in user without the permission, and is offered only to someone who holds it. The interface takes its look from django-mvp, never from the host project. No admin ships with the package. What each page does is in its own specification, FS-007 to FS-015.

## User stories

### US-1 — A developer installs the store alone and gets no web interface — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the package installed without the `ui` extra, **When** its dependencies are resolved, **Then** no front-end package is among them: django-mvp is declared in the `ui` extra and nowhere else.
2. **Given** a project with `literature` in `INSTALLED_APPS` and neither `literature.ui` nor any of its dependencies installed, **When** it starts, **Then** every core module imports and Django's system checks pass.
3. **Given** any module of the core, **When** its imports are read, **Then** it imports nothing from `literature.ui` or from a front-end package.

### US-2 — A developer adds the web interface to their project — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `django-literature[ui]` installed and the apps and settings of the documented steps added, **When** the project includes `literature.ui.urls` at a prefix, **Then** the interface's pages answer under that prefix, and the project has written no view, template or URL pattern.
2. **Given** the include, **When** a template or view reverses one of the interface's routes, **Then** it does so in the `literature` namespace, such as `{% url 'literature:item-list' %}`.
3. **Given** a project with no `base.html` of its own, **When** a page renders, **Then** it renders in django-mvp's default page shell. **Given** a project whose template directory holds a `base.html`, **Then** the project's is used.
4. **Given** a project that builds its stylesheet with django-mvp's `mvp_tailwind build`, **When** it builds, **Then** the classes the interface's templates write are picked up without being listed by hand.
5. **Given** a project with `literature.ui` installed whose URLs do not include `literature.ui.urls`, **When** it runs, **Then** none of the interface's pages is mounted.

### US-3 — A developer mounts the catalogue as a django-mvp app with its own menu — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** `mount("catalogue/", LiteratureApp())` in the project's URLs, **When** the app is opened, **Then** it lands on the catalogue.
2. **Given** the mounted app, **When** its menu is drawn, **Then** it lists Publications, Add a reference, Import references, Journals and Publishers.
3. **Given** a visitor who is not signed in, or a signed-in user without `literature.add_item`, **When** the menu is drawn, **Then** Add a reference and Import references are left out of it.

### US-4 — A reader browses the catalogue without signing in — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a visitor who is not signed in, **When** they open the catalogue, a reference's page, a contributor's page, a journal's or publisher's page, or the journals or publishers index, **Then** the page opens.
2. **Given** that visitor on a reference's page, **When** they copy its citation or download it (FS-011), **Then** both work as they do for a signed-in reader.
3. **Given** that visitor, **When** a form carrying the reference picker searches (FS-015), **Then** the search answers.

### US-5 — An editor changes the catalogue only with the permission for what they do — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a signed-in user holding only `literature.add_item`, **When** they open the add page or the import page, **Then** it opens. **Given** only `literature.change_item`, **Then** the edit page opens. **Given** only `literature.delete_item`, **Then** the delete page opens.
2. **Given** a visitor who is not signed in, **When** they open or post to the add, edit, delete or any import page, **Then** they are sent to the project's `LOGIN_URL`.
3. **Given** a signed-in user without the permission a page asks for, **When** they open or post to it, **Then** the answer is 403. A refused delete leaves the reference in place.
4. **Given** a signed-in user holding the add or the change permission, **When** the editor asks for name suggestions or for the citation of the reference it holds unsaved (FS-012), **Then** it is answered. **Given** a visitor who is not signed in, **Then** they are sent to sign in; **given** a user holding neither, **Then** they are refused.

### US-6 — A reader is offered only the actions they may take — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a signed-in user without `literature.add_item`, **When** they open the catalogue, as a table or as cards, or a contributor's page, **Then** no Add or Import link is drawn.
2. **Given** a signed-in user without the change and delete permissions, **When** they open a reference's page, **Then** no Edit or Delete is drawn, and no prompt to complete the record (FS-009).
3. **Given** a signed-in user holding the change and delete permissions, **When** they open a reference's page, **Then** Edit and Delete are drawn.

## Behaviour

### Installing it

- The `ui` extra (`pyproject.toml`, `[project.optional-dependencies]`) declares django-mvp, django-mvp-forms, django-mvp-tables, django-flex-menus, django-crispy-forms, django-tables2, django-filter, django-tomselect, citeproc-py and django-object-preferences. The core's `dependencies` are Django, django-partial-dates and bibtexparser. Both need Python 3.12 or later and Django 5.2 or later.
- `docs/ui/installation.md` holds the steps, the one place they live: the apps to add to `INSTALLED_APPS` and their order (`mvp_tables` above `mvp`, `mvp_layout` directly after it, `daisy_cotton` after that, `django_tomselect` after `mvp_forms`, `literature.ui` last); the crispy template pack, `SITE_ID`, `EASY_ICONS`, `FLEX_MENUS`, the `mvp_config` context processor and the middleware; django-mvp's `PreferencesMixin` on the user model; `CsrfViewMiddleware`, which the add and edit pages post through; and a view named `home` for the shell's Home item. The app configures none of this on the host's behalf (ADR 0016).
- `literature/ui/urls.py` sets `app_name = "literature"`. The host includes it at a prefix. Nothing is mounted unless the host mounts it. `LiteratureApp` (`literature/ui/mounted.py`) is the same URLs as a django-mvp `MountedApp`, with `LiteratureMenu` as its sidebar and `literature:item-list` as its landing page. The menu's add and import entries carry the check `can_add`.
- The pages extend django-mvp's page templates: `detail_view.html`, `list_view.html`, `page_view.html` and `delete_view.html`, and django-mvp-tables' `table_view.html`. These extend the project's `base.html`, which django-mvp supplies when the project has none. The app ships no `base.html`.
- `LiteratureUIConfig.tailwind_css` names `literature/ui/tailwind/index.css`, which django-mvp's `mvp_tailwind build` imports into the project's stylesheet. The project builds its stylesheet and links it from its `base.html`, because django-mvp-tables ships no stylesheet of its own (installation step 5).
- `literature/ui/__init__.py` re-exports nothing, because the app is imported before the models are ready. Public names are imported from their modules, such as `literature.ui.mounted` and `literature.ui.picker`.
- The repository's demo project is a working installation (FS-018).

### The boundary with the core

- No core module imports from `literature.ui` or from a front-end package. The core boots and passes its checks with neither installed. `tests/test_ui/test_architecture.py`, `test_boot.py` (which boots `tests.settings_core` in a fresh interpreter) and `test_packaging.py` hold it.
- Anything the interface needs from the core is core API. `Item.get_absolute_url()` reverses `literature:item-detail` and raises `NoReverseMatch` in a project that does not mount the interface (FS-001).
- The type checker reads `tests.settings_core`, so it does not need the extra installed.

### Who may read and who may write

| Routes | Who |
|---|---|
| The catalogue (`item-list`), a reference (`item-detail`), a contributor (`contributor-detail`), the journals and publishers (`journal-index`, `journal-detail`, `publisher-index`, `publisher-detail`), the sidebar data (`facets`), a reference's citation and downloads (`item-citation`, `item-export`), the picker's search (`item-autocomplete`) | Anyone |
| Remembering a citation style (`citation-style`) | Anyone may post; only a signed-in reader's choice is stored (FS-011) |
| Add (`item-create`) and every import page (`item-import`, `item-import-preview`, `item-import-restart`, `item-import-confirm`) | `literature.add_item` |
| Edit (`item-update`) | `literature.change_item` |
| Delete (`item-delete`) | `literature.delete_item` |
| The editor's name suggestions (`item-name-suggestions`) and unsaved citation (`item-citation-draft`) | `literature.add_item` or `literature.change_item` |
| Lookups from the add page (`item-lookup-split`, `item-lookup`) and the DOI check from the edit page (`item-lookup-refill`) | `literature.add_item`, and `literature.change_item` for the DOI check (FS-013) |

- Each write view uses Django's `PermissionRequiredMixin` with `permission_required` set to `ADD_PERMISSION`, `CHANGE_PERMISSION` or `DELETE_PERMISSION` (`literature/ui/views.py`), and the editor's helpers use `AddOrChangePermissionMixin`. A visitor who is not signed in is redirected to `LOGIN_URL`. A signed-in user without the permission gets a 403 (ADR 0036).
- The add, import, edit and delete actions are drawn through django-mvp's `show_<action>_action` flags, set to `HasPermission(...)`, and the reference page passes `can_edit` and `can_delete` to its template. Hiding an action is a courtesy. The page behind it checks the permission itself.
- A host that wants a different rule, such as object-level permissions, subclasses the view and replaces `permission_required` or `has_permission()`. A host that wants the read pages restricted puts the include, or single routes such as `literature:item-citation` and `literature:item-export`, behind its own access rules. The package checks nothing on a read page.
- The import page sets no limit of its own on an upload's size. The project's own upload limit and request timeout bound it (ADR 0030, FS-014).

### The look

- Every page is composed from django-mvp's components and its daisyUI look, and does not take on the host project's styling. Components that show the package's own records are composed from django-mvp's and live under `literature/ui/templates/cotton/literature/` (the reference component and card are FS-007's).
- Templates use only classes on the allowlist in `tests/test_ui/test_templates.py` (`is_allowed_utility_class`): no arbitrary values, and no `sm:` or `2xl:` prefix. A `literature-*` class must be defined in `literature/ui/tailwind/index.css`, which holds only rules a utility class cannot say.
- A template can be overridden by a project template of the same path. The extension points the package documents are named in the specifications that own them (the catalogue's card, FS-007).

### Settings

- The package reads one setting, the `LITERATURE` dict. Its interface keys are `CATALOGUE_VIEW` (FS-008) and `LOOKUP_CONTACT`, `LOOKUP_LIMIT` and `LOOKUP_LIMIT_PERIOD` (FS-013). Each has a default, so a project that sets none gets working pages.

### No admin

- The package registers nothing with Django's admin. Reference management is the web interface's (FS-012), and a host that wants an admin registers its own.

### Translation

- Every reader-facing string in the interface's Python is wrapped in `gettext_lazy` or `gettext`, and every one in a template in `{% translate %}` or `{% blocktranslate %}`, attribute values included. `tests/test_ui/test_templates.py::TestI18nGuard` fails on reader text left unwrapped and ignores template comments. The app's name is translatable ("Literature UI"). The shipped translation catalogue is FS-018's.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md).

- **Opt-in is a property of the dependency graph.** django-mvp arrives only through the `ui` extra, so a core-only install resolves no front-end package, and a test can prove the separation (ADR 0016).
- **The host follows documented steps, and the app configures nothing of the host's.** An app that changed `INSTALLED_APPS` or shipped a settings module would take decisions away from the project that owns them.
- **django-mvp's page shell, not one of the package's.** The pages extend django-mvp's templates, and the app ships no `base.html` now that django-mvp ships a default.
- **The look is django-mvp's.** A component django-mvp lacks is asked for upstream before anything is built, and a local stand-in is a bridge with a filed exit.
- **Reading is open. Writing asks for a model permission** (ADR 0036, superseding ADR 0022, which had left the write pages open too). Projects embed the catalogue in multi-user sites, and Django's model permissions are what a host already grants. Importing creates references, so it asks for the add permission.
- **No admin ships** (removed from the core on 2026-07-24; README *Scope & philosophy*, G3).
- **The type checker reads the core-only settings**, so it does not depend on an optional extra.

## Out of scope

- Showing a reference with the component or the card, and the type colours: FS-007. The catalogue: FS-008. A reference's page: FS-009. Contributor, journal and publisher pages: FS-010. Citing and downloading: FS-011. Adding, editing and deleting: FS-012. Lookups and their settings and checks: FS-013. The import pages: FS-014. The reference picker: FS-015.
- The demo project, the test material and the shipped translation catalogue: FS-018. The documentation site: FS-017.
- Object-level permissions, or a setting to change the permission rule. Restricting the read pages, which is the host's.

## Code

- `pyproject.toml` (`[project.optional-dependencies] ui`, `dependencies`, `requires-python`, `[tool.django-stubs] django_settings_module`)
- `literature/ui/__init__.py`
- `literature/ui/apps.py` (`LiteratureUIConfig`, `label = "literature_ui"`, `tailwind_css`)
- `literature/ui/urls.py` (`app_name = "literature"`, `urlpatterns`)
- `literature/ui/mounted.py` (`LiteratureApp`, `LiteratureMenu`, `can_add`)
- `literature/ui/views.py` (`ADD_PERMISSION`, `CHANGE_PERMISSION`, `DELETE_PERMISSION`, `HasPermission`, `AddOrChangePermissionMixin`, and `permission_required` on `ItemCreateView`, `ItemImportView`, `ItemImportPreviewView`, `ItemImportRestartView`, `ItemImportConfirmView`, `ItemUpdateView`, `ItemDeleteView`, `LookupTextView`, `RefillView`; `ItemCitationDraftView`, `ItemNameSuggestionsView`; `can_edit` and `can_delete` in `ItemDetailView`)
- `literature/ui/tailwind/index.css`
- `literature/ui/templates/literature/ui/item_table_page.html` (fills django-mvp-tables' `page.toolbar` block)
- Tests holding the boundary and the guards: `tests/test_ui/test_architecture.py`, `test_boot.py`, `test_packaging.py`, `test_apps.py`, `test_urls.py`, `test_mounted.py`, `test_templates.py` (`TestTheBaseTemplateIsNoLongerOurs`, `TestUtilityClassAllowlist`, `TestOwnClasses`, `TestI18nGuard`); `tests/settings.py`, `tests/settings_core.py`, `tests/urls_core.py`
- Docs: `docs/ui/installation.md`, `docs/ui/index.md`, `docs/reference/settings.md` (the `LITERATURE` setting), `README.md` (*Scope & philosophy*), `CONTEXT.md` (UI app, catalogue), and `docs/adr/0016-the-front-end-arrives-through-an-optional-extra.md`, `0022-the-front-ends-pages-are-open.md`, `0030-the-import-page-accepts-an-unbounded-upload-from-anyone.md`, `0036-writing-asks-for-a-model-permission.md`
