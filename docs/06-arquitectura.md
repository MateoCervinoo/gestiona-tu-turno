# Arquitectura v1.1 — stack confirmado
**CONFIRMADO:** React + TypeScript + Vite + Python/Django REST Framework + PostgreSQL. Monorepo con frontend SPA y backend monolítico modular. No microservicios. Django Admin exclusivamente para operaciones internas autorizadas; no sustituye paneles React ni el control de alcance.

## Contexto y contenedores
```mermaid
flowchart LR
 U[Visitantes y cuatro roles] --> R[React SPA]
 R -->|HTTPS JSON /api/v1| A[Django REST Framework]
 A --> D[Servicios de dominio y políticas]
 D --> P[(PostgreSQL)]
 D --> F[Storage privado]
 D --> H[Motor de horarios]
 D --> O[Outbox y tareas periódicas]
 O --> E[Correo]
 R --> W[WhatsApp manual]
```
Banco externo sin API inicial. OR-Tools es una biblioteca candidata del backend, no servicio remoto. El cliente nunca accede directamente a la BD. Contratos REST versionados y OpenAPI; frontend consume DTO explícitos, sin replicar decisiones deportivas. Ver docs/10-estructura-repositorio.md.

## Herramientas propuestas por capa
| Capa | Herramienta |
|---|---|
| UI | React Router, Tailwind, shadcn/ui opcional |
| Datos remotos | TanStack Query; polling solo cuando necesario |
| Formularios | React Hook Form y Zod, validación autoritativa DRF |
| API | DRF serializers, permisos y servicios; drf-spectacular candidato para OpenAPI |
| Persistencia | Django ORM y migraciones, PostgreSQL |
| Tests | Vitest, React Testing Library, pytest/pytest-django, Playwright |
| Horarios | OR-Tools CP-SAT candidato, biblioteca de calendario y drag/drop en fase 6 |
| Infra | Docker Compose, GitHub Actions, Render candidato |
Versiones soportadas compatibles y lockfiles al iniciar; no instalar todas las librerías futuras. Evitar dependencias circulares, signals ocultas y abstracciones prematuras. Custom user desde primera migración.

## Comunicación y despliegue
Preferencia propuesta: mismo origen en producción, compilar Vite en build multietapa y servir assets y fallback SPA desde la aplicación o proxy; reservar /api/, /admin/, /health/ y rutas de archivos, nunca devolver HTML ante error API. Sin servidor Node permanente. Alternativa: hosting estático separado con CORS exacto, cookies y CSRF revisados; no habilitar credenciales con wildcard. En local Vite 5173 proxy /api y /health a Django 8000; PostgreSQL 5432 no expuesto públicamente. Sesiones de servidor, cookie HttpOnly y CSRF para mutaciones (incluido login), no JWT en localStorage. Proteger endpoints incluso si UI oculta botones.
Resultados: polling inicial orientativo 5–10 s en vista activa, cancelar al desmontar/ocultar, refrescar tras mutaciones y usar versiones para no aplicar datos obsoletos. WebSockets, Redis y workers dedicados solo tras medición. El solver debe tener límite de tiempo y no bloquear peticiones largas; ejecutar fuera de petición si necesario. Para tareas durables usar registro en BD y ejecución periódica idempotente; proveedor y presupuesto pendientes.

## Algoritmo de programación
Entrada: versión del cuadro, partidos y dependencias, ventanas por cancha, restricciones de ambos jugadores, sede preferida, descanso, duración, traslados. Propuesta: interfaz de solver independiente, baseline greedy determinista y evaluación de OR-Tools CP-SAT con casos representativos (P06). No instalar OR-Tools en fase 0. Representar intervalos discretizados con resolución configurable; verificar tiempo de traslado y descanso. Priorizar cantidad asignada, luego preferencias y duración. No afirmar óptimo ni imposible si búsqueda agota tiempo; diferenciar INFEASIBLE probado, TIME_LIMIT y PARTIAL. Para cada pendiente explicar conflictos observados, ofrecer ampliar canchas/ventanas o modificar preferencias. Dependencias futuras con posibles participantes requieren política P06. Revalidar contra última versión de BD antes de publicar, transacción y bloqueos ante otros torneos compartiendo cancha/jugador. No publicar un cronograma inválido; propuesta parcial visible solo al organizador. Ejecutar tarea larga fuera de petición cuando necesario.
## Seguridad
Sesiones HttpOnly/Secure/SameSite, CSRF, TLS, password hashing mantenido por Django, rate limit en login/recovery/invites, tokens opacos de uso único y caducidad, mensajes genéricos de login, reautenticación en acciones críticas propuesta. MFA no obligatorio por decisión 56; recomendarlo a admin, proteger GitHub y hosting con MFA. Nunca registrar tokens, contraseñas ni comprobantes en logs. Archivos privados con autorización por recurso y URL firmada corta, límites de tamaño/tipos, verificar contenido y aislar cargas, escaneo antes de disponibilizar comprobantes (proveedor pendiente). No renderizar SVG/HTML subido. Fotos públicas solo versión sanitizada si política permite; perfiles registrados. Gestión de secretos por entorno. Audit trail append-only a nivel aplicación, acceso restringido, retención P07. Validar Ley 25.326 y política con profesional antes de piloto; no afirmar cumplimiento automático.
## Infraestructura y costos consultados 21/12/2026
- Render candidato: web $7 + Postgres $6 + 5GB x $0.30 = $14.50/mes base. Paid Postgres incluye PITR; revisar retención y hacer restore drill. https://render.com/hosting/postgresql ; https://render.com/docs/postgresql-backups ; https://render.com/pricing
- Railway Hobby mínimo $5 incluye $5 de consumo, excedentes variables; backups/PITR a evaluar y configurar. https://railway.com/pricing ; https://docs.railway.com/pricing/plans ; https://railway.com/guides/postgres-backups-restores
- Supabase Pro $25 base más hosting de app; PITR desde ~$100/mes adicional, no preferido para objetivo de costo. https://supabase.com/pricing ; https://supabase.com/docs/guides/platform/manage-your-usage/point-in-time-recovery
- Storage S3 compatible y correo transaccional (ej. Resend https://resend.com/pricing) pendientes de proveedor/precio; tareas programadas, dominio, impuestos y excedentes no incluidos. Objetivo $15–20, techo declarado $50. No garantizar costo sin medición; servidor/DB pequeños sujetos a prueba de carga. No presupuestar free tiers como SLA.
## Entornos y despliegue
Local React/Vite con proxy /api a Django, PostgreSQL via compose, correo capturado, storage local privado o emulador, fixtures sintéticas. Producción separada: secrets, DEBUG=false, dominio/TLS, migraciones controladas, health endpoint sin datos, logs/alertas, tareas de expiración/outbox mediante ejecución programada idempotente (servicio y costo pendientes). GitHub privado personal; agregar socio solo con permisos explícitos. CI lint/test/migrations check/secret scan. Sin staging permanente; prueba local contra PostgreSQL y copia restaurada aislada sin datos reales en equipo sin autorización. Despliegue manual aprobado fuera de torneos activos, backup previo, migraciones compatibles, rollback de app y plan de recuperación de datos. RPO objetivo 1h, RTO pendiente; probar PITR y restauración de archivos; copias cifradas independientes con retención P07. Monitorear último backup, outbox y tareas, error rate, espacio y presupuesto. No lanzar piloto hasta confirmar recuperación y procedimientos.
