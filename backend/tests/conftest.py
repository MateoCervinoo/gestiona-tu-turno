import pytest


@pytest.fixture
def schedule_seed(settings, monkeypatch):
    from secrets import token_urlsafe

    from django.core.management import call_command

    from apps.accounts.models import CatalogValue

    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "config.settings.local")
    settings.ENABLE_DEV_TOOLS = True
    settings.DEV_ACCOUNT_PASSWORD = token_urlsafe()
    for kind, labels in (
        ("gender", ["Femenino", "Masculino"]),
        ("category", ["C1", "C2", "C3", "C4"]),
    ):
        if CatalogValue.objects.filter(kind=kind, active=True).count() < len(labels):
            for i, label in enumerate(labels):
                CatalogValue.objects.get_or_create(
                    kind=kind, label=label, defaults={"position": 20 + i}
                )
    call_command("seed_dev_data", schedules=True)
