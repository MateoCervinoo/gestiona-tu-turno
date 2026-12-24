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
