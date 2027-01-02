"""Shared fixtures for the opt-in front end's tests."""

import fcntl
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from playwright.sync_api import expect

from literature.choices import DateType, NameRole
from literature.models import Item
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def tests_data():
    """Return the directory of the sample files the tests read."""
    return DATA_DIR


@pytest.fixture
def stage_import(client):
    """Return a function that submits a file to the import form and returns the response.

    With no ``content`` the upload is ``tests/data/<filename>``. Extra keyword arguments
    are posted as further form fields, e.g. ``skip_preview="on"``.
    """

    def stage(filename="publication.bib", format_name="bibtex", content=None, **fields):
        if content is None:
            content = (DATA_DIR / filename).read_bytes()
        elif isinstance(content, str):
            content = content.encode()
        upload = SimpleUploadedFile(filename, content)
        return client.post(
            reverse("literature:item-import"),
            {"format": format_name, "file": upload, **fields},
        )

    return stage


@pytest.fixture
def preview_import(client, stage_import):
    """Return a function that stages a file as ``stage_import`` does and returns its preview."""

    def preview(*args, **kwargs):
        stage_import(*args, **kwargs)
        return client.get(reverse("literature:item-import-preview"))

    return preview


@pytest.fixture
def add_items(db):
    """Return a function that adds ``count`` items, each credited and dated.

    Every item gets one name and an issued date. Pass ``name`` to credit the same name as
    author on all of them, ``year`` to choose the issued year, and any other keyword
    argument to set it on each item.
    """

    def add(count, *, name=None, year="2021", **fields):
        credit = {} if name is None else {"name": name, "role": NameRole.AUTHOR}
        for _ in range(count):
            item = ItemFactory(**fields)
            ItemNameFactory(item=item, **credit)
            ItemDateFactory(item=item, date_type=DateType.ISSUED, begin=year)

    return add


@pytest.fixture
def credit(db):
    """Return a function that credits ``count`` new names on an item in a role.

    The names are returned in the order they were credited.
    """

    def credit_names(item, role, count):
        return [
            ItemNameFactory(
                item=item, role=role, name=NameFactory(family=f"Family{n:02}")
            ).name
            for n in range(count)
        ]

    return credit_names


@pytest.fixture
def populated_item(db):
    item = ItemFactory()
    ItemNameFactory(item=item)
    ItemDateFactory(item=item)
    ItemIdentifierFactory(item=item)
    return item


#: The four fields that are on ``Item`` but never in a field group, shared by
#: ``test_fieldgroups.py`` (which checks the field-group partition against it) and
#: ``test_editor.py`` (which checks the editor's columns against it).
#: ``categories`` and ``custom`` are excluded because the form never carries
#: them; ``created`` and ``modified`` because they are auto-managed
#: timestamps, not CSL variables.
EXCLUDED_FROM_FORM = frozenset({"categories", "custom", "created", "modified"})


def scalar_field_names():
    """Every concrete, non-pk field ``Item`` declares, by name.

    Walks the model itself, so a field added to ``Item`` is picked up here
    without anyone listing it.
    """
    return {
        field.name
        for field in Item._meta.get_fields()
        if hasattr(field, "attname") and not field.primary_key
    }


# Playwright's sync API runs an event loop in the test's thread, and Django refuses the
# ORM there unless told otherwise. Set before the test database is made, so at import.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")


@pytest.fixture
def patient_browser(page):
    """Give every wait in a browser test room for a machine under load.

    Playwright waits 5 seconds for an expected state and 30 for an action. In a
    whole-suite run on several workers a page can take longer than that to draw a
    change the test made, so a test that passes alone failed in the parallel run.
    """
    expect.set_options(timeout=15_000)
    page.set_default_timeout(60_000)
    yield
    expect.set_options(timeout=5_000)


def in_browser(cls):
    """Mark a test class as needing a browser and a live server."""
    marks = (
        pytest.mark.e2e,
        pytest.mark.django_db(transaction=True),
        pytest.mark.usefixtures("chromium_installed"),
        pytest.mark.usefixtures("patient_browser"),
    )
    for mark in marks:
        cls = mark(cls)
    return cls


@pytest.fixture(scope="session")
def chromium_installed():
    """Install Chromium where the job has none: the browser tests never skip.

    Each parallel worker runs this once, and the system packages are installed with
    apt, which refuses a second run while one holds its lock. The workers take turns.
    """
    if os.environ.get("CI"):
        lock_path = Path(tempfile.gettempdir()) / "playwright-install.lock"
        with lock_path.open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "playwright",
                    "install",
                    "--with-deps",
                    "chromium",
                ],
                check=True,
            )


@pytest.fixture
def signed_in(page, live_server, client):
    """Return the browser page, signed in as the editor, with the outside world cut
    off."""
    session = client.cookies["sessionid"].value
    page.context.add_cookies(
        [{"name": "sessionid", "value": session, "url": live_server.url}]
    )
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(live_server.url)
            else route.abort()
        ),
    )
    return page


# The registry fixtures the lookup tests use, shared with the view tests.
from tests.test_ui.test_lookup.conftest import (  # noqa: E402, F401
    recorded,
    recorded_text,
    registry,
)
