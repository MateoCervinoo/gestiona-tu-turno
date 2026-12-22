# Estructura objetivo del repositorio
La fase 0 crea solo infraestructura y módulos mínimos; los demás directorios son mapa futuro, no obligación de generar stubs.
```text
padelid/
  frontend/
    src/
      app/                 # router, providers, composición
      components/          # UI compartida
      features/            # auth, players, organizations, catalogs, clubs,
                           # tournaments, registrations, availability, fiscalization,
                           # payments, competition, scheduling, results, notifications
      services/            # cliente HTTP y contrato generado
      layouts/
    tests/
    package.json
    package-lock.json
    vite.config.ts
    tsconfig.json
  backend/
    config/settings/       # base, local, prod
    apps/                  # accounts, common; luego organizations, catalog, venues,
                           # tournaments, registrations, availability, eligibility,
                           # payments, competition, scheduling, results, notifications, audit
    tests/
    manage.py
    pyproject.toml
  e2e/
  infrastructure/          # Dockerfiles y scripts cuando hagan falta
  docs/adr/
  .github/workflows/ci.yml
  compose.yaml
  .env.example
  .gitignore
  AGENTS.md
  README.md
  PROMPT-CODEX.md
  PROMPTS-POR-FASE.md
```
Backend por módulo: models, services, selectors, serializers, permissions, views, urls, migrations y tests según necesidad. Servicios aplican transacciones e invariantes; selectors filtran por alcance. React features contienen componentes, hooks y consultas del dominio; componentes compartidos sin reglas deportivas. Contrato OpenAPI versionado en docs o generado reproduciblemente; documentar comando y comprobar drift en CI cuando exista API. No usar aliases inconsistentes para módulos; distinguir nombres de dominio y rutas HTTP.

## Ejecución objetivo
`docker compose up --build` levanta frontend, backend y PostgreSQL locales; documentar alternativa de ejecutar Vite y Django en host con BD en contenedor. No asumir que el comando funciona hasta implementar y probar. Bind local, healthchecks, variables de entorno, volumen persistente de BD y migraciones explícitas. Correo capturado localmente; datos ficticios. En producción build estático y servidor WSGI/ASGI adecuado, no Vite dev server ni Django runserver.

## Registro de continuidad
En raíz: PROGRESS.md, TASKS.md, HANDOFF.md y RESUMIR-CODEX.md; en docs/: KNOWN-ISSUES.md y devlog/ con entradas por sesión.
