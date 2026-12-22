# SRS — alcance y requisitos

> Versión 1.1 · 21/12/2026

## Visión
Centralizar torneos amateur inicialmente en Córdoba, generar historial deportivo confiable y reducir trabajo administrativo. Ranking, reputación y Máster son evolución posterior. Producto web responsive, hasta 500 jugadores registrados como hipótesis, no concurrencia garantizada.
## Glosario
Usuario: identidad autenticada. Jugador: perfil deportivo. Organización: entidad responsable comercial y operativa. Organizador: persona autorizada dentro de una organización. Fiscal: persona asignada a revisar casos deportivos. Torneo: evento con una o varias sedes y jornadas. División: regla de composición. División del torneo: configuración compartida por tipo. Competencia: categoría y restricciones concretas dentro de una división. Inscripción: solicitud y participación de una pareja en una competencia. Pareja: integrantes versionados de esa inscripción, no entidad permanente. Partido: encuentro entre dos inscripciones con participantes reales congelados. Reserva: derecho temporal a un cupo. Pago: movimiento monetario verificado, distinto de la deuda.
## Requisitos y aceptación
| ID | Requisito | Aceptación mínima |
|---|---|---|
|RF01|Alta y activación por email; recuperación de contraseña; mayores de 18|Enlace único con expiración; sin password enviado; fecha verificada según declaración; no acceso antes de activar|
|RF02|Perfil jugador y recordatorios foto/categoría|Alta no exige esos campos; historial derivado de partidos reales|
|RF03|Roles múltiples y membresías|Solo admin asigna privilegios y colaboradores, acceso contextual|
|RF04|Organizaciones con nombre, logo, descripción, contactos institucionales|Correo de contacto separado del login; torneos permanecen si miembro se desvincula|
|RF05|Admin administra categorías, divisiones, reglas de partido, clubes/canchas|Desactivar no borra histórico; versiones de reglas conservadas|
|RF06|Club con nombre, mapa, horarios habituales, canchas identificadas|Organizador selecciona canchas y franjas reales de una o varias sedes|
|RF07|Wizard de torneo con fechas, divisiones, categorías, precio base, cupos, política de cancelación|Libre 3–7 + femenino 3–5 crea 8 competencias; herencia explícita; personalización por competencia|
|RF08|Publicación, búsqueda/calendario y cierre|Visitantes ven eventos publicados y resultados; inscripción requiere cuenta|
|RF09|Inscripción propia o asistida, invitación de compañero|Dos jugadores distintos confirman; vencimiento cancela y notifica; no cuentas compartidas|
|RF10|Validaciones iniciales|Género incompatible bloquea; edad deportiva admite revisión de organizador; menor de 18 no ingresa al MVP; categoría puede requerir fiscalización; múltiples competencias requieren autorización|
|RF11|Disponibilidad independiente|Cada integrante selecciona bloques ofrecidos, imposibles y preferencias de sede; organizador registra cambios con autor; P02/P06 antes de cerrar reglas|
|RF12|Revisión organizador y fiscal|Fiscal asignado revisa, solicita info, acepta/rechaza o propone cambio; organizador jugador pasa siempre por fiscal independiente; decisiones de categoría global separadas|
|RF13|Reservas, cola y cierre|Cupo contado atómicamente; cola por fecha original entre elegibles; promoción inicia plazo; P03 define casos de cierre y validación pendiente|
|RF14|Pago manual|Precio pactado y unidad congelados; varias transferencias; comprobante privado; suma validada no duplicada; saldo y excedente visibles; dinero a organización|
|RF15|Cambios y bajas|Reconfirmación de cambios relevantes, política de cancelación, registro de reembolso y revisión de pago tardío; sustitución antes de inicio y lesión excepcional sin alterar historial|
|RF16|Generación de grupos y cuadro|Tamaños 3/4 equilibrados, si no es viable informar; sorteo reproducible, edición antes de publicar; eliminación directa o tras grupos; byes bajo P04|
|RF17|Programación|Propuesta parcial válida y conflictos explicados; edición manual; validar canchas, personas, dependencias, ventanas, descansos y traslados antes de publicar|
|RF18|Resultados|Sets completos durante partido; organizador finaliza según formato; clasificación y cuadro recalculados; suspensión/WO/abandono con motivo; corrección crítica por admin|
|RF19|Historial y privacidad|Registrados ven perfil deportivo, visitantes resultados públicos; categoría validada/notas/PII no públicas; jugadores reales por partido|
|RF20|Notificaciones|In-app y correo automático; link WhatsApp manual sin prometer envío; publicación/cambios de horario, invitación, aprobación, rechazo, vencimiento y pago|
|RF21|Auditoría, reclamos, baja y fusión|Registro de cambios críticos; fusión admin revisa conflictos; solicitudes de acceso/rectificación/baja; nunca borrar histórico sin política legítima|
## Fuera del MVP
Ranking, puntos, reputación y comentarios de jugadores, Premium, pagos integrados, WhatsApp API, facturación automática, app nativa, Máster. No implementar tablas especulativas; conservar hechos deportivos y monetarios.
## No funcionales
- RNF01: móvil primero, español AR, accesibilidad WCAG 2.2 AA como objetivo propuesto; navegación por teclado, contraste y estados de error.
- RNF02: timezone por torneo (inicial America/Argentina/Cordoba), almacenar instantes UTC y fecha civil de nacimiento; ARS en centavos enteros, sin floats.
- RNF03: permisos server-side por recurso, mínimo privilegio, protección CSRF/XSS, sesiones seguras, hash de contraseñas de biblioteca mantenida, limitación de intentos, no secretos en git.
- RNF04: transacciones y restricciones de BD, idempotencia, control de versión concurrente, auditoría sin secretos.
- RNF05: objetivo propuesto de respuesta p95 < 1s lecturas simples y < 2s escrituras sin tareas pesadas; validar con carga propuesta de 30 usuarios concurrentes, no inferida de 500 registrados. Polling cada 10–15s para marcadores como propuesta.
- RNF06: local y producción separados, CI sin despliegue automático no aprobado, backups y restauración probada; RPO objetivo 1h durante torneo, RTO pendiente.
- RNF07: logs estructurados, alerta de fallos de correo/tareas, monitoreo de recursos y gastos; errores sin datos privados.

## Aplicación a v1.1
La decisión técnica D96 no cambia alcance ni requisitos RF/RNF. React consume API DRF; validación y autorización permanecen en servidor.
