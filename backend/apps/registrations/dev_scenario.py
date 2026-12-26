from datetime import datetime, time, timedelta
from uuid import UUID

from django.utils import timezone

from apps.accounts.models import CatalogValue
from apps.organizations.models import Organization, TournamentScope
from apps.tournaments.models import (
    Club,
    Competition,
    Court,
    CourtWindow,
    Publication,
    PublishedWindow,
    RuleRevision,
    SportRule,
    Tournament,
)
from apps.tournaments.views import snapshot


def seed_registration_tournament(
    admin,
    *,
    key=UUID("74cffaa2-9d8b-456e-b6b5-dafba6ac9a15"),
    organization="org-1",
    name="Copa de prueba de inscripciones",
    price=0,
):
    if Publication.objects.filter(key=key, actor=admin).exists():
        return
    org = Organization.objects.get(dev_alias=organization)
    day = timezone.localdate() + timedelta(days=30)
    tournament = Tournament.objects.create(
        scope=TournamentScope.objects.create(organization=org),
        timezone="UTC",
        dates=[day.isoformat()],
        price_minor=price,
        currency="ARS",
        unit="pair",
        name=name,
        policy="Condiciones del escenario ficticio local.",
        state="REGISTRATION_OPEN",
    )
    club = Club.objects.create(name="Club ficticio de inscripciones", timezone="UTC")
    court = Court.objects.create(club=club, name="Cancha de prueba")
    start = datetime.combine(day, time(12), tzinfo=timezone.get_current_timezone())
    club.openings.create(date=day, start=time(12), end=time(18))
    for model in (CourtWindow, PublishedWindow):
        model.objects.create(
            tournament=tournament,
            court=court,
            start=start,
            end=start + timedelta(hours=6),
        )
    division = RuleRevision.objects.create(
        rule=SportRule.objects.create(kind="division"),
        actor=admin,
        label="Libre de prueba",
        parameters={"composition": "libre", "minimum_age": None, "maximum_age": None},
    )
    fmt = RuleRevision.objects.create(
        rule=SportRule.objects.create(kind="format"),
        actor=admin,
        label="Formato de prueba",
        parameters={
            "sets_to_win": 2,
            "games_per_set": 6,
            "tiebreak_points": 7,
            "deciding_supertiebreak_points": None,
        },
    )
    for category in CatalogValue.objects.filter(kind="category", active=True).order_by(
        "position"
    )[:2]:
        Competition.objects.create(
            tournament=tournament,
            category=category,
            division=division,
            format=fmt,
            capacity=1,
        )
    Publication.objects.create(
        tournament=tournament,
        actor=admin,
        version=1,
        snapshot=snapshot(tournament),
        key=key,
    )
