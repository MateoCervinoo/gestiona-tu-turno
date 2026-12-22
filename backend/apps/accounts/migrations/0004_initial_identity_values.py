from django.db import migrations, models
from django.db.models.functions import Lower


def initialize(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    seen = set()
    for user in User.objects.order_by("pk").iterator():
        email = user.email.strip().lower()
        if email in seen:
            raise ValueError("Hay correos equivalentes. Resolver el conflicto antes de migrar.")
        seen.add(email)
        if user.email != email:
            User.objects.filter(pk=user.pk).update(email=email)
    catalog = apps.get_model("accounts", "CatalogValue")
    for kind, labels in [
        ("gender", ["Masculino", "Femenino"]),
        ("category", ["Octava", "Séptima", "Sexta", "Quinta", "Cuarta", "Tercera", "Segunda", "Primera"]),
    ]:
        for position, label in enumerate(labels, start=1):
            catalog.objects.create(kind=kind, label=label, position=position)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_catalogvalue_player")]
    operations = [
        migrations.RunPython(initialize, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(Lower("email"), name="account_email_ci_unique"),
        ),
    ]
