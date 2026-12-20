from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("network","0002_post_media"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.AddField(model_name="post",name="location",field=models.CharField(blank=True,max_length=150)),
        migrations.AddField(model_name="post",name="shares_count",field=models.PositiveIntegerField(default=0)),
        migrations.CreateModel(name="PostSave",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("post",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="saves",to="network.post")),
            ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="saved_posts",to=settings.AUTH_USER_MODEL)),
        ],options={"unique_together":{("post","user")}}),
    ]
