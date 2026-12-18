# Normativa, estándares HSE y requisitos de cumplimiento (eje 5)

Fecha: 10/12/2026. Informe del equipo de investigación, guardado tal cual se verificó. Índice y conclusiones en `README.md`.

Consulté todas las fuentes el 10/12/2026 y las verifiqué el mismo día. Esto no es asesoramiento legal. Retomo lo que ya dicen `docs/propuestas/producto.md` y `plataforma-y-seguridad.md`, y lo corrijo donde hace falta sin repetirlo.

## Hallazgos (con fuentes)

### 1. Marco legal argentino de higiene y seguridad, energía y ambiente

- **Ley 19.587 y Decreto 351/79** son la base. La SRT las lista como el marco general [1].
- **Res. SRT 905/2015, Anexo II (funciones del Servicio de Higiene y Seguridad)** [2]. Es lo que más toca al producto:
  - El inciso 16 obliga a "documentar con fecha y hora todas las recomendaciones y acciones efectuadas por el Responsable del Servicio". La documentación debe conservarse adecuadamente en el establecimiento.
  - El inciso 12 obliga a investigar los accidentes con el método "Árbol de Causas" u otro similar. La documentación lleva firma y aclaración.
  - El inciso 1 manda elaborar el Programa de Higiene y Seguridad como parte del Programa Anual de Prevención de Riesgos.
  - **No fija plazos de conservación.**
- **SRT, siniestros graves** [3]:
  - La ART o el empleador autoasegurado los denuncia a la SRT dentro de las 24 horas, con el "Formulario de Denuncia por Siniestro Laboral Grave".
  - La SRT promueve el Árbol de Causas, que no considera la "culpabilidad" como causa.
  - Normas citadas en la página: Res. SRT 283/02, 230/03, 1721/04 y 1392/05. La página describe el PRAM (Programa de Reducción de Accidentes Mortales), pero no dice que lo cree la 1721/04: **ese vínculo está sin confirmar**.
  - No encontré el plazo vigente del informe de investigación: **sin confirmar**.
- **Res. SRT 523/2007:** aprobó las "Directrices Nacionales para los Sistemas de Gestión de la Seguridad y Salud en el Trabajo". La SRT había adoptado antes las directrices de la OIT (ILO-OSH 2001) por la Res. SRT 103/2005. El modelo no exige certificación. El reconocimiento de la implementación se rige por la Res. SRT 1629/2007 [4].
- **Reglas de Oro de la industria petrolera** [5]:
  - El afiche dice "Enmarcado dentro de la Resolución SRT N° 770/13", que creó el ProNaPre (programa de prevención por rama de actividad). La 770/13 fue modificada por la Res. SRT 46/2022, que reemplaza sus artículos 2, 4 y 5 y deroga el 3 [6].
  - Lo firman el Ministerio de Desarrollo Social y Trabajo (Subsecretaría de Trabajo), el Sindicato de Petróleo y Gas Privado (Río Negro, Neuquén y La Pampa) y Tecpetrol.
  - Tiene ocho reglas: seguridad vial, manejo del cambio, trabajo en altura, permiso de trabajo, línea de fuego, operaciones de izado, espacios confinados y aislamiento de energías.
  - Cierra con: "Ante una situación insegura, SUSPENDÉ LA TAREA. Es tu derecho y responsabilidad".
  - La regla vial dice: "No utilizar dispositivos de comunicación (ni siquiera manos libres) mientras conduce".
- **Comisión Mixta de Seguridad e Higiene de Vaca Muerta** [7]:
  - Es paritaria, en el marco del CCT 644/12, y funciona desde 2020. La integran el sindicato, CEPH (productoras) y CASEPE (servicios), con un voto cada uno. La autoridad provincial de seguridad e higiene y la ART MEOPP asisten sin voto.
  - El 18/12/2025 formalizó su estatuto: reuniones mensuales obligatorias, actas formales y decisiones vinculantes solo por consenso.
  - Las partes se comprometen a canalizar ahí todos los planteos de seguridad e higiene.
- **Secretaría de Energía, Res. 24/2004** [8]:
  - Los incidentes ambientales **mayores** se informan a la Subsecretaría de Combustibles dentro de las 24 horas. El informe final va dentro de los 30 días posteriores a la finalización de las tareas de control.
  - Los **menores** no tienen plazo, pero deben estar "debidamente documentados y registrados" y a disposición de la autoridad.
  - La definición de "mayor" está en el Anexo I, que no está en el texto publicado (la página remite al Boletín Oficial): **sin confirmar**.
- **Neuquén:**
  - **Ley 2600, art. 9:** las empresas deben informar a la Subsecretaría de Medio Ambiente y a los municipios adheridos "cualquier hecho accidental, imprevisto" dentro de las 48 horas. La ley también crea el "Certificado de aptitud ambiental de la actividad hidrocarburífera" y remite al Anexo VII del Decreto 2656/99 [9]. El año (2008) no figura en el PDF: **sin confirmar**.
  - **Disposición 1185/21 de la Subsecretaría de Ambiente:** el "Gestor de Incidentes Ambientales", conectado a la plataforma MERE (Manifiesto Electrónico de Residuos Especiales), es obligatorio desde el 23/12/2021. El informe inicial lleva tipo, horario, área y causas, y se pueden adjuntar fotografías [10]. El número de la disposición sale de una nota periodística con el texto dañado: **verificar en el Boletín Oficial**.
  - **Corrección:** la **Ley 3468 es de Neuquén**, no de Río Negro. El PDF está alojado en el sitio del diario *Río Negro*, pero es una ley de la Legislatura neuquina, promulgada el 30/10/2024 [11]. Es una ley de administración laboral: organiza la Secretaría de Trabajo y sus áreas de Policía del Trabajo y Policía de Higiene y Seguridad, con delegaciones regionales "Vaca Muerta" y "Comarca Petrolera". Define la autoridad que inspecciona, pero no contiene requisitos técnicos de higiene y seguridad para yacimientos. No encontré una norma técnica provincial de ese tipo.
- **No encontré una resolución SRT específica para upstream** de 2019 a 2026. Lo sectorial son fichas técnicas orientativas de la Mesa Cuatripartita del Petróleo y Gas de Neuquén, hechas en el marco del ProNaPre. Un ejemplo es la de espacios confinados en la actividad petrolera (SRT, 2022) [12].

### 2. Estándares que piden las operadoras

- **ISO 45001** [13][14][15]:
  - La protección contra represalias por reportar peligros e incidentes se ubica en el **5.1 k)**, y el 5.4 nombra las represalias como barrera para la participación. **La fuente citada [13] no muestra ninguna de las dos cosas** y no conseguí el texto de la norma en una fuente abierta: **sin confirmar por fuente**, aunque coincide con la redacción conocida de ISO 45001:2018.
  - La Amd 1:2024 agregó el cambio climático al 4.1. La página de ISO devolvió 403, y ASSP (mayo de 2024) solo confirma que ISO enmienda sus normas de gestión para incluir el cambio climático: **la cláusula está sin confirmar**.
  - Revisión en curso: según DNV, el DIS salió a mediados de junio de 2026 para una votación de 12 semanas, y la publicación es "likely" en el segundo semestre de 2027 [15]. **ISO no lo confirmó.**
- **ISO 14001:2026** [16]:
  - Se publicó el 15/4/2026 (DNV).
  - La transición es de tres años. Según DNV, los certificados 2015 deben migrar antes de **mayo de 2029**. La página de TÜV SÜD devolvió 403, así que la variante "abril de 2029" queda **sin confirmar**.
  - El trabajo previo no la menciona.
- **IOGP Report 459 (Life-Saving Rules)** [17]:
  - Son 9 reglas. Antes eran 18 (8 básicas y 10 complementarias). El 459-1 trae los Start Work Checks. El 459 está en su versión 3.00, revisada el 1/9/2023.
  - Pauta: intervenir si es seguro hacerlo, reportar al supervisor y escalar. Si una regla no se puede cumplir, no empezar la tarea o detenerla.
  - La página nombra algunas reglas (Working at Height, Work Authorization, Hot Work, Line of Fire). No pude confirmar el listado completo de las 9 en una fuente IOGP abierta.
- **IOGP, definición de evento de alto potencial:** "an event which could have, under slightly different circumstances, realistically resulted in a fatal incident" [18].
- **Tarjetas STOP, programas BBS y formato de observación de YPF:** no encontré documentos primarios públicos. El material de "Inducción HSE Contratistas" [19] pide reportar desvíos y casi accidentes y muestra un proceso de clasificación de incidentes, pero no un formulario. No identifica claramente a la operadora. **Sin confirmar** cómo registra cada operadora.

### 3. Datos personales

- **Ley 25.326 vigente.**
  - El proyecto 3397-D-2026, presentado el 16/7/2026 en Diputados, derogaría las leyes 25.326 y 26.343 [20]. No encontré comisión ni dictamen.
  - Argentina aprobó el Convenio 108+ por la Ley 27.699 (2022). Marval (diciembre de 2022) decía que el depósito de la ratificación estaba pendiente. Palabras del Derecho (abril de 2023) informa que Argentina ya lo había ratificado y que fue el 23.º Estado en hacerlo [21]. Lo más probable es que no se contradigan y que el depósito haya ocurrido entre esas dos fechas. Hay que confirmarlo en el Consejo de Europa.
- **Transferencia internacional** [22]:
  - **Estados Unidos no está en la lista de países adecuados.** Sí están la UE y el EEE, Reino Unido, Suiza, Guernsey, Jersey, Isla de Man, Islas Feroe, Canadá (sector privado), Andorra, Nueva Zelanda, Uruguay e Israel (solo tratamiento automatizado).
  - Mecanismos: consentimiento expreso, excepciones del art. 12, cláusulas modelo de la AAIP (Disp. 60/2016 y Res. 198/2023) y normas corporativas vinculantes (Res. 159/2018). Un contrato que se aparte de los modelos debe presentarse a la AAIP dentro de los 30 días corridos de firmado.
- **DPA de Anthropic (vigente desde el 24/2/2025)** [23]:
  - Solo prevé las cláusulas de la UE (módulos 2 y 3), el anexo del Reino Unido y el de Suiza. **No menciona Argentina** ni dice dónde se procesan los datos.
  - Aviso de brecha sin demora indebida y a más tardar a las 48 horas.
  - Borrado o devolución dentro de los 30 días del fin del contrato. La devolución es solo si se pide en ese plazo.
  - Informe SOC 2 a pedido escrito, "to the extent available". Auditoría externa anual. Las auditorías del cliente se limitan a una cada 12 meses.
  - Subencargados: aviso previo razonable y 15 días para objetar.
- **ElevenLabs** [24][25]:
  - El DPA público usa las cláusulas de la UE, el anexo del Reino Unido, las cláusulas de Brasil y ajustes para Suiza. También puede apoyarse en el EU-US Data Privacy Framework. La lista de subencargados está en compliance.elevenlabs.io, con aviso de 30 días antes de sumar uno nuevo.
  - Residencia de datos: el DPA (§13) la ofrece a pedido y "subject to ElevenLabs' discretion", sin nombrar regiones. Que sea del plan Enterprise y en qué regiones ("UE, India y Singapur" según el trabajo previo, o "EE. UU., UE, India" según otra fuente): **sin confirmar**.
  - **Corrección de la fuente:** la advertencia de que la residencia no impide procesar fuera de la región está en el propio DPA (§13.1), no solo en una fuente secundaria. Son excepciones los subencargados, el soporte y el equipo de moderación.
- **Biometría** [26]:
  - La Res. AAIP 4/2019 es de cumplimiento obligatorio. Según Marval, el dato biométrico es sensible solo cuando su uso puede dar lugar a discriminación.
  - Grabar la voz para transcribirla, sin identificar a nadie por la voz, probablemente no sea un tratamiento biométrico. **A validar con un abogado.**
  - El relato puede contener datos de salud (lesiones), que sí son sensibles.
- **AAIP, "Guía para entidades públicas y privadas en materia de Transparencia y Protección de Datos Personales para una Inteligencia Artificial responsable" (2024)** [27]: recomienda una evaluación de impacto en la etapa de diseño, documentación de las acciones, auditorías y revisiones, y señala como riesgo la falta de trazabilidad.

### 4. Ciberseguridad que piden a proveedores

- **Norma de Ciberseguridad de YPF** (pública, 8 páginas, metadatos del 21/5/2024) [28]. Pide, entre otras cosas:
  - firma del compromiso de confidencialidad por el personal y los terceros (4.1.1);
  - para dispositivos móviles y trabajo remoto, un registro específico de auditoría con revisión regular (4.1.2);
  - separación de ambientes (4.8.1);
  - revisión de logs (4.8.3);
  - escaneo de vulnerabilidades de activos "de la Compañía y de terceros" (4.8.4);
  - seguridad para comprar o desarrollar software (4.10.1);
  - relación con proveedores con niveles de seguridad definidos y acordados en los contratos (4.12.4);
  - cumplimiento de la Ley 25.326 (4.14.1 y 4.14.3);
  - firma digital (4.14.2);
  - sistemas industriales OT (4.15);
  - seguridad en la nube, que distingue IaaS, PaaS y SaaS (4.16).
- **IEC 62443:**
  - Flavia Méndez (Cyber Summit) dice que "cada vez más operadoras" la incorporan como requisito mínimo para proveedores y contratistas, sin nombrar ninguna. Es una tendencia, no una obligación formal [29].
  - La parte para proveedores de servicios es la IEC 62443-2-4:2023, edición 2.0, publicada el 15/12/2023 [30]. Apunta a proveedores que integran o mantienen soluciones de automatización industrial. Que no aplique a una aplicación administrativa como ObseX es interpretación nuestra.
- **Infraestructura crítica:** la Res. 1523/2019 de la Secretaría de Gobierno de Modernización define los sectores en su Anexo I [31], pero el anexo no está en la página consultada, así que **que incluya Energía está sin confirmar**. Los artículos no imponen obligaciones a proveedores.
- **CAIQ (Cloud Security Alliance)** [32]:
  - El cuestionario (la página actual muestra la v4.1) se descarga incluso sin cuenta. STAR Level 1 es una autoevaluación que se presenta directamente o por Valid-AI-ted (puntuación automatizada).
  - Que STAR Level 1 sea sin costo y que Valid-AI-ted cueste USD 595: **sin confirmar**. Las páginas no muestran precios.
  - La CSA STAR Attestation es el camino SOC 2 con un contador. No lo verifiqué en esta pasada.
  - No investigué los criterios de SOC 2 en la fuente de la AICPA.

### 5. Áreas clasificadas (atmósferas explosivas)

- **Decreto 351/79, Anexo VI** [33]:
  - En ambientes inflamables o explosivos, los interruptores van fuera de la zona de peligro (3.1.2) y la instalación va en cañerías y artefactos antideflagrantes (3.3.2.1).
  - Los materiales de instalaciones especiales "deberán estar aprobados por organismos oficiales" (3.4.3).
  - Elegir el material adecuado es responsabilidad del usuario (3.4.4).
  - Remite a la reglamentación de la AEA y a "normas nacionales o internacionales vigentes".
- **AEA 90079:** "Reglamentación sobre atmósferas explosivas". Una revista técnica de 2022 cita sus partes 14 ("Proyecto, selección y montaje de las instalaciones eléctricas") y 17 ("Inspección y mantenimiento") [34]. No accedí al texto de la reglamentación.
- **CPIQ, Res. 4/2017** (Boletín Oficial del 10/10/2017): crea el Registro Nacional de Especialistas en Clasificación de Áreas Peligrosas, con referencia a IEC 60079 y NEC 500 a 517. La inscripción vale tres años [35].
- **Certificación Ex:** IRAM certifica productos eléctricos para atmósferas explosivas [36]. **No encontré una norma que haga obligatoria la certificación Ex** de equipos portátiles en Argentina: **sin confirmar**.
- **IEC TS 60079-48:2023** (28/11/2023) [37]:
  - Guía para dueños y operadores que usan equipos electrónicos portátiles o personales **sin certificado** en áreas con nivel de protección Gb, Gc, Db o Dc. Complementa la IEC 60079-14.
  - No sirve para certificar.
- **Regulador noruego (Ptil, hoy Havtil), carta del 12/5/2020** [38]:
  - Advierte que, por ser portátil, un equipo aprobado para zona 2 puede usarse sin querer en zona 1.
  - Offshore, la IEC 61892 (cap. 13.5.3) fija la zona 1 (EPL Gb) como mínimo para equipos portátiles de comunicación.
  - En tierra, la NEK 420A (cap. 5.10) prohíbe pasar un equipo portátil a un área que exige un nivel de protección mayor sin protegerlo de otra forma, y recomienda que el equipo cumpla con el nivel más alto de los lugares donde se va a usar.
- **Guía EEMUA 241, según material del Energy Institute (secundario):** primero se pregunta si el equipo puede quedar fuera del área, después si hay uno certificado y, si no, se hace una evaluación de riesgos [39]. **Sin confirmar**: la fuente devolvió 403.
- **Dispositivos certificados:**
  - **Pepperl+Fuchs Smart-Ex 03 DZ1:** Android 15, verificado como Android Enterprise Recommended, Zona 1/21 y División 1. Marcado ATEX II 2G Ex ia IIC T4 Gb, certificado IECEx EPS 23.0021X. Tiene un botón programable de PTT y alarma, botones para trabajador solitario y una cámara principal de 13 MP [40]. La compatibilidad con PWA, Chrome y los servicios de Google **no figura**.
  - **BARTEC SP9EX1:** ATEX/IECEx Zona 0/1/21 y NEC Clase I, II y III, División 1, según la página del fabricante [41].

## Qué implica para el producto

1. **ObseX no es un canal de notificación regulatoria, y tiene que decirlo.** Siniestro grave (ART, 24 h), incidente ambiental mayor (SE, 24 h), Neuquén (48 h, Ley 2600, Gestor de Incidentes en MERE): todo eso va por canales oficiales que ObseX no reemplaza. Es la misma lógica que la regla 5 del proyecto con la radio. Si una observación describe un derrame o una lesión, la ficha debería mostrarle al revisor un aviso propuesto ("posible incidente: revisá si corresponde notificar"). El aviso no notifica nada y no lo decide la IA.
2. **El registro de incidentes ambientales menores sí puede ser ObseX** (Res. SE 24/2004: "debidamente documentados y registrados"). Eso exige poder exportar y conservar sin alteraciones. Es un argumento de venta concreto.
3. **Aprobación con trazabilidad de nivel 905/2015.** La aprobación del revisor tiene que dejar persona (no un campo libre), fecha y hora, y lo que cambió entre `datos_ia` y `datos_final`. Además, una exportación que el responsable pueda firmar. Hoy hay una contraseña compartida y sesiones en memoria, y eso no alcanza.
4. **Dos horas distintas en la ficha.** Por las áreas clasificadas y por la regla vial, el relato muchas veces se va a grabar *después*, fuera de la zona o con el vehículo detenido. Hace falta una "hora de la observación" (la declara el operador o la propone la IA a partir del relato) separada de la "hora de registro". Si no, la trazabilidad miente.
5. **El producto no puede empujar a sacar el celular en zona clasificada ni al volante.** Los QR pegados en equipos dentro de áreas clasificadas invitan a escanear con un teléfono común en zona 1 o 2. La ubicación de las etiquetas tiene que respetar la clasificación de cada instalación, y eso lo decide el especialista del cliente, no nosotros.
6. **La no represalia es un requisito, no un detalle.** ISO 45001 (5.1 k, a confirmar contra el texto de la norma), el Árbol de Causas "sin culpables" y una comisión con el sindicato adentro: el informe público del QR nunca debería mostrar quién reportó, y la IA no debería atribuir culpas en la ficha.
7. **Transferencia internacional: el DPA de Anthropic no resuelve Argentina.** Sus cláusulas son de la UE, Reino Unido y Suiza. Con EE. UU. como destino no adecuado, hace falta un mecanismo argentino (cláusulas modelo de la AAIP) o el consentimiento, que en una relación laboral es débil. Si ElevenLabs procesa en la UE (destino adecuado), la voz quedaría mejor parada, aunque su propio DPA admite procesamiento fuera de la región elegida (subencargados, soporte, moderación). Hay que confirmar el alcance por escrito.
8. **Ciberseguridad.** El índice de la norma de YPF sirve como lista de control de lo que van a preguntar. Hoy fallaríamos en usuarios individuales, revisión de logs, gestión de vulnerabilidades, separación de ambientes y túnel efímero. Es lo que ya plantea `plataforma-y-seguridad.md`; esto lo confirma con una fuente de una operadora.
9. **Categorías de la ficha.** Alinearlas a las Reglas de Oro locales y a IOGP 459 haría que el reporte "hable el idioma" del comprador. Tiene que ser un catálogo configurable por cliente, no un listado inventado por nosotros.

## Recomendaciones (priorizadas)

1. **Antes de cualquier piloto:**
   - Firmar cláusulas modelo de la AAIP (Res. 198/2023) con Anthropic y con ElevenLabs, o documentar por qué no hacen falta. Pedir a ElevenLabs por escrito la región de procesamiento, el alcance de las excepciones del §13.1 de su DPA y si el modo sin retención cubre voz a texto.
   - Hacer la evaluación de impacto que recomienda la guía de la AAIP.
   - Avisar en pantalla qué se envía a quién.
2. **Producto, con poco costo y sin dependencias nuevas:**
   - Agregar la hora de la observación, separada de la hora de registro.
   - Mostrar avisos fijos: "no uses el celular en áreas clasificadas salvo equipo certificado" y "no grabes manejando".
   - Agregar el aviso propuesto de "posible incidente reportable", con los canales oficiales como texto.
   - Sacar del informe público del QR el nombre de quien reportó.
3. **Registro de auditoría de solo agregado y usuarios individuales** (ya propuesto en el punto 2.5 de `plataforma-y-seguridad.md`). La Res. 905/2015 (inc. 16) y la norma de YPF (4.1.2 y 4.8.3) lo vuelven obligatorio.
4. **Material de venta:**
   - Matriz de una página: ISO 45001:2018 (5.1 k, 5.4, 6.1.2, 7.5, 9.1 y 10.2; numeración a confirmar contra el texto de la norma), ISO 14001:2026 (aspectos ambientales y registros; **numeración 2026 sin confirmar**), Res. SRT 523/07 y 905/15, Res. SE 24/2004.
   - Completar el CAIQ y, si conviene, presentarlo en STAR Level 1 (costo sin confirmar).
5. **Probar la página instalable en un Smart-Ex 03** o equivalente antes de prometer uso en zona 1. Hay que confirmar que funcionen Chrome y el micrófono.
6. **Presentar el piloto ante la Comisión Mixta o el sindicato**, con la política de no represalia y el tratamiento de la voz por escrito.
7. **Diferir:** ISO 27001 y SOC 2 hasta que un contrato los exija; IEC 62443 solo si algún día se integra con OT. Declarar por escrito que ObseX no se conecta a SCADA ni a sistemas de control.

## Riesgos y preguntas abiertas

- ¿Qué incidentes "mayores" define el Anexo I de la Res. SE 24/2004? ¿Sigue vigente sin cambios? ¿El texto de la Disposición 1185/21 de Neuquén coincide con lo que dice la prensa?
- ¿Hay obligación argentina de certificación Ex para equipos portátiles? No la encontré. Lo determinante va a ser la política interna de cada operadora.
- ¿Dónde procesa Anthropic los datos de la API? ¿Acepta anexar cláusulas modelo de la AAIP? El DPA no lo dice.
- ¿Cuánto tiempo conservar? **Corrección:** según la fuente citada, las acciones de la LRT prescriben a los 2 años (art. 44) y la acción civil por accidentes de trabajo también, por el art. 2562 inc. b) del CCyC. El plazo general de 3 años del art. 2561 no aplica a ese caso. El autor critica esa diferencia como incongruente [42]. Lo fija el abogado junto con el sistema de gestión del cliente.
- Riesgo de producto: si la herramienta se percibe como vigilancia (voz, nombre, foto), el sindicato puede resistirla. Si se percibe como canal de denuncia regulatoria, se suma riesgo legal por demoras.
- ¿Qué formato de observación usa hoy cada operadora objetivo (tarjeta STOP o propio)? No hay fuentes públicas: hay que preguntarlo en el piloto.
- Las fechas de ISO 45001:2027 vienen de certificadoras, no de ISO.

## Fuentes

1. https://www.argentina.gob.ar/node/233422
2. https://www.argentina.gob.ar/normativa/nacional/246509/texto
3. https://www.argentina.gob.ar/srt/prevencion/programas/investigacion-accidentes
4. https://www.argentina.gob.ar/srt/prevencion/sistemas-gestion-salud-seguridad ; https://www.argentina.gob.ar/normativa/nacional/norma-127249/texto
5. https://www.argentina.gob.ar/sites/default/files/afiche_reglas_de_oro_de_la_industria_petrolera_0.pdf
6. https://www.argentina.gob.ar/normativa/nacional/213397/texto ; https://www.argentina.gob.ar/normativa/nacional/369623/texto
7. https://www.noticiasnqn.com.ar/noticias/2025/12/19/325341-formalizaron-el-estatuto-de-la-comision-mixta-de-seguridad-e-higiene-en-vaca-muerta
8. https://www.argentina.gob.ar/normativa/nacional/91790/texto
9. https://faolex.fao.org/docs/pdf/arg153330.pdf (Ley 2600 de Neuquén)
10. https://mase.lmneuquen.com/incidentes/petroleras-informaran-tiempo-real-los-incidentes-ambientales-n872725
11. https://www.rionegro.com.ar/wp-content/uploads/2025/05/Ley_3468.pdf (Ley 3468 de Neuquén, alojada en el sitio del diario *Río Negro*)
12. https://argentina.gob.ar/sites/default/files/ft_espacios_confinados_web.pdf
13. https://iso-9001-checklist.co.uk/ISO-45001/5.4-consultation-and-participation-of-workers.htm (secundaria; no confirma 5.1 k ni las represalias en 5.4)
14. https://www.iso.org/standard/88428.html (devolvió 403) ; https://www.assp.org/news-and-articles/update-on-iso-management-systems-standards
15. https://www.dnv.com/assurance/Management-Systems/new-iso/transition/revision-iso-45001/
16. https://www.dnv.com/news/2026/new-edition-of-iso-14001-published/ ; https://www.tuvsud.com/en/knowledge-hub/articles/iso-14001-2026-revision-current-status (devolvió 403)
17. https://www.iogp.org/life-savingrules/ ; https://www.iogp.org/bookstore/product/life-saving-rules/ (redirige a https://idms.iogp.org/Documents/555)
18. https://www.iogp.org/workstreams/safety/safety/iogp-fatality-and-permanent-impairment-injury-definitions/
19. https://auditium.com.ar/cms/page/file/id/69
20. https://digitalpolicyalert.org/event/42320-chamber-of-deputies-introduced-personal-data-protection-law-bill-no-3397-d-2026-including-data-protection-regulation ; https://abogados.com.ar/nuevo-proyecto-de-ley-de-proteccion-de-datos-personales/39762
21. https://www.marval.com/Publicacion/argentina-aprueba-y-se-convierte-en-parte-del-convenio-108-14369?lang=es ; https://www.palabrasdelderecho.com.ar/articulo/4228/Argentina-ratifico-el-Convenio-108-sobre-proteccion-de-datos
22. https://www.argentina.gob.ar/aaip/datospersonales/transferencias-internacionales
23. https://www.anthropic.com/legal/data-processing-addendum
24. https://elevenlabs.io/dpa
25. https://compound.law/en-DE/tools/elevenlabs-dpa/ (secundaria)
26. https://www.marval.com/publicacion/mejores-practicas-en-la-aplicacion-de-la-ley-de-proteccion-de-datos-personales-13318 ; https://argentina.gob.ar/normativa/318874_res4AAIP_pdf/archivo
27. https://argentina.gob.ar/sites/default/files/aaip-argentina-guia_para_usar_la_ia_de_manera_responsable.pdf
28. https://sustentabilidad.ypf.com/assets/docs/es/norma-de-ciberseguridad-uv.pdf
29. https://www.iprofesional.com/tecnologia/459266-el-riesgo-oculto-en-vaca-muerta-ciberataques-a-la-energia-critica
30. https://webstore.iec.ch/publication/67631
31. https://www.argentina.gob.ar/normativa/nacional/norma-328599/texto
32. https://cloudsecurityalliance.org/star/self-assessment/ ; https://cloudsecurityalliance.org/artifacts/star-level-1-security-questionnaire-caiq-v4
33. https://www.argentina.gob.ar/normativa/recurso/32030/dto351-1979-anexo6/htm
34. https://editores-srl.com.ar/sites/default/files/si_farina_20220810_ambiente_e_instalaciones_electricas.pdf
35. https://www.boletinoficial.gob.ar/detalleAviso/primera/172107/20171010
36. https://www.iram.org.ar/wp-content/uploads/2023/05/Folleto-Entornos-Explosivos.pdf
37. https://webstore.iec.ch/publication/66140
38. https://www.havtil.no/contentassets/c6806ebf91dc4eceb6d6a2e2daafe242/2020_1036_eng-likelydende-brev-anskaffelse-og-bruk-av-barbart-elektronisk-kommunikasjonsutstyr-i-eksplosjonsfarlige-omrader-pa-petroleumsanlegg.pdf
39. https://www.energyinst.org/__data/assets/file/0011/636914/Handout-for-managing-the-presence-and-operation_final.pdf (devolvió 403; queda solo el resumen del buscador)
40. https://www.pepperl-fuchs.com/en/products-gp25581/143891
41. https://bartec.com/products-solutions/product-finder/product-detail/bartec-sp9ex1-smartphone/
42. https://abogados.com.ar/el-plazo-de-prescripcion-de-la-accion-civil-por-infortunios-del-trabajo-conforme-el-codigo-civil-y-comercial-de-la-nacion/17373 ; https://ar.vlex.com/vid/sentencia-n-22797-superior-1034396802

## Verificación

- **Datos revisados: unos 80.** Abrí 38 de las 42 fuentes. Los PDF comprimidos los leí con `pdftotext`. No abrí [1], la segunda URL de [26], la de vLex de [42] ni la de [4] (502). El cupo de búsquedas web de la sesión ya estaba agotado, así que no pude buscar fuentes alternativas: solo abrí las URL citadas y algunas directas.
- **Confirmados: unos 61.** Res. 905/2015 (incisos 1, 12 y 16, sin plazos); siniestros graves en 24 h y Árbol de Causas; Res. SE 24/2004 (24 h, 30 días, menores registrados, Anexo I no publicado); el texto completo de las Reglas de Oro; la 770/13 modificada por la 46/2022; la Comisión Mixta; el art. 9 de la Ley 2600 (48 h); la Disp. 1185/21 y MERE (desde el 23/12/2021); la ficha de espacios confinados; ISO 14001:2026 (15/4/2026, 3 años); el DIS de ISO 45001 (2027 según DNV); IOGP 9 de 18, 459-1, pautas y la definición de alto potencial; el proyecto 3397-D-2026; la Ley 27.699; la lista AAIP de países adecuados y sus mecanismos; todo el DPA de Anthropic; el DPA de ElevenLabs (cláusulas y lista de subencargados); la Res. AAIP 4/2019; la evaluación de impacto en la guía de IA; los 11 apartados de la norma de YPF y sus 8 páginas; la cita sobre IEC 62443; la IEC 62443-2-4:2023; la Res. 1523/2019 sin obligaciones para proveedores; el Anexo VI del Decreto 351/79; AEA 90079 (partes 14 y 17); CPIQ 4/2017; la certificación IRAM; la IEC TS 60079-48; la carta de Ptil; el Smart-Ex 03; el material de inducción a contratistas.
- **Corregidos: 9.**
  1. La Ley 3468 es de **Neuquén** (2024, administración laboral y Policía de Higiene y Seguridad), no de Río Negro.
  2. El organismo de la Ley 2600 es la "Subsecretaría de Medio Ambiente".
  3. La prescripción de la acción civil por accidentes de trabajo es de 2 años (CCyC art. 2562 inc. b), no de 3 (art. 2561).
  4. El estado del Convenio 108+ se aclaró por fechas: pendiente en diciembre de 2022, ratificado según la fuente de abril de 2023.
  5. ISO 14001: la fecha límite según DNV es mayo de 2029 ("abril" sin fuente).
  6. El título exacto de la guía de IA de la AAIP.
  7. ElevenLabs: la salvedad de la residencia está en el propio DPA (§13.1). Se suma el aviso de 30 días para subencargados y las cláusulas de Brasil y el DPF.
  8. Las zonas del BARTEC SP9EX1 son 0/1/21 y División 1.
  9. Res. 523/2007: el vínculo con la OIT es por la Res. 103/2005. La fuente dice "no exige certificación", no "voluntaria".
- **Sin confirmar: 11.**
  1. ISO 45001 5.1 k) y las represalias en el 5.4 (la fuente citada no lo dice).
  2. La Amd 1:2024 con el cambio climático en el 4.1 (403).
  3. ISO 14001 "abril de 2029" (TÜV SÜD, 403).
  4. Que la Res. SRT 1721/04 sea el PRAM.
  5. El año 2008 de la Ley 2600.
  6. El número de la Disp. 1185/21 (prensa con el texto dañado).
  7. Las regiones de residencia de ElevenLabs y que dependan del plan Enterprise.
  8. Energía en el Anexo I de la Res. 1523/2019 (anexo no visible).
  9. STAR Level 1 gratis y Valid-AI-ted a USD 595.
  10. La secuencia de EEMUA 241 (403).
  11. La CSA STAR Attestation como camino SOC 2 (no verificada).

  Siguen abiertos, como ya decía el informe, la definición de incidente "mayor" (Anexo I de la Res. SE 24/2004), el listado nominal de las 9 reglas IOGP y la obligatoriedad de la certificación Ex en Argentina.
