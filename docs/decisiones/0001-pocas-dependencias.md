# 0001. Pocas dependencias y llamadas externas con la biblioteca estándar

- **Estado:** Aceptada (registra una decisión tomada durante el hackathon del 9/12/2026)
- **Fecha de registro:** 10/12/2026
- **Quién decide:** el equipo
- **Origen:** regla 8 de `CLAUDE.md` (pocas dependencias), vigente desde el hackathon. Lo redactó el agente de arquitectura el 10/12/2026; el estado "Aceptada" refleja que la regla ya rige, no una aprobación de este texto. **Falta que una persona del equipo confirme la redacción.**

## Contexto

ObseX se entrega en Windows como un paquete con su propio Python (`runtime/`) y las dependencias instaladas adentro
(`docs/GUIA.md:291`). Quien lo usa no instala nada. Cada paquete que se suma pesa en el `.zip`, hay que actualizarlo por
seguridad y puede traer otras dependencias.

Los servicios externos (ElevenLabs para voz a texto y la API de Claude para ordenar el relato) tienen bibliotecas oficiales,
pero los pedidos que hace ObseX son pocos y simples: un `multipart` y un `POST` con JSON.

La ficha tiene que cumplir un esquema JSON (`prompts/esquema_respuesta.json`). Existe `jsonschema`, pero ObseX usa una parte
chica del estándar.

## Decisión

- En ejecución solo se usan `fastapi`, `uvicorn` y `python-multipart`, con versión fija.
- Las llamadas a servicios externos se hacen con `urllib` de la biblioteca estándar, no con los SDK de cada proveedor.
- La validación del esquema la hace un validador propio que cubre lo que usa el esquema de la ficha.
- La interfaz no usa frameworks ni paso de compilación; la única biblioteca de terceros es el generador de QR incluido en
  `static/vendor/`.
- Sumar una dependencia de ejecución requiere un acuerdo del equipo y un ADR que diga costo, alternativa y por qué no alcanza
  la biblioteca estándar. Las dependencias de desarrollo (pruebas, capturas) van en `requirements-dev.txt` y no entran al paquete.

## Consecuencias

- **A favor:** paquete chico (hoy se arma a mano, ver `docs/propuestas/arquitectura.md`, punto 23); menos superficie de ataque; las direcciones de los servicios se pueden cambiar
  por variables de entorno, lo que permite probar todo contra servidores simulados sin claves.
- **En contra:** cuando un proveedor cambia su API, el ajuste es a mano (pasó el 9/12/2026 con `tool_choice`, ver
  `docs/ESTADO.md`, "Lo que falló y cómo quedó"). El validador propio no cubre todo JSON Schema: si el esquema empieza a usar
  `oneOf`, `pattern` o `format`, hay que ampliarlo o revisar esta decisión.
- **Pendiente:** no hay un proceso para actualizar las versiones fijas de `requirements.txt`. Conviene revisarlas en cada
  versión y anotarlo en el registro de cambios.

## Dónde se ve en el código

- `requirements.txt` (tres dependencias con versión fija) y `requirements-dev.txt` (Playwright, Pillow y zxing-cpp, solo pruebas).
- `app/ia.py:7-13`: importa solo de la biblioteca estándar; `app/ia.py:92-104` hace el pedido a Claude con `urllib.request`.
- `app/ia.py:47` y `app/ia.py:121`: las direcciones de ElevenLabs y de Claude se pueden cambiar con `ELEVENLABS_STT_URL` y
  `ANTHROPIC_URL`, que usan las pruebas.
- `app/validar.py:1-2`: validador propio; dice qué partes de JSON Schema cubre.
- `CLAUDE.md`, regla 8.

## Cómo se verifica

- Revisión de cada pull request que toque `requirements.txt`.
- `tests/prueba_llamadas_externas.py` y `tests/prueba_modelo_sin_forzar.py` prueban los pedidos hechos con `urllib` contra
  servidores simulados.
- Propuesta (no implementada): una prueba que falle si `requirements.txt` tiene más líneas de dependencias que las acordadas.
