# -*- coding: utf-8 -*-
"""Página /planificador/: el Planificador (por puntos). El viaje se hace punto a punto.

El planificador anterior, por países, sigue en /planificador-clasico/ (presupuesto_page.py).
Archivos propios (assets/js/planificador-puntos.js) y viajes guardados aparte.
Usa los datos de assets/js/planificador-puntos.json (planificador_puntos.py).
"""
import json

import data_ruta as RT
from data_countries import C, REGION
from presupuesto_page import datos as datos_presupuesto
from site_common import esc, page, callout, bullets
from planificador_puntos import PISTAS
from pathlib import Path as _P
ZONAS = json.loads((_P(__file__).with_name("zonas_riesgo.json")).read_text(encoding="utf-8"))
import data_presupuesto as P
from precios_auto import aviso_fuente

JS = "planificador-puntos.js"


def config(FULL):
    D = datos_presupuesto(FULL, C)
    PA = D["ruta"]["paises"]
    nombres = {c[0]: c[1].split(" (")[0] for c in C}
    paises = {}
    for s, n in nombres.items():
        p = PA.get(s)
        paises[s] = {"n": n, "r": REGION.get(s, ""), "cf": s in RT.CONFLICTO, "isla": s in RT.ISLAS,
                     "pos": p["pos"] if p else None,
                     "rec": [{"id": o["id"], "l": o["l"], "pts": o["pts"]} for o in (p["opts"] if p else [])
                             if not o["id"].startswith("R")]}
    fronteras = []
    for a, b, tipo, nota in RT.FRONTERAS:
        a, b = ("angola" if a == "cabinda" else a), ("angola" if b == "cabinda" else b)
        if a != b:
            fronteras.append([a, b, tipo])
    ferris = [{"id": f[0], "pais": f[1], "origen": f[2], "puerto": f[3], "pos": [f[4], f[5]], "naviera": f[6],
               "h": f[7], "frec": f[8], "km_eu": f[12], "coche_ida": f[9], "coche_vuelta": f[10], "pax": f[11], "gas": f[13],
               "nota": f[14], "fuente": f[15]}
              for f in RT.FERRIES]
    return {"paises": paises, "fronteras": fronteras, "ferris": ferris, "ferry_pref": RT.FERRY_PREFERIDO,
            "salida": RT.SALIDA, "regreso": RT.REGRESO_PREVISTO, "ritmo_v": RT.RITMO_VISITA, "ritmo_t": RT.RITMO_TRANSITO, "zonas": ZONAS, "origen": RT.ORIGEN, "pistas": PISTAS, "bud": presupuesto(D, nombres)}


def presupuesto(D, nombres):
    import data_importacion as IMP
    import data_estancias as EST
    """Precios del Planificador clásico (mismos valores y mismas claves de ajuste)."""
    bud = {"fecha": D["fecha"], "factor": D["factor"], "desvios": D["desvios"], "vehiculos": D["vehiculos"],
           "params": D["params"], "perro_ferry": D["perro_ferry"], "gas_sin_dato": P.GASOIL_SIN_DATO,
           "gas_eu": RT.GASOIL_EUROPA, "gpp_fecha": P.GPP_FECHA, "paises": {}, "vreg": EST.regionales()}
    for s in nombres:
        g, v, t = P.GASOIL.get(s), P.VISADOS.get(s), P.TASAS.get(s)
        aviso = aviso_fuente(v[2]) if v else ""
        bud["paises"][s] = {
            "gas": g[0] if g else None, "gas_fuente": g[1] if g else "", "gas_fecha": g[2] if g else "", "gas_nota": g[3] if g else "",
            "vis": 0 if s in P.SIN_VISADO else (v[0] if v else None),
            "vis_txt": "Sin visado" if s in P.SIN_VISADO else (v[1] if v else "Sin importe localizado"),
            "vis_url": v[2] if v and s not in P.SIN_VISADO else "",
            **({"vis_aviso": aviso} if aviso and s not in P.SIN_VISADO else {}),
            "tasa": t[0] if t else 0, "tasa_txt": t[1] if t else "",
            "im": IMP.para(s), "vz": EST.para(s),
        }
    return bud


CSS = """
.pp-wrap{display:grid;grid-template-columns:minmax(0,1fr) clamp(400px,31vw,480px);gap:14px;align-items:start;margin:12px 0}
#pp-mapa{height:calc(100vh - 110px);min-height:460px;border-radius:12px;border:1px solid var(--line);background:var(--surface2)}
.pp-panel{min-width:0;overflow-x:hidden;position:sticky;top:60px;max-height:calc(100vh - 80px);overflow:auto;border:1px solid var(--line);border-radius:12px;background:var(--surface);font-family:"Archivo",sans-serif}
.pp-sec{padding:12px 14px;border-top:1px solid var(--line)}
.pp-sec:first-child{border-top:0}
.pp-sec h3{font-size:12px;letter-spacing:.12em;text-transform:uppercase;margin:0 0 8px;color:var(--ink-soft);display:flex;justify-content:space-between;align-items:center;gap:8px}
.pp-sec h3 .cnt{font-weight:600;letter-spacing:0;text-transform:none;font-size:12px}
.pp-ida h3{color:#1E7A8A}.pp-vuelta h3{color:#B7791F}
.pp-lista{list-style:none;margin:0;padding:0;min-height:34px;border:1px dashed transparent;border-radius:8px}
.pp-lista:empty{border-color:var(--line)}
.pp-lista:empty::after{content:"Toca puntos en el mapa y añádelos aquí";display:block;padding:8px;font-size:12.5px;color:var(--ink-soft)}
.pp-it{display:grid;grid-template-columns:14px 24px minmax(0,1fr) auto;gap:6px;align-items:center;padding:6px 4px;border-bottom:1px solid var(--line);font-size:13.5px}
.pp-it:last-child{border-bottom:0}
.pp-h{cursor:grab;color:var(--ink-soft);user-select:none;touch-action:none;padding:6px 4px;font-size:18px;line-height:1}.pp-h:hover{color:var(--ink)}.pp-it.sortable-chosen{background:var(--amber-bg)}.sortable-fallback{opacity:.9;box-shadow:0 6px 18px rgba(0,0,0,.25)}.pp-b[disabled]{opacity:.4;cursor:default}
.pp-n{width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#fff}
.pp-ida .pp-n{background:#1E7A8A}.pp-vuelta .pp-n{background:#C47F17}
.pp-t{min-width:0}.pp-t strong{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.pp-t small{color:var(--ink-soft);font-size:11.5px}
.pp-a{display:flex;gap:3px;align-items:center}
.pp-a input{width:54px;font:inherit;font-size:12.5px;padding:3px 4px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink);text-align:right}
.pp-a input.edited{border-color:var(--amber);background:var(--amber-bg)}
.pp-b{font:inherit;font-size:12px;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:6px;padding:3px 6px;cursor:pointer;line-height:1.2}
.pp-b[aria-pressed="true"]{border-color:var(--amber);background:var(--amber-bg)}
.pp-b.x{color:#B43A3A}
.pp-b.big{font-size:13px;font-weight:600;padding:7px 10px}
.pp-b.ida{background:#1E7A8A;border-color:#1E7A8A;color:#fff}.pp-b.vuelta{background:#C47F17;border-color:#C47F17;color:#fff}
.pp-vact{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px;padding:8px 10px;border-radius:8px;background:var(--surface2);border-left:4px solid #1E7A8A;margin-bottom:4px}
.pp-vact .lbl{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-soft)}
.pp-vact b{font-size:14.5px}.pp-vact small{flex:1 1 100%;font-size:12px;color:var(--ink-soft)}
.pp-vact.borrador{border-left-color:#B43A3A}
.pp-hist{display:flex;gap:4px;margin-left:auto;text-transform:none;letter-spacing:0}.pp-hist .pp-b{font-size:11.5px;padding:2px 6px}
.pp-td{width:44px;font:inherit;font-size:11.5px;padding:1px 3px;border:1px solid var(--line);border-radius:5px;background:var(--surface);color:var(--ink);text-align:right}
.pp-td.edited{border-color:var(--amber);background:var(--amber-bg)}
.pp-fin:empty{display:none}.pp-fin{margin:6px 0 2px}
.pp-fin-fila{display:grid;grid-template-columns:24px minmax(0,1fr);gap:6px;align-items:center;padding:6px 4px;border-top:1px dashed var(--line);font-size:13.5px}
.pp-fin-fila .pp-t strong{white-space:normal}.pp-fin-n{background:#5F6B72!important}
.pp-fin-txt{font-size:12.5px;color:var(--ink-soft);padding:7px 9px;border-radius:7px;background:var(--surface2);border-left:3px solid var(--amber)}
.pp-nm{display:flex;align-items:center;gap:2px;min-width:0}.pp-nm .pp-ver{min-width:0}
.pp-lapiz{opacity:.5;font-size:12px;margin-left:5px;font-weight:400}.pp-ren:hover .pp-lapiz,.pp-ren:focus-visible .pp-lapiz{opacity:1}
.pp-lapiz-b{border:0;background:none;cursor:pointer;color:var(--ink-soft);padding:0 3px;font-size:13px;flex:none}.pp-lapiz-b:hover{color:var(--teal)}
.pp-ren-in{width:100%;min-width:0;font:inherit;font-size:13.5px;font-weight:600;padding:2px 5px;border:1px solid var(--teal);border-radius:5px;background:var(--surface);color:var(--ink)}
.pp-seg{display:inline-flex;border:1px solid var(--line);border-radius:9px;overflow:hidden;margin:4px 0 10px}
.pp-seg button{font:inherit;font-weight:700;font-size:14px;padding:7px 18px;border:0;background:var(--surface);color:var(--ink-soft);cursor:pointer}
.pp-seg button+button{border-left:1px solid var(--line)}.pp-seg button.on{background:#9C4221;color:#fff}
.pp-cpd-cmp{margin:4px 0 8px}.pp-cpd-veh{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;margin:4px 0 8px;color:var(--ink-soft)}
.pp-cpd-veh label{display:inline-flex;gap:5px;align-items:center;color:var(--ink);cursor:pointer}
.pp-cpd-av{font-size:13px;margin:4px 0;padding:6px 10px;border-radius:7px;background:rgba(224,138,30,.13);border-left:3px solid #E08A1E}
.pp-cpd-av.no{background:rgba(180,58,58,.14);border-left-color:#B43A3A}
.pp-fiab{font-size:11px;font-weight:700;letter-spacing:.02em;margin-left:4px}
.pp-imp-t tr.pp-imp-no td{background:rgba(180,58,58,.12)}
.pp-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0}
.pp-row label{font-size:12.5px;color:var(--ink-soft);display:flex;gap:6px;align-items:center}
.pp-row select,.pp-row input{font:inherit;font-size:13px;padding:5px 7px;border:1px solid var(--line);border-radius:7px;background:var(--surface);color:var(--ink)}
.pp-row select{max-width:100%;min-width:0}
.pp-row label.full{flex:1 1 100%;min-width:0}.pp-row label.full select{flex:1;width:100%}
.pp-sum{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:4px 0 8px}
.pp-sum div{background:var(--surface2);border-radius:8px;padding:7px 8px}
.pp-sum b{display:block;font-size:17px;font-variant-numeric:tabular-nums}
.pp-sum span{font-size:11px;color:var(--ink-soft);text-transform:uppercase;letter-spacing:.08em}
.pp-avisos{list-style:none;margin:4px 0 0;padding:0;font-size:12.5px;max-height:320px;overflow:auto}
.pp-avdet{margin-top:8px}.pp-avdet>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:8px;padding:6px 10px;border-radius:7px;background:var(--amber-bg);border-left:4px solid var(--amber);font-size:13px;font-weight:700}
.pp-avdet>summary::-webkit-details-marker{display:none}.pp-avdet>summary::after{content:'▾';margin-left:auto;transition:transform .15s}.pp-avdet[open]>summary::after{transform:rotate(180deg)}
.pp-avdet>summary .r{color:var(--red)}.pp-avdet.rojo>summary{background:var(--red-bg);border-left-color:var(--red)}
.pp-avisos li{padding:6px 9px;border-radius:7px;margin:5px 0;background:var(--amber-bg);color:var(--ink);border-left:4px solid var(--amber)}
.pp-avisos li.ir{cursor:pointer}.pp-avisos li.ir:hover,.pp-avisos li.ir:focus-visible{filter:brightness(1.08);outline:2px solid var(--teal);outline-offset:1px}
.pp-avisos li .ver{display:inline;margin-left:6px;white-space:nowrap;font-size:11.5px;font-weight:700;color:var(--link)}
.pp-avisos li.rojo{background:var(--red-bg);color:var(--ink);border-left-color:var(--red)}
.pp-avisos li.rojo strong{color:var(--red)}
.pp-paises{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.pp-paises span{font-size:11.5px;border-radius:99px;padding:2px 8px;border:1px solid var(--line)}
.pp-paises span.fuera{border-color:#B43A3A;color:#B43A3A}
.pp-tira{display:flex;height:14px;border-radius:7px;overflow:hidden;margin:8px 0 2px}
.pp-tira i{display:block;height:100%}
.pp-pop{font-family:"Archivo",sans-serif;min-width:220px}
.pp-pop strong{font-size:14px;display:block;margin-bottom:2px}
.pp-pop .meta{font-size:12px;color:#5F6B72;margin-bottom:6px}
.pp-pop .perro{font-size:11.5px;display:inline-block;border-radius:99px;padding:1px 7px;margin-bottom:6px}
.pp-pop .perro.si{background:#E5F1E5;color:#2E7D32}.pp-pop .perro.condiciones{background:#FCF1DA;color:#9A6410}.pp-pop .perro.no{background:#F6E1E1;color:#B43A3A}.pp-pop .perro.sin_dato{background:#EEF0F1;color:#5F6B72}
.pp-pop .acc{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
.pp-pop img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;border-radius:6px;margin-bottom:8px;background:#EEF0F1}
.pp-pop .a27-map-summary{font-size:12.5px;line-height:1.4;margin-bottom:6px;-webkit-line-clamp:4}
@media (max-width:600px){.pp-pop img{aspect-ratio:2/1}.pp-pop .a27-map-summary{-webkit-line-clamp:3}}
.pp-pop .pp-cargando{display:block;font-size:12px;color:#5F6B72;margin-bottom:6px}
.pp-pop .lnk{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:8px;font:700 12px/1.35 "Archivo",sans-serif}
.pp-pop .lnk a{color:var(--teal)}
.pp-pop .a27-popup-expand{font-size:12.5px}
.pp-ver{appearance:none;border:0;background:none;padding:0;margin:0;font:inherit;color:inherit;text-align:left;cursor:pointer;display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.pp-ver:hover,.pp-ver:focus-visible{color:var(--teal);text-decoration:underline}
.pp-dlg-acc{display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:12px 18px;border-top:1px solid var(--line);background:var(--surface);position:sticky;bottom:0}
.pp-dlg-acc .en{font:600 12.5px "Archivo",sans-serif;color:var(--ink-soft);margin-right:4px}
.pp-mk{border-radius:50%;color:#fff;font:700 11px "Archivo",sans-serif;display:flex;align-items:center;justify-content:center;border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,.35)}
.pp-mk.ida{background:#1E7A8A}.pp-mk.vuelta{background:#C47F17}.pp-mk.libre{border-style:dashed}
.pp-mk.sel{background:#D6336C;border-width:3px;font-size:13px;box-shadow:0 0 0 5px rgba(214,51,108,.35),0 2px 6px rgba(0,0,0,.4)}
button.pp-n{border:0;padding:0;cursor:pointer;font-family:inherit}button.pp-n:hover{outline:2px solid #D6336C;outline-offset:1px}
.pp-it.sel{background:rgba(214,51,108,.10);box-shadow:inset 3px 0 0 #D6336C}.pp-it.sel .pp-n{background:#D6336C}
/* Sin el recuadro de foco del navegador al clicar un país o una zona: basta el cambio de color */
.leaflet-container path.leaflet-interactive:focus,.leaflet-container path.leaflet-interactive:focus-visible{outline:none}
.pp-buscar{position:relative;display:flex;gap:6px;margin:6px 0 10px;font-family:"Archivo",sans-serif;z-index:1001}
.pp-buscar input{flex:1;min-width:0;font:inherit;font-size:14px;padding:8px 10px;border:1px solid var(--line);border-radius:9px;background:var(--surface);color:var(--ink)}
.pp-buscar ul{position:absolute;top:100%;left:0;right:90px;margin:4px 0 0;padding:4px;list-style:none;background:var(--surface);border:1px solid var(--line);border-radius:9px;box-shadow:0 6px 18px rgba(0,0,0,.25);max-height:320px;overflow:auto}
.pp-buscar li button{display:block;width:100%;text-align:left;background:none;border:0;padding:7px 8px;border-radius:6px;color:var(--ink);font:inherit;font-size:13.5px;cursor:pointer}
.pp-buscar li button:hover,.pp-buscar li button:focus-visible{background:var(--line)}
.pp-buscar li small{display:block;color:var(--ink-soft);font-size:11.5px}
.pp-gpx{list-style:none;margin:6px 0 0;padding:0;font-size:13px}
.pp-gpx li{display:flex;gap:6px;align-items:center;border-left:4px solid #7B3FA0;padding:3px 0 3px 8px;margin:4px 0}
.pp-gpx li span{flex:1;min-width:0}.pp-gpx li small{display:block;color:var(--ink-soft)}
.pp-modo{font:inherit;font-size:11px;border:1px solid var(--line);border-radius:99px;padding:0 7px;margin-left:4px;background:transparent;color:var(--ink-soft);cursor:pointer}.pp-modo.paso{border-color:#D97B29;color:#D97B29;font-weight:700}
.pp-km{margin-left:6px;font-size:11px;color:var(--ink-soft);white-space:nowrap}
.pp-otra{display:block;margin-top:6px;font-size:12px;color:var(--ink-soft)}.pp-otra .pp-b{margin-left:4px}
.pp-recto{font-weight:700;color:#8B5A2B}.pp-recto.on{background:#8B5A2B;border-color:#8B5A2B;color:#fff}
.pp-mk4{width:14px;height:14px;background:#D4A017;border:2px solid #5C4300;transform:rotate(45deg);border-radius:2px;box-shadow:0 1px 2px rgba(0,0,0,.35)}
.pp-pop .pp-r4{font-size:12.5px;line-height:1.4;margin:4px 0}
.pp-vd{display:inline-block;border-left:4px solid #9AA4AA;padding:1px 0 1px 7px;margin:3px 0;font-size:12.5px;color:var(--ink,#1F2A30)}
.pp-fu a{display:block;font-size:12px;line-height:1.35;margin:2px 0;word-break:break-word}.pp-fu small{color:#5F6B72}
.pp-pop p{font-size:12.5px;line-height:1.4;margin:4px 0 6px}.pp-pop .pp-fu{margin:4px 0 6px;max-height:150px;overflow:auto}.pp-pop small{display:block;color:#5F6B72}
.pp-frt td{vertical-align:top;font-size:13px}.pp-frt td:nth-child(4){min-width:260px}.pp-frt td:nth-child(5){min-width:200px}
.pp-fr{width:12px;height:12px;background:#5F6B72;transform:rotate(45deg);border:2px solid #fff;box-shadow:0 1px 2px rgba(0,0,0,.4)}
.pp-puerto{font-size:18px;line-height:1}
.pp-ayuda{font-size:12.5px;color:var(--ink-soft);margin:0}
.pp-ayuda b{color:var(--ink)}
#pp-msg{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);background:var(--ink);color:var(--surface);padding:9px 14px;border-radius:10px;font:600 13px "Archivo",sans-serif;z-index:2000;max-width:90vw;box-shadow:0 4px 14px rgba(0,0,0,.25)}
.pp-it.sortable-ghost{opacity:.35}
.pp-mkp{width:20px;height:20px;border-radius:50%;background:#D97B29;color:#fff;border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;font-size:12px;line-height:1}
.pp-mkp.log{background:#1E88C7}
.pp-pop .pp-propio{display:inline-block;font-size:11px;font-weight:700;color:#9A6410;background:#FCF1DA;border-radius:99px;padding:1px 8px;margin-bottom:6px}
#pp-crear[aria-pressed="true"]{background:#D97B29;border-color:#D97B29;color:#fff}
.pp-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:12px 0 0;font-family:"Archivo",sans-serif}
.pp-kpi{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:10px 13px;min-width:0}
.pp-kpi.alerta{border-color:var(--amber);background:var(--amber-bg)}
.pp-kpi .l{font-size:10.5px;font-weight:700;letter-spacing:.13em;text-transform:uppercase;color:var(--teal)}
.pp-kpi .v{font-size:24px;font-weight:800;color:var(--head);font-variant-numeric:tabular-nums;line-height:1.2;white-space:nowrap}
.pp-kpi .s{font-size:12px;color:var(--ink-soft);line-height:1.35}
.pp-kpi a{color:var(--teal);font-weight:700}
@media (max-width:640px){.pp-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.pp-kpi .v{font-size:20px}}
.pp-tiempo{margin:10px 0 0;font-family:"Archivo",sans-serif}
.pp-tiempo:empty{display:none}
.pp-tl{display:flex;height:34px;border-radius:9px;overflow:hidden;border:1px solid var(--line);background:var(--surface2)}
.pp-tl i{display:flex;align-items:center;justify-content:center;min-width:2px;height:100%;color:#fff;font-style:normal;font-size:11.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:clip;border-right:1px solid rgba(255,255,255,.55)}
.pp-tl i.fer{background:repeating-linear-gradient(45deg,#8A949A,#8A949A 5px,#9AA3A8 5px,#9AA3A8 10px)}
.pp-tiempo{position:relative}
.pp-tl i{cursor:default;transition:filter .1s}.pp-tl i.on{filter:brightness(1.18);box-shadow:inset 0 0 0 2px rgba(255,255,255,.8)}
.pp-tl-tip{position:absolute;z-index:500;min-width:170px;max-width:320px;background:var(--ink);color:var(--surface);border-radius:9px;padding:8px 11px;font-size:12.5px;line-height:1.45;box-shadow:0 6px 20px rgba(0,0,0,.3);pointer-events:none}
.pp-tl-tip strong{font-size:13.5px}
.pp-tl-ej{display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink-soft);margin:3px 2px 0}
.pp-tiempo details{margin-top:6px}
.pp-tiempo summary{cursor:pointer;font-size:12.5px;font-weight:700;color:var(--teal)}
table.pp-tt{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px;background:var(--surface);border:1px solid var(--line);border-radius:10px;overflow:hidden}
table.pp-tt th{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-soft);text-align:left;padding:6px 9px;background:var(--surface2)}
table.pp-tt td{padding:6px 9px;border-top:1px solid var(--line)}
table.pp-tt td:first-child{white-space:nowrap}
table.pp-tt .n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
table.pp-tt i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.pp-evitar{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}
.pp-evitar>span{display:inline-flex;align-items:center;gap:4px;font-size:12.5px;border:1px dashed #2B2F33;border-radius:99px;padding:1px 3px 1px 9px}
.pp-evitar .pp-b{padding:1px 5px}
.pp-pop .pp-zona{display:inline-block;font-size:11px;font-weight:700;border-radius:99px;padding:1px 8px;margin:0 4px 6px 0}
.pp-pop .pp-zona.rojo{background:#F6E1E1;color:#B43A3A}.pp-pop .pp-zona.naranja{background:#FCE9D6;color:#B8560D}.pp-pop .pp-zona.guia{background:#E1EAF6;color:#2B6CB0}
.leaflet-tooltip.pp-tip{white-space:normal;width:max-content;min-width:min(170px,55vw);max-width:min(380px,70vw);font:13.5px/1.4 "Archivo",sans-serif;padding:6px 10px}
.leaflet-tooltip.pp-tip small{color:#5F6B72}
.pp-eur{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;background:var(--surface2);border-radius:8px;padding:8px 10px;margin:0 0 8px}
.pp-eur b{font-size:22px;font-variant-numeric:tabular-nums;color:var(--head)}
.pp-eur span{font-size:12px;color:var(--ink-soft);flex:1}
.pp-eur a{font-size:12px;font-weight:700;color:var(--teal)}
.pp-chk{display:flex;gap:8px;align-items:flex-start;font-size:13px;cursor:pointer}
.pp-chk input{margin-top:2px;width:16px;height:16px;accent-color:#1E7A8A}
table.pp-comp{width:100%;table-layout:fixed;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
table.pp-comp th{font-size:10px;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ink-soft);text-align:right;font-weight:700;padding:3px 4px}
table.pp-comp td{text-align:right;padding:4px;white-space:nowrap;border-top:1px solid var(--line)}
table.pp-comp td:first-child,table.pp-comp th:first-child{text-align:left;width:26%}
table.pp-comp .mas{color:#B43A3A;font-weight:700}table.pp-comp .menos{color:#2E7D32;font-weight:700}table.pp-comp .ig{color:var(--ink-soft)}
.pp-bud{margin:26px 0 10px;font-family:"Archivo",sans-serif}
.pp-bud h2{margin:0 0 10px}
.pp-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.pp-card{border:1px solid var(--line);border-radius:12px;background:var(--surface);padding:12px 14px}
.pp-card.tot{border-color:#1E7A8A}
.pp-card.vsel{cursor:pointer;transition:border-color .15s,box-shadow .15s}
.pp-card.vsel:hover{border-color:#1E7A8A}
.pp-card.vsel:focus-visible{outline:2px solid #1E7A8A;outline-offset:2px}
.pp-card.vsel.on{border-color:#1E7A8A;box-shadow:0 0 0 2px #1E7A8A inset}
.pp-card .ver{font-size:12px;font-weight:700;color:#1E7A8A;margin-top:6px}
.pp-vdet{margin:12px 0;border:1px solid #1E7A8A;border-radius:12px;background:var(--surface);padding:12px 14px}
.pp-vdet-h{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.pp-vdet-h h4{margin:0;font-size:16px;color:var(--head)}
.pp-vdet-h .big{font-size:24px;font-weight:800;color:var(--head);font-variant-numeric:tabular-nums}
.pp-vdet table{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}
.pp-vdet td,.pp-vdet th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
.pp-vdet th{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-soft)}
.pp-vdet td.n,.pp-vdet th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.pp-vdet tr.tot td{font-weight:800;border-top:2px solid var(--line)}
.pp-vdet .como{display:block;font-size:12px;color:var(--ink-soft)}
.pp-vdet details{margin-top:2px}.pp-vdet summary{cursor:pointer;font-size:12px;color:#1E7A8A}
.pp-vdet details table{font-size:12.5px;margin:4px 0 6px}
.pp-card .lbl{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--teal)}
.pp-card .big{font-size:26px;font-weight:800;color:var(--head);font-variant-numeric:tabular-nums;line-height:1.2}
.pp-card .sub{font-size:12.5px;color:var(--ink-soft);margin-top:2px}
.pp-bars{display:flex;flex-direction:column;gap:6px;margin:16px 0}
.pp-bar{display:grid;grid-template-columns:minmax(120px,300px) 1fr 90px;gap:10px;align-items:center;font-size:13px}
.pp-bar .track{background:var(--surface2);border-radius:4px;height:13px;overflow:hidden}.pp-bar .track i{display:block;height:100%}
.pp-bar .v{text-align:right;font-variant-numeric:tabular-nums}
.pp-tw{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--surface)}
table.pp-bt{width:100%;border-collapse:collapse;font-size:13.5px}
table.pp-bt th{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-soft);text-align:left;padding:8px 10px;background:var(--surface2)}
table.pp-bt td{padding:7px 10px;border-top:1px solid var(--line);vertical-align:top}
table.pp-bt .n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
table.pp-bt tr.eu td{color:var(--ink-soft);background:var(--surface2)}
table.pp-bt .nota{display:block;font-size:11.5px;color:var(--ink-soft)}table.pp-bt .nota.av{color:var(--amber);font-weight:600}
table.pp-bt small{color:var(--ink-soft)}
.pp-acc{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 6px}
.pp-det{margin:10px 0;border:1px solid var(--line);border-radius:12px;padding:8px 12px;background:var(--surface)}
.pp-det summary{cursor:pointer;font-weight:700;color:var(--head);font-size:14px}
.pp-det .pp-tw{margin-top:8px}
.pp-key{display:flex;gap:14px;font-size:12px;color:var(--ink-soft)}.pp-key i{display:inline-block;width:11px;height:11px;border-radius:2px;background:var(--ink-soft);margin-right:5px;vertical-align:-1px}
.pp-bar .track{display:flex}
table.pp-bt tr.tot td{background:var(--surface2);font-weight:600}
table.pp-bt a{color:var(--link)}
.pp-bud .callout{margin:12px 0}
#criterio ul{font-size:14px;line-height:1.5}
.pp-bud-h{font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-soft);margin:22px 0 8px}
table.pp-bt input{font:inherit;font-size:13px;padding:3px 6px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink);text-align:right}
table.pp-bt input.edited,.pp-veh input.edited{border-color:var(--amber);background:var(--amber-bg)}
.pp-veh label{display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:13px;margin:6px 0}
.pp-veh input{font:inherit;font-size:13px;padding:3px 6px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink);text-align:right}
@media (max-width:640px){.pp-bar{grid-template-columns:110px 1fr 78px;font-size:12px}}
@media (max-width:900px){.pp-wrap{grid-template-columns:1fr}#pp-mapa{height:68vh;min-height:360px}.pp-panel{position:static;max-height:none}}
"""


BUD_PERRO = P.PERRO_FERRY
CRITERIO = [
    "El viaje es la lista de puntos de la ida y de la vuelta, en ese orden. Entre dos puntos de países distintos se busca el camino de países más corto por fronteras abiertas; se prefieren los puestos por los que pasan los recorridos de las fichas. Los países en conflicto (Malí, Sudán, Libia, Burkina Faso, Níger, Chad, República Centroafricana, Sudán del Sur, Somalia) y los que marques como «evitar» solo se usan si no hay otro camino, siempre con aviso.",
    "Fronteras: solo se cambia de país por un puesto fronterizo oficial. Cada puesto está comprobado con fuentes (MAEC, FCDO, embajadas, Sahara Overland, iOverlander y crónicas de viajeros de 2024-2026): los cerrados no se usan; entre los abiertos se prefieren los que no tienen condiciones y se evitan los que no se han podido confirmar. Si la carretera que da el servidor de rutas sale del país sin pasar por un puesto, se prueba otra carretera y, si no hay, el tramo sale en rojo con aviso. Debajo, la tabla con cada paso y sus fuentes.",
    "Al añadir un punto se mete en el hueco de su mitad (ida o vuelta) donde menos km suma; «Ordenar por cercanía» rehace el orden de esa mitad. Se puede arrastrar cualquier punto, también de una mitad a la otra.",
    "Carretera: OSRM (OpenStreetMap), pedida al calcular y guardada en el navegador. Sin respuesta, línea recta × 1,25 (discontinua). Si el servidor da un rodeo de más del doble, se descarta y se avisa. Pistas que OpenStreetMap no enlaza (Hassi 75 – Zuérat) van dibujadas a mano con km aproximados.",
    "Km por país: la carretera se trocea y cada tramo cuenta en el país donde cae. Un roce de menos de 25 km sin paradas con otro país no cuenta como estancia.",
    "Días = km ÷ km de conducción al día + días de cada punto (los de su ficha, editables) + ferris y carretera en Europa, más el margen. Las fechas por país salen de ese mismo reloj. Los días al volante de cualquier tramo se pueden escribir a mano en la lista (por ejemplo, un día de tirón): entonces mandan sobre el cálculo por km.",
    "Importación temporal del vehículo: cada país cobra por vehículo y por entrada una parte fija (tasas de carretera, carbon tax, peajes de frontera) y otra que depende de llevar carnet de passages. Con CPD cuenta el carnet (y el aval queda inmovilizado); sin CPD, el passavant, laissez-passer o TIP de cada frontera. Datos de data_importacion.py (diciembre de 2026), con fuente y fiabilidad por país; donde no hay importe cuenta 0 y se avisa.",
    "Solo cuenta lo planificado: si la vuelta no tiene puntos, el viaje acaba en el último punto de la ida y no se suman km, días ni ferry de regreso. «Vuelta automática» la calcula directa hasta el ferry de salida como tramo de paso: «la más rápida» es la carretera que da el servidor de rutas y «la de menos km», la más corta entre esa y sus alternativas (a menudo coinciden). «Proponer una vuelta turística» mete en la vuelta puntos imprescindibles o de prioridad alta o media cerca de ese camino (uno cada ~200 km como mucho, el más destacado de cada trozo), para revisarlos a mano.",
    "Ferris: el de ida es el recomendado para el país del primer punto (Marruecos: GNV Barcelona–Tánger Med; Argelia: Valencia–Mostaganem; Túnez: Génova–Túnez); si no tiene ferry, el del país con ferry más cercano. Igual con la vuelta y el último punto. Se pueden elegir a mano en el panel.",
    "Zonas desaconsejadas: avisos del FCDO británico (rojo = todo viaje desaconsejado; naranja = solo esenciales) y los campamentos saharauis de Tinduf que desaconseja el MAEC, con límites aproximados donde el aviso habla de comarcas o líneas entre pueblos. En azul, zonas donde hace falta guía, agencia o autorización: el Gran Sur argelino (agencia autorizada; guía obligatorio en el Tassili, el Tadrart y el Hoggar) y en Túnez el Sáhara militar (autorización previa), el desierto al sur de Douz (guía) y la Mesa de Yugurta. Revisar siempre el MAEC antes de cada frontera.",
    "Los gastos compartidos no se reparten: cada vehículo paga su combustible, sus visados, su CPD, sus tasas, su ferry y la comida de quienes viajan en él. El perro va en el INEOS Grenadier.",
    "Tipo de cambio: 1 USD = %s € (%s). Franco CFA fijo: 655,957 por euro. El gasóleo y el cambio se actualizan solos cada semana; si la página oficial de un visado cambia, su fila lo avisa hasta que se revisa." % (str(P.USD_EUR).replace(".", ","), P.USD_EUR_FUENTE),
    "No incluye: el viaje hasta Barcelona, la preparación de los vehículos, vacunas y seguro médico de viaje, ni una posible escapada en avión.",
    "Todo lo que cambies se guarda solo en este navegador («Descargar copia» en Mis viajes para llevarlo a otro). El Planificador clásico (por países) sigue disponible con sus viajes.",
]


V_TXT = {"abierta": ("abierto", "#2E7D32"), "abierta_condiciones": ("con condiciones", "#C47F17"),
         "sin_confirmar": ("sin confirmar", "#8A6BB0"), "cerrada": ("cerrado", "#B43A3A")}


def tabla_fronteras():
    """Pasos fronterizos comprobados con fuentes (tools/gen/fronteras_verificadas.json)."""
    ver = json.loads((_P(__file__).with_name("fronteras_verificadas.json")).read_text(encoding="utf-8"))
    nom = lambda s: C[s]["name"] if s in C else s.replace("-", " ").capitalize()
    pasos = sorted(ver["pasos"], key=lambda v: (["cerrada", "sin_confirmar", "abierta_condiciones", "abierta"].index(v["veredicto"]), v["par"]))
    cuenta = {k: sum(1 for v in pasos if v["veredicto"] == k) for k in V_TXT}
    filas = []
    for v in pasos:
        par = " – ".join(nom(x) for x in v["par"].split("|")) if "|" in v["par"] else esc(v["par"])
        t, col = V_TXT[v["veredicto"]]
        fu = "".join(f'<a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(x.get("titulo") or x["url"])}</a>'
                     + (f' <small>({esc(x["fecha"])})</small>' if x.get("fecha") else "") for x in v.get("fuentes", []) if x.get("url"))
        filas.append(f'<tr data-v="{v["veredicto"]}"><td>{esc(par)}</td><td>{esc(v["paso"])}</td>'
                     f'<td><span class="pp-vd" style="border-left-color:{col}"><b>{t}</b></span></td>'
                     f'<td>{esc(v["resumen"])}</td><td class="pp-fu">{fu}</td></tr>')
    resumen = " · ".join(f'<span class="pp-vd" style="border-left-color:{V_TXT[k][1]}"><b>{cuenta[k]}</b> {V_TXT[k][0]}</span>' for k in V_TXT)
    return f"""<section id="fronteras" class="pp-bud">
  <h2>Pasos fronterizos comprobados</h2>
  <p class="pp-ayuda">Comprobados el {esc(ver["verificado"])}, cada uno con sus fuentes. {resumen}. El planificador no usa los cerrados, evita los que no se han podido confirmar y avisa de las condiciones de los demás. En el mapa, «Ver puestos fronterizos» los pinta con el mismo color; al hacer clic en uno salen su resumen y sus fuentes. Revisar el MAEC antes de cada frontera: esto cambia.</p>
  <details class="pp-det"><summary>Ver los {len(pasos)} pasos con sus fuentes</summary>
  <div class="pp-tw"><table class="pp-bt pp-frt"><thead><tr><th>Países</th><th>Paso</th><th>Estado</th><th>Qué dicen las fuentes</th><th>Fuentes</th></tr></thead>
  <tbody>{"".join(filas)}</tbody></table></div></details>
</section>"""


def render(FULL, navbar, VERSION):
    root = "../"
    nav = navbar(root, [("Portal", root), ("Mapa", root + "mapa/"), ("Documentación", root + "documentacion/"),
                        ("Visados", root + "visados/"), ("CPD", root + "cpd/"), ("El perro", root + "perro/"),
                        ("Presupuesto", "#pp-bud"), ("Criterio", "#criterio"), ("Fronteras", "#fronteras"), ("Clásico", root + "planificador-clasico/")], "Planificador")
    cfg = config(FULL)
    body = f"""{nav}
<main style="max-width:1500px">
<h2 style="margin-top:16px">Planificador</h2>
<p class="pp-ayuda"><b>1.</b> Toca un país para ver sus puntos de interés. <b>2.</b> Toca un punto y añádelo a la <b style="color:#1E7A8A">ida</b> o a la <b style="color:#C47F17">vuelta</b>. <b>3.</b> Ordena arrastrando en la lista. La carretera, las fronteras, los km y los días salen solos. Clic derecho (o mantener pulsado) en cualquier sitio del mapa = «pasar por aquí». <b>〰</b> en un punto de la lista = llegar a él por pista, en línea recta, sin buscar carretera (con varios «pasar por aquí» marcados así se dibuja la pista a mano). <button type="button" class="pp-b" id="pp-crear" aria-pressed="false" title="Activa el modo «crear»: el siguiente toque en el mapa marca el sitio de tu punto nuevo. Vuelve a pulsar para salir sin crear nada. Tus puntos se guardan en este navegador y valen para todos los viajes.">★ Crear un punto</button> para añadir un sitio tuyo (PDI, agua, camping, taller…): la app completa sola fotos, enlaces, servicios y clima. Todo se guarda en este navegador y funciona sin conexión.</p>
<form class="pp-buscar" id="pp-buscar" autocomplete="off" role="search">
  <input type="search" id="pp-buscar-q" placeholder="Busca un lugar (como en Google Maps) o pega coordenadas GPS o un enlace de Google Maps: 31.0802, -4.0133" aria-label="Buscar un lugar o unas coordenadas" title="Escribe un nombre de lugar, unas coordenadas (lat, lon) o pega un enlace de Google Maps. El mapa va a ese sitio y te deja añadirlo al viaje como «pasar por aquí»." data-1p-ignore data-lpignore="true">
  <button type="submit" class="pp-b ida" title="Buscar el lugar o las coordenadas escritas">Buscar</button>
  <ul id="pp-buscar-res" hidden></ul>
</form>
<div class="pp-kpis" id="pp-kpis" aria-live="polite"></div>
<div class="pp-tiempo" id="pp-tiempo"></div>
<div class="pp-wrap">
  <div id="pp-mapa" role="application" aria-label="Mapa: toca países y puntos para montar el viaje"></div>
  <aside class="pp-panel" aria-label="Viaje">
    <div class="pp-sec" id="pp-mis">
      <h3>Mis viajes</h3>
      <div class="pp-vact" id="pp-vact" title="El viaje que estás montando ahora en el mapa"></div>
      <div class="pp-row"><button type="button" class="pp-b ida" id="pp-vnuevo" title="Crea un viaje vacío, sin ningún punto, y lo abre. El viaje abierto ahora se queda guardado tal como está.">＋ Nuevo viaje</button><button type="button" class="pp-b" id="pp-vcopia">Duplicar</button><button type="button" class="pp-b" id="pp-vrenom">Renombrar</button></div>
      <form class="pp-row" id="pp-vform" hidden autocomplete="off"><input type="text" id="pp-vnombre" maxlength="60" style="flex:1;min-width:140px" autocomplete="off" data-1p-ignore data-lpignore="true"><button type="submit" class="pp-b ida" id="pp-vok">Guardar</button><button type="button" class="pp-b" id="pp-vcancel" title="Cerrar sin hacer nada">Cancelar</button></form>
      <div class="pp-row"><select id="pp-viajes" style="flex:1" title="Viajes guardados en este navegador, del más reciente al más antiguo. El marcado con ● es el que tienes abierto."></select><button type="button" class="pp-b" id="pp-cargar">Abrir</button><button type="button" class="pp-b x" id="pp-borrar">Borrar</button></div>
      <p class="pp-ayuda" style="margin:2px 0 0">Siempre hay un viaje abierto. Si tiene nombre, cada cambio se guarda solo en él. <b>Nuevo viaje</b> empieza uno vacío; <b>Duplicar</b> copia el abierto para probar una variante sin tocar el original; <b>Abrir</b> cambia al viaje elegido en la lista. Todo queda en este navegador: usa «Descargar copia» para pasarlo a otro dispositivo.</p>
      <div class="pp-row"><button type="button" class="pp-b" id="pp-exportar" title="Descarga un archivo .json con todos tus viajes y tus puntos propios. Sirve de copia de seguridad o para pasarlos a otro navegador con «Importar copia».">Descargar copia</button><label class="pp-b" style="cursor:pointer" title="Añade a «Mis viajes» los viajes de un archivo descargado con «Descargar copia». No borra ni cambia los que ya tienes: si un nombre coincide, el importado entra como «Nombre (2)».">Importar copia<input type="file" id="pp-importar" accept=".json,application/json" hidden></label><button type="button" class="pp-b" id="pp-traer" title="Crea un viaje nuevo en «Mis viajes» a partir del último viaje calculado en el Planificador clásico: en cada país toma los puntos de interés junto a su recorrido. El viaje abierto no se toca.">Traer del Planificador clásico</button></div>
    </div>
    <div class="pp-sec">
      <h3 title="Resumen del viaje abierto: se recalcula solo con cada cambio">Tu viaje <span class="cnt" id="pp-nombre"></span><span class="pp-hist"><button type="button" class="pp-b" id="pp-deshacer" disabled>↶ Deshacer</button><button type="button" class="pp-b" id="pp-rehacer" disabled>↷ Rehacer</button></span></h3>
      <div class="pp-sum"><div title="Km totales por carretera, incluidos los de Europa hasta y desde el ferry"><b id="pp-km">0</b><span>km</span></div><div title="Días totales: conducción (km ÷ km/día) + días en cada punto + ferris, con el margen de Ajustes"><b id="pp-dias">0</b><span>días</span></div><div title="Países distintos que atraviesa la ruta (también los de solo paso)"><b id="pp-np">0</b><span>países</span></div></div>
      <div class="pp-eur"><b id="pp-total">—</b><span id="pp-total-sub"></span><a href="#pp-bud">Ver el desglose</a></div>
      <div class="pp-tira" id="pp-tira" aria-hidden="true" title="Reparto de los días entre países, en el orden del viaje. Pasa el ratón por cada color para ver el país."></div>
      <div id="pp-fechas" style="font-size:12.5px;color:var(--ink-soft)"></div>
      <div class="pp-paises" id="pp-paises"></div>
      <details class="pp-avdet" id="pp-avdet" hidden><summary id="pp-avsum">Avisos</summary><ul class="pp-avisos" id="pp-avisos"></ul></details>
    </div>
    <div class="pp-sec pp-ida">
      <h3 title="Puntos de la bajada, en el orden en que se visitan. Arrastra con ⠿ para cambiar el orden o pasarlos a la vuelta.">Ida <span class="cnt" id="pp-cnt-ida"></span></h3>
      <div class="pp-row"><label class="full" title="Ferry de ida desde Europa. «Automática» elige el recomendado para el país del primer punto; elige uno a mano para forzarlo.">Llegada <select id="pp-fer-ida"></select></label></div>
      <ol class="pp-lista" id="pp-lista-ida"></ol>
      <div class="pp-row"><button type="button" class="pp-b" id="pp-ord-ida" title="Rehace el orden de toda la ida para que sume los menos km posibles desde el puerto de llegada, sin entrar y salir de un mismo país más veces de las necesarias. Cambia el orden que hayas puesto a mano (se puede deshacer).">Ordenar la ida por cercanía</button></div>
    </div>
    <div class="pp-sec pp-vuelta">
      <h3 title="Puntos de la subida, en el orden en que se visitan. Arrastra con ⠿ para cambiar el orden o pasarlos a la ida.">Vuelta <span class="cnt" id="pp-cnt-vuelta"></span></h3>
      <ol class="pp-lista" id="pp-lista-vuelta"></ol>
      <div class="pp-fin" id="pp-fin"></div>
      <div class="pp-row"><label class="full">Vuelta <select id="pp-vauto"></select></label></div>
      <div class="pp-row"><label class="full" title="Ferry de vuelta a Europa. «Automática» elige el recomendado para el país del último punto; elige uno a mano para forzarlo.">Salida <select id="pp-fer-vuelta"></select></label></div>
      <div class="pp-row"><button type="button" class="pp-b" id="pp-ord-vuelta" title="Rehace el orden de toda la vuelta para que sume los menos km posibles desde el último punto de la ida hasta el ferry de salida, sin entrar y salir de un mismo país más veces de las necesarias. Cambia el orden que hayas puesto a mano (se puede deshacer).">Ordenar la vuelta por cercanía</button><button type="button" class="pp-b" id="pp-vturis" title="Propone puntos de interés destacados (imprescindibles, de prioridad alta o media; sin puntos 4x4 ni de servicios) cerca del camino entre tu último punto y el ferry de salida, uno cada ~200 km como mucho, y los añade a la vuelta en orden. Luego puedes quitar o mover los que no quieras.">✦ Proponer una vuelta turística</button></div>
    </div>
    <div class="pp-sec">
      <h3>En la web</h3>
      <label class="pp-chk" title="Marcado: el mapa general, el portal y el bloque «Tu viaje» de las fichas (visados, CPD, perro) se adaptan al viaje abierto aquí. Desmarcado: usan el del Planificador clásico."><input type="checkbox" id="pp-web"> Usar este viaje en el mapa general, el portal y las fichas</label>
      <p class="pp-ayuda" id="pp-web-txt" style="margin-top:4px"></p>
      <h3 style="margin-top:14px" title="Km, días y presupuesto del viaje abierto frente al último viaje calculado en el Planificador clásico">Comparar con el Planificador clásico</h3>
      <div id="pp-comp"></div>
    </div>
    <div class="pp-sec">
      <h3>Ajustes</h3>
      <div class="pp-row"><label title="Día en que sales de casa. Todas las fechas por país y la de regreso se cuentan desde aquí.">Salida de {esc(cfg['origen'])} <input type="date" id="pp-salida"></label></div>
      <div class="pp-row"><label title="Km que conduces al día en los tramos de visita (vas parando a ver cosas). Con esto se calculan los días de conducción. Cambia un tramo a «de paso» desde la lista.">Km/día en tramos de visita <input type="number" id="pp-kmdia" min="50" step="10" style="width:70px"></label><label title="Km que conduces al día en los tramos de paso (solo avanzar): el que llega a un punto marcado «tramo de paso» y la carretera por Europa hasta el ferry.">Km/día en tramos de paso <input type="number" id="pp-kmdiat" min="50" step="10" style="width:70px"></label><label title="Días de colchón que se suman al total para imprevistos (averías, esperas en frontera, descanso). 10 % = un día extra por cada diez.">Margen % <input type="number" id="pp-margen" min="0" step="1" style="width:56px"></label></div>
      <div class="pp-row"><label title="Pinta en el mapa todos los pasos fronterizos comprobados, con el color de su estado (abierto, con condiciones, sin confirmar, cerrado)"><input type="checkbox" id="pp-verfr"> Ver puestos fronterizos</label><label title="Muestra los puntos de interés de todos los países, no solo de los que has tocado en el mapa"><input type="checkbox" id="pp-vertodos"> Ver puntos de todos los países</label><label title="Rojo: el FCDO desaconseja todo viaje. Naranja: solo viajes esenciales. Azul: hace falta guía, agencia o autorización."><input type="checkbox" id="pp-verzonas" checked> Ver zonas desaconsejadas y con guía obligatoria</label><label title="Puntos de interés que solo son accesibles en 4x4 (rombos)"><input type="checkbox" id="pp-ver4x4" checked> Ver puntos 4x4</label><label title="Pistas 4x4 conocidas. Toca una en el mapa para meterla entera en la ida o en la vuelta."><input type="checkbox" id="pp-verr4" checked> Ver rutas 4x4</label></div>
      <div class="pp-row"><label class="full" title="La ruta entre puntos no pasará por los países que añadas aquí, salvo que no haya otro camino (y entonces avisa). No puedes evitar un país donde tienes puntos.">Países a evitar en la ruta <select id="pp-evitar-add"></select></label></div>
      <div class="pp-evitar" id="pp-evitar"></div>
    </div>
    <div class="pp-sec">
      <h3>Rutas GPX <span class="cnt" id="pp-gpx-n"></span></h3>
      <p class="pp-ayuda" style="margin:0 0 6px">Baja el GPX de Wikiloc (o de otra fuente) con tu cuenta e impórtalo: se dibuja en morado con sus km, los países y las zonas que cruza, y puedes meterlo en el viaje. Se queda solo en este navegador.</p>
      <div class="pp-row"><label class="pp-b" style="cursor:pointer" title="Elige uno o varios archivos .gpx (por ejemplo, de Wikiloc). Se dibujan en morado y puedes meterlos en el viaje.">Importar GPX<input type="file" id="pp-gpx-in" accept=".gpx,application/gpx+xml" multiple hidden></label></div>
      <ul class="pp-gpx" id="pp-gpx"></ul>
    </div>
  </aside>
</div>
<section id="pp-bud" class="pp-bud" hidden aria-labelledby="pp-bud-t">
  <h2 id="pp-bud-t">Presupuesto del viaje</h2>
  <div class="pp-cards" id="pp-bud-cards"></div>
  <div class="pp-vdet" id="pp-bud-vdet" hidden></div>
  <div class="pp-bars" id="pp-bud-barras"></div>
  <div class="pp-tw"><table class="pp-bt"><thead id="pp-bud-res-h"></thead><tbody id="pp-bud-res"></tbody></table></div>
  <div class="pp-acc"><button type="button" class="pp-b big ida" id="pp-xlsx" title="Descarga una hoja de cálculo con el viaje y el presupuesto, con fórmulas: si cambias un dato en Excel, Numbers o Google Sheets, se recalcula todo">Descargar la hoja de cálculo (.xlsx, con fórmulas)</button><button type="button" class="pp-b big" id="pp-csv" title="Descarga solo la tabla resumen del presupuesto, en CSV (sin fórmulas)">Solo el resumen (CSV)</button><button type="button" class="pp-b big x" id="pp-reset" title="Deshace todos tus cambios en precios, vehículos y gastos (aquí y en el Planificador clásico). Los puntos del viaje no cambian.">Volver a todos los valores iniciales</button></div>
  <p class="pp-ayuda">La hoja lleva el viaje y los valores que tengas ahora, con o sin CPD según lo elegido: Resumen, Parámetros, Ruta (una fila por estancia en cada país), Visados y Tasas frontera (por vehículo). Las casillas amarillas son datos y el resto fórmulas: al cambiar un dato en Excel, Numbers o Google Sheets se recalcula todo.</p>
  {callout("warn", "Qué es dato y qué es estimación",
    "Combustible, visados, CPD, tasas de frontera y ferris salen de fuentes citadas. Los km son por carretera (OSRM, OpenStreetMap) entre los puntos del viaje; sin respuesta del servidor, línea recta × 1,25. "
    "Comida, noches, parques, seguros, mantenimiento, trámites del perro, imprevistos, los <strong>km de conducción al día</strong> y los días de cada punto son <strong>estimaciones</strong>: hay que ajustarlas.", raw=True)}

  <h3 class="pp-bud-h" id="combustible">Combustible y visados por país</h3>
  <p class="pp-ayuda">Km de cada país (todas las veces que se pasa) × factor × (1 + desvíos); son los mismos para los dos vehículos. Visados: con las fechas de cada estancia, la app elige la combinación más barata (una entrada, varias entradas, validez en días) y los visados conjuntos (KAZA para Zambia y Zimbabue, East Africa Tourist Visa para Kenia, Uganda y Ruanda) cuando salen más baratos; si una estancia pasa de lo permitido, sale un aviso arriba. Si escribes un precio o un número de visados, se calcula precio × número. Las tasas de frontera van en «Importación temporal del vehículo», más abajo. Las casillas se pueden corregir (en ámbar las cambiadas).</p>
  <div class="pp-tw"><table class="pp-bt pp-paises-t"><thead><tr><th>País</th><th class="n">Km</th><th class="n">Días</th><th class="n">€/litro</th><th class="n">Combustible</th><th class="n" title="Precio de un visado de una entrada. Si lo cambias, se calcula precio × número">€ visado</th><th class="n" title="Visados que hacen falta por persona con estas fechas (el número sale de las estancias, su duración y si el visado vale para volver a entrar)">Visados</th><th class="n">Visados / persona</th></tr></thead>
  <tbody id="pp-bud-paises"></tbody><tfoot id="pp-bud-paises-f"></tfoot></table></div>
  <p class="pp-ayuda" id="pp-bud-gasnota"></p>

  <h3 class="pp-bud-h" id="importacion">Importación temporal del vehículo: con o sin CPD</h3>
  <p class="pp-ayuda">Cada país cobra algo por dejar entrar el vehículo. Una parte se paga siempre (tasas de carretera, carbon tax, peajes de frontera) y otra depende de llevar <strong>carnet de passages (CPD)</strong>: con carnet se sella casi siempre gratis; sin él hay que sacar passavant, laissez-passer o TIP en cada frontera. Importes por vehículo y por entrada; las columnas de cada vehículo suman lo que paga en todo el viaje en el modo elegido (con o sin CPD), teniendo en cuenta cuánto dura cada permiso: los que valen para volver a entrar unos días (el passavant de Senegal), los que se pagan por mes (carbon tax de Zimbabue, road tax de Tanzania) o una vez al año (Botsuana). El seguro local va aparte, en «Seguros». Elige con o sin CPD y el resumen cambia; las casillas se pueden corregir.</p>
  <div class="pp-cpd" id="pp-bud-cpd"></div>
  <div class="pp-tw"><table class="pp-bt pp-imp-t"><thead id="pp-bud-imp-h"></thead><tbody id="pp-bud-imp"></tbody><tfoot id="pp-bud-imp-f"></tfoot></table></div>

  <h3 class="pp-bud-h" id="ferris">Ferris</h3>
  <p class="pp-ayuda">El de ida y el de vuelta se eligen en el panel (automáticos según el primer y el último punto). Precio por vehículo y trayecto = coche con conductor + un pasaje por cada persona más; corrígelo con el presupuesto real de la naviera.</p>
  <div class="pp-tw"><table class="pp-bt"><thead id="pp-bud-fer-h"></thead><tbody id="pp-bud-fer"></tbody></table></div>
  <details class="pp-det"><summary>Todos los ferris a Marruecos, Argelia y Túnez</summary>
  <div class="pp-tw"><table class="pp-bt"><thead><tr><th>Ruta</th><th class="n">Horas</th><th>Frecuencia</th><th class="n">Km desde {esc(cfg['origen'])}</th><th class="n">Coche + conductor ida / vuelta</th><th class="n">Pasaje</th></tr></thead><tbody id="pp-bud-fer-todos"></tbody></table></div></details>
  {callout("warn", "Ferris: lo que no está confirmado",
    "Solo Barcelona–Tánger Med (GNV) es un presupuesto real para nuestros vehículos (clase A2, camarote). El resto son tarifas de coche con conductor de agregadores o «desde» de la naviera: "
    "<strong>no incluyen camarote ni el recargo de vehículo alto</strong> (el 4x4 con tienda mide ~2,3 m y casi todas las navieras lo cobran aparte). "
    "La vuelta en julio o agosto es temporada de la diáspora en Argelia y Túnez y puede multiplicar el precio. "
    f"<strong>Perro:</strong> ~{BUD_PERRO} € por trayecto (estimación); Algérie Ferries y Corsica Linea solo lo admiten en perrera.", raw=True)}

  <h3 class="pp-bud-h" id="gastos">Comida, noches, comunicaciones y otros gastos</h3>
  <div class="pp-tw"><table class="pp-bt"><thead><tr><th>Concepto</th><th class="n">Valor</th><th>Unidad y cálculo</th><th class="n">Total</th></tr></thead>
  <tbody id="pp-bud-gastos"></tbody></table></div>

  <h3 class="pp-bud-h" id="vehiculos">Vehículos y cálculo de km</h3>
  <div class="pp-cards pp-veh" id="pp-bud-veh"></div>
  {callout("", "CPD (carnet de 25 hojas, RACE)", "Con CPD, el carnet entra en la partida «Importación temporal del vehículo»; los costes bancarios del aval valen 0 hasta que se sepan. Los avales quedan inmovilizados y no cuentan como gasto: se recuperan al devolver los carnets con todos los sellos. Sin CPD no hay carnet ni aval.", raw=True)}
  <p class="pp-ayuda" id="pp-bud-pie" style="margin-top:8px"></p>
</section>
<section id="criterio" class="pp-bud">
  <h2>Criterio</h2>
  {bullets(CRITERIO)}
</section>
{tabla_fronteras()}
<div id="pp-msg" role="status" aria-live="polite" hidden></div>
<footer>ÁFRICA 2027 · Planificador · <a href="{root}planificador-clasico/">Planificador clásico</a></footer>
</main>
<script>var A27_PP = {json.dumps(cfg, ensure_ascii=False, separators=(",", ":"))};</script>
<script src="{root}assets/vendor/leaflet.js"></script>
<script src="{root}assets/vendor/Sortable.min.js"></script>
<script src="{root}assets/js/map.js"></script>
<script src="{root}assets/js/creador-pdi.js"></script>
<script src="{root}assets/js/fotos-4x4.js"></script>
<script src="{root}assets/js/presupuesto-xlsx.js"></script>
<script src="{root}assets/js/estancias.js"></script>
<script src="{root}assets/js/{JS}"></script>"""
    extra = f'<link rel="stylesheet" href="{root}assets/vendor/leaflet.css"><style>{CSS}</style>'
    return page(root, "Planificador · África 2027", body, extra_head=extra)
