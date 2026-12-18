# 0003. Sin señal primero

- **Estado:** Aceptada (registra una decisión tomada durante el hackathon del 9/12/2026)
- **Fecha de registro:** 10/12/2026
- **Quién decide:** el equipo
- **Origen:** regla 4 de `CLAUDE.md` (sin señal primero), vigente desde el hackathon. Lo redactó el agente de arquitectura el 10/12/2026; el estado "Aceptada" refleja que la regla ya rige, no una aprobación de este texto. **Falta que una persona del equipo confirme la redacción.**

## Contexto

En el yacimiento y en planta la señal es intermitente o no existe. Quien ve una condición insegura tiene poco tiempo y muchas
veces las manos ocupadas. Si registrar depende de la red o de iniciar sesión en ese momento, el registro no se hace.

## Decisión

- Capturar no depende de la red: el registro (audio, texto, foto y equipo) se guarda primero en el celular, en IndexedDB.
- Enviar no depende de la red ni de una sesión: la cola reintenta sola cuando vuelve la conexión, y el servidor acepta el
  registro aunque no haya sesión. Si hay sesión, el registro queda a nombre de esa persona.
- Los envíos son idempotentes: el identificador lo genera el celular y es la clave del registro en el servidor. Reenviar
  devuelve `duplicado` en lugar de crear otro.
- La pantalla del celular abre sin conexión: el service worker guarda la cáscara de la aplicación y nunca guarda datos de `/api/`.
- Lo pesado (voz a texto, ordenar el relato) se hace en el servidor, después de recibir, para que el celular no espere.

## Consecuencias

- **A favor:** registrar funciona en cualquier condición de señal; reintentar nunca duplica; la persona ve el estado de cada
  envío en la pantalla.
- **En contra:** como enviar no exige sesión, cualquiera que llegue a la dirección del servidor puede enviar registros. Se
  acepta a propósito y está declarado en `docs/ESTADO.md` ("Límites conocidos"); la credencial corporativa del piloto tiene que
  resolverlo **sin** trabar la cola (por ejemplo, un token del dispositivo guardado al iniciar sesión una vez, no una sesión
  vigente en el momento de enviar).
- **En contra:** la información que vuelve al celular (ficha, repregunta) llega recién cuando hay señal.
- **Brecha conocida (verificada el 10/12/2026):** del lado del servidor, el procesamiento corre en segundo plano dentro del
  mismo proceso. Si la aplicación se cierra mientras procesa, el registro queda guardado pero en `recibido` o `procesando`, y
  nada lo retoma al arrancar (ver "Dónde se ve en el código"). Es el paso 10 del plan de `docs/propuestas/arquitectura.md`.
- **Sin verificar:** corte y vuelta de señal en iPhone y Android reales, con señal de campo (`docs/ESTADO.md`, "Sin verificar").

## Dónde se ve en el código

- `static/app.js:40-62`: cola en IndexedDB (`obsex`, almacén `cola`, clave `uuid`).
- `static/app.js:215-231`: se guarda en el celular antes de intentar enviar.
- `static/app.js:269-298`: envío en orden, reintento si no hay red, errores permanentes separados de los de red.
- `static/app.js:573-574`: lo que quedó "enviando" al cerrar la página vuelve a la cola.
- `static/sw.js:1-3` y `static/sw.js:20-21`: el service worker guarda la cáscara y no toca `/api/`.
- `app/main.py:284-322`: alta del registro; sin sesión obligatoria (`290-292`); duplicado por identificador existente
  (`300-303`) o por carrera (`319-320`); procesamiento en segundo plano (`321`).
- `app/acceso.py:10-12`: el alcance de la sesión dice explícitamente que enviar no la exige.
- `app/db.py:83-93`: al arrancar no se retoman registros pendientes (la brecha de arriba).
- `CLAUDE.md`, regla 4.

## Cómo se verifica

- `tests/prueba_navegador.py`: con micrófono simulado, corta la conexión, graba, recarga sin conexión, vuelve la conexión y
  comprueba que el registro llegue una sola vez.
- `tests/prueba_cliente_v0.py`: lo mismo desde otro origen, con el cliente de `integraciones/v0`.
- `tests/prueba_api.py`: alta sin duplicados.
- Falta (propuesta): una prueba que corte el servidor a mitad de un procesamiento y compruebe que el registro se retoma al
  volver a arrancar.
