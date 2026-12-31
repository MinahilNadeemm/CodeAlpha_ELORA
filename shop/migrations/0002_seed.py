import json
from pathlib import Path
from django.db import migrations


def seed(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    for row in json.loads((Path(__file__).parent.parent / "products.json").read_text(encoding="utf-8")):
        Product.objects.get_or_create(slug=row["slug"], defaults=row)


class Migration(migrations.Migration):
    dependencies = [("shop", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
