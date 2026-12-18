'use strict';
/* ObseX, pantalla del celular.
   Con un equipo en contexto (QR /e/CODIGO o elegido en la lista) el registro queda ligado a ese equipo
   y aparecen dos pestañas más: el informe del equipo y su instructivo.
   Idea central: lo que la persona cuenta se guarda primero en el celular (IndexedDB) y recién después se envía.
   Si no hay señal, queda en la cola y se envía solo cuando vuelve. El envío es idempotente: cada registro
   tiene un identificador propio (uuid), así que reintentar nunca duplica. */

const $ = (id) => document.getElementById(id);
const FORMATOS = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
const MAX_SEG = 90;                // corte automático de la grabación
const INTERVALO_MS = 3000;         // latido: reintenta envíos y consulta estados
const ESPERA_REINTENTO_MS = 8000;  // entre reintentos de una cola con error de red

/* ---------------------------------------------------------------- utilidades */
const uuid = () => (window.crypto && crypto.randomUUID ? crypto.randomUUID()
  : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => { const r = (Math.random() * 16) | 0; return (c === 'x' ? r : (r & 3) | 8).toString(16); }));

function el(tag, props, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? '' : v);
  }
  for (const h of hijos.flat()) if (h != null && h !== false) n.append(h.nodeType ? h : document.createTextNode(h));
  return n;
}
const mmss = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
const hora = (iso) => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' });
let _toast;
function toast(msg) {
  const t = $('toast'); t.textContent = msg; t.hidden = false;
  clearTimeout(_toast); _toast = setTimeout(() => { t.hidden = true; }, 3200);
}
const extension = (tipo) => (tipo || '').includes('mp4') ? 'm4a' : (tipo || '').includes('ogg') ? 'ogg' : 'webm';

/* ---------------------------------------------------------------- cola local (IndexedDB) */
let _db;
function abrirDB() {
  if (_db) return _db;
  _db = new Promise((ok, mal) => {
    const r = indexedDB.open('obsex', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('cola', { keyPath: 'uuid' });
    r.onsuccess = () => ok(r.result);
    r.onerror = () => mal(r.error);
  });
  return _db;
}
async function tx(modo, fn) {
  const d = await abrirDB();
  return new Promise((ok, mal) => {
    const t = d.transaction('cola', modo);
    const req = fn(t.objectStore('cola'));
    t.oncomplete = () => ok(req && req.result);
    t.onerror = () => mal(t.error);
    t.onabort = () => mal(t.error);
  });
}
const guardar = (it) => tx('readwrite', (s) => s.put(it));
const todos = () => tx('readonly', (s) => s.getAll());
const borrar = (u) => tx('readwrite', (s) => s.delete(u));

/* ---------------------------------------------------------------- red */
let redOk = navigator.onLine;
function pintarRed() {
  const on = navigator.onLine && redOk;
  const c = $('red');
  c.textContent = on ? 'Conectado' : 'Sin conexión: queda guardado';
  c.className = 'chip red ' + (on ? 'on' : 'off');
}
addEventListener('online', () => { redOk = true; pintarRed(); sincronizar(); });
addEventListener('offline', () => { redOk = false; pintarRed(); });

async function consultarServidor() {
  try {
    const r = await fetch('/api/estado', { cache: 'no-store' });
    const e = await r.json();
    redOk = true;
    const av = [];
    if (e.modo_estructura === 'simulado') av.push('la IA que ordena el relato es una simulación con reglas simples, no un modelo');
    if (e.modo_transcripcion === 'simulado') av.push('no hay transcripción de audio: escribí el relato');
    const m = $('modo');
    m.hidden = !av.length;
    m.textContent = av.length ? 'Modo de prueba: ' + av.join('; ') + '.' : '';
    fijarTranscripcion(e.modo_transcripcion !== 'real');
  } catch (e) { redOk = false; }
  pintarRed();
}

/* Sin transcripción (modo de prueba sin clave de voz) la voz no se pasa a texto: se ofrece escribir primero y la
   repregunta se contesta escribiendo. Se recuerda el último modo conocido para que, sin señal, la pantalla abra igual;
   si nunca se supo, se queda en voz como siempre. Grabar sigue disponible: el audio se guarda y lo escucha el revisor. */
let sinTranscripcion = false;
try { sinTranscripcion = localStorage.getItem('obsex.transcripcion') === 'simulado'; } catch (e) { /* sin almacenamiento */ }
const entradaInicial = () => (sinTranscripcion ? 'texto' : 'voz');
function fijarTranscripcion(sin) {
  if (sin === sinTranscripcion) return;
  sinTranscripcion = sin;
  try { localStorage.setItem('obsex.transcripcion', sin ? 'simulado' : 'real'); } catch (e) { /* sin almacenamiento */ }
  // solo se cambia la vista si la persona todavía no empezó nada
  if (!nuevo.audio && !nuevo.grabando && !nuevo.vozElegida && !$('texto').value.trim()) nuevo.entrada = entradaInicial();
  pintarCaptura(); pintar();
}

/* ---------------------------------------------------------------- grabación */
const grabador = {
  rec: null, stream: null, trozos: [], t0: 0, timer: null, onTick: null, onAuto: null,
  formato() { return window.MediaRecorder ? FORMATOS.find((f) => MediaRecorder.isTypeSupported(f)) : undefined; },
  async iniciar(onTick, onAuto) {
    if (!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) || !window.MediaRecorder) {
      throw new Error(window.isSecureContext ? 'Este navegador no puede grabar audio.' : 'Para grabar hace falta abrir la aplicación con https.');
    }
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const f = this.formato();
    this.rec = new MediaRecorder(this.stream, f ? { mimeType: f } : undefined);
    this.trozos = []; this.onTick = onTick; this.onAuto = onAuto;
    this.rec.ondataavailable = (e) => { if (e.data && e.data.size) this.trozos.push(e.data); };
    this.rec.start(1000);
    this.t0 = Date.now();
    this.timer = setInterval(() => {
      const s = (Date.now() - this.t0) / 1000;
      if (this.onTick) this.onTick(s);
      if (s >= MAX_SEG && this.onAuto) this.onAuto();
    }, 250);
  },
  detener() {
    return new Promise((ok) => {
      clearInterval(this.timer);
      const seg = (Date.now() - this.t0) / 1000;
      if (!this.rec || this.rec.state === 'inactive') { this.liberar(); ok(null); return; }
      this.rec.onstop = () => {
        const tipo = this.rec.mimeType || this.formato() || 'audio/webm';
        const blob = new Blob(this.trozos, { type: tipo });
        this.liberar();
        ok({ blob, seg });
      };
      this.rec.stop();
    });
  },
  liberar() { if (this.stream) this.stream.getTracks().forEach((t) => t.stop()); this.stream = null; },
  activo() { return !!this.rec && this.rec.state === 'recording'; },
};

/* ---------------------------------------------------------------- foto */
async function reducirFoto(file) {
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
    const esc = Math.min(1, 1280 / Math.max(bmp.width, bmp.height));
    const c = document.createElement('canvas');
    c.width = Math.round(bmp.width * esc); c.height = Math.round(bmp.height * esc);
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
    return await new Promise((ok) => c.toBlob((b) => ok(b || file), 'image/jpeg', 0.8));
  } catch (e) { return file; }
}

/* ---------------------------------------------------------------- captura nueva */
let sinFirma = false;   // con ingreso configurado y "Registrar sin entrar": el registro sale sin nombre ni sesión
const nuevo = { entrada: entradaInicial(), vozElegida: false, audio: null, foto: null, urlAudio: null, urlFoto: null, grabando: false };

function pintarCaptura() {
  const hayAudio = !!nuevo.audio;
  $('vista-voz').hidden = nuevo.entrada !== 'voz' || hayAudio;
  $('vista-texto').hidden = nuevo.entrada !== 'texto';
  $('vista-listo').hidden = !hayAudio;
  const hayTexto = nuevo.entrada === 'texto' && $('texto').value.trim().length > 0;
  $('acciones').hidden = !(hayAudio || hayTexto);
  $('miniatura').hidden = !nuevo.foto;
  $('btn-quitar-foto').hidden = !nuevo.foto;
  $('btn-foto').textContent = nuevo.foto ? 'Cambiar foto' : 'Agregar foto';
  $('bajada').textContent = sinTranscripcion ? 'Escribí qué viste. Queda guardado aunque no haya señal.' : 'Contalo con la voz. Queda guardado aunque no haya señal.';
  $('btn-voz').textContent = sinTranscripcion ? 'Grabar con voz igual (no se pasa a texto)' : 'Volver a grabar con voz';
  $('ayuda').textContent = sinTranscripcion ? 'En modo de prueba la voz no se pasa a texto: queda el audio para que lo escuche el revisor.' : 'Contá qué viste, dónde y si hay gente cerca.';
}

async function alternarGrabacion() {
  const b = $('btn-grabar');
  $('aviso-mic').hidden = true;
  if (!nuevo.grabando) {
    try {
      await grabador.iniciar((s) => { $('txt-grabar').textContent = mmss(s); }, terminarGrabacion);
    } catch (e) {
      const nombre = e && e.name;
      $('aviso-mic').textContent = nombre === 'NotAllowedError' ? 'No hay permiso para el micrófono. Podés escribir el relato.' : (e.message || 'No se pudo grabar.') + ' Podés escribir el relato.';
      $('aviso-mic').hidden = false;
      return;
    }
    nuevo.grabando = true;
    b.classList.add('grabando'); b.setAttribute('aria-label', 'Terminar grabación');
    // Mientras estilos.css no lo resuelva solo (la regla de reduced-motion queda antes que la del latido), se apaga acá.
    if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) b.style.animation = 'none';
    $('ayuda').textContent = 'Grabando. Tocá otra vez para terminar.';
    $('txt-grabar').textContent = '0:00';
  } else {
    terminarGrabacion();
  }
}
async function terminarGrabacion() {
  if (!nuevo.grabando) return;
  nuevo.grabando = false;
  const b = $('btn-grabar');
  b.classList.remove('grabando'); b.setAttribute('aria-label', 'Grabar relato'); b.style.animation = '';
  $('txt-grabar').textContent = 'Grabar';
  $('ayuda').textContent = textoAyuda();
  const r = await grabador.detener();
  if (!r || r.blob.size < 1000) { toast('No se escuchó nada. Probá de nuevo.'); return; }
  nuevo.audio = r;
  if (nuevo.urlAudio) URL.revokeObjectURL(nuevo.urlAudio);
  nuevo.urlAudio = URL.createObjectURL(r.blob);
  $('audio-previo').src = nuevo.urlAudio;
  $('dur').textContent = '(' + mmss(r.seg) + ')';
  pintarCaptura();
}
function descartarAudio() {
  nuevo.audio = null;
  if (nuevo.urlAudio) { URL.revokeObjectURL(nuevo.urlAudio); nuevo.urlAudio = null; }
  $('audio-previo').removeAttribute('src');
  pintarCaptura();
}

async function elegirFoto() {
  const f = $('foto').files[0];
  $('foto').value = '';
  if (!f) return;
  nuevo.foto = await reducirFoto(f);
  if (nuevo.urlFoto) URL.revokeObjectURL(nuevo.urlFoto);
  nuevo.urlFoto = URL.createObjectURL(nuevo.foto);
  $('miniatura').src = nuevo.urlFoto;
  pintarCaptura();
}
function quitarFoto() {
  nuevo.foto = null;
  if (nuevo.urlFoto) { URL.revokeObjectURL(nuevo.urlFoto); nuevo.urlFoto = null; }
  pintarCaptura();
}

async function guardarYEnviar() {
  const texto = nuevo.entrada === 'texto' ? $('texto').value.trim() : '';
  if (!nuevo.audio && !texto) return;
  const nombre = sinFirma ? '' : $('reportante').value.trim();
  if (!sinFirma) { try { localStorage.setItem('obsex.nombre', nombre); } catch (e) { /* sin almacenamiento: no pasa nada */ } }
  const it = {
    uuid: uuid(), tipo: 'registro', creado: new Date().toISOString(), reportante: nombre, texto, equipo: eq.codigo || '',
    audio: nuevo.audio ? nuevo.audio.blob : null, duracion: nuevo.audio ? nuevo.audio.seg : 0, foto: nuevo.foto,
    estado: 'pendiente', intentos: 0, ultimo_error: '', server: null, sinFirma,
  };
  try { await guardar(it); }
  catch (e) { toast('No se pudo guardar en este navegador.'); $('aviso-mic').textContent = 'No se pudo guardar en el celular: ' + (e && e.message ? e.message : e); $('aviso-mic').hidden = false; return; }
  toast('Guardado en el celular');
  descartarAudio(); quitarFoto(); $('texto').value = '';
  nuevo.entrada = entradaInicial(); nuevo.vozElegida = false;
  pintarCaptura(); pintar();
  sincronizar();
}

/* ---------------------------------------------------------------- envío (cola) */
let sincronizando = false;
let ultimoIntento = 0;

async function enviarItem(it) {
  const fd = new FormData();
  let url;
  if (it.tipo === 'registro') {
    url = '/api/registros';
    fd.append('id', it.uuid); fd.append('creado', it.creado); fd.append('reportante', it.reportante || ''); fd.append('texto', it.texto || '');
    fd.append('equipo', it.equipo || '');
    if (it.audio) fd.append('audio', it.audio, 'audio.' + extension(it.audio.type));
    if (it.foto) fd.append('foto', it.foto, 'foto.jpg');
  } else {
    url = '/api/registros/' + it.registro_id + '/respuesta';
    fd.append('resp_id', it.uuid); fd.append('texto', it.texto || '');
    if (it.audio) fd.append('audio', it.audio, 'respuesta.' + extension(it.audio.type));
  }
  const ctl = new AbortController();
  const corte = setTimeout(() => ctl.abort(), 60000);
  try {
    // Lo registrado sin entrar se manda sin la sesión: si después alguien inicia sesión en el celular, no queda a su nombre.
    const r = await fetch(url, { method: 'POST', body: fd, signal: ctl.signal, credentials: it.sinFirma ? 'omit' : 'same-origin' });
    redOk = true;
    if (r.ok) return { ok: true, datos: await r.json() };
    let det = 'HTTP ' + r.status;
    try { det = (await r.json()).detail || det; } catch (e) { /* sin cuerpo */ }
    // Errores que reintentar no arregla (datos inválidos, ya revisado): no se reintentan solos.
    if (r.status >= 400 && r.status < 500 && r.status !== 408 && r.status !== 429) return { ok: false, permanente: true, error: det };
    return { ok: false, permanente: false, error: det };
  } catch (e) {
    redOk = false;
    return { ok: false, permanente: false, error: 'sin conexión con el servidor' };
  } finally { clearTimeout(corte); }
}

async function sincronizar(manual) {
  if (sincronizando) return;
  sincronizando = true;
  ultimoIntento = Date.now();
  try {
    const items = (await todos())
      .filter((i) => i.estado === 'pendiente' || (manual && i.estado === 'error'))
      .sort((a, b) => a.creado.localeCompare(b.creado));
    for (const it of items) {
      it.estado = 'enviando'; await guardar(it); pintar();
      const r = await enviarItem(it);
      if (r.ok) {
        it.estado = 'enviado'; it.ultimo_error = '';
        if (it.tipo === 'registro') it.server = { estado: r.datos.estado || 'recibido' };
        else {
          // la respuesta ya llegó: el registro original vuelve a procesarse
          const padre = (await todos()).find((x) => x.uuid === it.registro_id);
          if (padre) { padre.server = Object.assign({}, padre.server, { estado: 'procesando', puede_responder: false, respondido: true }); await guardar(padre); }
        }
      } else if (r.permanente) {
        it.estado = 'error'; it.ultimo_error = r.error;
      } else {
        it.estado = 'pendiente'; it.intentos = (it.intentos || 0) + 1; it.ultimo_error = r.error;
        await guardar(it); pintar();
        break;   // sin red: no tiene sentido probar con el resto ahora
      }
      await guardar(it);
    }
  } finally { sincronizando = false; pintarRed(); pintar(); }
}

async function consultarEstados() {
  const items = (await todos()).filter((i) => i.tipo === 'registro' && i.estado === 'enviado' &&
    (!i.server || ['recibido', 'procesando'].includes(i.server.estado)));
  for (const it of items) {
    try {
      const r = await fetch('/api/registros/' + it.uuid, { cache: 'no-store' });
      if (r.status === 404) {
        // El servidor no lo tiene (por ejemplo, se reinició con otra carpeta de datos). El envío es idempotente:
        // se vuelve a mandar una vez; si sigue sin aparecer, queda a la vista para que la persona decida.
        if (!it.reenviado) { it.reenviado = true; it.estado = 'pendiente'; it.server = null; }
        else { it.estado = 'error'; it.ultimo_error = 'el servidor no tiene este registro'; }
        await guardar(it);
        continue;
      }
      if (!r.ok) continue;
      it.server = await r.json();
      await guardar(it);
    } catch (e) { /* sin red: se vuelve a intentar en el próximo latido */ }
  }
  if (items.length) pintar();
}

/* ---------------------------------------------------------------- respuesta a la repregunta */
const resp = { para: null, grabando: false, texto: '' };

async function responderConVoz(it) {
  if (!resp.grabando) {
    try { await grabador.iniciar(null, () => cerrarRespuesta(it)); }
    catch (e) { toast('No se pudo grabar. Escribí la respuesta.'); resp.para = it.uuid; resp.escribir = true; pintar(); return; }
    resp.grabando = true; resp.para = it.uuid; pintar();
  } else {
    await cerrarRespuesta(it);
  }
}
async function cerrarRespuesta(it) {
  if (!resp.grabando) return;
  resp.grabando = false;
  const r = await grabador.detener();
  resp.para = null;
  if (!r || r.blob.size < 1000) { toast('No se escuchó nada. Probá de nuevo.'); pintar(); return; }
  await encolarRespuesta(it, r.blob, '');
}
async function encolarRespuesta(padre, blob, texto) {
  const it = { uuid: uuid(), tipo: 'respuesta', registro_id: padre.uuid, creado: new Date().toISOString(), texto,
    audio: blob, estado: 'pendiente', intentos: 0, ultimo_error: '' };
  await guardar(it);
  padre.respuesta_uuid = it.uuid;
  await guardar(padre);
  resp.escribir = false; resp.texto = '';
  toast('Respuesta guardada');
  pintar(); sincronizar();
}

/* ---------------------------------------------------------------- lista */
function estadoTexto(it, respuesta) {
  if (it.estado === 'pendiente') return 'Guardado en el celular. Se envía solo cuando haya conexión.';
  if (it.estado === 'enviando') return 'Enviando…';
  if (it.estado === 'error') return 'No se pudo enviar: ' + it.ultimo_error;
  const s = it.server || {};
  if (respuesta && respuesta.estado === 'error') return 'La respuesta no se pudo enviar: ' + respuesta.ultimo_error;
  if (respuesta && respuesta.estado !== 'enviado') return 'Respuesta guardada en el celular. Se envía cuando haya conexión.';
  if (!s.estado || s.estado === 'recibido' || s.estado === 'procesando') return 'Recibido. Se está ordenando…';
  if (s.estado === 'a_mano') return 'Recibido. No se pudo ordenar solo: va al revisor para completarlo a mano.';
  if (s.estado === 'listo' && (!s.observaciones || !s.observaciones.length)) return 'Recibido. No se detectó ninguna condición en el relato.';
  return 'Enviado y ordenado.';
}

function tarjeta(it, respuestas) {
  const respuesta = respuestas[it.uuid];
  const respuestaError = !!respuesta && respuesta.estado === 'error';
  const atencion = it.estado === 'error' || respuestaError;   // no se reintenta solo: lo tiene que ver la persona
  const s = it.server || {};
  const obs = s.observaciones || [];
  const urgente = obs.some((o) => o.urgente);
  const hijos = [
    el('div', { class: 'linea' }, el('span', {}, hora(it.creado) + (it.equipo ? ' · ' + it.equipo : '') + (it.audio ? ' · voz ' + mmss(it.duracion || 0) : ' · texto') + (it.foto ? ' · con foto' : '')),
      el('span', {}, s.modo === 'simulado' ? el('span', { class: 'chip simulado' }, 'simulado') : null)),
    el('p', { class: 'estado' }, atencion ? el('strong', { class: 'atencion' }, 'Requiere atención. ') : null, estadoTexto(it, respuesta)),
  ];
  if (urgente) {
    const u = obs.find((o) => o.urgente);
    hijos.push(el('div', { class: 'avisar' }, 'Avisar ya por radio o teléfono. ', el('span', { style: 'font-weight:400' }, u.motivo.replace(/^avisar ya\.?\s*/i, ''))));
  }
  obs.forEach((o) => hijos.push(el('div', { class: 'obs' },
    el('p', {}, el('span', { class: 'chip ' + o.prioridad }, 'Prioridad ' + o.prioridad), ' ', o.estado_revision !== 'pendiente' ? el('span', { class: 'chip neutro' }, o.estado_revision) : null),
    el('p', { style: 'font-weight:600' }, o.resumen),
    o.lugar ? el('p', { class: 'suave' }, 'Lugar: ' + o.lugar) : null,
    el('p', { class: 'suave' }, o.motivo))));
  if (s.estado === 'listo' && s.error) hijos.push(el('p', { class: 'pie-reg' }, s.error));
  // repregunta
  if (s.puede_responder && s.preguntas && s.preguntas.length && !respuesta) {
    const grabandoEsta = resp.grabando && resp.para === it.uuid;
    const escribiendoEsta = resp.escribir && resp.para === it.uuid;
    const soloTexto = sinTranscripcion && !grabandoEsta;   // sin transcripción, una respuesta con voz no llegaría como texto
    const area = el('textarea', { rows: '2', placeholder: 'Tu respuesta', 'aria-label': 'Tu respuesta', oninput: (e) => { resp.para = it.uuid; resp.texto = e.target.value; } });
    area.value = resp.para === it.uuid ? resp.texto : '';
    const enviarTexto = () => { if (resp.para === it.uuid && resp.texto.trim()) encolarRespuesta(it, null, resp.texto.trim()); };
    hijos.push(el('div', { class: 'pregunta' },
      el('p', {}, 'Falta un dato: ' + s.preguntas[0]),
      soloTexto ? null : el('div', { class: 'fila' },
        el('button', { class: 'secundario', type: 'button', onclick: () => responderConVoz(it) }, grabandoEsta ? 'Terminar respuesta' : 'Responder con voz'),
        grabandoEsta ? null : el('button', { class: 'enlace', type: 'button', onclick: () => { resp.para = it.uuid; resp.escribir = !escribiendoEsta; pintar(); } }, 'Escribir')),
      soloTexto || escribiendoEsta ? [area, el('button', { class: 'secundario', type: 'button', style: 'margin-top:8px', onclick: enviarTexto }, 'Enviar respuesta')] : null));
  }
  const botones = [];
  if (it.estado === 'error') botones.push(el('button', { class: 'enlace', type: 'button', onclick: () => { it.estado = 'pendiente'; guardar(it).then(() => sincronizar(true)); } }, 'Reintentar'));
  if (respuestaError) botones.push(el('button', { class: 'enlace', type: 'button', onclick: () => { respuesta.estado = 'pendiente'; guardar(respuesta).then(() => sincronizar(true)); } }, 'Reintentar respuesta'));
  if (it.estado === 'enviado' || it.estado === 'error') botones.push(el('button', { class: 'enlace', type: 'button', onclick: () => quitar(it, respuesta) }, 'Quitar de la lista'));
  if (botones.length) hijos.push(el('div', {}, botones));
  return el('div', { class: 'reg' + (urgente ? ' urgente' : '') }, hijos);
}

// Quitar solo saca el registro de este celular. Si algo no llegó al servidor, se pierde: se pide confirmación.
async function quitar(it, respuesta) {
  const sinEnviar = it.estado !== 'enviado' || (respuesta && respuesta.estado !== 'enviado');
  if (sinEnviar && !window.confirm('Esto todavía no llegó al servidor. Si lo quitás, se pierde. ¿Quitarlo igual?')) return;
  await borrar(it.uuid);
  if (respuesta) await borrar(respuesta.uuid);
  pintar();
}

async function pintar() {
  let items;
  try { items = await todos(); } catch (e) { return; }
  const respuestas = {};
  items.filter((i) => i.tipo === 'respuesta').forEach((r) => { respuestas[r.registro_id] = r; });
  const regs = items.filter((i) => i.tipo === 'registro').sort((a, b) => b.creado.localeCompare(a.creado));
  const lista = $('lista');
  const activo = document.activeElement;
  if (activo && activo.tagName === 'TEXTAREA' && lista.contains(activo)) return;   // no pisar lo que se está escribiendo
  lista.replaceChildren(...(regs.length ? regs.map((r) => tarjeta(r, respuestas)) : [el('p', { class: 'suave vacio' }, 'Todavía no hay registros en este celular.')]));
  const pend = items.filter((i) => i.estado === 'pendiente' || i.estado === 'enviando').length;
  $('cuenta').textContent = pend ? '(' + pend + ' sin enviar)' : '';
}

/* ---------------------------------------------------------------- equipos (QR), informe e instructivo */
const eq = { codigo: '', lista: [], tab: 'registrar' };
const RUTA_EQ = /^\/e\/([A-Za-z0-9_-]{1,24})\/?$/;
const fecha = (iso) => new Date(iso).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

function leerRuta() { const m = location.pathname.match(RUTA_EQ); eq.codigo = m ? m[1].toUpperCase() : ''; }
function equipoActual() {
  if (!eq.codigo) return null;
  return eq.lista.find((e) => e.codigo === eq.codigo) || { codigo: eq.codigo, nombre: 'Equipo ' + eq.codigo, tipo: null, ubicacion: '', desconocido: true };
}
function cargarEquiposGuardados() { try { eq.lista = JSON.parse(localStorage.getItem('obsex.equipos') || '[]') || []; } catch (e) { eq.lista = []; } }
async function refrescarEquipos() {
  try {
    const r = await fetch('/api/equipos', { cache: 'no-store' });
    if (!r.ok) return;
    const nueva = (await r.json()).equipos || [];
    if (JSON.stringify(nueva) === JSON.stringify(eq.lista)) return;
    eq.lista = nueva;
    try { localStorage.setItem('obsex.equipos', JSON.stringify(eq.lista)); } catch (e) { /* sin almacenamiento */ }
    pintarEquipo();
  } catch (e) { /* sin conexión: queda la lista guardada en el celular */ }
}
function elegirEquipo(codigo, tab) {
  eq.codigo = (codigo || '').toUpperCase();
  eq.tab = tab || 'registrar';
  try { history.replaceState(null, '', eq.codigo ? '/e/' + encodeURIComponent(eq.codigo) : '/'); } catch (e) { /* no importa */ }
  pintarEquipo();
}
function irATab(t) { eq.tab = t; pintarEquipo(); }

function pintarEquipo() {
  const e = equipoActual();
  const sel = $('equipo');
  const opcion = (x) => el('option', { value: x.codigo }, x.codigo + ' · ' + x.nombre + (x.fuera_servicio ? ' (fuera de servicio)' : ''));
  const vehiculos = eq.lista.filter((x) => x.clase === 'vehiculo'), equipos = eq.lista.filter((x) => x.clase !== 'vehiculo');
  const ops = [el('option', { value: '' }, 'Sin equipo ni vehículo')].concat(vehiculos.length
    ? [el('optgroup', { label: 'Equipos' }, equipos.map(opcion)), el('optgroup', { label: 'Vehículos' }, vehiculos.map(opcion))]
    : equipos.map(opcion));
  if (e && e.desconocido) ops.push(el('option', { value: e.codigo }, e.codigo + ' (sin datos en este celular)'));
  sel.replaceChildren(...ops); sel.value = eq.codigo;
  $('equipo-cab').hidden = !e;
  if (!e) eq.tab = 'registrar';
  if (e) {
    $('eq-codigo').textContent = e.codigo;
    $('eq-nombre').textContent = e.nombre;
    // fuera de servicio lo decide una persona en la PC; acá solo se avisa (y se puede registrar igual)
    $('eq-ubic').textContent = e.desconocido ? 'No figura en la lista guardada en este celular. Igual podés registrar.'
      : [e.fuera_servicio ? 'Fuera de servicio: no usar hasta repararlo' : '', e.ubicacion || ''].filter(Boolean).join(' · ');
  }
  document.querySelectorAll('#eq-tabs button').forEach((b) => b.classList.toggle('act', b.dataset.t === eq.tab));
  $('tab-registrar').hidden = eq.tab !== 'registrar';
  $('tab-informe').hidden = eq.tab !== 'informe';
  $('tab-instructivo').hidden = eq.tab !== 'instructivo';
  $('ayuda').textContent = nuevo.grabando ? 'Grabando. Tocá otra vez para terminar.' : textoAyuda();
  if (eq.tab === 'informe') cargarInforme();
  if (eq.tab === 'instructivo') pintarInstructivo(); else if (holo) holo.detener();
}
function textoAyuda() { return eq.codigo ? 'Contá qué viste en ' + eq.codigo + ' y si hay gente cerca.' : 'Contá qué viste, dónde y si hay gente cerca.'; }

const ESTADO_INF = { en_revision: 'En revisión', revisada: 'Revisada, abierta', resuelta: 'Resuelta' };
async function cargarInforme() {
  const cod = eq.codigo;
  if (!cod) return;
  let inf = null, guardado = false;
  try {
    const r = await fetch('/api/equipos/' + encodeURIComponent(cod) + '/informe', { cache: 'no-store' });
    if (r.status === 404) inf = { items: [], totales: {}, registrado: false };
    else if (r.ok) {
      inf = await r.json(); inf.guardado_en = new Date().toISOString();
      try { localStorage.setItem('obsex.informe.' + cod, JSON.stringify(inf)); } catch (e) { /* sin almacenamiento */ }
    }
  } catch (e) { /* sin conexión */ }
  if (!inf) { try { inf = JSON.parse(localStorage.getItem('obsex.informe.' + cod) || 'null'); guardado = !!inf; } catch (e) { inf = null; } }
  if (cod !== eq.codigo || eq.tab !== 'informe') return;
  let propios = 0;
  try { propios = (await todos()).filter((i) => i.tipo === 'registro' && i.equipo === cod && i.estado !== 'enviado').length; } catch (e) { /* ignorar */ }
  pintarInforme(inf, guardado, propios);
}
let firmaInforme = '';
function pintarInforme(inf, guardado, propios) {
  const firma = JSON.stringify([inf && inf.items, inf && inf.totales, guardado, propios, eq.codigo]);
  if (firma === firmaInforme && $('informe').childElementCount) return;
  firmaInforme = firma;
  // Informe del QR: lo ve cualquiera que escanee. Solo resumen, prioridad, estado y fecha; ningún nombre de persona,
  // aunque la API llegara a mandar uno (mismo criterio que app/main.py y tests/prueba_api.py).
  const deQue = (equipoActual() || {}).clase === 'vehiculo' ? 'este vehículo' : 'este equipo';
  const hijos = [el('h2', {}, 'Condiciones registradas en ' + deQue)];
  if (propios) hijos.push(el('p', { class: 'pie-reg' }, 'Tenés ' + propios + (propios === 1 ? ' registro' : ' registros') + ' de este equipo en el celular, sin enviar.'));
  if (!inf) {
    hijos.push(el('p', { class: 'suave' }, 'Sin conexión. El informe se ve cuando haya señal.'));
  } else {
    const t = inf.totales || {};
    if (guardado) hijos.push(el('p', { class: 'pie-reg' }, 'Sin conexión: se muestra lo guardado a las ' + hora(inf.guardado_en) + '.'));
    if (t.urgentes_abiertas) hijos.push(el('div', { class: 'avisar' }, 'Hay una condición de peligro inmediato abierta en ' + deQue + '.'));
    hijos.push(el('p', { class: 'totales' },
      el('span', { class: 'chip' }, (t.abiertas || 0) + (t.abiertas === 1 ? ' abierta' : ' abiertas')), ' ',
      el('span', { class: 'chip neutro' }, (t.en_revision || 0) + ' en revisión'), ' ',
      el('span', { class: 'chip neutro' }, (t.resueltas || 0) + (t.resueltas === 1 ? ' resuelta' : ' resueltas'))));
    if (!inf.items.length) hijos.push(el('p', { class: 'suave' }, 'No hay condiciones registradas en ' + deQue + '.'));
    inf.items.forEach((it) => hijos.push(el('div', { class: 'obs' + (it.estado === 'resuelta' ? ' resuelta' : '') },
      el('p', {}, it.urgente && it.estado !== 'resuelta' ? [el('span', { class: 'chip urgente' }, 'AVISAR YA'), ' '] : null,
        el('span', { class: 'chip ' + it.prioridad }, 'Prioridad ' + it.prioridad), ' ', el('span', { class: 'chip neutro' }, ESTADO_INF[it.estado] || it.estado)),
      el('p', { style: 'font-weight:600' }, it.resumen),
      el('p', { class: 'suave' }, 'Registrada el ' + fecha(it.recibido)))));
  }
  hijos.push(el('button', { class: 'primario', type: 'button', onclick: () => { irATab('registrar'); window.scrollTo(0, 0); } }, 'Registrar una condición'));
  $('informe').replaceChildren(...hijos.flat().filter(Boolean));
}

let holo = null, holoClave = null, pasoSel = 0;
function pintarInstructivo() {
  const H = window.ObsexHolograma, e = equipoActual();
  if (!H || !e) return;
  const clave = e.clase === 'vehiculo' ? 'vehiculo' : (e.tipo && H.INSTRUCTIVOS[e.tipo] ? e.tipo : 'generico');
  const def = H.INSTRUCTIVOS[clave];
  if (holoClave !== clave) { if (holo) holo.detener(); holo = null; holoClave = clave; pasoSel = 0; }
  $('holo-caja').hidden = !def.modelo;
  if (def.modelo) {
    if (!holo) holo = H.crear($('holo'), def, (i) => { const k = def.pasos.findIndex((p) => p.punto === i); if (k >= 0) { pasoSel = k; pintarPasos(def); } });
    holo.iniciar();
  }
  $('nota-inst').textContent = (def.modelo || clave === 'vehiculo' ? '' : 'Este equipo todavía no tiene modelo 3D cargado. ') + H.NOTA;
  pintarPasos(def);
}
function pintarPasos(def) {
  $('pasos').replaceChildren(...def.pasos.map((p, i) => el('button', { type: 'button', class: 'paso' + (i === pasoSel ? ' act' : ''), onclick: () => { pasoSel = i; pintarPasos(def); } },
    el('span', { class: 'num' }, def.modelo ? (p.punto == null ? 'i' : String(p.punto + 1)) : String(i + 1)), p.titulo)));
  const p = def.pasos[pasoSel];
  $('paso-detalle').replaceChildren(el('h2', {}, p.titulo), el('p', {}, p.texto),
    el('button', { class: 'secundario', type: 'button', onclick: () => { irATab('registrar'); window.scrollTo(0, 0); } }, ((equipoActual() || {}).clase === 'vehiculo' ? 'Reportar una falla de este vehículo' : 'Registrar una condición de este equipo')));
  if (holo && def.modelo) holo.seleccionar(p.partes, p.punto);
}

/* ---------------------------------------------------------------- arranque */
function latido() {
  todos().then((its) => {
    const hayPend = its.some((i) => i.estado === 'pendiente');
    if (hayPend && !sincronizando && Date.now() - ultimoIntento > ESPERA_REINTENTO_MS) sincronizar();
    consultarEstados();
  }).catch(() => {});
  consultarServidor();
  if (eq.tab === 'informe' && !document.hidden) cargarInforme();
}

function iniciar() {
  $('btn-grabar').addEventListener('click', alternarGrabacion);
  $('btn-escribir').addEventListener('click', async () => {
    if (nuevo.grabando) await terminarGrabacion();   // no dejar el micrófono abierto: lo grabado hasta acá se conserva
    nuevo.entrada = 'texto'; pintarCaptura(); $('texto').focus();
  });
  $('btn-voz').addEventListener('click', () => { nuevo.entrada = 'voz'; nuevo.vozElegida = true; pintarCaptura(); });
  $('texto').addEventListener('input', pintarCaptura);
  $('btn-regrabar').addEventListener('click', descartarAudio);
  $('btn-foto').addEventListener('click', () => $('foto').click());
  $('foto').addEventListener('change', elegirFoto);
  $('btn-quitar-foto').addEventListener('click', quitarFoto);
  $('btn-enviar').addEventListener('click', guardarYEnviar);
  $('btn-sync').addEventListener('click', () => { sincronizar(true); consultarEstados(); });
  try { $('reportante').value = localStorage.getItem('obsex.nombre') || ''; } catch (e) { /* ignorar */ }
  const saludar = () => { const n = $('reportante').value.trim(); $('saludo').textContent = n ? 'Hola, ' + n : 'Hola'; };
  $('reportante').addEventListener('input', saludar); saludar();
  // inicio de sesión: si está configurado, la pantalla de ingreso aparece primero, pero se puede "Registrar sin entrar"
  $('btn-salir').addEventListener('click', async () => { await window.ObsexAcceso.salir(); location.reload(); });
  const conSesion = (s) => {
    sinFirma = false; $('btn-entrar').hidden = true;
    $('reportante').value = s.nombre; $('fila-nombre').hidden = true; $('btn-salir').hidden = false; saludar();
  };
  const sinSesion = () => {   // sin entrar el registro no lleva nombre: no se usa el que haya quedado guardado en el celular
    sinFirma = true; $('reportante').value = ''; $('fila-nombre').hidden = true; $('btn-entrar').hidden = false; saludar();
  };
  const pedirIngreso = () => window.ObsexAcceso.exigir({ permitirSinEntrar: true }).then((s) => {
    if (!s) return;
    if (s.sinEntrar) sinSesion(); else conSesion(s);
  }).catch(() => {});
  $('btn-entrar').addEventListener('click', () => { window.ObsexAcceso.olvidarSinEntrar(); pedirIngreso(); });
  if (window.ObsexAcceso) pedirIngreso();
  pintarCaptura(); pintarRed();
  leerRuta(); cargarEquiposGuardados(); pintarEquipo(); refrescarEquipos();
  $('equipo').addEventListener('change', (e) => elegirEquipo(e.target.value, 'registrar'));
  $('eq-quitar').addEventListener('click', () => elegirEquipo('', 'registrar'));
  document.querySelectorAll('#eq-tabs button').forEach((b) => b.addEventListener('click', () => irATab(b.dataset.t)));
  addEventListener('resize', () => { if (holo && eq.tab === 'instructivo') holo.medir(); });
  // lo que quedó "enviando" cuando se cerró la página vuelve a la cola
  todos().then(async (its) => { for (const i of its) if (i.estado === 'enviando') { i.estado = 'pendiente'; await guardar(i); } pintar(); sincronizar(); }).catch(() => pintar());
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { if (holo) holo.detener(); return; }
    sincronizar(); consultarServidor(); refrescarEquipos();
    if (holo && eq.tab === 'instructivo') holo.iniciar();
  });
  consultarServidor();
  setInterval(latido, INTERVALO_MS);
}
iniciar();
