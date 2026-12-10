/* ObseX cliente: une cualquier interfaz (la hecha en v0 / Next.js, u otra) con el servidor de ObseX.
   Sin dependencias. Hace tres cosas, ya probadas, para que la interfaz no tenga que reinventarlas:
     1. Guarda cada registro primero en el celular (IndexedDB) y lo envía cuando hay conexión.
        Cada registro lleva un identificador propio: reintentar nunca duplica.
     2. Reintenta solo (al volver la conexión, al volver a la pestaña y cada pocos segundos)
        y consulta el estado de lo ya enviado (prioridad sugerida, "avisar ya", repregunta).
     3. Trae la lista de equipos y el informe de un equipo, con copia local para cuando no hay señal.

   Uso en React (componente cliente):
     const obsex = useMemo(() => crearObsex({ api: process.env.NEXT_PUBLIC_OBSEX_API ?? '' }), []);
     const [estado, setEstado] = useState(obsex.estado());
     useEffect(() => { const dejar = obsex.suscribir(setEstado); obsex.iniciar(); return () => { dejar(); obsex.detener(); }; }, [obsex]);
     await obsex.guardar({ audio, duracion, foto, texto, equipo, reportante });

   Importante: no se pone ninguna clave acá ni en la interfaz. ElevenLabs y Claude se llaman desde el servidor.
   Solo usar en el navegador (crearObsex no toca nada del navegador hasta que se llama a iniciar o a un método). */

const FORMATOS = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
const ESPERA_REINTENTO_MS = 8000;

const nuevoId = () => (globalThis.crypto && crypto.randomUUID ? crypto.randomUUID()
  : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => { const r = (Math.random() * 16) | 0; return (c === 'x' ? r : (r & 3) | 8).toString(16); }));
const extension = (tipo) => ((tipo || '').includes('mp4') ? 'm4a' : (tipo || '').includes('ogg') ? 'ogg' : 'webm');

/** Frase lista para mostrar según en qué está un registro. */
function frase(it, respuesta) {
  if (it.estado === 'pendiente') return 'Guardado en el celular. Se envía solo cuando haya conexión.';
  if (it.estado === 'enviando') return 'Enviando…';
  if (it.estado === 'error') return 'Requiere atención. No se pudo enviar: ' + (it.ultimo_error || 'error');
  const s = it.server || {};
  if (respuesta && respuesta.estado === 'error') return 'Requiere atención. La respuesta no se pudo enviar: ' + (respuesta.ultimo_error || 'error');
  if (respuesta && respuesta.estado !== 'enviado') return 'Respuesta guardada en el celular. Se envía cuando haya conexión.';
  if (!s.estado || s.estado === 'recibido' || s.estado === 'procesando') return 'Recibido. Se está ordenando…';
  if (s.estado === 'a_mano') return 'Recibido. No se pudo ordenar solo: va al revisor para completarlo a mano.';
  if (s.estado === 'listo' && (!s.observaciones || !s.observaciones.length)) return 'Recibido. No se detectó ninguna condición en el relato.';
  return 'Enviado y ordenado.';
}

/**
 * @param {{ api?: string, intervaloMs?: number }} opciones
 *   api: dirección del servidor de ObseX, sin barra final (ej. https://algo.trycloudflare.com). Vacío = mismo origen.
 */
export function crearObsex(opciones = {}) {
  const api = String(opciones.api || '').replace(/\/+$/, '');
  const intervalo = opciones.intervaloMs || 3000;
  let db = null, timer = null, iniciado = false, sincronizando = false, ultimoIntento = 0, redOk = true;
  let foto = { listo: false, conectado: true, modo: { estructura: null, transcripcion: null }, registros: [], pendientes: 0 };
  let firma = '';
  const oyentes = new Set();

  /* ---------- cola local ---------- */
  const abrir = () => db || (db = new Promise((ok, mal) => {
    const r = indexedDB.open('obsex-cliente', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('cola', { keyPath: 'uuid' });
    r.onsuccess = () => ok(r.result);
    r.onerror = () => mal(r.error);
  }));
  async function tx(modo, fn) {
    const d = await abrir();
    return new Promise((ok, mal) => {
      const t = d.transaction('cola', modo);
      const req = fn(t.objectStore('cola'));
      t.oncomplete = () => ok(req && req.result);
      t.onerror = () => mal(t.error);
      t.onabort = () => mal(t.error);
    });
  }
  const poner = (it) => tx('readwrite', (s) => s.put(it));
  const todos = () => tx('readonly', (s) => s.getAll());
  const sacar = (u) => tx('readwrite', (s) => s.delete(u));

  /* ---------- estado que ve la interfaz ---------- */
  async function publicar(parcial) {
    let items = [];
    try { items = await todos(); } catch (e) { /* sin almacenamiento: lista vacía */ }
    const respuestas = {};
    items.filter((i) => i.tipo === 'respuesta').forEach((r) => { respuestas[r.registro_id] = r; });
    const registros = items.filter((i) => i.tipo === 'registro').sort((a, b) => b.creado.localeCompare(a.creado)).map((it) => {
      const r = respuestas[it.uuid];
      return {
        uuid: it.uuid, creado: it.creado, equipo: it.equipo || '', tieneAudio: !!it.audio, duracion: it.duracion || 0, tieneFoto: !!it.foto,
        estado: it.estado, error: it.ultimo_error || '', servidor: it.server || null,
        respuesta: r ? (r.estado === 'enviado' ? 'enviada' : r.estado === 'error' ? 'error' : 'pendiente') : null,
        // no se reintenta solo: la interfaz lo muestra como "Requiere atención" con "Enviar ahora" (obsex.sincronizar())
        requiereAtencion: it.estado === 'error' || (!!r && r.estado === 'error'),
        // algo de este registro todavía no llegó al servidor: quitarlo lo pierde (ver quitar)
        sinEnviar: it.estado !== 'enviado' || (!!r && r.estado !== 'enviado'),
        texto: frase(it, r),
      };
    });
    const nueva = Object.assign({}, foto, parcial || {}, {
      listo: true, registros, pendientes: items.filter((i) => i.estado === 'pendiente' || i.estado === 'enviando').length,
    });
    const f = JSON.stringify(nueva);
    if (f === firma) return;
    firma = f; foto = nueva;
    oyentes.forEach((fn) => { try { fn(foto); } catch (e) { /* un oyente roto no frena al resto */ } });
  }
  const enLinea = () => (typeof navigator === 'undefined' || navigator.onLine !== false) && redOk;

  async function consultarServidor() {
    try {
      const r = await fetch(api + '/api/estado', { cache: 'no-store' });
      const e = await r.json();
      redOk = true;
      await publicar({ conectado: enLinea(), modo: { estructura: e.modo_estructura, transcripcion: e.modo_transcripcion } });
    } catch (e) { redOk = false; await publicar({ conectado: false }); }
  }

  /* ---------- envío ---------- */
  async function enviarItem(it) {
    const fd = new FormData();
    let url;
    if (it.tipo === 'registro') {
      url = api + '/api/registros';
      fd.append('id', it.uuid); fd.append('creado', it.creado); fd.append('reportante', it.reportante || '');
      fd.append('texto', it.texto || ''); fd.append('equipo', it.equipo || '');
      if (it.audio) fd.append('audio', it.audio, 'audio.' + extension(it.audio.type));
      if (it.foto) fd.append('foto', it.foto, 'foto.jpg');
    } else {
      url = api + '/api/registros/' + it.registro_id + '/respuesta';
      fd.append('resp_id', it.uuid); fd.append('texto', it.texto || '');
      if (it.audio) fd.append('audio', it.audio, 'respuesta.' + extension(it.audio.type));
    }
    const ctl = new AbortController();
    const corte = setTimeout(() => ctl.abort(), 60000);
    try {
      const r = await fetch(url, { method: 'POST', body: fd, signal: ctl.signal });
      redOk = true;
      if (r.ok) return { ok: true, datos: await r.json() };
      let det = 'HTTP ' + r.status;
      try { det = (await r.json()).detail || det; } catch (e) { /* sin cuerpo */ }
      const permanente = r.status >= 400 && r.status < 500 && r.status !== 408 && r.status !== 429;
      return { ok: false, permanente, error: det };
    } catch (e) {
      redOk = false;
      return { ok: false, permanente: false, error: 'sin conexión con el servidor' };
    } finally { clearTimeout(corte); }
  }

  async function sincronizar(manual) {
    if (sincronizando) return;
    sincronizando = true; ultimoIntento = Date.now();
    try {
      const items = (await todos()).filter((i) => i.estado === 'pendiente' || (manual && i.estado === 'error'))
        .sort((a, b) => a.creado.localeCompare(b.creado));
      for (const it of items) {
        it.estado = 'enviando'; await poner(it); await publicar();
        const r = await enviarItem(it);
        if (r.ok) {
          it.estado = 'enviado'; it.ultimo_error = '';
          if (it.tipo === 'registro') it.server = { estado: r.datos.estado || 'recibido' };
          else {
            const padre = (await todos()).find((x) => x.uuid === it.registro_id);
            if (padre) { padre.server = Object.assign({}, padre.server, { estado: 'procesando', puede_responder: false, respondido: true }); await poner(padre); }
          }
        } else if (r.permanente) {
          it.estado = 'error'; it.ultimo_error = r.error;
        } else {
          it.estado = 'pendiente'; it.intentos = (it.intentos || 0) + 1; it.ultimo_error = r.error;
          await poner(it);
          break;   // sin red: no tiene sentido probar con el resto ahora
        }
        await poner(it);
      }
    } finally { sincronizando = false; await publicar({ conectado: enLinea() }); }
  }

  async function consultarEstados() {
    const items = (await todos()).filter((i) => i.tipo === 'registro' && i.estado === 'enviado' &&
      (!i.server || ['recibido', 'procesando'].includes(i.server.estado)));
    for (const it of items) {
      try {
        const r = await fetch(api + '/api/registros/' + it.uuid, { cache: 'no-store' });
        if (r.status === 404) {
          // El servidor no lo tiene: se vuelve a mandar una vez (es idempotente); si sigue sin aparecer, queda en error.
          if (!it.reenviado) { it.reenviado = true; it.estado = 'pendiente'; it.server = null; }
          else { it.estado = 'error'; it.ultimo_error = 'el servidor no tiene este registro'; }
          await poner(it);
          continue;
        }
        if (!r.ok) continue;
        it.server = await r.json();
        await poner(it);
      } catch (e) { /* sin red: se vuelve a intentar en el próximo latido */ }
    }
    if (items.length) await publicar();
  }

  async function latido() {
    try {
      const its = await todos();
      if (its.some((i) => i.estado === 'pendiente') && !sincronizando && Date.now() - ultimoIntento > ESPERA_REINTENTO_MS) sincronizar();
      await consultarEstados();
    } catch (e) { /* ignorar */ }
    consultarServidor();
  }

  const alVolver = () => { redOk = true; publicar({ conectado: enLinea() }); sincronizar(); };
  const alCortar = () => { redOk = false; publicar({ conectado: false }); };
  const alVer = () => { if (!document.hidden) { sincronizar(); consultarServidor(); } };

  return {
    /** Arranca la cola: reintenta envíos y consulta estados. Llamar una vez al montar la pantalla. */
    async iniciar() {
      if (iniciado || typeof window === 'undefined') return;
      iniciado = true;
      try { for (const i of await todos()) if (i.estado === 'enviando') { i.estado = 'pendiente'; await poner(i); } } catch (e) { /* ignorar */ }
      window.addEventListener('online', alVolver); window.addEventListener('offline', alCortar);
      document.addEventListener('visibilitychange', alVer);
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
      timer = setInterval(latido, intervalo);
      await publicar({ conectado: enLinea() });
      consultarServidor(); sincronizar();
    },
    detener() {
      if (!iniciado) return;
      iniciado = false; clearInterval(timer);
      window.removeEventListener('online', alVolver); window.removeEventListener('offline', alCortar);
      document.removeEventListener('visibilitychange', alVer);
    },
    /** fn(estado) se llama cada vez que cambia algo. Devuelve la función para dejar de escuchar. */
    suscribir(fn) { oyentes.add(fn); return () => oyentes.delete(fn); },
    /** { listo, conectado, modo: {estructura, transcripcion}, registros: [...], pendientes } */
    estado() { return foto; },
    /** Guarda en el celular y dispara el envío. audio y foto son Blob. Devuelve el identificador. */
    async guardar(d) {
      const it = {
        uuid: nuevoId(), tipo: 'registro', creado: new Date().toISOString(), reportante: (d.reportante || '').trim(),
        texto: (d.texto || '').trim(), equipo: (d.equipo || '').trim().toUpperCase(), audio: d.audio || null,
        duracion: d.duracion || 0, foto: d.foto || null, estado: 'pendiente', intentos: 0, ultimo_error: '', server: null,
      };
      if (!it.audio && !it.texto) throw new Error('Falta el audio o el texto');
      await poner(it); await publicar(); sincronizar();
      return it.uuid;
    },
    /** Respuesta a la repregunta de un registro (con audio o con texto). */
    async responder(uuidRegistro, d) {
      const texto = (d.texto || '').trim();
      if (!d.audio && !texto) throw new Error('Falta el audio o el texto');
      await poner({ uuid: nuevoId(), tipo: 'respuesta', registro_id: uuidRegistro, creado: new Date().toISOString(), texto,
        audio: d.audio || null, estado: 'pendiente', intentos: 0, ultimo_error: '' });
      await publicar(); sincronizar();
    },
    /** Saca un registro (y su respuesta) de la lista del celular; no lo borra del servidor.
        Si algo no llegó al servidor (registro.sinEnviar), se pierde: la interfaz tiene que pedir confirmación
        y llamar quitar(uuid, { confirmado: true }); sin eso, rechaza. */
    async quitar(uuid, opciones) {
      const items = await todos();
      const it = items.find((i) => i.uuid === uuid);
      const r = items.find((i) => i.tipo === 'respuesta' && i.registro_id === uuid);
      const sinEnviar = !!it && (it.estado !== 'enviado' || (!!r && r.estado !== 'enviado'));
      if (sinEnviar && !(opciones && opciones.confirmado)) throw new Error('Este registro no llegó al servidor: confirmá antes de quitarlo');
      await sacar(uuid);
      if (r) await sacar(r.uuid);
      await publicar();
    },
    /** "Enviar ahora": reintenta también los que quedaron con error. */
    async sincronizar() { await sincronizar(true); await consultarEstados(); },
    /** Lista de equipos [{codigo, nombre, tipo, ubicacion}]. Sin señal devuelve la última guardada. */
    async equipos() {
      try {
        const r = await fetch(api + '/api/equipos', { cache: 'no-store' });
        if (r.ok) {
          const lista = (await r.json()).equipos || [];
          try { localStorage.setItem('obsex.equipos', JSON.stringify(lista)); } catch (e) { /* sin almacenamiento */ }
          return lista;
        }
      } catch (e) { /* sin conexión */ }
      try { return JSON.parse(localStorage.getItem('obsex.equipos') || '[]') || []; } catch (e) { return []; }
    },
    /** Informe de un equipo: { equipo, registrado, items: [{resumen, prioridad, urgente, estado, recibido}], totales, guardado }.
        guardado=true significa que no hubo conexión y se devuelve lo último visto. Devuelve null si no hay nada. */
    async informe(codigo) {
      const cod = String(codigo || '').trim().toUpperCase();
      try {
        const r = await fetch(api + '/api/equipos/' + encodeURIComponent(cod) + '/informe', { cache: 'no-store' });
        if (r.status === 404) return { equipo: { codigo: cod }, registrado: false, items: [], totales: {}, guardado: false };
        if (r.ok) {
          const inf = await r.json(); inf.guardado = false; inf.guardado_en = new Date().toISOString();
          try { localStorage.setItem('obsex.informe.' + cod, JSON.stringify(inf)); } catch (e) { /* sin almacenamiento */ }
          return inf;
        }
      } catch (e) { /* sin conexión */ }
      try { const v = JSON.parse(localStorage.getItem('obsex.informe.' + cod) || 'null'); if (v) v.guardado = true; return v; } catch (e) { return null; }
    },
  };
}

/** Grabador de voz. iniciar(onTick) pide el micrófono (necesita https); detener() devuelve { blob, seg } o null. */
export function crearGrabador(maxSeg = 90) {
  let rec = null, stream = null, trozos = [], t0 = 0, timer = null;
  const formato = () => (typeof MediaRecorder !== 'undefined' ? FORMATOS.find((f) => MediaRecorder.isTypeSupported(f)) : undefined);
  const liberar = () => { if (stream) stream.getTracks().forEach((t) => t.stop()); stream = null; };
  const g = {
    async iniciar(onTick, onCorteAutomatico) {
      if (!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) || typeof MediaRecorder === 'undefined') {
        throw new Error(window.isSecureContext ? 'Este navegador no puede grabar audio.' : 'Para grabar hace falta abrir la aplicación con https.');
      }
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const f = formato();
      rec = new MediaRecorder(stream, f ? { mimeType: f } : undefined);
      trozos = [];
      rec.ondataavailable = (e) => { if (e.data && e.data.size) trozos.push(e.data); };
      rec.start(1000);
      t0 = Date.now();
      timer = setInterval(() => {
        const s = (Date.now() - t0) / 1000;
        if (onTick) onTick(s);
        if (s >= maxSeg && onCorteAutomatico) onCorteAutomatico();
      }, 250);
    },
    detener() {
      return new Promise((ok) => {
        clearInterval(timer);
        const seg = (Date.now() - t0) / 1000;
        if (!rec || rec.state === 'inactive') { liberar(); ok(null); return; }
        rec.onstop = () => {
          const blob = new Blob(trozos, { type: rec.mimeType || formato() || 'audio/webm' });
          liberar();
          ok(blob.size < 1000 ? null : { blob, seg });
        };
        rec.stop();
      });
    },
    activo() { return !!rec && rec.state === 'recording'; },
  };
  return g;
}

/** Achica una foto a 1280 px de lado mayor y la pasa a JPEG, para que viaje liviana. */
export async function reducirFoto(archivo, max = 1280) {
  try {
    const bmp = await createImageBitmap(archivo, { imageOrientation: 'from-image' });
    const esc = Math.min(1, max / Math.max(bmp.width, bmp.height));
    const c = document.createElement('canvas');
    c.width = Math.round(bmp.width * esc); c.height = Math.round(bmp.height * esc);
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
    return await new Promise((ok) => c.toBlob((b) => ok(b || archivo), 'image/jpeg', 0.8));
  } catch (e) { return archivo; }
}
