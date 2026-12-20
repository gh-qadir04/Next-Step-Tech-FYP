from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[("network","0001_initial")]
    operations=[
        migrations.AlterField(model_name="post",name="text",field=models.TextField(blank=True)),
        migrations.AddField(model_name="post",name="media_type",field=models.CharField(blank=True,max_length=20)),
        migrations.AddField(model_name="post",name="media_data",field=models.TextField(blank=True)),
    ]
