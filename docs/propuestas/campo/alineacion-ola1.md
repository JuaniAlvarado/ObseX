# Alineación de la Ola 1 de campo

Revisión del 10/12/2026 sobre `equipo-y-propuestas` después de fusionar las ocho ramas de la Ola 1 de campo. Se compararon
los documentos y contratos de todas las áreas contra la fuente de verdad. Cada inconsistencia la confirmó un verificador que
abrió los dos archivos. Hay 68 confirmadas; 5 se descartaron. Cada área corrige la sección que lleva su nombre.

## Criterios

- **Rutas, modelo de datos, nombres de campos y contratos funcionales:** gana el ADR 0025 (arquitectura).
- **Nombres de acciones, roles, eventos y qué es público:** gana el ADR 0026 y `docs/contratos/seguridad/` (seguridad-datos).
  Por ejemplo, la acción es `ronda.registrar`.
- **Decisiones del dueño, que no se reabren:**
  - "Visto" se marca de a un ítem, nunca la ronda entera.
  - El estado crítico viaja en `GET /api/equipos` con `copia_en` y en el QR público con tipo, texto y fecha. Sin nombre, sin id y sin sitio.
  - El plano y el mapa de calor van solo en la PC, después del piloto.
  - Una ronda nunca es confidencial: si llega marcada, se acepta y se ignora la marca (regla 4).
- **Ronda:** es libre, sin una lista de equipos planificada de antemano. La secuencia es el orden de guardado. Una ronda
  planificada, con "sin dato" para lo no visitado, sería una decisión nueva del dueño. La métrica es de rondas cerradas y de
  ítems faltantes contra `items_declarados`.
- **Textos de pantalla:** el chip dice "Buena práctica" y el campo se llama `positiva`. El rótulo sin señal es el del contrato
  ("Estado al …"); si producto-docs propone otro, se cambian el ADR y el contrato juntos.
- **Quién revela la identidad:** `analista_hse`, entre dos personas, según el ADR 0026. El rol "Persona custodia" no existe.
- **Numeración:** las migraciones de campo son 0015 a 0019 y las de la IA proactiva, 0020 a 0024. Los ADR 0020 a 0024 y sus
  documentos se corrigen.

## arquitectura

1) Nombre de la acción de enviar ronda: ronda.enviar contra ronda.registrar
   A: 0025-capacidades-de-campo.md:537-538: acción propuesta `ronda.enviar` (todos, como registro.crear)
   B: 0026:181 y :217, matriz_permisos.json:54,102,150,198,246 y matriz_permisos.schema.json:125: `ronda.registrar`
   Gana: seguridad-datos (`ronda.registrar`, ya fijado en matriz y esquema; 0025 solo lo proponía). Corregir 0025:538

2) Quién revela la identidad: supervisor_turno incluido (0025) o solo analista_hse (0026)
   A: 0025-capacidades-de-campo.md:501: 'pedir y aprobar una revelación | `analista_hse` o `supervisor_turno`'
   B: 0026:71 ('recomendado: solo analista_hse') y :220; matriz_permisos.json:153 (`supervisor_turno` `identidad.revelar: no`) y :201 (solo analista `sitio`)
   Gana: ADR 0026 y la matriz (los permisos son de seguridad-datos; ambos cumplen 'nunca Administrador'). Corregir la tabla de 0025

3) Largo del texto del estado crítico: 280 contra 200
   A: 0025-capacidades-de-campo.md:148 (`CHECK length(texto) <= 280`) y docs/contratos/estado_equipo.schema.json:71 (`maxLength: 280`)
   B: 0026:135 ('hasta 200 caracteres') y docs/contratos/seguridad/qr_estado_equipo.schema.json:36 (`maxLength: 200`): un texto de 201-280 válido en la base no valida en el QR
   Gana: Hay que unificar en un solo valor; el modelo de datos es de 0025 (280) salvo que seguridad pida acortar, en cuyo caso cambian SQL y contrato juntos

4) Leyenda fija distinta en los dos contratos
   A: docs/contratos/estado_equipo.schema.json:130-131 enum único 'Solo informativo: no reemplaza el bloqueo y etiquetado.'; 0025:132-134 ('el contrato fija como único valor posible')
   B: docs/contratos/seguridad/qr_estado_equipo.schema.json:47-48 enum único con el texto largo de 0026:169-171 ('Solo informativo. Este estado lo cargó una persona...')
   Gana: Un solo texto en los dos contratos; 0025:133-134 pide cambiar contrato y ADR en el mismo PR. Se decide el texto (producto-docs/diseno-ux) y arquitectura alinea estado_equipo y 0025

5) Texto cuando no hay estados vigentes
   A: 0025-capacidades-de-campo.md:121: la pantalla dice 'Sin estado crítico cargado'
   B: 0026:139-140 y qr_estado_equipo.schema.json:51-54 (`aviso_sin_estados` fijo): 'No hay estados críticos cargados en ObseX para este equipo. Esto no indica que el equipo esté liberado.'
   Gana: El de 0026 / qr_estado_equipo (es contrato con enum fijo y refuerza 'nunca dice liberado'); corregir 0025

6) Vista pública del estado expone ids y sitio, y el QR no trae copia_en
   A: docs/contratos/estado_equipo.schema.json:8-21: la vista `publica` exige `id`, `sitio`, `equipo`, `accion` y `copia_en`; 0025:128-130 (copia_en en lista e informe)
   B: 0026:136 ('No se publica nunca: ids internos, sitio, dispositivo'); qr_estado_equipo.schema.json:17-24 (`additionalProperties: false`, solo tipo/texto/desde, sin `copia_en`)
   Gana: Decisión del dueño (tipo, texto y fecha, sin nombre; viaja con la hora de la copia): la vista pública no publica id ni sitio (gana 0026), y sí lleva `copia_en` (gana 0025). Ajustar los dos contratos

7) Campo actor.origen con dos significados
   A: docs/contratos/estado_equipo.schema.json:110-115: `actor.origen` = 'persona' (la IA nunca)
   B: docs/contratos/seguridad/evento_auditoria.schema.json:136-143: `actor.origen` = IP, solo en acceso.* y permiso.denegado; el evento equipo_estado usa `actor.tipo = usuario` (ejemplos/evento-estado-puesto.valido.json)
   Gana: evento_auditoria (contrato anterior): renombrar en estado_equipo (p. ej. `actor.tipo: "persona"`) para no chocar

8) Códigos HTTP que el frontend supone y el ADR 0025 (ni el 0012) no define: 405 como 404, y 404/405 en rutas de ronda con 'espera larga'
   A: docs/propuestas/frontend/campo-cola-v2.md:27, 99, 184, 257 y 277: un PUT/POST a una ruta inexistente da 405, que se trata igual que 404 (ruta vieja para registros). En rutas de ronda, 404/405 deja los ítems en el celular con 'espera larga' y el texto 'El servidor todavía no recibe rondas' (línea 100). También supone '200 sin JSON = portal de Wi-Fi' (línea 182).
   B: docs/decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md:130 y docs/contratos/cola_transiciones.json:83 solo prevén 404 ('servidor sin rutas v1'). docs/decisiones/0025-capacidades-de-campo.md:281-293 y 432-446 no dicen qué hace la cola si las rutas de ronda no existen, y afirma que 'la máquina de estados de la cola (cola_transiciones.json) no cambia'.
   Gana: Hoy, el ADR 0012 y cola_transiciones.json (solo 404). Si el 405 que midió frontend es real, arquitectura tiene que sumar al ADR 0012/0025 y a cola_transiciones.json la transición por 405 y el comportamiento sin rutas de ronda. Mientras tanto frontend no puede darlo por contrato.

9) 'Corregir'/'reemplaza' una anotación de ronda: no existe en el ADR y choca con ítems inmutables
   A: docs/propuestas/frontend/campo-cola-v2.md:136-137 (si ya se intentó enviar, se crea otro ítem con 'reemplaza') y 147 ('Cambiar'); docs/propuestas/diseno/campo/a-ronda.html:20 (botón 'Corregir' después de 'Sin novedad'; README.md:69 lo da por no decidido).
   B: docs/decisiones/0025-capacidades-de-campo.md:344 (UNIQUE (ronda_id, secuencia)) y 356-363 (trigger: un ítem solo cambia para marcarlo visto); docs/contratos/ronda.schema.json:94 y cola.schema.json:7 (additionalProperties:false, sin campo 'reemplaza'). El parte tendría dos ítems para el mismo equipo sin forma de saber cuál vale.
   Gana: ADR 0025: hoy no hay reemplazo. Si se quiere corregir, arquitectura lo agrega ('reemplaza' en el contrato y en el parte). Hasta entonces, frontend y diseño no lo dibujan como comportamiento.

10) Leyenda del estado crítico: el diseño usa el texto largo del ADR 0026; el contrato fija otro como único valor
   A: docs/propuestas/diseno/campo/c-estado-critico.html:17-20 y a-ronda.html:19: 'Solo informativo. Este estado lo cargó una persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado ni el permiso de trabajo: …' (igual que docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:165-171).
   B: docs/contratos/estado_equipo.schema.json:128-133 (enum con un único valor: 'Solo informativo: no reemplaza el bloqueo y etiquetado.') y docs/decisiones/0025-capacidades-de-campo.md:132-134 (otra redacción obliga a cambiar el contrato y el ADR en el mismo pull request).
   Gana: El contrato estado_equipo.schema.json mientras no se cambie. Como el 0026 de seguridad ya propone el texto largo, arquitectura tiene que unificar contrato, ADR 0025 y qr_estado_equipo.schema.json en un solo pull request, y diseño adopta el texto que quede.

11) Quién puede pedir una revelación: el ADR 0025 suma supervisor_turno; el diseño y el ADR 0026 lo limitan al Analista HSE
   A: docs/decisiones/0025-capacidades-de-campo.md:501: 'pedir y aprobar una revelación | analista_hse o supervisor_turno'.
   B: docs/propuestas/diseno/campo/e-confidencial.html:22 ('El pedido de revelación lo puede iniciar solo un Analista HSE') y docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:220 ('identidad.revelar': Supervisor 'no', Analista 'sitio').
   Gana: ADR 0026 y matriz_permisos.json (seguridad es la fuente de verdad del confidencial): solo analista_hse. Hay que corregir la fila del ADR 0025.

12) ADR 0020, 0021 y 0022 siguen citando sus migraciones como 0015-0019
   A: docs/decisiones/0020-agrupacion-de-reportes.md:180-184 (0015 busqueda_texto, 0016 grupos, 0017 sugerencias_capa, 0018 patrones, 0019 copiloto, con 'Depende de' 0016/0015), :189, :221 y :334 (m0015_busqueda_texto.py, m0016_grupos.py); docs/decisiones/0021-copiloto-preguntale-a-obsex.md:117 ('migración 0019'), :187 (m0019_copiloto.py), :191; docs/decisiones/0022-patrones-y-sugerencia-de-capa.md:132 (0017 sugerencias_capa), :170 (0018 patrones), :255 (m0017/m0018)
   B: docs/decisiones/0013-modelo-de-datos-extendido.md:83-87 (0020 busqueda_texto, 0021 grupos, 0022 sugerencias_capa, 0023 patrones, 0024 copiloto; dependencias 0021/0020); docs/decisiones/0025-capacidades-de-campo.md:88 y :531; roadmap.md:535,554,571,589
   Gana: Tabla del ADR 0013: 0020-0024 (y m0020..m0024); las 0015-0019 son de campo

13) ADR 0024 propone para pedidos_ia/uso_ia la 0015, hoy de estado_equipo, y no tiene fila en el orden único
   A: docs/decisiones/0024-costo-y-latencia-de-la-ia.md:162-164 ('el siguiente libre después de las migraciones de ADR 0020. Si ADR 0020 no reserva ninguna, es la 0015')
   B: docs/decisiones/0013-modelo-de-datos-extendido.md:79-87 (0015 = estado_equipo; 0020-0024 = IA proactiva; ninguna fila para uso_ia); docs/decisiones/0025-capacidades-de-campo.md:93
   Gana: ADR 0013: uso_ia necesita una fila propia después de 0024 (0025 o la que fije arquitectura); nunca 0015

## seguridad-datos

1) Marcar visto: por ítem (0025) contra por ronda entera (0026, matriz, casos K16)
   A: docs/decisiones/0025-capacidades-de-campo.md:300-302 y :495: `POST /api/rondas/{ronda_id}/items/{item_id}/visto`, de a un ítem `sin_novedad`/`no_accesible`; 'No hay ruta para marcar varios ni la ronda entera (decisión 4)'; evento propuesto `ronda.item_visto` (:539)
   B: docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:187 ('de a una ronda: la ruta recibe un id'); docs/contratos/seguridad/matriz_permisos.json:303 ('De a una ronda, sin lotes') y :820 `POST /api/rondas/{id}/visto`; evento `ronda.vista` con objeto `ronda` (evento_auditoria.schema.json:92, 0026:230); casos-negativos.md:147 (K16)
   Gana: ADR 0025 (decisión 4 del dueño: visto de a uno, sin aprobar en lote; marcar la ronda entera es un lote). Ruta /items/{item_id}/visto, evento por ítem (`ronda.item_visto` u objeto ítem de ronda) y K16 reescrito

2) Rutas de la ronda en la matriz no coinciden con las de 0025
   A: 0025-capacidades-de-campo.md:285-287 y :491-495: `POST /api/v1/rondas/{ronda_id}/items` (lote), `PUT /api/v1/rondas/{ronda_id}` (cierre), `PUT /api/v1/registros/{id}` con `ronda`, `GET /api/rondas` y `GET /api/rondas/{id}`
   B: docs/contratos/seguridad/matriz_permisos.json:800 `POST /api/rondas` (ronda.registrar), :810 solo `GET /api/rondas`, sin `GET /api/rondas/{id}` ni las rutas /api/v1 de lote y cierre
   Gana: ADR 0025 (0026:12-13 dice que los nombres de rutas son de 0025)

3) Ruta de levantar estado: {tipo} contra {eid}
   A: 0025-capacidades-de-campo.md:496: `POST /api/equipos/{codigo}/estados/{tipo}/levantar` (vigente = último por equipo y tipo, :115)
   B: docs/contratos/seguridad/matriz_permisos.json:790: `POST /api/equipos/{codigo}/estados/{eid}/levantar`
   Gana: ADR 0025 (rutas y modelo son de 0025; se levanta por tipo vigente)

4) Falta la acción equipo_estado.historial y su ruta en la matriz
   A: 0025-capacidades-de-campo.md:497 `GET /api/equipos/{codigo}/estados` (historial, vista interna, revisor con sesión) y :538 acción propuesta `equipo_estado.historial`
   B: matriz_permisos.json:52-59 (y roles siguientes) y matriz_permisos.schema.json:123-130: no existe `equipo_estado.historial` ni la ruta GET del historial; 0026:135 solo dice 'lo ven quienes tienen sesión'
   Gana: ADR 0025: sumar la acción (con alcance no mayor que observacion.ver, sin anónimo) y la ruta

5) Falta el evento observacion.positiva_cambiada
   A: 0025-capacidades-de-campo.md:539: evento `observacion.positiva_cambiada` pedido a seguridad-datos
   B: docs/contratos/seguridad/evento_auditoria.schema.json:89-96: eventos nuevos sin `observacion.positiva_cambiada`; 0026:229-232 tampoco lo lista
   Gana: ADR 0025

6) Campo de fecha del estado en la vista pública: en contra desde
   A: docs/contratos/estado_equipo.schema.json:74-77 campo `en` (también en la vista `publica`); 0025:148-151 columna `en`
   B: docs/contratos/seguridad/qr_estado_equipo.schema.json:23 y :38 campo `desde`; 0026:136; casos-negativos.md:132 (K1)
   Gana: ADR 0025 / estado_equipo.schema.json (contrato del modelo); el contrato del QR debe usar el mismo nombre

7) GET /api/equipos: 0026 lo limita a código, nombre y tipo, pero 0025 le suma los estados
   A: 0025-capacidades-de-campo.md:128-130 y :498: `GET /api/equipos` suma `copia_en` y `estados_criticos` por equipo
   B: 0026:160-161: 'devuelve solo código, nombre y tipo'
   Gana: ADR 0025 (decisión 2 del dueño: el estado viaja en la lista de equipos). 0026 debe sumar `estados_criticos` (vista pública) y `copia_en`

8) Ronda que manda confidencial: rechazar o ignorar (0026 se contradice)
   A: 0026:67 'el servidor lo rechaza en el contrato de la ronda'; 0025:278 'el contrato fija confidencial = false'
   B: 0026:183-184 'el servidor lo ignora y la firma queda como corresponda'; casos-negativos.md:145 (K14) 'Entra (regla 4) con firma declarado y sin confidencial'
   Gana: Ignorar y aceptar (regla 4: la cola no se traba); ronda.schema.json con `confidencial: false` es la salida. Corregir 0026:67

9) Quién escribe el CHECK y la tabla de custodia
   A: 0025-capacidades-de-campo.md:96 y :450-451: la migración 0018 `identidad_por_sitio` y su SQL los escribe seguridad-datos
   B: 0026:58 ('Un CHECK de la base lo exige (pedido a arquitectura en el ADR 0025)') y :261-262 (pide a arquitectura `registros.confidencial` y `custodia_identidades`)
   Gana: ADR 0025 (tabla de migraciones de 0013/0025: 0018 es de seguridad-datos)

10) Datos del evento de ronda usan 'puntos' en vez de ítems y no cuentan no_accesible
   A: 0025:261-262 y docs/contratos/ronda.schema.json:19,128-134: `items` con `resultado` sin_novedad/no_accesible/con_novedad; `items_declarados`
   B: docs/contratos/seguridad/evento_auditoria.schema.json:701-707 `puntos` y `sin_novedad`; 0026:230; ejemplos/evento-ronda-declarada.valido.json
   Gana: ADR 0025: nombrar como ítems (p. ej. `items`, `sin_novedad`, `no_accesible`) para que cuadre con ronda.schema

11) Ubicar una observación tocando el plano no tiene acción en la matriz
   A: 0025-capacidades-de-campo.md:470-471: una persona en la PC ubica una observación (guarda `plano_id`, `x`, `y`, `ubicada_por = persona`)
   B: 0026:221-222 y matriz_permisos.json:58-59, 850-872: solo `plano.cargar` y `plano.ver`; ninguna acción ni ruta para ubicar
   Gana: ADR 0025: sumar la acción (o declarar cuál la cubre) antes de H36

12) ADR 0023 cita consultas_copiloto como migración 0019
   A: docs/decisiones/0023-seguridad-de-la-ia-sobre-el-historial.md:194 ('consultas_copiloto (ADR 0021, migración 0019)')
   B: docs/decisiones/0013-modelo-de-datos-extendido.md:87 (0024 copiloto) y :97 (0019 planos); roadmap.md:589
   Gana: ADR 0013: migración 0024

## producto-docs

1) Sin copia y sin señal: textos distintos en frontend y diseño
   A: docs/propuestas/frontend/campo-cola-v2.md:213: 'Sin dato del estado de este equipo'.
   B: docs/propuestas/diseno/campo/c-estado-critico.html:22: 'Sin señal: no se sabe si este equipo tiene un estado crítico. Verificá en el equipo antes de intervenir.' El ADR 0025 no fija este texto.
   Gana: Ninguno está en la fuente de verdad: producto-docs fija un solo texto (ADR 0025:547 le asigna los textos de pantalla) y frontend y diseño lo copian.

2) Hitos de campo sin número: 'C3 · tema' en lugar de H32 a H36
   A: docs/producto/historias.md:669-670 ('Hasta que tengan número se nombran "C3 · tema"') y todas las HU-130 a HU-170 (p. ej. :679, :708, :730, :759, :782) con 'Hito: C3 · …'; docs/producto/trazabilidad.md:79-90 y :121-127 ('Los hitos de C3 todavía no tienen número'); docs/producto/glosario.md:148,153,158,162,168,174,180 ('Propuesto (C3)')
   B: docs/decisiones/0025-capacidades-de-campo.md:10 y :91-97 (H32 estado crítico, H33 positivas, H34 ronda, H35 confidencial, H36 plano); docs/propuestas/enterprise/roadmap.md:614-681 (Bloque C3 al que remite docs/HOJA_DE_RUTA.md:49-50)
   Gana: ADR 0025 / roadmap: H32 estado crítico, H33 positivas, H34 ronda, H35 confidencial, H36 plano y mapa

3) Trazabilidad dice 'sin contrato' para C3 cuando ya existen ADR 0025/0026 y los contratos
   A: docs/producto/trazabilidad.md:79-90 ('**sin contrato:** diseño de C3 (arquitectura, en paralelo)' en HU-130 a HU-170)
   B: docs/decisiones/0025-capacidades-de-campo.md:136-138 y :298 (contratos estado_equipo.schema.json y ronda.schema.json, campo positiva en ficha_v2/observacion_v1); docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:14-15 (matriz_permisos.json, evento_auditoria.schema.json, casos-negativos grupo 7)
   Gana: ADR 0025 y 0026: citar esos ADR y contratos en la columna de contrato

4) 'Visto' por parte/ronda entera en lugar de por ítem
   A: docs/producto/historias.md:747 ('Dado un parte, cuando lo marco "visto"') y :750 ('ítems que llegaron después de que marqué "visto"… el parte avisa'); docs/producto/glosario.md:151 ('Una persona lo marca "visto"' sobre el parte); docs/producto/metricas.md:192 ('en el parte… quién y cuándo marcó "visto"'); además docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:187 ('ronda.marcar_visto… de a una ronda')
   B: Decisión del dueño 4 en docs/decisiones/0025-capacidades-de-campo.md:62 ('una persona marca "visto", sin aprobar en lote') y :300-302 (POST /api/rondas/{ronda_id}/items/{item_id}/visto, un ítem sin_novedad o no_accesible; 'No hay ruta para marcar varios ni la ronda entera'); ronda_items.visto_por/visto_en por ítem (:341-343); roadmap.md:651 ('"visto" de a uno')
   Gana: ADR 0025: 'visto' se marca por ítem (sin_novedad/no_accesible), de a uno; los con_novedad se revisan en la bandeja

5) Ronda con lista de equipos predefinida, 'sin dato' y 'rondas completas' que el modelo no tiene
   A: docs/producto/historias.md:732 ('con la ronda ya descargada') y :737 ('un equipo que no visité… queda "sin dato"'), :746 ('o sin dato'); docs/producto/glosario.md:146-148 ('Recorrida… sobre una lista de equipos'; 'Quién arma la lista… lo fija arquitectura') y :157; docs/producto/metricas.md:176 ('Rondas completas: todos los equipos de la lista'), :178 y :192 (F1 'La lista de equipos que tenía la ronda'); docs/propuestas/plataforma/campo.md:67-68 y :182 ('sus datos (qué equipos y en qué orden) guardados en el celular')
   B: docs/decisiones/0025-capacidades-de-campo.md:261-272 y :310-349: la ronda es lo que la persona va dejando ítem por ítem (sin plan ni lista de equipos en rondas/ronda_items; el almacén IndexedDB 'rondas' solo tiene {id, iniciada, cerrada, proxima_secuencia}, :393); el orden es la secuencia asignada al guardar (decisión 4, :63-64); lo que falta se expresa como 'faltan' (secuencias de 1 a items_declarados que no llegaron, :295-297), no como equipos sin visitar
   Gana: ADR 0025: sin lista predefinida; completitud = faltan contra items_declarados; una ruta planificada sería una decisión nueva del dueño

6) Firma de la ronda con dos valores (sesión o declarado) en vez de tres
   A: docs/producto/historias.md:746 ('si quien la hizo es una sesión o un nombre declarado'); docs/producto/metricas.md:192 ('si la identidad es de sesión o declarada')
   B: docs/decisiones/0025-capacidades-de-campo.md:274-276 y :316 (firma IN ('sesion', 'dispositivo', 'declarado'))
   Gana: ADR 0025: tres valores, incluido 'dispositivo'

7) Rótulo de la copia sin señal: 'última consulta' vs 'Estado al {copia_en}', y mostrar estados ya levantados
   A: docs/producto/historias.md:698 ('se muestra como "última consulta" con su fecha y hora'); docs/propuestas/plataforma/campo.md:98-99 ('"última consulta" con día y hora, tanto si estaba puesto como si ya se levantó')
   B: docs/decisiones/0025-capacidades-de-campo.md:128-130 (copia_en del servidor y 'Estado al {copia_en}' junto a cada aviso) y :137-138 (la vista pública solo muestra lo puesto); roadmap.md:619 y :627 (H32 'Estado al …')
   Gana: ADR 0025: 'Estado al {copia_en}' con la hora del servidor, y solo los vigentes en la vista pública

8) Revelación de identidad: rol 'Persona custodia' y a quién se muestra
   A: docs/producto/historias.md:769 (HU-161 'Persona custodia') y :772-773 ('se revela… solo a quienes lo pidieron y confirmaron'); docs/producto/trazabilidad.md:86
   B: docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:71-77 (identidad.revelar solo analista_hse del sitio; 'la identidad se muestra una vez a quien pidió') y :220 (matriz: identidad.revelar solo Analista 'sitio')
   Gana: ADR 0026: el rol es analista_hse (no existe 'Persona custodia' en ADR 0016) y la identidad se muestra una vez solo a quien pidió

9) Texto del chip: 'buena práctica' vs 'positiva'
   A: docs/producto/historias.md:710 ('cuando toco el chip de buena práctica')
   B: docs/decisiones/0025-capacidades-de-campo.md:189-198 ('Un solo nombre: positiva'; chip del celular con el texto "positiva"); roadmap.md:632 (chip "positiva")
   Gana: ADR 0025: el chip se llama "positiva" en todos lados

## diseno-ux

1) Texto sin estado vigente: tres redacciones distintas
   A: docs/propuestas/diseno/campo/c-estado-critico.html:21 ('No hay un estado crítico cargado en ObseX. Eso no quiere decir que el equipo esté disponible') y README.md:64; docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:139-140 ('No hay estados críticos cargados en ObseX para este equipo. Esto no indica que el equipo esté liberado.').
   B: docs/decisiones/0025-capacidades-de-campo.md:121-122: la pantalla dice 'Sin estado crítico cargado', nunca 'liberado', 'habilitado' ni 'seguro'.
   Gana: ADR 0025 ('Sin estado crítico cargado'), que además cumple la decisión del dueño de nunca decir 'liberado' (el texto del 0026 sí usa esa palabra). Hay que alinear el 0026 y qr_estado_equipo.schema.json ('aviso_sin_estados') y el prototipo.

2) Campos del estado crítico en el diseño: 'desde' y 'consultado' contra 'en' y 'copia_en'
   A: docs/propuestas/diseno/campo/README.md:54 (estado de equipo: 'tipo, texto, desde, consultado') y c-estado-critico.html:17-20 ('Desde el …'); también docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:135 ('desde').
   B: docs/contratos/estado_equipo.schema.json:74-78 ('en': cuándo se puso) y 120-126 ('copia_en'); docs/decisiones/0025-capacidades-de-campo.md:128-129.
   Gana: Contrato estado_equipo.schema.json: 'en' y 'copia_en' (el texto 'Desde el' en pantalla puede quedar si sale de 'en').

3) El parte de ronda se marca 'visto' entero, contra la decisión de marcar de a un ítem
   A: docs/propuestas/diseno/campo/b-parte-de-ronda.html:17: botón 'Marcar el parte como visto' y 'Visto por vos el 10/12 a las 11:32' a nivel del parte, con 'Visto 11:32 · a las 11:50 llegó el punto 8'.
   B: Decisión 4 (docs/decisiones/0025-capacidades-de-campo.md:61-62: 'una persona marca "visto", sin aprobar en lote') y 300-302: POST /api/rondas/{id}/items/{item_id}/visto, 'No hay ruta para marcar varios ni la ronda entera'; ronda.schema.json:164-192 ('visto' por ítem).
   Gana: Decisión del dueño y ADR 0025: 'Visto' por ítem sin_novedad/no_accesible. El parte no se marca entero.

4) El diseño plantea la ronda como lista de puntos descargada y previa, con 'sin dato' para lo no visitado; el ADR no tiene ronda planificada
   A: docs/propuestas/diseno/campo/a-ronda.html:16-18, 23-25 ('lista ordenada de puntos', '8 puntos · descargada en el celular', 'Punto 3 de 8', 'Falta 1 punto… En el parte va a figurar «sin dato»'); README.md:50 ('Ronda: descargada antes de empezar'); b-parte-de-ronda.html:17 ('Punto 8 LAV-01 sin dato'). También campo-cola-v2.md:120 ('equipos_previstos').
   B: docs/decisiones/0025-capacidades-de-campo.md:270-272 ('secuencia' es la siguiente al guardar, no la posición en un plan), 295-297 ('faltan' = secuencias que no llegaron, 'Ítem 4: todavía no llegó'); ronda.schema.json no tiene puntos previstos ni el estado 'sin dato', y no hay ruta para descargar una ronda. Armar la ronda queda como pregunta abierta (README.md:76, campo-cola-v2.md:279).
   Gana: ADR 0025: la ronda es libre, la secuencia es el orden de guardado y el hueco es 'todavía no llegó'. Una ronda planificada con 'sin dato' pide antes una decisión de producto y un cambio del ADR y del contrato.

## frontend-campo

1) Almacenes de IndexedDB v2: frontend agrega 'ronda_items' y una base 'obsex-respaldo' que el ADR no tiene
   A: docs/propuestas/frontend/campo-cola-v2.md:42-50: obsex v2 con 'cola', 'rondas' y un almacén nuevo 'ronda_items' (clave uuid, índice único [ronda_id, seq]), más una segunda base 'obsex-respaldo' v1 con su 'cola' (1.3). Los ítems de ronda van en su propio almacén 'para que ningún código anterior los tome por respuestas'.
   B: docs/decisiones/0025-capacidades-de-campo.md:385-399 y 428-430: una sola subida de 1 a 2 que crea solo el almacén 'rondas' ({id, iniciada, cerrada, proxima_secuencia}) y el índice 'por_ronda' ['ronda_id','secuencia'] sobre 'cola'. Los ítems de ronda son ítems de 'cola' de tipo 'ronda_item' o 'ronda_cierre' (docs/contratos/cola.schema.json:24-31). No hay almacén 'ronda_items' ni base de respaldo.
   Gana: ADR 0025 y cola.schema.json: los ítems de ronda van en 'cola' con el índice 'por_ronda'. La base 'obsex-respaldo' para la migración bloqueada no está en el ADR: si se quiere, arquitectura la tiene que sumar al ADR 0025/0012; mientras tanto no forma parte del diseño acordado.

2) Nombres de campos de la ronda en el celular: seq/proximo_seq/registro_uuid/inicio/declarante contra secuencia/proxima_secuencia/registro_id/iniciada/firma
   A: docs/propuestas/frontend/campo-cola-v2.md:119-122 (y 46, 50, 144, 171, 203, 246): ronda con 'inicio', 'declarante {tipo: sesion|declarada|sin_firma, nombre, email}', 'proximo_seq', 'equipos_previstos', 'cierre', 'estado'; ítem con 'seq', 'registro_uuid', 'reemplaza', 'estado_critico_visto'; no lleva 'como'.
   B: docs/decisiones/0025-capacidades-de-campo.md:393 (almacén 'rondas': {id, iniciada, cerrada, proxima_secuencia}), 268 ('como': qr|selector), 274-276 (firma: sesion|dispositivo|declarado); docs/contratos/cola.schema.json:198-266 ('ronda_id','secuencia','resultado','motivo','como','items_declarados','iniciada_cliente','cerrada_cliente', additionalProperties:false); docs/contratos/ronda.schema.json:38-46, 95-106.
   Gana: Contratos cola.schema.json y ronda.schema.json: 'secuencia', 'proxima_secuencia', 'registro_id', 'iniciada_cliente'/'cerrada_cliente', 'como' obligatorio, firma con 'sesion'/'dispositivo'/'declarado' (no 'declarada'/'sin_firma'). 'reemplaza', 'equipos_previstos' y 'estado_critico_visto' no existen en el contrato (additionalProperties:false): o se sacan o arquitectura los suma al ADR y a los contratos.

3) Valor del resultado 'con_hallazgo' y texto 'Contar un hallazgo' contra 'con_novedad' y 'Contar una novedad'
   A: docs/propuestas/frontend/campo-cola-v2.md:121 y 132 (resultado 'con_hallazgo'); docs/propuestas/diseno/campo/a-ronda.html:16, 19 (botón 'Contar un hallazgo', 'Guardar hallazgo') y b-parte-de-ronda.html:17 ('1 hallazgo', 'hallazgo abierto').
   B: docs/decisiones/0025-capacidades-de-campo.md:261-266 (resultado 'con_novedad'; la pantalla ofrece 'Sin novedad', 'No accesible' y 'Contar una novedad'); docs/contratos/ronda.schema.json:128-135 y cola.schema.json:214-223 (enum sin_novedad|no_accesible|con_novedad).
   Gana: ADR 0025 y contratos: valor 'con_novedad' y botón 'Contar una novedad'.

4) El cierre de la ronda modelado como un valor de 'resultado' de un ítem, en lugar de tipo 'ronda_cierre' enviado por PUT /api/v1/rondas/{id}
   A: docs/propuestas/frontend/campo-cola-v2.md:121 ('resultado' incluye 'cierre') y 174 ('se encola un ítem cierre con la cantidad de anotaciones'), dentro del almacén 'ronda_items'.
   B: docs/decisiones/0025-capacidades-de-campo.md:287 (PUT /api/v1/rondas/{ronda_id} con iniciada_cliente, cerrada_cliente, items_declarados y huella) y 428-429 (tipo 'ronda_cierre' en la cola); docs/contratos/cola.schema.json:24-31 y 214-223 ('cierre' no es un valor de 'resultado').
   Gana: ADR 0025: el cierre es un ítem de cola de tipo 'ronda_cierre' con 'items_declarados', y 'resultado' solo admite sin_novedad|no_accesible|con_novedad.

5) La novedad de la ronda queda duplicada: un ítem en 'ronda_items' más un registro en 'cola' unidos por registro_uuid
   A: docs/propuestas/frontend/campo-cola-v2.md:50 y 144-145 (el hallazgo es un registro de 'cola' con 'ronda_id' y 'seq', y además se escribe el ítem en 'ronda_items' con 'registro_uuid'); 172-173 ('El servidor acepta el ítem aunque su registro todavía no haya llegado y los une después [PROVISORIO]').
   B: docs/decisiones/0025-capacidades-de-campo.md:286 y 428-430: un 'con_novedad' es solo un ítem 'registro' con ronda_id, secuencia y resultado='con_novedad', enviado por PUT /api/v1/registros/{id} con 'ronda: {id, item_id, secuencia, como}'. El lote POST /api/v1/rondas/{id}/items lleva solo sin_novedad o no_accesible (línea 285).
   Gana: ADR 0025: un único ítem 'registro' en 'cola'; nada de un ítem de ronda aparte para la novedad.

6) Conversión v1 a v2: 'enviando' va a 'esperando_reintento' y se conservan server/duracion/sinFirma; version_app 'v9'
   A: docs/propuestas/frontend/campo-cola-v2.md:69 ('enviando' a 'esperando_reintento', 'proximo_intento' = ahora), 73 ('server', 'duracion', 'sinFirma', 'reenviado', 'respuesta_uuid' se conservan), 74 ('version_app: v9'), 79-80 (pide sumar esos campos al contrato).
   B: docs/decisiones/0025-capacidades-de-campo.md:418 ('pendiente' o 'enviando' van a 'guardado'), 423 ('server', 'duracion', 'sinFirma' se descartan; 'reenviado' pasa a 'reenvios_404'), 424 ('version_app: v1-migrado', 'proximo_intento: null'); docs/contratos/cola.schema.json:7 (additionalProperties:false).
   Gana: ADR 0025, sección 5: 'enviando' a 'guardado', descartar server/duracion/sinFirma, 'version_app' = 'v1-migrado'. El pedido de sumar esos campos al contrato contradice una decisión ya tomada en el ADR.

7) El envío de la ronda no usa el lote con resultados por ítem ni el límite de 50 ítems
   A: docs/propuestas/frontend/campo-cola-v2.md:166-186: cada ítem de ronda 'se explica solo' y la tabla 3.2 trata la respuesta de a un ítem ('200 o 201 con JSON y el id esperado'). No nombra POST /api/v1/rondas/{id}/items, ni 'resultados[]', ni lotes de hasta 50, ni el 413 por lote. El 413 solo aparece para el audio (línea 183). Con 'sin red' el ciclo se corta (línea 186).
   B: docs/decisiones/0025-capacidades-de-campo.md:285 (lote de hasta 50, respuesta 200 con 'resultados: [{id, status, error}]', 400 al sobre, 413 con más de 50) y 434-439 (por índice 'por_ronda' en lotes de 50; si falla el lote entero, cada ítem suma un intento y pasa a 'esperando_reintento', y la cola sigue con lo que no es de esa ronda).
   Gana: ADR 0025, sección 5: lote por 'por_ronda' de hasta 50 con estado por ítem según 'resultados[i].status'. El 400 o el 413 del lote entero también tienen que estar en la tabla.

8) Rótulo de la copia sin señal: 'dato de las HH:MM' (frontend y diseño) contra 'Estado al {copia_en}' (ADR y contrato)
   A: docs/propuestas/frontend/campo-cola-v2.md:212-213 y 265 ('dato de las HH:MM', 'dato del 09/12 a las 18:40'); docs/propuestas/diseno/campo/c-estado-critico.html:20 ('Dato de las 10:05 del 10/12 (última consulta). Sin señal: puede haber cambiado.').
   B: docs/decisiones/0025-capacidades-de-campo.md:129-130 ('Estado al {copia_en}' junto a cada aviso) y docs/contratos/estado_equipo.schema.json:126 ('El celular la muestra como "Estado al …"').
   Gana: ADR 0025 y contrato: 'Estado al …'. Si producto-docs prefiere otro texto, se cambian el ADR y el contrato juntos.

9) Frontend reabre si el estado crítico puede ser público, cosa que el dueño ya decidió
   A: docs/propuestas/frontend/campo-cola-v2.md:218-219 y 281: 'GET /api/equipos no pide sesión: el estado crítico quedaría visible… Lo tiene que decidir seguridad-datos.'
   B: Decisión 2 del dueño en docs/decisiones/0025-capacidades-de-campo.md:55-56 y 124-126: en el QR público van tipo, texto y fecha, sin nombre, y viaja en la lista de equipos (vista 'publica' del contrato).
   Gana: Decisión del dueño, ya en el ADR 0025: es público, sin nombre. Hay que sacar la pregunta abierta.

## calidad-pruebas

1) Ronda: el resultado del ítem con relato se llama 'observacion' en el conjunto y 'con_novedad' en el contrato
   A: tests/datos/campo/generar.py:256 (resultado = "observacion") y tests/datos/campo/validar_conjunto.py:36 (RESULTADOS = {sin_novedad, no_accesible, observacion}), :129 y :137 (exige que estén los tres, incluido 'observacion')
   B: docs/contratos/ronda.schema.json:128-134 (enum sin_novedad | no_accesible | con_novedad); ADR 0025:261 y :335 (CHECK resultado IN (... 'con_novedad'))
   Gana: El contrato: 'con_novedad'. Con el contrato real, los 10 ítems con relato de rondas.json no validan y el chequeo 'trae los tres resultados' queda mal planteado.

2) Ronda: los ítems del conjunto usan campos provisorios (texto, relato_id, creado) y les faltan 'como', 'motivo' y 'registro_id'
   A: tests/datos/campo/generar.py:259-260: cada ítem es {id, secuencia, equipo, resultado, texto, relato_id, creado}
   B: docs/contratos/ronda.schema.json:95-106 (obligatorios: id, secuencia, equipo, como, resultado, motivo, registro_id, creado_cliente, recibido, visto; additionalProperties false: no hay 'texto' ni 'relato_id'); :120-126 ('como': qr | selector)
   Gana: El contrato. Hay que renombrar creado a creado_cliente, sacar 'texto' y 'relato_id' (el con_novedad se enlaza por registro_id) y agregar 'como' (qr o selector).

3) Ronda: los ítems 'no_accesible' del conjunto no traen motivo, que el contrato y el ADR exigen
   A: tests/datos/campo/generar.py:258 (no_accesible con texto None y sin campo de motivo); validar_conjunto.py:133-135 exige que sin_novedad y no_accesible no lleven nada
   B: docs/contratos/ronda.schema.json:136-142 ('motivo': solo y siempre en 'no_accesible'); ADR 0025:61 y :291 ('un no_accesible sin motivo da 400 para ese ítem')
   Gana: El contrato y la decisión del dueño (no_accesible con motivo). Tal como está, cada no_accesible del conjunto daría 400 y se tomaría por un rechazo de verdad.

4) Ronda: la cabecera del conjunto (operario, con_sesion, firma_esperada, inicio, nombre) no coincide con la del contrato
   A: tests/datos/campo/generar.py:277-280 (id, nombre, sitio, operario, con_sesion, firma_esperada ∈ {sesion, declarado}, inicio, items, envios, no_llegan, orden_esperado)
   B: docs/contratos/ronda.schema.json:8-21 (version, id, sitio, firma, reportante, iniciada_cliente, cerrada_cliente, items_declarados, confidencial=false, recibida, items, faltan); :40-44 (firma: sesion | dispositivo | declarado)
   Gana: El contrato. Faltan el caso de firma 'dispositivo', el cierre (cerrada_cliente/items_declarados por PUT /api/v1/rondas/{id}, ADR 0025:287) y los 'faltan' esperados. RON-5 tendría que llevar un 'faltan' esperado [4, 8] en lugar de solo 'no_llegan'.

5) Ronda: el conjunto manda todos los ítems uno por uno por el mismo camino; el contrato separa el lote de los con_novedad
   A: tests/datos/campo/generar.py:265 (envios = [{item}] para todos los ítems, incluidos los de observación); docs/propuestas/calidad/campo.md:56 (se mandan los 'envios' contra el servidor)
   B: ADR 0025:285-287: sin_novedad y no_accesible van en lote (POST /api/v1/rondas/{id}/items, hasta 50, con resultados por ítem); con_novedad va por PUT /api/v1/registros/{id} con ronda:{id,item_id,secuencia,como}; cierre por PUT /api/v1/rondas/{id}
   Gana: ADR 0025. Los envíos del conjunto tienen que separar lote, registro con_novedad y cierre, y los repetidos y cortes tienen que caer sobre lotes.

6) Ronda: algunos ítems con novedad apuntan a relatos confidenciales, y la ronda nunca puede ser confidencial
   A: tests/datos/campo/generar.py:239-240 elige los observados entre riesgo/mixta sin filtrar confidencial; en rondas.json, RON-2 secuencia 5 (CAM-17), RON-3 sec 6 (CAM-14), RON-4 sec 7 y 8 (CAM-18, CAM-28) y RON-5 sec 10 (CAM-14) son confidenciales
   B: docs/contratos/ronda.schema.json:77-83 (confidencial enum [false]); ADR 0025:278 ('0018 rechaza custodiar un registro con ronda_id'); ADR 0026:67 y :183-184
   Gana: El contrato y la decisión del dueño (la ronda no es confidencial). El generador tiene que excluir los relatos confidenciales de las rondas, o marcar que el servidor ignora 'confidencial' en ese registro.

7) Ronda: la firma es por ronda, pero el plan espera que cambie a mitad de la ronda
   A: docs/propuestas/calidad/campo.md:60 ('La sesión vence a mitad de la ronda: los ítems siguientes entran como "declarado"')
   B: docs/contratos/ronda.schema.json:38-46 ('firma' es un solo campo de la ronda; los ítems no tienen firma); ADR 0025:274-276
   Gana: El contrato: la firma no es por ítem. El caso tiene que comprobar que no hay 401 (regla 4) y qué firma queda en la ronda, no la firma de cada ítem.

8) Ronda: un ítem duplicado con otra huella da 409 en el ADR; el plan propone no rechazar nunca
   A: docs/propuestas/calidad/campo.md:64 (éxito con 'duplicado: true', nunca un 4xx) y :67-68 (mismo id con otro contenido o dos ids con la misma secuencia: 'nunca rechazar; quedarse con el primero')
   B: ADR 0025:285: resultados por ítem; 200 si ya estaba con la misma huella, 409 si es el mismo id con otra huella o la secuencia la ocupa otro id; ADR 0025:344 UNIQUE (ronda_id, secuencia)
   Gana: ADR 0025: 200 en el ítem (sin 'duplicado: true') para el reenvío idéntico y 409 en el ítem para el conflicto. La pregunta abierta del plan ya está resuelta.

9) Ronda: un 'sin_novedad' con texto no se puede tratar como observación
   A: docs/propuestas/calidad/campo.md:76 (Propuesta: 'tratarlo como observación')
   B: docs/contratos/ronda.schema.json:94 (additionalProperties false: el ítem no tiene campo de texto); ADR 0025:286 y :291 (el con_novedad es otro camino, un registro con PUT; el sin_novedad no lleva texto ni audio)
   Gana: El contrato: un ítem del lote con texto es inválido (400 para ese ítem). Una novedad se manda como registro con_novedad.

10) Estado crítico: el conjunto usa el objeto provisorio {critico, motivo, desde, marcado_por}; el contrato es un movimiento con accion, tipo, texto, en y actor
   A: tests/datos/campo/generar.py:168-173 (estado_critico = {critico, motivo, desde, marcado_por}, sin tipo); validar_conjunto.py:84-94 lee esos nombres
   B: docs/contratos/estado_equipo.schema.json:8-21 (version, vista, id, equipo, sitio, accion puesto|levantado, tipo etiqueta_roja|restriccion|verificar_bloqueo, texto, en, actor{usuario_id,nombre,rol,origen='persona'}, copia_en, leyenda fija); ADR 0025:107 (varios vigentes, uno por tipo)
   Gana: El contrato: motivo pasa a texto, desde a en, marcado_por a actor (con rol y origen 'persona') y se agrega tipo. La vista pública lleva actor null y copia_en.

11) Estado crítico: la lista vieja del teléfono no usa 'copia_en' ni 'estados_criticos'
   A: tests/datos/campo/generar.py:184-194 ('guardada_en' y, en cada equipo, estado_critico {critico, desde}); docs/propuestas/calidad/campo.md:116 ('hoy no guarda de cuándo es')
   B: ADR 0025:128-130: GET /api/equipos suma 'copia_en' y, en cada equipo, 'estados_criticos' (los vigentes en vista pública); el celular muestra 'Estado al {copia_en}'; estado_equipo.schema.json:120-127
   Gana: ADR 0025 y el contrato. Los tres casos de lista vieja tienen que estar armados con copia_en y estados_criticos[]. El caso 'vieja_decia_que_no' es una lista vacía, no 'critico: false'.

12) Positivas: el validador las reconoce por 'clase', y el contrato las marca con campos.positiva.valor / positiva
   A: tests/datos/campo/validar_conjunto.py:223-225 (es_riesgo = obs.get('clase') != 'positiva'); generar.py:90 y :218 ('clase' y 'esperado.positivas' por relato); tests/datos/campo/README.md:39-40
   B: docs/contratos/ficha_v2.schema.json:1074-1121 (observaciones[].campos.positiva = {valor, fuente, estado, cita}); docs/contratos/observacion_v1.schema.json:2512-2514 (positiva booleano); ADR 0025:189-196 ('Un solo nombre: positiva')
   Gana: El contrato. es_riesgo() tiene que leer campos.positiva.valor is True. Con el nombre 'clase', una positiva que proponga el modo de prueba nunca se reconoce, y MP-01 a MP-10 no pueden pasar aunque se arregle backend-ia.

13) Confidencial: el conjunto y el plan exigen confidenciales sin sesión; ADR 0026 dice que sin identidad no hay confidencial
   A: tests/datos/campo/validar_conjunto.py:181 ('hay confidenciales con y sin sesión'); docs/propuestas/calidad/campo.md:93 ('con y sin sesión'); generar.py:214-215
   B: ADR 0026:65-66 ('Solo hay confidencial si hay una identidad que custodiar: con sesión o con credencial de dispositivo. Sin ninguna de las dos, el celular ofrece "anónimo"... Nunca se rechaza el envío')
   Gana: ADR 0026. Los confidenciales sin sesión ni dispositivo tienen que esperar 'anónimo' (se acepta, sin custodia), no un custodiado. Hay que sumar el caso con credencial de dispositivo.

14) Confidencial en el QR: el plan solo pide que no salga el nombre; ADR 0026 saca toda la condición confidencial del informe
   A: docs/propuestas/calidad/campo.md:99 (Informe del QR: 'Sin el nombre') y :102 (CAM-24: el nombre 'no llega al QR público')
   B: ADR 0026:94 y :147 (las condiciones confidenciales no aparecen en el informe del QR, y las pendientes van como 'N condiciones en revisión', sin texto)
   Gana: ADR 0026. La prueba tiene que comprobar que la condición confidencial no aparece en el informe, no solo que falta el nombre.

15) Plano: el plan lo prueba en el celular y antes del piloto; el dueño lo dejó solo en PC y para después del piloto
   A: docs/propuestas/calidad/campo.md:155 ('Sin red, el plano abre desde lo guardado; si no está guardado, la lista de equipos sigue funcionando') y :174 ('plano en pantalla chica', en PRUEBA_MANUAL, 'Antes del piloto')
   B: ADR 0025:52-53 y :67-68 (decisiones 1 y 6: plano y mapa de calor después del piloto; tocar el plano y el mapa, en la PC); ADR 0025:472 ('en la PC, no en el celular'); decisión del dueño: plano y mapa de calor solo en PC
   Gana: La decisión del dueño (ADR 0025): hay que sacar las pruebas del plano en el celular y sin red, y pasar la prueba del plano a la PC, después del piloto.

16) Plano: el conjunto pone un plano por sitio y la posición dentro del equipo; el ADR los modela como pines y lo deja reservado
   A: tests/datos/campo/generar.py:32-33 (sitio.plano) y :171 (equipo.posicion {x, y}); validar_conjunto.py:82-83
   B: ADR 0025:466-468 y :480-481 (plano por sitio o por sector, pines aparte con x e y relativas; migración 0019 sin escribir 'para no fijar ahora un modelo')
   Gana: ADR 0025: 'posicion' dentro del equipo no es el modelo. Hay que pasarlo a pines o rotularlo como provisorio hasta la 0019.

17) Notas que quedaron viejas: dicen que los contratos de campo no existen y que los nombres son provisorios
   A: docs/propuestas/calidad/campo.md:8-9 ('todavía no están en docs/decisiones/'); tests/datos/campo/generar.py:14-15; tests/datos/campo/README.md:35-38 ('Los contratos de las cuatro capacidades todavía no existen')
   B: docs/decisiones/0025-capacidades-de-campo.md, 0026-identidad-confidencial-y-estado-critico.md, docs/contratos/ronda.schema.json, estado_equipo.schema.json y el campo positiva de ficha_v2/observacion_v1, ya fusionados
   Gana: Los contratos ya escritos. El conjunto valida contra nombres provisorios, no contra los contratos: el validador no carga ningún esquema de docs/contratos/. Habría que validar rondas y estados con ronda.schema.json y estado_equipo.schema.json (app/validar.py o comprobar.py).

18) IA proactiva: los números de migración no quedaron viejos, pero el plan dice que los ADR 0020-0023 todavía no están
   A: docs/propuestas/calidad/ia-proactiva.md:8-9 ('ADR 0020 a 0022 ... y ADR 0023. Todavía no están en docs/decisiones/'). Ni ese archivo ni tests/datos/ia_proactiva/ citan las migraciones 0015-0024: solo la 0012 (generar.py:30, README.md:36, ia-proactiva.md:17) y la 0002 (ia-proactiva.md:168), que no cambiaron
   B: docs/decisiones/0020-agrupacion-de-reportes.md a 0023-seguridad-de-la-ia-sobre-el-historial.md ya existen; ADR 0013:83-87 (IA proactiva = migraciones 0020-0024)
   Gana: La renumeración no afecta a calidad, porque no cita esos números de migración. Solo hay que actualizar la frase de dependencias de ia-proactiva.md:8-9. Lo que sigue pendiente de la renumeración está en los ADR 0020-0022 (ADR 0013:94), no en calidad.

## plataforma-entrega

1) Estado crítico fuera de la lista pública de equipos
   A: docs/propuestas/plataforma/campo.md:92 ('Estado en GET /api/equipos (la lista) | No' público), :110-111 ('alcanza con que la lista no lleve estados') y :179-180 ('estado crítico en el informe y no en la lista')
   B: Decisión del dueño 2 en docs/decisiones/0025-capacidades-de-campo.md:55-56 ('Viaja en la lista de equipos con la hora de la copia') y :128-130 (GET /api/equipos suma copia_en y estados_criticos); roadmap.md:617 (H32)
   Gana: Decisión del dueño / ADR 0025: el estado viaja en GET /api/equipos con copia_en (vista pública sin nombre)

2) El texto del estado crítico como no público
   A: docs/propuestas/plataforma/campo.md:91 ('Motivo, quién lo puso, historia | No' en público) y :90 (público solo estado 'y desde cuándo')
   B: Decisión del dueño 2 en docs/decisiones/0025-capacidades-de-campo.md:55 ('En el QR público: tipo, texto y fecha, sin nombre') y :124-126; docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:134 (texto se publica)
   Gana: Decisión del dueño: tipo, texto y fecha son públicos; solo quién lo puso y el historial quedan con sesión

3) Planos con acceso por PIN local en vez de por rol
   A: docs/propuestas/plataforma/campo.md:21-22 (rutas /api/pc/planos con _solo_local y exigir_pin para subir y leer)
   B: docs/decisiones/0026-identidad-confidencial-y-estado-critico.md:200-202 y :220-221 (plano.cargar: analista_hse del sitio; plano.ver: supervisor_turno y analista_hse del sitio; Administrador no); docs/decisiones/0025-capacidades-de-campo.md:500 (rutas/planos.py, 'revisor en la PC')
   Gana: ADR 0026 (permisos plano.cargar/plano.ver por rol y sitio) con ruta en rutas/planos.py de ADR 0025; 'solo PC' se mantiene como restricción adicional

