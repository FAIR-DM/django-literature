"""Tests proving django-mvp only ever arrives through the opt-in ``ui`` extra."""

import shutil
import subprocess
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest

PYPROJECT_PATH = Path(__file__).resolve().parents[2] / "pyproject.toml"


def load_pyproject():
    return tomllib.loads(PYPROJECT_PATH.read_text())


def names_django_mvp(requirement):
    """Return whether a PEP 508 requirement string names django-mvp."""
    return (
        requirement.split(";")[0].split("(")[0].strip().split()[0].lower()
        == "django-mvp"
    )


class TestDjangoMVPIsOptOnly:
    def test_django_mvp_is_declared_in_the_ui_extra(self):
        pyproject = load_pyproject()
        ui_extra = pyproject["project"]["optional-dependencies"]["ui"]
        assert any(names_django_mvp(requirement) for requirement in ui_extra)

    def test_django_mvp_is_absent_from_the_hard_dependency_list(self):
        pyproject = load_pyproject()
        dependencies = pyproject["project"]["dependencies"]
        assert not any(names_django_mvp(requirement) for requirement in dependencies)

    def test_django_mvp_is_absent_from_every_other_optional_dependency_list(self):
        pyproject = load_pyproject()
        extras = pyproject["project"]["optional-dependencies"]
        for extra_name, requirements in extras.items():
            if extra_name == "ui":
                continue
            assert not any(
                names_django_mvp(requirement) for requirement in requirements
            )

    def test_django_mvp_is_absent_from_every_dependency_group(self):
        pyproject = load_pyproject()
        groups = pyproject.get("dependency-groups", {})
        for group_name, requirements in groups.items():
            for requirement in requirements:
                if not isinstance(requirement, str):
                    continue
                assert not names_django_mvp(requirement), (
                    f"django-mvp found in dependency group '{group_name}'"
                )


class TestOnlyLiteratureIsPackaged:
    def test_the_packages_declaration_includes_only_literature(self):
        pyproject = load_pyproject()
        wheel = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]
        assert wheel["packages"] == ["literature"]

    @pytest.mark.slow
    def test_the_source_distribution_holds_the_package_and_leaves_the_demo_out(
        self, tmp_path
    ):
        subprocess.run(  # noqa: S603
            [shutil.which("uv"), "build", "--sdist", "--out-dir", str(tmp_path)],
            cwd=PYPROJECT_PATH.parent,
            check=True,
            capture_output=True,
        )
        (sdist,) = tmp_path.glob("*.tar.gz")
        with tarfile.open(sdist) as archive:
            # Each name starts with the archive's own directory.
            names = [
                name.split("/", 1)[1] for name in archive.getnames() if "/" in name
            ]

        assert any(name.startswith("literature/") for name in names)
        assert not any(name.startswith("demo/") for name in names)


STYLES_DIRECTORY = "literature/ui/static/literature/styles/"
STYLE_FILES = [
    "apa.csl",
    "chicago-author-date.csl",
    "harvard-cite-them-right.csl",
    "ieee.csl",
    "modern-language-association.csl",
    "nature.csl",
    "vancouver.csl",
]
STOP_WORD_FILES = ["stop-words.json", "stop-words-LICENSE.txt"]


class TestCitationStylesArePackaged:
    def test_the_wheel_holds_the_style_files_the_stop_words_and_their_readme(
        self, tmp_path
    ):
        subprocess.run(  # noqa: S603
            [shutil.which("uv"), "build", "--wheel", "--out-dir", str(tmp_path)],
            cwd=PYPROJECT_PATH.parent,
            check=True,
            capture_output=True,
        )
        (wheel,) = tmp_path.glob("*.whl")
        with zipfile.ZipFile(wheel) as archive:
            names = set(archive.namelist())
        expected = {
            STYLES_DIRECTORY + name
            for name in [*STYLE_FILES, *STOP_WORD_FILES, "README.md"]
        }
        assert expected <= names

    def test_deptry_maps_the_two_packages_to_their_module_names(self):
        mapping = load_pyproject()["tool"]["deptry"]["package_module_name_map"]
        assert mapping["citeproc-py"] == "citeproc"
        assert mapping["django-object-preferences"] == "object_preferences"
