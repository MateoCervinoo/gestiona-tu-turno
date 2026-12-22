# Modelo relacional conceptual

> Versión 1.1 · 21/12/2026

IDs UUID propuestos; timestamps UTC, FK restrictivas en histórico, versiones enteras para concurrencia. No constituye DDL final. Campos comunes created_at, updated_at, version donde corresponda. PK id salvo relaciones compuestas.
| Tabla | Campos principales y restricciones |
|---|---|
|user|email normalizado unique, password_hash, verified_at, status; autenticación framework|
|player|user_id unique FK, nombres, teléfono, género, birth_date, photo_file_id, declared_category_id nullable|
|role / user_role|rol catálogo fijo; usuario/rol unique, granted_by, revoked_at; historial de concesiones|
|organization / membership|nombre, logo, descripción, contacto; org/user, granted_by, estado; membresía activa única|
|fiscal_assignment|user_id, org_id o tournament_id (exactamente uno), vigencia, granted_by|
|category / division / match_format|código estable, nombre, orden/criterio, activo; versiones de división/formato con reglas tipadas y validadas|
|player_category_history|player_id, category_id, fiscal_id, motivo, effective_at, superseded_at; máximo una actual|
|club / court / opening_window|club nombre, ubicación URL/coords, timezone; cancha identificada por club; horario habitual y excepciones|
|tournament|org_id, nombre, fechas, timezone, estado, precio base, unidad, plazo invitación/pago, política, version|
|tournament_venue / court_window|torneo/club, cancha, start/end, disponibilidad asignada; impedir ventanas incompatibles según P06|
|tournament_division|tournament_id, division_version_id, configuración edad y defaults|
|competition / competition_revision|division_id, category_id, estado, cupo, precio override, formato, fecha inicio, snapshot reglas por revisión; unique combinación efectiva según P01|
|registration|competition_id, submitted_at, estado, revisión aceptada, amount_due_minor, currency, pricing_unit, version; motivo excepción|
|registration_member|registration_id, player_id, valid_from/to, confirmed_at, slot 1/2; máximo dos activos; unicidad jugador/competencia activa con tabla de claims o índice compatible|
|invitation|registration_id, destinatario privado, token_hash unique, expires_at, consumed_at, estado|
|availability / availability_change|member_id, venue/window o intervalo, tipo, preferencia; actor, estado solicitud, revisión|
|eligibility_review / appeal|registration_id, tipo (edad/deportiva/múltiple), assigned_fiscal, estado, motivo, resolución, revisiones; appeal admin|
|reservation / waitlist|registration_id unique activa, competition_id, expires_at, estado; cola orden submitted_at, id|
|payment / refund|registration_id, payer_id, amount_minor positivo, currency, reference, proof_file_id, status, verified_by/at; refund referencia pago y motivo|
|group / group_entry|competition_id, draw_revision, nombre; registration_id, seed, posición resuelta|
|match / match_slot|competition_id, fase, estado, formato_version, score_revision; dos slots con origen inscripción, clasificación grupo, ganador previo o bye|
|match_participant|match_id, slot, player_id, registration_member_id; snapshot participantes reales, inmutable tras inicio salvo corrección auditada|
|match_set / result_revision|match_id, revisión, ordinal, score_a/b, tipo; historial de corrección, actor, motivo|
|schedule_assignment|match_id, court_id, start/end, schedule_revision, estado; exclusión solape cancha en PostgreSQL cuando viable; jugador via claims transaccionales/validador|
|note / note_revision|player_id, org/case scope, author_id, etiqueta, texto, motivo, version|
|file_asset|storage_key, owner_scope, mime, size, checksum, clasificación, estado; privado por defecto|
|notification / outbox|recipient_id, event_id, channel, payload mínimo, dedupe_key unique, status, attempts, next_attempt_at|
|audit_event / account_merge|actor, action, resource, before/after minimizado, reason, timestamp; merge origen/destino y plan de resolución|

```mermaid
erDiagram
 USER ||--o| PLAYER : has
 USER ||--o{ USER_ROLE : receives
 USER ||--o{ MEMBERSHIP : joins
 ORGANIZATION ||--o{ MEMBERSHIP : contains
 ORGANIZATION ||--o{ TOURNAMENT : owns
 CLUB ||--o{ COURT : has
 TOURNAMENT ||--o{ TOURNAMENT_VENUE : uses
 CLUB ||--o{ TOURNAMENT_VENUE : hosts
 TOURNAMENT ||--o{ TOURNAMENT_DIVISION : contains
 TOURNAMENT_DIVISION ||--o{ COMPETITION : contains
 CATEGORY ||--o{ COMPETITION : classifies
 COMPETITION ||--o{ REGISTRATION : accepts
 REGISTRATION ||--o{ REGISTRATION_MEMBER : versions
 PLAYER ||--o{ REGISTRATION_MEMBER : participates
 REGISTRATION ||--o{ PAYMENT : pays
 REGISTRATION ||--o{ ELIGIBILITY_REVIEW : reviewed
 REGISTRATION ||--o{ RESERVATION : reserves
 REGISTRATION_MEMBER ||--o{ AVAILABILITY : declares
 COMPETITION ||--o{ GROUP : groups
 GROUP ||--o{ GROUP_ENTRY : contains
 REGISTRATION ||--o{ GROUP_ENTRY : enters
 COMPETITION ||--o{ MATCH : plays
 MATCH ||--o{ MATCH_SLOT : has
 MATCH ||--o{ MATCH_PARTICIPANT : snapshots
 PLAYER ||--o{ MATCH_PARTICIPANT : played
 MATCH ||--o{ MATCH_SET : scores
 MATCH ||--o{ SCHEDULE_ASSIGNMENT : schedules
 COURT ||--o{ SCHEDULE_ASSIGNMENT : hosts
```
## Vista de clases (dominio, no ORM)
```mermaid
classDiagram
 class Registration {
   +submit()
   +confirmMember()
   +cancel()
 }
 class EligibilityService {
   +evaluate()
   +resolveReview()
 }
 class CapacityService {
   +reserve()
   +promoteWaitlist()
 }
 class PaymentService {
   +verifyTransfer()
   +calculateBalance()
 }
 class DrawService {
   +generateGroups()
   +generateBracket()
 }
 class Scheduler {
   +propose()
   +validate()
 }
 class Match {
   +recordSet()
   +finalize()
   +suspend()
 }
 class StandingsService {
   +calculate()
   +resolveTie()
 }
 Registration --> EligibilityService
 Registration --> CapacityService
 Registration --> PaymentService
 DrawService --> Match
 Scheduler --> Match
 StandingsService --> Match
```
Servicios de aplicación coordinan transacciones; entidades puras no hacen HTTP ni envían correo. Los nombres de métodos son conceptuales.

## Aplicación a v1.1
Implementación mediante Django ORM y migraciones PostgreSQL, custom user desde primera migración. DTO REST independientes del modelo persistido; no exponer tablas directamente.
