# El despachador: avisos, webhooks y trabajos de IA

**Estado:** propuesta de plataforma-entrega, sin aprobar (10/12/2026). No cambia código. La revisa backend-ia al cerrar H4.
**Base:** `equipo-y-propuestas` en `ff45fb9`. Parte de H9 (`trabajos_ia`) y H21 (`envios`, webhooks, Teams) del roadmap.

**Ya decidido:** tabla + hilo, sin Celery ni Redis (regla 8); lo comparten avisos, webhooks e IA; SMTP y Teams quedan
implementados y **apagados por defecto** en el piloto; las planchas de QR son HTML imprimible.

## Cómo encaja en la partición (ADR 0009)

| Pieza | Dónde |
|---|---|
| El motor: tomar una fila, ejecutar, reprogramar. Sin `fastapi` | `app/servicios/despachador.py` |
| SQL de las colas | `app/bd/envios.py`, `app/bd/trabajos_ia.py` |
| Arranque y apagado | el `lifespan` (`_ciclo`) de `app/main.py` |
| Métricas | `app/rutas/salud.py` (H20b) y la ruta de la PC |

**Un motor, dos tablas y dos hilos.** `trabajos_ia` (migración 0008) y `envios` (0013) siguen separadas; se comparte el código,
no la tabla. Un hilo para la IA y otro para lo que sale (webhooks, Teams, correo): así un destino colgado no frena el ordenado
de un registro, ni al revés. Cada tipo trae **su** calendario de reintentos; la IA no usa el de los webhooks, porque cada
intento suyo se paga.

**El envío va fuera de toda transacción:** se reserva la fila, se cierra la conexión, se envía y se anota el resultado.

## 1. Una instancia o dos

**Lo medido.**

- `python iniciar.py` dos veces con el **mismo** puerto: la segunda sale con código 3. Pero uvicorn 0.54.0 corre el `lifespan`
  **antes** de abrir el puerto: la segunda llega a arrancar los hilos antes de morir.
- Con **otro** puerto y la misma carpeta de datos: arranca y quedan dos instancias sobre la misma base. `obsex_pc.py` lo hace
  solo: si el 8000 está ocupado, usa el siguiente (`puerto_libre`). Abrir ObseX dos veces alcanza.
- Dos procesos sobre una tabla de 500 filas: sin reserva salieron **904 envíos (404 repetidos)**; con reserva por fila, **500 y
  ningún repetido**.

**Recomendación: reserva por fila, y además una sola instancia en la PC.**

1. Columnas `tomado_por` y `tomado_hasta`. Se toma con un `UPDATE` que elige una fila libre o vencida y después se lee por
   `tomado_por` (sin `RETURNING`, que pide SQLite 3.35 o más y no está asegurado en todo Python 3.10).
2. Plazo de la reserva: **120 s** para envíos (con 15 s de espera por pedido). Para la IA, **15 min**: la espera por llamada es
   de 90 s por defecto (hasta 600) y puede haber varios intentos; si puede pasarse, el hilo renueva la reserva.
3. La primera pasada, **5 s después** de arrancar: la instancia que no pudo abrir el puerto muere sin tomar nada.
4. Candado de instancia en la carpeta de datos (`msvcrt`/`fcntl`, biblioteca estándar): `obsex_pc.py` avisa "ObseX ya está
   abierto" y no levanta una segunda. Protege también lo que no pasa por el despachador (sesiones en memoria, `--limpiar`).
   Es de plataforma-entrega, unas 20 líneas.

La entrega es **al menos una vez**: si el proceso muere entre el envío y la anotación, se repite. Por eso el `webhook-id` no
cambia entre intentos y el receptor descarta repetidos (hay que decirlo en el paquete del integrador).

**Para backend-ia, aparte:** hoy `retomar` corre en ese mismo `lifespan` sin reserva. Una segunda instancia puede volver a
procesar los registros pendientes y pagar la IA dos veces. Pasar esos pendientes a `trabajos_ia` (H9) lo resuelve.

## 2. Apagado ordenado y arranque

**Recomendación:** el hilo se apaga con **su propio** `threading.Event`, que fija el cierre del `lifespan`. No depende de
`pc.ESTADO["apagar"]`: ese evento solo existe con `obsex_pc.py`; con `iniciar.py` o en un servidor no está. La cadena ya
funciona: botón Apagar o cerrar la ventana → `pc.apagar` → `servidor.should_exit` → cierre del `lifespan`.

- `obsex_pc.py` espera **5 s** al servidor al cerrar. El despachador deja de tomar filas al instante y espera como mucho
  **3 s** a lo que está en vuelo. Si no termina, no se anota nada: la reserva vence y se repite.
- El hilo es `daemon` y duerme con `evento.wait(5)`, no con `sleep`.
- Si se corta la luz o se cierra la consola, no hay apagado: da lo mismo, porque todo el estado está en la tabla.
- **Al arrancar no hay paso especial:** la pasada normal toma lo pendiente con `proximo_en` vencido y las reservas vencidas. No
  se limpian reservas ajenas al arrancar (podrían ser de otra instancia viva). Costo: tras una caída, lo que estaba en vuelo
  espera hasta 120 s (IA: 15 min).
- Pasada en vacío con 40.000 filas ya entregadas e índice `(estado, proximo_en)`: **0,005 ms**. Cada 5 s son 17.280 pasadas por
  día, menos de 0,1 s de consulta en total.

## 3. Métricas de entrega

**Recomendación:** las mismas cuentas, calculadas una vez en `servicios/` y mostradas en dos lugares.

| Métrica | Definición |
|---|---|
| Pendientes | filas sin entregar y no agotadas; y **edad de la más vieja** |
| Fallidas | agotaron los intentos y esperan una decisión |
| Bloqueadas por simulado | `bloqueado_simulado` (regla 1); no cuentan como falla |
| Latencia | desde que se creó el evento hasta que se entregó, p50 y p95 de las últimas 24 h, con `n` |
| Último error | fecha, destino por **nombre**, código (HTTP o clase del error) y un texto corto |
| Hilo vivo | hora de la última pasada; más de 60 s sin pasada es una falla |

**En `/api/salud`** (H20b), solo números, con la regla de acceso de la API del revisor para pedidos de afuera:

```json
"despachador": {
  "envios": { "pendientes": 3, "mas_vieja_s": 540, "fallidas": 1, "bloqueadas_simulado": 0,
              "latencia_ms_24h": { "p50": 900, "p95": 4200, "n": 57 }, "ultima_pasada": "2026-12-10T14:00:05+00:00" },
  "ia": { "pendientes": 0, "mas_vieja_s": 0, "fallidas": 0, "ultima_pasada": "2026-12-10T14:00:03+00:00" }
}
```

**En la PC:** una pestaña "Envíos" con las tarjetas de arriba, la lista de fallidas (destino, evento, intentos, último error) y
**Reintentar** una o todas. Un número a la vista en la barra cuando hay fallidas o la más vieja pasa los **15 min** con red.

**Nunca** se muestra ni se registra la URL completa de un destino, la clave de firma ni el cuerpo: la URL de un flujo de Teams
lleva su firma en la dirección y es un secreto (regla 6). Ojo con los mensajes de `urllib`, que pueden incluirla.

## 4. PC dormida o sin red

**El calendario** (inmediato, 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 14 h, 20 h, 24 h, cada espera contada desde el intento
anterior) son 10 intentos en **75 h 35 min**, unos 3 días.

| Intento | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Desde el evento | 0 | 5 s | 5 min | 35 min | 2 h 35 | 7 h 35 | 17 h 35 | 31 h 35 | 51 h 35 | 75 h 35 |

- **Dormida:** no corre nada. Al despertar, cada fila vencida hace **un** intento, no todos los que "se perdió". Por eso
  `proximo_en` va en hora UTC y se compara con el reloj, no con un contador del proceso.
- **Sin red:** los intentos se gastan igual si se cuentan sin mirar el error. **Recomendación:** si no se pudo ni resolver el
  nombre o no hay ruta, **no se cuenta el intento** y se vuelve a probar cada 5 min, hasta 7 días. Un receptor que responde mal
  o rechaza la conexión sí cuenta.
- **Firma:** `webhook-timestamp` y la firma se calculan **al enviar**, no al crear el evento: el receptor rechaza horas viejas.
- `429` o `503` con `Retry-After`: se respeta. `410`: se desactiva el destino. No se siguen redirecciones.
- **Agotadas:** quedan como fallidas, no se borran. Las entregadas se purgan a los 90 días.
- **Destino caído con cola larga:** tras el primer error de red de un destino, sus demás filas se corren a la pasada siguiente.
  Sin eso, 100 envíos con 15 s de espera tapan la cola 25 min.

**Lo que ve el administrador:** "3 envíos pendientes, el más viejo desde las 18:04. Sin conexión desde las 18:10." Y al volver,
cuántos salieron con atraso. Un aviso con atraso lleva **la hora original en el texto**, y varios del mismo destino se juntan en
uno: nadie tiene que leer una alerta del viernes como si fuera de ahora.

**La PC dormida es el límite real:** ningún reintento la despierta. Para el piloto, la PC enchufada y sin suspensión. Con
escalamiento por tiempo, esto no alcanza: hace falta una máquina que no duerma (H8, ADR 0005).

**Antes de la revisión no sale nada hacia afuera** (decisión 14, ADR 0014). Si el escalamiento incluye "urgente sin revisar
hace N minutos", es un aviso anterior a la revisión y **lo tiene que decidir el dueño**. En cualquier caso, no reemplaza la
radio ni el teléfono (regla 5), y el texto lo dice.

**Destino apagado:** no se encola. Al encender Teams o el correo no sale el historial, solo lo nuevo.

## 5. Imprimir planchas con una dirección que no sirve

Hoy `static/equipos.js` avisa si la dirección está incompleta, es de esta computadora o es `http`. **No avisa por el túnel
rápido** (el ejemplo del propio aviso es `algo.trycloudflare.com`), que es justo el valor que se completa solo. Con ese túnel,
**el 100 % de los QR impresos deja de abrir en el primer reinicio**. Y el botón Imprimir llama a `window.print()` sin más.

| Dirección | Al apretar Imprimir | En la hoja impresa |
|---|---|---|
| Incompleta, `localhost`, `127.*` | **No imprime** | |
| `*.trycloudflare.com` | Pide confirmar: "Esta dirección cambia cada vez que se reinicia ObseX. Los QR van a dejar de funcionar." | Franja "QR provisorios" en cada etiqueta |
| `http://` o una IP privada (`10.*`, `172.16-31.*`, `192.168.*`) | Pide confirmar: sin micrófono ni uso sin señal; la IP solo abre dentro de la misma red | Franja "QR provisorios" |
| `https://` con nombre fijo (o `URL_PUBLICA`) | Imprime | Limpia |

La franja va en la hoja porque `Ctrl+P` saltea el botón. La importación de equipos no cambia códigos existentes: el QR lleva
la dirección y el código, y un código cambiado deja una etiqueta pegada apuntando a nada. La pantalla es de frontend-campo.

## 6. Costo de tener Teams y los webhooks encendidos

**En IA (ADR 0024): USD 0.** No llaman a ningún modelo: no crean filas en `pedidos_ia` ni suman a `IA_TOPE_DIARIO`. Que fallen
o se reintenten tampoco cuesta IA.

**En volumen, por sitio** (supuesto: unas 1.100 observaciones por mes, las 810 de rondas de [campo.md](campo.md) más 300
sueltas; 2 a 4 eventos por observación; un destino):

| | Por mes |
|---|---|
| Pedidos que salen | 2.200 a 4.400 (73 a 147 por día) |
| Tráfico (contrato de unos 2 KB) | 4 a 9 MB |
| Lo que crece la base | 4 a 9 MB; con purga a 90 días, no más de 27 MB |

**En plata:** por parte de ObseX, nada (`urllib`, `smtplib`, sin servicios nuevos). El correo usa el servidor del cliente. Para
Teams, la tarjeta no puede pasar de unos 28 KB; **si el disparador de Workflows entra en la licencia de Microsoft 365 del
cliente y cuál es su límite de pedidos no está verificado**: lo confirma el área de sistemas del cliente antes de encenderlo.

**En operación**, que es el costo real: dar de alta y rotar secretos, y que alguien mire las fallidas. Recomendación: encender
webhooks solo cuando haya un receptor y una persona responsable de la pestaña "Envíos".

## Qué necesita de otros

- **backend-ia:** motor y colas (H9, H21); columnas de reserva; `retomar` como trabajo de `trabajos_ia`.
- **arquitectura:** tablas de avisos y escalamiento y su número de migración.
- **seguridad-datos:** quién ve la pestaña y reintenta; dónde se guardan las URL y claves de los destinos.
- **frontend-campo:** el aviso de las planchas. La pestaña "Envíos" es de plataforma-entrega (`pc.*`).
- **Dueño:** si hay avisos antes de la revisión; PC o servidor para el escalamiento.
