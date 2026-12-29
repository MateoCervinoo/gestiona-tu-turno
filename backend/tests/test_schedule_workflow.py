from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.core.management import call_command
from django.db import close_old_connections, connections
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.tournaments.models import Tournament
from apps.tournaments.views import snapshot


@pytest.fixture
def scheduling(schedule_seed):
    call_command("seed_dev_data", schedules=True)
    tournament = Tournament.objects.get(name="Programación de prueba · 8 parejas")
    owner = User.objects.get(dev_alias="organizador-1")
    client = APIClient()
    client.force_login(owner)
    windows = snapshot(tournament)["windows"]
    config = {
        "rules": [
            {
                "competition": tournament.competitions.first().pk,
                "phase": "group",
                "duration": 30,
                "rest": 0,
                "preparation": 0,
                "buffer": 0,
                "windows": windows,
            }
        ],
        "travel": [],
        "blocks": [],
        "step": 30,
    }
    config["rules"].append({**config["rules"][0], "phase": "knockout"})
    return tournament, owner, client, config


@pytest.mark.django_db(transaction=True)
def test_generate_edit_publish_and_concurrency(scheduling):
    tournament, owner, client, config = scheduling
    base = f"/api/v1/org/tournaments/{tournament.pk}/schedule"
    public = f"/api/v1/tournaments/{tournament.pk}/schedule"
    cmd = {"version": 0, "action": "generate", "settings": config, "assignments": []}
    proposal = client.post(base, cmd, format="json")
    assert proposal.status_code == 200, proposal.content
    plan = proposal.json()
    assert len(plan["assignments"]) == 15 and not plan["pending"]
    assert APIClient().get(public).json() == []
    cmd.update(
        version=1,
        basis=plan["basis"],
        assignments=plan["assignments"],
        action="publish",
    )
    partial = client.post(
        base, {**cmd, "assignments": plan["assignments"][:-1]}, format="json"
    )
    assert partial.status_code == 409
    barrier = Barrier(2)

    def publish():
        close_old_connections()
        try:
            session = APIClient()
            session.force_login(owner)
            barrier.wait()
            return session.post(base, cmd, format="json").status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = [pool.submit(publish) for _ in range(2)]
        assert sorted(a.result() for a in attempts) == [200, 409]
    visible = APIClient().get(public).json()
    assert len(visible) == 15
    assert all("unmarked" not in row and "players" not in row for row in visible)
    member = APIClient()
    member.force_login(User.objects.get(dev_alias="jugador-1"))
    personal = member.get("/api/v1/players/me/schedule")
    assert personal.status_code == 200 and len(personal.json()) == 3
    assert member.get(base).status_code == 403
    client.force_login(User.objects.get(dev_alias="organizador-2"))
    assert client.get(base).status_code == 404


@pytest.mark.django_db(transaction=True)
def test_stale_preferences_and_wrong_parameters(scheduling):
    from apps.registrations.models import Availability, Participant

    tournament, owner, client, config = scheduling
    base = f"/api/v1/org/tournaments/{tournament.pk}/schedule"
    cmd = {"version": 0, "action": "generate", "settings": config, "assignments": []}
    plan = client.post(base, cmd, format="json").json()
    member = Participant.objects.filter(
        entry__publication__tournament=tournament
    ).first()
    Availability.objects.create(participant=member, actor=owner, blocks=[], clubs=[])
    stale = client.post(
        base,
        {
            **cmd,
            "action": "publish",
            "version": 1,
            "basis": plan["basis"],
            "assignments": plan["assignments"],
        },
        format="json",
    )
    assert stale.status_code == 409
    assert not tournament.schedules.filter(official=True).exists()
    blocked = {**config, "blocks": snapshot(tournament)["windows"]}
    empty = client.post(base, {**cmd, "version": 1, "settings": blocked}, format="json")
    assert empty.status_code == 200
    assert not empty.json()["assignments"]
    assert empty.json()["metrics"]["complete_status"] == "INFEASIBLE_ON_GRID"


@pytest.mark.django_db(transaction=True)
def test_official_extension_preserves_registration_and_is_idempotent(scheduling):
    from datetime import timedelta
    from uuid import uuid4

    from apps.registrations.models import Notice
    from apps.registrations.offered_windows import availability_windows
    from apps.tournaments.models import ScheduleExtension

    tournament, owner, client, _ = scheduling
    publication = tournament.publications.first()
    offer = publication.snapshot
    court = tournament.windows.first().court
    previous = tournament.windows.order_by("-end").first()
    start = previous.start + timedelta(days=7)
    end = previous.end + timedelta(days=7)
    court.club.openings.create(date=start.date(), start=start.time(), end=end.time())
    url = f"/api/v1/org/tournaments/{tournament.pk}/schedule/extensions"
    body = {
        "court": court.pk,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "reason": "Lluvia ficticia",
        "key": str(uuid4()),
    }
    assert client.post(url, body, format="json").status_code == 201
    notices = Notice.objects.filter(event__startswith="schedule-window-").count()
    assert notices > 0
    assert client.post(url, body, format="json").status_code == 200
    assert (
        client.post(url, {**body, "key": str(uuid4())}, format="json").status_code
        == 409
    )
    assert (
        Notice.objects.filter(event__startswith="schedule-window-").count() == notices
    )
    assert ScheduleExtension.objects.count() == 1
    publication.refresh_from_db()
    assert publication.snapshot == offer
    assert availability_windows(publication)[:-1] == offer["windows"]
    assert availability_windows(publication)[-1]["start"] == start.isoformat()


@pytest.mark.django_db(transaction=True)
def test_manual_lock_survives_regeneration(scheduling):
    tournament, _, client, settings = scheduling
    path = f"/api/v1/org/tournaments/{tournament.pk}/schedule"
    body = {"version": 0, "action": "generate", "settings": settings, "assignments": []}
    initial = client.post(path, body, format="json").json()
    locked = initial["assignments"][0].copy()
    locked["locked"] = True
    saved = client.post(
        path,
        {**body, "action": "save", "version": 1, "assignments": [locked]},
        format="json",
    )
    assert saved.status_code == 200, saved.content
    result = client.post(path, {**body, "version": 2}, format="json")
    assert result.status_code == 200, result.content
    assert locked in result.json()["assignments"]


@pytest.mark.django_db(transaction=True)
def test_late_finish_preserves_history_and_blocks_following_court(scheduling):
    from datetime import datetime, timedelta

    from apps.tournaments.models import CompetitiveMatch
    from apps.tournaments.schedule_input import ScheduleInput, minute

    tournament, _, client, settings = scheduling
    base = f"/api/v1/org/tournaments/{tournament.pk}/schedule"
    body = {"version": 0, "action": "generate", "settings": settings, "assignments": []}
    draft = client.post(base, body, format="json").json()
    official = client.post(
        base,
        {
            **body,
            "action": "publish",
            "version": 1,
            "basis": draft["basis"],
            "assignments": draft["assignments"],
        },
        format="json",
    )
    assert official.status_code == 200, official.content
    games = sorted(draft["assignments"], key=lambda row: row["start"])
    first, following = games[:2]
    game = CompetitiveMatch.objects.get(pk=first["match"])
    game.court_id, game.state = first["court"], "FINISHED"
    game.started_at = datetime.fromisoformat(first["start"])
    game.ended_at = datetime.fromisoformat(following["start"]) + timedelta(minutes=10)
    game.save()
    inputs = ScheduleInput(tournament, settings)
    assert inputs.candidate(game.pk, first["court"], minute(first["start"]))
    assert inputs.candidate(game.pk, first["court"], minute(first["start"]) + 1) is None
    assert (
        inputs.candidate(
            following["match"], following["court"], minute(following["start"])
        )
        is None
    )
    historic = client.get(base + "?version=2").json()
    assert historic["assignments"] == draft["assignments"]
    assert historic["actor"] and game.ended_at is not None
