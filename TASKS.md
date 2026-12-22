# Backlog operativo
Estados: PENDIENTE, EN CURSO, BLOQUEADA, COMPLETADA. Solo marcar COMPLETADA con criterio de aceptación y evidencia real. Mantener una tarea en curso como máximo.

| ID | Tarea | Estado | Evidencia / dependencia |
|---|---|---|---|
| F0-01 | Inspeccionar repositorio, herramientas y versiones | COMPLETADA | PROMPT-CODEX.md §1 |
| F0-02 | Inicializar backend y PostgreSQL, custom user y migraciones | COMPLETADA | PostgreSQL local, migración inicial aplicada al arrancar, sin cambios de modelos y 5 tests aprobados |
| F0-03 | Inicializar frontend y comunicación API/health | COMPLETADA | F0-02 |
| F0-04 | Compose, configuración local y documentación | COMPLETADA | Tres servicios healthy y portada conectada |
| F0-05 | Tests, lint, build y CI | BLOQUEADA | Pytest y Vitest verdes. Pendientes Playwright y ejecución de CI |
| F0-06 | Validar criterios de aceptación y preparar cierre de fase | BLOQUEADA | F0-05 |
| F0-08 | Actualizar checkout y setup-node para Node 24 | COMPLETADA | Manifiestos node24 y comparación estructural del YAML con HEAD aprobados |
| F1 | Identidad y organizaciones | PENDIENTE | Aprobación de fase 0 |
| F2 | Configuración y torneos | PENDIENTE | F0-08 | Actualizar checkout y setup-node para Node 24 | COMPLETADA | Manifiestos node24 y comparación estructural del YAML con HEAD aprobados |
| F1 |
| F3 | Inscripciones y fiscalización | PENDIENTE | F2 |
| F4 | Pagos | PENDIENTE | F3 |
| F5 | Motor competitivo | PENDIENTE | F4 |
| F6 | Programación | PENDIENTE | F5 |
| F7 | Validación y lanzamiento | PENDIENTE | F6 |

Desglosar cada fase antes de iniciarla y vincular RF/RN/TC y pendientes de docs/00-decisiones.md. No alterar el alcance confirmado.
| F0-07 | Corregir Host y comprobar health desde Vite | COMPLETADA | TEC01/TEC03 |
