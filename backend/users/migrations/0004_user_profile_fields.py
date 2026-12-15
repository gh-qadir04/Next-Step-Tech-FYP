from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("users", "0003_user_email_notifications")]
    operations = [
        migrations.AddField(model_name="user", name="avatar",
                            field=models.FileField(blank=True, null=True,
                                                   upload_to="avatars/")),
        migrations.AddField(model_name="user", name="company",
                            field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="user", name="address",
                            field=models.CharField(blank=True, max_length=255)),
        migrations.AddField(model_name="user", name="bio",
                            field=models.TextField(blank=True)),
    ]
