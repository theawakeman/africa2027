/* Planificador (por puntos) · África 2027
   El viaje es una lista de puntos (ida y vuelta). La app mete los puestos
   fronterizos, pide la carretera a OSRM, reparte los km por países y cuenta
   los días. Datos: A27_PP (en la página) + planificador-puntos.json (fase 1).
   Todo se guarda en este navegador, aparte del Planificador clásico. */
(function(){
'use strict';
const CFG = A27_PP, PA = CFG.paises;
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const grp = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const num = (v, d = 0) => { const [a, b] = Math.abs(Number(v) || 0).toFixed(d).split('.'); return grp(a) + (b ? ',' + b : ''); };
const MES = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
const fecha = (d, y) => d.getUTCDate() + ' ' + MES[d.getUTCMonth()] + (y ? ' ' + d.getUTCFullYear() : '');
const addDays = (iso, n) => { const d = new Date((iso || CFG.salida) + 'T00:00:00Z'); if (isNaN(d)) return new Date(CFG.salida + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + Math.round(n)); return d; };
const nom = s => (PA[s] ? PA[s].n : s || '—');
function hav(a, b){
  const p1 = a[0] * Math.PI / 180, p2 = b[0] * Math.PI / 180, dl = (b[1] - a[1]) * Math.PI / 180;
  const h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
}
const F = 1.25;
const SC = document.querySelector('script[src*="assets/js/planificador-puntos.js"]');
const raiz = SC ? SC.getAttribute('src').split('assets/js/')[0] : '../';

// ------------------------------------------------------------------ estado
const KEY = 'a27pp-estado-v1', VKEY = 'a27pp-viajes-v1';
// recto: puntos a los que se llega «por pista», a mano y en línea recta
// paso:  puntos a los que se llega por un tramo «de paso» (más km al día)
const VACIO = () => ({paises: [], evitar: [], ida: [], vuelta: [], libres: {}, dias: {}, recto: {}, paso: {}, tdias: {}, vuelta_auto: '', fer_ida: '', fer_vuelta: '', salida: CFG.salida, kmdia: CFG.ritmo_v || 250, kmdia_t: CFG.ritmo_t || 450, margen: 10, nombre: ''});
// Todo viaje que entra en la página (al abrir, crear, importar o traer) pasa por aquí:
// rellena lo que falte para que ningún campo quede sin definir (antes, «Empezar de cero»
// dejaba sin «recto» ni «paso» y el primer punto que se añadía rompía la página).
function normaliza(o){
  const s = Object.assign(VACIO(), (o && typeof o === 'object') ? JSON.parse(JSON.stringify(o)) : {});
  ['paises', 'evitar', 'ida', 'vuelta'].forEach(k => { if (!Array.isArray(s[k])) s[k] = []; });
  ['libres', 'dias', 'recto', 'paso', 'tdias'].forEach(k => { if (!s[k] || typeof s[k] !== 'object' || Array.isArray(s[k])) s[k] = {}; });
  if (!s.kmdia) s.kmdia = CFG.ritmo_v || 250;
  if (!s.kmdia_t) s.kmdia_t = CFG.ritmo_t || 450;
  if (typeof s.nombre !== 'string') s.nombre = '';
  if (!['', 'rapida', 'corta'].includes(s.vuelta_auto)) s.vuelta_auto = '';
  return s;
}
let S;
try { S = normaliza(JSON.parse(localStorage.getItem(KEY) || '{}')); } catch(e) { S = VACIO(); }
// Si el viaje abierto se borró de «Mis viajes» (en esta u otra pestaña), queda como viaje sin nombre
if (S.nombre && !leerV()[S.nombre]) S.nombre = '';
// Cada cambio se guarda al momento como viaje abierto y, si el viaje tiene nombre, también
// en «Mis viajes» (sin tener que pulsar nada). El segundo guardado va con un pequeño retardo
// para llevar ya los km y días recalculados; antes de cambiar de viaje o cerrar la página
// se fuerza (guardarYa) para no perder el último cambio.
let T_AUTO = null, ULT_GUARDADO = null;
const save = () => { registrar(); try { localStorage.setItem(KEY, JSON.stringify(S)); } catch(e) {}
  clearTimeout(T_AUTO); T_AUTO = setTimeout(autoGuardar, 700); };
// Deshacer / rehacer: cada cambio guardado deja una foto del viaje (sin el nombre, que no se deshace).
// Hasta HMAX pasos por viaje, en memoria de la página (se vacía al abrir o crear otro viaje).
const HMAX = 60; let HIST = [], REH = [], FOTO = null;
const foto = () => { const o = Object.assign({}, S); delete o.nombre; return JSON.stringify(o); };
function registrar(){ const f = foto(); if (FOTO === null) { FOTO = f; return; } if (f === FOTO) return;
  HIST.push(FOTO); if (HIST.length > HMAX) HIST.shift(); REH = []; FOTO = f; pintarHist(); }
function reiniciarHist(){ HIST = []; REH = []; FOTO = foto(); pintarHist(); }
function volverA(f){ const n = S.nombre; S = normaliza(JSON.parse(f)); S.nombre = n; FOTO = f;
  try { localStorage.setItem(KEY, JSON.stringify(S)); } catch(e) {} clearTimeout(T_AUTO); T_AUTO = setTimeout(autoGuardar, 700);
  if (typeof MAP !== 'undefined' && MAP) MAP.closePopup(); calcular(); pintarHist(); }
function deshacer(){ if (!HIST.length) { msg('No hay nada que deshacer.'); return; } REH.push(FOTO); volverA(HIST.pop()); msg('Cambio deshecho.' + (HIST.length ? ` Puedes deshacer ${HIST.length} más.` : '')); }
function rehacer(){ if (!REH.length) { msg('No hay nada que rehacer.'); return; } HIST.push(FOTO); volverA(REH.pop()); msg('Cambio rehecho.'); }
function pintarHist(){ const d = document.getElementById('pp-deshacer'), r = document.getElementById('pp-rehacer'); if (!d || !r) return;
  d.disabled = !HIST.length; r.disabled = !REH.length;
  d.title = HIST.length ? `Deshacer el último cambio del viaje (${HIST.length} paso${HIST.length === 1 ? '' : 's'} en memoria). Atajo: ⌘Z / Ctrl+Z` : 'No hay cambios que deshacer';
  r.title = REH.length ? `Rehacer lo último que has deshecho (${REH.length} paso${REH.length === 1 ? '' : 's'}). Atajo: ⇧⌘Z / Ctrl+Y` : 'No hay nada que rehacer'; }
function autoGuardar(){
  if (!S.nombre) return;
  const V = leerV(); if (!V[S.nombre]) return;
  if (JSON.stringify(V[S.nombre].S) === JSON.stringify(S)) return;
  V[S.nombre] = {S: JSON.parse(JSON.stringify(S)), fecha: new Date().toISOString(), r: R ? {km: Math.round(R.kmTot + R.kmEU), dias: R.dias} : V[S.nombre].r};
  if (escV(V)) { ULT_GUARDADO = new Date(); const g = $('pp-vest'); if (g) g.textContent = '✓ guardado a las ' + ULT_GUARDADO.toLocaleTimeString('es-ES', {hour: '2-digit', minute: '2-digit'}); }
}
const guardarYa = () => { clearTimeout(T_AUTO); try { localStorage.setItem(KEY, JSON.stringify(S)); } catch(e) {} autoGuardar(); };
function msg(t){ const m = $('pp-msg'); m.innerHTML = t; m.hidden = !t; clearTimeout(msg.t); if (t) msg.t = setTimeout(() => { m.hidden = true; }, 4500); }

// ------------------------------------------------------------------ datos
let PROPIOS = {}, PDET = {}, CREANDO = false, POP_LIBRE = null;
let FRID = {};
let PUNTOS = {}, PORPAIS = {}, FRPAR = {}, FRTODAS = [], GEO = null, POLIS = [], SINCTRL = new Set();
const GRAFO = {};
CFG.fronteras.forEach(([a, b, t]) => { (GRAFO[a] = GRAFO[a] || []).push([b, t]); (GRAFO[b] = GRAFO[b] || []).push([a, t]); });
function punto(id){
  if (PUNTOS[id]) return PUNTOS[id];
  if (PROPIOS[id]) return PROPIOS[id];
  const l = S.libres[id];
  // Segunda (o tercera…) vez por el mismo punto: una entrada propia que apunta al original, con sus días (0 por defecto)
  // Puesto fronterizo usado como punto del viaje: se cruza por ahí
  if (l && l.fr) { const f = FRID[l.fr]; return f ? {id, libre: true, fr: l.fr, nombre: f.nombre, pais: f.pais, lat: f.lat, lon: f.lon, dias: 0, cat: 'Frontera · ' + V_TXT[vDe(f)], prio: '', perro: 'sin_dato', tiempo: ''} : null; }
  if (l && l.ref) { const b = l.ref !== id && punto(l.ref); return b ? {...b, id, rep: l.ref, dias: 0, r4: null} : null; }
  return l ? {id, libre: true, nombre: l.nombre, pais: l.pais, lat: l.lat, lon: l.lon, dias: 0, cat: l.r4 ? 'Ruta 4x4 · ' + (l.r4pos === 'a' ? 'inicio' : 'final') : 'Paso por aquí', prio: '', perro: 'sin_dato', tiempo: '', r4: l.r4 || null} : null;
}
const diasDe = p => (S.dias[p.id] != null && S.dias[p.id] !== '' ? parseFloat(S.dias[p.id]) || 0 : p.dias);

// Polígonos para saber en qué país cae cada punto de la carretera
function prepGeo(g){
  POLIS = g.features.map(f => {
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
    let mnx = 180, mny = 90, mxx = -180, mxy = -90;
    polys.forEach(p => p[0].forEach(([x, y]) => { mnx = Math.min(mnx, x); mxx = Math.max(mxx, x); mny = Math.min(mny, y); mxy = Math.max(mxy, y); }));
    return {s: f.properties.slug, polys, bb: [mnx, mny, mxx, mxy]};
  });
}
function dentro(lat, lon, poly){
  let d = false;
  poly.forEach(anillo => { for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
    const [xi, yi] = anillo[i], [xj, yj] = anillo[j];
    if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) d = !d; } });
  return d;
}
const PCACHE = new Map();
function paisDe(lat, lon){
  const k = lat.toFixed(2) + ',' + lon.toFixed(2);
  if (PCACHE.has(k)) return PCACHE.get(k);
  let r = null;
  for (const P of POLIS) { const b = P.bb; if (lon < b[0] || lon > b[2] || lat < b[1] || lat > b[3]) continue;
    if (P.polys.some(p => dentro(lat, lon, p))) { r = P.s; break; } }
  PCACHE.set(k, r); return r;
}

// ------------------------------------------------------------------ carretera (OSRM, cacheada; misma caché que el Planificador)
const LKEY = 'a27-enlaces-v1', OSRM = 'https://router.project-osrm.org/route/v1/driving/';
let ENL = {};
try { ENL = JSON.parse(localStorage.getItem(LKEY) || '{}') || {}; } catch(e) { ENL = {}; }
const COLA = new Map(), FALLO = new Map();
let VUELO = 0, T_REP = null, T_GUARDA = null;
const ck = p => p[0].toFixed(3) + ',' + p[1].toFixed(3);
function enlace(a, b){
  const d = hav(a, b);
  if (d < 1) return {pts: [a, b], km: d, real: true};
  const ka = ck(a), kb = ck(b), inv = ka > kb, key = inv ? kb + '|' + ka : ka + '|' + kb, e = ENL[key];
  // Rodeo absurdo (pista que OpenStreetMap no enlaza o frontera cerrada que sí enlaza):
  // se descarta y queda en línea recta con km estimados.
  if (e && e.km > 2.5 * d + 100) return {pts: [a, b], km: d * F, real: true, rodeo: true};
  if (e) { const al = (e.alt || []).map(x => ({pts: inv ? x.p.slice().reverse() : x.p, km: x.km}));
    return {pts: inv ? e.p.slice().reverse() : e.p, km: e.km, real: true, alts: al, conAlt: !!e.alt, key}; }
  if (!(Date.now() - (FALLO.get(key) || 0) < 60000) && !COLA.has(key)) { COLA.set(key, inv ? [b, a] : [a, b]); setTimeout(pedir, 0); }
  return {pts: [a, b], km: d * F, real: false};
}
function repedir(key, a, b){
  if (!ENL[key] || ENL[key].alt || COLA.has(key) || Date.now() - (FALLO.get(key) || 0) < 60000) return;
  COLA.set(key, ck(a) > ck(b) ? [b, a] : [a, b]); setTimeout(pedir, 0);
}
// Tramo con pista conocida: si empieza (o acaba) junto a un extremo de una pista y
// esta le acerca al destino, se sigue la pista y el resto va por carretera.
function tramo(a, b){
  const dab = hav(a, b);
  for (const pi of (CFG.pistas || [])) {
    const P = pi.pts, n = P.length;
    for (const rev of [false, true]) {
      const pts = rev ? P.slice().reverse() : P, E1 = pts[0], E2 = pts[n - 1];
      if (hav(a, E1) <= 40 && hav(E2, b) < dab - 50) {
        const r = enlace(E2, b);
        return {pts: [a, ...pts, ...r.pts.slice(1)], km: hav(a, E1) * F + pi.km + r.km, real: r.real, rodeo: r.rodeo, pista: pi};
      }
      if (hav(b, E2) <= 40 && hav(a, E1) < dab - 50) {
        const r = enlace(a, E1);
        return {pts: [...r.pts, ...pts.slice(1), b], km: r.km + pi.km + hav(E2, b) * F, real: r.real, rodeo: r.rodeo, pista: pi};
      }
    }
  }
  return enlace(a, b);
}
function pedir(){
  while (VUELO < 3 && COLA.size) {
    const [key, [a, b]] = COLA.entries().next().value; COLA.delete(key); VUELO++;
    fetch(OSRM + a[1] + ',' + a[0] + ';' + b[1] + ',' + b[0] + '?overview=simplified&geometries=geojson&alternatives=3')
      .then(r => r.ok ? r.json() : Promise.reject(r.status))
      .then(j => { const rt = j.routes && j.routes[0]; if (!rt) throw 0;
        const geo = r => { const p = r.geometry.coordinates.map(c => [Math.round(c[1] * 1e3) / 1e3, Math.round(c[0] * 1e3) / 1e3]);
          return {km: Math.round(r.distance / 100) / 10, p: [a, ...p.slice(1, -1), b]}; };
        // Se guardan también las alternativas: si la primera sale del país sin pasar por un puesto oficial, se prueba otra.
        ENL[key] = {...geo(rt), alt: j.routes.slice(1).map(geo)};
        clearTimeout(T_GUARDA); T_GUARDA = setTimeout(() => { try { localStorage.setItem(LKEY, JSON.stringify(ENL)); } catch(e) {} }, 800); })
      .catch(() => { FALLO.set(key, Date.now()); })
      .finally(() => { VUELO--; clearTimeout(T_REP); T_REP = setTimeout(() => { if (!VUELO && !COLA.size) calcular(); }, 300); pedir(); });
  }
}

// ------------------------------------------------------------------ ferris
function ferrisDe(dir, cerca){
  const man = dir === 'ida' ? S.fer_ida : S.fer_vuelta, f0 = CFG.ferris.find(f => f.id === man);
  if (f0) return {f: f0, auto: false};
  if (!cerca) return {f: CFG.ferris.find(f => f.id === CFG.ferry_pref.marruecos) || CFG.ferris[0], auto: true};
  let best = null, bd = Infinity;
  CFG.ferris.forEach(f => { const d = hav(cerca, f.pos) + (CFG.ferry_pref[f.pais] === f.id ? -60 : 0) + f.km_eu / 1000; if (d < bd) { bd = d; best = f; } });
  return {f: best, auto: true};
}

// ------------------------------------------------------------------ camino entre países y puestos fronterizos
function caminoPaises(a, b){
  if (a === b) return [a];
  const act = new Set(S.paises), ev = new Set(S.evitar), dist = {[a]: 0}, prev = {}, hecho = new Set();
  for (;;) {
    let u = null, m = Infinity;
    for (const k in dist) if (!hecho.has(k) && dist[k] < m) { m = dist[k]; u = k; }
    if (u === null || u === b) break;
    hecho.add(u);
    (GRAFO[u] || []).forEach(([v, t]) => {
      if (t === 'cerrada' || !PA[v] || !PA[v].pos || !PA[u] || !PA[u].pos) return;
      // Por tierra solo se pasa de un país a otro por un puesto fronterizo oficial y utilizable
      // (comprobado con fuentes: fronteras_verificadas.json). Sin puesto no hay arista.
      if (t !== 'ferry' && !SINCTRL.has(u + '|' + v) && !(FRPAR[u < v ? u + '|' + v : v + '|' + u] || []).length) return;
      const libre = act.has(v) || v === b;
      if ((t === 'evitar' || PA[v].cf) && !libre) return;
      if (ev.has(v) && v !== b) return;
      const w = hav(PA[u].pos, PA[v].pos) * (libre ? 1 : 2.5) + (t === 'ferry' ? 300 : 0);
      if (!(v in dist) || m + w < dist[v]) { dist[v] = m + w; prev[v] = u; }
    });
  }
  if (!(b in dist)) return null;
  const p = [b]; let x = b; while (x !== a) { x = prev[x]; p.unshift(x); }
  return p;
}
const PEN_V = {abierta: 0, abierta_condiciones: 60, sin_confirmar: 400, sin_dato: 400, cerrada: 1e6};
const V_TXT = {abierta: 'abierto', abierta_condiciones: 'abierto con condiciones', sin_confirmar: 'sin confirmar', sin_dato: 'sin comprobar', cerrada: 'cerrado'};
const V_COL = {abierta: '#2E7D32', abierta_condiciones: '#C47F17', sin_confirmar: '#8A6BB0', sin_dato: '#9AA4AA', cerrada: '#B43A3A'};
const vDe = f => (f.verif && f.verif.v) || (f.estado === 'cerrada' ? 'cerrada' : 'sin_dato');
function popFrontera(f){
  const v = vDe(f), fu = (f.verif && f.verif.fuentes) || [];
  return `<div class="pp-pop"><strong>${esc(f.nombre)}</strong><small>${esc(nom(f.pais))} – ${esc(nom(f.otro))}</small>
    <span class="pp-vd" style="border-left-color:${V_COL[v]}"><b>${esc(V_TXT[v])}</b>${f.verif ? ' · comprobado el ' + esc(f.verif.fecha) : ''}</span>
    ${f.verif ? `<p>${esc(f.verif.r)}</p>` : '<p>Sin comprobación con fuentes: no se usa para calcular la ruta si hay otro puesto.</p>'}
    ${fu.length ? `<div class="pp-fu"><b>Fuentes</b>${fu.map(x => `<a href="${esc(x.u)}" target="_blank" rel="noopener">${esc(x.t || x.u)}</a>${x.d ? ' <small>(' + esc(x.d) + ')</small>' : ''}`).join('')}</div>` : ''}
    <div class="acc"><button type="button" class="pp-b big ida" data-fradd="ida|${esc(f.id)}" title="Cruzar por este puesto en la ida: se mete en el viaje como punto obligado">+ Ida</button><button type="button" class="pp-b big vuelta" data-fradd="vuelta|${esc(f.id)}" title="Cruzar por este puesto en la vuelta: se mete en el viaje como punto obligado">+ Vuelta</button></div>
    <a href="${raiz}${esc(f.ficha)}" target="_blank" rel="noopener">Ver en la ficha del país</a></div>`;
}
function puesto(x, y, desde, hacia){
  const c = FRPAR[x < y ? x + '|' + y : y + '|' + x] || [];
  let best = null, bd = Infinity;
  // Se prefieren los puestos por los que pasan los recorridos de las fichas (pasos
  // oficiales ya estudiados): uno que no está en ningún recorrido cuenta 250 km más.
  // Y según la comprobación con fuentes: abierto sin más < abierto con condiciones < sin confirmar.
  c.forEach(f => { const d = hav(desde, [f.lat, f.lon]) + hav([f.lat, f.lon], hacia) + (f.cerca ? 0 : 250) + PEN_V[vDe(f)]; if (d < bd) { bd = d; best = f; } });
  return best;
}

// ------------------------------------------------------------------ rutas 4x4 (content/offroad) y GPX importados
const R4 = {}, GKEY = 'a27pp-gpx-v1';
let GPX = {};
try { GPX = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; } catch(e) { GPX = {}; }
const guardaGPX = () => { try { localStorage.setItem(GKEY, JSON.stringify(GPX)); return true; } catch(e) { msg('No cabe más en el navegador: quita algún GPX.'); return false; } };
const ruta4 = id => R4[id] || (GPX[id] ? {id, gpx: true, ...GPX[id]} : null);
const largo = pts => pts.reduce((s, q, i) => s + (i ? hav(pts[i - 1], q) : 0), 0);
const G_TXT = {no: 'sin guía', recomendado: 'guía recomendado', obligatorio: 'guía obligatorio', 'autorización': 'autorización previa'};
// Tramo que sigue la ruta 4x4 o el GPX entre sus dos extremos (en el sentido que toque).
function tramo4(r, a, b){
  const n = r.pts.length, rev = hav(a, r.pts[n - 1]) + hav(b, r.pts[0]) < hav(a, r.pts[0]) + hav(b, r.pts[n - 1]) - 1;
  const P = rev ? r.pts.slice().reverse() : r.pts, km = r.km || largo(P) * (r.gpx ? 1 : 1.2);
  const nota = r.gpx ? 'GPX importado' : `${r.estado || 'ruta 4x4'} · ${G_TXT[r.guia] || r.guia || ''} · trazado aproximado por puntos de paso`;
  return {pts: [a, ...P, b], km, real: true, pista: {nombre: r.nombre, km, pts: P, nota, rojo: r.estado === 'desaconsejada', r4: r.id}};
}
// Mete una ruta en el viaje: un «inicio» y un «final» seguidos, en el hueco y el sentido que menos km suman.
function meterRuta(id, m){
  const r = ruta4(id); if (!r) return;
  if (Object.values(S.libres).some(l => l.r4 === id && (S.ida.concat(S.vuelta)).some(x => S.libres[x] === l))) { msg('Esa ruta ya está en el viaje.'); return; }
  const n = r.pts.length, t = Date.now().toString(36), ia = 'libre-' + t + 'a', ib = 'libre-' + t + 'b';
  const mk = (q, pos) => ({lat: q[0], lon: q[1], pais: paisDe(q[0], q[1]) || r.pais || '', nombre: (pos === 'a' ? 'Inicio · ' : 'Final · ') + r.nombre, r4: id, r4pos: pos});
  const lista = m === 'ida' ? S.ida : S.vuelta;
  const ini = m === 'ida' ? (R ? R.FI.f.pos : null) : (S.ida.length ? posDe(punto(S.ida[S.ida.length - 1])) : (R ? R.FI.f.pos : null));
  const fin = m === 'vuelta' ? (R ? R.FV.f.pos : null) : null, pos = lista.map(x => posDe(punto(x)));
  let best = [lista.length, false], bc = Infinity;
  for (const rev of [false, true]) { const A = rev ? r.pts[n - 1] : r.pts[0], B = rev ? r.pts[0] : r.pts[n - 1];
    for (let i = 0; i <= lista.length; i++) { const u = i ? pos[i - 1] : ini, v = i < lista.length ? pos[i] : fin;
      const c = (u ? hav(u, A) : 0) + (v ? hav(B, v) : 0) - (u && v ? hav(u, v) : 0); if (c < bc) { bc = c; best = [i, rev]; } } }
  S.libres[ia] = mk(best[1] ? r.pts[n - 1] : r.pts[0], 'a'); S.libres[ib] = mk(best[1] ? r.pts[0] : r.pts[n - 1], 'b');
  lista.splice(best[0], 0, ia, ib);
  [S.libres[ia].pais, S.libres[ib].pais].forEach(s => { if (s && PA[s] && !S.paises.includes(s)) S.paises.push(s); });
  // Por pista se va más despacio: los días de la ruta que no cubre la conducción normal van en su final.
  const extra = Math.max(0, Math.round(((r.dias || 0) - (r.km || largo(r.pts)) / Math.max(50, +S.kmdia || 300)) * 2) / 2);
  if (extra) S.dias[ib] = extra;
  save(); MAP && MAP.closePopup(); calcular(); msg(`<b>${esc(r.nombre)}</b> en la ${m}.`);
}
// Países y zonas que cruza una ruta (para el GPX)
function cruza(pts){
  const km = {}, zs = new Map();
  for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], d = hav(a, b), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    const s = paisDe(m[0], m[1]); if (s) km[s] = (km[s] || 0) + d;
    const z = ZONAS.length ? zonaDe(m[0], m[1]) : null; if (z) zs.set(z.id, z); }
  return {km, zonas: [...zs.values()]};
}
function popRuta(r){
  const en = Object.values(S.libres).some(l => l.r4 === r.id && S.ida.concat(S.vuelta).some(x => S.libres[x] === l));
  const acc = en ? '<div class="acc"><b>En tu viaje</b></div>' : `<div class="acc"><button type="button" class="pp-b big ida" data-r4="${esc(r.id)}|ida" title="Mete esta ruta entera en la ida (su inicio y su final), en el sentido y el hueco que menos km suman">+ Ida</button><button type="button" class="pp-b big vuelta" data-r4="${esc(r.id)}|vuelta" title="Mete esta ruta entera en la vuelta (su inicio y su final), en el sentido y el hueco que menos km suman">+ Vuelta</button></div>`;
  if (r.gpx) { const c = cruza(r.pts);
    return `<div class="pp-pop"><strong>${esc(r.nombre)}</strong><div class="meta">GPX importado · ${num(r.km)} km · ${r.pts.length} puntos</div>
      <p class="pp-r4">Países: ${Object.entries(c.km).sort((a, b) => b[1] - a[1]).map(([s, k]) => esc(nom(s)) + ' ' + num(k) + ' km').join(', ') || '—'}</p>
      ${c.zonas.length ? `<p class="pp-r4">Cruza: ${c.zonas.map(z => `<span class="pp-zona ${z.nivel}">${esc(z.nombre)}</span>`).join(' ')}</p>` : ''}
      ${acc}<div class="lnk"><button type="button" class="a27-popup-expand" data-gpxq="${esc(r.id)}" title="Borra este GPX de este navegador">Quitar el GPX</button></div></div>`; }
  return `<div class="pp-pop"><strong>${esc(r.nombre)}</strong><div class="meta">Ruta 4x4 · ${esc(nom(r.pais))} · ~${num(r.km)} km · ${num(r.dias, 1)} d · ${esc(r.dificultad)}</div>
    <span class="pp-zona ${r.estado === 'desaconsejada' ? 'rojo' : r.estado === 'recomendada' ? '' : 'naranja'}">${esc(r.estado)}</span> <span class="pp-r4">${esc(G_TXT[r.guia] || r.guia || '')}${r.perro ? ' · perro: ' + esc({si: 'sí', condiciones: 'con condiciones', no: 'no', sin_dato: 'sin dato'}[r.perro] || r.perro) : ''}</span>
    <p class="pp-r4">${esc(r.desc)}</p>${r.riesgos ? `<p class="pp-r4"><b>Riesgos:</b> ${esc(r.riesgos)}</p>` : ''}
    ${acc}<div class="lnk"><button type="button" class="a27-popup-expand" data-foto4="${esc(r.pais)}|rx|${esc(r.id.split('-rx').pop())}|${esc(r.nombre)}" data-raiz="${raiz}" title="Añade tus fotos a este sitio 4x4 (se guardan en este navegador)">Añadir fotos</button><a href="${raiz}${esc(r.ficha)}" target="_blank" rel="noopener">Ver en la ficha</a>${r.wikiloc ? `<a href="${esc(r.wikiloc)}" target="_blank" rel="noopener">Wikiloc de la zona</a>` : ''}</div></div>`;
}
let CAPA_4 = null;
function pintar4x4(){
  if (!MAP) return;
  if (!CAPA_4) CAPA_4 = L.layerGroup().addTo(MAP);
  CAPA_4.clearLayers();
  const ver = !$('pp-verr4') || $('pp-verr4').checked, act = $('pp-vertodos').checked ? null : new Set(S.paises);
  const dib = (r, color) => L.polyline(r.pts, {pane: 'rutas', color, weight: 4, opacity: .85, dashArray: r.gpx ? null : '9 6'})
    .bindTooltip('<b>' + esc(r.nombre) + '</b><br>' + (r.gpx ? 'GPX' : 'Ruta 4x4') + ' · ~' + num(r.km) + ' km', {sticky: true, className: 'a27-tip'})
    .bindPopup(() => popRuta(r), {maxWidth: 330, minWidth: 250}).addTo(CAPA_4);
  if (ver) Object.values(R4).forEach(r => { if (!act || act.has(r.pais)) dib(r, r.estado === 'desaconsejada' ? '#B43A3A' : '#9C6B00'); });
  if (ver) Object.keys(GPX).forEach(id => dib(ruta4(id), '#7B3FA0'));
  const ul = $('pp-gpx'); if (ul) { const ks = Object.keys(GPX);
    $('pp-gpx-n').textContent = ks.length ? ks.length + '' : '';
    ul.innerHTML = ks.map(id => `<li><span><button type="button" class="pp-ver" data-gpxver="${esc(id)}" title="Ver este GPX en el mapa">${esc(GPX[id].nombre)}</button><small>${num(GPX[id].km)} km</small></span><button type="button" class="pp-b ida" data-r4="${esc(id)}|ida" title="Meter en la ida">+ Ida</button><button type="button" class="pp-b vuelta" data-r4="${esc(id)}|vuelta" title="Meter en la vuelta">+ Vuelta</button><button type="button" class="pp-b x" data-gpxq="${esc(id)}" title="Quitar">✕</button></li>`).join(''); }
}
function leerGPX(file){
  file.text().then(txt => {
    const x = new DOMParser().parseFromString(txt, 'application/xml');
    if (x.querySelector('parsererror')) throw new Error('no es un GPX válido');
    let q = [...x.getElementsByTagName('trkpt')]; if (!q.length) q = [...x.getElementsByTagName('rtept')];
    const all = q.map(e => [+e.getAttribute('lat'), +e.getAttribute('lon')]).filter(p => isFinite(p[0]) && isFinite(p[1]));
    if (all.length < 2) throw new Error('no tiene track ni ruta');
    const km = largo(all);
    // Se simplifica a un punto cada ~300 m (y 1.500 como mucho) para que quepa en el navegador
    let pts = [all[0]]; all.forEach(p => { if (hav(pts[pts.length - 1], p) > .3) pts.push(p); }); pts.push(all[all.length - 1]);
    if (pts.length > 1500) { const k = Math.ceil(pts.length / 1500); pts = pts.filter((p, i) => i % k === 0 || i === pts.length - 1); }
    pts = pts.map(p => [Math.round(p[0] * 1e5) / 1e5, Math.round(p[1] * 1e5) / 1e5]);
    const nm = (x.querySelector('trk > name') || x.querySelector('metadata > name') || x.querySelector('rte > name') || {}).textContent || file.name.replace(/\.gpx$/i, '');
    const id = 'gpx-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
    GPX[id] = {nombre: nm.trim().slice(0, 90), km: Math.round(km * 10) / 10, pts, pais: paisDe(pts[0][0], pts[0][1]) || ''};
    if (!guardaGPX()) { delete GPX[id]; return; }
    pintar4x4(); MAP.fitBounds(L.latLngBounds(pts), {padding: [30, 30]});
    msg(`GPX <b>${esc(GPX[id].nombre)}</b>: ${num(km)} km. Tócalo en el mapa para ver lo que cruza o meterlo en el viaje.`);
  }).catch(e => msg('No se ha podido leer ' + esc(file.name) + ': ' + esc(e.message || e)));
}
// Buscador: nombre de un lugar (Nominatim) o coordenadas en cualquier formato habitual, o un enlace de Google Maps.
function coords(t){
  t = t.trim();
  let m = t.match(/@(-?\d+\.\d+),(-?\d+\.\d+)/) || t.match(/!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)/) || t.match(/[?&](?:q|ll|query|destination)=(-?\d+\.?\d*)\s*(?:,|%2C)\s*(-?\d+\.?\d*)/i);
  if (m) return [+m[1], +m[2]];
  const dms = [...t.matchAll(/(\d+(?:[.,]\d+)?)\s*[°º]\s*(?:(\d+(?:[.,]\d+)?)\s*['’′])?\s*(?:(\d+(?:[.,]\d+)?)\s*(?:["”″]|''))?\s*([NSEWOnsewo])/g)];
  if (dms.length === 2) { const v = dms.map(x => { let d = +x[1].replace(',', '.') + (+(x[2] || '0').replace(',', '.')) / 60 + (+(x[3] || '0').replace(',', '.')) / 3600; return /[SWOswo]/.test(x[4]) ? -d : d; });
    return /[NSns]/.test(dms[0][4]) ? v : [v[1], v[0]]; }
  m = t.match(/^(-?\d+(?:\.\d+)?)\s*°?\s*([NS])?[\s,;]+(-?\d+(?:\.\d+)?)\s*°?\s*([EWO])?$/i);
  if (m) { let a = +m[1], b = +m[3]; if (m[2] && /s/i.test(m[2])) a = -Math.abs(a); if (m[4] && /[wo]/i.test(m[4])) b = -Math.abs(b); return [a, b]; }
  return null;
}
function irA(lat, lon, nombre){
  $('pp-buscar-res').hidden = true;
  if (!(Math.abs(lat) <= 90 && Math.abs(lon) <= 180)) { msg('Coordenadas fuera de rango.'); return; }
  MAP.setView([lat, lon], Math.max(MAP.getZoom(), 10));
  $('pp-mapa').scrollIntoView({behavior: 'smooth', block: 'center'});
  setTimeout(() => libre({lat, lng: lon}, nombre), 350);
}
function buscar(q){
  const c = coords(q); if (c) { irA(c[0], c[1], ''); return; }
  if (q.trim().length < 3) return;
  const ul = $('pp-buscar-res'); ul.hidden = false; ul.innerHTML = '<li><small>Buscando…</small></li>';
  fetch('https://nominatim.openstreetmap.org/search?format=jsonv2&limit=8&accept-language=es&viewbox=-26,38,60,-36&q=' + encodeURIComponent(q))
    .then(r => r.json()).then(js => {
      ul.innerHTML = js.length ? js.map(x => `<li><button type="button" data-irla="${x.lat}|${x.lon}|${esc(x.name || x.display_name.split(',')[0])}">${esc(x.name || x.display_name.split(',')[0])}<small>${esc(x.display_name)}</small></button></li>`).join('') : '<li><small>Sin resultados. Prueba con otro nombre o pega las coordenadas.</small></li>';
    }).catch(() => { ul.innerHTML = '<li><small>Sin conexión con el buscador. Las coordenadas sí funcionan sin conexión.</small></li>'; });
}

// ------------------------------------------------------------------ cruces de frontera fuera de puesto
const tNom = w => w.tipo === 'punto' ? w.p.nombre.split(' · ')[0] : (w.nombre || '');
// Recorre la carretera cada ~5 km. Devuelve el primer tramo de más de 25 km en un país que no toca
// (los roces cortos son carreteras pegadas a la frontera y el dibujo aproximado de los países).
// Se admite atravesar un tercer país si se entra y se sale por puestos oficiales (p. ej. Gambia).
function cruceIlegal(pts, perm, fws){
  const mues = [], bordes = fws.map(w => w.pos), excl = new Set(fws.flatMap(w => [w.f.pais, w.f.otro]));
  for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], n = Math.max(1, Math.ceil(hav(a, b) / 5));
    for (let k = 1; k <= n; k++) { const q = [a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n];
      mues.push({q, s: bordes.some(x => hav(x, q) < 20) ? null : paisDe(q[0], q[1]), km: hav(a, b) / n}); } }
  let run = null, prev = [...perm][0];
  const cierra = fin => {
    if (!run || run.km <= 25) return null;
    const cerca = (x, y, q) => (FRPAR[x < y ? x + '|' + y : y + '|' + x] || []).some(f => hav([f.lat, f.lon], q) < 30);
    const tercero = !perm.has(run.s) && !excl.has(run.s), ok = tercero && fin && cerca(run.de, run.s, run.pos) && cerca(run.s, fin.s, fin.q);
    return ok ? null : {pais: run.s, de: run.de, pos: run.pos, pos2: run.last};
  };
  for (const m of mues) {
    if (!m.s) continue;
    if (perm.has(m.s)) { const r = cierra(m); if (r) return r; run = null; prev = m.s; continue; }
    if (run && run.s === m.s) { run.km += m.km; run.last = m.q; }
    else { const r = cierra(m); if (r) return r; run = {s: m.s, de: prev, km: m.km, pos: m.q, last: m.q}; }
  }
  return cierra(null);
}

// ------------------------------------------------------------------ la ruta
let R = null;
// Si algo falla al recalcular, avisar en pantalla en vez de dejar la página a medias en silencio
function calcular(){ try { calcular0(); } catch(e) { if (window.console) console.error(e); msg('Ha fallado el cálculo del viaje (' + esc(e && e.message || e) + '). Recarga la página; si se repite, avisa.'); } }
function calcular0(){
  const ida = S.ida.map(punto).filter(Boolean), vuelta = S.vuelta.map(punto).filter(Boolean);
  const todos = ida.concat(vuelta);
  const FI = ferrisDe('ida', todos[0] ? [todos[0].lat, todos[0].lon] : null), FV = ferrisDe('vuelta', todos.length ? [todos[todos.length - 1].lat, todos[todos.length - 1].lon] : null);
  const wp = [{tipo: 'puerto', pos: FI.f.pos, pais: FI.f.pais, mitad: 'ida', nombre: FI.f.puerto}];
  ida.forEach(p => wp.push({tipo: 'punto', p, pos: [p.lat, p.lon], pais: p.pais, mitad: 'ida'}));
  vuelta.forEach(p => wp.push({tipo: 'punto', p, pos: [p.lat, p.lon], pais: p.pais, mitad: 'vuelta'}));
  // Solo cuenta lo planificado: sin puntos de vuelta, el viaje acaba en el último punto de la ida,
  // salvo que se pida la vuelta automática (la más rápida o la de menos km) hasta el ferry de salida.
  const autoVuelta = !vuelta.length && !!S.vuelta_auto && todos.length > 0, conVuelta = !!vuelta.length || autoVuelta;
  const modoVuelta = S.vuelta_auto === 'corta' ? 'corta' : 'rapida';
  if (conVuelta || !todos.length) wp.push({tipo: 'puerto', pos: FV.f.pos, pais: FV.f.pais, mitad: 'vuelta', nombre: FV.f.puerto});
  // Fronteras entre puntos de países distintos
  const seq = [wp[0]], avisos = [];
  for (let i = 1; i < wp.length; i++) {
    const a = seq[seq.length - 1]; let b = wp[i];
    // Puesto fronterizo elegido a mano: se llega por el lado del país de donde se viene y se cruza al salir
    if (b.tipo === 'punto' && b.p.fr && FRID[b.p.fr]) { const f = FRID[b.p.fr];
      let lado = [f.pais, f.otro].includes(a.pais) ? a.pais : null;
      if (!lado) { const c1 = caminoPaises(a.pais, f.pais), c2 = caminoPaises(a.pais, f.otro); lado = !c2 || (c1 && c1.length <= c2.length) ? f.pais : f.otro; }
      b = {...b, f, pais: lado, cruza: lado === f.pais ? f.otro : f.pais};
      if (vDe(f) === 'cerrada') avisos.push({rojo: true, ir: {fr: f.id, pos: b.pos}, t: `Has elegido <strong>${esc(f.nombre)}</strong>, que está <strong>cerrado</strong>.`}); }
    if (a.pais && b.pais && a.pais !== b.pais) {
      const cam = caminoPaises(a.pais, b.pais);
      if (!cam) { avisos.push({rojo: true, ir: {pais: b.pais}, t: `No hay camino por carretera permitido entre ${esc(nom(a.pais))} y ${esc(nom(b.pais))} (fronteras cerradas, sin puesto oficial utilizable o países en conflicto sin marcar).`}); b = {...b, perm: [a.pais, b.pais]}; }
      else {
        let desde = a.pos, cur = [a.pais], k0 = 0;
        if (a.cruza && cam[1] === a.cruza) { k0 = 1; cur = [a.cruza]; }   // se sale del puesto elegido ya en el otro país
        for (let k = k0; k < cam.length - 1; k++) {
          if (SINCTRL.has(cam[k] + '|' + cam[k + 1])) { cur.push(cam[k + 1]); continue; }
          const f = puesto(cam[k], cam[k + 1], desde, b.pos);
          if (f) { seq.push({tipo: 'frontera', f, pos: [f.lat, f.lon], pais: cam[k + 1], mitad: b.mitad, nombre: f.nombre, perm: cur}); desde = [f.lat, f.lon]; cur = [cam[k + 1]]; }
          else {   // arista por mar (ferry): el tramo puede tocar los dos países
            cur.push(cam[k + 1]);
            const e = (GRAFO[cam[k]] || []).find(([v]) => v === cam[k + 1]);
            if (!e || e[1] !== 'ferry') avisos.push({rojo: true, ir: {pais: cam[k + 1]}, t: `No hay ningún puesto fronterizo oficial utilizable entre ${esc(nom(cam[k]))} y ${esc(nom(cam[k + 1]))}.`});
          }
        }
        b = {...b, perm: cur};
      }
    } else b = {...b, perm: [a.pais || b.pais]};
    seq.push(b);
  }
  // Tramos por carretera
  const ultPunto = seq.reduce((u, w, i) => w.tipo === 'punto' ? i : u, -1);
  const tramos = [];
  for (let i = 1; i < seq.length; i++) {
    const A = seq[i - 1], B = seq[i], alPuerto = conVuelta && ultPunto >= 0 && i > ultPunto;
    let e = (A.tipo === 'punto' && B.tipo === 'punto' && A.p.r4 && A.p.r4 === B.p.r4 && ruta4(A.p.r4)) ? tramo4(ruta4(A.p.r4), A.pos, B.pos)
      : (B.tipo === 'punto' && S.recto[B.p.id]) ? (() => { const km = hav(A.pos, B.pos) * 1.3;   // tramo a mano: pista en línea recta
          return {pts: [A.pos, B.pos], km, real: true, pista: {nombre: 'pista hasta ' + B.p.nombre.split(' · ')[0], km, pts: [A.pos, B.pos], nota: 'tramo a mano, en línea recta; km estimados (distancia × 1,3)', rojo: false, mano: true}}; })()
      : tramo(A.pos, B.pos);
    // Vuelta «la de menos km»: entre la carretera más rápida y sus alternativas, la más corta
    if (alPuerto && modoVuelta === 'corta' && e.real && !e.pista && e.alts && e.alts.length) {
      const c = e.alts.filter(x => x.km < e.km).sort((x, y) => x.km - y.km)[0]; if (c) e = {...e, pts: c.pts, km: c.km, corta: true}; }
    // Ningún tramo puede cambiar de país fuera de un puesto oficial. Si la carretera calculada lo hace,
    // se prueba con las alternativas del servidor de rutas; si ninguna sirve, se marca en rojo.
    if (e.real && !e.rodeo && !e.pista && POLIS.length) {
      const perm = new Set(B.perm || [A.pais, B.pais]), bordes = [A, B].filter(w => w.tipo === 'frontera' || w.f);
      let mal = cruceIlegal(e.pts, perm, bordes);
      if (mal) {
        const d = hav(A.pos, B.pos), ok = (e.alts || []).find(x => x.km <= 2.5 * d + 100 && !cruceIlegal(x.pts, perm, bordes));
        if (ok) { e = {...e, pts: ok.pts, km: ok.km, alt: true}; mal = null; }
        else if (!e.conAlt) repedir(e.key, A.pos, B.pos);
      }
      if (mal) e = {...e, ilegal: mal};
    }
    tramos.push({a: A, b: B, ...e, mitad: B.mitad, alPuerto, auto: alPuerto && autoVuelta});
  }
  tramos.filter(t => t.ilegal).forEach(t => avisos.push({rojo: true, ir: {pts: [t.ilegal.pos, t.ilegal.pos2 || t.ilegal.pos]},
    t: `La carretera calculada entre <strong>${esc(tNom(t.a))}</strong> y <strong>${esc(tNom(t.b))}</strong> ${t.ilegal.pais ? `entra en <strong>${esc(nom(t.ilegal.pais))}</strong>` : 'cambia de país'} sin pasar por un puesto fronterizo oficial. No es un paso válido: está en rojo y discontinua. Añade un «pasar por aquí» (clic derecho) dentro de ${esc(nom(t.ilegal.de))} para llevarla por otra carretera.`}));
  // Puestos con condiciones o sin confirmar por los que pasa la ruta
  seq.filter((w, i) => w.tipo === 'frontera' && vDe(w.f) !== 'abierta' && seq.findIndex(x => x.f === w.f) === i).forEach(w => { const v = vDe(w.f);
    avisos.push({rojo: v === 'sin_confirmar' || v === 'sin_dato', ir: {fr: w.f.id, pos: w.pos}, t: `Frontera <strong>${esc(w.f.nombre.replace(/^Frontera · /, ''))}</strong> (${esc(nom(w.f.pais))} – ${esc(nom(w.f.otro))}): ${esc(V_TXT[v])}. ${esc(w.f.verif ? w.f.verif.r.split('. ')[0].slice(0, 170) : '')}${w.f.verif && w.f.verif.r.length > 170 ? '…' : ''}`}); });
  // Km por país y países atravesados, en orden
  const kmPais = {}, runs = [], kmZona = {};
  const kmdia = Math.max(50, +S.kmdia || 250), kmdiaT = Math.max(50, +S.kmdia_t || 450), margen = Math.max(0, +S.margen || 0) / 100;
  const medio = h => Math.max(0.5, Math.ceil(h / 24 * 2) / 2);
  // Carretera por Europa hasta el puerto: ritmo de paso, como en el Planificador clásico
  const dFerry = f => medio(f.h) + f.km_eu / kmdiaT;
  // Cada tramo toma el ritmo del punto al que llega: «visita» (por defecto) o «de paso»
  tramos.forEach((t, i) => { let j = i + 1; while (j < seq.length && seq[j].tipo !== 'punto') j++;
    t.dest = j < seq.length ? seq[j].p.id : '@puerto';
    // El tramo final al ferry va «de paso» si la vuelta es automática, salvo que se cambie a mano
    // El último tramo al ferry no tiene paradas: por defecto es de paso (se puede cambiar a visita)
    t.paso = t.dest === '@puerto' ? (S.paso['@puerto'] != null ? !!S.paso['@puerto'] : true) : !!S.paso[t.dest];
    t.kmd = t.kmdNat = t.paso ? kmdiaT : kmdia; });
  // Tiempo al volante escrito a mano para un tramo (p. ej. un día de tirón): reparte esos días
  // entre las piezas del tramo según sus km, en lugar de km ÷ km/día.
  const porDest = {}; tramos.forEach(t => { (porDest[t.dest] = porDest[t.dest] || []).push(t); });
  Object.entries(porDest).forEach(([k, ts]) => { const v = parseFloat(String(S.tdias[k] == null ? '' : S.tdias[k]).replace(',', '.'));
    if (!(v > 0)) return; const km = ts.reduce((s, x) => s + x.km, 0); if (km < 0.5) return;
    ts.forEach(x => { x.kmd = km / v; x.manual = true; }); });
  const conduce = {};
  let kmTot = 0, reloj = dFerry(FI.f);   // días desde la salida (sin margen), para las fechas por país
  tramos.forEach(t => {
    t.kmAcum = kmTot; kmTot += t.km;
    // Los tramos se trocean cada ~25 km para repartir los km por países
    const pts = [t.pts[0]];
    for (let i = 1; i < t.pts.length; i++) { const a = t.pts[i - 1], b = t.pts[i], n = Math.max(1, Math.ceil(hav(a, b) / 25));
      for (let k = 1; k <= n; k++) pts.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]); }
    const len = pts.reduce((s, q, i) => s + (i ? hav(pts[i - 1], q) : 0), 0) || 1;
    for (let i = 1; i < pts.length; i++) {
      const seg = hav(pts[i - 1], pts[i]), m = [(pts[i - 1][0] + pts[i][0]) / 2, (pts[i - 1][1] + pts[i][1]) / 2];
      // En el mar (ferris, costa) cuenta para el país en el que ya se estaba
      const s = paisDe(m[0], m[1]) || (runs.length ? runs[runs.length - 1].s : t.a.pais);
      const zz = ZONAS.length ? zonaDe(m[0], m[1]) : null;
      if (zz) { const kz = kmZona[zz.id] || (kmZona[zz.id] = {km: 0, pos: m}); kz.km += seg / len * t.km; }
      if (!s) continue;
      const k = seg / len * t.km;
      kmPais[s] = (kmPais[s] || 0) + k;
      reloj += k / t.kmd; conduce[s] = (conduce[s] || 0) + k / t.kmd;
      const recta = !t.real || !!t.rodeo;
      if (runs.length && runs[runs.length - 1].s === s) { const u = runs[runs.length - 1]; u.km += k; u.t1 = reloj; u.pos1 = m; }
      else runs.push({s, km: k, recta, t0: reloj - k / t.kmd, t1: reloj, puntos: [], pos0: m, pos1: m});   // recta: se entró por un tramo provisional
    }
    // La estancia en un punto cuenta en el país donde está
    if (t.b.tipo === 'punto') { reloj += diasDe(t.b.p); const u = runs[runs.length - 1]; if (u) { u.t1 = reloj; u.puntos.push(t.b.p); } }
  });
  // Roces con la frontera: una carretera pegada a la raya (el río Senegal, la de Choum, la N12 junto a Argelia)
  // o un dibujo de país que no coincide al metro con la realidad hacen «salir» y «volver» sin pasar ninguna aduana.
  // Una salida sin paradas a otro país y vuelta al mismo no es una estancia salvo que entre y salga junto a un
  // puesto fronterizo oficial de ese par de países (la Transgambiana sí lo es). Lo que se quita se suma al país del que no se sale.
  const junto = (x, y, q) => q && (FRPAR[x < y ? x + '|' + y : y + '|' + x] || []).some(f => hav([f.lat, f.lon], q) < 20)
    || seq.some(w => w.tipo === 'frontera' && w.pos && hav(w.pos, q) < 20);
  const roce = (a, r) => !r.puntos.length && (r.km < 3 || (r.km < 80 && !(junto(a.s, r.s, r.pos0) && junto(r.s, a.s, r.pos1))));
  for (let cambio = true; cambio;) { cambio = false;
    for (let i = 1; i < runs.length - 1; i++) if (runs[i - 1].s === runs[i + 1].s && roce(runs[i - 1], runs[i])) {
      const a = runs[i - 1], c = runs[i + 1];
      kmPais[runs[i].s] -= runs[i].km; kmPais[a.s] += runs[i].km;
      const dt = runs[i].t1 - runs[i].t0; conduce[runs[i].s] = (conduce[runs[i].s] || 0) - dt; conduce[a.s] = (conduce[a.s] || 0) + dt;
      a.km += runs[i].km + c.km; a.t1 = c.t1; a.pos1 = c.pos1; a.puntos = a.puntos.concat(runs[i].puntos, c.puntos); runs.splice(i, 2); cambio = true; break; } }
  // Un roce al empezar o acabar un tramo (el primer o el último trozo en otro país, sin paradas) tampoco
  const ult = runs[runs.length - 1], pen = runs[runs.length - 2];
  if (pen && !ult.puntos.length && ult.km < 3) { kmPais[ult.s] -= ult.km; kmPais[pen.s] += ult.km; pen.km += ult.km; pen.t1 = ult.t1; runs.pop(); }
  Object.keys(kmPais).forEach(s => { if (kmPais[s] < 0.5) delete kmPais[s]; });
  Object.keys(conduce).forEach(s => { if (conduce[s] < 0.005) delete conduce[s]; });
  const orden = runs.map(x => x.s);
  const entradas = {}; orden.forEach(s => { entradas[s] = (entradas[s] || 0) + 1; });
  const act = new Set(S.paises.concat(conVuelta ? [FI.f.pais, FV.f.pais] : [FI.f.pais]));
  const ILEG = new Set(tramos.filter(t => t.ilegal).map(t => t.ilegal.pais));   // ya avisados como cruce no válido
  [...new Set(orden)].forEach(s => {
    if (PA[s] && PA[s].cf) avisos.push({rojo: true, ir: {pais: s}, t: `La ruta atraviesa <strong>${esc(nom(s))}</strong>: país en conflicto (el MAEC desaconseja el viaje).`});
    else if (!act.has(s) && !ILEG.has(s) && (kmPais[s] || 0) > 3) avisos.push({rojo: false, ir: {pais: s}, t: `La ruta cruza <strong>${esc(nom(s))}</strong> (${num(kmPais[s])} km), que no has marcado: cuenta su visado y su frontera.`});
  });
  for (let i = 1; i < orden.length; i++) {
    const a = orden[i - 1], b = orden[i], e = (GRAFO[a] || []).find(([v]) => v === b);
    // Una línea recta provisional puede rozar un país vecino: no se da por cruzada una frontera cerrada.
    if (e && e[1] === 'cerrada' && !runs[i].recta && !ILEG.has(a) && !ILEG.has(b)) avisos.push({rojo: true, ir: {pais: b}, t: `La carretera pasa de ${esc(nom(a))} a ${esc(nom(b))} por una frontera <strong>cerrada</strong>.`});
  }
  // Zonas desaconsejadas: puntos dentro y km de carretera dentro
  todos.forEach(p => { const z = zonaDe(p.lat, p.lon); if (z) avisos.push({rojo: z.nivel === 'rojo', ir: {punto: p.id}, t: z.nivel === 'guia'
    ? `<strong>${esc(p.nombre)}</strong> (${esc(nom(p.pais))}) está en una zona con <strong>guía o autorización obligatoria</strong>: ${esc(z.nombre)}.`
    : `<strong>${esc(p.nombre)}</strong> (${esc(nom(p.pais))}) está en una ${z.nivel === 'rojo' ? 'zona roja' : 'zona naranja'}: ${esc(z.nombre)} (${esc(z.organismo || 'FCDO')}).`}); });
  Object.entries(kmZona).forEach(([id, kz]) => { const k = kz.km; if (k < 3) return; const z = ZONAS.find(x => x.id === id);
    avisos.push({rojo: z.nivel === 'rojo', ir: {zona: id, pos: kz.pos}, t: z.nivel === 'guia'
      ? `La carretera pasa ~${num(k)} km por una zona con <strong>guía o autorización obligatoria</strong>: ${esc(z.nombre)} (${esc(nom(z.pais))}).`
      : `La carretera pasa ~${num(k)} km por una ${z.nivel === 'rojo' ? '<strong>zona roja</strong>' : 'zona naranja'}: ${esc(z.nombre)} (${esc(nom(z.pais))}, ${esc(z.organismo || 'FCDO')}).`}); });
  // Países que se quieren evitar y por los que aun así pasa la carretera
  [...new Set(orden)].filter(s => S.evitar.includes(s)).forEach(s => avisos.push({rojo: true, ir: {pais: s}, t: `La carretera cruza <strong>${esc(nom(s))}</strong>, que quieres evitar: no hay otro camino con estos puntos, o la carretera lo roza. Añade un «pasar por aquí» (clic derecho) para desviarla.`}));
  const sinPerro = todos.filter(p => p.perro === 'no').length;
  const pNo = todos.filter(p => p.perro === 'no');
  if (sinPerro) avisos.push({rojo: false, ir: {punto: pNo[0].id}, t: `${sinPerro} punto${sinPerro > 1 ? 's' : ''} donde el perro no puede entrar: ${pNo.slice(0, 3).map(p => `<strong>${esc(p.nombre.split(' · ')[0])}</strong> (${esc(nom(p.pais))})`).join(', ')}${sinPerro > 3 ? ' y ' + (sinPerro - 3) + ' más' : ''}.`});
  const pistas = [...new Set(tramos.filter(t => t.pista).map(t => t.pista))];
  pistas.forEach(pi => avisos.push({rojo: pi.rojo !== false, ir: {pts: pi.pts}, t: `Tramo por <strong>${esc(pi.nombre)}</strong> (~${num(pi.km)} km aproximados): ${esc(pi.nota)}.`}));
  const rodeos = tramos.filter(t => t.rodeo).length;
  if (rodeos) avisos.push({rojo: true, ir: {pts: tramos.filter(t => t.rodeo).flatMap(t => [t.pts[0], t.pts[t.pts.length - 1]])}, t: `${rodeos} tramo${rodeos > 1 ? 's' : ''} sin carretera razonable en el mapa de rutas (daba un rodeo de más del doble, a menudo por una frontera cerrada o una pista sin cartografiar): en línea recta con km estimados. Revisa el paso.`});
  const aprox = tramos.filter(t => !t.real).length;
  if (aprox) avisos.push({rojo: false, t: FALLO.size ? `Sin respuesta del servidor de rutas: ${aprox} tramo${aprox > 1 ? 's' : ''} en línea recta (discontinua) con km aproximados.` : `Calculando la carretera de ${aprox} tramo${aprox > 1 ? 's' : ''}…`});
  // Días y fechas
  let t = dFerry(FI.f);
  const fechaPunto = {}, llega = {};   // llega[id]: km y días al volante desde el punto (o puerto) anterior
  let lk = 0, ld = 0, ln = 0, lap = false, lman = false, lpaso = false;
  tramos.forEach(tr => { t += tr.km / tr.kmd; lk += tr.km; ld += tr.km / tr.kmd; ln += tr.km / tr.kmdNat; lap = lap || !tr.real || !!tr.rodeo; lman = lman || !!tr.manual; lpaso = tr.paso;
    if (tr.b.tipo === 'punto') { fechaPunto[tr.b.p.id] = t; t += diasDe(tr.b.p); llega[tr.b.p.id] = {km: lk, d: ld, auto: ln, aprox: lap, manual: lman}; lk = 0; ld = 0; ln = 0; lap = false; lman = false; } });
  const diasPais = {};
  Object.entries(conduce).forEach(([s, d]) => { diasPais[s] = (diasPais[s] || 0) + d; });
  todos.forEach(p => { if (p.pais) diasPais[p.pais] = (diasPais[p.pais] || 0) + diasDe(p); });
  const base = t + (conVuelta ? dFerry(FV.f) : 0), dias = Math.ceil(base * (1 + margen));
  const kmEU = FI.f.km_eu + (conVuelta ? FV.f.km_eu : 0);
  R = {ida, vuelta, todos, FI, FV, seq, tramos, kmTot, kmEU, kmPais, runs, orden, entradas, avisos, dias, fechaPunto, llega, llegaPuerto: {km: lk, d: ld, auto: ln, aprox: lap, manual: lman, paso: lpaso}, diasPais, factor: 1 + margen, conVuelta, autoVuelta, modoVuelta};
  R.colores = {}; [...new Set(runs.map(r => r.s))].forEach((s, i) => { R.colores[s] = PALETA[i % PALETA.length]; });
  R.bud = presupuesto(R);
  publicar(R);
  pintar();
}


// ------------------------------------------------------------------ presupuesto
// Mismo modelo y mismos precios que el Planificador clásico. Los ajustes que se
// hacen allí (vehículos, consumos, gasóleo, visados, ferris, parámetros) se
// guardan en 'a27-presupuesto-v1' y se aplican también aquí.
const BUD = CFG.bud, AJ_KEY = 'a27-presupuesto-v1';
const eur = v => { const r = Math.round(v); return (r < 0 ? '−' : '') + grp(Math.abs(r)) + ' €'; };
const CATS = [['comb', 'Combustible', '#1E7A8A'], ['vis', 'Visados', '#2B6CB0'], ['impv', 'Importación temporal del vehículo (CPD y tasas de frontera)', '#9C4221'], ['veh', 'Vehículo: seguros y mantenimiento', '#C47F17'],
  ['ferry', 'Ferris', '#673AB7'], ['vida', 'Comida, noches y actividades', '#2E7D32'], ['perro', 'Perro', '#8B5A2B'], ['otros', 'Comunicaciones', '#5F6B72'], ['imp', 'Imprevistos', '#B43A3A']];
function ajustes(){ try { return JSON.parse(localStorage.getItem(AJ_KEY) || '{}') || {}; } catch(e) { return {}; } }
function presupuesto(R){
  const A = ajustes(), V = (k, d) => { const x = parseFloat(k in A ? A[k] : d); return isFinite(x) ? x : 0; };
  const factor = V('factor', BUD.factor), desv = V('desvios', BUD.desvios) / 100;
  // Con o sin carnet de passages (CPD): cambia lo que se paga en cada frontera, el carnet y el aval
  const conCPD = !(V('cpd.sin', 0) > 0);
  const veh = BUD.vehiculos.map(v => ({...v, l100: V(v.id + '.l100', v.l100), personas: V(v.id + '.personas', v.personas), perros: V(v.id + '.perros', v.perros),
    cpdCoste: V(v.id + '.cpd_libro', v.cpd_libro) + V(v.id + '.cpd_banco', v.cpd_banco), avalCPD: V(v.id + '.cpd_aval', v.cpd_aval),
    mas8: V(v.id + '.mas8', v.mas8 ? 1 : 0) > 0}));
  veh.forEach(v => { v.cpd = conCPD ? v.cpdCoste : 0; v.aval = conCPD ? v.avalCPD : 0; });
  const P = {}; BUD.params.forEach(p => { P[p.id] = V('p.' + p.id, p.val); });
  const nPers = veh.reduce((t, v) => t + v.personas, 0), dias = R.dias, meses = dias / 30.4;
  const pb = s => BUD.paises[s] || {};
  // Km y combustible: Europa (ida), África por país, Europa (vuelta)
  const filas = [], vistos = new Set();
  const EUN = {es: 'España', fr: 'Francia', it: 'Italia'};
  const eu = (dir, f) => f.km_eu > 0 ? {eu: dir, n: dir === 'ida' ? `Europa: ${CFG.origen} → ${f.origen}` : `Europa: ${f.origen} → ${CFG.origen}`, kmBase: f.km_eu, km: f.km_eu * factor,
    gk: 'g.eu.' + f.gas, gd: BUD.gas_eu[f.gas], precio: V('g.eu.' + f.gas, BUD.gas_eu[f.gas]), nota: 'Gasóleo de ' + (EUN[f.gas] || f.gas) + ', GlobalPetrolPrices ' + BUD.gpp_fecha} : null;
  const e1 = eu('ida', R.FI.f); if (e1) filas.push(e1);
  R.runs.forEach(r => { if (vistos.has(r.s)) return; vistos.add(r.s);
    const d = pb(r.s).gas;
    const b = pb(r.s);
    filas.push({s: r.s, n: nom(r.s), kmBase: R.kmPais[r.s] || 0, km: (R.kmPais[r.s] || 0) * factor * (1 + desv), gk: 'g.' + r.s, gd: d != null ? d : BUD.gas_sin_dato,
      precio: V('g.' + r.s, d != null ? d : BUD.gas_sin_dato), generico: d == null, gasFuente: b.gas_fuente || '', gasFecha: b.gas_fecha || '', gasNota: b.gas_nota || '',
      entradas: R.entradas[r.s] || 1}); });
  const e2 = R.conVuelta ? eu('vuelta', R.FV.f) : null; if (e2) filas.push(e2);
  const litros = filas.reduce((t, f) => t + f.km, 0);   // km totales (cada vehículo los hace todos)
  // Estancias con fechas: visados y permisos del vehículo según cuánto duran y si valen para volver a entrar
  // (Marruecos con el Sáhara y Angola con Cabinda cuentan juntos: mismo sello y misma aduana)
  const EST = A27Est.estancias(R.runs), yearOf = d => addDays(S.salida, d).getUTCFullYear();
  const precioVis = s => { const b = pb(s), o = b.vz && b.vz.op ? b.vz.op.find(x => x.eur != null) : null; return V('vis.' + s, b.vis != null ? b.vis : (o ? o.eur : 0)); };
  const planV = (s, est) => A27Est.planVisado(s, pb(s).vz, est, EST, precioVis(s), yearOf);
  const planes = {}; Object.keys(EST.por).forEach(s => { planes[s] = planV(s, EST.por[s]); });
  const regUsados = A27Est.regionales(BUD.vreg, EST, planes, planV);
  const dueño = {}; filas.filter(f => f.s).forEach(f => { const a = A27Est.al(f.s); if (!dueño[a] || f.s === a) dueño[a] = f.s; });
  let visPP = 0, tasas = 0;
  filas.filter(f => f.s).forEach(f => {
    const b = pb(f.s), a = A27Est.al(f.s);
    f.cuenta = dueño[a] === f.s ? null : nom(dueño[a]);   // Sáhara Occidental → «con Marruecos»
    f.est = f.cuenta ? [] : (EST.por[a] || []);
    f.estN = f.est.length;
    // Sin importe en la tabla general pero con modalidades propias (p. ej. Guinea-Bisáu): se usa la primera
    const op1 = b.vz && b.vz.op ? b.vz.op.find(o => o.eur != null) : null;
    f.visD = b.vis != null ? b.vis : (op1 ? op1.eur : 0); f.vis = V('vis.' + f.s, f.visD); f.visSin = b.vis == null && !op1;
    f.visTxt = b.vis == null && op1 ? (b.vz.nota || op1.n) : (b.vis_txt || ''); f.visUrl = b.vis_url || ''; f.visAviso = b.vis_aviso || '';
    f.plan = f.cuenta ? null : planes[a];
    f.sinVisado = (b.vis === 0 && /sin visado/i.test(b.vis_txt || '')) || !!(f.plan && f.plan.libre) || !!f.cuenta;
    f.visDocs = f.plan ? f.plan.docs.length + (f.plan.reg || []).length : 0;
    // Con un precio o un número escrito a mano se calcula precio × número, como antes
    f.visManual = ('vis.' + f.s) in A || (('vis.n.' + f.s) in A && A['vis.n.' + f.s] !== '');
    f.visN = ('vis.n.' + f.s) in A && A['vis.n.' + f.s] !== '' ? V('vis.n.' + f.s, f.visDocs) : f.visDocs;
    f.visEur = f.sinVisado ? 0 : f.visManual ? f.vis * f.visN : (f.plan ? f.plan.eur : 0);
    // Importación temporal: lo fijo + lo que cambia con o sin carnet (todo editable), con las reglas de cada permiso
    const im = b.im || {fija: 0, con: 0, sin: null, ok: 'si', fiab: '', fuentes: []};
    f.im = im;
    f.imFija = V('imp.fija.' + f.s, im.fija || 0); f.imCon = V('imp.con.' + f.s, im.con || 0);
    f.imSinDato = im.sin != null || ('imp.sin.' + f.s) in A; f.imSin = V('imp.sin.' + f.s, im.sin || 0);
    f.imSinV = im.sinv != null ? V('imp.sinv.' + f.s, im.sinv) : null;
    f.porEntrada = (v, con) => f.imFija + (con ? f.imCon : (v.mas8 && f.imSinV != null ? f.imSinV : f.imSin));
    f.partes = (v, con) => [{k: 'fija', eur: f.imFija}, con ? {k: 'con', eur: f.imCon} : (v.mas8 && f.imSinV != null ? {k: 'sinv', eur: f.imSinV} : {k: 'sin', eur: f.imSin})];
    f.impDe = (v, con) => A27Est.importeVeh(im.reglas, f.partes(v, con), f.est, yearOf);
    visPP += f.visEur;
  });
  const paisesF = filas.filter(f => f.s);
  // Tasas de frontera de un vehículo con o sin carnet, y total del viaje en cada caso (para comparar)
  const tasasDe = (v, con) => paisesF.reduce((t, f) => t + f.impDe(v, con).eur, 0);
  tasas = veh.reduce((t, v) => t + tasasDe(v, conCPD), 0);
  const impTotal = con => veh.reduce((t, v) => t + (con ? v.cpdCoste : 0) + tasasDe(v, con), 0);
  const comparaCPD = {con: impTotal(true), sin: impTotal(false), aval: veh.reduce((t, v) => t + v.avalCPD, 0),
    noViable: paisesF.filter(f => f.im.ok === 'no'), dudoso: paisesF.filter(f => f.im.ok === 'dudoso'), sinDato: paisesF.filter(f => !f.imSinDato)};
  const ferryDef = (f, dir, v) => Math.round(((dir === 'ida' ? f.coche_ida : f.coche_vuelta) + Math.max(0, v.personas - 1) * f.pax) * 100) / 100;
  const precioFerry = (f, dir, v) => V('fer.' + f.id + '.' + dir + '.' + v.id, ferryDef(f, dir, v));
  const Rr = {};
  veh.forEach(v => {
    const r = Rr[v.id] = {litros: 0, comb: 0};
    filas.forEach(f => { const l = f.km * v.l100 / 100; r.litros += l; r.comb += l * f.precio; });
    r.vis = visPP * v.personas;
    r.impv = v.cpd + tasasDe(v, conCPD);
    r.veh = P.seguros + P.mantenimiento;
    r.ferry = precioFerry(R.FI.f, 'ida', v) + (R.conVuelta ? precioFerry(R.FV.f, 'vuelta', v) : 0);
    r.vida = P.comida * v.personas * dias + P.noche * dias + P.parques * v.personas;
    r.perro = v.perros ? (P.perro_comida * dias * v.perros + P.perro_tramites * v.perros + (R.conVuelta ? 2 : 1) * BUD.perro_ferry * v.perros) : 0;
    r.otros = P.comunicaciones * meses;
    const base = r.comb + r.vis + r.impv + r.veh + r.ferry + r.vida + r.perro + r.otros;
    r.imp = base * P.imprevistos / 100; r.total = base + r.imp;
  });
  const total = veh.reduce((t, v) => t + Rr[v.id].total, 0), aval = veh.reduce((t, v) => t + v.aval, 0);
  const cat = {}; CATS.forEach(([k]) => { cat[k] = veh.reduce((t, v) => t + Rr[v.id][k], 0); });
  const ferris = [['ida', R.FI.f]].concat(R.conVuelta ? [['vuelta', R.FV.f]] : []).map(([dir, f]) => ({dir, f, eur: veh.reduce((t, v) => t + precioFerry(f, dir, v), 0),
    precios: veh.map(v => ({k: 'fer.' + f.id + '.' + dir + '.' + v.id, d: ferryDef(f, dir, v), eur: precioFerry(f, dir, v)}))}));
  const nVeh = veh.length, perros = veh.reduce((t, v) => t + v.perros, 0);
  const base = veh.reduce((t, v) => t + Rr[v.id].total - Rr[v.id].imp, 0);
  // Gastos del día a día y fijos: cada parámetro con lo que suma en este viaje
  const gastos = BUD.params.map(p => {
    const x = P[p.id], m = {persona_dia: nPers * dias, perro_dia: perros * dias, vehiculo_dia: nVeh * dias, persona: nPers, perro: perros,
      vehiculo: nVeh, vehiculo_mes: nVeh * meses}[p.ambito];
    return {...p, v: x, total: p.ambito === 'pct' ? base * x / 100 : x * (m || 0),
      como: {persona_dia: `× ${num(nPers)} personas × ${num(dias)} días`, perro_dia: `× ${num(perros)} perro${perros === 1 ? '' : 's'} × ${num(dias)} días`,
        vehiculo_dia: `× ${num(nVeh)} vehículos × ${num(dias)} noches`, persona: `× ${num(nPers)} personas`, perro: `× ${num(perros)} perro${perros === 1 ? '' : 's'}`,
        vehiculo: `× ${num(nVeh)} vehículos`, vehiculo_mes: `× ${num(nVeh)} vehículos × ${num(meses, 1)} meses`, pct: `de ${eur(base)}`}[p.ambito] || ''};
  });
  // Avisos de estancia: visados (siempre) y permisos del vehículo (los del modo elegido, con o sin CPD)
  paisesF.forEach(f => {
    const av = (f.plan ? f.plan.avisos : []).map(t => 'visado: ' + t);
    const vist = new Set();
    veh.forEach(v => f.impDe(v, conCPD).avisos.forEach(t => { if (!vist.has(t)) { vist.add(t); av.push('vehículo: ' + t); } }));
    if (av.length) R.avisos.push({rojo: false, ir: {pais: f.s}, t: `<strong>${esc(f.n)}</strong> · ${av.map(esc).join(' · ')}.`});
  });
  return {veh, Rr, total, aval, cat, filas, ferris, visPP, tasas, conCPD, comparaCPD, tasasDe, nPers, km: litros, desv, factor, gastos, perros, A, V, P, dias, regUsados, ajustado: Object.keys(A).length > 0};
}
// Tiempo por país: línea del viaje (cada tramo en su país, en orden) y tabla con días,
// entradas, fechas y km de cada país.
function pintarTiempo(){
  const el = $('pp-tiempo'); if (!el) return;
  if (!R || !R.todos.length || !R.runs.length) { el.innerHTML = ''; return; }
  const f = R.factor, ini = R.runs[0].t0, fin = R.runs[R.runs.length - 1].t1, total = Math.max(1e-6, R.dias);
  const dF1 = ini * f, dF2 = Math.max(0, total - fin * f);
  const ancho = el.clientWidth || 900;
  const seg = (d, html, st, tt) => `<i style="width:${d / total * 100}%;${st}" data-tt="${esc(tt)}">${d / total * ancho > html.replace(/<[^>]+>/g, '').length * 6.6 + 10 ? html : ''}</i>`;
  const tl = seg(dF1, 'Ferry', '', `Salida y ferry ${R.FI.f.origen} → ${R.FI.f.puerto}: ~${num(dF1, 1)} días`).replace('<i ', '<i class="fer" ')
    + R.runs.map(r => { const d = (r.t1 - r.t0) * f; return seg(d, esc(nom(r.s)) + ' · ' + num(d, d < 10 ? 1 : 0) + ' d', `background:${colPais(r.s)}`,
      `${nom(r.s)}: ${fecha(addDays(S.salida, r.t0 * f))} – ${fecha(addDays(S.salida, r.t1 * f))} · ~${num(d, 1)} días · ${num(r.km)} km${r.puntos.length ? ' · paradas: ' + r.puntos.map(p => p.nombre.split(' · ')[0]).join(', ') : ' · de paso, sin paradas'}`); }).join('')
    + (R.conVuelta ? seg(dF2, 'Ferry', '', `Ferry ${R.FV.f.puerto} → ${R.FV.f.origen} y regreso: ~${num(dF2, 1)} días`).replace('<i ', '<i class="fer" ')
      : seg(dF2, '', 'background:transparent', 'Fin del plan: la vuelta aún no está planificada'));
  const por = {}, orden = [];
  R.runs.forEach(r => { const d = (r.t1 - r.t0) * f;
    if (!por[r.s]) { por[r.s] = {d: 0, km: 0, n: 0, rangos: [], puntos: 0}; orden.push(r.s); }
    const x = por[r.s]; x.d += d; x.km += r.km; x.n++; x.puntos += r.puntos.length; const a = fecha(addDays(S.salida, r.t0 * f)), b = fecha(addDays(S.salida, r.t1 * f)); x.rangos.push(a === b ? a : a + '–' + b); });
  const filas = orden.map(s => { const x = por[s];
    return `<tr><td><i style="background:${colPais(s)}"></i>${esc(nom(s))}${x.puntos ? '' : ' <small style="color:var(--ink-soft)">de paso</small>'}</td><td class="n"><strong>${num(x.d, x.d < 10 ? 1 : 0)}</strong></td><td class="n">${x.n}</td><td>${x.rangos.join(' · ')}</td><td class="n">${num(x.km)}</td><td class="n">${x.puntos || '—'}</td></tr>`; }).join('');
  let abierto = true; const prev = el.querySelector('details'); if (prev) abierto = prev.open;
  el.innerHTML = `<div class="pp-tl" role="img" aria-label="Línea del viaje por países">${tl}</div><div class="pp-tl-tip" hidden></div>
    <div class="pp-tl-ej"><span>${fecha(addDays(S.salida, 0), true)}</span><span>${num(R.dias)} días</span><span>${fecha(addDays(S.salida, R.dias), true)}</span></div>
    <details ${abierto ? 'open' : ''}><summary>Tiempo por país</summary>
    <div style="overflow-x:auto"><table class="pp-tt"><thead><tr><th>País</th><th class="n">Días</th><th class="n" title="Veces que se entra en el país (cada una con su sello de entrada y de salida, y su visado si no es de entradas múltiples)">Estancias</th><th>Fechas aproximadas</th><th class="n">Km</th><th class="n">Puntos</th></tr></thead><tbody>${filas}</tbody></table></div></details>`;
}
// Globo de la línea del viaje: sigue al ratón (o al dedo) sobre cada tramo
(function(){
  const cont = () => $('pp-tiempo');
  function mostrar(ev){
    const el = cont(); if (!el) return;
    const tip = el.querySelector('.pp-tl-tip'), x = ev.touches ? ev.touches[0].clientX : ev.clientX, y = ev.touches ? ev.touches[0].clientY : ev.clientY;
    const seg = document.elementFromPoint(x, y), i = seg && seg.closest && seg.closest('.pp-tl i');
    if (!tip) return;
    if (!i || !i.dataset.tt) { tip.hidden = true; return; }
    el.querySelectorAll('.pp-tl i.on').forEach(e => e.classList.remove('on')); i.classList.add('on');
    const [t0, ...resto] = i.dataset.tt.split(' · ');
    tip.innerHTML = `<strong>${esc(t0.split(': ')[0])}</strong>${t0.includes(': ') ? '<br>' + esc(t0.split(': ').slice(1).join(': ')) : ''}${resto.length ? '<br>' + resto.map(esc).join('<br>') : ''}`;
    tip.hidden = false;
    const r = el.getBoundingClientRect(), w = tip.offsetWidth;
    tip.style.left = Math.max(0, Math.min(r.width - w, x - r.left - w / 2)) + 'px';
    tip.style.top = (el.querySelector('.pp-tl').offsetTop + 40) + 'px';
  }
  function ocultar(){ const el = cont(); if (!el) return; const tip = el.querySelector('.pp-tl-tip'); if (tip) tip.hidden = true; el.querySelectorAll('.pp-tl i.on').forEach(e => e.classList.remove('on')); }
  document.addEventListener('mousemove', ev => { if (ev.target.closest && ev.target.closest('.pp-tl')) mostrar(ev); else ocultar(); });
  document.addEventListener('touchstart', ev => { if (ev.target.closest && ev.target.closest('.pp-tl')) mostrar(ev); else ocultar(); }, {passive: true});
})();
// Cifras clave del viaje, arriba y a todo el ancho (como en el Planificador clásico)
function pintarKPIs(){
  const el = $('pp-kpis'); if (!el) return;
  if (!R || !R.todos.length) { el.innerHTML = '<div class="pp-kpi" style="grid-column:1/-1"><div class="s">Toca un país en el mapa y añade puntos a la ida o a la vuelta: aquí verás los km, los días, la fecha de regreso, los países y el presupuesto del viaje.</div></div>'; return; }
  const B = R.bud, kmT = R.kmTot + R.kmEU, reg = addDays(S.salida, R.dias), prev = new Date((CFG.regreso || S.salida) + 'T00:00:00Z');
  const dif = Math.round((reg - prev) / 864e5), act = new Set(S.paises);
  const vis = [...new Set(R.runs.filter(r => r.puntos.length).map(r => r.s))], paso = [...new Set(R.orden)].filter(s => !vis.includes(s));
  const entradas = R.runs.length, diasPuntos = R.todos.reduce((t, p) => t + diasDe(p), 0);
  const rojos = R.avisos.filter(a => a.rojo).length;
  el.innerHTML = `
    <div class="pp-kpi"><div class="l">Km por vehículo</div><div class="v">${num(kmT)}</div><div class="s">${num(kmT / Math.max(1, R.dias))} km de media al día${R.kmEU ? ' · ' + num(R.kmEU) + ' por Europa' : ''}</div></div>
    ${!R.conVuelta ? `<div class="pp-kpi"><div class="l">Días · fin del plan</div><div class="v">${num(R.dias)} días</div><div class="s">${fecha(addDays(S.salida, 0), true)} → <strong>${fecha(reg, true)}</strong> en ${esc((R.todos[R.todos.length - 1].nombre || '').split(' · ')[0])}<br><b>Vuelta sin planificar:</b> no cuenta km, días ni ferry de regreso. Añade puntos a la vuelta o elige la vuelta automática en el panel.</div></div>` : ''}
    <div class="pp-kpi ${dif > 0 ? 'alerta' : ''}"${R.conVuelta ? '' : ' hidden'}><div class="l">Días · regreso</div><div class="v">${num(R.dias)} días</div><div class="s">${fecha(addDays(S.salida, 0), true)} → <strong>${fecha(reg, true)}</strong><br>${dif > 0 ? num(dif) + ' días después' : num(-dif) + ' días antes'} del regreso previsto (${fecha(prev, true)})</div></div>
    <div class="pp-kpi"><div class="l">Países</div><div class="v">${vis.length}</div><div class="s">con paradas · ${paso.length} más de paso · ${entradas} estancias en total (entrar y salir)</div></div>
    <div class="pp-kpi"><div class="l">Puntos</div><div class="v">${R.todos.length}</div><div class="s">${R.ida.length} a la ida · ${R.vuelta.length} a la vuelta · ${num(diasPuntos, 1).replace(/,0$/, '')} días parado</div></div>
    <div class="pp-kpi"><div class="l">Presupuesto total</div><div class="v">${B ? eur(B.total) : '—'}</div><div class="s">${B ? eur(B.total / Math.max(1, B.nPers)) + ' por persona · ' + eur(B.total / Math.max(1, R.dias)) + ' al día · <a href="#pp-bud">desglose</a>' : ''}</div></div>
    <div class="pp-kpi ${rojos ? 'alerta' : ''}"><div class="l">Avisos</div><div class="v">${R.avisos.length}</div><div class="s">${rojos ? rojos + ' importantes (en rojo en el panel)' : 'ninguno importante'}${B ? ' · combustible ' + eur(B.cat.comb) + ' · visados ' + eur(B.cat.vis) : ''}</div></div>`;
}
// Llevar el mapa al sitio de un aviso: el punto (con su globo), el país o la zona.
function irAviso(a){
  if (!MAP || !a || !a.ir) return;
  const g = a.ir, caja = $('pp-mapa').getBoundingClientRect();
  if (caja.top < 0 || caja.bottom > innerHeight) $('pp-mapa').scrollIntoView({behavior: 'smooth', block: 'center'});
  MAP.closePopup();
  if (g.punto) { const p = punto(g.punto); if (!p) return; MAP.setView([p.lat, p.lon], Math.max(MAP.getZoom(), 8));
    setTimeout(() => L.popup({maxWidth: 320, minWidth: 250}).setLatLng([p.lat, p.lon]).setContent(popPunto(p)).openOn(MAP), 250); return; }
  if (g.fr) { const f = FRTODAS.find(x => x.id === g.fr); if (!f) return; MAP.setView(g.pos, Math.max(MAP.getZoom(), 8));
    setTimeout(() => L.popup({maxWidth: 340, minWidth: 260}).setLatLng(g.pos).setContent(popFrontera(f)).openOn(MAP), 250); return; }
  if (g.zona) { const z = ZONAS.find(x => x.id === g.zona); if (!z) return; MAP.setView(g.pos, Math.max(MAP.getZoom(), 7)); setTimeout(() => popZona(z, L.latLng(g.pos)), 250); return; }
  if (g.pts && g.pts.length) { MAP.fitBounds(L.latLngBounds(g.pts), {padding: [40, 40], maxZoom: 9}); return; }
  if (g.pais && PAISES) { let lay = null; PAISES.eachLayer(l => { if (l.feature.properties.slug === g.pais) lay = l; });
    if (lay) { MAP.fitBounds(lay.getBounds(), {padding: [30, 30]}); const st = {...lay.options}; lay.setStyle({weight: 4, color: '#E4B565'}); setTimeout(() => estiloPaises(), 1600); } }
}
function pintarEvitar(){
  const el = $('pp-evitar'); if (!el) return;
  el.innerHTML = S.evitar.length ? S.evitar.map(s => `<span>${esc(nom(s))} <button type="button" class="pp-b x" data-evitar="${s}" aria-label="Dejar de evitar ${esc(nom(s))}" title="Dejar de evitar ${esc(nom(s))}: la ruta podrá volver a pasar por él">✕</button></span>`).join('') : '<span class="pp-ayuda">Ninguno</span>';
  const sel = $('pp-evitar-add');
  if (sel && !sel.__lleno) { sel.innerHTML = '<option value="">Evitar un país…</option>' + Object.keys(PA).filter(s => !PA[s].isla && PA[s].pos).sort((a, b) => nom(a).localeCompare(nom(b), 'es')).map(s => `<option value="${s}">${esc(nom(s))}</option>`).join(''); sel.__lleno = true; }
}
let CAPA_Z = null;
function pintarZonas(){
  if (!MAP) return;
  if (!CAPA_Z) CAPA_Z = L.layerGroup();
  CAPA_Z.clearLayers();
  const on = $('pp-verzonas') ? $('pp-verzonas').checked : true;
  if (!on) { MAP.removeLayer(CAPA_Z); return; }
  ZONAS.forEach(z => { const col = zn(z).c;
    L.polygon(z.polys.map(p => p.rs), {color: col, weight: 1, dashArray: z.nivel === 'guia' ? '1 4' : '4 3', fillColor: col, fillOpacity: zn(z).f, pane: 'zonas'})
      .bindTooltip(`<strong>${zn(z).t} · ${esc(nom(z.pais))}</strong><br>${esc(z.nombre.length > 70 ? z.nombre.slice(0, 68).replace(/\s+\S*$/, '') + '…' : z.nombre)}<br><small>Toca para ver el aviso</small>`, {sticky: true, className: 'pp-tip', direction: 'top', offset: [0, -8]})
      .on('click', ev => { L.DomEvent.stop(ev); if (CREANDO) { crearEn(ev.latlng); return; } popZona(z, ev.latlng); })
      .on('contextmenu', ev => { L.DomEvent.stop(ev); libre(ev.latlng); })
      .addTo(CAPA_Z); });
  CAPA_Z.addTo(MAP);
}
// Qué visados hacen falta con estas fechas, en una línea: «2 × eVisa de 30 días…» o «Cubierto por el KAZA UniVisa»
function planTxt(f){
  const p = f.plan; if (!p) return '';
  if (f.visManual) return `Calculado a mano: ${num(f.visN)} × ${eur(f.vis)}. Con estas fechas harían falta: ${planDocs(p)}.`;
  const est = `${f.estN} estancia${f.estN > 1 ? 's' : ''}`;
  const reg = (p.reg || []).map(r => `<strong>${esc(r.n)}</strong> (${eur(r.eur)})`).join(' + ');
  const cub = (p.cubre || []).length && !(p.reg || []).length ? `cubierto por el <strong>${esc(p.cubre.join(', '))}</strong>` : '';
  const docs = planDocs(p);
  return `Con estas fechas (${est}): ${[docs !== '—' ? docs : '', reg, cub].filter(Boolean).join(' + ') || 'nada'}.${p.nota ? ` <span title="${esc(p.nota)}">ⓘ</span>` : ''}`;
}
function planDocs(p){
  const g = {}; p.docs.forEach(d => { g[d.n] = (g[d.n] || 0) + 1; });
  const t = Object.entries(g).map(([n, k]) => `${k} × ${esc(n)}`).join(' + ');
  return t || '—';
}
// Gastos de un solo vehículo (se abre tocando su tarjeta): cada partida con su cálculo y su detalle
let VSEL = ''; try { VSEL = sessionStorage.getItem('a27-pp-vsel') || ''; } catch(e) {}
function pintarVehiculo(B){
  const box = $('pp-bud-vdet'); if (!box) return;
  const v = B.veh.find(x => x.id === VSEL);
  if (!v) { box.hidden = true; box.innerHTML = ''; return; }
  const r = B.Rr[v.id], P = B.P, dias = R.dias, meses = dias / 30.4, pf = B.filas.filter(f => f.s);
  const tabla = (cab, filas) => `<table><thead><tr>${cab.map((c, i) => `<th${i ? ' class="n"' : ''}>${c}</th>`).join('')}</tr></thead><tbody>${filas.join('')}</tbody></table>`;
  const e2 = x => num(x, x % 1 ? 2 : 0) + ' €';
  const det = (t, html) => html ? `<details><summary>${t}</summary>${html}</details>` : '';
  // Combustible, país por país
  const comb = B.filas.filter(f => f.km > 0).map(f => { const l = f.km * v.l100 / 100;
    return `<tr><td>${esc(f.n)}</td><td class="n">${num(f.km)}</td><td class="n">${num(l)}</td><td class="n">${num(f.precio, 2)}</td><td class="n">${eur(l * f.precio)}</td></tr>`; });
  // Visados: lo de cada persona × las personas de este vehículo
  const vis = pf.filter(f => f.visEur > 0).map(f => `<tr><td>${esc(f.n)}</td><td class="n">${eur(f.visEur)}</td><td class="n">${eur(f.visEur * v.personas)}</td></tr>`);
  // Importación temporal: carnet + lo que paga en cada país
  const imp = pf.map(f => ({f, x: f.impDe(v, B.conCPD)})).filter(o => o.x.eur > 0)
    .map(({f, x}) => `<tr><td>${esc(f.n)}${x.det.length ? `<span class="como">${esc(x.det.join(' · '))}</span>` : ''}</td><td class="n">${num(f.estN)}</td><td class="n">${eur(x.eur)}</td></tr>`);
  if (B.conCPD && v.cpd) imp.unshift(`<tr><td>Carnet de passages (RACE) y costes del aval</td><td class="n">—</td><td class="n">${eur(v.cpd)}</td></tr>`);
  const fer = B.ferris.map(x => { const pr = x.precios[B.veh.indexOf(v)]; return `<tr><td>${x.dir === 'ida' ? 'Ida' : 'Vuelta'}: ${esc(x.dir === 'ida' ? x.f.origen + ' → ' + x.f.puerto : x.f.puerto + ' → ' + x.f.origen)}</td><td class="n">${eur(pr.eur)}</td></tr>`; });
  const trPerro = R.conVuelta ? 2 : 1;
  const filas = [
    ['Combustible', r.comb, `${num(r.litros)} L a ${num(v.l100, 1)} L/100 km, con el gasóleo de cada país`, det('País por país', tabla(['País', 'Km', 'Litros', '€/litro', '€'], comb))],
    ['Visados', r.vis, `${num(v.personas)} persona${v.personas === 1 ? '' : 's'} × ${eur(B.visPP)} por persona`, det('País por país', vis.length ? tabla(['País', 'Por persona', 'Este vehículo'], vis) : '')],
    ['Importación temporal del vehículo', r.impv, B.conCPD ? `Con CPD: carnet ${eur(v.cpd)} + tasas de frontera ${eur(r.impv - v.cpd)}` : 'Sin CPD: passavants, laissez-passer, TIP y tasas de frontera', det('País por país', imp.length ? tabla(['País', 'Entradas', '€'], imp) : '')],
    ['Vehículo: seguros y mantenimiento', r.veh, `Seguros ${e2(P.seguros)} + mantenimiento, recambios y neumáticos ${e2(P.mantenimiento)}`, ''],
    ['Ferris', r.ferry, B.ferris.length > 1 ? 'Ida y vuelta, coche con conductor + pasajes' : 'Solo la ida (la vuelta no está planificada)', det('Trayectos', tabla(['Trayecto', '€'], fer))],
    ['Comida, noches y actividades', r.vida, `Comida ${e2(P.comida)} × ${num(v.personas)} pers. × ${num(dias)} días + noche ${e2(P.noche)} × ${num(dias)} + actividades ${e2(P.parques)} × ${num(v.personas)} pers.`, ''],
    ['Perro', r.perro, v.perros ? `Comida ${e2(P.perro_comida)} × ${num(dias)} días + trámites ${e2(P.perro_tramites)} + ferry ${trPerro} × ${e2(BUD.perro_ferry)}, por perro (${num(v.perros)})` : 'Este vehículo no lleva perro', ''],
    ['Comunicaciones', r.otros, `${e2(P.comunicaciones)} al mes × ${num(meses, 1)} meses`, ''],
    ['Imprevistos', r.imp, `${num(P.imprevistos)} % de ${eur(r.total - r.imp)}`, '']];
  box.hidden = false;
  box.innerHTML = `<div class="pp-vdet-h"><div><h4>${esc(v.nombre)} · ${esc(v.detalle)}</h4><small>${num(v.personas)} persona${v.personas === 1 ? '' : 's'}${v.perros ? ' · ' + num(v.perros) + ' perro' + (v.perros === 1 ? '' : 's') : ''} · ${num(dias)} días · ${num(B.km)} km · ${B.conCPD ? 'con CPD' : 'sin CPD'}</small></div>
    <div style="text-align:right"><div class="big">${eur(r.total)}</div><small>${eur(r.total / Math.max(1, v.personas))} por persona · ${eur(r.total / Math.max(1, dias))} al día</small></div></div>
    <table><thead><tr><th>Partida</th><th class="n">€</th><th class="n">% del total</th></tr></thead><tbody>
    ${filas.map(([n, eurV, como, d]) => `<tr><td><strong>${n}</strong><span class="como">${como}</span>${d}</td><td class="n">${eur(eurV)}</td><td class="n">${num(eurV / Math.max(1, r.total) * 100, 1)} %</td></tr>`).join('')}
    <tr class="tot"><td>Total ${esc(v.nombre)}</td><td class="n">${eur(r.total)}</td><td class="n">100 %</td></tr>
    ${B.conCPD && v.aval ? `<tr><td>Aval del CPD inmovilizado<span class="como">No es gasto: se recupera al devolver el carnet con todos los sellos</span></td><td class="n">${eur(v.aval)}</td><td></td></tr>` : ''}</tbody></table>
    <p class="pp-ayuda">Toca otra vez la tarjeta para cerrarlo. Los precios se cambian en las tablas de abajo y valen para los dos vehículos, salvo consumo, personas, perros y ferris, que son de cada uno.</p>`;
}
function pintarPresupuesto(){
  const B = R && R.bud; if (!B || !$('pp-bud')) return;
  const hay = R.todos.length > 0;
  $('pp-total').textContent = hay ? eur(B.total) : '—';
  $('pp-total-sub').textContent = hay ? `${eur(B.total / Math.max(1, B.nPers))} por persona · ${eur(B.total / Math.max(1, R.dias))} al día` : 'Añade puntos para calcularlo';
  if (!hay) { $('pp-bud').hidden = true; pintarComparar(); return; }
  $('pp-bud').hidden = false;
  const aj = (k, v, d, step, w, ph) => `<input type="number" min="0" step="${step}" value="${ph ? (k in B.A ? esc(B.A[k]) : '') : +(+v).toFixed(2)}" ${ph ? `placeholder="${esc(ph)}"` : ''} data-aj="${k}" data-def="${ph ? '' : d}" class="${k in B.A ? 'edited' : ''}" style="width:${w || 74}px" autocomplete="off" data-1p-ignore data-lpignore="true">`;
  const host = u => (String(u || '').match(/^https?:\/\/(?:www\.)?([^/]+)/) || [, ''])[1];
  // Tarjetas y barras
  if (VSEL && !B.veh.some(v => v.id === VSEL)) VSEL = '';
  $('pp-bud-cards').innerHTML = B.veh.map(v => `<div class="pp-card vsel${VSEL === v.id ? ' on' : ''}" data-vsel="${esc(v.id)}" role="button" tabindex="0" aria-pressed="${VSEL === v.id}" title="${VSEL === v.id ? 'Ocultar el detalle de ' + esc(v.nombre) : 'Ver todos los gastos de ' + esc(v.nombre) + ' por separado: combustible país por país, visados, fronteras, ferris, vida y perro'}"><div class="lbl">${esc(v.nombre)} · ${esc(v.detalle)}</div><div class="big">${eur(B.Rr[v.id].total)}</div>
      <div class="sub">${eur(B.Rr[v.id].total / Math.max(1, v.personas))} por persona · ${eur(B.Rr[v.id].total / Math.max(1, R.dias))} al día</div>
      <div class="sub">Combustible ${eur(B.Rr[v.id].comb)} (${num(B.Rr[v.id].litros)} L a ${num(v.l100, 1)} L/100) ${B.conCPD ? ` · aval del CPD ${eur(v.aval)} inmovilizado, no suma` : ' · sin CPD'}</div>
      <div class="ver">${VSEL === v.id ? '▾ Ocultar el detalle' : '▸ Ver sus gastos por separado'}</div></div>`).join('')
    + `<div class="pp-card tot"><div class="lbl">Total del viaje</div><div class="big">${eur(B.total)}</div><div class="sub">${num(B.nPers)} personas · ${num(R.dias)} días · ${num(B.km)} km por vehículo${B.desv ? ' (con un ' + num(B.desv * 100) + ' % de desvíos para agua, gasóleo y noche)' : ''}</div>
      <div class="sub">${B.conCPD ? `Con CPD. Además, <strong>${eur(B.aval)}</strong> inmovilizados en los avales del carnet. Dinero comprometido al salir: <strong>${eur(B.total + B.aval)}</strong>.` : 'Sin CPD: ni carnet ni aval; las tasas de frontera son las de entrar sin carnet.'}</div></div>`;
  const max = Math.max(1, ...CATS.map(([k]) => B.cat[k]));
  $('pp-bud-barras').innerHTML = CATS.map(([k, l, c]) => `<div class="pp-bar"><span>${l}</span><div class="track">${B.veh.map((v, i) => `<i style="width:${B.Rr[v.id][k] / max * 100}%;background:${c};opacity:${i ? .55 : 1}" title="${esc(v.nombre)}: ${eur(B.Rr[v.id][k])}"></i>`).join('')}</div><span class="v">${eur(B.cat[k])}</span></div>`).join('')
    + `<div class="pp-key">${B.veh.map((v, i) => `<span><i style="opacity:${i ? .55 : 1}"></i>${esc(v.nombre)}</span>`).join('')}</div>`;
  pintarVehiculo(B);
  // Resumen por partida y vehículo
  $('pp-bud-res-h').innerHTML = `<tr><th>Partida</th>${B.veh.map(v => `<th class="n">${esc(v.nombre)}</th>`).join('')}<th class="n">Total</th></tr>`;
  $('pp-bud-res').innerHTML = CATS.map(([k, l]) => `<tr><td>${l}</td>${B.veh.map(v => `<td class="n">${eur(B.Rr[v.id][k])}</td>`).join('')}<td class="n"><strong>${eur(B.cat[k])}</strong></td></tr>`).join('')
    + `<tr class="tot"><td><strong>Total</strong></td>${B.veh.map(v => `<td class="n"><strong>${eur(B.Rr[v.id].total)}</strong></td>`).join('')}<td class="n"><strong>${eur(B.total)}</strong></td></tr>`
    + (!B.conCPD ? '' : `<tr class="eu"><td>Aval del CPD inmovilizado<span class="nota">No es gasto: el banco lo bloquea y se recupera al devolver el carnet con todos los sellos.</span></td>${B.veh.map(v => `<td class="n">${eur(v.aval)}</td>`).join('')}<td class="n">${eur(B.aval)}</td></tr>`
    + `<tr class="eu"><td>Dinero comprometido al salir<span class="nota">Total del viaje + avales.</span></td>${B.veh.map(v => `<td class="n">${eur(B.Rr[v.id].total + v.aval)}</td>`).join('')}<td class="n">${eur(B.total + B.aval)}</td></tr>`);
  // Combustible y visados por país (todo editable)
  const comb = f => B.veh.reduce((t, v) => t + f.km * v.l100 / 100 * f.precio, 0);
  $('pp-bud-paises').innerHTML = B.filas.map(f => f.eu
    ? `<tr class="eu"><td>${esc(f.n)}<span class="nota">${esc(f.nota)}</span></td><td class="n">${num(f.km)}</td><td class="n">—</td><td class="n">${aj(f.gk, f.precio, f.gd, 0.01, 70)}</td><td class="n">${eur(comb(f))}</td><td colspan="3"></td></tr>`
    : `<tr><td><strong>${esc(f.n)}</strong>${!f.cuenta && f.estN > 1 ? ` <small>${f.estN} estancias</small>` : ''}
        <span class="nota">${f.generico ? 'Gasóleo sin precio publicado: valor genérico' : `Gasóleo: ${f.gasFuente ? `<a href="${esc(f.gasFuente)}" target="_blank" rel="noopener">${esc(host(f.gasFuente))}</a>` : 'fuente'}${f.gasFecha ? ', ' + esc(f.gasFecha) : ''}${f.gasNota ? ' · ' + esc(f.gasNota) : ''}`}</span>
        <span class="nota">${f.cuenta ? `Visado: cuenta con ${esc(f.cuenta)} (mismo sello de entrada)` : f.sinVisado ? 'Sin visado' + (f.plan && f.plan.nota ? ': ' + esc(f.plan.nota.replace(/^Sin visado:\s*/, '')) : '') : `Visado: ${esc(f.visTxt)}${f.visUrl ? ` · <a href="${esc(f.visUrl)}" target="_blank" rel="noopener">fuente</a>` : ''}`}</span>
        ${!f.sinVisado && f.plan ? `<span class="nota">${planTxt(f)}</span>` : ''}
        ${f.visAviso ? `<span class="nota av">⚠ La fuente oficial del visado cambió el ${esc(f.visAviso)}: revisar el importe</span>` : ''}</td>
      <td class="n">${num(f.km)}</td><td class="n">${num((R.diasPais[f.s] || 0) * R.factor, 1)}</td>
      <td class="n">${aj(f.gk, f.precio, f.gd, 0.01, 70)}</td><td class="n">${eur(comb(f))}</td>
      <td class="n">${f.sinVisado ? '—' : aj('vis.' + f.s, f.vis, f.visD, 1, 64)}</td>
      <td class="n">${f.sinVisado ? '—' : aj('vis.n.' + f.s, f.visN, '', 1, 52, String(f.visDocs))}</td>
      <td class="n">${f.sinVisado ? '—' : eur(f.visEur)}</td></tr>`).join('');
  $('pp-bud-paises-f').innerHTML = `<tr class="tot"><td><strong>Total</strong></td><td class="n">${num(B.km)}</td><td></td><td></td><td class="n"><strong>${eur(B.cat.comb)}</strong></td><td></td><td></td><td class="n"><strong>${eur(B.visPP)}</strong><span class="nota">${eur(B.visPP * B.nPers)} el grupo</span></td></tr>`
    + (B.regUsados.length ? `<tr class="eu"><td colspan="8">Visados conjuntos usados: ${B.regUsados.map(r => `<strong>${esc(r.n)}</strong> (${eur(r.eur)} por persona; ${r.paises.map(nom).map(esc).join(' y ')})`).join(' · ')}. Sale más barato que los visados sueltos de esas estancias.</td></tr>` : '');
  pintarImportacion(B, aj, host);
  $('pp-bud-gasnota').innerHTML = `Gasóleo: GlobalPetrolPrices del ${esc(BUD.gpp_fecha)} convertido a euros (se actualiza solo cada semana); Mauritania, Gambia y Congo con el precio oficial nacional. Donde no hay precio publicado se usa ${num(BUD.gas_sin_dato, 2)} €/l. Revisar antes de salir.`;
  // Ferris
  $('pp-bud-fer-h').innerHTML = `<tr><th>Trayecto</th>${B.veh.map(v => `<th class="n">${esc(v.nombre)}</th>`).join('')}<th class="n">Total</th></tr>`;
  $('pp-bud-fer').innerHTML = B.ferris.map(x => `<tr><td><strong>${x.dir === 'ida' ? 'Ida' : 'Vuelta'}: ${esc(x.dir === 'ida' ? x.f.origen + ' → ' + x.f.puerto : x.f.puerto + ' → ' + x.f.origen)}</strong>
      <span class="nota">${esc(x.f.naviera)} · ${num(x.f.h)} h · ${esc(x.f.frec || '')}${(x.dir === 'ida' ? S.fer_ida : S.fer_vuelta) ? ' · elegido a mano' : ' · automático'}${x.f.fuente ? ` · <a href="${esc(x.f.fuente)}" target="_blank" rel="noopener">fuente</a>` : ''}</span>${x.f.nota ? `<span class="nota">${esc(x.f.nota)}</span>` : ''}</td>
      ${x.precios.map(pr => `<td class="n">${aj(pr.k, pr.eur, pr.d, 1, 76)}</td>`).join('')}<td class="n">${eur(x.eur)}</td></tr>`).join('')
    + (B.perros ? `<tr class="eu"><td>Perro (ida y vuelta, estimación)</td>${B.veh.map(v => `<td class="n">${eur(v.perros ? 2 * BUD.perro_ferry * v.perros : 0)}</td>`).join('')}<td class="n">${eur(2 * BUD.perro_ferry * B.perros)}</td></tr>` : '');
  if (!$('pp-bud-fer-todos').__lleno) {
    $('pp-bud-fer-todos').innerHTML = CFG.ferris.map(f => `<tr><td><strong>${esc(f.origen)} ⇄ ${esc(f.puerto)}</strong><span class="nota">${esc(f.naviera)}${f.fuente ? ` · <a href="${esc(f.fuente)}" target="_blank" rel="noopener">fuente</a>` : ''}</span></td>
      <td class="n">${num(f.h)}</td><td>${esc(f.frec || '')}</td><td class="n">${num(f.km_eu)}</td><td class="n">${eur(f.coche_ida)} / ${eur(f.coche_vuelta)}</td><td class="n">${eur(f.pax)}</td></tr>`).join('');
    $('pp-bud-fer-todos').__lleno = true;
  }
  // Gastos del día a día
  $('pp-bud-gastos').innerHTML = B.gastos.map(g => `<tr><td><strong>${esc(g.label)}</strong>${g.nota ? `<span class="nota">${esc(g.nota)}</span>` : ''}</td>
      <td class="n">${aj('p.' + g.id, g.v, g.val, g.ambito === 'pct' ? 1 : 0.5)}</td><td>${esc(g.unidad)}<span class="nota">${esc(g.como)}</span></td><td class="n"><strong>${eur(g.total)}</strong></td></tr>`).join('');
  // Vehículos y cálculo de km
  const def = (v, k) => BUD.vehiculos.find(x => x.id === v.id)[k];
  $('pp-bud-veh').innerHTML = B.veh.map(v => `<div class="pp-card"><div class="lbl">${esc(v.nombre)} · ${esc(v.detalle)}</div>
      <label>Personas ${aj(v.id + '.personas', v.personas, def(v, 'personas'), 1, 76)}</label>
      <label>Perros ${aj(v.id + '.perros', v.perros, def(v, 'perros'), 1, 76)}</label>
      <label>Consumo (L/100 km) ${aj(v.id + '.l100', v.l100, def(v, 'l100'), 0.5, 76)}</label>
      <label>CPD: carnet (€) ${aj(v.id + '.cpd_libro', B.V(v.id + '.cpd_libro', def(v, 'cpd_libro')), def(v, 'cpd_libro'), 0.01, 90)}</label>
      <label>CPD: costes del aval (€) ${aj(v.id + '.cpd_banco', B.V(v.id + '.cpd_banco', def(v, 'cpd_banco')), def(v, 'cpd_banco'), 1, 90)}</label>
      <label>CPD: aval inmovilizado (€) ${aj(v.id + '.cpd_aval', v.aval, def(v, 'cpd_aval'), 100, 90)}</label></div>`).join('')
    + `<div class="pp-card"><div class="lbl">Cálculo de km</div>
      <label>Factor de ajuste de km ${aj('factor', B.factor, BUD.factor, 0.05, 76)}</label>
      <label>Desvíos fuera de la ruta (%) ${aj('desvios', B.desv * 100, BUD.desvios, 1, 76)}</label>
      <div class="sub" style="font-size:12px;color:var(--ink-soft)">Los km ya son por carretera (1 = sin ajuste; 1,1 si se prevén muchas pistas lentas). Los desvíos suman la búsqueda de agua, gasóleo y sitio para dormir.</div></div>`;
  $('pp-bud-pie').innerHTML = `Precios del ${esc(BUD.fecha)}. ${B.ajustado ? 'Incluye valores cambiados por ti (en ámbar). ' : ''}Lo que cambies se guarda en este navegador y vale también para el <a href="${raiz}planificador-clasico/">Planificador clásico</a>.`;
  pintarComparar();
}
// Importación temporal del vehículo: selector con / sin CPD, comparación y desglose país por país
const FIAB = {CONFIRMADO: ['Confirmado', '#2E7D32'], PROBABLE: ['Probable', '#B7791F'], 'EN DISPUTA': ['En disputa', '#B43A3A'], 'SIN CONFIRMAR': ['Sin confirmar', '#5F6B72']};
function pintarImportacion(B, aj, host){
  const el = $('pp-bud-cpd'); if (!el) return;
  const C = B.comparaCPD, lista = fs => fs.map(f => esc(f.n)).join(', ');
  const dif = C.sin - C.con;
  el.innerHTML = `<div class="pp-seg" role="group" aria-label="Viaje con o sin carnet de passages">
      <button type="button" data-cpdmodo="con" class="${B.conCPD ? 'on' : ''}" aria-pressed="${B.conCPD}" title="Calcular el viaje llevando carnet de passages: cuenta el carnet y lo que cobra cada país con él; el aval queda inmovilizado">Con CPD</button>
      <button type="button" data-cpdmodo="sin" class="${B.conCPD ? '' : 'on'}" aria-pressed="${!B.conCPD}" title="Calcular el viaje sin carnet: sin carnet ni aval, pero pagando en cada frontera el passavant, laissez-passer o TIP">Sin CPD</button></div>
    <div class="pp-cards pp-cpd-cmp">
      <div class="pp-card${B.conCPD ? ' tot' : ''}"><div class="lbl">Con CPD</div><div class="big">${eur(C.con)}</div>
        <div class="sub">Carnets ${eur(B.veh.reduce((t, v) => t + v.cpdCoste, 0))} + tasas de frontera ${eur(C.con - B.veh.reduce((t, v) => t + v.cpdCoste, 0))}</div>
        <div class="sub">Además, <strong>${eur(C.aval)}</strong> de aval inmovilizado (se recupera)</div></div>
      <div class="pp-card${B.conCPD ? '' : ' tot'}"><div class="lbl">Sin CPD</div><div class="big">${eur(C.sin)}</div>
        <div class="sub">Passavants, laissez-passer, TIP y tasas de frontera; sin aval</div></div>
      <div class="pp-card"><div class="lbl">Diferencia</div><div class="big">${dif >= 0 ? '+' : '−'}${eur(Math.abs(dif))}</div>
        <div class="sub">${dif >= 0 ? 'Sin CPD sale más caro' : 'Sin CPD sale más barato'} en este viaje${C.sinDato.length ? ', sin contar los países sin importe' : ''}</div></div></div>
    <div class="pp-cpd-veh">Antigüedad (cambia lo que cobra Senegal sin carnet): ${B.veh.map(v => `<label title="Marca si el vehículo tendrá más de 8 años al cruzar la frontera"><input type="checkbox" data-ajb="${v.id}.mas8" data-def="${BUD.vehiculos.find(x => x.id === v.id).mas8 ? 1 : 0}" ${v.mas8 ? 'checked' : ''}> ${esc(v.nombre)}: más de 8 años</label>`).join('')}</div>
    ${C.noViable.length ? `<p class="pp-cpd-av no">⛔ <strong>Sin CPD no hay vía de entrada documentada en: ${lista(C.noViable)}.</strong> Si el viaje pasa por ahí, el carnet es imprescindible aunque el resto se haga sin él.</p>` : ''}
    ${C.dudoso.length ? `<p class="pp-cpd-av">⚠ Sin CPD, en ${lista(C.dudoso)} hay entradas documentadas, pero la norma exige el carnet o las fuentes no coinciden: contad con discusión en frontera.</p>` : ''}
    ${C.sinDato.length ? `<p class="pp-cpd-av">ℹ Sin importe localizado sin carnet (cuentan 0 €): ${lista(C.sinDato)}.</p>` : ''}`;
  const P = B.filas.filter(f => f.s), V2 = B.veh;
  $('pp-bud-imp-h').innerHTML = `<tr><th>País</th><th class="n" title="Veces que el vehículo entra en el país (Marruecos y el Sáhara, y Angola y Cabinda, cuentan juntos)">Entradas</th><th class="n" title="Tasas de carretera, carbon tax, peajes de frontera…: se pagan igual con o sin carnet">Siempre</th><th class="n" title="Lo que se paga además entrando con carnet">Con CPD</th><th class="n" title="Lo que se paga además entrando sin carnet (passavant, laissez-passer, TIP)">Sin CPD</th>${V2.map(v => `<th class="n" title="Lo que paga ${esc(v.nombre)} en todo el viaje ${B.conCPD ? 'con' : 'sin'} CPD: siempre + ${B.conCPD ? 'con CPD' : 'sin CPD'}, por cada entrada y según lo que dura cada permiso">${esc(v.nombre)}<br><small>${B.conCPD ? 'con' : 'sin'} CPD, total</small></th>`).join('')}</tr>`;
  $('pp-bud-imp').innerHTML = P.map(f => {
    const im = f.im, fb = FIAB[im.fiab] || ['', '#5F6B72'];
    const det = [f.cuenta ? 'Se cuenta con ' + esc(f.cuenta) + ' (misma aduana)' : '', im.fija_txt ? 'Siempre: ' + esc(im.fija_txt) : '', im.con_txt ? 'Con CPD: ' + esc(im.con_txt) : '', im.sin_txt ? 'Sin CPD: ' + esc(im.sin_txt) : '', im.sinv_txt ? 'Más de 8 años: ' + esc(im.sinv_txt) : '', im.reglas && im.reglas.txt ? 'Duración: ' + esc(im.reglas.txt) : ''].filter(Boolean).join(' · ');
    const fu = (im.fuentes || []).map(([tt, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener" title="${esc(tt)}">${esc(host(u))}</a>`).join(' · ');
    return `<tr${im.ok === 'no' && !B.conCPD ? ' class="pp-imp-no"' : ''}><td><strong>${esc(f.n)}</strong>${fb[0] ? ` <span class="pp-fiab" style="color:${fb[1]}">${fb[0]}</span>` : ''}${im.ok === 'no' ? ' <span class="pp-fiab" style="color:#B43A3A">sin CPD no se entra</span>' : im.ok === 'dudoso' ? ' <span class="pp-fiab" style="color:#B7791F">sin CPD, dudoso</span>' : ''}
        ${det ? `<span class="nota">${det}</span>` : ''}${fu ? `<span class="nota">Fuentes: ${fu}</span>` : ''}</td>
      <td class="n">${f.cuenta ? '—' : num(f.estN)}</td>
      <td class="n">${aj('imp.fija.' + f.s, f.imFija, im.fija || 0, 1, 56)}</td>
      <td class="n">${aj('imp.con.' + f.s, f.imCon, im.con || 0, 1, 56)}</td>
      <td class="n">${f.imSinDato ? aj('imp.sin.' + f.s, f.imSin, im.sin || 0, 1, 56) : aj('imp.sin.' + f.s, 0, 0, 1, 56, '—').replace('<input ', '<input title="Sin importe localizado: cuenta 0 €. Escribe el importe si lo conoces." ')}${f.imSinV != null ? `<span class="nota">más de 8 años: ${aj('imp.sinv.' + f.s, f.imSinV, im.sinv, 1, 56)}</span>` : ''}</td>
      ${V2.map(v => { const x = f.impDe(v, B.conCPD); return `<td class="n" title="${esc(v.nombre)}, ${B.conCPD ? 'con' : 'sin'} CPD: ${f.cuenta ? 'se cuenta con ' + f.cuenta : eur(f.porEntrada(v, B.conCPD)) + ' por entrada × ' + f.estN + ' entradas' + (x.det.length ? ' · ' + x.det.join(' · ') : '')}">${eur(x.eur)}${x.det.length ? '<span class="nota">' + esc(x.det.join(' · ')) + '</span>' : ''}</td>`; }).join('')}</tr>`; }).join('');
  $('pp-bud-imp-f').innerHTML = `<tr class="tot"><td><strong>Tasas de frontera ${B.conCPD ? 'con' : 'sin'} CPD</strong></td><td></td><td></td><td></td><td></td>${V2.map(v => `<td class="n"><strong>${eur(B.tasasDe(v, B.conCPD))}</strong></td>`).join('')}</tr>`
    + (B.conCPD ? `<tr class="eu"><td>Carnet de passages (RACE) y costes del aval</td><td></td><td></td><td></td><td></td>${V2.map(v => `<td class="n">${eur(v.cpdCoste)}</td>`).join('')}</tr>` : '')
    + `<tr class="tot"><td><strong>Importación temporal del vehículo</strong><span class="nota">Es la partida del mismo nombre en el resumen.</span></td><td></td><td></td><td></td><td></td>${V2.map(v => `<td class="n"><strong>${eur(B.Rr[v.id].impv)}</strong></td>`).join('')}</tr>`;
}
// Descargas: hoja de cálculo con fórmulas (el mismo generador del Planificador clásico) y CSV del resumen
function ctxXlsx(){
  const B = R.bud, V = B.V, f = R.factor;
  const PAx = {}; Object.keys(PA).forEach(s => { const b = BUD.paises[s] || {}; PAx[s] = {n: nom(s), gas: b.gas != null ? {eur: b.gas} : null, vis: b.vis === 0 && /sin visado/i.test(b.vis_txt || '') ? 'sin' : 'con', solo_paso: false}; });
  const kmdia = Math.max(50, +S.kmdia || 300);
  const veces = {};
  const pas = R.runs.map(r => { veces[r.s] = (veces[r.s] || 0) + 1; const dias = r.t1 - r.t0;
    return {s: r.s, k: veces[r.s], tipo: r.puntos.length ? 'visita' : 'transito', lab: r.puntos.length ? r.puntos.map(p => p.nombre.split(' · ')[0]).join(', ') : 'de paso', km: r.km, dias: Math.round(dias * 10) / 10, diasCalc: -1}; });
  const medio = h => Math.max(0.5, Math.ceil(h / 24 * 2) / 2);
  const FE = B.ferris.map(x => ({dir: x.dir, f: {...x.f, nota: x.f.nota || ''}, precios: x.precios.map(p => p.eur), diasFerry: medio(x.f.h)}));
  // Sin vuelta planificada: una fila de ferry de vuelta a cero, para que la hoja siga teniendo las dos
  if (!R.conVuelta) FE.push({dir: 'vuelta', f: {origen: '—', puerto: 'sin vuelta planificada', naviera: 'No se cuenta', nota: 'la vuelta aún no está en el plan', h: 0}, precios: B.veh.map(() => 0), diasFerry: 0});
  const euRows = B.filas.filter(x => x.eu).map(x => ({key: 'eu' + x.eu, n: x.n, nota: x.nota, km: x.kmBase, gk: x.gk, gd: x.gd}));
  // Visados y tasas: n = documentos (o entradas) y € = coste medio, para que precio × n dé el total calculado con las fechas
  const visOut = B.filas.filter(x => x.s && !x.sinVisado && x.visEur > 0).map(x => { const n = x.visManual ? x.visN : Math.max(1, x.visDocs);
    return {s: x.s, eur: Math.round(x.visEur / n * 100) / 100, n, txt: x.visManual ? x.visTxt : (x.plan ? planDocs(x.plan).replace(/<[^>]+>/g, '') + ((x.plan.reg || []).length ? ' + ' + x.plan.reg.map(r => r.n).join(', ') : '') : x.visTxt), url: x.visUrl}; });
  const tasOut = B.filas.filter(x => x.s && !x.cuenta).map(x => ({s: x.s, eurV: B.veh.map(v => Math.round(x.impDe(v, B.conCPD).eur / Math.max(1, x.estN) * 100) / 100), n: Math.max(1, x.estN),
    txt: [x.im.fija_txt, B.conCPD ? x.im.con_txt : (x.imSinDato ? x.im.sin_txt : 'Sin importe localizado: ' + (x.im.sin_txt || '')),
      !B.conCPD && x.imSinV != null ? 'Más de 8 años: ' + (x.im.sinv_txt || '') : ''].filter(Boolean).join(' · ') || '—'}));
  const res = {FE, conCPD: B.conCPD, trayectosPerro: R.conVuelta ? 2 : 1, euRows, ruta: {pas, o: [...new Set(R.runs.map(r => r.s))]}, rv: kmdia, rt: Math.max(50, +S.kmdia_t || 450), margen: f - 1, fijos: 0, factor: B.factor, desv: B.desv,
    visOut, tasOut, orden: [...new Set(R.runs.map(r => r.s))], salida: fecha(addDays(S.salida, 0), true), regreso: fecha(addDays(S.salida, R.dias), true)};
  const D = {vehiculos: BUD.vehiculos, params: BUD.params, perro_ferry: BUD.perro_ferry, ruta: {origen: CFG.origen, gas_sin_dato: BUD.gas_sin_dato}};
  return {D, V, res, PA: PAx};
}
function descargar(blob, nombre){ const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }
const nombreArchivo = ext => 'presupuesto-africa-2027' + (S.nombre ? '-' + S.nombre.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') : '') + '.' + ext;
function bajarXlsx(){
  if (!R || !R.bud || !R.todos.length) { msg('Añade puntos al viaje antes de descargar.'); return; }
  if (typeof window.a27PresupuestoXlsx !== 'function') { msg('No se ha cargado el generador de la hoja de cálculo.'); return; }
  descargar(window.a27PresupuestoXlsx(ctxXlsx()), nombreArchivo('xlsx'));
}
function bajarCsv(){
  if (!R || !R.bud || !R.todos.length) { msg('Añade puntos al viaje antes de descargar.'); return; }
  const B = R.bud, rows = [['Partida', ...B.veh.map(v => v.nombre + ' (' + v.detalle + ')'), 'Total']];
  CATS.forEach(([k, l]) => rows.push([l, ...B.veh.map(v => Math.round(B.Rr[v.id][k])), Math.round(B.cat[k])]));
  rows.push(['Total', ...B.veh.map(v => Math.round(B.Rr[v.id].total)), Math.round(B.total)]);
  rows.push(['Aval CPD inmovilizado (no suma)', ...B.veh.map(v => Math.round(v.aval)), Math.round(B.aval)]);
  rows.push([]); rows.push(['Viaje', S.nombre || 'Sin nombre']); rows.push(['Km por vehículo', Math.round(B.km)]); rows.push(['Días', R.dias]);
  rows.push(['Salida', S.salida]); rows.push([R.conVuelta ? 'Regreso' : 'Fin del plan (vuelta sin planificar)', addDays(S.salida, R.dias).toISOString().slice(0, 10)]);
  const csv = rows.map(r => r.map(c => /[;"\n]/.test(String(c)) ? '"' + String(c).replace(/"/g, '""') + '"' : c).join(';')).join('\n');
  descargar(new Blob(['﻿' + csv], {type: 'text/csv;charset=utf-8'}), nombreArchivo('csv'));
}
function resetAjustes(){
  if (!confirm('¿Volver a todos los valores iniciales de precios, vehículos y gastos? Se borran tus cambios (también en el Planificador clásico, que usa los mismos). El viaje no cambia.')) return;
  try { localStorage.removeItem(AJ_KEY); } catch(e) {}
  calcular(); msg('Valores iniciales recuperados.');
}

// ------------------------------------------------------------------ la web usa este viaje
// Con la casilla marcada, el resumen de este viaje ('a27-ruta-resumen') alimenta
// el mapa general, el portal y el bloque «Tu viaje» de las fichas, igual que el
// Planificador clásico (que deja de publicar el suyo mientras tanto).
const RKEY = 'a27-ruta-resumen', FUENTE = 'a27-ruta-fuente', CIFRAS = 'a27-plan-cifras';
// Por defecto la web usa este viaje; solo deja de hacerlo si se desmarca la casilla (o se pide desde el Planificador clásico)
const usaWeb = () => { try { return localStorage.getItem(FUENTE) !== 'planificador'; } catch(e) { return true; } };
function publicar(R){
  if (!usaWeb()) return;
  // Viaje vacío: la web deja de mostrar el anterior (antes se quedaba el último viaje con puntos)
  if (!R.todos.length) { try { localStorage.removeItem(RKEY); } catch(e) {} return; }
  try {
    const iso = d => d.toISOString().slice(0, 10), f = R.factor, veces = {};
    const pasos = R.runs.map((r, i) => {
      veces[r.s] = (veces[r.s] || 0) + 1;
      const prev = R.runs[i - 1], next = R.runs[i + 1], ps = r.puntos;
      return {s: r.s, f: r.s, n: nom(r.s), nf: nom(r.s), k: veces[r.s], tipo: ps.length ? 'visita' : 'transito',
        lab: ps.length ? ps.slice(0, 3).map(p => p.nombre.split(' · ')[0]).join(', ') + (ps.length > 3 ? ' y ' + (ps.length - 3) + ' más' : '') : '',
        de: prev ? nom(prev.s) : 'ferry desde ' + R.FI.f.origen, a: next ? nom(next.s) : (R.conVuelta ? 'ferry a ' + R.FV.f.origen : 'fin del plan'),
        ent: iso(addDays(S.salida, r.t0 * f)), sal: iso(addDays(S.salida, r.t1 * f)), d: Math.round((r.t1 - r.t0) * f * 10) / 10, km: Math.round(r.km)};
    });
    const linea = [];
    const push = q => { const x = [Math.round(q[0] * 100) / 100, Math.round(q[1] * 100) / 100], u = linea[linea.length - 1]; if (!u || u[0] !== x[0] || u[1] !== x[1]) linea.push(x); };
    R.tramos.forEach(t => t.pts.forEach(push));
    localStorage.setItem(RKEY, JSON.stringify({v: 1, fuente: 'puntos', nombre: (S.nombre || 'Viaje por puntos') + ' · por puntos', origen: CFG.origen, salida: S.salida,
      regreso: iso(addDays(S.salida, R.dias)), dias: R.dias, km: Math.round(R.kmTot + R.kmEU),
      ida: R.FI.f.origen + ' → ' + R.FI.f.puerto, vuelta: R.conVuelta ? R.FV.f.puerto + ' → ' + R.FV.f.origen : 'sin planificar', pasos, linea, hecho: new Date().toISOString()}));
  } catch(e) {}
}
function pintarWeb(){
  const on = usaWeb(); $('pp-web').checked = on;
  $('pp-web-txt').innerHTML = on ? 'El mapa general, el portal y las fichas muestran <strong>este viaje</strong>.'
    : 'Ahora la web muestra el viaje del <a href="' + raiz + 'planificador-clasico/">Planificador clásico</a> (el último viaje que calculaste allí).';
}
function pintarComparar(){
  const el = $('pp-comp'); if (!el) return;
  let C = null; try { C = JSON.parse(localStorage.getItem(CIFRAS) || 'null'); } catch(e) { C = null; }
  if (C && (!R || !R.todos.length)) { el.innerHTML = '<p class="pp-ayuda">Añade puntos a este viaje para compararlo con el del Planificador clásico.</p>'; return; }
  if (!C || !R || !R.bud || !R.todos.length) { el.innerHTML = C ? '' : '<p class="pp-ayuda">Abre el <a href="' + raiz + 'planificador-clasico/">Planificador clásico</a> una vez y aquí verás la comparación.</p>'; return; }
  const yo = {km: R.kmTot + R.kmEU, dias: R.dias, total: R.bud.total};
  const dif = (a, b, fmt) => { const d = a - b; return Math.abs(d) < 0.5 ? '<span class="ig">igual</span>' : `<span class="${d > 0 ? 'mas' : 'menos'}">${d > 0 ? '+' : '−'}${fmt(Math.abs(d))}</span>`; };
  el.innerHTML = `<table class="pp-comp"><thead><tr><th></th><th title="Este viaje">Este</th><th title="Planificador clásico">Clásico</th><th title="Diferencia">Dif.</th></tr></thead><tbody>
    <tr><td>Km</td><td>${num(yo.km)}</td><td>${num(C.km)}</td><td>${dif(yo.km, C.km, num)}</td></tr>
    <tr><td>Días</td><td>${num(yo.dias)}</td><td>${num(C.dias)}</td><td>${dif(yo.dias, C.dias, num)}</td></tr>
    <tr><td>Presupuesto</td><td>${eur(yo.total)}</td><td>${eur(C.total)}</td><td>${dif(yo.total, C.total, eur)}</td></tr></tbody></table>
    <p class="pp-ayuda">Planificador clásico: «${esc(C.nombre || '')}»${C.paises ? ' · ' + C.paises + ' países' : ''}.</p>`;
}

// ------------------------------------------------------------------ mapa
let MAP, CAPA_P, CAPA_SEL, CAPA_RUTA, CAPA_FR, PAISES, ENCUADRE = false;
const COL = ['#1E7A8A', '#C47F17', '#2B6CB0', '#2E7D32', '#8B5A2B', '#673AB7', '#B43A3A', '#5F6B72'];
// Colores por orden de aparición en el viaje: dos países seguidos nunca comparten color
const PALETA = ['#1E7A8A', '#C47F17', '#2E7D32', '#673AB7', '#B43A3A', '#2B6CB0', '#8B5A2B', '#D97B29', '#0F8B6E', '#8E4585', '#5F6B72', '#A0892C'];
const colPais = s => { if (R && R.colores && R.colores[s]) return R.colores[s]; let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0; return COL[h % COL.length]; };
function estiloPaises(){
  if (!PAISES) return;
  const act = new Set(S.paises), cruza = new Set(R ? R.orden : []);
  PAISES.eachLayer(l => {
    const s = l.feature.properties.slug, P0 = PA[s];
    let st = {weight: 1, color: '#8A949A', fillColor: '#ffffff', fillOpacity: .04, dashArray: null};
    if (P0 && P0.cf) st = {...st, fillColor: '#B43A3A', fillOpacity: act.has(s) ? .28 : .16, color: '#B43A3A', dashArray: '3 4'};
    if (act.has(s)) st = {...st, fillColor: P0 && P0.cf ? '#B43A3A' : '#1E7A8A', fillOpacity: P0 && P0.cf ? .3 : .16, color: P0 && P0.cf ? '#B43A3A' : '#1E7A8A', weight: 1.5};
    else if (cruza.has(s)) st = {...st, fillColor: '#D97B29', fillOpacity: .12, color: '#C47F17'};
    if (S.evitar.includes(s)) st = {...st, fillColor: '#2B2F33', fillOpacity: .28, color: '#2B2F33', dashArray: '2 5', weight: 1.5};
    l.setStyle(st);
  });
}
// Ficha completa de cada PDI (la misma que el mapa general): se carga en segundo plano.
let DET = null, DETP = null;
function cargarDet(){
  if (!DETP) DETP = fetch(raiz + 'assets/js/pdi-detalle.json').then(r => r.json()).then(d => { DET = d; return d; }).catch(() => { DET = {}; return DET; });
  return DETP;
}
const det = p => (p && p.propio ? PDET[p.rep || p.id] : (DET && p && DET[p.rep || p.id])) || null;

// ------------------------------------------------------------------ zonas desaconsejadas (FCDO)
// Polígonos [exterior, agujeros…] generados por tools/zonas_riesgo_gen.py. Rojo = todo viaje
// desaconsejado; naranja = solo viajes esenciales. Los países enteros en conflicto van aparte.
// Niveles: rojo (todo viaje desaconsejado), naranja (solo esenciales), guia (guía, agencia o autorización obligatoria)
const ZN = {rojo: {t: 'Zona roja', c: '#B43A3A', f: .22, d: 'todo viaje desaconsejado', r: 3}, naranja: {t: 'Zona naranja', c: '#D97B29', f: .14, d: 'solo viajes esenciales', r: 2},
  guia: {t: 'Guía o autorización obligatoria', c: '#2B6CB0', f: .12, d: 'solo con guía, agencia o autorización', r: 1}};
const zn = z => ZN[z.nivel] || ZN.naranja;
const ZONAS = (CFG.zonas || []).map(z => {
  const polys = z.poly.map(rs => { const ex = rs[0]; let a = 90, b = -90, c = 180, d = -180; ex.forEach(([la, lo]) => { a = Math.min(a, la); b = Math.max(b, la); c = Math.min(c, lo); d = Math.max(d, lo); });
    return {rs, bb: [a, b, c, d]}; });
  return {...z, polys};
});
function enAnillo(la, lo, r){ let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [yi, xi] = r[i], [yj, xj] = r[j]; if ((yi > la) !== (yj > la) && lo < (xj - xi) * (la - yi) / (yj - yi) + xi) c = !c; } return c; }
function zonaDe(la, lo){
  let hit = null;
  for (const z of ZONAS) for (const p of z.polys) {
    const [a, b, c, d] = p.bb; if (la < a || la > b || lo < c || lo > d) continue;
    if (enAnillo(la, lo, p.rs[0]) && !p.rs.slice(1).some(h => enAnillo(la, lo, h))) { if (!hit || zn(z).r > zn(hit).r) hit = z; }
  }
  return hit;
}
const zonaTxt = z => `<strong>${zn(z).t}</strong> (${zn(z).d}, ${esc(z.organismo || 'FCDO')}): ${esc(z.nombre)}`;
function popZona(z, latlng){
  const s = z.pais;
  L.popup({maxWidth: 340}).setLatLng(latlng).setContent(`<div class="pp-pop"><strong style="color:${zn(z).c}">${zn(z).t} · ${esc(nom(s))}</strong>
    <div class="meta">${esc(z.nombre)}</div><div style="font-size:12.5px;line-height:1.4">${esc(z.texto)}</div>
    <div style="font-size:11.5px;color:#5F6B72;margin-top:6px">${esc(z.organismo === 'FCDO' || !z.organismo ? 'FCDO británico' : z.organismo)}, ${esc(z.fecha)}${z.aprox ? ' · límites aproximados' : ''} · <a href="${esc(z.fuente)}" target="_blank" rel="noopener">aviso oficial</a> · <a href="${raiz}paises/${s}/" target="_blank" rel="noopener">ficha</a></div>
    <div class="acc" style="margin-top:8px">${S.paises.includes(s) ? '' : `<button type="button" class="pp-b" data-verpais="${s}" title="Muestra en el mapa los puntos de interés de este país para poder añadirlos">Ver los puntos de ${esc(nom(s))}</button>`}</div></div>`).openOn(MAP);
}

// ------------------------------------------------------------------ puntos propios (creador)
// Los puntos creados con el creador viven en 'a27-pdi-propios'. Cuando uno ya está
// publicado y la web reconstruida, su copia oficial («pais-n») lo sustituye también
// en los viajes guardados.
function cargarPropios(){
  PROPIOS = {}; PDET = {};
  if (!window.A27Creador) return;
  let cambio = false;
  A27Creador.lista().forEach(x => {
    const id = 'propio-' + x.id, of = x.publicado && x.publicado.n ? x.publicado.slug + '-' + x.publicado.n : '';
    if (of && PUNTOS[of]) {
      ['ida', 'vuelta'].forEach(m => { S[m] = S[m].map(y => { if (y === id) { cambio = true; return of; } return y; }); });
      return;
    }
    if (!x.poi) return;
    PROPIOS[id] = {id, propio: true, reg: x.id, pais: x.pais, nombre: x.poi.name, cat: x.poi.cat, prio: x.poi.prio || '', lat: x.lat, lon: x.lon,
      tiempo: x.poi.time || '', dias: isFinite(x.dias) ? x.dias : 0, perro: x.perro || 'sin_dato', clase: x.clase, publicado: !!x.publicado};
    PDET[id] = x.detalle;
  });
  if (cambio) save();
}
function crearEn(latlng){
  CREANDO = false; if ($('pp-crear')) $('pp-crear').setAttribute('aria-pressed', 'false');
  if (MAP) MAP.getContainer().style.cursor = '';
  if (!window.A27Creador) { msg('El creador de puntos no se ha cargado.'); return; }
  MAP.closePopup();
  const s = paisDe(latlng.lat, latlng.lng);
  A27Creador.abrir(latlng.lat, latlng.lng, {pais: s || '', paisNombre: s ? nom(s) : '', raiz, enViaje: true, paisDe, nom, cambio: (reg, guardado) => {
    cargarPropios(); calcular();
    if (guardado && reg && MAP) { const p = punto('propio-' + reg.id); if (p) L.popup({maxWidth: 320, minWidth: 250}).setLatLng([p.lat, p.lon]).setContent(popPunto(p)).openOn(MAP); }
  }});
}
function editarPropio(id){
  const p = punto(id); if (!p || !p.propio || !window.A27Creador) return;
  MAP && MAP.closePopup();
  A27Creador.abrir(p.lat, p.lon, {id: p.reg, pais: p.pais, paisNombre: nom(p.pais), raiz, enViaje: true, paisDe, nom, cambio: reg => {
    if (!reg) { S.ida = S.ida.filter(x => x !== id); S.vuelta = S.vuelta.filter(x => x !== id); save(); }
    cargarPropios(); calcular(); }});
}
function acciones(p){
  const en = S.ida.includes(p.id) ? 'ida' : S.vuelta.includes(p.id) ? 'vuelta' : '';
  const base = p.rep || p.id, L0 = en ? S[en] : [], k = L0.indexOf(p.id);
  const orden = en ? `<span class="pp-otra">Orden en la ${en}: <b>${k + 1}</b> de ${L0.length} <button type="button" class="pp-b" data-mover="-1|${esc(p.id)}"${k <= 0 ? ' disabled' : ''} title="Pasar antes del punto anterior">↑ Antes</button><button type="button" class="pp-b" data-mover="1|${esc(p.id)}"${k >= L0.length - 1 ? ' disabled' : ''} title="Pasar después del punto siguiente">↓ Después</button></span>` : '';
  return en
    ? `<button type="button" class="pp-b big ${en === 'ida' ? 'vuelta' : 'ida'}" data-pp="${en === 'ida' ? 'vuelta' : 'ida'}" data-id="${esc(p.id)}" title="Mueve este punto de la ${en} a la ${en === 'ida' ? 'vuelta' : 'ida'}">Pasar a la ${en === 'ida' ? 'vuelta' : 'ida'}</button><button type="button" class="pp-b big x" data-pp="quitar" data-id="${esc(p.id)}" title="Quita este punto del viaje (sigue en el mapa para volver a añadirlo)">Quitar</button>
       ${orden}<span class="pp-otra" title="Para volver a pasar por este mismo sitio en otro momento del viaje (por ejemplo, a la ida y a la vuelta)">Pasar otra vez: <button type="button" class="pp-b ida" data-rep="ida|${esc(base)}" title="Añade una segunda visita a este sitio en la ida (con 0 días por defecto)">+ Ida</button><button type="button" class="pp-b vuelta" data-rep="vuelta|${esc(base)}" title="Añade una segunda visita a este sitio en la vuelta (con 0 días por defecto)">+ Vuelta</button></span>`
    : `<button type="button" class="pp-b big ida" data-pp="ida" data-id="${esc(p.id)}" title="Añade este punto a la ida, en el hueco donde menos km suma">+ Ida</button><button type="button" class="pp-b big vuelta" data-pp="vuelta" data-id="${esc(p.id)}" title="Añade este punto a la vuelta, en el hueco donde menos km suma">+ Vuelta</button>`;
}
const perroTxt = p => ({si: 'perro: sí', condiciones: 'perro: con condiciones', no: 'perro: no', sin_dato: 'perro: sin dato'}[p.perro] || '');
function popPunto(p){
  const d = det(p), pd = perroTxt(p);
  const loc = p.offroad && window.A27Fotos4x4 ? A27Fotos4x4.locales(p.pais + '-ox' + p.n) : [];
  const img = d && d.img ? `<img src="${esc(/^https?:/.test(d.img) ? d.img : raiz + d.img)}" alt="${esc(p.nombre)}" loading="lazy">` : (loc.length ? `<img src="${esc(loc[0].img)}" alt="${esc(p.nombre)}">` : '');
  const res = d && d.desc ? `<span class="a27-map-summary">${esc(d.desc)}</span>` : (!DET && !p.libre ? '<span class="pp-cargando">Cargando la ficha…</span>' : '');
  const en = S.ida.includes(p.id) ? ' · <b>en la ida</b>' : S.vuelta.includes(p.id) ? ' · <b>en la vuelta</b>' : '';
  const lnk = (renombrable(p.id) ? `<button type="button" class="a27-popup-expand" data-renombrar="${esc(p.id)}" title="Ponle a este punto el nombre que quieras">Cambiar nombre</button>` : '') + (p.libre ? `<button type="button" class="a27-popup-expand" data-crear="${p.lat},${p.lon}" title="Convierte este sitio en un punto propio con nombre, fotos y datos">Crear un punto aquí</button>` : `<button type="button" class="a27-popup-expand" data-ficha="${esc(p.id)}" title="Abre toda la ficha del punto (fotos, enlaces, servicios) sin salir del planificador">Ver ficha ampliada</button>`) +
    (p.propio ? `<button type="button" class="a27-popup-expand" data-editar="${esc(p.id)}" title="Cambia los datos de tu punto o propónlo para publicarlo en la app">Editar o publicar</button>` : '') +
    (p.offroad ? `<button type="button" class="a27-popup-expand" data-foto4="${esc(p.pais)}|ox|${p.n}|${esc(p.nombre)}" data-raiz="${raiz}" title="Añade tus fotos a este sitio 4x4 (se guardan en este navegador)">Añadir fotos</button>` : '') +
    `<a href="https://www.google.com/maps?q=${p.lat},${p.lon}" target="_blank" rel="noopener" title="Abre estas coordenadas en Google Maps (pestaña nueva)">Google Maps</a>`;
  return `<div class="pp-pop">${img}<strong>${esc(p.nombre)}</strong><div class="meta">${esc(nom(p.pais))}${p.cat ? ' · ' + esc(p.cat) : ''}${p.prio ? ' · ' + esc(p.prio) : ''}${p.libre ? '' : ' · ' + num(diasDe(p), 2).replace(/,?0+$/, '') + ' d'}${en}</div>${(() => { const z = zonaDe(p.lat, p.lon); return z ? `<span class="pp-zona ${z.nivel}">${z.nivel === 'guia' ? 'guía o autorización obligatoria' : (z.nivel === 'rojo' ? 'zona roja' : 'zona naranja') + ' · ' + esc(z.organismo || 'FCDO')}</span>` : ''; })()}${p.propio ? `<span class="pp-propio">punto propio · ${p.publicado ? 'publicado, ' : ''}por revisar</span>` : ''}${res}${pd && !p.libre ? `<span class="perro ${p.perro}">${pd}</span>` : ''}<div class="acc">${acciones(p)}</div><div class="lnk">${lnk}</div></div>`;
}
// Popup con la ficha resumida; si los datos aún no han llegado, se completa al llegar.
function conPopup(capa, p){
  const w = Math.max(200, Math.min(320, (MAP ? MAP.getSize().x : 400) - 70));
  capa.bindPopup(() => popPunto(p), {maxWidth: w, minWidth: Math.min(250, w), autoPanPadding: [12, 12]});
  capa.on('click', ev => { if (CREANDO) { L.DomEvent.stop(ev); setTimeout(() => crearEn(ev.latlng), 0); } });
  capa.on('popupopen', e => { if (!DET && !p.libre) cargarDet().then(() => { if (e.popup.isOpen()) e.popup.setContent(popPunto(p)); }); });
  return capa;
}
// Ficha ampliada (fotos, qué se ve, acceso, perro, enlaces) en una ventana encima del planificador.
function abrirFicha(id){
  const p = punto(id); if (!p || p.libre) return;
  cargarDet().then(() => {
    const d = det(p);
    if (!d || typeof a27OpenPoi !== 'function') { msg('No hay ficha ampliada para este punto.'); return; }
    a27OpenPoi(d, raiz, MAP, null);
    const dlg = document.getElementById('a27-map-poi-dialog'); if (!dlg) return;
    dlg.querySelectorAll('.map-poi-actions a').forEach(a => { a.target = '_blank'; a.rel = 'noopener'; });
    const en = S.ida.includes(id) ? 'En tu ida' : S.vuelta.includes(id) ? 'En tu vuelta' : '';
    const bar = document.createElement('div'); bar.className = 'pp-dlg-acc';
    bar.innerHTML = (en ? `<span class="en">${en}</span>` : '') + acciones(p);
    dlg.querySelector('.map-poi-sheet').appendChild(bar);
  });
}
function pintarPuntos(){
  if (!CAPA_P) return;
  CAPA_P.clearLayers();
  const sel = new Set(S.ida.concat(S.vuelta)), act = $('pp-vertodos').checked ? null : new Set(S.paises);
  Object.values(PROPIOS).forEach(p => { if (sel.has(p.id)) return;
    conPopup(L.marker([p.lat, p.lon], {icon: L.divIcon({className: '', html: `<div class="pp-mkp${p.clase === 'log' ? ' log' : ''}">★</div>`, iconSize: [20, 20], iconAnchor: [10, 10]}), zIndexOffset: 200})
      .bindTooltip(esc(p.nombre) + ' · punto propio'), p).addTo(CAPA_P); });
  const v4 = !$('pp-ver4x4') || $('pp-ver4x4').checked;
  Object.values(PUNTOS).forEach(p => {
    if (sel.has(p.id) || (act && !act.has(p.pais))) return;
    if (p.offroad) { if (v4) conPopup(L.marker([p.lat, p.lon], {icon: L.divIcon({className: '', html: '<div class="pp-mk4"></div>', iconSize: [14, 14], iconAnchor: [7, 7]}), zIndexOffset: 100})
      .bindTooltip('<b>' + esc(p.nombre) + '</b><br>' + esc(p.cat), {className: 'a27-tip'}), p).addTo(CAPA_P); return; }
    const imp = /imprescindible/i.test(p.prio);
    // En su propio panel, por encima de las zonas: siempre se pueden tocar
    conPopup(L.circleMarker([p.lat, p.lon], {pane: 'puntos', radius: imp ? 6.5 : 5, color: '#fff', weight: 1.5, fillColor: p.perro === 'no' ? '#8A949A' : '#46535B', fillOpacity: .9})
      .bindTooltip(esc(p.nombre)), p).addTo(CAPA_P);
  });
}
// Marcadores del viaje. Los que caen casi en el mismo sitio (<~400 m) se desplazan un poco
// a la derecha para que se vean todos los números. RESALTE: punto marcado desde la lista.
let SELMK = {}, RESALTE = null, RES_FIJO = null;
const iconoSel = (m, p, i, k, on) => { const t = on ? 32 : 24;
  return L.divIcon({className: '', html: `<div class="pp-mk ${m}${p.libre ? ' libre' : ''}${on ? ' sel' : ''}" style="width:${t}px;height:${t}px">${i}</div>`, iconSize: [t, t], iconAnchor: [t / 2 - k * 22, t / 2]}); };
function pintarSel(){
  CAPA_SEL.clearLayers(); SELMK = {};
  let i = 0; const cas = {};
  [['ida', S.ida], ['vuelta', S.vuelta]].forEach(([m, lista]) => lista.forEach(id => {
    const p = punto(id); if (!p) return; i++;
    const ck = Math.round(p.lat / 0.004) + '|' + Math.round(p.lon / 0.004), k = cas[ck] = (cas[ck] || 0) + 1;
    const mk = L.marker([p.lat, p.lon], {icon: iconoSel(m, p, i, k - 1, false), zIndexOffset: 500});
    mk._a27id = id; mk._a27 = {m, p, i, k: k - 1}; SELMK[id] = mk;
    conPopup(mk.bindTooltip(i + '. ' + esc(p.nombre)), p).addTo(CAPA_SEL);
  }));
  const r = RES_FIJO || RESALTE; RESALTE = null; if (r) resaltar(r, false);
}
function resaltar(id, ir){
  if (RESALTE && SELMK[RESALTE]) { const o = SELMK[RESALTE], a = o._a27; o.setIcon(iconoSel(a.m, a.p, a.i, a.k, false)); o.setZIndexOffset(500); }
  document.querySelectorAll('.pp-it.sel').forEach(li => li.classList.remove('sel'));
  RESALTE = null; const mk = id && SELMK[id]; if (!mk) return;
  const a = mk._a27; mk.setIcon(iconoSel(a.m, a.p, a.i, a.k, true)); mk.setZIndexOffset(3000); RESALTE = id;
  document.querySelectorAll(`.pp-it[data-id="${CSS.escape(id)}"]`).forEach(li => li.classList.add('sel'));
  if (ir) {
    MAP.setView(mk.getLatLng(), Math.max(MAP.getZoom(), 11));
    const r = $('pp-mapa').getBoundingClientRect(); if (r.bottom < 60 || r.top > innerHeight - 60) $('pp-mapa').scrollIntoView({behavior: 'smooth', block: 'center'});
    mk.openTooltip();
  }
}
function pintarRuta(){
  CAPA_RUTA.clearLayers(); CAPA_FR.clearLayers();
  if (!R) return;
  R.tramos.forEach(t => {
    if (t.pts.length < 2 || hav(t.pts[0], t.pts[t.pts.length - 1]) < .5) return;
    const lin = L.polyline(t.pts, {pane: 'rutas', color: t.ilegal ? '#B43A3A' : t.mitad === 'ida' ? '#1E7A8A' : '#C47F17', weight: t.paso ? 3 : 4, opacity: t.paso ? .6 : .85, dashArray: t.real && !t.rodeo && !t.ilegal ? null : '6 7'}).addTo(CAPA_RUTA);
    if (t.ilegal) lin.bindTooltip(`Cruce no válido: entra en ${esc(nom(t.ilegal.pais))} sin puesto fronterizo oficial`, {sticky: true});
    if (t.pista && (!$('pp-verr4') || $('pp-verr4').checked)) { const P = t.pista.pts; L.polyline(P, {pane: 'rutas', color: '#8B5A2B', weight: 5, opacity: .9, dashArray: '2 7', lineCap: 'round'}).bindTooltip(`Pista: ${esc(t.pista.nombre)} · ~${num(t.pista.km)} km`, {sticky: true}).addTo(CAPA_RUTA); }
    else if (t.rodeo) lin.bindTooltip('Sin carretera razonable en el mapa de rutas: línea recta, km estimados', {sticky: true});
  });
  R.seq.filter(w => w.tipo === 'frontera').forEach(w => { const v = vDe(w.f);
    L.marker(w.pos, {icon: L.divIcon({className: '', html: `<div class="pp-fr" style="background:${V_COL[v]}"></div>`, iconSize: [12, 12], iconAnchor: [6, 6]}), zIndexOffset: 300})
      .bindTooltip('Frontera: ' + esc(w.f.nombre) + ' · ' + V_TXT[v] + ' (clic: fuentes)').bindPopup(popFrontera(w.f), {maxWidth: 340, minWidth: 260}).addTo(CAPA_FR); });
  if ($('pp-verfr').checked) FRTODAS.forEach(f => {
    if (R.seq.some(w => w.f === f)) return;
    const v = vDe(f);
    L.circleMarker([f.lat, f.lon], {pane: 'puntos', radius: 5, color: '#fff', weight: 1.5, fillColor: V_COL[v], fillOpacity: 1})
      .bindTooltip(esc(f.nombre) + ' · ' + esc(nom(f.pais)) + ' – ' + esc(nom(f.otro)) + ' · ' + V_TXT[v]).bindPopup(popFrontera(f), {maxWidth: 340, minWidth: 260}).addTo(CAPA_FR);
  });
  const pts = R.conVuelta ? [[R.FI.f, 'Llegada'], [R.FV.f, 'Salida']] : [[R.FI.f, 'Llegada']];
  (R.conVuelta && R.FI.f.id === R.FV.f.id ? [[R.FI.f, 'Llegada y salida']] : pts).forEach(([f, txt]) =>
    L.marker(f.pos, {icon: L.divIcon({className: '', html: '<div class="pp-puerto">⛴</div>', iconSize: [20, 20], iconAnchor: [10, 10]})})
      .bindTooltip(`${txt}: ${esc(f.puerto)} (ferry ${esc(f.origen)})`).addTo(CAPA_FR));
}

// ------------------------------------------------------------------ panel
// Km y días al volante del tramo que llega a un punto (o al ferry, id '@puerto'). Los días se
// pueden escribir a mano: vacío = km ÷ km/día del tramo (el número gris).
function tiempoTramo(id, lg, desde){
  const man = S.tdias[id] != null && S.tdias[id] !== '';
  const tt = `Días al volante desde ${desde}${lg.aprox ? ' (km aproximados)' : ''}. Vacío = km ÷ km/día (${num(lg.auto, 1)} d). Escribe otro número si ese tramo lo haréis en más o menos tiempo, por ejemplo 1 si es un día de tirón.`;
  return `<span class="pp-km">${lg.aprox ? '~' : ''}${num(lg.km)} km · <input type="number" class="pp-td${man ? ' edited' : ''}" min="0.1" step="0.1" data-tdias="${esc(id)}" value="${man ? esc(S.tdias[id]) : ''}" placeholder="${num(lg.auto, 1)}" title="${esc(tt)}" aria-label="Días al volante hasta este punto" autocomplete="off" data-1p-ignore data-lpignore="true"> d al volante</span>`;
}
// Final de la vuelta: tramo al ferry de salida, o aviso de que la vuelta no cuenta todavía
function pintarVuelta(){
  const sel = $('pp-vauto'), fin = $('pp-fin'); if (!sel || !fin) return;
  const hay = S.vuelta.length > 0;
  sel.innerHTML = hay
    ? `<option value="rapida">Último tramo al ferry: el más rápido</option><option value="corta">Último tramo al ferry: el de menos km</option>`
    : `<option value="">Sin vuelta todavía: el viaje acaba en el último punto</option><option value="rapida">Vuelta automática: la más rápida</option><option value="corta">Vuelta automática: la de menos km</option>`;
  sel.value = hay ? (S.vuelta_auto === 'corta' ? 'corta' : 'rapida') : S.vuelta_auto;
  sel.title = hay ? 'Cómo ir del último punto de la vuelta al ferry de salida, sin paradas. «El más rápido»: la carretera que da el servidor de rutas. «El de menos km»: la más corta entre esa y sus alternativas (a veces son la misma).'
    : 'Sin puntos en la vuelta, solo cuenta lo planificado: no se suman km, días ni ferry de regreso. Con «vuelta automática» se calcula la vuelta directa, sin paradas, desde el último punto hasta el ferry de salida, como tramo de paso. Para que proponga paradas, usa «✦ Proponer una vuelta turística».';
  $('pp-fer-vuelta').closest('.pp-row').hidden = !(R && R.conVuelta);
  if (!R || !R.todos.length) { fin.innerHTML = ''; return; }
  if (!R.conVuelta) { const u = R.todos[R.todos.length - 1];
    fin.innerHTML = `<div class="pp-fin-txt"><b>El viaje acaba en ${esc((u.nombre || '').split(' · ')[0])}.</b> La vuelta no está planificada: no se cuentan sus km, días ni el ferry de regreso.</div>`; return; }
  const lg = R.llegaPuerto, desde = R.vuelta.length ? 'el último punto de la vuelta' : 'el último punto de la ida';
  // Países que cruza el tramo al ferry: no tiene paradas, solo carretera
  const cam = R.tramos.filter(x => x.alPuerto).flatMap(x => x.pts), cruza = [];
  for (let i = 0; i < cam.length; i += Math.max(1, Math.floor(cam.length / 300))) { const s = paisDe(cam[i][0], cam[i][1]); if (s && cruza[cruza.length - 1] !== s) cruza.push(s); }
  const cruzaU = cruza.filter((s, i) => cruza.indexOf(s) === i);
  const sinParadas = cruzaU.length && lg.km > 300 ? `<div class="pp-fin-txt">Este tramo va <b>sin paradas</b>${cruzaU.length > 1 ? ' por ' + cruzaU.map(nom).map(esc).join(', ').replace(/, ([^,]*)$/, ' y $1') : ''}: es solo la carretera hasta el ferry. Para ver cosas por el camino, añade puntos al final de la vuelta o pulsa «✦ Proponer una vuelta turística».</div>` : '';
  fin.innerHTML = `<div class="pp-fin-fila"><span class="pp-n pp-fin-n" title="Ferry de salida">⛴</span><span class="pp-t"><strong>${R.autoVuelta ? 'Vuelta automática' : 'Al ferry'}: ${esc(R.FV.f.puerto)}</strong><small>${R.modoVuelta === 'corta' ? 'la de menos km' : 'la más rápida'}<button type="button" class="pp-modo${lg.paso ? ' paso' : ''}" data-modo="@puerto" title="Tramo hasta el ferry: ${lg.paso ? 'de paso, a ' + (S.kmdia_t || 450) + ' km/día. Toca para que sea de visita' : 'de visita, a ' + (S.kmdia || 250) + ' km/día. Toca para que sea de paso'}">${lg.paso ? 'tramo de paso' : 'tramo de visita'}</button>${tiempoTramo('@puerto', lg, desde)}</small></span></div>${sinParadas}`;
}
// «Vuelta turística»: propone puntos de interés destacados cerca del camino de vuelta
// (del último punto al ferry de salida) y los mete en la vuelta, en orden. Luego se editan como cualquier otro.
function vueltaTuristica(){
  if (!R || !R.todos.length) { msg('Añade antes puntos a la ida.'); return; }
  const ini = posDe(R.todos[R.todos.length - 1]), fin = R.FV.f.pos;
  // Camino: la carretera calculada al ferry si ya la hay; si no, la línea recta
  let pts = R.conVuelta ? R.tramos.filter(x => x.alPuerto).flatMap(x => x.pts) : [];
  if (pts.length < 2) pts = [ini, fin];
  const acum = [0]; for (let i = 1; i < pts.length; i++) acum.push(acum[i - 1] + hav(pts[i - 1], pts[i]));
  const largo = acum[acum.length - 1]; if (largo < 30) { msg('El último punto está casi en el puerto: no hay camino de vuelta en el que proponer paradas.'); return; }
  const usados = new Set(S.ida.concat(S.vuelta)), radio = Math.min(60, Math.max(25, largo / 25));
  // Más peso cuanto más destacado: imprescindible > alta / muy recomendable > media / recomendable; UNESCO suma un poco
  const peso = p => { const b = /imprescindible/i.test(p.prio) ? 4 : /^alta$|muy recomendable/i.test(p.prio) ? 3 : /^media$|^recomendable$/i.test(p.prio) ? 2 : 0;
    return b ? b + (/unesco/i.test(p.cat || '') ? 0.5 : 0) : 0; };
  const cand = Object.values(PUNTOS).filter(p => peso(p) && !usados.has(p.id) && !/^4x4|ciudad · servicios/i.test(p.cat || '') && PA[p.pais] && !PA[p.pais].cf && !S.evitar.includes(p.pais)
      && !((z => z && z.nivel === 'rojo')(zonaDe(p.lat, p.lon))))
    .map(p => { let bd = Infinity, bt = 0;
      for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], k = Math.cos(a[0] * Math.PI / 180);
        const ax = a[1] * k, ay = a[0], bx = b[1] * k, by = b[0], px = p.lon * k, py = p.lat, dx = bx - ax, dy = by - ay;
        const u = dx || dy ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy))) : 0;
        const d = Math.hypot(px - (ax + u * dx), py - (ay + u * dy)) * 111.2; if (d < bd) { bd = d; bt = acum[i - 1] + u * hav(a, b); } }
      return {p, d: bd, t: bt}; })
    .filter(x => x.d <= radio && x.t > 15 && x.t < largo - 15);
  if (!cand.length) { msg(`No hay puntos de interés destacados a menos de ${num(radio)} km del camino de vuelta.`); return; }
  // Uno por cada ~200 km de camino como mucho (máx. 8): en cada tramo, el más destacado y más cerca de la ruta
  const n = Math.max(1, Math.min(8, Math.round(largo / 200))), trozo = largo / n, elegidos = [];
  for (let k = 0; k < n; k++) { const en = cand.filter(x => x.t >= k * trozo && x.t < (k + 1) * trozo).sort((a, b) => peso(b.p) - peso(a.p) || a.d - b.d);
    if (en.length) elegidos.push(en[0]); }
  elegidos.sort((a, b) => a.t - b.t);
  S.vuelta = S.vuelta.concat(elegidos.map(x => x.p.id));
  elegidos.forEach(x => { if (!S.paises.includes(x.p.pais)) S.paises.push(x.p.pais); });
  if (!S.vuelta_auto) S.vuelta_auto = 'rapida';
  save(); calcular(); encuadrar();
  msg(`Vuelta turística: ${elegidos.length} punto${elegidos.length === 1 ? '' : 's'} destacado${elegidos.length === 1 ? '' : 's'} a menos de ${num(radio)} km del camino (${elegidos.map(x => esc(x.p.nombre.split(' · ')[0])).join(', ')}). Quita o mueve los que no quieras.`);
}
function filas(m, lista, base){
  return lista.map((id, i) => {
    const p = punto(id); if (!p) return '';
    const d = S.dias[id], f = R && R.fechaPunto[id] != null ? fecha(addDays(S.salida, R.fechaPunto[id] * R.factor)) : '';
    const lg = R && R.llega && R.llega[id], kmT = lg ? tiempoTramo(id, lg, i + base === 0 ? 'el puerto de llegada' : 'el punto anterior') : '';
    const perro = (p.perro === 'no' ? ' · <span style="color:#B43A3A">sin perro</span>' : '') + (p.rep ? ' · <b>otra vez</b>' : '');
    return `<li class="pp-it" data-id="${esc(id)}"><span class="pp-h" title="Arrastra para cambiar el orden o pasarlo a la otra mitad" aria-hidden="true">⠿</span><button type="button" class="pp-n" data-verpt="${esc(id)}" title="Centrar este punto en el mapa y marcarlo">${base + i + 1}</button>
      <span class="pp-t"><span class="pp-nm">${renombrable(id) ? `<button type="button" class="pp-ver pp-ren" data-renombrar="${esc(id)}" title="Toca para cambiar el nombre de este punto">${esc(p.nombre)}<span class="pp-lapiz" aria-hidden="true">✎</span></button>`
        : p.libre ? `<strong title="${esc(p.nombre)}">${esc(p.nombre)}</strong>`
        : `<button type="button" class="pp-ver" data-ficha="${esc(id)}" title="Ver la ficha de ${esc(p.nombre)}">${esc(p.nombre)}</button>${p.propio ? `<button type="button" class="pp-lapiz-b" data-editar="${esc(p.rep || id)}" title="Cambiar el nombre y los datos de tu punto">✎</button>` : ''}`}</span><small>${esc(nom(p.pais))}${f ? ' · ~' + f : ''}${perro}<button type="button" class="pp-modo${S.paso[id] ? ' paso' : ''}" data-modo="${esc(id)}" title="Tramo que llega a este punto: ${S.paso[id] ? 'de paso, a ' + (S.kmdia_t || 450) + ' km/día. Toca para que sea de visita' : 'de visita, a ' + (S.kmdia || 250) + ' km/día. Toca para que sea de paso'}">${S.paso[id] ? 'tramo de paso' : 'tramo de visita'}</button>${kmT}</small></span>
      <span class="pp-a"><input type="number" min="0" step="0.5" value="${d != null && d !== '' ? esc(d) : ''}" placeholder="${num(p.dias, 2).replace(/,?0+$/, '')}" data-dias="${esc(id)}" class="${d != null && d !== '' ? 'edited' : ''}" title="Días que te quedas en este punto. Vacío = los que propone su ficha (el número gris)" aria-label="Días en ${esc(p.nombre)}" autocomplete="off" data-1p-ignore data-lpignore="true">
      <button type="button" class="pp-b pp-recto${S.recto[id] ? ' on' : ''}" data-recto="${esc(id)}" aria-pressed="${S.recto[id] ? 'true' : 'false'}" title="${S.recto[id] ? 'Se llega por pista, en línea recta: toca para volver a buscar carretera' : 'Llegar a este punto por pista, en línea recta, sin buscar carretera (añade «pasar por aquí» para dibujar la pista)'}">〰</button><button type="button" class="pp-b" data-pp="${m === 'ida' ? 'vuelta' : 'ida'}" data-id="${esc(id)}" title="Pasar este punto a la ${m === 'ida' ? 'vuelta' : 'ida'}">${m === 'ida' ? '↓' : '↑'}</button><button type="button" class="pp-b x" data-pp="quitar" data-id="${esc(id)}" title="Quitar este punto del viaje">✕</button></span></li>`;
  }).join('');
}
let ARRASTRE = false, EDITANDO = false;
// Puntos que pone uno mismo («pasar por aquí», búsquedas, inicio y final de rutas 4x4): se pueden renombrar.
// Las segundas visitas renombran el original; los puestos fronterizos llevan su nombre oficial.
function renombrable(id){ let k = id, l = S.libres[k]; if (l && l.ref) { k = l.ref; l = S.libres[k]; }
  return l && !l.fr && !l.ref && typeof l.nombre === 'string' ? k : null; }
function aplicarNombre(k, v){
  const l = S.libres[k]; if (!l) return false; v = String(v == null ? '' : v).replace(/\s+/g, ' ').trim().slice(0, 60);
  if (!v) { msg('El nombre no puede quedar vacío.'); return false; }
  const nuevo = v + ' · ' + nom(l.pais); if (nuevo === l.nombre) return false;
  l.nombre = nuevo; save(); msg(`Punto renombrado: «${esc(v)}».`); return true;
}
function renombrarLibre(id){
  const k = renombrable(id); if (!k) return;
  const base = S.libres[k].nombre.split(' · ')[0];
  const cel = document.querySelector(`.pp-it[data-id="${CSS.escape(id)}"] .pp-nm`);
  if (!cel) {   // aún no está en el viaje (globo de «pasar por aquí»): se pide el nombre y se actualiza el globo
    const v = prompt('Nombre del punto', base); if (v == null) return;
    if (aplicarNombre(k, v) && POP_LIBRE && POP_LIBRE.id === id) POP_LIBRE.popup.setContent(popPunto(punto(id)));
    if (S.ida.includes(id) || S.vuelta.includes(id)) calcular(); return; }
  if (MAP) MAP.closePopup();
  EDITANDO = true;
  cel.innerHTML = `<input type="text" class="pp-ren-in" maxlength="60" value="${esc(base)}" aria-label="Nombre del punto" title="Escribe el nombre y pulsa Intro (Esc para cancelar)" autocomplete="off" data-1p-ignore data-lpignore="true">`;
  const i = cel.querySelector('input'); i.focus(); i.select();
  let hecho = false;
  const fin = ok => { if (hecho) return; hecho = true; EDITANDO = false; if (ok) aplicarNombre(k, i.value); calcular(); };
  i.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); fin(true); } else if (e.key === 'Escape') { e.preventDefault(); fin(false); } });
  i.addEventListener('blur', () => fin(true));
}
function pintar(){
  if (!ARRASTRE && !EDITANDO) { $('pp-lista-ida').innerHTML = filas('ida', S.ida, 0);
    $('pp-lista-vuelta').innerHTML = filas('vuelta', S.vuelta, S.ida.length); }
  $('pp-cnt-ida').textContent = S.ida.length ? S.ida.length + ' puntos' : '';
  $('pp-cnt-vuelta').textContent = S.vuelta.length ? S.vuelta.length + ' puntos' : '';
  $('pp-nombre').textContent = S.nombre || '';
  const fer = sel => CFG.ferris.map(f => `<option value="${f.id}">${esc(f.origen)} ⇄ ${esc(f.puerto)} · ${esc(f.naviera)}</option>`).join('');
  [['pp-fer-ida', 'ida'], ['pp-fer-vuelta', 'vuelta']].forEach(([id, dir]) => {
    const el = $(id), cur = dir === 'ida' ? S.fer_ida : S.fer_vuelta, auto = R ? (dir === 'ida' ? R.FI : R.FV).f : null;
    el.innerHTML = `<option value="">Automática${auto ? ': ' + esc(auto.puerto) + ' (' + esc(auto.origen) + ')' : ''}</option>` + fer();
    el.value = cur || '';
  });
  if (R) {
    $('pp-km').textContent = num(R.kmTot + R.kmEU);
    $('pp-dias').textContent = num(R.dias);
    const ps = [...new Set(R.orden)];
    $('pp-np').textContent = ps.length;
    $('pp-fechas').textContent = R.todos.length ? `Salida ${fecha(addDays(S.salida, 0), true)} · ${R.conVuelta ? 'regreso' : 'fin del plan (sin vuelta)'} ~${fecha(addDays(S.salida, R.dias), true)} · ferry ${R.FI.f.origen} → ${R.FI.f.puerto}${R.conVuelta ? ` y ${R.FV.f.puerto} → ${R.FV.f.origen}` : ''}${R.kmEU ? ' · ' + num(R.kmEU) + ' km por Europa' : ''}` : '';
    const act = new Set(S.paises), totD = Object.values(R.diasPais).reduce((a, b) => a + b, 0) || 1;
    $('pp-tira').innerHTML = ps.map(s => `<i style="width:${(R.diasPais[s] || 0) / totD * 100}%;background:${colPais(s)}" title="${esc(nom(s))}: ~${num(R.diasPais[s] * R.factor, 1)} días"></i>`).join('');
    $('pp-paises').innerHTML = ps.map(s => `<span class="${act.has(s) ? '' : 'fuera'}" style="border-left:4px solid ${colPais(s)}">${esc(nom(s))} · ${num(R.kmPais[s] || 0)} km${R.entradas[s] > 1 ? ' · ' + R.entradas[s] + ' estancias' : ''}</span>`).join('');
    { const n = R.avisos.length, nr = R.avisos.filter(a => a.rojo).length, dt = $('pp-avdet');
      dt.hidden = !n; dt.classList.toggle('rojo', !!nr);
      $('pp-avsum').innerHTML = `⚠ ${n} aviso${n === 1 ? '' : 's'}${nr ? ` · <span class="r">${nr} importante${nr === 1 ? '' : 's'}</span>` : ''}<small style="font-weight:400;color:var(--ink-soft)">${dt.open ? 'ocultar' : 'ver'}</small>`; }
    $('pp-avisos').innerHTML = R.avisos.map((a, i) => a.ir ? `<li class="${a.rojo ? 'rojo' : ''} ir" data-aviso="${i}" role="button" tabindex="0" title="Ver en el mapa">${a.t}<span class="ver">Ver en el mapa ›</span></li>` : `<li class="${a.rojo ? 'rojo' : ''}">${a.t}</li>`).join('');
  }
  $('pp-salida').value = S.salida || CFG.salida; $('pp-kmdia').value = S.kmdia; if ($('pp-kmdiat')) $('pp-kmdiat').value = S.kmdia_t; $('pp-margen').value = S.margen;
  if (MAP) { estiloPaises(); pintarPuntos(); pintarSel(); pintarRuta(); pintar4x4(); }
  pintarKPIs(); pintarTiempo(); pintarPresupuesto(); pintarWeb(); pintarEvitar(); pintarVuelta();
  paintViajes();
}

// ------------------------------------------------------------------ acciones
const posDe = x => x && x.pos ? x.pos : (x ? [x.lat, x.lon] : null);
function coste(ant, p, sig){ return (ant ? hav(ant, p) : 0) + (sig ? hav(p, sig) : 0) - (ant && sig ? hav(ant, sig) : 0); }
function insertar(m, id){
  const lista = m === 'ida' ? S.ida : S.vuelta, p = punto(id), pp = [p.lat, p.lon];
  const ini = m === 'ida' ? (R ? R.FI.f.pos : null) : (S.ida.length ? posDe(punto(S.ida[S.ida.length - 1])) : (R ? R.FI.f.pos : null));
  const fin = m === 'vuelta' ? (R ? R.FV.f.pos : null) : null;
  const pos = lista.map(x => posDe(punto(x)));
  let best = lista.length, bc = Infinity;
  for (let i = 0; i <= lista.length; i++) { const c = coste(i ? pos[i - 1] : ini, pp, i < lista.length ? pos[i] : fin); if (c < bc) { bc = c; best = i; } }
  lista.splice(best, 0, id);
}
function mover(id, destino){
  S.ida = S.ida.filter(x => x !== id); S.vuelta = S.vuelta.filter(x => x !== id);
  if (destino === 'quitar') { if (S.libres[id]) delete S.libres[id]; delete S.dias[id]; delete S.tdias[id]; delete S.paso[id]; delete S.recto[id]; }
  else { const p = punto(id); if (p && p.pais && !S.paises.includes(p.pais) && PA[p.pais]) S.paises.push(p.pais); insertar(destino, id); }
  save(); if (MAP) MAP.closePopup(); calcular();
  const p = punto(id);
  if (destino !== 'quitar' && p) msg(`<b>${esc(p.nombre)}</b> en la ${destino}.`);
}
// Orden más corto para recorrer unos puntos saliendo de «ini» y, si se da, acabando en «fin»
// (vecino más cercano y luego 2-opt). Sin «fin», el último punto queda libre.
// Orden más corto para recorrer unos puntos saliendo de «ini» y, si se da, acabando en «fin».
// Prueba dos arranques (el vecino más cercano y el orden actual), mejora cada uno con 2-opt y
// Or-opt y se queda con el mejor: así reordenar nunca empeora el orden que ya había.
function rutaCorta(ids, ini, fin){
  const P = id => posDe(punto(id)), Pa = id => (punto(id) || {}).pais, CRUCE = 400;
  // Cada cambio de país cuenta como 400 km de más: cruzar una frontera de más es otra entrada (visado,
  // tasas, horas de frontera), así que solo compensa si ahorra de verdad
  const len = o => o.reduce((s, x, i) => s + hav(i ? P(o[i - 1]) : ini, P(x)) + (i && Pa(o[i - 1]) !== Pa(x) ? CRUCE : 0), 0) + (fin ? hav(P(o[o.length - 1]), fin) : 0);
  const vecino = () => { let resto = ids.slice(), r = [], cur = ini, curP = null;
    const d = x => hav(cur, P(x)) + (curP && curP !== Pa(x) ? CRUCE : 0);
    while (resto.length) { resto.sort((a, b) => d(a) - d(b)); const x = resto.shift(); r.push(x); cur = P(x); curP = Pa(x); }
    return r; };
  // Mejora local: 2-opt (dar la vuelta a un trozo) y Or-opt (mover un trozo de 1 a 3 puntos a otro sitio,
  // también al revés), hasta que ningún cambio acorte el trayecto
  const mejora = r => {
    let mej = len(r), cambio = true, v = 0;
    while (cambio && v++ < 60) { cambio = false;
      for (let i = 0; i < r.length - 1; i++) for (let j = i + 1; j < r.length; j++) {
        const t = r.slice(0, i).concat(r.slice(i, j + 1).reverse(), r.slice(j + 1)), l = len(t);
        if (l < mej - 1e-6) { r = t; mej = l; cambio = true; } }
      for (let k = 1; k <= 3 && !cambio; k++) for (let i = 0; i + k <= r.length && !cambio; i++) {
        const seg = r.slice(i, i + k), resto2 = r.slice(0, i).concat(r.slice(i + k));
        for (let j = 0; j <= resto2.length && !cambio; j++) { if (j === i) continue;
          for (const s of k > 1 ? [seg, seg.slice().reverse()] : [seg]) {
            const t = resto2.slice(0, j).concat(s, resto2.slice(j)), l = len(t);
            if (l < mej - 1e-6) { r = t; mej = l; cambio = true; break; } } } }
    }
    return r; };
  const a = mejora(vecino()), b = mejora(ids.slice());
  return len(b) <= len(a) ? b : a;
}
// Dónde empieza cada mitad: la ida, en el puerto de llegada; la vuelta, en el último punto de la ida
const inicioDe = m => m === 'ida' ? R.FI.f.pos : (S.ida.length ? posDe(punto(S.ida[S.ida.length - 1])) : R.FI.f.pos);
function ordenar(m){
  const lista = (m === 'ida' ? S.ida : S.vuelta).slice(); if (lista.length < 3) return;
  const r = rutaCorta(lista, inicioDe(m), m === 'vuelta' && R.conVuelta ? R.FV.f.pos : null);
  if (m === 'ida') S.ida = r; else S.vuelta = r;
  save(); calcular(); msg(`${m === 'ida' ? 'Ida' : 'Vuelta'} ordenada por cercanía.`);
}
function cargarRecorrido(s, recId, m){
  const rec = (PA[s].rec || []).find(r => r.id === recId); if (!rec) return;
  const pts = rec.pts, acum = [0]; for (let i = 1; i < pts.length; i++) acum.push(acum[i - 1] + hav(pts[i - 1], pts[i]));
  const cand = (PORPAIS[s] || []).map(p => {
    let bd = Infinity, bt = 0;
    for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], k = Math.cos(a[0] * Math.PI / 180);
      const ax = a[1] * k, ay = a[0], bx = b[1] * k, by = b[0], px = p.lon * k, py = p.lat, dx = bx - ax, dy = by - ay;
      const t = dx || dy ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy))) : 0;
      const d = Math.hypot(px - (ax + t * dx), py - (ay + t * dy)) * 111.2; if (d < bd) { bd = d; bt = acum[i - 1] + t * hav(a, b); } }
    return {p, d: bd, t: bt}; }).filter(x => x.d <= 20 && !S.ida.includes(x.p.id) && !S.vuelta.includes(x.p.id)).sort((a, b) => a.t - b.t);
  if (!cand.length) { msg('Ningún punto nuevo a menos de 20 km de ese recorrido.'); return; }
  // El recorrido de la ficha da los puntos, no el orden: se ordenan para que el trayecto sea el más
  // corto saliendo del punto anterior de esa mitad (en la vuelta vacía, el último punto de la ida;
  // antes se comparaba con el puerto de salida y el recorrido podía empezar por la otra punta).
  // En la vuelta, además, el recorrido acaba por el lado del ferry de salida, que es hacia donde se sigue.
  const lista = m === 'ida' ? S.ida : S.vuelta;
  const ref = lista.length ? posDe(punto(lista[lista.length - 1])) : inicioDe(m);
  // En la vuelta, lo que sigue es el camino hacia el ferry de salida: el recorrido acaba por el lado que mira hacia él
  const ids = rutaCorta(cand.map(x => x.p.id), ref, m === 'vuelta' && R ? R.FV.f.pos : null);
  lista.push(...ids);
  save(); if (MAP) MAP.closePopup(); calcular();
  msg(`${ids.length} puntos del recorrido ${esc(recId)} de ${esc(nom(s))} añadidos a la ${m}, ordenados para el trayecto más corto desde ${esc((punto(lista[lista.length - ids.length - 1]) || {nombre: m === 'ida' ? 'el puerto' : 'el final de la ida'}).nombre.split(' · ')[0])}. Si quieres reordenar toda la ${m}, usa «Ordenar la ${m} por cercanía».`);
}
function alternarPais(s){
  if (!PA[s] || PA[s].isla) return;
  if (S.paises.includes(s)) return;
  S.paises.push(s); save(); pintar();
  msg(`${esc(nom(s))}: ${(PORPAIS[s] || []).length} puntos de interés en el mapa. Toca uno para añadirlo.`);
}
function popPais(s, latlng){
  const recs = (PA[s].rec || []).map(r => `<div style="margin:5px 0"><div style="font-size:12px;color:#5F6B72">Recorrido ${esc(r.id)} · ${esc(r.l.length > 60 ? r.l.slice(0, 58) + '…' : r.l)}</div><div class="acc"><button type="button" class="pp-b ida" data-rec="${s}|${esc(r.id)}|ida" title="Añade a la ida todos los puntos de interés de este recorrido de la ficha">A la ida</button><button type="button" class="pp-b vuelta" data-rec="${s}|${esc(r.id)}|vuelta" title="Añade a la vuelta todos los puntos de interés de este recorrido de la ficha">A la vuelta</button></div></div>`).join('');
  L.popup({maxWidth: 320}).setLatLng(latlng).setContent(`<div class="pp-pop"><strong>${esc(nom(s))}</strong><div class="meta">${(PORPAIS[s] || []).length} puntos de interés${PA[s].cf ? ' · <b style="color:#B43A3A">país en conflicto</b>' : ''}</div>${recs ? '<div style="font-size:12px;margin-bottom:2px">Atajo: añadir los puntos de un recorrido de la ficha</div>' + recs : ''}<div class="acc" style="margin-top:8px"><button type="button" class="pp-b" data-ocultar="${s}" title="Deja de mostrar los puntos de este país en el mapa (no cambia el viaje)">Ocultar sus puntos</button><button type="button" class="pp-b" data-evitar="${s}" title="${S.evitar.includes(s) ? 'La ruta podrá volver a pasar por este país' : 'La ruta entre puntos no pasará por este país salvo que no haya otro camino'}">${S.evitar.includes(s) ? 'Dejar de evitar' : 'Evitar en la ruta'}</button><a href="${raiz}paises/${s}/" target="_blank" rel="noopener" style="font-size:12px;align-self:center">Ficha del país</a></div></div>`).openOn(MAP);
}
function libre(latlng, nombre){
  const s = paisDe(latlng.lat, latlng.lng);
  if (!s) { msg('Ese punto no cae en ningún país del mapa.'); return; }
  const id = 'libre-' + Date.now().toString(36);
  S.libres[id] = {lat: Math.round(latlng.lat * 1e5) / 1e5, lon: Math.round(latlng.lng * 1e5) / 1e5, pais: s, nombre: nombre ? nombre + ' · ' + nom(s) : 'Paso por aquí · ' + nom(s)};
  const p = punto(id);
  const pop = L.popup({maxWidth: Math.max(200, Math.min(320, MAP.getSize().x - 70)), minWidth: 200}).setLatLng(latlng).setContent(popPunto(p)).openOn(MAP);
  POP_LIBRE = {id, popup: pop};
  MAP.once('popupclose', () => { POP_LIBRE = null; if (S.libres[id] && !S.ida.includes(id) && !S.vuelta.includes(id)) delete S.libres[id]; });
}

// ------------------------------------------------------------------ Mis viajes (aparte del Planificador clásico)
// Modelo: en la página siempre hay UN viaje abierto (S). Si tiene nombre, está en «Mis viajes»
// y cada cambio se guarda solo en él. Si no tiene nombre, es un borrador que solo vive en la
// página hasta que se le pone nombre. Nuevo, Duplicar y Abrir guardan antes el abierto.
function leerV(){ try { return JSON.parse(localStorage.getItem(VKEY) || '{}') || {}; } catch(e) { return {}; } }
function escV(v){ try { localStorage.setItem(VKEY, JSON.stringify(v)); return true; } catch(e) { msg('No cabe más en este navegador: borra algún viaje o GPX.'); return false; } }
const limpiaNombre = n => String(n || '').replace(/\s+/g, ' ').trim().slice(0, 60);
// Nombre libre en «Mis viajes»: «X», «X (2)», «X (3)»…
function nombreLibre(base, V){ V = V || leerV(); base = limpiaNombre(base) || 'Viaje nuevo'; if (!V[base]) return base;
  for (let i = 2; ; i++) { const n = limpiaNombre(base.replace(/ \(\d+\)$/, '')).slice(0, 54) + ` (${i})`; if (!V[n]) return n; } }
const tienePuntos = s => !!(s && ((s.ida || []).length || (s.vuelta || []).length));
const resumen = () => R && R.todos && R.todos.length ? {km: Math.round(R.kmTot + R.kmEU), dias: R.dias} : null;
// El borrador sin nombre con puntos se perdería al cambiar de viaje: pedir confirmación
function puedeDejarBorrador(){
  if (S.nombre || !tienePuntos(S)) return true;
  return confirm('El viaje abierto no tiene nombre y no está en «Mis viajes»: si sigues, sus puntos se pierden.\n\nPara conservarlo, cancela y ponle nombre con «Guardar».');
}
// Pone un viaje en la página (ya normalizado) y lo dibuja
function abrirEstado(nuevo, aviso){
  S = normaliza(nuevo); save(); clearTimeout(T_AUTO); reiniciarHist(); ENCUADRE = false; FORM = null; ULT_GUARDADO = null;
  calcular(); encuadrar(); if (aviso) msg(aviso);
}
// Formulario de nombre, compartido por Guardar / Nuevo / Duplicar / Renombrar
let FORM = null;
const FORMS = {
  guardar:   {ok: 'Guardar',   ph: 'Nombre para este viaje',            tt: 'Guarda el viaje abierto en «Mis viajes» con este nombre. A partir de ahí, cada cambio se guarda solo.'},
  nuevo:     {ok: 'Crear',     ph: 'Nombre del viaje nuevo (opcional)', tt: 'Crea un viaje vacío con este nombre y lo abre. El viaje que tenías abierto se queda guardado tal como estaba.'},
  duplicar:  {ok: 'Duplicar',  ph: 'Nombre de la copia',                tt: 'Hace una copia del viaje abierto con este nombre y pasa a trabajar en la copia. El original no cambia.'},
  renombrar: {ok: 'Renombrar', ph: 'Nombre nuevo',                      tt: 'Cambia el nombre del viaje abierto. No crea ninguna copia.'},
};
function abrirForm(modo){
  FORM = modo; paintViajes();
  const i = $('pp-vnombre');
  i.value = modo === 'duplicar' ? nombreLibre(S.nombre + ' (copia)') : modo === 'renombrar' ? S.nombre : '';
  i.focus(); i.select();
}
function enviarForm(){
  const modo = FORM || (S.nombre ? null : 'guardar'); if (!modo) return;
  const V = leerV(); let n = limpiaNombre($('pp-vnombre').value);
  if (modo === 'nuevo') {
    guardarYa(); if (!puedeDejarBorrador()) return;
    n = nombreLibre(n || 'Viaje nuevo', V);
    const s = VACIO(); s.nombre = n; V[n] = {S: JSON.parse(JSON.stringify(s)), fecha: new Date().toISOString(), r: null};
    if (!escV(V)) return;
    abrirEstado(s, `Viaje «${esc(n)}» creado, vacío. Toca un país en el mapa para empezar a añadir puntos.`); return;
  }
  if (!n) { msg('Escribe un nombre.'); $('pp-vnombre').focus(); return; }
  if (modo === 'renombrar') {
    if (n === S.nombre) { FORM = null; paintViajes(); return; }
    if (V[n]) { msg(`Ya hay un viaje llamado «${esc(n)}». Elige otro nombre.`); return; }
    guardarYa(); const viejo = S.nombre, e = V[viejo]; delete V[viejo]; S.nombre = n;
    V[n] = {S: JSON.parse(JSON.stringify(S)), fecha: new Date().toISOString(), r: (e && e.r) || resumen()};
    if (!escV(V)) { S.nombre = viejo; return; }
    FORM = null; save(); calcular(); msg(`«${esc(viejo)}» se llama ahora «${esc(n)}».`); return;
  }
  // guardar (borrador sin nombre) o duplicar (copia del abierto): las dos dejan abierto el viaje nuevo
  if (V[n]) { msg(`Ya hay un viaje llamado «${esc(n)}». Elige otro nombre o ábrelo desde la lista.`); return; }
  if (modo === 'duplicar') guardarYa();
  const orig = S.nombre; S.nombre = n;
  V[n] = {S: JSON.parse(JSON.stringify(S)), fecha: new Date().toISOString(), r: resumen()};
  if (!escV(V)) { S.nombre = orig; return; }
  FORM = null; save(); calcular();
  msg(modo === 'duplicar' ? `Copia «${esc(n)}» creada: ahora trabajas en ella. «${esc(orig)}» queda como estaba.` : `Viaje «${esc(n)}» guardado. Desde ahora cada cambio se guarda solo.`);
}
function paintViajes(){
  const V = leerV(), n = Object.keys(V).sort((a, b) => (V[b].fecha || '').localeCompare(V[a].fecha || ''));
  const el = $('pp-viajes'), cur = el.value;
  const fch = iso => { const d = new Date(iso); return isNaN(d) ? '' : d.toLocaleDateString('es-ES', {day: 'numeric', month: 'short'}); };
  el.innerHTML = n.length ? n.map(x => `<option value="${esc(x)}">${x === S.nombre ? '● ' : ''}${esc(x)}${V[x].r ? ' · ' + num(V[x].r.km) + ' km · ' + V[x].r.dias + ' días' : (k => k ? ' · ' + k + ' punto' + (k === 1 ? '' : 's') : ' · vacío')(((V[x].S || {}).ida || []).length + ((V[x].S || {}).vuelta || []).length)}${V[x].fecha ? ' · ' + fch(V[x].fecha) : ''}</option>`).join('')
    : '<option value="">Aún no hay viajes guardados</option>';
  el.disabled = !n.length;
  if (n.includes(cur)) el.value = cur; else if (n.includes(S.nombre)) el.value = S.nombre;
  const sel = el.value, esAbierto = !!sel && sel === S.nombre;
  $('pp-cargar').disabled = !sel || esAbierto;
  $('pp-cargar').title = !sel ? 'No hay viajes guardados' : esAbierto ? 'Este es el viaje que ya tienes abierto' : `Abre «${sel}» en el mapa. El viaje abierto ahora se queda guardado tal como está.`;
  $('pp-borrar').disabled = !sel;
  $('pp-borrar').title = sel ? `Borra «${sel}» de «Mis viajes» para siempre (en este navegador)${esAbierto ? '. Es el que tienes abierto: la página se queda con un viaje vacío' : ''}` : 'No hay viajes guardados';
  // Estado del viaje abierto
  const guardado = !!(S.nombre && V[S.nombre]);
  $('pp-vact').innerHTML = guardado
    ? `<span class="lbl">Viaje abierto</span><b>${esc(S.nombre)}</b><small>Cada cambio se guarda solo en «Mis viajes». <span id="pp-vest" style="color:#2E7D32">${ULT_GUARDADO ? '✓ guardado a las ' + ULT_GUARDADO.toLocaleTimeString('es-ES', {hour: '2-digit', minute: '2-digit'}) : ''}</span></small>`
    : `<span class="lbl">Viaje abierto</span><b>Sin nombre</b><small>${tienePuntos(S) ? '<strong style="color:#B43A3A">No está en «Mis viajes».</strong> Ponle nombre y pulsa «Guardar» para no perderlo.' : 'Vacío. Añade puntos y ponle nombre para guardarlo, o abre uno de la lista.'}</small>`;
  $('pp-vact').classList.toggle('borrador', !guardado && tienePuntos(S));
  $('pp-vcopia').disabled = !guardado; $('pp-vrenom').disabled = !guardado;
  $('pp-vcopia').title = guardado ? 'Hace una copia del viaje abierto con otro nombre y pasa a trabajar en la copia. Útil para probar una variante sin tocar el original.' : 'Guarda antes el viaje con un nombre';
  $('pp-vrenom').title = guardado ? 'Cambia el nombre del viaje abierto' : 'Guarda antes el viaje con un nombre';
  // Formulario de nombre: siempre a la vista si el viaje no tiene nombre
  const modo = FORM || (guardado ? null : 'guardar'), f = FORMS[modo];
  $('pp-vform').hidden = !modo;
  if (f) { $('pp-vnombre').placeholder = f.ph; $('pp-vnombre').title = f.tt; $('pp-vok').textContent = f.ok; $('pp-vok').title = f.tt; }
  $('pp-vcancel').hidden = !FORM;
  $('pp-nombre').textContent = S.nombre || '';
}
function cargarViaje(){
  const n = $('pp-viajes').value, V = leerV(); if (!V[n] || n === S.nombre) return;
  guardarYa(); if (!puedeDejarBorrador()) return;
  const s = normaliza(V[n].S); s.nombre = n;
  abrirEstado(s, `Viaje «${esc(n)}» abierto. Los cambios se guardan solos en él.`);
}
function borrarViaje(){
  const n = $('pp-viajes').value, V = leerV(); if (!V[n]) return;
  const abierto = n === S.nombre;
  if (!confirm(`¿Borrar «${n}» de «Mis viajes»? No se puede deshacer${abierto ? '.\n\nEs el viaje que tienes abierto: la página se quedará con un viaje vacío.' : '.'}\n\n(Si quieres una copia de seguridad, cancela y pulsa antes «Descargar copia».)`)) return;
  clearTimeout(T_AUTO); delete V[n]; if (!escV(V)) return;
  if (abierto) abrirEstado(VACIO(), `Viaje «${esc(n)}» borrado. Tienes un viaje vacío abierto.`);
  else { paintViajes(); msg(`Viaje «${esc(n)}» borrado.`); }
}
// Convierte el viaje del Planificador clásico (su último cálculo, 'a27-plan-resumen') en
// un viaje por puntos: en cada país donde se para, los PDI por los que pasa su
// recorrido, en el orden en que la ruta pasa junto a ellos; la ida acaba en el punto
// más alejado del puerto de llegada, como en el mapa general.
function traerPlan(){
  let P = null; try { P = JSON.parse(localStorage.getItem('a27-plan-resumen') || 'null'); } catch(e) {}
  if (!P || !P.linea || P.linea.length < 2) { msg(`Abre antes el <a href="${raiz}planificador-clasico/">Planificador clásico</a> con el viaje que quieras traer (se guarda al calcularlo).`); return; }
  const L0 = P.linea, o = L0[0];
  let k = 0, dm = -1; L0.forEach((q, i) => { const d = hav(o, q); if (d > dm) { dm = d; k = i; } });
  const visita = new Set(P.pasos.filter(x => x.tipo === 'visita').map(x => x.f === 'cabinda' ? 'angola' : x.f));
  // Los recorridos de las fichas pasan por sus PDI: se toman los que coinciden con un vértice
  // de la línea (redondeada a 0,01°, ~1 km), no todos los que quedan cerca de la carretera.
  const D = L0.map((q, i) => ({p: q, i}));
  const elegidos = [];
  visita.forEach(s => (PORPAIS[s] || []).forEach(p => {
    let best = null;
    for (let j = 0; j < D.length; j++) { const q = D[j]; if (Math.abs(q.p[0] - p.lat) > 0.15 || Math.abs(q.p[1] - p.lon) > 0.2) continue;
      const d = hav([p.lat, p.lon], q.p); if (d <= 3 && (!best || d < best.d)) best = {d, i: q.i, j}; }
    if (best) elegidos.push({id: p.id, pais: s, i: best.i, j: best.j});
  }));
  if (!elegidos.length) { msg('No hay puntos de interés junto al recorrido de ese viaje.'); return; }
  guardarYa(); if (!puedeDejarBorrador()) return;
  elegidos.sort((a, b) => a.j - b.j);
  const n = VACIO();
  n.paises = [...visita].filter(s => PA[s]);
  n.ida = elegidos.filter(x => x.i <= k).map(x => x.id); n.vuelta = elegidos.filter(x => x.i > k).map(x => x.id);
  n.salida = P.salida || S.salida; n.kmdia = S.kmdia; n.kmdia_t = S.kmdia_t; n.margen = S.margen; n.evitar = S.evitar.slice();
  // Siempre como viaje nuevo en «Mis viajes»: nunca pisa el que estaba abierto ni otro con el mismo nombre
  const V = leerV(); n.nombre = nombreLibre((P.nombre || 'Planificador clásico').replace(/ \(con cambios\)$/, '') + ' · por puntos', V);
  V[n.nombre] = {S: JSON.parse(JSON.stringify(n)), fecha: new Date().toISOString(), r: null}; if (!escV(V)) return;
  abrirEstado(n, `Traído como viaje nuevo «${esc(n.nombre)}»: ${n.ida.length} puntos a la ida y ${n.vuelta.length} a la vuelta en ${n.paises.length} países. Revisa los días de cada punto.`);
}
function exportar(){
  const propios = window.A27Creador ? A27Creador.lista() : [];
  const blob = new Blob([JSON.stringify({app: 'a27-planificador-puntos', v: 1, viajes: leerV(), actual: S, propios}, null, 1)], {type: 'application/json'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'viajes-africa-2027-' + new Date().toISOString().slice(0, 10) + '.json'; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
function importar(file){
  const rd = new FileReader();
  rd.onload = () => { try { const j = JSON.parse(rd.result); if (j.app !== 'a27-planificador-puntos') throw 0;
    // Cada viaje del archivo entra con su nombre; si ya hay uno igual con otro contenido, como «X (2)».
    const V = leerV(); let nuevos = 0, iguales = 0;
    Object.entries(j.viajes || {}).forEach(([k, v]) => { if (!v || !v.S) return;
      const s = normaliza(v.S), base = limpiaNombre(k) || 'Viaje importado';
      if (V[base] && JSON.stringify(normaliza(V[base].S).ida) === JSON.stringify(s.ida) && JSON.stringify(normaliza(V[base].S).vuelta) === JSON.stringify(s.vuelta)) { iguales++; return; }
      const n = nombreLibre(base, V); s.nombre = n; V[n] = {S: s, fecha: v.fecha || new Date().toISOString(), r: v.r || null}; nuevos++; });
    if (!escV(V)) return;
    if (Array.isArray(j.propios) && j.propios.length) { const ya = new Set((window.A27Creador ? A27Creador.lista() : []).map(x => x.id));
      const todos = (window.A27Creador ? A27Creador.lista() : []).concat(j.propios.filter(x => x && x.id && !ya.has(x.id)));
      try { localStorage.setItem('a27-pdi-propios', JSON.stringify(todos)); } catch(err) {} cargarPropios(); calcular(); }
    paintViajes(); msg(`${nuevos} viaje${nuevos === 1 ? '' : 's'} importado${nuevos === 1 ? '' : 's'}${iguales ? ` (${iguales} ya estaba${iguales === 1 ? '' : 'n'} igual)` : ''}${j.propios && j.propios.length ? ' y ' + j.propios.length + ' puntos propios' : ''}. Ábrelos desde la lista.`); }
    catch(e) { msg('Ese archivo no es una copia de viajes de esta página.'); } };
  rd.readAsText(file);
}
function encuadrar(){
  if (!MAP) return;
  const pts = S.ida.concat(S.vuelta).map(punto).filter(Boolean).map(p => [p.lat, p.lon]);
  if (pts.length > 1) MAP.fitBounds(L.latLngBounds(pts), {padding: [40, 40]});
  else MAP.fitBounds([[-35, -18], [37, 52]]);
}

// ------------------------------------------------------------------ eventos
document.addEventListener('keydown', e => { const vs = e.target.closest && e.target.closest('[data-vsel]'); if (vs && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); vs.click(); } });
document.addEventListener('click', e => {
  const vs = e.target.closest('[data-vsel]');
  if (vs) { VSEL = VSEL === vs.dataset.vsel ? '' : vs.dataset.vsel; try { sessionStorage.setItem('a27-pp-vsel', VSEL); } catch(x) {}
    pintarPresupuesto(); if (VSEL) $('pp-bud-vdet').scrollIntoView({block: 'nearest', behavior: 'smooth'}); return; }
  const b = e.target.closest('[data-pp]');
  if (b) { const dlg = b.closest('dialog'); if (dlg) dlg.close(); mover(b.dataset.id, b.dataset.pp); return; }
  const fi = e.target.closest('[data-ficha]'); if (fi) { abrirFicha(fi.dataset.ficha); return; }
  const cr = e.target.closest('[data-crear]'); if (cr) { const [la, lo] = cr.dataset.crear.split(',').map(Number); crearEn({lat: la, lng: lo}); return; }
  const cm = e.target.closest('[data-cpdmodo]');
  if (cm) { const A = ajustes(); if (cm.dataset.cpdmodo === 'sin') A['cpd.sin'] = 1; else delete A['cpd.sin'];
    try { localStorage.setItem(AJ_KEY, JSON.stringify(A)); } catch(err) {} calcular();
    msg(cm.dataset.cpdmodo === 'sin' ? 'Presupuesto sin CPD: sin carnet ni aval, con los permisos de cada frontera.' : 'Presupuesto con CPD: carnet, aval inmovilizado y lo que cobra cada país con carnet.'); return; }
  const rn = e.target.closest('[data-renombrar]'); if (rn) { e.preventDefault(); renombrarLibre(rn.dataset.renombrar); return; }
  const ed = e.target.closest('[data-editar]'); if (ed) { editarPropio(ed.dataset.editar); return; }
  const fa = e.target.closest('[data-fradd]'); if (fa) { const [m, fid] = fa.dataset.fradd.split('|'), f = FRID[fid]; if (!f) return;
    const id = 'fr-' + fid + '-' + Date.now().toString(36); S.libres[id] = {fr: fid};
    // Va donde el viaje pasa de un país del puesto al otro; si no hay tal cambio, donde menos km suma
    const lista = m === 'ida' ? S.ida : S.vuelta, par = [f.pais, f.otro];
    const pais = i => i < 0 ? (m === 'ida' ? (R ? R.FI.f.pais : null) : (S.ida.length ? (punto(S.ida[S.ida.length - 1]) || {}).pais : null))
      : i >= lista.length ? (m === 'vuelta' && R ? R.FV.f.pais : null) : (punto(lista[i]) || {}).pais;
    let donde = -1;
    for (let i = 0; i <= lista.length && donde < 0; i++) { const x = pais(i - 1), y = pais(i); if (x && y && x !== y && par.includes(x) && par.includes(y)) donde = i; }
    if (donde >= 0) lista.splice(donde, 0, id); else insertar(m, id);
    save(); MAP && MAP.closePopup(); calcular(); msg(`La ${m} cruza ahora por <b>${esc(f.nombre)}</b>. Ponle días si hay que esperar en la frontera.`); return; }
  const vpt = e.target.closest('[data-verpt]'); if (vpt) { const id = vpt.dataset.verpt; if (RES_FIJO === id) { RES_FIJO = null; resaltar(null); } else { RES_FIJO = id; resaltar(id, true); } return; }
  const mv = e.target.closest('[data-mover]'); if (mv) { const [d, id] = mv.dataset.mover.split('|'), m = S.ida.includes(id) ? 'ida' : 'vuelta', L0 = S[m], k = L0.indexOf(id), j = k + (+d);
    if (k < 0 || j < 0 || j >= L0.length) return;
    [L0[k], L0[j]] = [L0[j], L0[k]]; save(); calcular();
    // El popup sigue abierto sobre el punto, para poder moverlo varias posiciones seguidas
    CAPA_SEL.eachLayer(l => { if (l._a27id === id) l.openPopup(); }); return; }
  const rp = e.target.closest('[data-rep]'); if (rp) { const [m, base] = rp.dataset.rep.split('|'), b = punto(base); if (!b) return;
    const id = 'rep-' + Date.now().toString(36); S.libres[id] = {ref: base};
    const dlg = rp.closest('dialog'); if (dlg) dlg.close();
    // Al final de esa mitad (junto al original no tendría sentido): se coloca arrastrando en la lista
    (m === 'ida' ? S.ida : S.vuelta).push(id); save(); MAP && MAP.closePopup(); calcular(); msg(`<b>${esc(b.nombre)}</b> otra vez, al final de la ${m}: arrástralo en la lista a su sitio. Días: 0 (cámbialo si te quedas).`); return; }
  const mo = e.target.closest('[data-modo]'); if (mo) { const id = mo.dataset.modo;
    if (id === '@puerto') S.paso['@puerto'] = !(R && R.llegaPuerto && R.llegaPuerto.paso); else if (S.paso[id]) delete S.paso[id]; else S.paso[id] = true; save(); calcular(); return; }
  if (e.target.closest('#pp-vturis')) { vueltaTuristica(); return; }
  const rc = e.target.closest('[data-recto]'); if (rc) { const id = rc.dataset.recto; if (S.recto[id]) delete S.recto[id]; else S.recto[id] = true; save(); calcular();
    msg(S.recto[id] ? 'Ese tramo va ahora por pista, en línea recta. Para seguir la pista de verdad, añade puntos «pasar por aquí» (clic derecho) y márcalos también con 〰.' : 'Ese tramo vuelve a buscar carretera.'); return; }
  const r4 = e.target.closest('[data-r4]'); if (r4) { const [id, m] = r4.dataset.r4.split('|'); meterRuta(id, m); return; }
  const gq = e.target.closest('[data-gpxq]'); if (gq) { const id = gq.dataset.gpxq;
    if (S.ida.concat(S.vuelta).some(x => S.libres[x] && S.libres[x].r4 === id)) { msg('Ese GPX está en el viaje: quita antes su inicio y su final.'); return; }
    delete GPX[id]; guardaGPX(); MAP && MAP.closePopup(); pintar4x4(); return; }
  const gv = e.target.closest('[data-gpxver]'); if (gv) { const r = ruta4(gv.dataset.gpxver); if (r) { MAP.fitBounds(L.latLngBounds(r.pts), {padding: [30, 30]}); $('pp-mapa').scrollIntoView({behavior: 'smooth', block: 'center'}); } return; }
  const il = e.target.closest('[data-irla]'); if (il) { const [la, lo, nm] = il.dataset.irla.split('|'); irA(+la, +lo, nm); return; }
  if (!e.target.closest('#pp-buscar') && $('pp-buscar-res')) $('pp-buscar-res').hidden = true;
  const ev = e.target.closest('[data-evitar]');
  if (ev) { const s = ev.dataset.evitar; if (S.evitar.includes(s)) S.evitar = S.evitar.filter(x => x !== s);
    else { if (S.ida.concat(S.vuelta).some(id => (punto(id) || {}).pais === s)) { msg(`${esc(nom(s))} tiene puntos en tu viaje: quítalos antes de evitarlo.`); return; } S.evitar.push(s); S.paises = S.paises.filter(x => x !== s); }
    save(); MAP && MAP.closePopup(); calcular(); msg(S.evitar.includes(s) ? `La ruta evitará ${esc(nom(s))} si hay otro camino.` : `${esc(nom(s))} vuelve a estar disponible.`); return; }
  const av = e.target.closest('[data-aviso]'); if (av && !e.target.closest('a')) { irAviso(R && R.avisos[+av.dataset.aviso]); return; }
  const vp = e.target.closest('[data-verpais]'); if (vp) { MAP.closePopup(); alternarPais(vp.dataset.verpais); return; }
  if (e.target.closest('#pp-crear')) { CREANDO = !CREANDO; $('pp-crear').setAttribute('aria-pressed', String(CREANDO)); if (MAP) MAP.getContainer().style.cursor = CREANDO ? 'crosshair' : '';
    if (CREANDO) msg('Toca en el mapa el sitio del punto nuevo.'); return; }
  const r = e.target.closest('[data-rec]'); if (r) { const [s, id, m] = r.dataset.rec.split('|'); cargarRecorrido(s, id, m); return; }
  const o = e.target.closest('[data-ocultar]');
  if (o) { const s = o.dataset.ocultar; const usados = S.ida.concat(S.vuelta).some(id => (punto(id) || {}).pais === s);
    if (usados) { msg(`${esc(nom(s))} tiene puntos en tu viaje: quítalos antes de ocultarlo.`); return; }
    S.paises = S.paises.filter(x => x !== s); save(); MAP.closePopup(); pintar(); return; }
});
document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset && e.target.dataset.aviso != null) { e.preventDefault(); irAviso(R && R.avisos[+e.target.dataset.aviso]); } });
document.addEventListener('change', e => {
  const td = e.target.dataset.tdias;
  if (td) { const v = String(e.target.value).replace(',', '.'); if (v === '' || !(parseFloat(v) > 0)) delete S.tdias[td]; else S.tdias[td] = Math.round(parseFloat(v) * 100) / 100; save(); calcular(); return; }
  if (e.target.id === 'pp-vauto') { S.vuelta_auto = e.target.value; save(); calcular(); return; }
  const d = e.target.dataset.dias;
  if (d) { const v = e.target.value; if (v === '') delete S.dias[d]; else S.dias[d] = v; save(); calcular(); return; }
  if (e.target.id === 'pp-fer-ida') { S.fer_ida = e.target.value; save(); calcular(); }
  if (e.target.id === 'pp-fer-vuelta') { S.fer_vuelta = e.target.value; save(); calcular(); }
  if (e.target.id === 'pp-salida') { S.salida = e.target.value || CFG.salida; save(); calcular(); }
  if (e.target.id === 'pp-kmdia') { S.kmdia = Math.max(50, +e.target.value || 250); save(); calcular(); }
  if (e.target.id === 'pp-kmdiat') { S.kmdia_t = Math.max(50, +e.target.value || 450); save(); calcular(); }
  if (e.target.id === 'pp-margen') { S.margen = Math.max(0, +e.target.value || 0); save(); calcular(); }
  if (e.target.dataset.ajb) {   // casillas sí/no del presupuesto (p. ej. «más de 8 años»)
    const k = e.target.dataset.ajb, v = e.target.checked ? 1 : 0, A = ajustes();
    if (v === +e.target.dataset.def) delete A[k]; else A[k] = v;
    try { localStorage.setItem(AJ_KEY, JSON.stringify(A)); } catch(err) {}
    calcular(); return;
  }
  if (e.target.dataset.aj) {
    const k = e.target.dataset.aj, v = e.target.value, A = ajustes();
    if (v === '' || (e.target.dataset.def !== '' && parseFloat(v) === parseFloat(e.target.dataset.def))) delete A[k]; else A[k] = parseFloat(v);
    try { localStorage.setItem(AJ_KEY, JSON.stringify(A)); } catch(err) {}
    calcular(); return;
  }
  if (e.target.id === 'pp-verfr') pintarRuta();
  if (e.target.id === 'pp-verzonas') { try { localStorage.setItem('a27pp-zonas', e.target.checked ? '1' : '0'); } catch(err) {} pintarZonas(); }
  if (e.target.id === 'pp-evitar-add' && e.target.value) { const s = e.target.value; e.target.value = '';
    if (S.ida.concat(S.vuelta).some(id => (punto(id) || {}).pais === s)) { msg(`${esc(nom(s))} tiene puntos en tu viaje: quítalos antes de evitarlo.`); return; }
    if (!S.evitar.includes(s)) S.evitar.push(s); S.paises = S.paises.filter(x => x !== s); save(); calcular(); return; }
  if (e.target.id === 'pp-web') {
    try { if (e.target.checked) localStorage.setItem(FUENTE, 'puntos'); else { localStorage.setItem(FUENTE, 'planificador'); localStorage.removeItem(RKEY); } } catch(err) {}
    if (e.target.checked) { publicar(R); msg('El mapa general y las fichas usan ahora este viaje.'); } else msg('La web usará el viaje del Planificador clásico en cuanto lo abras.');
    pintarWeb(); return;
  }
  if (e.target.id === 'pp-vertodos' || e.target.id === 'pp-ver4x4' || e.target.id === 'pp-verr4') {
    if (e.target.id !== 'pp-vertodos') try { localStorage.setItem('a27pp-' + e.target.id, e.target.checked ? '1' : '0'); } catch(err) {}
    pintarPuntos(); pintar4x4(); if (e.target.id === 'pp-verr4' && R) pintarRuta(); }
  if (e.target.id === 'pp-gpx-in' && e.target.files.length) { [...e.target.files].forEach(leerGPX); e.target.value = ''; }
  if (e.target.id === 'pp-importar' && e.target.files[0]) { importar(e.target.files[0]); e.target.value = ''; }
});
$('pp-buscar').addEventListener('submit', e => { e.preventDefault(); buscar($('pp-buscar-q').value); });
$('pp-ord-ida').addEventListener('click', () => ordenar('ida'));
$('pp-ord-vuelta').addEventListener('click', () => ordenar('vuelta'));
{ const dt = $('pp-avdet'); try { dt.open = localStorage.getItem('a27pp-avisos-abierto') === '1'; } catch(e) {}
  dt.addEventListener('toggle', () => { try { localStorage.setItem('a27pp-avisos-abierto', dt.open ? '1' : '0'); } catch(e) {}
    const sm = $('pp-avsum').querySelector('small'); if (sm) sm.textContent = dt.open ? 'ocultar' : 'ver'; }); }
$('pp-vform').addEventListener('submit', e => { e.preventDefault(); enviarForm(); });
$('pp-vcancel').addEventListener('click', () => { FORM = null; paintViajes(); });
$('pp-vnombre').addEventListener('keydown', e => { if (e.key === 'Escape' && FORM) { FORM = null; paintViajes(); } });
$('pp-vnuevo').addEventListener('click', () => abrirForm('nuevo'));
$('pp-deshacer').addEventListener('click', deshacer);
$('pp-rehacer').addEventListener('click', rehacer);
// Atajos de teclado (no cuando se escribe en un campo de texto)
document.addEventListener('keydown', e => { if (!(e.metaKey || e.ctrlKey) || e.altKey) return;
  const tg = e.target, campo = tg && (tg.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(tg.tagName)); if (campo) return;
  const k = e.key.toLowerCase();
  if (k === 'z' && !e.shiftKey) { e.preventDefault(); deshacer(); } else if ((k === 'z' && e.shiftKey) || k === 'y') { e.preventDefault(); rehacer(); } });
$('pp-vcopia').addEventListener('click', () => abrirForm('duplicar'));
$('pp-vrenom').addEventListener('click', () => abrirForm('renombrar'));
$('pp-viajes').addEventListener('change', paintViajes);
$('pp-cargar').addEventListener('click', cargarViaje);
$('pp-borrar').addEventListener('click', borrarViaje);
$('pp-exportar').addEventListener('click', exportar);
$('pp-traer').addEventListener('click', traerPlan);
$('pp-xlsx').addEventListener('click', bajarXlsx);
$('pp-csv').addEventListener('click', bajarCsv);
$('pp-reset').addEventListener('click', resetAjustes);
// No perder el último cambio al cerrar la página o pasarla a segundo plano
window.addEventListener('pagehide', guardarYa);
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') guardarYa(); });
// Pasar el ratón por un punto de la lista lo resalta en el mapa; tocar su número lo centra y lo deja marcado
['pp-lista-ida', 'pp-lista-vuelta'].forEach(id => { const ul = $(id);
  ul.addEventListener('mouseover', e => { const li = e.target.closest('.pp-it'); if (li && !ARRASTRE && li.dataset.id !== RESALTE) resaltar(li.dataset.id, false); });
  ul.addEventListener('mouseleave', () => { if (!ARRASTRE && RESALTE !== RES_FIJO) resaltar(RES_FIJO, false); }); });
if (window.Sortable) ['pp-lista-ida', 'pp-lista-vuelta'].forEach(id => Sortable.create($(id), {group: 'pp', handle: '.pp-h', animation: 150,
  forceFallback: true, fallbackTolerance: 3, scroll: true, bubbleScroll: true, scrollSensitivity: 80,
  onStart: () => { ARRASTRE = true; },
  onEnd: () => { ARRASTRE = false; S.ida = [...$('pp-lista-ida').children].map(li => li.dataset.id); S.vuelta = [...$('pp-lista-vuelta').children].map(li => li.dataset.id); save(); calcular(); }}));

window.addEventListener('storage', e => { if (e.key === VKEY) { if (S.nombre && !leerV()[S.nombre]) S.nombre = ''; paintViajes(); }
  if (e.key === 'a27-pdi-propios') cargarPropios(); if (e.key === AJ_KEY || e.key === CIFRAS || e.key === FUENTE || e.key === 'a27-pdi-propios') calcular(); });

// ------------------------------------------------------------------ arranque
function iniciarMapa(){
  if (typeof L === 'undefined' || !$('pp-mapa')) return;
  MAP = L.map('pp-mapa', {zoomSnap: 0.25, scrollWheelZoom: true}).fitBounds([[-35, -18], [37, 52]]);
  // Mapa base a elegir (topográfico, calles, OpenStreetMap o satélite), el mismo que en el resto de mapas de la web
  if (typeof a27Bases === 'function' && typeof a27Leyenda === 'function') a27Leyenda(MAP, null, a27Bases(MAP));   // arriba a la derecha (posición por defecto del control)
  else L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}', {maxZoom: 15, attribution: 'Teselas © Esri'}).addTo(MAP);
  PAISES = L.geoJSON(GEO, {style: () => ({weight: 1, color: '#8A949A', fillOpacity: .04, fillColor: '#fff'}),
    onEachFeature: (f, lay) => { const s = f.properties.slug; if (!PA[s]) return;
      lay.bindTooltip(nom(s) + (PA[s].cf ? ' · en conflicto' : ''), {sticky: true});
      lay.on('click', ev => { if (CREANDO) { L.DomEvent.stop(ev); crearEn(ev.latlng); return; } if (S.paises.includes(s)) popPais(s, ev.latlng); else alternarPais(s); }); }}).addTo(MAP);
  MAP.createPane('zonas').style.zIndex = 405; MAP.createPane('rutas').style.zIndex = 415; MAP.createPane('puntos').style.zIndex = 425;
  try { if ($('pp-verzonas')) $('pp-verzonas').checked = localStorage.getItem('a27pp-zonas') !== '0'; } catch(e) {}
  // Casillas de 4x4 recordadas en este navegador (puntos y rutas por separado)
  ['pp-ver4x4', 'pp-verr4'].forEach(id => { try { if ($(id)) $(id).checked = localStorage.getItem('a27pp-' + id) !== '0'; } catch(e) {} });
  pintarZonas();
  CAPA_RUTA = L.layerGroup().addTo(MAP); CAPA_FR = L.layerGroup().addTo(MAP); CAPA_P = L.layerGroup().addTo(MAP); CAPA_SEL = L.layerGroup().addTo(MAP);
  MAP.on('contextmenu', ev => libre(ev.latlng));
  pintar4x4();
  MAP.on('click', ev => { if (CREANDO) crearEn(ev.latlng); });
  encuadrar();
}
Promise.all([
  fetch(raiz + 'assets/js/planificador-puntos.json').then(r => r.json()),
  fetch(raiz + 'assets/js/africa.geo.json').then(r => r.json()),
]).then(([d, g]) => {
  d.puntos.forEach(p => { PUNTOS[p.id] = p; (PORPAIS[p.pais] = PORPAIS[p.pais] || []).push(p); });
  d.fronteras.filter(f => f.tipo === 'terrestre' && f.otro && f.fiable && f.oficial && ['abierta', 'revisar'].includes(f.estado) && vDe(f) !== 'cerrada').forEach(f => {
    const k = f.pais < f.otro ? f.pais + '|' + f.otro : f.otro + '|' + f.pais; (FRPAR[k] = FRPAR[k] || []).push(f); });
  FRTODAS = d.fronteras.filter(f => f.tipo === 'terrestre' && f.otro);
  FRTODAS.forEach(f => { FRID[f.id] = f; });
  (d.rutas4x4 || []).forEach(r => { R4[r.id] = r; });
  (d.sin_control || []).forEach(([a, b]) => { SINCTRL.add(a + '|' + b); SINCTRL.add(b + '|' + a); });
  const recPts = s => (PA[s] && PA[s].rec || []).flatMap(r => r.pts);
  Object.values(FRPAR).flat().forEach(f => { const q = [f.lat, f.lon]; f.cerca = recPts(f.pais).concat(recPts(f.otro)).some(x => hav(q, x) <= 25); });
  GEO = g; prepGeo(g);
  cargarPropios();
  iniciarMapa(); calcular(); reiniciarHist();
  cargarDet();
  window.__A27_PP = () => R; window.__A27_PP_MAP = () => MAP;
}).catch(e => { msg('No se han podido cargar los datos de puntos: ' + esc(e && e.message || e)); });
})();
