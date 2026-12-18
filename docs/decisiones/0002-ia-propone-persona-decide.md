# 0002. La IA propone, decide una persona

- **Estado:** Aceptada (registra una decisión tomada durante el hackathon del 9/12/2026)
- **Fecha de registro:** 10/12/2026
- **Quién decide:** el equipo
- **Origen:** reglas 2 y 3 de `CLAUDE.md` (la IA propone, decide una persona; no inventar datos), vigentes desde el hackathon. Lo redactó el agente de arquitectura el 10/12/2026; el estado "Aceptada" refleja que la regla ya rige, no una aprobación de este texto. **Falta que una persona del equipo confirme la redacción.**

## Contexto

ObseX ordena con un modelo de lenguaje el relato de una condición insegura y sugiere una prioridad. En seguridad industrial,
una ficha mal clasificada o un dato inventado pueden tener consecuencias reales, y la responsabilidad sobre la observación
es de una persona de la operación, no de un proveedor de software.

El desafío H02 pide además que supervisión pueda dar seguimiento, lo que supone una revisión humana.

## Decisión

- Ninguna observación se aprueba sola. Toda ficha entra como `pendiente` y solo una persona la aprueba, la corrige o la descarta.
- Se guardan siempre dos versiones de la ficha: lo que propuso el modelo (`datos_ia`) y lo que quedó después de la revisión
  (`datos_final`). Si son iguales, el estado es `aprobada`; si el revisor cambió algo, `corregida`.
- El modelo no completa lo que el relato no dice: lo marca como faltante o como deducido, según `prompts/sistema_estructurar.md`.
- Si el modelo falla o su salida no cumple el esquema después de un reintento, la observación pasa a "completar a mano" con el
  motivo visible y `faltantes: ["todo"]`. La ficha a mano no se presenta como completa: queda pendiente para que el revisor la llene.
- La prioridad del modelo es una sugerencia con su motivo, no una clasificación final.

## Consecuencias

- **A favor:** trazabilidad entre lo que dijo el modelo y lo que decidió la persona; se puede medir cuánto corrige el revisor
  (indicador previsto en `docs/HOJA_DE_RUTA.md`); la responsabilidad queda clara ante la operadora.
- **En contra:** cada observación requiere tiempo de un revisor; si nadie revisa, la bandeja crece. La hoja de ruta lo
  aborda con avisos y resumen de turno, nunca con aprobación automática ("Lo que no hay que hacer").
- **Brecha conocida (verificada el 10/12/2026):** el nombre del revisor que queda guardado sale de un campo de texto libre de la
  pantalla, no de la sesión iniciada (ver "Dónde se ve en el código"). La decisión dice "decide una persona", y hoy el sistema
  no garantiza **qué** persona. Corregirlo es el paso 9 del plan de `docs/propuestas/arquitectura.md`.
- **Brecha conocida (verificada el 10/12/2026):** para cumplir el esquema, la ficha "a mano" trae valores de relleno que no salen
  del relato (`app/ia.py:303-323`): `prioridad_sugerida: "media"`, `urgente_ahora: false`, `casi_accidente_o_evento: false`,
  `tipo_condicion: "otra"`. El motivo y `faltantes: ["todo"]` avisan, pero en la bandeja (orden de `app/main.py:546`) una ficha a mano se ordena como no
  urgente aunque el relato describa algo urgente. A decidir por el equipo: mostrarla aparte o arriba de todo hasta que se complete.
- **Pendiente:** registro de quién cambió qué y cuándo para cada campo (está en `docs/HOJA_DE_RUTA.md`, sección 3).

## Dónde se ve en el código

- `app/db.py:35-37`: columnas `datos_ia`, `datos_final` y `estado` (`pendiente | aprobada | corregida | descartada`).
- `app/main.py:134-136`: toda observación nueva se guarda como `pendiente`, con la misma ficha en ambas columnas.
- `app/main.py:595-601`: al aprobar, el estado es `aprobada` si la ficha final es igual a la del modelo y `corregida` si no.
- `app/main.py:597-599`: lo que corrige el revisor también se valida contra el esquema.
- `app/main.py:208-214` y `app/ia.py:303`: pase a "a mano" con el motivo.
- `app/main.py:605` y `static/revisor.js:251`: el nombre del revisor viene del cuerpo del pedido (la brecha de arriba).
- `CLAUDE.md`, reglas 2 y 3.

## Cómo se verifica

- `tests/prueba_api.py`: bandeja, revisión (aprobar, corregir, resolver) y exportación con la columna `corregida_por_revisor`.
  Descartar y reabrir no tienen prueba automática hoy.
- `tests/prueba_llamadas_externas.py`: reintento y pase a "a mano" cuando el modelo falla o no cumple el esquema.
- Revisión de cada cambio a `prompts/sistema_estructurar.md`: no se relajan las reglas de faltantes y deducidos.
