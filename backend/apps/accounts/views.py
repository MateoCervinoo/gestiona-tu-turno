from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.common.views import error
from apps.organizations.context import context, matches

from .links import consume_link, issue_link
from .models import AccountLink, User


class EmailInput(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class Credentials(EmailInput):
    password = serializers.CharField(trim_whitespace=False, max_length=1024)


class LinkInput(serializers.Serializer):
    token = serializers.CharField(max_length=128)
    password = serializers.CharField(trim_whitespace=False, max_length=1024)


class AccountThrottle(SimpleRateThrottle):
    rate = "30/min"
    scope = "account"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


@method_decorator([never_cache, csrf_protect], name="dispatch")
class AccountView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AccountThrottle]


class SessionView(AccountView):
    def get_throttles(self):
        # La lectura de contexto acompaña la navegación y no consume intentos de acceso.
        return [] if self.request.method == "GET" and self.request.user else super().get_throttles()

    def get(self, request):
        access = context(request.user) if request.user else None
        selected = access.selected if access else None
        if selected and "active_context" not in request.session:
            request.session["active_context"] = {key: selected[key] for key in ("role", "organization")}
        return JsonResponse({
            "choices": access.choices if access else [],
            "active": selected,
            "email": request.user.email if request.user else None,
            "csrf": get_token(request),
            "admin": bool(selected and selected["role"] == "admin"),
        })

    def post(self, request):
        form = Credentials(data=request.data)
        form.is_valid(raise_exception=True)
        user = authenticate(
            request, email=form.validated_data["email"].lower(),
            password=form.validated_data["password"],
        )
        if user is None:
            return error(403, "invalid_credentials", "Revisá tus credenciales.")
        login(request, user)
        return self.get(request)

    def patch(self, request):
        if not request.user or not isinstance(request.data, dict):
            return error(403, "context_denied", "Contexto no autorizado.")
        selected = next((item for item in context(request.user).choices
                         if matches(item, request.data)), None)
        if selected is None:
            return error(403, "context_denied", "Contexto no autorizado.")
        preference = {key: selected[key] for key in ("role", "organization")}
        request.user.last_context = request.user.session_context = preference
        request.user.save(update_fields=["last_context"])
        request.session["active_context"] = preference
        return self.get(request)

    def delete(self, request):
        logout(request)
        return JsonResponse({"email": None, "csrf": get_token(request)})


class RecoveryView(AccountView):
    def post(self, request):
        form = EmailInput(data=request.data)
        form.is_valid(raise_exception=True)
        user = User.objects.filter(
            email=form.validated_data["email"].lower()
        ).first()
        if user and (user.is_active or hasattr(user, "player")):
            purpose = AccountLink.Purpose.RECOVER if user.is_active else AccountLink.Purpose.ACTIVATE
            issue_link(user, purpose)
        return JsonResponse({"status": "accepted"}, status=202)


class ConsumeView(AccountView):
    def post(self, request, purpose):
        form = LinkInput(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            consume_link(purpose=purpose, **form.validated_data)
        except DjangoValidationError as exc:
            return error(400, "invalid_link_or_password", " ".join(exc.messages))
        return JsonResponse({"status": "ok"})
