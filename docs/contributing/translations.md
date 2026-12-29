# Translations

Every label, help text and message in the package is marked for translation. The package ships an
English catalogue in `literature/locale/en/LC_MESSAGES/django.po` to translate from.

## Contribute a translation to the package

1. From the repository's `literature/` directory, run `django-admin makemessages -l <code>`,
   with `<code>` the language code, such as `de`.
2. Translate `literature/locale/<code>/LC_MESSAGES/django.po`.
3. Run `django-admin compilemessages`.
4. Open a pull request.

## Translate in one project only

Django reads the `locale/` directory of every installed app, so an installed package's own
catalogues are found without any setting. To change or add wording for one project, keep the
translation in that project:

1. Create a `locale/` directory in the project and add it to Django's
   [`LOCALE_PATHS`](https://docs.djangoproject.com/en/stable/ref/settings/#locale-paths):

   ```python
   # settings.py
   LOCALE_PATHS = [BASE_DIR / "locale"]
   ```

2. Copy the package's catalogue into it, as `locale/<code>/LC_MESSAGES/django.po`.
3. Edit the copy, then run `django-admin compilemessages`.

`LOCALE_PATHS` takes precedence over an app's own catalogue, so the project's wording wins. Never
point it at the installed package: the next install overwrites what is written there.
