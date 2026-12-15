from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[("ai_assistant","0003_aichathistory_mode")]
    operations=[migrations.AlterField(model_name="aichathistory",name="source",field=models.CharField(choices=[("ollama-phi3","Phi-3 via Ollama (knowledge base)"),("ollama-phi3-general","Phi-3 general knowledge"),("fallback-kb","Knowledge-base fallback"),("cloud-ai","Cloud AI (knowledge base)"),("cloud-ai-general","Cloud AI general knowledge"),("fallback-offline","AI offline, no KB match")],default="fallback-kb",max_length=30))]
