/* África 2027 · Estancias: visados y permisos del vehículo según las fechas del viaje.
   Lo usan el Planificador y el Planificador clásico (mismo cálculo en los dos).

   Entrada: la lista de estancias del viaje en orden, [{s, t0, t1}], con t0 y t1 en
   días desde la salida. Marruecos y el Sáhara Occidental (un solo sello) y Angola
   y Cabinda cuentan juntos.

   · planVisado: la combinación más barata de visados que cubre todas las estancias
     de un país (una entrada, dos, múltiples; validez y días por estancia), y los
     avisos si una estancia pasa de lo permitido.
   · regionales: KAZA UniVisa y East Africa Tourist Visa cuando salen más baratos.
   · importeVeh: lo que paga un vehículo en un país con las reglas de cada permiso
     (por entrada, válido para volver a entrar unos días, por mes, una vez al año). */
(function(){
'use strict';
const ALIAS = {'sahara-occidental': 'marruecos', 'cabinda': 'angola'};
const al = s => ALIAS[s] || s;
const dia = x => Math.floor(x + 1e-9);
const dur = e => dia(e.t1) - dia(e.t0) + 1;            // días naturales que toca la estancia

function estancias(runs){
  const m = [];
  runs.forEach(r => { const s = al(r.s), u = m[m.length - 1];
    if (u && u.s === s) u.t1 = Math.max(u.t1, r.t1); else m.push({s, t0: r.t0, t1: Math.max(r.t0, r.t1)}); });
  const por = {};
  m.forEach((r, i) => { (por[r.s] = por[r.s] || []).push({t0: r.t0, t1: r.t1, d: dur(r), i}); });
  return {runs: m, por};
}

// Días por año natural (yearOf(t) da el año del día t del viaje)
function diasPorAño(est, yearOf){
  const a = {};
  est.forEach(e => { for (let d = dia(e.t0); d <= dia(e.t1); d++) { const y = yearOf(d); a[y] = (a[y] || 0) + 1; } });
  return a;
}

// vz: datos de data_estancias ({libre} u {op}); si no hay, un visado de una entrada por estancia a precioDef
function planVisado(s, vz, est, E, precioDef, yearOf){
  const out = {eur: 0, docs: [], avisos: [], libre: false, nota: vz ? vz.nota || '' : ''};
  if (!est || !est.length) return out;
  if (vz && vz.libre) {
    out.libre = true;
    const L = vz.libre;
    est.forEach(e => { if (e.d > L.dias) out.avisos.push(`una estancia de ${e.d} días supera los ${L.dias} sin visado`); });
    if (L.tope) {
      if (L.tope[1] === 'año') Object.entries(diasPorAño(est, yearOf)).forEach(([y, d]) => { if (d > L.tope[0]) out.avisos.push(`${d} días en ${y}: el máximo es ${L.tope[0]} al año`); });
      else { const tot = est.reduce((t, e) => t + e.d, 0); if (tot > L.tope[0]) out.avisos.push(`${tot} días en total: el máximo es ${L.tope[0]} en 12 meses`); }
    }
    return out;
  }
  let ops = vz && vz.op ? vz.op.filter(o => o.eur != null) : [];
  if (!ops.length) ops = [{n: 'Visado de una entrada', ent: 1, vent: 99999, est: null, eur: precioDef || 0}];
  const n = est.length, best = new Array(n + 1).fill(Infinity), prev = new Array(n + 1);
  best[0] = 0;
  const entreOk = (o, j, i) => {
    if (!o.entre) return true;
    for (let k = est[j].i + 1; k < est[i - 1].i; k++) { const x = E.runs[k].s; if (x !== s && !o.entre.includes(x)) return false; }
    return true;
  };
  for (let i = 1; i <= n; i++) {
    for (let j = 0; j < i; j++) {
      if (best[j] === Infinity) continue;
      const span = dia(est[i - 1].t1) - dia(est[j].t0) + 1;
      ops.forEach(o => {
        if (i - j > o.ent || span > o.vent) return;
        const lim = o.est || o.vent;
        for (let k = j; k < i; k++) if (est[k].d > lim) return;
        if (!entreOk(o, j, i)) return;
        const c = best[j] + o.eur;
        if (c < best[i] - 1e-9) { best[i] = c; prev[i] = {j, o, exceso: false}; }
      });
    }
    // Ninguna modalidad cubre una estancia tan larga: la que más días da, y aviso de prórroga
    if (best[i] === Infinity) {
      const o = ops.slice().sort((a, b) => (b.est || b.vent) - (a.est || a.vent) || a.eur - b.eur)[0];
      best[i] = best[i - 1] + o.eur; prev[i] = {j: i - 1, o, exceso: true};
    }
  }
  const docs = [];
  for (let i = n; i > 0; i = prev[i].j) {
    const p = prev[i];
    docs.unshift({n: p.o.n, eur: p.o.eur, est: i - p.j});
    if (p.exceso) out.avisos.push(`una estancia de ${est[i - 1].d} días supera los ${p.o.est || p.o.vent} que cubre el visado: hay que prorrogarlo en el país`);
  }
  out.eur = best[n]; out.docs = docs;
  // Modalidades sin importe publicado que servirían para no pagar dos veces
  if (vz && vz.op && vz.op.some(o => o.eur == null) && docs.length > 1) {
    const o = vz.op.find(x => x.eur == null && x.ent > 1);
    if (o && dia(est[n - 1].t1) - dia(est[0].t0) + 1 <= o.vent) out.avisos.push(`con un «${o.n}» bastaría uno, pero su importe no está publicado`);
  }
  return out;
}

// Visados conjuntos: se usan solo si abaratan lo que costarían los visados sueltos
function regionales(regs, E, planes, calcula){
  const usados = [];
  (regs || []).forEach(R => {
    const enG = r => R.paises.includes(r.s) || ((R.tolera || []).includes(r.s) && dur(r) <= 1);
    const bloques = [];
    let b = null;
    E.runs.forEach((r, k) => {
      if (!enG(r)) { b = null; return; }
      if (!b || dia(r.t1) - dia(b.t0) + 1 > R.vent) { b = {t0: r.t0, k0: k, k1: k}; bloques.push(b); }
      else b.k1 = k;
    });
    bloques.forEach(bl => {
      const dentro = c => (E.por[c] || []).filter(e => e.i >= bl.k0 && e.i <= bl.k1);
      const paises = R.paises.filter(c => dentro(c).length && planes[c]);
      if (!paises.length) return;
      let ahorro = 0; const nuevos = {};
      paises.forEach(c => { const ex = planes[c].excl || [], resto = (E.por[c] || []).filter(e => (e.i < bl.k0 || e.i > bl.k1) && !ex.includes(e.i));
        nuevos[c] = calcula(c, resto); nuevos[c].excl = ex.concat(dentro(c).map(e => e.i));
        ahorro += planes[c].eur - (planes[c].regEur || 0) - nuevos[c].eur; });
      if (ahorro > R.eur + 0.5) {
        // El visado conjunto se apunta al país donde más ahorra
        const paga = paises.slice().sort((a, b) => (planes[b].eur - nuevos[b].eur) - (planes[a].eur - nuevos[a].eur))[0];
        paises.forEach(c => { const p = nuevos[c], aqui = c === paga;
          p.reg = (planes[c].reg || []).concat(aqui ? [{n: R.n, eur: R.eur, nota: R.nota, fuente: R.fuente}] : []);
          p.cubre = (planes[c].cubre || []).concat([R.n]);
          p.regEur = (planes[c].regEur || 0) + (aqui ? R.eur : 0);
          p.eur += p.regEur;
          planes[c] = p; });
        usados.push({n: R.n, eur: R.eur, paises});
      }
    });
  });
  return usados;
}

// Coste de importación temporal de un vehículo en un país, con las reglas de cada permiso.
// partes: [{k: 'fija'|'con'|'sin'|'sinv', eur}]
function importeVeh(reglas, partes, est, yearOf){
  const R = reglas || {}, out = {eur: 0, pagos: 0, avisos: [], det: []};
  if (!est || !est.length) return out;
  partes.forEach(p => {
    const m = (R.mes || {})[p.k];
    if (!(p.eur > 0) && !m) return;
    const W = (R.reentra || {})[p.k];
    let pagos = 0;
    if (W) { let ini = null; est.forEach(e => { if (ini == null || e.t0 - ini > W) { pagos++; ini = e.t0; } }); }
    else pagos = est.length;
    let eur = (p.eur || 0) * pagos;
    const an = (R.anual || {})[p.k];
    if (an) { const años = new Set(est.map(e => yearOf(dia(e.t0)))).size; eur -= an * Math.max(0, pagos - años); }
    let meses = 0;
    if (m) est.forEach(e => { meses += Math.max(0, Math.ceil(e.d / 30) - 1); });
    eur += (m || 0) * meses;
    out.eur += eur;
    out.pagos = Math.max(out.pagos, pagos);
    if (p.eur > 0 && pagos < est.length) out.det.push(`${pagos} pago${pagos > 1 ? 's' : ''} para ${est.length} entradas (vale para volver a entrar)`);
    if (meses) out.det.push(`${meses} mes${meses > 1 ? 'es' : ''} más de estancia`);
    const lim = (R.dias || {})[p.k];
    if (lim) est.forEach(e => { if (e.d > lim) out.avisos.push(`una estancia de ${e.d} días supera los ${lim} que cubre el permiso: hay que prorrogarlo`); });
  });
  if (R.tope && R.tope[1] === 'año') Object.entries(diasPorAño(est, yearOf)).forEach(([y, d]) => { if (d > R.tope[0]) out.avisos.push(`el vehículo pasa ${d} días en ${y}: el máximo es ${R.tope[0]} al año`); });
  return out;
}

window.A27Est = {ALIAS, al, estancias, planVisado, regionales, importeVeh, dur};
})();
