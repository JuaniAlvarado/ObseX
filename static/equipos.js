'use strict';
if (new URLSearchParams(location.search).has('app')) document.documentElement.classList.add('en-app');   // dentro de la aplicación de PC
/* ObseX, equipos y hoja de QR. El QR se genera acá, en el navegador (vendor/qrcode.js, licencia MIT),
   así no hace falta instalar nada en el servidor y la hoja usa la dirección que se le indique. */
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

let equipos = [];
let requierePin = false;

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

function pintar() {
  const base = baseActual();
  let aviso = '';
  if (!/^https?:\/\/[^\s/]+/i.test(base)) aviso = 'Escribí una dirección completa, por ejemplo https://algo.trycloudflare.com';
  else if (/^https?:\/\/(localhost|127\.|\[::1\])/i.test(base)) aviso = 'Esta dirección es de esta computadora: un celular no la puede abrir. Abrí esta página desde la dirección del túnel o pegala acá.';
  else if (/^http:\/\//i.test(base)) aviso = 'Con http el celular puede ver el informe y el instructivo, pero no deja grabar con el micrófono ni funciona sin conexión. Usá la dirección https del túnel.';
  $('aviso-base').textContent = aviso; $('aviso-base').hidden = !aviso;
  const valido = /^https?:\/\/[^\s/]+/i.test(base);
  $('hoja').replaceChildren(...equipos.map((e) => {
    const url = base + '/e/' + encodeURIComponent(e.codigo);
    const fijo = (t) => String(t).replace(/-/g, '\u2011');   // guion que no corta el renglón
    return el('div', { class: 'etiqueta-qr', 'data-codigo': e.codigo, 'data-url': url },
      valido ? svgQR(url) : el('div', { class: 'sin-qr' }, 'Sin dirección'),
      el('div', { class: 'datos' },
        el('div', { class: 'cod' }, fijo(e.codigo)),
        el('div', { class: 'nom' }, fijo(e.nombre)),
        e.ubicacion ? el('div', { class: 'ubi' }, e.ubicacion) : null),
      el('div', { class: 'ayuda' }, el('span', { class: 'marca' }, 'ObseX'), ' Escaneá con la cámara para registrar una condición, ver el informe o el instructivo. ',
        el('a', { class: 'no-imprimir', href: '/e/' + encodeURIComponent(e.codigo) }, 'Abrir acá')));
  }));
}

async function cargar() {
  try {
    const r = await fetch('/api/equipos', { cache: 'no-store' });
    equipos = (await r.json()).equipos || [];
  } catch (e) { $('form-msj').textContent = 'No se pudo leer la lista de equipos.'; }
  pintar();
}

$('base').addEventListener('input', () => { try { localStorage.setItem('obsex.base', baseActual()); } catch (e) { /* ignorar */ } pintar(); });
$('imprimir').addEventListener('click', () => window.print());
$('form-eq').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const cuerpo = { codigo: $('f-cod').value, nombre: $('f-nom').value, tipo: $('f-tipo').value, ubicacion: $('f-ubi').value };
  const cab = { 'Content-Type': 'application/json' };
  if (requierePin) cab['X-Pin'] = $('f-pin').value.trim();
  try {
    const r = await fetch('/api/equipos', { method: 'POST', headers: cab, body: JSON.stringify(cuerpo) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) { $('form-msj').textContent = r.status === 401 ? (requiereSesion ? 'Hace falta iniciar sesión como revisor.' : 'PIN incorrecto.') : (j.detail || 'No se pudo guardar.'); return; }
    $('form-msj').textContent = 'Guardado: ' + j.codigo;
    $('f-cod').value = ''; $('f-nom').value = ''; $('f-ubi').value = '';
    cargar();
  } catch (e) { $('form-msj').textContent = 'Sin conexión con el servidor.'; }
});

let requiereSesion = false;
const EN_APP = new URLSearchParams(location.search).get('app') === '1';
if (EN_APP) document.documentElement.classList.add('en-app');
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
  $('pin-fila').hidden = !requierePin;
  // si esta página se abrió por el túnel, esa es la dirección buena; si no, la configurada o la última usada
  const local = /^(localhost|127\.|\[::1\])/i.test(location.hostname);
  $('base').value = !local ? location.origin : (publica || guardada || location.origin);
  cargar();
})();
