from decimal import Decimal
from django.db import migrations

def set_one_rupee(apps, schema_editor):
    Service = apps.get_model("services", "Service")
    Service.objects.all().update(price=Decimal("1.00"))

class Migration(migrations.Migration):
    dependencies = [("services", "0002_proposal")]
    operations = [migrations.RunPython(set_one_rupee, migrations.RunPython.noop)]
