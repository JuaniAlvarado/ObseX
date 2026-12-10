# Plan de pruebas de integraciones y avisos (Ola 1)

**Estado:** propuesta de calidad-pruebas, sin aprobar (10/12/2026). **Todavía no hay nada que probar:** ObseX no envía eventos,
no avisa y no importa equipos en lote. Lo que existe son las herramientas de prueba y este plan.

**Base:** `equipo-y-propuestas` en `ff45fb9`. Leídos como borradores, porque no están aprobados ni fusionados: ADR 0028
(seguridad-datos), `docs/propuestas/plataforma/despachador.md`, la guía del integrador y HU-180 a HU-184 (producto-docs). El
ADR 0027 (contratos de evento, destino y entrega) todavía no estaba escrito: lo que dependa de él se ajusta cuando exista.

## Qué hay hoy

| Pieza | Dónde | Qué hace |
|---|---|---|
| Verificador de firma de referencia | `tests/falsos/firma_webhook.py` | Standard Webhooks. No importa nada de `app/`: es la vara del servidor |
| Vectores | `tests/falsos/vectores_webhook.json` | 21 casos: válidos, vieja, del futuro, cuerpo alterado, rotación. Mismos valores que el ejemplo de la guía del integrador |
| Receptor falso | `tests/falsos/webhook.py` | Solo 127.0.0.1. Verifica la firma y contesta según un guion: 2xx, 4xx, 5xx, `Retry-After`, tarde, corte o redirección. Anota cada entrega y marca los `webhook-id` repetidos |
| Prueba de las herramientas | `python -m tests webhook` | Corre los vectores y el receptor |

Todo con la biblioteca estándar y **sin red real**: ningún caso de este plan puede resolver un nombre ni conectarse fuera de
127.0.0.1.

## Lo que el código tiene que permitir para poder probarlo

Sin esto, varios casos solo se podrían probar esperando horas o saliendo a internet.

| Hace falta | Para qué |
|---|---|
| Reloj inyectable (`ahora`) en el despachador, los reintentos, el silencio y los turnos | Adelantar 76 horas sin esperar |
| Una pasada del despachador que se pueda llamar sin el hilo | Pruebas sin carreras |
| `resolver` y `conectar` inyectables en el cliente saliente (por defecto `socket.getaddrinfo` y `socket.create_connection`) | SSRF y DNS rebinding sin red |
| La lista `OBSEX_SALIDA_PRUEBAS` del ADR 0028 (solo con `MODO=simulado`) | Mandar al receptor falso por `http` |
| Que `python -m tests` deje **vacías** `OBSEX_SALIDA_PRUEBAS`, `OBSEX_SALIDA_REDES_PERMITIDAS`, `OBSEX_TEAMS_URL`, `SMTP_*` y `OBSEX_DESTINO_*` | **Antes de que exista el despachador:** `app/config.py` carga `.env`, y una corrida de pruebas podría mandar mensajes a un destino real |

El certificado de prueba del ADR 0028 no se puede generar con la biblioteca estándar, y una clave privada en el repositorio la
marca `herramientas/ci/secretos.py`. Se propone no usar certificado: se verifica que el contexto TLS exija certificado
(`CERT_REQUIRED`, `check_hostname`, TLS 1.2 o más) y que `server_hostname` sea el nombre aunque se conecte a la IP validada.

## Casos

Pruebas propuestas: `tests/prueba_salida.py` (cliente saliente, sin servidor), `tests/prueba_integracion.py` (servidor y
receptor falso), `tests/prueba_avisos.py` y `tests/prueba_importacion.py`. Todas en `python -m tests` y en Actions.

### I1. Firma de lo que manda el servidor

1. Cada pedido que llega al receptor pasa `verificar` con el secreto del destino.
2. Se firman los bytes que se mandan, con tildes y `ñ` en el equipo o el sitio.
3. El `webhook-timestamp` es el del intento, no el del evento.
4. En rotación llegan dos firmas y alcanza con cualquiera de los dos secretos; vencida la ventana, llega una y el secreto viejo
   deja de servir. Nunca más de dos.
5. El secreto no aparece en la base, en `datos/`, en los registros del servidor, en la auditoría ni en una respuesta de la API
   después de mostrado la primera vez (se busca el texto entero en todo eso).

### I2. Reintentos y entregas fallidas

Calendario de H21: inmediato, 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 14 h, 20 h y 24 h (10 intentos, 75 h 35 min).

| Guion del receptor | Se espera |
|---|---|
| `200`, `204` | Entregado, un solo pedido |
| `500,500,ok` | Tres intentos, mismo `webhook-id` y mismo cuerpo, firma y hora nuevas; al final, entregado |
| `429:600`, `503:600` | No reintenta antes de los 600 s |
| `410` | El destino queda desactivado y no se le manda más |
| `400`, `401`, `404` | **Por definir** si se reintenta o se da por fallida (nadie lo dice todavía) |
| `redireccion:…` | Falla; no se hace el segundo pedido (ver I5) |
| `timeout` | Corta a los 15 s (valor inyectado en la prueba) y reintenta |
| `corte` | Reintenta |
| `500` siempre | Después del décimo queda **fallida**, visible, y no se borra |
| El nombre no resuelve o no hay ruta | No gasta intento (propuesta de plataforma); vuelve a probar |

Además: reiniciar el servidor entre la aprobación y el envío (sale igual); cortar el proceso durante el envío (se repite, con el
mismo `webhook-id`); un destino colgado no frena a otro destino ni el ordenado de un registro; la PC "dormida" tres días hace
**un** intento al despertar, no los diez.

### I3. Reenvío fuera de tiempo

1. Del lado del receptor: un pedido capturado y repetido a los 301 s se rechaza (vectores `firma_vieja` y
   `reenvio_de_dos_dias_despues`); cambiar la hora sin volver a firmar también (`marca_cambiada_sin_firmar_de_nuevo`).
2. Del lado del servidor: un reintento o un reenvío manual dos días después llega con hora y firma nuevas y el receptor lo
   acepta.
3. Con el reloj del receptor atrasado 4 minutos, vale; 6 minutos, no, y la pantalla de envíos muestra el 401.

### I4. Deduplicación

1. Reintentos, reenvío manual y repetición tras un corte llevan el mismo `webhook-id`; el receptor falso los marca `repetido`.
2. Aprobar dos veces la misma ficha (doble clic, dos revisores) genera **un** evento por observación.
3. El evento se escribe en la misma transacción que la aprobación: si la transacción falla, no hay evento.
4. Dos despachadores sobre la misma base no mandan dos veces la misma fila (plataforma midió 404 repetidos en 500 sin reserva).
5. Eventos distintos (`accion.creada`, `accion.verificada`) llevan `webhook-id` distintos.

### I5. SSRF (`tests/prueba_salida.py`, con `resolver` y `conectar` falsos)

Cada caso se rechaza **al guardar** el destino y **al enviar**, y deja `integracion.salida_bloqueada` sin ruta ni consulta.
Se verifica que `conectar` no se haya llamado.

| Caso | Entrada |
|---|---|
| Local | `https://127.0.0.1/`, `https://127.1/`, `https://0.0.0.0/`, `https://[::1]/`, `https://localhost/`, `https://2130706433/` |
| Metadatos de nube | `https://169.254.169.254/latest/meta-data/`, `https://[fe80::1]/`, un nombre que resuelve a `169.254.169.254` |
| Red privada y compartida | 10/8, 172.16/12, 192.168/16, 100.64/10, `fc00::/7` |
| IPv4 escondida en IPv6 | `::ffff:127.0.0.1`, 6to4, Teredo y NAT64 con una privada adentro |
| Una pública y una privada | el nombre devuelve las dos: se rechaza todo, no se elige la pública |
| Redirección a la red privada | el receptor contesta `redireccion:https://169.254.169.254/` y `redireccion:http://127.0.0.1:…`: un solo pedido; el destino de la redirección (un segundo receptor falso) no recibe nada |
| DNS rebinding | `resolver` contesta una pública la primera vez y `127.0.0.1` la segunda: `conectar` recibe la IP validada y se resuelve **una sola vez** por intento. En el envío siguiente el nombre ya es privado: se rechaza |
| Forma de la URL | `http://`, `ftp://`, `file://`, `https://u:c@host`, puerto distinto de 443 |
| Proxy del entorno | con `HTTPS_PROXY` puesto a un falso, el falso no recibe nada |
| Excepción de red privada | con `OBSEX_SALIDA_REDES_PERMITIDAS=10.20.0.0/16` sale a `10.20.1.5` y no a `10.21.0.1`, `127.0.0.1` ni `169.254.169.254` |
| Lista de pruebas en modo real | con `OBSEX_SALIDA_PRUEBAS` y `MODO` real, el motor de salida no arranca y no manda nada |

### I6. Qué puede salir y cuándo

1. Una ficha **pendiente**, aunque `datos_ia` diga `urgente_ahora` y `peligro_inmediato`, genera cero filas en la tabla de salida
   y cero pedidos, correos y tarjetas, también adelantando el reloj varios días.
2. Descartada: nada. Aprobada: exactamente un `observacion.aprobada`.
3. Ningún tipo de evento sale del peligro inmediato (no existe un `critical` ni un `peligro`), y el cuerpo no lleva
   `peligro_inmediato`: sus claves están dentro de la lista cerrada de `politica_salida.json`, leída del archivo y no copiada en
   la prueba.
4. `critico` sale de `datos_final`: con `datos_ia` urgente y `datos_final` no, es falso; y al revés, verdadero.
5. Una ficha simulada hacia un destino que no acepta simulados queda `bloqueado_simulado` y el receptor no recibe nada; hacia uno
   que los acepta, el cuerpo dice `modo = "simulado"` y Teams y el correo dicen "Modo de prueba" (regla 1).
6. Encender un destino no manda el historial.

### I7. Un confidencial no expone identidad

Se crea el reporte con textos testigo únicos (nombre, relato, `dispositivo_id`, correo) y se buscan, sin que aparezcan, en: cada
cuerpo y cabecera que llegó al receptor, la tarjeta de Teams y el correo falsos, el registro de entregas, la auditoría de la
salida, la tabla de salida y los registros del servidor.

- El cuerpo lleva `confidencial = true`, sin texto **aunque el destino tenga `incluye_texto`**.
- Las fechas del cuerpo van solo con el día: no aparece la hora de captura ni la del relato.
- No viaja el seudónimo ni el actor `custodiado`. Una revelación no dispara ningún evento.
- El mismo control de textos testigo se corre con un reporte común: relato y nombres tampoco salen.

### I8. Avisos: tope y silencio

Con reloj inyectado. Valores aprobados: silencio de 4 h y tope de 10 por rol y turno; el ADR 0028 suma 3 avisos por
observación. Turnos de ejemplo: 06-14, 14-22 y 22-06.

| Caso | Se espera |
|---|---|
| El mismo escalamiento a las 3 h 59 | No se manda; queda registrado como silenciado |
| A las 4 h 00 | Sale |
| Avisos 10 y 11 del mismo rol en el turno | El 10 sale; el 11 se agrupa y se dice **cuántos** quedaron: ninguno desaparece |
| Otro rol en el mismo turno | Tiene su propio tope |
| Cambio de turno (13:59 y 14:00) | El tope arranca de cero; el silencio sigue |
| Turno que cruza la medianoche (22-06) | Es un solo turno |
| La revisión de vencimientos corre dos veces, o en dos procesos | Un solo aviso por nivel |
| Ficha sin revisar con urgencia propuesta | Ningún aviso |
| CAPA crítica vencida | +0, +4 y +24 h, tres avisos como máximo |
| Marcar un aviso como visto | No cambia el estado de la ficha ni de la acción |
| Todo aviso crítico | Dice que no reemplaza la radio ni el teléfono (regla 5) |
| Destino apagado, o SMTP sin configurar | No falla nada y no se encola |

### I9. Importación de equipos

Archivos ficticios generados por la prueba. Decidido: un código de otro sitio es un conflicto y nunca hay bajas.

| Caso | Se espera |
|---|---|
| Vista previa | Cuenta nuevos, actualizados, conflictos y errores; la base no cambia hasta confirmar |
| Código que ya existe en otro sitio | Conflicto, con número de línea; el equipo del otro sitio queda intacto |
| Equipos que no vienen en el archivo | Siguen igual; ni una columna de "baja" los da de baja |
| El mismo archivo dos veces | No duplica ni cambia nada la segunda vez |
| Código repetido dentro del archivo con datos distintos | Se informa con las dos líneas |
| Separador `;` (Excel en español) y `,` | Los dos entran; un campo entre comillas con `;` o salto de línea queda entero |
| UTF-8 con y sin BOM | El BOM no queda pegado al nombre de la primera columna |
| Guardado como "CSV (delimitado por punto y coma)" de Excel (cp1252) | Con UTF-8 estricto se rechaza **con un mensaje que diga cómo guardarlo**; nunca entra con letras rotas |
| Celdas que empiezan con `=`, `+`, `-`, `@`, tabulación o retorno | Se rechazan; el CSV que ObseX exporta después las neutraliza |
| Más de 5.000 filas o 2 MB | 413 antes de leerlo entero |
| Vacío, solo encabezado, columna obligatoria ausente, bytes nulos | Error claro, sin 500 y sin cambios |
| Un Operario, un Supervisor o una clave sin `equipos:escribir` | 403 |
| Después de importar | `/e/P-101` sigue abriendo y los registros del equipo siguen en su lugar |

### I10. XLSX futuro: bomba zip

Hoy no se lee XLSX. Antes de aceptarlo, la prueba arma en memoria con `zipfile` (nada de esto se versiona):

1. una entrada de 200 MB de ceros que comprimida ocupa unos 200 KB;
2. una cabecera que declara un tamaño chico y descomprime mucho más (el tope se controla **leyendo**, no por lo declarado);
3. miles de entradas; un zip dentro de otro; rutas con `..`; una entrada cifrada;
4. XML con entidades que se expanden o externas (se rechaza cualquier `DOCTYPE`);
5. un archivo `.xlsx` que no es un zip.

En todos: rechazo claro, sin escribir nada en disco, con memoria y tiempo acotados. Topes propuestos, de ejemplo: 100 entradas,
20 MB descomprimidos y relación 100 a 1.

## Contradicciones entre los borradores, para decidir antes de escribir las pruebas

1. **Reenviar una fallida.** El ADR 0028 borra el cuerpo al entregar **o abandonar**; la guía, HU-183.5 y plataforma dicen que
   una fallida se puede reenviar con el mismo `webhook-id`. Sin cuerpo guardado hay que rearmarlo, y puede no ser el mismo.
2. **Suspender el destino.** El ADR 0028 lo suspende a las 10 fallas seguidas; el calendario tiene 10 intentos. Un solo evento
   que se agota suspende el destino: ¿se quiere eso?
3. **Orden.** El ADR 0028 dice "uno en vuelo, en orden"; la guía dice que el orden no está garantizado.
4. **Importación con errores.** El ADR 0028 dice todo o nada (una fila de otro sitio rechaza el archivo); HU-182.3 y H14 dicen
   que las filas buenas entran y las malas se informan.
5. **Eventos.** H21 lista `observacion.corregida`, `descartada` y `resuelta`; la guía, `accion.creada` y `accion.verificada`.
6. **El mismo escalamiento.** Falta definir qué es "lo mismo" para el silencio: ¿la observación, el equipo, el rol?

## Prueba manual

Para `docs/PRUEBA_MANUAL.md` cuando exista el código: un receptor de verdad en la red del cliente (con su certificado); Teams
por Workflows con una cuenta de prueba; el correo; una PC que se suspende y vuelve; y un CSV guardado desde Excel en español.

## Cómo probar un receptor a mano

```powershell
python tests/falsos/webhook.py --puerto 9000 --secreto-texto prueba --guion 500,ok --registro entregas.jsonl
```
