from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("ai_assistant", "0002_aichathistory_feedback")]
    operations = [
        migrations.AddField(model_name="aichathistory", name="mode",
                            field=models.CharField(choices=[("kb", "Knowledge base"),
                                ("general", "General knowledge")],
                                default="kb", max_length=10)),
        migrations.AlterField(model_name="aichathistory", name="source",
                              field=models.CharField(choices=[
                                  ("ollama-phi3", "Phi-3 via Ollama (knowledge base)"),
                                  ("ollama-phi3-general", "Phi-3 general knowledge"),
                                  ("fallback-kb", "Knowledge-base fallback"),
                                  ("fallback-offline", "AI offline, no KB match")],
                                  default="fallback-kb", max_length=30)),
    ]
