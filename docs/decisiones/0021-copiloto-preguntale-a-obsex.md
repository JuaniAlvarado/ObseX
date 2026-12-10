# 0021. Copiloto "Preguntale a ObseX": consultas en lenguaje natural con citas verificadas

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004); seguridad-datos revisa la sección 6
- **Origen:** Ola 1 de la IA proactiva (pedido del director, 10/12/2026). Hito H31 del roadmap.
- **Relacionado:** ADR 0014 (camino sin `tool_choice` forzado, neutralización del texto), ADR 0016 (sitio de la sesión, roles),
  ADR 0017 (auditoría), ADR 0020 (`fichas_texto`, reportes y condiciones), `docs/investigacion/normativa.md` §3 (transferencia
  internacional y guía de IA de la AAIP); contratos `docs/contratos/copiloto_pregunta.schema.json` y
  `docs/contratos/copiloto_respuesta.schema.json`
- **Pide a otras áreas:** seguridad-datos (ADR 0023) suma `copiloto.preguntar` a la matriz, el evento `copiloto.consulta` y la
  retención de `consultas_copiloto`; producto-docs escribe el rótulo, la respuesta fija y la ayuda de pantalla.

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

Cada cita es `{id, consultas}`. Una cita vale solo si ese `id` salió en el resultado de alguna de **esas** consultas de **esta
misma pregunta** (`listar`, `buscar_texto` o `detalle`; `contar` no da ids). Una cita que no cumple **se quita** y la respuesta
lleva el aviso "Se quitó una cita que no salió de las consultas" y `citas_quitadas` con el número. La pantalla muestra cada cita
como un enlace a la ficha (que el usuario abre con sus propios permisos). Si quitar citas deja al texto sin ninguna y el texto
afirma algo de fichas concretas, se reemplaza por la respuesta sin redacción.

### 4. Respuesta fija cuando no hay datos

Si todas las consultas devolvieron `n = 0` o listas vacías, **no hay segundo pedido**: la respuesta es exactamente

> No encontré observaciones que respondan esa pregunta en tu sitio y en el período consultado.

con las consultas que se hicieron (para que la persona vea qué se buscó) y `estado = "sin_datos"`.

Otras respuestas fijas: si la pregunta parece un aviso de peligro ("hay una fuga ahora", el "piso de urgencia" de H9), el
copiloto **no consulta** y responde "Si hay peligro inmediato, avisá por radio o teléfono. Para registrarlo, usá la captura."
(`estado = "peligro"`, regla 5). En modo sin IA externa responde "El copiloto no está disponible en esta instalación" sin
llamar a nadie (`estado = "no_disponible"`).

### 5. Rótulo y registro

Toda respuesta redactada lleva el rótulo **"Respuesta generada por IA a partir de las fichas citadas. Revisá las fichas antes de
decidir."**, y en modo simulado además "simulado" (regla 1). La respuesta **no se guarda en ninguna ficha** y no cambia ningún
estado: el copiloto no tiene herramientas de escritura.

`consultas_copiloto` (migración 0019) guarda por pregunta: quién, sitio, cuándo, la pregunta, las consultas con sus parámetros y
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
menciona Argentina). Por eso el copiloto tiene su propio interruptor, `IA_COPILOTO` (apagado por defecto).

### 7. Modos

| Modo | Qué hace |
|---|---|
| real | Lo de arriba |
| simulado | Sin red: elige herramientas por palabras clave fijas ("cuántas" → `contar`, un código de equipo → `filtros.equipo`) y redacta con una plantilla; rotulado "simulado" |
| solo texto (decisión 9) | Igual que real: el copiloto no manda audio ni foto |
| sin IA externa (H24) o `IA_COPILOTO` apagado | No disponible; la bandeja y sus filtros siguen |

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
| Decisiones del 10/12 (Administrador no ve evidencia; ningún eje por persona en indicadores, H16) | No hay filtro ni eje por persona; la matriz decide quién pregunta (recomendación: `analista_hse` y `supervisor_turno` de su sitio; `administrador` y `operario` no) |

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

- Ola 2: `app/bd/migraciones/m0019_copiloto.py`; `app/servicios/copiloto.py` (herramientas con SQL fijo, verificación de citas y
  cifras); `app/ia.py` suma `preguntar()` con el bucle de herramientas; ruta `POST /api/copiloto` (pregunta → respuesta, contratos
  de `docs/contratos/`).

### 0019 `copiloto`

```sql
-- subir copiloto
CREATE TABLE consultas_copiloto (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL,
  usuario_id TEXT NOT NULL,
  momento TEXT NOT NULL,
  pregunta TEXT NOT NULL CHECK (length(pregunta) <= 500),
  estado TEXT NOT NULL CHECK (estado IN ('respondida', 'sin_datos', 'sin_redaccion', 'peligro', 'no_disponible', 'error')),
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
  o una respuesta "sin datos" con otro texto o con citas **fallan**; un parámetro `sitio` en una herramienta falla por el esquema.
  Sube y baja la migración 0019.
- **Ola 2 (H31):** ver "Hecho cuando" en el roadmap.
