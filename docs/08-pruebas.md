# Plan de pruebas y trazabilidad

> Versión 1.1 · 21/12/2026

Pruebas unitarias para reglas puras; integración PostgreSQL real (no SQLite para locks/constraints); E2E Playwright por roles; operación y restore. Fixtures sin PII real. Cada fase exige tests positivos y negativos, lint y migraciones reproducibles.
| ID | Requisito/regla | Escenario y resultado esperado |
|---|---|---|
|TC01|RF01/RN01|Token vencido/reutilizado no activa; menor de 18 rechazado; email duplicado normalizado|
|TC02|RF03/RN02|Jugador se asigna fiscal: denegado; revocar membresía corta acceso inmediato|
|TC03|RF04/RN16|Organizador A consulta/edita torneo, notas o archivo de B: denegado sin fuga|
|TC04|RF05/RN03|Desactivar categoría no altera historial; formato versionado conserva partidos anteriores|
|TC05|RF07|Libre 3–7 y femenino 3–5 produce 8; override persiste al cambiar precio general|
|TC06|RF09/RN04|Autoinvitarse o confirmar por tercero falla; invitación caduca y notifica una vez|
|TC07|RF10/RN05|Mixto incompatible bloqueado; +40 con jugador de 35 requiere excepción; edad en inicio|
|TC08|RF12/RN05|Organizador jugador no confirma deportivamente sin fiscal independiente; fiscal propio denegado|
|TC09|RF12/RN06|Rechazo propone otra competencia; ambos reconfirman; global no cambia automáticamente|
|TC10|RF13/RN07|Dos transacciones compiten por último cupo: una sola reserva; promoción FIFO elegible|
|TC11|RF14/RN08|Dos pagos parciales: solo verificados suman; duplicado no duplica saldo; por persona multiplica por dos|
|TC12|RF14/RN09|Pago tardío se registra sin recuperar cupo; exceso a revisión; cambio precio no altera deuda|
|TC13|RF15/RN10|Sustituto no hereda partidos previos; lesión durante partido bloqueada hasta política P05|
|TC14|RF16/RN11|11 parejas -> 3/4/4; 5 sin partición -> conflicto; sin cruces duplicados; bye no cuenta como victoria jugada|
|TC15|RF16/RN12|Empate de 2 aplica directo válido; de 3 no; empate total requiere decisión registrada|
|TC16|RF18/RN13|Marcador inválido o set extra rechazado; set parcial no avanza cuadro; final válido avanza una vez|
|TC17|RF17/RN14|Solape cancha o jugador (incluyendo otras competencias/sedes) impide publicar; horarios imposibles respetados|
|TC18|RF17/RN14|Motor sin solución entrega parcial y motivos; modificación manual pasa validador; versión obsoleta da conflicto|
|TC19|RF18/RN13|Corrección previa a siguiente partido recalcula; si descendiente inició exige admin|
|TC20|RF18/RN15|Suspender conserva versión; reinicio motivado no borra historial; WO no se inventa score|
|TC21|RF19/RN16|Visitante ve resultado pero no perfil privado; jugador no recibe categoría validada ni notas (HTML/JSON/export)|
|TC22|RF20/RN16|Reintentos outbox no duplican eventos; caída correo no revierte inscripción; link WhatsApp no implica envío|
|TC23|RF21/RN01|Fusionar cuentas con participación conflictiva bloquea y pide resolución; conserva historial|
|TC24|RF21/RN16|Corrección nota crea versión y registra actor/motivo; logs sin tokens ni comprobantes|
|TC25|RNF03|CSRF, sesión expirada, rate limit, autorización de archivo, MIME/tamaño inválido|
|TC26|RNF04|Repetir comando idempotente no crea pago, reserva o clasificación doble|
|TC27|RNF05|Carga propuesta 30 concurrentes; medir p95, errores y uso CPU/RAM, no prometer SLA|
|TC28|RNF06|Restaurar BD al punto elegido y archivos, medir RPO/RTO; revisar consistencia de partidos/pagos|
|TC29|RF11|Preferencia sede blanda vs horario imposible duro; cambio tras envío por organizador (P02)|
|TC30|RF10|Segunda competencia requiere autorización; generador evita incompatibilidad|

P03–P06: tests dependientes de política se marcan explícitamente pendientes; no hacerlos pasar con reglas inventadas. Criterio de lanzamiento: flujos E2E exitosos y de error, sin incidentes críticos de permisos/pagos/cupos, restauración ensayada, prueba de torneo ficticio de principio a fin, políticas deportivas aprobadas, privacidad y términos revisados, runbook disponible.

## Pruebas técnicas adicionales v1.1 (no sustituyen TC01–30)
- TEC01: React consume health y presenta estados carga/éxito/error; build y typecheck pasan.
- TEC02: peticiones mutables sin CSRF válido rechazadas; sesión expirada no permite acceso privado; logout limpia caché.
- TEC03: esquema OpenAPI y cliente TS compatibles; errores API JSON, incluso rutas inexistentes; fallback SPA no captura API.
- TEC04: cambio de organización/rol no muestra caché anterior; acceso directo a URL privada no evade permisos.
- TEC05: polling respeta versión del resultado, termina al desmontar y no mezcla marcadores de partidos.
- TEC06: producción sirve build estático, no dev server; secrets ausentes del bundle; prueba de rutas profundas y assets.


## Evidencia de Fase 3

- TC06, TC07 y TC30 · tests/test_registrations.py y tests/test_registration_age.py cubren consentimiento, caducidad, composición, edad a fecha local, excepción motivada y participación adicional con bloques posibles.
- TC08–09 · Casos independientes, prohibición de autofiscalizar, notas versionadas, privacidad, apelación y consentimiento de cambio de competencia, incluido el registro individual por WhatsApp.
- TC10 · Dos conexiones PostgreSQL compiten por el último lugar. Una prueba adicional aprueba en orden inverso y verifica la promoción por presentación original. La republicación conserva el cupo ocupado y requiere ambas aceptaciones.
- TC29 · Preferencias individuales y solicitud tramitada por organizador, incluso con edición directa bloqueada. Vitest comprueba la acción habilitada según el corte. Playwright recorre dos consentimientos, disponibilidad y aprobación con sesiones independientes.

### Fase 6
TC17/18/29/30 se verifican en test_scheduling.py, test_schedule_workflow.py y test_schedule_performance.py. Cubren la frontera local de Córdoba, separación por sede, descanso más traslado, recursos discontinuos, propuestas completas y parciales, cortes de búsqueda, participante potencial, concurrencia de publicación y visibilidad pública. test_motor.py comprueba el mismo desempate con y sin reserva previa de posiciones y conserva los identificadores de los partidos. scheduling.spec.ts verifica la versión entre Guardar y Validar y la consulta personal desde móvil.
