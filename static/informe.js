'use strict';
if (new URLSearchParams(location.search).has('app')) document.documentElement.classList.add('en-app');   // dentro de la aplicación de PC
/* ObseX, informes para imprimir, guardar como PDF o mandar por correo: resumen del período, un caso, un equipo o vehículo,
   la flota y los equipos. Se arman acá con los mismos datos que ve el revisor; no se agrega nada que no esté guardado.
   - Lo que salió del modo de prueba lleva el rótulo en la hoja (regla 1).
   - Una ficha sin revisar dice que la propuso la IA y que falta que la revise una persona (regla 2).
   - "Enviar" abre el programa de correo con el texto (mailto); el PDF se guarda desde Imprimir y se adjunta. */
const $ = (id) => document.getElementById(id);
function el(tag, props, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === 'class') n.className = v;
    else if (k === 'html') n.innerHTML = v;   // solo para el logo, texto fijo de este archivo
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? '' : v);
  }
  for (const h of hijos.flat(Infinity)) if (h != null && h !== false) n.append(h.nodeType ? h : document.createTextNode(h));
  return n;
}
let _toast;
function toast(msg) { const t = $('toast'); t.textContent = msg; t.hidden = false; clearTimeout(_toast); _toast = setTimeout(() => { t.hidden = true; }, 3200); }

const LOGO = '<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" style="fill:var(--qr-tinta)"/><path d="M16 7.5v17M7.5 16h17M10 10l12 12M22 10L10 22" style="stroke:var(--qr-papel)" stroke-width="2.7" stroke-linecap="round" fill="none"/></svg>';
const TIPOS_COND = {
  equipo_rotativo_o_maquinaria: 'Equipo rotativo o maquinaria', electrico: 'Eléctrico', izaje: 'Izaje',
  derrame_o_fuga: 'Derrame o fuga', gas_o_incendio: 'Gas o incendio', epp: 'Elementos de protección personal',
  orden_y_limpieza: 'Orden y limpieza', transito_y_vial: 'Tránsito y vial', quimicos_y_residuos: 'Químicos y residuos',
  senalizacion: 'Señalización', otra: 'Otra',
};
const CAMPOS = [
  ['tipo_condicion', 'Tipo de condición', (v) => TIPOS_COND[v] || v],
  ['prioridad_sugerida', 'Prioridad', (v) => ({ alta: 'Alta', media: 'Media', baja: 'Baja' }[v] || v)],
  ['lugar', 'Lugar'], ['tarea_en_curso', 'Tarea en curso'], ['descripcion', 'Descripción'], ['potencial_dano', 'Qué podría pasar'],
  ['exposicion_personas', 'Personas expuestas', (v) => ({ si: 'Sí', no: 'No', no_se: 'No se sabe' }[v] || v)],
  ['control_afectado', 'Control que falta o está degradado'], ['accion_inmediata', 'Qué hizo la persona en el momento'],
  ['casi_accidente_o_evento', 'Casi accidente o hecho ocurrido', (v) => (v ? 'Sí' : 'No')],
  ['urgente_ahora', 'Peligro inmediato', (v) => (v ? 'Sí' : 'No')],
  ['motivo_prioridad', 'Motivo de la prioridad'],
];
const ESTADO = { pendiente: 'Pendiente de revisión', aprobada: 'Aprobada', corregida: 'Corregida y aprobada', descartada: 'Descartada' };
const PRIORIDAD = { alta: 'Alta', media: 'Media', baja: 'Baja' };
const TIPOS_ACTIVO = { bomba_centrifuga: 'Bomba centrífuga', compresor: 'Compresor', tanque: 'Tanque', tablero: 'Tablero', camioneta: 'Camioneta',
  camion: 'Camión', utilitario: 'Utilitario', automovil: 'Automóvil', maquinaria_vial: 'Máquina vial', otro: 'Otro' };
const SITUACION = { operativo: 'Operativo', atencion: 'Con novedades', fuera_servicio: 'Fuera de servicio' };
const INFORMES = [
  ['periodo', 'Resumen del período', 'Condiciones registradas entre dos fechas'],
  ['activo', 'Equipo o vehículo', 'Historial de un activo'],
  ['flota', 'Flota', 'Situación y vencimientos de los vehículos'],
  ['equipos', 'Equipos', 'Situación de los equipos'],
  ['caso', 'Un caso', 'Se abre desde la bandeja'],
];

const params = new URLSearchParams(location.search);
const EN_APP = params.get('app') === '1';
let tipo = INFORMES.some((x) => x[0] === params.get('tipo')) ? params.get('tipo') : 'periodo';
let requierePin = false, requiereSesion = false, sesion = null;
let pin = '';
try { pin = sessionStorage.getItem('obsex.pin') || ''; } catch (e) { /* ignorar */ }
let texto = { asunto: '', cuerpo: '' };   // versión en texto del informe pintado, para el correo y para copiar

// Fechas en hora local: el servidor guarda `recibido` en UTC, y lo que se recibe a las 22:30 en la Argentina (UTC-3) es
// del mismo día, no del siguiente.
const diaLocal = (d) => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const hoyISO = () => diaLocal(new Date());
const haceDias = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return diaLocal(d); };
const fechaHora = (iso) => (iso ? new Date(iso).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '');
const fecha = (iso) => (iso ? new Date(iso + (iso.length === 10 ? 'T12:00:00' : '')).toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '');
const miles = (n) => (n == null ? '' : Number(n).toLocaleString('es-AR'));
const numCaso = (rid, idx) => String(rid).slice(0, 8).toUpperCase() + '-' + (Number(idx) + 1);

async function api(url) {
  const h = {};
  if (requierePin && pin) h['X-Pin'] = pin;
  const r = await fetch(url, { cache: 'no-store', headers: h });
  if (r.status === 401) throw new Error('Hace falta entrar como revisor para ver este informe.');
  if (!r.ok) { let j = {}; try { j = await r.json(); } catch (e) { /* sin cuerpo */ } throw new Error(j.detail || 'No se pudo leer (' + r.status + ')'); }
  return r.json();
}

/* ---------------------------------------------------------------- piezas de la hoja */
function cabecera(titulo, n, estado) {
  return el('header', { class: 'hi-cab' },
    el('div', {}, el('div', { class: 'hi-marca', html: LOGO + '<span>ObseX</span>' }), el('h2', { class: 'hi-titulo' }, titulo),
      estado ? el('span', { class: 'hi-estado' }, estado) : null),
    el('div', { class: 'hi-meta' }, n ? [el('b', {}, n), el('br')] : null, 'Emitido el ' + fechaHora(new Date().toISOString()),
      sesion ? [el('br'), 'por ' + (sesion.nombre || sesion.email)] : null));
}
const seccion = (titulo, ...hijos) => el('section', { class: 'hi-sec' }, el('h3', {}, titulo), hijos);
function datos(pares) {
  return el('dl', { class: 'hi-datos' }, pares.filter(Boolean).map(([k, v]) => [el('dt', {}, k),
    el('dd', { class: v == null || v === '' ? 'falta' : '' }, v == null || v === '' ? 'No se dijo' : v)]));
}
function tabla(cols, filas, num) {
  num = num || [];
  return el('table', { class: 'hi-tabla' },
    el('thead', {}, el('tr', {}, cols.map((c, i) => el('th', { class: num.includes(i) ? 'num' : '' }, c)))),
    el('tbody', {}, filas.length ? filas.map((f) => el('tr', {}, f.map((v, i) => el('td', { class: num.includes(i) ? 'num' : '' }, v == null ? '' : v))))
      : el('tr', {}, el('td', { colspan: cols.length }, 'Sin datos.'))));
}
const totales = (pares) => el('div', { class: 'hi-totales' }, pares.map(([n, t]) => el('div', {}, el('b', {}, String(n)), el('span', {}, t))));
const firmas = (a, b) => el('div', { class: 'hi-firmas' }, el('div', {}, a), el('div', {}, b));
const pie = (extra) => el('footer', { class: 'hi-pie' }, el('span', {}, 'ObseX · registro de condiciones observadas en campo. La aplicación no reemplaza el aviso por radio o teléfono ante un peligro inmediato.'), el('span', {}, extra || ''));

/* ---------------------------------------------------------------- informes */
async function informeCaso() {
  const r = params.get('r'), i = params.get('i');
  if (!r || i == null) return [el('p', {}, 'Para el informe de un caso, abrilo desde la bandeja con el botón "Informe del caso".')];
  const d = await api('/api/observaciones/' + encodeURIComponent(r) + '/' + encodeURIComponent(i));
  const fin = d.datos_final, ia = d.datos_ia;
  const n = 'Caso ' + numCaso(d.registro_id, d.idx);
  const estado = d.resuelta_en ? 'Resuelta' : ESTADO[d.estado] || d.estado;
  const corregidos = CAMPOS.filter(([k]) => JSON.stringify(ia[k]) !== JSON.stringify(fin[k])).map(([, t]) => t);
  const pares = CAMPOS.map(([k, t, f]) => [t, fin[k] == null || fin[k] === '' ? null : (f ? f(fin[k]) : fin[k])]);
  const activo = d.equipo ? [d.equipo.clase === 'vehiculo' ? 'Vehículo' : 'Equipo', d.equipo.codigo + (d.equipo.nombre ? ' · ' + d.equipo.nombre : '') + (d.equipo.registrado ? '' : ' (no figura en la lista)')] : null;
  const relato = [d.texto_tipeado, d.transcripcion].filter(Boolean).join('\n');
  const hoja = [
    cabecera('Informe de condición observada', n, estado),
    d.modo === 'simulado' ? el('div', { class: 'hi-simulado' }, 'Simulado: esta ficha se armó en modo de prueba, con reglas simples y sin IA. No es un registro real.') : null,
    fin.urgente_ahora ? el('div', { class: 'hi-urgente' }, 'Peligro inmediato. Confirmar por radio o teléfono que ya se avisó: la aplicación no avisa sola.') : null,
    el('h2', { style: 'font-size:17px;margin:4px 0 0' }, fin.resumen),
    seccion('Datos', datos([activo, ['Recibido', fechaHora(d.recibido)], ['Reportó', d.reportante || 'Sin firma'], ...pares])),
    seccion('Relato original', el('p', { class: 'hi-texto' }, relato || 'Sin texto.'),
      d.respuesta ? [el('p', { style: 'margin:8px 0 0;font-weight:700' }, 'Respuesta a la repregunta'), el('p', { class: 'hi-texto' }, d.respuesta)] : null),
    d.tiene_foto ? seccion('Foto', el('img', { class: 'hi-foto', alt: 'Foto del registro', src: '/api/registros/' + encodeURIComponent(d.registro_id) + '/foto' })) : null,
    seccion('Revisión', datos([
      ['Estado', estado],
      ['Origen de la ficha', d.origen === 'manual' ? 'Completada a mano' : d.modo === 'real' ? 'Propuesta por la IA' : 'Armada con reglas simuladas (modo de prueba)'],
      ['Revisó', d.estado === 'pendiente' ? 'Todavía no la revisó una persona' : (d.revisor || 'Sin nombre') + (d.revisado_en ? ' · ' + fechaHora(d.revisado_en) : '')],
      d.estado !== 'pendiente' ? ['Campos corregidos', corregidos.length ? corregidos.join(', ') : 'Ninguno: se aprobó como estaba'] : null,
      ['Resuelta', d.resuelta_en ? fechaHora(d.resuelta_en) : 'No'],
    ])),
    firmas('Firma y aclaración de quien revisó (HSE)', 'Firma y aclaración del responsable del área'),
    pie(n),
  ];
  texto = {
    asunto: 'ObseX · ' + n + ' · ' + fin.resumen,
    cuerpo: [
      'Informe de condición observada · ' + n, 'Estado: ' + estado,
      d.modo === 'simulado' ? 'SIMULADO: ficha armada en modo de prueba, no es un registro real.' : null,
      fin.urgente_ahora ? 'PELIGRO INMEDIATO: confirmar por radio o teléfono que ya se avisó.' : null,
      '', 'Resumen: ' + fin.resumen, activo ? activo.join(': ') : null, 'Recibido: ' + fechaHora(d.recibido), 'Reportó: ' + (d.reportante || 'Sin firma'),
      ...pares.map(([t, v]) => t + ': ' + (v == null ? 'No se dijo' : v)),
      '', 'Relato: ' + (relato || 'Sin texto.'),
      '', 'Revisó: ' + (d.estado === 'pendiente' ? 'todavía no la revisó una persona' : (d.revisor || 'sin nombre')),
    ].filter((x) => x != null).join('\n'),
  };
  return hoja;
}

async function informePeriodo() {
  const desde = params.get('desde') || haceDias(30), hasta = params.get('hasta') || hoyISO();
  const filtro = params.get('estado') || 'todas', conDescartadas = params.get('descartadas') === '1';
  const b = await api('/api/bandeja?filtro=todas');
  const enRango = (it) => { if (!it.recibido) return false; const f = diaLocal(new Date(it.recibido)); return f >= desde && f <= hasta; };
  let items = b.items.filter(enRango).filter((it) => conDescartadas || it.estado !== 'descartada');
  const abierta = (it) => (it.estado === 'aprobada' || it.estado === 'corregida') && !it.resuelta;
  if (filtro === 'pendientes') items = items.filter((it) => it.estado === 'pendiente');
  if (filtro === 'abiertas') items = items.filter(abierta);
  if (filtro === 'resueltas') items = items.filter((it) => it.resuelta);
  items.sort((a, z) => (a.recibido < z.recibido ? 1 : -1));
  const cuenta = (fn) => items.filter(fn).length;
  const simuladas = cuenta((it) => it.modo === 'simulado');
  const porTipo = {};
  items.forEach((it) => { porTipo[it.tipo] = (porTipo[it.tipo] || 0) + 1; });
  const estadoDe = (it) => (it.resuelta ? 'Resuelta' : ESTADO[it.estado] || it.estado);
  const filas = items.map((it) => [fechaHora(it.recibido), (it.urgente ? '▲ ' : '') + it.resumen, it.equipo ? it.equipo + (it.equipo_nombre ? ' · ' + it.equipo_nombre : '') : (it.lugar || ''), PRIORIDAD[it.prioridad] || it.prioridad, estadoDe(it)]);
  const titulo = 'Resumen de condiciones observadas';
  const rango = fecha(desde) + ' al ' + fecha(hasta);
  const sinOrdenar = (b.sin_ordenar || []).filter(enRango).length;
  const hoja = [
    cabecera(titulo, 'Período ' + rango),
    simuladas ? el('div', { class: 'hi-simulado' }, 'Simulado: ' + simuladas + ' de ' + items.length + ' fichas se armaron en modo de prueba, con reglas simples y sin IA.') : null,
    totales([[items.length, 'condiciones'], [cuenta((it) => it.estado === 'pendiente'), 'sin revisar'], [cuenta(abierta), 'abiertas'], [cuenta((it) => it.resuelta), 'resueltas']]),
    cuenta((it) => it.urgente && !it.resuelta) ? el('div', { class: 'hi-urgente', style: 'margin-top:12px' }, cuenta((it) => it.urgente && !it.resuelta) + ' con peligro inmediato sin resolver.') : null,
    seccion('Por prioridad', tabla(['Prioridad', 'Cantidad'], ['alta', 'media', 'baja'].map((p) => [PRIORIDAD[p], cuenta((it) => it.prioridad === p)]), [1])),
    seccion('Por tipo de condición', tabla(['Tipo', 'Cantidad'], Object.entries(porTipo).sort((a, z) => z[1] - a[1]).map(([t, n]) => [TIPOS_COND[t] || t, n]), [1])),
    seccion('Detalle', tabla(['Fecha', 'Resumen', 'Lugar o activo', 'Prioridad', 'Estado'], filas)),
    sinOrdenar ? el('p', { style: 'font-size:11.5px;margin:8px 0 0' }, 'Además hay ' + sinOrdenar + (sinOrdenar === 1 ? ' registro' : ' registros') + ' del período que todavía no se ordenaron en una ficha.') : null,
    firmas('Firma y aclaración (HSE)', 'Firma y aclaración (Gerencia o jefe de sitio)'),
    pie('Período ' + rango),
  ];
  texto = {
    asunto: 'ObseX · ' + titulo + ' · ' + rango,
    cuerpo: [titulo, 'Período: ' + rango, simuladas ? 'SIMULADO: ' + simuladas + ' fichas en modo de prueba.' : null, '',
      'Condiciones: ' + items.length + ' · sin revisar: ' + cuenta((it) => it.estado === 'pendiente') + ' · abiertas: ' + cuenta(abierta) + ' · resueltas: ' + cuenta((it) => it.resuelta),
      '', ...filas.map((f) => '- ' + f.join(' · '))].filter((x) => x != null).join('\n'),
  };
  return hoja;
}

async function informeActivos(clase) {
  const veh = clase === 'vehiculo';
  const a = (await api('/api/activos?clase=' + clase)).activos;
  const venc = (x, k) => (x[k] ? fecha(x[k]) + (x.vencimientos[k] === 'vencido' ? ' (vencido)' : x.vencimientos[k] === 'pronto' ? ' (pronto)' : '') : '—');
  const filas = a.map((x) => veh
    ? [x.codigo, x.nombre, miles(x.km), venc(x, 'revision_vence'), venc(x, 'seguro_vence'), venc(x, 'service_vence'), SITUACION[x.situacion], x.fichas.abiertas]
    : [x.codigo, x.nombre, x.ubicacion || '', x.responsable || '—', venc(x, 'service_vence'), SITUACION[x.situacion], x.fichas.abiertas]);
  const avisos = [];
  a.forEach((x) => Object.entries(x.vencimientos || {}).forEach(([k, v]) => {
    if (v === 'vencido' || v === 'pronto') avisos.push([x.codigo, { revision_vence: 'VTV / RTO', seguro_vence: 'Seguro', service_vence: 'Service' }[k], fecha(x[k]), v === 'vencido' ? 'Vencido' : 'Vence en menos de 30 días']);
  }));
  const fuera = a.filter((x) => x.fuera_servicio);
  const titulo = veh ? 'Informe de flota' : 'Informe de equipos';
  const simuladas = a.reduce((n, x) => n + ((x.fichas && x.fichas.simuladas) || 0), 0);
  const avisoSim = simuladas ? 'Simulado: ' + simuladas + (simuladas === 1 ? ' condición contada en esta hoja se armó' : ' condiciones contadas en esta hoja se armaron') + ' en modo de prueba, con reglas simples y sin IA.' : null;
  const hoja = [
    cabecera(titulo, (veh ? 'Vehículos: ' : 'Equipos: ') + a.length),
    avisoSim ? el('div', { class: 'hi-simulado' }, avisoSim) : null,
    totales([[a.length, veh ? 'vehículos' : 'equipos'], [a.filter((x) => x.situacion === 'operativo').length, 'operativos'],
      [a.filter((x) => x.situacion === 'atencion').length, 'con novedades'], [fuera.length, 'fuera de servicio']]),
    seccion(veh ? 'Vehículos' : 'Equipos', tabla(veh ? ['Patente', 'Vehículo', 'Km', 'VTV / RTO', 'Seguro', 'Service', 'Situación', 'Abiertas'] : ['Código', 'Equipo', 'Ubicación', 'Responsable', 'Service', 'Situación', 'Abiertas'], filas, veh ? [2, 7] : [6])),
    seccion('Vencimientos vencidos o próximos', tabla(['Código', 'Qué', 'Fecha', 'Situación'], avisos)),
    fuera.length ? seccion('Fuera de servicio', tabla(['Código', 'Nombre', 'Condiciones abiertas'], fuera.map((x) => [x.codigo, x.nombre, x.fichas.abiertas]))) : null,
    firmas('Firma y aclaración (responsable de ' + (veh ? 'flota' : 'mantenimiento') + ')', 'Firma y aclaración (HSE)'),
    pie(titulo),
  ];
  texto = { asunto: 'ObseX · ' + titulo, cuerpo: [titulo, simuladas ? 'SIMULADO: ' + simuladas + ' condiciones en modo de prueba.' : null, '', ...filas.map((f) => '- ' + f.join(' · ')), avisos.length ? '\nVencimientos:' : null, ...avisos.map((f) => '- ' + f.join(' · '))].filter((x) => x != null).join('\n') };
  return hoja;
}

async function informeActivo() {
  const codigo = (params.get('codigo') || '').toUpperCase();
  if (!codigo) return [el('p', {}, 'Elegí un equipo o un vehículo a la izquierda.')];
  const [act, b] = await Promise.all([api('/api/activos'), api('/api/bandeja?filtro=todas')]);
  const x = act.activos.find((y) => y.codigo === codigo);
  if (!x) return [el('p', {}, 'No se encontró ' + codigo + '.')];
  const veh = x.clase === 'vehiculo';
  const items = b.items.filter((it) => it.equipo === codigo && it.estado !== 'descartada').sort((a, z) => (a.recibido < z.recibido ? 1 : -1));
  const filas = items.map((it) => [fechaHora(it.recibido), (it.urgente ? '▲ ' : '') + it.resumen, PRIORIDAD[it.prioridad] || it.prioridad, it.resuelta ? 'Resuelta' : ESTADO[it.estado] || it.estado]);
  const simuladas = items.filter((it) => it.modo === 'simulado').length;
  const titulo = veh ? 'Historial del vehículo' : 'Historial del equipo';
  const hoja = [
    cabecera(titulo, codigo, SITUACION[x.situacion]),
    simuladas ? el('div', { class: 'hi-simulado' }, 'Simulado: ' + simuladas + ' de ' + items.length + ' fichas se armaron en modo de prueba, con reglas simples y sin IA.') : null,
    x.fuera_servicio ? el('div', { class: 'hi-urgente' }, (veh ? 'Vehículo' : 'Equipo') + ' fuera de servicio: no se usa hasta repararlo.') : null,
    seccion('Datos', datos(veh ? [
      ['Patente', x.codigo], ['Descripción', x.nombre], ['Tipo', TIPOS_ACTIVO[x.tipo]], ['Marca y modelo', [x.marca, x.modelo].filter(Boolean).join(' ') || null],
      ['Año', x.anio], ['Km (última lectura)', miles(x.km) || null], ['Base', x.ubicacion], ['Responsable', x.responsable],
      ['VTV / RTO', x.revision_vence ? fecha(x.revision_vence) : null], ['Seguro', x.seguro_vence ? fecha(x.seguro_vence) : null], ['Próximo service', x.service_vence ? fecha(x.service_vence) : null],
    ] : [
      ['Código', x.codigo], ['Nombre', x.nombre], ['Tipo', TIPOS_ACTIVO[x.tipo]], ['Ubicación', x.ubicacion], ['Responsable', x.responsable],
      ['Próximo service', x.service_vence ? fecha(x.service_vence) : null],
    ])),
    totales([[x.fichas.total, 'condiciones'], [x.fichas.en_revision, 'sin revisar'], [x.fichas.abiertas, 'abiertas'], [x.fichas.resueltas, 'resueltas']]),
    seccion('Condiciones registradas', tabla(['Fecha', 'Resumen', 'Prioridad', 'Estado'], filas)),
    firmas('Firma y aclaración (responsable)', 'Firma y aclaración (HSE)'),
    pie(codigo),
  ];
  texto = { asunto: 'ObseX · ' + titulo + ' ' + codigo, cuerpo: [titulo + ' ' + codigo + ' · ' + x.nombre, 'Situación: ' + SITUACION[x.situacion],
    simuladas ? 'SIMULADO: ' + simuladas + ' de ' + items.length + ' fichas en modo de prueba.' : null, '', ...filas.map((f) => '- ' + f.join(' · '))].filter((l) => l != null).join('\n') };
  return hoja;
}

/* ---------------------------------------------------------------- opciones y pintado */
function irA(nuevos) {
  const p = new URLSearchParams(location.search);
  Object.entries(nuevos).forEach(([k, v]) => { if (v == null || v === '') p.delete(k); else p.set(k, v); });
  history.replaceState(null, '', '?' + p.toString());
  params.forEach((_, k) => params.delete(k));
  p.forEach((v, k) => params.set(k, v));
  pintar();
}
async function pintarOpciones() {
  $('tipos').replaceChildren(...INFORMES.map(([t, nombre, ayuda]) => el('button', { type: 'button', 'aria-pressed': String(t === tipo), class: t === tipo ? 'act' : '',
    disabled: t === 'caso' && !params.get('r'), onclick: () => { if (t === tipo) return; tipo = t; irA({ tipo: t, r: null, i: null, codigo: null }); } },
    nombre, el('small', {}, ayuda))));
  const op = [];
  if (tipo === 'periodo') {
    const desde = el('input', { type: 'date', id: 'o-desde', value: params.get('desde') || haceDias(30) });
    const hasta = el('input', { type: 'date', id: 'o-hasta', value: params.get('hasta') || hoyISO() });
    const est = el('select', { id: 'o-estado' }, [['todas', 'Todas'], ['pendientes', 'Sin revisar'], ['abiertas', 'Aprobadas y abiertas'], ['resueltas', 'Resueltas']]
      .map(([v, t]) => { const o = el('option', { value: v }, t); if ((params.get('estado') || 'todas') === v) o.selected = true; return o; }));
    const desc = el('input', { type: 'checkbox', id: 'o-desc' }); desc.checked = params.get('descartadas') === '1';
    const aplicar = () => irA({ desde: desde.value, hasta: hasta.value, estado: est.value, descartadas: desc.checked ? '1' : null });
    [desde, hasta, est, desc].forEach((n) => n.addEventListener('change', aplicar));
    op.push(el('div', { class: 'inf-fila2' }, el('div', {}, el('label', { for: 'o-desde' }, 'Desde'), desde), el('div', {}, el('label', { for: 'o-hasta' }, 'Hasta'), hasta)),
      el('div', {}, el('label', { for: 'o-estado' }, 'Estado'), est),
      el('label', { for: 'o-desc', style: 'display:flex;gap:8px;align-items:center;color:var(--texto)' }, desc, 'Incluir descartadas'));
  } else if (tipo === 'activo') {
    let lista = [];
    try { lista = (await api('/api/activos')).activos; } catch (e) { /* el informe muestra el error */ }
    const sel = el('select', { id: 'o-activo' }, el('option', { value: '' }, 'Elegí uno…'),
      el('optgroup', { label: 'Equipos' }, lista.filter((x) => x.clase !== 'vehiculo').map((x) => el('option', { value: x.codigo }, x.codigo + ' · ' + x.nombre))),
      el('optgroup', { label: 'Vehículos' }, lista.filter((x) => x.clase === 'vehiculo').map((x) => el('option', { value: x.codigo }, x.codigo + ' · ' + x.nombre))));
    sel.value = (params.get('codigo') || '').toUpperCase();
    sel.addEventListener('change', () => irA({ codigo: sel.value }));
    op.push(el('div', {}, el('label', { for: 'o-activo' }, 'Equipo o vehículo'), sel));
  } else if (tipo === 'caso') {
    op.push(el('p', { class: 'suave', style: 'margin:0;font-size:.82rem' }, params.get('r') ? 'Caso ' + numCaso(params.get('r'), params.get('i') || 0) + '. Para otro, abrilo desde la bandeja.' : 'Abrí el caso desde la bandeja con "Informe del caso".'));
  }
  $('opciones').replaceChildren(...op);
}
async function pintar() {
  await pintarOpciones();
  $('hoja').replaceChildren(el('p', { class: 'suave' }, 'Armando el informe…'));
  texto = { asunto: '', cuerpo: '' };
  try {
    const hoja = tipo === 'caso' ? await informeCaso() : tipo === 'activo' ? await informeActivo()
      : tipo === 'flota' ? await informeActivos('vehiculo') : tipo === 'equipos' ? await informeActivos('equipo') : await informePeriodo();
    $('hoja').replaceChildren(...hoja.flat().filter(Boolean));
    document.title = texto.asunto || 'ObseX, informes';
  } catch (e) {
    $('hoja').replaceChildren(el('p', { class: 'error' }, e.message));
  }
}

/* ---------------------------------------------------------------- acciones */
$('imprimir').addEventListener('click', () => window.print());
$('copiar').addEventListener('click', () => {
  if (!texto.cuerpo) { toast('Todavía no hay informe para copiar'); return; }
  navigator.clipboard.writeText(texto.asunto + '\n\n' + texto.cuerpo).then(() => toast('Texto copiado: pegalo en un correo o un mensaje'), () => toast('No se pudo copiar'));
});
$('enviar').addEventListener('click', () => {
  if (!texto.cuerpo) { toast('Todavía no hay informe para enviar'); return; }
  // los programas de correo cortan direcciones muy largas: el texto va recortado y el detalle completo, en el PDF adjunto
  let cuerpo = texto.cuerpo;
  if (cuerpo.length > 1500) cuerpo = cuerpo.slice(0, 1500).replace(/\n[^\n]*$/, '') + '\n…\n(El informe completo va en el PDF adjunto.)';
  cuerpo += '\n\nEnviado desde ObseX.';
  location.href = 'mailto:?subject=' + encodeURIComponent(texto.asunto) + '&body=' + encodeURIComponent(cuerpo);
});
if (params.get('origen') === 'bandeja' || (document.referrer && document.referrer.includes('/revisor.html'))) {
  $('volver').hidden = false;
  $('volver').addEventListener('click', () => {
    if (EN_APP && window.parent !== window && window.parent.ObsexPC) window.parent.ObsexPC.ir('bandeja');
    else if (history.length > 1) history.back();
    else location.href = '/revisor.html';   // abierto en una pestaña nueva: no hay a dónde volver con history.back()
  });
}

(async function iniciar() {
  try {
    const e = await (await fetch('/api/estado', { cache: 'no-store' })).json();
    requierePin = !!e.requiere_pin; requiereSesion = !!e.requiere_sesion;
    if (requiereSesion && !EN_APP && window.ObsexAcceso) await window.ObsexAcceso.exigir({ rol: 'revisor' });
    const a = await window.ObsexAcceso.estado();
    sesion = a && a.sesion ? a.sesion : null;
  } catch (e) { /* sin sesión: el informe sale sin "por" */ }
  pintar();
})();
