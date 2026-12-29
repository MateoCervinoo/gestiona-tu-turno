"""Escenarios sintéticos, invocados exclusivamente por el comando local protegido."""

from datetime import date, timedelta
from uuid import NAMESPACE_URL, uuid5

from django.utils import timezone

from apps.accounts.models import Player, User
from apps.registrations.dev_scenario import seed_registration_tournament
from apps.registrations.models import Availability, Entry, Participant

from .group_draw import draw_groups, round_robin
from .models import (
    Club,
    CompetitiveMatch,
    Court,
    CourtWindow,
    Publication,
    PublishedWindow,
)
from .views import snapshot


def seed_schedules(accounts):
    actor = accounts["organizador-1"]
    for size in (8, 16, 24, 32):
        key = uuid5(NAMESPACE_URL, f"padelid.local/fase6/{size}")
        if Publication.objects.filter(key=key).exists():
            continue
        seed_registration_tournament(
            accounts["admin"], key=key, name=f"Programación de prueba · {size} parejas"
        )
        publication = Publication.objects.get(key=key)
        tournament = publication.tournament
        tournament.timezone = "America/Argentina/Cordoba"
        tournament.state = "REGISTRATION_CLOSED"
        first = tournament.windows.get()
        # Sedes, fechas y márgenes del fixture son exclusivos de estos ejemplos.
        courts = [first.court]
        if size > 8:
            club = Club.objects.create(
                name=f"Sede alternativa ficticia {size}", timezone=tournament.timezone
            )
            courts.extend(
                Court.objects.create(club=club, name=f"Cancha {i}") for i in (1, 2)
            )
        spans = [
            (first.start, first.end),
            (first.end + timedelta(hours=1), first.end + timedelta(hours=3)),
        ]
        spans += [
            (start + timedelta(days=2), end + timedelta(days=2))
            for start, end in list(spans)
        ]
        tournament.dates = sorted({start.date().isoformat() for start, _ in spans})
        tournament.save(update_fields=["dates", "timezone", "state"])
        from zoneinfo import ZoneInfo

        for club in {court.club for court in courts}:
            club.openings.all().delete()
            for start, end in spans:
                local = ZoneInfo(club.timezone)
                club.openings.create(
                    date=start.astimezone(local).date(),
                    start=start.astimezone(local).time(),
                    end=end.astimezone(local).time(),
                )
        for court in courts:
            for start, end in spans:
                for model in (CourtWindow, PublishedWindow):
                    model.objects.get_or_create(
                        tournament=tournament, court=court, start=start, end=end
                    )
        comps = list(tournament.competitions.order_by("pk"))
        players = []
        now = timezone.now()
        for index in range(size * 2):
            if index < 4:
                player = accounts[f"jugador-{index + 1}"].player
            else:
                user = User.objects.create_user(
                    f"agenda-{size}-{index}@dev.example.invalid"
                )
                player = Player.objects.create(
                    user=user,
                    first_name="Deportista",
                    last_name=f"Ficticio {size}-{index}",
                    birth_date=date(2000, 1, 1),
                    gender=players[0].gender,
                    category=comps[0].category,
                )
            players.append(player)
        for index, comp in enumerate(comps if size > 8 else comps[:1]):
            count = size // 2 if size > 8 else size
            comp.capacity = count
            comp.save(update_fields=["capacity"])
            entries = []
            for n in range(count):
                entry = Entry.objects.create(
                    publication=publication,
                    agreed_publication=publication,
                    competition=comp.pk,
                    state="CONFIRMED",
                    creator=actor,
                    submitted_at=now,
                    expires_at=now,
                )
                entries.append(entry.pk)
                for side in range(2):
                    pid = 2 * (index * count + n) + side
                    if index and n == 0 and side == 0:
                        pid = 0
                    player = players[pid]
                    member = Participant.objects.create(
                        entry=entry,
                        player=player,
                        email=player.user.email,
                        consented_at=now,
                    )
                    if n == 0:
                        Availability.objects.create(
                            participant=member,
                            actor=actor,
                            clubs=[courts[0].club_id],
                            blocks=[
                                {
                                    "index": 0,
                                    "status": "preferred"
                                    if side == 0
                                    else "impossible",
                                }
                            ],
                        )
            groups = [
                {"number": n, "entries": g, "matches": round_robin(g)}
                for n, g in enumerate(draw_groups(entries, 4, size), 1)
            ]
            draw = comp.draws.create(
                version=1,
                published=True,
                actor=actor,
                key=uuid5(key, str(index)),
                structure={
                    "mode": "groups",
                    "groups": groups,
                    "qualifying": 2,
                    "knockout_format": comp.format_id,
                },
            )
            number = 0
            for group in groups:
                for left, right in group["matches"]:
                    number += 1
                    CompetitiveMatch.objects.create(
                        draw=draw,
                        group=group["number"],
                        number=number,
                        left_id=left,
                        right_id=right,
                        format=comp.format,
                        state="READY",
                    )
            from .elimination import create_reserved_matches
            from .group_slots import validate_group_slots
            from .models import GroupSlotPlan

            ranked = [(g["number"], pos) for pos in (1, 2) for g in groups]
            bracket_size = 1 << (len(ranked) - 1).bit_length()
            byes = bracket_size - len(ranked)
            positions = [v for slot in ranked[:byes] for v in (slot, None)] + ranked[
                byes:
            ]
            rounds = validate_group_slots(groups, 2, positions)
            GroupSlotPlan.objects.create(draw=draw, positions=positions, actor=actor)
            create_reserved_matches(draw, rounds)
        publication.snapshot = snapshot(tournament)
        publication.save(update_fields=["snapshot"])


def seed_schedule_examples(accounts):
    """Usa los mismos comandos que el panel, solo sobre los torneos marcados del seed."""
    from .schedule_views import apply_schedule

    owner = accounts["organizador-1"]
    for size in (8, 16, 24, 32):
        key = uuid5(NAMESPACE_URL, f"padelid.local/fase6/{size}")
        tournament = Publication.objects.get(key=key).tournament
        if tournament.schedules.exists():
            continue
        windows = snapshot(tournament)["windows"]
        rules = [
            {
                "competition": c.pk,
                "phase": phase,
                "duration": 30,
                "rest": 0,
                "buffer": 0,
                "preparation": 0,
                "windows": windows,
            }
            for c in tournament.competitions.all()
            for phase in ("group", "knockout")
        ]
        clubs = {w["club"] for w in windows}
        config = {
            "rules": rules,
            "step": 30,
            "blocks": windows if size == 32 else [],
            "travel": [
                {"origin": a, "destination": b, "minutes": 20}
                for a in clubs
                for b in clubs
                if a != b
            ],
        }
        if size == 24:
            config["blocks"] = windows[1:]
        payload = {
            "action": "generate",
            "version": 0,
            "assignments": [],
            "settings": config,
        }

        def run(action):
            payload["action"] = action
            result = apply_schedule(tournament, owner, payload)
            if result.status_code != 200:
                raise ValueError(
                    f"No se pudo preparar el ejemplo ficticio de {size} parejas."
                )
            payload.update(
                version=result.data["version"],
                basis=result.data.get("basis"),
                assignments=result.data["assignments"],
            )
            return result.data

        draft = run("generate")
        if size != 8 or draft["pending"]:
            continue
        run("publish")
        # Tres incidentes de demostración desplazan un bloque libre por vez.
        # El servicio valida nuevamente el torneo completo antes de cada publicación.
        for reason in (
            "Demora de prueba",
            "Cancha fuera de servicio de prueba",
            "Lluvia de prueba",
        ):
            movable = max(payload["assignments"], key=lambda row: row["start"])
            from datetime import datetime

            old = datetime.fromisoformat(movable["start"])
            new = old + timedelta(minutes=1)
            if not any(
                w["court"] == movable["court"]
                and datetime.fromisoformat(w["start"]) <= new
                and new + timedelta(minutes=30) <= datetime.fromisoformat(w["end"])
                for w in windows
            ):
                break
            if reason != "Demora de prueba":
                config["blocks"].append(
                    {
                        "court": movable["court"],
                        "start": old.isoformat(),
                        "end": new.isoformat(),
                    }
                )
            movable["start"] = new.isoformat()
            payload["reason"] = reason
            run("save")
            run("publish")
