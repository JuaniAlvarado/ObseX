# Nombres de los estados de la cola en el celular

Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, commit `18147db`. Dueño: producto-docs; los textos finales los cierra
diseno-ux con frontend-campo (roadmap, H5). **Propuesta para la decisión abierta 4 del dueño** ("nombres de los estados de la
cola en el celular", `docs/propuestas/enterprise/roadmap.md`, "Qué necesito que confirme el dueño").

## 1. Qué tiene que poder saber el operario

Una sola pregunta, mirando el celular un segundo: **¿lo que conté ya llegó, o lo sigo teniendo yo?** Y, si algo no anda,
**¿tengo que hacer algo?** Todo lo demás es detalle.

## 2. Qué dice el celular hoy (verificado en `static/app.js`, `estadoTexto`)

| Situación | Estado interno | Texto de hoy |
|---|---|---|
| Guardado, sin enviar | `pendiente` | "Guardado en el celular. Se envía solo cuando haya conexión." |
| Enviándose | `enviando` | "Enviando…" |
| Rechazado por el servidor | `error` | "Requiere atención." + "No se pudo enviar: …" + Reintentar |
| Llegó, se está ordenando | servidor `recibido` o `procesando` | "Recibido. Se está ordenando…" |
| Llegó, no se pudo ordenar solo | servidor `a_mano` | "Recibido. No se pudo ordenar solo: va al revisor para completarlo a mano." |
| Llegó, sin condiciones | servidor `listo` sin observaciones | "Recibido. No se detectó ninguna condición en el relato." |
| Llegó y ordenado | servidor `listo` | "Enviado y ordenado." |
| Respuesta guardada, sin enviar | respuesta `pendiente` | "Respuesta guardada en el celular. Se envía cuando haya conexión." |
| Respuesta rechazada | respuesta `error` | "Requiere atención." + "La respuesta no se pudo enviar: …" + Reintentar respuesta |

Problemas: se mezclan "Recibido" y "Enviado" para lo mismo (llegó al servidor); la frase completa no entra en un vistazo; el
resultado de la revisión (aprobada, corregida, descartada, resuelta) se ve como un chip con la palabra interna.

Además, junto a la lista hay un contador "(N sin enviar)" (`static/app.js`, `#cuenta`).

Estados que suman los hitos y todavía no existen: espera antes de reintentar (H5), aviso "N relatos sin enviar" al abrir (H5), pregunta
del revisor (H17), cuarentena por credencial de dispositivo (H6), celular revocado (H6).

## 3. Qué dice la investigación de campo que hay que cumplir

De `docs/investigacion/campo.md`, "Qué implica para el producto", y de las reglas:

| Condición | Consecuencia para los nombres |
|---|---|
| Sin señal es el caso real; se sincroniza al volver a la base, al comedor o a la ruta (implicancia 1). | El estado "lo tenés vos" tiene que tranquilizar, no alarmar: guardado es un estado normal, no un error. |
| La cola puede quedar días en el celular con turnos de 12 h y 14x7 (implicancia 2). | El operario tiene que distinguir sin dudar "guardado" de "llegó". "Enviado" no alcanza: no dice si llegó. |
| Ruido de 85 a más de 105 dBA y protección auditiva (implicancia 4). | Todo estado se ve; nada depende de un sonido. |
| Frío, guantes y sol (implicancia 5). | Pocas palabras, letra grande, sin depender del color; un solo botón cuando hay que actuar. |
| Fatiga al final de la jornada (implicancia 6). | Palabras comunes, sin siglas ni términos de sistema ("sincronizado", "procesando", "cola"). |
| Traspaso: quien reportó no está cuando se resuelve (implicancia 6). | El resultado de la revisión tiene que verse a la vuelta, en palabras del operario. |
| Percepción de control (implicancia 8). | Ningún estado habla de la persona ("tu registro fue rechazado"): habla del relato. |
| Regla 4 y el rojo reservado para riesgo a personas (roadmap H5: "nunca en rojo"; decisión 6 del plan). | Ningún estado de la cola usa el color de peligro; "Requiere atención" va en el rótulo neutro que ya existe. |
| Regla 1. | Lo simulado sigue llevando su chip, aparte del estado. |

## 4. Opción principal: "Guardado / Llegó"

Dos palabras-eje que contestan la pregunta del punto 1. Usa "celular", que es como se dice en la Argentina y como ya dice la
aplicación; "teléfono" queda para "Avisá ya por radio o teléfono", donde se refiere a llamar.

| Situación | Rótulo (lo que se ve primero) | Detalle (debajo, opcional) | ¿Acción? |
|---|---|---|---|
| Guardado, sin enviar | **Guardado en el celular** | "Se envía solo cuando haya señal." | No |
| Guardado, esperando para reintentar (H5) | **Guardado en el celular** | "Lo vuelve a intentar solo." | No |
| Enviándose | **Enviando…** | — | No |
| Llegó, se está ordenando | **Llegó** | "Lo está ordenando." | No |
| Llegó y ordenado | **Llegó** | "Ordenado. Lo revisa HSE." | No |
| Llegó, sin condiciones | **Llegó** | "No se encontró ninguna condición en el relato." | No |
| Llegó, no se pudo ordenar solo | **Llegó** | "Lo completa HSE a mano." | No |
| Llegó en cuarentena (H6) | **Llegó** | "Queda en espera hasta habilitar este celular." | No |
| Rechazado, o celular revocado (H6) | **Requiere atención** | Motivo en una línea. | Sí: **Reintentar** |
| Respuesta guardada | **Respuesta guardada en el celular** | "Se envía sola cuando haya señal." | No |
| Respuesta rechazada | **Requiere atención** | Motivo. | Sí: **Reintentar respuesta** |
| Pregunta del modelo o del revisor (H17) | **Falta un dato** | La pregunta. | Sí: contestar |
| Revisado: aprobada o corregida | **Revisado por HSE** | — | No |
| Revisado: descartada | **Revisado: no sigue** | — | No |
| Resuelta | **Resuelto** | — | No |
| Al abrir, con pendientes (H5) | **N relatos sin enviar** | "Se envían solos cuando haya señal." | No |

Por qué así:
- "Guardado en el celular" ya está en la aplicación y en las pruebas (`tests/prueba_navegador.py`); cambiarlo tiene costo y no
  gana claridad.
- **"Llegó"** es la palabra que la investigación pide: confirma que salió de las manos del operario (implicancia 6, "el 'llegó'
  y el seguimiento tienen que verse a la vuelta"). Reemplaza a "Recibido" y "Enviado", que hoy conviven.
- Todo lo que pasa después de llegar es **detalle** del mismo rótulo, porque para el operario no cambia nada: ya no depende de él.
- **"Requiere atención"** se mantiene (ya está en el código, en el cliente v0 y en las pruebas de H1) y es el único rótulo que
  pide una acción, junto con "Falta un dato".
- "No sigue" en lugar de "Descartada": "descartada" se puede leer como "te descartaron" (implicancia 8).

## 5. Alternativa: "Sin enviar / Enviado"

| Situación | Rótulo |
|---|---|
| Guardado, sin enviar o esperando | **Sin enviar** |
| Enviándose | **Enviando…** |
| Llegó (cualquier estado del servidor) | **Enviado** |
| Rechazado | **No se pudo enviar** (con Reintentar) |
| Pregunta | **Te preguntan algo** |
| Revisado | **Revisado** |
| Resuelto | **Resuelto** |

A favor: más corta, simétrica, y "sin enviar" ya aparece en el contador de la lista y en el informe del QR.
En contra, frente a la investigación:
- "Sin enviar" suena a falta del operario en la situación más común en campo (no hay señal), cuando no hay nada que hacer.
- "Enviado" no distingue "salió del celular" de "llegó al servidor"; con portales cautivos en el Wi-Fi de la base (campo,
  "Riesgos y preguntas abiertas") el operario puede creer que llegó algo que no llegó.
- "No se pudo enviar" deja de lado los casos en que se envió y el servidor lo rechazó (409, revocado), y obliga a cambiar el
  texto que hoy verifican las pruebas de H1.

## 6. Recomendación

**La opción principal.** Para cerrarla hacen falta:
1. Que el dueño la elija (decisión 4).
2. Que diseno-ux confirme tamaños y el rótulo neutro de "Requiere atención" y "Falta un dato" (ninguno en rojo).
3. Probarla con operarios: mostrar cada rótulo un segundo con guantes y al sol y pedir que digan "¿llegó o no?". Sumar ese caso a
   `docs/PRUEBA_MANUAL.md` (sección Guantes o Señal real de campo). **No probado todavía.**

Con la opción principal, el contador "(N sin enviar)" de hoy se mantiene: cuenta lo que sigue en el celular, que es justo lo
que el operario tiene que saber. Cuando se decida, frontend-campo lo implementa en H5 y las pruebas que buscan los textos de hoy
(`tests/prueba_navegador.py` y `tests/prueba_cliente_v0.py`: "Guardado en el celular", "Requiere atención", "sin enviar") se
revisan en el mismo cambio.
