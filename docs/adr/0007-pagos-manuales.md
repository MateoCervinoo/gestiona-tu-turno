# ADR-0007 · Integridad de pagos y privacidad de archivos

Implementación local de RF14–15 y RN07–09. Cada inscripción conserva la publicación económica de origen mediante FK protegida. La aceptación de otra publicación deportiva conserva esa obligación. La migración recupera la publicación vigente al alta para inscripciones anteriores. Las alternativas tienen obligación propia.

Los importes ingresan como decimales de dos posiciones en ARS. El total pactado proviene del precio en centavos de la publicación y su unidad. La suma aprobada menos devoluciones determina el neto validado. Los centavos y saldos viajan con precisión exacta. Cada referencia normalizada admite una sola aprobación por organización. Una clave de solicitud identifica la presentación y otra identifica cada devolución.

Las operaciones bloquean primero el torneo y después la inscripción, en el mismo orden que fiscalización y cupos. La unicidad condicional en PostgreSQL protege también las aprobaciones en torneos distintos de la organización. El excedente requiere revisión motivada. La confirmación excepcional exige reserva vigente y elegibilidad. La política de cancelación es texto acordado por la organización y su aplicación queda a cargo de la persona que autoriza la baja y registra la devolución.

Los bytes del comprobante se persisten en la misma transacción que el intento de transferencia, con límite de 5 MiB. El endpoint sirve una descarga privada con sesión, alcance de recurso y caché deshabilitada. P07 requiere definir retención y acceso histórico antes del piloto. Mientras esté pendiente la visibilidad entre compañeros, cada jugador descarga sus propios comprobantes y ambos consultan el historial y los saldos de la pareja.

P03 mantiene el lugar ocupado hasta la baja expresa. La fecha de presentación y la de revisión son independientes. El vencimiento genera un aviso idempotente. Un pago tardío puede registrarse para conciliación después de la baja de una reserva vencida.

Cada aviso económico reutiliza el evento privado del integrante y registra el mensaje de correo en la misma transacción. La entrega empieza tras el commit. Los fallos SMTP dejan el mensaje disponible para reintento con bloqueo por envío. La garantía de deduplicación corresponde al evento local. Si el proceso cae entre la aceptación del servidor SMTP y la persistencia de la marca de entrega, el proveedor podría recibir el mismo correo otra vez.
