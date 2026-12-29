from datetime import date, datetime
from uuid import UUID

from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import CatalogValue
from apps.common.views import error
from apps.organizations.models import Grant, Organization, TournamentScope
from apps.organizations.views import active

from .configuration import General, check_windows, configure
from .models import (
    Club,
    Court,
    Publication,
    PublishedWindow,
    Tournament,
    TournamentChange,
)
from .rules import RuleData, current_rules
from .venues import ClubData


def organizations(user):
    grants = active(user)
    if grants.filter(kind=Grant.Kind.ADMIN).exists():
        return Organization.objects.all()
    if not grants.filter(kind=Grant.Kind.ORGANIZER).exists():
        return Organization.objects.none()
    return Organization.objects.filter(pk__in=grants.filter(kind=Grant.Kind.MEMBERSHIP).values("organization"))


def deadline(tournament):
    if hasattr(tournament, "latest_snapshot"):
        latest = tournament.latest_snapshot
    else:
        latest = tournament.publications.order_by("-pk").values_list("snapshot", flat=True).first()
    value = latest and latest.get("closes_at")
    return datetime.fromisoformat(value) if value else None


def effective_state(tournament):
    close = deadline(tournament) if tournament.state == "REGISTRATION_OPEN" else None
    if close and timezone.now() >= close:
        return "REGISTRATION_CLOSED"
    return tournament.state


def snapshot(tournament):
    org = tournament.scope.organization
    return {
        "id": tournament.pk, **General(tournament).data, "organization": {"id": org.pk, "name": org.name},
        "windows": [{
            "court": w.court_id, "court_name": w.court.name, "club": w.court.club_id,
            "club_name": w.court.club.name, "map_url": w.court.club.map_url, "start": w.start.isoformat(), "end": w.end.isoformat(),
        } for w in tournament.windows.select_related("court__club").order_by("start", "pk")],
        "competitions": [{
            "id": c.pk, "division": RuleData(c.division).data, "format": RuleData(c.format).data,
            "category": {"id": c.category_id, "label": c.category.label}, "capacity": c.capacity,
            "price_override": c.price_override,
            "effective_price": tournament.price_minor if c.price_override is None else c.price_override,
        } for c in tournament.competitions.select_related("division__rule", "format__rule", "category").order_by("pk")],
    }


class Options(APIView):
    def get(self, request):
        orgs = organizations(request.user)
        if not orgs.exists():
            raise PermissionDenied
        return Response({
            "admin": active(request.user).filter(kind=Grant.Kind.ADMIN).exists(),
            "organizations": list(orgs.values("id", "name")),
            "categories": list(CatalogValue.objects.filter(active=True, kind="category").order_by("position").values("id", "label")),
            "clubs": ClubData(Club.objects.filter(active=True).prefetch_related("openings", "courts"), many=True).data,
            "rules": RuleData(current_rules().filter(active=True), many=True).data,
        })


class Intervention(serializers.Serializer):
    reason = serializers.CharField(max_length=500, error_messages={
        "required": "Indicá por qué intervenís como administrador.",
        "blank": "Indicá por qué intervenís como administrador.",
    })


class Manage(APIView):
    def get(self, request, pk=None):
        rows = Tournament.objects.filter(scope__organization__in=organizations(request.user))
        if pk is not None:
            t = get_object_or_404(rows, pk=pk)
            return Response({**snapshot(t), "version": t.version, "state": effective_state(t)})
        return Response([{"id": t.pk, "name": t.name, "version": t.version, "state": effective_state(t)}
                         for t in rows.order_by("name", "pk")])

    @transaction.atomic
    def post(self, request, pk=None, command=None):
        orgs = organizations(request.user)
        reason = ""
        if active(request.user).filter(kind=Grant.Kind.ADMIN).exists():
            intervention = Intervention(data=request.data)
            intervention.is_valid(raise_exception=True)
            reason = intervention.validated_data["reason"]
        if pk is None:
            org_id = serializers.IntegerField(min_value=1).run_validation(request.data.get("organization"))
            org = get_object_or_404(orgs, pk=org_id)
            data = General(data=request.data)
            data.is_valid(raise_exception=True)
            scope = TournamentScope.objects.create(organization=org)
            t = data.save(id=scope.pk, scope=scope)
            TournamentChange.objects.create(tournament=t, actor=request.user, command="create", reason=reason, version=t.version)
            return Response({"id": t.pk, "version": t.version}, status=201)
        t = get_object_or_404(Tournament.objects.select_for_update().filter(scope__organization__in=orgs), pk=pk)
        if command == "publish":
            try:
                key = UUID(str(request.data.get("key")))
            except ValueError:
                raise serializers.ValidationError({"key": "Se requiere UUID de publicación."})
            previous = t.publications.filter(key=key).first()
            if previous:
                return Response({"id": t.pk, "version": previous.version})
        if t.version != request.data.get("expected_version"):
            return error(409, "stale_version", "El torneo cambió. Usá «Recargar versión guardada» y revisá los datos antes de volver a guardar.")
        state = effective_state(t)
        started = t.published_windows.filter(start__lte=timezone.now()).exists()
        if command in ("configure", "publish") and t.competitions.filter(draws__published=True).exists():
            return error(409, "configuration_locked", "La estructura competitiva ya fue publicada.")
        if command in ("configure", "publish") and started:
            return error(409, "configuration_locked", "Ya comenzó la primera franja publicada. La configuración del torneo está cerrada.")
        if command == "configure":
            data = General(t, data=request.data.get("general", {}), partial=True)
            data.is_valid(raise_exception=True)
            data.save()
            if "windows" in request.data or "competitions" in request.data:
                configure(t, request.data)
        elif command == "publish":
            if not t.windows.exists() or not t.competitions.exists():
                raise serializers.ValidationError("Seleccioná al menos una cancha y una competencia.")
            windows = list(t.windows.select_related("court__club"))
            if any(w.start <= timezone.now() for w in windows):
                raise serializers.ValidationError({"windows": "Las ventanas deben comenzar después de la publicación."})
            list(Court.objects.select_for_update().filter(pk__in=[w.court_id for w in windows]).order_by("pk"))
            check_windows(t, [{"court": w.court, "start": w.start, "end": w.end} for w in windows])
            rules = current_rules().filter(active=True)
            if any(not w.court.active or not w.court.club.active for w in windows) or any(
                not c.category.active or not rules.filter(pk=c.division_id).exists() or not rules.filter(pk=c.format_id).exists()
                for c in t.competitions.select_related("category")
            ):
                raise serializers.ValidationError("Revisá las selecciones inactivas o desactualizadas.")
            t.published_windows.all().delete()
            PublishedWindow.objects.bulk_create([
                PublishedWindow(tournament=t, court_id=w.court_id, start=w.start, end=w.end) for w in windows
            ])
            from apps.registrations.revisions import publication_changed

            publication = Publication.objects.create(tournament=t, key=key, version=t.version + 1, actor=request.user, snapshot=snapshot(t))
            publication_changed(publication)
            t.state = "PUBLISHED" if state == "DRAFT" else state
        elif command == "open" and state == "PUBLISHED" and (not deadline(t) or deadline(t) > timezone.now()):
            t.state = "REGISTRATION_OPEN"
        elif command == "close" and state == "REGISTRATION_OPEN":
            t.state = "REGISTRATION_CLOSED"
        else:
            message = ("Para abrir la inscripción, el torneo debe estar publicado y el plazo de cierre vigente."
                       if command == "open" else "Solo se puede cerrar una inscripción abierta.")
            return error(409, "invalid_transition", message)
        t.version += 1
        t.save()
        TournamentChange.objects.create(tournament=t, actor=request.user, command=command, reason=reason, version=t.version)
        return Response({"id": t.pk, "version": t.version, "state": effective_state(t)})


class Explorer(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk=None):
        latest = Publication.objects.filter(tournament=OuterRef("pk")).order_by("-pk")
        rows = Tournament.objects.exclude(state="DRAFT").annotate(
            latest_snapshot=Subquery(latest.values("snapshot")[:1])
        ).order_by("name", "pk")
        if pk is not None:
            t = get_object_or_404(rows, pk=pk)
            return Response({**t.latest_snapshot, "state": effective_state(t)})
        filters = request.query_params
        page = serializers.IntegerField(min_value=1).run_validation(filters.get("page", 1))
        if filters.get("date"):
            try:
                date.fromisoformat(filters["date"])
            except ValueError:
                raise serializers.ValidationError({"date": "Fecha inválida."})
        matches = []
        facets = {"club": {}, "category": {}, "division": {}}
        for t in rows:
            item = t.latest_snapshot
            for window in item["windows"]:
                facets["club"][window["club"]] = window["club_name"]
            for entry in item["competitions"]:
                facets["category"][entry["category"]["id"]] = entry["category"]["label"]
                facets["division"][entry["division"]["rule"]] = entry["division"]["label"]
            if filters.get("date") and filters["date"] not in item["dates"]:
                continue
            if filters.get("club") and not any(str(w["club"]) == filters["club"] for w in item["windows"]):
                continue
            if not any(
                (not filters.get("category") or str(c["category"]["id"]) == filters["category"])
                and (not filters.get("division") or str(c["division"]["rule"]) == filters["division"])
                for c in item["competitions"]
            ):
                continue
            matches.append({**item, "state": effective_state(t)})
        return Response({"filters": {k: [{"id": n, "label": v} for n, v in options.items()] for k, options in facets.items()},
                         "count": len(matches), "results": matches[(page - 1) * 20:page * 20]})
