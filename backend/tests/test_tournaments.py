from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CatalogValue, User
from apps.organizations.models import Grant, Organization
from apps.tournaments.models import Club, Court, Opening, RuleRevision, SportRule


@pytest.mark.django_db
def test_configure_publish_and_close():
    owner, stranger = [User.objects.create(email=f"{n}@example.invalid", verified_at=timezone.now())
                       for n in ("owner", "stranger")]
    org = Organization.objects.create(name="Organización de prueba")
    for kind, scope in [("organizer", None), ("membership", org)]:
        Grant.objects.create(user=owner, granted_by=owner, kind=kind, organization=scope, reason="test")
    api = APIClient()
    api.force_login(owner)
    day = timezone.localdate() + timedelta(days=2)
    date = day.isoformat()
    club = Club.objects.create(name="Test", timezone="UTC")
    court = Court.objects.create(club=club, name="1")
    Opening.objects.create(club=club, weekday=day.weekday(), start="08:00", end="20:00")
    def revision(kind, label):
        return RuleRevision.objects.create(rule=SportRule.objects.create(kind=kind), label=label, parameters={}, actor=owner)
    divisions = [revision("division", name) for name in ("Libre", "Femenino")]
    fmt = revision("format", "Formato de prueba")
    categories = list(CatalogValue.objects.filter(label__in=["Tercera", "Cuarta", "Quinta", "Sexta", "Séptima"]).order_by("-position"))
    competitions = [
        {"division": d.pk, "category": c.pk, "format": fmt.pk, "capacity": 8}
        for d, size in zip(divisions, (5, 3), strict=True) for c in categories[:size]
    ]
    competitions[0]["price_override"] = 0
    base = "/api/v1/org/tournaments"
    general = {"organization": org.pk, "name": "Prueba", "dates": [date], "timezone": "UTC",
               "price_minor": 500, "currency": "ARS", "unit": "pair", "policy": "Política de prueba"}
    assert api.post(base, {**general, "currency": "USD"}, format="json").status_code == 400
    create = api.post(base, general, format="json")
    assert create.status_code == 201
    url = f"{base}/{create.json()['id']}"
    public = url.replace("/org/", "/")
    visitor = APIClient()
    assert visitor.get(public).status_code == 404
    api.force_login(stranger)
    assert api.get(url).status_code == 404
    api.force_login(owner)
    window = {"court": court.pk, "start": date + "T09:00:00Z", "end": date + "T12:00:00Z"}
    second_club = Club.objects.create(name="Segunda sede", timezone="UTC")
    second_court = Court.objects.create(club=second_club, name="A")
    Opening.objects.create(club=second_club, date=day, start="08:00", end="15:00")
    config = {"expected_version": 1, "competitions": competitions,
              "windows": [window, {**window, "court": second_court.pk}]}
    assert api.post(url + "/configure", {**config, "windows": [{**window, "start": date + "T01:00:00Z"}]}, format="json").status_code == 400
    assert api.post(url + "/configure", config, format="json").status_code == 200
    assert api.post(url + "/configure", config, format="json").status_code == 409
    assert api.post(url + "/configure", {"expected_version": 2, "general": {"price_minor": 750}}, format="json").status_code == 200
    publish = {"expected_version": 3, "key": str(uuid4())}
    for _ in range(2):
        assert api.post(url + "/publish", publish, format="json").status_code == 200
    data = visitor.get(public).json()
    assert [c["effective_price"] for c in data["competitions"]] == [0] + [750] * 7
    categories[0].label = "Otra"
    categories[0].save()
    assert visitor.get(public).json() == data
    assert {w["club"] for w in data["windows"]} == {club.pk, second_club.pk}
    assert visitor.get("/api/v1/tournaments", {"club": court.club_id, "date": date}).json()["count"] == 1
    assert visitor.get("/api/v1/tournaments", {"category": -1}).json()["results"] == []
    from unittest.mock import patch

    future_close = timezone.now() + timedelta(days=1)
    assert api.post(url + "/configure", {
        "expected_version": 4, "general": {"closes_at": future_close.isoformat()},
    }, format="json").status_code == 200
    assert visitor.get(public).json()["closes_at"] is None
    assert api.post(url + "/publish", {"expected_version": 5, "key": str(uuid4())}, format="json").status_code == 200
    assert api.post(url + "/open", {"expected_version": 6}, format="json").status_code == 200
    with patch("apps.tournaments.views.timezone.now", return_value=timezone.now() + timedelta(days=3)):
        assert api.post(url + "/configure", {"expected_version": 7, "general": {"price_minor": 300}}, format="json").status_code == 409
    with patch("apps.tournaments.views.timezone.now", return_value=future_close + timedelta(seconds=1)):
        assert visitor.get(public).json()["state"] == "REGISTRATION_CLOSED"
    assert api.post(url + "/close", {"expected_version": 7}, format="json").status_code == 200
    assert visitor.get(public).json()["state"] == "REGISTRATION_CLOSED"
    assert api.post(url + "/open", {"expected_version": 8}, format="json").status_code == 409
    Grant.objects.create(user=stranger, granted_by=owner, kind="admin", reason="test")
    api.force_login(stranger)
    assert api.post(base, general, format="json").status_code == 400
    created = api.post(base, {**general, "reason": "Intervención de prueba"}, format="json")
    assert created.status_code == 201
    from apps.tournaments.models import TournamentChange

    assert TournamentChange.objects.get(tournament_id=created.json()["id"]).reason == "Intervención de prueba"


@pytest.mark.django_db(transaction=True)
def test_concurrent_publication_retries_share_revision():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import close_old_connections, connections

    from apps.organizations.models import TournamentScope
    from apps.tournaments.models import (
        Competition,
        CourtWindow,
        Publication,
        Tournament,
    )

    user = User.objects.create(email="publisher@example.invalid", verified_at=timezone.now())
    org = Organization.objects.create(name="Sede de prueba")
    for kind, scope in [("organizer", None), ("membership", org)]:
        Grant.objects.create(user=user, granted_by=user, kind=kind, organization=scope, reason="test")
    day = timezone.localdate() + timedelta(days=9)
    date = day.isoformat()
    t = Tournament.objects.create(scope=TournamentScope.objects.create(organization=org), name="Prueba",
                                  dates=[date], timezone="UTC", price_minor=100, unit="pair", currency="ARS")
    club = Club.objects.create(name="Test", timezone="UTC")
    court = Court.objects.create(name="A", club=club)
    Opening.objects.create(club=club, weekday=day.weekday(), start="08:00", end="19:00")
    CourtWindow.objects.create(tournament=t, court=court, start=date+"T09:00Z", end=date+"T11:00Z")
    category = CatalogValue.objects.create(label="Ensayo", kind="category", position=1)
    rules = [RuleRevision.objects.create(rule=SportRule.objects.create(kind=k), parameters={}, label=k, actor=user)
             for k in ("division", "format")]
    Competition.objects.create(tournament=t, division=rules[0], format=rules[1], category=category, capacity=4)
    key, barrier = str(uuid4()), Barrier(2)
    def publish():
        close_old_connections()
        try:
            api = APIClient()
            api.force_authenticate(User.objects.get(pk=user.pk))
            barrier.wait(timeout=10)
            return api.post(f"/api/v1/org/tournaments/{t.pk}/publish",
                            {"expected_version": 1, "key": key}, format="json").status_code
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(publish) for _ in range(2)]
        assert [f.result(timeout=20) for f in futures] == [200, 200]
    assert Publication.objects.filter(tournament=t).count() == 1


@pytest.mark.django_db
def test_explorer_uses_one_query_for_published_snapshots(schedule_seed, django_assert_num_queries):
    from rest_framework.test import APIClient

    with django_assert_num_queries(1):
        response = APIClient().get("/api/v1/tournaments")
    assert response.status_code == 200
    assert response.json()["count"] >= 4
