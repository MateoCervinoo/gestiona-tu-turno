from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("organizations", "0002_tournamentscope_remove_grant_grant_valid_scope_and_more")]
    operations = [
        migrations.AddField("organization", "dev_alias", models.CharField(max_length=32, null=True, unique=True, editable=False)),
    ]
