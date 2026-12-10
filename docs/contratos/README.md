# Contratos

JSON Schema de lo que viaja entre el celular, el servidor, el modelo y los sistemas del cliente. Son la fuente de lo que
implementa la Ola 2; todos están en estado **Propuesta**, como los ADR que los explican. `prompts/esquema_respuesta.json` (la
ficha v1) **no cambia** hasta H10: ese hito copia `ficha_v2.schema.json` a `prompts/`.

| Archivo | Qué fija | ADR | Lo usa en la Ola 2 |
|---|---|---|---|
| [ficha_v2.schema.json](ficha_v2.schema.json) | Salida del pipeline de IA: cada campo con `valor`, `fuente` y `estado`; peligro inmediato; 0 a 2 aclaraciones; confianza opcional "no calibrada"; resultado `ia` o `a_mano` | [0014](../decisiones/0014-contrato-del-pipeline-de-ia.md) | backend-ia (prompt, validación, coherencia); frontend-campo (bandeja y aclaraciones) |
| [observacion_v1.schema.json](observacion_v1.schema.json) | Contrato `obsex.observacion.v1`: API de lectura, webhooks y CSV de integración, con las tres horas separadas | [0015](../decisiones/0015-api-versionada.md) | backend-ia (H21); seguridad-datos (qué sale y a quién) |
| [cola.schema.json](cola.schema.json) | Ítem de la cola del celular (IndexedDB v2): ids, huella, adjuntos con `recibidos`, espera | [0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md) | frontend-campo (H5) |
| [cola_transiciones.json](cola_transiciones.json) y [su esquema](cola_transiciones.schema.json) | Máquina de estados de la cola: estados técnicos, transiciones y quién dispara cada una | [0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md) | frontend-campo; producto-docs y diseno-ux completan `en_pantalla` |
| [capa.schema.json](capa.schema.json) | Acción CAPA acotada con evidencias "antes" y "después" y plazo de ejemplo rotulado | [0013](../decisiones/0013-modelo-de-datos-extendido.md) | backend-ia y frontend-campo (H11) |
| [traspaso.schema.json](traspaso.schema.json) | Traspaso de turno: lista determinística, borrador de IA rotulado, confirmación | [0013](../decisiones/0013-modelo-de-datos-extendido.md) | backend-ia y frontend-campo (H13) |
| `seguridad/` | Auditoría, sesiones y claves | — | **Es de seguridad-datos.** Este README no la describe |

Los ejemplos están en `ejemplos/<nombre>/`: `valido_*.json` (al menos dos por contrato; para la máquina de la cola, el archivo
real), `invalido_1.json` (falla el esquema) e `invalido_coherencia.json` (pasa el esquema y lo frena el chequeo de coherencia,
para mostrar qué reglas no puede decir un esquema). Personas, equipos y relatos son ficticios (regla 7); los ejemplos de equipos
son los de `app/db.py` (`EQUIPOS_DEMO`).

## Cómo se comprueban

```bash
python docs/contratos/comprobar.py
```

Usa `app/validar.py` (el validador del proyecto, sin dependencias) y la biblioteca estándar. No importa `app.db` ni
`app.config`, así que no lee `.env`. Comprueba:

1. que cada esquema use solo palabras que entiende `app/validar.py`;
2. que los ejemplos válidos pasen el esquema y la coherencia, y que los inválidos fallen;
3. que la máquina de la cola no tenga estados sin entrada, sin salida ni que atrapen (desde todos se llega a `fin`);
4. que las ocho migraciones escritas en el ADR 0013 (0002 a 0004, 0006, 0007, 0009, 0011 y 0012 del orden único de la Ola 2)
   suban sobre el esquema de hoy, que sus `CHECK` y triggers rechacen lo que tienen que rechazar (incluidos `UPDATE`, `DELETE` e
   `INSERT OR REPLACE` en `auditoria`, y un evento fuera de cadena), que la cadena de ejemplo de `seguridad/ejemplos/` entre
   entera, y que al bajarlas el esquema quede igual.

## Límites del validador (anotados)

`app/validar.py` entiende `type`, `enum`, `required`, `properties`, `additionalProperties: false`, `items`, `maxItems` y
`maxLength`, e **ignora en silencio** cualquier otra palabra. Por eso estos esquemas no usan otras. Lo que no se puede decir con
esas palabras queda en la descripción del campo y, cuando importa, en una función de coherencia de `comprobar.py`:

| Regla | Dónde se verifica |
|---|---|
| `fuente` y `estado` coinciden (relato o declarado ⇒ dicho; foto o deducido ⇒ deducido; nulo ⇒ faltante) y `valor` es nulo solo si falta | `coherencia_ficha` y `coherencia_observacion_v1` |
| Una aclaración apunta a una observación que existe y a un campo faltante o deducido; una ficha "a mano" no tiene aclaraciones | `coherencia_ficha` |
| `faltantes` e `inferido` del contrato v1 coinciden con la ficha; `id` = `{registro_id}:{idx}` | `coherencia_observacion_v1` |
| Cierre con evidencia "después"; quien cierra no verifica; rechazo o anulación con motivo | `coherencia_capa` (y en la base: `CHECK` y trigger del ADR 0013) |
| Traspaso confirmado con quién y cuándo; el borrador solo cita ids de la lista | `coherencia_traspaso` |
| Rangos (`confianza.valor` entre 0 y 1), formatos de fecha y de UUID, `minItems` | **no se verifican todavía**: H10 suma `minimum`, `maximum`, `pattern`, `minItems` y `const` a `app/validar.py` |

Cuando H10 extienda el validador, estos esquemas pueden sumar esas palabras; hasta entonces, sumarlas haría creer que se
verifican cuando no.
