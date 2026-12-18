# Contratos

JSON Schema de lo que viaja entre el celular, el servidor, el modelo y los sistemas del cliente. Son la fuente de lo que
implementa la Ola 2; todos están en estado **Propuesta**, como los ADR que los explican. `prompts/esquema_respuesta.json` (la
ficha v1) **no cambia** hasta H10: ese hito copia `ficha_v2.schema.json` a `prompts/`.

| Archivo | Qué fija | ADR | Lo usa en la Ola 2 |
|---|---|---|---|
| [ficha_v2.schema.json](ficha_v2.schema.json) | Salida del pipeline de IA: cada campo con `valor`, `fuente` y `estado`; peligro inmediato; 0 a 2 aclaraciones; confianza opcional "no calibrada"; resultado `ia` o `a_mano`; campo opcional `positiva` (ADR 0025: la declara el operario o la dice el relato, sin prioridad ni urgencia; sin el campo, condición) | [0014](../decisiones/0014-contrato-del-pipeline-de-ia.md), [0025](../decisiones/0025-capacidades-de-campo.md) | backend-ia (prompt, validación, coherencia); frontend-campo (bandeja y aclaraciones) |
| [observacion_v1.schema.json](observacion_v1.schema.json) | Contrato `obsex.observacion.v1`: API de lectura, webhooks y CSV de integración, con las tres horas separadas; `positiva` opcional, igual a la de la ficha | [0015](../decisiones/0015-api-versionada.md), [0025](../decisiones/0025-capacidades-de-campo.md) | backend-ia (H21); seguridad-datos (qué sale y a quién) |
| [cola.schema.json](cola.schema.json) | Ítem de la cola del celular (IndexedDB v2): ids, huella, adjuntos con `recibidos`, espera; ítems de ronda con `secuencia` (`ronda_item`, `ronda_cierre` y la novedad como `registro`); `en_respaldo`, `usuario_al_guardar` y `vista_servidor` (ADR 0025, 5.1 a 5.3) | [0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md), [0025](../decisiones/0025-capacidades-de-campo.md) | frontend-campo (H5 y H34) |
| [cola_transiciones.json](cola_transiciones.json) y [su esquema](cola_transiciones.schema.json) | Máquina de estados de la cola: estados técnicos, transiciones y quién dispara cada una; el 405 como el 404, el portal de Wi-Fi y la ronda sin rutas; `en_respaldo` y el 413 del lote | [0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md), [0025](../decisiones/0025-capacidades-de-campo.md) | frontend-campo; producto-docs y diseno-ux completan `en_pantalla` |
| [capa.schema.json](capa.schema.json) | Acción CAPA acotada con evidencias "antes" y "después" y plazo de ejemplo rotulado | [0013](../decisiones/0013-modelo-de-datos-extendido.md) | backend-ia y frontend-campo (H11) |
| [traspaso.schema.json](traspaso.schema.json) | Traspaso de turno: lista determinística, borrador de IA rotulado, confirmación | [0013](../decisiones/0013-modelo-de-datos-extendido.md) | backend-ia y frontend-campo (H13) |
| [grupo.schema.json](grupo.schema.json) | Grupo de reportes de la misma condición: miembros con su ficha corta, las razones de la sugerencia por separado y quién decidió; urgencia = máxima de los miembros | [0020](../decisiones/0020-agrupacion-de-reportes.md) | backend-ia y frontend-campo (H28) |
| [copiloto_pregunta.schema.json](copiloto_pregunta.schema.json) y [copiloto_respuesta.schema.json](copiloto_respuesta.schema.json) | Pregunta sin sitio; respuesta con consultas tipadas, citas que salen de ellas (con su marca `[n]` en el texto y su ficha corta), cifras con su consulta y respuestas fijas | [0021](../decisiones/0021-copiloto-preguntale-a-obsex.md) | backend-ia y frontend-campo (H31) |
| [alerta_patron.schema.json](alerta_patron.schema.json) | Alerta de patrón con ejes en lista cerrada (sin personas), n, ventana y umbral de ejemplo; miembros con ficha corta; útil, no útil o descartada | [0022](../decisiones/0022-patrones-y-sugerencia-de-capa.md) | backend-ia y frontend-campo (H30) |
| [sugerencia_capa.schema.json](sugerencia_capa.schema.json) | Sugerencia de CAPA: casos verificados con su ficha corta, contención y causa raíz separadas, cada ítem citado; sin nivel ni plazo; sin IA externa, solo la lista de casos | [0022](../decisiones/0022-patrones-y-sugerencia-de-capa.md) | backend-ia y frontend-campo (H29) |
| [estado_equipo.schema.json](estado_equipo.schema.json) | Estado crítico de un equipo: movimiento del historial (vista interna, con la persona) o vigente en el QR y en la lista de equipos (vista pública: sin persona, id ni sitio, con `copia_en`); `actor.tipo` solo `usuario`; texto de hasta 200; la leyenda fija del QR de `seguridad/` | [0025](../decisiones/0025-capacidades-de-campo.md) | backend-ia y frontend-campo (H32) |
| [ronda.schema.json](ronda.schema.json) | Ronda y su parte consolidado: ítems en orden de `secuencia`, motivo en `no_accesible`, registro en `con_novedad`, visto de a uno, `faltan` con los huecos, `confidencial` siempre `false`; la novedad con el id de su registro | [0025](../decisiones/0025-capacidades-de-campo.md) | backend-ia y frontend-campo (H34) |
| [ronda_lote.schema.json](ronda_lote.schema.json) y [su respuesta](ronda_lote_respuesta.schema.json) | Lote de ítems de una ronda (hasta 50, sin sitio ni firma: los pone el servidor) y un resultado por ítem (200, 201, 400 o 409) | [0025](../decisiones/0025-capacidades-de-campo.md) | backend-ia y frontend-campo (H34) |
| [webhook_evento.schema.json](webhook_evento.schema.json) | Cuerpo de un webhook (Standard Webhooks): seis eventos en español sobre lo revisado, sin evento de urgencia ni de lo pendiente; lo mínimo, sin relato ni nombres; `texto` solo con `incluye_texto`; confidencial con la fecha sola | [0027](../decisiones/0027-integraciones-y-avisos.md) | backend-ia (H21) |
| [destino.schema.json](destino.schema.json) | Webhook, Teams o correo, de eventos o de avisos de un escalón; apagado y sin simulado de entrada; secretos en `.env`, por nombre; encendido con el aviso T5 al día | [0027](../decisiones/0027-integraciones-y-avisos.md) | backend-ia (H12 y H21); la matriz, seguridad-datos (ADR 0028) |
| [regla_aviso.schema.json](regla_aviso.schema.json) | Regla de aviso de un sitio: ficha crítica sin acción, CAPA crítica vencida (tres escalones) o resumen por turno; solo `datos_final`; silencio, tope y agrupación; turnos en hora local con el desfase fijo del sitio | [0027](../decisiones/0027-integraciones-y-avisos.md) | backend-ia (H12) |
| [entrega.schema.json](entrega.schema.json) | Registro de una entrega: estado e intentos con status, duración, error corto y el sha256 del cuerpo; sin cuerpo, URL ni respuesta | [0027](../decisiones/0027-integraciones-y-avisos.md) | backend-ia (H21) |
| `seguridad/` | Auditoría, sesiones y claves | — | **Es de seguridad-datos.** Este README no la describe |

La **ficha corta** (id, sitio, equipo, lugar, fecha, resumen de hasta 120 caracteres, tipo, prioridad, si está revisada y si es
simulada) es la misma en grupo, copiloto, alerta y sugerencia (ADR 0020, sección 8). No tiene dónde poner nombres de personas:
`additionalProperties: false` rechaza un `reportante` o un `revisor`, y cada uno de esos contratos tiene un ejemplo inválido que lo
prueba.

Los ejemplos están en `ejemplos/<nombre>/`: `valido_*.json` (al menos dos por contrato; para la máquina de la cola, el archivo
real), `invalido_N.json` (fallan el esquema) e `invalido_coherencia*.json` (pasan el esquema y los frena el chequeo de coherencia,
para mostrar qué reglas no puede decir un esquema; por ejemplo, una respuesta del copiloto con una cita que no salió de ninguna
consulta). Personas, equipos y relatos son ficticios (regla 7); los ejemplos de equipos
son los de `app/bd/equipos.py` (`EQUIPOS_DEMO`).

## Cómo se comprueban

```bash
python docs/contratos/comprobar.py
```

Usa `app/validar.py` (el validador del proyecto, sin dependencias) y la biblioteca estándar. No importa `app.bd` ni
`app.config`, así que no lee `.env`. Comprueba:

1. que cada esquema use solo palabras que entiende `app/validar.py`;
2. que los ejemplos válidos pasen el esquema y la coherencia, y que los inválidos fallen;
3. que la máquina de la cola no tenga estados sin entrada, sin salida ni que atrapen (desde todos se llega a `fin`), y que el
   estado crítico (ADR 0025) y el QR de `seguridad/` (ADR 0026) tengan la misma leyenda, los mismos tipos y el mismo tope del
   texto;
4. que las ocho migraciones escritas en el ADR 0013 (0002 a 0004, 0006, 0007, 0009, 0011 y 0012 del orden único de la Ola 2)
   suban sobre el esquema de hoy, que sus `CHECK` y triggers rechacen lo que tienen que rechazar (incluidos `UPDATE`, `DELETE` e
   `INSERT OR REPLACE` en `auditoria`, y un evento fuera de cadena), que la cadena de ejemplo de `seguridad/ejemplos/` entre
   entera, y que al bajarlas el esquema quede igual;
5. que las migraciones 0015 a 0017 de las capacidades de campo (ADR 0025) suban después de las del ADR 0013 y bajen: que el
   historial del estado crítico no se edite ni se borre y no acepte un rol que no sea supervisor o analista (ni la IA), ni
   poner uno vigente, ni un texto de más de 200 caracteres; que una positiva no la marque la IA ni tenga serie ni CAPA; que un ítem de ronda tenga secuencia única
   desde 1, motivo si es `no_accesible`, registro si es `con_novedad` (con su mismo id), el sitio de su ronda, y que se
   marque visto una sola vez y nunca si es una novedad; que la firma, la persona y el sitio de una ronda no cambien después
   del primer pedido;
6. que las migraciones 0020 a 0024 de la IA proactiva (ADR 0020 a 0022) suban
   después y bajen: que FTS5
   encuentre sin tildes, que no se pueda vincular sin una persona, ni a dos grupos, ni entre sitios (al insertar y al vincular),
   que una sugerencia de la IA sin razones y desvincular sin motivo se rechacen, que una alerta bajo el umbral o repetida se
   rechace, que marcarla útil o no útil pida quién y cuándo, y que una sugerencia "sin antecedentes" no traiga ítems; y que la
   recurrencia (migración 0012) quede por serie, con el umbral y sin duplicados;
7. que las migraciones 0010, 0013 y 0026 de integraciones y avisos (ADR 0027) suban en su lugar del orden y bajen: que una
   regla sobre `datos_ia`, sobre lo pendiente o que escala la prioridad alta se rechace; que cada sitio tenga su desfase
   fijo; que un escalón se cree una sola vez y vaya a quien le toca; que un aviso solo se marque visto, una vez, sin cambiar
   su salida, y que su SQL no toque acciones ni observaciones; que no haya eventos de lo pendiente ni de `peligro_inmediato`
   y que el cuerpo guardado no lleve texto; que la base no guarde secretos, ni Teams lleve texto, ni `incluye_texto` lo
   apruebe la misma persona, ni se encienda un destino sin el aviso T5; que lo simulado hacia un destino que no lo acepta, o
   que no existe, solo entre bloqueado, sin depender de las claves foráneas; que la toma lleve `tomada_por` y la instancia
   que la perdió no anote; que el registro de intentos pida el hash y solo agregue; que no se borre lo que está en vuelo; y
   que una importación no dé de alta un código de otro sitio, no dé de baja y se aplique una sola vez.

## Límites del validador (anotados)

`app/validar.py` entiende `type`, `enum`, `required`, `properties`, `additionalProperties: false`, `items`, `maxItems` y
`maxLength`, e **ignora en silencio** cualquier otra palabra. Por eso estos esquemas no usan otras. Lo que no se puede decir con
esas palabras queda en la descripción del campo y, cuando importa, en una función de coherencia de `comprobar.py`:

| Regla | Dónde se verifica |
|---|---|
| `fuente` y `estado` coinciden (relato o declarado ⇒ dicho; foto o deducido ⇒ deducido; nulo ⇒ faltante) y `valor` es nulo solo si falta | `coherencia_ficha` y `coherencia_observacion_v1` |
| Una aclaración apunta a una observación que existe y a un campo faltante o deducido; una ficha "a mano" no tiene aclaraciones | `coherencia_ficha` |
| `faltantes` e `inferido` del contrato v1 coinciden con la ficha; `id` = `{registro_id}:{idx}` | `coherencia_observacion_v1` |
| Positiva: la declara el operario o la dice el relato (no se deduce); sin prioridad, potencial de daño, riesgo ni urgencia; esos campos no cuentan como faltantes; `positiva` del contrato v1 igual a la de la ficha; no se resuelve | `coherencia_ficha` y `coherencia_observacion_v1` (y en la base: `CHECK` y triggers de la migración 0016) |
| Estado crítico: la vista pública sin persona, ids ni sitio, solo lo vigente y con `copia_en`; la interna con id, sitio y persona; poner pide texto | `coherencia_estado_equipo` (y en la base: triggers de la migración 0015) |
| Ronda: secuencias únicas desde 1 y en orden; motivo solo en `no_accesible`; registro solo en `con_novedad`, con su mismo id, que no se marca visto; `faltan` = los huecos | `coherencia_ronda` (y en la base: `CHECK` y triggers de la migración 0017) |
| Cola: un `ronda_item` lleva ronda, secuencia, equipo y cómo se identificó, sin adjuntos; la novedad va como `registro`; el cierre lleva `items_declarados`; `en_respaldo` solo para registros y aclaraciones sin enviar; con sesión, con nombre; `vista_servidor` solo en un registro, y un urgente con su motivo; un ítem de ronda nunca por la ruta vieja | `coherencia_cola` |
| Lote de ronda: al menos un ítem, en orden de secuencia, sin ids repetidos; motivo solo en `no_accesible`. Respuesta: un resultado por ítem; error solo y siempre en 400 y 409 | `coherencia_ronda_lote`, `coherencia_ronda_lote_respuesta` |
| Webhook: el tipo dice el objeto y el estado; una acción lleva nivel, vencimiento y su observación; `texto` solo con `incluye_texto`; un confidencial sin texto y con la fecha sola | `coherencia_webhook_evento` (y en la base: `CHECK` de la migración 0013) |
| Destino: cada tipo con lo suyo; `ref_secreto` y `ref_url` son nombres `OBSEX_…`; URL `https` sin usuario ni clave; el texto solo en un webhook y con dos personas; el jefe de sitio con Teams o dirección; encendido con el aviso T5 | `coherencia_destino` (y en la base: `CHECK` de la migración 0013) |
| Regla de aviso: escala solo lo crítico, en tres escalones en orden (analista, supervisora, jefe de sitio) y horas crecientes; el resumen va por turno y no escala; turnos HH:MM; desfase del sitio entre -720 y 840 minutos | `coherencia_regla_aviso` (y en la base: `CHECK` de la migración 0010) |
| Entrega: de un evento o de un aviso; intentos numerados con sha256; entregada solo con un 2xx al final; pendiente con su próximo intento (una bloqueada puede tener intentos: el destino dejó de aceptar lo simulado) | `coherencia_entrega` (y en la base: `CHECK` y triggers de la migración 0013) |
| Cierre con evidencia "después"; quien cierra no verifica; rechazo o anulación con motivo | `coherencia_capa` (y en la base: `CHECK` y trigger del ADR 0013) |
| Traspaso confirmado con quién y cuándo; el borrador solo cita ids de la lista | `coherencia_traspaso` |
| Grupo: urgencia = máxima de los miembros; vincular con persona; puntaje = suma de las razones; razones contra otro miembro; ficha del mismo sitio | `coherencia_grupo` (y en la base: `CHECK` y triggers de la migración 0016) |
| Copiloto: cada cita sale de una consulta de esta pregunta; cada `[n]` está donde dice su cita y no hay `[n]` sin cita; cifras = consultas; respuestas fijas sin citas | `coherencia_copiloto` |
| Alerta: n = miembros; miembros del sitio, revisados, reales, en la ventana y del eje; útil, no útil o descartada con quién y cuándo | `coherencia_alerta` |
| Sugerencia: cada ítem cita un caso de la lista; "sin antecedentes" vacía; sin IA externa, casos sin ítems y con su rótulo | `coherencia_sugerencia` |
| Rangos (`confianza.valor` entre 0 y 1), formatos de fecha y de UUID, `minItems` | **no se verifican todavía**: H10 suma `minimum`, `maximum`, `pattern`, `minItems` y `const` a `app/validar.py` |

Cuando H10 extienda el validador, estos esquemas pueden sumar esas palabras; hasta entonces, sumarlas haría creer que se
verifican cuando no.
