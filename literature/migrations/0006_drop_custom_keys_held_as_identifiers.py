from django.db import migrations

KNOWN_IDENTIFIER_TYPES = {"DOI", "ISBN", "ISSN", "PMID", "PMCID", "URL"}


def drop_custom_keys_held_as_identifiers(apps, schema_editor):
    """Remove a ``custom`` key whose value an identifier of that type already holds.

    Earlier imports stored a string under an unknown key of ``custom`` both as an
    identifier and in ``Item.custom``, so removing the identifier left the value to
    be exported again.
    """
    Item = apps.get_model("literature", "Item")
    ItemIdentifier = apps.get_model("literature", "ItemIdentifier")
    db = schema_editor.connection.alias

    held: dict[int, set[str]] = {}
    for item_id, id_type in ItemIdentifier.objects.using(db).values_list(
        "item_id", "type"
    ):
        if id_type not in KNOWN_IDENTIFIER_TYPES:
            held.setdefault(item_id, set()).add(id_type)

    for item in Item.objects.using(db).filter(pk__in=held).only("pk", "custom"):
        if not isinstance(item.custom, dict):
            continue
        kept = {
            key: value
            for key, value in item.custom.items()
            if not (key in held[item.pk] and isinstance(value, str))
        }
        if kept != item.custom:
            Item.objects.using(db).filter(pk=item.pk).update(custom=kept)


class Migration(migrations.Migration):
    dependencies = [
        ("literature", "0005_convert_itemdate_partial_dates"),
    ]

    operations = [
        migrations.RunPython(
            drop_custom_keys_held_as_identifiers, migrations.RunPython.noop
        ),
    ]
