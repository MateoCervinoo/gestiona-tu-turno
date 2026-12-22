# Incidencias y deuda técnica
Sin incidencias de implementación verificadas: todavía no se ha inspeccionado el código. Los pendientes de producto siguen en docs/00-decisiones.md y no se resuelven aquí por inferencia.

Registrar por incidencia: ID, fecha, severidad, tarea/RF/RN/TC afectado, pasos de reproducción, evidencia sin datos sensibles, solución temporal, estado y criterio de cierre.

- F0, 22/12/2026. Sandbox sin acceso al socket Docker, sin Django ni servidor PostgreSQL instalados, DNS de paquetes inaccesible. Chromium aborta al iniciar por permisos. Ejecutar el workflow de verificación en un host con Docker. Las advertencias de directivas «use client» de React Router no impidieron el build.
