from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.views import error

from .context import context
from .models import Grant, Organization, TournamentScope


def active(user):
    return context(user).scoped_grants()


def require_admin(user):
    if not active(user).filter(kind=Grant.Kind.ADMIN).exists():
        raise PermissionDenied


def visible(user):
    grants = active(user)
    if grants.filter(kind=Grant.Kind.ADMIN).exists():
        return Organization.objects.all()
    roles = set(grants.values_list("kind", flat=True))
    scopes = []
    if Grant.Kind.ORGANIZER in roles:
        scopes.append(Grant.Kind.MEMBERSHIP)
    if Grant.Kind.FISCAL in roles:
        scopes.append(Grant.Kind.ASSIGNMENT)
    return Organization.objects.filter(pk__in=grants.filter(kind__in=scopes).values("organization"))


def may_edit(user, organization):
    grants = active(user)
    return grants.filter(kind=Grant.Kind.ADMIN).exists() or (
        grants.filter(kind=Grant.Kind.ORGANIZER).exists()
        and grants.filter(kind=Grant.Kind.MEMBERSHIP, organization=organization).exists()
    )


class PublicOrganization(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        fields = Organization.objects.values("id", "name", "description", "logo_url")
        return Response(get_object_or_404(fields, pk=pk))


class OrganizationData(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ["id", "name", "description", "contact_email", "phone", "logo_url"]


@method_decorator(never_cache, name="dispatch")
class Organizations(APIView):
    def get(self, request):
        organizations = visible(request.user).order_by("pk")
        return Response([
            {**OrganizationData(org).data, "can_edit": may_edit(request.user, org)}
            for org in organizations
        ])

    def post(self, request):
        require_admin(request.user)
        data = OrganizationData(data=request.data)
        data.is_valid(raise_exception=True)
        data.save()
        return Response(data.data, status=201)


class OrganizationDetail(APIView):
    def patch(self, request, pk):
        org = get_object_or_404(visible(request.user), pk=pk)
        if not may_edit(request.user, org):
            raise PermissionDenied
        data = OrganizationData(org, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        data.save()
        return Response(data.data)


class GrantInput(serializers.Serializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    kind = serializers.ChoiceField(choices=Grant.Kind.choices)
    organization = serializers.PrimaryKeyRelatedField(queryset=Organization.objects.all(), required=False)
    reason = serializers.CharField(max_length=500)

    tournament = serializers.PrimaryKeyRelatedField(queryset=TournamentScope.objects.all(), required=False)

    def validate(self, attrs):
        if "tournament" in attrs:
            if attrs["kind"] != Grant.Kind.ASSIGNMENT or "organization" in attrs:
                raise serializers.ValidationError("La asignación requiere un único alcance.")
            return attrs
        scoped = attrs["kind"] in (Grant.Kind.MEMBERSHIP, Grant.Kind.ASSIGNMENT)
        if scoped != ("organization" in attrs):
            raise serializers.ValidationError("Alcance institucional inválido.")
        return attrs


class Grants(APIView):
    def get(self, request):
        require_admin(request.user)
        grants = Grant.objects.filter(revoked_at=None).order_by("pk")
        return Response(list(grants.values("id", "kind", "user_id", "organization_id", "tournament_id")))

    def post(self, request):
        require_admin(request.user)
        data = GrantInput(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                grant = Grant.objects.create(granted_by=request.user, **data.validated_data)
        except IntegrityError:
            return error(409, "grant_conflict", "La concesión ya está activa.")
        return Response({"id": grant.pk}, status=201)


class Reason(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class Revoke(APIView):
    @transaction.atomic
    def post(self, request, pk):
        require_admin(request.user)
        data = Reason(data=request.data)
        data.is_valid(raise_exception=True)
        grant = get_object_or_404(Grant.objects.select_for_update(), pk=pk)
        if grant.revoked_at is None:
            grant.revoked_at = timezone.now()
            grant.revoked_by = request.user
            grant.revocation_reason = data.validated_data["reason"]
            grant.save(update_fields=["revoked_at", "revoked_by", "revocation_reason"])
        return Response(status=204)


class Directory(APIView):
    def post(self, request):
        require_admin(request.user)
        email = str(request.data.get("email", "")).strip().lower()
        users = User.objects.filter(email=email, verified_at__isnull=False)
        return Response(list(users.values("id", "email", "player__id")))
