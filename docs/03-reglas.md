# Reglas e invariantes

> Versión 1.1 · 21/12/2026

- RN01 Identidades únicas por email normalizado; invitaciones de un solo uso, token opaco almacenado como hash; no crear credenciales a nombre de tercero. La fusión preserva identidades históricas y requiere resolver duplicados/conflictos antes de aplicar.
- RN02 Solo administrador concede/revoca privilegios o membresías; una identidad puede acumular roles. Revocación efectiva en siguientes peticiones. Organización independiente de su correo de login.
- RN03 Catálogos versionados/inactivables; publicar competencia congela reglas aplicables. Cambiar reglas relevantes antes de iniciar genera nueva versión y reconfirmación; después de iniciar se bloquea configuración, no operaciones de reprogramación autorizadas.
- RN04 Dos integrantes distintos y confirmados. Un jugador no ocupa dos inscripciones activas en la misma competencia. En otras competencias del mismo torneo requiere autorización expresa y disponibilidad compatible. No confirmar a un tercero unilateralmente.
- RN05 Género incompatible bloquea sin excepción; edad de competencia a fecha de inicio, excepción autorizada por organizador con motivo. Edad mínima de cuenta 18 no se exceptúa. Categoría declarada/validada independientes; diferencia no rechaza automáticamente. Organizador participante requiere fiscal independiente aunque categoría sea adecuada.
- RN06 Fiscalización de inscripción no actualiza por sí misma categoría global. Decisión global separada con evidencia/motivo. Rechazo permite propuesta de competencia nueva, requiere consentimiento de ambos y revisión de cupo y precio; no mover inscripción silenciosamente.
- RN07 Reserva + confirmadas <= cupo; bloquear fila competencia en transacción al reservar/promover; verificar expiración con hora de servidor. Cola por submitted_at y desempate estable por id entre elegibles. Una invitación sin confirmar no reserva. P03 define excepciones de vencimiento.
- RN08 Precio monetario pactado en centavos ARS, total = base individual * 2 o precio pareja; registrar versión y unidad. Pago validado independiente de comprobante enviado; suma de transferencias verificadas menos devoluciones aplicables determina saldo. Evitar duplicados por referencia verificable y revisión; hash de archivo solo señal, no prueba bancaria. Pago tardío/excedente a revisión, no concede cupo automáticamente.
- RN09 Confirmación exige consentimiento, elegibilidad, reserva vigente y saldo cubierto (o inscripción gratuita explícita si se autoriza; gratuidad pendiente). Cancelación libera cupo con auditoría; reembolsos son movimientos, no eliminación de pago. Vencimientos idempotentes y notificados.
- RN10 Cambio compañero gestionado por organizador, nueva confirmación/elegibilidad; durante competencia solo lesión bajo P05. Guardar versiones de integrantes y fotografía de participantes de cada partido. Nunca reatribuir historial retroactivo.
- RN11 Grupos todos contra todos; no duplicar cruce. Proponer grupos 3/4 equilibrados cuando exista partición; caso imposible requiere resolución P04. Sorteo con semilla guardada y versión, cabezas de serie editables antes de publicar. Llave con dependencias de ganadores/clasificados y byes sin partido ficticio.
- RN12 Orden de grupo por victorias, enfrentamiento directo solo si exactamente dos empatados inicialmente en victorias y existe resultado válido, luego diferencia sets, games, resolución manual documentada. Propuesta de no reaplicar directo tras reducir empate múltiple; validar P04. No publicar clasificados con empate sin resolver. Tratamiento WO pendiente.
- RN13 Puntuación validada contra snapshot de formato por fase. No permitir set extra luego de victoria, empate final ni resultados incompatibles. Sets parciales no cuentan como partido ganado hasta finalizar. Correcciones recalculan descendientes no disputados; si alguno empezó o terminó, bloquear operación normal y abrir resolución admin.
- RN14 No superposición de cancha ni jugador, respetar ventanas, imposibilidades, descanso y traslado configurados, dependencias. Preferencias son objetivo blando. Cronograma parcial no publicable como completo; edición manual pasa mismo validador. Cruces con participantes desconocidos requieren análisis conservador o programación provisional explícita (P06).
- RN15 Suspensión conserva marcador original; organizador decide reanudar o reiniciar con motivo y revisión histórica, sin borrar auditoría. WO/abandono son hechos distintos de derrota ordinaria; efectos pendientes P04. Finalización del torneo exige competencias resueltas o canceladas explícitamente.
- RN16 Datos internos no salen por API pública ni logs; notas versionadas; auditoría de cambios críticos registra actor, recurso, instante, motivo, versión anterior/nueva minimizada. Notificaciones outbox persistidas con transacción, reintentos y deduplicación.

## Aplicación a v1.1
Las invariantes se ejecutan en servicios Django y restricciones PostgreSQL cuando corresponde; validaciones React solo mejoran UX.

### Precisiones confirmadas para Fase 3

RN05–07. La derivación ordinaria depende de la duda deportiva del organizador. Su propia inscripción exige fiscal independiente. La decisión provisional espera resolución; el caso terminado se consulta y un reclamo abre otro caso. Los cambios de competencia requieren dos aceptaciones en 24 horas, personales o registradas individualmente por el organizador si las recibió por WhatsApp. La reserva ocupa lugar hasta la baja confirmada por el organizador. El jugador ajusta disponibilidad hasta la recepción del comprobante. A partir de ese corte solicita el cambio y lo gestiona el organizador.

### Precisiones confirmadas en Fase 5
- Cada organizador fija el mínimo y selecciona cabezas de serie y destinatarios de pases libres. La publicación congela los formatos de grupos y eliminación. Los cruces se sortean y pueden editarse antes de publicarlos.
- RN12 aplica el directo en un empate inicial de dos, incluida la victoria por WO. Para empate inicial múltiple se continúa con diferencias de sets y games. El orden manual exige un fundamento y se vincula a las versiones de los partidos.
- RN13 admite sets ordinarios a seis, desde 5–5 a siete y en 6–6 tie-break a siete por dos. Gana dos sets. El tercero puede ser ordinario o super tie-break a diez por dos. Sus puntos se computan como games.
- RN15 adjudica la victoria a la rival en caso de retiro por lesión. Se contabilizan sets completos y games efectivamente jugados. En WO el organizador acredita dos sets sin games o dos 6–0 y registra el motivo.
- RN10 conserva integrantes efectivos. Cada reemplazo requiere consentimiento del sustituto y del compañero, aprobación de organización y fiscal cuando corresponda. Puede ingresar alguien eliminado. La intervención extraordinaria sobre dependencias disputadas se rige por F5-D01.

RN14 · En una misma fecha local un jugador permanece en una sola sede. La restricción alcanza a los participantes posibles de los cruces y a las demás competencias del jugador.
En fechas distintas, el cambio de sede requiere descanso más traslado. Si falta el tiempo de traslado aplicable, el validador informa el dato faltante.
