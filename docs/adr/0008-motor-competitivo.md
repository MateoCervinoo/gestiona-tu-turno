# ADR 0008 · Motor competitivo

El monolito conserva las reglas de grupo, posiciones, puntuación y llave en servicios Python sin dependencia de React. Las inscripciones confirmadas se vuelven a comprobar al publicar. Los slots de eliminación tienen un origen explícito y los byes se traducen en avance sin partido jugado. La identidad de la inscripción se conserva durante la competencia.

Django serializa los comandos bajo lock de competencia en PostgreSQL. Las revisiones de sorteo y marcador conservan actor, versión y clave idempotente. La publicación crea partidos en la misma transacción. Un resultado anterior permanece en su revisión. Cada partido iniciado conserva una fila por participante efectivo. El historial se deriva de esas filas y las revisiones. Las decisiones de sustitución se registran separadas de las obligaciones de la inscripción.

React consume DTO por sesión y CSRF. Las consultas públicas exponen el resultado vigente y omiten motivos privados, notas y comprobantes. La vista de resultados consulta cada ocho segundos mientras está visible. Las decisiones deportivas y la excepción administrativa pendiente constan en docs/00-decisiones.md.
