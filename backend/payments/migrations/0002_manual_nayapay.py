from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("payments", "0001_initial"),
                    migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AlterField(model_name="payment", name="status",
            field=models.CharField(choices=[("pending", "Pending"), ("pending_verification", "Pending verification"), ("completed", "Completed"), ("rejected", "Rejected"), ("failed", "Failed"), ("refunded", "Refunded")], default="pending", max_length=25)),
        migrations.AlterField(model_name="payment", name="method",
            field=models.CharField(choices=[("demo_card", "Demo Card"), ("demo", "Demo"), ("nayapay_manual", "NayaPay (manual)")], default="demo_card", max_length=20)),
        migrations.AddField(model_name="payment", name="transaction_id",
            field=models.CharField(blank=True, max_length=80, null=True, unique=True)),
        migrations.AddField(model_name="payment", name="proof",
            field=models.FileField(blank=True, null=True, upload_to="payment_proofs/")),
        migrations.AddField(model_name="payment", name="verified_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="verified_payments", to=settings.AUTH_USER_MODEL)),
        migrations.AddField(model_name="payment", name="verified_at",
            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="payment", name="admin_note",
            field=models.TextField(blank=True)),
    ]
