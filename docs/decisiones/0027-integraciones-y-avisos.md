# 0027. Integraciones y avisos: reglas de aviso sobre lo revisado, escalamiento que solo avisa, despachador con webhooks firmados e importación de equipos

- **Estado:** Propuesta. Las once decisiones de la sección "Decisiones del dueño" las aprobó el dueño el 10/12/2026 (las
  transmitió el director); lo que este ADR agrega encima (migraciones, contratos, despachador y rutas) espera la revisión del
  equipo.
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004). La firma, la protección contra
  SSRF, los secretos y la matriz de permisos son del ADR 0028 (seguridad-datos, escrito en paralelo): en esos temas, si los dos
  dicen algo distinto, manda el 0028.
- **Origen:** pedido del director "Ola 1 · Integraciones y avisos" (10/12/2026): un motor de reglas de notificación y
  escalamiento, la importación masiva de equipos con planchas de QR, y una API con webhooks firmados (HMAC), reintentos y
  registro de entregas fallidas para disparar órdenes de trabajo en un CMMS o un ERP. Parte del diseño ya aceptado: H12, H14 y
  H21 de `docs/propuestas/enterprise/roadmap.md`, el ADR 0015 y las decisiones confirmadas del roadmap.
- **Relacionado:** ADR 0002 (la IA propone), 0009 (módulos de `app/`, H4), 0010 y 0013 (migraciones y orden único), 0015 (API
  versionada; `peligro_inmediato` es un dato, no un evento), 0016 y 0017 (roles, sitios y auditoría), 0020 (grupos: un grupo
  cuenta una vez), 0025 (capacidades de campo), 0026 (reporte confidencial), 0028 (seguridad-datos: firma, SSRF, secretos y
  matriz); contratos `docs/contratos/webhook_evento.schema.json`, `destino.schema.json`, `regla_aviso.schema.json` y
  `entrega.schema.json`.
- **Revisión de backend-ia (10/12/2026):** acepta el SQL de la 0010 y la 0013 con diez cambios, que esta versión aplica: el
  aviso congela `salida` y `turno_id`; la regla 1 no depende de las claves foráneas (están apagadas en `app/`); `tomada_por` y
  toma de a una fila; una entrega se puede bloquear después de tener intentos; no se borra lo que está en vuelo y la purga es
  la retención del ADR 0028; desfase fijo por sitio en lugar de zona horaria; dos hilos; las mismas columnas de cola en
  `trabajos_ia` (0008); todo `/api/avisos*` en un módulo.

## Contexto

El dueño pidió tres cosas: avisos con escalamiento, importar equipos en cantidad con sus etiquetas de QR, y mandar eventos
firmados a un CMMS o un ERP para que ese sistema cree la orden de trabajo. Ya había diseño para buena parte:

- **H12 (alertas y escalamiento):** `revisar_vencimientos()` al arrancar, cada 5 minutos y en cada bandeja, idempotente; un
  escalamiento de la CAPA vencida que **solo avisa**; correo opcional sin el relato. Tenía reservada la migración 0010
  (`escalamientos`, de backend-ia), sin SQL.
- **H14 (activos y recurrencia):** importación por CSV con vista previa, sin borrar lo que no viene en el archivo, con columnas
  que se llaman como en SAP y Maximo. Su migración, 0012, ya está escrita (ADR 0013) y no tiene dónde guardar una importación.
- **H21 (integración saliente):** el evento se escribe en la misma transacción que la revisión (outbox); webhooks con el formato
  Standard Webhooks (`webhook-id` estable, `webhook-timestamp`, `webhook-signature: v1,…` con HMAC-SHA256) y su calendario de
  reintentos; eventos en español; bloqueo de lo simulado; Teams por Workflows. Tenía reservadas la 0013
  (`integracion_salida`, de backend-ia) y la 0014 (`claves_integracion`, de seguridad-datos), sin SQL.
- **ADR 0015:** `peligro_inmediato` y `posible_incidente` son datos, no eventos; solo sale lo revisado por una persona.
- **Decisión 14 del roadmap:** el correo queda apagado en el piloto y no hay ningún aviso antes de la revisión.

Faltaba decidir qué es crítico para avisar y a quién, cómo no saturar, cómo se reintenta y se registra una entrega, dónde viven
los secretos, cómo se importa y se imprime, y en qué migración cae cada tabla.

## Decisiones del dueño (10/12/2026)

Aprobadas por el dueño y transmitidas por el director. Este ADR las registra y no las reabre.

1. **No se reabre la decisión 14 en el piloto.** Lo pendiente y urgente solo se ordena primero en la bandeja, con contador, y no
   sale de la aplicación. El escalamiento automático va solo sobre lo revisado: la ficha aprobada crítica sin acción y la CAPA
   crítica vencida. El aviso previo a la revisión queda para un ADR futuro, rotulado "propuesta del modelo, sin revisar".
2. **Crítico** es `urgente_ahora` en `datos_final`, o una CAPA de nivel `critico`. La prioridad alta va al resumen por turno.
   Nunca se dispara sobre `datos_ia` (regla 2).
3. **Eventos en español:** `observacion.aprobada`, `observacion.corregida`, `observacion.descartada`, `observacion.resuelta`,
   `accion.creada` y `accion.verificada` (el "capa.closed" de otros sistemas). No hay un evento de urgencia: la urgencia es un
   campo del evento.
4. **Regla 8 sin excepción:** sin push con VAPID y sin bibliotecas de PDF ni de Excel. La plancha de QR es HTML imprimible
   ("Guardar como PDF"). Primero CSV; el XLSX después, leído con `zipfile` y `xml.etree`, con límites.
5. **Lo mínimo en el cuerpo, sin relato ni nombres:** id, estado, modo, equipo, `codigo_externo`, sitio, horas y enlace.
   `incluye_texto` solo con una segunda persona y auditoría. Los confidenciales, como dice el ADR 0026. El secreto `whsec_` y la
   URL de Teams van en `.env`, fuera de `datos/`. El registro de entregas guarda solo metadatos y el hash del cuerpo. El aviso
   de la tarea T5 ("qué se envía a quién") se actualiza antes de encender cualquier destino.
6. **Cadena de escalamiento:** `analista_hse`, después `supervisor_turno` y, como tercer nivel, un "jefe de sitio" que es un
   destino configurado, sin rol nuevo. Solo avisa: no reasigna ni cambia estados.
7. **Permisos:** `integracion.configurar`, solo el Administrador y solo desde la propia computadora; `integracion.log_ver`
   (metadatos), el Administrador y el `analista_hse` de su sitio; `alertas.configurar`, el `analista_hse` del sitio;
   `equipo.importar`, el `analista_hse` del sitio y el Administrador.
8. **Destinos en red privada bloqueados por defecto.** La excepción es una lista de CIDR en `.env`; cambiarla deja el evento
   `config.cambiada`.
9. **Correo (SMTP) y Teams** implementados pero apagados por defecto en el piloto, y sin relato. Slack no: lo cubre el webhook
   genérico.
10. **Importación:** un código que ya existe en otro sitio es un conflicto en la vista previa; nunca se da de baja lo que no viene
    en el archivo; aviso fuerte antes de imprimir planchas con una URL `localhost`, `http` o de un túnel `trycloudflare` efímero.
11. **Valores de ejemplo, rotulados como ejemplo:** turnos 06-14, 14-22 y 22-06; la CAPA crítica escala a +0, +4 y +24 h;
    silencio de 4 h; tope de 10 avisos por rol y turno.

## Opciones

**Motor de reglas**

| Opción | Qué es | En contra |
|---|---|---|
| A. Motor genérico | La persona escribe condiciones sobre cualquier campo | Permite una regla sobre `datos_ia` o sobre lo pendiente, que las decisiones 1 y 2 prohíben; cada regla nueva es un caso a probar |
| **B. Disparos fijos con parámetros (recomendada)** | Tres disparos (ficha crítica sin acción, CAPA crítica vencida, resumen por turno); se configuran sitio, nivel, escalones, silencio, tope, agrupación y turnos | Un disparo nuevo pide código y una línea en este ADR |
| C. Solo H12 como estaba | Vencimientos de CAPA y un contador | No cubre la ficha crítica sin acción ni el resumen por turno |

**Despachador**

| Opción | Qué es | En contra |
|---|---|---|
| A. Un hilo por productor | IA (H9), webhooks y avisos, cada uno con su manera de reintentar | Tres maneras de retomar después de un corte, tres pruebas |
| **B. Colas en tabla con la misma forma, un motor y un hilo por cola (recomendada)** | Cada productor escribe filas en su tabla; el hilo de su cola las toma de a una, manda y anota | Hay que acordar las columnas con H9 (acordadas, sección 5) |
| C. Una biblioteca de colas | Celery, RQ o similar | Regla 8 |

**Números de migración**

| Opción | Qué es | En contra |
|---|---|---|
| A. Todo con números nuevos desde la 0026 | Avisos, salida e importación después de la IA proactiva | H21 va antes del piloto (sprint 10) y una 0026 no se fusiona hasta que estén la 0015 a la 0025, salvo intercambios; la 0010 y la 0013 quedarían reservadas para tablas repetidas (`escalamientos`, `envios`) |
| **B. H12 y H21 en sus números (0010 y 0013), con el SQL acá; lo nuevo desde la 0026 (recomendada)** | La importación, que no tenía número, toma la 0026 | Cambia quién escribe la 0010 y la 0013 (antes backend-ia, que no las había escrito) |

## Recomendación

B en las tres.

### 1. Números de migración

| N.º | Nombre | Hito | Crea | Depende de |
|---|---|---|---|---|
| 0010 | `avisos` (antes `escalamientos`) | H12 | `turnos`, `reglas_aviso`, `avisos`, `sitios.desfase_min` | 0002, 0004, 0009 |
| 0013 | `integracion_salida` | H21 | `destinos`, `eventos` (el outbox), `entregas`, `entrega_intentos`, `vinculos_externos`, `observaciones.modificado_en` | 0002, 0004, 0007, 0010 |
| 0014 | `claves_integracion` | H21 | sin cambios: la escribe seguridad-datos (ADR 0028) | 0004 |
| 0026 | `importacion_equipos` | H14 (maestro ampliado) | `importaciones`, `importacion_filas` | 0002, 0004, 0007, 0012 |

- La 0010 y la 0013 ya eran de H12 y H21 y no tenían SQL. Escribirlo acá evita dos tablas para lo mismo (`escalamientos` y
  `avisos`; `envios` y `eventos`) y deja el despachador con un solo diseño. backend-ia sigue siendo dueño de los servicios.
- H21 va antes del piloto: con la 0013 entra en el orden de los hitos sin intercambiar números.
- La importación no cabía en la 0012, que ya está escrita y probada: toma la primera libre, la 0026. Si está lista antes que la
  0015 a la 0025, vale la regla de intercambio del ADR 0013 (depende solo de 0002, 0004, 0007 y 0012).
- 0007: los cambios de configuración y cada equipo importado escriben auditoría. 0012: las columnas del maestro
  (`codigo_externo`) que importa la 0026 y que lleva el evento.

Las tres se suben y se bajan en `docs/contratos/comprobar.py`, en el orden de la tabla del ADR 0013, con pruebas de cada `CHECK`
y trigger.

#### 0010 `avisos`

```sql
-- subir avisos
ALTER TABLE sitios ADD COLUMN desfase_min INTEGER NOT NULL DEFAULT -180
  CHECK (desfase_min BETWEEN -720 AND 840);
CREATE TABLE turnos (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  nombre TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 40),
  desde TEXT NOT NULL CHECK (desde GLOB '[0-2][0-9]:[0-5][0-9]' AND desde < '24:00'),
  hasta TEXT NOT NULL CHECK (hasta GLOB '[0-2][0-9]:[0-5][0-9]' AND hasta < '24:00'),
  rotulo TEXT NOT NULL DEFAULT 'ejemplo' CHECK (rotulo IN ('ejemplo', 'operadora')),
  actualizado TEXT NOT NULL,
  actualizado_por TEXT,
  UNIQUE (sitio, nombre),
  CHECK (desde <> hasta)
);
INSERT INTO turnos (id, sitio, nombre, desde, hasta, actualizado) VALUES
  ('principal-06-14', 'principal', '06-14', '06:00', '14:00', '2026-12-10T00:00:00+00:00'),
  ('principal-14-22', 'principal', '14-22', '14:00', '22:00', '2026-12-10T00:00:00+00:00'),
  ('principal-22-06', 'principal', '22-06', '22:00', '06:00', '2026-12-10T00:00:00+00:00');
CREATE TABLE reglas_aviso (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  disparo TEXT NOT NULL CHECK (disparo IN ('ficha_critica_sin_accion', 'capa_critica_vencida', 'resumen_turno')),
  fuente TEXT NOT NULL DEFAULT 'datos_final' CHECK (fuente = 'datos_final'),
  nivel TEXT NOT NULL CHECK (nivel IN ('critico', 'alto')),
  horas_escalon_1 INTEGER,
  horas_escalon_2 INTEGER,
  horas_escalon_3 INTEGER,
  silencio_horas INTEGER NOT NULL DEFAULT 4 CHECK (silencio_horas BETWEEN 0 AND 72),
  tope_por_rol_turno INTEGER NOT NULL DEFAULT 10 CHECK (tope_por_rol_turno BETWEEN 1 AND 100),
  agrupar INTEGER NOT NULL DEFAULT 1 CHECK (agrupar IN (0, 1)),
  activa INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
  rotulo TEXT NOT NULL DEFAULT 'ejemplo' CHECK (rotulo IN ('ejemplo', 'operadora')),
  actualizado TEXT NOT NULL,
  actualizado_por TEXT,
  UNIQUE (sitio, disparo),
  CHECK (disparo = 'resumen_turno' OR nivel = 'critico'),
  CHECK (disparo = 'resumen_turno' OR (horas_escalon_1 IS NOT NULL AND horas_escalon_2 IS NOT NULL
         AND horas_escalon_3 IS NOT NULL AND horas_escalon_1 >= 0 AND horas_escalon_2 >= horas_escalon_1
         AND horas_escalon_3 >= horas_escalon_2 AND horas_escalon_3 <= 720)),
  CHECK (disparo <> 'resumen_turno' OR (horas_escalon_1 IS NULL AND horas_escalon_2 IS NULL AND horas_escalon_3 IS NULL))
);
INSERT INTO reglas_aviso (id, sitio, disparo, nivel, horas_escalon_1, horas_escalon_2, horas_escalon_3, actualizado) VALUES
  ('principal-ficha-critica', 'principal', 'ficha_critica_sin_accion', 'critico', 0, 4, 24, '2026-12-10T00:00:00+00:00'),
  ('principal-capa-critica', 'principal', 'capa_critica_vencida', 'critico', 0, 4, 24, '2026-12-10T00:00:00+00:00'),
  ('principal-resumen', 'principal', 'resumen_turno', 'alto', NULL, NULL, NULL, '2026-12-10T00:00:00+00:00');
CREATE TABLE avisos (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  regla_id TEXT NOT NULL REFERENCES reglas_aviso (id),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  objeto_tipo TEXT NOT NULL CHECK (objeto_tipo IN ('observacion', 'accion', 'grupo', 'turno')),
  objeto_id TEXT NOT NULL CHECK (length(objeto_id) <= 120),
  desde TEXT NOT NULL,
  escalon INTEGER CHECK (escalon IS NULL OR escalon IN (1, 2, 3)),
  destinatario TEXT NOT NULL CHECK (destinatario IN ('analista_hse', 'supervisor_turno', 'jefe_sitio')),
  turno_id TEXT REFERENCES turnos (id),
  modo TEXT NOT NULL CHECK (modo IN ('real', 'simulado')),
  salida TEXT NOT NULL DEFAULT 'solo_app'
    CHECK (salida IN ('solo_app', 'enviado', 'agrupado', 'silencio', 'tope', 'sin_destino')),
  creado TEXT NOT NULL,
  visto_por TEXT,
  visto_rol TEXT CHECK (visto_rol IS NULL OR visto_rol IN ('supervisor_turno', 'analista_hse')),
  visto_en TEXT,
  CHECK ((escalon IS NULL) = (objeto_tipo = 'turno')),
  CHECK (escalon IS NULL OR (escalon = 1 AND destinatario = 'analista_hse')
         OR (escalon = 2 AND destinatario = 'supervisor_turno') OR (escalon = 3 AND destinatario = 'jefe_sitio')),
  CHECK (objeto_tipo <> 'turno' OR destinatario <> 'jefe_sitio'),
  CHECK (destinatario <> 'jefe_sitio' OR salida <> 'solo_app'),
  CHECK ((visto_por IS NULL) = (visto_en IS NULL) AND (visto_por IS NULL) = (visto_rol IS NULL))
);
CREATE UNIQUE INDEX avisos_una_vez ON avisos (regla_id, objeto_tipo, objeto_id, desde, destinatario);
CREATE INDEX avisos_bandeja ON avisos (sitio, destinatario, visto_en);
CREATE TRIGGER avisos_solo_visto BEFORE UPDATE ON avisos
WHEN NEW.id IS NOT OLD.id OR NEW.regla_id IS NOT OLD.regla_id OR NEW.sitio IS NOT OLD.sitio
  OR NEW.objeto_tipo IS NOT OLD.objeto_tipo OR NEW.objeto_id IS NOT OLD.objeto_id OR NEW.desde IS NOT OLD.desde
  OR NEW.escalon IS NOT OLD.escalon OR NEW.destinatario IS NOT OLD.destinatario OR NEW.modo IS NOT OLD.modo
  OR NEW.creado IS NOT OLD.creado OR NEW.salida IS NOT OLD.salida OR NEW.turno_id IS NOT OLD.turno_id
  OR OLD.visto_por IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'un aviso no cambia: solo se marca visto, una vez');
END;
CREATE TRIGGER avisos_sin_delete BEFORE DELETE ON avisos
BEGIN
  SELECT RAISE(ABORT, 'un aviso no se borra');
END;
```

```sql
-- bajar avisos
DROP TRIGGER avisos_sin_delete;
DROP TRIGGER avisos_solo_visto;
DROP TABLE avisos;
DROP TABLE reglas_aviso;
DROP TABLE turnos;
ALTER TABLE sitios DROP COLUMN desfase_min;
```

Las reglas y los turnos de ejemplo se cargan para el sitio `principal`; al crear otro sitio, el servicio copia esos valores
con el rótulo "ejemplo". `fuente` solo admite `datos_final` y `disparo` no tiene un valor para lo pendiente: las decisiones 1 y
2 quedan en la base, no solo en el código. El SQL no toca `acciones` ni `observaciones` (solo avisa).

- **La salida de un aviso no cambia.** El servicio la decide al insertarlo, en la misma transacción de la pasada (`agrupado`
  incluido), y el trigger la congela junto con `turno_id`: es la huella de lo que salió.
- **Hora de los turnos.** `turnos.desde` y `hasta` son horas locales del sitio, y la base guarda UTC. Cada sitio lleva un
  desfase fijo en minutos (`sitios.desfase_min`; −180 de ejemplo, UTC−3 sin horario de verano), que fija el Administrador con
  `config.cambiada`. No se usa `zoneinfo`: en Windows necesita el paquete `tzdata`, que la regla 8 no permite. Si vuelve el
  horario de verano, se cambia el valor.

#### 0013 `integracion_salida`

```sql
-- subir integracion_salida
ALTER TABLE observaciones ADD COLUMN modificado_en TEXT;
CREATE INDEX observaciones_modificado ON observaciones (modificado_en);
CREATE TABLE vinculos_externos (
  sistema TEXT NOT NULL CHECK (length(sistema) BETWEEN 1 AND 40),
  objeto_tipo TEXT NOT NULL CHECK (objeto_tipo IN ('observacion', 'accion')),
  objeto_id TEXT NOT NULL CHECK (length(objeto_id) <= 120),
  externo_id TEXT NOT NULL CHECK (length(externo_id) BETWEEN 1 AND 120),
  creado TEXT NOT NULL,
  creado_por TEXT NOT NULL,
  PRIMARY KEY (sistema, objeto_tipo, objeto_id)
);
CREATE TABLE destinos (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  nombre TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 1 AND 60),
  tipo TEXT NOT NULL CHECK (tipo IN ('webhook', 'teams', 'correo')),
  uso TEXT NOT NULL CHECK (uso IN ('eventos', 'avisos')),
  sitio TEXT REFERENCES sitios (id),
  url TEXT CHECK (url IS NULL OR (url LIKE 'https://%' AND length(url) <= 500)),
  ref_secreto TEXT CHECK (ref_secreto IS NULL OR (ref_secreto GLOB 'OBSEX_?*' AND ref_secreto NOT GLOB '*[^A-Z0-9_]*'
                          AND length(ref_secreto) <= 64)),
  ref_url TEXT CHECK (ref_url IS NULL OR (ref_url GLOB 'OBSEX_?*' AND ref_url NOT GLOB '*[^A-Z0-9_]*'
                      AND length(ref_url) <= 64)),
  para TEXT CHECK (para IS NULL OR (para LIKE '%_@_%' AND length(para) <= 254)),
  escalon INTEGER CHECK (escalon IS NULL OR escalon IN (1, 2, 3)),
  eventos TEXT CHECK (eventos IS NULL OR (json_valid(eventos) AND json_type(eventos) = 'array'
                      AND json_array_length(eventos) >= 1)),
  acepta_simulado INTEGER NOT NULL DEFAULT 0 CHECK (acepta_simulado IN (0, 1)),
  incluye_texto INTEGER NOT NULL DEFAULT 0 CHECK (incluye_texto IN (0, 1)),
  incluye_texto_pedido_por TEXT,
  incluye_texto_aprobado_por TEXT,
  incluye_texto_en TEXT,
  aviso_t5 TEXT CHECK (aviso_t5 IS NULL OR length(aviso_t5) <= 40),
  activo INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
  creado_por TEXT NOT NULL,
  creado_en TEXT NOT NULL,
  modificado_en TEXT NOT NULL,
  CHECK ((tipo = 'webhook') = (url IS NOT NULL)),
  CHECK ((tipo = 'webhook') = (ref_secreto IS NOT NULL)),
  CHECK ((tipo = 'teams') = (ref_url IS NOT NULL)),
  CHECK (tipo = 'correo' OR para IS NULL),
  CHECK (tipo <> 'webhook' OR uso = 'eventos'),
  CHECK ((uso = 'avisos') = (escalon IS NOT NULL)),
  CHECK ((uso = 'eventos') = (eventos IS NOT NULL)),
  CHECK (escalon IS NOT 3 OR tipo = 'teams' OR para IS NOT NULL),
  CHECK (tipo = 'webhook' OR incluye_texto = 0),
  CHECK (incluye_texto = 0 OR (incluye_texto_pedido_por IS NOT NULL AND incluye_texto_aprobado_por IS NOT NULL
         AND incluye_texto_en IS NOT NULL AND incluye_texto_pedido_por <> incluye_texto_aprobado_por)),
  CHECK (activo = 0 OR aviso_t5 IS NOT NULL)
);
CREATE TABLE eventos (
  id TEXT PRIMARY KEY CHECK (id GLOB 'evt_?*' AND length(id) <= 64),
  tipo TEXT NOT NULL CHECK (tipo IN ('observacion.aprobada', 'observacion.corregida', 'observacion.descartada',
                                     'observacion.resuelta', 'accion.creada', 'accion.verificada')),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  objeto_id TEXT NOT NULL CHECK (length(objeto_id) <= 120),
  modo TEXT NOT NULL CHECK (modo IN ('real', 'simulado')),
  confidencial INTEGER NOT NULL DEFAULT 0 CHECK (confidencial IN (0, 1)),
  cuerpo TEXT NOT NULL CHECK (json_valid(cuerpo) AND length(cuerpo) <= 8192
                              AND json_extract(cuerpo, '$.data.texto') IS NULL
                              AND json_extract(cuerpo, '$.data.relato') IS NULL),
  creado TEXT NOT NULL
);
CREATE INDEX eventos_objeto ON eventos (objeto_id, creado);
CREATE TABLE entregas (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  evento_id TEXT REFERENCES eventos (id),
  aviso_id TEXT REFERENCES avisos (id),
  destino_id TEXT NOT NULL REFERENCES destinos (id),
  estado TEXT NOT NULL DEFAULT 'pendiente'
    CHECK (estado IN ('pendiente', 'entregada', 'fallida', 'bloqueada_simulado', 'bloqueada_red')),
  intentos INTEGER NOT NULL DEFAULT 0 CHECK (intentos BETWEEN 0 AND 30),
  proximo_intento TEXT,
  tomada_hasta TEXT,
  tomada_por TEXT CHECK (tomada_por IS NULL OR length(tomada_por) <= 64),
  ultimo_status INTEGER CHECK (ultimo_status IS NULL OR ultimo_status BETWEEN 100 AND 599),
  ultimo_error TEXT CHECK (ultimo_error IS NULL OR length(ultimo_error) <= 200),
  creada TEXT NOT NULL,
  entregada_en TEXT,
  modificado_en TEXT NOT NULL,
  UNIQUE (evento_id, destino_id),
  UNIQUE (aviso_id, destino_id),
  CHECK ((evento_id IS NULL) <> (aviso_id IS NULL)),
  CHECK ((estado = 'entregada') = (entregada_en IS NOT NULL)),
  CHECK (estado <> 'entregada' OR ultimo_status BETWEEN 200 AND 299),
  CHECK (estado <> 'pendiente' OR proximo_intento IS NOT NULL),
  CHECK ((tomada_por IS NULL) = (tomada_hasta IS NULL)),
  CHECK (estado = 'pendiente' OR tomada_por IS NULL)
);
CREATE INDEX entregas_por_salir ON entregas (estado, proximo_intento);
CREATE TABLE entrega_intentos (
  entrega_id TEXT NOT NULL REFERENCES entregas (id),
  n INTEGER NOT NULL CHECK (n BETWEEN 1 AND 30),
  en TEXT NOT NULL,
  status INTEGER CHECK (status IS NULL OR status BETWEEN 100 AND 599),
  duracion_ms INTEGER CHECK (duracion_ms IS NULL OR duracion_ms >= 0),
  error TEXT CHECK (error IS NULL OR length(error) <= 200),
  hash_cuerpo TEXT NOT NULL CHECK (length(hash_cuerpo) = 64),
  PRIMARY KEY (entrega_id, n)
);
CREATE TRIGGER eventos_sin_update BEFORE UPDATE ON eventos
BEGIN
  SELECT RAISE(ABORT, 'un evento no se cambia: es el cuerpo que se firma');
END;
CREATE TRIGGER entregas_simulado_bloqueado BEFORE INSERT ON entregas
WHEN NEW.estado <> 'bloqueada_simulado'
  AND coalesce((SELECT modo FROM eventos WHERE id = NEW.evento_id),
               (SELECT modo FROM avisos WHERE id = NEW.aviso_id), 'simulado') = 'simulado'
  AND coalesce((SELECT acepta_simulado FROM destinos WHERE id = NEW.destino_id), 0) = 0
BEGIN
  SELECT RAISE(ABORT, 'lo simulado no sale a un destino que no lo acepta (regla 1)');
END;
CREATE TRIGGER entregas_con_origen_y_destino BEFORE INSERT ON entregas
WHEN NOT EXISTS (SELECT 1 FROM destinos WHERE id = NEW.destino_id)
  OR (NEW.evento_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM eventos WHERE id = NEW.evento_id))
  OR (NEW.aviso_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM avisos WHERE id = NEW.aviso_id))
BEGIN
  SELECT RAISE(ABORT, 'una entrega es de un evento o aviso y de un destino que existen');
END;
CREATE TRIGGER entregas_identidad_fija BEFORE UPDATE ON entregas
WHEN NEW.id IS NOT OLD.id OR NEW.evento_id IS NOT OLD.evento_id OR NEW.aviso_id IS NOT OLD.aviso_id
  OR NEW.destino_id IS NOT OLD.destino_id OR NEW.creada IS NOT OLD.creada
BEGIN
  SELECT RAISE(ABORT, 'una entrega no cambia de evento, aviso ni destino');
END;
CREATE TRIGGER entregas_bloqueo_fijo BEFORE UPDATE OF estado ON entregas
WHEN OLD.estado = 'bloqueada_simulado' AND NEW.estado <> OLD.estado
BEGIN
  SELECT RAISE(ABORT, 'una entrega bloqueada por simulado no se libera');
END;
CREATE TRIGGER entrega_intentos_solo_agrega BEFORE UPDATE ON entrega_intentos
BEGIN
  SELECT RAISE(ABORT, 'el registro de entregas solo agrega');
END;
CREATE TRIGGER eventos_borrar_sin_pendientes BEFORE DELETE ON eventos
WHEN EXISTS (SELECT 1 FROM entregas WHERE evento_id = OLD.id AND estado = 'pendiente')
BEGIN
  SELECT RAISE(ABORT, 'un evento con entregas pendientes no se borra');
END;
CREATE TRIGGER entregas_borrar_cerrada BEFORE DELETE ON entregas
WHEN OLD.estado = 'pendiente'
BEGIN
  SELECT RAISE(ABORT, 'una entrega pendiente no se borra');
END;
CREATE TRIGGER entrega_intentos_borrar_cerrada BEFORE DELETE ON entrega_intentos
WHEN EXISTS (SELECT 1 FROM entregas WHERE id = OLD.entrega_id AND estado = 'pendiente')
BEGIN
  SELECT RAISE(ABORT, 'los intentos de una entrega pendiente no se borran');
END;
```

```sql
-- bajar integracion_salida
DROP TRIGGER entrega_intentos_borrar_cerrada;
DROP TRIGGER entregas_borrar_cerrada;
DROP TRIGGER eventos_borrar_sin_pendientes;
DROP TRIGGER entregas_identidad_fija;
DROP TRIGGER entregas_con_origen_y_destino;
DROP TRIGGER entrega_intentos_solo_agrega;
DROP TRIGGER entregas_bloqueo_fijo;
DROP TRIGGER entregas_simulado_bloqueado;
DROP TRIGGER eventos_sin_update;
DROP TABLE entrega_intentos;
DROP TABLE entregas;
DROP TABLE eventos;
DROP TABLE destinos;
DROP TABLE vinculos_externos;
DROP INDEX observaciones_modificado;
ALTER TABLE observaciones DROP COLUMN modificado_en;
```

`observaciones.modificado_en` y `vinculos_externos` (el número de orden de trabajo que devuelve el CMMS, guardado por la API de
H21 con la clave de esa integración) son los de H21; la tabla `envios` del roadmap es ahora `eventos` (uno por cambio) más
`entregas` (uno por destino). Las claves de la API de lectura siguen en la 0014, de seguridad-datos.

Las claves foráneas están apagadas en `app/` (`PRAGMA foreign_keys` no se enciende), así que la regla 1 no se apoya en
`REFERENCES`: un evento o un aviso que no existe cuenta como simulado, un destino que no existe cuenta como "no acepta", y
una entrega cuyo evento, aviso o destino no existe se rechaza. Una entrega no cambia de destino después de creada.

#### 0026 `importacion_equipos`

```sql
-- subir importacion_equipos
CREATE TABLE importaciones (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  sitio TEXT NOT NULL REFERENCES sitios (id),
  formato TEXT NOT NULL CHECK (formato IN ('csv', 'xlsx')),
  archivo_sha256 TEXT NOT NULL CHECK (length(archivo_sha256) = 64),
  filas INTEGER NOT NULL CHECK (filas BETWEEN 1 AND 5000),
  estado TEXT NOT NULL DEFAULT 'vista_previa' CHECK (estado IN ('vista_previa', 'aplicada', 'descartada')),
  por TEXT NOT NULL,
  por_rol TEXT NOT NULL CHECK (por_rol IN ('analista_hse', 'administrador')),
  creada_en TEXT NOT NULL,
  cerrada_en TEXT,
  CHECK ((estado = 'vista_previa') = (cerrada_en IS NULL))
);
CREATE TABLE importacion_filas (
  importacion_id TEXT NOT NULL REFERENCES importaciones (id),
  linea INTEGER NOT NULL CHECK (linea >= 2),
  codigo TEXT CHECK (codigo IS NULL OR length(codigo) <= 40),
  accion TEXT NOT NULL CHECK (accion IN ('crear', 'actualizar', 'sin_cambios', 'conflicto', 'error')),
  datos TEXT CHECK (datos IS NULL OR (json_valid(datos) AND length(datos) <= 2000
                    AND json_extract(datos, '$.estado') IS NULL AND json_extract(datos, '$.sitio') IS NULL)),
  detalle TEXT CHECK (detalle IS NULL OR length(detalle) <= 200),
  PRIMARY KEY (importacion_id, linea),
  CHECK (accion NOT IN ('conflicto', 'error') OR detalle IS NOT NULL),
  CHECK (accion NOT IN ('crear', 'actualizar') OR (codigo IS NOT NULL AND datos IS NOT NULL))
);
CREATE TRIGGER importacion_filas_otro_sitio BEFORE INSERT ON importacion_filas
WHEN NEW.accion IN ('crear', 'actualizar') AND EXISTS (
  SELECT 1 FROM equipos e JOIN importaciones i ON i.id = NEW.importacion_id
  WHERE e.codigo = NEW.codigo AND e.sitio <> i.sitio)
BEGIN
  SELECT RAISE(ABORT, 'un código que ya existe en otro sitio es un conflicto, no un alta');
END;
CREATE TRIGGER importacion_filas_fijas BEFORE UPDATE ON importacion_filas
BEGIN
  SELECT RAISE(ABORT, 'la vista previa no se edita: se sube el archivo otra vez');
END;
CREATE TRIGGER importaciones_una_vez BEFORE UPDATE ON importaciones
WHEN OLD.estado <> 'vista_previa' OR NEW.id IS NOT OLD.id OR NEW.sitio IS NOT OLD.sitio
  OR NEW.formato IS NOT OLD.formato OR NEW.archivo_sha256 IS NOT OLD.archivo_sha256 OR NEW.filas IS NOT OLD.filas
  OR NEW.por IS NOT OLD.por OR NEW.por_rol IS NOT OLD.por_rol OR NEW.creada_en IS NOT OLD.creada_en
BEGIN
  SELECT RAISE(ABORT, 'una importación se aplica o se descarta una sola vez');
END;
```

```sql
-- bajar importacion_equipos
DROP TRIGGER importaciones_una_vez;
DROP TRIGGER importacion_filas_fijas;
DROP TRIGGER importacion_filas_otro_sitio;
DROP TABLE importacion_filas;
DROP TABLE importaciones;
```

### 2. Qué es crítico y sobre qué se avisa (decisiones 1 y 2)

- **Solo lo revisado por una persona:** se lee `observaciones.datos_final` de una ficha `aprobada` o `corregida`, y las
  `acciones`, que crea una persona (H11). Nunca `datos_ia`: `reglas_aviso.fuente` solo admite `datos_final`, y el contrato
  `regla_aviso` también.
- **Crítico:** en una ficha, `urgente_ahora = true` en `datos_final` (con la ficha v2 de H10, `peligro_inmediato.valor = true`,
  que lo reemplaza); en una acción, `nivel = 'critico'`. La prioridad `alta` de una ficha y el nivel `alto` de una acción van al
  resumen por turno y no escalan.
- **Lo pendiente no avisa.** Una ficha pendiente y urgente va primero en la bandeja y suma al contador "urgentes sin revisar";
  no crea avisos ni sale de la aplicación (decisión 14 del roadmap, sin reabrir). El aviso previo a la revisión queda para un ADR
  futuro, con el rótulo "propuesta del modelo, sin revisar".
- No avisan una positiva (ADR 0025: no tiene prioridad), una descartada ni una resuelta.
- El mapa del ADR 0025 cuenta como crítico también la prioridad alta, porque pinta condiciones; escalar pide algo más estrecho.
  Las dos definiciones conviven y cada una dice para qué es.

### 3. Motor de reglas de aviso (H12)

Tres disparos fijos. Cada regla es de un sitio y guarda nivel, escalones, silencio, tope y agrupación (contrato
`regla_aviso.schema.json`).

| Disparo | Cuándo cumple | Empieza el ciclo (`desde`) | Avisa a |
|---|---|---|---|
| `ficha_critica_sin_accion` | ficha aprobada o corregida, crítica, sin resolver, sin ninguna acción en `abierta`, `en_curso`, `cierre_propuesto` ni `verificada` | la revisión, o la última acción que se anuló o rechazó | los tres escalones |
| `capa_critica_vencida` | acción de nivel `critico` en `abierta` o `en_curso` con `vence_en` pasado | `vence_en` | los tres escalones |
| `resumen_turno` | al terminar cada turno del sitio, con lo de nivel `alto` o más que quedó abierto | el fin del turno | `supervisor_turno` y `analista_hse` del sitio, un aviso cada uno |

- **Escalones (decisión 6):** 1 `analista_hse`, 2 `supervisor_turno`, 3 jefe de sitio, a +0, +4 y +24 horas del comienzo del
  ciclo (valores de ejemplo, decisión 11, iguales para los dos disparos). Una CAPA crítica que vence a las 10:00 avisa a las
  10:00 a la analista, a las 14:00 a la supervisora y a las 10:00 del día siguiente al jefe de sitio, si sigue vencida. Una ficha
  crítica aprobada a las 8:00 avisa en el acto en la bandeja de la analista (el +0 casi siempre lo ve quien aprobó), a las
  12:00 a la supervisora si nadie creó una acción, y así.
- **El jefe de sitio** no es un rol ni tiene bandeja: es un destino (sección 6) con `escalon = 3`. Si no hay uno encendido, el
  aviso se guarda igual con `salida = 'sin_destino'` y la bandeja de los escalones 1 y 2 dice "llegó al tercer nivel".
- **Solo avisa:** el motor escribe en `avisos` (y en `entregas`, si hay un destino); no cambia el estado de la ficha ni de la
  acción, no reasigna y no crea acciones. Marcar visto un aviso no frena el escalamiento: lo frena la acción o la resolución.
- **Cuándo corre:** `servicios/avisos.revisar(ahora)` al arrancar, cada 5 minutos en el hilo de salida del despachador
  (sección 5) y al abrir la bandeja. Es idempotente: el índice único `(regla, objeto, desde, destinatario)` hace que dos
  pasadas creen un solo aviso por escalón y ciclo. Si la condición se corta (alguien creó la acción) y vuelve (la anularon),
  empieza otro ciclo.
- **Sitio y turno:** los avisos de los escalones 1 y 2 los ve quien tiene ese rol en ese sitio (o alcance `todos`). El turno
  arma el resumen y cuenta el tope, en la hora local del sitio (`sitios.desfase_min`, sección 1). Turnos de ejemplo: 06-14,
  14-22 y 22-06, rotulados "ejemplo" hasta tener los de la operadora.

**Para no saturar.** Estas reglas limitan solo lo que sale de la aplicación; la bandeja muestra siempre todo.

- **Agrupación (ADR 0020):** las fichas de un mismo grupo cuentan como un aviso (`objeto_tipo = 'grupo'`), y los avisos de una
  misma pasada para el mismo destinatario y sitio salen en un solo mensaje (`salida = 'agrupado'` en los que viajan dentro de
  otro).
- **Silencio (4 h, ejemplo):** un objeto (ficha, acción o grupo) que ya le mandó un mensaje a un destinatario no le manda otro en
  4 horas, aunque empiece otro ciclo o lo toque la otra regla. El aviso se guarda igual, con `salida = 'silencio'`.
- **Tope (10 por rol y turno, ejemplo):** desde el aviso 11 del mismo destinatario, sitio y turno no sale nada más
  (`salida = 'tope'`), y el resumen del turno dice cuántos quedaron sin salir.

### 4. Eventos y lo que llevan (decisiones 3 y 5)

- **Seis tipos**, escritos en `eventos` en la misma transacción que el cambio: `servicios/revision.py` (aprobar sin cambios →
  `observacion.aprobada`; con cambios → `observacion.corregida`; descartar → `observacion.descartada`; resolver →
  `observacion.resuelta`) y `servicios/acciones.py` de H11 (crear → `accion.creada`; verificar → `accion.verificada`). Reabrir y
  los pasos intermedios de una acción no emiten.
- **Sin eventos de urgencia:** ni por `peligro_inmediato`, ni por `posible_incidente`, ni por nada pendiente (ADR 0015). La
  urgencia viaja como campo (`urgente_ahora`) y el nivel de la acción también (`nivel`). La tabla `eventos` no admite otros tipos.
- **El cuerpo** sigue Standard Webhooks (`type`, `timestamp`, `data`; contrato `webhook_evento.schema.json`). En `data` va lo
  mínimo: `id`, `objeto`, `observacion_id`, `estado`, `resuelta`, `modo`, `urgente_ahora`, `nivel`, `equipo`, `codigo_externo`,
  `sitio`, `confidencial`, las horas (`observacion`, `recibido`, `revisado`, `resuelta` y `vence`), `enlace`, `incluye_texto` y
  `texto`. No van el relato, la transcripción, los nombres (reportante, revisor, responsable), el audio ni la foto. Quien necesite
  más lee la API v1 con su clave (ADR 0015).
- **`incluye_texto`:** solo en un destino `webhook` que lo tenga aprobado por una segunda persona (sección 6), con auditoría.
  Agrega `texto: {resumen, lugar}` de `datos_final` al armar el cuerpo de cada intento; nunca la transcripción. Teams y el correo,
  nunca (decisión 9).
- **Confidenciales** (ADR 0026, "igual que el CSV"): `confidencial: true`, las horas solo con la fecha (`AAAA-MM-DD`) y
  `texto: null` aunque el destino tenga `incluye_texto`.
- **Simulado:** cada evento y cada aviso lleva `modo`. Hacia un destino sin `acepta_simulado`, la entrega nace
  `bloqueada_simulado` y no sale (regla 1; trigger de la 0013). El despachador vuelve a mirar `acepta_simulado` antes de cada
  intento: si el destino dejó de aceptarlo, la entrega pasa a `bloqueada_simulado` aunque ya haya tenido intentos.
- `eventos.cuerpo` guarda el cuerpo sin `texto` y no se cambia (trigger). Se crea una entrega por cada destino suscripto y
  encendido en ese momento; encender un destino después no manda lo anterior (eso se lee con `modificado_desde` en la API v1).
  El evento se borra cuando ya no le queda ninguna entrega pendiente: el cuerpo vive en la tabla de salida solo mientras está
  pendiente (ADR 0028, sección 5). La base no deja borrarlo antes.
- **Una revisión, un evento.** `servicios/revision.revisar` ya corre dentro de un `with conexion() as c`: el evento entra en la
  misma transacción que el cambio. Para que dos aprobaciones simultáneas de la misma ficha no den dos eventos, con H21 la
  revisión pasa a `transaccion()` (`BEGIN IMMEDIATE`), que serializa también la lectura previa.

### 5. Despachador: colas en tabla, un motor y dos hilos

- **Una forma de cola:** `estado`, `intentos`, `proximo_intento`, `tomada_hasta` y `tomada_por`, con los mismos nombres en
  `entregas` (0013) y en `trabajos_ia` (0008, H9; backend-ia la escribe al empezar H9). El código común (`bd/cola.py`, con la
  tabla sacada de una lista fija, nunca del pedido) toca solo `estado = 'pendiente'`, `proximo_intento`, la toma e `intentos`.
  Los estados finales y el calendario son de cada tabla: la IA termina en `hecho` o `a_mano` y no usa el calendario de Standard
  Webhooks, porque cada intento se paga (ADR 0024).
- **Un motor y dos hilos** (`servicios/despachador.py`, sin `fastapi`; `docs/propuestas/plataforma/despachador.md`): uno de
  salida (webhooks, Teams y correo; corre `avisos.revisar()` cada 5 minutos) y uno de IA con 2 trabajadores (configurable). Así
  una llamada a la IA, que espera hasta 90 s (configurable hasta 600), no frena los envíos, y un destino lento no demora el
  ordenado de un registro. Arrancan en el `lifespan` (`_ciclo` de `app/main.py`): `despachador.arrancar()` antes del `yield` y
  `despachador.parar()` después; cada hilo se apaga con su propio `threading.Event` y duerme con `evento.wait(5)`.
- **De a una fila:** cada trabajador toma una fila con `proximo_intento` cumplido y sin toma vigente (`UPDATE … SET
  tomada_hasta = ?, tomada_por = ? WHERE id = ? AND estado = 'pendiente' AND (tomada_hasta IS NULL OR tomada_hasta < ?)`, con
  un `tomada_por` al azar por cada toma), la manda fuera de toda transacción y anota el resultado con
  `WHERE id = ? AND tomada_por = ?`, soltando la toma. Si la toma venció y la tomó otra instancia, la anotación no toca ninguna
  fila (`rowcount` 0) y no se cuenta dos veces. La hora de la toma no sirve de marca: `ahora()` tiene resolución de segundos.
  Plazo de la toma: 120 s en la salida (un intento espera 15 s); 15 minutos con renovación en la IA.
- **Al menos una vez:** si la instancia se corta a mitad de un envío, la toma vence y otra vuelta lo manda de nuevo con el mismo
  `webhook-id`; el receptor deduplica por ese id, como pide Standard Webhooks. El orden entre eventos no se garantiza: el
  receptor ordena por `timestamp`.
- **Calendario (Standard Webhooks, el de H21):** inmediato, 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 14 h, 20 h y 24 h: diez intentos
  en algo más de tres días, con 15 segundos de espera por intento. Un `Retry-After` (429 o 503) se respeta si es mayor que el
  próximo paso, hasta 24 horas.
- **Resultado:** 2xx, `entregada`. 410, `fallida`, y el destino se apaga (`config.cambiada` con actor `sistema`). Cualquier
  otro status, sin red o tiempo agotado: sigue el calendario; agotado, `fallida`. Las redirecciones no se siguen (ADR 0028).
  "Reintentar" una `fallida` (Administrador, desde la propia computadora) le da un intento más, hasta 30 en total.
- **Red privada (decisión 8):** antes de cada intento se resuelve el nombre; si alguna dirección es privada, de loopback,
  link-local o reservada y no está en la lista de CIDR permitidos de `.env`, la entrega queda `bloqueada_red`, sin intentar. El
  nombre de la variable, la validación y el resto de la protección contra SSRF los fija el ADR 0028.
- **Firma** (Standard Webhooks; el detalle y la rotación, en el ADR 0028): `webhook-id` = `eventos.id` (el mismo en todos los
  intentos y destinos), `webhook-timestamp` = segundos del intento, `webhook-signature: v1,<base64 de HMAC-SHA256>` sobre
  `"{id}.{timestamp}.{cuerpo}"`; durante una rotación van dos firmas separadas por un espacio. El secreto `whsec_…` vive en
  `.env` con el nombre que dice `destinos.ref_secreto`: la base guarda el nombre de la variable, nunca el valor (un `CHECK`
  rechaza lo que no sea un nombre `OBSEX_…`).
- **Registro de entregas (decisión 5):** `entrega_intentos` guarda, por intento, el número, la hora, el status, la duración, un
  error corto (hasta 200 caracteres, nunca el cuerpo de la respuesta) y el `sha256` del cuerpo exacto que salió. No guarda el
  cuerpo, la URL ni las cabeceras (la URL de Teams es un secreto). Solo agrega (trigger). Contrato `entrega.schema.json`.
- **Qué se borra y cuándo:** nada que esté en vuelo. La base no deja borrar una entrega pendiente, sus intentos ni el evento
  que todavía tiene una entrega pendiente (triggers). Lo demás lo purga la retención del ADR 0028 (el registro de entregas, a
  los 90 días); el evento, apenas no le queda nada pendiente (sección 4). No hay otro borrado.
- **Teams y correo** (decisión 9): una tarjeta adaptativa de hasta 28 KB a la URL del flujo, que vive en `.env`
  (`destinos.ref_url`); el correo con `smtplib`, en texto plano, con la configuración SMTP en `.env` (la de H12). Los dos sin el
  relato, con el rótulo "simulado" si corresponde, y apagados por defecto en el piloto. Slack no: el webhook genérico lo cubre.
- **Un destino lento** puede demorar a los demás en el hilo de salida (15 segundos por intento). Después de un tiempo agotado
  o un error de red de un destino, sus demás entregas pasan a la vuelta siguiente: sin eso, 100 entregas de 15 s tapan la salida
  25 minutos (`docs/propuestas/plataforma/despachador.md`).

### 6. Destinos (contrato `destino.schema.json`)

- **Tipos:** `webhook`, `teams` y `correo`. **Uso:** `eventos` (con la lista de tipos que recibe) o `avisos` (con su escalón: 1,
  2 o 3). Un webhook es siempre de eventos.
- **Nacen apagados y sin simulado.** Encender uno pide que el texto de "qué se envía a quién" (tarea T5, H19) ya lo nombre:
  `aviso_t5` guarda la versión del texto que lo cubre, y sin ella la base no lo deja encender (decisión 5).
- **Dónde está cada dato:** el webhook guarda su URL `https://` en la base (no es un secreto; una URL con usuario y clave se
  rechaza) y su secreto en `.env`. Teams guarda en `.env` la URL del flujo. El correo de los escalones 1 y 2 va a los usuarios de
  ese rol y sitio (`usuarios.correo`); el del jefe de sitio, a una dirección fija (`para`), o el jefe de sitio es un destino Teams.
- **`incluye_texto`:** solo en un webhook. Lo pide el Administrador y lo aprueba otra persona (la base exige dos distintas), con
  `config.cambiada`. Quién aprueba lo fija la matriz del ADR 0028; la propuesta es un `analista_hse` con alcance en el sitio del
  destino, porque el Administrador no ve la evidencia (ADR 0016).
- **Configurarlos** es `integracion.configurar`: el Administrador, desde la propia computadora. Cada cambio deja
  `config.cambiada`.
- **Enlaces que no van a andar:** al encender un destino, si la URL pública de ObseX (la que arma `enlace`) es `localhost`, `http`
  o un túnel `trycloudflare.com`, la pantalla lo advierte.

### 7. Importación de equipos y planchas de QR (decisiones 4 y 10)

- **Formato:** CSV primero; XLSX después, con `zipfile` y `xml.etree`. La plantilla nombra las columnas como SAP y Maximo (H14):
  `codigo` (el TAG de la chapa, lo que lleva el QR), `nombre`, `tipo`, `ubicacion`, `codigo_externo`, `sistema_externo`,
  `tipo_objeto`, `padre` y `clase_iso14224`. UTF-8, con o sin BOM; separador `,` o `;` (Excel en español usa `;`).
- **Dos pasos:** subir el archivo da una vista previa, con cada fila marcada `crear`, `actualizar`, `sin_cambios`, `conflicto`
  o `error`, con su número de línea y el motivo. Después se aplica o se descarta. Aplicar es una transacción: crea y actualiza
  las filas `crear` y `actualizar`, deja un evento de auditoría por equipo con el valor anterior y el nuevo, y marca la
  importación `aplicada`. Se aplica una sola vez, y la vista previa no se edita: se sube el archivo otra vez.
- **Conflicto:** un código que ya existe en otro sitio no se crea ni se mueve; queda `conflicto` y la base no deja guardarlo
  como alta. El sitio es el de la importación, que elige quien importa entre los suyos; el archivo no trae sitio ni estado.
- **Nunca se da de baja:** lo que no viene en el archivo queda como está. Una fila no puede dar de baja (no existe esa acción ni
  la columna `estado`); dar de baja sigue siendo de a uno, en la página de equipos, con auditoría.
- **Límites** (ejemplo; el ADR 0028 los puede ajustar): archivo de hasta 2 MB, 5000 filas, 20 columnas y celdas de hasta 200
  caracteres. XLSX: hasta 50 entradas en el zip, hasta 20 MB descomprimidos y una relación de compresión de hasta 100; solo la
  primera hoja y `sharedStrings`; cualquier `<!DOCTYPE` se rechaza. Un código que empieza con `=`, `+`, `-` o `@` es un error.
- **Quién:** `equipo.importar`, el `analista_hse` del sitio y el Administrador.
- **Planchas de QR:** una página HTML para imprimir (`/equipos/planchas`, con "Guardar como PDF" del navegador), sin biblioteca
  de PDF (regla 8). El QR se arma en el navegador con `static/vendor/qrcode.js`, como hoy en `equipos.js`; por importación o por
  lista de códigos, en el tamaño que se elija (H14). Cada etiqueta lleva el QR de `/e/{codigo}` y el código abajo.
- **Aviso fuerte antes de imprimir (decisión 10):** si la dirección base es `localhost`, `127.0.0.1`, `http://` o un túnel
  `trycloudflare.com` efímero, la página muestra una franja (que no sale impresa) y una casilla "Entiendo que estos QR van a dejar
  de funcionar"; el botón Imprimir se habilita al marcarla. Los archivos nuevos de `static/` van a `sw.js` con `obsex-vN` subido
  (regla 12).

### 8. Permisos y auditoría (decisión 7; la matriz es del ADR 0028)

| Acción | Quién | Notas |
|---|---|---|
| `integracion.configurar` | Administrador | solo desde la propia computadora; destinos, `incluye_texto` (pedido), reintentar |
| `integracion.log_ver` | Administrador; `analista_hse` de su sitio | solo metadatos (`entregas` y `entrega_intentos`) |
| `alertas.configurar` | `analista_hse` del sitio | reglas, turnos, silencio y tope |
| `equipo.importar` | `analista_hse` del sitio; Administrador | vista previa, aplicar y descartar |

Ver los avisos y marcarlos vistos es de quien tiene el rol del escalón en el sitio. Eventos de auditoría propuestos (los nombres
los fija el ADR 0028): `config.cambiada` (destinos, `incluye_texto`, reglas, turnos, lista de CIDR, destino apagado por un 410),
`entrega.reintentada`, `equipos.importados` (uno por importación aplicada, además del cambio de cada equipo) y `aviso.visto`.

### 9. Dónde caen las rutas (partición de H4)

Ninguna entra a `app/main.py` (ADR 0008). Cada una entra con su módulo de `app/rutas/`; los servicios siguen el ADR 0009 (la
transacción la abre el servicio, la auditoría va en la misma transacción con `servicios.auditoria.agregar(c, ...)`, los
rechazos son `Rechazo`).

| Ruta o pieza | Quién | `rutas/` | `servicios/` | `bd/` | Desde |
|---|---|---|---|---|---|
| Emitir un evento al revisar (aprobar, corregir, descartar, resolver) | revisor | `revision.py` (la de hoy) | `revision.py` llama a `eventos.registrar(c, …)` (nuevo) | `integracion.py` (nuevo) | H21 |
| Emitir un evento al crear o verificar una acción | revisor | `acciones.py` (H11) | `acciones.py` llama a `eventos.registrar` | `integracion.py` | H11 y H21 |
| `GET /api/avisos` (contador y lista del rol y sitio) y `POST /api/avisos/{id}/visto` | `analista_hse`, `supervisor_turno` | `avisos.py` (nuevo) | `avisos.py` (nuevo) y auditoría | `avisos.py` (nuevo) | H6, H7 y H12 |
| `GET` y `PUT /api/avisos/reglas`, `GET` y `PUT /api/avisos/turnos` | `analista_hse` del sitio | `avisos.py` | `avisos.py` y auditoría | `avisos.py` | H6, H7 y H12 |
| `GET`, `POST` y `PUT /api/integracion/destinos`; pedir y aprobar `incluye_texto` | Administrador, desde la propia computadora; aprueba otra persona | `integracion.py` (nuevo) | `destinos.py` (nuevo) y auditoría | `integracion.py` | H6, H7 y H21 |
| `GET /api/integracion/entregas` (registro, metadatos) | Administrador; `analista_hse` de su sitio | `integracion.py` | `entregas.py` (nuevo) | `integracion.py` | H21 |
| `POST /api/integracion/entregas/{id}/reintentar` | Administrador, desde la propia computadora | `integracion.py` | `entregas.py` y auditoría | `integracion.py` | H21 |
| `POST /api/equipos/importaciones`, `GET /api/equipos/importaciones/{id}`, `POST …/{id}/aplicar` y `POST …/{id}/descartar` | `analista_hse` del sitio; Administrador | `equipos.py` | `importacion.py` (nuevo), `equipos.py` y auditoría | `importaciones.py` (nuevo), `equipos.py` | H6, H7 y H14 |
| `GET /equipos/planchas` (HTML para imprimir) | revisor con sesión | `paginas.py` | `equipos.py` | `equipos.py` | H14 |
| Despachador y motor de avisos | el servidor | — (`despachador.arrancar()` y `parar()` en el `lifespan` de `main.py`) | `despachador.py` (dos hilos), `entregas.py`, `canales.py` (firma, Teams, correo; nuevos) y `avisos.py` | `cola.py` (nuevo), `integracion.py`, `avisos.py` y `trabajos_ia.py` (H9) | H12 y H21; H9 para el hilo de IA |

Todo `/api/avisos*` va en `rutas/avisos.py`: un prefijo por módulo, para que el orden en que se incluyen los routers no
decida qué ruta atiende un pedido. El paso 8 de H4 ya está fusionado (`app/main.py` en 75 líneas; `tests/prueba_rutas.py`
exige menos de 80): deja `app/rutas/` y el `lifespan`, pero ninguna de estas piezas, que entran con su hito.

La pantalla de destinos va en la aplicación de PC (`static/pc.*`, de plataforma-entrega) o en una página propia que solo abre
desde la propia computadora; lo deciden diseno-ux y plataforma-entrega. Los módulos nuevos (`servicios/avisos.py`,
`eventos.py`, `destinos.py`, `entregas.py`, `canales.py`, `despachador.py` e `importacion.py`, con `bd/avisos.py`,
`bd/cola.py`, `bd/integracion.py` y `bd/importaciones.py`) entran a la tabla de dueños en el paso 9 de H4, de backend-ia.
`tests/prueba_rutas.py` suma cada ruta nueva a su lista fija en el mismo pull request que la crea.

### 10. Revisión contra las reglas

| Regla | Cómo se cumple |
|---|---|
| 1. Nada simulado como real | `modo` en cada evento y aviso; la base bloquea lo simulado hacia un destino que no lo acepta; Teams y el correo llevan el rótulo |
| 2. La IA propone, decide una persona | Solo se avisa y se emite sobre lo revisado; `fuente = 'datos_final'` en la base; el cuerpo no lleva `datos_ia` |
| 3. No inventar datos | El evento lleva lo que hay: sin maestro, `codigo_externo` es `null`; sin hora de la observación, `null` |
| 4. Sin señal primero | Nada de esto toca la captura: el celular no espera ningún envío y los eventos se escriben en el servidor |
| 5. Peligro inmediato | Ningún evento ni aviso por peligro antes de la revisión; la pantalla sigue diciendo que no reemplaza la radio; la bandeja ordena primero lo urgente pendiente |
| 6. Secretos | En `.env`, por nombre; la base no los guarda (`CHECK`); el registro no guarda cuerpos ni URLs |
| 7. Datos de ejemplo ficticios | Destinos `*.ejemplo.test`, códigos inventados |
| 8. Pocas dependencias | `urllib`, `hmac`, `hashlib`, `base64`, `socket`, `ipaddress`, `smtplib`, `zipfile`, `xml.etree` y `threading`; sin VAPID, PDF ni Excel |
| 10 a 12 | Textos en español rioplatense; colores de `:root`; `sw.js` y `obsex-vN` con las páginas nuevas |

## Consecuencias

- **A favor:** nada sale de la aplicación sin que una persona haya revisado; las decisiones 1, 2, 5 y 10 quedan en `CHECK` y
  triggers que `comprobar.py` prueba; un solo motor y una forma de cola para la IA, los webhooks y los avisos; el CMMS recibe
  lo mínimo y pide el resto con su clave.
- **En contra:** la 0010 y la 0013 cambian de autor (backend-ia lo aceptó en su revisión); un destino lento demora a los otros
  en el hilo de salida (lo acota pasar sus entregas a la vuelta siguiente, sección 5); "al menos una vez" pide que el receptor
  deduplique.
- **Sin push al celular** (decisión 4): los avisos se ven en la bandeja, en Teams o en el correo, no en una notificación del
  teléfono.
- **Queda pendiente:** el aviso previo a la revisión (ADR futuro); el XLSX, después del CSV.

## Qué necesita de otros

- **seguridad-datos (ADR 0028):** firma y rotación; protección contra SSRF y la lista de CIDR; los nombres de las variables de
  `.env`; la matriz con las cuatro acciones y quién aprueba `incluye_texto`; los eventos de auditoría; la retención de `eventos` y
  `entrega_intentos`; los límites de archivos; la 0014.
- **backend-ia** (aceptó el SQL de la 0010 y la 0013 en su revisión del 10/12/2026): los servicios de la sección 9 y
  `bd/cola.py`; la 0008 con las mismas columnas de cola (`estado`, `intentos`, `proximo_intento`, `tomada_hasta` y
  `tomada_por`) cuando empiece H9; emitir los eventos desde `servicios/revision.py` y `acciones.py`, con la revisión en
  `transaccion()`.
- **frontend-campo:** el contador y la lista de avisos en la bandeja; la vista previa de la importación; las planchas con su
  aviso; `sw.js`.
- **diseno-ux:** la franja de aviso de las planchas, el contador de avisos y la pantalla de destinos.
- **plataforma-entrega:** `.env.example` con los nombres de las variables nuevas (sin valores), cuando el ADR 0028 los fije; la
  pantalla de destinos, si va en la aplicación de PC; el candado de una sola instancia en la carpeta de datos
  (`docs/propuestas/plataforma/despachador.md`, sección 1).
- **producto-docs:** el texto T5 ("qué se envía a quién") al día antes de encender cualquier destino; glosario (aviso, escalón,
  destino, entrega); `docs/GUIA.md` y `docs/ESTADO.md` cuando se implemente.
- **calidad-pruebas:** las pruebas de "Cómo se verifica", con receptores falsos de webhook, Teams y SMTP en Python.

## Qué la haría cambiar

- Que el dueño decida avisar antes de la revisión: un ADR nuevo, con el rótulo "propuesta del modelo, sin revisar".
- Que la prioridad alta tenga que escalar, o que haga falta un cuarto disparo.
- Muchos destinos lentos a la vez: más trabajadores en el hilo de salida, como en el de IA.
- Una forma de notificar al celular sin dependencias nuevas.

## Dónde se ve en el código

Todavía en ningún lado: es diseño. Con H12, H14 y H21: `app/servicios/avisos.py`, `eventos.py`, `destinos.py`, `entregas.py`,
`canales.py`, `despachador.py` e `importacion.py`; `app/bd/avisos.py`, `cola.py`, `integracion.py` e `importaciones.py`;
`app/bd/migraciones/m0010_avisos.py`, `m0013_integracion_salida.py` y `m0026_importacion_equipos.py`; `app/rutas/avisos.py` e
`integracion.py`; `static/planchas.*`.

## Cómo se verifica

- **Hoy:** `python docs/contratos/comprobar.py` sube la 0010, la 0013 y la 0026 en el orden del ADR 0013, prueba sus `CHECK` y
  triggers con filas ficticias y las baja dejando el esquema igual:
  - una regla sobre `datos_ia`, sobre lo pendiente o que escala la prioridad alta se rechaza;
  - dos pasadas no crean dos veces el mismo escalón; el escalón 2 no va a la analista; el jefe de sitio no queda "solo en la
    aplicación"; un aviso se marca visto una vez, no cambia su salida y no se borra; cada sitio tiene su
    desfase fijo;
  - el SQL de avisos no toca `acciones` ni `observaciones`;
  - un evento pendiente o de `peligro_inmediato` se rechaza, y el cuerpo guardado no lleva texto ni relato;
  - un webhook sin `https`, un secreto guardado en la base, Teams con el texto de la ficha, `incluye_texto` aprobado por la misma
    persona y un destino encendido sin el aviso T5 se rechazan;
  - lo simulado hacia un destino que no lo acepta (o que no existe) solo entra bloqueado, y no se libera; una entrega sin
    destino, evento o aviso existente se rechaza y no cambia de destino; se bloquea aunque ya haya tenido intentos; la toma
    lleva `tomada_por` y la instancia que la perdió no anota; una entrega no queda `entregada` sin un 2xx ni queda tomada; el
    registro de intentos pide el hash y solo agrega; no se borra lo que está en vuelo, y lo cerrado sí (la retención);
  - un código de otro sitio no se da de alta, una fila no da de baja, y una importación se aplica una sola vez.
  Los contratos `webhook_evento`, `destino`, `regla_aviso` y `entrega` tienen ejemplos válidos e inválidos (un evento de algo
  pendiente, `peligro_inmediato` como evento, un cuerpo con relato y otro con texto sin `incluye_texto`, una regla sobre
  `datos_ia`, un secreto en claro, una entrega con el cuerpo guardado).
- **Cuando se haga** (lo arma calidad-pruebas):
  - `tests/prueba_integracion.py` (la de H21, ampliada) contra un receptor falso: aprobar una ficha produce un pedido con
    firma válida; con el receptor en 500, el segundo intento lleva el mismo `webhook-id` y no hay duplicados después; un
    corte entre la aprobación y el envío no pierde el evento; lo simulado hacia un destino de producción queda bloqueado; una
    ficha pendiente no genera nada; un 410 apaga el destino; un destino en `127.0.0.1` queda `bloqueada_red` sin la lista de
    CIDR y sale con ella; el registro no contiene el cuerpo; Teams recibe menos de 28 KB y sin relato; con `incluye_texto`,
    el cuerpo trae el resumen y el registro solo su hash; un confidencial sale con la fecha sola y sin texto; dos instancias
    sobre la misma base no anotan dos veces el mismo intento.
  - `tests/prueba_avisos.py` con el reloj simulado: una CAPA crítica vencida crea exactamente un aviso por escalón a +0, +4 y
    +24 h aunque el motor corra dos veces; crear la acción corta la ficha crítica sin acción; un pendiente urgente no crea
    ningún aviso; con 11 avisos en un turno, el undécimo queda `tope`; una ficha del mismo grupo no suma un aviso; el resumen
    sale al terminar el turno en la hora local del sitio; el estado de la acción no cambia; sin SMTP no falla y contra un
    SMTP falso llega un correo sin relato.
  - `tests/prueba_importacion.py`: un CSV de ejemplo con 3 equipos nuevos, 1 existente y 1 de otro sitio crea 3, actualiza 1,
    marca el otro como conflicto y no borra los demás; una fila con código inválido se informa con su línea; aplicar dos veces da
    409; un XLSX con `<!DOCTYPE` o una bomba de zip se rechaza.
  - `tests/prueba_navegador.py`: con la dirección base en `localhost`, la plancha muestra el aviso y el botón Imprimir espera la
    casilla.
