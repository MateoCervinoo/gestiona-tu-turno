# Instrucciones permanentes para agentes de código

> Versión 1.1 · 21/12/2026

1. Leer README y docs/00-decisiones.md antes de cambiar código. Las decisiones CONFIRMADO son requisitos, PROPUESTA requiere aceptación cuando afecta producto o arquitectura, PENDIENTE no se inventa. Registrar contradicciones y ADR.
2. Trabajar por fase pequeña, no construir todo el MVP a la vez. Antes de editar inspeccionar repo y reportar plan, archivos y requisitos RF/RN/TC. No sobreescribir trabajo previo ni ejecutar despliegues, pagos, acciones externas o migraciones de producción sin autorización.
3. Mantener separación de dominio, aplicación, persistencia y UI; monolito modular. Validar permisos en servidor, denegar por defecto, filtrar por organización/caso. No usar role switching de demo para seguridad. No inventar reglas deportivas ni valores de catálogo en producción.
4. PostgreSQL real en integración; transacciones y locks para cupos, confirmación, pagos y resultados. Idempotencia, snapshots, auditoría. No floats monetarios. UTC para instantes, zona torneo para visualización. No borrar histórico por cascada accidental.
5. Nunca guardar secretos ni PII en git/logs/test fixtures. No enviar contraseñas por email. No usar datos reales para seeds. No exponer categoría validada/notas/archivos privados. Proteger tokens y comprobantes.
6. Agregar tests positivos, negativos y concurrencia según docs/08-pruebas.md. Ejecutar lint, tests y checks de migraciones. Reportar comandos, resultados reales y fallos; no declarar éxito si no se pudo ejecutar. No debilitar tests para pasar.
7. Documentar setup, variables, versiones soportadas, migraciones y cambios. Mantener .env.example sin secretos. Actualizar trazabilidad y pendientes. Terminar cada fase con resumen, decisiones nuevas, riesgos, pruebas y siguiente fase sugerida.
8. No integrar ranking, Mercado Pago, WhatsApp automático, Premium, facturación o Máster en MVP. No copiar prototipo HTML antiguo como diseño definitivo. Marca provisional configurable.

## Stack aprobado v1.1 (obligatorio)
- React + TypeScript + Vite en `frontend/`; Python/Django REST Framework en `backend/`; PostgreSQL. No sustituir por Next.js, HTMX o templates como interfaz principal. Django Admin interno permitido.
- Monorepo, backend modular; no microservicios. Reglas y permisos autoritativos en backend. Frontend consume `/api/v1`, DTO explícitos y esquema OpenAPI; no importar modelos ORM ni duplicar reglas de negocio.
- Preferir mismo origen y proxy Vite local; sesiones HttpOnly y CSRF, no tokens de sesión en localStorage. No CORS permisivo.
- Validar frontend (typecheck, lint, tests y build) y backend (lint, pytest, checks, migraciones), contratos y E2E según fase. Fijar versiones y lockfiles; no instalar librerías futuras por anticipado. No modificar v1.1 funcional sin autorización.


## Continuidad obligatoria de sesiones (v1.1.1)
- Antes de editar, leer PROGRESS.md, TASKS.md, HANDOFF.md, docs/KNOWN-ISSUES.md y bitácora reciente; inspeccionar Git, incluidos cambios staged y sin commit. El registro es auxiliar: contrastarlo con el estado real.
- Dividir en tareas pequeñas con ID y criterio de aceptación; crear entrada de sesión en docs/devlog/ y marcar tarea EN CURSO antes de modificar código. Registrar el plan y siguiente acción en HANDOFF.md.
- Al completar cada tarea, cambio significativo o antes de una operación larga, guardar checkpoint escrito en PROGRESS.md, TASKS.md, HANDOFF.md y bitácora según corresponda. Registrar pruebas reales, fallos, archivos y cambios pendientes. Actualizar KNOWN-ISSUES y ADR cuando corresponda. No esperar al fin de fase ni a que se agoten tokens.
- Si se acerca el límite de sesión, priorizar dejar un checkpoint y detenerse en un punto consistente cuando sea posible. Si el corte fue abrupto, la próxima sesión reconcilia Git y pruebas; no repetir trabajo ni asumir que todo terminó.
- No hacer commit ni push sin autorización explícita. Recomendar al usuario un commit pequeño al terminar una tarea verificable; conservar cambios locales. No incluir secretos ni datos personales en registros. No marcar pruebas o tareas como exitosas sin evidencia.
- Para retomar utilizar RESUMIR-CODEX.md. Los registros no sustituyen la especificación ni autorizan cambios de alcance.

## Fase 2.5 y continuidad de datos ficticios
El contexto activo limita las concesiones vigentes en cada consulta privada. Mantener el selector de rol en todos los ambientes. Los accesos rápidos y seed requieren settings locales y habilitación explícita. En cada fase posterior ampliar idempotentemente los datos ficticios y sus pruebas según los flujos efectivamente implementados.
