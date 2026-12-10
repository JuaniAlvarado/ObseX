# 0017. Auditoría de solo agregado, encadenada por hash

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el dueño del producto (retención, con el abogado); seguridad-datos implementa en H7 con backend-ia
- **Origen:** `docs/propuestas/plataforma-y-seguridad.md` (S12, punto 2.5), `docs/propuestas/enterprise/roadmap.md` (H7),
  `docs/investigacion/normativa.md` (Res. 905/2015 inc. 16; norma de contratistas 4.1.2 y 4.8.3; guía de IA de la AAIP; Ley 25.326),
  reglas 2, 3 y 6 de `CLAUDE.md`
- **Contrato:** `docs/contratos/seguridad/evento_auditoria.schema.json`, ejemplos en `docs/contratos/seguridad/ejemplos/`,
  verificador de referencia `docs/contratos/seguridad/verificar_auditoria.py`

## Contexto

Aprobar o corregir pisa `datos_final`, `estado`, `revisado_en` y `revisor` (`app/main.py`, función `revisar`; S12): no queda
historia. La normativa pide documentar con fecha y hora las acciones del responsable (Res. 905/2015, inc. 16) y un registro de
auditoría con revisión regular (norma de contratistas, 4.1.2); la guía de IA de la AAIP marca la falta de trazabilidad como
riesgo. La regla 2 ya guarda `datos_ia` y `datos_final`, pero no quién cambió qué ni cuándo.

Límite honesto (roadmap, H7): quien tiene el archivo de la base puede reescribir todo. Una tabla en SQLite promete
**detección** de cambios, no inmutabilidad. Para que la detección valga hay que guardar fuera de la base un valor que el
atacante no pueda recalcular sin que se note: el "ancla".

## Opciones

| | Costo | Qué detecta | Dependencias |
|---|---|---|---|
| 1. Tabla simple con triggers que abortan UPDATE y DELETE | Bajo | Cambios desde la aplicación; nada si se edita el archivo | Ninguna |
| 2. **1 + cadena de hashes SHA-256 + anclas externas** | Bajo | Cualquier cambio, borrado o inserción en el medio; reescritura completa si se compara con un ancla | Ninguna (`hashlib`, `json`) |
| 3. 2 + HMAC con una clave fuera de `datos/` | Medio | Lo mismo, y la reescritura completa sin ancla si el atacante no tiene la clave | Ninguna (`hmac`); la clave en `.env` (regla 6) |
| 4. Servicio externo de sellado de tiempo o registro inmutable en la nube | Alto | Todo, con prueba ante terceros | Proveedor y red (choca con la regla 3) |

## Recomendación

**Opción 2 ahora, con la 3 preparada** (el campo `sello` existe en el esquema y queda vacío hasta que el dueño decida).

### Tabla `auditoria` (pedido a arquitectura, ADR 0013)

Una fila por evento, columnas iguales a los campos del esquema: `secuencia` (entero, sin huecos, desde 1), `id` (UUID),
`momento` (hora del servidor, UTC, ISO 8601 con `Z`), `tipo`, `actor` y `objeto` (JSON), `sitio`, `datos` (JSON),
`hash_anterior`, `hash`, `sello`, `version_esquema`. Triggers `BEFORE UPDATE` y `BEFORE DELETE` que hacen `RAISE(ABORT, ...)`.
Un solo punto de escritura: `app/servicios/auditoria.py`, función `agregar(tipo, actor, objeto, datos, sitio)`, que corre
**en la misma transacción** que el cambio que audita (si el cambio no se guarda, el evento tampoco, y al revés).

### Eventos

| Tipo | Cuándo | `datos` |
|---|---|---|
| `sistema.arranque` | Al iniciar el servidor | `version_app`; es el primer evento de cada arranque y fija la cabeza al arrancar |
| `registro.recibido` | Alta nueva (no en un reenvío duplicado) | `creado_cliente` (la hora del celular), `recibido_servidor`, `desfase_s`, `con_audio`, `con_foto`, `foto_descartada`, `hash_audio`, `hash_foto`, `firma` (`sesion`, `dispositivo` o `declarado`) |
| `ia.transcripcion` | Termina la voz a texto | `modo` (`real` o `simulado`), `modelo`, `resultado` (`ok` o `error`), `error_clase`, `duracion_ms` |
| `ia.propuesta` | La IA devuelve una ficha válida (también tras repregunta o reintento) | `version_ficha`, `origen_version` (`ia`, `ia_repregunta`, `ia_reintento`), `modo`, `modelo`, `hash_ficha`, `faltantes`, `inferido`, `con_repregunta` |
| `ia.pase_a_mano` | La ficha no valida o falla el servicio | `error_clase`, `motivo` (texto del sistema, sin relato) |
| `registro.respuesta` | El celular responde la repregunta | `con_audio`, `hash_respuesta` |
| `observacion.editada` | El revisor guarda cambios (antes de aprobar o al corregir) | `version_ficha`, `campos`: lista de `{campo, hash_antes, hash_despues}` |
| `observacion.aprobada` | Aprobar sin cambios | `estado_antes`, `estado_despues`, `version_ficha`, `hash_ficha`, `rol_firma` |
| `observacion.corregida` | Aprobar con cambios | igual, más `campos` |
| `observacion.descartada` | Descartar | `estado_antes`, `motivo` |
| `observacion.resuelta` | Cierre de la acción correctiva (CAPA) | `estado_antes`, `resuelta_en`, `motivo` opcional |
| `observacion.reabierta` | Reabrir | `resuelta_en_anterior`, `motivo` (obligatorio) |
| `registro.reintentado` | Botón Reintentar | `estado_antes` |
| `evidencia.vista` | Se emite una URL firmada (ADR 0018) | `evidencia` (`audio` o `foto`), `vence` |
| `exportacion.generada` | CSV o exportación | `filtro`, `filas`, `hash_archivo` |
| `acceso.ingreso`, `acceso.ingreso_fallido`, `acceso.bloqueo`, `acceso.salida`, `acceso.pin_fallido` | Inicio de sesión y PIN | `origen` va en `actor`; `intentos` en el bloqueo |
| `usuario.creado`, `usuario.rol_cambiado`, `usuario.sitios_cambiados`, `usuario.desactivado` | Administración | `rol_antes`, `rol_despues`, `sitios_antes`, `sitios_despues` |
| `dispositivo.alta`, `dispositivo.revocado` | Credencial de dispositivo (H6) | `motivo` |
| `equipo.guardado` | Alta o cambio de equipo | `campos` |
| `config.cambiada` | Recargar claves, cambiar la portada | `claves_cambiadas`: **solo nombres**, nunca valores (regla 6) |
| `permiso.denegado` | Una ruta rechaza por rol o sitio | `accion` |
| `auditoria.verificada` | Alguien corre la verificación | `resultado`, `filas`, `primera_rota`, `cabeza` |

Las dos horas del registro (normativa, §"Qué implica", punto 4) quedan las dos en `registro.recibido`: la del celular, que el
servidor **no** puede garantizar (el reloj del teléfono puede estar mal), y la del servidor, que es la que vale para la
cadena. Un `desfase_s` mayor a 24 h o negativo se muestra al revisor; no se corrige.

### Qué datos personales guarda (minimización, Ley 25.326 art. 4)

- **Actor:** `id` del usuario o del dispositivo (no el correo ni el nombre: se resuelven en la tabla `usuarios`), el `rol` con
  el que actuó y el `origen` (IP) **solo** en los eventos `acceso.*` y `permiso.denegado`.
- **Nunca:** el relato, la transcripción, el texto de la respuesta, el audio, la foto, contraseñas, PIN, tokens ni claves. Las
  diferencias de una edición se guardan como **hash** de antes y después por campo; el texto completo vive en `versiones_ficha`
  (H7), que sí tiene contenido y sigue la retención de los registros.
- Así la auditoría puede conservarse más tiempo que el contenido: al vencer un registro se borran su relato y su evidencia, y
  los eventos quedan, con hashes que ya no se pueden reconstruir.
- Si una persona pide la supresión de sus datos, se anonimiza su fila en `usuarios`; los eventos conservan el `id`
  (seudónimo) y la cadena no se rompe.

### Retención

**Recomendación (a confirmar con el abogado, normativa §"Riesgos", plazo de prescripción):** la auditoría se conserva mientras
exista la instalación y como mínimo **5 años**, que cubre con margen los 2 años de prescripción de la LRT y del CCyC (art. 2562
inc. b) y el ciclo de certificación de ISO 45001. No se purga desde la aplicación: no hay ruta para hacerlo. Si un cliente
exige purgar, se hace fuera de la aplicación, sobre una copia, con un evento `auditoria.recorte` al principio de la cadena nueva
que guarda la cabeza de la cadena recortada (procedimiento a escribir si el dueño lo pide; no está en este ADR).

### Integridad: cadena de hashes

- **Forma canónica de un evento:** el objeto con todos los campos del esquema **salvo `hash` y `sello`**, serializado con
  `json.dumps(evento, ensure_ascii=False, sort_keys=True, separators=(",", ":"))` y codificado en UTF-8.
- `hash = sha256(forma_canonica).hexdigest()` (64 caracteres hexadecimales en minúscula).
- `hash_anterior` del evento con `secuencia = 1` es `"0" * 64`; el de los demás es el `hash` del evento con la secuencia anterior.
- `sello` (opción 3, apagada): `hmac.new(clave, hash.encode(), "sha256").hexdigest()` con `AUDITORIA_CLAVE` del `.env`.
- **Anclas:** la cabeza (último `hash` y su `secuencia`) se copia fuera de la base en cuatro lugares: al pie de cada exportación
  CSV, en el nombre del archivo de cada copia diaria (H8), en la pantalla de la aplicación de PC y en la respuesta de
  `GET /api/auditoria/verificar`. Quien guarda cualquiera de esas cabezas puede comprobar después que la cadena siguió desde ahí
  sin reescribirse.

### Procedimiento de verificación, paso a paso

Lo hace `GET /api/auditoria/verificar` (Analista HSE o Administrador) y, sin la aplicación, `verificar_auditoria.py` sobre una
exportación en JSON Lines (un evento por línea, ordenados por `secuencia`):

1. Leer los eventos en orden de `secuencia`. Si la primera no es 1, o alguna no es la anterior + 1, la cadena está **rota en esa
   secuencia** (motivo: `hueco` o `orden`): falta o sobra una fila.
2. Para cada evento, validar su forma con `evento_auditoria.schema.json` (`app/validar.py`). Si no valida: rota, motivo `forma`.
3. Comparar su `hash_anterior` con el `hash` del evento previo (o con `"0" * 64` en el primero). Si difiere: rota, motivo
   `enlace` (se insertó, borró o reordenó una fila).
4. Recalcular el hash con la forma canónica y compararlo con `hash`. Si difiere: rota, motivo `contenido` (se editó la fila).
5. Si `AUDITORIA_CLAVE` está definida y el evento tiene `sello`, recalcular el HMAC y comparar con `hmac.compare_digest`. Si
   difiere: rota, motivo `sello`.
6. Al terminar sin errores, informar `{"ok": true, "filas": N, "cabeza": {"secuencia": N, "hash": "..."}}`. Con error, informar
   `{"ok": false, "primera_rota": secuencia, "motivo": "..."}` y **no seguir**: después del primer error nada es confiable.
7. Comparar la cabeza con las anclas guardadas fuera (paso manual o del informe semanal): para cada ancla `(s, h)`, el evento
   con secuencia `s` tiene que tener hash `h`. Si no, la cadena se **reescribió entera** desde antes de `s`, aunque los pasos 1 a 6
   den bien.
8. Registrar el resultado como evento `auditoria.verificada` (que a su vez queda en la cadena).

### Nadie la edita ni la borra desde la aplicación

1. **No hay ruta:** la matriz (ADR 0016) no tiene ninguna acción de edición o borrado de la auditoría, y el esquema de la matriz
   no la admite (`additionalProperties: false`). `GET /api/auditoria` y `GET /api/auditoria/verificar` son de solo lectura.
2. **No hay código:** la única escritura es `INSERT` en `app/servicios/auditoria.py`. Una prueba busca en `app/` las cadenas
   `UPDATE auditoria` y `DELETE FROM auditoria` y falla si aparecen.
3. **La base lo impide:** los triggers abortan `UPDATE` y `DELETE` sobre `auditoria`, también para el Administrador y para el
   propio código (H7: "`UPDATE auditoria` da error").
4. **Y si igual pasa, se nota:** cualquier cambio hecho fuera de la aplicación (abriendo el archivo) lo detecta la
   verificación (pasos 3 y 4), y una reescritura completa la detectan las anclas (paso 7).

## Consecuencias

- Se gana: trazabilidad de nivel 905/2015 (persona, fecha y hora, qué cambió), la comparación propuesta de la IA contra decisión
  humana (regla 2) y una auditoría que se puede mostrar a la operadora sin entregar datos personales.
- Se pierde: cada escritura importante suma una fila y un hash (costo despreciable en SQLite); la cadena serializa las
  escrituras de auditoría (una a la vez, con la transacción de SQLite).
- No promete inmutabilidad frente a quien controla el disco y todas las anclas. Se dice así en la documentación comercial.
- Pendiente: el procedimiento de recorte, el informe semanal con la cabeza y la decisión sobre `AUDITORIA_CLAVE`.

## Qué la haría cambiar

- Un cliente que exija sellado de tiempo de un tercero (opción 4) o retención distinta.
- Volumen: si la cadena única se vuelve un cuello de botella (no esperado en una PC con un sitio), cadenas por sitio.

## Dónde se ve en el código

Hoy, nada (S12 abierto). En H7: migración de `auditoria` con triggers (arquitectura, ADR 0010 y 0013), `app/servicios/auditoria.py`,
llamadas desde alta, IA, revisión, acceso y PC, y `GET /api/auditoria/verificar`.

## Cómo se verifica

- `python docs/contratos/seguridad/comprobar.py`: los ejemplos de eventos validan (o fallan, los inválidos) con `app/validar.py`,
  y `verificar_auditoria.py` da bien la cadena de ejemplo y encuentra la primera rota en la cadena alterada.
- En H7: `prueba_api.py` con `UPDATE auditoria` que da error, una fila alterada que `verificar` informa como la primera rota, y
  los casos negativos de `docs/contratos/seguridad/casos-negativos.md`.
