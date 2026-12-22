from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections, connections
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AccountLink, CatalogValue, Player, User


def registration():
    return {
        "email": "PLAYER@example.invalid", "first_name": "Prueba", "last_name": "Local",
        "phone": "000", "birth_date": "2000-01-01",
        "gender": CatalogValue.objects.get(kind="gender", label="Femenino").pk,
    }


@pytest.mark.django_db
def test_registration_and_profile_privacy():
    api = APIClient()
    data = registration()
    path = "/api/v1/accounts/register"
    assert api.post(path, {**data, "birth_date": "2020-01-01"}).status_code == 400
    assert api.post(path, data).status_code == 202
    player = Player.objects.get()
    assert player.user.email == data["email"].lower()
    assert not player.user.has_usable_password()
    assert api.get(f"/api/v1/players/{player.pk}").status_code == 403
    api.force_authenticate(User.objects.create_user("other@example.invalid"))
    assert api.get(f"/api/v1/players/{player.pk}").status_code == 404
    player.user.verified_at = timezone.now()
    player.user.save(update_fields=["verified_at"])
    assert set(api.get(f"/api/v1/players/{player.pk}").json()) == {
        "id", "first_name", "last_name", "category", "category_label", "photo"
    }


@pytest.mark.django_db(transaction=True)
def test_concurrent_registration():
    # TransactionTestCase flushes catalog data between tests in this mode.
    CatalogValue.objects.get_or_create(kind="gender", label="Femenino", defaults={"position": 2})
    data = registration()
    barrier = Barrier(2)

    def submit(email):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return APIClient().post("/api/v1/accounts/register", {**data, "email": email}).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(submit, [data["email"], data["email"].lower()])) == [202, 202]
    assert Player.objects.count() == AccountLink.objects.count() == 1


@pytest.mark.django_db
def test_register_activate_login_and_edit(django_capture_on_commit_callbacks):
    import secrets

    from django.core import mail

    api = APIClient(enforce_csrf_checks=True)
    session_url = "/api/v1/accounts/session"
    csrf = {"HTTP_X_CSRFTOKEN": api.get(session_url).json()["csrf"]}
    with django_capture_on_commit_callbacks(execute=True):
        assert api.post("/api/v1/accounts/register", registration(), **csrf).status_code == 202
    password = secrets.token_urlsafe(24)
    token = mail.outbox[-1].body.split("#")[1]
    assert api.post("/api/v1/accounts/activate", {"token": token, "password": password}, **csrf).status_code == 200
    login = api.post(session_url, {"email": registration()["email"], "password": password}, **csrf)
    assert login.status_code == 200
    csrf = {"HTTP_X_CSRFTOKEN": login.json()["csrf"]}
    profile = "/api/v1/accounts/profile"
    category = CatalogValue.objects.get(label="Quinta")
    assert api.patch(profile, {"category": category.pk}, format="json", **csrf).json()["category_label"] == "Quinta"
    category.active = False
    category.save()
    assert api.patch(profile, {"first_name": "Cambio"}, format="json", **csrf).json()["category"] == category.pk
    assert api.delete(session_url, **csrf).status_code == 200
    assert api.get(profile).status_code == 403
