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
| F2 | Configuración y torneos | PENDIENTE | F1 |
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
