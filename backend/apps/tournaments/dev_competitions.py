from datetime import date
from uuid import NAMESPACE_URL, uuid5

from django.utils import timezone

from apps.accounts.models import Player, User
from apps.registrations.dev_scenario import seed_registration_tournament
from apps.registrations.models import Entry, Participant, Review

from .models import Publication
from .views import snapshot


def seed_competitions(accounts):
    key = uuid5(NAMESPACE_URL, "padelid.local/phase5/groups-and-bracket")
    if Publication.objects.filter(key=key).exists():
        return
    seed_registration_tournament(
        accounts["admin"], key=key, name="Copa de grupos y llaves de prueba"
    )
    publication = Publication.objects.get(key=key)
    tournament = publication.tournament
    tournament.state = "REGISTRATION_CLOSED"
    tournament.save(update_fields=["state"])
    now = timezone.now()
    owner = accounts["organizador-1"]
    competitions = list(tournament.competitions.order_by("pk"))
    for group_index, (comp, count) in enumerate(
        zip(competitions, (11, 6), strict=True)
    ):
        comp.capacity = count
        comp.save(update_fields=["capacity"])
        for n in range(count):
            entry = Entry.objects.create(
                publication=publication,
                agreed_publication=publication,
                competition=comp.pk,
                creator=owner,
                expires_at=now,
                submitted_at=now,
                state="CONFIRMED",
            )
            for side in range(2):
                index = n * 2 + side
                if group_index == 0 and index < 4:
                    player = accounts[f"jugador-{index + 1}"].player
                else:
                    alias = f"pareja-f5-{group_index}-{index}"
                    user = User.objects.create_user(alias + "@dev.example.invalid")
                    user.verified_at = now
                    user.save(update_fields=["verified_at"])
                    player = Player.objects.create(
                        user=user,
                        first_name="Deportista",
                        last_name=f"Ficticio {group_index}-{index}",
                        birth_date=date(2000, 1, 1),
                        gender=accounts["jugador-1"].player.gender,
                        category=comp.category,
                    )
                Participant.objects.create(
                    entry=entry,
                    player=player,
                    email=player.user.email,
                    consented_at=now,
                )
            Review.objects.create(
                entry=entry, actor=owner, action="approve", reason="Escenario ficticio"
            )
    publication.snapshot = snapshot(tournament)
    publication.save(update_fields=["snapshot"])


def seed_played_competition(accounts):
    """Escenario adicional jugado, independiente del torneo destinado al armado."""
    from dataclasses import asdict

    from .bracket import knockout_rounds
    from .group_draw import draw_groups, round_robin
    from .match_results import capture_participants
    from .models import CompetitionFinish, CompetitiveMatch, DrawRevision
    from .standings import played_outcome, walkover

    key = uuid5(NAMESPACE_URL, "padelid.local/phase5/played")
    if Publication.objects.filter(key=key).exists():
        return
    seed_registration_tournament(
        accounts["admin"], key=key, name="Copa de resultados de prueba"
    )
    source = Publication.objects.get(
        key=uuid5(NAMESPACE_URL, "padelid.local/phase5/groups-and-bracket")
    )
    publication = Publication.objects.get(key=key)
    tournament = publication.tournament
    tournament.state = "REGISTRATION_CLOSED"
    tournament.save(update_fields=["state"])
    actor = accounts["organizador-1"]
    now = timezone.now()
    court = tournament.windows.first().court
    for index, (comp, old) in enumerate(
        zip(
            tournament.competitions.order_by("pk"),
            source.tournament.competitions.order_by("pk"),
            strict=True,
        )
    ):
        entries = []
        for original in Entry.objects.filter(
            publication=source, competition=old.pk
        ).order_by("pk"):
            entry = Entry.objects.create(
                publication=publication,
                agreed_publication=publication,
                competition=comp.pk,
                state="CONFIRMED",
                submitted_at=now,
                expires_at=now,
                creator=actor,
            )
            for m in original.participants.all():
                Participant.objects.create(
                    entry=entry, player=m.player, email=m.email, consented_at=now
                )
            Review.objects.create(
                entry=entry, actor=actor, action="approve", reason="Escenario ficticio"
            )
            entries.append(entry.pk)
        comp.capacity = len(entries)
        comp.save(update_fields=["capacity"])

        def revision(match, state, score, reason=""):
            match.version += 1
            match.state = state
            match.save()
            match.revisions.create(
                key=uuid5(key, f"{index}/{match.number}/{match.version}"),
                actor=actor,
                version=match.version,
                state=state,
                score=score,
                reason=reason,
            )

        def result(match, state, sets, outcome, reason="", **extra):
            match.ended_at = now
            match.winner_id = outcome.winner
            revision(
                match,
                state,
                {"sets": sets, "outcome": asdict(outcome), **extra},
                reason,
            )

        def start(match):
            capture_participants(match)
            match.started_at = now
            match.court = court
            revision(match, "IN_PROGRESS", {"sets": []})

        if index == 0:
            groups = draw_groups(entries, 4, 42)
            structure = {
                "mode": "groups",
                "seed": 42,
                "algorithm_version": 1,
                "qualifying": 2,
                "minimum": 6,
                "groups": [
                    {"number": n, "entries": g, "matches": round_robin(g)}
                    for n, g in enumerate(groups, 1)
                ],
            }
            draw = DrawRevision.objects.create(
                competition=comp,
                version=1,
                published=True,
                structure=structure,
                key=uuid5(key, "groups"),
                actor=actor,
            )
            number = 0
            for g in structure["groups"]:
                for i, (left, right) in enumerate(g["matches"]):
                    number += 1
                    match = CompetitiveMatch.objects.create(
                        draw=draw,
                        number=number,
                        group=g["number"],
                        format=comp.format,
                        state="READY",
                        left_id=left,
                        right_id=right,
                    )
                    if number == 4:
                        result(
                            match,
                            "WALKOVER",
                            [],
                            walkover(left, right, "sets_only"),
                            "Incomparecencia ficticia",
                            award="sets_only",
                        )
                    elif number <= 3 or number in (5, 6, 7):
                        start(match)
                        if number == 5:
                            score = played_outcome(
                                [left, right],
                                [(6, 4)],
                                comp.format.parameters,
                                retired=0,
                                unfinished=(1, 2),
                            )
                            result(
                                match,
                                "RETIRED",
                                [[6, 4]],
                                score,
                                "Lesión ficticia",
                                unfinished=[1, 2],
                            )
                        elif number in (6, 7):
                            revision(match, "IN_PROGRESS", {"sets": [[6, 4]]})
                            if number == 6:
                                revision(
                                    match,
                                    "SUSPENDED",
                                    {"sets": [[6, 4]]},
                                    "Suspensión ficticia",
                                )
                        else:
                            sets = [[4, 6], [4, 6]] if i == 1 else [[6, 4], [6, 4]]
                            result(
                                match,
                                "FINISHED",
                                sets,
                                played_outcome(
                                    [left, right], sets, comp.format.parameters
                                ),
                            )
        else:
            positions = [
                entries[0],
                None,
                entries[1],
                entries[2],
                entries[3],
                None,
                entries[4],
                entries[5],
            ]
            draw = DrawRevision.objects.create(
                competition=comp,
                version=1,
                published=True,
                actor=actor,
                structure={"mode": "knockout", "positions": positions},
                key=uuid5(key, "bracket"),
            )
            winners = {}
            for stage, ties in enumerate(knockout_rounds(positions), 1):
                for tie in ties:
                    slots = {}
                    for name, slot in (("left", tie.left), ("right", tie.right)):
                        if slot.origin == "winner":
                            previous = winners[slot.identifier]
                            slots[name + "_source"] = previous
                            slots[name + "_id"] = previous.winner_id
                        else:
                            slots[name + "_id"] = slot.identifier
                    match = CompetitiveMatch.objects.create(
                        draw=draw,
                        number=tie.identifier,
                        round=stage,
                        format=comp.format,
                        state="READY",
                        **slots,
                    )
                    start(match)

                    def outcome(sets):
                        return played_outcome(
                            [match.left_id, match.right_id],
                            sets,
                            comp.format.parameters,
                        )

                    sets = [[6, 3], [7, 5]]
                    result(match, "FINISHED", sets, outcome(sets))
                    if tie.identifier == 1:
                        sets = [[6, 4], [7, 5]]
                        result(
                            match,
                            "FINISHED",
                            sets,
                            outcome(sets),
                            "Corrección ficticia de games",
                        )
                    winners[tie.identifier] = match
            CompetitionFinish.objects.create(
                competition=comp,
                actor=actor,
                champion_id=match.left_id,
                runner_up_id=match.right_id,
            )
    publication.snapshot = snapshot(tournament)
    publication.save(update_fields=["snapshot"])


def seed_injury_example(accounts):
    from .models import CompetitiveMatch, Replacement

    key = uuid5(NAMESPACE_URL, "padelid.local/phase5/injury-example")
    if Replacement.objects.filter(key=key).exists():
        return
    publication = Publication.objects.get(
        key=uuid5(NAMESPACE_URL, "padelid.local/phase5/played")
    )
    match = CompetitiveMatch.objects.filter(
        draw__competition__tournament=publication.tournament, state="RETIRED", number=5
    ).first()
    if not match:
        return
    member, partner = match.left.participants.order_by("pk")
    if member.replacements.exists():
        return
    now = timezone.now()
    incoming = accounts["multirrol"].player
    Replacement.objects.create(
        key=key,
        competition=match.draw.competition,
        actor=accounts["organizador-1"],
        member=member,
        outgoing=member.player,
        incoming=incoming,
        partner=partner.player,
        reason="Lesión ficticia entre partidos",
        partner_consent=now,
        incoming_consent=now,
        fiscal_required=True,
        fiscal=accounts["fiscal-1"],
        applied_at=now,
    )
