# Integración de ObseX con los sistemas de las operadoras

Fecha: 10/12/2026. Informe del equipo de investigación, guardado tal cual se verificó. Índice y conclusiones en `README.md`.

Todas las páginas se consultaron el 10/12/2026. "Sin confirmar" quiere decir que no encontré una fuente primaria que lo respalde, o que la fuente no abrió.

## Hallazgos (con fuentes)

### 1. Qué usan las operadoras y contratistas: evidencia pública

**SAP S/4HANA es el ERP con más evidencia en la cuenca.**
- **YPF:** el proyecto CENIT (primera de tres etapas) migra AS/400, SAP R3 y otros sistemas a S/4HANA. Abarca procesos "desde ventas y contabilidad hasta mantenimiento de plantas y gestión de almacenes" y estaba previsto hasta fines de 2024. Fuente: nota de SAP del 2/11/2021 [1]. No encontré confirmación de que haya terminado ni de que use RISE.
- **Pluspetrol:** dice que va a "migrar toda la infraestructura tecnológica al sistema de gestión central SAP S/4HANA", con RISE, además de Ariba, Concur y SuccessFactors. Fuente: SAP, 5/10/2026 [2]. La nota no menciona PM ni EHS.
- **VMOS** (el oleoducto Vaca Muerta Oil Sur): planea implementar S/4HANA con RISE. La nota lo presenta como un plan en marcha, no como algo terminado. Fuente: ITSitio, 2/9/2026 [3]. No confirma PM ni EHS. **La nota no nombra a los socios de VMOS: la lista de socios queda sin confirmar con esta fuente.**
- **Pampa Energía:** la migración a S/4HANA aparece solo en una fuente secundaria con tono promocional. Sin confirmar.
- **PAE, Vista, Shell Argentina y Tecpetrol:** no encontré evidencia pública de qué ERP o CMMS usan (CMMS = sistema de gestión de mantenimiento).

**Software HSE: casi no hay evidencia pública.**
- **YPF + Sphera:** el caso del proveedor confirma que YPF usa SpheraCloud Corporate Sustainability, junto con ERM, para reemplazar planillas de Excel en la recolección de datos **ambientales** [4]. Las cifras "150 sitios" y "de 15 días a uno" quedan **sin confirmar**: la página no las trae y el PDF no se pudo leer. No es gestión de incidentes ni de observaciones.
- **Shell + Sphera:** sin fuente citada. Sin confirmar.
- **Enablon, Intelex, Cority y SAP EHS:** no encontré ninguna operadora argentina vinculada a ellos.

**Trabajo de campo con contratistas.** Tecpetrol habría implementado ServiceMax (hoy de PTC) desde 2018 para dejar el papel en las órdenes de trabajo a subcontratistas, dentro del programa InDY. **Sin confirmar:** la página de PTC devolvió 403 y la fuente secundaria devolvió 429 [5].

**Microsoft.** YPF firmó con Microsoft una "Alianza de Transformación Digital" el 25/3/2019 [6b]. Además sumó GAIA, un chatbot basado en Azure OpenAI, a Y-click!, su plataforma de contratos y proveedores [6a]. No encontré confirmación de que use Microsoft 365, Entra ID o Power BI. Que "las operadoras usan Entra ID" sigue siendo un supuesto razonable, no un dato.

**Corrección al trabajo previo.** `producto.md` lista a Intelex, Cority, Gensuite y DNV como "la suite EHS del cliente". Para la cuenca, lo único con evidencia es **SAP S/4HANA, con mantenimiento de plantas en YPF**. El primer destino ERP con fundamento es el **aviso de mantenimiento de SAP PM**, no una suite EHS.

### 2. Cómo se integra un sistema externo con cada uno

**SAP S/4HANA, aviso de mantenimiento (PM)**
- **Servicio:** OData V2 `API_MAINTNOTIFICATION`, confirmado por las KBA [11]. La versión local es `OP_API_MAINTNOTIFICATION` 1.1.0, con versión mínima 2021 [8]. **Sin confirmar:** que en la nube vaya con el escenario de comunicación `SAP_COM_0397` (Maintenance Processing Integration). La página de ayuda [7] no se pudo leer y la búsqueda no lo encontró.
- **Entidades:** aviso, ítem, interlocutor, causa y actividad, cada una con alta y modificación. Funciones `CompleteMaintNotification` y `SetMaintNotifToInProcess` [8]. Sin confirmar que al crear devuelva el número de aviso.
- **Campos del aviso, todos confirmados:** `NotificationText`, `MaintNotificationLongText`, `NotificationType`, `MaintPriority`, `TechnicalObject` + `TechObjIsEquipOrFuncnlLoc`, `FunctionalLocation`, `ReportedByUser`, `MalfunctionStartDate/Time`, `MaintenancePlanningPlant`, `LocationDescription`, `MalfunctionEffect` y **`MaintNotifExtReferenceNumber`** (referencia externa) [9]. No encontré el largo máximo de cada campo.
- **Tipos estándar de aviso:** M1 (solicitud de mantenimiento), M2 (aviso de avería) y M3 (informe de actividad). Cada empresa los configura [10].
- **Problemas conocidos:**
  - KBA 3787252, "API_MAINTNOTIFICATION long response time": POST lento o con timeout, peor con muchos equipos o ubicaciones técnicas.
  - KBA 3192268, "Maintenance Notification API's missing Fields": falta el estado de usuario [11].
- **Token CSRF:** el SDK de SAP pide el token con `X-CSRF-Token: fetch` antes de cada pedido que no sea GET y toma en cuenta las cookies que devuelve esa respuesta [12]. **Sin confirmar:** lo específico de S/4HANA 2023 y que "algunos usuarios de comunicación no lo necesitan". La KBA 2978556 solo deja ver el síntoma ("no se puede obtener el token con GET") y la fuente de Broadcom redirige a otro sitio.
- **Autenticación:** usuario de comunicación con Basic u OAuth con credenciales de cliente (`/sap/bc/sec/oauth2/token`). Sin confirmar con estas fuentes.

**SAP S/4HANA, incidentes EHS**
- **Servicio:** la guía de SAP [13] es un documento de Word del 13/9/2023 que enlaza a `OP_API_EHS_REPORT_INCIDENT_SRV_0001`. El nombre en la nube, `API_EHS_REPORT_INCIDENT_SRV`, queda sin confirmar.
- **Sin confirmar:** el texto del PDF no se pudo extraer y la página de api.sap.com volvió vacía. Por eso no verifiqué el paquete de Integration Suite "Report Incidents to SAP S4HANA" ni nada de la tabla que sigue. **Hay que verificarla abriendo el PDF a mano antes de usarla.**

| Campo | Obligatorio | Detalle (todo sin confirmar) |
|---|---|---|
| `IncidentCategory` | sí | 001 Incidente, 002 Casi accidente, 003 Observación de seguridad |
| `IncidentTitle` | sí | hasta 255 caracteres |
| `IncidentUTCDateTime` | sí | |
| `IncidentDescriptionOfEvents` | no | |
| `EHSLocationUUID` | no | |
| `IncidentLocationDescription` | no | hasta 80 caracteres |
| latitud y longitud | no | |
| `to_Persons` | no | nombre (80) y rol (21) |
| `to_Attachments` | no | solo base64 |

- Si se confirma, la categoría 003 "Safety Observation" es exactamente lo que registra ObseX.
- Que la BAPI clásica de incidentes no está en S/4HANA queda sin confirmar: la fuente [14] devolvió 403.

**SAP local, alcance de red.** Cloud Connector abre el túnel desde la red del cliente hacia SAP BTP ("reverse invoke"), sin abrir puertos de entrada. **Sin confirmar con la fuente citada:** [15] devolvió 403 y la ayuda de SAP no se pudo leer. Es el funcionamiento conocido del producto, pero no lo verifiqué hoy. Si se confirma, un servicio externo como ObseX en la nube no llega directo a un SAP local: pasa por el middleware del cliente (Integration Suite, MuleSoft, Logic Apps).

**SAP, licencia de acceso digital.**
- Confirmado: el modelo cuenta solo la **creación** de documentos desde sistemas de terceros, en **nueve tipos de documento** (página de soporte de SAP, el Digital Access Evaluation Service).
- Según la documentación de Flexera (fuente secundaria), "service & maintenance" es uno de los nueve.
- **Sin confirmar:** el precio por bloques de 1.000 documentos al año y que no sea público. La página de producto [16] no lo dice y el curso de learning.sap.com devolvió 404.
- Tampoco confirmé si un aviso PM cuenta. Es costo del cliente y tiene que saberlo antes.

**IBM Maximo**
- **API REST:** `POST /oslc/os/<estructura>` (ej. `mxapiasset`). Con la cabecera `properties` devuelve el recurso creado y la respuesta trae la cabecera `location` [17]. Que `mxapisr` sea la estructura de las solicitudes de servicio queda sin confirmar: la nota de IBM [18] está detrás de login.
- **Clave de API:** va en la cabecera `apikey`; IBM la recomienda por sobre el parámetro de consulta [18].
- **Duplicados:** cabecera **`transactionid`** en altas, modificaciones y bajas. Si se repite, devuelve **409**. Vale **5 minutos** por defecto y la instalación lo puede cambiar (escalamiento `OSLCTXN`) [19].
- **Maximo Integration Framework:** usa estructuras de objeto, canales de publicación (salida, asíncrona por colas JMS o Kafka) y servicios empresariales [20]. Que los servicios empresariales sean la entrada es una inferencia: la página no lo dice.
- **Maximo HSE:** la página de producto confirma incidentes, peligros, casi accidentes e investigaciones [21]. **Observaciones de seguridad y defectos quedan sin confirmar:** la página no los nombra y la documentación citada devolvió 404.
- No encontré evidencia de Maximo en operadoras de la cuenca.

**Intelex.** API documentada en `https://<sistema>/api/v2/`, con convenciones OData; la respuesta de lote trae `OData-Version: 4.0` [22].
- Alta con `POST /object/{objeto}` y **GUID generado por el cliente** (idempotencia natural).
- **Corregido:** los adjuntos de documentos privados de más de 10 MB no se adjuntan, y las subidas en general dependen de `AttachmentMaxFileSize`.
- Autenticación Basic, ApiKey o Bearer. **Corregido:** Bearer exige la plataforma 6.6.7 o posterior, acceso a la API V6 y que Intelex lo habilite. ApiKey y token solo funcionan para usuarios Admin o Full Access.
- Límites: **2 altas por segundo y 2.000 por día.** **Corregido:** son por *tenant* (la instalación de cada cliente) y se comparten entre todas las integraciones, no son por integración. Al pasarse devuelve 429 con `Retry-After`. Recomienda un usuario de integración dedicado.
- El nombre del objeto de incidentes depende de cada instalación. No verifiqué el ejemplo `IncidentsObject`.

**Enablon.** apis.io dice que la documentación de la API está detrás de un login y no hay contrato público propio del proveedor [23]. No confirmé el dominio docs.enablon.com ni la falta de ambiente de prueba. Se integra por contrato o partner.

**Cority y Sphera.** No encontré documentación pública de API. Sin confirmar.

**SafetyCulture (ahora Mitti).** La documentación oficial confirma el cambio de nombre [24]. Que lo usen contratistas de la cuenca queda sin confirmar.
- API con token bearer en `https://api.mitti.com`; `api.safetyculture.io` sigue andando. Tiene webhooks.
- Requiere plan Premium o Enterprise.
- Recomienda sumar una sincronización programada por `modified_after` como respaldo de los webhooks.

**Power BI** [25]
- El conector OData Feed admite Anonymous, Windows y Basic (estos dos **requieren gateway**), Web API y cuenta organizacional.
- La autenticación OAuth/Entra ID contra servicios arbitrarios "doesn't work in most cases".
- Si la URL no es la raíz del servicio, por ejemplo porque lleva filtros, hay que elegir "Skip Test Connection" al programar la actualización.

**Microsoft Teams** [26]
- **Los conectores de Office 365, incluido el Incoming Webhook clásico, se retiraron en mayo de 2026** (despliegue del 18 al 22/5/2026). El reemplazo es la app **Workflows** (Power Automate) con el disparador "When a Teams webhook request is received".
- Límites: 28 KB por mensaje; con más de 4 pedidos por segundo, la conexión se limita.
- Acepta Adaptive Cards y MessageCard. Los botones interactivos requieren Adaptive Cards.
- El flujo pertenece a una persona y **queda huérfano si se va** sin copropietarios.
- `plataforma-y-seguridad.md` no lo menciona.

### 3. Identidad corporativa

**OIDC con Entra ID.** Descubrimiento en `https://login.microsoftonline.com/{tenant}/v2.0/.well-known/openid-configuration` y claves en `https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys` [27].

**Verificación pendiente del ADR 0006, opción b'.** OpenID Connect Core 1.0, sección 3.1.3.7, punto 6: si el `id_token` llega por comunicación directa entre el cliente y el Token Endpoint, "the TLS server validation MAY be used to validate the issuer in place of checking the token signature" [28]. **El ADR la citó de memoria; queda confirmada.** El resto de los ID Tokens exige verificar la firma.

Límite importante:
- Vale solo para el `id_token` que ObseX recibe de su propio intercambio de código.
- **No vale para tokens que otro sistema le presente a ObseX** (por ejemplo, un middleware del cliente que llame a la API de ObseX con un token de acceso de Entra). Ese caso exige verificar la firma RS256, o sea, la dependencia criptográfica.

**SCIM (alta y baja automática de usuarios desde Entra)** [29][30]:
- Entra llama a `/Users` y, si se quiere, a `/Groups`.
- Exige:
  - `op` de PATCH sin distinguir mayúsculas (Entra manda `Add`, `Replace` y `Remove`).
  - Filtros `userName eq`.
  - Respuestas `ListResponse`.
  - **TLS 1.2 como única versión aceptada.**
- **Corregido:** el token bearer de larga duración en "Secret Token" **no se admite para apps nuevas**. Para apps nuevas van las credenciales de cliente OAuth 2.0 o la federación de identidad de carga de trabajo (WIF).
- El servicio sale de los **rangos IP de Microsoft Entra** (etiqueta `AzureActiveDirectory`): el endpoint tiene que ser alcanzable desde internet, o hay que usar el agente local de aprovisionamiento, que no abre puertos de entrada.
- **Corregido:** los ciclos incrementales no son continuos. Corren uno tras otro a intervalos, de **aproximadamente cada 40 minutos** en apps fuera de la galería.
- Las bajas se mandan como `active=false`.

**SAML.** No lo investigué a fondo. Validar firmas XML exige criptografía que la biblioteca estándar no trae: el mismo problema que RS256, pero con más superficie.

### 4. Taxonomía de equipos

**ISO 14224:2016** está vigente: ISO la revisó y la confirmó en 2022. Es la tercera edición, de septiembre de 2016. Su alcance son los datos de confiabilidad y mantenimiento en petróleo, gas natural y petroquímica, y excluye los costos directos [31]. Que la taxonomía esté en la sección 8.2 queda sin confirmar (la página de ISO devolvió 403 al abrirla directo). Según una fuente secundaria que cita la Figura 4 de un trabajo de OTC [32], tiene 9 niveles:

| Nivel | Nombre | Grupo |
|---|---|---|
| 1 | Industria | uso y ubicación |
| 2 | Categoría de negocio | uso y ubicación |
| 3 | Instalación | uso y ubicación |
| 4 | Planta / unidad | uso y ubicación |
| 5 | Sección / sistema | uso y ubicación |
| 6 | Unidad de equipo | subdivisión del equipo |
| 7 | Subunidad | subdivisión del equipo |
| 8 | Componente / ítem mantenible | subdivisión del equipo |
| 9 | Parte | subdivisión del equipo |

El texto de la norma es pago, así que no lo verifiqué contra el original.

**Maestro de equipos desde SAP.** Se lee con `API_EQUIPMENT` y `API_FUNCTIONALLOCATION`. **Corregido:** la KBA 3467040 [33] no habla de un corte de 5.000 registros. Trata de un error de ejecución (`RAISE_EXCEPTION`) al instalar un equipo en una ubicación técnica con `API_EQUIPMENT`. El corte de 5.000 queda sin confirmar y lo saco de las recomendaciones.

**Maestro de equipos desde Maximo.** Se lee con `mxapiasset` [17].

**Lo que tiene ObseX hoy.** `equipos(codigo, nombre, tipo, ubicacion, creado)` en `app/db.py:44-50`. No guarda la referencia al sistema del cliente ni la jerarquía.

### 5. Estado actual de ObseX que importa para integrar (leído en el código; no se reverificó en esta pasada)

- **Idempotencia de entrada.** Ya existe: el celular genera un UUID (`static/app.js:16`), el servidor lo valida (`app/main.py:29`) y responde `duplicado` si ya lo tiene. Una observación queda identificada por `(registro_id, idx)`.
- **Exporte.** Hay un CSV con `;` (`app/main.py:732-760`), protegido por PIN. Exporta la prioridad de la IA, la final y el modo.
- **API.** No hay API versionada, ni claves por integración, ni eventos de salida, ni una marca de "modificado en" que permita leer de forma incremental.
- **Documentación expuesta.** `FastAPI(title=..., version=...)` (`app/main.py:38`) deja activos por defecto `/docs` y `/openapi.json`. Hoy se publican por el túnel sin sesión. No es grave, pero ninguna propuesta lo menciona.

## Qué implica para el producto (concreto)

1. **En el primer paso, ObseX no tiene que escribir directo en el SAP de una operadora.**
   - Un SAP local probablemente no es alcanzable desde afuera [15, sin confirmar].
   - Cada empresa configura sus tipos de aviso y catálogos [10].
   - Crear documentos puede costarle licencia al cliente [16].

   Lo realista es que ObseX **emita eventos y exponga datos**, y que el middleware del cliente cree el aviso o el incidente. El conector SAP propio llega después y como opción.
2. **La regla "la IA propone, decide una persona" se traduce en qué evento sale.** A un sistema de registro (SAP, Maximo, suite EHS) solo sale lo **aprobado o corregido**, con `datos_final`. El tipo de aviso, la categoría EHS y el objeto técnico los fija una persona en la revisión. Nunca los decide el modelo.
3. **La marca de urgencia es un aviso, no un alta.** Puede ir a Teams antes de la revisión, rotulada "propuesta del modelo, sin revisar" y con el texto de que no reemplaza la radio (regla 5). Nunca crea un aviso ni un incidente.
4. **Las reglas 1 y 3 viajan en el contrato de datos.** Cada evento lleva `modo` (real o simulado) e `inferido`. Un destino de producción rechaza lo simulado. Lo deducido va marcado en el texto largo, no como dato.
5. **Sin señal primero no cambia.** La integración ocurre en el servidor, después de la revisión, y no toca la cola del celular.
6. **La idempotencia entre sistemas se resuelve distinto en cada destino:**
   - **Intelex:** acepta un GUID propio al crear.
   - **SAP PM:** tiene `MaintNotifExtReferenceNumber`; no confirmé su largo y un UUID de 36 caracteres puede no entrar.
   - **Maximo:** `transactionid` dura 5 minutos por defecto.
   - **SAP EHS:** sin confirmar si el JSON de la guía tiene un campo de referencia externa.

   Conclusión: **ObseX tiene que guardar la correspondencia** entre su identificador y el número que asigna cada sistema, y consultarla antes de reintentar un alta.

## Recomendaciones (priorizadas)

**P0. Sin dependencias nuevas, para el primer cliente (contratista u operadora)**

1. **Contrato de datos `obsex.observacion.v1`** (JSON Schema), derivado de `prompts/esquema_respuesta.json`, más estos campos:
   - Identificación y estado: `id` = `"{registro_id}:{idx}"`, `registro_id`, `version_contrato`, `estado` (aprobada, corregida, descartada o resuelta) y `modo`.
   - Tiempos: `capturado_en` (hora del celular), `recibido_en`, `revisado_en` y `resuelta_en`.
   - Personas y equipo: `revisor`, `reportante` y `equipo{codigo, codigo_externo, sistema_externo}`.
   - Ficha: `ficha` (`datos_final`), `propuesta_ia` (`datos_ia`), `inferido`, `faltantes` y `enlace` (a la ficha en ObseX).

   Un solo contrato alimenta la API, los webhooks, el CSV y los conectores.
2. **Tabla de salida (outbox) en SQLite:** `envios(id, evento, destino, cuerpo, intentos, proximo_intento, estado, ultima_respuesta)`, más la tabla de correspondencias `vinculos_externos(sistema, id_obsex, id_externo, creado)`.
   - Un hilo con `urllib` reintenta con espera creciente y aleatoria. **Corregido**, según el calendario de ejemplo de Standard Webhooks [34]: primero de inmediato y después a los 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 14 h, 20 h y 24 h. En total son varios días, no uno.
   - El evento se escribe en la misma transacción que la aprobación, así no se pierde si se cae el proceso.
3. **Webhooks salientes firmados con Standard Webhooks** [34]:
   - Cabeceras:
     - `webhook-id`: estable entre reintentos y sirve de clave de idempotencia.
     - `webhook-timestamp`: segundos Unix.
     - `webhook-signature: v1,<base64 del HMAC-SHA256 de "id.timestamp.cuerpo">`: admite varias firmas separadas por espacio, para rotar el secreto.
   - Secreto `whsec_` de 24 a 64 bytes.
   - Se hace con `hmac`, `hashlib` y `base64` de la biblioteca estándar.
   - Eventos: `observacion.aprobada`, `observacion.corregida`, `observacion.descartada`, `observacion.resuelta` y, opcional y rotulado, `registro.urgencia_propuesta`.
4. **API pública de lectura `/api/v1/`, documentada con OpenAPI (FastAPI ya la genera):**
   - `GET /api/v1/observaciones?modificado_desde=&estado=&cursor=` (necesita una columna `modificado_en`) y `GET /api/v1/observaciones/{id}`.
   - Autenticación con **claves por integración**: guardadas como hash, con alcance (`leer`, `equipos:escribir`), revocables y con el último uso registrado. Nunca el PIN compartido.
   - Restringir `/docs` y `/openapi.json`, o desactivarlos con `docs_url=None`, cuando hay túnel o despliegue público.
5. **Teams por Workflows como primer "conector":** un POST con una Adaptive Card a la URL del flujo que arma el cliente [26].
   - Es barato, se ve en una demo y le sirve igual al contratista y a la operadora.
   - Hay que documentar el límite de 28 KB, el de 4 pedidos por segundo y que el flujo necesita copropietarios.
   - Alternativa: correo por `smtplib` (biblioteca estándar).

**P1. Datos maestros y reportes**

6. **Ampliar `equipos`:** `sitio`, `codigo_externo` (EQUNR de SAP, ASSETNUM de Maximo o TAG de planta), `tipo_objeto` (equipo o ubicación técnica), `sistema_externo`, `padre`, `clase_iso14224` (opcional) y `activo`.
   - El QR sigue llevando `/e/{codigo}` con el TAG de planta que ya está en la chapa, no el número interno de SAP.
   - Importación por CSV con una plantilla cuyas columnas se llamen como en SAP y en Maximo, y `PUT /api/v1/equipos` para cargas masivas.
   - Leer de `API_EQUIPMENT` o de `mxapiasset` queda para P2, con paginación. El corte de 5.000 quedó sin confirmar.
7. **Power BI:**
   - Documentar el endpoint JSON paginado y el CSV.
   - Con ObseX en la nube y una clave "Web API", la actualización programada no necesita gateway: según [25], solo Windows y Basic lo requieren.
   - No implementar OData completo: el costo no se justifica.
8. **Exporte programado:** primero un CSV que el cliente descarga por HTTPS con su clave, sin dependencias.
   - FTPS se puede hacer con `ftplib.FTP_TLS` de la biblioteca estándar, llamando a `prot_p()` para cifrar los datos [35].
   - **SFTP requiere una dependencia** (por ejemplo `paramiko`): solo si un cliente lo exige y con su ADR.
   - En el despliegue en planta (ADR 0005, B), lo más simple es escribir en una carpeta de red.

**P2. Primer conector ERP (cuando un cliente con SAP dé un ambiente de prueba)**

9. **Conector de referencia a SAP PM (`API_MAINTNOTIFICATION`)**, apagado por defecto y probado contra un servidor SAP simulado, como `tests/prueba_llamadas_externas.py`.
   - Antes de construirlo, entregar el **"paquete para el integrador del cliente"**: OpenAPI, ejemplos de webhooks, la tabla de mapeo de abajo y un flujo sugerido para su Integration Suite.
   - Con eso, muchas operadoras lo resuelven solas.

   Ficha → aviso SAP PM:

   | Ficha ObseX (`datos_final`) | Aviso SAP PM [9] | Regla |
   |---|---|---|
   | (tipo elegido por el revisor, por sitio) | `NotificationType` | M1 por defecto; M2 solo si hay avería. **Lo decide una persona.** |
   | `resumen` | `NotificationText` | Recortar al largo del campo (no confirmé el largo). |
   | `descripcion`, `potencial_dano`, `control_afectado`, `accion_inmediata`, `motivo_prioridad`, relato limpio, "Deducido: …", "Revisado por … el …", enlace | `MaintNotificationLongText` | Texto armado; lo deducido va rotulado. |
   | `equipo.codigo_externo` + `tipo_objeto` | `TechnicalObject` + `TechObjIsEquipOrFuncnlLoc` | Del maestro. Si falta, el aviso no se crea y se le pide a la persona. |
   | `prioridad` final | `MaintPriority` | Tabla configurable por cliente (alta → 1…). |
   | `capturado_en` | `MalfunctionStartDate/Time` | Hora del celular, no la de recepción. |
   | `lugar` | `LocationDescription` | |
   | `sitio` | `MaintenancePlanningPlant` | Configuración por sitio. |
   | `id` de ObseX | `MaintNotifExtReferenceNumber` | Más la tabla `vinculos_externos`. |
   | `reportante` | `ReportedByUser` | Sin confirmar si exige un usuario SAP; si lo exige, va en el texto largo. |

   Ficha → incidente SAP EHS [13]. **Toda la columna del medio está sin confirmar:** verificarla en el PDF antes de construir.

   | Ficha ObseX | Incidente SAP EHS | Regla |
   |---|---|---|
   | `casi_accidente_o_evento` | `IncidentCategory` | 003 (observación); 002 si la persona confirma casi accidente. **Lo decide una persona.** |
   | `resumen` | `IncidentTitle` | |
   | `capturado_en` | `IncidentUTCDateTime` | En UTC. |
   | descripción armada | `IncidentDescriptionOfEvents` | |
   | `lugar` | `IncidentLocationDescription` | Largo sin confirmar (80 según el informe previo). |
   | `sitio` | `EHSLocationUUID` | Tabla de correspondencia. |
   | `reportante` | `to_Persons` | Rol del catálogo del cliente. |
   | foto | `to_Attachments` | En base64. |
   | — | latitud y longitud | **No se mandan:** ObseX no captura GPS y sumarlo es una decisión de privacidad. |

10. **Ingreso corporativo con OIDC (ADR 0006).** La opción b' queda respaldada por la especificación [28]: sin dependencias, validando emisor, audiencia, vencimiento y `nonce`, y aceptando el `id_token` solo del intercambio directo.
    - Si después hay que **recibir** tokens de Entra en la API, hace falta la dependencia criptográfica (opción a).
    - Hasta entonces, las máquinas entran con claves por integración y webhooks firmados.

**P3. A pedido de un cliente concreto**

11. **SCIM** `/scim/v2/Users`, mínimo, con PATCH y filtro [29][30].
    - Exige un endpoint público con TLS 1.2 o el agente local de Microsoft.
    - Para una app nueva, la autenticación va con credenciales de cliente OAuth 2.0 o con WIF, no con un token de larga duración.
    - Antes alcanza con crear usuarios en el primer ingreso y tomar los roles de los grupos de Entra.
12. **Conectores:**
    - **Maximo:** `transactionid` + correspondencias. La estructura de solicitudes de servicio (`mxapisr`) está sin confirmar.
    - **Intelex:** GUID propio, respetando 2 altas por segundo y 2.000 por día, que se comparten con las otras integraciones del cliente.
    - **SAP EHS.**
    - **Enablon, Cority y Sphera:** solo con acceso a su documentación por contrato.

## Riesgos y preguntas abiertas

**Riesgos**
- **No hay evidencia de qué sistemas HSE usan las operadoras de la cuenca.** Hay que preguntarlo en cada venta: "¿dónde terminan hoy las observaciones de seguridad: SAP PM, SAP EHS, otra suite o una planilla?".
- **Costo de licencia SAP para el cliente** si ObseX crea avisos (acceso digital) [16]. Que lo confirme su área de licencias.
- **Largo de `MaintNotifExtReferenceNumber` y de `NotificationText`:** sin confirmar. Puede obligar a usar un identificador corto o solo la tabla de correspondencias.
- **Salida a internet:** el middleware y el SAP de la operadora pueden no aceptar webhooks entrantes. Puede hacer falta que el cliente consulte la API en vez de recibir eventos.
- **Flujos de Teams huérfanos** si se va quien los creó [26].
- **Maximo:** `transactionid` deduplica solo 5 minutos por defecto [19]. Un reintento al día siguiente duplica si antes no se consultan las correspondencias.
- **Intelex:** el cupo diario se comparte con las otras integraciones del cliente [22]. ObseX puede quedarse sin cupo por culpa de otro.

**Preguntas para el equipo**
- **Modo simulado:** ¿se bloquea el envío a destinos de producción o se manda marcado? Recomiendo bloquearlo y permitir solo los destinos marcados "prueba".
- **Evento `registro.urgencia_propuesta` antes de la revisión:** ¿se manda? Es útil, pero tiene que pasar por la redacción de la regla 5 y por seguridad-datos.
- **Despliegue (ADR 0005):** la nube facilita Power BI sin gateway, SCIM y los webhooks. El servidor en planta facilita llegar a un SAP local y a carpetas de red, pero complica SCIM y OIDC.
- **Pendientes de investigación:**
  - ServiceNow y las suites de los grandes contratistas.
  - La API de Cority y de Sphera.
  - La guía SAP EHS completa.
  - `SAP_COM_0397`.
  - El caso Tecpetrol–ServiceMax.

## Fuentes

Todas consultadas el 10/12/2026.

1. https://news.sap.com/latinamerica/2021/11/ypf-avanza-en-un-importante-proyecto-de-evolucion-tecnologica-con-sap/
2. https://news.sap.com/latinamerica/2026/10/pluspetrol-la-tecnologia-como-combustible-para-una-nueva-etapa-de-crecimiento/
3. https://www.itsitio.com/ar/?p=189288
4. https://sphera.com/resources/case-study/sustainability-automation-the-key-to-better-performance-and-transparency (el PDF https://sphera.com/wp-content/uploads/2024/06/YPF-ERM-Case-Study.pdf no se pudo leer)
5. https://www.ptc.com/en/case-studies/tecpetrol-streamlined-third-party-field-service (403); https://www.casestudies.com/company/servicemax/case-study/streamlined-3rd-party-field-service-on-the-oil-fields (429)
6. (a) https://news.microsoft.com/source/latam/company-news-es/ypf-revoluciona-junto-a-microsoft-la-gestion-de-contratos-con-ia-generativa/ ; (b) https://econojournal.com.ar/energia/microsoft-e-ypf-firman-alianza-para-potenciar-la-innovacion-en-las-operaciones/ (25/3/2019)
7. https://help.sap.com/docs/SAP_S4HANA_CLOUD/2dfa044a255f49e89a3050daf3c61c11/66c2037d8541405886722cffe882050a.html (sin contenido legible)
8. https://javadoc.io/static/com.sap.cloud.sdk.s4hana/s4hana-api-odata-onpremise/3.78.0/com/sap/cloud/sdk/s4hana/onpremise/datamodel/odata/services/MaintenanceNotificationService.html
9. https://javadoc.io/static/com.sap.cloud.sdk.s4hana/s4hana-api-odata-onpremise/3.78.0/com/sap/cloud/sdk/s4hana/onpremise/datamodel/odata/namespaces/maintenancenotification/MaintenanceNotification.html
10. https://help.sap.com/saphelp_470/helpdata/EN/32/543d3854126956e10000009b38f842/content.htm
11. https://userapps.support.sap.com/sap/support/knowledge/en/3787252 ; https://userapps.support.sap.com/sap/support/knowledge/en/3192268
12. https://sap.github.io/cloud-sdk/docs/js/features/connectivity/csrf ; https://userapps.support.sap.com/sap/support/knowledge/en/2978556 (solo el síntoma); la nota de Broadcom redirige a otro sitio y no se leyó
13. https://api.sap.com/odata/1.0/catalog.svc/Files('0ab090c27ee840fe86c5d03ede6d5a99')/$value (Word del 13/9/2023; texto no extraíble)
14. https://answers.sap.com/questions/306766/create-incidents-in-s4-hana-in-ehsm-bapi-bapi-bus1.html (403)
15. https://community.sap.com/t5/technology-blog-posts-by-sap/a-complete-guide-to-sap-cloud-connector-concepts-system-requirements-and/ba-p/14283064 (403)
16. https://www.sap.com/products/financial-management/digital-access.html ; https://support.sap.com/en/my-support/systems-installations/glac/digital-access-evaluation-service.html ; https://docs-sap.flexera.com/snow-optimizer-for-sap-software/4.2/user-guide/indirect-usage/digital-access (secundaria)
17. https://ibm-maximo-dev.github.io/maximo-restapi-documentation/crud/create_and_update
18. https://ibm-maximo-dev.github.io/maximo-restapi-documentation/authentication/apikey ; https://www.ibm.com/support/pages/rest-api-how-create-service-request-manage-0 (detrás de login)
19. https://ibm-maximo-dev.github.io/maximo-restapi-documentation/duplicaterequests
20. https://www.ibm.com/docs/SSLPL8_cd/com.ibm.mif.doc/gp_intfrmwk/c_if_overview.html
21. https://www.ibm.com/products/maximo/environmental-health-safety (https://www.ibm.com/docs/en/SS5GME_cd/hse/overview/whats_new_hse_91.html devolvió 404)
22. https://developers.intelex.com
23. https://apis.io/providers/enablon/
24. https://developer.mitti.com/reference/introduction
25. https://learn.microsoft.com/en-us/power-query/connectors/odata-feed
26. https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook ; https://devblogs.microsoft.com/microsoft365dev/retirement-of-office-365-connectors-within-microsoft-teams/
27. https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols-oidc
28. https://openid.net/specs/openid-connect-core-1_0.html (sección 3.1.3.7)
29. https://learn.microsoft.com/en-us/entra/identity/app-provisioning/use-scim-to-provision-users-and-groups
30. https://learn.microsoft.com/en-us/entra/identity/app-provisioning/how-provisioning-works
31. https://www.iso.org/standard/64076.html (403 al abrirla; estado confirmado por los resultados de búsqueda de iso.org)
32. https://reliamag.com/guides/how-to-build-asset-hierarchy-cmms/
33. https://userapps.support.sap.com/sap/support/knowledge/en/3467040
34. https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md
35. https://docs.python.org/3/library/ftplib.html

## Verificación

- **Datos revisados: 112.** Cuento cada cifra, nombre, norma, requisito, endpoint o nombre de API por separado. La sección 5 (código de ObseX) no entra: no se reverificó en esta pasada.
- **Confirmados contra la fuente: 74.** Entre ellos:
  - YPF/CENIT (fecha, sistemas, procesos, fin de 2024), Pluspetrol (fecha, cita, RISE, Ariba, Concur, SuccessFactors, sin PM ni EHS), VMOS con S/4HANA y RISE y su fecha, YPF + SpheraCloud y el chatbot de YPF con Azure OpenAI.
  - `OP_API_MAINTNOTIFICATION` 1.1.0 y 2021, las 5 entidades, las 2 funciones, los 14 campos del aviso, M1/M2/M3 y las KBA 3787252 y 3192268.
  - Maximo: `POST /oslc/os`, `properties`, `location`, `apikey`, `transactionid`, 409, 5 minutos y `OSLCTXN`.
  - Intelex: ruta base, GUID propio, 3 métodos de autenticación, plataforma 6.6.7, 2 por segundo y 2.000 por día, usuario dedicado.
  - Mitti (nombre, URL, bearer, webhooks, planes, `modified_after`), Power BI (tipos de autenticación, gateway, Entra, Skip Test Connection) y Teams (retiro en mayo de 2026, Workflows, disparador, 28 KB, 4 por segundo, Adaptive Cards, flujos huérfanos).
  - URLs de OIDC en Entra, OIDC Core 3.1.3.7 punto 6 y SCIM (`/Users`, `/Groups`, `op` sin mayúsculas, `userName eq`, `ListResponse`, TLS 1.2, rangos IP, agente local, `active=false`).
  - ISO 14224:2016 (vigente, confirmada en 2022, alcance) y sus 9 niveles según la fuente secundaria.
  - Standard Webhooks (cabeceras, formato de firma, `whsec_`, `webhook-id` como clave de idempotencia), `FTP_TLS` y SFTP con dependencia.
  - Acceso digital de SAP: cuenta la creación y hay nueve tipos de documento; "service & maintenance" solo por la fuente secundaria.
  - Enablon con documentación detrás de un login.
- **Corregidos: 11.**
  1. Intelex: los límites son por *tenant*, compartidos entre integraciones, no por cliente.
  2. Intelex: Bearer exige además API V6 y que Intelex lo habilite, y la clave y el token son solo para usuarios Admin o Full Access.
  3. Intelex: los 10 MB son para adjuntos de documentos privados.
  4. SCIM: el token de larga duración no se admite para apps nuevas.
  5. SCIM: los ciclos corren cada ~40 minutos, no de forma continua.
  6. KBA 3467040: no habla de un corte de 5.000 registros. El dato se sacó.
  7. VMOS: la nota no lista socios.
  8. Microsoft–YPF: la "Alianza de Transformación Digital" es de 2019 y el chatbot se llama GAIA, en Y-click!.
  9. Standard Webhooks: el calendario de reintentos dura varios días, no "hasta un día".
  10. Teams: se agregó la fecha exacta del retiro (18 al 22/5/2026) y el soporte de MessageCard.
  11. Maximo: que los servicios empresariales sean la entrada es una inferencia, y la cola puede ser JMS o Kafka.
- **Sin confirmar: 27.** Se marcaron en el texto. Son:
  - Pampa con S/4HANA; Shell + Sphera; las cifras de Sphera (150 sitios y de 15 días a 1); Tecpetrol–ServiceMax e InDY (403 y 429); que contratistas usen SafetyCulture/Mitti; la lista de socios de VMOS.
  - `SAP_COM_0397`; que el alta del aviso devuelva el número; los detalles del CSRF (S/4HANA 2023, usuarios de comunicación exentos); la ruta OAuth `/sap/bc/sec/oauth2/token` y la autenticación Basic.
  - Toda la guía SAP EHS: el nombre en la nube `API_EHS_REPORT_INCIDENT_SRV`, el paquete de Integration Suite, las categorías 001/002/003, los campos obligatorios, los largos 255/80/80/21, los adjuntos en base64 y si existe un campo de referencia externa.
  - BAPI de incidentes ausente en S/4HANA; Cloud Connector con "reverse invoke" (las fuentes dieron 403); precio de acceso digital por bloques de 1.000 y que no sea público.
  - `mxapisr`; observaciones de seguridad y defectos en Maximo HSE; el dominio docs.enablon.com y la falta de ambiente de prueba de Enablon; el objeto `IncidentsObject` de Intelex.
  - Sección 8.2 de ISO 14224; el corte de 5.000 registros en ubicaciones técnicas.
- **Límite de la verificación:** se agotó el cupo de búsquedas web a mitad de la tarea. Lo que quedó sin confirmar por 403, 429 o PDF ilegible puede confirmarse en otra pasada, abriendo las fuentes a mano o con más búsquedas.
