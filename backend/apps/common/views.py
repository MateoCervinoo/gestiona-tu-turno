from uuid import uuid4

from django.db import DatabaseError, connection
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.views import exception_handler


def error(status, code, message):
    return JsonResponse(
        {
            "code": code,
            "message": message,
            "field_errors": {},
            "correlation_id": str(uuid4()),
        },
        status=status,
    )


def handle_exception(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    return error(response.status_code, "request_error", "Solicitud rechazada.")


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return error(503, "unavailable", "Servicio temporalmente indisponible.")
    return JsonResponse({"status": "ok"})


def missing(request, exception):
    return error(404, "not_found", "Ruta inexistente.")
