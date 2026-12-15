# v5: real payment only — manual NayaPay is the default/only new method.
# Historical demo_card/demo rows stay readable with a historical label.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("payments", "0002_manual_nayapay")]
    operations = [
        migrations.AlterField(
            model_name="payment",
            name="method",
            field=models.CharField(
                choices=[
                    ("demo_card", "Card (historical)"),
                    ("demo", "Card (historical)"),
                    ("nayapay_manual", "NayaPay (manual)"),
                ],
                default="nayapay_manual",
                max_length=20,
            ),
        ),
    ]
