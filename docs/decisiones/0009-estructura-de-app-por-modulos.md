# 0009. Estructura de `app/` por módulos: rutas, servicios y datos

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026). **Implementada:** H4 cerrado con el paso 9; `app/main.py`
  quedó en 75 líneas. Los números de línea de este ADR son los de `app/main.py` antes de partirlo.
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004)
- **Origen:** hito H4 de `docs/propuestas/enterprise/roadmap.md` (líneas 98-110), ADR 0008 (congelar `app/main.py` mientras se
  parte) y `docs/propuestas/arquitectura.md`, secciones 2.3 y 4 (pasos 5 a 8)
- **Base verificada:** `app/main.py` de 891 líneas en el commit `49d0b3b` (rama `equipo-y-propuestas`). **H0 está cambiando
  `app/main.py` y `app/ia.py` ahora:** los números de línea de este ADR valen para `49d0b3b` y se vuelven a verificar al
  empezar (paso 0 del plan)

## Contexto

- `app/main.py` creció de 795 líneas (2.4.1) a 891 en `49d0b3b`, con el botón Reintentar y la corrección de la foto. Tiene 9
  secciones marcadas con comentarios (líneas 56, 159, 300, 442, 508, 565, 759, 818 y 878), 27 rutas, 2 middlewares, 28
  funciones auxiliares y 31 llamadas a `c.execute` repartidas entre las rutas (contado con `grep` sobre `49d0b3b`).
- Las rutas mezclan tres cosas: HTTP (formularios, `HTTPException`, `FileResponse`), reglas del producto (cuándo se puede
  responder, reintentar o aprobar) y SQL. Ejemplo: `revisar` (`app/main.py:632-663`) valida la acción, lee el esquema con la
  función privada `ia._prompt_y_esquema()` (línea 639), decide `aprobada` o `corregida` y escribe en la base.
- Lo que viene (H6 usuarios y roles, H7 versiones de ficha y auditoría, H11 CAPA, H13 turno) cae en este archivo. ADR 0008
  (aceptado) congela las funciones grandes en `app/main.py` hasta que se parta.
- Desde afuera, solo se usa `app.main:app` (`iniciar.py:48`, `obsex_pc.py:182`, `tests/prueba_llamadas_externas.py:100`,
  `herramientas/video/final.py:59`). Ninguna prueba ni herramienta importa funciones de `app/main.py` ni de `app/db.py`
  (verificado con `grep` en todo el repositorio). `obsex_pc.py:37` importa `app.acceso`, `app.config` y `app.pc`.
- Ninguna ruta usa `url_for` (verificado con `grep`): el nombre de las funciones de ruta no forma parte de ninguna dirección.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Estructura completa de `arquitectura.md` §2.3** | `rutas/`, `servicios/`, `bd/`, además `app/ia.py` pasa a paquete `app/ia/`, `app/acceso.py` pasa a `servicios/acceso.py` y `app/pc.py` pasa a `escritorio.py`. | Más que M: se tocan archivos de backend-ia, seguridad-datos y plataforma-entrega. | `app/ia.py` y `app/acceso.py` se mueven dos veces: H9 rehace la IA (cola, modelo de respaldo) y H6 rehace el acceso (usuarios en la base). `obsex_pc.py:37` importa `app.pc`. | Ninguna. |
| **B. Solo `main.py` y `db.py` (recomendada)** | Se crean `rutas/`, `servicios/` y `bd/`. `app/ia.py`, `app/acceso.py`, `app/pc.py`, `app/validar.py` y `app/config.py` quedan donde están, con un solo agregado público (`ia.esquema()`). | M (estimación de la hoja de ruta, sin medir). | Lo mismo que A en `main.py`, sin tocar lo que H6 y H9 van a reescribir. | Ninguna. |
| **C. Solo routers** | Un `APIRouter` por sección, sin `servicios/` ni `bd/`: el SQL queda en las rutas. | S. | Lo nuevo de H7 y H11 vuelve a mezclar SQL y reglas en las rutas; las reglas siguen sin poder probarse sin servidor. | Ninguna. |

**Sub-decisión: cómo se aplican el PIN, la sesión y "solo local".** Hoy son llamadas explícitas al principio de cada función
(`exigir_pin`, `_solo_local`). Pasarlas a `Depends` de FastAPI **cambia el orden de los errores**: hoy
`GET /api/observaciones/x/abc` sin sesión da 422 (FastAPI valida `idx: int` antes de entrar a la función, línea 607); con
`Depends`, la dependencia corre antes y daría 401. Se recomienda mantener las llamadas explícitas en H4 y evaluar `Depends`
después, con su prueba, como cambio de comportamiento (H6, cuando llegue la matriz de permisos).

## Recomendación

**B**, con estas reglas:

1. **Una sola dirección de dependencia:** `main.py` → `rutas/` → `servicios/` → `bd/`, `ia`, `acceso`, `config`. `servicios/`
   no importa `fastapi`; `bd/` no importa nada de `servicios/` ni conoce la ficha más allá de guardarla y devolverla.
2. **Errores sin HTTP en servicios:** `servicios/errores.py` define `Rechazo(codigo, detalle)`. Un solo manejador en `main.py`
   lo convierte en `JSONResponse({"detail": detalle}, status_code=codigo)`, que es el mismo cuerpo que da hoy `HTTPException`.
   Las rutas pueden seguir levantando `HTTPException` para lo que es solo HTTP (por ejemplo, `id inválido`).
3. **Mismos nombres de función en las rutas** (`estado`, `crear_registro`, `bandeja`…): la prueba de rutas compara método,
   dirección y nombre.
4. **`main.py` mantiene el orden de hoy:** `FastAPI()`, iniciar la base, CORS, `sin_cache`, el manejador de `Rechazo`, los
   routers, y `app.mount("/", StaticFiles…)` **al final**. Si el `mount` queda antes, `static/portada.jpg` taparía la ruta
   `/portada.jpg`, que también mira `datos/portada.img` (líneas 833-849).
5. **Nada de funciones con guion bajo entre módulos.** `ia._prompt_y_esquema()` se reemplaza por `ia.esquema()` (un agregado
   de una línea en `app/ia.py`, que hace backend-ia).

### Estructura

```
app/
├── main.py              FastAPI, base, middlewares, manejador de Rechazo, routers y mount. Menos de 80 líneas.
├── config.py            sin cambios, salvo VERSION y ESTATICOS (vienen de main.py)
├── rutas/
│   ├── dependencias.py  es_local, token, sesion, exigir_revisor, solo_local, origen_pedido, ID_OK
│   ├── celular.py       /api/estado, /api/registros, /api/registros/{rid}, /respuesta
│   ├── acceso.py        /api/acceso/*
│   ├── equipos.py       /api/equipos, /api/equipos/{codigo}/informe
│   ├── revision.py      /api/bandeja, /api/observaciones/*, reintentar, audio, foto, /api/export.csv
│   ├── pc.py            /api/pc/* (estado, claves, apagar, portada)
│   └── paginas.py       /revisor, /e/{codigo}, /portada.jpg
├── servicios/
│   ├── errores.py       Rechazo
│   ├── archivos.py      tipos de audio y foto, rutas y guardado en datos/, foto de fondo
│   ├── procesamiento.py procesar, reintentar_proceso, reprocesar_con_respuesta, dejar_a_mano
│   ├── registros.py     alta y respuesta desde el celular, vista del registro para el celular
│   ├── equipos.py       código de equipo, alta o corrección, informe del QR
│   ├── revision.py      bandeja, detalle, revisar, pedir reintento
│   ├── exportar.py      CSV
│   └── auditoria.py     agregar(c, tipo, actor, objeto, datos, sitio): el único punto que escribe la auditoría (ADR 0017); H7
├── bd/
│   ├── conexion.py      conexion, ahora, jd, jl (hoy app/db.py:63-77 y 96-101)
│   ├── esquema.py       migraciones numeradas (ADR 0010); reemplaza db.iniciar
│   ├── migraciones/     un archivo por migración (ADR 0010)
│   ├── registros.py     consultas de la tabla registros
│   ├── observaciones.py consultas de la tabla observaciones (y sus JOIN)
│   ├── equipos.py       consultas de la tabla equipos y EQUIPOS_DEMO
│   └── auditoria.py     INSERT en auditoria y lectura de la cabeza; solo lo importa servicios/auditoria.py (H7)
├── ia.py · acceso.py · pc.py · validar.py      sin mover (ver opción B)
└── permisos.py          matriz de permisos (ADR 0016, H6); la usa rutas/dependencias.py, no servicios/
```

### Transacciones y auditoría (agregado en la conciliación de la Ola 1, ADR 0013 y 0017)

ADR 0017 pide que cada evento de auditoría se escriba **en la misma transacción** que el cambio que audita, desde un solo
lugar. Con la dirección de dependencias de arriba queda así:

1. El servicio que cambia algo abre la transacción: `with bd.conexion.transaccion() as c:` (`BEGIN IMMEDIATE` al entrar,
   `COMMIT` al salir sin error, `ROLLBACK` con error). Las funciones de `bd/` que escriben **reciben `c`**; no abren su propia
   conexión cuando se las llama dentro de una transacción.
2. Dentro del mismo `with`, el servicio llama a `servicios.auditoria.agregar(c, ...)`. Esa función calcula `secuencia`,
   `hash_anterior` y `hash` leyendo la cabeza con la misma `c` (por eso necesita `BEGIN IMMEDIATE`: dos escrituras no pueden
   leer la misma cabeza) y llama a `bd.auditoria.insertar(c, evento)`.
3. Nadie más importa `bd.auditoria`. Una prueba busca `UPDATE auditoria`, `DELETE FROM auditoria` e `import` de `bd.auditoria`
   fuera de `servicios/auditoria.py` y falla si aparecen (ADR 0017, "No hay código").
4. Las rutas no escriben auditoría: si una ruta rechaza por permiso (`permiso.denegado`), llama a un servicio que lo hace.
5. Los servicios nuevos de la Ola 2 siguen el mismo patrón: `servicios/acciones.py`, `traspasos.py`, `recurrencia.py`,
   `subidas.py` y `ficha.py` (ADR 0012 a 0014).

`app/bd/` y no `app/datos/`: `.gitignore` ignora cualquier carpeta llamada `datos/` (`arquitectura.md`, 2.3).

### Mapa de `app/main.py` (commit `49d0b3b`)

**Cabecera y arranque (líneas 1-53)**

| Hoy | Líneas | Va a |
|---|---|---|
| imports | 6-25 | cada uno al módulo que lo usa: `csv` e `io` a `servicios/exportar.py`; `hmac` y `urlparse` a `rutas/dependencias.py`; `shutil`, `subprocess` y `sys` a `rutas/pc.py`; `time` y `json` a `servicios/`; `sqlite3` a `bd/` |
| `VERSION` | 27 | `config.VERSION` (lo usan `estado` y `pc_estado`; si H3 ya lo lee del archivo `VERSION`, se mueve esa lectura) |
| `ESTATICOS` | 28 | `config.ESTATICOS` (lo usan `_portada`, `pagina_equipo` y el `mount`) |
| `ID_OK` | 29 | `rutas/dependencias.py` |
| `EQ_OK`, `TIPOS_EQUIPO` | 30-31 | `servicios/equipos.py` |
| `MAX_AUDIO`, `MAX_FOTO` | 32-33 | `servicios/registros.py` |
| `RANGO` | 34 | `servicios/revision.py` |
| `EXT_AUDIO` | 35-36 | `servicios/archivos.py` |
| `app = FastAPI(...)`, `db.iniciar()` | 38-39 | `main.py`; `db.iniciar()` pasa a `bd.esquema.iniciar()`, en el mismo lugar (al importar) |
| CORS (`_origenes`, `add_middleware`) | 41-45 | `main.py`, mismo orden |
| `sin_cache` | 48-53 | `main.py` |

**Utilidades (56-157)**

| Hoy | Líneas | Va a |
|---|---|---|
| `_LOCALES`, `_es_local` | 58-73 | `rutas/dependencias.py` → `es_local` |
| `_token` | 76-80 | `rutas/dependencias.py` → `token` |
| `_sesion` | 83-85 | `rutas/dependencias.py` → `sesion` |
| `exigir_pin` | 88-101 | `rutas/dependencias.py`, mismo nombre (H3 lo cambia antes; renombrar a `exigir_revisor` queda para el último paso) |
| `_tipo_base` | 104-105 | `servicios/archivos.py` |
| `EXT_FOTO` | 109 | `servicios/archivos.py` |
| `NOSNIFF` | 110 | `rutas/revision.py` (es una cabecera HTTP) |
| `_ruta_datos` | 113-119 | `servicios/archivos.py` → `ruta_datos`; el `HTTPException(400)` pasa a `Rechazo(400, …)` con el mismo texto |
| `_guardar_archivo` | 122-124 | `servicios/archivos.py` → `guardar` |
| `_tipo_audio` | 127-130 | `servicios/archivos.py` → `tipo_audio` |
| `_fila` | 133-134 | `bd/registros.py` → `uno(c, rid)` |
| `_obs_de` | 137-138 | `bd/observaciones.py` → `de_registro(c, rid)` |
| `_equipo` | 141-146 | `bd/equipos.py` → `uno(c, codigo)` |
| `_codigo_equipo` | 149-151 | `servicios/equipos.py` → `normalizar_codigo` |
| `_insertar_obs` | 154-156 | `bd/observaciones.py` → `insertar` |

**Procesamiento (159-297)** → `servicios/procesamiento.py`

| Hoy | Líneas | Va a | SQL que pasa a `bd/` |
|---|---|---|---|
| `_relato_de` | 161-168 | `relato_de` | — |
| `_cargar_foto` | 171-177 | `servicios/archivos.py` → `cargar_foto` | — |
| `_transcribir_archivo` | 180-192 | `transcribir_archivo` | — |
| `procesar` | 195-225 | `procesar` | 202 (`estado='procesando'`), 209, 220 (borrar observaciones), 223-225 → `bd/registros.py` y `bd/observaciones.py` |
| `_dejar_a_mano` | 228-234 | `dejar_a_mano` | 231-234 |
| `reintentar_proceso` | 237-255 | `reintentar_proceso` | 254-255 |
| `reprocesar_con_respuesta` | 258-297 | `reprocesar_con_respuesta` | 273, 281-282, 289-290, 292-297 |

Las rutas que lanzan tareas (`bg.add_task`, líneas 368, 438 y 689) pasan la función de `servicios.procesamiento`.

**API del celular (300-439)**

| Hoy | Líneas | Ruta en | Lógica en | SQL a |
|---|---|---|---|---|
| `estado` (GET `/api/estado`) | 302-322 | `rutas/celular.py` | — | 316-320 → `bd/registros.contar_procesando` (la misma consulta de la línea 593), `contar`; `bd/observaciones.contar_por_estado`; `bd/equipos.contar` |
| `crear_registro` (POST `/api/registros`) | 325-372 | `rutas/celular.py` (formulario, lectura de archivos, 201) | `servicios/registros.recibir` (límites, duplicado, guardado de archivos, `foto_descartada`) | 342 y 362-365 → `bd/registros.insertar`; el `sqlite3.IntegrityError` (366) lo traduce `bd/` |
| `_vista_registro` | 375-396 | — | `servicios/registros.vista` | 378 (vía `bd/observaciones.de_registro`) |
| `ver_registro` (GET `/api/registros/{rid}`) | 399-407 | `rutas/celular.py` | `servicios/registros.vista` | — |
| `responder` (POST `/api/registros/{rid}/respuesta`) | 410-439 | `rutas/celular.py` | `servicios/registros.responder` | 436-437 → `bd/registros.marcar_respondido` |

**Inicio de sesión (442-505)** → `rutas/acceso.py`; la lógica sigue en `app/acceso.py` (de seguridad-datos; H6 la reescribe)

| Hoy | Líneas | Va a |
|---|---|---|
| `_origen` | 444-445 | `rutas/dependencias.py` → `origen_pedido` (H6 cambia esta función por S8) |
| `_respuesta_sesion` | 448-452 | `rutas/acceso.py` (arma la cookie: es HTTP) |
| `acceso_estado`, `acceso_definir`, `acceso_entrar`, `acceso_salir` | 455-505 | `rutas/acceso.py`, sin cambios de lógica |

**Equipos y QR (508-562)**

| Hoy | Líneas | Ruta en | Lógica en | SQL a |
|---|---|---|---|---|
| `listar_equipos` (GET `/api/equipos`) | 510-514 | `rutas/equipos.py` | — | 513 → `bd/equipos.listar` |
| `guardar_equipo` (POST `/api/equipos`) | 517-534 | `rutas/equipos.py` (`exigir_pin`, JSON) | `servicios/equipos.guardar` (validaciones con los mismos textos de 400) | 531-533 → `bd/equipos.guardar` |
| `informe_equipo` (GET `/api/equipos/{codigo}/informe`) | 537-562 | `rutas/equipos.py` | `servicios/equipos.informe` (conteos 547-560) | 543-544 → `bd/observaciones.de_equipo` |

**Revisor (565-756)**

| Hoy | Líneas | Ruta en | Lógica en | SQL a |
|---|---|---|---|---|
| `_item_bandeja`, `_puede_reintentar` | 567-582 | — | `servicios/revision.py` | — |
| `bandeja` (GET `/api/bandeja`) | 585-603 | `rutas/revision.py` | `servicios/revision.bandeja` (filtro y orden) | 589-593 → `bd/observaciones.para_bandeja`, `bd/registros.contar_procesando` |
| `detalle` (GET `/api/observaciones/{rid}/{idx}`) | 606-629 | `rutas/revision.py` | `servicios/revision.detalle` | 611, 614 → `bd/observaciones.una`, `contar_de_registro` |
| `revisar` (PUT `/api/observaciones/{rid}/{idx}`) | 632-663 | `rutas/revision.py` (JSON) | `servicios/revision.revisar` (acciones, `validar`, `aprobada` o `corregida`); usa `ia.esquema()` | 642, 648-649, 661-662 |
| `reintentar` (POST `/api/registros/{rid}/reintentar`) | 666-690 | `rutas/revision.py` (202) | `servicios/revision.pedir_reintento` | 681-683 → `bd/registros.tomar_para_reintento` (el mismo `UPDATE … NOT EXISTS`, devuelve `rowcount`) |
| `ver_audio`, `ver_foto` | 693-722 | `rutas/revision.py` (`FileResponse`, `NOSNIFF`) | `servicios/archivos.py` (ruta y tipo) | 697, 711 |
| `COLUMNAS` | 725-729 | — | `servicios/exportar.py` | — |
| `exportar` (GET `/api/export.csv`) | 732-756 | `rutas/revision.py` (`Response`, `Content-Disposition`) | `servicios/exportar.csv_observaciones` | 736-738 → `bd/observaciones.para_exportar` |

**Ojo en `exportar`:** la línea 754 antepone el carácter invisible U+FEFF (marca de orden de bytes, para que Excel lea UTF-8).
Al mover el código hay que escribirlo como `"﻿"` explícito. **Ninguna prueba de hoy lo detecta:** `prueba_api.py:247,259`
y `prueba_navegador.py:232` decodifican con `utf-8-sig`, que acepta el texto con o sin la marca. La comparación byte a byte del
paso 6 lo cubre; conviene que quede como chequeo en `prueba_api.py` (`dt.startswith(b"\xef\xbb\xbf")`).

**Aplicación de PC y foto de fondo (759-875)**

| Hoy | Líneas | Va a |
|---|---|---|
| `_solo_local` | 761-763 | `rutas/dependencias.py` → `solo_local` |
| `pc_estado`, `pc_abrir_claves`, `pc_apagar`, `pc_recargar_claves` | 766-815 | `rutas/pc.py`, sin cambios (es código de plataforma-entrega; usa `app/pc.py`) |
| `MAX_PORTADA`, `_tipo_foto`, `_portada` | 820-841 | `servicios/archivos.py` (`tipo_foto` también lo usan `crear_registro` y `ver_foto`) |
| `portada` (GET `/portada.jpg`) | 844-849 | `rutas/paginas.py` |
| `pc_portada`, `pc_portada_quitar` | 852-875 | `rutas/pc.py`; guardar y quitar el archivo en `servicios/archivos.py` |

**Páginas (878-891)**

| Hoy | Líneas | Va a |
|---|---|---|
| `revisor_redir`, `pagina_equipo` | 880-888 | `rutas/paginas.py` |
| `app.mount("/", StaticFiles…)` | 891 | `main.py`, última línea |

**`app/db.py` (101 líneas):** `conexion`, `ahora`, `jl`, `jd` → `bd/conexion.py`; `ESQUEMA`, `_columnas`, `iniciar` →
`bd/esquema.py` y la migración 0001 (ADR 0010); `EQUIPOS_DEMO` → `bd/equipos.py`. `app/db.py` se borra en el mismo paso:
nada fuera de `app/main.py` lo importa.

### Plan: pull requests chicos, suite en verde en cada uno

**Empieza cuando H0 y H3 estén fusionados** (los dos cambian `app/main.py`; H4 depende de ambos según la hoja de ruta). Cada
paso: una rama `arquitectura/h4-<paso>`, `python -m tests` entero en verde con el mismo número de chequeos que antes del paso
(más los nuevos que el paso agregue), `python -m compileall -q app`, sin cambiar ninguna ruta ni respuesta. Cada pull request
es solo movimiento de código; si aparece un arreglo, va en otro.

| # | Pull request | Qué hace | Quién | Cómo se sabe que está bien |
|---|---|---|---|---|
| 0 | Preparación | Volver a verificar este mapa contra `main` después de H0 y H3 y actualizar los números de línea en este ADR. Cerrar o rebasar toda rama abierta sobre `app/main.py`, `app/db.py` o `app/ia.py`. Agregar `tests/prueba_rutas.py`: arranca `app.main:app` en el mismo proceso, lista `(método, dirección, nombre)` de `app.routes` y lo compara con una lista fija guardada en la prueba; verifica que el `mount` sea la última. | arquitectura; la prueba la revisa calidad-pruebas | La prueba pasa contra el `main.py` de hoy. |
| 1 | `ia.esquema()` | Agregar en `app/ia.py` la función pública `esquema()` y usarla en `revisar` (línea 639 de hoy). | backend-ia | Suite en verde; `grep "_prompt_y_esquema" app/main.py` vacío. |
| 2 | `app/bd/` y migraciones | `bd/conexion.py`, `bd/esquema.py`, `bd/migraciones/m0001_*.py`; `main.py` llama a `bd.esquema.iniciar()`; se borra `app/db.py`; `tests/prueba_migraciones.py`. Es el único paso con algo nuevo visible (la tabla `migraciones` y la copia en `datos/copias/`): actualizar `docs/GUIA.md` (sección 6) y `docs/ESTADO.md`. | arquitectura y backend-ia | ADR 0010, sección "Cómo se verifica". |
| 3 | Consultas a `bd/` | Cada `c.execute` de `main.py` pasa a una función de `bd/registros.py`, `bd/observaciones.py` o `bd/equipos.py` (columna "SQL a" del mapa). `main.py` deja de importar `sqlite3`. Se puede partir en dos: lecturas y escrituras. | backend-ia, revisa arquitectura | `grep "c.execute" app/main.py` vacío; suite en verde. |
| 4 | `servicios/errores.py` y `servicios/archivos.py` | `Rechazo` y su manejador en `main.py`; tipos de archivo, rutas en `datos/`, foto de fondo. | arquitectura; revisa seguridad-datos (S1, S2 viven acá) | Suite en verde, incluidas las pruebas de foto con tipo falso de S1. |
| 5 | `servicios/procesamiento.py` | `procesar`, `dejar_a_mano`, `reintentar_proceso`, `reprocesar_con_respuesta` y sus auxiliares (con lo que haya sumado H0, como retomar al arrancar). | backend-ia, revisa arquitectura | `prueba_llamadas_externas.py`, `prueba_modelo_sin_forzar.py` y `prueba_api.py` en verde (regla 9: el camino sin herramienta obligatoria no se toca). |
| 6 | Resto de `servicios/` | `registros.py`, `equipos.py`, `revision.py`, `exportar.py`. | backend-ia, revisa arquitectura | Suite en verde; el CSV sale idéntico byte a byte (comparar `/api/export.csv` antes y después sobre la misma base de prueba). |
| 7 | `rutas/` (a) | `dependencias.py`, `celular.py`, `acceso.py`, `equipos.py`; `app.include_router` en `main.py`. | arquitectura; revisa seguridad-datos (`acceso.py`, `dependencias.py`) | `prueba_rutas.py` igual; suite en verde. |
| 8 | `rutas/` (b) | `revision.py`, `pc.py`, `paginas.py`. `main.py` queda en menos de 80 líneas. | arquitectura; revisa plataforma-entrega (`pc.py`) | `prueba_rutas.py` igual; `wc -l app/main.py` < 80; suite en verde también en la fila de Windows de la CI. |
| 9 | Cierre | Renombrar `exigir_pin` a `exigir_revisor`. Actualizar `CLAUDE.md` ("Mapa del código"), `docs/GUIA.md` (sección 6), `docs/ESTADO.md` y la tabla de dueños de `docs/propuestas/equipo-y-proceso.md` (sección 3.1): cada módulo nuevo con un solo dueño. Levantar el congelamiento de ADR 0008. | arquitectura y producto-docs | Revisión del equipo. |

Los pasos 1 y 2 pueden ir en paralelo (archivos distintos). Del 3 al 8 van de a uno, en orden: cada capa se apoya en la anterior.

**Corrección a la hoja de ruta:** H4 dice "En paralelo: H5, H7 y H8", pero H7 depende de H4 y está en el mismo carril
(servidor, `app/`). En paralelo con H4 solo van H5 (interfaz) y la parte de H8 que no toca `app/` (túnel y copias).

## Consecuencias

- **A favor:** H6, H7, H11 y H13 nacen en `servicios/` y `bd/`; las reglas de revisión y de procesamiento se pueden probar
  sin servidor; dos agentes pueden trabajar en `rutas/celular.py` y `rutas/revision.py` sin pisarse; cada módulo tiene un dueño.
- **En contra:** unas 20 líneas de importación más y saltos entre archivos para seguir una ruta. Durante H4 todo el carril
  servidor queda congelado (ADR 0008), con un tope de cuatro semanas.
- **Pendiente fuera de H4:** partir `app/ia.py` (con H9), mover `app/acceso.py` (con H6), `Depends` en lugar de llamadas
  explícitas (con H6), sacar `bd.esquema.iniciar()` del momento de importar (a un `lifespan` de FastAPI, con su prueba).

## Qué la haría cambiar

- Que H9 o H6 se cancelen o se posterguen mucho: entonces conviene partir `app/ia.py` y `app/acceso.py` en H4 (opción A).
- Que el paso 3 muestre que una capa `bd/` por tabla duplica demasiado: agrupar en `bd/consultas.py`.
- Que al terminar `main.py` no baje de 80 líneas sin trucos: revisar el límite, no esconder código.

## Dónde se ve en el código

- `app/main.py` (891 líneas en `49d0b3b`), `app/db.py` (101), `app/ia.py:23` (`_prompt_y_esquema`).
- `iniciar.py:48`, `obsex_pc.py:37` y `182`, `tests/prueba_llamadas_externas.py:100`, `herramientas/video/final.py:59`: lo único
  que se usa desde afuera.

## Cómo se verifica

- `tests/prueba_rutas.py` (nueva, paso 0): misma lista de rutas, métodos y nombres antes y después; `mount` al final.
- `python -m tests` entero en verde y con el mismo número de chequeos en cada pull request, en Ubuntu y Windows.
- Al cerrar: `app/main.py` con menos de 80 líneas; `grep -rn "import fastapi\|from fastapi" app/servicios app/bd` vacío;
  `grep -rn "\._[a-z]" app/rutas app/servicios` sin usos de funciones privadas de otro módulo.
