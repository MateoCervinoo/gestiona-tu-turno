# Backlog operativo
Estados: PENDIENTE, EN CURSO, BLOQUEADA, COMPLETADA. Solo marcar COMPLETADA con criterio de aceptación y evidencia real. Mantener una tarea en curso como máximo.

| ID | Tarea | Estado | Evidencia / dependencia |
|---|---|---|---|
| F0-01 | Inspeccionar repositorio, herramientas y versiones | COMPLETADA | PROMPT-CODEX.md §1 |
| F0-02 | Inicializar backend y PostgreSQL, custom user y migraciones | COMPLETADA | PostgreSQL local, migración inicial aplicada al arrancar, sin cambios de modelos y 5 tests aprobados |
| F0-03 | Inicializar frontend y comunicación API/health | COMPLETADA | F0-02 |
| F0-04 | Compose, configuración local y documentación | COMPLETADA | Tres servicios healthy y portada conectada |
| F0-05 | Tests, lint, build y CI | COMPLETADA | Checks locales verdes, incluido Playwright. CI verde para 4a79ddd confirmada por el usuario |
| F0-06 | Validar criterios de aceptación y preparar cierre de fase | COMPLETADA | F0-05 |
| F0-08 | Actualizar checkout y setup-node para Node 24 | COMPLETADA | Manifiestos node24 y comparación estructural del YAML con HEAD aprobados |
| F1 | Identidad y organizaciones | COMPLETADA | RF01–04 y F1-01–06 verificados, evidencia en bitácora |
| F2 | Configuración y torneos | COMPLETADA | F2-01–06 y verificación local en bitácora |
| F3 | Inscripciones y fiscalización | PENDIENTE | F2 |
| F4 | Pagos | PENDIENTE | F3 |
| F5 | Motor competitivo | PENDIENTE | F4 |
| F6 | Programación | PENDIENTE | F5 |
| F7 | Validación y lanzamiento | PENDIENTE | F6 |

Desglosar cada fase antes de iniciarla y vincular RF/RN/TC y pendientes de docs/00-decisiones.md. No alterar el alcance confirmado.
| F0-07 | Corregir Host y comprobar health desde Vite | COMPLETADA | TEC01/TEC03 |

## Fase 1 · tareas y criterios de aceptación

| ID | Estado | Criterio verificable |
|---|---|---|
| F1-01 | COMPLETADA | RF01/RN01/TC01. Registro normaliza email, impide duplicados concurrentes y menores de 18. Cuenta pendiente hasta consumir enlace vigente una sola vez. |
| F1-02 | COMPLETADA | RF01/TC01/25. Recuperación mediante enlace de uso único, correo local sin contraseña, sesión HttpOnly, CSRF, límite de intentos y pruebas de expiración. |
| F1-03 | COMPLETADA | RF02/RN05/16. Perfil accesible a registrados con DTO filtrado y recordatorios de foto/categoría opcionales. Resolver P01 antes de exigir valores o permitir cambios sensibles. |
| F1-04 | COMPLETADA | RF04/RN16/TC03. Persistir identidad institucional independiente y comprobar que la desvinculación conserva la organización y que otra organización no accede a recursos privados. |
| F1-05 | COMPLETADA | RF03/RN02/TC02. Solo admin concede y revoca roles, membresías y asignaciones con alcance. Probar acumulación, denegación y revocación en la petición siguiente. |
| F1-06 | COMPLETADA | RF01–04/TC01–03/25. Verificar pantallas React y errores contra OpenAPI, limpieza de caché al cambiar identidad, migraciones, checks y recorridos E2E. |

F1-01, primer checkpoint. Servicio de enlaces de un uso y migración 0002 verificados con Ruff, makemigrations --check --dry-run y pytest (7 aprobadas en PostgreSQL). Siguiente paso: verificar endpoints y completar alta según P01.

F1-01 validada en backend: pytest (11) con alta concurrente, duplicado normalizado, edad mínima y visibilidad. RF03/04: primera prueba de denegación, conflicto y revocación aprobada. P01 confirmado para identidad. Continúan pantallas, auditoría y contrato.

## Fase 2 · criterios de aceptación

| ID | Estado | Criterio |
|---|---|---|
| F2-01 | COMPLETADA | Verificar F1 en HEAD con PostgreSQL, frontend y E2E. |
| F2-02 | COMPLETADA | RF05/RN03/TC04: catálogos con versiones, desactivación e historial. |
| F2-03 | COMPLETADA | RF06: clubes, canchas y ventanas multisedes con permisos. |
| F2-04 | COMPLETADA | RF07/TC05: torneo institucional, ocho competencias del ejemplo y overrides persistentes. |
| F2-05 | COMPLETADA | RF08/RN03: publicar revisión, cierre y búsqueda pública sin borradores. |
| F2-06 | COMPLETADA | RF05–08: operar panel, wizard y explorador con DTO y verificar OpenAPI, E2E y regresión. |

F2-02 parcial: historial de categorías y géneros implementado en accounts/models.py, accounts/migrations/0006_catalog_revision.py y organizations/catalog.py. Prueba ampliada en tests/test_organizations.py. Ruff, makemigrations --check --dry-run y pytest 18/18 aprobados con PostgreSQL; migración aplicada en BD de pruebas. Siguiente: divisiones y formatos configurables; P01 mixta confirmada. TC04 completo y TC05 pendientes.

F2-03 parcial (backend): clubes, canchas identificadas por club, horarios semanales y excepciones por fecha. Carga transaccional y escritura exclusiva de admin. tournaments/0001 aplicada en PostgreSQL de pruebas. Ruff y pytest 19/19. Pendientes selección de ventanas de torneo, pantallas y contrato. F2-02 continúa con divisiones y formatos.

Cierre: seis tareas completadas; resultados finales e inventario en docs/devlog/2026-12-22-02.md. Sin bloqueos de Fase 2.

| F2-07 | COMPLETADA | RF05–08/TC04–05: mostrar campo y fila de errores anidados, conflictos y fallos de conexión; crear clubes con zona de Córdoba y preservar zonas existentes al editar. |

F2.5-01 EN CURSO · Contexto autorizado por sesión, navegación por rol y organización. F2.5-02 pendiente · Seed ficticio y acceso rápido exclusivamente local. F2.5-03 pendiente · Validar aislamiento, build y continuidad.

F2.5-01 · Backend de contexto implementado, verificación pendiente. F2.5-02 EN CURSO · Seed transaccional y login restringido a identidades marcadas.

F2.5-01/02 implementadas, pendientes de verificación. F2.5-03 EN CURSO · Regresión PostgreSQL, frontend, documentación y entrega.

F2.5-03 · Primer pytest 19/26. Se restauró el límite para la sesión anónima y se explicitó el módulo local en el fixture de settings. Repetir regresión. Build, lint y Vitest 10/10 aprobados previamente.

F2.5-03 · Pytest 27/27, seed ejecutado dos veces y checks Django/Ruff aprobados. Chromium detectó dos carreras, de navegación entre pestañas y de inicialización CSRF. Se corrigieron en el canal de sesión y la carga inicial. Repetir E2E.

F2.5-03 · Chromium 6/6 tras corregir navegación y CSRF. Se agregó verificación de independencia entre sesiones concurrentes de la misma cuenta. Repetir controles finales.

F2.5-01 COMPLETADA · Selector, alcance, revocación, navegación y sesiones independientes verificados.
F2.5-02 COMPLETADA · Diez usuarios, dos organizaciones, seed repetible y acceso local verificados.
F2.5-03 COMPLETADA · 27 pytest, 10 Vitest y 6 Playwright aprobados. Entrega para revisión manual en la bitácora del 24/12. Fase 3 pendiente de autorización.

## 24/12/2026 · Inicio de Fase 3

Base 498f2d0 en feat/fase-3 verificada contra main, sin cambios previos. F3-01 en curso. Repetir regresión de F2.5, luego abordar RF09/TC06. P02 y P03 consultados.

| ID | Estado | Criterio verificable |
|---|---|---|
| F3-01 | COMPLETADA | Repetir checks, suites PostgreSQL, React y Chromium sobre 498f2d0. |
| F3-02 | COMPLETADA | RF09, TC06. Dos consentimientos personales, invitación individual o asistida, caducidad idempotente. |
| F3-03 | COMPLETADA | RF10, TC07/30. Validar composición, edad al inicio, excepción motivada y participaciones múltiples. |
| F3-04 | COMPLETADA | RF11, TC29. Registrar bloques y sedes por integrante y autor, tramitar cambios según P02. |
| F3-05 | COMPLETADA | RF12, TC08/09. Revisar preinscripción, derivar por conflicto, resolver caso con privacidad y reconfirmación. |
| F3-06 | COMPLETADA | RF13, TC10. Último cupo bajo concurrencia PostgreSQL, promoción FIFO y reservas según P03. |
| F3-07 | COMPLETADA | Verificar contratos, navegación por rol, notificaciones, regresión y E2E de los cortes anteriores. |

F3-01 completada. Compose: Ruff, Django check y deploy, makemigrations --check --dry-run, migrate --check, pytest 27/27. ESLint, typecheck, Vitest 10/10, build con dos advertencias conocidas. Chromium local E2E_DEV_ACCOUNTS=1, 6/6. F3-03 en curso: cálculo de edad deportiva según primera ventana publicada en zona torneo, pruebas de límites.

F3-03 parcial: edad de competencia en zona publicada, seis casos nuevos y cálculo compartido con alta. Ruff y pytest 33/33 con backend montado en solo lectura en Compose. Pytest del host falló al cargar platformdirs.pytest_plugin. F3-02 en curso: persistencia y servicio de invitaciones/consentimientos.

Checkpoint: invitación propia/asistida, consentimiento, disponibilidad por participante, revisión y reserva bajo lock del torneo implementadas parcialmente. Primera verificación de frontend: typecheck, ESLint, Vitest 10/10, build aprobados. Primer pytest integrado 33 aprobadas, 2 fallos por catálogo ausente tras flush del fixture transaccional; corregido el fixture. Siguiente: verificar carrera y completar privacidad, decisiones y contratos.

Reconciliación sobre 498f2d0, índice vacío. F3-02/04/05/06: cuatro casos de integración PostgreSQL aprobados, incluida carrera real por el último cupo. Migraciones registrations/0001–0004 aplicadas en Compose aislado. Chromium 7/7 (flujo móvil con dos jugadores, disponibilidad y reserva real). Próximo: endurecer compatibilidad múltiple, comprobar contratos, cerrar regresión e inventario.

## Cierre verificado de Fase 3

F3-01 a F3-07 completadas en feat/fase-3 sobre 498f2d0. RF09–13, notificaciones del flujo, RN01/02/03/04–07 y snapshot de RN08. TC06–10,29–30 en el alcance de inscripción. Ruff, Django check/deploy, makemigrations --check --dry-run, migrate --check y pytest 41/41 en PostgreSQL 17.7. ESLint, typecheck, Vitest 12/12, build y Chromium 7/7 aprobados. Seis migraciones aplicadas en base local aislada; seed repetido dos veces. Contrato 44/44 rutas, referencias internas resueltas. Sin nuevas dependencias. Inventario, comandos manuales y resultados en docs/devlog/2026-12-24-fase-3.md. Próxima acción: revisión local y commit del usuario. La Fase 4 requiere autorización.

## Fase 4 · 26/12/2026

- F4-01 COMPLETADA. Repetir regresión de las fases integradas en c229b35 con PostgreSQL y Chromium.
- F4-02 COMPLETADA. RF14/RN08. Configurar cuenta privada y congelar deuda pactada por pareja o jugador.
- F4-03 COMPLETADA. TC11/22/25/26. Recibir y revisar transferencias parciales con comprobante privado, aislamiento, auditoría e idempotencia.
- F4-04 COMPLETADA. RN07/09, TC12. Confirmar con reserva vigente, tratar gratuidad y excepciones, notificar vencimiento y promover por orden tras baja expresa.
- F4-05 COMPLETADA. RF15/20. Registrar bajas y devoluciones trazables y avisar a los integrantes.
- F4-06 COMPLETADA. Entregar paneles por rol, contrato y WhatsApp manual con datos autorizados.
- F4-07 COMPLETADA. Ampliar seed local, probar escenarios y cerrar regresión, documentación e inventario.

F4-01 completada. PostgreSQL 41/41, Vitest 12/12 y Chromium 7/7. Ruff, Django check, migraciones, ESLint, typecheck y build aprobados. F4-02 EN CURSO. Migración 0007 generada.

F4-02 a F4-06 implementadas en primera versión. Migraciones 0007 y 0008 aplicadas en PostgreSQL aislado. Seed --payments ejecutado dos veces. F4-07 EN CURSO. Verificar saldos, permisos, interfaz y contrato antes del cierre.

F4-02 a F4-06 verificadas en integración. Pytest 48/48 en PostgreSQL con cola de correo, concurrencia, archivos, carga asistida, baja y devolución. Siete E2E de regresión aprobados en base limpia con seed ampliado. F4-07 en curso para verificación final de contrato, roles en Chromium e inventario.

Cierre F4-07. Las siete tareas están completas. P03/P07 quedan documentadas para decisión operativa antes del piloto.

## Fase 5 · 26/12/2026
- F5-01 EN CURSO. Regresión del punto de partida y contraste con cierres previos.
- F5-02 EN CURSO. RN11/TC14: mismo padrón y semilla reproducen grupos, 11 admite 3/4/4, cinco devuelve conflicto, cada cruce ocurre una vez.
- F5-03 Pendiente. Padrón confirmado, borrador editable, publicación con snapshot y bloqueo por competencia bajo transacción.
- F5-04 Pendiente. RN12/TC15: tabla recalculada con empate doble, múltiple y resolución motivada.
- F5-05 Pendiente. Llaves con dependencias y avance único, asignaciones pendientes bajo P04.
- F5-06 Pendiente. RN13/15 y TC16/19/20: revisiones de marcadores, suspensión y correcciones con bloqueo de descendientes iniciados.
- F5-07 Pendiente. RN10/16 y TC13/21: historial por participantes efectivos, privacidad y sustitución bajo P05.
- F5-08 Pendiente. API, paneles React, cierre y polling con aislamiento y versiones verificadas.
- F5-09 Pendiente. Seed local idempotente, integración PostgreSQL, concurrencia, E2E e inventario final.

Checkpoint F5-02. Generación y validación de grupos y round robin terminadas como servicio puro. Llaves con byes explícitos y validación de sets disponibles. 38 pruebas nuevas pasaron. Regresión inicial en contenedores: Ruff, Django check, migraciones y 48 pytest aprobados. Frontend: ESLint, tsc/build y 12 Vitest aprobados. Chromium 8/9 en conjunto y prueba de inscripciones aprobada aislada. Un reintento intermedio con variables parciales incluyó otros recorridos (5 aprobados, 3 omitidos, 1 timeout de identidad). Siguiente tarea: tabla y cómputo de resoluciones excepcionales según aclaración del usuario.

F5-03/04/05/06/08/09 EN CURSO. Validar tests de integración de publicación, concurrencia y cierre; ampliar seed y recorridos. F5-07 pendiente de sustituciones.

Reconciliación F5-07 EN CURSO. Git conserva el motor y las tres migraciones de tournaments (0006–0008) sin versionar, índice limpio. 0008 ya aplicada en base aislada. El registro anterior quedó atrasado respecto de sustituciones y expedientes. Repetir test de dos consentimientos con rol activo correcto, verificar atribución del siguiente partido y revisar dependencias/correcciones. Regresión conjunta anterior a la corrección del fixture: 91 aprobados y 1 error por falta de catálogo en prueba transaccional. La ejecución focalizada posterior obtuvo 2 aprobados y 1 fallo por cambio de contexto incorrecto del test.

Checkpoint de integración. Pytest 94/94 en PostgreSQL, incluidos sustitución con dos consentimientos y fiscal, participantes posteriores, carrera de marcador y expediente único. Ruff corrigió un import, Django check y consistencia de migraciones aprobados. E2E conjunto previo 8/9 con timeout en ingreso de inscripciones; pendiente comprobar recorrido competitivo y capturas sobre build actual.

27/12 · F5-09 EN CURSO. Ver docs/devlog/2026-12-27-fase-5.md. Base ea3c030 e índice limpio; conservar cambios locales. Verificar la revisión actual en PostgreSQL y el último recorrido de polling antes del informe.

### Estado de entrega · 27/12/2026
| ID | Resultado local |
| --- | --- |
| F5-01 | Regresión previa ejecutada; Chromium verificado por lotes |
| F5-02 | Grupos, semillas y cruces validados con TC14 |
| F5-03 | Padrón, borradores, publicación y snapshot de formatos |
| F5-04 | Clasificación, empates múltiples y orden manual versionado |
| F5-05 | Llaves directas o desde grupos, byes explícitos y avance único |
| F5-06 | Sets, estados, revisión, propagación y derivación a administrador |
| F5-07 | Sustituciones consentidas, revisión fiscal e historial por participantes |
| F5-08 | Paneles por rol, consulta pública, polling y cierre |
| F5-09 | Seed repetido, regresión y reporte de entrega |
La intervención extraordinaria que cambiaría un descendiente ya disputado sigue diferida por F5-D01.

## Fase 6 · RF11/17, RN14
| ID | Estado | Criterio de aceptación |
|---|---|---|
| F6-01 | Completada | Reconciliar fases 0–5 y repetir regresión local |
| F6-02 | Completada | Validador independiente rechaza recursos incompatibles, ventanas, descansos, traslados y dependencias (TC17/29/30) |
| F6-03 | Completada | Comparar CP-SAT y heurística con límites y mediciones para 8–32 parejas |
| F6-04 | Completada | Adaptar partidos F5 y disponibilidad F3, incluidos participantes posibles y reemplazos |
| F6-05 | Completada | Persistir borradores y publicar versiones completas con locks, avisos deduplicados y detección de datos obsoletos (TC18) |
| F6-06 | Completada | Editor accesible con asignación, bloqueo, regeneración y vistas oficiales por rol |
| F6-07 | Completada | Seed idempotente, regresión, E2E, contratos e inventario verificables |

F6-02 EN CURSO. Primer corte: validación de intervalos y separación entre partidos usando minutos UTC y participantes posibles.

F6-03/04/05 en curso. Primer servicio CP-SAT y adaptación de recursos. API de revisión y migraciones en verificación.

## 28/12 · F6-05 EN CURSO
Reconciliado feat/fase-6, HEAD 377d3cd e índice limpio. Hay tres migraciones locales 0010–0012, servicios de horarios, vistas React y cinco pruebas del dominio. Continuar con snapshots de recursos oficiales, validación final y cobertura PostgreSQL. Pendientes comprobaciones de concurrencia, seed, contrato, rendimiento, E2E e inventario. No hay evidencia de cierre del proceso de regresión iniciado al terminar la sesión anterior.
F6-05 verificada parcialmente con dos publicaciones concurrentes, rechazo de parcial y proyecciones privada/pública. F6-06/07 EN CURSO.
F6-01 completada con regresión previa reconstruida y Chromium por lotes. F6-02/03 verificadas parcialmente con medición de 15, 30, 46 y 62 partidos. F6-04/05/06/07 en integración final.

Retoma de verificación · F6-07 EN CURSO. HEAD 377d3cd, índice vacío. Se conservan cambios locales de todas las sesiones, incluidos cuatro archivos de migración, el selector de competencias, el seed --schedule-examples y el recorrido Chromium de F6. El entorno efímero anterior ya no está disponible. Siguiente acción: comprobar el seed, repetir suite sobre revisión final y registrar capturas e inventario.

29/12 · F6-07 EN CURSO. Cierre de la evidencia del último corte y del informe con todas las sesiones.

29/12 · F6-01 a F6-07 completadas localmente. Evidencia, inventario de sesiones y comandos manuales en docs/devlog/fase-6/entrega.md. Índice vacío; revisión y versionado a cargo del usuario.

## Fase 7 · validación integral

|Tarea|Estado|Criterio de aceptación|
|---|---|---|
|F7-01 Línea base|Completada|Conciliar historial, ejecutar regresión y distinguir errores del entorno.|
|F7-02 Auditoría 7.1|EN CURSO|Cada RF vinculado a servicio, prueba, resultado y acción en docs/12.|
|F7-03 Interfaz 7.2|EN CURSO|Revisar rutas de cuatro roles en seis anchos y conservar evidencia visual.|
|F7-04 Seguridad 7.3|EN CURSO|Verificar controles por recurso, archivos, aislamiento de herramientas locales y settings productivos.|
|F7-05 Integridad y carga|EN CURSO|Medir operaciones concurrentes con PostgreSQL y distinguir población, concurrencia y percentiles.|
|F7-06 Simulación 7.4|EN CURSO|Registrar pasos, resultados y bloqueos de A–G.|
|F7-07 Demo y E2E|EN CURSO|Verificar idempotencia del seed y dieciséis recorridos reales en navegador.|
|F7-08 Operación 7.5|EN CURSO|Verificar build, servicio, tareas periódicas y CI reproducible.|
|F7-09 Recuperación y costos|EN CURSO|Restaurar datos y archivos ficticios, verificar contenido y presupuestar hosting.|
|F7-10 Manuales y cierre|EN CURSO|Manuales por rol, inventario de privacidad, checklist, incidencias y dictamen sustentado.|

F7-03 y F7-05 EN CURSO. Aceptación puntual del explorador: una lectura SQL para el listado público con varios torneos, conservando filtros, estados y snapshots. Aceptación visual parcial: portada y acceso en los seis anchos.
