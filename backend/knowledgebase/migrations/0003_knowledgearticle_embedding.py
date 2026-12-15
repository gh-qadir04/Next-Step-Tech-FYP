from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('knowledgebase', '0002_knowledgearticle_updated_at')]
    operations = [migrations.AddField(model_name='knowledgearticle', name='embedding',
                                      field=models.JSONField(blank=True, help_text='Vector from Ollama embed model (v4)', null=True))]
