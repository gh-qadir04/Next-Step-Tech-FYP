from django.db import migrations, models

def rename_consultant(apps, schema_editor):
    Appointment = apps.get_model("appointments", "Appointment")
    Appointment.objects.filter(consultant="Mr. Muhammad Akmal").update(consultant="Ahmed Raza")

class Migration(migrations.Migration):
    dependencies = [("appointments", "0002_alter_appointment_unique_together_and_more")]
    operations = [
        migrations.AlterField(
            model_name="appointment", name="consultant",
            field=models.CharField(choices=[("Ahmed Raza", "Ahmed Raza"), ("Ayesha Khan", "Ayesha Khan"), ("Bilal Ahmed", "Bilal Ahmed"), ("Sara Malik", "Sara Malik")], max_length=100)),
        migrations.RunPython(rename_consultant, migrations.RunPython.noop),
    ]
