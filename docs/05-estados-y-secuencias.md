# Máquinas de estado y secuencias

> Versión 1.1 · 21/12/2026

Los estados son conceptos propuestos para implementación; la API debe exponer transiciones, no edición arbitraria del estado. Guardas y auditoría en servidor.
```mermaid
stateDiagram-v2
 [*] --> DRAFT
 DRAFT --> PUBLISHED
 PUBLISHED --> REGISTRATION_OPEN
 REGISTRATION_OPEN --> REGISTRATION_CLOSED
 REGISTRATION_CLOSED --> SCHEDULED: resolver pendientes y validar cuadro
 SCHEDULED --> IN_PROGRESS
 IN_PROGRESS --> FINISHED: competencias resueltas
 IN_PROGRESS --> SUSPENDED
 SUSPENDED --> IN_PROGRESS
 DRAFT --> CANCELLED
 PUBLISHED --> CANCELLED
 REGISTRATION_OPEN --> CANCELLED
 REGISTRATION_CLOSED --> CANCELLED
 SCHEDULED --> CANCELLED
 IN_PROGRESS --> CANCELLED
 SUSPENDED --> CANCELLED
```
Competencia tiene ciclo equivalente independiente; estado de torneo agregado sin exigir que todas inicien juntas. Cancelación inicia revisión de reembolsos y avisos. Reapertura antes de inicio es pendiente de política.
```mermaid
stateDiagram-v2
 [*] --> DRAFT
 DRAFT --> WAITING_PARTNER
 WAITING_PARTNER --> SUBMITTED: ambos confirman
 WAITING_PARTNER --> CANCELLED: expiración
 SUBMITTED --> UNDER_REVIEW
 UNDER_REVIEW --> SPORT_APPROVED
 UNDER_REVIEW --> REJECTED
 REJECTED --> RECONFIRMATION: propuesta alternativa
 RECONFIRMATION --> SUBMITTED: ambos aceptan
 SPORT_APPROVED --> WAITLISTED: sin cupo
 SPORT_APPROVED --> RESERVED: cupo disponible
 WAITLISTED --> RESERVED: promoción
 RESERVED --> CONFIRMED: saldo validado y reserva vigente
 RESERVED --> EXPIRED: plazo según P03
 CONFIRMED --> RECONFIRMATION: cambio relevante previo
 CONFIRMED --> CANCELLED: baja autorizada
 SUBMITTED --> CANCELLED
 UNDER_REVIEW --> CANCELLED
 WAITLISTED --> CANCELLED
 RESERVED --> CANCELLED
 CONFIRMED --> COMPLETED: participación termina
```
Estado de fiscalización independiente: REQUESTED -> ASSIGNED -> IN_REVIEW -> NEEDS_INFO -> IN_REVIEW -> APPROVED / REJECTED / PROVISIONAL. El significado de PROVISIONAL es P02, no equivalente automático a APPROVED. Reclamo genera un caso nuevo con revisión administrativa, no sobrescribe decisión original. Reconfirmación conserva obligación anterior y reserva según P03.
```mermaid
stateDiagram-v2
 [*] --> REPORTED
 REPORTED --> UNDER_VERIFICATION
 UNDER_VERIFICATION --> VERIFIED
 UNDER_VERIFICATION --> REJECTED
 UNDER_VERIFICATION --> EXCEPTION_REVIEW: tardío o excedente
 EXCEPTION_REVIEW --> VERIFIED
 EXCEPTION_REVIEW --> REJECTED
 VERIFIED --> PARTIALLY_REFUNDED
 VERIFIED --> REFUNDED
 PARTIALLY_REFUNDED --> REFUNDED
```
Cada transferencia posee estado independiente; nuevo comprobante crea intento nuevo o revisión auditada. Saldo agregado derivado; vencimiento corresponde a reserva/obligación, no elimina dinero recibido.
```mermaid
stateDiagram-v2
 [*] --> WAITING_PARTICIPANTS
 WAITING_PARTICIPANTS --> READY
 READY --> IN_PROGRESS: participantes y cancha válidos
 READY --> WALKOVER: resolución documentada
 IN_PROGRESS --> FINISHED: marcador válido
 IN_PROGRESS --> RETIRED
 IN_PROGRESS --> SUSPENDED
 SUSPENDED --> IN_PROGRESS: reanudar o reiniciar auditado
 SUSPENDED --> CANCELLED
 READY --> CANCELLED
```
Corrección no es cambio directo de estado: crea revisión nueva, verifica descendientes y exige admin si ya comenzaron. Byes no son partidos jugados.

## Alta e invitación
```mermaid
sequenceDiagram
 actor J as Jugador A
 participant W as Web
 participant DB as PostgreSQL
 participant N as Outbox/Correo
 actor P as Jugador B
 J->>W: Registro
 W->>DB: Usuario inactivo + token hash + evento
 W-->>J: Correo de activación (vía outbox)
 J->>W: Activar y definir contraseña
 J->>W: Elegir competencia e invitar compañero
 W->>DB: Borrador + invitación con vencimiento
 W->>N: Evento persistido
 N-->>P: Link de invitación
 P->>W: Activar/iniciar sesión y confirmar
 W->>DB: Confirmar identidad y ambos consentimientos
 W-->>J: Preinscripción presentada
```
## Fiscalización y cupo
```mermaid
sequenceDiagram
 actor O as Organizador
 participant S as Servicio
 participant DB as PostgreSQL
 actor F as Fiscal asignado
 O->>S: Revisar solicitud
 alt Requiere fiscal (incluye autoinscripción)
 O->>S: Derivar
 S->>DB: Caso asignado y evento
 F->>S: Resolver con motivo
 S->>DB: Resolución independiente de categoría global
 else Aprobación directa permitida
 O->>S: Aprobar
 end
 S->>DB: Transacción, bloquear competencia y contar cupos
 alt Cupo libre y elegible
 S->>DB: Reserva con expiración y notificación
 else Sin cupo
 S->>DB: Cola por orden original
 end
```
## Pago y publicación
```mermaid
sequenceDiagram
 actor J as Jugador
 actor O as Organizador
 participant S as Servicio
 participant DB as PostgreSQL
 J->>S: Adjuntar transferencia privada
 S->>DB: Registrar intento
 O->>S: Validar transferencia real
 S->>DB: Bloqueo, deduplicación, saldo y vigencia
 alt Completo y elegible
 S->>DB: Confirmar inscripción y evento
 else Tardío/excedente
 S->>DB: Registrar revisión sin confirmar
 else Parcial
 S->>DB: Mantener saldo pendiente
 end
```
## Horarios y resultados
```mermaid
sequenceDiagram
 actor O as Organizador
 participant S as Aplicación
 participant M as Motor
 participant DB as PostgreSQL
 actor V as Visitante
 O->>S: Generar cronograma
 S->>M: Snapshot de restricciones
 M-->>S: Propuesta + conflictos
 O->>S: Completar manualmente y publicar
 S->>M: Validar todas las restricciones
 S->>DB: Publicar versión si válida y vigente
 O->>S: Registrar set / finalizar
 S->>DB: Guardar revisión y recalcular cuadro transaccional
 V->>S: Consultar resultado publicado
 S-->>V: DTO público sin información privada
```

## Aplicación a v1.1
Los diagramas mantienen semántica funcional. Interacciones de usuario pasan por React y API DRF; estados oficiales solo se modifican mediante comandos autorizados del backend.

En F3 PROVISIONAL conserva el caso abierto. APPROVED y REJECTED son resoluciones históricas. Una apelación genera ADMIN_REVIEW y puede abrir otro caso. El vencimiento de invitación cancela una pareja sin reserva; el del plazo de una reserva ocupada espera baja expresa. La reconfirmación conserva la publicación anterior hasta recibir las dos aceptaciones. Una propuesta alternativa crea una inscripción vinculada.
