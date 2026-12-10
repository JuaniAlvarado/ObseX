# Conjunto de la expansión de campo

**Ficticio (regla 7).** Sitios "de demostración", códigos de equipo de ejemplo, personas "Operario demo NN" y relatos
inventados. El validador comprueba que no haya nombres reales de operadoras, yacimientos ni localidades.

El plan de pruebas que usa este conjunto está en
[`docs/propuestas/calidad/campo.md`](../../../docs/propuestas/calidad/campo.md). Los nombres de rutas, campos y valores son los
del [ADR 0025](../../../docs/decisiones/0025-capacidades-de-campo.md), el
[ADR 0026](../../../docs/decisiones/0026-identidad-confidencial-y-estado-critico.md) y los contratos de
[`docs/contratos/`](../../../docs/contratos/).

## Cómo se usa

```bash
python tests/datos/campo/generar.py            # regenera los JSON (siempre salen iguales: semilla fija)
python tests/datos/campo/validar_conjunto.py   # valida y muestra lo pendiente (también corre en python -m tests)
```

Los JSON **no se editan a mano**: se cambia `generar.py` y se regenera.

El validador lee los contratos en el momento (no guarda copias) y usa las reglas de coherencia de
`docs/contratos/comprobar.py`. Los valores que un contrato fija como únicos (la versión, la leyenda, el origen del actor) no
están en los JSON: los completa el validador desde el contrato.

## Qué hay

| Archivo | Qué tiene |
|---|---|
| `conjunto.json` | 2 sitios, 30 equipos (15 por sitio), personas de demostración (dos analistas por sitio), el historial de estados críticos, lo que tienen que publicar `GET /api/equipos` y el QR, la lista vieja guardada en un teléfono (3 casos) y pines provisorios del plano. |
| `rondas.json` | 5 rondas. Cada una trae los pedidos en orden de llegada (lote, registro y cierre), con la respuesta esperada de cada uno, y el parte que tiene que quedar, con sus huecos. |
| `relatos.json` | 34 relatos: 12 positivos, 12 de riesgo, 4 mixtos y 6 sin novedad. Algunos piden confidencial y uno trae el nombre dentro del texto. Con los indicadores y el informe del QR esperados. |
| `modo_prueba.json` | 18 casos del modo de prueba: 10 pendientes de backend-ia y 8 controles. |

| Ronda | Sitio | Firma | Qué tiene de difícil |
|---|---|---|---|
| RON-1 | norte | sesión | Ninguna trampa (control). |
| RON-2 | norte | sesión | Cortes, repetidos, el mismo equipo dos veces, la sesión vence a mitad y dos choques que dan 409. |
| RON-3 | sur | declarado | Cortes, repetidos, llegada al revés y nunca se cierra. |
| RON-4 | sur | dispositivo | Llega primero el cierre, el reloj del teléfono se atrasa 2 horas y el mismo equipo dos veces. |
| RON-5 | sur | declarado | Cortes e incompleta (faltan las secuencias 4 y 8; una es la novedad) y dos ítems inválidos que dan 400. |

## Provisorio

- **Plano:** `pines_provisorios` es solo un lugar para probar "pines aparte, con `x` e `y` relativas". La migración 0019
  (planos, solo PC, después del piloto) todavía no está escrita.
- **Contratos que faltan ajustar** (decisión del dueño y alineación de campo): la vista pública del estado crítico va sin id
  ni sitio, y el contrato del QR tiene que usar `en` y llevar `copia_en`. El conjunto ya sigue la decisión; el validador
  muestra cada diferencia como `PEND contrato` y deja de mostrarla cuando el contrato cambie.
