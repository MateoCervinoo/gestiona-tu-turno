import os

from django.conf import settings
from django.contrib.auth import authenticate, login
from django.http import Http404, JsonResponse

from apps.common.views import error

from .models import User
from .views import AccountView, SessionView

ALIASES = ("admin", "organizador-1", "organizador-2", "fiscal-1", "fiscal-2",
           "jugador-1", "jugador-2", "jugador-3", "jugador-4", "multirrol")


def enabled():
    return os.environ.get("DJANGO_SETTINGS_MODULE") == "config.settings.local" and getattr(settings, "ENABLE_DEV_TOOLS", False)


class DevAccounts(AccountView):
    def initial(self, request, *args, **kwargs):
        if not enabled() or request.get_host().split(":")[0] not in ("localhost", "127.0.0.1"):
            raise Http404
        super().initial(request, *args, **kwargs)

    def get(self, request):
        aliases = User.objects.filter(dev_alias__in=ALIASES, verified_at__isnull=False)
        return JsonResponse(list(aliases.order_by("dev_alias").values_list("dev_alias", flat=True)), safe=False)

    def post(self, request):
        alias = request.data.get("alias")
        if alias not in ALIASES:
            raise Http404
        email = f"{alias}@dev.example.invalid"
        password = getattr(settings, "DEV_ACCOUNT_PASSWORD", "")
        user = authenticate(request, email=email, password=password) if password else None
        if not user or user.dev_alias != alias:
            return error(403, "invalid_credentials", "Cuenta de prueba no disponible.")
        login(request, user)
        return SessionView.get(self, request)
