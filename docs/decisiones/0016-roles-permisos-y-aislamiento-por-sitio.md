# 0016. Roles, permisos y aislamiento por sitio

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el dueño del producto (variante del Supervisor y alcance del Administrador); seguridad-datos implementa en H6
- **Origen:** `docs/propuestas/plataforma-y-seguridad.md` (S4, S5, punto 2.5), `docs/propuestas/enterprise/roadmap.md` (H6),
  `docs/investigacion/normativa.md` (Res. 905/2015 inc. 16, norma de contratistas 4.1.2 y 4.8.3), reglas 2, 4, 5 y 6 de `CLAUDE.md`
- **Contrato:** `docs/contratos/seguridad/matriz_permisos.schema.json` y `matriz_permisos.json` (la matriz de este ADR en datos)

## Contexto

Hoy hay dos "roles" que separan pantallas, no personas (S4): `operador` y `revisor` (`app/acceso.py`, `usuarios()`), una sola
contraseña para todos y, sin contraseña definida, un PIN compartido (`app/main.py`, `exigir_pin`). Todo lo del revisor pasa por
la misma puerta (`exigir_pin`), lo de la aplicación de PC por `_solo_local`, y la captura no pide nada (regla 4). No hay sitios:
cualquier revisor ve todos los registros de la instalación.

Una operadora necesita, como mínimo: personas identificadas (la aprobación tiene que dejar persona, fecha y hora, normativa §3),
separación entre quien configura y quien aprueba, y que la gente de un yacimiento no lea lo de otro. Al mismo tiempo, nada de
eso puede trabar la captura sin señal (regla 4) ni esconder el aviso de peligro inmediato (regla 5).

Decisiones ya confirmadas por el dueño (mensaje de coordinación de la Ola 1, 10/12/2026): cuatro roles (Operario, Supervisor de
turno, Analista HSE, Administrador) y **el Administrador no aprueba fichas**. Abierto: si el Supervisor de turno aprueba.

## Opciones

**Variante del Supervisor de turno** (la única parte abierta de la matriz):

| | A. El Supervisor no aprueba | B. El Supervisor aprueba lo de prioridad baja y media de su sitio |
|---|---|---|
| Qué hace | Ve la bandeja de su sitio, el audio y la foto, reintenta, marca resuelta la acción correctiva (cierre de CAPA en campo). Aprueba, corrige y descarta solo el Analista HSE. | Lo mismo, y además aprueba, corrige o descarta fichas de prioridad **baja o media** que **no** sean urgentes ni casi accidente. Lo alto, lo urgente y los casi accidentes quedan para el Analista HSE. |
| A favor | Una sola persona responsable de la aprobación (coincide con "el Responsable del Servicio" de la Res. 905/2015). Más simple de explicar y de probar. | Descarga al Analista HSE; la bandeja no se acumula en un sitio con un solo analista. |
| En contra | Si el analista no da abasto, la bandeja crece. | La prioridad de corte es la que **propone la IA**: un relato podría "bajarse" para caer en la cuenta del Supervisor. Se mitiga usando la mayor entre la prioridad de la IA y el piso de urgencia (H9), y registrando en la auditoría quién aprobó con qué rol. Una regla más para probar. |
| Costo | Ninguno extra. | Una condición en `app/permisos.py` y casos de prueba de borde (ADR 0017, casos negativos). |

**Alcance del Administrador sobre la evidencia:** (a) no ve relato, audio ni foto (separación de funciones; ve metadatos,
conteos y la auditoría) o (b) ve todo como el Analista HSE pero sin aprobar.

## Recomendación

1. **Cuatro roles más dos contextos.** Roles de persona: `operario`, `supervisor_turno`, `analista_hse`, `administrador`
   (los nombres de H6; `operador` pasa a `operario` y `revisor` a `analista_hse` en la migración). Contextos que no son roles:
   `anonimo` (sin sesión ni credencial: la captura y lo público) y `solo_local` (la propia computadora, para la aplicación de PC).
   La credencial de dispositivo (H6) no es un rol: identifica el celular y se suma a la firma del registro; los permisos los da
   la persona si hay sesión, y si no, el contexto `anonimo`.
2. **Variante A para el piloto**, con B escrita y lista para activar por configuración (`SUPERVISOR_APRUEBA=no|baja_media`) si
   el cliente lo pide. Las dos respetan la regla 2: decide siempre una persona identificada.
3. **Administrador sin evidencia (opción a).** Configura usuarios, sitios, equipos y dispositivos, ve la auditoría y su
   verificación, pero no lee relatos, audios ni fotos, no exporta el CSV con nombres y no aprueba. Si el cliente necesita
   que alguien haga las dos cosas, se le dan dos roles a esa persona y la auditoría registra con cuál actuó.
4. **Aislamiento por sitio.** Cada usuario tiene una lista de sitios (o `todos`, solo para `analista_hse` y `administrador`);
   cada equipo pertenece a un sitio; un registro toma el sitio del equipo del QR, si no del dispositivo, si no del usuario,
   y si no queda "sin sitio" (visible solo para quien tiene alcance `todos`). El filtro se aplica en la consulta, no en la
   pantalla: una ruta con `{rid}` de otro sitio responde **404** (no 403), para no confirmar que existe.
5. **Regla 4 intacta.** `POST /api/registros` y `POST /api/registros/{rid}/respuesta` responden igual con o sin sesión. Con
   sesión, el registro queda firmado con la persona (como hoy); con credencial de dispositivo, con el dispositivo; sin nada, el
   nombre que mande el celular queda como "declarado". Con `CREDENCIAL_DISPOSITIVO=obligatoria` y sin credencial, el registro
   **entra igual** (202, en cuarentena, H6): nunca se rechaza un registro por falta de sesión o de credencial.
6. **Regla 5 intacta.** Ninguna política esconde el aviso de radio o teléfono ni la marca de urgente: todo rol que ve un
   registro ve su urgencia. El Supervisor de turno ve lo urgente de su sitio en las dos variantes.
7. **Una sola puerta.** Cada ruta declara una acción; `app/permisos.py` (H6) decide con la matriz. Una ruta sin fila en la
   matriz no arranca (la prueba de H6 recorre `app.routes`).

## La matriz

Alcances: `no` · `por_id` (quien conoce el identificador del registro: el celular que lo envió) · `propio` (lo que registró esa
persona o su dispositivo) · `sitio` (sus sitios) · `todos`. Columna **Anónimo** = sin sesión. Variante A; donde B cambia, se dice.

| Acción | Anónimo | Operario | Supervisor de turno | Analista HSE | Administrador |
|---|---|---|---|---|---|
| `estado.ver` (versión, modo, contadores sin datos personales) | todos | todos | todos | todos | todos |
| `registro.crear` (regla 4) | todos | todos | todos | todos | todos |
| `registro.ver_estado` (su ficha resumida, sin nombres) | por_id | por_id | por_id | por_id | por_id |
| `registro.responder` (la repregunta) | por_id | por_id | por_id | por_id | por_id |
| `equipo.listar` (lista para el QR sin señal; sin personas) | todos | todos | todos | todos | todos |
| `equipo.informe` (lo del QR; sin nombres) | todos | todos | todos | todos | todos |
| `equipo.editar` | no | no | no | sitio | todos |
| `bandeja.ver` | no | propio | sitio | sitio | no |
| `observacion.ver` (detalle con relato) | no | propio | sitio | sitio | no |
| `observacion.aprobar` (aprobar o corregir) | no | no | no (B: sitio, solo baja/media no urgente) | sitio | **no** |
| `observacion.descartar` | no | no | no (B: igual que aprobar) | sitio | **no** |
| `observacion.resolver` (cierre de CAPA) | no | no | sitio | sitio | no |
| `observacion.reabrir` (con motivo) | no | no | no | sitio | no |
| `registro.reintentar` (volver a ordenar con la IA) | no | no | sitio | sitio | no |
| `evidencia.ver` (audio y foto) | no | propio | sitio | sitio | no |
| `exportar.csv` (con nombres) | no | no | no | sitio | no |
| `acceso.estado` | todos | todos | todos | todos | todos |
| `acceso.entrar` / `acceso.salir` | todos | todos | todos | todos | todos |
| `acceso.pin` (modo heredado: responde 409 si hay usuarios) | todos | todos | todos | todos | todos |
| `acceso.definir` (primera contraseña; en H6, el primer Administrador) | solo_local | no | no | no | todos |
| `usuarios.gestionar` (alta, rol, sitios, baja) | no | no | no | no | todos |
| `dispositivos.gestionar` (códigos de alta, revocar) | no | no | sitio | sitio | todos |
| `auditoria.ver` | no | no | no | sitio | todos |
| `auditoria.verificar` | no | no | no | todos | todos |
| `pc.estado` / `pc.apagar` / `pc.claves` / `pc.portada` | solo_local | no | no | solo_local | solo_local |
| `api.documentacion` (`/docs`, `/openapi.json`) | no | no | no | no | todos |
| `estaticos.ver` (páginas y scripts) | todos | todos | todos | todos | todos |

No existe ninguna acción para editar o borrar la auditoría, ni para aprobar en nombre de otro: el esquema de la matriz no las
admite (ADR 0017). "Operario: propio" en la bandeja es una vista de "mis registros" (estado y respuesta), sin acciones.

## Rutas que existen hoy y su acción

Las 27 rutas de `app/main.py` en `equipo-y-propuestas` (commit `18147db`), la que suma H3 (`seguridad-datos/h3`), las cuatro que
agrega FastAPI por defecto y el montaje de estáticos. `matriz_permisos.json` tiene la misma lista; `docs/contratos/seguridad/comprobar.py`
la compara con `app.routes` y falla si sobra o falta una.

| Método | Ruta | Acción | Hoy la protege |
|---|---|---|---|
| GET | `/api/estado` | `estado.ver` | nada |
| POST | `/api/registros` | `registro.crear` | nada (regla 4) |
| GET | `/api/registros/{rid}` | `registro.ver_estado` | nada (el `rid` es aleatorio) |
| POST | `/api/registros/{rid}/respuesta` | `registro.responder` | nada |
| GET | `/api/acceso/estado` | `acceso.estado` | nada |
| POST | `/api/acceso/definir` | `acceso.definir` | `_solo_local` |
| POST | `/api/acceso/entrar` | `acceso.entrar` | bloqueo por intentos |
| POST | `/api/acceso/salir` | `acceso.salir` | nada |
| POST | `/api/acceso/pin` (H3) | `acceso.pin` | bloqueo por intentos |
| GET | `/api/equipos` | `equipo.listar` | nada |
| POST | `/api/equipos` | `equipo.editar` | `exigir_pin` |
| GET | `/api/equipos/{codigo}/informe` | `equipo.informe` | nada (sin nombres) |
| GET | `/api/bandeja` | `bandeja.ver` | `exigir_pin` |
| GET | `/api/observaciones/{rid}/{idx}` | `observacion.ver` | `exigir_pin` |
| PUT | `/api/observaciones/{rid}/{idx}` | `observacion.aprobar`, `.descartar`, `.resolver` o `.reabrir` según `accion` | `exigir_pin` |
| POST | `/api/registros/{rid}/reintentar` | `registro.reintentar` | `exigir_pin` |
| GET | `/api/registros/{rid}/audio` | `evidencia.ver` | `exigir_pin` |
| GET | `/api/registros/{rid}/foto` | `evidencia.ver` | `exigir_pin` |
| GET | `/api/export.csv` | `exportar.csv` | `exigir_pin` |
| GET | `/api/pc/estado` | `pc.estado` | `_solo_local` |
| POST | `/api/pc/abrir-claves` | `pc.claves` | `_solo_local` |
| POST | `/api/pc/apagar` | `pc.apagar` | `_solo_local` |
| POST | `/api/pc/recargar-claves` | `pc.claves` | `_solo_local` |
| POST | `/api/pc/portada` | `pc.portada` | `_solo_local` + `exigir_pin` |
| DELETE | `/api/pc/portada` | `pc.portada` | `_solo_local` + `exigir_pin` |
| GET | `/portada.jpg` | `estaticos.ver` | nada |
| GET | `/revisor` | `estaticos.ver` | nada (redirige) |
| GET | `/e/{codigo}` | `estaticos.ver` | nada (página del QR) |
| GET | `/docs`, `/docs/oauth2-redirect`, `/redoc`, `/openapi.json` (FastAPI) | `api.documentacion` | **nada** (se cierran en H21) |
| GET | `/` (montaje de `static/`) | `estaticos.ver` | nada |

El `PUT /api/observaciones/{rid}/{idx}` es la única ruta con más de una acción: la decide el campo `accion` del cuerpo, y la
matriz la declara con la lista completa (`acciones`). Rutas nuevas previstas en ADR 0017 y 0018: `GET /api/auditoria`,
`GET /api/auditoria/verificar`, `GET /api/evidencias/{rid}/{tipo}` (URL firmada), `usuarios` y `dispositivos` (H6).

## Consecuencias

- Se gana: aprobación con persona identificada (regla 2 y Res. 905/2015), separación entre configurar y aprobar, aislamiento
  entre sitios y una sola puerta auditable.
- Se pierde: la contraseña compartida y el PIN dejan de alcanzar para un piloto; la instalación necesita un Administrador antes
  de abrir el túnel. El PIN queda como modo heredado para demostraciones sin usuarios.
- El 404 en lugar de 403 para lo de otro sitio complica el diagnóstico de soporte; la auditoría registra el rechazo.
- Queda pendiente: el ingreso corporativo (ADR 0006) reemplaza la contraseña pero no la matriz.

## Qué la haría cambiar

- Un cliente que exija que el Supervisor apruebe (variante B) o que el Administrador vea la evidencia (opción b).
- Que la operadora organice por área o por contrato en vez de por sitio: el aislamiento pasaría a una lista de "ámbitos".

## Dónde se ve en el código

Hoy: `app/main.py` (`exigir_pin`, `_solo_local`, `_sesion`), `app/acceso.py` (`usuarios`, roles). En H6: `app/permisos.py`
(la matriz declarativa, cargada de `docs/contratos/seguridad/matriz_permisos.json` o de una copia en `app/`), tablas `usuarios`,
`usuarios_sitios`, `sitios` y columna `registros.sitio` (pedido a arquitectura, ADR 0013).

## Cómo se verifica

- `python docs/contratos/seguridad/comprobar.py`: la matriz valida contra su esquema con `app/validar.py` y cubre todas las rutas.
- En H6, `tests/prueba_rbac.py` recorre `app.routes` y, por cada rol, pide cada ruta: espera lo que dice la matriz y 200 sin
  sesión en la captura. Los casos negativos están en `docs/contratos/seguridad/casos-negativos.md`.
