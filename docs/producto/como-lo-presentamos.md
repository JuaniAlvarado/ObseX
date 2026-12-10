# Cómo lo presentamos: IA proactiva ante la Comisión Mixta y el comprador

Fecha: 10/12/2026. Dueño: producto-docs. **Propuesta sin aprobar.** Las cuatro capacidades de acá (agrupación, sugerencia de
CAPA, patrones, "Preguntale a ObseX") **no existen en el código**: se presentan como plan, nunca como algo que ya funciona
(regla 1). Base: [campo.md](../investigacion/campo.md) (recomendación 1 y "Percepción de control") y
[normativa.md](../investigacion/normativa.md) ("Qué implica", puntos 1 y 6; recomendación 6).

## La idea en una línea

ObseX ayuda a **ver antes lo que se repite en los equipos y en los lugares**, para arreglarlo antes de que lastime a alguien. No
mira a las personas.

## Por qué hay que decirlo así

- En la cuenca, la seguridad se discute en una mesa con el sindicato, las operadoras y las empresas de servicios: la Comisión
  Mixta de Seguridad e Higiene de Vaca Muerta, que decide por consenso. Si se presenta solo a la operadora, puede rechazarse.
- La herramienta graba voz y queda asociada a una persona. Si se percibe como control, el piloto se puede frenar.
- La SRT promueve el Árbol de Causas, que no busca culpables, y la no represalia es un requisito, no un detalle.

## Qué hace cada capacidad, dicho para la mesa

| Capacidad | Qué hace | Qué no hace |
|---|---|---|
| Agrupación de reportes | Si tres personas cuentan la misma pérdida, la muestra como una sola condición, para que se arregle una vez. | No le dice a nadie "ya lo reportaron, no hace falta". Cada reporte cuenta y llega (HU-93). |
| Sugerencia de CAPA | Propone un primer texto de acción sobre el equipo, el procedimiento o la señalización. | No crea ninguna acción ni la asigna: la decide una persona. No nombra personas ni propone sanciones (HU-101). |
| Patrones observados | Muestra lo que se repite **por equipo, lugar, tipo o franja horaria**, con el número de casos. | No predice accidentes, no afirma causas y **nunca** arma un patrón por persona, dispositivo o cuadrilla (HU-113). |
| "Preguntale a ObseX" | Contesta preguntas sobre lo registrado y dice de dónde sale cada dato. | No contesta preguntas sobre personas: "¿quién reportó más?" recibe "ObseX no analiza personas" (HU-123). |

## Compromisos que proponemos poner por escrito en el acuerdo del piloto

Los primeros cuatro vienen de la investigación de campo; los otros, de estas capacidades. Todos son propuesta hasta que los
firmen el cliente y la Comisión.

1. El audio se graba solo al apretar el botón; no hay ubicación continua.
2. El audio se borra a los N días de aprobada la ficha (N a definir con el cliente).
3. Los registros no se usan para sancionar a quien reporta.
4. El trabajador ve sus propios registros.
5. Ningún indicador, patrón, alerta ni respuesta se arma por persona. La regla está en el producto, no solo en el acuerdo
   ([metricas.md](metricas.md), secciones 2 y 4).
6. La IA propone y decide una persona: nada se agrupa, se crea ni se aprueba solo.
7. Lo que sale del modo de prueba se ve rotulado como "simulado".
8. ObseX no reemplaza el aviso por radio o teléfono ante un peligro inmediato, ni los canales oficiales para notificar un
   incidente.

## Qué le mostramos a la Comisión en cada reunión del piloto

Números, nunca nombres, todos con su cantidad de casos ([metricas.md](metricas.md), sección 5):

- condiciones registradas y resueltas, y el tiempo hasta resolverlas;
- reportes por condición: muestra que la gente cuenta lo que ve aunque otro ya lo haya contado;
- cuántas preguntas sobre personas recibió el copiloto y que ninguna se contestó;
- cuántas sugerencias de la IA aceptaron o rechazaron las personas.

## Qué no decimos

- "Detecta quién trabaja inseguro", "predice accidentes", "reemplaza al supervisor" ni "notifica a la autoridad".
- Que algo de esta lista ya funciona, mientras no esté en el código y probado (ver `docs/ESTADO.md`).

## Para el comprador (HSE de la operadora o de la contratista)

El mismo mensaje, con dos agregados: las métricas que pide su sistema de gestión salen sin contar dos veces la misma condición
([metricas.md](metricas.md), sección 3), y cada decisión deja quién la tomó y cuándo, para la trazabilidad de la Res. SRT 905/2015
(normativa, "Qué implica", punto 3). Recomendamos presentar el piloto ante la Comisión **junto con** el cliente, no por separado
(campo, recomendación 1).

## Por qué esto no convierte a ObseX en una suite EHS

Las capacidades de campo (estado crítico, positivas, ronda, confidencial y mapa) amplían **qué se puede contar desde el lugar y
cómo se lo ve**. No son un sistema de gestión de seguridad, higiene y ambiente. Todas están **en plan**, no hechas.

| Lo que sí hace (propuesto) | Lo que no hace |
|---|---|
| Un estado crítico **informativo** en el QR. | No emite ni controla permisos de trabajo, ni bloqueos y etiquetados (LOTO): la pantalla dice que no los reemplaza. |
| Una ronda con tres resultados por equipo. | No es mantenimiento: sin planes, formularios por tipo de equipo, órdenes de trabajo ni repuestos. |
| Positivas con un chip. | No es un programa de conducta: sin puntajes, rankings, premios ni cuotas. |
| Un reporte confidencial custodiado. | No es una línea de denuncias ni un canal legal: no investiga casos ni reemplaza los canales oficiales. |
| Un mapa de calor de condiciones abiertas. | No es un gemelo digital ni un sistema geográfico. |
| Acciones que nacen de una observación (CAPA acotada, decisión confirmada 1). | No gestiona incidentes y accidentes, capacitaciones, equipos de protección, salud ocupacional, residuos, auditorías ni matrices legales. |

Lo que ya usa el cliente (SAP, su sistema de gestión, su permiso de trabajo) sigue siendo la fuente de eso; ObseX le entrega
observaciones (integración propuesta, H21). **Regla para decidir un pedido nuevo:** entra si sirve para capturar, revisar o
cerrar una condición observada en campo; si necesita que ObseX sea el registro oficial de otro proceso, queda afuera.
