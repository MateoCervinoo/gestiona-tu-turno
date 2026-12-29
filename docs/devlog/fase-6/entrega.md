# PádelID · Entrega local de la Fase 6

Rama `feat/fase-6` con seguimiento de `origin/feat/fase-6`, base `377d3cd`. El inventario y la selección Git abarcan todas las sesiones de la fase.

## Flujo y alcance

El organizador parte de los partidos de Fase 5, configura franjas por competencia y fase, genera un borrador, revisa los pendientes y las preferencias individuales y ajusta horarios en un tablero por cancha. Puede bloquear asignaciones, regenerar un subconjunto de competencias, deshacer ediciones locales y validar. Cada publicación es explícita y transaccional. La versión oficial anterior sigue disponible para consultar su actor, fecha, motivo y asignaciones. El jugador consulta su cronograma y el visitante ve la última publicación con filtros.

RF11, RF17 y RN14 reutilizan disponibilidades individuales y recursos reales del torneo. Se validan los dos miembros de cada pareja, jugadores compartidos, reemplazos aplicados, ventanas por sede y cancha, apertura semanal y excepcional, bloqueos, duración con margen, preparación, descanso, precedencia y traslado. La imposibilidad afecta el intervalo en toda la sede. Se admite una sede por jugador y día local. Para cambiar de sede entre fechas debe transcurrir el descanso más el traslado configurado. El análisis de rivales posibles se mantiene conservador hasta conocer los clasificados.

Los cruces por grupo y posición se fijan antes de conocer las parejas. Fase 5 resuelve los participantes sobre los mismos identificadores. El editor protege las asignaciones de partidos iniciados o finalizados y conserva los resultados. Una ampliación oficial de cancha y fecha registra motivo y actor, verifica apertura y reservas, agrega la franja a la disponibilidad y genera avisos. Las condiciones de inscripción originales se conservan. Las solicitudes de disponibilidad pendientes siguen el flujo de aprobación de Fase 3.

## Algoritmo y operación

El adaptador Django arma candidatos en minutos UTC usando el paso indicado por el organizador. Las ventanas se recorren alternando recursos. Las restricciones obligatorias descartan candidatos y separan pares incompatibles. CP-SAT representa cada alternativa con un booleano, admite a lo sumo una por encuentro, condiciona dependencias y fija bloqueos. Una heurística ofrece un primer cronograma. El orden de optimización privilegia cobertura, usos de bloques sin marcar, preferencias incumplidas, cambios oficiales y finalización temprana. La heurística incorpora espera, utilización de canchas y traslados en los desempates.

Se limita la enumeración a dos segundos y unas 3.500 alternativas distribuidas entre los partidos y el solver a tres segundos con un trabajador. Son presupuestos de cálculo; el tiempo total incluye consultas y validación. El servicio conserva el incumbente factible. La información distingue optimalidad en la grilla evaluada, factibilidad, inviabilidad demostrada en el dominio y búsqueda inconclusa. Se implementó el formulario accesible en escritorio y móvil. No se incorporaron infraestructura de colas ni librerías de calendario.

La validación de publicación relee entradas tras los bloqueos de torneo, competencia, inscripción, cancha y jugador. Un conflicto de versión o modificación de recursos exige revisión. Las versiones oficiales conservan una fotografía de sus recursos. Los avisos reutilizan el registro de eventos y la entrega transaccional existente, vinculados al jugador efectivo. La garantía de deduplicación de correo conserva el límite operativo descrito en ADR 0007.

## Rendimiento medido

Ejecución con PostgreSQL, CPython 3.13.11 y OR-Tools 9.15.6755 en Linux. Cada prueba usa los mismos partidos, canchas, disponibilidad y precedencias para la heurística y CP-SAT. La columna total incluye adaptación y validación posterior. Las restricciones cuentan las filas del modelo construido hasta el corte de tiempo.

| Parejas | Asignados / partidos | Candidatos | Restricciones | Heurística | Total | Estado |
|---:|---:|---:|---:|---:|---:|---|
| 8 | 15 / 15 | 408 | 7.837 | 0,004 s | 0,594 s | Óptimo en la grilla |
| 16 | 28 / 30 | 2.736 | 125.319 | 0,022 s | 3,465 s | Parcial factible |
| 24 | 38 / 46 | 3.496 | 120.323 | 0,043 s | 3,374 s | Parcial factible |
| 32 | 31 / 62 | 3.472 | 132.342 | 0,050 s | 3,519 s | Parcial factible |

La heurística inicial alcanzó la misma cobertura en esta medición. Las tres instancias mayores agotaron el presupuesto del solver. Las de 24 y 32 parejas también alcanzaron el límite de candidatos. El validador independiente aceptó todas las asignaciones devueltas. Quedaron 2, 8 y 31 partidos pendientes respectivamente; el resultado permite continuar en el editor. El tiempo del solver para los ocho pares fue 0,491 s y para los otros tres tamaños, aproximadamente 3,000 s.

## Verificación y trazabilidad

En el corte con ocupación real por finalización tardía, 110 pytest pasaron en 98,44 s. Incluye aislamiento, versiones, bloqueos, conflictos, límites de búsqueda y publicación concurrente con dos conexiones PostgreSQL. Ruff, Django check, makemigrations --check --dry-run y migrate --check aprobaron. Frontend pasó typecheck, ESLint, 13 pruebas Vitest y build. El build conserva dos advertencias de React Router. Los once recorridos de fases anteriores y el de programación pasaron en Chromium por lotes. La bitácora registra los fallos intermedios, la corrección de Guardar–Validar y las condiciones para repetir los E2E. Se contrastaron las 69 rutas ordinarias con OpenAPI, más una ruta exclusiva de desarrollo.

El 29/12 se verificó el checkout con el detalle de impacto del borrador. Pasaron las cinco pruebas PostgreSQL de test_schedule_workflow.py en 27,99 s, Ruff, checks Django y de migraciones, typecheck, ESLint, 13 Vitest y build. El inventario y el comando Git coinciden exactamente con las 67 rutas locales.

F6-01 a F6-07 cubren la regresión previa, dominio y validador, optimizador y mediciones, adaptación de F3/F5, versiones y concurrencia, interfaz y datos ficticios. Los parámetros deportivos por torneo quedan a cargo del organizador. El siguiente paso corresponde a la revisión y al versionado manual de esta fase.

## Instalación y validación manual

Desde la raíz, con la configuración **local** del README:

```sh
docker compose up -d --build --wait
docker compose exec -T backend python manage.py migrate --noinput
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend python manage.py seed_dev_data --schedules --schedule-examples
```

Migraciones nuevas: tournaments.0010_group_slot_plan, tournaments.0011_schedule_revision, tournaments.0012_resolve_group_slots, registrations.0011_schedule_notice_recipient y tournaments.0013_schedule_resource_extension. En producción corresponde el procedimiento de migración autorizado por el responsable del entorno. La fase se verificó en PostgreSQL de desarrollo y pruebas.

La dependencia directa es OR-Tools 9.15.6755. El lock incluye absl-py 2.5.1, numpy 2.5.5, pandas 3.1.2, protobuf 6.33.6, typing-extensions 4.16.0, immutabledict 4.3.1, python-dateutil 4.0.0 y tzdata 2026.6. No se agregaron dependencias de interfaz ni variables de entorno de aplicación. Para Chromium, E2E_SCHEDULE_ORIGIN selecciona la base local sembrada y E2E_SCREENSHOTS_DIR el destino opcional de las imágenes.

El [README](../../../README.md) detalla siete recorridos con las cuentas locales, incluidos solapes, bloqueos, ampliaciones, reservas de eliminación y comparación entre organizador, jugador y visitante. El torneo de ocho parejas incluye cuatro versiones oficiales ficticias con publicación inicial y cambios por demora, cancha y lluvia. Los restantes permiten explorar multisede, competencia simultánea, grilla parcial y recursos bloqueados. El seed se puede repetir conservando el trabajo ya realizado.

[Tablero del organizador](programacion.png) · [Cronograma personal móvil](personal-movil.png)

## Límites de la entrega

Una solución óptima corresponde a la discretización elegida. Un borrador parcial de una búsqueda limitada no demuestra falta de capacidad. La espera y la distribución entre canchas se tratan de forma heurística, sin garantía de equidad óptima. Las estimaciones de duración, márgenes, descansos, franjas, traslados y paso son decisiones de configuración del torneo. Las mediciones locales no establecen un SLA ni dimensionan producción. La edición utiliza formularios accesibles. La entrega y el reintento de correo en el proveedor real dependen del entorno operativo. F5-D01 sigue diferida para la intervención extraordinaria sobre resultados de descendientes disputados.

## Inventario del diff local

67 archivos. No se eliminaron archivos.

| Cambio | Ruta relativa | Descripción |
|---|---|---|
| Modificado | `CHANGELOG.md` | Cambios funcionales de la fase. |
| Modificado | `HANDOFF.md` | Punto de entrega y siguiente acción manual. |
| Modificado | `PROGRESS.md` | Checkpoints y resultados verificados. |
| Modificado | `README.md` | Setup, seed y recorridos manuales. |
| Modificado | `TASKS.md` | Criterios de aceptación y estado por tarea. |
| Modificado | `backend/apps/organizations/management/commands/seed_dev_data.py` | Opciones locales para generar torneos y ejemplos. |
| Modificado | `backend/apps/registrations/availability.py` | Oferta ampliada para preferencias individuales. |
| Modificado | `backend/apps/registrations/invitations.py` | Avisos de cronograma con destinatario efectivo. |
| Modificado | `backend/apps/registrations/models.py` | Destinatario efectivo del aviso. |
| Modificado | `backend/apps/registrations/payment_mail.py` | Entrega de avisos oficiales al jugador correspondiente. |
| Modificado | `backend/apps/registrations/review.py` | Revisión de disponibilidad sobre la oferta ampliada. |
| Modificado | `backend/apps/registrations/views.py` | Filtrado de avisos según el destinatario. |
| Modificado | `backend/apps/tournaments/elimination.py` | Reserva por posiciones y resolución sobre partidos existentes. |
| Modificado | `backend/apps/tournaments/match_results.py` | Avisos de suspensión, reanudación o definición de participantes. |
| Modificado | `backend/apps/tournaments/models.py` | Modelos de reservas, revisiones y ampliaciones. |
| Modificado | `backend/apps/tournaments/preparation.py` | Ronda del partido en el DTO de preparación. |
| Modificado | `backend/apps/tournaments/replacements.py` | Avisos sobre sustituciones oficiales. |
| Modificado | `backend/config/urls.py` | Endpoints de organización, jugador y explorador. |
| Modificado | `backend/requirements.lock` | Versiones fijadas del solver y dependencias. |
| Modificado | `backend/tests/test_motor.py` | Verificación del desempate y de los identificadores reservados. |
| Modificado | `docs/00-decisiones.md` | Decisiones confirmadas de Fase 6. |
| Modificado | `docs/03-reglas.md` | Restricciones de sede diaria y traslado. |
| Modificado | `docs/07-api-y-ux.md` | Comandos del cronograma y ampliaciones. |
| Modificado | `docs/08-pruebas.md` | Trazabilidad con pruebas de horarios. |
| Modificado | `docs/11-ui-ux-design-system.md` | Tablero de planificación y vistas oficiales. |
| Modificado | `docs/KNOWN-ISSUES.md` | Límites medidos y requisitos de fixtures. |
| Modificado | `docs/openapi.yaml` | Contratos y DTO de programación. |
| Modificado | `frontend/src/app/ContextShell.tsx` | Navegación del organizador. |
| Modificado | `frontend/src/app/Explorer.tsx` | Acceso público al cronograma oficial. |
| Modificado | `frontend/src/app/GroupPreview.tsx` | Reserva de posiciones desde preparación. |
| Modificado | `frontend/src/app/MatchControl.tsx` | Tipo de ronda recibido en el panel. |
| Modificado | `frontend/src/app/PlayerCompetition.tsx` | Cronograma personal integrado. |
| Modificado | `frontend/src/app/Registrations.tsx` | Etiqueta legible para avisos oficiales. |
| Modificado | `frontend/src/main.tsx` | Ruta React del planificador. |
| Modificado | `frontend/src/style.css` | Tablero por cancha y adaptación al ancho. |
| Creado | `backend/apps/registrations/migrations/0011_schedule_notice_recipient.py` | Destinatario efectivo y ampliación del identificador del aviso. |
| Creado | `backend/apps/registrations/offered_windows.py` | Oferta por inscripción y ampliaciones con índices estables. |
| Creado | `backend/apps/tournaments/dev_schedules.py` | Torneos sintéticos, borradores y reprogramaciones idempotentes. |
| Creado | `backend/apps/tournaments/group_slots.py` | Validación y traducción de posiciones clasificatorias. |
| Creado | `backend/apps/tournaments/migrations/0010_group_slot_plan.py` | Posiciones clasificatorias reservadas. |
| Creado | `backend/apps/tournaments/migrations/0011_schedule_revision.py` | Persistencia de revisiones del cronograma. |
| Creado | `backend/apps/tournaments/migrations/0012_resolve_group_slots.py` | Estado de resolución de la llave reservada. |
| Creado | `backend/apps/tournaments/migrations/0013_schedule_resource_extension.py` | Acto de ampliación sobre una ventana oficial. |
| Creado | `backend/apps/tournaments/official_schedule.py` | DTO públicos y personales y destinatarios efectivos. |
| Creado | `backend/apps/tournaments/schedule_extensions.py` | Comando autorizado y auditable de ampliación. |
| Creado | `backend/apps/tournaments/schedule_generation.py` | Enumeración de candidatos con límite y estadísticas. |
| Creado | `backend/apps/tournaments/schedule_input.py` | Adaptación de recursos, partidos, disponibilidades y ocupación real. |
| Creado | `backend/apps/tournaments/schedule_notices.py` | Selección y deduplicación de destinatarios. |
| Creado | `backend/apps/tournaments/schedule_resources.py` | Intersección con las aperturas reales. |
| Creado | `backend/apps/tournaments/schedule_solver.py` | Heurística y modelo CP-SAT acotado. |
| Creado | `backend/apps/tournaments/schedule_views.py` | Versiones, editor, validación, locks y publicación. |
| Creado | `backend/apps/tournaments/scheduling.py` | Reglas independientes de intervalos y preferencias. |
| Creado | `backend/tests/conftest.py` | Fixture de catálogo y cuentas sintéticas aisladas. |
| Creado | `backend/tests/test_schedule_performance.py` | Mediciones reproducibles para cuatro tamaños. |
| Creado | `backend/tests/test_schedule_workflow.py` | Integración PostgreSQL, concurrencia, privacidad, ampliaciones e historial. |
| Creado | `backend/tests/test_scheduling.py` | Reglas puras, grilla, dependencias y condiciones de corte. |
| Creado | `docs/adr/0009-programacion.md` | Decisión y evaluación del optimizador. |
| Creado | `docs/devlog/2026-12-27-fase-6.md` | Bitácora de implementación inicial. |
| Creado | `docs/devlog/2026-12-28-fase-6.md` | Reconciliación, pruebas y cierre. |
| Creado | `docs/devlog/fase-6/entrega.md` | Informe, mediciones, inventario y selección Git. |
| Creado | `docs/devlog/2026-12-29-fase-6.md` | Verificación de cierre y reconciliación del inventario. |
| Creado | `docs/devlog/fase-6/personal-movil.png` | Captura de calendario personal ficticio. |
| Creado | `docs/devlog/fase-6/programacion.png` | Captura del tablero ficticio. |
| Creado | `frontend/e2e/scheduling.spec.ts` | Recorrido Chromium de programación. |
| Creado | `frontend/src/app/GroupReservations.tsx` | Selector accesible por posiciones de grupo. |
| Creado | `frontend/src/app/PublishedSchedule.tsx` | Filtros de consulta y vista móvil. |
| Creado | `frontend/src/app/Schedule.tsx` | Editor manual, controles del solver y recursos. |

## Comandos Git para ejecución manual

Desde la raíz del repositorio, después de revisar los cambios:

```sh
git add -- CHANGELOG.md \
  HANDOFF.md \
  PROGRESS.md \
  README.md \
  TASKS.md \
  backend/apps/organizations/management/commands/seed_dev_data.py \
  backend/apps/registrations/availability.py \
  backend/apps/registrations/invitations.py \
  backend/apps/registrations/models.py \
  backend/apps/registrations/payment_mail.py \
  backend/apps/registrations/review.py \
  backend/apps/registrations/views.py \
  backend/apps/tournaments/elimination.py \
  backend/apps/tournaments/match_results.py \
  backend/apps/tournaments/models.py \
  backend/apps/tournaments/preparation.py \
  backend/apps/tournaments/replacements.py \
  backend/config/urls.py \
  backend/requirements.lock \
  backend/tests/test_motor.py \
  docs/00-decisiones.md \
  docs/03-reglas.md \
  docs/07-api-y-ux.md \
  docs/08-pruebas.md \
  docs/11-ui-ux-design-system.md \
  docs/KNOWN-ISSUES.md \
  docs/openapi.yaml \
  frontend/src/app/ContextShell.tsx \
  frontend/src/app/Explorer.tsx \
  frontend/src/app/GroupPreview.tsx \
  frontend/src/app/MatchControl.tsx \
  frontend/src/app/PlayerCompetition.tsx \
  frontend/src/app/Registrations.tsx \
  frontend/src/main.tsx \
  frontend/src/style.css \
  backend/apps/registrations/migrations/0011_schedule_notice_recipient.py \
  backend/apps/registrations/offered_windows.py \
  backend/apps/tournaments/dev_schedules.py \
  backend/apps/tournaments/group_slots.py \
  backend/apps/tournaments/migrations/0010_group_slot_plan.py \
  backend/apps/tournaments/migrations/0011_schedule_revision.py \
  backend/apps/tournaments/migrations/0012_resolve_group_slots.py \
  backend/apps/tournaments/migrations/0013_schedule_resource_extension.py \
  backend/apps/tournaments/official_schedule.py \
  backend/apps/tournaments/schedule_extensions.py \
  backend/apps/tournaments/schedule_generation.py \
  backend/apps/tournaments/schedule_input.py \
  backend/apps/tournaments/schedule_notices.py \
  backend/apps/tournaments/schedule_resources.py \
  backend/apps/tournaments/schedule_solver.py \
  backend/apps/tournaments/schedule_views.py \
  backend/apps/tournaments/scheduling.py \
  backend/tests/conftest.py \
  backend/tests/test_schedule_performance.py \
  backend/tests/test_schedule_workflow.py \
  backend/tests/test_scheduling.py \
  docs/adr/0009-programacion.md \
  docs/devlog/2026-12-27-fase-6.md \
  docs/devlog/2026-12-28-fase-6.md \
  docs/devlog/fase-6/entrega.md \
  docs/devlog/2026-12-29-fase-6.md \
  docs/devlog/fase-6/personal-movil.png \
  docs/devlog/fase-6/programacion.png \
  frontend/e2e/scheduling.spec.ts \
  frontend/src/app/GroupReservations.tsx \
  frontend/src/app/PublishedSchedule.tsx \
  frontend/src/app/Schedule.tsx
git diff --cached --check
git diff --cached --stat
git commit -m "Fase 6: programar, validar y publicar horarios y canchas"
git push origin feat/fase-6
```
