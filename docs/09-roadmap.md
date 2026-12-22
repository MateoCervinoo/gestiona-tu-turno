# Roadmap y backlog

> Versión 1.1 · 21/12/2026

Fechas orientativas no estimación de esfuerzo: un desarrollador, horas semanales desconocidas. Priorizar vertical slices; evitar implementar todo en paralelo.
| Fase | Ventana tentativa | Alcance / gate |
|---|---|---|
|0|enero 2027|Repo, ADR, Docker local, CI, docs, settings, tests smoke. Arranque Codex.|
|1|enero|Identidad, roles, membresías, permisos. Gate TC01–03.|
|2|enero/febrero|Catálogos, clubes, canchas, configuración y publicación. Gate TC04–05.|
|3|febrero|Invitaciones, disponibilidad, preinscripción, fiscal, cupos. Gate TC06–10,29–30; resolver P01–03.|
|4|febrero/marzo|Transferencias, comprobantes, vencimientos, devoluciones. Gate TC11–12,22,26.|
|5|marzo|Grupos, cuadro, scoring, resultados e historial. Resolver P04–05; gate TC13–16,19–21.|
|6|marzo/abril|Horarios y reprogramación. Resolver P06; gate TC17–18,29–30.|
|7|abril|Piloto controlado, privacidad, recovery, carga, soporte; TC23–28.|
|8|mayo–agosto 2027|Tarifa por torneo inicialmente facturada fuera de plataforma, medir uso y evaluar variable.|
|9|septiembre–diciembre 2027|Evaluar Mercado Pago, WhatsApp API, ranking y reputación con reglas definidas.|
|10|2028|Temporadas y Máster, criterios de clasificación, financiamiento y formato pendientes.|

Backlog por prioridad: P0 identidad y permisos, publicar torneo, consentimiento, revisión, reserva y pago, cuadro/horarios válidos, marcador, auditoría, recovery. P1 mejoras de panel, estadísticas operativas, filtros adicionales, refinamiento del algoritmo. P2 ranking, monetización integrada, reputación, automatizaciones futuras. Cada historia se descompone por requisito RF y prueba TC; no cerrar si hay política bloqueante sin decisión.
## Modelo comercial
Servicio gratuito durante piloto como propuesta coherente con roadmap. Ingreso futuro independiente de transferencias deportivas. Alternativas: tarifa fija F; variable n*p; híbrido F+n*p; escalones por volumen. Unidad n pendiente (personas únicas confirmadas, participaciones confirmadas o parejas), definir fecha corte y cancelaciones. Ejemplo ficticio, no tarifa recomendada: 40 participaciones x ARS 500 = ARS 20.000. No implementar billing inicial; sí conservar eventos y conteos auditables para medir costo/valor. No almacenar tarjetas ni custodiar fondos.
## Nombre e identidad
Opciones creativas no verificadas: SetNexo, PistaSet, CuadroPádel, PuntoLlave, NexoPista, PádelID. Preferencia conceptual SetNexo (ampliable a otros deportes) o CuadroPádel (explícito). No asumir dominio, marca INPI ni redes disponibles; validar antes de elegir. Usar variable de marca y nombre técnico provisional padelid sin hardcodear textos dispersos.

## Ajuste técnico v1.1
Fase 0 prepara ambos proyectos y CI; cada fase posterior entrega API y UI React juntas. Fase 6 evalúa OR-Tools con datos sintéticos. No cambia el horizonte comercial ni las fechas tentativas; revisar esfuerzo real de mantener dos toolchains.
