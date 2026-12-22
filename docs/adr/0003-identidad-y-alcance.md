# ADR-0003 · Identidad y permisos de Fase 1

La autoridad de concesión es el administrador global según RN02. La cuenta de jugador nace de la activación y puede acumular roles. La consulta institucional requiere rol y vínculo activos. La revocación cierra la fila histórica y queda efectiva en la siguiente petición. El comando local de inicialización solo autoriza al primer administrador verificado.

La asignación fiscal referencia exactamente una organización o una identidad de torneo mediante FK. La identidad de torneo pertenece a una organización y permite probar su aislamiento en Fase 1. RF05–08 deberá vincular el futuro recurso de torneo a esa identidad antes de admitir asignaciones desde producto.

La corrección de género o nacimiento persiste actor, instante, motivo y campos modificados en la misma transacción que el cambio. La cuenta del actor y el jugador se conservan por FK protegida. Los catálogos de identidad se inicializan con los valores aprobados y la eliminación desde el panel es lógica para preservar referencias. La edición por el jugador de estos dos campos sigue reservada para evaluación en otra versión.
