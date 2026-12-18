# Guía del integrador: eventos de ObseX hacia un CMMS o ERP

Fecha: 10/12/2026. Dueño: producto-docs. Hito: H23 (paquete para el integrador). **Propuesta sin aprobar.**

> **Todavía no se puede integrar nada:** ObseX no envía eventos ni tiene API de integración (H21 no está en el código). Esta guía
> dice cómo va a funcionar, para que quien integra pueda opinar y preparar su receptor. Lo marcado **por fijar** lo define el
> contrato de arquitectura y puede cambiar. Todos los valores de ejemplo son ficticios.

## 1. Qué eventos hay

| Evento | Cuándo sale |
|---|---|
| `observacion.aprobada` | Una persona revisó y aprobó una ficha. |
| `accion.creada` | Una persona creó una acción (CAPA) sobre una observación aprobada. |
| `accion.verificada` | Una persona verificó que la acción se cumplió. |

La urgencia es **un campo** del evento, no un evento aparte. Nada sale antes de la revisión.

## 2. Qué no sale

- **Nada pendiente:** ni siquiera lo que el modelo marcó como urgente. Eso se ordena primero en la bandeja de ObseX.
- **El relato,** la transcripción, las citas textuales del relato, el audio y la foto.
- **Nombres de personas:** quién reportó, quién revisó, quién es responsable.
- **Nada simulado** hacia un destino de producción (regla 1 del proyecto).

ObseX no reemplaza el aviso por radio o teléfono ante un peligro inmediato: un webhook tampoco.

## 3. El pedido

Un `POST` por https con cuerpo JSON y tres cabeceras, según [Standard Webhooks](https://www.standardwebhooks.com/):

| Cabecera | Qué es |
|---|---|
| `webhook-id` | Identificador del evento. **No cambia entre reintentos.** |
| `webhook-timestamp` | Momento del envío, en segundos Unix. |
| `webhook-signature` | Una o más firmas `v1,<base64>`, separadas por un espacio. |

El cuerpo de ejemplo es **ilustrativo**: los nombres y la forma de los campos están **por fijar**.

## 4. Verificar la firma

La firma es el HMAC-SHA256, en base64, de `webhook-id`, un punto, `webhook-timestamp`, un punto y **el cuerpo tal cual llegó**
(los bytes, antes de interpretar el JSON). La clave es el secreto del destino sin el prefijo `whsec_`, decodificado de base64.

1. Leé el cuerpo sin modificarlo.
2. Rechazá el pedido si `webhook-timestamp` difiere de tu reloj en más de la tolerancia.
3. Calculá la firma y comparala, en tiempo constante, con **cada una** de las que vienen. Con una que coincida, vale.
4. Recién ahí interpretá el JSON.

### Ejemplo firmado (ficticio: no uses estos secretos)

Secreto actual: `whsec_c2VjcmV0by1maWN0aWNpby1kZS1lamVtcGxvLW9ic2V4LTAwMDE=`
Secreto nuevo, durante una rotación: `whsec_c2VjcmV0by1maWN0aWNpby1kZS1lamVtcGxvLW9ic2V4LTAwMDI=`

```text
webhook-id: msg_ejemplo_0001
webhook-timestamp: 1796900760
webhook-signature: v1,/RRf5ppqeu+TNAby2V8dAFKeB3V83/hiQ7xkVrCoXuc= v1,GFuUuROY7Bzsa/zx4uoo6ZfsZfPH7+JqNju5DhI4pZM=
```

El cuerpo es una sola línea, sin salto de línea al final:

```json
{"type":"observacion.aprobada","timestamp":"2026-12-10T11:05:00+00:00","data":{"id":"3f2a1c9e-0b7d-4e21-9a55-6c1d2e3f4a5b:0","modo":"real","sitio":"principal","equipo":{"codigo":"P-101"},"urgente_ahora":false,"prioridad":"alta"}}
```

### Verificación en Python (solo biblioteca estándar)

```python
import base64, hashlib, hmac, time

TOLERANCIA_S = 300  # 5 minutos, valor de ejemplo

def verificar(secreto, webhook_id, marca, firmas, cuerpo: bytes, ahora=None):
    ahora = time.time() if ahora is None else ahora
    if abs(ahora - int(marca)) > TOLERANCIA_S:
        return False
    clave = base64.b64decode(secreto.removeprefix("whsec_"))
    firmado = f"{webhook_id}.{marca}.".encode() + cuerpo
    esperada = "v1," + base64.b64encode(hmac.new(clave, firmado, hashlib.sha256).digest()).decode()
    return any(hmac.compare_digest(esperada, f) for f in firmas.split())
```

Para probarlo con el ejemplo, pasá `ahora=1796900760`.

### Rotación del secreto

El Administrador genera un secreto nuevo y, durante un tiempo, cada envío lleva dos firmas. Cargá el nuevo en tu receptor y
avisá que se puede retirar el anterior. El secreto se muestra una sola vez.

## 5. No procesar dos veces

Un mismo evento puede llegar más de una vez (por ejemplo, si respondiste tarde). Guardá los `webhook-id` ya procesados y, si se
repite, respondé con éxito sin hacer nada. Guardalos al menos mientras duren los reintentos (más de tres días).

## 6. Tolerancia de tiempo

Sirve para que no te reenvíen un pedido viejo capturado. Recomendamos **5 minutos** (valor de ejemplo). Cada reintento lleva su
propio `webhook-timestamp` y su firma, así que un reintento de dos días después sigue pasando. Tené el reloj sincronizado.

## 7. Reintentos y entregas fallidas

Respondé con un código 2xx apenas guardaste el evento; procesalo después. Si no, ObseX reintenta con este calendario de espera:
de inmediato, 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 14 h, 20 h y 24 h. Si se agotan, la entrega queda **fallida** en ObseX y
alguien la puede reenviar, con el mismo `webhook-id`. Cuánto se espera tu respuesta está **por fijar**.

El orden de llegada **no está garantizado**: puede llegar `accion.creada` antes que `observacion.aprobada` si la segunda se está
reintentando. Tu receptor no tiene que darlo por hecho.

## 8. De un evento a una orden de trabajo

ObseX avisa; **tu sistema decide** si abre un aviso, una solicitud o una orden. Es la forma recomendada: los tipos y las
prioridades los configura cada empresa.

| Evento | En un CMMS o ERP |
|---|---|
| `observacion.aprobada` | Crear un aviso o una solicitud de trabajo sobre el equipo (en SAP PM, un aviso de mantenimiento). |
| `accion.creada` | Crear la orden de trabajo, o sumar la tarea al aviso de esa observación. |
| `accion.verificada` | Anotar la verificación y cerrar según tu proceso. ObseX no cierra nada en tu sistema. |

| Dato de ObseX | Para qué |
|---|---|
| Identificador de la observación (`{registro}:{número}`) | Guardalo en tu referencia externa y **buscalo antes de crear**: así un reintento no abre dos órdenes. Si no entra en tu campo, guardá la correspondencia aparte. |
| Código del equipo, o su `codigo_externo` | Objeto técnico (SAP) o activo (Maximo). Sale del maestro importado (H14). |
| Hora de la observación | Inicio de la falla. **No uses la hora de captura.** Si no vino, dejalo vacío. |
| Urgencia y prioridad | Traducilas a tus prioridades. `urgente_ahora` revisado es lo crítico. |
| Enlace | Abre la ficha en ObseX, con sesión. |

Los datos de SAP y de Maximo tienen partes sin confirmar en
[la investigación de integración](../investigacion/integracion.md). Crear documentos en SAP desde otro sistema puede tener costo
de licencia para el cliente: consultalo antes.

## 9. En el piloto

El correo y Teams están apagados, no hay Slack ni notificaciones push, y los eventos hacia sistemas del cliente dependen de H21.
