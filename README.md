# PádelID — especificación v1.1.1
21/12/2026. Nombre provisional. Especificación funcional y base técnica de Fase 0.

**Stack confirmado:** React + TypeScript + Vite + Python/Django REST Framework + PostgreSQL. Frontend y backend separados en un monorepo; backend monolítico modular. Desarrollo local y producción.

## Inicio
1. Copiar el contenido a la raíz del repositorio privado personal.
2. Leer `AGENTS.md`, `docs/00-decisiones.md` y `docs/06-arquitectura.md`.
3. Abrir Codex en el repositorio y ejecutar `PROMPT-CODEX.md` (Fase 0 exclusivamente). No es necesario volver a autorizar el stack.
4. Continuar con `PROMPTS-POR-FASE.md` solo al aprobar la fase anterior.

CONFIRMADO = requisito; PROPUESTA = recomendación revisable; PENDIENTE = no inventar. Prevalecen decisiones y aclaraciones del usuario. Los diagramas son conceptuales, no migraciones ejecutables. Ver `CHANGELOG.md` y `docs/10-estructura-repositorio.md`.

## Continuidad (revisión v1.1.1)
Consultar PROGRESS.md, TASKS.md, HANDOFF.md, docs/devlog/ y docs/KNOWN-ISSUES.md. En una sesión nueva utilizar RESUMIR-CODEX.md. No reemplazar registros ya actualizados por plantillas iniciales.

## Ejecutar la Fase 0 localmente

Desde la raíz, con Docker Compose y acceso al registro de imágenes, crear una configuración exclusiva de desarrollo la primera vez. El comando preserva un archivo existente.

```sh
(umask 077; set -C; sed -e "s/^DJANGO_SECRET_KEY=$/DJANGO_SECRET_KEY=$(openssl rand -hex 48)/" -e "s/^POSTGRES_PASSWORD=$/POSTGRES_PASSWORD=$(openssl rand -hex 32)/" .env.example > .env)
docker compose up --build --wait
docker compose ps
curl -i http://localhost:5173/api/v1/health/
```

Abrir http://localhost:5173 y pulsar **Volver a consultar**. Se espera «Servicio disponible» y HTTP 200 con `{"status":"ok"}`. Una ruta inexistente bajo /api/v1 devuelve 404 JSON. La API también escucha en localhost:8000. El backend aplica migraciones antes del arranque. El correo local queda en memoria del proceso Django. VITE_BRAND cambia el nombre visible.

```sh
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec backend python manage.py migrate --check
docker compose exec backend pytest
docker compose exec frontend npm test
docker compose exec frontend npm run build
docker compose down
```

El volumen pgdata persiste al detener los servicios. Solo para reiniciar deliberadamente los datos locales, ejecutar `docker compose down -v` y volver a levantar el proyecto.

Para desarrollo en host, levantar solo PostgreSQL con `docker compose up -d db`, exportar las variables locales con `set -a; . ./.env; set +a` y usar Python 3.13.11 en un entorno virtual. Desde backend ejecutar `pip install -r requirements.lock`, `python manage.py migrate` y `python manage.py runserver`. En otra terminal, desde frontend con Node 26.15.0, ejecutar `npm ci` y `npm run dev`. Para el smoke de navegador con los servicios levantados usar `npx playwright install chromium` y `npm run e2e`.

Las versiones de Django, DRF y herramientas Python están fijadas para Linux en requirements.lock. npm resuelve las dependencias con package-lock.json. Compose usa PostgreSQL 17.7. El contrato HTTP está en docs/openapi.yaml. Para producción se propone HTTPS de mismo origen, servir dist como estáticos y enrutar /api y /health al servidor Django antes del fallback SPA. La sesión viaja en cookie HttpOnly. Las futuras mutaciones autenticadas deberán enviar el token CSRF en X-CSRFToken. Esta fase expone únicamente lectura pública de salud.

## Fase 1 · identidad y organizaciones

Con la configuración local del apartado anterior, ejecutar `docker compose up --build --wait`. Django aplica las migraciones de accounts y organizations. La migración de datos normaliza los correos existentes y se detiene ante duplicados equivalentes para permitir revisión. Las cuentas anteriores deben verificar el correo. Se cargan únicamente los dos géneros y las ocho categorías confirmados. Las bajas del catálogo conservan las referencias del perfil.

### Validación manual local

1. Para probar el correo en navegador, configurar `LOCAL_FILE_MAIL=1` en el archivo privado `.env` y ejecutar `docker compose up -d --wait backend frontend`. Por defecto Django usa memoria. El modo alternativo guarda el correo dentro del contenedor local en `/tmp/padelid-mail`, con acceso restringido y sin SMTP. Abrir el mensaje local en una terminal privada, por ejemplo con `docker compose exec backend sh -c 'cat /tmp/padelid-mail/*.log'`. El mensaje contiene un enlace secreto. Al terminar, volver a `LOCAL_FILE_MAIL=0` y recrear el contenedor backend para descartar ese buzón.
2. Abrir `http://localhost:5173/registro`. Probar una fecha de menor de edad y luego registrarse con una cuenta de prueba adulta. Seguir el enlace del buzón y elegir contraseña. Reutilizarlo debe fallar. `ACCOUNT_SITE_ORIGIN` fija el origen de los enlaces y `ACCOUNT_LINK_TTL` su validez en segundos (3600 por defecto). La pantalla de recuperación permite renovar un enlace de activación vencido.
3. Ingresar desde `/cuenta/login`, abrir **Mi perfil**, establecer foto por URL y categoría, guardar y abrir el perfil deportivo. En una ventana privada, la URL de ese perfil requiere sesión. Recuperar la contraseña y comprobar que una sesión anterior pierde acceso.
4. Para autorizar al primer administrador, obtener el ID de su cuenta verificada en la shell local de Django. Ejecutar `docker compose exec backend python manage.py bootstrap_admin ID`, sustituyendo ID por ese número. El comando admite una sola inicialización y registra el actor. Las concesiones siguientes se hacen desde **Administración**.
5. Crear una organización con su propio contacto institucional. Buscar una segunda cuenta verificada por su correo, conceder rol organizador y membresía en esa organización. Ingresar como esa cuenta desde otro navegador y abrir **Organizaciones**. Revocar la membresía en el panel administrador y recargar la lista del organizador. La organización debe desaparecer de su alcance y seguir disponible para el administrador.
6. Desde **Administración**, corregir género o nacimiento con motivo y probar crear, renombrar y retirar un valor del selector. La corrección guarda el actor, instante y motivo. Las asignaciones fiscales admiten una organización o un alcance de torneo existente. El alta de torneos corresponde a Fase 2.

La sesión utiliza cookies HttpOnly y CSRF del mismo origen. Los formularios mantienen datos privados en memoria mientras están montados. El servidor indica qué organizaciones puede consultar cada cuenta en cada petición. El límite de intentos anónimos de cuenta usa la caché Django del proceso local. Para probarlo sin consumir el límite de la sesión manual, ejecutar el caso automatizado `test_recovery_rate_limit_and_expired_session`.

Para repetir la verificación, ejecutar los comandos de Compose del apartado anterior, más `docker compose exec backend ruff check .`, `docker compose exec backend python manage.py check`, `docker compose exec frontend npm run lint`, `docker compose exec frontend npm run typecheck` y, desde frontend en el host con Chromium instalado, `npm run e2e`.

## Validación local de la Fase 2

Desde la raíz, con el archivo de entorno local preparado según las instrucciones anteriores:

```sh
docker compose up --build --wait
docker compose exec -T backend python manage.py showmigrations accounts tournaments
docker compose exec -T backend python manage.py makemigrations --check --dry-run
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend pytest
cd frontend
npm run typecheck && npm run lint && npm test && npm run build && npm run e2e
```

1. En una sesión de administrador, abrir `/administracion` para las categorías y `/administracion/deporte` para crear las divisiones, el formato, las sedes y sus canchas. Agregar franjas semanales o excepciones por fecha y guardar el club. Los formatos se cargan con los parámetros decididos por el administrador.
2. Con rol organizador y membresía activa, abrir `/organizaciones/torneos`. Crear un borrador con días futuros y zona del torneo. Ingresar el precio en centavos ARS y elegir por persona o por pareja. Seleccionar una ventana de cancha dentro del horario del club. El wizard indica la zona del navegador para el ingreso y la del torneo para la revisión.
3. Agregar Libre de Tercera a Séptima y Femenino de Tercera a Quinta. Asignar cupos y un precio propio a una competencia. Guardar, modificar el precio base y verificar los ocho importes en la revisión. Publicar, abrir y cerrar desde el último paso. La administración excepcional pide motivo.
4. En otra ventana sin sesión, abrir `/torneos`. Buscar por fecha, sede, división o categoría, alternar lista/calendario y consultar el detalle. Un borrador debe quedar fuera del explorador. Una edición del borrador de un torneo ya publicado solo cambia el detalle público al publicar la nueva revisión.

El importe cero permite publicar una competencia gratuita. Una vez comenzada la primera ventana de cancha publicada, el backend bloquea ulteriores cambios de configuración y publicación.

El alta de clubes desde el panel usa automáticamente la zona `America/Argentina/Cordoba`. Al editar un club se conserva su zona. La API sigue aceptando una zona IANA explícita. Cuando falla una validación, el panel identifica el campo y, para horarios, franjas y competencias, la fila que requiere corrección.

## Fase 2.5 · Contexto y cuentas locales

Después de ingresar, abrí «Mi panel». En la barra superior elegí el rol y, para organizadores, la organización. La sesión conserva la selección y el próximo ingreso recupera la última preferencia válida. Si se revoca una selección, elegí otra entre las disponibles.

Para usar las cuentas ficticias en Compose, configurá en el archivo local `.env` las variables `ENABLE_DEV_TOOLS=true` y `DEV_ACCOUNT_PASSWORD` con una contraseña generada localmente (por ejemplo con `openssl rand -hex 32`). Conservá ese valor entre ejecuciones. El seed conserva las contraseñas de cuentas ya creadas.

```sh
docker compose up --build --wait
docker compose exec -T backend python manage.py seed_dev_data
```

Abrí http://localhost:5173/cuenta/login y elegí «Cuenta de prueba local». Desde «Mi cuenta» podés cambiar de usuario. Para probar el ingreso manual usá el alias seguido de `@dev.example.invalid` y la contraseña local. Los alias son `admin`, `organizador-1`, `organizador-2`, `fiscal-1`, `fiscal-2`, `jugador-1` a `jugador-4` y `multirrol`. Cada organizador y fiscal numerado pertenece a la organización correspondiente. Multirrol tiene perfil de jugador y membresía en ambas organizaciones.

Para ejecutar el recorrido integrado, con el seed preparado y Chromium de Playwright instalado, corré `E2E_DEV_ACCOUNTS=1 npm run e2e` desde `frontend/`. Para deshabilitar los accesos rápidos configurá `ENABLE_DEV_TOOLS=false` y recreá el backend. Los datos ficticios se conservan en la base local.

## Fase 3 · Validación local de inscripciones

Usá las versiones y la configuración de desarrollo de la Fase 2.5. El escenario opcional crea una copa ficticia abierta con dos competencias de un cupo cada una. Se conserva entre ejecuciones. En el entorno local con los alias habilitados:

```sh
docker compose up -d --build --wait
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend python manage.py seed_dev_data --registrations
```

1. **Inscripción propia.** En una sesión de jugador abrí Torneos, Copa de prueba de inscripciones, Inscribirse. Elegí un compañero registrado por nombre o ingresá su correo. Verificá que invitarte a vos mismo falle. Entrá con el segundo jugador en otro perfil del navegador y aceptá las condiciones en Inscripciones. La pareja pasa a preinscripción presentada. En un alta asistida usá el organizador de la primera organización e ingresá ambos integrantes. Cada uno debe aceptar personalmente.
2. **Invitado nuevo y vencimiento.** Invitá una dirección ficticia sin cuenta. Registrá y activá la identidad con ese correo mediante el buzón local documentado en Fase 1. Abrí el enlace o la bandeja y confirmá. Otro usuario no puede consumirlo. Para verificar vencimientos ya alcanzados, ejecutá dos veces `docker compose exec -T backend python manage.py expire_invitations`. La segunda ejecución debe contar cero nuevas bajas si no vencieron más invitaciones. El enlace de WhatsApp abre el envío manual.
3. **Disponibilidad.** Desde Inscripciones abrí Disponibilidad de tu integrante. Marcá un bloque imposible, otro como preferido si el torneo ofrece más de uno y una sede preferida. Guardá, recargá y verificá los valores. Probá también Solicitar cambio al organizador. Desde el organizador, revisá los bloques y aceptá o rechazá la solicitud. El compañero solo gestiona sus propios bloques. El corte por recepción de comprobante está cubierto por prueba de integración con el instante de bloqueo precargado.
4. **Elegibilidad.** Creá con el wizard una competencia mixta y otra con edad mínima superior a la edad de un integrante. Una pareja incompatible por género queda bloqueada. Una pareja compatible fuera del límite de edad requiere autorización motivada antes de aprobar. Para participar en dos competencias, el organizador revisa los bloques de ambas parejas y autoriza expresamente la participación adicional. Un bloque imposible para toda la oferta impide aprobarla. El armado del horario corresponde a la fase de programación.
5. **Fiscalización y privacidad.** Desde el organizador derivá una pareja. Usá fiscal-1 para abrir el caso de la primera organización y tomarlo. Probá pedir información, responder desde organización y dejar provisional. Registrá una observación y su corrección en Ficha deportiva privada. Cambiá la categoría validada en un acto separado y verificá que la declarada siga igual. El jugador no recibe esos registros. El fiscal de la segunda organización no accede al caso. Repetí con multirrol como jugador en su propio torneo y comprobá que el organizador necesita fiscal independiente.
6. **Resolución y apelación.** Aprobá o rechazá desde el fiscal. El caso terminado queda para consulta. Solicitá revisión sobre el caso resuelto y abrí Revisión de inscripciones como administrador. Ratificá con motivo o reabrí en un caso nuevo. Verificá que el historial conserve el dictamen anterior.
7. **Cambio de competencia.** Desde una pareja rechazada, elegí la otra competencia y proponé el cambio. Revisá el nuevo precio, condiciones y plazo de 24 horas. Un solo consentimiento no presenta la nueva pareja. Probá que cada jugador acepte desde su bandeja o que el organizador registre la aceptación individual recibida por WhatsApp. La propuesta queda vinculada a la inscripción original y vuelve al control deportivo y de cupo.
8. **Reserva y cola.** Aprobá dos parejas en una competencia de capacidad uno. La primera ocupa el lugar y la otra queda en espera. Confirmá la baja de la reservada desde organización. La cola promueve por fecha de presentación y desempate por ID entre elegibles. El vencimiento del plazo, el cierre del torneo y una revisión provisional por sí solos conservan el cupo ocupado.
9. **Republicación.** Con una pareja ya presentada, cambiá una condición en el wizard y publicá antes del inicio. Cada jugador ve la nueva oferta. Tras una aceptación se conserva la revisión pactada anterior. Tras ambas se registra la nueva. Una reserva existente permanece ocupada.

Para ejecutar los siete recorridos de Chromium contra un entorno ficticio aislado, prepará el seed anterior y ejecutá desde `frontend/` el siguiente comando, ajustando ambas URL al origen de prueba:

```sh
E2E_ORIGIN=http://localhost:5173 E2E_REGISTRATIONS_ORIGIN=http://localhost:5173 E2E_DEV_ACCOUNTS=1 npm run e2e -- --workers=1
```

El recorrido de inscripción utiliza jugador-1 y jugador-2 sobre la primera competencia del escenario. Usá una base de prueba sin otra inscripción activa de esos jugadores. La tarea de vencimientos debe invocarse periódicamente en el entorno que opere el sistema. Los correos y el acceso rápido local respetan la configuración de desarrollo existente.

## Fase 4 · Pagos manuales de inscripciones

Con la configuración de desarrollo del apartado de cuentas de prueba, ejecutar desde la raíz del repositorio:

```sh
docker compose up -d --build
docker compose exec backend python manage.py migrate --noinput
docker compose exec backend python manage.py seed_dev_data --registrations --payments
docker compose exec backend python manage.py expire_payment_reservations
```

El seed requiere settings locales, `ENABLE_DEV_TOOLS=true` y `DEV_ACCOUNT_PASSWORD` en el entorno local. La opción `--payments` crea doce torneos ficticios en dos organizaciones y trece inscripciones. Cada escenario tiene una publicación identificada por UUID estable. Repetir el comando conserva las revisiones, devoluciones y cambios que ya realizó el operador.

En **Pagos**, el organizador edita el titular y el alias o número de cuenta. Las transferencias se registran en ARS con dos decimales. Los comprobantes PDF, JPEG y PNG de hasta 5 MiB se guardan en PostgreSQL junto con la presentación y se descargan mediante una sesión autorizada. Los respaldos de esa base incluyen los archivos privados. El panel muestra el saldo neto validado después de devoluciones.

El comando de vencimientos se puede repetir. Envía un aviso por integrante y conserva la reserva hasta la baja expresa. El organizador revisa la política pactada y los movimientos antes de confirmar una baja desde **Inscripciones** y registrar una devolución desde **Pagos**. La programación periódica del comando corresponde al operador. Los botones de WhatsApp abren un borrador que requiere envío manual.

Para el recorrido Chromium de pagos usar una base local exclusiva con el seed anterior y definir `E2E_PAYMENTS_ORIGIN` con el origen del frontend. El recorrido de inscripciones también utiliza `E2E_REGISTRATIONS_ORIGIN`. El origen general se define con `E2E_ORIGIN`. Usar `E2E_DEV_ACCOUNTS=1` para el escenario de contexto.

Los eventos económicos conservan un envío pendiente si el correo falla. Para reintentar en desarrollo:

```sh
docker compose exec backend python manage.py deliver_payment_notices
```

## Fase 5 · Validación del motor competitivo

En una base local de desarrollo, con las cuentas ficticias habilitadas según Fase 2.5, ejecutar desde la raíz:

```sh
docker compose up -d --build --wait
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend python manage.py seed_dev_data --registrations --payments --competitions
```

La **Copa de grupos y llaves de prueba** queda preparada para realizar sorteos con 11 y 6 parejas. La **Copa de resultados de prueba** permite consultar resultados parciales, abandono por lesión, WO y una llave finalizada. El seed conserva las operaciones realizadas en estos torneos al repetirlo.

1. Como organizador-1, abrir **Preparación competitiva** y elegir la copa de armado y su primera competencia. Ingresar mínimo 6, tamaño preferido 4, dos clasificados y semilla 42. Repetir la vista previa y comprobar los mismos tres grupos. Intercambiar dos parejas, guardar el borrador y publicar. Verificar los quince partidos.
2. Seleccionar la segunda competencia. En **Cuadro eliminatorio**, indicar mínimo 4 y asignar dos pases libres para las seis parejas. Sortear, revisar los lados y publicar. Los pases libres omiten la primera ronda sin registrar victoria jugada.
3. En la copa de resultados, abrir el detalle público desde otro navegador. Comparar el abandono, el WO y los games del grupo con la vista del organizador. Iniciar un partido preparado eligiendo cancha. Cargar 6-4 como set completo y finalizar con 6-4, 6-3. Mantener visible la otra ventana para recibir la actualización.
4. Entrar como jugador en **Mis competencias**. Consultar los partidos y el historial. Usar la cuenta del organizador de la segunda organización para comprobar el aislamiento del padrón privado.
5. En una llave en curso corregir el ganador de primera ronda antes de iniciar la siguiente. Verificar la nueva pareja en el cruce siguiente. Iniciar ese cruce y volver a solicitar la corrección. El marcador vigente se conserva y se abre expediente administrativo.
6. Para el recorrido Chromium competitivo, configurar `E2E_COMPETITIONS_ORIGIN` con el origen de Vite y ejecutar `./node_modules/.bin/playwright test e2e/competition.spec.ts --workers=1` desde frontend.

## Fase 6 · Programación de horarios y canchas

En desarrollo local con las herramientas ficticias habilitadas según Fase 2.5, desde la raíz ejecutar:

```sh
docker compose up -d --build --wait
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend python manage.py seed_dev_data --schedules --schedule-examples
```

El arranque de Compose aplica las migraciones locales. Para aplicarlas explícitamente se usa `docker compose exec -T backend python manage.py migrate --noinput`. El seed conserva borradores preexistentes. Se puede usar solo `--schedules` para crear los cuatro torneos sin cronograma y generar propuestas desde cero. Con `--schedule-examples` se agregan borradores y versiones oficiales a los escenarios nuevos. No se requieren nuevas variables de entorno de aplicación. El backend incorpora las dependencias fijadas en requirements.lock, con OR-Tools 9.15.6755.

1. Ingresar como **organizador-1**, abrir **Programación de partidos** y elegir el torneo de ocho parejas. Revisar las franjas y el historial de publicaciones por demora, cancha fuera de servicio y lluvia. Abrir una versión para ver sus horarios anteriores.
2. Elegir el torneo de 16 parejas. Inspeccionar sus sedes, competencias y bloqueos. Al configurar cada fase, ingresar duración, descanso, preparación y margen en minutos, y seleccionar las franjas. Al habilitar dos sedes, ingresar cada sentido de traslado. Generar el borrador de todas las competencias o proteger el trabajo de las otras mediante selección parcial.
3. Filtrar el tablero por fecha, cancha, sede o competencia. Mover un partido en el editor, guardar y comprobar el horario local. Intentar solapar dos partidos en una cancha o mover a un jugador de sede en la misma fecha. El servidor debe rechazar el cambio. Bloquear una asignación válida y regenerar para comprobar que se conserva.
4. Con 24 parejas se puede revisar una propuesta parcial. Con 32, el ejemplo de bloqueo de las franjas deja partidos pendientes. Habilitar nuevos intervalos, revisar preferencias o usar el editor. **Validar** y **Publicar** requieren que esté completa la estructura competitiva con todos los partidos asignados.
5. Para ampliar los recursos, abrir **Recursos y parámetros → Ampliar recursos del cronograma**. Elegir cancha, indicar instantes con zona horaria dentro de la apertura de la sede y registrar el motivo. Confirmar la ampliación y elegir la franja para la fase correspondiente. El formulario de disponibilidad conserva los índices anteriores y agrega al final la nueva opción.
6. En preparación competitiva, antes de conocer a los clasificados, fijar el orden por grupo y posición. Los ganadores posteriores conservan el identificador de los partidos reservados. Un cambio de condiciones exige revisar el borrador antes de publicar.
7. Abrir el torneo de ocho parejas como visitante y abrir **Mis competencias** como **jugador-1** desde una segunda sesión. Comparar las fechas con las publicadas. Cambiar y guardar un borrador en el organizador, verificar que el visitante conserva la versión anterior y publicar expresamente con motivo para actualizarla.

Para repetir las mediciones: `docker compose exec -T backend pytest -q -s tests/test_schedule_performance.py`. Para el recorrido del editor y cronograma móvil: desde frontend, con datos locales de ejemplo, `E2E_SCHEDULE_ORIGIN=http://localhost:5173 npm run e2e -- e2e/scheduling.spec.ts --workers=1`. La variable opcional `E2E_SCREENSHOTS_DIR` selecciona el directorio local de capturas.

## Ensayos aislados de Fase 7

Desde la raíz, con Docker Compose, OpenSSL, Node y Chromium de Playwright instalados, ejecutar `sh infrastructure/rehearsal.sh e2e` o `sh infrastructure/rehearsal.sh recovery`. Cada ejecución construye una pila de nombre aleatorio con secretos efímeros y volumen propio. El modo E2E prepara los escenarios por lotes; el de recuperación crea 500 perfiles ficticios, mide el listado público y compara una restauración completa. La limpieza retira únicamente esa pila. El puerto predeterminado es 15173 y se puede cambiar con REHEARSAL_PORT. Los resultados de referencia y limitaciones están en docs/13 a docs/16.
