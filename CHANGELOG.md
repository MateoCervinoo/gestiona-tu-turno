# Historial de cambios
## 1.1.1 — continuidad documental
- Añadidos registros de progreso, tareas, relevo, incidencias y bitácora, y prompt de reanudación.
- Actualizados AGENTS, prompts y README para checkpoints incrementales.
- Sin cambios de stack, reglas funcionales ni implementación.
## 1.1 — 21/12/2026
- Stack aprobado D96: React/TS/Vite + Django REST Framework + PostgreSQL.
- Actualizados ADR, arquitectura, mapa de repositorio, contratos REST, seguridad de integración, prompts, CI y pruebas técnicas.
- Preservadas respuestas 1–95, RF/RNF, RN, TC01–30 y pendientes deportivos/comerciales. No se aprueba hosting ni herramientas auxiliares por extensión.
- No hay código ejecutable ni pruebas de runtime; costos heredados de v1.0, no nueva cotización. Se mantiene v1.0 sin cambios.

## Fase 1 · identidad y organizaciones

Registro adulto y activación por correo, recuperación, perfil deportivo, sesiones con CSRF y paneles institucionales. Concesión y revocación auditada por alcance. Correcciones sensibles por administrador con actor, fecha y motivo. Nuevas migraciones de accounts y organizations, contrato en docs/openapi.yaml y verificación manual en README.

## 24/12/2026 · Fase 3

Inscripción propia y asistida, consentimientos personales, disponibilidad independiente, validación deportiva, casos fiscales privados, cambio de competencia, reservas y lista de espera. Seis migraciones de registrations. Setup y recorridos en README.md.

## Fase 4 · Pagos de inscripciones

Precio pactado por publicación, instrucciones bancarias privadas, comprobantes, transferencias parciales y devoluciones auditadas. Panel por rol, confirmación con reserva vigente, avisos de vencimiento y escenarios locales en dos organizaciones. Migraciones registrations 0007–0010.

## Fase 5 · Motor competitivo (desarrollo local)
Sorteos y borradores por competencia, cuadros con pases libres, marcadores versionados, tablas, sustituciones con consentimiento, historial por participantes efectivos y consulta periódica de resultados. Migraciones tournaments 0006–0009. Datos de desarrollo con seed_dev_data --competitions.

## Fase 6 · Programación de horarios
Propuestas automáticas con validador de recursos y participantes, editor manual, cronograma personal y consulta pública. Las revisiones oficiales conservan la asignación anterior y distinguen un partido pendiente de una reserva eliminatoria. La disponibilidad imposible se aplica por sede. La programación exige una sola sede por jugador y fecha local y contempla descanso más traslado entre fechas.

## Fase 7 en curso
- Verificación del contenido del build de producción en CI y primer ensayo local de restauración lógica documentado en docs/16-backups-y-recuperacion.md.
