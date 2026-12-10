# 0006. Ingreso con la cuenta corporativa (OIDC): ¿excepción a la regla 8?

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo, porque cambia una regla de `CLAUDE.md` (ADR 0001). Prepara la decisión Juani (supervisa
  seguridad-datos y arquitectura, según la propuesta de ADR 0004)
- **Origen:** decisión 8 de `docs/propuestas/README.md`, sección 3; detalle en `docs/propuestas/plataforma-y-seguridad.md`, sección 2.1
- **Cuándo hace falta:** en la Etapa 2 (punto 2.1 del plan). No bloquea nada de las Etapas 0 y 1

## Contexto

- **Hoy:** la lista de usuarios sale de `USUARIOS` en `.env` (`app/acceso.py:31-44`, con usuarios de ejemplo en
  `app/acceso.py:25`) y hay una sola contraseña para todos, guardada con PBKDF2 de la biblioteca estándar
  (`app/acceso.py:14-17`, `56`, `68`). Las sesiones viven en memoria (`app/acceso.py:27`).
- Una operadora grande espera entrar con su cuenta corporativa (Microsoft Entra ID primero, Google Workspace después). Los dos
  hablan OpenID Connect con el flujo de código de autorización y PKCE (`plataforma-y-seguridad.md`, sección 2.1, con fuentes
  de Microsoft).
- El intercambio de código por tokens es un `POST` que se hace con `urllib`, como ya se hace con Claude y ElevenLabs
  (`app/ia.py:92-104`). Lo que la biblioteca estándar de Python no trae es la verificación de firmas RS256 del `id_token`.
- La regla 8 (ADR 0001) permite en ejecución solo `fastapi`, `uvicorn` y `python-multipart` (`requirements.txt`). Sumar otra
  pide un acuerdo del equipo y un ADR con costo y alternativa: es este.
- **Restricción que no se toca:** el ingreso corporativo sirve para dar de alta al revisor y al dispositivo. Capturar y enviar
  siguen sin exigir sesión viva (regla 4, ADR 0003; credencial de dispositivo en S7).
- **Relación con ADR 0005:** el proveedor exige registrar de antemano la dirección de vuelta del ingreso. Con el túnel rápido
  la dirección cambia en cada arranque (`obsex_pc.py:141`), así que el ingreso corporativo necesita un dominio fijo (opción A
  mejorada, B o C de ese ADR).

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias nuevas |
|---|---|---|---|---|
| **a. `PyJWT[crypto]` o `authlib`** (recomendación de seguridad-datos) | Biblioteca mantenida que valida el `id_token` contra las claves públicas del proveedor. | Rompe la regla 8 con su ADR. Suma `cryptography`, que tiene partes compiladas: más peso en el paquete de Windows (no medido) y actualizaciones de seguridad que seguir. | Bajo en lo criptográfico; medio en mantenimiento (una dependencia más que actualizar en cada versión). | `PyJWT` + `cryptography` (o `authlib` + `cryptography`). |
| **b. Sin validar la firma, perfil por `userinfo`** | Se intercambia el código por el canal servidor a servidor con TLS y se pide el perfil a `userinfo` con el token de acceso. | Cero dependencias; un pedido más por ingreso. | Menos estándar; seguro solo si el token se obtuvo por ese canal directo (`plataforma-y-seguridad.md`, sección 2.1). Hay que revisar que cada proveedor exponga en `userinfo` lo que se necesita (correo verificado, inquilino). | Ninguna. |
| **b'. Sin validar la firma, `id_token` recibido directo del proveedor** | Variante de (b): se usan las afirmaciones del `id_token` que llega en la respuesta del intercambio, validando emisor, audiencia, vencimiento y `nonce`, sin verificar la firma. | Cero dependencias; sin pedido extra. | Según OpenID Connect Core 1.0 (sección 3.1.3.7), cuando el `id_token` llega por comunicación directa con el proveedor, la validación TLS del servidor puede reemplazar la verificación de firma. **Citado de memoria por arquitectura: verificar en la especificación antes de decidir.** Mismo límite que (b): nunca aceptar un `id_token` que llegue por el navegador. | Ninguna. |
| **c. Verificar RS256 con código propio** | La verificación RSA PKCS#1 v1.5 se puede escribir con `pow()` y `hashlib` de la biblioteca estándar, armando la codificación esperada y comparándola entera. | Unas decenas de líneas, más pruebas con vectores conocidos. | Criptografía hecha en casa: un error de comparación permite firmas falsas. Exige revisión externa. | Ninguna. |
| **d. Delegar el ingreso a un componente delante del servidor** | Un proxy de autenticación del proveedor o de terceros que entrega a ObseX una cabecera con la identidad. | Un componente más para instalar y operar (no es dependencia de Python). | Configuración distinta por cliente; ObseX tiene que confiar en una cabecera, y solo es seguro si nadie más puede llegar al servidor. | Ninguna en `requirements.txt`; sí en el despliegue. |

## Recomendación

Arquitectura y seguridad-datos no recomiendan lo mismo; las dos posiciones quedan acá para que decida el equipo.

- **Seguridad-datos:** (a), como excepción escrita a la regla 8. Es lo estándar, lo audita otra gente y sirve también si más
  adelante hay que validar tokens que no llegan por el canal directo.
- **Arquitectura:** **no decidir la dependencia hasta empezar el punto 2.1**, y entonces empezar por (b') con `state`, `nonce` y
  PKCE, sin dependencias nuevas, siempre que la especificación confirme lo citado arriba y una revisión de seguridad-datos lo
  acepte para el caso concreto (un solo servidor que habla directo con el proveedor). Pasar a (a) si aparece un caso que lo
  exige: tokens recibidos por otro canal, un cliente que lo pida en su cuestionario de seguridad o un segundo uso de criptografía.
  (c) se descarta: el ahorro no paga el riesgo. (d) queda como alternativa para la opción B de ADR 0005 si el cliente ya lo tiene.

Lo que sí conviene decidir ahora es el criterio: **si se suma una dependencia para esto, se suma una sola** (no `authlib` y
`PyJWT`), con versión fija, en `requirements.txt` y con una nota en el CHANGELOG.

## Consecuencias

- **Con (a):** primera excepción a la regla 8; el paquete de Windows crece; aparece la tarea de seguir los avisos de seguridad
  de `cryptography`. El código de ingreso es más corto y estándar.
- **Con (b) o (b'):** la regla 8 queda intacta; el código propio de ingreso es más largo y hay que explicarlo en el paquete de
  seguridad para compradores (punto 2.6 del plan). Si un cliente lo objeta, se pasa a (a) con un ADR que reemplace a este.
- **En todas:** el ingreso corporativo necesita dominio fijo (ADR 0005), sesiones en la base (punto 1.5 del plan) y una
  matriz de roles (punto 2.2). Ninguna cambia la captura sin sesión.

## Qué la haría cambiar

- Que el cuestionario de seguridad de un cliente exija validar firmas: (a).
- Que la especificación o el proveedor no admitan (b') en el flujo que usamos: (a) o (b).
- Que se sume otra necesidad criptográfica (cifrado de datos en disco, firma de exportes para auditoría): una sola dependencia
  criptográfica para todo, con su ADR.
- Que la Etapa 2 se postergue o el primer cliente sea un contratista sin cuenta corporativa (decisión 3): esta decisión espera.

## Dónde se ve en el código

- `app/acceso.py:25-44` (usuarios desde `.env`), `app/acceso.py:14-17`, `56`, `68` (criptografía de la biblioteca estándar),
  `app/acceso.py:27` (sesiones en memoria), `app/acceso.py:87-94` (ingreso).
- `app/ia.py:92-104`: ejemplo de pedido externo con `urllib`, el mismo camino que usaría el intercambio de código.
- `requirements.txt`: las tres dependencias de hoy.

## Cómo se verifica

- Pruebas contra un proveedor OIDC simulado en la misma máquina (como hoy con Claude y ElevenLabs), sin cuentas reales:
  ingreso correcto, `state` o `nonce` equivocados, emisor o audiencia equivocados, token vencido.
- Una prueba que falle si `requirements.txt` tiene dependencias que no figuran en un ADR aceptado (propuesta en ADR 0001).
