# Propuesta de producto

Área: producto. Fecha: 10/12/2026. Estado: **propuesta para discutir en el equipo**, no decisión tomada.

Cómo leer este documento:

- **[Verificado]**: se comprobó hoy en el código o en la documentación del repositorio, con archivo y línea.
- **[Investigación]**: sale de fuentes públicas, listadas al final con su dirección.
- **[Opinión]**: criterio de producto; hay que validarlo con clientes.

Lo que ningún cambio de este documento puede romper (reglas de `CLAUDE.md`): nada se aprueba solo, no se completan datos que
el relato no trae, capturar no depende de la red ni de una sesión, el aviso de peligro inmediato sigue en pantalla, y lo
simulado lleva su rótulo.

---

## 1. Propuesta de valor y a quién se le vende

### El problema, en una línea

Una condición insegura vista en campo se pierde o llega incompleta porque registrarla cuesta más que no registrarla: manos
ocupadas, sin señal, sin tiempo, y un formulario que pide tipear. El turno siguiente no se entera (desafío H02,
`docs/hackathon/desafio-h02.md`).

### La propuesta

**"Contalo con la voz, aunque no haya señal; HSE recibe una ficha ordenada, con lo que falta marcado, y decide."**

Tres diferencias concretas frente a una planilla o una app de formularios, todas presentes hoy en el código **[Verificado]**:

1. **Captura sin señal y sin duplicados.** El celular guarda en una cola local y reintenta; cada registro lleva un
   identificador propio y el servidor descarta el repetido (`app/main.py:298-303`, campo `duplicado`).
2. **La ficha se arma sola, pero no inventa.** El esquema obliga a declarar `faltantes` e `inferido` por observación
   (`prompts/esquema_respuesta.json`, campos obligatorios de cada observación), y se hace una sola repregunta
   (`prompts/sistema_estructurar.md:13`; el servidor rechaza una segunda respuesta, `app/main.py:375`).
3. **Decide una persona.** Toda observación nace `pendiente` (`app/main.py:136`); solo el revisor la pasa a `aprobada`,
   `corregida` o `descartada` (`app/main.py:575-606`). Se guardan por separado lo que propuso el modelo (`datos_ia`) y lo que quedó
   (`datos_final`) (`app/db.py:35-36`).

**[Opinión]** El argumento de venta no es "IA": es **más reportes completos, más rápido, con trazabilidad de quién decidió**.
"IA" es el cómo. En HSE, un comprador desconfía de un sistema que "decide"; la regla "la IA propone, decide una persona" es
un argumento comercial, no una limitación.

### Quién es quién en la venta

| Rol | Operadora (dueña del yacimiento) | Contratista (servicios, perforación, mantenimiento) |
|---|---|---|
| **Usa: quien observa** | Operador de planta, recorredor | Cuadrilla, supervisor de campo |
| **Usa: quien revisa** | Referente HSE de la locación | Responsable HSE del contrato |
| **Paga** | Gerencia HSE o de operaciones (presupuesto por área) | Gerencia del contrato o de HSE; a veces lo traslada a la tarifa |
| **Decide la compra** | Gerencia HSE + aprobación de TI/seguridad informática + compras | Gerente de operaciones o dueño; menos capas |
| **Exige** | Integración con sus sistemas, datos en su control, matriz de riesgo propia | Cumplir lo que la operadora le exige, bajo costo, puesta en marcha rápida |
| **Ciclo de venta [Opinión]** | Largo (meses): pasa por TI, legales y compras | Corto (semanas) |

**[Opinión] Recomendación de entrada:** empezar por **contratistas medianos que trabajan para operadoras**. Tienen el mismo
problema, menos capas de aprobación y un incentivo directo: mostrarle a la operadora indicadores de reporte y seguimiento.
Un caso exitoso en contratista abre la puerta de la operadora. La operadora queda como segundo paso, con el producto ya
endurecido (sección 3 de `docs/HOJA_DE_RUTA.md`).

### Usuarios y qué necesita cada uno

- **Quien observa:** registrar en menos de un minuto, sin señal, sin aprender nada; saber que "llegó".
- **Quien revisa:** una bandeja ordenada por prioridad, ver qué dijo la persona y qué dedujo el modelo, corregir rápido.
- **Supervisión / jefe de turno:** qué sigue abierto, de quién es, desde cuándo (hoy falta: ver Ahora).
- **Gerencia HSE (compra):** indicadores, exportes para auditoría, evidencia de seguimiento.

---

## 2. Mercado y competencia en HSE digital

Todo lo de esta sección es **[Investigación]**. Las cifras son las publicadas por cada fuente en la fecha de consulta
(10/12/2026); los precios cambian y varios sitios de comparación están desactualizados. No se usaron cifras sin fuente.

### Patrones del mercado

1. **Plataformas EHS grandes (Intelex, Cority, Benchmark Gensuite, DNV Synergi).** Suites con muchos módulos (incidentes,
   auditorías, permisos, ambiente). Precio casi siempre **a cotizar**: Cority y Gensuite no publican precio [3][4]; la app
   móvil de DNV (Synergi Life Connect) remite a "Contact us" y ofrece reporte sin conexión con sincronización posterior y
   fotos [5]. Para Intelex no se pudo confirmar un precio: la página del comparador [6] no se pudo abrir y otras fuentes
   dan números distintos, así que no damos ninguna cifra ni modalidad de cobro.
2. **Apps de inspección y formularios móviles (SafetyCulture, ahora con marca Mitti).** Precio público por puesto:
   plan gratuito hasta 10 usuarios; Premium a **USD 24 por puesto por mes con pago anual** o **USD 29 con pago mensual**;
   Enterprise a cotizar; distingue puestos "Full" y "Basic" (usuarios ocasionales, más baratos) [1].
3. **Reporte por voz con IA ya existe en el mercado.** HSI Donesafe anunció en agosto de 2026, con un socio, reporte de
   peligros y casi accidentes **por llamada telefónica**: un agente de IA hace las preguntas del formulario y deja un registro
   estructurado; el anuncio dice que se puede reportar en varios idiomas y que el registro puede quedar estructurado en
   inglés [2]. Otros proveedores promocionan "voz a formulario", pero las cifras
   de mejora que publican no tienen estudio independiente detrás [7][8].
4. **Software regional de SST (Colombia, México).** Suele cobrar **por empresa y por tramo de cantidad de trabajadores**, no
   por usuario. Ejemplo: Verifty publica planes mensuales por tramo (hasta 25, 50 y 100 trabajadores) [9]; los montos difieren
   entre comparadores, así que no los tomamos como referencia. Hay productos con **QR por equipo y desvío con responsable y
   fecha** desde el navegador del celular, sin instalar app (SHIPSAFE, precio a cotizar) [10]: es el competidor funcional
   más cercano a lo que ObseX ya hace con QR.
5. **Contexto local (Cuenca Neuquina).** Las "Reglas de Oro" de la industria petrolera (Estado y sindicato) exigen verificar y
   gestionar el permiso de trabajo [11]. Existe PASE, plataforma de capacitación en seguridad impulsada por el sindicato y
   operadoras, con más de 25.000 trabajadores capacitados según la nota citada [12]: el personal ya usa herramientas
   digitales en el celular. Hay antecedentes de digitalización de permisos de trabajo en operadoras con proveedores
   especializados [13] (la nota no aclara el país).

### Dónde se para ObseX [Opinión]

- **No competir con la suite EHS.** Es otro producto, otro ciclo de venta y otro presupuesto. ObseX es **la mejor puerta de
  entrada de reportes de campo**, que exporta o se integra a la suite que el cliente ya tenga.
- **Diferencial defendible:** voz en español rioplatense y con jerga de yacimiento, **sin señal** (el competidor por llamada
  telefónica necesita señal), revisión humana obligatoria y trazable, y datos que pueden quedar en la infraestructura del
  cliente.
- **Riesgo:** el diferencial "voz + IA" se está volviendo estándar en las suites grandes [2]. Lo que no se copia rápido es el
  ajuste local (jerga, códigos de equipos, matriz de la operadora) y la confianza ganada en pilotos.

### Datos personales (a validar con un abogado)

La transferencia internacional de datos personales en Argentina está regulada por el artículo 12 de la Ley 25.326; hay que
verificar si el país de destino es considerado adecuado o contar con consentimiento expreso u otra excepción [14][15].
**[Verificado]** Hoy el audio va a ElevenLabs y el texto y la foto a la API de Claude (`docs/ESTADO.md`, "Límites
conocidos"); los relatos y fotos pueden contener nombres y caras. Esto afecta directamente el modelo de comercialización
(sección 3) y tiene que estar resuelto antes de vender.

---

## 3. Modelos de comercialización

Ninguna cifra de esta sección es un precio propuesto: los números de referencia del mercado están en la sección 2.

### Unidad de cobro

| Modelo | Pros | Contras |
|---|---|---|
| **Por usuario (puesto)** | Simple, estándar en apps móviles [1] | Penaliza que reporte más gente, que es justo lo que queremos. Las cuadrillas rotan y comparten celular |
| **Por revisor + observadores ilimitados** | Alinea el precio con el valor: más reportes no cuestan más. Fácil de explicar | El cliente puede concentrar todo en un revisor; hay que poner piso |
| **Por sitio / locación / sala** | Coincide con cómo se organiza la operación y con el piloto propuesto (una sala de bombas). Fácil de presupuestar | Definir "sitio" en contrato. Sitios muy distintos en tamaño |
| **Por tramo de trabajadores de la empresa** | Usual en SST regional [9] | Para la operadora no tiene sentido (miles de personas, muchas contratistas) |
| **Por volumen de registros procesados** | Refleja el costo real de transcripción y modelo | Desalienta reportar. **No recomendado** como unidad principal |

**[Opinión] Recomendación:** **por sitio, con observadores ilimitados e incluyendo N revisores**, más un excedente de
procesamiento solo si un sitio supera un umbral alto acordado. El costo variable de ElevenLabs y Claude por registro hay que
medirlo en el piloto (no está medido hoy) antes de fijar precio.

### Dónde corre

| Opción | Pros | Contras |
|---|---|---|
| **Instalación local (como hoy: la PC del referente)** **[Verificado]** `obsex_pc.py`, túnel `cloudflared` | Datos en el cliente; sin infraestructura nuestra; ya funciona | La dirección cambia en cada arranque (`docs/ESTADO.md`); si la PC se apaga, no hay servidor; sesiones en memoria; un solo sitio; soporte y actualizaciones caso por caso |
| **Servidor en la red del cliente (on-premise: en sus instalaciones)** | Lo que suelen pedir TI y seguridad de una operadora; datos en su control | Instalación y soporte por cliente; hace falta https fijo y un paquete instalable para servidor |
| **Nube nuestra (SaaS: software como servicio, una instancia por cliente)** | Actualizaciones centralizadas, multi-sitio natural, menor costo de soporte | Datos fuera del cliente (artículo 12, Ley 25.326 [14]); hay que operar disponibilidad, respaldos y seguridad; costo fijo nuestro |
| **Nube del cliente (instalamos en su cuenta)** | Equilibrio entre control de datos y operación moderna | Depende de la madurez de TI de cada cliente |

**[Opinión]** Para contratistas, **SaaS con una instancia aislada por cliente**. Para operadoras, **on-premise o nube del
cliente**. Mantener un solo código para los dos caminos: el diseño actual (SQLite, `urllib`, pocas dependencias) ayuda.
Pasar de SQLite a otra base para multi-sitio **es decisión del equipo**, con costo (migración, operación) y alternativa
(una base SQLite por sitio con consolidación de reportes).

### Esquema comercial sugerido [Opinión]

1. **Piloto pago y acotado** (6 a 8 semanas, un sitio, precio cerrado). Un piloto gratis compromete poco al cliente.
2. **Suscripción anual por sitio** si se cumplen los criterios de éxito del piloto, escritos antes de empezar.
3. **Servicios aparte:** puesta en marcha (carga de equipos, QR, diccionario de planta, plantilla de la operadora) y
   capacitación.

---

## 4. Plan de piloto (8 semanas)

Alineado con "Indicadores del piloto" de `docs/HOJA_DE_RUTA.md` y con lo prometido en el pitch: "un mes, una sala de bombas,
HSE como revisor" (`docs/hackathon/pitch.md:56`). Se extiende a 8 semanas para tener 2 de preparación y 6 de uso.

### Alcance

- Un sitio (sala de bombas o locación), entre 10 y 30 equipos con QR, una o dos cuadrillas, un revisor HSE.
- **Línea de base:** antes de arrancar, contar con el cliente cuántos reportes de condiciones registró ese sitio en las 6
  semanas anteriores y cuántos tenían tarea, lugar y condición. Sin línea de base no hay comparación.
- Datos reales del cliente: **solo con acuerdo de datos firmado** (qué se guarda, cuánto tiempo, dónde se procesa) y con las
  condiciones de "Lo que hay que endurecer" de la hoja de ruta que correspondan resueltas.

### Calendario

| Semana | Qué pasa | Sale cuando |
|---|---|---|
| 0 | Pendiente 1 de `docs/ESTADO.md` cerrado (ficha de Claude con claves reales). Panel de indicadores hecho | Prueba de API del panel pasa |
| 1 | Acuerdo de datos, carga de equipos, QR impresos y probados con cámara, diccionario de planta inicial | Un QR impreso abre la ficha del equipo en un celular del cliente |
| 2 | Capacitación de 15 minutos; registros de práctica rotulados | Cada participante registró uno |
| 3 a 7 | Uso real. Revisión semanal de 30 minutos con el revisor | Informe semanal con los indicadores |
| 8 | Cierre: indicadores contra línea de base y criterios de éxito | Decisión del cliente: sigue, ajusta o no sigue |

### Métricas, y si se pueden sacar hoy de la base

**[Verificado]** Columnas disponibles (`app/db.py:10-49`): `registros.creado_cliente` (hora del celular), `recibido` (hora del
servidor, UTC, `app/db.py:63-64`), `ms_total` (duración del procesamiento), `intentos_ia`, `estado`, `modo`, `respondido`;
`observaciones.estado`, `origen`, `revisado_en`, `resuelta_en`, `datos_ia`, `datos_final`.

| Métrica | Cálculo | ¿Sale hoy? |
|---|---|---|
| Registros por semana, por sitio y por equipo | `COUNT` de `registros` agrupado por semana de `recibido` y `equipo` | Sí |
| Demora sin señal (grabado → recibido) | Mediana de `recibido - creado_cliente` | Sí, con reserva: `creado_cliente` es la hora del celular, que puede estar desfasada |
| Tiempo de ordenado | Mediana de `ms_total` | Parcial: en una repregunta se **suma** el segundo procesamiento (`app/main.py:255`), y no hay hora de "ordenado" guardada |
| Recibido → revisado | Mediana de `revisado_en - recibido` | Sí |
| Revisado → resuelto | Mediana de `resuelta_en - revisado_en`; abiertas por antigüedad | Sí |
| % de fichas sin faltantes al primer intento | `faltantes` vacío en la primera salida del modelo | **No con exactitud:** al responder la repregunta se borran y reescriben las observaciones (`app/main.py:249-256`, el `DELETE` está en la línea 251), y se pierde la primera versión de `datos_ia` |
| Repreguntas respondidas | `respondido = 1` sobre los que tuvieron repregunta | Parcial: lo respondido sí; "tuvo repregunta" se pierde con lo anterior |
| % corregidas por el revisor | `estado = 'corregida'` sobre revisadas. Corregida = `datos_final` distinto de `datos_ia` (`app/main.py:601`) | Sí, filtrando `origen = 'ia'`: una ficha "a mano" que el revisor completa también queda `corregida`. Con repregunta, se compara contra la segunda propuesta, no la primera |
| % descartadas | `estado = 'descartada'` sobre revisadas | Sí |
| % que cayó "a mano" (falla de IA) | `registros.estado = 'a_mano'` | Parcial: `a_mano` también incluye registros sin texto para procesar (`app/main.py:192-194`), que no son falla de IA; y si falla el reproceso de la repregunta el registro queda `listo` con `error` (`app/main.py:247-250`), no `a_mano`. Hay que separar por `error` |
| Prioridad sugerida vs final | `prioridad_sugerida` en `datos_ia` vs en `datos_final` | Sí (el CSV ya exporta las dos, `app/main.py:629-633`) |
| Uso real vs modo de prueba | `modo`, `modo_stt` | Sí: **todo indicador del piloto se calcula solo sobre `modo = 'real'`** y lo dice |

**Cambio necesario antes del piloto [Opinión, esfuerzo S]:** guardar la primera propuesta del modelo (por ejemplo,
`datos_ia_inicial` o una tabla de versiones) y la hora de fin del ordenado, para que "completas al primer intento" y "tiempo de
ordenado" salgan de la base sin estimar. Cada número del panel dice sobre cuántos registros se calculó (hoja de ruta).

### Criterios de éxito (a firmar con el cliente antes de empezar)

Se proponen como plantilla; los umbrales los define el cliente con su línea de base, no nosotros:

- Más reportes completos (tarea, lugar y condición presentes) que en la línea de base.
- Mediana recibido → revisado menor que la actual del cliente.
- Ninguna pérdida de registro por falta de señal (todo `id` generado en el celular llega una vez).
- Porcentaje de correcciones del revisor bajando entre la semana 3 y la 7 (señal de que el diccionario y la plantilla sirven).
- Encuesta corta a usuarios en semana 8.

---

## 5. Funcionalidades y mejoras

Esfuerzo: **S** (días), **M** (1 a 3 semanas), **L** (más de un mes) para el equipo actual de tres personas. Es estimación,
no compromiso. "HR" = viene de `docs/HOJA_DE_RUTA.md`; "Nueva" = propuesta de esta área.

### Ahora (antes y durante el piloto)

| Funcionalidad | Por qué | Para quién | Esf. | Depende de | Hecho cuando |
|---|---|---|---|---|---|
| **Confirmar la ficha con claves reales** (HR, Pendiente 1 de ESTADO) | Nada de lo demás vale si el camino real no está probado | Todos | S | Claves del equipo | Un relato por voz desde un celular llega a la bandeja ordenado por Claude; tiempo medido y anotado en `docs/ESTADO.md` |
| **Reintentar** (HR) | Hoy un "a mano" por falla del servicio no se puede volver a ordenar | Revisor | S | — | Botón en la bandeja; prueba contra el servidor simulado para falla y recuperación |
| **Indicadores del piloto** (HR) | Sin números no hay venta | Gerencia HSE, nosotros | M | Guardar la primera propuesta del modelo (ver sección 4) | Panel con las métricas de la sección 4, sobre `modo = 'real'`, con el N de cada número; prueba de API |
| **Guardar versiones de la ficha** (Nueva; se diseña junto con el registro de auditoría de `docs/propuestas/plataforma-y-seguridad.md`, sección 2.5, y necesita las migraciones numeradas del paso 5 de `docs/propuestas/arquitectura.md`) | Hoy la repregunta pisa `datos_ia` (`app/main.py:249-256`, el `DELETE` está en la línea 251): se pierde la trazabilidad de qué propuso el modelo primero | Auditoría, indicadores | S | — | La primera propuesta y cada reproceso quedan guardados; migración sin romper datos existentes |
| **Asignar el seguimiento** (HR) | H02 lo pide; hoy solo existe "resuelta" | Supervisión | M | — | Responsable, fecha y estado (abierta, en curso, resuelta); se ve en informe, resumen de turno y CSV |
| **Resumen de cambio de turno** (HR) | El turno siguiente tiene que enterarse | Jefe de turno | S | Asignar seguimiento (deseable) | Pantalla imprimible de lo aprobado y sin resolver por lugar/equipo; lo resuelto desaparece; prueba de API e interfaz |
| **Revisor tomado de la sesión** (Nueva; es la corrección S5 de la Etapa 0 de seguridad) | Hoy el nombre del revisor viene del cuerpo del pedido (`app/main.py:605`, `cuerpo.get("revisor")`), no de la sesión iniciada | Auditoría | S | — | Con inicio de sesión configurado, `revisor` es el correo de la sesión; prueba de acceso |
| **Contraseña individual y sesiones persistentes** (HR, sección 3) | Hoy una sola contraseña para todos y sesiones en memoria (`docs/ESTADO.md`) | Cliente, TI | M | — | Cada correo con su credencial; sesiones sobreviven al reinicio; pruebas de acceso actualizadas |
| **Dirección fija por https** (HR) | El túnel rápido cambia la dirección y obliga a reimprimir QR | Operación | S a M | Decisión de dónde corre (sección 3) | Los QR impresos siguen funcionando después de reiniciar |
| **Diccionario de la planta** (HR) | Códigos de equipos y jerga mal transcriptos = correcciones | Observador, revisor | M | Lista de equipos del cliente | Términos del diccionario pasan al reconocimiento de voz y al modelo; se mide la tasa de correcciones antes y después |

### Próximo (después de un piloto exitoso)

| Funcionalidad | Por qué | Para quién | Esf. | Depende de | Hecho cuando |
|---|---|---|---|---|---|
| **Plantilla de la operadora** (HR "Campos de la operadora") | Cada operadora tiene sus campos y categorías | Operadora | L | Versiones de la ficha | La plantilla se cambia sin tocar código; la bandeja se arma sola; las reglas de `faltantes` e `inferido` se mantienen para todo campo nuevo |
| **Matriz de riesgo del cliente** (HR) | Hoy los criterios de prioridad son ejemplos del equipo | HSE | M | Plantilla | La prioridad sugerida usa la matriz cargada y cita el criterio; el revisor sigue decidiendo |
| **Exporte para auditoría** (Nueva) | Auditorías internas y de la operadora piden evidencia de trazabilidad | Gerencia HSE, auditor | M | Versiones de la ficha, revisor de sesión | Por rango de fechas y sitio: relato original, propuesta del modelo, cambios del revisor, quién y cuándo aprobó y resolvió, y si fue modo real o de prueba; PDF y CSV; registro de cambios inalterable |
| **Aviso al supervisor por prioridad alta** (HR) | Que lo urgente no espere a que abran la bandeja | Supervisor | M | Canal acordado con el cliente | Aviso enviado cuando hay señal; la pantalla del celular sigue diciendo que no reemplaza la radio |
| **Manos libres** (HR) | Guantes y manos ocupadas | Observador | M | Pruebas de campo | La repregunta se lee en voz alta y se responde hablando; probado con guantes |
| **Condiciones repetidas** (HR) | Patrones que una ficha suelta no muestra | HSE | S | — | Aviso cuando un equipo o lugar supera N observaciones abiertas en un período |
| **Multi-sitio** (Nueva) | Contratistas y operadoras tienen varias locaciones | Gerencia | L | Decisión de dónde corre y de base de datos | Cada registro y equipo pertenece a un sitio; revisores por sitio; indicadores por sitio y consolidados |
| **Contenido propio en el QR del equipo** (HR) | "Cómo hacerlo funcionar" y "Cuidados" | Observador | S | — | Secciones editables desde Equipos |
| **Cifrado de datos y registro de cambios** (HR) | Requisito de TI de cualquier operadora | TI | M | — | Carpeta de datos cifrada; cada cambio con quién y cuándo |

### Después (con varios clientes)

| Funcionalidad | Por qué | Para quién | Esf. | Depende de | Hecho cuando |
|---|---|---|---|---|---|
| **Integración con permisos de trabajo** (Nueva) | Las Reglas de Oro exigen gestionar el permiso [11]; una condición vista durante una tarea con permiso tiene que quedar vinculada | Operadora | L | Que el cliente tenga sistema de permisos con API o exporte; multi-sitio | El observador puede indicar el número de permiso (o se toma de un QR del permiso); el revisor ve el vínculo; ObseX **no** abre, suspende ni cierra permisos |
| **Envío a la suite EHS del cliente** (Nueva) | No competir: alimentar el sistema de registro que ya tienen | Operadora | M a L por integración | Exporte para auditoría | Lo aprobado sale con formato acordado; reintento sin duplicar (mismo identificador) |
| **Variantes de jerga e idioma** (Nueva) | Cuadrillas con formas de hablar de distintas provincias y países; personal que habla portugués o inglés | Observador | M | Diccionario de planta | Se mide la tasa de corrección por cuadrilla; la ficha queda en español aunque el relato venga en otro idioma, con el relato original guardado |
| **Aplicación instalada (Android) con captura en segundo plano** (Nueva) | Teléfonos de gama baja y limitaciones del navegador para grabar | Observador | L | Resultado de pruebas en campo; **decisión del equipo** (suma tecnología nueva) | Solo si las pruebas muestran que la página no alcanza |
| **Tendencias y comparación entre sitios** (Nueva) | Gerencia quiere ver evolución | Gerencia | M | Multi-sitio, indicadores | Gráficos por sitio, tipo de condición y tiempo de resolución, siempre con el N |

---

## 6. Lo que no hay que hacer

Se mantienen las de la hoja de ruta y se suman las de producto:

1. **Aprobar registros automáticamente,** ni siquiera los de prioridad baja o "con alta confianza". Tampoco aprobación masiva
   sin abrir cada ficha.
2. **Completar campos que el relato no trae** para que la ficha "quede completa", tampoco al sumar campos de una operadora:
   todo campo nuevo admite "no dicho".
3. **Exigir conexión o sesión para capturar.**
4. **Quitar o achicar el aviso de peligro inmediato,** ni dejar que el aviso al supervisor parezca reemplazar la radio.
5. **Mostrar indicadores con datos de prueba** o mezclar `modo = 'simulado'` con reales en un informe a un cliente.
6. **Cobrar por registro procesado** como unidad principal: desalienta reportar.
7. **Prometer resultados de seguridad** (menos accidentes) sin un piloto que lo mida. Lo que se puede prometer es lo que mide
   la sección 4.
8. **Construir una suite EHS completa** (incidentes, auditorías, capacitación, ambiente). Hay competidores grandes; el foco
   es el reporte de campo.
9. **Usar al trabajador como blanco:** el producto registra condiciones, no evalúa personas. No hacer rankings de
   "quién reporta menos" ni exponer nombres en tableros gerenciales sin acuerdo con el cliente y los trabajadores.
10. **Vender a una operadora con la instalación de túnel rápido en la PC del referente** como solución definitiva.
11. **Sumar dependencias o frameworks** sin decisión del equipo (regla 8 de `CLAUDE.md`).
12. **Usar datos o nombres reales de clientes** en demos, capturas o material comercial.

---

## Decisiones que tiene que tomar el equipo

1. **Primer cliente objetivo:** contratista mediano (recomendado) u operadora.
2. **Dónde corre el producto comercial:** SaaS con instancia por cliente, on-premise, o ambos; y con eso, si SQLite alcanza
   para multi-sitio.
3. **Unidad de cobro:** por sitio con observadores ilimitados (recomendado) u otra; requiere medir antes el costo por registro
   de transcripción y modelo.
4. **Datos personales y proveedores de IA:** acuerdo de datos tipo, consentimiento y transferencia internacional (consulta
   legal antes de vender).

---

## Fuentes

Consultadas el 10/12/2026.

1. Mitti (SafetyCulture), precios: https://mitti.com/pricing (redirige desde https://safetyculture.com/pricing)
2. HSI Donesafe, anuncio de reporte por voz con Workable (18/8/2026): https://www.donesafe.com/blog/company/hsi-donesafe-and-workable-partner/
3. Capterra, comparación Cority y Benchmark Gensuite: https://capterra.com/compare/102848-150242/EHS-Management-Software-vs-Gensuite
4. G2, precios de Benchmark Gensuite EHS: https://www.g2.com/products/benchmark-gensuite-ehs/pricing
5. DNV, Synergi Life Connect: https://www.dnv.com/services/mobile-app-for-hse-risk-management-and-incident-reporting-synergi-life-connect-3697/
6. Capterra, precios de Intelex: https://www.capterra.com/p/80803/EHS-Management-Software/pricing/
7. aiOla, voz en flujos de seguridad: https://aiola.ai/blog/voice-agentic-workflows-for-safety
8. Voxel, software de observaciones de seguridad para personal de campo: https://www.voxelai.com/industry-insights/safety-observation-software-frontline-workers
9. ComparaSoftware, Verifty: https://www.comparasoftware.com/verifty
10. ComparaSoftware, SHIPSAFE: https://www.comparasoftware.com/shipsafe
11. Argentina.gob.ar, afiche "Reglas de oro de la industria petrolera": https://www.argentina.gob.ar/sites/default/files/afiche_reglas_de_oro_de_la_industria_petrolera_0.pdf
12. EconoJournal, app PASE: https://econojournal.com.ar/oilgas/mas-de-25-000-trabajadores-de-la-industria-petrolera-ya-se-capacitaron-en-seguridad-con-la-nueva-app-pase/
13. CIO, digitalización de permisos de trabajo: https://www.cio.com/article/2070410/repsol-digitaliza-el-control-de-permisos-de-trabajo.html
14. Argentina.gob.ar, transferencias internacionales de datos personales: https://www.argentina.gob.ar/transferencias-internacionales
15. Ley 25.326, texto completo: https://www.argentina.gob.ar/normativa/nacional/ley-25326-64790/texto
