# ADR-0002 — integridad e histórico

> Versión 1.1 · 21/12/2026

Estado: PROPUESTO como mecanismo técnico que satisface requisitos confirmados. PostgreSQL como fuente de verdad; transacciones y locks por competencia para cupos/pagos; snapshots de precio, formato y participantes; outbox transaccional; auditoría; no event sourcing completo ni microservicios. Alternativa descartada provisionalmente: guardar estado único y listas JSON de historial, que dificulta integridad y reconstrucción. Consecuencia: mayor cuidado en migraciones y concurrencia, menor riesgo de sobrecupos y atribución errónea.

## Aplicación a v1.1
Vigente en v1.1: servicios Django y PostgreSQL ejecutan las garantías; React no sustituye transacciones ni validación.
