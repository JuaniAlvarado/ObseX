'use strict';
/* ObseX, tema sol (por defecto) o noche. Va en el <head>, después de estilos.css, y corre antes de pintar la página:
   así no parpadea. Lo elegido queda en este equipo (localStorage) y se aplica igual sin conexión. Los colores de cada
   tema están en static/estilos.css; acá solo se pone <html data-tema="…">.
   Un botón con data-boton-tema cambia el tema; con data-boton-tema="icono" muestra solo el ícono. */
(function () {
  const CLAVE = 'obsex.tema';
  const raiz = document.documentElement;
  const valido = (t) => (t === 'noche' ? 'noche' : 'sol');
  let actual = 'sol';
  try { actual = valido(localStorage.getItem(CLAVE)); } catch (e) { /* sin almacenamiento: queda sol */ }

  // luna (para pasar a noche) y sol (para volver); heredan el color del botón
  const LUNA = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M20 14.5A8.5 8.5 0 0 1 9.500 4a8.5 8.500 0 1 0 10.500 10.500z"/></svg>';
  const SOL = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2.500M12 19.500V22M2 12h2.500M19.500 12H22M4.900 4.900l1.800 1.800M17.300 17.300l1.800 1.800M19.100 4.900l-1.800 1.800M6.700 17.300l-1.800 1.800"/></g></svg>';

  function pintar() {
    const meta = document.querySelector('meta[name="theme-color"]');   // color de la barra del navegador
    if (meta) meta.setAttribute('content', getComputedStyle(raiz).getPropertyValue('--superficie').trim());
    const destino = actual === 'noche' ? 'sol' : 'noche';
    document.querySelectorAll('[data-boton-tema]').forEach((b) => {
      b.setAttribute('aria-label', 'Cambiar a tema ' + destino);
      b.title = 'Cambiar a tema ' + destino;
      if (b.dataset.botonTema === 'icono') b.innerHTML = destino === 'noche' ? LUNA : SOL;
      else b.textContent = 'Tema ' + destino;
    });
  }
  function aplicar(tema) {
    actual = valido(tema);
    raiz.setAttribute('data-tema', actual);
    // en la aplicación de PC la bandeja y los equipos van dentro de un marco: la ventana (mismo origen) acompaña
    try { if (window.parent !== window) window.parent.document.documentElement.setAttribute('data-tema', actual); } catch (e) { /* otro origen */ }
    pintar();
  }

  aplicar(actual);
  document.addEventListener('DOMContentLoaded', pintar);                   // los botones todavía no existían
  document.addEventListener('click', (e) => {
    if (!e.target.closest || !e.target.closest('[data-boton-tema]')) return;
    const nuevo = actual === 'noche' ? 'sol' : 'noche';
    try { localStorage.setItem(CLAVE, nuevo); } catch (er) { /* vale solo para esta pantalla */ }
    aplicar(nuevo);
  });
  window.addEventListener('storage', (e) => { if (e.key === CLAVE) aplicar(e.newValue); });   // otra pestaña u otro marco
})();
