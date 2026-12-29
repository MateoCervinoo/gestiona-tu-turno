# Contratos REST y UX v1.1
Rutas relativas al prefijo `/api/v1` (salvo health y admin Django interno); JSON, multipart solo archivos. GET sin mutación; POST para comandos. Sesión Django y CSRF para mutaciones. Acciones concurrentes incluyen expected_version; claves idempotentes para pagos, reservas y publicación. Error estructurado {code, message, field_errors, correlation_id}; 400 inválido, 403 prohibido (DRF SessionAuthentication puede devolver 403 también sin sesión), 404 recurso no visible, 409 conflicto/versión/cupo. No revelar recursos ajenos. Contrato de errores y códigos se fija y prueba antes de consumirlo. OpenAPI generado y versionado; cliente TypeScript tipado, preferentemente generado desde esquema, sin copiar modelos ORM. Rutas orientativas, no API implementada.

| Ruta / acción | Entrada principal | Actor y resultado |
|---|---|---|
|POST /accounts/register|email, nombres, tel, género, fecha nacimiento|visitante; activación pendiente|
|POST /accounts/activate|token, password|destinatario; usuario activo|
|POST /admin/users/{id}/roles|role, motivo|admin; asignación auditada|
|GET /tournaments|filtros sede, fecha, categoría, división|público; paginado|
|POST /org/tournaments|datos básicos|organizador autorizado; borrador|
|POST /org/tournaments/{id}/configure|divisiones, categorías, cupos, ventanas, precios, versión|dueño; competencias en borrador|
|POST /org/tournaments/{id}/publish|version|dueño; publicación validada|
|POST /competitions/{id}/registrations|compañero o contacto, consentimiento, preferencias|jugador/organizador asistido; borrador|
|POST /invitations/{token}/accept|identidad autenticada, confirmación|destinatario; consentimiento propio|
|POST /registrations/{id}/availability|intervalos, sedes, tipo, versión|integrante antes de corte; organizador gestiona cambios después (P02)|
|POST /registrations/{id}/review|acción, motivo, versión|organizador; aprobación o derivación|
|POST /reviews/{id}/resolve|resultado, motivo, versión|fiscal asignado independiente|
|POST /registrations/{id}/payments|monto, referencia, archivo|integrante o asistido; comprobante pendiente|
|POST /payments/{id}/verify|decisión, referencia, motivo, version|organizador; saldo y estado actualizado|
|POST /registrations/{id}/cancel|motivo|según estado y política; liberación y revisión económica|
|POST /competitions/{id}/draw|semilla, formato, versión|organizador; propuesta de grupos/llave|
|POST /tournaments/{id}/schedule/propose|versión y parámetros|organizador; propuesta + conflictos|
|POST /tournaments/{id}/schedule/publish|asignaciones, versión|organizador; validación completa|
|POST /matches/{id}/sets|ordinal, score, tipo, versión|organizador; set validado|
|POST /matches/{id}/finalize|version|organizador; resultado oficial|
|POST /matches/{id}/correct|marcador, motivo, versión|organizador o admin excepcional|
|GET /tournaments/{id}/results|versión opcional|público; marcador y clasificación sanitizados|
|GET /players/{id}|—|registrado; perfil deportivo sin notas privadas|
|GET /files/{id}|—|autorización específica, redirección firmada o 404|
## Navegación y diseño nuevo
No copiar el HTML previo como UI final; solo referencia conceptual. Marca provisional neutra, diseño mobile-first, alto contraste, formularios por pasos y feedback claro. Propuesta: paleta verde petróleo/arena con acento lima moderado; pendiente de identidad visual. Componentes reutilizables: tarjetas de torneo, estado de inscripción, tablero de cupos, grilla de canchas, cuadro, tabla de posiciones, diálogos confirmación y motivo, alertas accesibles.
- Público: inicio, explorador lista/calendario, detalle torneo, competencias, horarios y resultados, login/registro.
- Jugador: perfil y avisos de completar, invitaciones, mis inscripciones, disponibilidad y preferencia sede, comprobantes propios/saldo, próximos partidos, historial y solicitudes.
- Organizador: dashboard de torneos/cupos, wizard torneo general > sedes/ventanas > división/categorías > overrides > revisión/publicación; bandeja preinscripciones, fiscalización, cola, pagos, editor de grupos, calendario por cancha, conflictos, marcador por set, cierre.
- Fiscal: casos asignados, ficha deportiva privada contextual, evidencia/notas y resolución; sin edición de torneo.
- Admin: catálogos, usuarios/roles, organizaciones, asignaciones, clubes/canchas, reclamos, fusión, auditoría.
Cada pantalla tiene loading, vacío, error, sin permisos, conflicto concurrente, confirmación y éxito. Evitar mostrar detalles privados en resultados, logs o mensajes de correo. WhatsApp: link manual con texto prearmado y sin datos internos; no marcar como enviado por abrir enlace.

## Integración React
React Router separa rutas públicas y paneles autenticados; guards son UX, no autorización. Cliente central usa credenciales de mismo origen y header CSRF, normaliza errores y cancela peticiones obsoletas. TanStack Query mantiene caché por recurso y alcance; limpiar al cerrar sesión o cambiar organización/rol. No persistir caché privada en localStorage. Formularios accesibles, manejo de 409 con recarga y revisión explícita; no reintentar mutaciones financieras automáticamente sin idempotencia. La SPA no decide elegibilidad, saldo ni posiciones oficiales. OpenAPI excluye campos internos de esquemas públicos.

### Contrato implementado de Fase 6
La ruta privada de organización es `/api/v1/org/tournaments/{pk}/schedule`. GET devuelve recursos de edición, partidos, versión e historial. POST recibe un comando explícito con versión, reglas, franjas, bloqueos y asignaciones. La huella de entradas se comprueba al validar y publicar. La propuesta y el guardado admiten pendientes. La publicación requiere que todos los partidos tengan horario y que existan los cruces eliminatorios. La sesión del organizador debe pertenecer a la organización del torneo. Una versión obsoleta responde 409. Ver los DTO en openapi.yaml.

El calendario personal en `/api/v1/players/me/schedule` consulta el contexto jugador. El explorador consulta `/api/v1/tournaments/{pk}/schedule` y solo recibe versiones oficiales. Para reservar cruces, el organizador envía posiciones de grupo y pases libres a `/api/v1/org/competitions/{pk}/group-slots`.

POST `/api/v1/org/tournaments/{pk}/schedule/extensions` registra una cancha, inicio, fin, motivo y UUID. La operación crea una franja oficial, verifica la apertura y reserva de la cancha, agrega la opción al final de la disponibilidad y avisa a participantes confirmados. Repetir el mismo comando conserva el registro. GET del cronograma privado con `?version=N` devuelve asignaciones de esa publicación, actor y motivo.
