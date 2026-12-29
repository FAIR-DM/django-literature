"""Tests for ``literature/migrations/0006_drop_custom_keys_held_as_identifiers.py``."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("literature", "0005_convert_itemdate_partial_dates")]
AFTER = [("literature", "0006_drop_custom_keys_held_as_identifiers")]


@pytest.mark.django_db(transaction=True)
class TestDropCustomKeysHeldAsIdentifiers:
    def test_drops_only_the_keys_an_identifier_of_that_type_holds(self):
        executor = MigrationExecutor(connection)
        executor.migrate(BEFORE)
        old = executor.loader.project_state(BEFORE).apps
        Item = old.get_model("literature", "Item")
        ItemIdentifier = old.get_model("literature", "ItemIdentifier")

        both = Item.objects.create(
            citation_key="both",
            type="book",
            custom={"arXiv": "1234.5678", "note": "keep", "tags": {"a": 1}},
        )
        ItemIdentifier.objects.create(item=both, type="arXiv", value="1234.5678")
        Item.objects.create(
            citation_key="only-custom", type="book", custom={"arXiv": "9999.0000"}
        )
        flat_bibtex = Item.objects.create(
            citation_key="flat", type="book", custom={"doi": "see the site"}
        )
        ItemIdentifier.objects.create(
            item=flat_bibtex, type="doi", value="see the site"
        )
        known = Item.objects.create(
            citation_key="known", type="book", custom={"DOI": "10.1000/x"}
        )
        ItemIdentifier.objects.create(item=known, type="DOI", value="10.1000/x")
        Item.objects.create(
            citation_key="other", type="book", custom={"arXiv": "1111.2222"}
        )
        ItemIdentifier.objects.create(item=both, type="hdl", value="2000/1")

        executor = MigrationExecutor(connection)
        executor.migrate(AFTER)
        new = executor.loader.project_state(AFTER).apps
        custom = dict(
            new.get_model("literature", "Item").objects.values_list(
                "citation_key", "custom"
            )
        )

        assert custom == {
            "both": {"note": "keep", "tags": {"a": 1}},
            "only-custom": {"arXiv": "9999.0000"},
            "flat": {},
            "known": {"DOI": "10.1000/x"},
            "other": {"arXiv": "1111.2222"},
        }
