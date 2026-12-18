// Service worker: guarda la cáscara de la aplicación para que abra sin conexión.
// Primero la red (así siempre se ve la última versión) y, si no hay, lo guardado.
// Nunca toca /api/: los datos no se guardan acá, se guardan en IndexedDB.
const NOMBRE = 'obsex-v10';
const BASE = ['/', '/index.html', '/tema.js', '/app.js', '/acceso.js', '/holograma.js', '/estilos.css', '/manifest.webmanifest', '/icons/icon-192.png',
  '/portada.svg', '/fondo-acceso.svg', '/fonts/pjs-400.woff2', '/fonts/pjs-600.woff2', '/fonts/pjs-700.woff2', '/fonts/pjs-800.woff2'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(NOMBRE).then((c) => c.addAll(BASE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== NOMBRE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.startsWith('/api/')) return;
  e.respondWith(
    fetch(e.request)
      .then((r) => {
        if (r.ok) { const copia = r.clone(); caches.open(NOMBRE).then((c) => c.put(e.request, copia)); }
        return r;
      })
      .catch(() => caches.match(e.request).then((r) => r || (e.request.mode === 'navigate' ? caches.match('/index.html') : Response.error())))
  );
});
