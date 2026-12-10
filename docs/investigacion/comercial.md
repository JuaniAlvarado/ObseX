# Competencia, precios, financiamiento y modelo comercial

Fecha: 10/12/2026. Informe del equipo de investigación, guardado tal cual se verificó. Índice y conclusiones en `README.md`.

## Informe de investigación: competencia, precios, financiamiento y modelo comercial (versión verificada)

Consulté todas las fuentes el 10/12/2026. Las etiquetas: **[Fuente]** es un dato con URL. **[Opinión]** es criterio propio, con sus supuestos. **Sin confirmar** quiere decir que lo busqué y no lo encontré. No es asesoramiento legal ni contable.

Este informe corrige y amplía `docs/propuestas/producto.md`, secciones 2 y 3. Hay tres correcciones a ese documento:
- Mitti (SafetyCulture) ya vende **por sitio con usuarios ilimitados**. Esa idea ya no nos diferencia.
- Ya existe un competidor con **voz + QR + sin login + sin señal** (UpKeep EHS). El diferencial "sin señal" frente a la voz por llamada de HSI Donesafe es más débil de lo que dice el documento.
- El costo variable por registro **se puede estimar hoy** con precios publicados. No hace falta esperar al piloto para tener un orden de magnitud.

---

## Hallazgos (con fuentes)

### 1. Competidores

| Competidor | Qué hace | Voz | IA | Sin señal | QR | Precio público |
|---|---|---|---|---|---|---|
| **Mitti (ex SafetyCulture)** | Inspecciones y formularios móviles | Sin confirmar | Sí, por créditos (300 en Free, 500 en Premium y 800 en Enterprise, por puesto y por mes; el extra cuesta USD 0,01 el crédito) | Sin confirmar (la página de precios no lo dice) | Solo en el complemento "Sign On" (ingreso por QR o kiosco y registro de presentes por sitio) | Free hasta 10 usuarios. Premium a USD 24 por puesto por mes con pago anual, o USD 29 con pago mensual. Enterprise a cotizar. **Precio por sede "con usuarios ilimitados", sin cifra publicada** [1] |
| **UpKeep EHS** | Mantenimiento + EHS | **Sí:** "Workers scan a QR code and speak their report", sin cuenta ni app instalada | Transcribe, sugiere causa raíz, arma JHA | El proveedor dice "Works offline and in any language" y lista "Offline Capture" como incluido. En la plataforma de mantenimiento, el modo sin conexión es del plan Professional, a cotizar | **Sí** | EHS: "Unlimited free Reporter seats", sin cifra para gestores. Mantenimiento: Essential USD 24 y Premium USD 55 por usuario por mes. Implementación: USD 500 (solo capacitación), USD 1.500 (Quickstart), USD 5.000 (capacitación ampliada) [2][3] |
| **HSI Donesafe** | Suite EHS | Sí, por llamada telefónica a un número donde un agente de IA (de Workable) toma el relato y repregunta | Sí | No por llamada | — | Sin precio publicado [4] |
| **VelocityEHS** | Suite EHS | Voz a texto del dispositivo para incidentes, inspecciones y observaciones (ficha de App Store) | Sin confirmar | Sí: la ficha de App Store dice que se usa "online or offline" y sincroniza al reconectar. No dice si la voz anda sin conexión | — | Sin confirmar [5] |
| **Lumiform** | Inspecciones | — | Créditos: 1.000 por organización por mes en Professional (5.000 en Enterprise) | "Offline mode" en la tabla, sin plan claro | "QR code triggers form" | La página oficial dice "Request a quote". El precio de unos EUR 20 por usuario por mes que dan los comparadores queda **sin confirmar** (el comparador respondió 403) [7] |
| **Inditia Safe (Argentina)** | Software de higiene y seguridad para profesionales argentinos (relevamientos, inspecciones, incidentes, capacitación, cumplimiento). Nube, Android e iOS | Sin confirmar | Sin confirmar | Sin confirmar | Sin confirmar | Listado en GetApp y Capterra con precio de USD 0. Planes pagos sin publicar. Los "19 módulos" quedan sin confirmar [9] |
| **PREVEN IA (Foco en Obra, Chile)** | Módulo de IA para prevención de riesgos y comportamiento LEAN, para construcción e industria; analiza "acciones y condiciones de riesgo" y arma un mapa de calor | Sin confirmar | Sí | Sin confirmar | Sin confirmar | Sin publicar [10] |
| **Prevn (Chile)** | Otro producto, distinto de PREVEN IA: app iOS y Android para que los trabajadores reporten actos y condiciones inseguras, con panel web | Sin confirmar | Sin confirmar | Sin confirmar | Sin confirmar | La ficha de App Store la da como gratuita; el plan pago no se publica [10b] |
| **INIT-LAB (Neuquén)** | Plataforma TIWI: imagen, sensores y sonido para detectar anomalías (no es reporte humano) | — | Sí | — | — | Ganó el hackathon de YPF (60 empresas) y está en un piloto en Vaca Muerta. Los términos "no son públicos" [11] |

**Lo que las operadoras ya usan.** Encontré sistemas instalados con los que habría que integrarse, no competir:
- Tecpetrol usa **SoftExpert** (Workflow y Document) con **700 usuarios internos y 2.000 contratistas** [12].
- También usa **ServiceMax** para el servicio de campo de contratistas, como primera fase de su programa InDY (Innovación Digital en el Yacimiento). El responsable que presenta el caso es "IT Project Manager & Head of Applications (HR, HSE, Field Services)" [13].
- Y usa **Bizagi**, con más de 300 procesos documentados en 10 departamentos [14].

No encontré qué software de reporte HSE usan YPF, PAE, Vista o Pluspetrol (sin confirmar).

**Software argentino o neuquino de reporte de observaciones HSE para operadoras:** no encontré ninguno con presencia pública. Lo más cercano es PASE, que es capacitación y no reporte (ya citado en el documento previo).

### 2. Precios de referencia

- **Por puesto:** Mitti USD 24 a 29; UpKeep USD 24 a 55 (mantenimiento) [1][3]. (Saqué el dato "Advanced EHS desde USD 30 con mínimo de 5 puestos": la página citada ya no lo dice y no encontré otra fuente.)
- **Por sitio, usuarios ilimitados:** Mitti lo ofrece, sin cifra [1].
- **Reporteros gratis y cobro por gestores:** UpKeep EHS [2].
- **Implementación cobrada aparte:** UpKeep, de USD 500 a USD 5.000, o a cotizar [3].
- **Costo de nuestros proveedores, precios publicados:**
  - ElevenLabs Scribe (lote): **USD 0,20 por hora de audio**; el complemento keyterm prompting suma USD 0,05 por hora [16].
  - Claude Sonnet 5.5 (`claude-sonnet-5-5`, el modelo por defecto en `.env.example`): **USD 2 por millón de tokens de entrada y USD 10 por millón de salida**. Las lecturas de caché cuestan 0,05x (USD 0,10 por millón). La inferencia limitada a EE. UU. (`inference_geo: "us"`) multiplica por 1,1 [17].

### 3. Financiamiento y apoyo

Programas **provinciales de Neuquén** con documento oficial:

| Línea | Monto | Tasa | Plazo y gracia | Garantía | Dónde |
|---|---|---|---|---|---|
| **Impulso Tecnológico 2026** (Neuquén Financia), para "emprendimientos tecnológicos y procesos de transformación digital" | Hasta $4.000.000 | Variable, 35% de la TNA, con tope del 40% | Hasta 36 meses; gracia hasta 6 meses | Sola firma (pagaré) | ANIDE da el aval técnico; IADEP es el agente financiero [18] |
| **Impulso Económico IADEP 2026** (cupo total $1.200 millones). Financia software, servicios profesionales, **certificación de normas** y capacitación; capital de trabajo hasta el 30% | Hasta $40.000.000 | 50% de la TNA del BNA + 2 puntos, con tope del 50% (sin los 2 puntos con garantía de FOGANEU) | Hasta 48 meses en total, gracia incluida; gracia hasta 12 | Hasta $8M, pagaré; de $8M a $15M, fianza o aval patrimonial de un tercero; más de $15M, hipoteca o prenda. Acepta SGR y caución en todos los tramos | IADEP. Exige CUIT, inscripción en la DPR y análisis de TIR y VAN [19] |

Otros programas:
- **Paquete provincial del 2/12/2026:** créditos en dólares con respaldo del BID, leasing del BPN, financiamiento para agro y turismo, y cupo de crédito fiscal "previsto para 2027". La nota no trae montos ni requisitos (sin confirmar) [20].
- **Invierta Neuquén (Ley 3502):** exenciones de hasta el 100% en Ingresos Brutos e Inmobiliario para la actividad promovida, Sellos en la parte de contratos vinculados al plan, estabilidad fiscal por 10 años y acceso a FOGANEU. La ley rige 3 años (prorrogable), con 2 años para adherir. En el folleto oficial no encontré mención a la economía del conocimiento (corregido: antes decía "exenciones de hasta 10 años"). No confirmé cómo aplica a una empresa de software chica [21].
- **Código Fiscal provincial (texto de enero de 2023):** exime de Ingresos Brutos "los ingresos obtenidos por la actividad de producción de software, en los términos de la Ley 2577 (adhesión a la Ley nacional 25 922...)", con certificación de la autoridad de aplicación. Como la Ley 25.922 fue reemplazada por el régimen de economía del conocimiento, hay que verificar con un contador si la exención sigue operativa [21].
- **Fondo provincial de $500 millones para emprendimientos tecnológicos:** anunciado el jueves 19/6/2025 (nota del 20/6/2025), sin nombre, montos por proyecto ni fechas de convocatoria [22].
- **Impacta Neuquén (2.ª edición, dentro de Emplea Neuquén):** aportes no reintegrables de hasta $20 millones a diez emprendimientos, con apoyo de Pluspetrol. Los premiados de 2026 son de rubros no tecnológicos (apicultura, bodega, lácteos, cerámica, hielo, entre otros) [23].
- **"Ciencia en el Territorio" (ANIDE, junio de 2026):** hasta $10 millones por proyecto, para universidades, organismos públicos, asociaciones e instituciones ligadas a la producción. No trae plazos ni procedimiento [24].

Programas **nacionales y federales**:
- **Innova CFI:** deuda condicionada (se devuelve con cuotas atadas a la facturación una vez que hay éxito comercial, y tiene cláusula de conversión en acciones). Pide startup pre-seed o seed, de hasta 7 años, con TRL 4 o más, plan de inversión a 24 meses e I+D en Argentina. La segunda convocatoria fue del 1/10 al 4/11/2026 y **ya cerró**; hay que esperar la próxima [25].
- **CFI Competitividad Pyme (folleto 2025):** de $4M a $100M, hasta 48 meses con hasta 6 de gracia incluidos, 80% de la inversión financiable; tasa fija el primer año y TAMAR + 2 puntos desde el segundo [26].
- **Convenio CFI con Neuquén y Río Negro (19/6/2026)** para el Programa de Desarrollo de Proveedores: créditos de largo plazo, asistencia técnica y garantías (Fondo de Garantía del CFI, FOGANEU y FOGARIO) [27].
- **Ley de Economía del Conocimiento (27.506, modificada por la Ley 27.570):**
  - Vigente hasta el 31/12/2029 [29].
  - Bono de crédito fiscal por el 70% de las contribuciones patronales pagadas; 80% por nuevas contrataciones de ciertos grupos (mujeres, personas trans, posgraduados en ingeniería o ciencias, personas con discapacidad, residentes de zonas de menor desarrollo, entre otros) [29b].
  - Ganancias: **reducción del 60% del impuesto para micro y pequeñas empresas** (40% medianas, 20% grandes). Corregido: la "alícuota del 15%" era del texto original de 2019 y la reemplazó la Ley 27.570 [29b].
  - Las micro empresas de menos de 3 años solo deben acreditar la actividad promovida como principal; a los 4 años de inscriptas deben cumplir los requisitos generales del artículo 4. Esta excepción no aplica a servicios profesionales [29b].
  - No confirmé cambios en 2026.
- **Agencia I+D+i / FONTAR:** no encontré una convocatoria 2026 confirmada en fuente oficial (sin confirmar).

**Programas de innovación de operadoras:**
- **YPF Hackathon 2025** (con la Cámara Argentina-Texas): las soluciones ganadoras podían implementarse como **pilotos en refinerías de YPF** y los participantes **conservan la propiedad intelectual**. Los desafíos fueron residuos industriales, fidelización B2B y mantenimiento predictivo de tanques; no hubo desafío HSE [30].
- **Tecpetrol ProPymes:** 141 empresas neuquinas activas en 2025, con capacitación (incluida seguridad industrial) y consultoría. No menciona financiamiento; la digitalización aparece solo de forma general (una charla sobre IA para pymes) [31].
- **Cámara Argentina-Texas:** matchmaking el 21/10/2026 en el polo científico tecnológico de Neuquén ("Neuquén Science and Technology Hub" en la nota). Las inscripciones cerraron el 30/9/2026 [32].
- **ARCAP:** su comisión de corporate venture capital recorrió Neuquén con fondos de inversión (nota del 13/11/2026), sin programas concretos [33].
- No encontré programas abiertos para startups de PAE, Vista o Pluspetrol.
- **Hackathon Vaca Muerta Build:** no encontré información pública de premios ni de pilotos (sin confirmar).

**Compre Neuquino (Ley 3338):**
- Certificación "Empresa Neuquina": tributar en la provincia, generar empleo local y tener mayoría de capital radicado en Neuquén.
- La autoridad de aplicación es el Centro PyME-ADENEU.
- Las certificadas tienen prioridad a igualdad de condiciones técnicas y económicas; eran cerca de 900 certificadas a julio de 2026 [34].
- La cifra del 60% de compras locales **queda sin confirmar**: no aparece en ninguna de las dos notas citadas y el PDF oficial de la ley no abrió (error de certificado).

### 4. Forma legal y comercial

**Sociedad:**
- La SAS nacional (Ley 27.349) se relanzó en la IGJ con las Resoluciones Generales 11 y 12 de 2024 (constitución en hasta 72 horas, con CUIT y libros digitales; puede ser unipersonal) [35].
- En Neuquén, la página del Registro Público de Comercio lista la Resolución DGRPC 01/17 (reglamentación de SAS) y la 02/25 ("Inscripciones digitales"), y enlaza la Resolución DPR 105/20 como "ddjj sellos". No dice si esa declaración es requisito para inscribirse (corregido: antes se daba como exigencia). El trámite digital de SAS vigente queda sin confirmar [36].
- **Choque a tener en cuenta:** constituir en CABA por la IGJ es más rápido, pero la certificación Compre Neuquino pide tributar en Neuquén y mayoría de capital radicado ahí [34].

**Facturación:**
- Monotributo 2026 (corregido): los servicios llegan hasta la **categoría K**. Para julio a diciembre de 2026, el tope anual de la K es de $126,6 millones y el de la H, de $81,9 millones (iProfesional, 15/7/2026). La cifra de $61,3 millones corresponde a la categoría H del período anterior (Cronista) [37].
- [Opinión] Una operadora va a pedir factura A (responsable inscripto) y un contrato anual en dólares supera rápido esos topes.

**Condiciones reales de operadoras** (textos públicos):

*Harbour Energy (ex Wintershall Dea), Argentina, GCOMP/202311* [38]:
- No se aplican las condiciones generales del proveedor salvo acuerdo escrito; la orden de compra prevalece sobre las condiciones solo si lo dice expresamente (1.2).
- Precio fijo, sin ajuste, con renuncia a la teoría de la imprevisión y a la frustración de la finalidad (7.1.2).
- Pago a 30 días de recibida la factura (7.3.1); facturar dentro de los 3 meses de terminado el trabajo o se pierde el cobro (7.2.2).
- Penalidad del 2% del valor total del contrato por día de demora, si se pacta en la orden de compra (8.1.2).
- Garantía de 24 meses desde la entrega (8.2.2).
- Seguros de RC general y de personal (10.5.1).
- **La información y las invenciones del contratista hechas "principalmente sobre la base de la información proporcionada por la Empresa" son de la Empresa** (11.1.1).
- Cláusula de protección de datos personales (11.3).
- Arbitraje CCI con sede en CABA, **en inglés** (12.1); las notificaciones también van en inglés (11.5.1).

*TGS (Condiciones generales de servicios, revisión 9, septiembre de 2019; transportista, no operadora)* [39]:
- Pago a 30 días desde la recepción de la factura certificada.
- Garantía de fiel cumplimiento del **10%** del precio, por garantía bancaria o póliza de caución.
- RC con responsabilidad civil cruzada y renuncia a la subrogación; ART y seguro de vida obligatorio.

*YPF:* las condiciones generales de compra están publicadas, pero el PDF no abrió (conexión reiniciada). No pude verificar su contenido [40].

**Seguros disponibles en Argentina:**
- Chubb ofrece errores y omisiones (E&O) y nombra a "desarrolladores de software" entre las profesiones asegurables.
- Sancor tiene ciberriesgo para pymes que incluye RC por violaciones a la ley de protección de datos personales (la nota no cita el número; es la Ley 25.326).
- No hay precios publicados [41][42].

---

## Qué implica para el producto (concreto)

1. **El diferencial no es "voz + QR + sin señal"**, porque UpKeep lo anuncia [2]. Lo que nos queda:
   - (a) revisión humana obligatoria y trazable: `datos_ia` contra `datos_final`, sin aprobación automática;
   - (b) faltantes e inferidos explícitos, sin inventar datos;
   - (c) español con jerga de yacimiento;
   - (d) que el servidor pueda quedar en la infraestructura del cliente;
   - (e) proveedor neuquino certificable.

   Todo eso hay que **demostrarlo en piloto**, no anunciarlo.
2. **El costo variable es despreciable frente al precio.** [Opinión, cálculo con supuestos]
   - Supuestos: relato de 1 minuto; unos 6.000 tokens de entrada (los prompts del repositorio pesan 9,9 KB, más la foto) y unos 800 de salida.
   - Costo: unos USD 0,003 de audio + USD 0,012 de entrada + USD 0,008 de salida, **unos USD 0,02 por registro**, y hasta unos USD 0,05 con repregunta.
   - Con 1.000 registros por mes en un sitio, son menos de USD 50.
   - Esto **habilita observadores ilimitados** sin riesgo, y refuerza no cobrar por registro. Hay que medirlo en el piloto para confirmarlo.
3. **Una operadora compra con contrato propio.** Pide precio fijo, penalidades, 24 meses de garantía, seguros y quizás una caución del 10%, y paga a 30 días o más. Hace falta un **anexo propio de licencia y propiedad intelectual** que diga que el producto y sus mejoras genéricas son nuestros y que los datos y configuraciones del cliente son del cliente. Si no, una cláusula como la 11.1.1 puede reclamar las mejoras.
4. **La integración es parte de la venta.** Las operadoras ya tienen BPM y gestión documental (SoftExpert, Bizagi) y servicio de campo (ServiceMax). El exporte o la API hacia esos sistemas pesa más que sumar módulos.
5. **La instalación local (on-premise) es un argumento comercial, no solo técnico.** Responde a la cláusula de datos y al artículo 12 de la Ley 25.326. Igual, el audio y el texto siguen yendo a ElevenLabs y Anthropic: hay que declararlo en el contrato.

---

## Recomendaciones (priorizadas)

1. **Sociedad y certificación (meses 0 a 2).**
   - Constituir una SAS con domicilio y tributación en Neuquén, como responsable inscripto.
   - Pedir la certificación Empresa Neuquina al Centro PyME-ADENEU.
   - Consultar a un contador por la exención de Ingresos Brutos de la Ley 2577 (Código Fiscal), Invierta Neuquén y la inscripción en Economía del Conocimiento como micro empresa (reducción del 60% de Ganancias y bono del 70%).
   - Costo: honorarios de escribano y contador (sin cifra confirmada). La alternativa, la SAS en la IGJ, es más rápida pero pierde Compre Neuquino.
2. **Paquete contractual propio (meses 1 a 3), revisado por un abogado:**
   - licencia de uso (SaaS o instalación propia);
   - acuerdo de tratamiento de datos que nombre a ElevenLabs y Anthropic como subencargados;
   - acuerdo de nivel de servicio con soporte en horario hábil;
   - cláusula de propiedad intelectual;
   - tope de responsabilidad igual a 12 meses de abono;
   - texto explícito de que la aplicación **no reemplaza el aviso por radio** y de que la IA propone y decide una persona.

   Cotizar E&O + ciberriesgo (Chubb, Sancor) y caución.
3. **Financiamiento no dilutivo primero.**
   - Impulso Tecnológico ($4M, sola firma) para arrancar.
   - Impulso Económico IADEP (hasta $40M) solo con un contrato firmado.
   - Preparar la carpeta de Innova CFI para la próxima convocatoria (TRL 4 o más se puede justificar con un piloto).
   - No tomar deuda sin un cliente.
4. **Precio del piloto** [Opinión]. Supuestos: una locación o sala; de 10 a 30 equipos con QR; de 1 a 2 cuadrillas; 1 o 2 revisores; 8 semanas, como en la sección 4 de `producto.md`.
   - **Piloto pago cerrado: USD 3.000 a 5.000 + IVA**, facturado en pesos al tipo de cambio del BNA.
   - Incluye puesta en marcha, QR, diccionario de planta, capacitación, informe semanal e informe final.
   - Si el cliente firma el anual dentro de los 30 días del cierre, el 100% se descuenta del primer año.
   - Referencia: implementación de UpKeep de USD 1.500 a 5.000 [3].
5. **Precio del producto** [Opinión]:
   - **Contratista:** USD 350 a 500 por sitio por mes, con observadores ilimitados y 2 revisores.
   - **Operadora:** USD 800 a 1.200 por sitio por mes, con observadores ilimitados y 5 revisores, panel, exportes y soporte prioritario.
   - **Puesta en marcha** de USD 1.500 a 3.000 por sitio nuevo.
   - **Instalación en la infraestructura del cliente:** +30% o licencia anual equivalente, más horas de integración a cotizar.
   - **Excedente** solo si un sitio pasa de 5.000 registros por mes.
   - Justificación: un sitio con 30 observadores en Mitti Premium cuesta unos USD 720 por mes solo en puestos (30 × USD 24) [1]. Mitti ya ofrece precio por sede, así que el precio por sitio no puede quedar muy por encima.
   - Contrato anual con ajuste semestral pactado (cláusulas como la 7.1.2 prohíben ajustar después).
6. **Plan de ventas de 12 meses, equipo de tres** [Opinión]. Roles sugeridos: A, producto y técnica; B, comercial y alianzas; C, implementación y soporte.

| Meses | Objetivo | Acciones | Indicador para seguir |
|---|---|---|---|
| 1 a 2 | Base legal y producto listo para piloto | SAS, certificación, contratos; cerrar el Pendiente 1 de `ESTADO.md` (ficha con claves reales), la corrección S5 (revisor de la sesión) y el panel de indicadores | Contratos tipo revisados; demo real (sin rotulado de prueba) |
| 2 a 4 | 2 pilotos pagos con contratistas medianos | B: 30 contactos con HSE de contratistas (rondas de negocio de ADENEU, ProPymes, la Cámara Argentina-Texas); 10 demos | 2 pilotos firmados |
| 4 a 6 | Ejecutar los pilotos y medir | C en campo una vez por semana; A ajusta el diccionario y los exportes | Criterios de éxito firmados y alcanzados en 1 de 2 |
| 6 a 8 | Primer anual + entrada a una operadora | Caso documentado (con permiso del cliente); B presenta a HSE de la operadora a través del contratista | 1 o 2 anuales; 1 reunión técnica con TI de una operadora |
| 8 a 10 | Piloto en operadora | Cuestionario de seguridad del proveedor (base ISO 27001), instalación en su infraestructura o su nube; integración por exporte | Piloto con la operadora firmado |
| 10 a 12 | Consolidar | 3 a 5 sitios pagos; Innova CFI o IADEP con contrato en mano | Ingreso recurrente que cubra los costos fijos (umbral a definir por el equipo) |

   Supuesto: ciclo de venta de semanas con contratistas y de meses con operadoras. Es una suposición, sin dato. Realista: **3 a 5 sitios pagos al mes 12**.

---

## Riesgos y preguntas abiertas

- **Competencia que ya hace voz + QR + sin señal** (UpKeep) y suites con voz (Donesafe). ¿Qué tan bien anda en español rioplatense y con señal nula? Sin confirmar, porque es un dicho del proveedor. Hay que probarlos.
- **La propiedad intelectual en contratos de adhesión** (como la 11.1.1), el arbitraje en inglés y las penalidades del 2% por día pueden hacer inviable el contrato estándar de una operadora para tres personas. Hay que negociar el anexo.
- **Caja:** pago a 30 días como mínimo, garantía del 10% y precio fijo en un contexto de inflación. Los plazos reales de pago de las operadoras están sin confirmar.
- **Datos personales:** el audio y el texto se procesan fuera del país (artículo 12 de la Ley 25.326, ya señalado). ¿Lo aceptan TI y legales de la operadora? Las opciones son residencia de datos o modelos en la nube del cliente: es una decisión con costo.
- **Compre Neuquino:** ¿el software entra como "rubro con oferta local"? ¿Rige un porcentaje mínimo (el 60% que circula en prensa)? Sin confirmar en el texto de la ley.
- **¿La SAS se constituye en Neuquén o en la IGJ?** El trámite provincial digital está sin confirmar.
- **Beneficios impositivos** (Ley 2577 en el Código Fiscal, Invierta Neuquén, Economía del Conocimiento): ¿aplican a una SAS nueva y chica? Pendiente de consulta con un contador.
- **Premios o pilotos del hackathon Vaca Muerta Build:** no encontré información pública. Hay que preguntarle a la organización.
- **El precio propuesto no está validado con compradores.** Hay que validarlo en las primeras 10 demos.

---

## Fuentes (consultadas el 10/12/2026)

1. https://mitti.com/pricing
2. https://go.upkeep.com/environment-health-safety
3. https://upkeep.com/pricing/
4. https://www.donesafe.com/blog/company/hsi-donesafe-and-workable-partner/ (citada en producto.md)
5. https://apps.apple.com/us/app/velocityehs/id1142669155
6. (Eliminada: la nota de ISHN respondió 403 y el dato sin conexión ahora sale de [5].)
7. https://lumiformapp.com/pricing (el comparador https://www.softwareadvice.com/capa/lumiform-profile/ respondió 403)
8. (Eliminada, ver 7.)
9. https://www.getapp.co.uk/software/2158902/inditia-safe y https://www.capterra.es/software/1113721/Inditia-Safe (ambas respondieron 403; datos tomados del resumen del buscador)
10. https://portalinnova.cl/foco-en-obra-presenta-innovadora-solucion-basada-en-ia-para-prevencion-de-riesgos-y-comportamiento-lean/ (PREVEN IA)
10b. https://apps.apple.com/cl/app/prevn/id1293922669 (Prevn; datos del resumen del buscador)
11. https://ecosistemastartup.com/init-lab-ia-neuquina-que-ypf-prueba-en-vaca-muerta/
12. https://www.softexpert.com/fr/cas-a-succes/tecpetrol/
13. https://diginomica.com/servicemax-maximize-london-drilling-field-service-digital-transformation-tecpetrol (la página de PTC https://www.ptc.com/en/case-studies/tecpetrol-streamlined-third-party-field-service respondió 403)
14. https://go.bizagi.com/rs/741-TEJ-653/images/tecpetrol-case-study_en.pdf
15. (Eliminada: la URL de SafetyCulture redirige a Mitti y ya no menciona Advanced EHS.)
16. https://elevenlabs.io/pricing/api
17. https://platform.claude.com/docs/en/about-claude/pricing
18. https://www.neuquen.gob.ar/financiamiento/wp-content/uploads/2026/01/SUBPROGRAMA-Linea-de-Inclusion-Financiera-Impulso-Tecnologico-2026.pdf
19. https://www.neuquen.gob.ar/financiamiento/wp-content/uploads/2026/07/LINEA-IMPULSO-ECONOMICO-IADEP-2026-vf.pdf
20. https://www.noticiasnqn.com.ar/noticias/2026/12/02/363170-neuquen-presento-nuevas-herramientas-de-financiamiento-e-incentivos-fiscales-para-empresas
21. https://invierta.neuquen.gob.ar/wp-content/uploads/2026/03/Invierta_en_Neuquen.pdf y https://dprneuquen.gob.ar/wp-content/uploads/2023/01/CODIGO-FISCAL-LEY-3363-ENERO-2023.pdf (ambos leídos completos)
22. https://www.noticiasnqn.com.ar/noticias/2025/06/20/315425-neuquen-lanza-un-fondo-de-500-millones-para-potenciar-emprendimientos-tecnologicos
23. https://www.noticiasnqn.com.ar/amp/noticias/2026/12/03/363293-neuquen-otorgara-aportes-de-hasta-20-millones-a-diez-emprendimientos
24. https://www.noticiasnqn.com.ar/noticias/2026/06/05/338255-presentaron-ciencia-en-el-territorio-una-convocatoria-para-financiar-proyectos-que-resuelvan-desafios-de-neuquen
25. https://www.perfil.com/noticias/empresas-y-protagonistas/innova-cfi-se-abrio-la-segunda-convocatoria-para-financiar-startups-tecnologicas-en-todo-el-pais.phtml
26. https://www.neuquen.gob.ar/financiamiento/wp-content/uploads/2025/11/Competitividad-Pyme-2025.pdf (datos tomados del resumen del buscador; el PDF no se pudo leer como texto)
27. https://www.ambito.com/ambito-nacional/neuquen-y-rio-negro-impulsan-herramientas-financieras-estrategicas-los-proveedores-vaca-muerta-n6290800
28. https://www.argentina.gob.ar/ley-de-promocion-de-la-industria-del-software (respondió 502)
29. https://www.argentina.gob.ar/normativa/nacional/ley-27506-2019-324101/texto (texto original de 2019)
29b. https://www.argentina.gob.ar/normativa/nacional/ley-27570-2020-343520/texto (modificación vigente)
30. https://argentinatexas.wildapricot.org/YPF-Hackathon25
31. https://mase.lmneuquen.com/empresas/propymes-tecpetrol-2025-resultados-que-inspiran-n1212516/amp
32. https://worldoil.com/news/2026/9/15/atcc-targets-u-s-vaca-muerta-investment-partnerships-with-october-trade-mission/
33. https://ecosistemastartup.com/?p=131333
34. https://www.noticiasnqn.com.ar/noticias/2026/07/23/344686-cerca-de-900-empresas-ya-obtuvieron-la-certificacion-como-proveedoras-neuquinas y https://mase.lmneuquen.com/empresas/vaca-muerta-impulsa-los-proveedores-locales-ya-son-casi-900-las-empresas-certificadas-neuquen-n1247026 (la Ley 3338 en https://infoleg.neuquen.gob.ar/Leyes/Ley_3338.pdf no abrió por un error de certificado)
35. https://www.noticiasnqn.com.ar/noticias/2024/04/11/294718-el-gobierno-relanza-las-sas
36. https://www.jusneuquen.gov.ar/legislacion-rpc/
37. https://www.iprofesional.com/impuestos/460033-monotributo-cuanto-podes-facturar-por-mes-sin-salir-del-regimen-de-arca y https://www.cronista.com/economia-politica/monotributo-2026-arca-fijo-hasta-cuanto-se-puede-facturar-en-cada-categoria
38. https://www.harbourenergy.com/media/zcudljne/xwd-condiciones-generales-del-contrato-sitio-de-trabajo-de-la-sociedad-argentina-harbour.pdf
39. https://www.tgs.com.ar/wp-content/uploads/2024/11/CondGrales-Servicios-rev9-1.pdf
40. https://edicion.ypf.com/Proveedores/Documents/YPF-GENERAL-PURCHASE-AND-CONTRACTING-CONDITIONS.pdf (no abrió)
41. https://www.chubb.com/ar-es/empresas/lineas-financieras-y-profesionales/responsabilidad-profesional.html
42. https://mercado.com.ar/ruta-digital/sancor-seguros-introduce-cobertura-de-riesgos-ciberneticos-enfocada-en-pymes-argentinas

---

## Verificación

- **Datos revisados:** 137 (cifras, empresas, normas, requisitos, precios y nombres de modelos y parámetros). Los PDF que WebFetch no podía leer (IADEP, Impulso Tecnológico, Harbour, TGS, Bizagi, Invierta Neuquén, Código Fiscal) los descargué y les extraje el texto en local, así que los datos de esos documentos se verificaron contra el texto real. También verifiqué contra el repositorio el modelo por defecto (`claude-sonnet-5-5` en `.env.example`) y el peso de `prompts/` (9.919 bytes).
- **Confirmados sin cambios:** 121.
- **Corregidos (10):**
  1. Ley 27.506, Ganancias: la "alícuota del 15%" era del texto original. Con la Ley 27.570 es una reducción del 60% para micro y pequeñas empresas, 40% para medianas y 20% para grandes. Agregué la fuente [29b], porque el bono del 70%/80% también sale de la 27.570 y no del texto original.
  2. Monotributo: el tope para servicios es la categoría K, no la H (K: $126,6M; H: $81,9M, para julio a diciembre de 2026). Los $61,3M eran de la H en el período anterior.
  3. Invierta Neuquén: no dice "exenciones de hasta 10 años". Dice exenciones de hasta el 100% más estabilidad fiscal por 10 años. El folleto no menciona la economía del conocimiento.
  4. "Prevn / PREVEN IA": son dos productos distintos. PREVEN IA es de Foco en Obra; Prevn es otra app chilena. Separé las filas.
  5. VelocityEHS sin señal: la nota de ISHN respondió 403. El dato se confirma en la ficha de App Store [5]; saqué [6].
  6. ServiceMax en Tecpetrol: la fuente pasó a ser diginomica (PTC respondió 403). El cargo exacto es "IT Project Manager & Head of Applications (HR, HSE, Field Services)".
  7. Advanced EHS a USD 30 con mínimo de 5 puestos: la URL [15] redirige a Mitti y no lo dice, y no encontré otra fuente. Lo saqué.
  8. RPC de Neuquén: la página no dice que la declaración jurada de Sellos sea requisito; solo enlaza la Resolución DPR 105/20.
  9. ProPymes: sí menciona la digitalización, pero solo de forma general (una charla de IA). Lo reformulé.
  10. Harbour 1.2: lo reformulé según el texto. No se aplican las condiciones del contratista, y la orden de compra prevalece solo si lo dice expresamente.
- **Sin confirmar (6):**
  1. Los "19 módulos" de Inditia Safe (Capterra y GetApp respondieron 403; el buscador confirmó el resto).
  2. El precio de Lumiform de unos EUR 20 por usuario.
  3. El 60% de compras locales de Compre Neuquino (no está en ninguna de las dos notas citadas).
  4. El contenido de las condiciones de compra de YPF (el PDF no abrió).
  5. La vigencia actual de la exención de la Ley 2577, porque la Ley 25.922 fue reemplazada.
  6. Los datos de CFI Competitividad Pyme: salen del resumen del buscador sobre el PDF oficial, que no pude leer como texto.
- **Aclaraciones:** agregué detalles que estaban en las fuentes y le faltaban al informe (por ejemplo, el monto de $10M de "Ciencia en el Territorio" y las fianzas por tramo de IADEP). Durante la verificación se agotó el cupo de búsquedas web del turno, así que la consulta sobre la Ley 27.570 se resolvió leyendo directamente su texto oficial.
