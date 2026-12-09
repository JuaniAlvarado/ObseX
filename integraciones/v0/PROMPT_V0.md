# Prompt para pegar en v0

Antes de pegarlo:
1. En v0: menú del proyecto (`...`) → **Settings** → **Environment Variables** → agregar `NEXT_PUBLIC_OBSEX_API` con la dirección https del servidor de ObseX (la del túnel, sin barra al final). Marcar **Development** y **Production**.
2. Adjuntar en el chat de v0 el archivo `obsex-cliente.js` (o pegar su contenido al final del prompt).

---

Vamos a convertir esta landing en la pantalla de captura de ObseX, una herramienta de seguridad (HSE) para registrar condiciones observadas en campo. No es un chatbot. La usa un operador en planta, con una mano, con guantes y al sol. Mantené la identidad actual: logo, nombre ObseX, chip de conexión y tipografía Plus Jakarta Sans. La foto queda solo como fondo de una portada breve; la pantalla de trabajo va sobre fondo oscuro liso.

**1. Lógica (no la reescribas).** Agregá el archivo adjunto tal cual en `lib/obsex-cliente.js` y usalo desde componentes cliente. Ya maneja la cola sin señal (IndexedDB), los reintentos y todas las llamadas al servidor. La dirección del servidor es `process.env.NEXT_PUBLIC_OBSEX_API`. No pongas ninguna clave en el front y no llames a ElevenLabs ni a Claude desde el navegador: eso lo hace el servidor.

```tsx
'use client'
import { crearObsex, crearGrabador, reducirFoto } from '@/lib/obsex-cliente'
const obsex = useMemo(() => crearObsex({ api: process.env.NEXT_PUBLIC_OBSEX_API ?? '' }), [])
const [estado, setEstado] = useState(obsex.estado())
useEffect(() => { const dejar = obsex.suscribir(setEstado); obsex.iniciar(); return () => { dejar(); obsex.detener() } }, [obsex])
```

**2. Rutas.** `app/page.tsx` (captura sin equipo) y `app/e/[codigo]/page.tsx` (la misma pantalla con el equipo ya elegido; el código viene de la dirección y se usa en mayúsculas). Los códigos QR de los equipos abren `/e/CODIGO`.

**3. Pantalla, de arriba hacia abajo.**
- Franja fija: "Peligro inmediato: avisá por radio o teléfono. Esta aplicación no avisa sola."
- Encabezado: logo, ObseX y el chip de conexión. El chip usa `estado.conectado` (no `navigator.onLine`): verde "Con conexión", rojo "Sin conexión: se guarda en el celular".
- Si `estado.modo.estructura === 'simulado'` o `estado.modo.transcripcion === 'simulado'`, un aviso visible: "Modo de prueba: la IA no es real en este momento".
- Si hay equipo: tarjeta con el código en grande, el nombre y la ubicación (salen de `await obsex.equipos()`, buscando por `codigo`), y dos pestañas: **Registrar** e **Informe**.
- **Registrar.** Un solo botón redondo grande (120 px o más), "Grabar". Al tocarlo empieza a grabar con `crearGrabador()`: `await grabador.iniciar((seg) => …)` y muestra el tiempo; al tocarlo de nuevo, `const audio = await grabador.detener()` devuelve `{ blob, seg }` o `null`. Después aparecen: reproductor del audio, "Agregar foto" (`<input type="file" accept="image/*" capture="environment">`, pasando el archivo por `await reducirFoto(archivo)`) y el botón principal "Guardar y enviar", que llama `await obsex.guardar({ audio: audio.blob, duracion: audio.seg, foto, texto, equipo, reportante })`. Un enlace secundario "Prefiero escribir" muestra un cuadro de texto en lugar del botón de grabar. Si el micrófono falla, mostrar el mensaje del error y ofrecer escribir.
- **Mis registros.** Lista de `estado.registros`. Cada uno muestra la hora, el equipo, y la frase `registro.texto`. Si `registro.servidor?.observaciones` tiene elementos, por cada uno: etiqueta de prioridad (`prioridad`: alta en rojo, media en ámbar, baja en azul), `resumen`, `lugar` y `motivo`. Si alguna tiene `urgente === true`, una tarjeta roja: "Avisar ya por radio o teléfono". Si `registro.servidor?.puede_responder` y `registro.respuesta` es null: "Falta un dato: " + `registro.servidor.preguntas[0]`, con "Responder con voz" y "Escribir", que llaman `obsex.responder(registro.uuid, { audio })` o `{ texto }`. Si `registro.servidor?.modo === 'simulado'`, etiqueta "simulado". Arriba de la lista, "Enviar ahora" → `obsex.sincronizar()`, y el contador `estado.pendientes` como "N sin enviar".
- **Informe** (solo con equipo). `const inf = await obsex.informe(codigo)`. Mostrar `inf.totales.abiertas`, `inf.totales.en_revision`, `inf.totales.resueltas`, y la lista `inf.items` con prioridad, estado (`en_revision` = "En revisión", `revisada` = "Revisada, abierta", `resuelta` = "Resuelta") y fecha (`recibido`). Si `inf.totales.urgentes_abiertas > 0`, aviso rojo. Si `inf.guardado === true`: "Sin conexión: se muestra lo último guardado". Refrescar cada 5 segundos mientras la pestaña esté abierta.
- Pie: "Desafío H02 · HSE · Registro de condiciones observadas en campo. Datos y equipos ficticios." Sin enlaces de Privacy Policy ni Terms.

**4. Diseño.** Contraste alto para leer al sol. Sin desenfoque ni foto detrás del texto. Texto de 16 px o más. Botones de 48 px o más de alto, al alcance del pulgar. Estados siempre con texto, no solo con color. Español rioplatense con voseo ("contá", "grabá"). Saludo: "Hola, Martín". Sin sugerencias, sin campo de chat y sin la palabra "urgencia" en el pedido: la prioridad la sugiere la IA y la decide el revisor. No ofrecer video: el servidor recibe audio y una foto.

**5. Verificación.** Al terminar, decime qué archivos cambiaste y confirmá que no quedó ninguna llamada directa a servicios de IA ni ninguna clave en el código.

---

## Referencia de la API (por si v0 la pide)

- `GET /api/estado` → `{ modo_estructura, modo_transcripcion, … }`
- `GET /api/equipos` → `{ equipos: [{ codigo, nombre, tipo, ubicacion }] }`
- `POST /api/registros` (multipart: `id`, `creado`, `reportante`, `texto`, `equipo`, `audio`, `foto`) → `{ id, estado, duplicado }`
- `GET /api/registros/{id}` → `{ estado, modo, equipo, observaciones: [{ resumen, prioridad, urgente, motivo, lugar, faltantes }], preguntas, puede_responder }`
- `POST /api/registros/{id}/respuesta` (multipart: `resp_id`, `texto`, `audio`)
- `GET /api/equipos/{codigo}/informe` → `{ equipo, items: [{ resumen, prioridad, urgente, estado, recibido }], totales }`
