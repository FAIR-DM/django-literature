"""Fixtures for the lookup tests: recorded answers from the registries."""

import json
from pathlib import Path

import pytest

LOOKUP_DATA = Path(__file__).resolve().parents[2] / "data" / "lookup"


@pytest.fixture
def recorded():
    """Return a function that loads ``tests/data/lookup/<name>.json``.

    Each call returns a fresh copy, so a test may change what it loads.
    """

    def load(name):
        return json.loads((LOOKUP_DATA / f"{name}.json").read_text())

    return load
