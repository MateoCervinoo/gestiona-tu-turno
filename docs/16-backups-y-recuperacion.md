# Respaldo y recuperación

El 29/12 se ensayó una copia lógica en PostgreSQL 17.7 de Compose con dos bases descartables. La tabla de prueba contenía dos movimientos sintéticos de 1200 y 450 centavos. El origen y el destino se crearon para este ensayo. Estos comandos muestran las operaciones dentro del contenedor, con nombres nuevos en src y dst y un directorio temporal privado en dir.

```sh
createdb -U "$POSTGRES_USER" "$src"
createdb -U "$POSTGRES_USER" "$dst"
psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$src" -c 'create table fixture(id int primary key, cents int); insert into fixture values (1,1200),(2,450)'
pg_dump -U "$POSTGRES_USER" -Fc -f "$dir/fixture.dump" "$src"
pg_restore -U "$POSTGRES_USER" --single-transaction -d "$dst" "$dir/fixture.dump"
psql -XAt -U "$POSTGRES_USER" -d "$dst" -c 'select count(*), sum(cents) from fixture'
```

La consulta devolvió `2|1650`. El volcado tardó 0,114 s y la restauración 0,041 s según el reloj del contenedor. El primer intento se interrumpió antes del volcado al invocar time y dejó dos bases efímeras. El segundo retiró sus propias bases después de verificar el resultado.

Para el lanzamiento falta ensayar el esquema completo con recibos, permisos, migraciones y archivos asociados. Conservar copias cifradas fuera del servicio principal, registrar la última copia utilizable y probar restauraciones en un destino aislado. Ante eliminación accidental o migración fallida inmovilizar escrituras, preservar el estado actual, restaurar en paralelo y verificar integridad, saldos, permisos y comprobantes antes de redirigir tráfico. El objetivo de pérdida máxima de una hora requiere comprobar PITR, cobertura de archivos y ventanas de retención con el proveedor. RTO y retención requieren decisión.

## Ensayo con la aplicación completa

En Compose aislado se migró y pobló una base con 500 perfiles, 19 torneos y ocho comprobantes sintéticos. Se usó pg_dump -Fc y pg_restore --single-transaction sobre otra base vacía del mismo servidor. El volcado tardó 0,140 s. La creación de la base de destino y restauración tardaron juntas 0,357 s. En ambos lados coincidieron los tres recuentos, la longitud conjunta de los comprobantes (544 bytes) y la huella de su contenido ordenado por ID. El volumen completo de esta prueba fue efímero. Estos tiempos corresponden al tamaño sintético ensayado y excluyen detección del incidente, descarga externa, cambio de tráfico y comprobación de permisos tras recuperar.

En la retoma, el script versionable infrastructure/rehearsal.sh recovery repitió el control de integridad en la imagen actual. Volcado 0,149 s; creación del destino y restauración 0,300 s. Coincidieron 500 perfiles, 19 torneos, ocho comprobantes, 544 bytes y la huella agregada.
