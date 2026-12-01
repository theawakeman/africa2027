# -*- coding: utf-8 -*-
"""Static site generator for África 2027 (PWA, offline-first)."""
import json
import re
import datetime
import subprocess
import sys
from pathlib import Path

from site_common import (SITE, MYMAPS, esc, attr, gmaps, page, table, callout,
                         bullets, st_pill, SITE_CSS, MODAL_JS, MODAL_HTML, FICHA_FIELDS, offline_box, rich)
from admin_panel import render_admin, ADMIN_CSS
from enlaza_fuentes import enlazar_fuentes
from presupuesto_page import render_presupuesto


def destinos_conocidos():
    """Dominio -> página concreta, para que una mención suelta no caiga en la portada.

    Se alimenta de las URL del permiso del perro ya verificadas una a una.
    """
    from urllib.parse import urlparse
    from data_perro_contactos import CONTACTOS
    out = {}
    for v in CONTACTOS.values():
        u = v.get("url")
        if not u or v.get("url_generica"):
            continue
        host = urlparse(u).netloc.lower()
        out.setdefault(host, u)
        out.setdefault(host[4:] if host.startswith("www.") else "www." + host, u)
    return out
import data_senegal
import data_mauritania
from data_countries import C, GROUP_LABELS, REGION, REGION_LABELS, REGIONES
from recorridos import etiqueta as etiqueta_recorrido, descripcion as descripcion_recorrido, subtitulo as subtitulo_neutro

VERSION = datetime.datetime.now().strftime("%Y%m%d-%H%M")


def huella(ruta, n=10):
    """Huella corta del contenido (sirve de ?v= y para que el PWA solo baje lo que cambia)."""
    import hashlib
    return hashlib.sha1(Path(ruta).read_bytes()).hexdigest()[:n]
TODAY = "12 de septiembre de 2026"
SITE_URL = "https://theawakeman.github.io/africa2027/"

FULL = {"senegal": data_senegal.get_data(), "mauritania": data_mauritania.get_data()}
# dynamically add researched country modules (data_<slug>.py exporting get_data())
import importlib
for _slug in ["marruecos", "sahara-occidental", "guinea", "sierra-leona", "liberia", "costa-de-marfil",
              "ghana", "togo", "benin", "nigeria", "camerun", "gabon", "congo", "rd-congo", "angola",
              "namibia", "sudafrica", "mozambique", "malaui", "tanzania", "kenia", "etiopia", "sudan", "egipto",
              "gambia", "lesoto", "esuatini", "zimbabue", "botsuana", "zambia", "uganda", "ruanda", "yibuti",
              "madagascar", "tunez", "mali", "guinea-bisau", "argelia", "libia", "burkina-faso", "niger", "chad", "rca", "sudan-del-sur", "eritrea", "somalia", "guinea-ecuatorial", "cabo-verde", "santo-tome", "comoras", "seychelles", "mauricio", "burundi"]:
    try:
        _m = importlib.import_module("data_" + _slug.replace("-", "_"))
        FULL[_slug] = _m.get_data()
    except ModuleNotFoundError:
        pass

# ---- PDIs editables desde el panel (/admin/): si existe content/pois/<slug>.json,
# esa lista sustituye a los POIs calculados por el módulo Python del país.
# El panel de edición solo toca estos JSON; el resto de la ficha (historia, chips,
# secciones, logística, fuentes...) se sigue definiendo en data_<pais>.py.
POIS_DIR = SITE / "content" / "pois"
for _slug, _d in FULL.items():
    _pf = POIS_DIR / f"{_slug}.json"
    if _pf.exists():
        _d["pois"] = json.loads(_pf.read_text(encoding="utf-8"))

# ---- 4x4 y offroad: content/offroad/<slug>.json (puntos y rutas con fuentes, investigados
# por países; ver audit/ESTADO.md). Capa aparte en fichas, mapa general y Planificador.
OFFROAD_DIR = SITE / "content" / "offroad"
for _slug, _d in FULL.items():
    _of = OFFROAD_DIR / f"{_slug}.json"
    _d["offroad"] = json.loads(_of.read_text(encoding="utf-8")) if _of.exists() else {"puntos": [], "rutas": []}

OFF_TIPO = {"dunas": "Dunas", "pista": "Pista 4x4", "paso": "Paso técnico", "oasis": "Oasis o bivac", "repostaje": "Repostaje"}
OFF_GUIA = {"no": "sin guía", "recomendado": "guía recomendado", "obligatorio": "guía obligatorio", "autorización": "autorización previa"}
OFF_PERRO = {"si": "sí", "condiciones": "con condiciones", "no": "no", "sin_dato": "sin dato"}
OFF_COLOR, OFF_RUTA, OFF_MAL = "#D4A017", "#9C6B00", "#B43A3A"


def wikiloc_pais(slug):
    """Listado público de rutas 4x4 de Wikiloc para el país (solo enlace)."""
    en = {"marruecos": "morocco", "sahara-occidental": "western-sahara", "mauritania": "mauritania", "tunez": "tunisia",
          "argelia": "algeria", "senegal": "senegal", "namibia": "namibia", "botsuana": "botswana", "sudafrica": "south-africa",
          "kenia": "kenya", "tanzania": "tanzania", "zambia": "zambia", "mozambique": "mozambique", "angola": "angola",
          "egipto": "egypt", "libia": "libya", "mali": "mali", "niger": "niger", "chad": "chad", "etiopia": "ethiopia",
          "uganda": "uganda", "malaui": "malawi", "zimbabue": "zimbabwe", "lesoto": "lesotho", "esuatini": "eswatini",
          "camerun": "cameroon", "gabon": "gabon", "ghana": "ghana", "nigeria": "nigeria", "madagascar": "madagascar"}.get(slug)
    return f"https://www.wikiloc.com/trails/offroading/{en}" if en else ""


def off_fotos(x):
    """Fotos de un punto o ruta 4x4 (añadidas desde la web con «Añadir fotos»)."""
    out = []
    for f in (x.get("photos") or []):
        if not isinstance(f, dict) or not f.get("img"):
            continue
        if f.get("auto"):
            # Foto de Wikimedia Commons tomada cerca del punto: se avisa de que es «de la zona»
            km = str(f.get("km", "?")).replace(".", ",")
            f = {**f, "caption": (f.get("caption") or "").rstrip(". ") + f" · foto de la zona, a {km} km"}
        out.append(f)
    return out


def off_detalle(slug, x, ruta=False):
    """Punto o ruta 4x4 en el formato de la ficha ampliada del mapa (a27PoiDetail)."""
    links = [{"label": f.get("titulo") or "fuente", "url": f["url"]} for f in x.get("fuentes", []) if str(f.get("url", "")).startswith("http")]
    if x.get("wikiloc"):
        links.insert(0, {"label": "Rutas de la zona en Wikiloc", "url": x["wikiloc"]})
    lat, lon = (x["puntos"][0] if ruta else (x["lat"], x["lon"]))
    extra = []
    if ruta:
        extra.append(f"{x.get('desde', '')} → {x.get('hasta', '')} · ~{x.get('km', '?')} km · {x.get('dias', '?')} días · {x.get('estado', '')}")
        if x.get("firme"): extra.append("Firme: " + x["firme"])
    return {"type": "offroad", "name": x["name"], "lat": round(lat, 5), "lon": round(lon, 5),
            "cat": "Ruta 4x4" if ruta else OFF_TIPO.get(x.get("tipo"), "4x4"),
            "prio": x.get("dificultad", ""), "time": OFF_GUIA.get(x.get("guia"), x.get("guia", "")),
            "desc": " ".join(extra + [x.get("desc", "")]).strip(),
            "dog": OFF_PERRO.get(x.get("perro"), "sin dato"),
            "dogcls": {"si": "ok", "condiciones": "warn", "no": "bad"}.get(x.get("perro"), "na"),
            "dog_note": x.get("perro_nota", ""),
            "visit": {"access": x.get("acceso", "") or x.get("firme", ""), "when": x.get("epoca", ""),
                      "fuel": x.get("autonomia", ""), "skip": x.get("riesgos", ""),
                      "guide": OFF_GUIA.get(x.get("guia"), x.get("guia", ""))},
            "links": links, "photos": off_fotos(x), "img": (off_fotos(x)[0]["img"] if off_fotos(x) else ""),
            "ficha": f"paises/{slug}/#{'rx' if ruta else 'ox'}-{x['n']}"}


# ---- Resto de la ficha editable desde el panel (/admin/): si existe
# content/ficha/<slug>.json, cada clave presente ahí sustituye a la calculada
# por data_<pais>.py (hero, chips, historia, logística, fuentes, secciones...).
FICHA_DIR = SITE / "content" / "ficha"
for _slug, _d in FULL.items():
    _ff = FICHA_DIR / f"{_slug}.json"
    if _ff.exists():
        _overrides = json.loads(_ff.read_text(encoding="utf-8"))
        for _k in FICHA_FIELDS:
            if _k in _overrides:
                _d[_k] = _overrides[_k]

# ---------------------------------------------------------------- map assets
MAP_JS = r"""
function a27Color(t){
  const m = {verde:'#2E7D32', turquesa:'#1E7A8A', marron:'#8B5A2B', naranja:'#D97B29',
             morado:'#673AB7', azul:'#2B6CB0', gris:'#666666', ambar:'#C47F17'};
  return m[t] || '#C47F17';
}
function a27CatStyle(p){
  if (p.type === 'hospital')  return {color:'#B43A3A', label:'Hospitales'};
  if (p.type === 'consular')  return {color:'#673AB7', label:'Consulados'};
  if (p.type === 'frontera')  return {color:'#5F6B72', label:'Fronteras'};
  if (p.type === 'agua')      return {color:'#1E88C7', label:'Agua de servicio'};
  if (p.type === 'combustible') return {color:'#B8560D', label:'Combustible'};
  if (p.type === 'servicio')  return {color:'#2B6CB0', label:'Servicios'};
  if (p.type === 'offroad')   return {color:'#D4A017', label:'4x4 y offroad'};
  return {color:a27Color(p.color), label:'Puntos de interés'};
}
function a27Esc(value){
  const chars = {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'};
  return String(value == null ? '' : value).replace(/[&<>"']/g, c => chars[c]);
}
function a27MapSrc(value, root){
  const src = String(value || '');
  return /^https?:\/\//.test(src) ? src : root + src;
}
function a27MapHref(value, root){
  const href = String(value || '');
  return href.startsWith('#') || /^https?:\/\//.test(href) ? href : root + href;
}
function a27PoiPhotos(p){
  const photos = Array.isArray(p.photos) ? p.photos.filter(photo => photo && photo.img) : [];
  if (photos.length) return photos;
  return p.img ? [{img:p.img, credit:p.credit || '', source:p.source || '', caption:p.name || ''}] : [];
}
function a27DetailGallery(p, root){
  const photos = a27PoiPhotos(p);
  if (!photos.length) return '<div class="map-poi-noimg">Sin fotografía exacta verificada todavía</div>';
  const slides = photos.map((photo, index) => {
    const source = /^https?:\/\//.test(String(photo.source || ''))
      ? ' · <a href="' + a27Esc(photo.source) + '" target="_blank" rel="noopener">fuente</a>' : '';
    const caption = photo.caption || p.name || ('Vista ' + (index + 1));
    return '<figure' + (index ? ' hidden' : '') + '><img src="' + a27Esc(a27MapSrc(photo.img, root)) +
      '" alt="' + a27Esc(caption) + '"><figcaption>' + a27Esc(caption) +
      (photo.credit ? ' · ' + a27Esc(photo.credit) : '') + source + '</figcaption></figure>';
  }).join('');
  const controls = photos.length > 1
    ? '<button class="prev" data-map-move="-1" type="button" aria-label="Fotografía anterior"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>' +
      '<button class="next" data-map-move="1" type="button" aria-label="Fotografía siguiente"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button>' +
      '<span class="map-poi-gallery-count" aria-live="polite">1 / ' + photos.length + '</span>' : '';
  return '<div class="map-poi-gallery" data-index="0" tabindex="0">' + slides + controls + '</div>';
}
function a27GalleryMove(gallery, step){
  const slides = gallery.querySelectorAll('figure');
  if (slides.length < 2) return;
  let index = (Number(gallery.dataset.index || 0) + step + slides.length) % slides.length;
  gallery.dataset.index = String(index);
  slides.forEach((slide, i) => { slide.hidden = i !== index; });
  const count = gallery.querySelector('.map-poi-gallery-count');
  if (count) count.textContent = (index + 1) + ' / ' + slides.length;
}
function a27PoiDetail(p, root){
  const labels = {why:'Por qué ir', see:'Qué se ve', access:'Acceso real', when:'Cuándo', guide:'Guía y permisos', fuel:'Autonomía', skip:'Cuándo descartarlo'};
  const visit = p.visit && typeof p.visit === 'object' ? p.visit : {};
  const decision = Object.keys(labels).filter(key => visit[key]).map(key =>
    '<div><dt>' + labels[key] + '</dt><dd>' + a27Esc(visit[key]) + '</dd></div>').join('');
  const links = (Array.isArray(p.links) ? p.links : []).filter(link => link && /^https?:\/\//.test(String(link.url || '')))
    .map(link => '<a href="' + a27Esc(link.url) + '" target="_blank" rel="noopener">' +
      a27Esc(link.label || 'Información del lugar') + '</a>').join(' · ');
  const ficha = p.ficha ? '<a class="btn ghost" href="' + a27Esc(a27MapHref(p.ficha, root)) + '">Abrir página del país</a>' : '';
  return '<button class="map-poi-close" type="button" aria-label="Cerrar y volver al mapa">×</button>' +
    a27DetailGallery(p, root) + '<div class="map-poi-body"><h2 id="a27-map-poi-title">' + a27Esc(p.name) + '</h2>' +
    '<div class="poi-tags"><span class="prio">' + a27Esc(p.prio || '') + '</span><span class="cat">' +
    a27Esc(p.cat || '') + '</span>' + (p.time ? '<span class="time">' + a27Esc(p.time) + '</span>' : '') + '</div>' +
    (p.dog ? '<div><span class="st ' + a27Esc(p.dogcls || '') + '">perro: ' + a27Esc(p.dog) + '</span></div>' : '') +
    '<p class="map-poi-description">' + a27Esc(p.desc || '') + '</p>' +
    (decision ? '<dl class="poi-decision">' + decision + '</dl>' : '') +
    (p.dog_note ? '<p class="dognote"><strong>Perro:</strong> ' + a27Esc(p.dog_note) + '</p>' : '') +
    (links ? '<div class="poi-links"><strong>Enlaces útiles:</strong> ' + links + '</div>' : '') +
    '<div class="map-poi-actions">' + ficha + '<a class="btn ghost" href="https://www.google.com/maps?q=' +
    encodeURIComponent(p.lat + ',' + p.lon) + '" target="_blank" rel="noopener">Google Maps</a></div></div>';
}
function a27OpenPoi(p, root, map, marker){
  let dialog = document.getElementById('a27-map-poi-dialog');
  if (!dialog) {
    dialog = document.createElement('dialog');
    dialog.id = 'a27-map-poi-dialog';
    dialog.className = 'map-poi-modal';
    dialog.setAttribute('aria-labelledby', 'a27-map-poi-title');
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
    document.body.appendChild(dialog);
  }
  const scrollX = window.scrollX;
  const scrollY = window.scrollY;
  dialog.innerHTML = '<article class="map-poi-sheet">' + a27PoiDetail(p, root) + '</article>';
  dialog.querySelector('.map-poi-close').addEventListener('click', () => dialog.close());
  dialog.querySelectorAll('[data-map-move]').forEach(button => button.addEventListener('click', event => {
    event.preventDefault();
    a27GalleryMove(button.closest('.map-poi-gallery'), Number(button.dataset.mapMove));
  }));
  const gallery = dialog.querySelector('.map-poi-gallery');
  if (gallery) {
    gallery.addEventListener('keydown', event => {
      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
      event.preventDefault();
      a27GalleryMove(gallery, event.key === 'ArrowRight' ? 1 : -1);
    });
    let touchX = null;
    gallery.addEventListener('touchstart', event => { if (event.touches.length === 1) touchX = event.touches[0].clientX; }, {passive:true});
    gallery.addEventListener('touchend', event => {
      if (touchX == null || !event.changedTouches.length) return;
      const dx = event.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 45) a27GalleryMove(gallery, dx < 0 ? 1 : -1);
      touchX = null;
    }, {passive:true});
  }
  dialog.addEventListener('close', () => {
    window.scrollTo(scrollX, scrollY);
    map.invalidateSize({pan:false});
    if (marker && marker._path && marker._path.focus) marker._path.focus();
  }, {once:true});
  map.closePopup();
  dialog.showModal();
}
function a27Corto(t, n){
  t = String(t || ''); const i = t.indexOf('. ');
  if (i > 30 && i < n) return t.slice(0, i + 1);
  return t.length <= n ? t : t.slice(0, t.lastIndexOf(' ', n)) + '…';
}
function a27Popup(p, root){
  if (p.type === 'offroad') {
    let o = p.img ? '<img src="'+a27Esc(a27MapSrc(p.img, root))+'" alt="'+a27Esc(p.name || '')+'">' : '';
    o += '<strong class="a27-popup-title">'+a27Esc(p.name)+'</strong>';
    o += '<span class="a27-popup-meta">'+a27Esc([p.cat, p.prio, p.time].filter(Boolean).join(' · '))+'</span>';
    o += '<span class="a27-map-summary">'+a27Esc(a27Corto(p.desc, 150))+'</span>';
    if (p.dog) o += '<span class="st '+a27Esc(p.dogcls)+'">perro: '+a27Esc(p.dog)+'</span>';
    return o + '<div class="a27-popup-actions"><button type="button" class="a27-popup-expand">Ver ficha ampliada</button>' +
      '<a href="https://www.google.com/maps?q='+p.lat+','+p.lon+'" target="_blank" rel="noopener">Google Maps</a></div>';
  }
  let h = '';
  if (p.img) h += '<img src="'+a27Esc(a27MapSrc(p.img, root))+'" alt="'+a27Esc(p.name || '')+'">';
  h += '<strong class="a27-popup-title">'+a27Esc(p.name)+'</strong>';
  if (p.cat) h += '<span class="a27-popup-meta">'+a27Esc((p.prio ? p.prio+' · ' : '')+p.cat)+'</span>';
  if (p.desc) h += '<span class="a27-map-summary">'+a27Esc(p.desc)+'</span>';
  if (p.dog) h += '<span class="st '+a27Esc(p.dogcls)+'">perro: '+a27Esc(p.dog)+'</span>';
  if (p.info) h += '<span>'+a27Esc(p.info)+'</span>';
  h += '<div class="a27-popup-actions">';
  if (p.type === 'poi' || p.type === 'offroad') h += '<button type="button" class="a27-popup-expand">Ver ficha ampliada</button>';
  else if (p.ficha) h += '<a href="'+a27Esc(a27MapHref(p.ficha, root))+'">Ver en la ficha</a>';
  if (p.source) h += '<a href="'+a27Esc(p.source)+'" target="_blank" rel="noopener">Fuente del punto</a>';
  h += '<a href="https://www.google.com/maps?q='+p.lat+','+p.lon+'" target="_blank" rel="noopener">Google Maps</a></div>';
  return h;
}
function a27StylePopup(popup){
  if (!popup) return;
  const theme = getComputedStyle(document.documentElement);
  const value = name => theme.getPropertyValue(name).trim();
  const wrapper = popup.querySelector('.leaflet-popup-content-wrapper');
  const tip = popup.querySelector('.leaflet-popup-tip');
  if (wrapper) {
    wrapper.style.setProperty('background', value('--surface'), 'important');
    wrapper.style.setProperty('color', value('--ink'), 'important');
    wrapper.style.setProperty('border-color', value('--line'));
  }
  if (tip) tip.style.setProperty('background', value('--surface'), 'important');
}
// Mapas base: se elige en el control de capas y se recuerda en este navegador para todos los mapas.
// «Calles» y «OpenStreetMap» muestran muchas más poblaciones que el topográfico.
function a27Bases(map){
  const esri = s => 'https://server.arcgisonline.com/ArcGIS/rest/services/' + s + '/MapServer/tile/{z}/{y}/{x}';
  const aE = 'Teselas &copy; <a href="https://www.esri.com/">Esri</a> &middot; Esri, HERE, Garmin, USGS, NGA y colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
  const bases = {
    'Topográfico (relieve)': L.tileLayer(esri('World_Topo_Map'), {maxZoom: 17, attribution: aE}),
    'Calles (más poblaciones)': L.tileLayer(esri('World_Street_Map'), {maxZoom: 17, attribution: aE}),
    'OpenStreetMap (más pueblos y pistas)': L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 18,
      attribution: '&copy; colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}),
    'Satélite con nombres': L.layerGroup([L.tileLayer(esri('World_Imagery'), {maxZoom: 17, attribution: 'Imágenes &copy; <a href="https://www.esri.com/">Esri</a>, Maxar, Earthstar Geographics'}),
      L.tileLayer(esri('Reference/World_Boundaries_and_Places'), {maxZoom: 17})]),
  };
  let n = null; try { n = localStorage.getItem('a27-mapa-base'); } catch(e) {}
  (bases[n] || bases['Topográfico (relieve)']).addTo(map);
  map.on('baselayerchange', e => { try { localStorage.setItem('a27-mapa-base', e.name); } catch(err) {} });
  return bases;
}
// Leyenda de capas plegada en un icono: se abre y se cierra con un clic en el icono,
// y también se cierra al tocar el mapa. No se despliega sola al pasar el ratón.
function a27Leyenda(map, groups, bases){
  const lc = L.control.layers(bases || null, groups || null, {collapsed: true}).addTo(map);
  const cont = lc.getContainer();
  const btn = cont.querySelector('.leaflet-control-layers-toggle');
  L.DomEvent.off(cont, 'mouseenter mouseleave');   // nada de abrirse al pasar por encima
  if (btn) {
    L.DomEvent.off(btn, 'click');                  // el clic propio de Leaflet solo abre; aquí alterna
    btn.setAttribute('title', bases ? 'Mapa base y capas' : 'Capas del mapa');
    btn.setAttribute('aria-label', 'Mostrar u ocultar las capas del mapa');
    L.DomEvent.on(btn, 'click', function(e){
      L.DomEvent.stop(e);
      if (cont.classList.contains('leaflet-control-layers-expanded')) lc.collapse(); else lc.expand();
    });
  }
  const lista = cont.querySelector(bases ? '.leaflet-control-layers-base' : '.leaflet-control-layers-overlays');
  if (lista) {
    const cab = L.DomUtil.create('div', 'a27-leyenda-cab');
    cab.innerHTML = '<span>' + (bases ? 'Mapa base' : 'Capas') + '</span><button type="button" class="a27-leyenda-x" aria-label="Cerrar las capas">&times;</button>';
    lista.parentNode.insertBefore(cab, lista);
    L.DomEvent.on(cab.querySelector('.a27-leyenda-x'), 'click', function(e){ L.DomEvent.stop(e); lc.collapse(); });
  }
  const ov = cont.querySelector('.leaflet-control-layers-overlays');
  if (bases && groups && ov) { const sub = L.DomUtil.create('div', 'a27-leyenda-sub'); sub.textContent = 'Capas';
    sub.style.cssText = 'font:700 11px/1.4 Archivo,sans-serif;letter-spacing:.1em;text-transform:uppercase;opacity:.7;margin:6px 0 2px'; ov.parentNode.insertBefore(sub, ov); }
  return lc;
}
function a27Map(elId, cfg){
  const el = document.getElementById(elId);
  if (!el || typeof L === 'undefined') return null;
  const map = L.map(elId, {scrollWheelZoom: cfg.wheel !== false}).setView(cfg.center, cfg.zoom);
  const bases = a27Bases(map);
  const groups = {};
  // Capas encendidas al cargar: todas, salvo que cfg.defaultOn diga cuáles.
  const on = cfg.defaultOn ? new Set(cfg.defaultOn) : null;
  // Viaje calculado en el Planificador (mismo navegador): se dibuja como «Tu viaje».
  let viaje = null;
  if (cfg.viaje) {
    try { viaje = JSON.parse(localStorage.getItem('a27-ruta-resumen') || 'null'); } catch(e) { viaje = null; }
    if (!viaje || !viaje.linea || viaje.linea.length < 2) viaje = null;
    if (viaje && on && !cfg.viajeIdaVuelta) on.add('Tu viaje');
  }
  function group(label){
    if (!groups[label]) {
      groups[label] = L.layerGroup();
      if (!on || on.has(label)) groups[label].addTo(map);
    }
    return groups[label];
  }
  // Orden fijo de la leyenda (las capas no listadas van después, por orden de aparición).
  (cfg.groupOrder || []).forEach(label => { if (!groups[label]) groups[label] = null; });
  const quitar = new Set();
  if (viaje && cfg.viajeIdaVuelta) {
    // Mapa general: la ida y la vuelta pasan a ser las del viaje del Planificador.
    // Se parte en el punto más alejado del puerto de llegada a África.
    const [lIda, lVuelta] = cfg.viajeIdaVuelta, o = viaje.linea[0];
    let k = 0, dmax = -1;
    viaje.linea.forEach((q, i) => { const d = (q[0] - o[0]) ** 2 + ((q[1] - o[1]) * Math.cos(o[0] * Math.PI / 180)) ** 2; if (d > dmax) { dmax = d; k = i; } });
    const tip = a27Esc(viaje.nombre || 'Tu viaje');
    L.polyline(viaje.linea.slice(0, k + 1), {color: '#1E7A8A', weight: 4, opacity: .9}).bindTooltip(tip + ' · ida', {sticky: true}).addTo(group(lIda));
    L.polyline(viaje.linea.slice(k), {color: '#C47F17', weight: 4, opacity: .9}).bindTooltip(tip + ' · vuelta', {sticky: true}).addTo(group(lVuelta));
    quitar.add(lIda); quitar.add(lVuelta);
  } else if (viaje) {
    const pv = L.polyline(viaje.linea, {color: '#B43A3A', weight: 5, opacity: .75});
    pv.bindTooltip('Tu viaje · ' + a27Esc(viaje.nombre || '') + (viaje.salida ? ' · salida ' + a27Esc(viaje.salida) : ''), {sticky: true});
    pv.addTo(group('Tu viaje'));
  }
  (cfg.lines || []).filter(li => !quitar.has(li.label)).forEach(li => {
    const pl = L.polyline(li.pts, {color: li.color, weight: li.dash ? 3 : 4, dashArray: li.dash ? '8 8' : null, opacity:.85});
    if (li.title) pl.bindTooltip(a27Esc(li.title).replace(/\n/g, '<br>'), {sticky: true, className: 'a27-tip'});
    pl.addTo(group(li.label || 'Corredor'));
  });
  (cfg.points || []).forEach(p => {
    const s = a27CatStyle(p);
    const mk = L.circleMarker([p.lat, p.lon], {radius: 8, color: p.type === 'offroad' ? '#5C4300' : '#fff', weight:2, fillColor:s.color, fillOpacity:.95});
    mk.bindPopup(a27Popup(p, cfg.root), {maxWidth: 320});
    mk.on('popupopen', function(){
      const popup = mk.getPopup() && mk.getPopup().getElement();
      a27StylePopup(popup);
      const button = popup && popup.querySelector('.a27-popup-expand');
      if (button) button.addEventListener('click', () => a27OpenPoi(p, cfg.root, map, mk), {once:true});
    });
    mk.addTo(group(s.label));
  });
  Object.keys(groups).forEach(k => { if (groups[k] === null) delete groups[k]; });
  a27Leyenda(map, Object.keys(groups).length > 1 ? groups : null, bases);
  const all = (cfg.points || []).map(p => [p.lat, p.lon]);
  (cfg.lines || []).forEach(li => li.pts.forEach(pt => all.push(pt)));
  if (cfg.fit !== false && all.length) map.fitBounds(L.latLngBounds(all), {padding: [34, 34]});
  return map;
}
"""

def isrc(root, p):
    return p if str(p).startswith("http") else root + p

def dog_cls(dog):
    s = (dog or "").lower()
    if "prohibido" in s and "pendiente" not in s: return "st-red"
    if "pendiente" in s or not s: return "st-grey"
    if "autorización" in s: return "st-amber"
    return "st-green"

def color_key(c):
    return {"turquesa":"turquesa","verde":"verde","marrón":"marron","naranja":"naranja",
            "morado":"morado","azul":"azul","gris":"gris"}.get(c, "ambar")

def cat_type(cat):
    c = cat.lower()
    if "hospital" in c: return "hospital"
    if "consular" in c: return "consular"
    if "frontera" in c: return "frontera"
    if "agua" in c or "potable" in c: return "agua"
    if "combustible" in c or "gasolinera" in c or "carburante" in c or "gasóleo" in c or "diésel" in c or "diesel" in c or "fuel" in c: return "combustible"
    return "servicio"

def poi_photos(p):
    """Fotografías verificadas del PDI, con compatibilidad para el formato antiguo."""
    photos = p.get("photos")
    if isinstance(photos, list):
        return [x for x in photos if isinstance(x, dict) and x.get("img")]
    if p.get("img"):
        return [{"img": p["img"], "credit": p.get("credit", ""),
                 "source": p.get("source", ""), "caption": ""}]
    return []

def poi_primary_img(p):
    photos = poi_photos(p)
    return photos[0]["img"] if photos else ""

CAROUSEL_JS = r"""
<script>
(function(){
  function move(carousel, step){
    const slides = carousel.querySelectorAll('figure');
    if (!slides.length) return;
    let index = Number(carousel.dataset.index || 0);
    index = (index + step + slides.length) % slides.length;
    carousel.dataset.index = String(index);
    carousel.querySelector('.poi-carousel-track').style.transform = 'translateX(-' + (index * 100) + '%)';
    const count = carousel.querySelector('.poi-carousel-count');
    if (count) count.textContent = (index + 1) + ' / ' + slides.length;
    slides.forEach((slide, i) => slide.setAttribute('aria-hidden', i === index ? 'false' : 'true'));
  }
  document.addEventListener('click', function(event){
    const button = event.target.closest('.poi-carousel button');
    if (!button) return;
    event.preventDefault();
    event.stopPropagation();
    move(button.closest('.poi-carousel'), Number(button.dataset.move));
  });
  document.addEventListener('keydown', function(event){
    const carousel = event.target.closest && event.target.closest('.poi-carousel');
    if (!carousel || (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight')) return;
    event.preventDefault();
    event.stopPropagation();
    move(carousel, event.key === 'ArrowRight' ? 1 : -1);
  });
  let touchStart = null;
  document.addEventListener('touchstart', function(event){
    const carousel = event.target.closest && event.target.closest('.poi-carousel');
    if (carousel && event.touches.length === 1) touchStart = {x:event.touches[0].clientX, carousel:carousel};
  }, {passive:true});
  document.addEventListener('touchend', function(event){
    if (!touchStart || !event.changedTouches.length) return;
    const dx = event.changedTouches[0].clientX - touchStart.x;
    if (Math.abs(dx) > 45) move(touchStart.carousel, dx < 0 ? 1 : -1);
    touchStart = null;
  }, {passive:true});
})();
</script>"""

def map_points(d, with_ficha=True):
    pts = []
    for p in d["pois"]:
        pts.append({"type":"poi","name":p["name"],"lat":round(p["lat"],5),"lon":round(p["lon"],5),
                    "cat":p["cat"],"prio":p["prio"],"time":p.get("time", ""),
                    # La tarjeta del país y el mapa comparten, sin recortes ni copias,
                    # el mismo resumen y la misma primera fotografía verificada.
                    "desc":p["desc"],"img":poi_primary_img(p),"photos":poi_photos(p),
                    "dog":p["dog"],"dogcls":dog_cls(p["dog"]),"color":color_key(p["color"]),
                    "dog_note":p.get("dog_note", ""),
                    "visit":p.get("visit", {}) if isinstance(p.get("visit"), dict) else {},
                    "links":[link for link in p.get("links", []) if isinstance(link, dict)],
                    "ficha": f"paises/{d['slug']}/#poi-{p['n']}" if with_ficha else None})
    for lg in d["logistics"]:
        point_type = cat_type(lg["cat"])
        pts.append({"type":point_type,"name":lg["name"],"lat":round(lg["lat"],5),"lon":round(lg["lon"],5),
                    "cat":lg["cat"],"info":lg["info"],
                    "source":lg.get("source", ""),
                    "ficha": f"paises/{d['slug']}/#{'agua-combustible' if point_type == 'agua' else 'logistica'}" if with_ficha else None})
    for x in d.get("offroad", {}).get("puntos", []):
        q = off_detalle(d["slug"], x)
        q["info"] = f"{q['cat']} · {q['prio']} · {q['time']}"
        if not with_ficha:
            q["ficha"] = f"#ox-{x['n']}"
        pts.append(q)
    return pts


def off_lineas(d, with_ficha=True):
    """Rutas 4x4 del país como líneas (trazado aproximado por puntos de paso)."""
    out = []
    for r in d.get("offroad", {}).get("rutas", []):
        mal = r.get("estado") == "desaconsejada"
        out.append({"label": "Rutas 4x4", "color": OFF_MAL if mal else OFF_RUTA, "dash": True,
                    "title": f"{r['name']}\n~{r.get('km', '?')} km · {r.get('dificultad', '')}" + (" · desaconsejada" if mal else ""),
                    "pts": [[round(a, 5), round(b, 5)] for a, b in r["puntos"]]})
    return out

def map_lines(d):
    lines = []
    if d.get("corridor"):
        lines.append({"label":etiqueta_recorrido(d["slug"], "corridor", d.get("corridor_label",""), "A"),"color":"#1E7A8A","pts":[[round(a,5),round(b,5)] for a,b in d["corridor"]]})
    if d.get("corridor_alt"):
        lines.append({"label":etiqueta_recorrido(d["slug"], "corridor_alt", d.get("corridor_alt_label",""), "B"),"color":"#C47F17","dash":True,"pts":[[round(a,5),round(b,5)] for a,b in d["corridor_alt"]]})
    for extra in d.get("extra_corridors", []):
        if not isinstance(extra, dict) or not extra.get("pts"):
            continue
        lines.append({
            "label": "Ramal · " + (descripcion_recorrido(d["slug"], "extra", extra.get("label", "")) or "sin nombre"),
            "color": extra.get("color", "#5F6B72"),
            "dash": bool(extra.get("dash", True)),
            "pts": [[round(a, 5), round(b, 5)] for a, b in extra["pts"]],
        })
    return lines


# ---------------------------------------------------------------- mapa general
# Papel de cada corredor de país en el mapa general. En las fichas cada país
# conserva sus propias etiquetas; aquí se agrupan en cuatro capas para que la
# leyenda no tenga un ramal por país:
#   bajada      → «Ruta · ida»      · encendida
#   subida      → «Ruta · vuelta»   · encendida
# Sin viaje calculado se ven los corredores de la ruta planificada; con viaje,
# map.js los sustituye por la ida y la vuelta del viaje del Planificador.
#   variante    → «Variantes por país»            · apagada
#   alternativa → «Ramales y alternativas»        · apagada
# (papel del corredor principal, papel del corredor alternativo)
MAPA_GENERAL_ROLES = {
    "marruecos": ("bajada", "variante"), "sahara-occidental": ("bajada", "subida"),
    "mauritania": ("bajada", "variante"), "senegal": ("bajada", "variante"),
    "gambia": ("subida", "variante"), "guinea": ("bajada", "subida"),
    "costa-de-marfil": ("bajada", "subida"), "ghana": ("bajada", "subida"),
    "togo": ("bajada", "subida"), "benin": ("bajada", "subida"), "nigeria": ("bajada", "subida"),
    "camerun": ("bajada", "subida"), "congo": ("bajada", "subida"), "rd-congo": ("bajada", "subida"),
    "angola": ("bajada", "subida"), "zambia": ("bajada", "variante"),
    "tanzania": ("bajada", "subida"),   # «Subida por el interior (Zambia→Kenia)» es la ida; «Bajada por la costa» la vuelta
    "kenia": ("bajada", "subida"), "mozambique": ("subida", "variante"), "zimbabue": ("subida", "variante"),
    "botsuana": ("subida", "variante"), "sudafrica": ("subida", "subida"), "namibia": ("subida", "variante"),
}
# Ya no hay ruta fija: todos los recorridos de las fichas van a una sola capa,
# apagada por defecto. «Ruta · ida» y «Ruta · vuelta» solo existen si hay un viaje
# calculado en el Planificador (las dibuja map.js).
MAPA_GENERAL_CAPAS = {
    "bajada":      ("Recorridos por país",         "#5F6B72", True),
    "subida":      ("Recorridos por país",         "#5F6B72", True),
    "variante":    ("Recorridos por país",         "#5F6B72", True),
    "alternativa": ("Recorridos por país",         "#5F6B72", True),
}
# Capas encendidas al abrir cualquier mapa: el viaje, los puntos de interés y las fronteras.
# El resto (recorridos de la ficha, variantes, hospitales, consulados, agua, combustible…) se enciende desde la leyenda.
MAPA_FICHA_ON = ["Tu viaje", "Puntos de interés", "Fronteras"]
MAPA_GENERAL_ON = ["Ruta · ida", "Ruta · vuelta", "Puntos de interés", "Fronteras"]
MAPA_GENERAL_ORDEN = ["Ruta · ida", "Ruta · vuelta", "Puntos de interés", "4x4 y offroad", "Rutas 4x4",
                      "Recorridos por país", "Fronteras", "Hospitales",
                      "Consulados", "Agua de servicio", "Combustible", "Servicios"]


def map_lines_general(d):
    """Corredores de un país agrupados en las capas del mapa general."""
    roles = MAPA_GENERAL_ROLES.get(d["slug"], ("alternativa", "alternativa"))
    lines = []
    for key, role in (("corridor", roles[0]), ("corridor_alt", roles[1])):
        if not d.get(key):
            continue
        label, color, dash = MAPA_GENERAL_CAPAS[role]
        lines.append({"label": label, "color": color, "dash": dash,
                      "title": f"{d['name']} · " + etiqueta_recorrido(d["slug"], key, d.get(key + "_label", ""), "A" if key == "corridor" else "B"),
                      "pts": [[round(a, 5), round(b, 5)] for a, b in d[key]]})
    for extra in d.get("extra_corridors", []):
        if not isinstance(extra, dict) or not extra.get("pts"):
            continue
        role = extra.get("role", "alternativa")
        if role not in MAPA_GENERAL_CAPAS:
            role = "alternativa"
        label, color, dash = MAPA_GENERAL_CAPAS[role]
        lines.append({"label": label, "color": color, "dash": dash,
                      "title": f"{d['name']} · Ramal · " + (descripcion_recorrido(d["slug"], "extra", extra.get("label", "")) or "sin nombre"),
                      "pts": [[round(a, 5), round(b, 5)] for a, b in extra["pts"]]})
    return lines

# ---------------------------------------------------------------- nav helper
def navbar(root, items, brand_suffix=""):
    links = "".join(f'<a href="{u}">{esc(t)}</a>' for t, u in items)
    suf = f'<span class="brand" style="padding-left:0">· {esc(brand_suffix)}</span>' if brand_suffix else ""
    return f'<nav class="nav"><a class="brand" href="{root}">ÁFRICA 2027</a>{suf}{links}</nav>'

TOP_NAV = [("Planificador", "{root}planificador/"), ("Mapa", "{root}mapa/"), ("Documentación", "{root}documentacion/"),
           ("Visados", "{root}visados/"), ("CPD", "{root}cpd/"), ("El perro", "{root}perro/"),
           ("Países", "{root}#paises")]

def top_nav(root, extra=""):
    items = [(t, u.format(root=root)) for t, u in TOP_NAV]
    return navbar(root, items, extra)

# ---------------------------------------------------------------- full ficha
VIAJE_CHIPS = {"EN TU VIAJE": "en", "FECHAS": "fechas", "FRONTERAS": "fronteras"}


def chips_html(facts):
    """Cabecera de 14 campos; los tres primeros los completa viaje.js con el plan activo."""
    out = ""
    for l, v in facts:
        k = VIAJE_CHIPS.get(l)
        dv = f' data-viaje="{k}"' if k else ""
        out += f'<div class="chip" title="{attr(v)}"{dv}><span class="chip-label">{esc(l)}</span><b>{esc(v)}</b></div>'
    return out


def render_ficha(d):
    from data_cabeceras import construir as construir_cabecera
    root = "../../"
    slug = d["slug"]
    grupo_plan = next((grupo for s, _, grupo, *_ in C if s == slug), "")
    sec_nav = [("Resumen", "#resumen")]
    if d.get("historia_resumen"):
        sec_nav += [("Historia", "#historia"), ("Mapa", "#mapa"), ("Ruta", "#ruta")]
    else:
        sec_nav += [("Ruta", "#ruta"), ("Mapa", "#mapa")]
    sec_nav += [("Agua/Comb.", "#agua-combustible"), ("PDIs", "#pois"),
               ("Fotos", "#fotos"), ("Emergencias", "#logistica"), ("Fronteras", "#fronteras"),
               ("Perro", "#perro"), ("Fuentes", "#fuentes")]
    nav = navbar(root, [("Planificador", root + "planificador/"), ("Mapa general", root + "mapa/"), ("Visados", root + "visados/"),
                        ("Documentación", root + "documentacion/")] +
                 sec_nav, d["name"])

    fallback_row = next(((seguridad, frontera, visado, cpd, perro, nota)
                         for s, _, _, _, seguridad, frontera, visado, cpd, perro, nota in C
                         if s == slug), ("", "", "", "", "", ""))
    fallback = dict(zip(("seguridad", "frontera", "visado", "cpd", "perro", "nota"), fallback_row))
    facts = construir_cabecera(slug, grupo_plan, data=d, fallback=fallback)
    chips = chips_html(facts)

    sub = subtitulo_neutro(d.get("sub", ""))
    sub_html = f'<p class="sub">{esc(sub)}</p>' if sub else ""
    verif_badge = ('<span class="badge b-ok verif-badge">✓ Ficha verificada</span>' if d.get("verificado")
                   else '<span class="badge b-draft verif-badge">Ficha borrador — pendiente de verificar</span>')
    hero = f"""
<header class="hero">
  <img class="bg" src="{isrc(root, d['hero_img'])}" alt="{attr(d['name'])}">
  <div class="veil"></div>
  <div class="photo-credit">{esc(d['hero_credit'])}</div>
  <div class="inner">
    <div class="kicker">FICHA DE PAÍS · REVISIÓN {esc(d['revision']).upper()}</div>
    {verif_badge}
    <h1>{esc(d['name'])}</h1>
    {sub_html}
  </div>
</header>
<div class="chips country-facts" data-pais="{slug}">{chips}</div>"""

    body = [hero, f'<main><p class="notice">{rich(d["notice"])} <a href="{MYMAPS}" target="_blank" rel="noopener">Abrir el My Maps África 2027</a></p>']

    n_sec = 0
    def sec(sid, title, inner):
        nonlocal n_sec
        n_sec += 1
        return f'<section id="{sid}"><h2>{n_sec} · {esc(title)}</h2>{inner}</section>'

    # --- interactive map section ---
    cfg = {"center": d["center"], "zoom": d["zoom"], "root": root,
           "points": map_points(d, with_ficha=False), "lines": map_lines(d) + off_lineas(d), "viaje": True,
           "defaultOn": MAPA_FICHA_ON}
    for p in cfg["points"]:
        if p["type"] == "poi":
            n = next(x["n"] for x in d["pois"] if x["name"] == p["name"])
            p["ficha"] = f"#poi-{n}"
        elif p["type"] == "agua":
            p["ficha"] = "#agua-combustible"
        else:
            p["ficha"] = "#logistica"
    map_html = (
        f'<div class="callout viaje-ruta" data-viaje-ruta hidden></div>'
        f'<div id="fichamap" class="mapbox"></div>'
        f'<p class="figcap">Al abrirse se ven tu viaje, los puntos de interés y las fronteras; los recorridos, ramales, hospitales, consulados, agua y combustible se activan desde la leyenda. Mapa de planificación (OpenStreetMap); navegar con OsmAnd/Google Maps y GPX validado. Sin conexión se muestran los puntos sobre las zonas ya visitadas.</p>'
        f'<script>var A27_FICHA = {json.dumps(cfg, ensure_ascii=False)};</script>'
    )
    # El mapa ocupa siempre el punto 3. En las fichas con historia queda justo
    # debajo de ella; en la única ficha sin historia, después de sus dos
    # primeros apartados. El contenido y comportamiento del mapa no cambian.
    map_inserted = False
    has_history = any(sid == "historia" for sid, _title, _inner in d["custom_sections"])
    for sid, title, inner in d["custom_sections"]:
        body.append(sec(sid, title, inner))
        insert_here = sid == "historia" if has_history else n_sec == 2
        if insert_here:
            body.append(sec("mapa", "Mapa de recorridos", map_html))
            map_inserted = True
    if not map_inserted:
        body.append(sec("mapa", "Mapa de recorridos", map_html))

    # --- POI table ---
    poi_rows, row_attrs = [], []
    for p in d["pois"]:
        poi_rows.append((p["name"], p["prio"], p["time"],
                         f'<span class="st {dog_cls(p["dog"])}">{esc(p["dog"])}</span>',
                         gmaps(p["lat"], p["lon"])))
        row_attrs.append(f'data-poi="poi-{p["n"]}"')
    fotos_ext = sorted({ph["img"] for p in d["pois"] for ph in poi_photos(p) if str(ph["img"]).startswith("http")}
                       | ({d["hero_img"]} if str(d.get("hero_img", "")).startswith("http") else set()))
    pois_html = (
        "<p>Toca cualquier fila para abrir la ficha del punto; toca las coordenadas para abrirlo en Google Maps.</p>"
        + (offline_box(f"Guardar las {len(fotos_ext)} fotos de {d['name']} para verlas sin conexión", urls=fotos_ext)
           if fotos_ext else "")
        + table(("Nombre exacto", "Prioridad", "Tiempo", "Perro", "Coordenadas"), poi_rows, cls="num", row_attrs=row_attrs)
    )
    body.append(sec("pois", "Puntos de interés", pois_html))

    # --- photo cards ---
    cards = ""
    for p in d["pois"]:
        extra = f"<p class='poi-desc dognote'><strong>Perro:</strong> {esc(p['dog_note'])}</p>" if p.get("dog_note") else ""
        photos = poi_photos(p)
        if len(photos) == 1:
            photo = photos[0]
            src = str(photo.get("source", ""))
            src_html = f'<a href="{attr(src)}" target="_blank" rel="noopener">fuente</a>' if src.startswith("http") else esc(src or "—")
            caption = photo.get("caption") or p["name"]
            img_html = f'<img src="{isrc(root, photo["img"])}" alt="{attr(caption)}" loading="lazy">'
            credit_html = f'Foto: {esc(photo.get("credit", ""))} · {src_html} · {gmaps(p["lat"], p["lon"], "abrir ubicación")}'
        elif len(photos) > 1:
            figures = ""
            for i, photo in enumerate(photos, start=1):
                src = str(photo.get("source", ""))
                caption = photo.get("caption") or f"Vista {i}"
                src_html = f' · <a href="{attr(src)}" target="_blank" rel="noopener">fuente</a>' if src.startswith("http") else ""
                figures += (f'<figure aria-hidden="{str(i != 1).lower()}">'
                            f'<img src="{isrc(root, photo["img"])}" alt="{attr(caption)}" loading="lazy">'
                            f'<figcaption>{esc(caption)} · {esc(photo.get("credit", ""))}{src_html}</figcaption></figure>')
            chevron_left = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>'
            chevron_right = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>'
            img_html = (f'<div class="poi-carousel" data-index="0" tabindex="0" '
                        f'aria-label="Fotografías de {attr(p["name"])}">'
                        f'<div class="poi-carousel-track">{figures}</div>'
                        f'<button class="prev" data-move="-1" type="button" aria-label="Fotografía anterior">{chevron_left}</button>'
                        f'<button class="next" data-move="1" type="button" aria-label="Fotografía siguiente">{chevron_right}</button>'
                        f'<span class="poi-carousel-count" aria-live="polite">1 / {len(photos)}</span></div>')
            credit_html = f'{len(photos)} fotografías · pies y fuentes en la ficha ampliada · {gmaps(p["lat"], p["lon"], "abrir ubicación exacta")}'
        else:
            img_html = '<div class="poi-noimg">Sin fotografía exacta verificada todavía</div>'
            credit_html = gmaps(p["lat"], p["lon"], "abrir ubicación exacta")
        visit = p.get("visit") if isinstance(p.get("visit"), dict) else {}
        visit_labels = (("why", "Por qué ir"), ("see", "Qué se ve"), ("access", "Acceso real"),
                        ("when", "Cuándo"), ("skip", "Cuándo descartarlo"))
        visit_html = "".join(f'<div><dt>{label}</dt><dd>{esc(visit[key])}</dd></div>'
                             for key, label in visit_labels if visit.get(key))
        visit_html = f'<dl class="poi-decision">{visit_html}</dl>' if visit_html else ""
        useful_links = []
        for link in p.get("links", []):
            if isinstance(link, dict) and str(link.get("url", "")).startswith("http"):
                useful_links.append(f'<a href="{attr(link["url"])}" target="_blank" rel="noopener">{esc(link.get("label") or "información")}</a>')
        links_html = ('<div class="poi-links"><strong>Enlaces útiles:</strong> ' + " · ".join(useful_links) + '</div>') if useful_links else ""
        cards += f"""
<article class="poi-card" id="poi-{p['n']}" data-poi="poi-{p['n']}" role="button" aria-label="Abrir ficha completa de {attr(p['name'])}">
  {img_html}
  <div class="poi-body">
    <h3>{esc(p['name'])}</h3>
    <div class="poi-tags"><span class="prio">{esc(p['prio'])}</span><span class="cat">{esc(p['cat'])}</span><span class="time">{esc(p['time'])}</span>{'<span class="propio">creado por ti · por revisar</span>' if (p.get('propio') or {}).get('revisar') else ''}</div>
    <div><span class="st {dog_cls(p['dog'])}">perro: {esc(p['dog'])}</span></div>
    <p class="poi-desc">{esc(p['desc'])}</p>
    <div class="poi-details">
      {visit_html}
      {extra}
      {links_html}
    </div>
    <div class="credit">{credit_html}</div>
  </div>
</article>"""
    body.append(sec("fotos", "Fotografías de los puntos de interés",
                    "<p>Los créditos y licencias se conservan junto a cada fotografía; revisar la fuente antes de reutilizarlas fuera de esta ficha.</p>"
                    f'<div class="poi-grid">{cards}</div>'))

    # --- 4x4 y offroad ---
    off = d.get("offroad", {})
    if off.get("puntos") or off.get("rutas"):
        body.append(sec("offroad", "4x4 y offroad", render_offroad(d, off, root)))
        body.append(f'<script src="{root}assets/js/fotos-4x4.js" defer></script>')

    # --- logistics ---
    log_rows = [(lg["name"], lg["cat"], gmaps(lg["lat"], lg["lon"]), lg["info"]) for lg in d["logistics"]]
    log_html = (
        callout("danger", "Emergencia", d["emergency"])
        + table(("Nombre exacto en My Maps", "Categoría", "Coordenadas", "Dato operativo"), log_rows, cls="num")
    )
    body.append(sec("logistica", "Emergencias y logística", log_html))

    for sid, title, inner in d["custom_sections_post"]:
        body.append(sec(sid, title, inner))

    src_list = "".join(f'<li><a href="{attr(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in d["sources"])
    body.append(sec("fuentes", "Fuentes oficiales y trazabilidad",
                    f'<p>{esc(d["sources_note"])}</p><ul class="srcs">{src_list}</ul>'))

    matrix_rows = [(p["name"], p["cat"], f'{p["icon"]} · {p["color"]}', gmaps(p["lat"], p["lon"])) for p in d["pois"]]
    matrix_rows += [(lg["name"], lg["cat"], "capa Emergencias y logística", gmaps(lg["lat"], lg["lon"])) for lg in d["logistics"]]
    body.append(sec("matriz", "Matriz maestra My Maps",
                    callout("", "Control de consistencia", d["matrix_note"])
                    + table(("Nombre exacto", "Categoría", "Icono / color", "Coordenadas"), matrix_rows, cls="num")))

    body.append(f'<footer>ÁFRICA 2027 · Ficha de país {esc(d["name"])} · Revisión {esc(d["revision"])} · <a href="{root}">Portal</a> · <a href="{root}mapa/">Mapa general</a></footer></main>')
    body.append(MODAL_HTML)
    body.append(MODAL_JS)
    body.append(CAROUSEL_JS)
    body.append(f'<script src="{root}assets/vendor/leaflet.js"></script>')
    body.append('<script>if (typeof L !== "undefined" && window.A27_FICHA) a27MapInit();'
                'function a27MapInit(){ a27Map("fichamap", A27_FICHA); }</script>')

    extra_head = (f'<link rel="stylesheet" href="{root}assets/vendor/leaflet.css">'
                  f'<script src="{root}assets/js/map.js" defer></script>')
    # map.js is deferred; leaflet loads at end; init after both -> use a small loader instead
    body[-1] = ('<script>window.addEventListener("load", function(){'
                'if (typeof L !== "undefined" && typeof a27Map === "function" && window.A27_FICHA)'
                ' a27Map("fichamap", A27_FICHA); });</script>')
    return page(root, f"{d['name']} · África 2027", nav + "".join(body), extra_head=extra_head)

def render_offroad(d, off, root="../../"):
    """Apartado «4x4 y offroad» de la ficha: rutas y puntos con fuentes y enlaces a Wikiloc."""
    def fuentes(x):
        fs = [f'<a href="{attr(f["url"])}" target="_blank" rel="noopener">{esc(f.get("titulo") or f["url"])}</a>'
              + (f' <small>({esc(f["fecha"])})</small>' if f.get("fecha") else "")
              for f in x.get("fuentes", []) if str(f.get("url", "")).startswith("http")]
        return '<div class="off-src"><strong>Fuentes:</strong> ' + " · ".join(fs) + "</div>" if fs else ""
    def wl(x):
        return (f' · <a href="{attr(x["wikiloc"])}" target="_blank" rel="noopener">rutas de la zona en Wikiloc</a>'
                if x.get("wikiloc") else "")
    def foto(x):
        fs = off_fotos(x)
        if not fs:
            return ""
        f0 = fs[0]
        src = f' · <a href="{attr(f0["source"])}" target="_blank" rel="noopener">fuente</a>' if str(f0.get("source", "")).startswith("http") else ""
        mas = f" · {len(fs)} fotos en la ficha ampliada" if len(fs) > 1 else ""
        return (f'<figure class="off-foto"><img src="{isrc(root, f0["img"])}" alt="{attr(f0.get("caption") or x["name"])}" loading="lazy">'
                f'<figcaption>{esc(f0.get("caption") or "")} · {esc(f0.get("credit", ""))}{src}{mas}</figcaption></figure>')
    def boton(x, k):
        return (f'<button type="button" class="btn ghost off-add" data-foto4="{attr(d["slug"])}|{k}|{x["n"]}|{attr(x["name"])}" data-raiz="{root}">'
                f'{"Añadir más fotos" if off_fotos(x) else "Añadir fotos"}</button>')
    def filas(x, pares):
        return "".join(f"<div><dt>{t}</dt><dd>{esc(x[k])}</dd></div>" for k, t in pares if x.get(k))
    rutas = ""
    for r in off.get("rutas", []):
        mal = r.get("estado") == "desaconsejada"
        rutas += f"""
<article class="off-card{' mal' if mal else ''}" id="rx-{r['n']}">
  {foto(r)}<h3>{esc(r['name'])}</h3>
  <div class="poi-tags"><span class="cat">Ruta 4x4</span><span class="prio">{esc(r.get('dificultad', ''))}</span><span class="time">~{esc(r.get('km', '?'))} km · {esc(r.get('dias', '?'))} d</span><span class="off-estado">{esc(r.get('estado', ''))}</span><span>{esc(OFF_GUIA.get(r.get('guia'), r.get('guia', '')))}</span><span class="st {dict(si='ok', condiciones='warn', no='bad').get(r.get('perro'), 'na')}">perro: {esc(OFF_PERRO.get(r.get('perro'), 'sin dato'))}</span></div>
  <p>{esc(r.get('desc', ''))}</p>
  <dl class="poi-decision">{filas(r, (("desde", "Desde"), ("hasta", "Hasta"), ("firme", "Firme"), ("epoca", "Cuándo"), ("autonomia", "Autonomía"), ("riesgos", "Riesgos")))}</dl>
  {fuentes(r)}
  <div class="credit">Trazado aproximado por {len(r['puntos'])} puntos de paso: navegar con un GPX validado{wl(r)} · {gmaps(r['puntos'][0][0], r['puntos'][0][1], 'inicio en Google Maps')}</div>
  {boton(r, 'rx')}
</article>"""
    pts = ""
    for x in off.get("puntos", []):
        pts += f"""
<article class="off-card" id="ox-{x['n']}">
  {foto(x)}<h3>{esc(x['name'])}</h3>
  <div class="poi-tags"><span class="cat">{esc(OFF_TIPO.get(x.get('tipo'), '4x4'))}</span><span class="prio">{esc(x.get('dificultad', ''))}</span><span>{esc(OFF_GUIA.get(x.get('guia'), x.get('guia', '')))}</span><span class="st {dict(si='ok', condiciones='warn', no='bad').get(x.get('perro'), 'na')}">perro: {esc(OFF_PERRO.get(x.get('perro'), 'sin dato'))}</span>{'<span>coordenada aproximada</span>' if x.get('aprox') else ''}</div>
  <p>{esc(x.get('desc', ''))}</p>
  <dl class="poi-decision">{filas(x, (("acceso", "Acceso"), ("epoca", "Cuándo"), ("autonomia", "Autonomía"), ("riesgos", "Riesgos"), ("perro_nota", "Perro")))}</dl>
  {fuentes(x)}
  <div class="credit">{gmaps(x['lat'], x['lon'], 'abrir ubicación')}{wl(x)}</div>
  {boton(x, 'ox')}
</article>"""
    wp = wikiloc_pais(d["slug"])
    intro = (f"<p>Puntos y pistas para los 4x4, aparte de los puntos de interés. En el mapa de arriba están en las capas «4x4 y offroad» "
             f"y «Rutas 4x4» (apagadas al abrir). Las rutas son trazados aproximados por puntos de paso: sirven para planificar, no para navegar. "
             f"Investigado el {esc(off.get('fecha', ''))} con fuentes; revisar MAEC y FCDO antes de salir del asfalto.</p>"
             + (f'<p><a class="btn ghost" href="{attr(wp)}" target="_blank" rel="noopener">Rutas 4x4 de {esc(d["name"])} en Wikiloc</a> '
                '<span class="figcap">Baja el GPX con tu cuenta de Wikiloc y usa «Importar GPX» en el Planificador: se queda solo en tu navegador.</span></p>' if wp else ""))
    notas = f'<details class="off-notas"><summary>Dudas y zonas descartadas</summary><p>{esc(off.get("notas", ""))}</p></details>' if off.get("notas") else ""
    return (intro + (f'<h3 class="off-h">Rutas</h3><div class="off-grid">{rutas}</div>' if rutas else "")
            + (f'<h3 class="off-h">Puntos</h3><div class="off-grid">{pts}</div>' if pts else "") + notas)


# ---------------------------------------------------------------- stub ficha
def render_stub(slug, name, group, seguridad, frontera, visado, cpd, perro, nota):
    from data_cabeceras import construir as construir_cabecera
    root = "../../"
    nav = navbar(root, [("Planificador", root + "planificador/"), ("Mapa general", root + "mapa/"), ("Visados", root + "visados/"),
                        ("Documentación", root + "documentacion/"), ("Todos los países", root + "#paises")], name)
    glabel = REGION_LABELS.get(REGION.get(slug, ""), "")
    badge = '<span class="badge b-draft">Borrador · pendiente de revisión</span>'
    fallback = {"seguridad": seguridad, "frontera": frontera, "visado": visado,
                "cpd": cpd, "perro": perro, "nota": nota}
    facts = construir_cabecera(slug, group, fallback=fallback)
    chips = chips_html(facts)
    rows = [("Seguridad y conflicto", seguridad), ("Frontera terrestre", frontera),
            ("Visado (españoles)", visado), ("Vehículos / CPD", cpd),
            ("Perro", perro), ("Nota de ruta", nota)]
    rows = [(a, b) for a, b in rows if b and b != "—"]
    inner = (
        callout("warn", "Ficha borrador", f"Datos orientativos preparados el {TODAY} a partir de conocimiento general del corredor. TODO pendiente de verificación con fuentes oficiales antes de planificar; se revisará país por país.")
        + table(("Tema", "Estado orientativo"), rows)
        + callout("", "Trámites comunes", 'CPD, autorizaciones de los vehículos, seguro, perro y salud: ver <a href="../../documentacion/">Documentación general</a>.', raw=True)
    )
    body = f"""{nav}
<header class="hero"><div style="padding:44px clamp(16px,4vw,48px) 20px">
  <div class="kicker">FICHA DE PAÍS · BORRADOR</div>
  <h1>{esc(name)}</h1>
  <p class="sub">{esc(glabel)}</p>
</div></header>
<div class="chips country-facts" data-pais="{slug}">{chips}</div>
<main>
<p style="margin-top:14px">{badge}</p>
<section id="estado" style="margin-top:10px"><h2>Estado de planificación</h2>{inner}</section>
<footer>ÁFRICA 2027 · {esc(name)} · borrador · <a href="{root}">Portal</a></footer>
</main>"""
    return page(root, f"{name} · África 2027", body)

# ---------------------------------------------------------------- historia (con audio)
AUDIO_JS = """
<script>
(function(){
  const bar = document.getElementById('audio-bar');
  if (!bar) return;
  if (!('speechSynthesis' in window)) { bar.hidden = true; return; }
  const article = document.getElementById('historia-article');
  const playBtn = document.getElementById('a27-play');
  const pauseBtn = document.getElementById('a27-pause');
  const stopBtn = document.getElementById('a27-stop');
  const status = document.getElementById('a27-status');
  function pickVoice(){
    const voices = speechSynthesis.getVoices();
    return voices.find(v => v.lang && v.lang.toLowerCase().startsWith('es')) || voices[0];
  }
  function start(){
    speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(article.innerText);
    utter.lang = 'es-ES';
    const v = pickVoice(); if (v) utter.voice = v;
    utter.rate = 0.98;
    utter.onstart = () => { status.textContent = 'Narrando…'; playBtn.hidden = true; pauseBtn.hidden = false; stopBtn.hidden = false; pauseBtn.textContent = '⏸ Pausar'; };
    utter.onend = () => { status.textContent = ''; playBtn.hidden = false; pauseBtn.hidden = true; stopBtn.hidden = true; };
    utter.onerror = () => { status.textContent = 'No se pudo reproducir el audio en este dispositivo.'; playBtn.hidden = false; pauseBtn.hidden = true; stopBtn.hidden = true; };
    speechSynthesis.speak(utter);
  }
  playBtn.addEventListener('click', start);
  pauseBtn.addEventListener('click', () => {
    if (speechSynthesis.speaking && !speechSynthesis.paused) { speechSynthesis.pause(); pauseBtn.textContent = '▶ Reanudar'; }
    else if (speechSynthesis.paused) { speechSynthesis.resume(); pauseBtn.textContent = '⏸ Pausar'; }
  });
  stopBtn.addEventListener('click', () => { speechSynthesis.cancel(); status.textContent = ''; playBtn.hidden = false; pauseBtn.hidden = true; stopBtn.hidden = true; });
  window.addEventListener('beforeunload', () => speechSynthesis.cancel());
})();
</script>"""

def render_historia(d):
    root = "../../../"
    slug = d["slug"]
    nav = navbar(root, [("Planificador", root + "planificador/"), ("Mapa general", root + "mapa/"), ("Visados", root + "visados/"),
                        ("Documentación", root + "documentacion/"),
                        ("← Ficha de " + d["name"], root + f"paises/{slug}/")], "Historia")

    secciones_html = ""
    for heading, body_html in d.get("historia_secciones", []):
        inner = body_html if str(body_html).strip().startswith("<") else f"<p>{esc(body_html)}</p>"
        secciones_html += f"<h3>{esc(heading)}</h3>{inner}"

    fuentes = d.get("historia_fuentes", [])
    src_list = "".join(f'<li><a href="{attr(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in fuentes)
    fuentes_html = (f'<section id="fuentes-historia"><h2>Fuentes y para profundizar</h2><ul class="srcs">{src_list}</ul></section>'
                    if fuentes else "")

    audio_bar = ('<div class="audio-bar" id="audio-bar">'
                 '<button id="a27-play" class="btn">🔊 Escuchar la historia</button>'
                 '<button id="a27-pause" class="btn ghost" hidden>⏸ Pausar</button>'
                 '<button id="a27-stop" class="btn ghost" hidden>⏹ Detener</button>'
                 '<span class="audio-status" id="a27-status"></span>'
                 '</div>'
                 '<p class="figcap">El audio se genera en el propio dispositivo (voz del sistema); no requiere conexión una vez cargada la página ni descarga de ningún archivo.</p>')

    hero = f"""
<header class="hero histhero">
  <img class="bg" src="{isrc(root, d['hero_img'])}" alt="{attr(d['name'])}">
  <div class="veil"></div>
  <div class="photo-credit">{esc(d['hero_credit'])}</div>
  <div class="inner">
    <div class="kicker">HISTORIA Y CONTEXTO · {esc(d['name']).upper()}</div>
    <h1>Historia de {esc(d['name'])}</h1>
    <p class="sub">Orígenes, colonización, independencia y situación actual — para leer o escuchar durante el viaje.</p>
  </div>
</header>"""

    body = (hero + "<main>" + audio_bar +
            f'<article id="historia-article" class="historia-article"><p>{esc(d.get("historia_resumen",""))}</p>{secciones_html}</article>' +
            fuentes_html +
            f'<footer>ÁFRICA 2027 · Historia de {esc(d["name"])} · '
            f'<a href="{root}paises/{slug}/">Volver a la ficha</a> · <a href="{root}">Portal</a></footer></main>')

    return page(root, f"Historia de {d['name']} · África 2027", nav + body + AUDIO_JS)

# ---------------------------------------------------------------- portal
def render_portal(countries):
    root = ""
    nav = top_nav(root)
    todos_slugs = [c["slug"] for c in countries]
    n_completas = sum(1 for c in countries if c["estado"] == "completa")

    def tarjeta(c, n=None):
        if c["estado"] == "completa":
            badge = '<span class="badge b-ok">Ficha disponible</span>'
            badge += (' <span class="badge b-ok">✓ Verificada</span>' if c.get("verificado")
                      else ' <span class="badge b-draft">Contenido borrador</span>')
        else:
            badge = '<span class="badge b-draft">Borrador</span>'
        orden = f'<span class="badge b-viaje b-orden">{n}º</span> ' if n else ""
        img = f'<img src="{c["img"]}" alt="" loading="lazy">' if c.get("img") else ""
        meta = esc(c.get("meta", ""))
        return (f'<a class="card" href="paises/{c["slug"]}/" data-pais="{c["slug"]}" '
                f'data-region="{REGION.get(c["slug"], "")}" data-nombre="{attr(c["name"])}">{img}<div class="body">'
                f'<h3>{esc(c["name"])}</h3>{orden}{badge}<span class="meta">{meta}</span></div></a>')

    # Sin viaje calculado en este navegador: todos los países por región.
    # Con viaje, viaje.js sube las tarjetas del viaje arriba, en su orden,
    # y deja el resto en su región.
    cards_html = ('<div class="viaje-portal" data-viaje-portal hidden></div>'
                  '<div data-viaje-bloque hidden><h3 style="margin-top:26px" data-viaje-titulo>Tu viaje</h3>'
                  '<p class="figcap" data-viaje-nota></p>'
                  '<div class="cards" data-viaje-cards></div>'
                  '<h2 style="margin-top:34px" data-resto-titulo>Resto de países</h2></div>'
                  '<p class="figcap" data-sin-viaje>Todos los países, por regiones. Cuando calculas un viaje en el '
                  '<a href="planificador/">Planificador</a>, aquí arriba aparecen sus países en el orden del viaje.</p>')
    for g, glabel, _ in REGIONES:
        resto = sorted((c for c in countries if REGION.get(c["slug"]) == g),
                       key=lambda x: x["name"])
        cards_html += (f'<div data-region-box="{g}"{"" if resto else " hidden"}><h3 style="margin-top:26px">{esc(glabel)}</h3>'
                       f'<div class="cards" data-region-cards="{g}">{"".join(tarjeta(c) for c in resto)}</div></div>')

    body = f"""{nav}
<header class="hero">
  <img class="bg" src="assets/img/senegal/01.jpg" alt="Delta del Saloum">
  <div class="veil"></div>
  <div class="inner">
    <div class="kicker">GUÍA OVERLAND · ÁFRICA POR TIERRA</div>
    <h1>África 2027</h1>
    <p class="sub" data-viaje="portal-sub">Monta tu viaje en el Planificador · 2 vehículos 4x4 · 3 viajeros · 1 perro</p>
  </div>
</header>
<div class="chips">
  <div class="chip" data-viaje="salida"><span class="chip-label">SALIDA</span><b>Sin calcular</b></div>
  <div class="chip" data-viaje="regreso"><span class="chip-label">REGRESO</span><b>Sin calcular</b></div>
  <div class="chip"><span class="chip-label">FICHAS COMPLETAS</span><b>{n_completas} de {len(countries)} países</b></div>
  <div class="chip"><span class="chip-label">VERSIÓN</span><b>{VERSION}</b></div>
</div>
<main>
<section id="accesos" style="margin-top:26px">
<div class="cards portal-access">
  <a class="card" href="planificador/"><div class="body"><h3>🧭 Planificador</h3><span class="meta">Monta el viaje eligiendo en el mapa los puntos de interés de la ida y de la vuelta: calcula la carretera, las fronteras, los ferris, los km, los días y las fechas por país, avisa de las zonas desaconsejadas y hace el presupuesto por vehículo. Crea tus propios puntos, guarda varios viajes y funciona sin conexión.</span></div></a>
  <a class="card" href="mapa/"><div class="body"><h3>🗺️ Mapa general</h3><span class="meta">Todos los puntos por capas: PDIs, hospitales, consulados, fronteras, agua de servicio y combustible. Toca un punto para ver su ficha.</span></div></a>
  <a class="card" href="documentacion/"><div class="body"><h3>📋 Documentación general</h3><span class="meta">CPD, autorización del Grenadier, Delica, seguros, perro, salud, drones, Starlink y protocolo de seguridad.</span></div></a>
  <a class="card" href="visados/"><div class="body"><h3>🛂 Visados</h3><span class="meta">Mapa y calendario para pasaporte español: sin visado, electrónico, presencial o en frontera, para entrar por carretera, con los plazos de los países de tu viaje.</span></div></a>
  <a class="card" href="cpd/"><div class="body"><h3>🚙 CPD</h3><span class="meta">Mapa y auditoría país por país sobre la exigencia del Carnet de Passage para los dos vehículos.</span></div></a>
  <a class="card" href="perro/"><div class="body"><h3>🐕 El perro</h3><span class="meta">Requisitos sanitarios, documentación, fronteras, riesgos y preparación para viajar con el perro.</span></div></a>
</div>
</section>
<section id="paises"><h2>Fichas de país</h2>{cards_html}</section>
<section id="offline"><h2>Uso sin conexión</h2>
<p class="callout" style="display:block"><strong>Instalar en el móvil:</strong> abre esta página en el navegador y usa «Añadir a pantalla de inicio». La app guarda todas las fichas, mapas de puntos y textos en el teléfono y funciona sin cobertura. Las fotos de los PDIs vienen de Wikimedia Commons y otras webs: solo quedan guardadas las que ya se han visto, salvo que se descarguen antes con el botón de abajo (o el de cada país). El mapa base necesita internet la primera vez que se ve cada zona. Cuando vuelve a haber conexión, la app comprueba sola si hay cambios y avisa con «Nueva versión disponible».</p>
{offline_box("Guardar las fotos de los países de tu viaje para verlas sin conexión", points="assets/js/points.json", slugs=todos_slugs)}
<p class="figcap">Con un viaje calculado en el Planificador se guardan solo las de sus países; sin viaje, las de todos (varios cientos de MB). Mejor con wifi, antes de salir. Las fotos guardadas se conservan aunque la app se actualice.</p>
</section>
<footer>ÁFRICA 2027 · versión {VERSION} · <a href="documentacion/">documentación</a> · <a href="mapa/">mapa</a></footer>
</main>"""
    return page(root, "África 2027", body)

# ---------------------------------------------------------------- general map
def render_map_page(all_points, all_lines):
    root = "../"
    nav = navbar(root, [("Portal", root), ("Planificador", root + "planificador/"), ("Visados", root + "visados/"),
                        ("Documentación", root + "documentacion/")], "Mapa general")
    cfg = {"center": [14.0, -5.0], "zoom": 4, "root": root, "points": all_points, "lines": all_lines,
           "defaultOn": MAPA_GENERAL_ON, "groupOrder": MAPA_GENERAL_ORDEN, "viaje": True,
           "viajeIdaVuelta": ["Ruta · ida", "Ruta · vuelta"]}
    body = f"""{nav}
<main style="max-width:1400px">
<h2 style="margin-top:18px">Mapa general del viaje</h2>
<p>Por defecto se ven la <strong>ruta de ida</strong>, la <strong>de vuelta</strong> y los <strong>puntos de interés</strong>. La ida y la vuelta son las del viaje calculado en el <a href="../planificador/">Planificador</a> (se parte en el punto más alejado del puerto de llegada a África); si en este navegador aún no hay ninguno, no se dibuja ninguna. El resto de capas —recorridos de cada país, fronteras, hospitales, consulados, agua de servicio, combustible y servicios— están apagadas y se activan con el control de la esquina superior derecha. Los puntos de agua indican recarga real o condicionada para ducha y lavado, no potabilidad automática; hay que leer el estado del pin. Toca un PDI para ver exactamente el mismo resumen y la misma portada que en su ficha; «Ver ficha ampliada» abre todos los detalles, fotos y enlaces sin salir del mapa, y al cerrarla conserva la posición y el zoom. El fondo es OpenStreetMap: con conexión se puede navegar y hacer zoom por toda África; sin conexión se muestran las zonas ya visitadas.</p>
<p class="callout" style="display:block"><strong>Agua y combustible:</strong> la capa de agua distingue recarga confirmada o publicada, acceso condicionado, solo ducha y puntos descartados. Agua de servicio no equivale a agua potable, y una instalación con duchas no autoriza por sí sola a llenar el depósito. Abrir cada pin y reconfirmar la fuente el mismo día. Para combustible, el objetivo es no dejar tramos de más de ~500 km sin una opción confirmada; donde no se pueda garantizar, se indica como alerta en la ficha del país.</p>
<div id="genmap" class="mapbox tall"></div>
<p class="figcap" id="genmap-pie">Turquesa = ida y ámbar = vuelta de tu viaje · gris discontinuo = recorridos de cada país (apagados por defecto). Los países en borrador aún no tienen puntos; se añadirán ficha a ficha.</p>
<footer>ÁFRICA 2027</footer>
</main>
<script>var A27_GEN = {json.dumps(cfg, ensure_ascii=False)};</script>
<script>window.addEventListener("load", function(){{ if (typeof L !== "undefined" && typeof a27Map === "function") a27Map("genmap", A27_GEN); }});</script>"""
    extra_head = (f'<link rel="stylesheet" href="{root}assets/vendor/leaflet.css">'
                  f'<script src="{root}assets/vendor/leaflet.js"></script>'
                  f'<script src="{root}assets/js/map.js"></script>')
    return page(root, "Mapa general · África 2027", body, extra_head=extra_head)

# ---------------------------------------------------------------- CPD page
def render_cpd():
    """Resumen del Carnet de Passages en Douane, con mapa de países por color."""
    from data_cpd import CPD, NIVELES, FUERA_DE_RUTA, COSTE_CPD, FUENTES
    root = "../"
    nombres = {slug: name for slug, name, *_ in C}
    grupos = {slug: group for slug, _, group, *_ in C}

    secs = [("Portal", root), ("Planificador", root + "planificador/"), ("Mapa", root + "mapa/"), ("Visados", root + "visados/"),
            ("Documentación", root + "documentacion/")]
    nav = navbar(root, secs + [("Tu viaje", "#tu-viaje"), ("Obligatorio", "#obligatorio"), ("Recomendable", "#recomendable"),
                               ("No necesario", "#no"), ("Coste", "#coste"), ("En disputa", "#disputa"),
                               ("Cómo se decide", "#decision"), ("Fuentes", "#fuentes")], "CPD")

    hero = """<header class="hero small">
  <div class="hero-txt">
    <span class="kicker">Carnet de Passages en Douane · investigación de septiembre de 2026</span>
    <h1>El CPD, país por país</h1>
    <p>Dónde hace falta de verdad el «pasaporte del vehículo», dónde solo conviene y dónde no sirve
    para nada. Clasificación para un vehículo español que entra y sale <strong>por tierra</strong>.
    Arriba, los países de tu viaje en el orden en que los cruzas.</p>
  </div>
</header>"""

    # --- conclusión
    ISLAS_CPD = {"mauricio", "seychelles", "comoras", "santo-tome", "cabo-verde", "madagascar"}
    en_ruta = {s: v for s, v in CPD.items() if s not in ISLAS_CPD}
    n_obl = sum(1 for v in en_ruta.values() if v[0] == "obligatorio")
    n_rec = sum(1 for v in en_ruta.values() if v[0] == "recomendable")
    n_no = sum(1 for v in en_ruta.values() if v[0] == "no")
    n_disp = sum(1 for v in en_ruta.values() if v[1] == "EN DISPUTA")

    def _lista(nivel):
        noms = [nombres.get(s, s) for s, v in en_ruta.items() if v[0] == nivel]
        return ", ".join(noms[:-1]) + (" y " if len(noms) > 1 else "") + noms[-1] if noms else "ninguno"

    conclusion = callout("warn", "La respuesta corta",
        f"<p>De los {len(en_ruta)} países continentales estudiados, <strong>{n_obl} exigen CPD</strong> ({_lista('obligatorio')}), "
        f"<strong>{n_rec} son recomendables</strong> ({_lista('recomendable')}) y "
        f"<strong>{n_no} no lo necesitan</strong>: se resuelven con un permiso temporal en la frontera.</p>"
        f"<p><strong>Cuidado: en {n_disp} países las fuentes no coinciden</strong> (Sudáfrica, Nigeria y "
        "Gambia), y ahí la tabla de abajo recoge las dos versiones en vez de elegir por ti. En Sudáfrica el "
        "desacuerdo no es tierra-frente-a-barco: es que la aduana publica un permiso gratuito que no nombra "
        "el carnet y el emisor alemán (ADAC) dice que ese permiso no lo sustituye. En Nigeria, el propio "
        "comunicado de aduanas de enero de 2026 lista el CPD entre los papeles a presentar.</p>"
        "<p>En dos países —<strong>Uganda y Mozambique</strong>— el carnet <strong>no sirve de nada</strong> "
        "(Uganda no lo reconoce; Mozambique exige TIP igualmente), y en <strong>Angola</strong> puede "
        "complicar el paso en vez de facilitarlo.</p>"
        "<p class=\"figcap\">Contenido auditado el 12-09-2026 contra las fuentes originales; casi todos los "
        "importes de África occidental y central son de un único relato de 2023 y se marcan así.</p>",
        raw=True)

    disputa = ('<section id="disputa"><h2>Dónde las fuentes no coinciden</h2>'
        '<p>Esto no es un detalle: es la parte del capítulo en la que hay que decidir con información '
        'incompleta. Se deja escrito quién dice qué, en vez de dar una respuesta limpia que no existe.</p>'
        + table(["País", "Dice el emisor del carnet", "Dice la aduana del país", "Cómo se ha clasificado aquí"], [
            ["<strong>Sudáfrica</strong>",
             "<strong>RACE:</strong> figura en su lista de países en los que el CPD «es requerido». "
             "<strong>ADAC</strong> (02-06-2026): la declaración de viajero de SARS «does not replace the "
             "Carnet»; para vehículos de fuera de la SACU el carnet «remains mandatory»; sin él, TIP con "
             "depósito del arancel y agente aduanero. La <strong>AA de Sudáfrica</strong> dice «obligatorio "
             "para Egipto y Kenia, recomendable fuera de la SACU», pero escribe para sudafricanos que salen.",
             "<strong>SARS</strong> publica desde el 1 de junio de 2026 un TIP de 6 meses, multientrada y "
             "gratuito, declarado en el Traveller Management System, sin exención SACU. Sus páginas no "
             "mencionan el carnet; su política de carnets (SC-TA-01-04, 2024) sigue vigente.",
             "<strong>Recomendable</strong>, casi obligatorio. Nadie ha contado una entrada terrestre "
             "sin carnet después del 1 de junio de 2026. Se sigue al emisor hasta tener respuesta escrita "
             "de SARS, porque el coste de equivocarse en frontera es mucho mayor que el del carnet."],
            ["<strong>Kenia</strong>",
             "<strong>RACE</strong> y <strong>AA de Sudáfrica</strong> coinciden: requerido / obligatorio.",
             "La <strong>KRA</strong> tiene dos avisos que no casan: el 774 (efectivo 15-12-2017) exige "
             "carnet a vehículos de fuera de la EAC/COMESA; el 1870 (sin fecha visible) admite «Form C32 "
             "or carnet» y da 14 días gratis. En el mostrador la discuten: hay relato de rechazo del C32 "
             "impreso en Loitoktok.",
             "<strong>Obligatorio.</strong> Dos emisores independientes lo dicen y la alternativa depende "
             "de un aviso que el funcionario de turno puede no aplicar."],
            ["<strong>Nigeria</strong>",
             "<strong>No aparece</strong> en la lista del RACE. Horizons Unlimited la pone en su tabla de "
             "países que lo <em>exigen</em>.",
             "El comunicado oficial del Nigeria Customs Service (07-01-2026) crea un permiso de admisión "
             "temporal de 90 + 30 días y lista el CPD entre los documentos a presentar en frontera. En "
             "2023, antes de ese permiso, un overlander entró sin carnet y gratis.",
             "<strong>Recomendable, en disputa.</strong> Con carnet, permiso y carnet; sin carnet, nadie "
             "ha documentado que lo concedan desde 2026."],
            ["<strong>Gambia</strong>",
             "Horizons Unlimited la pone en su tabla de países que lo <em>exigen</em>.",
             "La Gambia Revenue Authority dice que «for foreigners, a carnet de passage has to be "
             "obtained»; en la práctica un overlander sin carnet pagó 11 USD de TIP (2023).",
             "<strong>Recomendable, en disputa.</strong>"],
            ["<strong>Tanzania</strong>",
             "No aparece en la lista del RACE; sí en la tabla de países que lo <em>exigen</em> de Horizons "
             "Unlimited.",
             "TIP en frontera sin carnet documentado (2018, 2025).",
             "<strong>No necesario.</strong> La práctica de campo pesa más que una tabla sin fecha."],
        ])
        + callout("warn", "Lo que hay que preguntar, y a quién",
            "<p><strong>A SARS:</strong> si un vehículo español que entra por un paso terrestre obtiene el "
            "TIP del Traveller Management System sin garantía, o necesita carnet o depósito. Es la pregunta "
            "que resuelve el caso. Pedir la respuesta por escrito y llevarla encima.</p>"
            "<p><strong>Al RACE:</strong> si su lista distingue entre entrar por tierra y embarcar el "
            "vehículo, si tramita a distancia, y en qué se basa para Sudáfrica.</p>"
            "<p><strong>A la KRA:</strong> si el Form C32 sigue disponible para un vehículo europeo, "
            "citando el aviso 1870.</p>"
            "<p><strong>Al Nigeria Customs Service:</strong> si el Temporary Vehicle Admission Permit se "
            "concede sin CPD.</p>", raw=True)
        + '</section>')

    # --- mapa
    datos_mapa = {}
    for slug, (nivel, conf, alt, coste, nota) in CPD.items():
        datos_mapa[slug] = {
            "n": nombres.get(slug, slug), "lvl": nivel, "color": NIVELES[nivel][0],
            "lab": NIVELES[nivel][1], "alt": alt, "cost": coste,
            "slug": slug,
            "href": root + f"paises/{slug}/" if slug in grupos else "",
        }
    cfg = {"root": root, "data": datos_mapa}
    tema = {"tema": "cpd", "col": "CPD", "niveles": [[k, lab, col] for k, (col, lab, _) in NIVELES.items()],
            "data": {s: {"n": d["n"], "lab": d["lab"], "color": d["color"], "lvl": d["lvl"],
                         "corto": ("En su lugar: " + d["alt"] if d["lvl"] != "obligatorio" else "Llevar el carnet.") + (" · " + d["cost"] if d["cost"] not in ("", "—") else ""),
                         "href": d["href"]} for s, d in datos_mapa.items()}}
    tu_viaje = '<section id="tu-viaje"><h2>Tu viaje</h2><div data-viaje-tema hidden></div></section>'

    leyenda = '<div class="cpdleg">' + "".join(
        f'<span class="cpdkey"><i style="background:{c}"></i><b>{lab}</b> — {desc}</span>'
        for c, lab, desc in NIVELES.values()
    ) + '<span class="cpdkey"><i style="background:#cfd8dc"></i><b>Sin datos</b> — fuera del estudio.</span></div>'

    mapa = (f'<div id="cpdmap" class="mapbox tall"></div>{leyenda}'
            '<p class="figcap">Toca cualquier país coloreado para ver su situación. Con un viaje calculado, '
            'sus países van en color continuo y el resto más claro. Egipto es el caso clásico de carnet '
            'obligatorio; Libia figura en la lista del RACE sin ninguna fuente actual que lo confirme.</p>')

    # --- tablas por nivel
    def tabla(nivel):
        filas, attrs = [], []
        for slug, (lvl, conf, alt, coste, nota) in CPD.items():
            if lvl != nivel:
                continue
            nom = nombres.get(slug, slug)
            etiqueta = ""
            enlace = (f'<a href="{root}paises/{slug}/">{esc(nom)}</a>' if slug in grupos else esc(nom))
            filas.append([f"<strong>{enlace}</strong>{etiqueta}", st_pill(conf), alt, coste, nota or "—"])
            attrs.append(f'data-pais="{attr(slug)}"')
        return table(["País", "Confianza", "Qué se usa en su lugar", "Coste", "Detalle"], filas, row_attrs=attrs)

    bloques = ""
    for nivel, anchor, titulo, intro in [
        ("obligatorio", "obligatorio", "Rojo — obligatorio",
         "Los emisores de carnets lo dan por exigido y la alternativa, si existe, depende de que el "
         "funcionario aplique un aviso interno. No es sitio para improvisar."),
        ("recomendable", "recomendable", "Naranja — recomendable, no obligatorio",
         "Se entra sin carnet, pero llevarlo ahorra dinero, tiempo o una discusión en el mostrador; en los "
         "marcados «en disputa» ni siquiera está claro que se entre sin él. Conviene leer el detalle de "
         "cada uno antes de decidir."),
        ("no", "no", "Verde — no necesario",
         "Se resuelve en la propia frontera con un permiso temporal. En algunos el carnet ni se acepta."),
    ]:
        bloques += (f'<section id="{anchor}"><h2>{titulo}</h2><p>{intro}</p>{tabla(nivel)}</section>')

    # --- coste y decisión
    coste = ('<section id="coste"><h2>Lo que cuesta el CPD</h2>'
             '<p>Emitido por el <strong>RACE</strong>, único emisor en España:</p>'
             + table(["Concepto", "Importe"], [[c, f"<strong>{v}</strong>"] for c, v in COSTE_CPD])
             + '<p>El aval no es un gasto, pero son 16.600 € inmovilizados entre los dos vehículos durante '
               'todo el viaje (13.700 € el INEOS Grenadier y 2.900 € el Delica), y se pierden si el carnet '
               'vuelve sin cerrar correctamente.</p>'
             + callout("warn", "Comparación directa",
                       "Sin carnet, los permisos temporales de la costa oeste, de Gambia a Angola, suman del orden "
                       "de <strong>700-900 €</strong> (cifras casi todas de 2023), y la mitad son Ghana y "
                       "Senegal. Los dos carnets cuestan 766,70 € (más los costes bancarios, aún sin dato) y retienen 16.600 € en avales, y aun así <strong>habría que "
                       "pagar igualmente</strong> casi todas las tasas de carretera, carbono y seguro, que "
                       "no son aduaneras.", raw=True)
             + '</section>')

    decision = ('<section id="decision"><h2>Cómo se decide</h2>'
        + bullets([
            "**Por tierra, tres países exigen o probablemente exigen el carnet:** Kenia (los dos "
            "emisores coinciden), Nigeria (el comunicado de aduanas de 2026 lo lista como documento a "
            "presentar) y Sudáfrica (según el ADAC, obligatorio para vehículos de fuera de la SACU; SARS no "
            "lo aclara). El resto se resuelve con un permiso temporal en frontera.",
            "**Si además se embarca el vehículo** de vuelta desde Durban, Ciudad del Cabo o Walvis Bay, el "
            "carnet pasa a ser muy recomendable para el despacho portuario, y **emitirlo desde África es "
            "inviable en la práctica** (el RACE solo expide a matrícula española y exige aval bancario; "
            "no dice nada de tramitar a distancia: preguntarlo). Es una decisión que hay que tomar antes de salir.",
            "**Senegal no se resuelve eligiendo frontera:** la aduana aplica la norma de los 8 años tanto en Rosso "
            "como en Diama (250 € documentados en Diama hasta 2026). Con vehículo de 8 años o menos, "
            "passavant de 5.000 FCFA y a seguir; si lo supera, 250 € o entrar desde Mali por Kidira (dato "
            "de 2017). Con carnet también se paga el passavant y hay que sellar en Dakar.",
            "**Ghana es el gasto grande evitable** sin carnet: ~490 USD (2023). Con CPD, no. Por sí solo "
            "no justifica el aval, pero es la mitad del argumento.",
            "**Kenia se cubre con papeles, no con carnet, solo si se acepta el riesgo de que los discutan:** "
            "cuenta eCitizen hecha de antemano, el aviso 1870 de la KRA impreso, y una respuesta por "
            "escrito de la KRA guardada en el móvil y en papel.",
            "**En Uganda, Mozambique y Angola el carnet no ayuda.** Uganda no lo reconoce, Mozambique exige "
            "TIP igualmente; en Angola, un sello mal puesto es justo lo que hace perder el aval.",
        ], bold_split=True)
        + callout("warn", "Cómo decidir según tu viaje",
                  "<p><strong>Si tu viaje pasa por Kenia, la balanza se inclina claramente a emitirlo.</strong> "
                  "Es el país en el que los dos emisores consultados coinciden en que se exige, y a él se "
                  "suman Nigeria (documento exigido por el texto oficial de 2026), Sudáfrica (el ADAC "
                  "lo da por obligatorio y SARS no lo desmiente), Ghana (490 USD de permiso sin carnet) y "
                  "Senegal. Con cualquiera de ellos, el carnet deja de ser un gasto evitable.</p>"
                  "<p><strong>Si no pasas por Kenia, Nigeria ni Sudáfrica</strong>, puede compensar no "
                  "inmovilizar los 16.600 € de avales y pagar los permisos temporales. La tabla «Tu viaje» "
                  "de arriba te dice qué países de los tuyos lo exigen.</p>"
                  "<p>Y en cualquiera de los casos: si se embarca el vehículo de vuelta desde Durban, "
                  "Ciudad del Cabo o Walvis Bay, el carnet hace falta para el despacho portuario y "
                  "<strong>emitirlo desde África es inviable</strong>.</p>"
                  "<p>Lo que no cambia: en Uganda y Mozambique el carnet no sirve, y en Angola un "
                  "sello mal puesto es lo que hace perder el aval. Llevarlo no exime de vigilarlo.</p>",
                  raw=True)
        + '</section>')

    fuentes = ('<section id="fuentes"><h2>Fuentes</h2>'
               + bullets([f'<a href="{u}" target="_blank" rel="noopener">{esc(n)}</a> — {t}'
                          for n, u, t in FUENTES])
               + callout("warn", "Por qué circulan tantas listas contradictorias",
                         "Casi todas las listas de «países que exigen carnet» que se encuentran por internet "
                         "descienden de Horizons Unlimited, que publica dos tablas: una de países donde "
                         "<strong>se puede</strong> usar el carnet y otra, «to the best of our knowledge» y sin "
                         "fecha, de países donde <strong>se exige</strong>. La segunda incluye Guinea, Gambia, "
                         "Nigeria, Tanzania, Kenia y la SACU, y en varios de ellos la práctica de los permisos "
                         "temporales la ha dejado atrás. Cuando una lista y la aduana del país se contradicen, "
                         "aquí se ha conservado la aduana; cuando la aduana calla y el emisor habla, se ha "
                         "conservado el emisor.", raw=True)
               + '</section>')

    body = (nav + hero + '<main style="max-width:1200px">' + conclusion + tu_viaje + mapa + bloques
            + coste + disputa + decision + fuentes
            + f"<footer>ÁFRICA 2027</footer></main>"
            + f'<script>var A27_CPD = {json.dumps(cfg, ensure_ascii=False)};'
            + f'var A27_TEMA = {json.dumps(tema, ensure_ascii=False)};</script>'
            + '<script>window.addEventListener("load", function(){ if (typeof L !== "undefined" '
              '&& typeof a27CpdMap === "function") a27CpdMap("cpdmap", A27_CPD); });</script>')
    extra_head = (f'<link rel="stylesheet" href="{root}assets/vendor/leaflet.css">'
                  f'<script src="{root}assets/vendor/leaflet.js"></script>'
                  f'<script src="{root}assets/js/cpdmap.js"></script>')
    return page(root, "El CPD país por país · África 2027", body, extra_head=extra_head)

# ---------------------------------------------------------------- visados page
def render_visados():
    """Visados personales para pasaporte español, para entrar por carretera.

    La página no supone ningún itinerario: da la información de todos los
    países y viaje.js pone arriba los del viaje del Planificador, en orden y
    con sus fechas, entradas y fecha límite para pedir cada visado."""
    from data_visados import AUDIT_DATE, NIVELES, SOURCE_SHEET, VISADOS
    root = "../"
    nombres = {slug: name for slug, name, *_ in C}
    grupos = {slug: group for slug, _, group, *_ in C}
    orden = {slug: pos for slug, _, _, pos, *_ in C}

    secs = [("Portal", root), ("Planificador", root + "planificador/"), ("Mapa", root + "mapa/"), ("El perro", root + "perro/"),
            ("CPD", root + "cpd/"), ("Documentación", root + "documentacion/")]
    nav = navbar(root, secs + [("Tu viaje", "#tu-viaje"), ("Mapa de visados", "#mapa-visados"),
                               ("Todos los países", "#paises"), ("Plazos", "#plazos"),
                               ("Criterio", "#criterio")], "Visados")

    hero = f"""<header class="hero small">
  <div class="hero-txt">
    <span class="kicker">Pasaporte ordinario español · auditoría de {esc(AUDIT_DATE)}</span>
    <h1>Visados, país por país</h1>
    <p>Qué hay que llevar aprobado antes de cada frontera, qué se obtiene al llegar y dónde un
    eVisa <strong>no sirve para entrar por carretera</strong>. La clasificación es para entradas
    terrestres, no para una llegada en avión. Arriba, los países de tu viaje en el orden en que los cruzas.</p>
  </div>
</header>"""

    terrestres = {s: v for s, v in VISADOS.items() if v["ruta"] != "vuelo"}
    conteos = {nivel: sum(1 for v in terrestres.values() if v["nivel"] == nivel) for nivel in NIVELES}
    conclusion = callout(
        "warn", "La respuesta corta",
        f'De los <strong>{len(terrestres)} países con frontera terrestre</strong> estudiados, '
        f'<strong>{conteos["sin"]} no piden visado</strong>, <strong>{conteos["electronico"]} piden una autorización '
        f'electrónica previa</strong>, <strong>{conteos["presencial"]} un visado presencial previo</strong>, '
        f'<strong>{conteos["frontera"]} se resuelven al llegar</strong> y en <strong>{conteos["no_viable"]}</strong> '
        'hoy no es viable entrar.<br><br>'
        'Lo que manda aquí es la <strong>entrada terrestre</strong>. Costa de Marfil, Sierra Leona, '
        'Liberia, Gabón y Etiopía tienen procedimientos electrónicos asociados a aeropuertos que no '
        'sustituyen el visado consular en carretera. En Togo, Nigeria y Camerún se conserva una alerta '
        'para obtener confirmación escrita del puesto concreto.<br><br>'
        '<span class="figcap">Modalidad, condiciones y enlaces contrastados con el portal oficial de cada '
        'país y las recomendaciones del Ministerio de Asuntos Exteriores de España.</span>', raw=True)

    datos_mapa = {}
    for slug, v in VISADOS.items():
        color, etiqueta, _ = NIVELES[v["nivel"]]
        datos_mapa[slug] = {
            "slug": slug, "n": nombres.get(slug, slug.replace("-", " ").title()),
            "lvl": v["nivel"], "color": color, "lab": etiqueta,
            "resumen": v["resumen"], "accion": v["accion"],
            "entradas": v["entradas"], "coste": v["coste"],
            "alerta": v["alerta"], "oficial": v["oficial"], "maec": v["maec"],
            "vuelo": v["ruta"] == "vuelo",
            "href": root + f"paises/{slug}/" if slug in grupos else "",
        }
    cfg = {"root": root, "data": datos_mapa}
    tema = {"tema": "visados", "col": "Visado", "niveles": [[k, lab, col] for k, (col, lab, _) in NIVELES.items()],
            "data": {s: {"n": d["n"], "lab": d["lab"], "color": d["color"], "lvl": d["lvl"],
                         "corto": VISADOS[s]["accion"], "href": d["href"]} for s, d in datos_mapa.items()}}

    tu_viaje = '<section id="tu-viaje"><h2>Tu viaje</h2><div data-viaje-tema hidden></div></section>'

    leyenda = '<div class="cpdleg">' + "".join(
        f'<span class="cpdkey"><i style="background:{color}"></i><b>{esc(etiqueta)}</b> — {esc(desc)}</span>'
        for color, etiqueta, desc in NIVELES.values()
    ) + ('<span class="cpdkey"><i style="background:#cfd8dc"></i><b>Sin auditar</b> — fuera del '
         'inventario de visados.</span></div>')

    mapa = (f'<section id="mapa-visados"><h2>Mapa de visados</h2>'
            '<p>Con un viaje calculado en el Planificador, sus países van en color continuo y el resto más '
            'claro y con contorno discontinuo. Toca un país para ver la decisión, las fechas de tu viaje y '
            'los enlaces oficiales.</p>'
            f'<div id="visamap" class="mapbox tall"></div>{leyenda}'
            '<p class="figcap">Gris no significa «no necesita visado»: significa «fuera del inventario auditado».</p></section>')

    def _pais(slug):
        nombre = nombres.get(slug, slug.replace("-", " ").title())
        if slug in grupos:
            return f'<a href="{root}paises/{attr(slug)}/">{esc(nombre)}</a>'
        return esc(nombre)

    def _estado(v):
        color, etiqueta, _ = NIVELES[v["nivel"]]
        return f'<span class="st" style="background:{color};color:#fff">{esc(etiqueta)}</span>'

    def _fuentes(v):
        links = []
        if v["oficial"]:
            links.append(f'<a href="{attr(v["oficial"])}" target="_blank" rel="noopener">portal oficial</a>')
        if v["maec"]:
            links.append(f'<a href="{attr(v["maec"])}" target="_blank" rel="noopener">MAEC</a>')
        return " · ".join(links) or "—"

    def _detalle(v):
        texto = f'<strong>{esc(v["resumen"])}</strong><br>{esc(v["accion"])}'
        if v["entradas"]:
            texto += f'<br><span class="figcap">Modalidades: {esc(v["entradas"])}</span>'
        if v["coste"]:
            texto += f'<br><span class="figcap">{esc(v["coste"])}</span>'
        if v["alerta"]:
            texto += f'<br><span style="color:var(--amber)"><strong>Atención:</strong> {esc(v["alerta"])}</span>'
        return texto

    def _tabla(slugs):
        slugs = sorted(slugs, key=lambda s: nombres.get(s, s))
        filas = [[_pais(s) + (' <em class="figcap">(solo en avión)</em>' if VISADOS[s]["ruta"] == "vuelo" else ""),
                  _estado(VISADOS[s]), _detalle(VISADOS[s]), _fuentes(VISADOS[s])] for s in slugs]
        return table(["País", "Modalidad", "Qué hacer", "Fuentes"], filas,
                     row_attrs=[f'data-pais="{attr(s)}"' for s in slugs])

    REG = [("Norte y oeste de África", ("marruecos", "sahara-occidental", "argelia", "tunez", "libia", "mauritania", "senegal",
            "gambia", "guinea-bisau", "guinea", "sierra-leona", "liberia", "costa-de-marfil", "mali", "burkina-faso",
            "ghana", "togo", "benin", "niger", "nigeria", "cabo-verde")),
           ("África central", ("camerun", "chad", "rca", "guinea-ecuatorial", "gabon", "congo", "rd-congo", "santo-tome", "angola")),
           ("África oriental", ("egipto", "sudan", "sudan-del-sur", "eritrea", "etiopia", "yibuti", "somalia", "kenia",
            "uganda", "ruanda", "burundi", "tanzania")),
           ("África austral e islas", ("zambia", "malaui", "mozambique", "zimbabue", "botsuana", "namibia", "sudafrica",
            "lesoto", "esuatini", "madagascar", "comoras", "mauricio", "seychelles"))]
    vistos, bloques = set(), ""
    for titulo, lista in REG:
        ss = [x for x in lista if x in VISADOS]
        vistos.update(ss)
        bloques += f"<h3>{esc(titulo)}</h3>" + _tabla(ss)
    resto = [x for x in VISADOS if x not in vistos]
    if resto:
        bloques += "<h3>Otros</h3>" + _tabla(resto)
    paises = ('<section id="paises"><h2>Todos los países</h2>'
              '<p>Ordenados por región y alfabéticamente. Los de tu viaje llevan la marca «en tu viaje».</p>'
              + bloques + '</section>')

    previos = [x for x, v in terrestres.items() if v["nivel"] in ("electronico", "presencial")]
    plazos = ('<section id="plazos"><h2>Plazos para pedirlos</h2>'
        '<p>Los trámites previos no se pueden dejar para el mostrador fronterizo. En la tabla de «Tu viaje» '
        'tienes, para cada país que lo necesita, la fecha límite orientativa para pedirlo (60 días antes de '
        'entrar si es presencial, 30 si es electrónico) calculada con las fechas del Planificador.</p>'
        + bullets([
            "**Presenciales:** se tramitan desde Europa antes de salir. Si tu viaje entra dos veces en el mismo país, "
            "pide entrada múltiple o presupuesta dos visados, y comprueba que la validez llega a la última salida.",
            "**Electrónicos:** muchos empiezan a contar desde la emisión, no desde la entrada (Benín, Ghana): no los pidas "
            "demasiado pronto. Llévalos impresos.",
            "**Revalida** cada país entre 30 y 60 días antes de entrar y vuelve a comprobar el puesto terrestre 72 horas antes de cruzar.",
            f"**Piden trámite previo** {len(previos)} de los países con frontera terrestre: "
            + ", ".join(sorted(nombres.get(x, x) for x in previos)) + ".",
        ], bold_split=True)
        + '</section>')

    criterio = ('<section id="criterio"><h2>Criterio y trazabilidad</h2>'
        + bullets([
            "La categoría responde a la entrada turística con pasaporte ordinario español. Una eTA o un permiso electrónico obligatorio se pinta como electrónico aunque jurídicamente no se llame visado.",
            "Si el procedimiento electrónico solo entrega el visado en un aeropuerto, se clasifica como presencial, porque aquí se entra por carretera.",
            "Las fechas y el número de entradas no son fijos: salen del viaje que tengas en el Planificador y cambian con él.",
            "Los costes son orientativos porque pueden variar por moneda, comisión, duración o número de entradas. El importe vigente es siempre el del portal oficial en el momento de pagar.",
        ])
        + callout("", "Hoja de trabajo original",
            f'<a href="{attr(SOURCE_SHEET)}" target="_blank" rel="noopener">Visats Africa en Google Sheets</a> '
            f'(inventario inicial de visados). Revisión publicada: <strong>{esc(AUDIT_DATE)}</strong>.', raw=True)
        + '</section>')

    body = (nav + hero + '<main style="max-width:1200px">' + conclusion + tu_viaje + mapa + paises
            + plazos + criterio
            + f'<footer>ÁFRICA 2027 · Visados · auditoría {esc(AUDIT_DATE)}</footer></main>'
            + f'<script>var A27_VISAS = {json.dumps(cfg, ensure_ascii=False)};'
            + f'var A27_TEMA = {json.dumps(tema, ensure_ascii=False)};</script>'
            + '<script>window.addEventListener("load", function(){ if (typeof L !== "undefined" '
              '&& typeof a27VisaMap === "function") a27VisaMap("visamap", A27_VISAS); });</script>')
    extra_head = (f'<link rel="stylesheet" href="{root}assets/vendor/leaflet.css">'
                  f'<script src="{root}assets/vendor/leaflet.js"></script>'
                  f'<script src="{root}assets/js/visamap.js"></script>')
    return page(root, "Visados país por país · África 2027", body, extra_head=extra_head)

# ---------------------------------------------------------------- perro page
PERRO_MD = Path(__file__).parent / "docs" / "DOSSIER_PERRO.md"

def render_perro():
    """Sección propia del perro, generada desde docs/DOSSIER_PERRO.md.
    El markdown es la fuente única: se actualiza ese archivo y la página sale sola."""
    from md_mini import md_to_html
    from md_mini import md_headings
    root = "../"
    md = PERRO_MD.read_text(encoding="utf-8") if PERRO_MD.exists() else "# Dossier del perro\n\nPendiente."

    # El documento trae su propia portada, leyenda e índice; aquí sobran, porque
    # la página ya pone cabecera, leyenda y menú. Se empieza en el primer capítulo.
    _lines = md.split("\n")
    for _k, _l in enumerate(_lines):
        if _l.startswith("# ") and _k > 0:
            md = "\n".join(_lines[_k:])
            break

    # Índice lateral a partir de los encabezados de primer nivel
    tops = [(t, a) for t, a, lvl in md_headings(md, levels=(1,))]
    secs = [("Portal", root), ("Planificador", root + "planificador/"), ("Mapa", root + "mapa/"), ("Visados", root + "visados/"),
            ("Documentación", root + "documentacion/")]
    def _short(t):
        t = re.sub(r"^\d+[.)]\s*", "", t.split("·")[0].strip())   # fuera el "1. "
        if len(t) <= 20:
            return t
        cut = t[:20].rsplit(" ", 1)[0]                              # cortar por palabra
        return (cut or t[:20]) + "…"
    nav = navbar(root, secs + [("Tu viaje", "#tu-viaje"), ("Mapa del perro", "#mapa-perro"), ("Simple", "#perro-verde"),
                               ("Con permiso", "#perro-ambar"), ("Mal documentado", "#perro-naranja"),
                               ("No viable", "#perro-rojo")]
                 + [(_short(t), "#" + a) for t, a in tops[:6]], "El perro")

    hero = f"""<header class="hero small">
  <div class="hero-txt">
    <span class="kicker">Sección propia · se actualiza sobre la marcha</span>
    <h1>El perro</h1>
    <p>Todo lo que hace falta para cruzar África por tierra con el perro: entrada país por país,
    papeles, plazos, dónde puede estar y dónde no, salud durante el viaje y la vuelta a la UE.
    Cada afirmación lleva su nivel de confianza y su fuente. Arriba, los países de tu viaje en orden.</p>
  </div>
</header>"""

    leyenda = callout("", "Cómo leer esta sección",
        "Cada dato va etiquetado como <strong>[CONFIRMADO]</strong> (fuente oficial del país o varios "
        "testimonios coincidentes), <strong>[PROBABLE]</strong> (una sola fuente buena) o "
        "<strong>[SIN CONFIRMAR]</strong> (las fuentes se contradicen o callan). Lo que no se sabe se dice "
        "que no se sabe, y se indica a quién hay que escribir para cerrarlo. "
        "Las particularidades concretas de cada país (permisos, parques donde no entra, alojamiento y "
        "plan B) están además en el apartado del perro de su propia ficha.", raw=True)

    # --- mapa de países por dificultad, leído del propio dosier
    from perro_niveles import niveles as perro_niveles, NIVELES as PERRO_NIVELES
    from data_perro_contactos import CONTACTOS

    nombres = {slug: name for slug, name, *_ in C}
    grupos = {slug: group for slug, _, group, *_ in C}
    niv = perro_niveles(md)

    def _corta(s, n):
        s = (s or "").strip()
        return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"

    datos_mapa = {}
    for slug, d in niv.items():
        if slug not in grupos:
            continue                      # la UE no es un país del mapa de África
        color, lab, _desc = PERRO_NIVELES[d["nivel"]]
        c = CONTACTOS.get(slug, {})
        dias = c.get("cert_dias")
        datos_mapa[slug] = {
            "n": nombres.get(slug, d["nombre"]),
            "color": color, "lab": lab,
            "slug": slug,
            "org": esc(_corta(c.get("organismo"), 70)),
            "cert": (f"sí, validez {dias} días" if dias else ("sí, validez sin publicar" if c.get("cert") else "")),
            "nota": esc(_corta(d.get("nota"), 190)),
            "href": root + f"paises/{slug}/",
        }
    # Los estados insulares no tienen contorno en africa.geo.json: se dibujan
    # como punto, en el centro de sus propios PDIs, para que no desaparezcan.
    contornos = set()
    _geo = Path("assets/js/africa.geo.json")
    if _geo.exists():
        contornos = {f["properties"]["slug"] for f in json.loads(_geo.read_text())["features"]}

    def _centro(slug):
        f = Path("content/pois") / f"{slug}.json"
        if not f.exists():
            return None
        pts = [(p["lat"], p["lon"]) for p in json.loads(f.read_text())
               if isinstance(p.get("lat"), (int, float)) and isinstance(p.get("lon"), (int, float))]
        if not pts:
            return None
        lats = sorted(x for x, _ in pts); lons = sorted(y for _, y in pts)
        return lats[len(lats) // 2], lons[len(lons) // 2]

    puntos, _islas = [], []
    for slug in list(datos_mapa):
        if contornos and slug not in contornos:
            c = _centro(slug)
            if c:
                d = dict(datos_mapa.pop(slug))
                d["lat"], d["lon"] = c
                puntos.append(d)
                _islas.append(slug)

    cfg = {"root": root, "data": datos_mapa, "puntos": puntos}

    sin_ficha = sorted(nombres[s] for s in grupos if s not in niv)
    leyenda_mapa = '<div class="cpdleg">' + "".join(
        f'<span class="cpdkey"><i style="background:{c}"></i><b>{lab}</b> — {desc}</span>'
        for c, lab, desc in PERRO_NIVELES.values()
    ) + ('<span class="cpdkey"><i style="background:#cfd8dc"></i><b>Sin ficha</b> — '
         'países que el dosier todavía no clasifica.</span></div>')

    cuenta = {k: sum(1 for d in list(datos_mapa.values()) + puntos
                     if d["lab"] == PERRO_NIVELES[k][1]) for k in PERRO_NIVELES}
    total_clasificados = len(datos_mapa) + len(puntos)
    resumen = callout("warn", "La respuesta corta",
        f"<p>De los <strong>{total_clasificados} países</strong> que el dosier clasifica, "
        f"<strong>{cuenta['verde']}</strong> se cruzan con el certificado y poco más, "
        f"<strong>{cuenta['ambar']}</strong> piden permiso previo o imponen condiciones, "
        f"<strong>{cuenta['naranja']}</strong> no publican <em>ninguna</em> fuente oficial —ahí se viaja "
        f"con lo que dicen webs comerciales— y <strong>{cuenta['rojo']}</strong> son inviables o muy duros.</p>"
        "<p>El color es el mismo semáforo de las tablas del capítulo 2, leído directamente de ellas: el mapa "
        "no puede desmentir a la tabla. Si tu viaje entra dos veces en un país, cuenta con un permiso por "
        "entrada (ver el apartado 2.2 del dosier).</p>"
        + (f"<p class=\"figcap\">Sin clasificar todavía: {esc(', '.join(sin_ficha))}.</p>" if sin_ficha else ""),
        raw=True)

    mapa = (f'<section id="mapa-perro"><h2>El perro, país por país</h2>{resumen}'
            f'<div id="perromap" class="mapbox"></div>{leyenda_mapa}'
            '<p class="figcap">Toca cualquier país para ver quién emite el permiso, la validez del '
            'certificado sanitario y la nota clave. Con un viaje calculado, sus países van en color '
            'continuo y el resto más claro y rayado. Los cinco estados insulares —Cabo Verde, Santo Tomé y Príncipe, '
            'Comoras, Seychelles y Mauricio— salen como punto porque el fichero de contornos de la app '
            'no los trae.</p></section>')

    # --- «Tu viaje»: los países del viaje del Planificador, en orden
    tema = {"tema": "perro", "col": "Perro", "niveles": [[k, lab, col] for k, (col, lab, _) in PERRO_NIVELES.items()],
            "data": {s: {"n": d["n"], "lab": d["lab"], "color": d["color"],
                         "lvl": next((k for k, v in PERRO_NIVELES.items() if v[1] == d["lab"]), ""),
                         "corto": (("Permiso: " + _corta(CONTACTOS.get(s, {}).get("organismo"), 60).rstrip(".…") + ". ") if CONTACTOS.get(s, {}).get("organismo") else "")
                                  + (("Certificado válido " + str(CONTACTOS[s]["cert_dias"]) + " días: hacerlo justo antes de la frontera.") if CONTACTOS.get(s, {}).get("cert_dias") else ""),
                         "href": d["href"]} for s, d in list(datos_mapa.items()) + [(x["slug"], x) for x in puntos]}}
    tu_viaje = '<section id="tu-viaje"><h2>Tu viaje</h2><div data-viaje-tema hidden></div></section>'

    # --- tablas por nivel
    def tabla(nivel):
        filas, attrs = [], []
        for slug in sorted(set(datos_mapa) | set(_islas), key=lambda s: nombres.get(s, s)):
            d = niv[slug]
            if d["nivel"] != nivel:
                continue
            c = CONTACTOS.get(slug, {})
            dias = c.get("cert_dias")
            cert = (f"<strong>{dias} días</strong>" if dias else
                    ("sí, validez sin publicar" if c.get("cert") else "—"))
            org = esc(_corta(c.get("organismo"), 60)) or "—"
            if c.get("url"):
                org = f'<a href="{esc(c["url"])}" rel="noopener">{org}</a>'
                if c.get("url_generica"):
                    org += " <em>(portada genérica)</em>"
                elif not c.get("url_verificada"):
                    org += " <em>(no abre desde aquí)</em>"
            filas.append([f'<strong><a href="{root}paises/{slug}/">{esc(nombres.get(slug, slug))}</a></strong>',
                          org, cert, esc(_corta(d.get("nota"), 210)) or "—"])
            attrs.append(f'data-pais="{attr(slug)}"')
        return table(["País", "Quién lo emite", "Certificado", "Nota clave"], filas, row_attrs=attrs)

    bloques = ""
    for nivel, titulo, intro in [
        ("verde", "Verde — trámite simple",
         "La entrada está documentada y no hace falta permiso previo: se cruza con el certificado "
         "sanitario en regla. Son los países donde el perro no condiciona la etapa."),
        ("ambar", "Ámbar — con permiso o condiciones",
         "Se entra, pero hay que pedir permiso antes, respetar un plazo corto de certificado o cumplir "
         "requisitos añadidos. Es el grupo más numeroso y el que marca el calendario: casi todos los "
         "permisos se piden desde el país anterior."),
        ("naranja", "Naranja — mal documentado",
         "Ninguna fuente oficial del país dice qué hace falta. Lo que hay son webs comerciales, "
         "embajadas o el silencio. Se puede viajar, pero no se puede planificar: hay que escribir y "
         "conseguir respuesta por escrito antes de comprometer la etapa."),
        ("rojo", "Rojo — no viable o muy duro",
         "Cuarentena obligatoria, prohibición, o países a los que el perro directamente no va. Aquí la "
         "decisión no es de papeleo: es si el país entra o no en tu viaje."),
    ]:
        if not any(d["nivel"] == nivel for s, d in niv.items() if s in datos_mapa):
            continue
        bloques += (f'<section id="perro-{nivel}"><h2>{titulo}</h2><p>{intro}</p>'
                    + tabla(nivel) + '</section>')

    from enlaza_secciones import indice, enlazar_secciones
    cuerpo = enlazar_secciones(md_to_html(md, base_level=2), indice(md))
    body = (nav + hero + '<main style="max-width:1200px">' + leyenda + tu_viaje + mapa + bloques + cuerpo
            + "</main>"
            + f'<script>var A27_PERRO = {json.dumps(cfg, ensure_ascii=False)};'
            + f'var A27_TEMA = {json.dumps(tema, ensure_ascii=False)};</script>'
            + '<script>window.addEventListener("load", function(){ if (typeof L !== "undefined" '
              '&& typeof a27PerroMap === "function") a27PerroMap("perromap", A27_PERRO); });</script>')
    extra_head = (f'<link rel="stylesheet" href="{root}assets/vendor/leaflet.css">'
                  f'<script src="{root}assets/vendor/leaflet.js"></script>'
                  f'<script src="{root}assets/js/perromap.js"></script>')
    return page(root, "El perro · África 2027", body, extra_head=extra_head)

# ---------------------------------------------------------------- docs page
def render_docs():
    root = "../"
    secs = [("Portal", root), ("Planificador", root + "planificador/"), ("Mapa", root + "mapa/"), ("Visados", root + "visados/")]
    anchors = [("CPD", "#cpd"), ("Grenadier", "#grenadier"), ("Delica", "#delica"), ("Seguro", "#seguro"),
               ("Perro", "#perro"), ("Salud", "#salud"), ("Agua/Comb.", "#agua-combustible"),
               ("Drones", "#drones"), ("Starlink", "#starlink"),
               ("Seguridad", "#seguridad"), ("GPX", "#gpx")]
    nav = navbar(root, secs + anchors, "Documentación")

    cpd = (
        "<p>El Carnet de Passages en Douane es el «pasaporte del vehículo»: una garantía internacional "
        "que evita depositar fianza en cada aduana. <strong>Aquí solo está lo que se aplica en todos los "
        "países; el detalle país por país, con su color y su alternativa, está en "
        f'<a href="{root}cpd/">la sección CPD</a>.</strong></p>'
        + callout("warn", "Lo que hay que saber antes de decidir",
            "<p>Depende de por dónde pase tu viaje. Por tierra <strong>lo exigen</strong> Kenia (y, fuera de "
            "la red habitual, Egipto y Libia); <strong>es recomendable</strong> en Senegal, Gambia, Ghana, Nigeria y "
            "Sudáfrica (en Sudáfrica, Nigeria y Gambia las fuentes se contradicen), y <strong>el resto se "
            "resuelve con un permiso temporal en la propia frontera</strong>. La sección CPD te dice, arriba, "
            "qué países de tu viaje lo piden.</p>"
            "<p><strong>Sudáfrica está en disputa:</strong> SARS publica desde junio de 2026 un permiso "
            "temporal gratuito de seis meses que no nombra el carnet; el RACE la incluye entre los países "
            "en los que el CPD «es requerido» y el ADAC afirma que ese permiso «no sustituye al carnet» y que "
            "sin él hay depósito del arancel. <strong>Nigeria</strong>: el comunicado oficial de aduanas de "
            "enero de 2026 lista el CPD entre los documentos a presentar.</p>"
            f'<p>Las versiones enfrentadas, y a quién preguntar para cerrarlo, están en '
            f'<a href="{root}cpd/#disputa">CPD → Dónde las fuentes no coinciden</a>.</p>', raw=True)
        + bullets([
            "El RACE lo expide en exclusiva en España y solo a vehículos de matrícula española. Contacto publicado: eloy_gonzalo@race.es · +34 91 594 73 00.",
            "Documentación: permiso de circulación, ficha técnica, DNI del titular, solicitud y aval bancario de validez indefinida.",
            "Carnet de 25 hojas: 383,35 € cada vehículo (INEOS Grenadier y Delica). Aval: 13.700 € y 2.900 €. Costes bancarios de los avales: sin dato todavía. Validez de un año.",
            "Cada entrada y salida debe quedar sellada (par completo). Un sello que falte puede bloquear la devolución del aval: comprobarlo antes de salir de cada puesto.",
            "No cerrar el expediente hasta que el CPD vuelva con todos los pares de sellos, especialmente del último país.",
            "En Uganda el carnet no se reconoce y en Mozambique el TIP es obligatorio aunque se lleve; en Angola un sello mal puesto es justo lo que hace perder el aval. Llevarlo no exime de vigilarlo.",
            "Si el vehículo se embarca de vuelta desde Durban, Ciudad del Cabo o Walvis Bay, el carnet hace falta para el despacho portuario, y emitirlo desde África es inviable: es una decisión que se toma antes de salir.",
        ])
        + callout("", "Egipto y Libia",
            "Egipto es el caso clásico de carnet obligatorio en África (depósito de hasta el 200 % del valor "
            "del vehículo sin él); Libia figura en la lista del RACE sin ninguna fuente actual que lo "
            "confirme.")
    )
    grenadier = (
        "<p>El Ineos Grenadier está a nombre de una empresa: para sacarlo de España, importarlo temporalmente y cruzar fronteras hace falta un paquete de autorización societaria coherente con el CPD.</p>"
        + bullets([
            "Autorización original en francés, con membrete, sello y firma con facultades: identifica empresa, conductor(es), matrícula, VIN, fechas, países y autorización para conducir, exportar temporalmente, importar, asegurar y representar ante aduanas.",
            "Adjuntar certificado registral de la empresa, documento que acredite poderes del firmante, copia de su identificación y traducción jurada si RACE o una aduana la exige. Valorar firma notarial y apostilla.",
            "Si el conductor es también administrador, evitar una autoautorización ambigua: usar acuerdo/certificado societario emitido por otro órgano o fedatario.",
            "El CPD del Grenadier debe tramitarse con el titular registral; preguntar a RACE qué firmante y garantías acepta.",
        ])
    )
    delica = bullets([
        "Si Albert es propietario y conductor: originales del vehículo, seguro, CPD y pasaporte con datos coincidentes.",
        "Si otra persona puede conducirla o cruzar frontera con ella: autorización notarial del propietario en francés, con matrícula/VIN, países, fechas y facultades aduaneras.",
        "No cruzar ninguna frontera si el nombre del CPD, permiso de circulación, seguro y autorización crean contradicciones.",
    ])
    seguro = bullets([
        "La Carta Verde europea no cubre el África subsahariana: comprar responsabilidad civil local o regional en la primera frontera de cada bloque.",
        "África occidental (CEDEAO): pedir la Carte Brune para continuidad regional; verificar países cubiertos, vehículo, fechas, matrícula y conductor.",
        "África oriental y austral (COMESA): existe la Yellow Card regional equivalente — pedirla en la primera frontera del bloque.",
        "Conservar recibo y certificado por separado; fotografiar todos los documentos.",
        "Seguro de viaje de las personas: hospitalización, rescate y evacuación médica real desde zonas remotas, sin exclusión por 4x4, acampada o por los países de tu viaje.",
    ])
    perro = (
        "<p>Lo común a todas las fronteras. <strong>El detalle —permiso país por país, quién lo emite, "
        "a qué correo se escribe, plazos y dónde puede estar el perro y dónde no— está en "
        f'<a href="{root}perro/">la sección El perro</a>.</strong></p>'
        + callout("warn", "Esto no es un trámite ligero",
            "<p>De los 22 países mejor documentados del dosier, <strong>doce exigen permiso de importación previo "
            "confirmado</strong> y dos más lo piden con toda probabilidad; en el resto no hay fuente que lo "
            "aclare. Solo Marruecos y el Sáhara Occidental no piden ninguno. La sección El perro te dice, "
            "arriba, qué pide cada país de tu viaje.</p>"
            "<p>Los permisos se piden <strong>con semanas de antelación</strong>; los certificados "
            "sanitarios se emiten <strong>durante el viaje, días antes de cada frontera</strong>, porque caducan: "
            "en los países francófonos la ventana habitual es de <strong>48-72 horas</strong> (Senegal, "
            "Benín, Guinea, Mauritania), en el resto entre 7 y 10 días. Los «30 días» que circulan son la "
            "validez del modelo estadounidense de APHIS, no una norma del país.</p>", raw=True)
        + bullets([
            "Microchip legible y pasaporte europeo. Llevar lector propio: muchos puestos africanos no tienen.",
            "Vacuna antirrábica **siempre en vigor, sin un solo día de interrupción** durante todo el viaje, y **puesta en España antes de salir**, con validez que cubra hasta después del regreso. No revacunar en África: una vacuna puesta fuera de la UE rompe la vía de vuelta con el pasaporte.",
            "**Titulación de anticuerpos de rabia** hecha en la UE antes de salir y anotada en el pasaporte. Es la llave del retorno: con rabia y titulación anotadas antes de salir, el perro vuelve **solo con el pasaporte**, sin certificado ni espera de 90 días (Reg. (UE) 2026/131). También la exigen Marruecos (certificado ASE-3131 de salida temporal) y Angola.",
            "**Certificado veterinario internacional para cada frontera**, emitido en el país anterior. No se sacan en España: caducan antes de llegar.",
            "El certificado de salida de España para Marruecos es el **ASE-3131** (digital desde septiembre de 2025), tramitado por **CEXGAN** a través del veterinario colegiado, con examen clínico en las 24 h previas al ferry. Es la única gestión del viaje que depende de la administración española.",
            "**Sudáfrica y Namibia exigen cinco serologías negativas** (Brucella canis, Trypanosoma evansi, leishmania, dirofilaria y babesia), con métodos concretos y **hechas en los 30 días previos a la entrada**. Las de España sirven para decidir, no para entrar: se repiten en Sudáfrica (Onderstepoort, Pretoria) antes de Namibia.",
            "Desparasitación interna y externa al día; prevención de leishmania y dirofilariosis; botiquín canino, bozal (recomendado en fronteras y controles, no exigido) y correa de repuesto.",
            "Regla del proyecto: en cada parque o reserva, estado explícito (permitido / con condiciones / autorización escrita / prohibido / pendiente) y solución de cuidado verificada antes de dar la visita por resuelta. Separación máxima prevista, 2-3 días.",
            "Calor: nunca dejar al perro solo en un vehículo cerrado. Sombra, agua y protección de almohadillas; parar 15 minutos cada dos horas en tramos largos.",
        ], bold_split=False)
        + callout("", "Los dos bloqueos posibles",
            "<p>No es el volumen de papeleo lo que puede tumbar el viaje, sino dos cosas concretas: "
            "<strong>una leishmania positiva antes de salir</strong> (el 17 % de los perros españoles da "
            "positivo), que cerraría Namibia y Sudáfrica, y <strong>que se pase la fecha de la rabia en "
            "ruta</strong>. Todo lo demás admite gestionarse sobre la marcha.</p>", raw=True)
    )
    salud = bullets([
        "Visita al Centro de Vacunación Internacional con la lista de países de tu viaje (la tienes en el Planificador).",
        "Fiebre amarilla: certificado internacional obligatorio de facto en casi toda el África subsahariana; se pide al llegar desde países con riesgo.",
        "Malaria: profilaxis según la zona (el riesgo cubre casi toda el África subsahariana); mosquitera, repelente DEET, ropa larga al atardecer.",
        "Revisar hepatitis A/B, tifoidea, tétanos-difteria-tosferina, polio, meningocócica (Sahel en estación seca) y rabia preexposición.",
        "Agua y alimentos: filtración/desinfección redundante; sales de rehidratación; protocolo de diarrea y fiebre; no bañarse en aguas dulces (esquistosomiasis).",
        "Botiquín de expedición + medicación personal para 8 meses con recetas; copias en francés/inglés.",
    ])
    agua_combustible_general = (
        "<p>Ambos son puntos generales del proyecto: cada ficha de país detalla los puntos concretos verificados, pero el criterio y la estrategia son los mismos para cualquier viaje.</p>"
        + "<h3>Agua: no solo de beber</h3>"
        + "<p>Como vehículos de expedición autónomos (Grenadier y Delica) llevamos depósito propio de agua, y hay que distinguir dos necesidades que se resuelven de forma distinta:</p>"
        + bullets([
            "Agua de boca: la que se bebe y se cocina. Se trata siempre como no potable de origen y se pasa por el protocolo de potabilización del vehículo (filtro + purificación redundante — UV/químico) antes de consumirla, venga de donde venga.",
            "Agua de servicio: ducha, aseo personal, vajilla y limpieza. Se considera no potable y va separada del agua de boca. Un grifo, ducha, hotel, camping o gasolinera solo cuenta como recarga cuando existe un punto físico identificable y está documentado el acceso; la presencia de agua en una instalación no autoriza a conectar una manguera.",
            "Capacidad de reserva objetivo: autonomía mínima de 3–4 días de uso general por vehículo entre recargas, ampliable en tramos identificados como secos (Sáhara Occidental, Mauritania interior, Sahel).",
            "Cada ficha clasifica los puntos como recarga confirmada/publicada, acceso condicionado, solo ducha o descartado. Los condicionados exigen llamada o permiso el mismo día; los descartados se conservan en el texto precisamente para no depender de ellos.",
            "Llevar garrafas, manguera alimentaria, adaptadores, bomba y medios de filtración/desinfección. En una fuente comunitaria la población local tiene prioridad: no bloquear, no conectar sin permiso y pagar cuando corresponda.",
        ])
        + "<h3>Combustible: gasóleo y la regla de los 500 km</h3>"
        + bullets([
            "Ambos vehículos usan diésel: exigir siempre la calidad máxima disponible localmente (menor contenido de azufre dentro del estándar del país) y evitar surtidores informales o de garrafa salvo necesidad, por riesgo de agua o sedimentos en el gasóleo.",
            "Regla del proyecto: no debe haber más de 500 km entre dos puntos de repostaje fiables a lo largo del viaje. Cada ficha calcula la distancia entre las poblaciones con surtidor conocido del tramo y señala con una alerta cualquier hueco mayor de 500 km sin garantía.",
            "Llevar reserva propia (jerricán) dimensionada para cubrir el mayor hueco identificado en la ficha del país que se esté cruzando, no solo la autonomía de fábrica del depósito.",
            "Filtrar el gasóleo al repostar en surtidores dudosos (embudo con filtro/decantador) y llevar aditivo anti-agua/biocida de repuesto.",
            "Antes de cerrar cada tramo, contrastar los surtidores previstos en iOverlander y Tracks4Africa: ambas plataformas recogen comentarios recientes de otros overlanders sobre si un surtidor concreto tenía diésel, de qué calidad y a qué precio.",
        ])
        + callout("", "Verificación de agua y combustible", 'Cada punto se contrasta con la fuente más directa disponible —operador, registro o ficha geolocalizada— y con comentarios recientes cuando existen. <a href="https://ioverlander.com/" target="_blank" rel="noopener">iOverlander</a> y <a href="https://tracks4africa.co.za/" target="_blank" rel="noopener">Tracks4Africa</a> son apoyos, no una garantía: revisar fecha, condiciones y coordenadas antes de desviarse.', raw=True)
    )
    drones = bullets([
        "Regla general del viaje: ningún país africano permite volar «por defecto» — casi todos exigen registro o autorización previa, y varios prohíben la entrada del dron sin permiso de importación.",
        "Norma prudente: transportar el dron apagado, embalado y declarable; no volar en ningún país sin autorización escrita de su autoridad de aviación civil.",
        "Nunca volar cerca de aeropuertos, instalaciones militares, fronteras, multitudes ni áreas protegidas, tampoco con autorización genérica.",
        "Cada ficha indica la autoridad local (ANAC, ANACIM…), el procedimiento publicado y la decisión práctica.",
    ])
    starlink = bullets([
        "Comprobar en la cuenta que el plan Roam permite uso internacional y que el hardware está activado antes de salir de cobertura europea.",
        "Starlink limita el uso internacional (60 días por viaje según sus condiciones publicadas) y puede restringir el servicio en países no autorizados; revisar el estado país por país (cada ficha lo indica).",
        "Declarar el equipo en aduanas si se solicita; conservar factura, número de serie y prueba de titularidad. No usar en movimiento salvo en países que lo autoricen.",
        "Starlink no sustituye una baliza ni la mensajería satelital: mantener SIM/eSIM local + InReach o similar como canal independiente.",
    ])
    seguridad = (
        bullets([
            "No conducir de noche en ningún país. Ante un retraso: dormir en población o recinto vigilado y reanudar de día.",
            "Dos vehículos siempre juntos en pista; check-in diario a hora fija con un contacto en España y protocolo de escalado 6/12/24 h sin noticias.",
            "Ante un control: cortesía, documentos preparados en copias, no entregar originales fuera de ventanilla, no pagar sin recibo, no fotografiar puestos ni fuerzas de seguridad.",
            "Consultar MAEC España + France Diplomatie + FCDO antes de cada frontera (72 h) y registrar el viaje en el Registro de Viajeros del MAEC.",
            "Acampada libre solo con validación local; en ciudades, fronteras y áreas protegidas, recinto vigilado con espacio para ambos 4x4.",
            "Efectivo repartido, copias cifradas de documentos, y nada visible en los vehículos.",
        ])
    )
    gpx = bullets([
        "Preparar navegación para OsmAnd y Google Maps; comprobar la importación de cada GPX en OsmAnd (incluidos nombres con tildes).",
        "Separar tramos asfaltados, pistas sencillas y secciones de arena/navegación; definir autonomía mínima y punto de retorno por etapa.",
        "Guardar waypoints de combustible, agua, talleres, controles, campamentos, hospitales y salidas de emergencia.",
        "Dos copias offline por vehículo y una impresa con coordenadas de hospitales, consulados y fronteras.",
        "No convertir líneas de mapa en instrucciones de conducción: validar con fuentes recientes y guía local.",
    ])

    def s(i, sid, title, inner):
        return f'<section id="{sid}"><h2>{i} · {title}</h2>{inner}</section>'

    body = f"""{nav}
<header class="hero"><div style="padding:40px clamp(16px,4vw,48px) 18px">
  <div class="kicker">TRÁMITES Y PROTOCOLOS COMUNES A TODO EL VIAJE</div>
  <h1>Documentación general</h1>
  <p class="sub">Lo que se aplica a todos los países está aquí; cada ficha solo indica lo específico y si hace falta o no.</p>
</div></header>
<main>
{s(1,"cpd","Carnet de Passages en Douane (CPD)", cpd)}
{s(2,"grenadier","Ineos Grenadier de empresa", grenadier)}
{s(3,"delica","Mitsubishi Delica", delica)}
{s(4,"seguro","Seguros (vehículos y personas)", seguro)}
{s(5,"perro","El perro: requisitos comunes", perro)}
{s(6,"salud","Salud humana", salud)}
{s(7,"agua-combustible","Agua y combustible", agua_combustible_general)}
{s(8,"drones","Drones: regla general", drones)}
{s(9,"starlink","Starlink Roam", starlink)}
{s(10,"seguridad","Protocolo de seguridad y conducción", seguridad)}
{s(11,"gpx","GPX y navegación", gpx)}
<footer>ÁFRICA 2027 · Documentación general · <a href="{root}">Portal</a></footer>
</main>"""
    return page(root, "Documentación general · África 2027", body)

# ---------------------------------------------------------------- KML export
def kml_escape(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

# Same palette as MAP_JS's a27Color()/a27CatStyle() — kept in sync so the
# KML/My Maps layers match the in-app map exactly, not an approximation.
A27_COLOR_HEX = {"verde": "#2E7D32", "turquesa": "#1E7A8A", "marron": "#8B5A2B",
                 "naranja": "#D97B29", "morado": "#673AB7", "azul": "#2B6CB0",
                 "gris": "#666666", "ambar": "#C47F17"}
A27_CAT_HEX = {"hospital": "#B43A3A", "consular": "#673AB7", "frontera": "#5F6B72",
               "agua": "#1E88C7", "combustible": "#B8560D", "servicio": "#2B6CB0", "offroad": "#D4A017"}

# Google My Maps ignores KML <IconStyle><color> tinting on import (confirmed:
# stock shapes/star.png came back white/unfilled), so colors must be baked
# into the icon image itself. My Maps builds its own badge icons through this
# public compositing endpoint (captured live from the existing map's network
# requests) -- reusing it means the imported KML renders with the exact same
# rounded badge look the map already has, in any color we want.
def _onion_badge(hexcolor, glyph=None):
    color = hexcolor.lstrip("#").upper()
    names = "icons/onion/SHARED-mymaps-container-bg_4x.png,icons/onion/SHARED-mymaps-container_4x.png"
    if glyph:
        return (f"https://mt.google.com/vt/icon/name={names},icons/onion/{glyph}_4x.png"
                f"&highlight=ff000000,{color},ff000000&scale=2.0")
    return f"https://mt.google.com/vt/icon/name={names}&highlight=ff000000,{color}&scale=2.0"

# Glyphs already used by hand on the live My Maps for these categories
# (captured from the map's own network requests): estrella for POIs,
# hospital-h for hospitals, civic for consulados, car for fronteras.
_GLYPHS = {"hospital": "1807-hospital-h", "consular": "1548-civic", "frontera": "1538-car"}
_POI_GLYPH = "1502-shape_star"

def kml_style_for(p):
    """Return (style_id, href) for a map point, reusing the exact colors
    already established in the app and the exact icon glyphs already
    established on the live My Maps."""
    t = p.get("type")
    if t in A27_CAT_HEX:
        return (f"icon-{t}", _onion_badge(A27_CAT_HEX[t], _GLYPHS.get(t)))
    c = p.get("color", "ambar")
    return (f"icon-poi-{c}", _onion_badge(A27_COLOR_HEX.get(c, A27_COLOR_HEX["ambar"]), _POI_GLYPH))

_CAT_LABELS = {"hospital": "Hospital", "consular": "Consulado", "frontera": "Frontera",
               "agua": "Agua de servicio", "combustible": "Combustible", "servicio": "Servicio", "offroad": "4x4 y offroad"}
_POI_COLOR_LABELS = {"verde": "Verde", "turquesa": "Turquesa", "marron": "Marrón",
                      "naranja": "Naranja", "morado": "Morado", "azul": "Azul",
                      "gris": "Gris", "ambar": "Ámbar"}

def category_label(p):
    """Human label used as a KML ExtendedData column, so that after import
    My Maps' own 'Estilo individual > Agrupar por columna' can assign the
    matching icon once per value — the only styling path My Maps actually
    honors (it discards <IconStyle> from imported KML entirely)."""
    t = p.get("type")
    if t in _CAT_LABELS:
        return _CAT_LABELS[t]
    c = p.get("color", "ambar")
    return f"PDI · {_POI_COLOR_LABELS.get(c, 'Ámbar')}"

def point_desc_html(p, base_url=SITE_URL):
    desc = p.get("desc") or p.get("info") or ""
    html = ""
    img = poi_primary_img(p)
    if img:
        img_url = img if str(img).startswith("http") else base_url + img
        html += f'<img src="{kml_escape(img_url)}" width="320"/><br/>'
    if p.get("cat"):
        prio = p.get("prio") or ""
        html += f"<b>{kml_escape((prio + ' · ' if prio else '') + p['cat'])}</b><br/>"
    if desc:
        html += kml_escape(desc) + "<br/>"
    if p.get("dog"):
        html += f"<b>Perro:</b> {kml_escape(p['dog'])}<br/>"
    links = []
    if p.get("ficha"):
        links.append(f'<a href="{base_url}{p["ficha"]}">Ver ficha completa</a>')
    links.append(f'<a href="https://www.google.com/maps?q={p["lat"]},{p["lon"]}">Google Maps</a>')
    html += " · ".join(links)
    return html

def build_kml(name, points, base_url=SITE_URL):
    styles_used = {}
    pm = ""
    for p in points:
        style_id, href = kml_style_for(p)
        styles_used[style_id] = href
        cat_label = category_label(p)
        html = point_desc_html(p, base_url)
        pm += f"""
  <Placemark>
    <name>{kml_escape(p['name'])}</name>
    <description><![CDATA[{html}]]></description>
    <styleUrl>#{style_id}</styleUrl>
    <ExtendedData><SchemaData schemaUrl="#a27schema"><SimpleData name="categoria">{kml_escape(cat_label)}</SimpleData></SchemaData></ExtendedData>
    <Point><coordinates>{p['lon']},{p['lat']},0</coordinates></Point>
  </Placemark>"""
    style_defs = ""
    for style_id, href in sorted(styles_used.items()):
        style_defs += f"""
  <Style id="{style_id}"><IconStyle><Icon><href>{kml_escape(href)}</href></Icon></IconStyle></Style>"""
    schema = '\n  <Schema name="A27" id="a27schema"><SimpleField name="categoria" type="string"></SimpleField></Schema>'
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>{kml_escape(name)}</name>{schema}{style_defs}{pm}
</Document></kml>"""

def point_desc_plain(p):
    """Plain-text description for CSV import: My Maps shows each CSV column
    as a separate labeled field and does NOT render HTML inside a cell, so
    unlike point_desc_html() this stays free of tags."""
    parts = []
    if p.get("cat"):
        prio = p.get("prio") or ""
        parts.append((prio + " · " if prio else "") + p["cat"])
    desc = p.get("desc") or p.get("info") or ""
    if desc:
        parts.append(desc)
    if p.get("dog"):
        parts.append(f"Perro: {p['dog']}")
    return " — ".join(parts)

def build_csv(points, base_url=SITE_URL):
    """CSV alternative to build_kml(): unlike KML, My Maps exposes every
    column of an imported CSV/Sheet to 'Estilo individual > Agrupar por
    columna', so 'Categoria' here becomes stylable after import.
    Photo/Ficha/Maps are kept as bare URLs in their own columns (rather than
    HTML in Descripcion) since My Maps does not render HTML inside a CSV
    cell — it may auto-detect a bare image URL as a thumbnail and a bare
    URL as a clickable link."""
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Nombre", "Descripcion", "Foto", "Ficha", "Google Maps", "Categoria", "Latitude", "Longitude"])
    for p in points:
        img = poi_primary_img(p)
        img_url = (img if str(img).startswith("http") else base_url + img) if img else ""
        ficha_url = f'{base_url}{p["ficha"]}' if p.get("ficha") else ""
        maps_url = f'https://www.google.com/maps?q={p["lat"]},{p["lon"]}'
        w.writerow([p["name"], point_desc_plain(p), img_url, ficha_url, maps_url,
                    category_label(p), p["lat"], p["lon"]])
    return buf.getvalue()

# ---------------------------------------------------------------- build all
def main():
    (SITE / "assets/css").mkdir(parents=True, exist_ok=True)
    (SITE / "assets/js").mkdir(parents=True, exist_ok=True)
    (SITE / "assets/css/site.css").write_text(SITE_CSS, encoding="utf-8")
    (SITE / "assets/js/map.js").write_text(MAP_JS, encoding="utf-8")

    pages = {}  # path -> html

    # country registry for portal
    countries = []
    for slug, name, group, order, seguridad, frontera, visado, cpd, perro, nota in C:
        entry = {"slug": slug, "name": name, "group": group, "order": order, "estado": "borrador"}
        if slug in FULL:
            d = FULL[slug]
            entry["estado"] = "completa"
            entry["verificado"] = d.get("verificado", False)
            entry["img"] = d["hero_img"]
            metas = {"senegal": "Diama → Kalifourou · 17–21 días · rev. 8 sep 2026",
                     "mauritania": "Guerguerat → Diama · rev. 6 sep 2026"}
            entry["meta"] = metas.get(slug, f"{len(d['pois'])} PDIs · rev. {d['revision']}")
            pages[f"paises/{slug}/index.html"] = render_ficha(d)
            if d.get("historia_resumen"):
                pages[f"paises/{slug}/historia/index.html"] = render_historia(d)
        else:
            entry["meta"] = seguridad if seguridad != "—" else ""
            pages[f"paises/{slug}/index.html"] = render_stub(slug, name, group, seguridad, frontera, visado, cpd, perro, nota)
        countries.append(entry)

    pages["index.html"] = render_portal(countries)

    all_points, all_lines = [], []
    for d in FULL.values():
        all_points += map_points(d, with_ficha=True)
        all_lines += map_lines_general(d) + off_lineas(d)
    pages["mapa/index.html"] = render_map_page(all_points, all_lines)
    pages["documentacion/index.html"] = render_docs()
    pages["perro/index.html"] = render_perro()
    pages["cpd/index.html"] = render_cpd()
    pages["visados/index.html"] = render_visados()
    # Planificador = el de puntos; el anterior sigue en /planificador-clasico/ (sus viajes guardados no se pierden)
    pages["planificador-clasico/index.html"] = render_presupuesto(FULL, C, navbar, VERSION)
    # Proyecto aparte (beta): el viaje punto a punto. No toca la página anterior.
    from planificador_puntos_page import render as render_pp
    pages["planificador/index.html"] = render_pp(FULL, navbar, VERSION)
    pages["planificador-puntos/index.html"] = page("../", "Planificador · África 2027",
        '<main><p style="margin-top:30px">El planificador por puntos es ahora el <a href="../planificador/">Planificador</a>.</p></main>'
        '<script>location.replace("../planificador/" + location.hash);</script>')
    # Dirección antigua: redirige al Planificador conservando el ancla.
    pages["presupuesto/index.html"] = page("../", "Planificador · África 2027",
        '<main><p style="margin-top:30px">El presupuesto ahora es el <a href="../planificador/">Planificador</a>.</p></main>'
        '<script>location.replace("../planificador/" + location.hash);</script>')

    name_by_slug = {slug: name for slug, name, *_ in C}
    countries_for_admin = [{"slug": slug, "name": name_by_slug.get(slug, slug)}
                            for slug in sorted(FULL) if (POIS_DIR / f"{slug}.json").exists()]
    admin_root = "../"
    admin_body = navbar(admin_root, [("Portal", admin_root), ("Documentación", admin_root + "documentacion/")], "Panel de edición")
    admin_body += render_admin(countries_for_admin)
    pages["admin/index.html"] = page(admin_root, "Panel de edición · África 2027", admin_body,
                                      extra_head=f"<style>{ADMIN_CSS}</style>")

    (SITE / "assets/js/points.json").write_text(json.dumps(all_points, ensure_ascii=False), encoding="utf-8")
    # Ficha completa de cada PDI para el Planificador por puntos (clave = id «pais-n»):
    # la misma que abre el mapa general con «Ver ficha ampliada», sin salir del planificador.
    detalle = {}
    for q in all_points:
        if q.get("type") == "poi" and q.get("ficha") and "#poi-" in q["ficha"]:
            detalle[q["ficha"].split("/")[1] + "-" + q["ficha"].split("#poi-")[1]] = q
    for _s, _d in FULL.items():
        for _x in _d.get("offroad", {}).get("puntos", []):
            detalle[f"{_s}-ox{_x['n']}"] = off_detalle(_s, _x)
    (SITE / "assets/js/pdi-detalle.json").write_text(json.dumps(detalle, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Planificador por puntos (fase 1): puntos con días y perro, fronteras con sus dos países.
    from planificador_puntos import construir as construir_pp, informe as informe_pp
    from data_ruta import FRONTERAS as _FR, ISLAS as _ISLAS
    datos_pp, dudas_pp = construir_pp(FULL, C, _FR, _ISLAS)
    (SITE / "assets/js/planificador-puntos.json").write_text(
        json.dumps(datos_pp, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (SITE / "audit/planificador-puntos-datos.md").write_text(informe_pp(datos_pp, dudas_pp), encoding="utf-8")
    # Puntos creados con el creador de puntos que esperan revisión
    rev = []
    for _s, _d in sorted(FULL.items()):
        for _p in _d.get("pois", []):
            if (_p.get("propio") or {}).get("revisar"):
                rev.append(f"| {_s} | PDI {_p.get('n')} | {_p['name']} | {_p['propio'].get('creado', '')} | {len(poi_photos(_p))} fotos |")
        for _l in _d.get("logistics", []):
            if (_l.get("propio") or {}).get("revisar"):
                rev.append(f"| {_s} | {_l.get('cat', '')} | {_l['name']} | {_l['propio'].get('creado', '')} | — |")
    (SITE / "audit/pdi-por-revisar.md").write_text(
        "# Puntos creados con el creador, pendientes de revisar\n\n"
        "Al revisarlos: comprobar ubicación, acceso, seguridad (MAEC), fotos, perro y días; "
        "después quitar `propio.revisar` (o ponerlo a false) en content/pois o content/ficha.\n\n"
        + ("| País | Tipo | Nombre | Creado | Fotos |\n|---|---|---|---|---|\n" + "\n".join(rev) if rev else "Ninguno.") + "\n",
        encoding="utf-8")

    # Cualquier referencia externa del texto (URL, dominio, correo o fuente
    # conocida) se convierte en enlace cliclable antes de escribir la página.
    n_enlaces = 0
    profundas = destinos_conocidos()
    for path, html_text in pages.items():
        if path != "admin/index.html":          # el panel de edición se deja intacto
            nuevo = enlazar_fuentes(html_text, profundas)
            n_enlaces += nuevo.count('class="fuente"')
            html_text = nuevo
        # El HTML puede llegar por red mientras una versión anterior del PWA aún
        # controla la pestaña. Versionar los recursos críticos impide mezclar el
        # marcado nuevo del carrusel/mapa con CSS o JavaScript antiguos.
        for asset in ("assets/css/site.css", "assets/js/map.js", "assets/js/cpdmap.js",
                      "assets/js/visamap.js", "assets/js/presupuesto-xlsx.js", "assets/js/estancias.js", "assets/js/presupuesto.js",
                      "assets/js/viaje.js", "assets/js/planificador-puntos.js", "assets/js/perromap.js",
                      "assets/js/creador-pdi.js", "assets/js/fotos-4x4.js"):
            html_text = html_text.replace(asset + '"', asset + f'?v={huella(SITE / asset)}"')
        f = SITE / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html_text, encoding="utf-8")

    # manifest
    (SITE / "manifest.webmanifest").write_text(json.dumps({
        "name": "África 2027", "short_name": "África 2027",
        "description": "Fichas operativas de la expedición overland África 2027",
        "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#16324F", "theme_color": "#16324F", "lang": "es",
        "icons": [
            {"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "assets/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    # Service worker. Solo se guarda por adelantado la «carcasa» (páginas, CSS,
    # JS y datos pequeños); fotos, KML y el panel de edición se guardan al usarlos.
    # Cada entrada lleva la huella de su contenido: al publicar una versión nueva,
    # el PWA copia de la caché anterior lo que no ha cambiado y solo baja el resto.
    PRECACHE_DIRS = ("assets/css/", "assets/js/", "assets/vendor/", "assets/icons/")
    PRECACHE_FUERA = {"assets/js/points.json"}          # 3 MB: solo para «guardar fotos»
    versionados = {"assets/css/site.css", "assets/js/map.js", "assets/js/cpdmap.js", "assets/js/visamap.js",
                   "assets/js/presupuesto-xlsx.js", "assets/js/estancias.js", "assets/js/presupuesto.js", "assets/js/viaje.js",
                   "assets/js/planificador-puntos.js", "assets/js/perromap.js", "assets/js/creador-pdi.js",
                   "assets/js/fotos-4x4.js"}
    precache = {}
    for rel in sorted(pages):
        if rel == "admin/index.html" or not (SITE / rel).exists():
            continue
        clave = "./" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)
        precache[clave] = huella(SITE / rel)
    for f in sorted(SITE.joinpath("assets").rglob("*")):
        rel = f.relative_to(SITE).as_posix()
        if f.is_file() and rel.startswith(PRECACHE_DIRS) and rel not in PRECACHE_FUERA and not f.name.startswith("."):
            h = huella(f)
            precache["./" + rel + (f"?v={h}" if rel in versionados else "")] = h
    precache["./manifest.webmanifest"] = huella(SITE / "manifest.webmanifest")
    sw = ("const VERSION = 'a27-" + VERSION + "';\nconst PRECACHE = " + json.dumps(precache, indent=0) + ";\n" + r"""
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
""")
    (SITE / "sw.js").write_text(sw, encoding="utf-8")

    # KML exports for My Maps (layer strategy: 9 country-group layers + 1 services)
    kml_dir = SITE / "assets/kml"
    kml_dir.mkdir(parents=True, exist_ok=True)
    layer_groups = {
        "01 Marruecos-Mauritania": ["marruecos", "sahara-occidental", "mauritania"],
        "02 Senegal-Sierra Leona": ["senegal", "guinea", "sierra-leona"],
        "03 Liberia-Nigeria": ["liberia", "costa-de-marfil", "ghana", "togo", "benin", "nigeria"],
        "05 Camerun-Angola": ["camerun", "gabon", "congo", "rd-congo", "angola"],
        "06 Namibia-Sudafrica": ["namibia", "sudafrica"],
        "07 Mozambique-Kenia": ["mozambique", "malaui", "tanzania", "kenia"],
        "08 Etiopia-Egipto": ["etiopia", "sudan", "egipto"],
        "09 Alternativas": ["gambia", "lesoto", "esuatini", "zimbabue", "botsuana",
                             "zambia", "uganda", "ruanda", "yibuti"],
        "11 Fuera de ruta": ["tunez", "burundi", "mauricio", "seychelles", "comoras", "santo-tome", "cabo-verde", "guinea-ecuatorial", "somalia", "eritrea", "sudan-del-sur", "rca", "chad", "niger", "burkina-faso", "libia", "argelia", "guinea-bisau", "madagascar", "mali"],
    }
    for lname, slugs in layer_groups.items():
        pts = []
        for s in slugs:
            if s in FULL:
                pts += [p for p in map_points(FULL[s], with_ficha=True) if p["type"] == "poi"]
        if pts:
            (kml_dir / f"{lname}.kml").write_text(build_kml(f"África 2027 · {lname}", pts), encoding="utf-8")
            (kml_dir / f"{lname}.csv").write_text(build_csv(pts), encoding="utf-8")
    services = []
    for d in FULL.values():
        services += [p for p in map_points(d, with_ficha=True) if p["type"] != "poi"]
    (kml_dir / "10 Emergencias y logistica.kml").write_text(build_kml("África 2027 · Emergencias y logística", services), encoding="utf-8")
    (kml_dir / "10 Emergencias y logistica.csv").write_text(build_csv(services), encoding="utf-8")

    # La reconstrucción no se considera válida si altera el diseño aprobado
    # de las fichas o el estado inicial de la leyenda del mapa.
    subprocess.run([sys.executable, str(SITE / "tools/validate_ui_contract.py")], check=True)
    print("pages:", len(pages), "| precache:", len(precache), f"({sum((SITE / (k[2:].split('?')[0] or 'index.html') if not k.endswith('/') else SITE / k[2:] / 'index.html').stat().st_size for k in precache) / 1e6:.1f} MB)", "| version:", VERSION)

if __name__ == "__main__":
    main()
