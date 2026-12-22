from django.urls import path

from apps.common.views import health, missing

urlpatterns = [path("health/", health), path("api/v1/health/", health)]
handler404 = missing
