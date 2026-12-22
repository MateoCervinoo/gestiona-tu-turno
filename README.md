# PádelID — especificación v1.1.1
21/12/2026. Nombre provisional. Especificación funcional y base técnica de Fase 0.

**Stack confirmado:** React + TypeScript + Vite + Python/Django REST Framework + PostgreSQL. Frontend y backend separados en un monorepo; backend monolítico modular. Desarrollo local y producción.

## Inicio
1. Copiar el contenido a la raíz del repositorio privado personal.
2. Leer `AGENTS.md`, `docs/00-decisiones.md` y `docs/06-arquitectura.md`.
3. Abrir Codex en el repositorio y ejecutar `PROMPT-CODEX.md` (Fase 0 exclusivamente). No es necesario volver a autorizar el stack.
4. Continuar con `PROMPTS-POR-FASE.md` solo al aprobar la fase anterior.

CONFIRMADO = requisito; PROPUESTA = recomendación revisable; PENDIENTE = no inventar. Prevalecen decisiones y aclaraciones del usuario. Los diagramas son conceptuales, no migraciones ejecutables. Ver `CHANGELOG.md` y `docs/10-estructura-repositorio.md`.

## Continuidad (revisión v1.1.1)
Consultar PROGRESS.md, TASKS.md, HANDOFF.md, docs/devlog/ y docs/KNOWN-ISSUES.md. En una sesión nueva utilizar RESUMIR-CODEX.md. No reemplazar registros ya actualizados por plantillas iniciales.

## Ejecutar la Fase 0 localmente

Desde la raíz, con Docker Compose y acceso al registro de imágenes, crear una configuración exclusiva de desarrollo la primera vez. El comando preserva un archivo existente.

```sh
(umask 077; set -C; sed -e "s/^DJANGO_SECRET_KEY=$/DJANGO_SECRET_KEY=$(openssl rand -hex 48)/" -e "s/^POSTGRES_PASSWORD=$/POSTGRES_PASSWORD=$(openssl rand -hex 32)/" .env.example > .env)
docker compose up --build --wait
docker compose ps
curl -i http://localhost:5173/api/v1/health/
```

Abrir http://localhost:5173 y pulsar **Volver a consultar**. Se espera «Servicio disponible» y HTTP 200 con `{"status":"ok"}`. Una ruta inexistente bajo /api/v1 devuelve 404 JSON. La API también escucha en localhost:8000. El backend aplica migraciones antes del arranque. El correo local queda en memoria del proceso Django. VITE_BRAND cambia el nombre visible.

```sh
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec backend python manage.py migrate --check
docker compose exec backend pytest
docker compose exec frontend npm test
docker compose exec frontend npm run build
docker compose down
```

El volumen pgdata persiste al detener los servicios. Solo para reiniciar deliberadamente los datos locales, ejecutar `docker compose down -v` y volver a levantar el proyecto.

Para desarrollo en host, levantar solo PostgreSQL con `docker compose up -d db`, exportar las variables locales con `set -a; . ./.env; set +a` y usar Python 3.13.11 en un entorno virtual. Desde backend ejecutar `pip install -r requirements.lock`, `python manage.py migrate` y `python manage.py runserver`. En otra terminal, desde frontend con Node 26.15.0, ejecutar `npm ci` y `npm run dev`. Para el smoke de navegador con los servicios levantados usar `npx playwright install chromium` y `npm run e2e`.

Las versiones de Django, DRF y herramientas Python están fijadas para Linux en requirements.lock. npm resuelve las dependencias con package-lock.json. Compose usa PostgreSQL 17.7. El contrato HTTP está en docs/openapi.yaml. Para producción se propone HTTPS de mismo origen, servir dist como estáticos y enrutar /api y /health al servidor Django antes del fallback SPA. La sesión viaja en cookie HttpOnly. Las futuras mutaciones autenticadas deberán enviar el token CSRF en X-CSRFToken. Esta fase expone únicamente lectura pública de salud.
