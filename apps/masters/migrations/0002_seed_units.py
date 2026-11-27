from decimal import Decimal

from django.db import migrations


def seed_standard_units(apps, schema_editor):
    Unit = apps.get_model("masters", "Unit")
    UnitConversion = apps.get_model("masters", "UnitConversion")

    units_data = [
        {"code": "KG", "name": "Kilogram", "symbol": "kg", "measurement_type": "weight", "decimal_precision": 4},
        {"code": "G", "name": "Gram", "symbol": "g", "measurement_type": "weight", "decimal_precision": 2},
        {"code": "L", "name": "Litre", "symbol": "L", "measurement_type": "volume", "decimal_precision": 4},
        {"code": "ML", "name": "Millilitre", "symbol": "ml", "measurement_type": "volume", "decimal_precision": 2},
        {"code": "PC", "name": "Piece", "symbol": "pcs", "measurement_type": "count", "decimal_precision": 0},
        {"code": "PKT", "name": "Packet", "symbol": "pkt", "measurement_type": "packaging", "decimal_precision": 0},
        {"code": "BOX", "name": "Box", "symbol": "box", "measurement_type": "packaging", "decimal_precision": 0},
        {"code": "CARTON", "name": "Carton", "symbol": "carton", "measurement_type": "packaging", "decimal_precision": 0},
    ]

    unit_objs = {}
    for u in units_data:
        obj, _ = Unit.objects.get_or_create(code=u["code"], defaults=u)
        unit_objs[u["code"]] = obj

    conversions = [
        ("KG", "G", Decimal("1000.00000000")),
        ("G", "KG", Decimal("0.00100000")),
        ("L", "ML", Decimal("1000.00000000")),
        ("ML", "L", Decimal("0.00100000")),
        ("CARTON", "PKT", Decimal("20.00000000")),
        ("PKT", "CARTON", Decimal("0.05000000")),
    ]

    for from_c, to_c, factor in conversions:
        if from_c in unit_objs and to_c in unit_objs:
            UnitConversion.objects.get_or_create(
                from_unit=unit_objs[from_c],
                to_unit=unit_objs[to_c],
                defaults={"conversion_factor": factor, "is_active": True},
            )


def rollback_standard_units(apps, schema_editor):
    Unit = apps.get_model("masters", "Unit")
    Unit.objects.filter(code__in=["KG", "G", "L", "ML", "PC", "PKT", "BOX", "CARTON"]).delete()


class Migration(migrations.Migration):
    dependencies = [  # noqa: RUF012
        ("masters", "0001_initial"),
    ]

    operations = [  # noqa: RUF012
        migrations.RunPython(seed_standard_units, rollback_standard_units),
    ]
