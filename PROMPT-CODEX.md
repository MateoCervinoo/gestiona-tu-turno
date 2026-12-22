# Prompt maestro — Fase 0 (v1.1)
Actuá como arquitecto y desarrollador senior de PádelID. Leé AGENTS.md, README.md y todos los archivos de docs/ incluyendo ADR antes de modificar el repositorio. Las decisiones confirmadas prevalecen; no inventes pendientes.

STACK_APROBADO = React + TypeScript + Vite + Python/Django REST Framework + PostgreSQL

Ejecutá exclusivamente Fase 0. No pidas nueva aprobación del stack. No contrates servicios ni despliegues. Inspeccioná git status, archivos y herramientas; preservá trabajo previo. Presentá plan breve y ejecutalo salvo bloqueos reales.

1. Fijá versiones compatibles y soportadas de Node, Python, React, Vite, Django, DRF y PostgreSQL; registrá elección y lockfiles reproducibles. Elegí gestor Python y documentalo; npm con lockfile para frontend salvo justificación. No instalar dependencias futuras.
2. Inicializá monorepo según docs/10-estructura-repositorio.md. Backend Django/DRF con settings base/local/prod, custom user email desde primera migración, módulos accounts/common mínimos y PostgreSQL real. No implementar roles completos ni campos deportivos pendientes P01. Configurá secretos, DEBUG seguro, sesiones y CSRF. No crear credenciales de producción.
3. Frontend React/TS/Vite con router mínimo, layout responsive nuevo y marca provisional configurable; cliente HTTP tipado con manejo de error, proxy local /api y /health. Landing mínima y consulta de salud sin exponer secretos; loading, éxito y error visibles. No copiar prototipo. No usar templates Django como UI principal.
4. Definí `/health/` y `/api/v1/health/` (o documentá un único contrato coherente), esquema OpenAPI mínimo, comprobación de conexión de BD sin devolver detalles internos. Rutas API nunca caen al fallback SPA. Proponé mismo origen para producción, sin desplegar; documentá CSRF y comportamiento de sesión, sin implementar flujos completos de login todavía.
5. Compose local con PostgreSQL, backend y frontend, healthchecks, volumen persistente y puertos locales; `.env.example`, `.gitignore`, migraciones reproducibles, email local capturado. Documentá comandos de arranque, parada y reset explícito de datos de desarrollo. No ejecutar borrados destructivos sin permiso.
6. Configurá lint/format/typecheck, Vitest y pytest/pytest-django, Playwright smoke si disponible y CI GitHub Actions con PostgreSQL de test. CI ejecuta build frontend, checks Django, migraciones y pruebas; sin despliegue automático. Agregá smoke de render, API, manejo de error, BD y settings seguros. No sustituir PostgreSQL por SQLite silenciosamente.
7. Ejecutá pruebas, build, lint, typecheck y checks de migraciones sobre entorno aislado. Si falta Docker u otra herramienta reportá bloqueo exacto y comando reproducible, no simules éxito. No hacer commit/push sin pedido explícito.
8. Actualizá README de ejecución preservando documentación funcional. Informá archivos modificados, decisiones técnicas, comandos/resultados reales, limitaciones y plan de Fase 1. Detenete al completar Fase 0.

## Criterios de aceptación
Frontend y API arrancan localmente y se comunican; PostgreSQL real y migraciones reproducibles; build TS exitoso o bloqueo explícito; API health y errores coherentes; CI definido; sin secretos ni funcionalidades futuras; documentación intacta. No implementar invitaciones, fiscalización, pagos, ranking ni motor competitivo todavía.

## Continuidad
Aplicá el protocolo de AGENTS.md antes de la primera edición y en cada checkpoint de Fase 0. Si ya existe código, reconciliá los registros con Git y retomá la tarea pendiente; no reinicialices.
