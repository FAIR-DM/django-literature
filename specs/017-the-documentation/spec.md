# FS-017: The documentation

**Serves**: G1 (Store bibliographic references as a normalized relational model of CSL JSON 1.0.2), G4 (Offer a full front end as an opt-in app built on django-mvp)

The package is documented in two places that agree: in the code, where every model, field and conversion function says which part of CSL JSON it holds, and on a documentation site built from `docs/` with Sphinx on fairdm-docs. The site opens on a homepage that says what the package does, installs it and shows a short complete example, then carries five sections: a developer guide for using the package from Python, a section on the web interface, a reference of the data model, the settings, the format mapping tables and the Python API, the contributing pages, and a link to the changelog. The API pages pair prose with documentation generated from the modules' docstrings, and the BibTeX and RIS mapping pages are generated from the importers' own tables, with a test that fails when a page no longer matches. The site is published whenever a change reaches `main`, and a contributor builds it locally the same way, with warnings stopping the build. Each feature's own pages are named in that feature's specification; this one holds the site, its structure and its build.

## User stories

### US-1 — A developer reads, in the code's own documentation, which part of CSL JSON each model and function holds — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** any of the five models, **When** its docstring is read, **Then** it says what the model is and which CSL JSON element it holds.
2. **Given** any field of `Item`, **When** its `help_text` is read, **Then** it names the CSL JSON variable the field holds (FS-001).
3. **Given** the conversion functions, **When** their docstrings are read, **Then** they describe what they take, what they return and the cases they refuse or recover from.
4. **Given** the modules `literature.models`, `literature.converters`, `literature.choices`, `literature.utils` and `literature.importers`, **When** the test suite runs, **Then** it fails if any public class, function or method defined in them has no docstring.

### US-2 — A developer looks up a module's Python API on the reference pages — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the Reference section, **When** a developer opens Python API, **Then** it lists a page for `literature.models`, `literature.converters`, `literature.importers`, `literature.choices`, `literature.duplicates`, `literature.validators`, `literature.utils` and `literature.ui`.
2. **Given** an API page, **When** it is read, **Then** it carries the documentation Sphinx generates from the module's docstrings, written in Google style, with inherited classes shown and names from Python and Django linked to their own documentation.
3. **Given** the `literature.ui` page, **When** it is read, **Then** a section for each module explains what it is for before its generated members, and the lookup modules, which are not a public interface, are described in prose only.

### US-3 — A reader finds what they need from the homepage and the site's sections — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** the homepage, **When** it is read, **Then** it carries, in order, the package's name and summary, its features each linking to its guide page, the requirements of the core and of the `ui` extra, installing the core, a short complete example, next steps, links to the goals, the domain model, the constitution and the changelog, support with the code of conduct, and the licence.
2. **Given** the navigation bar, **When** it is read, **Then** it reads Home, Developer guide, Web interface, Reference, Contributing and Changelog, the last a link to `CHANGELOG.md` in the repository.
3. **Given** the developer guide, **When** it is opened, **Then** it lists Installation and Upgrading, then Storing references, Importing and Exporting, one page for each, its tasks as sections.
4. **Given** the web interface section, **When** it is opened, **Then** it lists Installing the web interface, then the catalogue, the add and edit form, importing a file, the reference picker and displaying references.
5. **Given** the Reference section, **When** it is opened, **Then** it lists the data model, the settings, the format mapping pages for BibTeX and RIS, and the Python API.
6. **Given** a change reaching `main` that touches `docs/`, `literature/` or `README.md`, **When** it lands, **Then** the site is rebuilt and published.

### US-4 — A contributor builds the site locally the way it is published — **delivered**

Delivered before this spec was written; described from the code in https://github.com/FAIR-DM/django-literature/pull/268

**Acceptance scenarios**

1. **Given** a development environment with the `docs` dependency group (`uv sync --group docs`), **When** `uv run sphinx-build -E -W -b html docs docs/_build` runs, **Then** the site is built into `docs/_build`, and a warning stops the build.
2. **Given** that environment, **When** `uv run fairdm-docs build --live` runs, **Then** the site is served and rebuilt on every change.
3. **Given** the build, **When** it imports the package for the API pages, **Then** Django is set up with the test settings, which install every app the package's modules import, and `docs/agents/` is left out of the site.

### US-5 — A contributor's pull request fails when the documentation does not build

Issue: https://github.com/FAIR-DM/django-literature/issues/252

**Acceptance scenarios**

1. **Given** a pull request, **When** its checks run, **Then** one builds the documentation with warnings treated as errors and fails when the build does.

## Behaviour

### The site

- `docs/conf.py` imports fairdm-docs' configuration, which reads the site's title (`[tool.fairdm.docs]` in `pyproject.toml`), version, authors and repository and supplies the theme, the navigation bar, the extensions and the MyST options. It adds `sphinx.ext.autodoc` with members and inheritance shown, Google-style docstrings through napoleon (`napoleon_use_ivar`), intersphinx links to Python and Django, and suppresses the `ref.python` and `myst.strikethrough` warnings, each for a stated reason. It puts the repository root on the path and sets up Django with `tests.settings`.
- Pages are Markdown. The homepage `docs/index.md` lists the sections in a hidden table of contents; each section's `index.md` lists its pages. The contributing section's table of contents takes in the decision records (`docs/adr/`) and the roadmap.
- The rules every page follows, where pages live and what the navigation bar holds are `docs/contributing/standards/documentation.md`; the rules for docstrings and comments are `docs/contributing/standards/code-documentation.md`.

### Generated pages

- Each API page under `docs/reference/api/` holds one or more `automodule` directives, with prose between them on the `importers` and `ui` pages.
- `docs/reference/format-mapping/bibtex.md` and `ris.md` are written by `_mapping_document()` in `literature/importers/bibtex.py` and `literature/importers/ris.py`, whose docstrings give the command that regenerates each. That each page matches its tables, and what the tables say, is FS-004's US-8 and FS-005's US-7.

### Publishing

- `.github/workflows/docs.yml` (Deploy Docs) runs on a push to `main` touching `docs/`, `literature/` or `README.md`, and by hand. It calls the shared documentation workflow of `django-mvp/shared` at v0.8.0 with the `docs` group, which builds with `sphinx-build -E -b html docs docs/_build`, without `-W`, and deploys to GitHub Pages.
- No workflow builds the documentation on a pull request.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md).

- **Documented around a homepage and a guide organised by feature**, the way Django packages usually are, rather than filed by page type (https://github.com/FAIR-DM/django-literature/issues/188).
- **Generated where the code is the source of truth.** The API pages come from docstrings and the mapping pages from the importers' tables, so a page cannot describe something the code does not do; a test holds each mapping page to its tables.
- **`docs/conf.py` holds only what this package needs**; the theme, navigation bar and extensions come from fairdm-docs.
- **Each feature's pages belong to its own specification.** This one holds the site they sit in.

## Out of scope

- What each page says: the feature that owns it, named in that feature's Code section (FS-001 to FS-016), and the contributing pages (FS-018).
- What the mapping tables hold: FS-004 and FS-005.

## Code

- `docs/conf.py`, `pyproject.toml` (`[tool.fairdm.docs]`, the `docs` dependency group)
- `docs/index.md`, `docs/developer/index.md`, `docs/ui/index.md`, `docs/reference/index.md`, `docs/reference/format-mapping/index.md`, `docs/contributing/index.md`
- `docs/reference/api/index.md`, `docs/reference/api/models.md`, `docs/reference/api/converters.md`, `docs/reference/api/importers.md`, `docs/reference/api/choices.md`, `docs/reference/api/duplicates.md`, `docs/reference/api/validators.md`, `docs/reference/api/utils.md`, `docs/reference/api/ui.md`
- `literature/importers/bibtex.py` and `literature/importers/ris.py` (`_mapping_document`), `docs/reference/format-mapping/bibtex.md`, `docs/reference/format-mapping/ris.md`
- `.github/workflows/docs.yml` (job `call-docs`)
- `tests/test_documentation.py` (`TestDocstringCoverage`), `tests/test_models.py` (`TestHelpTextCoverage`), `tests/test_importers/test_bibtex.py` and `tests/test_importers/test_ris.py` (`TestPublishedMapping`)
- Docs: `docs/contributing/standards/documentation.md`, `docs/contributing/standards/code-documentation.md`, `docs/contributing/tests-and-checks.md` ("Build the documentation")
