# Pitch

Formato de la primera ronda (9/12/2026): 2 minutos (20 segundos de problema, 80 de demostración, 20 de piloto) y 2 minutos de
preguntas. Reparto: Juani hace de Martín, con el celular; Lautaro hace de referente de HSE, en la PC. Son los dos roles que
nombra el desafío.

Condiciones que se cuidaron: H02 y HSE en la primera frase y en el cierre; un solo recorrido con el mismo usuario; mostrar
solo lo que funciona en vivo; decir en voz alta que los datos son inventados y qué falta validar; ningún número sin fuente.

## Antes de subir

1. Abrir la aplicación en la PC y entrar como revisor.
2. Escanear el QR nuevo en el celular (la dirección cambia cada vez que se abre) y entrar como operador.
3. Hacer un registro de prueba completo y dejar uno ya procesado como respaldo.

## Speech de 2 minutos

**Problema (20 s) · Lautaro**

Somos ObseX. Desafío H02 de HSE: registro de condiciones observadas en campo.

En campo, lo que no se registra en el momento se registra tarde o nunca. Martín, operador de sala de bombas, ve una pérdida
de aceite en la P-101 y no tiene señal. Hoy ese dato se pierde. Con ObseX, no. Juani es Martín.

**En vivo (80 s)**

**Juani** (celular en modo avión): Estoy en la sala de bombas, sin señal. No busco una planilla: toco Grabar y lo cuento.

(Graba:) "En la bomba P-101 hay una pérdida de aceite debajo del sello y un compañero está limpiando al lado."

**Juani:** Foto, guardar, y sigo trabajando. Quedó en el celular. (Saca el modo avión.) Vuelve la señal y se manda solo. Yo no hice nada más.

**Lautaro** (en la PC): Y yo soy el referente de HSE. Ya lo tengo en mi bandeja. ElevenLabs pasó la voz a texto y Claude lo
ordenó en lo que pide el desafío: la tarea, el lugar y la condición, con una prioridad sugerida. Lo que Martín no dijo, no
lo inventa: me lo marca.

(Abre y aprueba.) Leo, corrijo si hace falta y apruebo. La IA propone. Decide una persona. Y el turno siguiente ya lo sabe.

**Piloto (20 s) · Juani**

Somos claros con lo que falta: hoy lo probamos con relatos y equipos inventados por nosotros. Queremos validarlo donde
importa: con ruido, guantes y señal real. Dennos un mes en una sala de bombas, con HSE como revisor, y medimos tiempo por
registro y registros completos.

**Cierre · Lautaro**

ObseX. La IA propone, decide una persona. Gracias.

## Speech de 4 minutos (ronda siguiente)

1. **Problema (35 s) · Lautaro.** Somos ObseX. Tomamos el desafío H02 de HSE: registro de condiciones observadas en campo. La pregunta era cómo deja una cuadrilla una observación útil para HSE cuando hay poco tiempo o no hay conectividad. Pensemos en Martín, operador de sala de bombas. Ve una pérdida de aceite en la P-101. No tiene señal y tiene que seguir con su tarea. Lo anota al final del turno, de memoria, o no lo anota. Y entonces falta lo que HSE necesita: la tarea, el lugar, el contexto. El turno siguiente entra sin saber que esa condición sigue ahí.
2. **La solución en una frase (10 s) · Juani.** ObseX hace una sola cosa: que registrar sea tan fácil como avisar por radio. Se cuenta con la voz, funciona sin señal, la IA lo ordena y decide una persona.
3. **En vivo (95 s).** El mismo recorrido del speech corto. Al aprobar, Lautaro agrega: "Escucho el audio original, corrijo si hace falta y apruebo. Queda guardado qué propuso la IA y qué decidí yo."
4. **Por qué funciona en campo (25 s) · Juani.** Tres decisiones de diseño. Uno: funciona sin señal; el registro queda en el celular con su hora y sale solo, una sola vez. Dos: no hay que instalar nada; el celular abre una página con un QR. Tres: la IA no completa de más; lo que no se dijo queda marcado y el audio original siempre está al lado de la ficha.
5. **Datos y acceso (20 s) · Lautaro.** Registros, audios y fotos quedan en la computadora del referente. Para procesarlos, el audio va a ElevenLabs y el texto a Claude. Entra solo personal habilitado, y la bandeja la abre únicamente el revisor. En un piloto, eso se conecta a la credencial de la operadora.
6. **Qué falta y piloto (35 s) · Juani.** Somos claros con lo que falta. Hoy lo probamos con relatos y equipos inventados por nosotros. No está validado con ruido, con guantes, con la forma de hablar de cada cuadrilla ni con la señal real de un yacimiento. Por eso proponemos algo chico y medible: un mes, una sala de bombas, HSE como revisor. Medimos dos cosas: cuánto tarda un registro y cuántos llegan completos. Si esos dos números no mejoran lo que hay hoy, no sirve, y lo vamos a saber en un mes.
7. **Lo que sigue (20 s) · Lautaro.** Un resumen de cambio de turno, para que el que entra vea lo que sigue abierto. La asignación del seguimiento, con responsable y fecha. Y los campos de cada operadora, porque la ficha se configura, no se impone.
8. **Cierre (10 s) · Lautaro.** ObseX: lo que se ve en campo llega a HSE en el momento, aunque no haya señal. La IA propone, decide una persona. Gracias.

Para 3 minutos: sacar los bloques 5 y 7 y la pregunta del bloque 1.

## Si algo falla en vivo

- **El celular tarda en reconectar.** Juani: "Mientras recupera la señal: el registro quedó guardado con su hora, no se pierde." Si no sale solo, tocar "Enviar ahora".
- **La ficha tarda más de 10 segundos.** Lautaro: "Mientras termina de ordenarlo, les muestro uno que ya pasó por el mismo camino."
- **Aparece "Completar a mano".** Lautaro: "El ordenado automático no respondió, y miren lo que pasa: el relato no se pierde. Llega con el audio y la transcripción, y lo completo yo. La decisión siempre es de una persona."

## Si preguntan

- **Datos:** "Audio, foto y registro quedan en la computadora del referente. Para procesarlos, el audio va a ElevenLabs y el texto a Claude. En un piloto se acuerda con la operadora qué se guarda y por cuánto tiempo."
- **Si la IA se equivoca:** "Por eso no decide, propone. El referente ve la ficha junto al audio original y corrige antes de aprobar."
- **Qué traían hecho:** "Las instrucciones para la IA las preparamos antes. La aplicación se construyó hoy, con v0 para el prototipo de la interfaz y Claude como asistente de programación."
- **Acceso:** "Entra solo personal habilitado, con correo y contraseña. La bandeja la abre únicamente el revisor."
- **Qué es real:** decir solo lo que se haya visto funcionar con las claves reales (ver `docs/ESTADO.md`).

## En una frase

ObseX convierte lo que un operador cuenta con la voz, aunque no tenga señal, en un registro ordenado que HSE revisa y aprueba.
