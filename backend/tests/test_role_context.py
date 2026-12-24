import secrets

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APIRequestFactory

from apps.accounts.dev_accounts import DevAccounts
from apps.accounts.models import Player, User
from apps.organizations.models import Grant, Organization

pytestmark = pytest.mark.django_db


@pytest.fixture
def dev(settings, monkeypatch):
    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "config.settings.local")
    settings.ENABLE_DEV_TOOLS = True
    settings.DEV_ACCOUNT_PASSWORD = secrets.token_urlsafe(32)
    settings.ALLOWED_HOSTS = ["localhost"]
    return APIClient(HTTP_HOST="localhost", REMOTE_ADDR="127.0.0.25")


def test_seed_and_context(dev):
    call_command("seed_dev_data")
    counts = [model.objects.count() for model in (User, Organization, Grant, Player)]
    call_command("seed_dev_data")
    assert counts == [10, 2, 12, 5]
    assert counts == [model.objects.count() for model in (User, Organization, Grant, Player)]
    user = User.objects.get(dev_alias="multirrol")
    path = "/api/v1/accounts/session"
    dev.force_login(user)
    choices = dev.get(path).json()["choices"]
    assert [c["role"] for c in choices] == ["organizer", "organizer", "player"]
    assert dev.patch(path, {"role": "admin"}, format="json").status_code == 403
    first, second, player = choices
    other_session = APIClient(HTTP_HOST="localhost", REMOTE_ADDR="127.0.0.26")
    other_session.force_login(user)
    assert other_session.get(path).json()["active"] == first
    assert dev.patch(path, second, format="json").json()["active"] == second
    assert other_session.get(path).json()["active"] == first
    assert [o["id"] for o in dev.get("/api/v1/organizations").json()] == [second["organization"]]
    assert dev.patch(f"/api/v1/organizations/{first['organization']}", {"name": "otro"}).status_code == 404
    dev.logout()
    dev.force_login(user)
    assert dev.get(path).json()["active"] == second
    Grant.objects.filter(user=user, kind="membership", organization_id=second["organization"]).update(revoked_at=timezone.now())
    assert dev.get(path).json()["active"] is None
    assert dev.patch(path, second, format="json").status_code == 403
    assert dev.patch(path, player, format="json").status_code == 200
    assert dev.get("/api/v1/organizations").json() == []


@pytest.mark.parametrize("module,flag", [("config.settings.prod", True), ("config.settings.local", False)])
def test_local_only(dev, module, flag, monkeypatch):
    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", module)
    with override_settings(SETTINGS_MODULE=module, ENABLE_DEV_TOOLS=flag):
        with pytest.raises(CommandError):
            call_command("seed_dev_data")
        request = APIRequestFactory().post("/", {"alias": "admin"}, HTTP_HOST="localhost")
        assert DevAccounts.as_view()(request).status_code == 404
        assert not User.objects.exists()


def test_collision_rolls_back_and_quick_login_denies_unmarked(dev, settings):
    User.objects.create_user("fiscal-1@dev.example.invalid", settings.DEV_ACCOUNT_PASSWORD)
    with pytest.raises(CommandError):
        call_command("seed_dev_data")
    assert User.objects.count() == 1 and not Organization.objects.exists()
    user = User.objects.get()
    user.verified_at = timezone.now()
    user.save()
    request = APIRequestFactory().post("/", {"alias": "fiscal-1"}, HTTP_HOST="localhost")
    assert DevAccounts.as_view()(request).status_code == 403


def test_local_route_requires_csrf(dev):
    from unittest.mock import patch

    from django.test import Client, override_settings
    from django.urls import path

    with patch(f"{__name__}.urlpatterns", [
        path("dev", DevAccounts.as_view()),
    ], create=True), override_settings(ROOT_URLCONF=__name__):
        client = Client(enforce_csrf_checks=True, HTTP_HOST="localhost")
        assert client.post("/dev", {"alias": "admin"}).status_code == 403
