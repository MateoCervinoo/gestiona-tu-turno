# Fase 2.5 · Fundaciones UI/UX

La cabecera autenticada ofrece selectores nativos etiquetados para rol y organización. El menú lateral se distribuye en filas en pantallas pequeñas. Mi panel muestra el rol, la institución seleccionada cuando corresponde y las acciones implementadas.

| Contexto | Acciones del panel |
| --- | --- |
| Administrador | Administración, catálogos, sedes y gestión de torneos |
| Organizador | Ficha de la organización activa y gestión de sus torneos |
| Fiscal | Consulta de organizaciones asignadas |
| Jugador | Perfil propio |

El cambio envía PATCH a la sesión con CSRF. La respuesta identifica el contexto autorizado por Django. La navegación vuelve a Mi panel, descarta el estado en memoria y avisa a las demás pestañas. Las respuestas privadas usan no-store. Una selección revocada requiere elegir otro contexto válido.

El acceso rápido aparece en Mi cuenta con frontend de desarrollo y datos locales habilitados. Solo ofrece alias ficticios generados. Los pasos de configuración están en README.md. Cada fase posterior ampliará esos datos con escenarios correspondientes a sus funcionalidades implementadas.

### Fase 3

El jugador accede a Inscripciones desde el panel y a Inscribirse desde una competencia abierta. La tarjeta de inscripción muestra las condiciones aceptadas y las acciones personales. Disponibilidad agrupa bloques y sedes por integrante. El organizador usa Inscripciones en el contexto de su organización. El fiscal usa Fiscalización y el administrador Revisión de inscripciones. Los estados y errores se anuncian en el formulario. La ficha deportiva privada se consulta a través de un recurso separado y autorizado por el servidor.

### Fase 4

Pagos aparece en los paneles de jugador, organizador y administrador. Las instrucciones bancarias se muestran durante la reserva habilitada. El historial de la pareja distingue importe presentado, validado neto, saldo, devolución y excedente. El organizador puede filtrar por torneo, competencia y estado, ordenar la revisión por fecha de vencimiento y abrir el borrador manual de WhatsApp. La descarga de comprobantes pasa por autorización de recurso.

### Fase 5
Preparación competitiva se abre desde el contexto organizador. Elegir torneo y competencia antes de generar estructuras o registrar actas. Cada resolución excepcional conserva su etiqueta en la vista de resultados. Mis competencias y el perfil deportivo consultan los participantes efectivos. Los resultados públicos se actualizan cada ocho segundos mientras la vista está activa y conservan la última lectura ante un error.

### Fase 6
Programación muestra las canchas en columnas y los inicios en filas, en la zona horaria del torneo. Las celdas identifican competencia, ronda y bloqueo mediante texto. Los formularios permiten editar desde teclado o móvil. El historial abre asignaciones previas. El calendario público y el personal filtran fecha, sede y competencia y enlazan al mapa de la sede.

### Fase 7 · navegación contextual

La ruta activa del menú lateral usa aria-current, un borde y mayor peso tipográfico. El foco de teclado tiene contorno visible. Los paneles admiten hasta 96 rem de ancho en escritorio y los formularios conservan un ancho de lectura independiente. La cabecera y la portada comparten brandName en frontend/src/app/brand.ts y aceptan VITE_BRAND.
