# Interfaz en v0 conectada a ObseX

La idea: **v0 hace la cara, el servidor de ObseX hace el trabajo.** La interfaz de v0 no vuelve a programar la cola sin señal ni las llamadas a la IA: usa `obsex-cliente.js`, que ya está probado.

```
celular ──> interfaz v0 (Vercel) ──> servidor ObseX (notebook + túnel https) ──> ElevenLabs y Claude
                                             └── también sirve el revisor, la hoja de QR y una pantalla propia de respaldo
```

## Pasos

1. **Servidor andando con claves.** `python iniciar.py` y `python tests/prueba_claves.py`. Las claves de ElevenLabs y de Claude van solo en el `.env` del servidor.
2. **Túnel.** `cloudflared tunnel --url http://localhost:8000`. Copiar la dirección `https://….trycloudflare.com`. No reiniciar el túnel después: la dirección cambia.
3. **Probar el respaldo.** Abrir esa dirección en el celular. Es la pantalla propia de ObseX, que sirve de respaldo si la interfaz de v0 no está disponible.
4. **v0.** Cargar `NEXT_PUBLIC_OBSEX_API` con la dirección del túnel (Settings → Environment Variables, en Development y Production), adjuntar `obsex-cliente.js` y pegar el texto de `PROMPT_V0.md`.
5. **Publicar** desde v0 (botón Publish). El micrófono se prueba en la dirección publicada: en la vista previa de v0 puede no estar permitido.
6. **QR.** En `/equipos.html` del servidor, poner como dirección la de la interfaz publicada (la de Vercel) para que el QR abra la interfaz de v0, o la del túnel para que abra la pantalla propia. Imprimir después de decidir.

## Qué pierde la interfaz de v0 frente a la pantalla propia

- No abre sin conexión si la página no estaba ya abierta (no tiene service worker). Para usarla sin señal, abrirla primero con conexión.
- No tiene el instructivo 3D. Se puede sumar cargando `static/holograma.js` del servidor, pero no es necesario.

## Probado

`obsex-cliente.js` se probó desde otro origen contra el servidor (13 chequeos): conexión, lista de equipos, grabar, guardar sin conexión, envío único al volver la señal, prioridad, informe. `ejemplo.html` es esa prueba, sin diseño: `ejemplo.html?api=https://DIRECCION-DEL-SERVIDOR`.

No probado: dentro de un proyecto real de v0 o de Next.js, ni en Vercel.
