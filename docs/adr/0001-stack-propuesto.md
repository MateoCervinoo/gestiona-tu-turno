# ADR-0001 — selección de stack
Estado: ACEPTADO el 21/12/2026; reemplaza la propuesta v1.0 (Django Templates/HTMX).

Decisión: React + TypeScript + Vite + Python/Django REST Framework + PostgreSQL. Contexto: desarrollador único con Codex, hasta 500 jugadores, paneles interactivos, cuadros y calendarios, USD 15–20 objetivo.

Alternativas evaluadas: Django/HTMX (menor complejidad, menos conveniente para UI interactiva); Next.js (SSR/SEO valiosos pero mayor complejidad de integración con backend independiente); FastAPI (API nativa, más ensamblaje administrativo); NestJS/Spring Boot (válidos, diferente ecosistema). No se requieren microservicios.

Consecuencias: dos toolchains y contrato API, mayor esfuerzo en autenticación, tests de integración y build. React permite evolución de UI; Django aporta ORM, auth y admin; PostgreSQL garantiza integridad mediante restricciones y transacciones. Mitigar mediante monorepo, OpenAPI, CI y mismo origen propuesto. SEO público y vistas previas de enlaces requieren evaluación posterior. Proveedores, versiones y herramientas auxiliares no se consideran confirmados por esta decisión.
