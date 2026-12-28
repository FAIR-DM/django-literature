"""Tests that every public class and function in the core modules has a docstring."""

from __future__ import annotations

import importlib
import inspect
import re
from pathlib import Path

import pytest

import literature

API_PAGES = Path(__file__).resolve().parent.parent / "docs" / "reference" / "api"

# The modules a reader imports from. Every one needs an `automodule` section under
# docs/reference/api/.
PUBLIC_MODULES = [
    "literature.choices",
    "literature.converters",
    "literature.duplicates",
    "literature.importers",
    "literature.models",
    "literature.utils",
    "literature.validators",
    "literature.ui.citations",
    "literature.ui.dates",
    "literature.ui.editor",
    "literature.ui.exports",
    "literature.ui.filters",
    "literature.ui.forms",
    "literature.ui.importing",
    "literature.ui.kinds",
    "literature.ui.links",
    "literature.ui.mounted",
    "literature.ui.picker",
    "literature.ui.preferences",
    "literature.ui.reference_page",
    "literature.ui.scopes",
    "literature.ui.staging",
    "literature.ui.tables",
    "literature.ui.views",
]

# Modules left out of PUBLIC_MODULES on purpose, each with its reason.
INTERNAL_MODULES = [
    "literature.ui.apps",  # AppConfig, configured by adding the app to INSTALLED_APPS
    "literature.ui.catalogue",  # a setting's reader, documented with the setting
    "literature.ui.checks",  # system checks, run by Django
    # grouping behind the reference page; named in prose in ui.md
    "literature.ui.contributors",
    # the write form's field mapping, not a public interface
    "literature.ui.fieldgroups",
    "literature.ui.lookup",  # the registry lookup, configured through settings
    # states in its own docstring that it is not a public interface
    "literature.ui.refill",
    "literature.ui.templatetags",  # used from templates, documented as template tags
    "literature.ui.urls",  # the URLconf the host includes
    "literature.ui.venues",  # the journal and publisher pages, documented under scopes
]

AUTOMODULE_RE = re.compile(
    r"^\s*\.\.\s+automodule::\s+(?P<module>[\w.]+)", re.MULTILINE
)


def documented_modules():
    """Return the modules named by an `automodule` directive on any API page."""
    return {
        match.group("module")
        for page in API_PAGES.glob("*.md")
        for match in AUTOMODULE_RE.finditer(page.read_text(encoding="utf-8"))
    }


def _public_classes_and_functions(module):
    """Yield (qualified_name, obj) for public classes and functions in *module*."""
    mod_name = module.__name__
    for name, obj in inspect.getmembers(module):
        if name.startswith("_"):
            continue
        if inspect.isclass(obj) or inspect.isfunction(obj):
            # Only include objects actually defined in this module
            defined_in = getattr(obj, "__module__", None)
            if defined_in and not defined_in.startswith(mod_name.split(".")[0]):
                continue
            yield f"{mod_name}.{name}", obj


def _public_methods(cls, module_prefix):
    """Yield (qualified_name, method) for public methods defined on *cls*."""
    for name, obj in inspect.getmembers(cls, predicate=inspect.isfunction):
        if name.startswith("_"):
            continue
        defined_in = getattr(obj, "__module__", None)
        if defined_in and not defined_in.startswith(module_prefix):
            continue
        yield f"{cls.__module__}.{cls.__name__}.{name}", obj


def _gather_symbols():
    """Return list of (label, obj) for all public symbols in literature.*."""
    from literature import (
        choices,
        converters,
        duplicates,
        importers,
        models,
        utils,
        validators,
    )
    from literature.ui import (
        citations,
        dates,
        editor,
        exports,
        filters,
        forms,
        importing,
        kinds,
        links,
        mounted,
        picker,
        preferences,
        reference_page,
        scopes,
        staging,
        tables,
        views,
    )

    symbols = []
    modules = (
        models,
        converters,
        choices,
        utils,
        importers,
        duplicates,
        validators,
        citations,
        dates,
        editor,
        exports,
        filters,
        forms,
        importing,
        kinds,
        links,
        mounted,
        picker,
        preferences,
        reference_page,
        scopes,
        staging,
        tables,
        views,
    )
    for mod in modules:
        prefix = "literature"
        for label, obj in _public_classes_and_functions(mod):
            symbols.append((label, obj))
            if inspect.isclass(obj):
                for method_label, method in _public_methods(obj, prefix):
                    symbols.append((method_label, method))
    return symbols


_ALL_SYMBOLS = _gather_symbols()


class TestDocstringCoverage:
    @pytest.mark.parametrize(
        "label,obj", _ALL_SYMBOLS, ids=[s[0] for s in _ALL_SYMBOLS]
    )
    def test_public_symbol_has_docstring(self, label, obj):
        assert obj.__doc__, f"{label} is missing a docstring"


class TestApiPages:
    def test_every_public_module_has_a_section(self):
        missing = sorted(set(PUBLIC_MODULES) - documented_modules())

        assert not missing, f"no automodule section for {missing}"

    def test_every_automodule_directive_names_a_public_module(self):
        unlisted = sorted(documented_modules() - set(PUBLIC_MODULES))

        assert not unlisted, f"documented but not in PUBLIC_MODULES: {unlisted}"

    def test_every_documented_module_imports(self):
        unimportable = []
        for name in sorted(documented_modules()):
            try:
                importlib.import_module(name)
            except ImportError:
                unimportable.append(name)

        assert not unimportable

    def test_every_module_under_literature_ui_is_public_or_declared_internal(self):
        found = {
            f"literature.ui.{path.stem if path.is_file() else path.name}"
            for path in (Path(literature.__file__).parent / "ui").iterdir()
            if (path.suffix == ".py" and path.stem != "__init__")
            or (path.is_dir() and (path / "__init__.py").exists())
        }

        undeclared = sorted(found - set(PUBLIC_MODULES) - set(INTERNAL_MODULES))

        assert not undeclared, f"declare these as public or internal: {undeclared}"
