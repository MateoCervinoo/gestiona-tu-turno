from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import error

from .links import issue_link
from .models import AccountLink, CatalogValue, Player, User
from .views import AccountView


def adult(value):
    today = timezone.localdate()
    years = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
    if years < 18:
        raise serializers.ValidationError("Se requieren 18 años cumplidos.")
    return value


class Registration(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=254)
    gender = serializers.PrimaryKeyRelatedField(queryset=CatalogValue.objects.filter(kind="gender", active=True))
    birth_date = serializers.DateField(validators=[adult])

    class Meta:
        model = Player
        fields = ["email", "first_name", "last_name", "phone", "birth_date", "gender"]


class Register(AccountView):
    def post(self, request):
        data = Registration(data=request.data)
        data.is_valid(raise_exception=True)
        fields = dict(data.validated_data)
        email = fields.pop("email").strip().lower()
        try:
            with transaction.atomic():
                user = User.objects.select_for_update().filter(email=email).first()
                if user is None:
                    user = User.objects.create_user(email)
                elif user.is_active or Player.objects.filter(user=user).exists():
                    return Response({"status": "accepted"}, status=202)
                Player.objects.create(user=user, **fields)
                issue_link(user, AccountLink.Purpose.ACTIVATE)
        except IntegrityError:
            if not User.objects.filter(email__iexact=email).exists():
                raise
        return Response({"status": "accepted"}, status=202)


class Options(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        items = CatalogValue.objects.filter(active=True).order_by("position", "pk")
        return Response(list(items.values("id", "kind", "label")))


class ProfileData(serializers.ModelSerializer):
    category_label = serializers.CharField(source="category.label", read_only=True, default=None)
    category = serializers.PrimaryKeyRelatedField(
        queryset=CatalogValue.objects.filter(kind="category", active=True), allow_null=True
    )

    class Meta:
        model = Player
        fields = ["id", "first_name", "last_name", "category", "category_label", "photo"]


class Profile(APIView):
    def get(self, request, pk=None):
        if pk is None:
            player = get_object_or_404(Player, user=request.user)
        else:
            player = get_object_or_404(Player, pk=pk, user__verified_at__isnull=False)
        return Response(ProfileData(player).data)

    def patch(self, request):
        player = get_object_or_404(Player, user=request.user)
        form = ProfileData(player, data=request.data, partial=True)
        if set(request.data) - {"first_name", "last_name", "category", "photo"}:
            return error(403, "protected_field", "Campo protegido.")
        form.is_valid(raise_exception=True)
        form.save()
        return Response(form.data)
