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
            call_command("seed_dev_data", payments=True)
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


def test_local_payment_scenarios_and_roles(dev):
    from apps.registrations.models import Entry, Refund, Transfer
    from apps.registrations.payments import balances
    call_command("seed_dev_data", payments=True)
    counts = [model.objects.count() for model in (Entry, Transfer, Refund)]
    call_command("seed_dev_data", payments=True)
    assert counts == [13, 8, 2]
    assert counts == [model.objects.count() for model in (Entry, Transfer, Refund)]
    for alias, expected in (("admin",13),("jugador-1",12),("jugador-3",1),("organizador-1",7),("organizador-2",6)):
        dev.force_login(User.objects.get(dev_alias=alias))
        response = dev.get("/api/v1/payments")
        assert response.status_code == 200
        assert len(response.json()["entries"]) == expected
    dev.force_login(User.objects.get(dev_alias="fiscal-1"))
    assert dev.get("/api/v1/payments").status_code == 403
    late = Transfer.objects.get(late=True)
    path = f"/api/v1/payments/{late.entry_id}/transfers/{late.pk}"
    assert dev.get(path+"/proof").status_code == 403
    org = User.objects.get(dev_alias="organizador-1")
    dev.force_login(org)
    assert dev.post(path+"/review",{"action":"approve"},format="json").status_code == 400
    assert dev.post(path+"/review",{"action":"approve","reason":"Transferencia recibida tarde"},format="json").status_code == 204
    assert Entry.objects.get(pk=late.entry_id).state == "RESERVED"
    assert balances(late.entry)["validated"] == 100
    assert dev.post(f"/api/v1/payments/{late.entry_id}/confirm").status_code == 400
    exceeded = Entry.objects.get(publication__tournament__name__endswith="· excedente")
    assert balances(exceeded)["excess"] == 20
    assert dev.get(f"/api/v1/payments/{exceeded.pk}/transfers/{exceeded.transfers.get().pk}/proof").status_code == 404


def test_payment_bank_assisted_upload_and_pending_expiration(dev):
    from datetime import timedelta
    from uuid import uuid4

    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.registrations.models import BankChange, Entry, Notice, Transfer
    call_command("seed_dev_data", payments=True)
    entry = Entry.objects.get(publication__tournament__name__endswith="· pendiente",state="RESERVED")
    waiting = Entry.objects.get(publication=entry.publication,state="WAITLISTED")
    url = f"/api/v1/payments/{entry.pk}/transfers"
    owner = User.objects.get(dev_alias="organizador-1")
    dev.force_login(owner)
    bank = "/api/v1/payments/bank"
    assert dev.put(bank,{"holder":"Titular ficticio"},format="json").status_code==400
    assert dev.put(bank,{"holder":"Titular ficticio","alias":"ficticio.local"},format="json").status_code==200
    assert BankChange.objects.filter(actor=owner).count()==1
    payer = User.objects.get(dev_alias="jugador-2")
    def upload(raw,mime,reason):
        return dev.post(url,{"amount":"50","reference":"PRUEBA-ASISTIDA","key":str(uuid4()),"payer_id":payer.pk,"submission_reason":reason,"proof":SimpleUploadedFile("archivo",raw,content_type=mime)})
    assert upload(b"texto","image/png","Asistencia").status_code==400
    assert upload(b"%PDF-"+b"0"*(5*1024*1024),"application/pdf","Asistencia").status_code==400
    assert upload(b"%PDF-1.4\n%%EOF","application/pdf","").status_code==400
    result = upload(b"%PDF-1.4\n%%EOF","application/pdf","Pedido del integrante")
    assert result.status_code==200
    movement = Transfer.objects.get(pk=result.json()["id"])
    assert movement.payer == payer and movement.submitted_by == owner and not movement.late
    entry.reserved_until=timezone.now()-timedelta(seconds=1)
    entry.save(update_fields=["reserved_until"])
    call_command("expire_payment_reservations")
    waiting.refresh_from_db()
    entry.refresh_from_db()
    assert entry.state=="RESERVED" and waiting.state=="WAITLISTED"
    assert Notice.objects.filter(participant__entry=entry,event="PAYMENT_EXPIRED").count()==2
    movement.refresh_from_db()
    assert movement.status=="PENDING"
    dev.force_login(payer)
    assert dev.get(bank).status_code==403
    assert dev.get(f"{url}/{movement.pk}/proof").status_code==200
