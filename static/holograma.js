'use strict';
/* ObseX, instructivo tipo holograma.
   Dibuja en un canvas 2D un modelo de alambre en 3D que gira, con puntos numerados de "qué mirar".
   No usa librerías: tiene que cargar sin conexión y andar en celulares modestos.
   El modelo se arma con anillos, cilindros y cajas; cada línea pertenece a una "parte" para poder resaltarla. */
(function () {
  const TAU = Math.PI * 2;

  /* ------------------------------------------------------------ geometría */
  function Modelo() { this.lineas = []; }
  Modelo.prototype.linea = function (p, parte) { this.lineas.push({ p, parte }); return this; };
  // anillo perpendicular al eje indicado ('x', 'y' o 'z'); a0..a1 permite arcos
  Modelo.prototype.anillo = function (c, eje, r, parte, o) {
    o = o || {};
    const n = o.n || 26, a0 = o.a0 || 0, a1 = o.a1 == null ? TAU : o.a1, p = [];
    for (let i = 0; i <= n; i++) {
      const a = a0 + (a1 - a0) * i / n, u = Math.cos(a) * r, v = Math.sin(a) * r;
      p.push(eje === 'x' ? [c[0], c[1] + u, c[2] + v] : eje === 'y' ? [c[0] + v, c[1], c[2] + u] : [c[0] + u, c[1] + v, c[2]]);
    }
    return this.linea(p, parte);
  };
  // cilindro: anillos a lo largo del eje y generatrices que los unen
  Modelo.prototype.cilindro = function (c0, eje, r, largo, parte, o) {
    o = o || {};
    const k = eje === 'x' ? 0 : eje === 'y' ? 1 : 2;
    const anillos = o.anillos || 3, gen = o.gen == null ? 8 : o.gen, a0 = o.a0 || 0, a1 = o.a1 == null ? TAU : o.a1;
    const completo = a1 - a0 >= TAU - 1e-6;
    for (let i = 0; i < anillos; i++) {
      const c = c0.slice(); c[k] += anillos === 1 ? 0 : largo * i / (anillos - 1);
      this.anillo(c, eje, r, parte, { n: o.n, a0, a1 });
    }
    for (let j = 0; j < gen; j++) {
      const a = a0 + (a1 - a0) * (completo ? j / gen : (gen === 1 ? 0.5 : j / (gen - 1)));
      const u = Math.cos(a) * r, v = Math.sin(a) * r;
      const d = eje === 'x' ? [0, u, v] : eje === 'y' ? [v, 0, u] : [u, v, 0];
      const p0 = [c0[0] + d[0], c0[1] + d[1], c0[2] + d[2]], p1 = p0.slice(); p1[k] += largo;
      this.linea([p0, p1], parte);
    }
    return this;
  };
  Modelo.prototype.caja = function (a, b, parte) {
    const x0 = a[0], y0 = a[1], z0 = a[2], x1 = b[0], y1 = b[1], z1 = b[2];
    this.linea([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [x0, y0, z0]], parte);
    this.linea([[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], [x0, y1, z0]], parte);
    [[x0, z0], [x1, z0], [x1, z1], [x0, z1]].forEach((q) => this.linea([[q[0], y0, q[1]], [q[0], y1, q[1]]], parte));
    return this;
  };

  /* Bomba centrífuga horizontal con motor, sobre base común. Eje de giro sobre X; Y hacia arriba.
     Es un dibujo genérico para la demostración: no representa ninguna marca ni modelo. */
  function bombaCentrifuga() {
    const m = new Modelo();
    // base y anclajes
    m.caja([-2.75, -1.05, -0.8], [2.25, -0.9, 0.8], 'base');
    [[-2.5, -0.62], [-2.5, 0.62], [-0.3, -0.62], [-0.3, 0.62], [2.0, -0.62], [2.0, 0.62]].forEach((q) => {
      m.anillo([q[0], -0.9, q[1]], 'y', 0.07, 'base', { n: 8 });
      m.linea([[q[0], -1.05, q[1]], [q[0], -0.78, q[1]]], 'base');
    });
    // motor
    m.cilindro([-2.35, 0, 0], 'x', 0.62, 1.85, 'motor', { anillos: 4, gen: 18 });
    m.cilindro([-2.6, 0, 0], 'x', 0.56, 0.25, 'motor', { anillos: 2, gen: 6 });
    m.anillo([-2.6, 0, 0], 'x', 0.3, 'motor'); m.anillo([-2.6, 0, 0], 'x', 0.12, 'motor', { n: 10 });
    m.cilindro([-0.5, 0, 0], 'x', 0.34, 0.12, 'motor', { anillos: 2, gen: 6 });
    m.caja([-1.75, 0.6, -0.24], [-1.2, 0.9, 0.24], 'motor');
    m.caja([-2.15, -0.9, -0.62], [-1.95, -0.52, 0.62], 'motor');
    m.caja([-1.0, -0.9, -0.62], [-0.8, -0.52, 0.62], 'motor');
    // eje y acople
    m.cilindro([-0.38, 0, 0], 'x', 0.07, 1.0, 'acople', { anillos: 2, gen: 4, n: 10 });
    m.cilindro([-0.16, 0, 0], 'x', 0.2, 0.17, 'acople', { anillos: 2, gen: 6, n: 14 });
    m.cilindro([0.05, 0, 0], 'x', 0.2, 0.17, 'acople', { anillos: 2, gen: 6, n: 14 });
    // guarda del acople: media caña con patas hasta la base
    const A = 0.62 * Math.PI;
    m.cilindro([-0.34, 0, 0], 'x', 0.38, 0.78, 'guarda', { anillos: 5, gen: 9, a0: -A, a1: A, n: 18 });
    [-0.34, 0.44].forEach((x) => [-1, 1].forEach((s) => {
      m.linea([[x, Math.cos(A) * 0.38, Math.sin(A) * 0.38 * s], [x, -0.9, Math.sin(A) * 0.38 * s * 1.25]], 'guarda');
    }));
    // caja de rodamientos y su apoyo
    m.cilindro([0.62, 0, 0], 'x', 0.3, 0.7, 'rodamientos', { anillos: 3, gen: 8 });
    m.caja([0.82, -0.9, -0.26], [1.12, -0.28, 0.26], 'rodamientos');
    // sello
    m.cilindro([1.32, 0, 0], 'x', 0.2, 0.14, 'sello', { anillos: 2, gen: 8, n: 14 });
    // cuerpo
    m.cilindro([1.46, 0, 0], 'x', 0.85, 0.5, 'cuerpo', { anillos: 3, gen: 14, n: 34 });
    m.anillo([1.46, 0, 0], 'x', 0.45, 'cuerpo'); m.anillo([1.96, 0, 0], 'x', 0.5, 'cuerpo');
    // succión y descarga, con bridas
    m.cilindro([1.96, 0, 0], 'x', 0.36, 0.5, 'bridas', { anillos: 2, gen: 8 });
    m.cilindro([2.46, 0, 0], 'x', 0.54, 0.08, 'bridas', { anillos: 2, gen: 8 });
    m.cilindro([1.71, 0.6, 0.45], 'y', 0.28, 0.72, 'bridas', { anillos: 3, gen: 8 });
    m.cilindro([1.71, 1.32, 0.45], 'y', 0.44, 0.08, 'bridas', { anillos: 2, gen: 8 });
    return m;
  }

  const NOTA = 'Ejemplo para la demostración. El instructivo de cada equipo lo define su responsable, con el manual del fabricante y los procedimientos de la operadora.';

  const INSTRUCTIVOS = {
    bomba_centrifuga: {
      titulo: 'Bomba centrífuga',
      modelo: bombaCentrifuga,
      impulsor: { x: 1.71, r0: 0.14, r1: 0.7 },
      puntos: [
        { parte: 'guarda', p: [0.05, 0.47, 0] },
        { parte: 'sello', p: [1.39, 0.22, 0.2] },
        { parte: 'bridas', p: [2.52, 0.0, 0.58] },
        { parte: 'base', p: [-2.5, -0.9, 0.72] },
        { parte: 'motor', p: [-1.45, 0.42, 0.62] },
      ],
      pasos: [
        { titulo: 'Cómo funciona', punto: null, partes: ['impulsor', 'flujo'],
          texto: 'El motor hace girar el eje. El impulsor, dentro del cuerpo, toma el líquido que entra por la succión y lo saca con presión por la descarga.' },
        { titulo: 'Guarda del acople', punto: 0, partes: ['guarda', 'acople'],
          texto: 'Tiene que estar colocada y firme. Si falta o está floja con el equipo en marcha, no te acerques: registrá la condición y avisá.' },
        { titulo: 'Sello y cuerpo', punto: 1, partes: ['sello', 'cuerpo'],
          texto: 'Mirá si hay goteo, manchas o un charco debajo del sello y del cuerpo. Una pérdida nueva, o una que crece, se registra.' },
        { titulo: 'Bridas de succión y descarga', punto: 2, partes: ['bridas'],
          texto: 'Mirá las uniones: goteo, humedad o bulones que faltan.' },
        { titulo: 'Base y anclajes', punto: 3, partes: ['base'],
          texto: 'Bulones flojos o faltantes, fisuras en la base, o una vibración que antes no estaba.' },
        { titulo: 'Motor', punto: 4, partes: ['motor'],
          texto: 'Ruido distinto al habitual, olor a quemado, o la caja de bornes abierta o con cables a la vista.' },
      ],
    },
    // vehículos: recorrida previa al uso, como en las inspecciones de flota (cualquier tipo de vehículo usa esta)
    vehiculo: {
      titulo: 'Antes de salir',
      modelo: null,
      pasos: [
        { titulo: 'Alrededor', punto: null, partes: [], texto: 'Golpes nuevos, vidrios rotos, espejos y patente. Mirá debajo: manchas de aceite, combustible o agua.' },
        { titulo: 'Neumáticos', punto: null, partes: [], texto: 'Presión a la vista, cortes o bultos, tuercas completas y la rueda de auxilio.' },
        { titulo: 'Luces', punto: null, partes: [], texto: 'Posición, bajas, altas, giros, freno y marcha atrás. Baliza giratoria si el vehículo la lleva.' },
        { titulo: 'Frenos y tablero', punto: null, partes: [], texto: 'Freno firme y de mano. Testigos encendidos en el tablero al arrancar el motor.' },
        { titulo: 'Seguridad', punto: null, partes: [], texto: 'Cinturones, matafuego cargado y vigente, botiquín, balizas triangulares y arresta llamas si corresponde.' },
        { titulo: 'Carga y documentación', punto: null, partes: [], texto: 'Carga sujeta. VTV o RTO, seguro y cédula a bordo. Si algo falla, registralo antes de salir.' },
      ],
    },
    generico: {
      titulo: 'Qué mirar',
      modelo: null,
      pasos: [
        { titulo: 'Antes de acercarte', punto: null, partes: [], texto: 'Fijate si el equipo está en marcha y si tiene cartel o bloqueo colocado.' },
        { titulo: 'Pérdidas y ruidos', punto: null, partes: [], texto: 'Goteo, manchas, olor o ruido distinto al habitual.' },
        { titulo: 'Protecciones', punto: null, partes: [], texto: 'Guardas, tapas y barandas colocadas y firmes.' },
        { titulo: 'Alrededor', punto: null, partes: [], texto: 'Paso libre, piso seco, cables y mangueras ordenados.' },
      ],
    },
  };

  /* ------------------------------------------------------------ dibujo */
  // Los colores salen de las variables de :root en estilos.css (regla 11). El holograma es oscuro en los dos temas.
  function colores() {
    const s = getComputedStyle(document.documentElement);
    const v = (nombre) => s.getPropertyValue(nombre).trim();
    const terna = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(',');   // '#rrggbb' -> 'r,g,b'
    return { fondo: v('--holo-fondo'), sobreAmbar: v('--ambar-950'),
      cian: terna(v('--holo-rotulo')), ambar: terna(v('--ambar-400')), claro: terna(v('--gris-0')) };
  }

  function Holo(canvas, def, onSel) {
    this.c = canvas; this.g = canvas.getContext('2d'); this.def = def; this.onSel = onSel;
    this.m = def.modelo();
    this.col = colores();
    this.yaw = -0.6; this.pitch = 0.34; this.t = 0; this.tPrev = 0;
    this.sel = null; this.selPunto = null; this.objetivo = null;
    this.activo = false; this.raf = 0; this.arrastrando = false; this.ultimoToque = -1e9; this.pp = [];
    this.quieto = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    this._eventos();
    this.medir();
  }

  Holo.prototype.medir = function () {
    const r = this.c.getBoundingClientRect();
    this.dpr = Math.min(2, window.devicePixelRatio || 1);
    this.w = Math.max(220, r.width || 320); this.h = Math.max(200, r.height || 300);
    this.c.width = Math.round(this.w * this.dpr); this.c.height = Math.round(this.h * this.dpr);
    this.f = Math.min(this.w * 1.54, this.h * 3.0);
  };

  Holo.prototype.proy = function (p) {
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    const x0 = p[0] + 0.15, y0 = p[1] - 0.1, z0 = p[2];
    const x = x0 * cy + z0 * sy, z1 = -x0 * sy + z0 * cy;
    const y = y0 * cp - z1 * sp, z = y0 * sp + z1 * cp;
    const s = this.f / (9.5 - z);
    return [this.w / 2 + x * s, this.h * 0.45 - y * s, z];
  };

  Holo.prototype.dibujar = function (ts) {
    const g = this.g, W = this.w, H = this.h;
    const { fondo, sobreAmbar, cian: CIAN, ambar: AMBAR, claro: CLARO } = this.col;
    const dt = Math.min(0.05, Math.max(0, (ts - (this.tPrev || ts)) / 1000)); this.tPrev = ts;
    if (!this.quieto) {
      this.t += dt;
      if (this.objetivo != null && !this.arrastrando) {
        // lleva la parte elegida hacia el frente y la deja meciéndose
        const meta = this.objetivo + 0.22 * Math.sin(this.t * 0.7);
        let d = (meta - this.yaw) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU;
        this.yaw += d * Math.min(1, dt * 3.5);
      } else if (!this.arrastrando && performance.now() - this.ultimoToque > 2500) {
        this.yaw += dt * 0.32;
      }
    }
    g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
    g.fillStyle = fondo; g.fillRect(0, 0, W, H);
    const rg = g.createRadialGradient(W / 2, H * 0.5, 10, W / 2, H * 0.5, Math.max(W, H) * 0.62);
    rg.addColorStop(0, 'rgba(' + CIAN + ',0.12)'); rg.addColorStop(1, 'rgba(' + CIAN + ',0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, H);
    g.globalCompositeOperation = 'lighter';
    g.lineCap = 'round'; g.lineJoin = 'round';
    const parp = this.quieto ? 1 : 0.92 + 0.08 * Math.abs(Math.sin(this.t * 11.3) * Math.sin(this.t * 2.7));

    // plataforma del proyector: anillos y marcas que giran despacio
    const trazo = (pts, color, alfa, ancho) => {
      g.beginPath();
      pts.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
      g.strokeStyle = 'rgba(' + color + ',' + (alfa * parp).toFixed(3) + ')'; g.lineWidth = ancho; g.stroke();
    };
    const yPiso = -1.32;
    [2.92, 2.5, 0.9].forEach((r, i) => {
      const pts = [];
      for (let k = 0; k <= 56; k++) { const a = TAU * k / 56; pts.push(this.proy([Math.cos(a) * r - 0.15, yPiso, Math.sin(a) * r])); }
      trazo(pts, CIAN, i === 0 ? 0.5 : 0.25, i === 0 ? 1.4 : 1);
    });
    g.beginPath();
    for (let k = 0; k < 40; k++) {
      const a = TAU * k / 40 - this.t * 0.25, r0 = 2.6, r1 = k % 5 === 0 ? 2.86 : 2.74;
      const p0 = this.proy([Math.cos(a) * r0 - 0.15, yPiso, Math.sin(a) * r0]), p1 = this.proy([Math.cos(a) * r1 - 0.15, yPiso, Math.sin(a) * r1]);
      g.moveTo(p0[0], p0[1]); g.lineTo(p1[0], p1[1]);
    }
    g.strokeStyle = 'rgba(' + CIAN + ',' + (0.4 * parp).toFixed(3) + ')'; g.lineWidth = 1; g.stroke();

    // líneas del modelo, agrupadas por estilo (normal, resaltado, atenuado) y profundidad
    const B = []; for (let i = 0; i < 9; i++) B.push([]);
    const sel = this.sel;
    const lineas = this.m.lineas;
    for (let li = 0; li < lineas.length; li++) {
      const l = lineas[li];
      const estilo = !sel ? 0 : sel.has(l.parte) ? 1 : 2;
      let a = this.proy(l.p[0]);
      for (let i = 1; i < l.p.length; i++) {
        const b = this.proy(l.p[i]), z = (a[2] + b[2]) / 2;
        B[estilo * 3 + (z > 0.9 ? 2 : z > -0.9 ? 1 : 0)].push(a[0], a[1], b[0], b[1]);
        a = b;
      }
    }
    const ALFA = [[0.4, 0.64, 0.95], [0.7, 0.92, 1], [0.17, 0.28, 0.42]];
    for (let e = 0; e < 3; e++) for (let pr = 0; pr < 3; pr++) {
      const v = B[e * 3 + pr]; if (!v.length) continue;
      const color = e === 1 ? AMBAR : CIAN, alfa = ALFA[e][pr] * parp;
      g.beginPath();
      for (let i = 0; i < v.length; i += 4) { g.moveTo(v[i], v[i + 1]); g.lineTo(v[i + 2], v[i + 3]); }
      g.strokeStyle = 'rgba(' + color + ',' + (alfa * 0.16).toFixed(3) + ')'; g.lineWidth = e === 1 ? 5 : 3.6; g.stroke();
      g.strokeStyle = 'rgba(' + color + ',' + alfa.toFixed(3) + ')'; g.lineWidth = e === 1 ? 1.6 : 1.2; g.stroke();
    }

    // impulsor girando y líquido en movimiento (el "cómo funciona")
    const imp = this.def.impulsor;
    if (imp) {
      const enFoco = !sel || sel.has('impulsor');
      const rot = this.t * 2.4;
      const colorImp = sel && sel.has('impulsor') ? AMBAR : CIAN;
      for (let j = 0; j < 6; j++) {
        const pts = [];
        for (let k = 0; k <= 8; k++) {
          const rr = imp.r0 + (imp.r1 - imp.r0) * k / 8, a = rot + j * TAU / 6 - (rr - imp.r0) * 1.5;
          pts.push(this.proy([imp.x, Math.cos(a) * rr, Math.sin(a) * rr]));
        }
        trazo(pts, colorImp, enFoco ? 0.95 : 0.2, enFoco ? 1.5 : 1);
      }
      const camino = (s) => {
        if (s < 0.34) { const u = s / 0.34; return [3.3 - u * 1.5, 0, 0]; }
        if (s < 0.7) { const u = (s - 0.34) / 0.36, a = Math.PI / 4 - (1 - u) * 1.7 * Math.PI, rr = 0.08 + 0.56 * u; return [imp.x, Math.cos(a) * rr, Math.sin(a) * rr]; }
        const u = (s - 0.7) / 0.3; return [imp.x, 0.45 + u * 1.5, 0.45];
      };
      const alfaFlujo = (!sel ? 0.75 : sel.has('flujo') ? 1 : 0.18) * parp;
      for (let i = 0; i < 16; i++) {
        const q = this.proy(camino((this.t * 0.2 + i / 16) % 1));
        g.fillStyle = 'rgba(' + CLARO + ',' + (alfaFlujo * 0.22).toFixed(3) + ')'; g.beginPath(); g.arc(q[0], q[1], 5.5, 0, TAU); g.fill();
        g.fillStyle = 'rgba(' + CLARO + ',' + alfaFlujo.toFixed(3) + ')'; g.beginPath(); g.arc(q[0], q[1], 1.9, 0, TAU); g.fill();
      }
    }

    // barrido de luz
    if (!this.quieto) {
      const yb = ((this.t * 55) % (H + 90)) - 45;
      const lg = g.createLinearGradient(0, yb - 30, 0, yb + 30);
      lg.addColorStop(0, 'rgba(' + CIAN + ',0)'); lg.addColorStop(0.5, 'rgba(' + CIAN + ',0.07)'); lg.addColorStop(1, 'rgba(' + CIAN + ',0)');
      g.fillStyle = lg; g.fillRect(0, yb - 30, W, 60);
    }

    // puntos numerados
    g.globalCompositeOperation = 'source-over';
    this.pp = [];
    (this.def.puntos || []).forEach((h, i) => {
      const q = this.proy(h.p); this.pp.push([q[0], q[1]]);
      const elegido = this.selPunto === i;
      const color = elegido ? AMBAR : CIAN;
      const pulso = this.quieto ? 0 : 2.5 * (0.5 + 0.5 * Math.sin(this.t * 3 + i));
      g.beginPath(); g.arc(q[0], q[1], 13 + pulso, 0, TAU); g.strokeStyle = 'rgba(' + color + ',0.45)'; g.lineWidth = 1; g.stroke();
      g.beginPath(); g.arc(q[0], q[1], 10.5, 0, TAU);
      g.globalAlpha = elegido ? 0.95 : 0.88; g.fillStyle = elegido ? 'rgb(' + AMBAR + ')' : fondo; g.fill(); g.globalAlpha = 1;
      g.strokeStyle = 'rgba(' + color + ',1)'; g.lineWidth = 1.4; g.stroke();
      g.fillStyle = elegido ? sobreAmbar : 'rgb(' + CIAN + ')';
      g.font = '700 12px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(String(i + 1), q[0], q[1] + 0.5);
    });
  };

  Holo.prototype._eventos = function () {
    const c = this.c; let id = null, x0 = 0, y0 = 0, mov = 0, yaw0 = 0;
    c.addEventListener('pointerdown', (e) => {
      id = e.pointerId; x0 = e.clientX; y0 = e.clientY; mov = 0; yaw0 = this.yaw; this.arrastrando = true;
      try { c.setPointerCapture(id); } catch (er) { /* no importa */ }
    });
    c.addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return;
      const dx = e.clientX - x0;
      mov = Math.max(mov, Math.abs(dx), Math.abs(e.clientY - y0));
      if (mov > 6) { this.yaw = yaw0 + dx * 0.012; this.objetivo = null; }
      this.ultimoToque = performance.now();
      if (this.quieto) this.unCuadro();
    });
    const fin = (e) => {
      if (e.pointerId !== id) return;
      id = null; this.arrastrando = false; this.ultimoToque = performance.now();
      if (e.type === 'pointerup' && mov < 7) this.tocar(e.clientX, e.clientY);
    };
    c.addEventListener('pointerup', fin); c.addEventListener('pointercancel', fin);
  };

  Holo.prototype.tocar = function (cx, cy) {
    const r = this.c.getBoundingClientRect(), x = cx - r.left, y = cy - r.top;
    let mejor = -1, d = 26;
    this.pp.forEach((p, i) => { const dd = Math.hypot(p[0] - x, p[1] - y); if (dd < d) { d = dd; mejor = i; } });
    if (mejor >= 0 && this.onSel) this.onSel(mejor);
  };

  // partes: lista de nombres a resaltar (vacía = ninguna). punto: índice del punto numerado o null.
  Holo.prototype.seleccionar = function (partes, punto) {
    this.sel = partes && partes.length ? new Set(partes) : null;
    this.selPunto = punto == null ? null : punto;
    const h = punto == null ? null : (this.def.puntos || [])[punto];
    this.objetivo = h ? Math.atan2(-(h.p[0] + 0.15), h.p[2] || 0.0001) * 0.75 : null;
    if (this.quieto && h) this.yaw = this.objetivo;
    if (this.quieto || !this.activo) this.unCuadro();
  };

  Holo.prototype.iniciar = function () {
    this.medir();
    if (this.activo) return;
    this.activo = true; this.tPrev = 0;
    const paso = (ts) => { if (!this.activo) return; this.dibujar(ts); if (!this.quieto) this.raf = requestAnimationFrame(paso); };
    this.raf = requestAnimationFrame(paso);
  };
  Holo.prototype.detener = function () { this.activo = false; cancelAnimationFrame(this.raf); };
  Holo.prototype.unCuadro = function () { requestAnimationFrame((ts) => this.dibujar(ts)); };

  window.ObsexHolograma = { INSTRUCTIVOS, NOTA, crear: (canvas, def, onSel) => new Holo(canvas, def, onSel) };
})();
