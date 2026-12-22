from unittest.mock import patch

import pytest
from django.db import OperationalError, connection

from config.settings import prod


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/health/", "/api/v1/health/"])
def test_health(client, url):
    assert connection.vendor == "postgresql"
    response = client.get(url)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unavailable(client):
    with patch.object(connection, "cursor", side_effect=OperationalError("internal")):
        response = client.get("/api/v1/health/")
    assert response.status_code == 503
    assert set(response.json()) == {"code", "message", "field_errors", "correlation_id"}
    assert b"internal" not in response.content


def test_missing(client):
    response = client.get("/api/v1/unknown")
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_settings():
    assert not prod.DEBUG
    assert prod.SESSION_COOKIE_HTTPONLY and prod.SESSION_COOKIE_SECURE
    assert prod.CSRF_COOKIE_SECURE and prod.SECURE_SSL_REDIRECT
