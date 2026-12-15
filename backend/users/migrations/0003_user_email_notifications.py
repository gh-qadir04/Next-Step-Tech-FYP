from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('users', '0002_user_phone')]
    operations = [migrations.AddField(model_name='user', name='email_notifications',
                                      field=models.BooleanField(default=True))]
