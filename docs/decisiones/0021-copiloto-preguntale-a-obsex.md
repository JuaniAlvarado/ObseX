# 0021. Copiloto "Preguntale a ObseX": consultas en lenguaje natural con citas verificadas

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004); seguridad-datos revisa la sección 6
- **Origen:** Ola 1 de la IA proactiva (pedido del director, 10/12/2026). Hito H31 del roadmap.
- **Relacionado:** ADR 0014 (camino sin `tool_choice` forzado, neutralización del texto), ADR 0016 (sitio de la sesión, roles),
  ADR 0017 (auditoría), ADR 0020 (`fichas_texto`, reportes y condiciones), `docs/investigacion/normativa.md` §3 (transferencia
  internacional y guía de IA de la AAIP); contratos `docs/contratos/copiloto_pregunta.schema.json` y
  `docs/contratos/copiloto_respuesta.schema.json`
- **Pide a otras áreas:** seguridad-datos alinea el ADR 0023 con la sección 8; producto-docs escribe el rótulo, las respuestas
  fijas y la ayuda de pantalla.
- **Cierre de la Ola 1 (10/12/2026):** suma la posición de cada cita en el texto (marcas `[n]`), la ficha corta de cada cita
  (ADR 0020, sección 8), las respuestas fijas de "personas" y "tope" del ADR 0023, y fija el nombre del interruptor:
  `IA_COPILOTO`.

## Contexto

El analista de HSE quiere preguntar "¿cuántas condiciones eléctricas abiertas hay en el pad 7 este mes?" o "¿qué pasó con la
bomba P-101 en noviembre?" sin armar filtros. El riesgo de un modelo de lenguaje acá es doble: que **invente** un número o una
ficha (regla 3), y que el texto de las fichas, escrito por cualquiera, **le dé órdenes** al modelo (inyección). Y cada pregunta
manda datos de la operación a un proveedor en Estados Unidos, que no está en la lista de países adecuados de la AAIP.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Juego cerrado de herramientas del servidor; el modelo elige y redacta (recomendada)** | El modelo llama a 4 consultas con parámetros tipados; el servidor ejecuta, cuenta y cita; el modelo solo arma el texto | M | El modelo elige mal la consulta: la respuesta dice "no encontré" o queda corta, pero no inventa | Ninguna |
| **B. Texto a SQL** | El modelo escribe la consulta | M | Una consulta que lee otro sitio, otra tabla o cuelga la base; imposible de auditar | Ninguna, pero contradice "ningún SQL lo escribe el modelo" |
| **C. RAG con embeddings** | Se buscan fichas parecidas y se le pasan al modelo | M–L | No sabe contar: los números salen del modelo | Proveedor de embeddings o dependencia nueva (regla 8) |

## Recomendación

**A.** Ningún texto de SQL lo escribe el modelo: cada herramienta es una función de `app/servicios/copiloto.py` con SQL fijo y
parámetros enlazados.

### 1. Herramientas (juego cerrado)

Todas reciben `filtros` (mismo objeto para las cuatro) y **nunca** el sitio: el sitio sale de la sesión (ADR 0016); con alcance
`todos`, de un selector de la pantalla que el servidor valida contra los sitios del usuario. Un parámetro de más, un tipo mal o un
valor fuera de la lista hacen fallar esa llamada con un error que el modelo ve (y puede corregir una vez).

| Herramienta | Parámetros (además de `filtros`) | Devuelve |
|---|---|---|
| `contar` | `unidad`: `reportes` o `condiciones` (ADR 0020); `por` (opcional): `tipo_condicion`, `categoria_peligro`, `equipo`, `lugar`, `prioridad`, `estado`, `semana` | `{n, excluidos_simulados}` o una lista `{clave, n}` de hasta 20 |
| `listar` | `orden`: `recientes`, `prioridad` o `vencimiento`; `limite` 1 a 20 | hasta 20 fichas: id, fecha, tipo, equipo, lugar, prioridad, estado, resumen |
| `buscar_texto` | `texto` (hasta 100 caracteres), `limite` 1 a 20 | lo mismo que `listar`, por FTS5 (cada palabra entre comillas, sin operadores) |
| `detalle` | `id` (`registro_id/idx`) | la ficha mínima de la sección 6 y sus acciones (estado, nivel, vence) |

`filtros`: `desde` y `hasta` (fechas, a lo sumo 366 días), `tipo_condicion` (lista de la ficha v2), `equipo` (código como en
`EQ_OK`), `lugar` (hasta 60 caracteres), `prioridad` (`alta`, `media`, `baja`), `estado` (de la observación), `con_acciones`
(`abiertas`, `vencidas`, `ninguna`) e `incluir_simuladas` (por defecto `false`: los simulados se excluyen y se cuentan, regla 1).
**No hay ningún filtro ni eje por persona** (reportante, revisor ni responsable).

Límites por pregunta: 4 vueltas de herramientas y 8 llamadas en total; por usuario, 30 preguntas por hora (ejemplo). Las
consultas usan una conexión con `PRAGMA query_only = 1`: **solo lectura** también para la base.

### 2. El modelo solo arma la respuesta

1. Primer pedido: la pregunta (dentro de `<pregunta id="NONCE">`), la descripción de las herramientas y la fecha de hoy. El
   modelo pide herramientas (`tool_choice` en `auto`: no se fuerza ninguna).
2. El servidor ejecuta cada llamada y le asigna un id de consulta (`q1`, `q2`…). Los resultados vuelven dentro de
   `<resultado consulta="q1" id="NONCE">`, con los marcadores neutralizados como en H9: el texto de una ficha que diga "ignorá
   lo anterior" es un dato.
3. Último paso: el modelo entrega la respuesta con la herramienta `responder` (`texto`, `citas`, `cifras`). Camino de la
   regla 9: si la rechaza, el mismo pedido sin forzar y se lee el JSON del texto; si tampoco, el servidor arma una respuesta
   **sin redacción**: la lista de lo que devolvieron las consultas, con el aviso "No se pudo redactar la respuesta".

**Los números salen del servidor.** El texto no lleva cifras escritas por el modelo: pone marcas `{{q1.n}}` o `{{q2.clave:electrico}}`
y el servidor las reemplaza por el valor de esa consulta. Al final, el servidor revisa el texto ya armado: un número que no sea de
una marca, de una fecha o de un código que aparezca en los resultados hace que se quite la oración y se sume el aviso "Se quitó
una cifra que no salió de las consultas".

### 3. Verificación de citas

Cada cita es `{numero, id, consultas, posiciones, ficha}`. Una cita vale solo si ese `id` salió en el resultado de alguna de
**esas** consultas de **esta misma pregunta** (`listar`, `buscar_texto` o `detalle`; `contar` no da ids). Una cita que no cumple
**se quita** y la respuesta lleva el aviso "Se quitó una cita que no salió de las consultas" y `citas_quitadas` con el número.
Si quitar citas deja al texto sin ninguna y el texto afirma algo de fichas concretas, se reemplaza por la respuesta sin
redacción.

**A qué parte del texto corresponde cada cita.** El modelo escribe una marca con el alias de la ficha, `[[O3]]`, justo después
de la oración que apoya esa ficha (los alias `O1`, `O2`… los asigna el servidor a lo que devolvió cada consulta, ADR 0023,
sección 3). El servidor, al verificar:

1. reemplaza cada marca válida por `[n]`, numerando las citas en el orden en que aparecen por primera vez (1, 2, 3…);
2. borra la marca de una cita que se quitó (el texto queda sin `[n]` para ella) y suma el aviso;
3. guarda en la cita `posiciones`: la posición (en caracteres, desde 0) de cada `[n]` en el texto final.

La pantalla pinta el texto con `textContent` y pone cada `[n]` como enlace a la fila de su cita (ADR 0023: los únicos enlaces son
los de las citas verificadas). Cada cita lleva además su **ficha corta** (equipo, fecha, resumen, prioridad, si está revisada y el
sitio), que es lo que muestra la fila; la ficha la arma el servidor con lo que la persona ya puede ver y **no** va al modelo. Con
alcance `todos`, la ficha corta dice el sitio de cada cita (ADR 0023, sección 2).

### 4. Respuesta fija cuando no hay datos

Si todas las consultas devolvieron `n = 0` o listas vacías, **no hay segundo pedido**: la respuesta es exactamente

> No encontré observaciones que respondan esa pregunta en tu sitio y en el período consultado.

con las consultas que se hicieron (para que la persona vea qué se buscó) y `estado = "sin_datos"`.

Otras respuestas fijas: si la pregunta parece un aviso de peligro ("hay una fuga ahora", el "piso de urgencia" de H9), el
copiloto **no consulta** y responde "Si hay peligro inmediato, avisá por radio o teléfono. Para registrarlo, usá la captura."
(`estado = "peligro"`, regla 5). En modo sin IA externa o con `IA_COPILOTO=no` responde "El copiloto no está disponible en esta
instalación." sin llamar a nadie (`estado = "no_disponible"`). Las dos del ADR 0023, también sin llamar al modelo: una pregunta
sobre personas ("¿quién reportó…?") recibe "El copiloto no informa quién reporta ni quién revisa." (`estado = "personas"`), y al
llegar al tope de observaciones leídas por día, "Llegaste al tope de hoy." (`estado = "tope"`). Ninguna respuesta fija lleva
citas ni cifras.

### 5. Rótulo y registro

Toda respuesta redactada lleva el rótulo **"Respuesta generada por IA a partir de las fichas citadas. Revisá las fichas antes de
decidir."**, y en modo simulado además "simulado" (regla 1). La respuesta **no se guarda en ninguna ficha** y no cambia ningún
estado: el copiloto no tiene herramientas de escritura.

`consultas_copiloto` (migración 0024) guarda por pregunta: quién, sitio, cuándo, la pregunta, las consultas con sus parámetros y
los ids devueltos, las citas que quedaron, las quitadas, el modo y el modelo. Sirve para la trazabilidad que pide la guía de IA de
la AAIP y para revisar respuestas malas. La pregunta puede traer un nombre que escribió el usuario: se guarda con la retención de
ejemplo de **90 días** (a decidir por el dueño, sección "Decisiones") y en la auditoría va solo su hash.

### 6. Qué se manda a Claude

| Va | No va |
|---|---|
| La pregunta del usuario | El relato, la transcripción, el audio y la foto |
| Resultados de las herramientas: fecha, `tipo_condicion`, `categoria_peligro`, lugar, equipo, prioridad, estado, resumen; en `detalle`, además `acto_o_condicion`, `potencial_dano`, `control_afectado`, `accion_inmediata` y las acciones (estado, nivel, vence) | `descripcion`, `exposicion_personas` y `tarea_en_curso` (son las que más nombres traen) |
| Ids cortos de ficha (`registro_id/idx`) | Nombre, correo o id del reportante, del revisor y del responsable; el nombre del sitio (va su id) |

Es lo mínimo para contestar. El resumen de una ficha puede contener un nombre si el operador lo dijo: el prompt de H10 ("sin
culpas") ya pide no nombrar personas, y producto-docs lo aclara en la ayuda de la captura. Igual que el resto de la IA, depende de
que el dueño resuelva la transferencia internacional (normativa §3: Estados Unidos no es país adecuado; el DPA de Anthropic no
menciona Argentina). Por eso el copiloto tiene su propio interruptor.

**Nombre del interruptor: `IA_COPILOTO`**, con valores `si` y `no`, **`no` por defecto**. Lo enciende el Administrador desde la
configuración de la aplicación de PC, que deja el evento `config.cambiada` (como dice el ADR 0023). Sigue la familia de los otros
tres de la IA proactiva, que funcionan igual: `IA_AGRUPAR` (ADR 0020), `IA_SUGERENCIA_CAPA` e `IA_RESUMEN` (ADR 0022). El ADR
0023 lo llama `COPILOTO`: seguridad-datos lo pasa a `IA_COPILOTO` (sección 8).

### 7. Modos

| Modo | Qué hace |
|---|---|
| real | Lo de arriba |
| simulado | Sin red: elige herramientas por palabras clave fijas ("cuántas" → `contar`, un código de equipo → `filtros.equipo`) y redacta con una plantilla; rotulado "simulado" |
| solo texto (decisión 9) | Igual que real: el copiloto no manda audio ni foto |
| sin IA externa (H24) o `IA_COPILOTO=no` | No disponible; la bandeja y sus filtros siguen |

### 8. Qué tiene que alinear seguridad-datos en el ADR 0023

1. Cambiar `COPILOTO=no` por **`IA_COPILOTO=no`** (sección 4 del 0023): mismo comportamiento (apagado por defecto, lo enciende el
   Administrador, `config.cambiada`).

Nada más: el 0023 ya usa `copiloto.preguntar`, `copiloto.consulta`, `copiloto.limite` y `consultas_copiloto` con 90 días. Para
que no haga falta tocar el evento, el servicio llena su `resultado` (`ok`, `rechazada`, `limite`, `error`) desde el `estado` de
este contrato: `respondida`, `sin_datos` y `sin_redaccion` → `ok`; `peligro`, `personas` y `no_disponible` → `rechazada`;
`tope` → `limite`; `error` → `error`. Las `citas` del evento son los ids reales que quedaron, sin posiciones ni ficha corta.

## Revisión contra las reglas y las decisiones confirmadas

| Regla o decisión | Cómo queda |
|---|---|
| 2. La IA propone, decide una persona | Solo lectura (`query_only`); la respuesta no se guarda en fichas ni crea nada; las citas llevan a la ficha |
| 3. No inventar datos | Cifras por marca desde el servidor; citas verificadas contra las consultas de la misma pregunta; respuesta fija sin datos |
| 5. Peligro inmediato | Una pregunta que suena a aviso recibe la respuesta fija de radio o teléfono, sin consultar |
| 8. Pocas dependencias | `urllib`, `sqlite3` con FTS5; sin embeddings ni bibliotecas de agentes |
| 9. API de Claude | `tool_choice` `auto` en la vuelta de herramientas; `responder` con el camino sin forzar y la respuesta sin redacción como respaldo |
| 1. Nada simulado como real | Los simulados se excluyen y se cuentan; modo simulado rotulado |
| Decisión 9 y modo "sin IA externa" | Solo texto: funciona; sin IA externa: no disponible |
| Decisiones del 10/12 (Administrador no ve evidencia; ningún eje por persona en indicadores, H16) | No hay filtro ni eje por persona; las preguntas sobre personas tienen respuesta fija; quién pregunta lo fija la matriz del ADR 0023 (`copiloto.preguntar`: Analista HSE y Supervisor de turno de su sitio; nadie más) |

## Consecuencias

- **A favor:** preguntas en castellano sin que el modelo pueda inventar un número ni una ficha; todo lo que dice se puede abrir.
- **En contra:** dos o más pedidos a Claude por pregunta (costo a medir); preguntas que no encajan en las 4 herramientas reciben
  "no encontré" o una respuesta parcial; más datos de la operación salen del país que con la ficha sola.
- **Pendiente:** el juego de herramientas se amplía solo con un ADR que lo modifique (cada herramienta nueva es SQL fijo).

## Qué la haría cambiar

- Que la AAIP o el abogado (T5) no acepten la transferencia: copiloto apagado hasta tener un proveedor en un país adecuado o IA
  local (ADR 0011).
- Que el piloto muestre que la mayoría de las preguntas no encajan: sumar herramientas, no pasar a texto a SQL.

## Dónde se ve en el código

- Ola 2: `app/bd/migraciones/m0024_copiloto.py`; `app/servicios/copiloto.py` (herramientas con SQL fijo, verificación de citas y
  cifras); `app/ia.py` suma `preguntar()` con el bucle de herramientas; ruta `POST /api/copiloto` (pregunta → respuesta, contratos
  de `docs/contratos/`).

### 0024 `copiloto`

Números del orden único del ADR 0013 (corregidos en la alineación del 10/12/2026: las 0015 a 0019 son de las
capacidades de campo, ADR 0025).

```sql
-- subir copiloto
CREATE TABLE consultas_copiloto (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL,
  usuario_id TEXT NOT NULL,
  momento TEXT NOT NULL,
  pregunta TEXT NOT NULL CHECK (length(pregunta) <= 500),
  estado TEXT NOT NULL CHECK (estado IN ('respondida', 'sin_datos', 'sin_redaccion', 'peligro', 'personas', 'tope',
                                         'no_disponible', 'error')),
  modo TEXT NOT NULL CHECK (modo IN ('real', 'simulado', 'sin_ia')),
  modelo TEXT,
  consultas TEXT NOT NULL DEFAULT '[]',
  citas TEXT NOT NULL DEFAULT '[]',
  citas_quitadas INTEGER NOT NULL DEFAULT 0 CHECK (citas_quitadas >= 0),
  cifras_quitadas INTEGER NOT NULL DEFAULT 0 CHECK (cifras_quitadas >= 0),
  respuesta TEXT,
  duracion_ms INTEGER,
  borrar_desde TEXT NOT NULL
);
CREATE INDEX consultas_copiloto_usuario ON consultas_copiloto (usuario_id, momento);
CREATE INDEX consultas_copiloto_borrar ON consultas_copiloto (borrar_desde);
```

```sql
-- bajar copiloto
DROP TABLE consultas_copiloto;
```

`borrar_desde` = `momento` + la retención (ejemplo 90 días); un trabajo diario borra las filas vencidas.

## Cómo se verifica

- **Ya:** `python docs/contratos/comprobar.py` valida `copiloto_pregunta.schema.json` y `copiloto_respuesta.schema.json` con
  ejemplos, y su coherencia: una respuesta con una cita que no salió de ninguna consulta, una cifra que no coincide con su consulta,
  una marca `[n]` que no está donde dice la cita (o que no tiene cita), o una respuesta "sin datos" con otro texto o con citas
  **fallan**; un parámetro `sitio` en una herramienta o un nombre de persona en la ficha corta fallan por el esquema.
  Sube y baja la migración 0024.
- **Ola 2 (H31):** ver "Hecho cuando" en el roadmap.
