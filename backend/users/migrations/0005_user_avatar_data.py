from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("users", "0004_user_profile_fields")]
    operations = [
        migrations.AddField(model_name="user", name="avatar_data",
                            field=models.TextField(blank=True)),
    ]
