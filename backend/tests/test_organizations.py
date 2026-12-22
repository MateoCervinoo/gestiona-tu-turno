import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.organizations.models import Grant, Organization


@pytest.mark.django_db
def test_admin_and_scope():
    admin, player = [User.objects.create(email=f"{n}@example.invalid", verified_at=timezone.now())
                     for n in ("admin", "player")]
    Grant.objects.create(user=admin, kind="admin", granted_by=admin, reason="setup")
    first, other = [Organization.objects.create(name=n, contact_email="club@example.invalid")
                    for n in ("A", "B")]
    api = APIClient()
    api.force_login(player)
    endpoint = "/api/v1/admin/grants"
    payload = {"kind": "membership", "organization": first.pk, "user": player.pk, "reason": "alta"}
    assert api.post(endpoint, payload).status_code == 403
    api.force_login(admin)
    assert api.post(endpoint, {"kind": "organizer", "user": player.pk, "reason": "alta"}).status_code == 201
    grant = api.post(endpoint, payload)
    assert grant.status_code == 201
    assert api.post(endpoint, payload).status_code == 409
    api.force_login(player)
    assert [o["id"] for o in api.get("/api/v1/organizations").json()] == [first.pk]
    assert api.patch(f"/api/v1/organizations/{other.pk}", {"name": "test"}, format="json").status_code == 404
    api.force_login(admin)
    assert api.post(f"{endpoint}/{grant.json()['id']}/revoke", {"reason": "baja"}).status_code == 204
    api.force_login(player)
    assert api.get("/api/v1/organizations").json() == []
    assert Organization.objects.filter(pk=first.pk).exists()


@pytest.mark.django_db
def test_sensitive_correction_and_catalog():
    from apps.accounts.models import CatalogValue, IdentityCorrection, Player

    api = APIClient()
    user = User.objects.create(email="correction@example.invalid", verified_at=timezone.now())
    gender = CatalogValue.objects.get(label="Masculino")
    player = Player.objects.create(user=user, gender=gender, birth_date="2000-01-01")
    api.force_login(user)
    path = f"/api/v1/admin/players/{player.pk}/correct"
    update = {"birth_date": "2001-01-01", "reason": "rectificación solicitada"}
    assert api.post(path, update).status_code == 403
    assert api.patch("/api/v1/accounts/profile", update, format="json").status_code == 403
    Grant.objects.create(kind="admin", user=user, granted_by=user, reason="setup")
    assert api.post(path, {"birth_date": "2001-01-01"}).status_code == 400
    assert api.post(path, update).status_code == 204
    trace = IdentityCorrection.objects.get()
    assert trace.actor == user and trace.created_at and trace.reason == update["reason"]
    value = api.post("/api/v1/admin/identity-values", {"kind": "category", "label": "Test", "position": 11}, format="json")
    assert value.status_code == 201
    item = f"/api/v1/admin/identity-values/{value.json()['id']}"
    assert api.patch(item, {"label": "Test 2"}, format="json").status_code == 200
    assert api.delete(item).status_code == 204
    revisions = CatalogValue.objects.get(pk=value.json()["id"]).revisions.order_by("id")
    assert list(revisions.values_list("label", "active")) == [
        ("Test", True), ("Test 2", True), ("Test 2", False)
    ]
    assert gender.revisions.filter(label="Masculino", actor=None).exists()
    assert value.json()["id"] not in [v["id"] for v in api.get("/api/v1/accounts/options").json()]


@pytest.mark.django_db
def test_tournament_assignment_does_not_grant_organization():
    from apps.organizations.models import TournamentScope

    admin, fiscal = [User.objects.create(email=f"{n}@example.invalid", verified_at=timezone.now())
                    for n in ("administrator", "fiscal")]
    Grant.objects.create(user=admin, granted_by=admin, kind="admin", reason="setup")
    org = Organization.objects.create(name="Test", contact_email="org@example.invalid")
    scope = TournamentScope.objects.create(organization=org)
    api = APIClient()
    api.force_login(admin)
    path = "/api/v1/admin/grants"
    payload = {"user": fiscal.pk, "reason": "test"}
    assert api.post(path, {**payload, "kind": "fiscal"}).status_code == 201
    assignment = {**payload, "kind": "assignment", "tournament": scope.pk}
    assert api.post(path, {**assignment, "organization": org.pk}).status_code == 400
    assert api.post(path, assignment).status_code == 201
    api.force_login(fiscal)
    assert api.get("/api/v1/organizations").json() == []


@pytest.mark.django_db
def test_public_institution_only_exposes_selected_fields():
    org = Organization.objects.create(name="Test", contact_email="private@example.invalid")
    api = APIClient()
    assert api.get(f"/api/v1/institutions/{org.pk}").json() == {
        "id": org.pk, "name": "Test", "logo_url": "", "description": ""
    }
    assert api.get("/api/v1/organizations").status_code == 403
