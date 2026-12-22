# RBAC y alcance de recursos

> Versión 1.1 · 21/12/2026

Autorización = rol activo + alcance + relación con recurso + estado + conflicto de interés. No confiar en rol seleccionado por UI. Denegar por defecto. A=admin global, O=organizador miembro autorizado de organización dueña, F=fiscal asignado, J=jugador autenticado, V=visitante. Admin puede ver y resolver casos excepcionales; no implica usar una sola cuenta compartida.
| Acción | A | O | F | J | V |
|---|---|---|---|---|---|
|Ver torneos/resultados publicados|sí|sí|sí|sí|sí|
|Ver perfiles deportivos registrados|sí|sí|sí|sí|no|
|Editar perfil propio|sí|sí|sí|sí|no|
|Asignar roles/membresías/fiscales|sí|no|no|no|no|
|Gestionar catálogos y clubes|sí|no|no|no|no|
|Crear/editar torneo propio|excepcional auditado|sí|no|no|no|
|Presentar inscripción|como jugador|asistida o propia|como jugador|propia|no|
|Confirmar participación|propia|propia|propia|propia|no|
|Aprobar edad/múltiple participación|excepcional|sí|no|no|no|
|Derivar a fiscal|excepcional|sí|no|no|no|
|Resolver caso deportivo|revisión excepcional|solo aprobación directa|asignado sin conflicto|no|no|
|Ver categoría validada/notas|sí|jugador vinculado a solicitud propia|caso asignado|no|no|
|Cambiar categoría validada|revisión|no|asignado autorizado|no|no|
|Crear/corregir notas internas|sí|vinculado|asignado|no|no|
|Cargar comprobante|excepcional|asistido|no|inscripción propia|no|
|Verificar transferencia|excepcional|sí|no|no|no|
|Ver comprobantes|sí|inscripción propia organización|no|propios; visibilidad compañero pendiente|no|
|Generar/publicar cronograma|excepcional|sí|no|no|no|
|Cargar/corregir resultado|excepcional|sí salvo dependencia disputada|no|no|no|
|Resolver corrección crítica|sí|solicita|no|no|no|
|Fusionar cuentas|sí|no|no|no|no|
|Solicitar revisión/baja|sí|propia|propia|propia|no|

Email/teléfono/fecha nacimiento no se exponen al público ni a otros jugadores; organizador solo lo necesario para gestión de inscripción, fiscal preferir edad calculada, no fecha exacta si innecesaria. Administrador asignado es responsable de tramitar acceso/rectificación; no confundir ocultación ordinaria con negar derechos. P02/P07 definen acceso histórico y retención. Prohibir auto-fiscalización incluso con múltiples roles; el organizador puede gestionar su inscripción pero no omitir fiscal independiente. Propuesta de seguridad adicional: otro miembro verifica su propio pago si disponible; pendiente de política. Cada endpoint filtra por alcance, incluidos archivos, búsquedas, exportaciones y notificaciones.

## Aplicación a v1.1
Los guards de React no conceden acceso. DRF aplica políticas y filtros por recurso en cada consulta y mutación; serializers públicos nunca incluyen campos privados.
