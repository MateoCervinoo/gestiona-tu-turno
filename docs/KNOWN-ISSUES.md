# Incidencias y deuda técnica
Sin incidencias de implementación verificadas: todavía no se ha inspeccionado el código. Los pendientes de producto siguen en docs/00-decisiones.md y no se resuelven aquí por inferencia.

Registrar por incidencia: ID, fecha, severidad, tarea/RF/RN/TC afectado, pasos de reproducción, evidencia sin datos sensibles, solución temporal, estado y criterio de cierre.

- F0, 22/12/2026. Sandbox sin acceso al socket Docker, sin Django ni servidor PostgreSQL instalados, DNS de paquetes inaccesible. Chromium aborta al iniciar por permisos. Ejecutar el workflow de verificación en un host con Docker. Las advertencias de directivas «use client» de React Router no impidieron el build.

## 22/12/2026 · Preparación de Fase 1

F0-05/06 · Verificación local de 4a79ddd aprobada. Ruff, Django check y check --deploy, makemigrations --check --dry-run, migrate --check, pytest (5), ESLint, Vitest (2), TypeScript/build y Playwright (1) pasaron con Compose y PostgreSQL 17.7. Dos advertencias conocidas de React Router. GitHub CLI carece de sesión para consultar CI privada. Siguiente acción: verificar el resultado del job validar de ese commit antes de iniciar F1-01. Inicio de Fase 1 autorizado. P01 sigue abierto.

Usuario confirma Actions verde en 4a79ddd. F0 cerrada. F1-01 en curso: servicio de alta y activación en accounts, persistencia y pruebas en backend/tests. P01 consultado antes de fijar el contrato de género.

- F1. Las opciones de foto y logo aceptan una URL; todavía no hay almacenamiento privado de archivos. El buzón opcional es exclusivamente local. El límite anónimo por IP usa caché por proceso en desarrollo. Revisar caché compartida y proxy de confianza al definir topología de producción (P08).
- F1. Un alcance de torneo es una referencia institucional persistida. La creación de torneos y su vinculación a ese alcance se implementan en RF05–08. P01 de identidad quedó confirmado; composición mixta sigue pendiente para elegibilidad.

- F2, 22/12/2026. P01 mixta resuelta en docs/00-decisiones.md. La migración accounts/0006 inicia el historial con el estado disponible al actualizar desde F1. Los cambios anteriores a esa migración carecen de revisiones recuperables.

- Cierre F2. Sin incidencia funcional abierta identificada en la suite local. El build conserva las dos advertencias de React Router. El recorrido positivo del wizard usa DTO simulados en Chromium; los comandos reales y la concurrencia se prueban por API en PostgreSQL. CI remota pendiente del envío por el usuario. P02–P08 conservan el alcance definido para las fases posteriores.

- F2-07 resuelta. Alta de clubes: el panel dependía de una zona horaria ingresada por el usuario y podía mostrar errores anidados sin identificar su causa. El backend aplica Córdoba si se omite al crear, preserva la zona al editar e informa las validaciones de horario. Cobertura y verificación en la bitácora 2026-12-22-03.

- F2.5 · Corregidas y verificadas en Chromium dos carreras al ingresar: la recarga de la pestaña emisora interrumpía el acceso al panel y dos lecturas iniciales de sesión podían emitir cookies CSRF distintas. El canal compartido por documento y la inicialización secuencial se cubren con los recorridos de contexto y registro.

- F3 · Integración posterior. La recepción de comprobantes pertenece a F4. Hasta integrar ese evento, el jugador edita disponibilidad en su inscripción activa. El plazo de reserva es informativo para revisión; la baja confirmada por el organizador libera el cupo. La programación periódica de expire_invitations corresponde al entorno de ejecución.

- Cierre F3. Verificación local con PostgreSQL 17.7 y Chromium. La compatibilidad inicial usa los bloques imposibles y la autorización motivada; la comprobación de colisiones de partidos concretos corresponde al motor de F6. La comprobación de correo se realizó con backend local. La operación periódica de vencimientos y la entrega SMTP real quedan para el entorno operativo. Persisten las dos advertencias conocidas de React Router. CI remota pendiente del push manual.

- F4 · P03 conserva la reserva vencida hasta la baja expresa. La presentación en plazo todavía en revisión y los parciales al vencimiento necesitan resolución humana. No se fijó una duración adicional.
- F4 · P07 continúa abierto para retención y tratamiento de comprobantes antes del piloto. La visibilidad del archivo del compañero y la política de autorrevisión siguen pendientes. La operación periódica de vencimientos y la entrega de correo en producción requieren configuración operativa.

## Fase 5 · 26/12/2026
P04/P05: ver aclaraciones del usuario en docs/00-decisiones.md. Cada sustitución repite el flujo de aprobación. La integración verifica atribución anterior y posterior, recálculo de dependencias y cierre de competencia. Un grupo sin una partición válida de tres o cuatro exige revisar la configuración.
- F5-D01 (deportiva, decisión explícita). Un expediente que afecte descendientes disputados puede ratificarse con motivo. Si no se ratifica, queda abierto hasta aprobar la intervención extraordinaria. Bloquea la consolidación de la competencia afectada.

F6 · En una instancia grande el presupuesto de candidatos o el tiempo de tres segundos del solver pueden interrumpir la búsqueda. La interfaz muestra los pendientes y permite completar el borrador. Un resultado parcial factible no demuestra que el torneo sea inviable. El E2E de inscripción necesita una base ficticia aislada sin una inscripción previa de las mismas parejas. En lotes separados pasaron los once recorridos anteriores (incluido el reintento de inscripción en 10,4 s).
Los cruces sin participantes definidos usan todos sus candidatos posibles. Esta política conservadora puede dejar horarios pendientes hasta resolver el grupo. Los tiempos de espera y el reparto entre canchas son objetivos heurísticos. Un torneo cuyos partidos ya se jugaron antes de contar con una primera publicación de cronograma necesita revisión histórica: el editor ordinario protege las actas y las asignaciones de los partidos iniciados.

## Fase 7 · hallazgos abiertos

- P1 · RF21/TC23. Falta acreditar un flujo de fusión con revisión de conflictos e historial conservado. P07 requiere definir tratamiento de solicitudes y retención antes del piloto.
- P1 · Operación. Compose arranca Django con runserver. El workflow comprueba el sistema, pero el despliegue con servidor productivo y la ejecución periódica de vencimientos y correo están pendientes de validación.
