# Pruebas integrales · seguimiento

La suite de dominio PostgreSQL pasó 110 casos y el primer Playwright de regresión pasó cinco con siete omitidos. Un wizard con DTO simulado comprueba la UI, pero deja abierta la publicación contra la API real.

|Escenario|Preparación y verificación manual|Cobertura de partida y brecha|
|---|---|---|
|A Convencional|Preparar 16 parejas, cuatro canchas y pagos completos; seguir una pareja desde grupos hasta historial tras final.|Pruebas separadas de motor, pagos y programación. Falta acreditar la secuencia conjunta.|
|B Multicompetencia|Configurar tres divisiones y dos sedes; autorizar participaciones múltiples y revisar colisiones entre competencias.|Elegibilidad y agenda tienen pruebas independientes. Falta torneo conjunto.|
|C Fiscalización|Invitar cuenta nueva, vencer otra invitación, registrar excepción de edad y comparar caso propio con fiscal independiente.|test_registrations cubre expiración, conflicto y observaciones. Falta recorrido UI completo.|
|D Pagos|Alternar pendiente, rechazo, nueva presentación y parcial; verificar cola, baja, devolución y saldo final.|Fixtures de doce estados y prueba de aprobación concurrente. Falta verificar un expediente de extremo a extremo.|
|E Excepciones deportivas|Cargar empate múltiple, WO y abandono; sustituir con consentimientos, corregir antes y después de iniciar el descendiente.|Pruebas de motor, posiciones y sustituciones; la intervención extraordinaria pendiente conserva abierto el expediente.|
|F Programación|Bloquear una cancha y publicar el cronograma; simular demora y lluvia, editar sede, validar y cotejar versiones.|Pruebas de programación y publicación. Falta acreditar la secuencia completa con notificaciones.|
|G Aislamiento|Dos sesiones de organizaciones distintas, jugador compartido, fiscal asignado y cuenta multirrol. Comprobar vistas, mutaciones y recibos.|Pruebas de roles, inscripciones y pagos. Falta acreditar todos los recursos en la misma topología.|

Para cada verificación registrar torneo, rol, estado inicial, operación, resultado y versión final. Utilizar exclusivamente datos sintéticos. Conservar instantáneas separadas para escenarios que consumen cupos, cambian resultados o alteran la cola.
