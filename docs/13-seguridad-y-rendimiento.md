# Seguridad y rendimiento · evidencia inicial

Con la imagen local de Compose, pasaron Ruff, Django check, check --deploy bajo config.settings.prod, makemigrations --check --dry-run y migrate --check. Django usa SessionAuthentication y deniega por defecto mediante IsAuthenticated. La configuración productiva activa cookies seguras y redirección HTTPS. El selector de cuentas exige settings locales, habilitación explícita, host local, alias ficticio y autenticación en backend. La prueba del build busca los marcadores del módulo local en todos los artefactos distribuidos. El selector de contexto autorizado se conserva.

Los comprobantes actuales están en registrations.Transfer (campo binario proof; verificar modelo en registrations/models.py). Una copia completa de PostgreSQL incluye esos bytes. La validación posterior debe comprobar que el propietario puede descargar el mismo contenido y que otro usuario carece de acceso.

## Medición HTTP local

80 GET al listado público /api/v1/tournaments desde el contenedor backend, con ocho trabajadores, urllib y lectura completa de cada respuesta. Django runserver, PostgreSQL 17.7, Linux x86_64, 16 CPU lógicas visibles. Mediana 93,3 ms y p95 por rango 142,9 ms. Las 80 solicitudes terminaron. La población del entorno local no fue controlada en esta corrida. Quedan pendientes la carga con 500 jugadores ficticios, mediciones de memoria, escrituras e interferencia del optimizador. No extrapolar este resultado a la capacidad del hosting.

## Artefacto de producción

Vite generó JavaScript de 334,05 kB (99,65 kB gzip) y CSS de 2,48 kB (0,97 kB gzip). Dos advertencias de directivas de React Router. La inspección automatizada del build pasó.

## Carga inicial controlada

En una pila Compose efímera con 500 perfiles ficticios y 19 torneos, se realizaron 120 GET completos por nivel de concurrencia. Cada trabajador emitió una petición por vez, sin pausa artificial. El servidor fue runserver en el host local compartido con otras tareas. La medición corresponde al código anterior a la optimización.

|Trabajadores|Mediana ms|p95 ms|
|---:|---:|---:|
|1|52,8|71,9|
|8|374,3|504,8|
|30|1075,3|2149,5|

A 30 trabajadores el listado superó el objetivo propuesto de p95 inferior a un segundo. Se encontró que Explorer consultaba el snapshot y el cierre por torneo. La corrección obtiene la publicación vigente en la consulta principal. Falta medir la interferencia de cargas mixtas y el pico de memoria del optimizador.

El lock anterior fijaba Django 5.2.9. Se seleccionó el parche 5.2.20 dentro de la serie 5.2 por el [aviso oficial de seguridad](https://www.djangoproject.com/weblog/2026/dec/02/security-releases/). La actualización requiere regresión sobre la nueva imagen.

Con el explorador actualizado, sh infrastructure/rehearsal.sh recovery obtuvo p50/p95 de 17,9/21,4 ms (un trabajador), 51,6/75,5 ms (ocho) y 100,7/1112,3 ms (treinta). Se completaron 120 solicitudes por nivel con 500 perfiles y 19 torneos. A treinta trabajadores el p95 siguió por encima del objetivo propuesto de 1000 ms.
