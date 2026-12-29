# Despliegue y costos · propuesta para evaluar

El presupuesto objetivo es USD 15–20 mensuales y el máximo previsto USD 50. Render publica un ejemplo de USD 14,50 por mes con un servicio web de USD 7, PostgreSQL de USD 6 y 5 GB por USD 1,50 en Hobby. Un servicio cron suma un mínimo de USD 1 mensual según tiempo efectivo de ejecución. Subtotal orientativo USD 15,50 antes de impuestos y consumo adicional. [Ejemplo oficial](https://render.com/hosting/postgresql) · [Facturación cron](https://render.com/docs/cronjobs).

|Recurso|Supuesto para evaluar|
|---|---|
|Frontend|Compilar Vite y servir los assets con fallback a index.html. Mantener /api/v1 y cookies en el mismo origen.|
|Backend y optimizador|El candidato mínimo dispone de 0,5 CPU y 512 MB. Medir memoria pico y latencia con solicitudes durante una búsqueda antes de elegirlo.|
|Base y comprobantes|El binario privado forma parte de PostgreSQL. Estimar crecimiento sumando tamaño de recibos, índices, WAL y margen operativo.|
|Imágenes|Los perfiles y logos actuales referencian URL. El costo de alojar imágenes propias depende del volumen y del proveedor.|
|Correo|Cotizar por volumen efectivo de invitaciones, enlaces y avisos. Requiere remitente verificado y prueba de entrega.|
|Tareas|Evaluar un cron que procese los tres comandos existentes y alerte por código de salida y antigüedad de la cola.|
|Backups|PITR según plan. Presupuestar destino separado para exportaciones y medir restauración.|
|Dominio y monitoreo|Prorratear renovación anual. Definir comprobación externa de disponibilidad, retención y umbral de alertas.|
|Tráfico|Controlar transferencia incluida y excesos. Medir polling durante una jornada completa.|

Un cambio de PostgreSQL de USD 6 a USD 19 incrementaría el subtotal de referencia a USD 28,50 con los otros supuestos constantes. Antes de elegirlo, distinguir presión de memoria SQL de saturación del proceso que ejecuta el optimizador. El p95 local del listado de torneos por sí solo no dimensiona ninguno de los dos. [Precios oficiales](https://render.com/pricing).

Faltan servidor WSGI de producción, terminación HTTPS probada con el proxy elegido, conexión TLS a PostgreSQL, SMTP verificado, ejecución periódica supervisada y simulacro con datos de aplicación. La configuración local de Compose está orientada a desarrollo.

El Dockerfile de backend incorpora Gunicorn y la entrada config.wsgi fuerza config.settings.prod. Compose local conserva su comando de desarrollo. Producción exige un host PostgreSQL que coincida con el certificado y una CA de confianza, configurada mediante POSTGRES_SSLROOTCERT. Configurar ACCOUNT_SITE_ORIGIN con el origen HTTPS público, DJANGO_ALLOWED_HOSTS con los nombres autorizados y SMTP con EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD y DEFAULT_FROM_EMAIL. Para ejecutar comandos productivos fuera de WSGI, definir DJANGO_SETTINGS_MODULE=config.settings.prod. Conservar secretos en el entorno administrado.

Para una VM con systemd se incluyen ejemplos de unidad y timer en infrastructure/systemd/. Usan el usuario de servicio padelid, la aplicación en /opt/padelid/backend, el virtualenv en /opt/padelid/venv y un archivo privado de variables en /etc/padelid/backend.env. El timer ejecuta cada minuto y systemd serializa las activaciones del mismo servicio. En staging revisar systemctl list-timers padelid-maintenance.timer, systemctl status padelid-maintenance.service y journalctl -u padelid-maintenance.service. La instalación y activación quedan para el entorno autorizado. En un servicio cron administrado usar los mismos tres comandos y supervisar su finalización.

Sondear /api/v1/health/ sobre HTTPS desde fuera del proceso. El endpoint verifica SELECT 1 y responde 503 ante fallo SQL. Registrar código, duración y hora de fallos de autenticación, programación y resultados. Evitar cuerpos, referencias bancarias, emails, tokens y URLs de acceso. Vigilar antigüedad de PaymentMail pendientes, reservas vencidas sin aviso, espacio de PostgreSQL y memoria máxima durante búsqueda. El comando de correo puede dejar un envío pendiente para reintento aunque termine con éxito, por lo que también hay que vigilar antigüedad de la cola.
