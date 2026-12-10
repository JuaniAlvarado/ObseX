# Conjunto de la expansión de campo

**Ficticio (regla 7).** Sitios "de demostración", códigos de equipo de ejemplo, personas "Operario demo NN" y relatos
inventados. El validador comprueba que no haya nombres reales de operadoras, yacimientos ni localidades.

El plan de pruebas que usa este conjunto está en
[`docs/propuestas/calidad/campo.md`](../../../docs/propuestas/calidad/campo.md).

## Cómo se usa

```bash
python tests/datos/campo/generar.py            # regenera los JSON (siempre salen iguales: semilla fija)
python tests/datos/campo/validar_conjunto.py   # valida y muestra lo pendiente (también corre en python -m tests)
```

Los JSON **no se editan a mano**: se cambia `generar.py` y se regenera.

## Qué hay

| Archivo | Qué tiene |
|---|---|
| `conjunto.json` | 2 sitios, 30 equipos (15 por sitio, con posición en el plano), 6 en estado crítico, personas de demostración y la lista de equipos vieja guardada en un teléfono (3 casos). |
| `rondas.json` | 5 rondas de 10 ítems. Cada una trae los ítems con su secuencia, los envíos en orden de llegada (con cortes y repetidos), los que no llegan y el orden que tiene que mostrar el servidor. |
| `relatos.json` | 34 relatos: 12 positivos, 12 de riesgo, 4 mixtos y 6 sin novedad. Algunos son confidenciales y uno trae el nombre dentro del texto. Con los indicadores esperados por sitio y por equipo. |
| `modo_prueba.json` | 18 casos del modo de prueba: 10 pendientes de backend-ia y 8 controles. |

| Ronda | Sitio | Sesión | Qué tiene de difícil |
|---|---|---|---|
| RON-1 | norte | sí | Ninguna trampa (control). |
| RON-2 | norte | sí | Cortes, ítems repetidos y el mismo equipo dos veces. |
| RON-3 | sur | no | Cortes, repetidos y llegada al revés. |
| RON-4 | sur | sí | El reloj del teléfono se atrasa 2 horas a mitad de la ronda, y el mismo equipo dos veces. |
| RON-5 | sur | no | Cortes e incompleta: dos ítems quedan en el teléfono. |

## Provisorio

Los contratos de las cuatro capacidades todavía no existen. Los nombres de campos (`secuencia`, `resultado`,
`estado_critico`, `confidencial`, `firma_esperada`) son una propuesta: cuando arquitectura los fije, se cambia `generar.py`.
Lo mismo con cómo se marca una observación positiva: hoy `es_riesgo()` del validador da por riesgo todo lo que no diga
`clase: "positiva"`.
