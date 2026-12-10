# Realidad operativa de campo en Vaca Muerta (eje: campo)

Fecha: 10/12/2026. Informe del equipo de investigación, guardado tal cual se verificó. Índice y conclusiones en `README.md`.

## Hallazgos (con fuentes)

Las páginas se consultaron el 10/12/2026 y la verificación se repitió ese mismo día. "Resumen del buscador" indica que no se pudo abrir la página: esos datos tienen menos peso.

### 1. Conectividad en yacimientos y plantas

- **Las operadoras ya tienen satelital, pero para sus máquinas.** Según LM Neuquén (Más Energía), YPF supervisa "más de 2.000 pozos" desde su centro RTIC, que "fue puesto en marcha en agosto de 2025". Hay "más de 300 recursos de campo" conectados con antenas Starlink. La nota no dice que el personal use ese enlace. [1]
- **Starlink llegó a saturarse en una zona petrolera.**
  - En Rincón de los Sauces, en una entrada del 23/02/2025, un blog informa que desde hacía "varios meses" Starlink no daba altas residenciales por falta de capacidad. Las altas de empresa y las itinerantes seguían habilitadas.
  - El blog atribuye la saturación a kits instalados en pozos, según "fuentes de la industria" que no identifica. Es un blog de viajes, así que la fuente es débil. [2]
- **Redes LTE privadas en la cuenca:**
  - Vista y Telefónica acordaron fibra y 4G para las operaciones de Vista. La primera celda 4G se instaló en el área Borde Montuoso de Bajada del Palo Oeste, para el SCADA, y Vista se presentó como "la primera operadora de Vaca Muerta" en usarlo "sobre 4G privado". **Las notas son de junio y julio de 2019** (El Economista, 27/06/2019; DPL News, 01/07/2019). [3]
  - Telcosur (TGS) extendió durante 2024 sus contratos con Telecom y AMX, que incluyen "redes LTE para yacimientos en la cuenca Neuquina" (nota del 21/03/2025). No dice qué yacimientos ni si las redes sirven para el personal. [4]
- **Marco legal para redes privadas:** la Resolución ENACOM 1111/2025 crea los SPIBA (Sistemas Privados Inalámbricos de Banda Ancha). Se firmó el 21/08/2025, se publicó en el Boletín Oficial el 25/08/2025 y rige desde el 24/10/2025 según abogados.com.ar.
  - Atribuye la banda de 2300 a 2400 MHz al servicio móvil. La 3GPP la llama "B40", y la resolución la menciona en los considerandos. Son redes 4G y 5G.
  - El uso general se limita a un área, predio o recinto que "no puede exceder los 400 km2".
  - Prohíbe expresamente usar estos sistemas para prestar servicios TIC de cualquier tipo.
  - La condición de instalarlas "únicamente en lugares donde no hay mercado ni cobertura para un servicio público" aparece en Los Andes, no en el texto de la resolución. [5][6][7]
- **Radio:**
  - Kapsch y Rohill ampliaron la red TETRA de YPF en Neuquén y Mendoza con 9 estaciones base, entre noviembre de 2017 y enero de 2018. [8]
  - Oldelval integró comunicaciones digitales de Motorola Solutions, con centro de despacho, a lo largo de unos 1.700 km de traza. Lo ejecutó ProRadio en 2020 (nota del 11/11/2021). Antes, "sus operarios no contaban con un sistema integrado de comunicaciones". [9]
  - Hay proveedores locales de radio VHF para operadoras, según el resumen del buscador: sin confirmar.
  - No encontré qué radios portátiles se usan hoy en locación: sin confirmar.
- **Cobertura celular pública en Ruta 7, Añelo y las locaciones:** no encontré datos publicados, ni de ENACOM ni de las compañías de celular. Sin confirmar.

### 2. Dispositivos

- **Celulares certificados para áreas peligrosas: Pepperl+Fuchs (ex ecom) Smart-Ex 03.**
  - Trae Android 15, parches de seguridad hasta el cuarto trimestre de 2032 y certificación Android Enterprise Recommended. Tiene PTT y botones programables. [10]
  - La versión DZ1 (Zona 1/21 y Div. 1) tiene marcado II 2G Ex ia IIC T4 Gb y Ex ia IIIC T135 °C Db, para Ta de -20 a +60 °C.
  - Certificados: EPS 23 ATEX 1 094 X e IECEx EPS 23.0021X. Salen de la hoja de datos de Pepperl+Fuchs, no de la base del organismo certificador.
  - Otras variantes DZ1 tienen otro certificado ATEX (por ejemplo, EPS 23 ATEX 1 100 X), así que hay que verificar el código exacto del modelo. [11]
  - El precio no está publicado.
- **Norma argentina:** no encontré una que obligue a certificar Ex los celulares en zonas clasificadas de yacimientos.
  - IRAM ofrece certificar productos eléctricos para zonas potencialmente explosivas, pero su folleto no dice que sea obligatorio (resumen del buscador; el PDF no se pudo leer). [12]
  - Tampoco encontré políticas publicadas de las operadoras sobre el uso del celular en locación. Sin confirmar: es una pregunta para el cliente.
- **Distribución con MDM (Intune y Android Enterprise)**, según Microsoft (doc. actualizada al 17/11/2026) [13]:
  - Un "web link" de Managed Google Play aparece en la lista de apps como una más y abre en el navegador.
  - Los modos de pantalla completa, standalone y minimal UI solo funcionan con Chrome.
  - Si la política de protección de apps fija "Receive data from other apps" en "Policy managed apps", el link no abre en el contexto corporativo de Edge: abre en modo personal o InPrivate.
  - Las apps se pueden asignar a perfiles de trabajo personales (BYOD), a corporativos (COPE/COBO) y a dedicados, sin que el usuario tenga que aprobar la instalación.
  - Un APK privado se sube desde Intune sin cuenta de desarrollador de Google.
  - Google dice que el modo de visualización del web app necesita Chrome (`com.android.chrome`) y que Google refresca periódicamente el envoltorio de Chrome. [14]
- **Celular personal o corporativo en contratistas:** no encontré datos públicos de cuál predomina. Sin confirmar.
- **El personal ya usa el celular para seguridad.**
  - PASE es una app del sindicato con YPF, Tecpetrol, Vista, PAE, Pluspetrol, PECOM, Tenaris y Pampa Energía, entre otras.
  - Tiene más de 40.000 usuarios. Unos 25.000 terminaron los primeros cursos, "Reglas que Salvan Vidas" y "Autoridad para detener una tarea".
  - Aprobarlos da el "Pasaporte Seguro", una de las condiciones para entrar a los yacimientos de la cuenca.
  - La nota no tiene fecha de publicación. [15]
  - Esto corrige y amplía `producto.md`: no es solo capacitación, es credencial de ingreso.

### 3. Turnos, distancias y clima

- **Diagramas.** No encontré "14x14" en ninguna fuente.
  - La adenda de Vaca Muerta (31/01/2017), art. 14, permite jornadas de hasta 12 horas "en un diagrama de trabajo de 2x1". [16]
  - Según un gerente de una contratista citado por EconoJournal (30/10/2024), "la mayoría de los servicios" trabaja 14x7, y el 7x7 es excepcional.
  - Rucci (Petroleros Privados) pidió 1x1 "al menos en algunos servicios estratégicos" y vincula los accidentes con "la falta de un descanso apropiado". La misma nota menciona también el 7x7 como objetivo.
  - Según la misma nota, los petroleros privados de la cuenca "son unos 26.000". [17]
  - Los jerárquicos y profesionales con certificación en operación direccional pasaron de 2x1 a 1x1, "pernoctando en la locación" (El Cronista, 03/09/2024). [18]
- **Horas de traslado ("horas taxi").** Según El Cronista, la adenda las eliminó [16]. Según fuentes empresariales citadas por EconoJournal, el texto firmado no las eliminaba (resumen del buscador). Sin confirmar.
- **Viento.**
  - Según El Cronista (resumen del buscador, sin confirmar con la nota original), la adenda dejó en manos de las empresas la decisión de parar por viento fuerte.
  - El 17/11/2025, Protección Civil de Neuquén informó ráfagas de más de 70 km/h en algunos sectores: hasta 79 km/h pronosticados en El Chocón, 60 km/h en Plaza Huincul y "viento fuerte" en Añelo. Hubo polvo en suspensión con problemas de visibilidad en El Chocón y Centenario. [19]
  - Las ráfagas de "hasta 90 km/h" no aparecen en esa fuente: sin confirmar.
- **Frío y nieve.**
  - A fines de junio de 2026 se midieron entre -7 y -8 °C. Se pronosticaron hasta -10 °C, pero solo en zonas cercanas al límite con Chile, no en Vaca Muerta, y máximas de 3 °C (pronóstico, LM Neuquén, 30/06/2026). [20]
  - El 31/07/2026 la nieve impidió volver a casa a "numerosos operarios". Se evaluaba alojarlos en bases y comedores de los yacimientos. [21]
  - El 06/08/2026 un temporal dejó intransitables los accesos de Tratayén, cerca de Añelo, y cortó la Ruta 7 varias horas. "La situación se repite, año a año." [22]
- **Ruido.** Boletín n.º 17 del regulador de Queensland (25/07/2022); la página dio 403 y los datos salen del resumen del buscador:
  - Midió dos equipos de perforación, uno de workover y dos de cementación.
  - Muestreo de área (LAeq, no exposición personal de 8 horas): bombas de lodo, 105,4 dBA; cementación, 112,8 dBA.
  - 26 resultados por encima de 85 dBA.
  - El objetivo de 82,2 dBA para un turno de 12 horas no aparece en lo consultado: sin confirmar. [23]
  - Es de otro país, pero los equipos son del mismo tipo.

### 4. Relación laboral

- **Comisión Mixta.** El 18/12/2025 se firmó el estatuto de la Comisión Mixta Paritaria de Seguridad e Higiene de Vaca Muerta. [24]
  - Integrantes con voto (uno cada uno): el sindicato, CEPH (operadoras) y CASEPE (servicios).
  - Participan sin voto la autoridad provincial y MEOPP ART.
  - Hay reuniones mensuales obligatorias con actas.
  - Según MEOPP, las decisiones de las subcomisiones técnicas obligan si hay consenso de todas las partes.
- **Actas de mayo de 2023 (30/05/2023).** Firmaron el sindicato, las cámaras CEOPE y CEPH, Jerárquicos, la SRT y las secretarías de Trabajo de Neuquén y Río Negro. [25]
  - Los temas fueron "Reglas que Salvan Vidas" (que el trabajador conozca su facultad de detener una maniobra) y la evacuación aérea.
  - Rucci cuestionó que solo 6 de las 20 productoras participaran.
- **Reglas de Oro.** El afiche oficial (Subsecretaría de Trabajo y sindicato) dice, según el resumen del buscador porque el PDF no se pudo leer: "Ante una situación insegura, SUSPENDÉ LA TAREA. Es tu derecho y responsabilidad." [26]
- **Tecnología y vigilancia.** No encontré una postura publicada del sindicato sobre registro o vigilancia de trabajadores.
  - Sobre los cambios en la industria, "admiten que la industria cambia", pero "la transición no puede financiarse con pérdida de derechos".
  - Rechazan la multiplicidad de tareas que diluya categorías y que la empresa compense a su criterio horas extra con días libres (banco de horas) (Letra P, 02/03/2026). [27]
- **Ley de Contrato de Trabajo:**
  - Art. 70: los controles personales "deberán siempre salvaguardar la dignidad del trabajador".
  - Art. 71: los controles "relativos a la actividad del trabajador" "deberán ser conocidos por éste".
  - Art. 72: la autoridad de aplicación puede verificar que no afecten la dignidad del trabajador. [28]

### 5. Jerga y prácticas de reporte

- **Términos publicados (Diario Río Negro):**
  - cigüeña o guanaco: equipo de bombeo;
  - chancho o chancha: herramienta que limpia e inspecciona una línea;
  - subir y bajar: entrar y salir del campo, o montar y desmontar un equipo;
  - pesca: recuperar una pieza perdida en el pozo [29];
  - "viejos": apodo de los trabajadores de torre;
  - workover: equipo que repara o completa pozos;
  - cutting: recortes de roca;
  - sarta: columna de caños;
  - trépano: mecha en el extremo de la sarta;
  - "dio papa": pozo exploratorio sin el resultado esperado [30].
  - El glosario del IAPG (Anexo 2 de su estudio prospectivo) podría servir de base. No lo abrí: sin confirmar. [31]
  - No encontré glosarios de puestos ni de jerga de seguridad (enganchador, boca de pozo, company man): sin confirmar.
- **Cómo se reporta hoy en las operadoras de la cuenca** (tarjetas, planillas, apps propias): no encontré nada publicado.
  - No hay app sindical de denuncia.
  - El canal visible es la denuncia ante el Ministerio de Trabajo (caso Barda del Medio, 22/06/2022, cuando el sindicato pidió también formar la Comisión Mixta) y la Comisión Mixta. [32]
- **Voz a texto.** ElevenLabs acepta "keyterm prompting" en Scribe v3, Scribe v3 Live, Scribe v2, Scribe v2 Medical y Scribe v2 Realtime. [33]
  - Por lotes: hasta 1.000 términos de 50 caracteres cada uno.
  - En tiempo real: hasta 100 términos y 1.000 caracteres en total.
  - Tiene costo adicional.
  - El español está en el nivel "Excellent (≤ 5% WER)" para Scribe v2.
  - El silencio se factura.
  - Hoy `app/ia.py` no usa keyterms (verificado en el código).

## Qué implica para el producto (concreto)

1. **"Sin señal" es el caso real, pero no total.**
   - Hay islas de conectividad: Starlink en recursos de campo, LTE privada en algunos bloques, Wi-Fi en bases y comedores.
   - El celular del trabajador probablemente no tenga acceso a la LTE privada: es de uso operativo, está en Banda 40 y no todos los equipos la soportan (sin confirmar).
   - Lo más frecuente va a ser sincronizar al volver a la base, al comedor o a la ruta.
2. **La cola solo se vacía con la app abierta.**
   - `static/app.js` sincroniza con el evento `online` y al abrir, y llama a `navigator.storage.persist()`. No usa Background Sync, y `static/sw.js` no tiene evento `sync` (verificado).
   - Un relato grabado en locación con la app cerrada no sube hasta que se vuelve a abrir.
   - Con jornadas de 12 horas y 14 días en campo, un registro puede quedar días en el celular.
3. **Áreas clasificadas.**
   - Es probable que el celular común no esté permitido en Zona 1/2 (depende de la política de cada operadora; sin confirmar).
   - El diseño tiene que suponer que la captura se hace **fuera del área**: "salí, contalo".
   - El QR pegado en un equipo dentro del área clasificada puede ser inútil. Conviene ponerlo en el límite del área o en la sala de control.
4. **Ruido de 85 a más de 105 dBA, viento y protección auditiva.**
   - La voz al lado de las bombas o en boca de pozo va a fallar o transcribirse mal.
   - El trabajador con protectores no oye los avisos sonoros.
   - Hacen falta confirmación visual y por vibración, nivel de audio visible mientras graba y el texto como camino de primera clase, no de respaldo.
   - La "repregunta leída en voz alta" de la hoja de ruta (manos libres) choca con la protección auditiva.
5. **Frío y sol.**
   - Con temperaturas bajo cero (-7/-8 °C medidos en junio de 2026), la batería cae y los guantes impiden usar la pantalla táctil común.
   - Hacen falta un botón único grande, alto contraste y no depender de gestos finos.
   - Que el celular corte la grabación al bloquearse es un riesgo que hay que probar.
6. **Turnos y fatiga.**
   - El reporte compite con el final de una jornada de 12 horas.
   - Con el traspaso de turno del 14x7, quien reportó no está cuando se resuelve: el "llegó" y el seguimiento tienen que verse a la vuelta.
   - Esto refuerza el "Resumen de cambio de turno" de `producto.md`.
7. **Si lo distribuye el MDM del cliente:**
   - El camino sin cambios de código es el "web link" de Managed Google Play con Chrome, porque ObseX ya es una PWA.
   - Si el cliente fuerza Edge, los modos de visualización (standalone) se pierden. Con la política MAM "Policy managed apps", además, abre fuera del contexto corporativo.
   - Un APK propio (envoltorio TWA) sería una tecnología nueva con costo de mantenimiento: es una decisión, no un requisito.
8. **Percepción de control.**
   - La herramienta graba voz y queda asociada a una persona.
   - Por el art. 71 de la LCT, el trabajador tiene que conocer el sistema.
   - En la cuenca, la seguridad se negocia en una mesa tripartita con el sindicato adentro.
   - Presentarla solo a la operadora es un riesgo de rechazo.

## Recomendaciones (priorizadas)

1. **Encuadrarla como herramienta de "Autoridad para detener una tarea" y "Reglas que Salvan Vidas"** (contenidos que ya cursaron unos 25.000 trabajadores en PASE), no como control.
   - Compromisos escritos en el acuerdo del piloto:
     - el audio se graba solo al apretar el botón, sin ubicación continua;
     - el audio se borra a los N días de aprobada la ficha (a definir);
     - los registros no se usan para sancionar a quien reporta;
     - el trabajador ve sus propios registros.
   - Ofrecer la presentación ante la Comisión Mixta (o su subcomisión técnica) junto con el cliente, no por separado.
   - Es una decisión de negocio, de esfuerzo S.
2. **Background Sync** (API del navegador, sin dependencias nuevas) para vaciar la cola con la app cerrada.
   - Sumar un aviso visible de "N relatos sin enviar" al abrir.
   - Respaldo: el comportamiento actual.
   - Necesita prueba en un Android real. Esfuerzo M.
3. **Diccionario de planta para ElevenLabs con `keyterms`.**
   - Semilla: los términos publicados (cigüeña/guanaco, chancho, pesca, sarta, trépano, workover, cutting, subir/bajar) más los códigos de equipos del cliente.
   - Camino de respaldo si el modelo o la cuenta no lo acepta (regla 9), con prueba contra el servidor simulado.
   - El costo adicional por minuto hay que medirlo en el piloto.
4. **Modo campo en la interfaz:**
   - botón único grande;
   - medidor de nivel mientras graba;
   - confirmación por vibración y visual;
   - aviso "hay mucho ruido, alejate o escribilo";
   - alto contraste para el sol.
   - Antes de prometerlo, probar con guantes de trabajo reales y a -5 °C (por ejemplo, en una heladera).
5. **Antes del piloto, hacerle al cliente las preguntas de la sección siguiente:** celular en área clasificada, BYOD o corporativo, MDM y navegador forzado, Wi-Fi en la base.
6. **Diseño de piloto realista** (ajusta el plan de 8 semanas de `producto.md`):
   - un sitio con base o comedor con Wi-Fi como punto de sincronización garantizado;
   - QR fuera del área clasificada;
   - dos cuadrillas en turnos opuestos, para medir el traspaso;
   - un revisor de HSE con suplente para los francos del 14x7.
   - Indicadores nuevos:
     - demora mediana entre la grabación y la recepción;
     - porcentaje de relatos por texto frente a voz;
     - porcentaje de audios con ruido que obligaron a corregir;
     - registros pendientes de sincronizar por más de 24 horas.
7. **No sumar todavía un APK/TWA ni celulares certificados.**
   - Primero ver si alcanza el web link por MDM.
   - Si el cliente exige captura dentro de Zona 1, la respuesta es su equipo Ex con Android Enterprise Recommended, donde la PWA corre en Chrome, no un desarrollo propio.

## Riesgos y preguntas abiertas

- **Celular en áreas clasificadas:** ¿cada operadora lo prohíbe, y hasta dónde? Sin confirmar. Si está prohibido en toda la locación, la captura queda para después del turno y el relato pierde frescura.
- **BYOD:** ¿qué celulares usan los contratistas (CASEPE), con qué datos móviles y quién los paga? No hay datos públicos. Con BYOD sin MDM, la instalación es "agregar a pantalla de inicio" y depende de cada persona.
- **Wi-Fi de base y campamento:** ¿lo pueden usar los trabajadores en el celular personal? ¿Hay portal cautivo o filtro? Un portal cautivo puede bloquear la sincronización. Sin confirmar.
- **Servidor dentro de la red del cliente:** el celular tiene que llegar desde la LTE privada o el Wi-Fi corporativo, lo que choca con el túnel de cloudflared actual. Pregunta para plataforma-y-seguridad.
- **Ruido:** las cifras son de Queensland (otro país, una sola campaña de 2022, muestreo de área) y la página no se pudo abrir. No hay mediciones públicas de la cuenca. Hay que medir la tasa de error de transcripción en campo.
- **Sindicato:** no hay una postura publicada sobre registro por voz. Si el piloto se percibe como control, puede frenarse por una medida gremial. Mitigación: recomendación 1.
- **Diagrama:** el 14x7 y el 2x1 están documentados; el "14x14" del pedido no aparece en las fuentes. Hay una discusión abierta sobre 1x1 y 7x7 que puede cambiar la cantidad de cuadrillas.
- **Prácticas actuales de reporte** (tarjetas STOP, planillas, apps de las operadoras): no hay información pública. Hay que relevarlas en la primera semana del piloto, porque ObseX compite o convive con ellas.
- **Starlink:** saturación local reportada en 2025 (fuente débil). La capacidad de la locación es del cliente y prioriza los datos operativos.
- **Peligro inmediato:** en zonas con TETRA o VHF y sin celular, el aviso de que "no reemplaza la radio" es todavía más pertinente. No hay que tocarlo.

## Fuentes (lista de URL)

[1] https://mase.lmneuquen.com/vaca-muerta/ypf-monitorea-mas-2000-pozos-vaca-muerta-su-rtic-ia-drones-y-starlink-n1248621/amp
[2] https://www.sirchandler.com.ar/2025/02/el-primer-lugar-de-la-argentina-donde-starlink-llego-a-su-limite-de-cobertura/
[3] https://eleconomista.com.ar/negocios/acuerdo-telefonica-vista-oil-gas-n25857 ; https://dplnews.com/en-red-vista-oil-va-a-monitorear-pozos-con-4g/
[4] https://mase.lmneuquen.com/empresas/telcosur-la-clave-la-conectividad-vaca-muerta-n1181398
[5] https://www.boletinoficial.gob.ar/detalleAviso/primera/330278/20250825
[6] https://www.marval.com/Publicacion/sistemas-privados-inalambricos-de-banda-ancha-17319 (no abierta) ; https://abogados.com.ar/el-enacom-aprueba-nuevo-regimen-spiba-sistemas-privados-inalambricos-de-banda-ancha/37459
[7] https://www.losandes.com.ar/economia/el-enacom-habilito-redes-privadas-comunicacion-como-puede-usarse-proyectos-mineros-y-energeticos-n5960501
[8] https://www.criticalcommunicationsreview.com/tetra/news/96079/rohill-and-kapsch-to-provide-tetra-technology-to-ypf-argentina
[9] https://www.noticiasnqn.com.ar/noticias/2021/11/11/250347-oleoductos-del-valle-comunica-a-sus-trabajadores-a-lo-largo-de-1700-km-de-la-traza-de-su-operacion
[10] https://www.pepperl-fuchs.com/global/en/smart-ex_03.htm
[11] https://files.pepperl-fuchs.com/webcat/navi/productInfo/pds/480994_eng.pdf ; https://www.pepperl-fuchs.com/ko-kr/products-gp25581/143891 (resumen del buscador)
[12] https://www.iram.org.ar/wp-content/uploads/2023/05/Folleto-Entornos-Explosivos.pdf (resumen del buscador)
[13] https://learn.microsoft.com/en-us/intune/app-management/deployment/add-managed-google-play
[14] https://developers.google.com/android/management/web-apps
[15] https://mase.lmneuquen.com/vaca-muerta/unos-25-mil-petroleros-ya-se-capacitaron-la-app-seguridad-n1050904/amp
[16] https://www.cronista.com/economia-politica/el-convenio-petrolero-que-el-gobierno-busca-imitar-para-la-mayor-parte-de-la-reforma-laboral
[17] https://econojournal.com.ar/destacada/reunion-trabajo-rucci-cambio-diagrama-regimen-laboral-vaca-muerta/
[18] https://www.cronista.com/economia-politica/los-petroleros-firmaron-un-historico-acuerdo-salarial-y-destraban-el-conflicto-en-vaca-muerta
[19] https://www.noticiasnqn.com.ar/noticias/2025/11/17/323521-temporal-de-viento-en-neuquen-rutas-transitables-con-precaucion-e-intervenciones-de-emergencia
[20] https://www.lmneuquen.com/neuquen/neuquen-se-prepara-dias-criticos-alerta-fuertes-vientos-nevadas-y-temperaturas-10-grados-cero-n1244147
[21] https://www.noticiasnqn.com.ar/noticias/2026/07/31/345857-trabajadores-petroleros-quedaron-varados-en-yacimientos-por-las-intensas-nevadas
[22] https://www.lmneuquen.com/neuquen/temporal-nieve-los-petroleros-vaca-muerta-por-algo-se-llama-sierra-barrosa-n1248735
[23] https://www.rshq.qld.gov.au/safety-notices/petroleum-and-gas/noise-health-risk-assessments-on-drilling-and-completion-activities (403; resumen del buscador)
[24] https://mase.lmneuquen.com/vaca-muerta/vaca-muerta-se-formalizo-el-estatuto-la-comision-mixta-seguridad-e-higiene-n1222217
[25] https://www.noticiasnqn.com.ar/noticias/2023/05/30/277477-rucci-este-es-el-puntapi-inicial-para-mejorar-la-seguridad-de-los-trabajadores
[26] https://www.argentina.gob.ar/sites/default/files/afiche_reglas_de_oro_de_la_industria_petrolera_0.pdf (PDF no legible; resumen del buscador)
[27] https://www.letrap.com.ar/politica/que-piensa-el-sindicato-premium-vaca-muerta-la-reforma-laboral-n5422171/amp
[28] https://servicios.infoleg.gob.ar/infolegInternet/anexos/25000-29999/25552/texact.htm
[29] https://www.rionegro.com.ar/energia/de-vaca-muerta-al-chancho-y-el-conejo-las-perlitas-de-la-jerga-petrolera-2493251/?amp=1
[30] https://www.rionegro.com.ar/btu-barril-fracking-y-otras-delicias-de-la-jerga-petrolera-1547102/?amp=1
[31] https://iapg.org.ar/documentos/IAPG_Estudio_prospectivo_de_recursos_de_petroleo.pdf (no abierto)
[32] https://www.noticiasnqn.com.ar/noticias/2022/06/22/261232-sindicato-petrolero-present-una-denuncia-por-lo-sucedido-en-barda-del-medio
[33] https://elevenlabs.io/docs/capabilities/speech-to-text

Archivos del repositorio revisados, sin modificar ninguno:
- C:/ObseX/docs/propuestas/producto.md
- C:/ObseX/docs/propuestas/plataforma-y-seguridad.md
- C:/ObseX/static/app.js (cola en IndexedDB, `persist()` y sincronización con el evento `online` y al abrir; sin Background Sync)
- C:/ObseX/static/sw.js (sin evento `sync`)
- C:/ObseX/app/ia.py (sin keyterms)

## Verificación

- **Revisados:** unos 85 datos concretos (cifras, fechas, empresas, normas y sus artículos, certificados, límites de API y afirmaciones sobre el código).
- **Confirmados:** 64, contra la fuente citada o una alternativa. Se incluye la certificación del Smart-Ex 03 DZ1, que pasó de "resumen del buscador" a confirmada con la hoja de datos de Pepperl+Fuchs.
- **Corregidos o precisados:** 12.
  1. Fecha del acuerdo Vista–Telefónica: es de 2019 (27/06 y 01/07/2019), no de 2020–2021. La nota no llama "privada" a la celda de Borde Montuoso.
  2. SPIBA: la condición "sin mercado ni cobertura" viene de la prensa (Los Andes), no de la Res. 1111/2025. La resolución sí prohíbe prestar servicios TIC, fija el límite de 400 km² y menciona la B40 en los considerandos. La fecha de firma (21/08/2025) sale del Boletín Oficial, no de abogados.com.ar.
  3. YPF/Starlink: son "recursos de campo" conectados, no antenas en general.
  4. TETRA: se precisan las 9 estaciones base y el período de noviembre de 2017 a enero de 2018.
  5. Oldelval: unos 1.700 km; obra de ProRadio en 2020.
  6. Intune: precisión sobre la condición MAM ("Receive data from other apps") y la asignación a los distintos tipos de dispositivo.
  7. Viento del 17/11/2025: ráfagas de más de 70 km/h (79 km/h pronosticados en El Chocón, 60 km/h en Plaza Huincul), no "50–60 y hasta 90". Es Protección Civil y el polvo se registró en El Chocón y Centenario.
  8. Frío: los -10 °C eran un pronóstico para zonas cercanas al límite con Chile, no para Vaca Muerta; lo medido fue de -7/-8 °C. Se ajustó la implicancia 5.
  9. Actas de 2023: las cámaras eran CEOPE y CEPH.
  10. Letra P: el banco de horas no se rechaza por su nombre; se rechaza la compensación de horas extra a criterio de la empresa.
  11. ElevenLabs: el tiempo real admite 100 términos con un máximo de 1.000 caracteres en total, y se suman los modelos v3 Live, v2 Medical y v2 Realtime.
  12. Ruido de Queensland: es muestreo de área de una campaña de 2022, no exposición personal. "Viejos" no está definido como término técnico, solo como apodo. Se agregó la fecha de la nota del temporal (06/08/2026) y la de la nota de jerárquicos (03/09/2024).
- **Sin confirmar (9):**
  1. Proveedores locales de radio VHF.
  2. Ráfagas de "hasta 90 km/h".
  3. Objetivo de 82,2 dBA para 12 horas (Queensland).
  4. Que la adenda dejara a las empresas la decisión de parar por viento (solo resumen del buscador).
  5. Eliminación de las "horas taxi" (las fuentes se contradicen).
  6. Anexo 2 del IAPG (no abierto).
  7. Texto exacto del afiche de Reglas de Oro (PDF no legible; confirmado solo por el resumen del buscador).
  8. Folleto de IRAM (PDF no legible; resumen del buscador).
  9. Fecha de la nota de PASE (la fuente no la da).
