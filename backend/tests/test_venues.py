import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.organizations.models import Grant


@pytest.mark.django_db
def test_club_windows_and_courts():
    api = APIClient()
    user = User.objects.create(email="venue@example.invalid", verified_at=timezone.now())
    api.force_login(user)
    url = "/api/v1/admin/clubs"
    data = {"name": "Sede", "map_url": "https://example.invalid/map", "timezone": "UTC"}
    assert api.post(url, data, format="json").status_code == 403
    Grant.objects.create(kind="admin", user=user, granted_by=user, reason="test")
    opening = {"weekday": 1, "start": "08:00", "end": "12:00"}
    assert api.post(url, {**data, "openings": [opening, opening]}, format="json").status_code == 400
    response = api.post(url, {**data, "openings": [opening]}, format="json")
    assert response.status_code == 201
    club = f"{url}/{response.json()['id']}"
    assert api.post(club + "/courts", {"name": "A"}, format="json").status_code == 201
    assert api.post(club + "/courts", {"name": "A"}, format="json").status_code == 400
    response = api.post(club, {"openings": [{"date": "2030-01-01"}]}, format="json")
    assert response.json()["timezone"] == "UTC"
    weekly = [{"weekday": d, "start": "14:00", "end": "23:00"} for d in (0, 2, 4)]
    default_club = {"name": "Otra sede", "map_url": data["map_url"], "openings": weekly}
    created = api.post(url, default_club, format="json")
    assert created.status_code == 201
    assert created.json()["timezone"] == "America/Argentina/Cordoba"
    weekly[1]["end"] = "10:00"
    invalid = api.post(url, default_club, format="json")
    assert invalid.status_code == 400
    assert "posterior" in invalid.json()["field_errors"]["openings"][1]["end"][0]
    assert response.json()["openings"] == [{"date": "2030-01-01", "weekday": None, "start": None, "end": None}]


@pytest.mark.django_db
def test_rule_revisions_preserve_format_and_reject_stale_write():
    from apps.tournaments.models import RuleRevision

    api = APIClient()
    user = User.objects.create(email="rules@example.invalid", verified_at=timezone.now())
    api.force_login(user)
    Grant.objects.create(kind="admin", user=user, granted_by=user, reason="test")
    url = "/api/v1/admin/sport-rules"
    params = {"sets_to_win": 2, "games_per_set": 6, "tiebreak_points": 7, "deciding_supertiebreak_points": 10}
    data = {"kind": "format", "label": "Prueba", "parameters": params, "active": True}
    first = api.post(url, data, format="json").json()
    item = f"{url}/{first['rule']}"
    change = {**data, "active": False, "expected_version": first["id"]}
    assert api.post(item, change, format="json").status_code == 201
    assert api.post(item, change, format="json").status_code == 409
    assert RuleRevision.objects.get(pk=first["id"]).active
    assert [v["active"] for v in api.get(url).json()] == [False]
    assert api.post(url, {**data, "kind": "division"}, format="json").status_code == 400
