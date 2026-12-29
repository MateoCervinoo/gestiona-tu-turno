# Auditoría funcional · revisión en curso

Base 1572e2e. La regresión PostgreSQL ejecutó 110 pruebas en 97,03 s. Las referencias siguientes identifican evidencia de dominio y trabajo de aceptación pendiente. El resultado global de pytest por sí solo no certifica cada flujo desde su interfaz.

|ID|Descripción del SRS|Estado provisional|Código en backend/apps|Prueba en backend/tests|Validación y acción pendiente|
|---|---|---|---|---|---|
|RF01|Alta y activación por email; recuperación de contraseña; mayores de 18|Parcialmente implementado¹|`accounts/links.py`|`test_account_links.py` · TC01|Completar alta y activación desde el correo en navegador.|
|RF02|Perfil jugador y recordatorios foto/categoría|Parcialmente implementado¹|`accounts/players.py`|`test_players.py` · TC21|Revisar recordatorios en celular.|
|RF03|Roles múltiples y membresías|Parcialmente implementado¹|`organizations/context.py`|`test_role_context.py` · TC02|Verificar invalidación al cambiar de pestaña.|
|RF04|Organizaciones con nombre, logo, descripción, contactos institucionales|Parcialmente implementado¹|`organizations/views.py`|`test_organizations.py` · TC03|Repetir con dos organizaciones simultáneas.|
|RF05|Admin administra categorías, divisiones, reglas de partido, clubes/canchas|Parcialmente implementado¹|`organizations/catalog.py`|`test_tournaments.py` · TC04|Comprobar desactivación con torneo publicado.|
|RF06|Club con nombre, mapa, horarios habituales, canchas identificadas|Parcialmente implementado¹|`tournaments/venues.py`|`test_venues.py` · TC17|Recorrer alta de sedes y asignación de canchas.|
|RF07|Wizard de torneo con fechas, divisiones, categorías, precio base, cupos, política de cancelación|Parcialmente implementado¹|`tournaments/views.py`|`test_tournaments.py` · TC05|El E2E positivo del wizard utiliza DTO simulados.|
|RF08|Publicación, búsqueda/calendario y cierre|Parcialmente implementado¹|`tournaments/views.py`|`test_tournaments.py` · TC05|Probar publicación desde el wizard contra API real.|
|RF09|Inscripción propia o asistida, invitación de compañero|Parcialmente implementado¹|`registrations/invitations.py`|`test_registrations.py` · TC06|Completar ambos consentimientos por UI.|
|RF10|Validaciones iniciales|Parcialmente implementado¹|`registrations/eligibility.py`|`test_registrations.py` · TC07|Reunir excepciones y multicompetencia en escenario C.|
|RF11|Disponibilidad independiente|Parcialmente implementado¹|`registrations/availability.py`|`test_registrations.py` · TC17|Validar preferencias de dos sedes en escenario B.|
|RF12|Revisión organizador y fiscal|Parcialmente implementado¹|`registrations/review.py`|`test_registrations.py` · TC08–09|Repetir solicitud y resolución en navegador.|
|RF13|Reservas, cola y cierre|Parcialmente implementado¹|`registrations/review.py`|`test_registrations.py` · TC10|Verificar vencimiento periódico y cola durante torneo.|
|RF14|Pago manual|Parcialmente implementado¹|`registrations/payments.py`|`test_registrations.py` · TC11–12|Probar ciclo completo de comprobante en escenario D.|
|RF15|Cambios y bajas|Parcialmente implementado¹|`tournaments/replacements.py`|`test_motor.py` · TC13|Verificar que dos historiales difieren tras la lesión.|
|RF16|Generación de grupos y cuadro|Parcialmente implementado¹|`tournaments/elimination.py`|`test_bracket.py` · TC14–15|Recorrer sorteo, edición y avance contra API real.|
|RF17|Programación|Parcialmente implementado¹|`tournaments/schedule_views.py`|`test_schedule_workflow.py` · TC17–18|Evaluar publicación y cambio de sede en F.|
|RF18|Resultados|Parcialmente implementado¹|`tournaments/match_results.py`|`test_motor.py` · TC16,19–20|Seguir un acta corregida hasta el cierre.|
|RF19|Historial y privacidad|Parcialmente implementado¹|`tournaments/result_views.py`|`test_motor.py` · TC21|Inspeccionar historial público y privado del mismo jugador.|
|RF20|Notificaciones|Parcialmente implementado¹|`registrations/payment_mail.py`|`test_registrations.py` · TC22|Verificar entrega de todos los eventos y reintento periódico.|
|RF21|Auditoría, reclamos, baja y fusión|Parcialmente implementado¹|`organizations/views.py`|`test_organizations.py` · TC23|Falta acreditar fusión con conflictos y gestión de solicitudes de privacidad.|

¹ Clasificación conservadora del alcance comprobado. Las acciones distinguen brechas de validación de funciones faltantes. RF21 tiene evidencia de administración y auditoría, pero la búsqueda de fusión y rectificación en los módulos de aplicación no identificó el flujo ni la prueba TC23. P07 sigue abierto.
