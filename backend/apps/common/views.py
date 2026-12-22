from uuid import uuid4

from django.db import DatabaseError, connection
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.views import exception_handler


def error(status, code, message, fields=None):
    return JsonResponse(
        {
            "code": code,
            "message": message,
            "field_errors": fields or {},
            "correlation_id": str(uuid4()),
        },
        status=status,
    )


def handle_exception(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, ValidationError) and isinstance(response.data, list):
        return error(400, "validation_error", "Revisá los datos del formulario.", {"non_field_errors": response.data})
    if response.status_code == 400 and isinstance(response.data, dict):
        return error(400, "validation_error", "Revisá los datos del formulario.", response.data)
    messages = {
        403: "Sin permisos o sesión vencida.", 404: "Recurso no disponible.",
        429: "Demasiados intentos. Intentá más tarde.",
    }
    return error(response.status_code, "request_error", messages.get(response.status_code, "Solicitud rechazada."))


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


def csrf_failure(request, reason=""):
    return error(403, "csrf_failed", "Actualizá la página antes de volver a enviar.")
