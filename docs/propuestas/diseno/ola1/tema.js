// Solo para los prototipos (no es código de la aplicación): elige el tema con ?tema=sol o ?tema=noche.
// Sin JavaScript el prototipo se ve en el tema sol.
(function () {
  var t = new URLSearchParams(location.search).get('tema') === 'noche' ? 'noche' : 'sol';
  document.documentElement.setAttribute('data-tema', t);
  document.addEventListener('DOMContentLoaded', function () {
    var a = document.querySelector('[data-cambiar-tema]');
    if (a) { a.href = '?tema=' + (t === 'sol' ? 'noche' : 'sol'); a.textContent = t === 'sol' ? 'Ver en tema noche' : 'Ver en tema sol'; }
    var n = document.querySelector('[data-tema-actual]');
    if (n) n.textContent = t === 'sol' ? 'Tema sol' : 'Tema noche';
  });
})();
