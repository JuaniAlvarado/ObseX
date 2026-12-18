'use strict';
if (new URLSearchParams(location.search).has('app')) document.documentElement.classList.add('en-app');   // dentro de la aplicación de PC
/* ObseX, panel del revisor: bandeja ordenada por urgencia y prioridad, detalle editable,
   aprobar / corregir / descartar, exportar CSV e imprimir (guardar como PDF desde el navegador). */

const $ = (id) => document.getElementById(id);
const TIPOS = {
  equipo_rotativo_o_maquinaria: 'Equipo rotativo o maquinaria', electrico: 'Eléctrico', izaje: 'Izaje',
  derrame_o_fuga: 'Derrame o fuga', gas_o_incendio: 'Gas o incendio', epp: 'Elementos de protección personal',
  orden_y_limpieza: 'Orden y limpieza', transito_y_vial: 'Tránsito y vial', quimicos_y_residuos: 'Químicos y residuos',
  senalizacion: 'Señalización', otra: 'Otra',
};
const CAMPOS = [
  { k: 'resumen', et: 'Resumen', t: 'texto', ancho: true, max: 90 },
  { k: 'tipo_condicion', et: 'Tipo de condición', t: 'select', ops: Object.keys(TIPOS), nombres: TIPOS },
  { k: 'prioridad_sugerida', et: 'Prioridad', t: 'select', ops: ['alta', 'media', 'baja'], nombres: { alta: 'Alta', media: 'Media', baja: 'Baja' } },
  { k: 'lugar', et: 'Lugar', t: 'texto', nulo: true },
  { k: 'tarea_en_curso', et: 'Tarea en curso', t: 'texto', nulo: true },
  { k: 'descripcion', et: 'Descripción', t: 'area', ancho: true },
  { k: 'potencial_dano', et: 'Qué podría pasar', t: 'texto', nulo: true },
  { k: 'exposicion_personas', et: 'Personas expuestas', t: 'select', ops: ['si', 'no', 'no_se'], nombres: { si: 'Sí', no: 'No', no_se: 'No se sabe' } },
  { k: 'control_afectado', et: 'Control que falta o está degradado', t: 'texto', nulo: true },
  { k: 'accion_inmediata', et: 'Qué hizo la persona en el momento', t: 'texto', nulo: true },
  { k: 'casi_accidente_o_evento', et: 'Casi accidente o hecho ocurrido', t: 'check' },
  { k: 'urgente_ahora', et: 'Peligro inmediato (avisar ya)', t: 'check' },
  { k: 'motivo_prioridad', et: 'Motivo de la prioridad', t: 'area', ancho: true },
];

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
let _toast;
function toast(msg) {
  const t = $('toast'); t.textContent = msg; t.hidden = false;
  clearTimeout(_toast); _toast = setTimeout(() => { t.hidden = true; }, 3000);
}
const fechaHora = (iso) => (iso ? new Date(iso).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '');

/* ---------------------------------------------------------------- acceso con PIN opcional */
let requiereSesion = false;
const EN_APP = new URLSearchParams(location.search).get('app') === '1';
if (EN_APP) document.documentElement.classList.add('en-app');
function pedirSesion() {   // la sesión venció o se cerró: se vuelve a pedir
  if (EN_APP && window.top !== window) { try { window.top.location.reload(); } catch (e) { /* otra página */ } return; }
  if (window.ObsexAcceso) window.ObsexAcceso.exigir({ rol: 'revisor' }).then((s) => { if (s) location.reload(); });
}
// El PIN viaja solo en la cabecera X-Pin, nunca en la dirección. Para el audio, la foto y el CSV (que se abren con una
// dirección) el servidor da, a cambio del PIN, un pase de 2 horas en una cookie que no contiene el PIN.
let pin = '';
try { pin = sessionStorage.getItem('obsex.pin') || ''; } catch (e) { /* ignorar */ }
async function pedirPase() {
  if (!pin) return true;
  try {
    const r = await fetch('/api/acceso/pin', { method: 'POST', headers: { 'X-Pin': pin }, cache: 'no-store' });
    if (r.status === 401) { mostrarPin('PIN incorrecto.'); return false; }
    if (r.status === 429) { mostrarPin(await detalle(r, 'Demasiados intentos. Esperá un momento.')); return false; }
  } catch (e) { /* sin conexión: se sigue con la cabecera */ }
  return true;
}
async function detalle(r, porDefecto) {
  try { return (await r.json()).detail || porDefecto; } catch (e) { return porDefecto; }
}
async function api(url, opciones) {
  const o = Object.assign({ cache: 'no-store' }, opciones);
  o.headers = Object.assign({}, o.headers, pin ? { 'X-Pin': pin } : {});
  const r = await fetch(url, o);
  if (r.status === 401) { if (requiereSesion) pedirSesion(); else mostrarPin('PIN incorrecto.'); throw new Error('PIN'); }
  if (r.status === 429 && !requiereSesion) { mostrarPin(await detalle(r, 'Demasiados intentos.')); throw new Error('PIN'); }
  if (!r.ok) {
    let det = 'HTTP ' + r.status;
    try { det = (await r.json()).detail || det; } catch (e) { /* sin cuerpo */ }
    throw new Error(det);
  }
  return r.json();
}
function mostrarPin(error) {
  $('pin-caja').hidden = false; $('cuerpo').hidden = true;
  $('pin-error').hidden = !error;
  if (error) $('pin-error').textContent = error;
}
$('pin-ok').addEventListener('click', async () => {
  pin = $('pin').value.trim();
  try { sessionStorage.setItem('obsex.pin', pin); } catch (e) { /* ignorar */ }
  if (!(await pedirPase())) return;
  $('pin-caja').hidden = true; $('cuerpo').hidden = false;
  cargarLista();
});
// el pase dura 2 horas: se renueva antes de que venza mientras la bandeja esté abierta
setInterval(() => { if (pin && $('pin-caja').hidden) pedirPase(); }, 30 * 60 * 1000);

/* ---------------------------------------------------------------- bandeja */
let filtro = 'pendientes';
let seleccion = null;      // { registro_id, idx }
let detalleActual = null;  // datos del detalle abierto
let sucio = false;         // hay cambios sin guardar en el detalle
let retener = false;       // el registro salió de la lista por una acción propia: se sigue mostrando hasta cambiar de filtro

const filtroExport = () => (filtro === 'todas' ? 'todas' : 'aprobadas');

document.querySelectorAll('#tabs button').forEach((b) => b.addEventListener('click', () => {
  filtro = b.dataset.f;
  retener = false;
  document.querySelectorAll('#tabs button').forEach((x) => x.classList.toggle('act', x === b));
  $('exportar').href = '/api/export.csv?filtro=' + filtroExport();
  cargarLista();
}));

function itemLista(it) {
  const sel = seleccion && seleccion.registro_id === it.registro_id && seleccion.idx === it.idx;
  return el('button', { class: 'item ' + it.prioridad + (sel ? ' sel' : ''), type: 'button', onclick: () => abrir(it.registro_id, it.idx) },
    el('div', { class: 'fila' },
      it.urgente ? el('span', { class: 'chip urgente' }, 'AVISAR YA') : null,
      el('span', { class: 'chip ' + it.prioridad }, it.prioridad),
      it.origen === 'manual' ? el('span', { class: 'chip neutro' }, 'a mano') : null,
      it.equipo ? el('span', { class: 'chip neutro', title: it.equipo_nombre || 'Equipo' }, it.equipo) : null,
      it.modo === 'simulado' ? el('span', { class: 'chip simulado' }, 'simulado') : null,
      it.estado !== 'pendiente' ? el('span', { class: 'chip neutro' }, it.estado) : null,
      it.resuelta ? el('span', { class: 'chip neutro' }, 'resuelta') : null),
    el('div', { class: 'res' }, it.resumen),
    el('div', { class: 'meta' }, [fechaHora(it.recibido), it.lugar, it.reportante].filter(Boolean).join(' · '),
      it.tiene_foto ? ' · foto' : '', it.tiene_audio ? ' · audio' : ''));
}

let ultimaLista = '';
async function cargarLista() {
  let d;
  try { d = await api('/api/bandeja?filtro=' + filtro); } catch (e) { return; }
  // el registro abierto ya no está en la lista (otro filtro, o lo revisó otra persona): el detalle no queda colgado
  if (seleccion && !retener && !sucio && !d.items.some((it) => it.registro_id === seleccion.registro_id && it.idx === seleccion.idx)) vaciarDetalle(d.items.length);
  const q = normal($('buscar').value);
  const items = q ? d.items.filter((it) => normal([it.resumen, it.lugar, it.equipo, it.equipo_nombre, it.reportante, TIPOS[it.tipo]].join(' ')).includes(q)) : d.items;
  const firma = JSON.stringify(items) + q + (seleccion ? seleccion.registro_id + seleccion.idx : '');
  if (firma !== ultimaLista) {
    ultimaLista = firma;
    $('lista').replaceChildren(...(items.length ? items.map(itemLista) : [el('p', { class: 'vacio-det' },
      q ? 'Nada coincide con la búsqueda.' : filtro === 'pendientes' ? 'No hay observaciones pendientes.' : 'Nada para mostrar.')]));
  }
  const p = $('proc');
  p.hidden = !d.procesando; p.textContent = d.procesando ? d.procesando + ' en proceso' : '';
  consultarEstado();
}

async function consultarEstado() {
  try {
    const e = await api('/api/estado');
    const m = $('modo');
    const real = e.modo_estructura === 'real' && e.modo_transcripcion === 'real';
    // modo de prueba (regla 1): el rótulo queda a la vista mientras falte alguna de las dos claves
    m.textContent = real ? 'IA: ' + e.modelo : 'Modo de prueba · ' + (e.modo_estructura === 'real' ? 'voz simulada' : e.modo_transcripcion === 'real' ? 'IA simulada' : 'IA y voz simuladas');
    m.title = 'IA: ' + (e.modo_estructura === 'real' ? e.modelo : 'simulada (reglas simples)') + ' · voz: ' + (e.modo_transcripcion === 'real' ? e.stt_modelo : 'sin clave');
    m.hidden = false;
    m.className = 'chip ' + (real ? 'neutro' : 'simulado');
    $('n-pend').textContent = e.pendientes;
    $('n-apr').textContent = e.aprobadas;
  } catch (er) { /* ignorar */ }
}

/* ---------------------------------------------------------------- detalle */
async function abrir(rid, idx) {
  if (sucio && !confirmarDescarte()) return;
  seleccion = { registro_id: rid, idx };
  retener = false;
  ultimaLista = '';
  try { detalleActual = await api('/api/observaciones/' + rid + '/' + idx); } catch (e) { toast('No se pudo abrir: ' + e.message); return; }
  sucio = false;
  pintarDetalle();
  cargarLista();
  if (window.innerWidth <= 820) $('detalle').scrollIntoView({ behavior: 'smooth' });
}
function vaciarDetalle(hayItems) {
  seleccion = null; detalleActual = null; ultimaLista = '';
  $('detalle').replaceChildren(el('p', { class: 'vacio-det' },
    hayItems ? 'La observación que tenías abierta no está en este filtro. Elegí otra de la lista.' : 'No hay observaciones en este filtro.'));
}
function confirmarDescarte() { return window.confirm('Hay cambios sin guardar. ¿Descartarlos?'); }

function valorActual(campo, nodo) {
  if (campo.t === 'check') return nodo.checked;
  const v = nodo.value;
  if (campo.nulo) return v.trim() === '' ? null : v.trim();
  return v;
}

function pintarDetalle() {
  const d = detalleActual;
  const fin = d.datos_final, ia = d.datos_ia;
  const inferido = new Set(ia.inferido || []);
  const faltan = new Set(ia.faltantes || []);
  const nodos = {};
  const reviewed = d.estado !== 'pendiente';

  const campos = CAMPOS.map((c) => {
    let nodo;
    if (c.t === 'select') {
      nodo = el('select', { id: 'f-' + c.k }, c.ops.map((o) => { const op = el('option', { value: o }, c.nombres[o] || o); if (fin[c.k] === o) op.selected = true; return op; }));
    } else if (c.t === 'area') {
      nodo = el('textarea', { id: 'f-' + c.k, rows: c.k === 'descripcion' ? '3' : '2' }); nodo.value = fin[c.k] || '';
    } else if (c.t === 'check') {
      nodo = el('input', { id: 'f-' + c.k, type: 'checkbox' }); nodo.checked = !!fin[c.k];
    } else {
      nodo = el('input', { id: 'f-' + c.k, type: 'text', maxlength: c.max || null, placeholder: c.nulo ? 'No se dijo' : '' }); nodo.value = fin[c.k] || '';
    }
    nodo.disabled = false;
    nodos[c.k] = nodo;
    const falta = c.nulo && (fin[c.k] == null || fin[c.k] === '');
    const caja = el('div', { class: 'campo' + (c.ancho ? ' ancho' : '') + (falta ? ' falta' : ''), 'data-k': c.k },
      c.t === 'check'
        ? el('label', { class: 'chk', for: 'f-' + c.k }, nodo, c.et)
        : el('label', { for: 'f-' + c.k }, c.et, inferido.has(c.k) ? el('span', { class: 'tag inf' }, 'inferido por la IA') : null, falta ? el('span', { class: 'tag fal' }, 'falta') : null),
      c.t === 'check' ? null : nodo);
    const marcar = () => {
      const cambio = valorActual(c, nodo) !== (c.t === 'check' ? !!ia[c.k] : (ia[c.k] == null ? (c.nulo ? null : '') : ia[c.k]));
      caja.classList.toggle('cambiado', cambio);
      sucio = true; actualizarBotones();
    };
    nodo.addEventListener('input', marcar); nodo.addEventListener('change', marcar);
    return caja;
  });

  function leer() {
    const salida = Object.assign({}, fin);
    CAMPOS.forEach((c) => { salida[c.k] = valorActual(c, nodos[c.k]); });
    return salida;
  }
  const hayCambioRespectoDeIA = () => JSON.stringify(leer()) !== JSON.stringify(ia);

  const btnAprobar = el('button', { class: 'primario', type: 'button' }, 'Aprobar');
  const actualizarBotones = () => { btnAprobar.textContent = hayCambioRespectoDeIA() ? 'Corregir y aprobar' : 'Aprobar'; };
  btnAprobar.addEventListener('click', () => enviarRevision('aprobar', leer()));
  const btnDescartar = el('button', { class: 'secundario peligro-btn', type: 'button' }, 'Descartar');
  btnDescartar.addEventListener('click', () => { if (window.confirm('¿Descartar esta observación?')) enviarRevision('descartar'); });
  const btnImprimir = el('button', { class: 'secundario', type: 'button', onclick: () => abrirInforme('tipo=caso&r=' + encodeURIComponent(d.registro_id) + '&i=' + d.idx) }, 'Informe del caso');
  const aprobada = d.estado === 'aprobada' || d.estado === 'corregida';
  const btnResolver = aprobada ? el('button', { class: 'secundario', type: 'button', onclick: () => enviarRevision(d.resuelta_en ? 'reabrir' : 'resolver') }, d.resuelta_en ? 'Reabrir' : 'Marcar resuelta') : null;
  actualizarBotones();
  const enProceso = d.origen === 'manual' && (d.registro_estado === 'procesando' || d.registro_estado === 'recibido');
  const btnReintentar = d.puede_reintentar ? el('button', { id: 'btn-reintentar', class: 'secundario', type: 'button' }, 'Reintentar') : null;
  if (btnReintentar) btnReintentar.addEventListener('click', () => reintentar(d, btnReintentar));

  const url = (ruta) => '/api/registros/' + d.registro_id + ruta;
  const bloques = [
    el('div', { class: 'imprimir-titulo' }, el('h1', {}, 'ObseX · Registro de condición observada'),
      el('p', {}, 'Registro ' + d.registro_id + ' · observación ' + (d.idx + 1) + ' · recibido ' + fechaHora(d.recibido))),
    recorrido(d),
    el('h2', {}, fin.resumen, el('span', { class: 'chip estado-rev ' + (reviewed ? 'neutro' : 'pendiente') }, reviewed ? d.estado + (d.resuelta_en ? ', resuelta' : '') : 'pendiente de revisión')),
    d.equipo ? el('div', { class: 'bloque' }, el('h3', {}, (d.equipo.clase === 'vehiculo' ? 'Vehículo' : 'Equipo') + ' (leído del QR o elegido en la lista)'),
      el('p', { style: 'margin:0' }, el('strong', {}, d.equipo.codigo),
        d.equipo.registrado ? ' · ' + d.equipo.nombre + (d.equipo.ubicacion ? ' · ' + d.equipo.ubicacion : '') : ' · no figura en la lista', ' ',
        el('a', { class: 'no-imprimir', href: '/e/' + encodeURIComponent(d.equipo.codigo), target: '_blank', rel: 'noopener' }, 'Ver ficha'))) : null,
    d.error || d.puede_reintentar || enProceso ? el('div', { class: 'bloque', id: 'aviso-sistema' }, el('h3', {}, 'Aviso del sistema'),
      d.error ? el('p', { class: 'error', style: 'margin:0' }, d.error) : null,
      enProceso ? el('p', { style: 'margin:8px 0 0', role: 'status' }, 'Se está volviendo a ordenar este registro…') : null,
      d.puede_reintentar ? el('div', { class: 'no-imprimir', style: 'margin-top:10px' },
        el('p', { style: 'margin:0 0 8px' }, 'La ficha quedó para completar a mano porque falló el servicio. Podés volver a intentarlo con el relato y el audio guardados.'),
        btnReintentar,
        el('p', { id: 'reintento-msj', class: 'error', role: 'alert', style: 'margin:8px 0 0', hidden: !avisoReintento }, avisoReintento || '')) : null) : null,
    fin.urgente_ahora ? el('div', { class: 'bloque', style: 'border:2px solid var(--alta)' }, el('strong', { class: 'texto-riesgo' }, 'Peligro inmediato. '), 'Confirmar por radio o teléfono que ya se avisó. Esta aplicación no avisa sola.') : null,
    (d.tiene_audio || d.tiene_foto) ? el('div', { class: 'bloque no-imprimir' }, el('h3', {}, 'Lo que se grabó'),
      d.tiene_audio ? el('audio', { controls: true, preload: 'none', src: url('/audio') }) : null,
      d.tiene_foto ? el('div', { style: 'margin-top:10px' }, el('img', { class: 'foto', alt: 'Foto del registro', src: url('/foto') })) : null) : null,
    d.tiene_foto ? el('div', { class: 'bloque imprimir-solo', style: 'display:none' }, el('img', { class: 'foto', alt: 'Foto del registro', src: url('/foto') })) : null,
    el('div', { class: 'bloque' }, el('h3', {}, 'Relato'),
      el('p', { class: 'transcripcion' }, [d.texto_tipeado, d.transcripcion].filter(Boolean).join('\n') || 'Sin texto.'),
      d.respuesta ? [el('h3', { style: 'margin-top:12px' }, 'Respuesta a la repregunta'), el('p', { class: 'transcripcion' }, d.respuesta)] : null),
    el('div', { class: 'bloque' }, el('h3', {}, 'Campos'), el('div', { class: 'campos' }, campos)),
    (ia.faltantes && ia.faltantes.length) || ia.repregunta ? el('div', { class: 'bloque' }, el('h3', {}, 'Lo que falta'),
      ia.faltantes && ia.faltantes.length ? el('p', { style: 'margin:0 0 6px' }, ia.faltantes.map((f) => el('span', { class: 'chip', style: 'margin-right:6px' }, f))) : null,
      ia.repregunta ? el('p', { style: 'margin:0' }, 'Se le preguntó a la persona: ' + ia.repregunta + (d.respuesta ? '' : ' (sin respuesta todavía)')) : null) : null,
    el('p', { class: 'pie-datos' }, [
      d.reportante ? 'Reportó: ' + d.reportante : null,
      'Recibido ' + fechaHora(d.recibido),
      d.modo ? (d.modo === 'real' ? 'Ordenado por IA' : 'Ordenado con reglas simuladas (no es un modelo)') : null,
      d.intentos_ia ? d.intentos_ia + (d.intentos_ia === 1 ? ' intento' : ' intentos') : null,
      d.ms_total ? (d.ms_total / 1000).toFixed(1) + ' s de proceso' : null,
      d.revisado_en ? 'Revisado ' + fechaHora(d.revisado_en) + (d.revisor ? ' por ' + d.revisor : '') : null,
      d.resuelta_en ? 'Resuelta ' + fechaHora(d.resuelta_en) : null,
    ].filter(Boolean).join(' · ')),
    el('div', { class: 'rev-acciones' }, btnAprobar, btnResolver, btnDescartar, el('span', { class: 'espacio' }), btnImprimir),
  ];
  $('detalle').replaceChildren(...bloques.flat().filter(Boolean));
  avisoReintento = '';
}

/* ---------------------------------------------------------------- reintentar (registro que quedó "a mano" por una falla) */
let avisoReintento = '';   // error del último reintento, para mostrarlo al volver a pintar el detalle
const pausa = (ms) => new Promise((r) => setTimeout(r, ms));

async function reintentar(d, btn) {
  if (sucio && !window.confirm('Hay cambios sin guardar. Al reintentar, la ficha se vuelve a armar y se pierden. ¿Seguir?')) return;
  const msj = $('reintento-msj');
  const fallo = (texto) => {
    btn.disabled = false; btn.textContent = 'Reintentar'; btn.removeAttribute('aria-busy');
    if (msj) { msj.textContent = texto; msj.hidden = false; }
  };
  btn.disabled = true; btn.textContent = 'Reintentando…'; btn.setAttribute('aria-busy', 'true');
  if (msj) msj.hidden = true;
  try {
    await api('/api/registros/' + d.registro_id + '/reintentar', { method: 'POST' });
  } catch (e) { fallo('No se pudo pedir el reintento: ' + e.message); return; }
  let r = null;
  const hasta = Date.now() + 90000;
  while (Date.now() < hasta) {
    try { r = await api('/api/registros/' + d.registro_id); } catch (e) { r = null; }
    if (r && (r.estado === 'listo' || r.estado === 'a_mano')) break;
    await pausa(1000);
  }
  if (!r || (r.estado !== 'listo' && r.estado !== 'a_mano')) { fallo('Sigue procesando. La bandeja se va a actualizar sola cuando termine.'); return; }
  if (detalleActual !== d) return;   // la persona abrió otra observación mientras tanto
  sucio = false;
  ultimaLista = '';
  if (r.estado === 'listo') {
    toast('Listo: la ficha se volvió a ordenar');
    if (r.observaciones.length) abrir(d.registro_id, 0);
    else { vaciarDetalle(1); toast('Listo: el relato no trae condiciones para registrar'); cargarLista(); }
    return;
  }
  avisoReintento = 'No se pudo ordenar otra vez: ' + (r.error || 'sin detalle').replace(/[.\s]+$/, '') + '. Podés completarla a mano o reintentar más tarde.';
  try { detalleActual = await api('/api/observaciones/' + d.registro_id + '/' + d.idx); } catch (e) { fallo(avisoReintento); return; }
  pintarDetalle();
  cargarLista();
}

async function enviarRevision(accion, datos) {
  const d = detalleActual;
  const cuerpo = { accion };
  if (!requiereSesion) cuerpo.revisor = $('revisor-nombre').value.trim();   // con sesión, firma el servidor con el correo
  if (datos) cuerpo.datos = datos;
  try {
    await api('/api/observaciones/' + d.registro_id + '/' + d.idx, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) });
  } catch (e) { toast('No se pudo guardar: ' + e.message); return; }
  sucio = false;
  retener = true;   // al aprobar o descartar sale de "Pendientes": se deja a la vista el resultado
  toast({ aprobar: 'Aprobada', descartar: 'Descartada', resolver: 'Marcada como resuelta', reabrir: 'Reabierta' }[accion]);
  detalleActual = await api('/api/observaciones/' + d.registro_id + '/' + d.idx);
  pintarDetalle();
  ultimaLista = ''; cargarLista();
}

/* ---------------------------------------------------------------- recorrido e informes */
const normal = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
/** Dónde está el caso: Recibido → En revisión → Aprobado → Resuelto (o Descartado). La IA no avanza ningún paso sola. */
function recorrido(d) {
  const descartada = d.estado === 'descartada';
  const aprobada = d.estado === 'aprobada' || d.estado === 'corregida';
  const pasos = [['Recibido', true], ['En revisión', true], [descartada ? 'Descartado' : (d.estado === 'corregida' ? 'Corregido y aprobado' : 'Aprobado'), aprobada || descartada], ['Resuelto', !!d.resuelta_en]];
  const actual = d.resuelta_en ? 3 : (aprobada || descartada) ? 2 : 1;
  const hijos = [];
  pasos.forEach(([t, hecho], i) => {
    if (descartada && i === 3) return;
    if (i) hijos.push(el('i', { 'aria-hidden': 'true' }));
    hijos.push(el('span', { class: (hecho ? 'hecho' : '') + (i === actual ? ' actual' : '') }, t));
  });
  return el('div', { class: 'recorrido no-imprimir', 'aria-label': 'Estado del caso' }, hijos);
}
function abrirInforme(consulta) {
  if (EN_APP && window.parent !== window && window.parent.ObsexPC) { window.parent.ObsexPC.ir('informes', consulta + '&origen=bandeja'); return; }
  window.open('/informe.html?' + consulta, '_blank', 'noopener');
}
$('buscar').addEventListener('input', () => { ultimaLista = ''; cargarLista(); });
$('informe-bandeja').addEventListener('click', (ev) => { ev.preventDefault(); abrirInforme('tipo=periodo'); });

/* ---------------------------------------------------------------- arranque */
try { $('revisor-nombre').value = localStorage.getItem('obsex.revisor') || ''; } catch (e) { /* ignorar */ }
$('revisor-nombre').addEventListener('change', () => { try { localStorage.setItem('obsex.revisor', $('revisor-nombre').value.trim()); } catch (e) { /* ignorar */ } });
$('exportar').href = '/api/export.csv?filtro=' + filtroExport();
window.addEventListener('beforeunload', (e) => { if (sucio) { e.preventDefault(); e.returnValue = ''; } });
fetch('/api/estado').then((r) => r.json()).then(async (e) => {
  requiereSesion = !!e.requiere_sesion;
  $('revisor-nombre').hidden = requiereSesion;   // con sesión, el nombre sale de la sesión
  if (requiereSesion && !EN_APP && window.ObsexAcceso) await window.ObsexAcceso.exigir({ rol: 'revisor' });
  if (e.requiere_pin && !pin) mostrarPin(''); else if (!e.requiere_pin || (await pedirPase())) cargarLista();
}).catch(() => cargarLista());
setInterval(() => { if ($('pin-caja').hidden) cargarLista(); }, 4000);
