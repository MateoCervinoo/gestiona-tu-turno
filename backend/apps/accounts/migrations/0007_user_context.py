from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0006_catalog_revision")]
    operations = [
        migrations.AddField("user", "dev_alias", models.CharField(max_length=32, null=True, unique=True, editable=False)),
        migrations.AddField("user", "last_context", models.JSONField(default=dict, blank=True, editable=False)),
    ]
