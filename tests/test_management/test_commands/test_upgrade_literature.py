import datetime
import io
import re

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management import CommandError, call_command
from django.db import connection, connections
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder

from literature.choices import DateType, IdentifierType, NameRole
from literature.management.commands.upgrade_literature import Command
from literature.models import Item
from tests.factories import CitationFactory, ItemFactory
from tests.fixtures.legacy_schema import (
    LEGACY_MIGRATIONS,
    LEGACY_TABLES,
)
from tests.host.models import Citation, ReadingListEntry

PAPER = {
    "id": "pollack1993",
    "type": "article-journal",
    "title": "Heat flow from the Earth's interior",
    "container-title": "Reviews of Geophysics",
    "author": [
        {"family": "Pollack", "given": "Henry N."},
        {"family": "Hurter", "given": "Suzanne J."},
    ],
    "issued": {"date-parts": [[1993, 8]]},
    "DOI": "10.1029/93RG01249",
}


def table_names(using=connection):
    return set(using.introspection.table_names())


def database_snapshot():
    """Every table's columns and rows, to compare before and after a command."""
    snapshot = {}
    with connection.cursor() as cursor:
        for table in sorted(connection.introspection.table_names(cursor)):
            columns = [
                column.name
                for column in connection.introspection.get_table_description(
                    cursor, table
                )
            ]
            cursor.execute(
                f"SELECT * FROM {connection.ops.quote_name(table)}"  # noqa: S608
            )
            snapshot[table] = (columns, sorted(map(repr, cursor.fetchall())))
    return snapshot


class TestUpgradeLiterature:
    def test_converts_each_reference_keeping_its_primary_key(self, legacy_item):
        deleted = legacy_item("deleted", type="book", title="Gone")
        legacy_item("first", type="book", title="First")
        old = legacy_item(**PAPER)
        deleted.delete()

        call_command("upgrade_literature")

        item = Item.objects.get(pk=old.pk)
        assert item.citation_key == "pollack1993"
        assert item.title == PAPER["title"]
        assert item.container_title == PAPER["container-title"]
        assert [
            (name.name.family, name.order)
            for name in item.item_names.filter(role=NameRole.AUTHOR).order_by("order")
        ] == [("Pollack", 0), ("Hurter", 1)]
        assert item.item_dates.get(date_type=DateType.ISSUED).begin.month == 8
        assert item.item_identifiers.get(type=IdentifierType.DOI).value == PAPER["DOI"]
        assert Item.objects.count() == 2

    def test_keeps_the_rows_citation_key_over_the_jsons(self, legacy_item):
        old = legacy_item("row-key", **{**PAPER, "citation-key": "json-key"})

        call_command("upgrade_literature")

        assert Item.objects.get(pk=old.pk).citation_key == "row-key"

    def test_keeps_the_rows_type_over_the_jsons(self, legacy_item):
        old = legacy_item("row-type", **{**PAPER, "type": "book"})
        legacy_item_model = old.__class__
        legacy_item_model.objects.filter(pk=old.pk).update(type="report")

        call_command("upgrade_literature")

        assert Item.objects.get(pk=old.pk).type == "report"

    def test_uses_the_rows_type_when_the_json_has_none(self, legacy_item):
        paper = {k: v for k, v in PAPER.items() if k != "type"}
        old = legacy_item("no-json-type", **paper)
        old.__class__.objects.filter(pk=old.pk).update(type="report")

        call_command("upgrade_literature")

        assert Item.objects.get(pk=old.pk).type == "report"

    def test_carries_tags_into_keywords(self, legacy_item, legacy_tag):
        old = legacy_item(**PAPER, keyword="heat flow, geothermics")
        old.keyword.add(legacy_tag("geothermics"), legacy_tag("crust"))

        call_command("upgrade_literature")

        assert Item.objects.get(pk=old.pk).keyword == "heat flow, geothermics, crust"

    def test_keeps_when_each_reference_was_created_and_modified(
        self, legacy_database, legacy_item
    ):
        LiteratureItem = legacy_database.get_model("literature", "LiteratureItem")
        created = datetime.datetime(2024, 3, 1, 9, 30, tzinfo=datetime.UTC)
        modified = datetime.datetime(2025, 6, 2, 14, 0, tzinfo=datetime.UTC)
        old = legacy_item(**PAPER)
        LiteratureItem.objects.filter(pk=old.pk).update(
            created=created, modified=modified
        )

        call_command("upgrade_literature")

        item = Item.objects.get(pk=old.pk)
        assert (item.created, item.modified) == (created, modified)

    def test_leaves_a_host_record_citing_the_same_reference(
        self, legacy_item, legacy_citation
    ):
        old = legacy_item(**PAPER)
        cited = legacy_citation(old.pk)

        call_command("upgrade_literature")

        assert Citation.objects.get(pk=cited.pk).reference.citation_key == "pollack1993"

    def test_points_a_host_foreign_key_at_the_current_table(self, legacy_item):
        legacy_item(**PAPER)

        call_command("upgrade_literature")

        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(
                cursor, Citation._meta.db_table
            )
        assert [
            constraint["foreign_key"]
            for constraint in constraints.values()
            if constraint["columns"] == ["reference_id"] and constraint["foreign_key"]
        ] == [("literature_item", "id")]

    def test_points_a_host_foreign_key_with_a_shortened_name_at_the_current_table(
        self, legacy_item
    ):
        legacy_item(**PAPER)

        call_command("upgrade_literature")

        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(
                cursor, ReadingListEntry._meta.db_table
            )
        assert [
            constraint["foreign_key"]
            for constraint in constraints.values()
            if constraint["columns"] == ["reference_id"] and constraint["foreign_key"]
        ] == [("literature_item", "id")]

    def test_lets_a_host_record_cite_a_reference_added_afterwards(self, legacy_item):
        old = legacy_item(**PAPER)

        call_command("upgrade_literature")
        added = ItemFactory(citation_key="added", type="book")
        CitationFactory(reference=added)

        assert added.pk > old.pk
        assert Citation.objects.get(reference=added).reference_id == added.pk

    def test_records_the_current_migrations_and_drops_the_old_tables(self, legacy_item):
        legacy_item(**PAPER)

        call_command("upgrade_literature")

        applied = MigrationRecorder(connection).applied_migrations()
        executor = MigrationExecutor(connection)
        leaves = executor.loader.graph.leaf_nodes("literature")
        assert executor.migration_plan(leaves) == []
        assert ("literature", LEGACY_MIGRATIONS[-1]) not in applied
        assert table_names().isdisjoint(LEGACY_TABLES)

    def test_changes_nothing_on_a_current_database(self, db):
        ItemFactory(citation_key="current", type="book")

        call_command("upgrade_literature")

        assert list(Item.objects.values_list("citation_key", flat=True)) == ["current"]

    @pytest.mark.parametrize("leftover", ["collection", "supplementary", "file"])
    def test_stops_before_discarding_what_has_no_place(
        self, legacy_item, legacy_collection, leftover
    ):
        old = legacy_item(**PAPER)
        if leftover == "collection":
            old.collections.add(legacy_collection("Reviews"))
        elif leftover == "supplementary":
            old.supplementary.create(file="supplementary/table.csv")
        else:
            old.file = "literature/paper.pdf"
            old.save()

        with pytest.raises(CommandError, match="pollack1993"):
            call_command("upgrade_literature")

        assert "literature_literatureitem" in table_names()
        assert ("literature", LEGACY_MIGRATIONS[-1]) in (
            MigrationRecorder(connection).applied_migrations()
        )

    def test_discards_what_has_no_place_when_told_to(
        self, legacy_item, legacy_collection
    ):
        old = legacy_item(**PAPER)
        old.collections.add(legacy_collection("Reviews"))
        old.supplementary.create(file="supplementary/table.csv")

        call_command("upgrade_literature", discard_unconverted=True)

        assert Item.objects.filter(pk=old.pk).exists()

    def test_changes_nothing_when_a_reference_cannot_be_converted(self, legacy_item):
        legacy_item(**PAPER)
        legacy_item("bad-issn", **{**PAPER, "ISSN": "0000-0001"})

        with pytest.raises(CommandError, match="bad-issn"):
            call_command("upgrade_literature")

        assert "literature_literatureitem" in table_names()
        assert "literature_item" not in table_names()

    def test_stops_before_changing_anything_at_an_old_join_column(
        self, legacy_item, legacy_shelf
    ):
        legacy_shelf(legacy_item(**PAPER).pk)
        before = database_snapshot()

        with pytest.raises(CommandError) as error:
            call_command("upgrade_literature")

        assert "host_shelf_references" in str(error.value)
        assert "literatureitem_id" in str(error.value)
        assert database_snapshot() == before

    def test_changes_nothing_when_a_host_row_links_to_a_missing_reference(
        self, legacy_item, legacy_citation
    ):
        legacy_item(**PAPER)
        with connection.constraint_checks_disabled():
            legacy_citation(reference_id=999)
        before = database_snapshot()

        with pytest.raises(CommandError, match="host_citation"):
            call_command("upgrade_literature")

        assert database_snapshot() == before

    def test_changes_nothing_when_a_link_fails_its_check_after_the_first_write(
        self, legacy_item, legacy_shelf, monkeypatch
    ):
        legacy_shelf(legacy_item(**PAPER).pk)
        monkeypatch.setattr(
            Command, "check_join_columns", lambda self, connection: None
        )
        before = database_snapshot()

        with pytest.raises(CommandError, match="host_shelf_references"):
            call_command("upgrade_literature")

        assert database_snapshot() == before

    def test_reports_a_reference_whose_json_is_malformed(self, legacy_item):
        legacy_item("odd-date", **{**PAPER, "issued": "1993"})

        with pytest.raises(CommandError, match="odd-date"):
            call_command("upgrade_literature")


class TestUpgradeReport:
    def test_reports_how_many_references_it_upgraded(self, legacy_item):
        legacy_item("a", type="book")
        legacy_item("b", type="book")
        legacy_item("c", type="book")
        out = io.StringIO()

        call_command("upgrade_literature", stdout=out)

        assert re.search(r"\b3\b", out.getvalue().splitlines()[0])

    def test_reports_each_host_field_it_pointed_at_the_current_table(self, legacy_item):
        legacy_item(**PAPER)
        out = io.StringIO()

        call_command("upgrade_literature", stdout=out)

        pointed = [
            line for line in out.getvalue().splitlines()[1:] if "reference" in line
        ]
        assert len(pointed) == 2
        assert any(Citation._meta.label in line for line in pointed)
        assert any(ReadingListEntry._meta.label in line for line in pointed)

    def test_reports_how_many_references_it_discarded_what_it_could_not_keep(
        self, legacy_item, legacy_collection
    ):
        legacy_item("plain", type="book")
        legacy_item("filed", type="book").collections.add(legacy_collection("Reviews"))
        legacy_item("also-filed", type="book").collections.add(
            legacy_collection("Others")
        )
        out = io.StringIO()

        call_command("upgrade_literature", discard_unconverted=True, stdout=out)

        lines = out.getvalue().splitlines()
        assert re.search(r"\b3\b", lines[0])
        assert re.search(r"\b2\b", lines[-1])

    def test_reports_nothing_discarded_when_nothing_was_lost(self, legacy_item):
        legacy_item(**PAPER)
        out = io.StringIO()

        call_command("upgrade_literature", discard_unconverted=True, stdout=out)

        lines_with_a_count = [
            line for line in out.getvalue().splitlines() if re.search(r"\d", line)
        ]
        assert len(lines_with_a_count) == 1


class TestDiscardingKeepsFilesInStorage:
    def test_a_file_attached_to_a_discarded_reference_is_still_in_storage(
        self, legacy_item
    ):
        stored = default_storage.save("literature/paper.pdf", ContentFile(b"%PDF"))
        old = legacy_item(**PAPER)
        old.file = stored
        old.save()
        supplementary = default_storage.save(
            "supplementary/table.csv", ContentFile(b"a")
        )
        old.supplementary.create(file=supplementary)

        call_command("upgrade_literature", discard_unconverted=True)

        assert Item.objects.filter(pk=old.pk).exists()
        assert default_storage.exists(stored)
        assert default_storage.exists(supplementary)


@pytest.mark.django_db(databases=["default", "secondary"], transaction=True)
class TestUpgradeDatabaseOption:
    def test_every_read_and_write_goes_to_the_named_database(
        self, legacy_secondary_database
    ):
        secondary = connections["secondary"]
        LiteratureItem = legacy_secondary_database.get_model(
            "literature", "LiteratureItem"
        )
        old = LiteratureItem.objects.using("secondary").create(
            citation_key="pollack1993",
            type="article-journal",
            title=PAPER["title"],
            item=PAPER,
        )
        before_default = database_snapshot()

        call_command("upgrade_literature", database="secondary")

        item = Item.objects.using("secondary").get(pk=old.pk)
        assert item.citation_key == "pollack1993"
        assert item.item_names.using("secondary").count() == 2
        assert table_names(secondary).isdisjoint(LEGACY_TABLES)
        assert not Item.objects.using("default").exists()
        assert database_snapshot() == before_default
