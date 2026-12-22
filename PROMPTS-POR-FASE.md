# Prompts posteriores (ejecutar de a uno)

> Versión 1.1 · 21/12/2026

Prefijo común: «Leé AGENTS.md y docs/ completos, inspeccioná el repo y verificá fase anterior. Implementá exclusivamente la fase indicada. Identificá RF/RN/TC, pendientes bloqueantes y ADR; no inventes políticas. Ejecutá pruebas reales y reportá resultados, cambios y riesgos. No desplegar ni push sin autorización.»

- Fase 1: identidad, activación, recuperación, roles, membresías, organizaciones y asignaciones. RF01–04, TC01–03,25. Resolver P01 antes de exigir género/categorías de producción. Asegurar custom user y permisos por alcance. No correo real local.
- Fase 2: catálogos versionados, clubes/canchas/ventanas, torneo/división/competencia, wizard y explorador público. RF05–08, TC04–05. Implementar herencia y snapshots; no crear seeds oficiales no aprobados.
- Fase 3: invitaciones, consentimiento, preinscripción, disponibilidad, fiscalización y reservas/lista de espera. RF09–13, TC06–10,29–30. Resolver P02/P03 y testear concurrencia PostgreSQL.
- Fase 4: pagos manuales, comprobantes privados, saldo, expiración, revisión tardía, reembolsos y notificaciones. RF14–15, TC11–12,22,25–26. Resolver P03/P07. No integrar pagos externos.
- Fase 5: grupos, sorteo reproducible, eliminatorias, formatos, sets, clasificación, correcciones, historial de participantes. RF16/18/19, TC13–16,19–21. Resolver P04/P05; no inventar WO ni scoring.
- Fase 6: motor horarios independiente, preferencias/ventanas/traslados, propuesta parcial y editor, validación final. RF11/17, TC17–18,29–30. Resolver P06; probar conflictos intercompetencia y sede.
- Fase 7: auditoría, fusión, baja, notificaciones, seguridad y runbook, prueba E2E de torneo, carga y restore. RF20–21, TC23–28 y regresión completa. Resolver P07/P08 antes de piloto; preparar despliegue sin ejecutarlo.

## Condición transversal v1.1
Cada fase entrega un corte vertical: modelos/migraciones y servicios DRF, permisos por recurso, serializers y contrato OpenAPI, pantallas React y estados de error, pruebas backend/frontend e integración. Fase 1 incluye sesión/CSRF y limpieza de caché al cambiar identidad; fase 2 filtros y wizard React; fase 3 disponibilidad como feature separada; fase 4 archivos privados; fase 5 resultados con polling y versiones; fase 6 editor de calendario y solver con OR-Tools como candidato, sin garantizar optimalidad; fase 7 build de producción, prueba restore y E2E. Ejecutar typecheck/lint/build y pytest/migraciones por fase. No modificar reglas confirmadas ni instalar dependencias antes de su fase.

Aplicar el protocolo de continuidad de AGENTS.md durante cada fase; registrar cada tarea y usar RESUMIR-CODEX.md en sesiones nuevas.
