const VERSION = 'a27-20261201-2321';
const PRECACHE = {
"./cpd/": "4bf38f0f93",
"./documentacion/": "d475a30553",
"./": "a92e917803",
"./mapa/": "820415099b",
"./paises/angola/historia/": "48bb9649d2",
"./paises/angola/": "7baaca58df",
"./paises/argelia/historia/": "cae816e229",
"./paises/argelia/": "f1661032eb",
"./paises/benin/historia/": "2c56542739",
"./paises/benin/": "cc2dd53873",
"./paises/botsuana/historia/": "001f8ad6bf",
"./paises/botsuana/": "bce9398f6f",
"./paises/burkina-faso/historia/": "4b90d48ca0",
"./paises/burkina-faso/": "cb5ec1aa9b",
"./paises/burundi/historia/": "fe01fa756d",
"./paises/burundi/": "09f9bb1b6c",
"./paises/cabo-verde/historia/": "c8be828a47",
"./paises/cabo-verde/": "79c303b69a",
"./paises/camerun/historia/": "5aa9a1e4b6",
"./paises/camerun/": "ed391cbcb5",
"./paises/chad/historia/": "600a07f42d",
"./paises/chad/": "30bbc4ef7f",
"./paises/comoras/historia/": "b508695bcf",
"./paises/comoras/": "7cf9d3d9a5",
"./paises/congo/historia/": "c19a1e98ee",
"./paises/congo/": "8025d60715",
"./paises/costa-de-marfil/historia/": "7493dace27",
"./paises/costa-de-marfil/": "ff86b92319",
"./paises/egipto/historia/": "71d565dab5",
"./paises/egipto/": "7dcbb48b71",
"./paises/eritrea/historia/": "ce3084ebf6",
"./paises/eritrea/": "d6d5f8d5f8",
"./paises/esuatini/historia/": "eccf092ce3",
"./paises/esuatini/": "ba22016e31",
"./paises/etiopia/historia/": "3b4109bc65",
"./paises/etiopia/": "7441c85bf6",
"./paises/gabon/historia/": "1824d193f4",
"./paises/gabon/": "fefa50196b",
"./paises/gambia/historia/": "c684717b5c",
"./paises/gambia/": "b6de29cff7",
"./paises/ghana/historia/": "bcd0693251",
"./paises/ghana/": "73518a0310",
"./paises/guinea-bisau/historia/": "ed292f4057",
"./paises/guinea-bisau/": "4655718701",
"./paises/guinea-ecuatorial/historia/": "6fd4e0127b",
"./paises/guinea-ecuatorial/": "d3c1b1ae50",
"./paises/guinea/historia/": "2de3db5515",
"./paises/guinea/": "447bde1d03",
"./paises/kenia/historia/": "15043454f6",
"./paises/kenia/": "3ed37ab121",
"./paises/lesoto/historia/": "ffaef4e60d",
"./paises/lesoto/": "1d24873226",
"./paises/liberia/historia/": "12ceef84e7",
"./paises/liberia/": "38ad4adb5e",
"./paises/libia/historia/": "b86f63566e",
"./paises/libia/": "671b6c144e",
"./paises/madagascar/historia/": "f2a3f675cc",
"./paises/madagascar/": "e83e90ce40",
"./paises/malaui/historia/": "239bfd0d4d",
"./paises/malaui/": "bfe34b087f",
"./paises/mali/historia/": "a610236653",
"./paises/mali/": "a84ecc3af2",
"./paises/marruecos/historia/": "bd9391d905",
"./paises/marruecos/": "2e66e272ae",
"./paises/mauricio/historia/": "7b60b03f29",
"./paises/mauricio/": "b10b3a9825",
"./paises/mauritania/historia/": "032c87545c",
"./paises/mauritania/": "570c47f0e4",
"./paises/mozambique/historia/": "b485eebe9c",
"./paises/mozambique/": "5b4e9037b2",
"./paises/namibia/historia/": "a66305562b",
"./paises/namibia/": "030fc15c80",
"./paises/niger/historia/": "776b2f79d0",
"./paises/niger/": "e9b3bcce0e",
"./paises/nigeria/historia/": "ac78e09de6",
"./paises/nigeria/": "91ecb2a80f",
"./paises/rca/historia/": "c44ab27b3f",
"./paises/rca/": "91b758af6d",
"./paises/rd-congo/historia/": "64936c6bcb",
"./paises/rd-congo/": "950efcb2c8",
"./paises/ruanda/historia/": "d59c7f2a6d",
"./paises/ruanda/": "f0f7b77347",
"./paises/sahara-occidental/historia/": "6e83731cb6",
"./paises/sahara-occidental/": "67089d6cb4",
"./paises/santo-tome/historia/": "decd10b9da",
"./paises/santo-tome/": "e45929ada6",
"./paises/senegal/historia/": "a8ee047807",
"./paises/senegal/": "10f8ba92d7",
"./paises/seychelles/historia/": "bea1163d28",
"./paises/seychelles/": "d06e4d014d",
"./paises/sierra-leona/historia/": "ab64dfdb88",
"./paises/sierra-leona/": "8c7dbbc72e",
"./paises/somalia/historia/": "0eb06d4f7b",
"./paises/somalia/": "21478e3989",
"./paises/sudafrica/historia/": "99f7995c00",
"./paises/sudafrica/": "145cc0c5aa",
"./paises/sudan-del-sur/historia/": "b1c89dc9f6",
"./paises/sudan-del-sur/": "1921374396",
"./paises/sudan/historia/": "e6a00d3ade",
"./paises/sudan/": "7e4dfca8de",
"./paises/tanzania/historia/": "f5889a0b1f",
"./paises/tanzania/": "ca5b488f61",
"./paises/togo/historia/": "15f65e0c94",
"./paises/togo/": "4a6eb1d6cd",
"./paises/tunez/historia/": "f6e54a6486",
"./paises/tunez/": "c763a57c72",
"./paises/uganda/historia/": "74356eba00",
"./paises/uganda/": "da6fdf4476",
"./paises/yibuti/historia/": "dadcb44410",
"./paises/yibuti/": "6ac0a83547",
"./paises/zambia/historia/": "421822f572",
"./paises/zambia/": "e1d340eb82",
"./paises/zimbabue/historia/": "d00055c38d",
"./paises/zimbabue/": "b7ee9a329a",
"./perro/": "cae14a1242",
"./planificador-clasico/": "41a6ebb362",
"./planificador-puntos/": "e3ea44e9c2",
"./planificador/": "0b404cba74",
"./presupuesto/": "745009acd9",
"./visados/": "fb1fa04a17",
"./assets/css/site.css?v=4afb91902a": "4afb91902a",
"./assets/icons/icon-192.png": "afb2518dd3",
"./assets/icons/icon-512.png": "195ee555af",
"./assets/icons/icon-maskable-512.png": "6c5d07d1cf",
"./assets/js/africa.geo.json": "782c25c3cf",
"./assets/js/cpdmap.js?v=cce81a6e10": "cce81a6e10",
"./assets/js/creador-pdi.js?v=569eeec2d5": "569eeec2d5",
"./assets/js/estancias.js?v=3c567b24fc": "3c567b24fc",
"./assets/js/fotos-4x4.js?v=7d053de40f": "7d053de40f",
"./assets/js/map.js?v=eb225968a5": "eb225968a5",
"./assets/js/pdi-detalle.json": "fa7790481d",
"./assets/js/perromap.js?v=54b952ce88": "54b952ce88",
"./assets/js/planificador-puntos.js?v=abac5b1e52": "abac5b1e52",
"./assets/js/planificador-puntos.json": "d8a0331f90",
"./assets/js/presupuesto-xlsx.js?v=5d6c4debba": "5d6c4debba",
"./assets/js/presupuesto.js?v=6debb45994": "6debb45994",
"./assets/js/viaje.js?v=14612cf4a2": "14612cf4a2",
"./assets/js/visamap.js?v=1ba5c52726": "1ba5c52726",
"./assets/vendor/Sortable.min.js": "18a2566c3d",
"./assets/vendor/images/layers-2x.png": "152a162333",
"./assets/vendor/images/layers.png": "c9e7528e49",
"./assets/vendor/images/marker-icon-2x.png": "cf3a536596",
"./assets/vendor/images/marker-icon.png": "60a90bcbb2",
"./assets/vendor/images/marker-shadow.png": "7b6a8df639",
"./assets/vendor/leaflet.css": "ec929f1100",
"./assets/vendor/leaflet.js": "5a640ff863",
"./manifest.webmanifest": "4000a74106"
};

const MAPA = './__a27-huellas.json';
const FIJAS = ['a27-tiles-esri', 'a27-fotos'];
const hex = buf => Array.from(new Uint8Array(buf), b => b.toString(16).padStart(2, '0')).join('');
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const nueva = await caches.open(VERSION);
    // Caché de la versión anterior con su mapa de huellas (la más reciente primero).
    let vieja = null, antes = {};
    const previas = (await caches.keys()).filter(k => k.startsWith('a27-') && k !== VERSION && !FIJAS.includes(k)).reverse();
    for (const k of previas) {
      const c = await caches.open(k), m = await c.match(MAPA);
      if (m) { vieja = c; antes = await m.json().catch(() => ({})); break; }
    }
    const urls = Object.keys(PRECACHE), guardado = {};
    let i = 0;
    const obrero = async () => {
      while (i < urls.length) {
        const u = urls[i++], h = PRECACHE[u];
        try {
          if (vieja && antes[u] === h) {
            const r = await vieja.match(u);
            if (r) { await nueva.put(u, r); guardado[u] = h; continue; }
          }
          // cache:'reload' salta la caché HTTP del navegador (GitHub la guarda 10 min).
          const res = await fetch(new Request(u, {cache: 'reload'}));
          if (!res.ok) continue;
          const buf = await res.clone().arrayBuffer();
          const ok = hex(await crypto.subtle.digest('SHA-1', buf)).slice(0, h.length) === h;
          await nueva.put(u, res);
          if (ok) guardado[u] = h;     // si el CDN aún servía la copia vieja, se vuelve a pedir la próxima vez
        } catch (_) {}
      }
    };
    await Promise.all(Array.from({length: 6}, obrero));
    await nueva.put(MAPA, new Response(JSON.stringify(guardado), {headers: {'Content-Type': 'application/json'}}));
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && !FIJAS.includes(k)).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('message', e => { if (e.data === 'skip') self.skipWaiting(); });
const guardar = (nombre, clave, res) => { if (res && (res.ok || res.type === 'opaque')) { const copia = res.clone(); caches.open(nombre).then(c => c.put(clave, copia)); } return res; };
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.hostname === 'router.project-osrm.org') return;   // rutas del Planificador: directo a la red
  if (url.hostname === 'server.arcgisonline.com' || url.hostname === 'tile.openstreetmap.org') {   // teselas de los mapas base
    e.respondWith(caches.open('a27-tiles-esri').then(c => c.match(req).then(m => m || fetch(req).then(res => { if (res.ok) c.put(req, res.clone()); return res; }).catch(() => new Response('', {status: 408})))));
    return;
  }
  if (url.origin === location.origin) {
    // Carcasa primero: lo que está en la caché de esta versión se sirve al instante,
    // sin esperar a la red (con una conexión lenta cada petición a GitHub tarda 1-3 s).
    // Las versiones nuevas llegan por el propio service worker: al publicar, se
    // instala en segundo plano bajando solo lo que ha cambiado y la página se recarga.
    const nav = req.mode === 'navigate', conV = url.searchParams.has('v');
    const limpia = url.origin + url.pathname.replace(/index\.html$/, '');
    const fija = req.destination === 'image' || url.pathname.includes('/assets/img/');
    e.respondWith((async () => {
      const c = await caches.open(VERSION);
      const m = (conV ? await c.match(url.href) : null) || await c.match(limpia) || (fija ? await caches.match(limpia) : null);
      if (m) return m;
      try {
        const res = nav ? await fetch(limpia + url.search, {cache: 'no-cache', credentials: 'same-origin'}) : await fetch(req);
        if (nav && res.redirected) return Response.redirect(res.url, 302);   // /pais → /pais/ (enlaces relativos)
        return guardar(fija ? 'a27-fotos' : VERSION, conV ? url.href : limpia, res);
      } catch (err) {
        return (await caches.match(limpia, {ignoreSearch: true})) || (nav ? await c.match(new URL('./', self.registration.scope).href) : null) || Response.error();
      }
    })());
    return;
  }
  // Fotos externas (Commons y otras webs): caché propia que no se borra al actualizar la app.
  if (req.destination === 'image') {
    e.respondWith(caches.match(req).then(m => m || fetch(req).then(res => guardar('a27-fotos', req, res))));
    return;
  }
  e.respondWith(caches.match(req).then(m => m || fetch(req).then(res =>
    (url.hostname.includes('gstatic') || url.hostname.includes('googleapis') || url.hostname.includes('unpkg') || url.hostname.includes('cdnjs') || url.hostname.includes('jsdelivr')) ? guardar(VERSION, req, res) : res)));
});
