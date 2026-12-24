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
