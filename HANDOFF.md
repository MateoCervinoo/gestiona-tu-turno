# Estado de Fase 0

El usuario verificó en Compose el recorrido React → Django → PostgreSQL. Los tres servicios arrancaron, la portada mostró «Servicio disponible», makemigrations informó «No changes detected», pytest aprobó cinco casos y Vitest dos. El build generó dist con dos advertencias de React Router. El usuario ejecutó migrate --check sin informar error.

Falta verificar el smoke de Playwright con la aplicación levantada y registrar la ejecución de CI. Este entorno carece de acceso a Docker y de metadatos Git. La implementación permanece local. Fase 1 requiere autorización.

## F0-08 · Mantenimiento de CI

Git disponible y árbol limpio al iniciar. Plan: actualizar las dos acciones y comparar el workflow con HEAD antes de registrar las pruebas.

F0-08 completada y validada localmente. Siguiente verificación de F0-05: revisar el job validar en GitHub Actions tras el push del usuario, incluido Playwright.

## 22/12/2026 · Preparación de Fase 1

F0-05/06 · Verificación local de 4a79ddd aprobada. Ruff, Django check y check --deploy, makemigrations --check --dry-run, migrate --check, pytest (5), ESLint, Vitest (2), TypeScript/build y Playwright (1) pasaron con Compose y PostgreSQL 17.7. Dos advertencias conocidas de React Router. GitHub CLI carece de sesión para consultar CI privada. Siguiente acción: verificar el resultado del job validar de ese commit antes de iniciar F1-01. Inicio de Fase 1 autorizado. P01 sigue abierto.

Usuario confirma Actions verde en 4a79ddd. F0 cerrada. F1-01 en curso: servicio de alta y activación en accounts, persistencia y pruebas en backend/tests. P01 consultado antes de fijar el contrato de género.

F1-01, primer checkpoint. Servicio de enlaces de un uso y migración 0002 verificados con Ruff, makemigrations --check --dry-run y pytest (7 aprobadas en PostgreSQL). Siguiente paso: verificar endpoints y completar alta según P01.

F1-01 validada en backend: pytest (11) con alta concurrente, duplicado normalizado, edad mínima y visibilidad. RF03/04: primera prueba de denegación, conflicto y revocación aprobada. P01 confirmado para identidad. Continúan pantallas, auditoría y contrato.

F1-01 a F1-05: implementados alta, perfil, sesión, recuperación, organizaciones, privilegios y corrección auditada. PostgreSQL: pytest 13 aprobadas tras ampliar asignaciones; lint y typecheck React aprobados. F1-06 en curso, faltan contrato y verificación integrada final.

## Cierre verificado de Fase 1

Fase 1 completada localmente en feat/fase-1 sobre 4a79ddd. Seis migraciones aplicadas en PostgreSQL local. Ruff, Django check, check --deploy, makemigrations --check --dry-run y migrate --check aprobados. Pytest 18/18, Vitest 3/3, Playwright 2/2. ESLint, typecheck y build aprobados con dos advertencias conocidas de React Router. Se compararon las 19 rutas Django con OpenAPI y se resolvieron las referencias internas. No se ejecutó CI para estos cambios locales. El índice conserva el checkpoint documental que ya estaba staged al retomar. Verificar el diff completo contra HEAD antes del commit. Fase 2 pendiente de autorización.
