# Contratos de seguridad

Dueño: seguridad-datos. Acompañan a los ADR 0016, 0017 y 0018 (aceptados el 10/12/2026) y a los 0023, 0026 y 0028 (Propuesta): lo
que suman (las acciones de la IA, de campo y de integraciones, sus eventos, el contrato del QR, la política de salida y los
grupos 6 a 8 de casos negativos) está en Propuesta hasta que el dueño lo acepte.
El resto de `docs/contratos/` es de arquitectura.

| Archivo | Qué fija |
|---|---|
| `matriz_permisos.schema.json` | Forma de la matriz de permisos. Las reglas fijas van como `enum`: `registro.crear` es `todos` para cualquier rol (regla 4), el Administrador y el Operario no aprueban ni descartan, el anónimo no ve nada protegido, y no existe ninguna acción para editar o borrar la auditoría. |
| `matriz_permisos.json` | La matriz del ADR 0016, variante A, con las 33 rutas que hoy tiene `app.routes` más las previstas (ADR 0017, 0018 y 0023, H6), y las siete acciones de la IA proactiva con los nombres de los ADR 0020 a 0022 (copiloto.preguntar, grupo.ver, grupo.vincular, grupo.desvincular, patron.ver, patron.revisar y capa.sugerir) y las diez de campo del ADR 0026 (equipo_estado.poner, equipo_estado.levantar, equipo_estado.historial, ronda.registrar, ronda.ver, ronda.marcar_visto, identidad.revelar, plano.cargar, plano.ver y plano.ubicar), con las rutas del ADR 0025. |
| `evento_auditoria.schema.json` | Forma de un evento de la auditoría (ADR 0017). `datos` admite solo una lista cerrada de campos: no entran el relato, la transcripción, contraseñas ni claves. |
| `qr_estado_equipo.schema.json` | Lo único que el informe público del QR publica de un estado crítico (ADR 0026): tipo, texto y fecha, la leyenda fija y el aviso de que sin estados no está liberado. Sin quién lo puso. |
| `politica_salida.schema.json` y `politica_salida.json` | Política de salida del ADR 0028: solo `https` y puerto 443, sin redirecciones ni proxy, TLS verificado, IP validada en cada envío y conexión a la IP validada, redes bloqueadas, excepción de red privada, lista de pruebas, firma, claves de integración, límites y la lista cerrada de campos que pueden salir. De entrada, todos los canales apagados. |
| `salida_mensaje.schema.json` | Sobre para revisar un mensaje que sale (webhook, Teams o correo): `comprobar.py` revisa cada clave del cuerpo contra la lista de campos permitidos de la política. |
| `verificar_auditoria.py` | Verificador de referencia de la cadena de hashes, paso a paso como en el ADR 0017. Lo puede correr un tercero sobre una exportación en JSON Lines. |
| `comprobar.py` | Corre todo lo de abajo. |
| `ejemplos/` | `*.valido.json` y `*.invalido.json` para cada esquema; `*.semantica-invalido.json`, que validan el esquema pero rompen una regla que solo ve `comprobar.py` (la IA y lo de campo no leen más que el rol, la ruta del copiloto no escribe, el estado de equipo lo pone una persona con sesión, revelar pide dos personas y nunca el Administrador, la ronda no es confidencial); `qr-*.json` para el QR; `cadena-valida.jsonl` y dos cadenas alteradas (una fila editada, una borrada). |
| `casos-negativos.md` | Casos de prueba negativos para la Ola 3, con la prueba que verifica cada grupo; el grupo 6 es el del copiloto (ADR 0023), el 7 el de campo (ADR 0026) y el 8 el de la salida (ADR 0028). |

Los esquemas usan solo las palabras que entiende `app/validar.py` (`type`, `enum`, `required`, `properties`,
`additionalProperties: false`, `items`, `maxItems`, `maxLength`): no hace falta ninguna dependencia. Lo que esas palabras no
pueden expresar (64 caracteres hexadecimales exactos en un hash, rutas que existen de verdad) lo revisan `verificar_auditoria.py`
y `comprobar.py`.

## Cómo se comprueba

```bash
python docs/contratos/seguridad/comprobar.py
python docs/contratos/seguridad/verificar_auditoria.py docs/contratos/seguridad/ejemplos/cadena-valida.jsonl \
    --ancla 5:94e71cfab7db63cb58e15798d2575a5f7c29dbd0e42decfde7f71e0a911faf21
```

`comprobar.py` importa `app.main` en modo de prueba, con la carpeta de datos en un directorio temporal y las variables de claves
vacías: no llama a ningún servicio ni usa claves.

Cuando cambie una ruta en `app/main.py`, se actualiza `matriz_permisos.json` en el mismo pull request; `comprobar.py` falla si
falta una fila. Una ruta `prevista` que ya existe en el código se pasa a `existe`.

Los datos de los ejemplos son ficticios (regla 7): identificadores inventados, sin personas, empresas ni yacimientos reales.
