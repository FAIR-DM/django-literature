# Installing the web interface

The web interface, `literature.ui`, adds a catalogue of every stored reference, a page for each
reference and each contributor, pages to add, edit, delete and import references, and a reference
picker for your own forms. It is built on [django-mvp](https://github.com/django-mvp) and installed
on top of the core, so [install the core](../developer/installation.md) first.

The web interface needs Python 3.12 or later and Django 5.2 or later. A project on an older Python or
Django keeps the core and cannot install the extra.

## Steps

1. Install the `ui` extra:

   ```bash
   pip install "django-literature[ui]"
   ```

2. Add the apps to `INSTALLED_APPS`, in this order, alongside `literature`:

   ```python
   # settings.py
   INSTALLED_APPS = [
       # ...
       "literature",
       "django.contrib.sites",
       "django.contrib.staticfiles",
       "django_cotton",
       "easy_icons",
       "flex_menu",
       "django_tables2",
       "django_filters",
       "mvp_tables",
       "mvp",
       "mvp_layout",
       "daisy_cotton",
       "crispy_forms",
       "mvp_forms",
       "django_tomselect",
       "object_preferences",
       "literature.ui",
   ]
   ```

   `mvp_tables` comes directly above `mvp`, so the catalogue's table page and its template win.
   `mvp_layout` comes directly after `mvp`: the page shell and the card load its template tags and
   stylesheet. `daisy_cotton` follows it, because both ship an `icon` component and the first
   app listed wins. `django_tomselect` comes after `mvp_forms`, so that django-mvp-forms' template
   for its controls wins.

3. Add the settings the page shell and the forms need:

   ```python
   # settings.py
   STATIC_URL = "static/"
   SITE_ID = 1

   CRISPY_TEMPLATE_PACK = "daisyui"
   CRISPY_ALLOWED_TEMPLATE_PACKS = ["daisyui"]

   EASY_ICONS = {
       "default": {
           "renderer": "easy_icons.renderers.ProviderRenderer",
           "config": {"tag": "i"},
           "packs": ["mvp.utils.BS5_ICONS"],
       },
   }

   FLEX_MENUS = {
       "renderers": {
           "sidebar": "mvp.renderers.SidebarRenderer",
       },
   }

   TEMPLATES = [
       {
           # ...
           "OPTIONS": {
               "context_processors": [
                   # ...
                   "mvp.context_processors.mvp_config",
               ],
           },
       },
   ]

   MIDDLEWARE = [
       # ...
       "django.contrib.auth.middleware.AuthenticationMiddleware",
       "mvp.middleware.PreferencesMiddleware",
       "django.contrib.sites.middleware.CurrentSiteMiddleware",
       "django_tomselect.middleware.TomSelectMiddleware",
   ]
   ```

   django-mvp keeps each person's timezone and language on the user model. Add
   `mvp.models.PreferencesMixin` to your user model and run `makemigrations`, or the project
   fails its system check. `PreferencesMiddleware` goes directly below `AuthenticationMiddleware`.

   The `ui` extra also installs citeproc-py, which draws the citations, and django-object-preferences,
   which remembers a signed-in reader's citation style. Both `object_preferences` and the preferences
   field above are already part of these steps, so citing needs no further setup. The "Citations" group sits on the preferences page where
   your `INSTALLED_APPS` order puts it, since groups are listed in the order apps register them.

   Without the crispy-forms pack, the first form page raises an error. Without `EASY_ICONS` or
   `FLEX_MENUS`, every page does.

4. Mount the URLs, and give the shell's Home item somewhere to go:

   ```python
   # urls.py
   from django.urls import include, path
   from django.views.generic import RedirectView

   urlpatterns = [
       # ...
       path("catalogue/", include("literature.ui.urls")),
       path("", RedirectView.as_view(pattern_name="literature:item-list"), name="home"),
   ]
   ```

   The routes are namespaced `literature`, so a template reverses them as
   `{% url 'literature:item-list' %}`. The shell links to a view named `home` on every page, so a
   project without one gets a warning on each render.

   The add and edit pages need JavaScript, and post with Django's CSRF protection, so
   `django.middleware.csrf.CsrfViewMiddleware` stays in `MIDDLEWARE`. Everything else, the
   reference page included, reads without it.

   To give the catalogue its own sidebar menu (Publications, Add a reference, Import references),
   mount it as a django-mvp app instead of including its URLs:

   ```python
   from mvp.mounted import mount
   from literature.ui.mounted import LiteratureApp

   literature = LiteratureApp()
   urlpatterns = [
       # ...
       mount("catalogue/", literature),
   ]
   ```

   and add its entry to your own menu with `AppMenu.append(literature.menu_item())`, from
   `mvp.menus`.

5. Build your stylesheet. django-mvp-tables 0.3.1 and later put the catalogue table's styles into
   your project's own stylesheet rather than shipping a file of their own, so a page that loads only
   django-mvp's prebuilt stylesheet draws the table unstyled. Follow django-mvp's styling guide
   ("Tier 2: build your own stylesheet"): an entry stylesheet that imports `./_apps.css`,
   `python manage.py mvp_tailwind build`, and a `base.html` whose `styles` block links the file it
   builds. The catalogue names its own Tailwind stylesheet, so the build picks up every class it
   writes with nothing listed by hand. The demo project shows the whole setup.

Open `/catalogue/`. The catalogue list, the reference pages and the contributor pages are live, with
no view or template left for you to write.

The citation and export routes are open like the reference page. A project that restricts the
reference page restricts `literature:item-citation` and `literature:item-export` with its own URL rules.

## Set the contact address for lookups

Finding a reference by its identifier asks outside services for the record. Set the address they can
reach whoever runs the site at, an email address or a web address:

```python
# settings.py
LITERATURE = {"LOOKUP_CONTACT": "library@example.org"}
```

Without it Django's checks warn with `literature_ui.W001`. The limit on how often an editor may look
up, and what a wrong value does, are on the [settings page](../reference/settings.md).

The site's server must be able to reach `doi.org`, `openlibrary.org` and `eutils.ncbi.nlm.nih.gov`,
and the pages an editor names by web address. A server that cannot reach them finds nothing.

## The page shell

The web interface's pages extend a template named `base.html`. django-mvp ships a default, so a
project with none still gets a working shell. A `base.html` in your own template directory is found
first and takes over. Extend `mvp/base.html` from it and override only the `styles` block, so the
rest of django-mvp's shell stays as it is.

## Try the demo project

The repository carries a runnable demo of everything above. From a fresh clone:

```bash
uv sync --extra ui
npm install
uv run python manage.py mvp_tailwind build
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py runserver
```

`seed_demo` loads a small catalogue of real references, and the site is served at
`http://127.0.0.1:8000/catalogue/`. Browsing needs no account. To add, edit, remove or import
references, sign in at `http://127.0.0.1:8000/account/login/` as `editor.user` with the password
`password`. `regular.user` (no permissions), `staff.user` and `super.user` share that password. `demo/seed/import-sample.bib` is there to import, and `demo/seed/batch-import-sample.bib` holds a longer file with entries the demo catalogue already has.

`seed_demo` clears the catalogue before loading, so running it again returns the demo to the same
state. The demo is not a production configuration: `DEBUG` is on and its secret key is committed.

## Licence of the citation styles

The seven citation style files in `literature/ui/static/literature/styles/` come unchanged from the
[Citation Style Language](https://github.com/citation-style-language/styles) project and are licensed
under [Creative Commons Attribution-ShareAlike 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
The licence covers those files only; the rest of the package is MIT licensed.
