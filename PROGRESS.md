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
