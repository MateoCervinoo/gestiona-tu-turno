from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from django.core import mail
from django.core.management import call_command
from django.db import close_old_connections, connections
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CatalogValue, Player, User
from apps.organizations.models import Grant, Organization, TournamentScope
from apps.registrations.invitations import consent, invite
from apps.registrations.models import Entry, Notice
from apps.registrations.review import review
from apps.tournaments.models import (
    Competition,
    Publication,
    RuleRevision,
    SportRule,
    Tournament,
)


def player(alias):
    user = User.objects.create(
        email=f"{alias}@example.invalid", verified_at=timezone.now()
    )
    Player.objects.create(
        user=user,
        gender=CatalogValue.objects.get(label="Femenino"),
        birth_date="1992-01-12",
    )
    return user


@pytest.fixture
def fixture():
    CatalogValue.objects.get_or_create(
        kind="gender", label="Femenino", defaults={"position": 2}
    )
    owner = User.objects.create(
        email="organizer@example.invalid", verified_at=timezone.now()
    )
    org = Organization.objects.create(name="Torneo de prueba")
    for kind, scope in [("organizer", None), ("membership", org)]:
        Grant.objects.create(
            user=owner, granted_by=owner, kind=kind, organization=scope, reason="Prueba"
        )
    tournament = Tournament.objects.create(
        scope=TournamentScope.objects.create(organization=org),
        timezone="UTC",
        dates=[],
        price_minor=0,
        state="REGISTRATION_OPEN",
    )
    division = RuleRevision.objects.create(
        rule=SportRule.objects.create(kind="division"),
        actor=owner,
        label="Libre",
        parameters={"composition": "libre", "minimum_age": None, "maximum_age": None},
    )
    fmt = RuleRevision.objects.create(
        rule=SportRule.objects.create(kind="format"),
        actor=owner,
        label="Prueba",
        parameters={},
    )
    for pk, label in [(123, "Octava"), (124, "Séptima")]:
        category, _ = CatalogValue.objects.get_or_create(
            kind="category", label=label, defaults={"position": pk - 122}
        )
        Competition.objects.create(
            pk=pk,
            tournament=tournament,
            division=division,
            format=fmt,
            category=category,
            capacity=1,
        )
    publication = Publication.objects.create(
        tournament=tournament,
        actor=owner,
        version=1,
        key=uuid4(),
        snapshot={
            "name": "Prueba",
            "timezone": "UTC",
            "invitation_hours": 48,
            "payment_hours": 24,
            "windows": [{"start": "2027-06-01T10:00:00Z", "club": 1}],
            "competitions": [
                {
                    "id": 123,
                    "capacity": 1,
                    "division": {
                        "parameters": {
                            "minimum_age": None,
                            "maximum_age": None,
                            "composition": "libre",
                        }
                    },
                }
            ],
        },
    )
    return owner, tournament, publication


@pytest.mark.django_db(transaction=True)
def test_invite_identity_expiry_and_isolation(fixture):
    owner, tournament, _ = fixture
    first, other = player("first"), player("other")
    api = APIClient()
    url = "/api/v1/registrations"
    api.force_login(first)
    body = {
        "tournament": tournament.pk,
        "competition": 123,
        "partner_email": first.email,
    }
    assert api.post(url, body, format="json").status_code == 400
    body["partner_email"] = "unregistered@example.invalid"
    assert api.post(url, body, format="json").status_code == 201
    assert not User.objects.filter(email=body["partner_email"]).exists()
    token = mail.outbox[-1].body.split("#")[-1]
    api.force_login(other)
    assert api.get(url).json() == []
    assert (
        api.post(url + "/consent", {"token": token}, format="json").status_code == 404
    )
    entry = Entry.objects.get()
    Entry.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    call_command("expire_invitations")
    call_command("expire_invitations")
    assert Notice.objects.filter(event="EXPIRED").count() == 2
    entry.refresh_from_db()
    assert entry.state == "CANCELLED"
    api.force_login(owner)
    body.update(first_email=first.email, partner_email=other.email)
    assert api.post(url, body, format="json").status_code == 201
    assert (
        Entry.objects.latest("pk").participants.filter(consented_at=None).count() == 2
    )


@pytest.mark.django_db(transaction=True)
def test_last_slot_concurrent_and_promotion(fixture):
    owner, tournament, _ = fixture
    entries = []
    for i in range(2):
        first, second = player(f"a{i}"), player(f"b{i}")
        entry = invite(first, tournament.pk, 123, second.email)
        token = mail.outbox[-1].body.split("#")[-1]
        assert consent(second, token).state == "SUBMITTED"
        entries.append(entry.pk)
    barrier = Barrier(2)

    def approve(pk):
        close_old_connections()
        try:
            actor = User.objects.get(pk=owner.pk)
            barrier.wait(timeout=10)
            return review(actor, pk, "approve", "").state
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(approve, entries)) == ["RESERVED", "WAITLISTED"]
    held = Entry.objects.get(state="RESERVED")
    waiting = Entry.objects.get(state="WAITLISTED")
    Entry.objects.filter(pk=held.pk).update(
        reserved_until=timezone.now() - timedelta(minutes=1)
    )
    assert Entry.objects.filter(state="RESERVED").count() == 1
    review(owner, held.pk, "cancel", "Baja confirmada")
    waiting.refresh_from_db()
    assert waiting.state == "RESERVED"


@pytest.mark.django_db(transaction=True)
def test_independent_case_history_and_private_category(fixture):
    owner, tournament, _ = fixture
    organizer_player = player("organizer-player")
    for grant in Grant.objects.filter(user=owner):
        Grant.objects.create(
            user=organizer_player,
            granted_by=owner,
            kind=grant.kind,
            organization=grant.organization,
            reason="Prueba",
        )
    organizer_player.session_context = {"role": "player", "organization": None}
    partner = player("partner")
    entry = invite(organizer_player, tournament.pk, 123, partner.email)
    consent(partner, mail.outbox[-1].body.split("#")[-1])
    api = APIClient()
    api.force_login(owner)
    base = f"/api/v1/registrations/{entry.pk}"

    def action(command, reason=""):
        return api.post(
            base + "/review", {"action": command, "reason": reason}, format="json"
        )

    assert action("approve").status_code == 400
    assert action("refer").status_code == 200
    for user in (partner, player("independent")):
        Grant.objects.create(user=user, kind="fiscal", granted_by=owner, reason="test")
        Grant.objects.create(
            user=user,
            kind="assignment",
            organization=tournament.scope.organization,
            granted_by=owner,
            reason="test",
        )
        api.force_login(user)
        response = action("take")
        assert response.status_code == (404 if user == partner else 200)
    assert action("provisional", "Falta revisar").status_code == 200
    member = entry.participants.get(player=partner.player)
    url = base + f"/participants/{member.pk}/records"
    category, _ = CatalogValue.objects.get_or_create(
        kind="category", label="Octava", defaults={"position": 1}
    )
    assert (
        api.post(
            url,
            {
                "kind": "category",
                "category": category.pk,
                "reason": "Evaluación",
                "text": "Prueba",
            },
            format="json",
        ).status_code
        == 201
    )
    assert action("approve").json()["state"] == "RESERVED"
    assert api.get(url).json()["records"][0]["category_id"] == category.pk
    assert action("reject").status_code == 403
    api.force_login(organizer_player)
    api.patch(
        "/api/v1/accounts/session",
        {"role": "player", "organization": None},
        format="json",
    )
    assert api.get(url).status_code == 403
    assert "category_id" not in str(api.get("/api/v1/registrations").json())


@pytest.mark.django_db(transaction=True)
def test_change_of_competition_and_availability(fixture):
    owner, tournament, publication = fixture
    publication.snapshot["competitions"].append(
        {**publication.snapshot["competitions"][0], "id": 124}
    )
    publication.save()
    first, second = player("first"), player("second")
    entry = invite(first, tournament.pk, 123, second.email)
    consent(second, mail.outbox[-1].body.split("#")[-1])
    api = APIClient()
    api.force_login(first)
    member = entry.participants.get(player=first.player)
    url = f"/api/v1/registrations/{entry.pk}/participants/{member.pk}/availability"
    body = {"blocks": [{"index": 0, "status": "impossible"}], "clubs": [1]}
    assert api.post(url, body, format="json").status_code == 204
    assert api.get(url).json()["blocks"] == body["blocks"]
    api.force_login(second)
    assert api.get(url).status_code == 404
    review(owner, entry.pk, "reject", "Proponer otra categoría")
    api.force_login(owner)
    response = api.post(
        f"/api/v1/registrations/{entry.pk}/proposals",
        {"competition": 124, "reason": "Revisión"},
        format="json",
    )
    assert response.status_code == 201
    new = Entry.objects.get(pk=response.json()["id"])
    assert (
        timedelta(hours=23, minutes=59)
        < new.expires_at - new.created_at
        <= timedelta(hours=24)
    )
    for i, participant in enumerate(new.participants.order_by("pk")):
        command = (
            f"/api/v1/registrations/{new.pk}/participants/{participant.pk}/acceptance"
        )
        result = api.post(command)
        assert result.json()["state"] == ("WAITING_PARTNER" if i == 0 else "SUBMITTED")
    entry.refresh_from_db()
    assert entry.state == "REJECTED"


@pytest.mark.django_db(transaction=True)
def test_age_gender_multiple_and_availability_cutoff(fixture):
    owner, tournament, publication = fixture
    rule = publication.snapshot["competitions"][0]
    rule["division"]["parameters"].update(composition="mixta", minimum_age=40)
    publication.snapshot["competitions"].append({**rule, "id": 124})
    publication.save()
    a, b, c = player("one"), player("two"), player("three")
    entry = invite(a, tournament.pk, 123, b.email)
    from rest_framework.exceptions import ValidationError

    token = mail.outbox[-1].body.split("#")[-1]
    with pytest.raises(ValidationError, match="mixta"):
        consent(b, token)
    male, _ = CatalogValue.objects.get_or_create(
        kind="gender", label="Masculino", defaults={"position": 1}
    )
    Player.objects.filter(pk=a.player.pk).update(gender=male)
    consent(b, token)
    with pytest.raises(ValidationError, match="edad"):
        review(owner, entry.pk, "approve", "")
    review(owner, entry.pk, "age_exception", "Excepción autorizada para la pareja")
    review(owner, entry.pk, "approve", "")
    another = invite(a, tournament.pk, 124, c.email)
    consent(c, mail.outbox[-1].body.split("#")[-1])
    review(owner, another.pk, "age_exception", "Excepción autorizada")
    with pytest.raises(ValidationError, match="múltiple"):
        review(owner, another.pk, "approve", "")
    review(
        owner,
        another.pk,
        "multiple",
        "Organización revisó los bloques de ambas parejas",
    )
    api = APIClient()
    api.force_login(c)
    member = another.participants.get(player=c.player)
    path = f"/api/v1/registrations/{another.pk}/participants/{member.pk}/availability"
    blocked = {"clubs": [], "blocks": [{"index": 0, "status": "impossible"}]}
    assert api.post(path, blocked, format="json").status_code == 204
    with pytest.raises(ValidationError, match="bloque"):
        review(owner, another.pk, "approve", "")
    Entry.objects.filter(pk=another.pk).update(availability_locked_at=timezone.now())
    updated = {"clubs": [1], "blocks": [{"index": 0, "status": "preferred"}]}
    assert api.post(path, updated, format="json").status_code == 403
    assert (
        api.post(path, {**updated, "request_change": True}, format="json").status_code
        == 204
    )
    api.force_login(owner)
    change = api.get(path).json()["requests"][0]["id"]
    assert (
        api.post(
            path, {"decision": "approve", "request_id": change}, format="json"
        ).status_code
        == 204
    )
    assert review(owner, another.pk, "approve", "").state == "RESERVED"


@pytest.mark.django_db(transaction=True)
def test_republication_preserves_reservation_and_needs_two_consents(fixture):
    from copy import deepcopy

    from rest_framework.exceptions import PermissionDenied, ValidationError

    from apps.registrations.revisions import (
        pending_revision,
        publication_changed,
        reconfirm,
    )

    owner, tournament, publication = fixture
    a, b = player("a"), player("b")
    entry = invite(a, tournament.pk, 123, b.email)
    consent(b, mail.outbox[-1].body.split("#")[-1])
    review(owner, entry.pk, "approve", "")
    updated = deepcopy(publication.snapshot)
    updated["policy"] = "Condición revisada"
    revision = Publication.objects.create(
        tournament=tournament, version=2, key=uuid4(), actor=owner, snapshot=updated
    )
    publication_changed(revision)
    assert pending_revision(entry)
    with pytest.raises(PermissionDenied):
        reconfirm(owner, entry.pk, revision.pk)
    assert reconfirm(a, entry.pk, revision.pk).publication_id == publication.pk
    confirmed = reconfirm(b, entry.pk, revision.pk)
    assert confirmed.publication_id == revision.pk
    assert confirmed.state == "RESERVED"
    assert not pending_revision(confirmed)
    updated["competitions"][0]["capacity"] = 0
    revision.snapshot = updated
    with pytest.raises(ValidationError, match="ocupados"):
        publication_changed(revision)


@pytest.mark.django_db(transaction=True)
def test_fifo_preserves_submission_order(fixture):
    owner, tournament, _ = fixture
    entries = []
    for i in range(3):
        a, b = player(f"left{i}"), player(f"right{i}")
        entry = invite(a, tournament.pk, 123, b.email)
        consent(b, mail.outbox[-1].body.split("#")[-1])
        entries.append(entry)
    for i in (0, 2, 1):
        review(owner, entries[i].pk, "approve", "")
    review(owner, entries[0].pk, "cancel", "Baja solicitada")
    assert Entry.objects.get(pk=entries[1].pk).state == "RESERVED"
    assert Entry.objects.get(pk=entries[2].pk).state == "WAITLISTED"


@pytest.mark.django_db(transaction=True)
def test_case_appeal_and_versioned_observations(fixture):
    owner, tournament, _ = fixture
    a, b, fiscal, admin = [
        player(alias) for alias in ("left", "right", "fiscal", "admin")
    ]
    Grant.objects.create(user=fiscal, kind="fiscal", granted_by=owner, reason="Prueba")
    Grant.objects.create(
        user=fiscal,
        kind="assignment",
        tournament=tournament.scope,
        granted_by=owner,
        reason="Prueba",
    )
    Grant.objects.create(user=admin, kind="admin", granted_by=owner, reason="Prueba")
    entry = invite(a, tournament.pk, 123, b.email)
    consent(b, mail.outbox[-1].body.split("#")[-1])
    review(owner, entry.pk, "refer", "Duda de nivel")
    review(fiscal, entry.pk, "take", "")
    member = entry.participants.get(player=b.player)
    url = f"/api/v1/registrations/{entry.pk}/participants/{member.pk}/records"
    api = APIClient()
    api.force_login(fiscal)
    record = {
        "kind": "note",
        "tag": "Nivel",
        "text": "Observación ficticia",
        "reason": "Evaluación ficticia",
    }
    first = api.post(url, record, format="json").json()["id"]
    assert (
        api.post(
            url,
            {**record, "previous": first, "text": "Corrección ficticia"},
            format="json",
        ).status_code
        == 201
    )
    assert api.get(url).json()["records"][0]["previous_id"] == first
    review(fiscal, entry.pk, "reject", "Evaluación deportiva")
    assert api.post(url, record, format="json").status_code == 403
    review(b, entry.pk, "appeal", "Solicito revisión")
    review(admin, entry.pk, "reopen_review", "Nueva evaluación")
    assert list(entry.cases.order_by("pk").values_list("status", flat=True)) == [
        "REJECTED",
        "RESOLVED",
        "REQUESTED",
    ]
    api.force_login(b)
    assert api.get(url).status_code == 403
    assert (
        "Observación ficticia" not in api.get("/api/v1/registrations").content.decode()
    )
