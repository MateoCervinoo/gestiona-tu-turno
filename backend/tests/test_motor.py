from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from django.core.management import call_command
from django.db import close_old_connections, connections
from rest_framework.test import APIClient

from apps.accounts.models import CatalogValue, User
from apps.tournaments.models import Competition, CompetitiveMatch, DrawRevision


@pytest.fixture
def season(settings, monkeypatch):
    from secrets import token_urlsafe

    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "config.settings.local")
    settings.ENABLE_DEV_TOOLS = True
    settings.DEV_ACCOUNT_PASSWORD = token_urlsafe()
    for kind, labels in [
        ("gender", ["Femenino", "Masculino"]),
        ("category", ["C1", "C2", "C3", "C4"]),
    ]:
        if CatalogValue.objects.filter(kind=kind, active=True).count() < len(labels):
            for index, label in enumerate(labels):
                CatalogValue.objects.get_or_create(
                    kind=kind, label=label, defaults={"position": index + 20}
                )
    call_command("seed_dev_data", competitions=True)
    call_command("seed_dev_data", competitions=True)
    owner = User.objects.get(dev_alias="organizador-1")
    api = APIClient()
    api.force_login(owner)
    groups, direct = Competition.objects.filter(
        tournament__name="Copa de grupos y llaves de prueba"
    ).order_by("pk")
    return api, owner, groups, direct


def post(api, url, **body):
    return api.post(url, {"key": str(uuid4()), **body}, format="json")


@pytest.mark.django_db(transaction=True)
def test_draw_and_concurrent_scoring(season):
    api, owner, comp, _ = season
    base = f"/api/v1/org/competitions/{comp.pk}"
    settings = dict(
        minimum=8,
        preferred=4,
        qualifying=2,
        seed=92,
        seeded=[],
        format_revision=comp.format_id,
    )
    assert len(api.get(base + "/group-preview").json()["pairs"]) == 11
    args = {**settings, "key": str(uuid4()), "expected_version": 0, "publish": True}
    response = post(api, base + "/groups", **args)
    assert response.status_code == 201, response.content
    assert post(api, base + "/groups", **args).status_code == 200
    assert CompetitiveMatch.objects.filter(draw__competition=comp).count() == 15
    match = (
        CompetitiveMatch.objects.filter(draw__competition=comp)
        .order_by("number")
        .first()
    )
    route = base + f"/matches/{match.number}"
    court = comp.tournament.windows.first().court_id
    assert (
        post(api, route, action="start", expected_version=0, court=court).status_code
        == 200
    )
    assert match.participants.count() == 4
    barrier = Barrier(2)

    def submit():
        close_old_connections()
        try:
            client = APIClient()
            client.force_login(User.objects.get(pk=owner.pk))
            barrier.wait(timeout=10)
            return post(
                client,
                route,
                action="finish",
                expected_version=1,
                sets=[[6, 1], [6, 4]],
            ).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: submit(), range(2))) == [200, 409]
    assert match.revisions.count() == 2
    public = APIClient().get(f"/api/v1/tournaments/{comp.tournament_id}/results")
    assert public.status_code == 200
    assert public.json()["competitions"][0]["matches"][0]["winner"] == match.left_id
    assert b"email" not in public.content
    member = match.participants.first()
    assert (
        APIClient().get(f"/api/v1/players/{member.player_id}/history").status_code
        == 403
    )
    assert api.get(f"/api/v1/players/{member.player_id}/history").json()[0]["sets"] == [
        [6, 1],
        [6, 4],
    ]
    for alias, status in [
        ("organizador-2", 404),
        ("fiscal-1", 403),
        ("jugador-1", 403),
    ]:
        api.force_login(User.objects.get(dev_alias=alias))
        assert api.get(base + "/group-preview").status_code == status


@pytest.mark.django_db
def test_byes_and_finalization(season):
    api, _, _, comp = season
    base = f"/api/v1/org/competitions/{comp.pk}"
    ids = [r["id"] for r in api.get(base + "/group-preview").json()["pairs"]]
    response = post(
        api,
        base + "/bracket",
        seed=1,
        minimum=4,
        bye_entries=ids[:2],
        expected_version=0,
        publish=True,
        format_revision=comp.format_id,
    )
    assert response.status_code == 201, response.content
    draw = DrawRevision.objects.get(competition=comp)
    assert draw.matches.count() == 5
    assert post(api, base + "/finish").status_code == 400
    for match in draw.matches.order_by("number"):
        match.refresh_from_db()
        response = post(
            api,
            base + f"/matches/{match.number}",
            action="walkover",
            side=1,
            award="six_zero",
            reason="Ausencia de prueba",
            expected_version=match.version,
        )
        assert response.status_code == 200, response.content
    result = post(api, base + "/finish")
    assert (
        result.status_code == 200
        and result.json()["champion"] != result.json()["runner_up"]
    )


@pytest.mark.django_db
def test_replacement_requires_both_consents_and_preserves_played_match(season):
    api, _, comp, _ = season
    from apps.tournaments.models import Replacement

    base = f"/api/v1/org/competitions/{comp.pk}"
    post(
        api,
        base + "/groups",
        minimum=6,
        preferred=4,
        qualifying=2,
        seed=88,
        publish=True,
        expected_version=0,
        format_revision=comp.format_id,
    )
    match = CompetitiveMatch.objects.filter(draw__competition=comp).first()
    route = base + f"/matches/{match.number}"
    court = comp.tournament.windows.first().court_id
    assert (
        post(api, route, action="start", expected_version=0, court=court).status_code
        == 200
    )
    assert (
        post(
            api,
            route,
            action="retire",
            expected_version=1,
            side=0,
            sets=[[6, 4]],
            unfinished=[1, 2],
            reason="Lesión ficticia",
        ).status_code
        == 200
    )
    member, partner = match.left.participants.order_by("pk")
    incoming = User.objects.get(dev_alias="multirrol").player
    assert (
        post(
            api,
            base + "/replacements",
            member=member.pk,
            incoming=incoming.pk,
            injury=True,
            reason="Lesión ficticia",
        ).status_code
        == 201
    )
    change = Replacement.objects.get(competition=comp)
    url = f"/api/v1/replacements/{change.pk}/accept"
    for user in [partner.player.user, incoming.user]:
        api.force_login(user)
        if user == incoming.user:
            assert (
                api.patch(
                    "/api/v1/accounts/session",
                    {"role": "player", "organization": None},
                    format="json",
                ).status_code
                == 200
            )
        response = post(api, url)
        assert response.status_code == 200, response.content
    api.force_login(User.objects.get(dev_alias="fiscal-1"))
    assert post(api, url).json()["applied"]
    assert match.participants.filter(player_id=member.player_id).exists()
    assert not match.participants.filter(player=incoming).exists()
    api.force_login(User.objects.get(dev_alias="organizador-1"))
    from django.db.models import Q

    following = (
        CompetitiveMatch.objects.filter(draw__competition=comp, state="READY")
        .filter(Q(left=match.left) | Q(right=match.left))
        .first()
    )
    assert (
        post(
            api,
            base + f"/matches/{following.number}",
            action="start",
            expected_version=0,
            court=court,
        ).status_code
        == 200
    )
    assert following.participants.filter(player=incoming).exists()
    assert not following.participants.filter(player=member.player).exists()


@pytest.mark.django_db
def test_correction_propagates_only_before_descendant_starts(season):
    api, _, _, comp = season
    from apps.tournaments.models import CorrectionCase

    base = f"/api/v1/org/competitions/{comp.pk}"
    ids = [r["id"] for r in api.get(base + "/group-preview").json()["pairs"]]
    assert (
        post(
            api,
            base + "/bracket",
            seed=88,
            minimum=2,
            bye_entries=ids[:2],
            expected_version=0,
            publish=True,
            format_revision=comp.format_id,
        ).status_code
        == 201
    )
    first = CompetitiveMatch.objects.filter(draw__competition=comp, round=1).first()
    url = base + f"/matches/{first.number}"
    court = comp.tournament.windows.first().court_id
    assert (
        post(api, url, action="start", expected_version=0, court=court).status_code
        == 200
    )
    assert (
        post(
            api, url, action="finish", expected_version=1, sets=[[6, 3], [6, 3]]
        ).status_code
        == 200
    )
    assert (
        post(
            api,
            url,
            action="correct",
            expected_version=2,
            sets=[[3, 6], [3, 6]],
            reason="Acta revisada",
        ).status_code
        == 200
    )
    from django.db.models import Q

    child = CompetitiveMatch.objects.get(Q(left_source=first) | Q(right_source=first))
    assert first.right_id in (child.left_id, child.right_id)
    if child.state != "READY":
        source = (
            child.left_source if child.right_source == first else child.right_source
        )
        assert (
            post(
                api,
                base + f"/matches/{source.number}",
                action="walkover",
                expected_version=0,
                side=1,
                reason="Ausencia",
                award="sets_only",
            ).status_code
            == 200
        )
        child.refresh_from_db()
    assert (
        post(
            api,
            base + f"/matches/{child.number}",
            action="start",
            expected_version=child.version,
            court=court,
        ).status_code
        == 200
    )
    values = dict(
        key=str(uuid4()),
        action="correct",
        expected_version=3,
        sets=[[6, 3], [6, 3]],
        reason="Revisión del acta",
    )
    for _ in range(2):
        assert post(api, url, **values).status_code == 409
    assert CorrectionCase.objects.filter(match=first).count() == 1
    first.refresh_from_db()
    assert first.winner_id == first.right_id and first.version == 3


@pytest.mark.django_db
@pytest.mark.parametrize("reserve_slots", [False, True])
def test_group_ties_block_publication_until_documented(season, reserve_slots):
    api, _, comp, _ = season
    base = f"/api/v1/org/competitions/{comp.pk}"
    assert (
        post(
            api,
            base + "/groups",
            publish=True,
            minimum=6,
            preferred=4,
            seed=1,
            expected_version=0,
            qualifying=2,
            format_revision=comp.format_id,
        ).status_code
        == 201
    )
    matches = CompetitiveMatch.objects.filter(draw__competition=comp)
    reserved_ids = []
    if reserve_slots:
        positions = [[1,1], None, [2,1], None, [3,1], [1,2], [2,2], [3,2]]
        assert post(api, base + "/group-slots", positions=positions).status_code == 201
        reserved_ids = list(matches.filter(round__isnull=False).order_by("number").values_list("pk",flat=True))
        assert len(reserved_ids) == 5
    for match in matches.filter(group__isnull=False).order_by("number"):
        side = 0 if match.group == 1 and match.number == 2 else 1
        assert (
            post(
                api,
                base + f"/matches/{match.number}",
                action="walkover",
                side=side,
                expected_version=0,
                award="sets_only",
                reason="Incomparecencia ficticia",
            ).status_code
            == 200
        )
    draw = comp.draws.get()
    entries = draw.structure["groups"][0]["entries"]
    bracket = dict(
        seed=1,
        minimum=6,
        publish=True,
        expected_version=1,
        format_revision=comp.format_id,
    )
    assert post(api, base + "/bracket", **bracket).status_code == 400
    assert (
        post(
            api,
            base + "/groups/1/decision",
            entries=entries,
            reason="Decisión documentada",
        ).status_code
        == 200
    )
    assert draw.structure["knockout_format"] == comp.format_id
    changed_format = {**bracket, "format_revision": comp.format_id + 999}
    assert post(api, base + "/bracket", bye_entries=entries[:2], **changed_format).status_code == 400
    assert (
        post(api, base + "/bracket", bye_entries=entries[:2], **bracket).status_code
        == 201
    )
    assert matches.filter(round__isnull=False).count() == 5
    if reserve_slots:
        assert reserved_ids == list(matches.filter(round__isnull=False).order_by("number").values_list("pk",flat=True))


@pytest.mark.django_db
def test_open_case_prevents_consolidation_and_admin_can_ratify(season):
    from apps.tournaments.models import CorrectionCase

    api, owner, _, comp = season
    base = f"/api/v1/org/competitions/{comp.pk}"
    ids = [p["id"] for p in api.get(base + "/group-preview").json()["pairs"]]
    assert (
        post(
            api,
            base + "/bracket",
            seed=7,
            minimum=2,
            publish=True,
            expected_version=0,
            format_revision=comp.format_id,
            bye_entries=ids[:2],
        ).status_code
        == 201
    )
    for match in CompetitiveMatch.objects.filter(draw__competition=comp).order_by(
        "number"
    ):
        match.refresh_from_db()
        assert (
            post(
                api,
                base + f"/matches/{match.number}",
                action="walkover",
                expected_version=match.version,
                side=1,
                award="sets_only",
                reason="Prueba",
            ).status_code
            == 200
        )
    case = CorrectionCase.objects.create(
        match=match,
        key=uuid4(),
        version=match.version,
        proposed={"sets": []},
        reason="Revisión",
        actor=owner,
    )
    assert post(api, base + "/finish").status_code == 400
    url = f"/api/v1/admin/result-corrections/{case.pk}/uphold"
    assert post(api, url, reason="Ratificación").status_code == 403
    api.force_login(User.objects.get(dev_alias="admin"))
    assert post(api, url, reason="Ratificación con acta").status_code == 200
    api.force_login(owner)
    assert post(api, base + "/finish").status_code == 200
