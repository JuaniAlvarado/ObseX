'use strict';
/* ObseX, inicio de sesión con el aspecto de la pantalla de ingreso de Windows:
   foto de fondo desenfocada, la hora, el usuario en un círculo y la contraseña con su flecha.
   - Se entra con un correo habilitado y la contraseña de acceso. El servidor es quien verifica.
   - Recuerda el último correo, así en la demo solo se escribe la contraseña y Enter.
   - La primera vez, en la propia computadora, ofrece definir la contraseña.
   - En el celular (permitirSinEntrar) se puede "Registrar sin entrar": capturar no depende de la sesión (regla 4).
   Uso: const sesion = await ObsexAcceso.exigir({ rol: 'revisor', ofrecerConfigurar: true }); */
(function () {
  const LOGO = '<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" style="fill:var(--marca)"/><path d="M16 7.5v17M7.5 16h17M10 10l12 12M22 10L10 22" style="stroke:var(--marca-sobre)" stroke-width="2.7" stroke-linecap="round" fill="none"/></svg>';
  function el(tag, props, ...hijos) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (k === 'class') n.className = v;
      else if (k === 'html') n.innerHTML = v;                 // solo para el logo, que es texto fijo de este archivo
      else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
      else if (v !== false && v != null) n.setAttribute(k, v === true ? '' : v);
    }
    for (const h of hijos.flat()) if (h != null && h !== false) n.append(h.nodeType ? h : document.createTextNode(h));
    return n;
  }
  const recordado = () => { try { return JSON.parse(localStorage.getItem('obsex.acceso') || 'null'); } catch (e) { return null; } };
  const recordar = (s) => { try { localStorage.setItem('obsex.acceso', JSON.stringify({ email: s.email, nombre: s.nombre, rol: s.rol })); } catch (e) { /* sin almacenamiento */ } };
  const inicial = (t) => ((t || '?').trim()[0] || '?').toUpperCase();
  const SIN_ENTRAR = 'obsex.acceso.sinEntrar';   // la elección vale mientras la aplicación esté abierta
  const eligioSinEntrar = () => { try { return sessionStorage.getItem(SIN_ENTRAR) === '1'; } catch (e) { return false; } };
  const fijarSinEntrar = (si) => { try { if (si) sessionStorage.setItem(SIN_ENTRAR, '1'); else sessionStorage.removeItem(SIN_ENTRAR); } catch (e) { /* sin almacenamiento: se vuelve a preguntar */ } };

  async function estado() {
    try { const r = await fetch('/api/acceso/estado', { cache: 'no-store' }); return r.ok ? await r.json() : null; } catch (e) { return null; }
  }
  async function pedir(url, cuerpo) {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo || {}) });
    let j = {};
    try { j = await r.json(); } catch (e) { /* sin cuerpo */ }
    if (!r.ok) throw new Error(j.detail || 'No se pudo completar');
    return j;
  }

  let abierta = null;   // una sola pantalla de ingreso a la vez

  function pantalla(op) {
    if (abierta) return abierta;
    abierta = new Promise((listo) => {
      const prev = recordado();
      const usuarios = op.usuarios || [];
      const porRol = op.rol ? usuarios.filter((u) => u.rol === op.rol) : usuarios;
      let elegido = (prev && (!op.rol || prev.rol === op.rol)) ? prev : (porRol[0] || usuarios[0] || null);

      const hm = el('div', { class: 'acc-hm' }), fecha = el('div', { class: 'acc-fecha' });
      const tic = () => {
        const d = new Date();
        hm.textContent = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
        fecha.textContent = d.toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long' });
      };
      tic(); const reloj = setInterval(tic, 10000);

      const avatar = el('div', { class: 'acc-avatar', 'aria-hidden': 'true' });
      const nombre = el('div', { class: 'acc-nombre' });
      const correo = el('input', { class: 'acc-campo', type: 'email', name: 'username', autocomplete: 'username', placeholder: 'Correo laboral', 'aria-label': 'Correo laboral', spellcheck: 'false', autocapitalize: 'none' });
      const clave = el('input', { type: 'password', name: 'password', autocomplete: op.modo === 'definir' ? 'new-password' : 'current-password', placeholder: op.modo === 'definir' ? 'Contraseña nueva' : 'Contraseña', 'aria-label': 'Contraseña' });
      const clave2 = el('input', { class: 'acc-campo', type: 'password', autocomplete: 'new-password', placeholder: 'Repetir la contraseña', 'aria-label': 'Repetir la contraseña' });
      const msj = el('p', { class: 'acc-msj', role: 'alert' }, op.mensaje || '');
      const boton = el('button', { class: 'acc-flecha', type: 'submit', 'aria-label': op.modo === 'definir' ? 'Guardar y entrar' : 'Entrar' }, '→');

      const pintarUsuario = () => {
        const n = (elegido && op.modo !== 'definir') ? elegido.nombre : '';
        avatar.textContent = n ? inicial(n) : '';
        if (!n) avatar.innerHTML = LOGO;
        nombre.textContent = op.modo === 'definir' ? 'Definí la contraseña de acceso' : (n || 'Iniciar sesión');
        if (elegido && op.modo !== 'definir') correo.value = elegido.email;
      };
      correo.addEventListener('input', () => { if (elegido && correo.value.trim().toLowerCase() !== elegido.email) { elegido = null; avatar.innerHTML = LOGO; nombre.textContent = 'Iniciar sesión'; } });

      const cerrar = (resultado) => {
        clearInterval(reloj);
        raiz.classList.add('acc-sale');
        setTimeout(() => { raiz.remove(); abierta = null; listo(resultado); }, 260);
      };

      const form = el('form', { class: 'acc-centro', novalidate: true, onsubmit: async (ev) => {
        ev.preventDefault();
        msj.textContent = '';
        boton.disabled = true;
        try {
          let s;
          if (op.modo === 'definir') {
            if (clave.value.length < 6) throw new Error('La contraseña tiene que tener al menos 6 caracteres.');
            if (clave.value !== clave2.value) throw new Error('Las dos contraseñas no coinciden.');
            s = await pedir('/api/acceso/definir', { clave: clave.value });
          } else {
            s = await pedir('/api/acceso/entrar', { email: correo.value.trim(), clave: clave.value });
            if (op.rol && s.rol !== op.rol) {
              await pedir('/api/acceso/salir');
              throw new Error('Esta sección es para el revisor. Entrá con un correo de revisor.');
            }
          }
          recordar(s);
          cerrar(s);
        } catch (e) {
          msj.textContent = e.message;
          clave.value = ''; clave2.value = ''; clave.focus();
          form.classList.remove('acc-tiembla'); void form.offsetWidth; form.classList.add('acc-tiembla');
        } finally { boton.disabled = false; }
      } },
        avatar, nombre,
        op.modo === 'definir'
          ? el('p', { class: 'acc-nota' }, 'Con esta contraseña entran los correos habilitados' + (usuarios.length ? ': ' + usuarios.map((u) => u.email).join(', ') + '.' : '.'))
          : correo,
        el('div', { class: 'acc-clave' }, clave, op.modo === 'definir' ? null : boton),
        op.modo === 'definir' ? clave2 : null,
        op.modo === 'definir' ? el('div', { class: 'acc-botones' },
          el('button', { class: 'acc-boton', type: 'submit' }, 'Guardar y entrar'),
          el('button', { class: 'acc-boton acc-suave', type: 'button', onclick: () => { try { sessionStorage.setItem('obsex.acceso.omitir', '1'); } catch (e) { /* ignorar */ } cerrar(null); } }, 'Ahora no')) : null,
        msj,
        op.modo === 'definir' ? null : el('p', { class: 'acc-nota' }, 'Acceso solo para correos habilitados.'),
        op.permitirSinEntrar ? el('div', { class: 'acc-botones' },
          el('button', { class: 'acc-boton acc-suave', type: 'button', onclick: () => { fijarSinEntrar(true); cerrar({ sinEntrar: true }); } }, 'Registrar sin entrar')) : null,
        op.permitirSinEntrar ? el('p', { class: 'acc-nota' }, 'Lo que registres sin entrar se envía igual y queda sin firma.') : null);

      // en la propia computadora se pueden elegir los otros usuarios habilitados, como en Windows
      const lista = op.rol ? porRol : usuarios;
      const otros = (op.modo !== 'definir' && lista.length > 1) ? el('div', { class: 'acc-otros' }, lista.map((u) =>
        el('button', { type: 'button', class: 'acc-usuario', onclick: () => { elegido = u; pintarUsuario(); msj.textContent = ''; clave.focus(); } },
          el('span', { class: 'acc-mini' }, inicial(u.nombre)), el('span', {}, u.nombre, el('small', {}, u.rol === 'revisor' ? 'Revisor' : 'Operador'))))) : null;

      const raiz = el('div', { class: 'acc', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Inicio de sesión' },
        el('div', { class: 'acc-fondo' }), el('div', { class: 'acc-velo' }),
        el('div', { class: 'acc-hora' }, hm, fecha),
        form,
        el('div', { class: 'acc-pie' }, otros, el('div', { class: 'acc-marca', html: LOGO + '<span>ObseX</span>' })));
      pintarUsuario();
      document.body.append(raiz);
      setTimeout(() => ((elegido || op.modo === 'definir') ? clave : correo).focus(), 60);
    });
    return abierta;
  }

  window.ObsexAcceso = {
    /** Devuelve la sesión ({email, nombre, rol}), null si el ingreso no está configurado o no hay conexión, o
        { sinEntrar: true } si la persona eligió registrar sin entrar (solo con permitirSinEntrar). */
    async exigir(op) {
      op = op || {};
      const e = await estado();
      const sinEntrar = () => (op.permitirSinEntrar && eligioSinEntrar() ? { sinEntrar: true } : null);
      if (!e) return sinEntrar();                             // sin conexión: no se puede verificar; la captura sigue
      if (!e.configurado) {
        fijarSinEntrar(false);
        let omitir = false;
        try { omitir = sessionStorage.getItem('obsex.acceso.omitir') === '1'; } catch (er) { /* ignorar */ }
        if (op.ofrecerConfigurar && e.puede_configurar && !omitir) return pantalla({ modo: 'definir', usuarios: e.usuarios || [] });
        return null;
      }
      if (e.sesion && (!op.rol || e.sesion.rol === op.rol)) { recordar(e.sesion); fijarSinEntrar(false); return e.sesion; }
      if (sinEntrar()) return sinEntrar();
      return pantalla({ modo: 'entrar', rol: op.rol, usuarios: e.usuarios || [], permitirSinEntrar: !!op.permitirSinEntrar,
        mensaje: e.sesion && op.rol ? 'Esta sección es para el revisor.' : '' });
    },
    /** Pantalla para definir o cambiar la contraseña (solo en la propia computadora). */
    async configurar() {
      const e = await estado();
      if (!e) return null;
      try { sessionStorage.removeItem('obsex.acceso.omitir'); } catch (er) { /* ignorar */ }
      return pantalla({ modo: 'definir', usuarios: e.usuarios || [] });
    },
    async salir() { fijarSinEntrar(false); try { await pedir('/api/acceso/salir'); } catch (e) { /* igual se sale en pantalla */ } },
    /** Volver a pedir el ingreso después de "Registrar sin entrar". */
    olvidarSinEntrar: () => fijarSinEntrar(false),
    recordado,
    estado,
  };
})();
