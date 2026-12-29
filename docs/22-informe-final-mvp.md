# Informe de validación del MVP · corte provisional

**NO-GO.** El bloque conductor es 7.1. RF21 tiene una brecha respecto a D54 y TC23 sobre fusión de duplicados. El cierre de privacidad P07, la capacidad de producción P08 y la intervención extraordinaria sobre descendientes disputados requieren decisiones o verificación adicional.

|Bloque|Evidencia disponible|Pendiente para aceptar|
|---|---|---|
|7.1|Matriz inicial de RF01–21 en docs/12, 110 pruebas de línea base y 111 tras optimizar el explorador.|Completar la aceptación por requisito y resolver fusión con conflictos.|
|7.2|Marca compartida, enlace activo, foco visible, escritorio ampliado. Seis pruebas responsive de acceso y capturas en docs/devlog/fase-7.|Revisar todas las pantallas y los indicadores reales por rol.|
|7.3|Consulta única para explorar torneos, control de artefacto Vite y ajustes TLS/SMTP. Medición a 500 perfiles en docs/13.|Carga mixta con solver y escrituras, memoria, auditoría de dependencias y controles de privacidad por recurso.|
|7.4|Seed completo y pruebas de pagos, agenda, resultados, inscripciones y multirrol. En el lote único previo hubo ocho aprobadas y cuatro fallidas. Por separado pasaron inscripción (1), pagos (2), competencia (2), agenda (1) y contexto (1).|Los escenarios A–G y los dieciséis recorridos exigidos todavía tienen pasos sin evidencia integral. Ver docs/14.|
|7.5|Build de producción, entrada Gunicorn, timer de mantenimiento, configuración TLS a PostgreSQL, restauración de 500 perfiles con ocho comprobantes y manuales por rol.|Verificar topología HTTPS, correo real, supervisión y RPO. CI remota pendiente.|

**Operación.** README contiene setup local y ensayos con volúmenes efímeros. Los manuales docs/17–20 identifican cuentas y acciones. docs/15 distingue tarifas y consumo variable; docs/16 registra el ensayo de restauración. docs/21 contiene el inventario de privacidad. La fase añade Gunicorn 27.0.1 y actualiza Django de 5.2.9 a 5.2.20. No se crearon migraciones. Para una base nueva ejecutar python manage.py migrate con los settings del ambiente. Las variables nuevas están en .env.example.

El jugador solicita cambios de datos por WhatsApp al organizador del torneo. El organizador deriva la solicitud a Administración, que gestiona la corrección y el cierre. La posible autogestión de algunos cambios por el jugador queda para una etapa futura. El plazo de conservación de los comprobantes sigue pendiente de evaluación.

## Inventario local acumulado

- `.env.example`
- `.github/workflows/ci.yml`
- `CHANGELOG.md`
- `HANDOFF.md`
- `PROGRESS.md`
- `README.md`
- `TASKS.md`
- `backend/Dockerfile`
- `backend/apps/tournaments/views.py`
- `backend/config/settings/prod.py`
- `backend/config/wsgi.py`
- `backend/requirements.lock`
- `backend/tests/test_tournaments.py`
- `docs/00-decisiones.md`
- `docs/11-ui-ux-design-system.md`
- `docs/12-auditoria-funcional.md`
- `docs/13-seguridad-y-rendimiento.md`
- `docs/14-pruebas-integrales.md`
- `docs/15-despliegue-y-costos.md`
- `docs/16-backups-y-recuperacion.md`
- `docs/17-manual-administrador.md`
- `docs/18-manual-organizador.md`
- `docs/19-manual-fiscal.md`
- `docs/20-manual-jugador.md`
- `docs/21-checklist-lanzamiento.md`
- `docs/22-informe-final-mvp.md`
- `docs/KNOWN-ISSUES.md`
- `docs/devlog/2026-12-29-fase-7.md`
- `docs/devlog/fase-7/acceso-1920.png`
- `docs/devlog/fase-7/acceso-390.png`
- `docs/devlog/fase-7/organizador.png`
- `docs/devlog/fase-7/personal-movil.png`
- `docs/devlog/fase-7/programacion.png`
- `docs/devlog/fase-7/resultados-movil.png`
- `frontend/e2e/responsive.spec.ts`
- `frontend/scripts/check-production-build.mjs`
- `frontend/src/app/ContextShell.tsx`
- `frontend/src/app/Home.tsx`
- `frontend/src/app/brand.ts`
- `frontend/src/style.css`
- `infrastructure/compose.rehearsal.yaml`
- `infrastructure/measure_reads.py`
- `infrastructure/rehearsal.sh`
- `infrastructure/restore_rehearsal.sh`
- `infrastructure/systemd/padelid-maintenance.service`
- `infrastructure/systemd/padelid-maintenance.timer`

## Selección manual para versionar este corte

Revisar el contenido de las capturas y del diff antes de ejecutar.

```sh
git add -- .env.example \
  .github/workflows/ci.yml \
  CHANGELOG.md \
  HANDOFF.md \
  PROGRESS.md \
  README.md \
  TASKS.md \
  backend/Dockerfile \
  backend/apps/tournaments/views.py \
  backend/config/settings/prod.py \
  backend/config/wsgi.py \
  backend/requirements.lock \
  backend/tests/test_tournaments.py \
  docs/00-decisiones.md \
  docs/11-ui-ux-design-system.md \
  docs/12-auditoria-funcional.md \
  docs/13-seguridad-y-rendimiento.md \
  docs/14-pruebas-integrales.md \
  docs/15-despliegue-y-costos.md \
  docs/16-backups-y-recuperacion.md \
  docs/17-manual-administrador.md \
  docs/18-manual-organizador.md \
  docs/19-manual-fiscal.md \
  docs/20-manual-jugador.md \
  docs/21-checklist-lanzamiento.md \
  docs/22-informe-final-mvp.md \
  docs/KNOWN-ISSUES.md \
  docs/devlog/2026-12-29-fase-7.md \
  docs/devlog/fase-7/acceso-1920.png \
  docs/devlog/fase-7/acceso-390.png \
  docs/devlog/fase-7/organizador.png \
  docs/devlog/fase-7/personal-movil.png \
  docs/devlog/fase-7/programacion.png \
  docs/devlog/fase-7/resultados-movil.png \
  frontend/e2e/responsive.spec.ts \
  frontend/scripts/check-production-build.mjs \
  frontend/src/app/ContextShell.tsx \
  frontend/src/app/Home.tsx \
  frontend/src/app/brand.ts \
  frontend/src/style.css \
  infrastructure/compose.rehearsal.yaml \
  infrastructure/measure_reads.py \
  infrastructure/rehearsal.sh \
  infrastructure/restore_rehearsal.sh \
  infrastructure/systemd/padelid-maintenance.service \
  infrastructure/systemd/padelid-maintenance.timer
git diff --cached --stat
git commit -m "Fase 7: registrar validación parcial y preparar operación local"
git push origin feat/fase-7
```
