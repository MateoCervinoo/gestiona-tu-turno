# Estado actual del desarrollo
- F0-01 · EN CURSO · Reconciliar documentación y herramientas.
- F0-01 · COMPLETADA · Solo documentación. Git ausente, Docker sin acceso, DNS restringido. Continuar con backend.
- F0-02 · EN CURSO · Crear configuración, usuario inicial, health y migración.
- F0-02 · BLOQUEADA · Backend escrito. Verificación con PostgreSQL pendiente del entorno.
- F0-03 · EN CURSO · Crear landing, cliente y pruebas de estados.
- F0-03 · BLOQUEADA · Landing y cliente implementados. Validar instalación npm y render.
- F0-04 · EN CURSO · Configurar Compose y guía local.
- F0-04 · BLOQUEADA · Compose config válido. Arranque requiere acceso a Docker.
- F0-05 · EN CURSO · Pruebas, CI y verificaciones locales.
- F0-05 · BLOQUEADA · npm ci, lint, typecheck/build, Vitest (2), Ruff y compileall correctos. Playwright no pudo iniciar Chromium; pytest y migraciones requieren Django y PostgreSQL.
- F0-06 · EN CURSO · Contrastar criterios y registrar bloqueos.
- F0-06 · BLOQUEADA · Cierre pendiente de prueba integrada. Reanudar con docker compose up --build --wait y verificaciones del README. Fase 1 pendiente de autorización.
- F0-07 en curso. Compose arranca en el host del usuario. Corregir Host del proxy y comprobar health integrado.
- F0-07 corregido en código. Compose config, lint, 2 Vitest y build/TypeScript pasaron. Pendiente reconstruir frontend y comprobar 200 en host con Docker.
- Confirmación del usuario en su host: la portada muestra «Servicio disponible» tras corregir el proxy. F0-03 y F0-07 verificadas. Ejecutó los checks de migraciones, pytest, npm test, build y down. Resultados y códigos de salida locales pendientes de confirmar para el cierre de F0.
- Verificación aportada por el usuario en Compose: No changes detected, pytest 5 passed (0.60 s), Vitest 2 passed, TypeScript completado y Vite generó dist con dos advertencias de React Router. F0-02 y F0-04 completadas. Pendientes Playwright y ejecución de CI.

F0-08 completada. CI usa checkout@v7.0.1 y setup-node@v7.2.0. Ambos manifiestos declaran node24. La comparación del YAML con HEAD confirmó que solo cambian las dos referencias. Con Node 26.15.0 pasaron lint, Vitest (2 pruebas) y build con TypeScript y las dos advertencias conocidas de React Router.

## 22/12/2026 · Preparación de Fase 1

F0-05/06 · Verificación local de 4a79ddd aprobada. Ruff, Django check y check --deploy, makemigrations --check --dry-run, migrate --check, pytest (5), ESLint, Vitest (2), TypeScript/build y Playwright (1) pasaron con Compose y PostgreSQL 17.7. Dos advertencias conocidas de React Router. GitHub CLI carece de sesión para consultar CI privada. Siguiente acción: verificar el resultado del job validar de ese commit antes de iniciar F1-01. Inicio de Fase 1 autorizado. P01 sigue abierto.

Usuario confirma Actions verde en 4a79ddd. F0 cerrada. F1-01 en curso: servicio de alta y activación en accounts, persistencia y pruebas en backend/tests. P01 consultado antes de fijar el contrato de género.

F1-01, primer checkpoint. Servicio de enlaces de un uso y migración 0002 verificados con Ruff, makemigrations --check --dry-run y pytest (7 aprobadas en PostgreSQL). Siguiente paso: verificar endpoints y completar alta según P01.

F1-01 validada en backend: pytest (11) con alta concurrente, duplicado normalizado, edad mínima y visibilidad. RF03/04: primera prueba de denegación, conflicto y revocación aprobada. P01 confirmado para identidad. Continúan pantallas, auditoría y contrato.

F1-01 a F1-05: implementados alta, perfil, sesión, recuperación, organizaciones, privilegios y corrección auditada. PostgreSQL: pytest 13 aprobadas tras ampliar asignaciones; lint y typecheck React aprobados. F1-06 en curso, faltan contrato y verificación integrada final.

## Cierre verificado de Fase 1

Fase 1 completada localmente en feat/fase-1 sobre 4a79ddd. Seis migraciones aplicadas en PostgreSQL local. Ruff, Django check, check --deploy, makemigrations --check --dry-run y migrate --check aprobados. Pytest 18/18, Vitest 3/3, Playwright 2/2. ESLint, typecheck y build aprobados con dos advertencias conocidas de React Router. Se compararon las 19 rutas Django con OpenAPI y se resolvieron las referencias internas. No se ejecutó CI para estos cambios locales. El índice conserva el checkpoint documental que ya estaba staged al retomar. Verificar el diff completo contra HEAD antes del commit. Fase 2 pendiente de autorización.

## Inicio autorizado de Fase 2

Rama feat/fase-2, HEAD 130291a, árbol inicialmente limpio. F1 integrada por PR #4. F2-01 en curso. Repetir regresión antes de implementar RF05–08. Continuar según F2-02 a F2-06 en TASKS.md. P01 mantiene pendiente la composición mixta.

F2-01 completada. Compose PostgreSQL 17.7: Ruff, Django check y deploy check, makemigrations y migrate --check verdes; pytest 18/18. Frontend ESLint, typecheck/build, Vitest 3/3 y Playwright 2/2 verdes. Persisten dos avisos conocidos de React Router. F2-02 en curso: preservar revisiones de categorías en el catálogo existente. P01 mixto consultado.

F2-02 parcial: historial de categorías y géneros implementado en accounts/models.py, accounts/migrations/0006_catalog_revision.py y organizations/catalog.py. Prueba ampliada en tests/test_organizations.py. Ruff, makemigrations --check --dry-run y pytest 18/18 aprobados con PostgreSQL; migración aplicada en BD de pruebas. Siguiente: divisiones y formatos configurables; P01 mixta confirmada. TC04 completo y TC05 pendientes.

F2-03 parcial (backend): clubes, canchas identificadas por club, horarios semanales y excepciones por fecha. Carga transaccional y escritura exclusiva de admin. tournaments/0001 aplicada en PostgreSQL de pruebas. Ruff y pytest 19/19. Pendientes selección de ventanas de torneo, pantallas y contrato. F2-02 continúa con divisiones y formatos.

F2-02 verificación backend completa: divisiones y formatos con revisiones inmutables, validación de parámetros, permisos admin, conflicto ante revisión obsoleta. Sin seeds deportivos adicionales. Ruff y pytest 20/20 en PostgreSQL; tournaments/0002 aplicada en BD de pruebas. Continúa F2-03: seleccionar ventanas de cancha para torneo y verificar límites de apertura.

F2-03/04/05: RF06–08 verificados en backend, incluidos TC05, reintento de publicación, límites de apertura y aislamiento. tests/test_tournaments.py, módulo tournaments y config/urls.py. Ruff, Django check, makemigrations --check y pytest 21/21 en PostgreSQL. Avanzar con F2-06 React, OpenAPI, comprobaciones finales.

F2-06 en validación final. Contrato de 34 rutas, filtros del explorador sobre todas las revisiones públicas, wizard React de cinco pasos y administración deportiva. Backend con 22 pruebas en la ejecución previa; frontend Vitest 5/5 y Playwright 3/3 previos. Repetir incluyendo wizard con DTO simulados, cambios de plazos y cierre automático. RN09: gratuidad consultada al usuario antes de fijar la guarda de publicación.

## Cierre de Fase 2

Fase 2 completada localmente en feat/fase-2 sobre 130291a. F2-01 a F2-06 verificadas. RF05–08, RN02/03/08, parámetros de RN05 y gratuidad RN09; TC04 (catálogos y snapshots) y TC05. PostgreSQL 17.7: pytest 22/22, incluido reintento concurrente; Ruff, Django check, check --deploy, makemigrations --check --dry-run y migrate --check aprobados. Seis migraciones aplicadas en desarrollo. ESLint, typecheck, build y Vitest 5/5 aprobados; Playwright 4/4, incluido wizard con DTO simulados. OpenAPI 34/34 rutas, referencias resueltas. Sin cambios de dependencias. Inventario de 39 archivos y comandos Git en docs/devlog/2026-12-22-02.md. Cambios locales sin staging. Siguiente acción: revisión manual y commit por el usuario. Fase 3 pendiente de autorización.

F2-07 en curso sobre 10db323, rama feat/fase-2-manejo-errores. Cambio previo en las claves de SportAdmin.tsx, índice vacío. Plan: preservar detalle de validación en DRF, presentar errores etiquetados en React y omitir zona al guardar clubes desde el panel. Verificar backend PostgreSQL, contrato y frontend.

Checkpoint F2-07: validador de clubes, errores anidados del backend y presentación en el cliente implementados. ESLint, Vitest 10/10 y build/typecheck aprobados. Sigue verificación integrada con PostgreSQL y Chromium, incluidos los horarios lunes/miércoles/viernes de 14 a 23.

F2-07 completada. Creación sin zona explícita y tres horarios 14–23 verificados en PostgreSQL. El panel indica campo/fila y conserva los datos rechazados. Ruff, checks Django y deploy, makemigrations --check --dry-run, migrate --check y pytest 22/22 aprobados; ESLint, Vitest 10/10, typecheck/build y Playwright 5/5 aprobados. El caso de error del club en Chromium usa respuesta simulada; el serializer real está cubierto en pytest. Contrato de creación de club verificado en OpenAPI. Sin dependencias ni migraciones nuevas. Revisión/commit/push a cargo del usuario en feat/fase-2-manejo-errores.

F2.5-01 EN CURSO · Contexto autorizado por sesión, navegación por rol y organización. F2.5-02 pendiente · Seed ficticio y acceso rápido exclusivamente local. F2.5-03 pendiente · Validar aislamiento, build y continuidad.

F2.5-01 · Backend de contexto implementado, verificación pendiente. F2.5-02 EN CURSO · Seed transaccional y login restringido a identidades marcadas.

F2.5-01/02 implementadas, pendientes de verificación. F2.5-03 EN CURSO · Regresión PostgreSQL, frontend, documentación y entrega.

F2.5-03 · Primer pytest 19/26. Se restauró el límite para la sesión anónima y se explicitó el módulo local en el fixture de settings. Repetir regresión. Build, lint y Vitest 10/10 aprobados previamente.

F2.5-03 · Pytest 27/27, seed ejecutado dos veces y checks Django/Ruff aprobados. Chromium detectó dos carreras, de navegación entre pestañas y de inicialización CSRF. Se corrigieron en el canal de sesión y la carga inicial. Repetir E2E.

F2.5-03 · Chromium 6/6 tras corregir navegación y CSRF. Se agregó verificación de independencia entre sesiones concurrentes de la misma cuenta. Repetir controles finales.

Cierre de la ampliación F2.5 en feat/fase-2.5, base 4557674. Ruff, Django check, deploy check, migraciones, pytest 27/27 en PostgreSQL, ESLint, TypeScript, Vitest 10/10, build y Playwright 6/6 aprobados. Verificado el bloqueo del seed con settings de producción y flag habilitado. CI remota pendiente del flujo Git manual.

## 24/12/2026 · Inicio de Fase 3

Base 498f2d0 en feat/fase-3 verificada contra main, sin cambios previos. F3-01 en curso. Repetir regresión de F2.5, luego abordar RF09/TC06. P02 y P03 consultados.

F3-01 completada. Compose: Ruff, Django check y deploy, makemigrations --check --dry-run, migrate --check, pytest 27/27. ESLint, typecheck, Vitest 10/10, build con dos advertencias conocidas. Chromium local E2E_DEV_ACCOUNTS=1, 6/6. F3-03 en curso: cálculo de edad deportiva según primera ventana publicada en zona torneo, pruebas de límites.

F3-03 parcial: edad de competencia en zona publicada, seis casos nuevos y cálculo compartido con alta. Ruff y pytest 33/33 con backend montado en solo lectura en Compose. Pytest del host falló al cargar platformdirs.pytest_plugin. F3-02 en curso: persistencia y servicio de invitaciones/consentimientos.

Checkpoint: invitación propia/asistida, consentimiento, disponibilidad por participante, revisión y reserva bajo lock del torneo implementadas parcialmente. Primera verificación de frontend: typecheck, ESLint, Vitest 10/10, build aprobados. Primer pytest integrado 33 aprobadas, 2 fallos por catálogo ausente tras flush del fixture transaccional; corregido el fixture. Siguiente: verificar carrera y completar privacidad, decisiones y contratos.

Reconciliación sobre 498f2d0, índice vacío. F3-02/04/05/06: cuatro casos de integración PostgreSQL aprobados, incluida carrera real por el último cupo. Migraciones registrations/0001–0004 aplicadas en Compose aislado. Chromium 7/7 (flujo móvil con dos jugadores, disponibilidad y reserva real). Próximo: endurecer compatibilidad múltiple, comprobar contratos, cerrar regresión e inventario.

## Cierre verificado de Fase 3

F3-01 a F3-07 completadas en feat/fase-3 sobre 498f2d0. RF09–13, notificaciones del flujo, RN01/02/03/04–07 y snapshot de RN08. TC06–10,29–30 en el alcance de inscripción. Ruff, Django check/deploy, makemigrations --check --dry-run, migrate --check y pytest 41/41 en PostgreSQL 17.7. ESLint, typecheck, Vitest 12/12, build y Chromium 7/7 aprobados. Seis migraciones aplicadas en base local aislada; seed repetido dos veces. Contrato 44/44 rutas, referencias internas resueltas. Sin nuevas dependencias. Inventario, comandos manuales y resultados en docs/devlog/2026-12-24-fase-3.md. Próxima acción: revisión local y commit del usuario. La Fase 4 requiere autorización.

## Fase 4 · 26/12/2026

Inicio autorizado sobre c229b35. F4-01 en curso. El cierre F3 documentó 41 pytest, 12 Vitest y 7 E2E.

F4-01 completada. PostgreSQL 41/41, Vitest 12/12 y Chromium 7/7. Ruff, Django check, migraciones, ESLint, typecheck y build aprobados. F4-02 EN CURSO. Migración 0007 generada.

F4-02 a F4-06 implementadas en primera versión. Migraciones 0007 y 0008 aplicadas en PostgreSQL aislado. Seed --payments ejecutado dos veces. F4-07 EN CURSO. Verificar saldos, permisos, interfaz y contrato antes del cierre.

F4-02 a F4-06 verificadas en integración. Pytest 48/48 en PostgreSQL con cola de correo, concurrencia, archivos, carga asistida, baja y devolución. Siete E2E de regresión aprobados en base limpia con seed ampliado. F4-07 en curso para verificación final de contrato, roles en Chromium e inventario.

## Cierre de Fase 4

F4-01 a F4-07 completadas localmente en feat/fase-4 sobre c229b35. Backend 48/48 en PostgreSQL, Vitest 12/12, Chromium 9/9 en 16,3 s, contrato 50/50. Cuatro migraciones aplicadas, seed repetido y controles de lint, tipos y build aprobados. Los cambios están en el árbol de trabajo para revisión manual.

## Inicio de Fase 5 · 26/12/2026
Base ea3c030, feat/fase-5 limpia al inicio. Ver TASKS.md F5-01 a F5-09. Reutilizar Competition, RuleRevision, Publication, Entry y Participant. Verificar regresiones y desarrollar primero generación independiente de grupos. P04 y P05 consultadas al usuario.

Checkpoint F5-02. Generación y validación de grupos y round robin terminadas como servicio puro. Llaves con byes explícitos y validación de sets disponibles. 38 pruebas nuevas pasaron. Regresión inicial en contenedores: Ruff, Django check, migraciones y 48 pytest aprobados. Frontend: ESLint, tsc/build y 12 Vitest aprobados. Chromium 8/9 en conjunto y prueba de inscripciones aprobada aislada. Un reintento intermedio con variables parciales incluyó otros recorridos (5 aprobados, 3 omitidos, 1 timeout de identidad). Siguiente tarea: tabla y cómputo de resoluciones excepcionales según aclaración del usuario.

F5-03/05/06 parciales. Se aplicaron migraciones 0006–0007 y se repitió el seed competitivo aislado. Frontend compila con vista de preparación, carga de resultados y consulta pública periódica.

Reconciliación F5-07 EN CURSO. Git conserva el motor y las tres migraciones de tournaments (0006–0008) sin versionar, índice limpio. 0008 ya aplicada en base aislada. El registro anterior quedó atrasado respecto de sustituciones y expedientes. Repetir test de dos consentimientos con rol activo correcto, verificar atribución del siguiente partido y revisar dependencias/correcciones. Regresión conjunta anterior a la corrección del fixture: 91 aprobados y 1 error por falta de catálogo en prueba transaccional. La ejecución focalizada posterior obtuvo 2 aprobados y 1 fallo por cambio de contexto incorrecto del test.

Checkpoint de integración. Pytest 94/94 en PostgreSQL, incluidos sustitución con dos consentimientos y fiscal, participantes posteriores, carrera de marcador y expediente único. Ruff corrigió un import, Django check y consistencia de migraciones aprobados. E2E conjunto previo 8/9 con timeout en ingreso de inscripciones; pendiente comprobar recorrido competitivo y capturas sobre build actual.

27/12 · F5-09 EN CURSO. Ver docs/devlog/2026-12-27-fase-5.md. Base ea3c030 e índice limpio; conservar cambios locales. Verificar la revisión actual en PostgreSQL y el último recorrido de polling antes del informe.

## Entrega local de Fase 5 · 27/12/2026
RF16/18/19 y sustitución de RF15. Fuente de cierre: docs/devlog/2026-12-27-fase-5.md. Cuatro migraciones 0006–0009. Ruff y checks Django aprobados, 97 pytest en PostgreSQL y una repetición específica de snapshot; 13 Vitest, lint, typecheck y build aprobados; nueve E2E anteriores y dos competitivos aprobados por lotes. Contrato contrastado con 64 rutas ordinarias. F5-D01 diferida por decisión del usuario. Cambios locales pendientes de Git manual.

## Inicio Fase 6 · 27/12/2026
F6-01 en curso en feat/fase-6 sobre 377d3cd. Inicio sin cambios locales ni staged. El historial incluye los cierres F0 a F5, incluida F2.5. Reutilizar CompetitiveMatch, PublishedWindow, CourtWindow, Opening, Availability y Replacement. Plan y criterios en TASKS.md. Siguiente acción: verificar regresión y construir validador independiente. P06 requiere aclarar los bloques sin marca. La publicación exige parámetros explícitos.

## 28/12 · F6-05 EN CURSO
Reconciliado feat/fase-6, HEAD 377d3cd e índice limpio. Hay tres migraciones locales 0010–0012, servicios de horarios, vistas React y cinco pruebas del dominio. Continuar con snapshots de recursos oficiales, validación final y cobertura PostgreSQL. Pendientes comprobaciones de concurrencia, seed, contrato, rendimiento, E2E e inventario. No hay evidencia de cierre del proceso de regresión iniciado al terminar la sesión anterior.
28/12 · F6-05 parcial con TC17/18. 6 pruebas específicas aprobaron en PostgreSQL y CP-SAT. Se confirmó una sola sede por jugador y fecha local; ver docs/00-decisiones.md. F6-07 incorpora seed sintético de 8/16/24/32 parejas.
28/12 · Suite intermedia 104 pytest aprobados. Consultas públicas y personales, reserva de cruces, generación e historial ya presentes. Continúa la verificación sobre el código actualizado.

Retoma de verificación · F6-07 EN CURSO. HEAD 377d3cd, índice vacío. Se conservan cambios locales de todas las sesiones, incluidos cuatro archivos de migración, el selector de competencias, el seed --schedule-examples y el recorrido Chromium de F6. El entorno efímero anterior ya no está disponible. Siguiente acción: comprobar el seed, repetir suite sobre revisión final y registrar capturas e inventario.
28/12 · La ampliación oficial de recursos fue confirmada e implementada con migración tournaments/0013. Checkpoint de entrega: verificar migraciones, repetición idempotente del seed, suite final y Chromium tras corregir una carrera en Guardar–Validar.

## Entrega local de Fase 6 · 29/12/2026

F6-01 a F6-07 completadas. Se preservaron los cambios de todas las sesiones en feat/fase-6 sobre 377d3cd. El informe docs/devlog/fase-6/entrega.md contiene mediciones, cinco migraciones, dependencias, recorridos manuales, capturas y comandos Git con 67 rutas verificadas. El corte completo del backend pasó 110 pytest en 98,44 s. En el checkout de entrega se repitieron las cinco integraciones del cronograma en 27,99 s, Ruff, Django check, comprobaciones de migraciones, typecheck, lint, 13 Vitest y build. Chromium de agenda aprobado y once recorridos anteriores aprobados por lotes. Git diff --check aprobado, índice vacío. Siguiente acción del usuario: revisar el informe y versionar manualmente. Fase 7 pendiente de autorización.

## Fase 7 · línea base

Frontend local: typecheck y ESLint aprobados, 13 Vitest aprobados, build Vite aprobado con dos advertencias MODULE_LEVEL_DIRECTIVE de React Router. JavaScript 334,05 kB (99,65 kB gzip).

La regresión actual en Compose pasó 110 pytest en 97,03 s, Ruff y checks de Django y migraciones. Chromium sin variables de escenarios pasó 5 y omitió 7. Control del artefacto Vite aprobado. Ver docs/12, 13, 15 y 16 para el alcance de la evidencia y los pendientes.

Retoma en 1572e2e. Se reconciliaron los cambios sin versionar y el índice vacío. La regresión del explorador pasó 111 pruebas en 97,25 s antes del cambio de dependencias. El nuevo contenedor pasó Ruff, check --deploy, checks de migraciones y gunicorn --check-config. El informe provisional docs/22 inventaría el conjunto de cambios. Pendientes RF21, simulaciones completas y aceptación operativa.

Ensayo actualizado completado con 500 jugadores. El explorador registró p95 de 21,4/75,5/1112,3 ms con 1/8/30 trabajadores. Restauración completa con controles coincidentes. Detalles en docs/13 y docs/16.

P07 parcialmente resuelto. El jugador solicita cambios de datos por WhatsApp al organizador del torneo. El organizador deriva la solicitud a Administración, que gestiona la corrección y el cierre. La posible autogestión de algunos cambios por el jugador queda para una etapa futura. El plazo de conservación de los comprobantes sigue pendiente de evaluación.
