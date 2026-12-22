import secrets
from datetime import timedelta

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.links import consume_link, issue_link
from apps.accounts.models import AccountLink, User


@pytest.mark.django_db
def test_activation_and_recovery(django_capture_on_commit_callbacks):
    user = User.objects.create_user("player@example.invalid")
    for purpose in AccountLink.Purpose.values:
        with django_capture_on_commit_callbacks(execute=True):
            issue_link(user, purpose)
        token = mail.outbox[-1].body.split("#")[1]
        password = secrets.token_urlsafe(24)
        consume_link(token, purpose, password)
        user.refresh_from_db()
        assert user.is_active and user.check_password(password)
        with pytest.raises(ValidationError):
            consume_link(token, purpose, password)


@pytest.mark.django_db
def test_expired_token(django_capture_on_commit_callbacks):
    user = User.objects.create_user("expired@example.invalid")
    with django_capture_on_commit_callbacks(execute=True):
        issue_link(user, AccountLink.Purpose.ACTIVATE)
    AccountLink.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    with pytest.raises(ValidationError):
        consume_link(mail.outbox[0].body.split("#")[1], "activate", secrets.token_urlsafe())
    user.refresh_from_db()
    assert not user.is_active


@pytest.mark.django_db
def test_session_requires_csrf_and_verified_user():
    from django.test import Client

    browser = Client(enforce_csrf_checks=True)
    path = "/api/v1/accounts/session"
    password = secrets.token_urlsafe(24)
    user = User.objects.create_user("session@example.invalid", password)
    data = {"email": user.email, "password": password}
    assert browser.post(path, data).status_code == 403
    csrf = browser.get(path).json()["csrf"]
    assert browser.post(path, data, HTTP_X_CSRFTOKEN=csrf).status_code == 403
    user.verified_at = timezone.now()
    user.save()
    result = browser.post(path, data, HTTP_X_CSRFTOKEN=csrf)
    assert result.json()["email"] == user.email
    assert browser.delete(path, HTTP_X_CSRFTOKEN=result.json()["csrf"]).status_code == 200
    assert browser.get(path).json()["email"] is None


@pytest.mark.django_db
def test_recovery_rate_limit_and_expired_session():
    from django.contrib.sessions.models import Session
    from django.core.cache import cache
    from rest_framework.test import APIClient

    cache.clear()
    api = APIClient()
    user = User.objects.create(email="expiry@example.invalid", verified_at=timezone.now())
    api.force_login(user)
    Session.objects.update(expire_date=timezone.now() - timedelta(minutes=1))
    assert api.get("/api/v1/accounts/session").json()["email"] is None
    for _ in range(30):
        response = api.post("/api/v1/accounts/recovery", {"email": "absent@example.invalid"})
    assert response.status_code == 429
    cache.clear()


@pytest.mark.django_db(transaction=True)
def test_competing_link_consumers(django_capture_on_commit_callbacks):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections

    user = User.objects.create_user("single@example.invalid")
    issue_link(user, "activate")
    token = mail.outbox[-1].body.split("#")[1]
    barrier = Barrier(2)

    def activate(_):
        try:
            barrier.wait(timeout=10)
            consume_link(token, "activate", secrets.token_urlsafe())
            return True
        except ValidationError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(activate, range(2))) == [False, True]


@pytest.mark.django_db
def test_recovery_endpoint_rotates_and_invalidates_session(client, django_capture_on_commit_callbacks):
    user = User.objects.create_user("reset@example.invalid", secrets.token_urlsafe())
    user.verified_at = timezone.now()
    user.save()
    client.force_login(user)
    with django_capture_on_commit_callbacks(execute=True):
        assert client.post("/api/v1/accounts/recovery", {"email": user.email}).status_code == 202
    token = mail.outbox[-1].body.split("#")[1]
    payload = {"token": token, "password": secrets.token_urlsafe()}
    assert client.post("/api/v1/accounts/activate", payload).status_code == 400
    assert client.post("/api/v1/accounts/reset", payload).status_code == 200
    assert client.get("/api/v1/accounts/session").json()["email"] is None
    assert client.post("/api/v1/accounts/reset", payload).status_code == 400
