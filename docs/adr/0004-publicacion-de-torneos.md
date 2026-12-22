# ADR-0004 · Publicación y alcance institucional

El torneo usa el identificador del TournamentScope de Fase 1. El organizador necesita el rol activo y membresía vigente en la organización propietaria. La intervención excepcional del administrador exige motivo y se registra junto con actor, operación, versión e instante.

El borrador guarda referencias de catálogo. Publicar copia los datos públicos efectivos, incluidas las reglas versionadas, divisiones, categorías, clubes, fechas y precios en centavos ARS. La revisión anterior sigue disponible en la base. Las ventanas efectivamente publicadas se mantienen separadas de las que está editando el organizador. La publicación bloquea el torneo y las canchas en orden de ID, verifica la versión esperada y acepta una clave idempotente por torneo. La fecha de cierre efectiva se consulta en la última revisión publicada. La aceptación individual de una revisión requiere inscripciones y corresponde a Fase 3.

Los horarios semanales y excepcionales se ingresan en hora local del club. Una excepción de fecha reemplaza los intervalos habituales de ese día; una fecha sin horas representa cierre. Cada intervalo de apertura pertenece a un día local. El torneo conserva días no necesariamente consecutivos y convierte los instantes de cancha a su zona para mostrarlos.

Por decisión del usuario, el bloqueo RN03 empieza con la primera ventana publicada. El cierre de inscripción conserva su propio ciclo, independiente de ese instante. Un cero explícito permite publicar una competencia gratuita; un override nulo hereda el precio base.
