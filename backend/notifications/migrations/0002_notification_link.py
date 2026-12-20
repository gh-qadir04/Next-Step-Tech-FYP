from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[("notifications","0001_initial")]
    operations=[
        migrations.AddField(model_name="notification",name="link",field=models.CharField(blank=True,max_length=300)),
        migrations.AlterField(model_name="notification",name="type",field=models.CharField(choices=[("ticket","Ticket"),("appointment","Appointment"),("payment","Payment"),("general","General"),("network","Network"),("job","Job"),("chat","Chat")],default="general",max_length=20)),
    ]
