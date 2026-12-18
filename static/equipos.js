'use strict';
if (new URLSearchParams(location.search).has('app')) document.documentElement.classList.add('en-app');   // dentro de la aplicación de PC
/* ObseX, equipos y flota (la misma página, según <body data-clase>): la lista con la situación de cada activo, el panel
   para agregar o corregir, la baja, el informe de cada uno y la hoja de QR. El QR se genera acá, en el navegador
   (vendor/qrcode.js, licencia MIT), así la hoja usa la dirección que se le indique. */
const $ = (id) => document.getElementById(id);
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
function toast(msg) { const t = $('toast'); t.textContent = msg; t.hidden = false; clearTimeout(_toast); _toast = setTimeout(() => { t.hidden = true; }, 3200); }

const CLASE = document.body.dataset.clase === 'vehiculo' ? 'vehiculo' : 'equipo';
const VEH = CLASE === 'vehiculo';
const TIPOS = VEH
  ? { camioneta: 'Camioneta', camion: 'Camión', utilitario: 'Utilitario', automovil: 'Automóvil', maquinaria_vial: 'Máquina vial', otro: 'Otro' }
  : { bomba_centrifuga: 'Bomba centrífuga', compresor: 'Compresor', tanque: 'Tanque', tablero: 'Tablero', otro: 'Otro' };
const SITUACION = { operativo: 'Operativo', atencion: 'Con novedades', fuera_servicio: 'Fuera de servicio' };
const EN_APP = new URLSearchParams(location.search).get('app') === '1';

let activos = [];          // lo que devuelve /api/activos (o la lista pública si no hay acceso de revisor)
let completo = true;       // false: solo la lista pública (sin km, vencimientos ni fichas)
let requierePin = false, requiereSesion = false;
let pin = '';
try { pin = sessionStorage.getItem('obsex.pin') || ''; } catch (e) { /* ignorar */ }

const fecha = (iso) => (iso ? new Date(iso + (iso.length === 10 ? 'T12:00:00' : '')).toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '');
const miles = (n) => (n == null ? '' : Number(n).toLocaleString('es-AR'));
const normal = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
function cabeceras(json) {
  const h = json ? { 'Content-Type': 'application/json' } : {};
  if (requierePin && pin) h['X-Pin'] = pin;
  return h;
}

/* ---------------------------------------------------------------- QR */
function svgQR(texto) {
  const qr = qrcode(0, 'M');
  qr.addData(texto); qr.make();
  const n = qr.getModuleCount(), margen = 3, lado = n + margen * 2;
  let d = '';
  for (let f = 0; f < n; f++) for (let c = 0; c < n; c++) if (qr.isDark(f, c)) d += 'M' + (c + margen) + ' ' + (f + margen) + 'h1v1h-1z';
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 ' + lado + ' ' + lado); svg.setAttribute('role', 'img'); svg.setAttribute('shape-rendering', 'crispEdges');
  svg.setAttribute('aria-label', 'Código QR de ' + texto);
  const fondo = document.createElementNS(NS, 'rect'); fondo.setAttribute('width', lado); fondo.setAttribute('height', lado); fondo.style.fill = 'var(--qr-papel)';   // la etiqueta se imprime: papel y tinta, igual en los dos temas
  const camino = document.createElementNS(NS, 'path'); camino.setAttribute('d', d); camino.style.fill = 'var(--qr-tinta)';
  svg.append(fondo, camino);
  return svg;
}
function baseActual() { return $('base').value.trim().replace(/\/+$/, ''); }
function pintarHoja() {
  const base = baseActual();
  let aviso = '';
  if (!/^https?:\/\/[^\s/]+/i.test(base)) aviso = 'Escribí una dirección completa, por ejemplo https://algo.trycloudflare.com';
  else if (/^https?:\/\/(localhost|127\.|\[::1\])/i.test(base)) aviso = 'Esta dirección es de esta computadora: un celular no la puede abrir. Abrí esta página desde la dirección del túnel o pegala acá.';
  else if (/^http:\/\//i.test(base)) aviso = 'Con http el celular puede ver el informe y el instructivo, pero no deja grabar con el micrófono ni funciona sin conexión. Usá la dirección https del túnel.';
  $('aviso-base').textContent = aviso; $('aviso-base').hidden = !aviso;
  const valido = /^https?:\/\/[^\s/]+/i.test(base);
  const fijo = (t) => String(t).replace(/-/g, '\u2011');   // guion que no corta el renglón
  $('hoja').replaceChildren(...activos.map((e) => {
    const url = base + '/e/' + encodeURIComponent(e.codigo);
    return el('div', { class: 'etiqueta-qr', 'data-codigo': e.codigo, 'data-url': url },
      valido ? svgQR(url) : el('div', { class: 'sin-qr' }, 'Sin dirección'),
      el('div', { class: 'datos' },
        el('div', { class: 'cod' }, fijo(e.codigo)),
        el('div', { class: 'nom' }, fijo(e.nombre)),
        e.ubicacion ? el('div', { class: 'ubi' }, e.ubicacion) : null),
      el('div', { class: 'ayuda' }, el('span', { class: 'marca' }, 'ObseX'),
        VEH ? ' Escaneá con la cámara para reportar una falla o ver el historial del vehículo. ' : ' Escaneá con la cámara para registrar una condición, ver el informe o el instructivo. ',
        el('a', { class: 'no-imprimir', href: '/e/' + encodeURIComponent(e.codigo) }, 'Abrir acá')));
  }));
}

/* ---------------------------------------------------------------- lista */
function vence(a, k, rotulo) {
  const pre = rotulo ? el('span', { class: 'tenue2' }, rotulo + ' ') : null;
  if (!a[k]) return el('span', {}, pre, el('span', { class: 'tenue2' }, '—'));
  const est = (a.vencimientos || {})[k];
  return el('span', {}, pre, el('span', { class: 'venc ' + (est || ''), title: est === 'vencido' ? 'Vencido' : est === 'pronto' ? 'Vence en menos de 30 días' : '' },
    fecha(a[k]) + (est === 'vencido' ? ' · vencido' : '')));
}
function situacion(a) {
  const s = a.situacion || (a.fuera_servicio ? 'fuera_servicio' : 'operativo');
  return el('span', { class: 'sit s-' + s }, SITUACION[s]);
}
function abiertas(a) {
  const f = a.fichas;
  if (!f) return el('span', { class: 'tenue2' }, '—');
  if (!f.abiertas) return el('span', { class: 'tenue2' }, '0');
  return el('span', {}, String(f.abiertas), f.urgentes_abiertas ? el('span', { class: 'aviso-urg' }, ' · ' + f.urgentes_abiertas + ' peligro inmediato') : null);
}
function acciones(a) {
  return el('div', { class: 'acc-fila' },
    completo ? el('button', { class: 'secundario tenue', type: 'button', onclick: () => abrirCajon(a) }, 'Editar') : null,
    el('button', { class: 'secundario tenue', type: 'button', onclick: () => abrirInforme('tipo=activo&codigo=' + encodeURIComponent(a.codigo)) }, 'Informe'));
}
function pintarTabla() {
  const q = normal($('buscar').value);
  const lista = q ? activos.filter((a) => normal([a.codigo, a.nombre, a.marca, a.modelo, a.ubicacion, a.responsable, TIPOS[a.tipo]].join(' ')).includes(q)) : activos;
  const cols = VEH
    ? ['Patente', 'Vehículo', 'Base', 'Km', 'Vencimientos', 'Situación', 'Abiertas', '']
    : ['Código', 'Equipo', 'Tipo', 'Ubicación', 'Responsable', 'Próximo service', 'Situación', 'Abiertas', ''];
  const filas = lista.map((a) => el('tr', { 'data-codigo': a.codigo }, VEH ? [
    el('td', { class: 'cod' }, a.codigo),
    el('td', { class: 'principal' }, el('div', {}, a.nombre), el('div', { class: 'tenue2' },
      [a.marca, a.modelo && !String(a.nombre).includes(a.modelo) ? a.modelo : null, a.anio].filter(Boolean).join(' · ') || TIPOS[a.tipo])),
    el('td', {}, a.ubicacion || ''),
    el('td', { class: 'num' }, miles(a.km)),
    el('td', {}, el('div', { class: 'vencs' }, vence(a, 'revision_vence', 'VTV/RTO'), vence(a, 'seguro_vence', 'Seguro'), vence(a, 'service_vence', 'Service'))),
    el('td', {}, situacion(a)), el('td', {}, abiertas(a)), el('td', { class: 'der' }, acciones(a)),
  ] : [
    el('td', { class: 'cod' }, a.codigo),
    el('td', { class: 'principal' }, a.nombre),
    el('td', {}, TIPOS[a.tipo] || ''),
    el('td', {}, a.ubicacion || ''),
    el('td', {}, a.responsable || el('span', { class: 'tenue2' }, '—')),
    el('td', {}, vence(a, 'service_vence')),
    el('td', {}, situacion(a)), el('td', {}, abiertas(a)), el('td', { class: 'der' }, acciones(a)),
  ]));
  $('tabla').replaceChildren(
    el('thead', {}, el('tr', {}, cols.map((c, i) => el('th', { class: (VEH && i === 3) ? 'num' : '' }, c)))),
    el('tbody', {}, filas.length ? filas : el('tr', {}, el('td', { colspan: cols.length, class: 'vacio-tabla' },
      q ? 'Nada coincide con la búsqueda.' : (VEH ? 'Todavía no hay vehículos. Agregá el primero con "Agregar vehículo".' : 'Todavía no hay equipos.')))));
}
function pintarKpis() {
  const n = activos.length;
  const fuera = activos.filter((a) => a.fuera_servicio).length;
  const conAbiertas = activos.filter((a) => a.fichas && a.fichas.abiertas).length;
  const venc = activos.filter((a) => Object.values(a.vencimientos || {}).some((v) => v === 'vencido' || v === 'pronto')).length;
  const kpi = (num, txt) => el('div', { class: 'kpi' }, el('b', {}, String(num)), el('span', {}, txt));
  $('kpis').replaceChildren(
    kpi(n, VEH ? 'vehículos' : 'equipos'),
    kpi(completo ? conAbiertas : '—', 'con condiciones abiertas'),
    kpi(fuera, 'fuera de servicio'),
    kpi(completo ? venc : '—', VEH ? 'con vencimientos vencidos o próximos' : 'con service vencido o próximo'));
  const sim = activos.reduce((t, a) => t + ((a.fichas && a.fichas.simuladas) || 0), 0);
  // regla 1: si las condiciones abiertas salen del modo de prueba, se dice al lado del título
  $('sub').replaceChildren(completo
    ? (sim ? el('span', { class: 'chip simulado' }, sim + (sim === 1 ? ' condición simulada' : ' condiciones simuladas') + ' (modo de prueba)') : '')
    : 'Vista pública: para ver km, vencimientos y condiciones abiertas hace falta entrar como revisor.');
}
function pintar() { pintarKpis(); pintarTabla(); pintarHoja(); }

async function cargar() {
  try {
    const r = await fetch('/api/activos?clase=' + CLASE, { cache: 'no-store', headers: cabeceras() });
    if (!r.ok) throw new Error(String(r.status));
    activos = (await r.json()).activos || [];
    completo = true;
  } catch (e) {
    try {
      const r = await fetch('/api/equipos?clase=' + CLASE, { cache: 'no-store' });
      activos = (await r.json()).equipos || [];
      completo = false;
    } catch (er) { toast('No se pudo leer la lista.'); activos = []; }
  }
  pintar();
}

/* ---------------------------------------------------------------- agregar, corregir, dar de baja */
function campo(id, etiqueta, nodo, ancho) {
  nodo.id = id;
  return el('div', { class: ancho ? 'ancho' : '' }, el('label', { for: id }, etiqueta), nodo);
}
function abrirCajon(a) {
  const nuevo = !a;
  a = a || { clase: CLASE, tipo: VEH ? 'camioneta' : 'bomba_centrifuga' };
  const inp = (k, props) => { const n = el('input', Object.assign({ type: 'text' }, props || {})); n.value = a[k] == null ? '' : a[k]; return n; };
  const tipo = el('select', {}, Object.entries(TIPOS).map(([v, t]) => { const o = el('option', { value: v }, t); if (a.tipo === v) o.selected = true; return o; }));
  const codigo = inp('codigo', { maxlength: VEH ? 12 : 24, required: true, placeholder: VEH ? 'AB123CD' : 'P-103', readonly: !nuevo, autocapitalize: 'characters' });
  const fuera = el('input', { type: 'checkbox', id: 'f-fuera' }); fuera.checked = !!a.fuera_servicio;
  const pinNodo = requierePin && !requiereSesion ? inp('pin', { inputmode: 'numeric', autocomplete: 'off' }) : null;
  if (pinNodo) pinNodo.value = pin;
  const msj = el('span', { class: 'msj', role: 'status' });
  const cuerpo = VEH ? [
    campo('f-cod', 'Patente', codigo), campo('f-tipo', 'Tipo', tipo),
    campo('f-marca', 'Marca', inp('marca', { maxlength: 40 })), campo('f-modelo', 'Modelo', inp('modelo', { maxlength: 60 })),
    campo('f-anio', 'Año', inp('anio', { type: 'number', min: 1950, max: new Date().getFullYear() + 1 })), campo('f-km', 'Km (última lectura)', inp('km', { type: 'number', min: 0 })),
    campo('f-nom', 'Descripción o número de interno', inp('nombre', { maxlength: 90, placeholder: 'Si lo dejás vacío se arma con tipo, marca, modelo y patente' }), true),
    campo('f-ubi', 'Base', inp('ubicacion', { maxlength: 90 })), campo('f-resp', 'Responsable', inp('responsable', { maxlength: 60 })),
    el('p', { class: 'separa' }, 'Vencimientos'),
    campo('f-rev', 'VTV / RTO', inp('revision_vence', { type: 'date' })), campo('f-seg', 'Seguro', inp('seguro_vence', { type: 'date' })),
    campo('f-ser', 'Próximo service', inp('service_vence', { type: 'date' })),
  ] : [
    campo('f-cod', 'Código', codigo), campo('f-tipo', 'Tipo', tipo),
    campo('f-nom', 'Nombre', inp('nombre', { maxlength: 90, required: true, placeholder: 'Bomba centrífuga P-103' }), true),
    campo('f-ubi', 'Ubicación', inp('ubicacion', { maxlength: 90, placeholder: 'Sala de bombas' }), true),
    campo('f-resp', 'Responsable', inp('responsable', { maxlength: 60 })), campo('f-ser', 'Próximo service', inp('service_vence', { type: 'date' })),
  ];
  cuerpo.push(el('p', { class: 'separa' }, 'Estado'),
    el('label', { class: 'chk ancho', for: 'f-fuera' }, fuera, VEH ? 'Fuera de servicio: no se usa hasta repararlo' : 'Fuera de servicio'),
    el('p', { class: 'suave ancho', style: 'margin:0;font-size:.78rem' }, 'Lo decide una persona. Quien escanee el QR va a ver el aviso.'));
  if (pinNodo) cuerpo.push(campo('f-pin', 'PIN del revisor', pinNodo));
  const leer = () => {
    const d = { clase: CLASE, tipo: tipo.value, fuera_servicio: fuera.checked };
    $('cajon').querySelectorAll('input[data-k]').forEach((n) => { d[n.dataset.k] = n.value.trim(); });
    return d;
  };
  const form = el('form', { method: 'dialog', novalidate: true, onsubmit: async (ev) => {
    ev.preventDefault();
    if (pinNodo) { pin = pinNodo.value.trim(); try { sessionStorage.setItem('obsex.pin', pin); } catch (e) { /* ignorar */ } }
    msj.textContent = 'Guardando…';
    try {
      const r = await fetch('/api/equipos', { method: 'POST', headers: cabeceras(true), body: JSON.stringify(Object.assign(leer(), nuevo ? { nuevo: true } : {})) });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) { msj.textContent = r.status === 401 ? (requiereSesion ? 'Hace falta iniciar sesión como revisor.' : 'PIN incorrecto.') : (j.detail || 'No se pudo guardar.'); return; }
      $('cajon').close();
      toast('Guardado: ' + j.codigo);
      cargar();
    } catch (e) { msj.textContent = 'Sin conexión con el servidor.'; }
  } },
    el('div', { class: 'cajon-cab' }, el('h2', { id: 'cajon-titulo' }, nuevo ? (VEH ? 'Agregar vehículo' : 'Agregar equipo') : (VEH ? 'Vehículo ' : 'Equipo ') + a.codigo),
      el('button', { class: 'secundario tenue', type: 'button', onclick: () => $('cajon').close() }, 'Cerrar')),
    el('div', { class: 'cajon-cuerpo' }, cuerpo),
    el('div', { class: 'cajon-pie' }, msj,
      nuevo ? null : el('button', { class: 'secundario', type: 'button', onclick: () => darDeBaja(a, msj) }, 'Dar de baja'),
      el('button', { class: 'primario', type: 'submit' }, 'Guardar')));
  // cada input sabe a qué clave del activo corresponde
  const claves = { 'f-cod': 'codigo', 'f-marca': 'marca', 'f-modelo': 'modelo', 'f-anio': 'anio', 'f-km': 'km', 'f-nom': 'nombre', 'f-ubi': 'ubicacion',
    'f-resp': 'responsable', 'f-rev': 'revision_vence', 'f-seg': 'seguro_vence', 'f-ser': 'service_vence' };
  form.querySelectorAll('input').forEach((n) => { if (claves[n.id]) n.dataset.k = claves[n.id]; });
  $('cajon').replaceChildren(form);
  $('cajon').showModal();
  (nuevo ? codigo : tipo).focus();
}
async function darDeBaja(a, msj) {
  if (!window.confirm('¿Dar de baja ' + a.codigo + '? Sus registros quedan guardados, pero deja de figurar en la lista y en la hoja de QR.')) return;
  try {
    const r = await fetch('/api/equipos/' + encodeURIComponent(a.codigo), { method: 'DELETE', headers: cabeceras() });
    if (!r.ok) { const j = await r.json().catch(() => ({})); msj.textContent = j.detail || 'No se pudo dar de baja.'; return; }
    $('cajon').close();
    toast('Dado de baja: ' + a.codigo);
    cargar();
  } catch (e) { msj.textContent = 'Sin conexión con el servidor.'; }
}

/* ---------------------------------------------------------------- informes e impresión */
function abrirInforme(consulta) {
  if (EN_APP && window.parent !== window && window.parent.ObsexPC) { window.parent.ObsexPC.ir('informes', consulta); return; }
  window.open('/informe.html?' + consulta, '_blank', 'noopener');
}
$('informe-activos').addEventListener('click', () => abrirInforme('tipo=' + (VEH ? 'flota' : 'equipos')));
$('nuevo').addEventListener('click', () => abrirCajon(null));
$('buscar').addEventListener('input', pintarTabla);
$('base').addEventListener('input', () => { try { localStorage.setItem('obsex.base', baseActual()); } catch (e) { /* ignorar */ } pintarHoja(); });
$('imprimir').addEventListener('click', () => {
  document.body.classList.add('imprime-qr');
  window.print();
  setTimeout(() => document.body.classList.remove('imprime-qr'), 500);
});

(async function iniciar() {
  let guardada = '';
  try { guardada = localStorage.getItem('obsex.base') || ''; } catch (e) { /* ignorar */ }
  let publica = '';
  try {
    const e = await (await fetch('/api/estado', { cache: 'no-store' })).json();
    publica = e.url_publica || ''; requierePin = !!e.requiere_pin;
    requiereSesion = !!e.requiere_sesion;
    if (requiereSesion && !EN_APP && window.ObsexAcceso) await window.ObsexAcceso.exigir({ rol: 'revisor' });
  } catch (e) { /* ignorar */ }
  // si esta página se abrió por el túnel, esa es la dirección buena; si no, la configurada o la última usada
  const local = /^(localhost|127\.|\[::1\])/i.test(location.hostname);
  $('base').value = !local ? location.origin : (publica || guardada || location.origin);
  cargar();
})();
