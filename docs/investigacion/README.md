# Cómo llevar el producto a las operadoras, plantas y yacimientos de Vaca Muerta

Fecha: 10/12/2026. Síntesis del equipo de investigación (dirección de estrategia de producto). **Es una propuesta sin aprobar:**
la decisión es del equipo. No hay datos nuevos acá: cada afirmación remite al documento del eje donde está su fuente
([mercado], [normativa], [campo], [integracion], [instalacion], [comercial]; índice al final). Lo que en esos documentos figura
"sin confirmar" sigue sin confirmar. Retoma y corrige `docs/propuestas/producto.md` y `docs/propuestas/plataforma-y-seguridad.md`
sin reemplazarlos, y respeta lo decidido en `docs/decisiones/0005-donde-corre-el-sistema.md` (A para el piloto, C como producto).

## 1. Resumen ejecutivo

1. **La puerta de entrada es un contratista mediano neuquino**, no una operadora: compra en semanas y necesita mostrarle
   indicadores a la operadora. La operadora llega después, por un piloto patrocinado y a través del contratista [mercado §3, comercial §4].
2. **"Voz + QR + sin señal" ya no nos diferencia** (hay un competidor que lo anuncia). Lo que queda: revisión humana trazable
   (`datos_ia` contra `datos_final`), faltantes e inferidos explícitos, jerga local, servidor en la infraestructura del cliente
   y proveedor neuquino certificable. Todo eso hay que **demostrarlo en un piloto medido** [comercial §1].
3. **En la cuenca la seguridad se negocia en una mesa tripartita con el sindicato adentro** (Comisión Mixta). Un sistema que
   graba voz y queda asociado a una persona tiene que presentarse como "autoridad para detener la tarea", con compromisos de no
   represalia por escrito, o corre riesgo de rechazo [campo §4, normativa §1].
4. **El campo real**: islas de conectividad, celulares probablemente prohibidos en áreas clasificadas, ruido de bombas, guantes y
   frío, turnos 14x7. La captura se va a hacer **fuera del área y después**; la cola tiene que vaciarse sola y el texto tiene que
   ser un camino de primera clase [campo §1–3].
5. **Integrarse, no reemplazar.** La única evidencia firme de sistemas en la cuenca es SAP S/4HANA (con mantenimiento de plantas);
   no hay evidencia pública de qué suite HSE usa cada operadora. Primero: contrato de datos, API de lectura y webhooks firmados,
   todo con la biblioteca estándar. El conector SAP PM, solo con un cliente que dé ambiente de prueba [integracion §1–2].
6. **Instalar "como cualquier programa" es factible en días** si se separan servidor y ventana y se mueven los datos fuera de la
   carpeta del programa; después, instalador, servicio y túnel con nombre. Firma de código: certificado OV (el servicio barato de
   Microsoft no está disponible para Argentina) [instalacion §0–1].
7. **Antes de cualquier piloto pago** hay pendientes legales: transferencia internacional a los proveedores de IA (el DPA de
   Anthropic no cubre Argentina), evaluación de impacto y aviso al trabajador [normativa §3].
8. **ObseX no es un canal de notificación regulatoria** y tiene que decirlo, igual que con la radio (regla 5) [normativa §1].

## 2. Estrategia de adopción por etapas

### Etapa 0. Antes de salir a vender (meses 0 a 2)

- **Producto mínimo para piloto:** cerrar el Pendiente 1 de `docs/ESTADO.md` (ficha con claves reales), la corrección S5 (el
  revisor sale de la sesión) y los cambios P0 de la sección 6 de este documento.
- **Base legal y comercial [comercial, Recomendaciones 1–2]:** sociedad con domicilio y tributación en Neuquén si se quiere la
  certificación Compre Neuquino (choque con la SAS por IGJ, decisión del equipo); contrato propio de licencia, datos y propiedad
  intelectual revisado por un abogado; seguros E&O y ciberriesgo cotizados.
- **Datos personales [normativa, Recomendación 1]:** cláusulas modelo de la AAIP con Anthropic y ElevenLabs (o justificación
  escrita de por qué no hacen falta), evaluación de impacto, aviso en pantalla de qué se envía a quién.
- **"Kit de desafío" [mercado, Recomendación 3]:** demo en modo de prueba con su rótulo (regla 1), página de integración y postura
  escrita sobre datos.

### Etapa 1. Segmento de entrada

- **A quién [mercado, Recomendación 1; comercial, Recomendación 6]:** contratista mediano de operación y mantenimiento, idealmente
  ya certificado en Compre Neuquino, que trabaje para una operadora mediana. No empezar por las grandes de servicios ni por la
  operadora más grande, que además desarrolla en casa [mercado §2].
- **Cómo llegar:** rondas de negocio y cámaras (Centro PyME-ADENEU, FECENE, CEISA), programas de proveedores de las operadoras
  [mercado §3, comercial §3].
- **Lenguaje:** "Reglas que Salvan Vidas", "Autoridad para detener una tarea", Reglas de Oro, indicadores de contratistas. No vender
  "IA": vender reportes más completos, más rápido y con trazabilidad de quién decidió [mercado, implicancia 6; normativa §1].

### Etapa 2. Piloto (8 semanas, ajusta la sección 4 de `producto.md`)

| Aspecto | Propuesta | De dónde sale |
|---|---|---|
| Dónde | Un sitio con base o comedor con Wi-Fi como punto de sincronización garantizado. Segundo frente posible: una planta fija de midstream (activos fijos, recorridas repetidas, historial por equipo) | [campo, Rec. 6], [mercado, Rec. 2] |
| Con quién | Dos cuadrillas en turnos opuestos (para medir el traspaso) y un revisor HSE **con suplente** para los francos del 14x7. Presentación conjunta con el cliente ante la Comisión Mixta o su subcomisión técnica | [campo, Rec. 1 y 6], [normativa, Rec. 6] |
| Cuánto dura | 8 semanas, precio cerrado (rango orientativo en [comercial, Rec. 4], **sin validar con compradores**) | [comercial] |
| Qué se mide | Lo de `producto.md` más: demora mediana entre grabación y recepción (hoy se puede calcular: el servidor guarda `creado_cliente` y `recibido`, aunque la hora del celular no es confiable), porcentaje texto frente a voz, audios con ruido que obligaron a corregir, registros sin sincronizar por más de 24 h, costo real por registro | [campo, Rec. 6], [comercial, implicancia 2] |
| Compromisos escritos | Audio solo al apretar el botón, sin ubicación continua; borrado del audio a los N días de aprobada la ficha; no sancionar a quien reporta; el trabajador ve sus registros; el informe público del QR no muestra quién reportó | [campo, Rec. 1], [normativa, implicancia 6] |
| Relevar en la semana 1 | Cómo se reporta hoy (tarjeta, planilla, app propia) y dónde terminan las observaciones (SAP PM, SAP EHS, otra suite, planilla) | [campo, Riesgos], [integracion, Riesgos] |

**Áreas clasificadas y dispositivos: tiene que estar resuelto antes de empezar.**
- No encontramos una norma argentina que obligue a certificar Ex los celulares, ni políticas publicadas de las operadoras: **lo
  decide la política de cada cliente** y hay que preguntarla por escrito [normativa §5, campo §2].
- Diseño por defecto: **"salí, contalo"**. La captura se hace fuera del área; los QR van en el límite del área o en la sala de
  control, donde lo indique el especialista en clasificación del cliente, no nosotros [normativa, implicancia 5; campo, implicancia 3].
- Avisos fijos en pantalla: no usar el celular en área clasificada salvo equipo certificado; no grabar manejando (la regla vial de
  las Reglas de Oro lo prohíbe) [normativa §1 y Rec. 2].
- Si el cliente exige captura dentro de Zona 1: la respuesta es **su** equipo certificado con Android Enterprise, donde la página
  corre en Chrome. Antes de prometerlo, probar la página instalable y el micrófono en uno de esos equipos [normativa, Rec. 5; campo, Rec. 7].
- Preguntas al cliente: celular personal o corporativo, MDM y navegador forzado, Wi-Fi de base con o sin portal cautivo, salida a
  internet hacia los proveedores de IA [campo, Rec. 5; instalacion, Riesgos].

### Etapa 3. Primera venta

- Contrato anual por sitio con observadores ilimitados (el costo variable estimado lo permite) y ajuste pactado; puesta en marcha
  aparte. Precios en [comercial, Rec. 5], **todos opinión sin validar**.
- Si el cliente firma el anual al cierre del piloto, el piloto se descuenta [comercial, Rec. 4].
- Riesgos del contrato de una operadora: propiedad intelectual de mejoras, precio fijo, penalidades, caución, arbitraje en inglés.
  Negociar con un anexo propio [comercial §4 y Riesgos].

### Etapa 4. Escala en la cuenca

- Entrar a la operadora **a través del contratista**, con el caso documentado y medido [comercial, plan de 12 meses].
- Operadora: cuestionario de seguridad del proveedor (la norma pública de ciberseguridad de una operadora sirve de lista de control),
  instalación en su infraestructura o en su nube, integración por exporte o API [normativa §4, instalacion §5].
- Canales institucionales: trabajo técnico no comercial con resultados medidos para la próxima jornada técnica de seguridad de
  procesos; posicionarse como el registro de campo que alimenta los sistemas existentes (capacitación, control de contratistas,
  mantenimiento), no como competidor [mercado, Rec. 4–5].
- Financiamiento no dilutivo, preferentemente con un contrato en mano [comercial §3 y Rec. 3].
- Meta orientativa a 12 meses: 3 a 5 sitios pagos [comercial, Rec. 6; supuesto sin dato].

## 3. Arquitectura de integración recomendada

Principio: **ObseX emite eventos y expone datos; el middleware del cliente crea el aviso o el incidente.** Escribir directo en el
SAP de una operadora no es el primer paso (alcance de red, configuración propia de cada empresa, posible costo de licencia para el
cliente) [integracion, implicancia 1].

| Pieza | Qué es | Dependencias | Prioridad |
|---|---|---|---|
| **Contrato de datos `obsex.observacion.v1`** | JSON Schema derivado de `prompts/esquema_respuesta.json`: identificador `registro_id:idx`, estado, `modo`, tiempos, revisor, reportante, equipo con código externo, `datos_final`, `datos_ia`, `inferido`, `faltantes`, enlace. Un solo contrato para API, webhooks, CSV y conectores | Ninguna | P0 |
| **Outbox y correspondencias** | Tablas `envios` y `vinculos_externos` en SQLite; el evento se escribe en la misma transacción que la aprobación; reintentos con espera creciente | Ninguna (`urllib`) | P0 |
| **Webhooks firmados** | Formato Standard Webhooks (HMAC-SHA256, `webhook-id` como clave de idempotencia, rotación de secreto). Eventos: aprobada, corregida, descartada, resuelta | Ninguna (`hmac`, `hashlib`) | P0 |
| **API de lectura `/api/v1/`** | Lectura incremental por `modificado_desde`, claves por integración guardadas como hash, con alcance y revocables. Cerrar `/docs` y `/openapi.json` cuando hay túnel o despliegue público | Ninguna | P0 |
| **Primer conector: Teams por Workflows** | Tarjeta adaptativa a la URL del flujo del cliente (los webhooks clásicos de Teams se retiraron en mayo de 2026). Alternativa: correo con `smtplib` | Ninguna | P0 |
| **Exportes** | CSV por HTTPS con clave; Power BI con el endpoint JSON paginado (no OData completo); FTPS con biblioteca estándar; carpeta de red en planta | Ninguna; SFTP **sí** requiere dependencia | P1 |
| **Maestro de equipos** | Ampliar `equipos` con sitio, código externo (equipo SAP, activo Maximo o TAG de planta), tipo de objeto, padre y clase ISO 14224 opcional; importación por CSV con columnas como en SAP y Maximo. El QR sigue con el TAG de la chapa | Ninguna | P1 |
| **SSO** | OIDC con la opción b' del ADR 0006 (validada contra la especificación: vale solo para el `id_token` del intercambio directo). Recibir tokens de otros sistemas exige la dependencia criptográfica | b': ninguna; recibir tokens: **excepción a la regla 8** | P2 |
| **Primer conector ERP: SAP PM (`API_MAINTNOTIFICATION`)** | Apagado por defecto, probado contra un SAP simulado. Antes, entregar el "paquete para el integrador" (OpenAPI, ejemplos de webhooks, tabla de mapeo) | Ninguna | P2, solo con ambiente de prueba de un cliente |
| **SCIM y conectores Maximo, Intelex, SAP EHS** | A pedido de un cliente concreto | Ninguna, salvo lo que exija cada uno | P3 |

Reglas del proyecto que viajan en la integración [integracion, implicancias 2–6]:
- A un sistema de registro solo sale lo **aprobado o corregido**; tipo de aviso, categoría y objeto técnico los fija una persona (regla 2).
- Cada evento lleva `modo`; **un destino de producción rechaza lo simulado** (regla 1). Lo deducido va rotulado en el texto, no como dato (regla 3).
- Un aviso de urgencia puede salir antes de la revisión solo como aviso rotulado "propuesta del modelo, sin revisar" y con el texto de que no reemplaza la radio (regla 5); nunca crea un aviso ni un incidente.
- La integración ocurre en el servidor después de la revisión: no toca la cola del celular (regla 4).
- **Corrección a la tabla de mapeo de [integracion]:** la hora de inicio de la falla del aviso SAP tiene que salir de la **hora de la
  observación** (declarada o propuesta y confirmada por una persona), no de la hora de captura del celular, porque el relato muchas
  veces se graba después y fuera del área [normativa, implicancia 4]. La hora de captura queda como respaldo y rotulada.

## 4. Modalidades de instalación recomendadas

| Modalidad | Para quién | Requisitos | Cómo se instala | Esfuerzo nuestro | Decisión pendiente |
|---|---|---|---|---|---|
| **A. PC de piloto instalada** (ADR 0005: la del piloto) | Un sitio o un contratista, 1 a 3 meses | Windows Pro siempre encendida, BitLocker, salida a 443 (IA) y al 7844 UDP/TCP (túnel con nombre) | Instalador firmado (Inno Setup), en silencio o con asistente; servicio con WinSW; datos y claves en `%ProgramData%\ObseX`; túnel con nombre como servicio; QR con dirección fija | Días | Inno o WiX; WinSW (requiere .NET Framework en la PC); quién custodia la clave de firma; si la PC se vende o es solo demo |
| **B. Servidor en la planta** (a pedido) | Operadora que no acepta nube o exige datos en el país | VM Linux chica (estimación), DNS interno, certificado (CA interna o DNS-01), proxy sin PAC ni NTLM o con excepción, Wi-Fi o VPN para que los celulares lleguen | Contenedor o paquete con systemd, proxy inverso con TLS del cliente, variables de proxy, web clip o web link por MDM, acta de pruebas con TI | Semanas por cliente la primera vez | Docker como herramienta oficial de despliegue; modo "sin IA externa" para redes cerradas; IA local solo si un cliente la paga |
| **C. Nube administrada** (ADR 0005: el producto) | Contratistas medianos y varios sitios | Cuenta en la nube, dominio, región cercana (no hay región pública en Argentina de los tres grandes), copias | Instancia por cliente, TLS automático, copias, monitoreo, distribución por MDM | Semanas | Proveedor y región; datos fuera del país (Ley 25.326, art. 12) |

Detalles, costos orientativos y fuentes en [instalacion, "Las tres modalidades propuestas"]. Dos correcciones a
`plataforma-y-seguridad.md` §4: el túnel con nombre exige que TI del cliente habilite la salida al puerto 7844, y su precio está
sin confirmar (ese documento lo daba como gratuito) [instalacion §2].

Celular, en todas: la página instalable alcanza para el piloto; el paso de bajo costo es que TI la distribuya como web clip (iOS) o
web link de Managed Google Play (Android, con Chrome). Un envoltorio TWA o una app nativa queda como decisión con costo, no como
requisito [instalacion §4, campo §2].

## 5. Requisitos de cumplimiento y seguridad para vender (lista de verificación)

**Legal y datos personales** [normativa §3, comercial §4]
- [ ] Mecanismo de transferencia internacional para Anthropic y ElevenLabs (cláusulas modelo de la AAIP o justificación escrita).
- [ ] Pedido por escrito a ElevenLabs: región de procesamiento, excepciones de su DPA, retención en voz a texto.
- [ ] Evaluación de impacto según la guía de IA responsable de la AAIP.
- [ ] Texto de información al trabajador (art. 71 de la LCT: los controles tienen que ser conocidos) y aviso en pantalla de qué se envía a quién.
- [ ] Plazo de conservación definido con un abogado y el sistema de gestión del cliente.
- [ ] Contrato propio: licencia, tratamiento de datos con subencargados nombrados, propiedad intelectual, SLA, tope de responsabilidad, texto de "no reemplaza la radio" y "la IA propone, decide una persona".

**Trazabilidad HSE** [normativa §1 y implicancia 3]
- [ ] Aprobación con persona individual (no campo libre), fecha y hora, y diferencia entre `datos_ia` y `datos_final`.
- [ ] Registro de auditoría de solo agregado.
- [ ] Exportación que el responsable pueda firmar y conservar sin alteraciones.
- [ ] Hora de la observación separada de la hora de registro.
- [ ] Aviso propuesto de "posible incidente reportable" con los canales oficiales como texto; la IA no notifica ni decide.
- [ ] Informe público del QR sin quién reportó; la ficha no atribuye culpas.

**Seguridad informática que va a preguntar TI** [normativa §4, instalacion §5]
- [ ] Usuarios individuales y sesiones persistentes (hoy: contraseña compartida y sesiones en memoria).
- [ ] Revisión de registros (logs) y `/api/salud`.
- [ ] Gestión de vulnerabilidades (análisis de dependencias en el CI) y SBOM por versión.
- [ ] Separación de ambientes (prueba y producción) y bloqueo de lo simulado hacia producción.
- [ ] Dirección estable (sin túnel rápido) con TLS.
- [ ] Ejecutable firmado.
- [ ] CAIQ respondido, diagrama de flujos de datos, matriz de puertos, procedimiento de actualización y vuelta atrás.
- [ ] Declaración escrita de que ObseX no se conecta a SCADA ni a sistemas de control.
- [ ] Diferir ISO 27001, SOC 2 e IEC 62443 hasta que un contrato los exija.

**Material de venta** [normativa, Rec. 4; mercado, Rec. 3]
- [ ] Matriz de una página contra ISO 45001, ISO 14001:2026 y resoluciones SRT y SE (numeración de cláusulas a confirmar contra el texto de las normas).
- [ ] Catálogo de categorías alineable a Reglas de Oro e IOGP, **configurable por cliente**.

## 6. Cambios que esto implica en el producto

Propuestos para sumar al roadmap (`docs/HOJA_DE_RUTA.md` y el plan de `docs/propuestas/README.md`, que es de otro equipo: este
documento no lo toca). Dueño según `.claude/agents/`; si hay dos, el primero lidera. Tamaño S (horas a 1 día), M (días), L (semanas).
**[Excepción]** marca lo que exige una excepción a la regla 8 o una herramienta nueva, con ADR propio.

**P0: antes del primer piloto**

| # | Cambio | Dueño | Tamaño | Fuente |
|---|---|---|---|---|
| 1 | Hora de la observación separada de la hora de registro (esquema, ficha, bandeja) | backend-ia, frontend-campo | M | [normativa, impl. 4] |
| 2 | Avisos fijos: área clasificada y no grabar manejando | frontend-campo, diseno-ux | S | [normativa, Rec. 2] |
| 3 | Aviso propuesto "posible incidente reportable" en la bandeja, con los canales oficiales como texto; lo confirma una persona | backend-ia, frontend-campo | M | [normativa, impl. 1] |
| 4 | Informe público del QR sin quién reportó | seguridad-datos, frontend-campo | S | [normativa, impl. 6] |
| 5 | Background Sync para vaciar la cola con la app cerrada, con respaldo al comportamiento actual; aviso "N relatos sin enviar" (sumar a `sw.js` y subir `obsex-vN`) | frontend-campo | M | [campo, Rec. 2] |
| 6 | Modo campo: botón grande, medidor de nivel, confirmación visual y por vibración, aviso de ruido, texto como camino de primera clase | frontend-campo, diseno-ux | M | [campo, Rec. 4] |
| 7 | Diccionario de planta con keyterms de ElevenLabs, con camino de respaldo y prueba contra servidor simulado (regla 9) | backend-ia, calidad-pruebas | S–M | [campo, Rec. 3] |
| 8 | Usuarios individuales, sesiones en base, revisor = persona de la sesión, registro de auditoría de solo agregado (ya propuesto en `plataforma-y-seguridad.md` §2.4–2.5) | seguridad-datos, arquitectura | L | [normativa, Rec. 3] |
| 9 | Rutas de datos y configuración por sistema operativo (`%ProgramData%`, `/var/lib`, `/etc`) | arquitectura (`app/config.py`), plataforma-entrega | S–M | [instalacion, impl. 2] |
| 10 | Servidor sin ventana con `--host` explícito y `/api/salud` (base, disco, alcance a cada proveedor, proxy) | plataforma-entrega | M | [instalacion, Rec. 1] |
| 11 | Contrato `obsex.observacion.v1` y columna `modificado_en` | arquitectura, backend-ia | M | [integracion, P0.1] |
| 12 | Outbox, `vinculos_externos` y webhooks firmados; bloqueo de lo simulado hacia destinos de producción | backend-ia, seguridad-datos | M | [integracion, P0.2–3] |
| 13 | API `/api/v1/` de lectura con claves por integración; cerrar `/docs` y `/openapi.json` | backend-ia, seguridad-datos | M | [integracion, P0.4] |
| 14 | Conector Teams por Workflows (o correo) | backend-ia | S | [integracion, P0.5] |
| 15 | Panel de indicadores del piloto (demora grabación–recepción, texto frente a voz, pendientes de más de 24 h) | backend-ia, frontend-campo | M | [campo, Rec. 6] |

**P1: para la modalidad A instalada y la primera venta**

| # | Cambio | Dueño | Tamaño | Fuente |
|---|---|---|---|---|
| 16 | Instalador con Inno Setup (instalación silenciosa, desinstalar conserva datos) **[Excepción: herramienta de entrega]** | plataforma-entrega | M | [instalacion, Rec. 3] |
| 17 | Servicio de Windows con WinSW 2.x y cuenta de servicio de permisos mínimos **[Excepción: binario de terceros que se distribuye, requiere .NET Framework]** | plataforma-entrega, seguridad-datos | M | [instalacion, Rec. 4] |
| 18 | Túnel con nombre como servicio y dominio propio | plataforma-entrega | S–M | [instalacion, Rec. 5] |
| 19 | Firma de código con certificado OV en token o HSM (costo anual, renovación cada 460 días o menos) | plataforma-entrega | S (+ proceso) | [instalacion, Rec. 2] |
| 20 | Maestro de equipos ampliado e importación por CSV | backend-ia, frontend-campo | M | [integracion, P1.6] |
| 21 | Exportes: CSV por HTTPS con clave, endpoint para Power BI | backend-ia | S–M | [integracion, P1.7–8] |
| 22 | Catálogo de categorías configurable por cliente (sin relajar la regla 3) | backend-ia, producto-docs | M | [normativa, impl. 9] |
| 23 | Paquete para TI: CAIQ, SBOM en el CI **[Excepción: herramienta de desarrollo en el CI]**, diagrama de flujos, matriz de puertos | seguridad-datos, calidad-pruebas, producto-docs | M | [instalacion, Rec. 7] |
| 24 | Kit de desafío, página de integración, matriz de cumplimiento | producto-docs | M | [mercado, Rec. 3; normativa, Rec. 4] |

**P2 y después: a pedido de un cliente**

| # | Cambio | Dueño | Tamaño | Fuente |
|---|---|---|---|---|
| 25 | Imagen de contenedor con systemd y guía de TLS (modalidad B) **[Excepción: Docker como herramienta de despliegue]** | plataforma-entrega | M | [instalacion, Rec. 6] |
| 26 | Modo "sin IA externa" rotulado para redes cerradas | backend-ia | M | [instalacion, impl. 6] |
| 27 | Ingreso corporativo OIDC (ADR 0006, opción b'); recibir tokens de otros sistemas **[Excepción: criptografía]** | seguridad-datos | L | [integracion §3] |
| 28 | Conector de referencia SAP PM, probado contra simulado | backend-ia, calidad-pruebas | L | [integracion, P2.9] |
| 29 | SCIM y conectores Maximo, Intelex, SAP EHS | seguridad-datos, backend-ia | L | [integracion, P3] |
| 30 | IA local como proceso aparte llamado por HTTP **[Excepción: dependencias pesadas y hardware]** | backend-ia, arquitectura | L | [instalacion, impl. 6] |
| 31 | SFTP **[Excepción: dependencia nueva]** | backend-ia | S | [integracion, P1.8] |
| 32 | Envoltorio TWA como app privada de Managed Google Play **[Excepción: tecnología nueva con cuenta de desarrollador]** | frontend-campo, plataforma-entrega | L | [instalacion, Rec. 9] |

## 7. Riesgos principales y preguntas que solo el equipo o un cliente pueden responder

**Riesgos**
- Rechazo gremial si se percibe como vigilancia; riesgo legal si se percibe como canal de denuncia regulatoria [campo §4, normativa, Riesgos].
- Celulares prohibidos en toda la locación: la captura se posterga y el relato pierde frescura [campo, Riesgos].
- Ruido: la voz va a fallar cerca de bombas; no hay mediciones públicas de la cuenca [campo §3].
- Competencia que ya anuncia voz, QR y sin señal; las operadoras grandes desarrollan en casa [comercial §1, mercado §2].
- Caja del contratista (rebajas, pagos demorados) y condiciones de la operadora (precio fijo, penalidades, propiedad intelectual) [mercado §3, comercial §4].
- Datos fuera del país: no hay región pública en Argentina de los tres grandes proveedores de nube [instalacion §3].
- Integración: el middleware del cliente puede no aceptar webhooks entrantes; un SAP local puede no ser alcanzable [integracion, Riesgos].

**Preguntas para el equipo**
1. ¿Sociedad en Neuquén (Compre Neuquino) o en la IGJ (más rápida)?
2. ¿Se aceptan como herramientas de entrega Inno Setup, WinSW y Docker? ¿Se abre la excepción criptográfica de ADR 0006?
3. ¿Se manda un aviso de urgencia antes de la revisión, rotulado? (pasa por la redacción de la regla 5 y por seguridad-datos).
4. ¿Se ofrece IA local o solo el modo "sin IA externa"?
5. ¿Precios y plan de 12 meses de [comercial] como punto de partida para las primeras demos?
6. ¿Quién da soporte de primer nivel a TI del cliente y con qué SLA?

**Preguntas para el primer cliente**
1. ¿Se permite el celular común en áreas clasificadas? ¿Dónde se pueden poner los QR?
2. ¿Celular personal o corporativo? ¿Hay MDM, con qué navegador forzado?
3. ¿Hay Wi-Fi en la base usable por los trabajadores, con portal cautivo?
4. ¿Dónde terminan hoy las observaciones de seguridad (SAP PM, SAP EHS, otra suite, planilla)? ¿Cómo se reportan (tarjeta, planilla, app)?
5. ¿El proxy usa PAC o NTLM? ¿Se acepta la salida hacia los proveedores de IA y al puerto del túnel?
6. ¿Acepta TI y legales que el audio y el texto se procesen fuera del país? ¿Exige instalación en su infraestructura?
7. ¿Quién paga: el contratista o la operadora en el contrato?

## 8. Índice de los documentos

| Documento | Eje | Qué contiene |
|---|---|---|
| [mercado.md](mercado.md) | Mercado y compra | Quién opera y cuánto, servicios y midstream, Comisión Mixta y PASE, cómo compran las operadoras, Compre Neuquino, innovación abierta |
| [normativa.md](normativa.md) | Normativa y estándares | SRT, SE y Neuquén (plazos de notificación), Reglas de Oro, ISO 45001/14001, IOGP, datos personales y transferencia, DPA de los proveedores, ciberseguridad de proveedores, áreas clasificadas |
| [campo.md](campo.md) | Realidad de campo | Conectividad (satelital, LTE privada, radio), dispositivos certificados y MDM, turnos, clima, ruido, relación laboral, jerga y voz a texto |
| [integracion.md](integracion.md) | Integración | Sistemas con evidencia en la cuenca, SAP PM y EHS, Maximo, Intelex, Teams, Power BI, OIDC y SCIM, ISO 14224, contrato de datos, webhooks y mapeos |
| [instalacion.md](instalacion.md) | Instalación y despliegue | Instaladores, servicio, firma, Intune, túnel con nombre, TLS en celulares, proxy, IA local, nube y región, PWA y MDM, lo que pide TI, tres modalidades |
| [comercial.md](comercial.md) | Comercial | Competidores, precios de referencia, costo por registro, financiamiento, sociedad, condiciones de compra reales, seguros, precios propuestos y plan de 12 meses |

[mercado]: mercado.md
[normativa]: normativa.md
[campo]: campo.md
[integracion]: integracion.md
[instalacion]: instalacion.md
[comercial]: comercial.md
