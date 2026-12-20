from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("chat","0003_chatmessage_read_by"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.AddField(model_name="chatroom",name="peer",field=models.ForeignKey(blank=True,help_text="Second participant for member-to-member direct chat (v32); null = support room",null=True,on_delete=django.db.models.deletion.CASCADE,related_name="direct_chat_rooms",to=settings.AUTH_USER_MODEL))]
