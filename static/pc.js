'use strict';
/* ObseX, aplicación de PC: una ventana con la bandeja del revisor, los informes, los equipos, la flota y la conexión con el
   celular. Bandeja, informes, equipos y flota son las mismas páginas del servidor, mostradas adentro. */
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

const VISTAS = { bandeja: '/revisor.html?app=1', informes: '/informe.html?app=1', equipos: '/equipos.html?app=1', flota: '/flota.html?app=1' };
const TITULOS = { bandeja: 'Bandeja de revisión', informes: 'Informes', equipos: 'Equipos', flota: 'Flota' };
let vista = 'bandeja';
function ir(v) {
  vista = v;
  document.querySelectorAll('#pc-nav button').forEach((b) => b.classList.toggle('act', b.dataset.v === v));
  const marco = $('marco');
  marco.hidden = v === 'celular';
  $('vista-celular').hidden = v !== 'celular';
  if (VISTAS[v] && !marco.src.endsWith(VISTAS[v])) { marco.src = VISTAS[v]; marco.title = TITULOS[v]; }
}
document.querySelectorAll('#pc-nav button').forEach((b) => b.addEventListener('click', () => ir(b.dataset.v)));
// las páginas de adentro piden cambiar de sección (por ejemplo, la bandeja abre el informe de un caso)
window.ObsexPC = {
  ir(v, consulta) {
    ir(v);
    if (VISTAS[v] && consulta) { $('marco').src = VISTAS[v] + '&' + consulta; }
  },
};

function svgQR(texto) {
  const qr = qrcode(0, 'M'); qr.addData(texto); qr.make();
  const n = qr.getModuleCount(), m = 4, lado = n + m * 2;   // 4 módulos de margen: se lee bien también sobre el tema noche
  let d = '';
  for (let f = 0; f < n; f++) for (let c = 0; c < n; c++) if (qr.isDark(f, c)) d += 'M' + (c + m) + ' ' + (f + m) + 'h1v1h-1z';
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 ' + lado + ' ' + lado); svg.setAttribute('role', 'img'); svg.setAttribute('shape-rendering', 'crispEdges');
  svg.setAttribute('aria-label', 'Código QR para abrir ObseX en el celular');
  const fondo = document.createElementNS(NS, 'rect'); fondo.setAttribute('width', lado); fondo.setAttribute('height', lado);
  const camino = document.createElementNS(NS, 'path'); camino.setAttribute('d', d);
  // Papel blanco y tinta casi negra en los dos temas (máximo contraste). Van por style: un atributo fill no entiende var().
  fondo.style.fill = 'var(--qr-papel)'; camino.style.fill = 'var(--qr-tinta)';
  svg.append(fondo, camino);
  return svg;
}

let firma = '';
async function refrescar() {
  let e, g;
  try {
    e = await (await fetch('/api/pc/estado', { cache: 'no-store' })).json();
    g = await (await fetch('/api/estado', { cache: 'no-store' })).json();
  } catch (er) { $('pc-estado').replaceChildren(el('span', { class: 'chip red off' }, 'El servidor no responde')); return; }
  const f = JSON.stringify([e, g.pendientes, g.procesando]);
  if (f === firma) return;
  firma = f;
  const iaReal = e.modo_estructura === 'real', vozReal = e.modo_transcripcion === 'real';
  const t = e.tunel || {};
  const url = e.url_publica || '';
  // columna izquierda
  $('pc-pend').hidden = !g.pendientes; $('pc-pend').textContent = g.pendientes;
  $('pc-alerta').hidden = iaReal && vozReal && t.estado === 'activo';
  // estado en tres renglones cortos; lo simulado lleva punto ámbar y la palabra (regla 1)
  $('pc-estado').replaceChildren(
    el('span', { class: 'pc-est ' + (iaReal ? 'on' : 'prueba'), title: iaReal ? 'Modelo: ' + e.modelo : 'Modo de prueba: la ficha sale de reglas simples' }, iaReal ? 'IA conectada' : 'IA simulada'),
    el('span', { class: 'pc-est ' + (vozReal ? 'on' : 'prueba'), title: vozReal ? 'Modelo: ' + e.stt_modelo : 'Falta la clave de ElevenLabs' }, vozReal ? 'Voz conectada' : 'Voz sin clave'),
    el('span', { class: 'pc-est ' + (t.estado === 'activo' ? 'on' : '') },
      t.estado === 'activo' ? 'Celular: conectado' : t.estado === 'iniciando' ? 'Celular: abriendo túnel…' : 'Celular: sin dirección https'));
  // vista Celular: QR y dirección
  $('qr-cel').replaceChildren(url ? svgQR(url) : el('div', { class: 'pc-sin-qr' }, t.estado === 'iniciando' ? 'Abriendo el túnel…' : 'Todavía no hay dirección para el celular'));
  $('url-cel').textContent = url;
  $('copiar-url').hidden = !url;
  $('copiar-url').onclick = () => navigator.clipboard.writeText(url).then(() => toast('Dirección copiada'), () => toast('No se pudo copiar: seleccioná el texto'));
  // túnel
  const tc = [el('h3', {}, 'Conexión con el celular')];
  if (t.estado === 'activo') tc.push(el('p', {}, 'Lista. El celular entra por una dirección https, así que puede grabar y funcionar sin señal.'),
    el('p', { class: 'suave' }, 'Esta dirección cambia cada vez que se cierra y se vuelve a abrir ObseX. Los QR de los equipos hay que imprimirlos después de abrirla por última vez.'));
  else if (t.estado === 'iniciando') tc.push(el('p', {}, t.detalle || 'Abriendo el túnel…'));
  else if (t.estado === 'no_instalado' || t.estado === 'no_gestionado') tc.push(
    el('p', { class: 'error' }, 'Falta cloudflared, el programa que le da al celular una dirección https.'),
    el('p', {}, 'Abrí una ventana de comandos, pegá esto y, cuando termine, cerrá y volvé a abrir ObseX:'),
    el('pre', { class: 'pc-cmd' }, 'winget install --id Cloudflare.cloudflared'),
    el('p', { class: 'suave' }, 'Otra forma: bajar cloudflared-windows-amd64.exe de la página de Cloudflare y dejarlo en la carpeta de ObseX.'));
  else tc.push(el('p', { class: 'error' }, 'El túnel no está andando.'), el('p', { class: 'suave' }, t.detalle || ''),
    el('p', {}, 'Probá con otra red (por ejemplo, los datos de un celular) y volvé a abrir ObseX.'));
  $('tunel-caja').replaceChildren(...tc);
  // claves
  const cc = [el('h3', {}, 'Claves de los servicios')];
  cc.push(el('p', {}, el('strong', {}, 'Claude (ordena el relato): '), iaReal ? 'cargada.' : 'falta ANTHROPIC_API_KEY.'),
    el('p', {}, el('strong', {}, 'ElevenLabs (voz a texto): '), vozReal ? 'cargada.' : 'falta ELEVENLABS_API_KEY.'));
  if (!iaReal || !vozReal) cc.push(el('p', { class: 'suave' }, 'Sin las claves ObseX anda en modo de prueba y lo avisa en pantalla. Las claves se pegan en el archivo .env, cada una después del signo igual, y quedan solo en esta computadora.'));
  cc.push(el('div', { class: 'pc-fila' },
    el('button', { class: 'secundario', type: 'button', onclick: async () => {
      try { const r = await fetch('/api/pc/abrir-claves', { method: 'POST' }); if (!r.ok) throw new Error((await r.json()).detail); toast('Se abrió el archivo de claves'); }
      catch (er) { toast(er.message || 'No se pudo abrir'); }
    } }, 'Abrir el archivo de claves'),
    el('button', { class: 'secundario', type: 'button', onclick: async () => {
      try { await fetch('/api/pc/recargar-claves', { method: 'POST' }); firma = ''; await refrescar(); toast('Claves recargadas'); }
      catch (er) { toast('No se pudo recargar'); }
    } }, 'Ya las guardé: recargar')),
    el('p', { class: 'suave pc-ruta' }, e.archivo_claves));
  $('claves-caja').replaceChildren(...cc);
  // PIN
  const pinCaja = $('pin-caja2');
  pinCaja.hidden = !e.pin;
  if (e.pin) pinCaja.replaceChildren(el('h3', {}, 'Panel del revisor desde otro equipo'),
    el('p', {}, 'En esta computadora el panel abre directo. Desde otro equipo pide este PIN: ', el('strong', { class: 'pc-pin' }, e.pin)),
    e.pin_generado ? el('p', { class: 'suave' }, 'Se genera uno nuevo cada vez que se abre ObseX. Para fijarlo, escribilo en PIN_REVISOR dentro del archivo de claves.') : null);
}
$('pc-apagar').addEventListener('click', async () => {
  if (!window.confirm('Se apaga ObseX en esta computadora. El celular deja de poder enviar y la dirección cambia al volver a abrir. ¿Apagar?')) return;
  try {
    const r = await fetch('/api/pc/apagar', { method: 'POST' });
    if (!r.ok) throw new Error((await r.json()).detail || 'No se pudo apagar');
    document.body.replaceChildren(el('p', { style: 'padding:40px;font-size:1.1rem' }, 'ObseX se apagó. Ya podés cerrar esta ventana.'));
  } catch (er) { toast(er.message); }
});

/* ---------------------------------------------------------------- foto de fondo
   Se achica a 1920 px para que el celular la cargue rápido, y se guarda en la carpeta de datos. */
async function reducirFoto(archivo) {
  const bmp = await createImageBitmap(archivo);
  const k = Math.min(1, 1920 / Math.max(bmp.width, bmp.height));
  const c = document.createElement('canvas');
  c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
  c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((listo) => c.toBlob(listo, 'image/jpeg', 0.84));
}
$('foto-elegir').addEventListener('click', () => $('foto-archivo').click());
$('foto-archivo').addEventListener('change', async (ev) => {
  const archivo = ev.target.files[0];
  ev.target.value = '';
  if (!archivo) return;
  try {
    let cuerpo = archivo;
    try { cuerpo = (await reducirFoto(archivo)) || archivo; } catch (e) { /* se manda como está */ }
    const r = await fetch('/api/pc/portada', { method: 'POST', body: cuerpo });
    if (!r.ok) throw new Error((await r.json()).detail || 'No se pudo guardar la foto');
    location.reload();
  } catch (er) { toast(er.message); }
});
$('foto-quitar').addEventListener('click', async () => {
  try { await fetch('/api/pc/portada', { method: 'DELETE' }); location.reload(); } catch (er) { toast('No se pudo cambiar'); }
});

/* ---------------------------------------------------------------- inicio de sesión
   La bandeja se carga recién después de entrar. Sin contraseña definida, la aplicación abre directo
   y ofrece activarla (la primera vez lo pregunta sola). */
function pintarSesion(s) {
  $('pc-usuario').hidden = !s;
  $('pc-salir').hidden = !s;
  $('pc-activar').hidden = !!s;
  if (!s) return;
  $('pc-avatar').textContent = (s.nombre || '?').trim()[0].toUpperCase();
  $('pc-nombre').textContent = s.nombre;
  $('pc-correo').textContent = s.email;
}
$('pc-salir').addEventListener('click', async () => { await window.ObsexAcceso.salir(); location.reload(); });
$('pc-activar').addEventListener('click', async () => { const s = await window.ObsexAcceso.configurar(); if (s) location.reload(); });
(async function arrancar() {
  let s = null;
  try { s = await window.ObsexAcceso.exigir({ rol: 'revisor', ofrecerConfigurar: true }); } catch (e) { /* sin inicio de sesión */ }
  pintarSesion(s);
  document.body.classList.remove('esperando');
  $('marco').src = VISTAS.bandeja;
  refrescar();
  setInterval(refrescar, 3000);
})();
