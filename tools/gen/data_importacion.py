# -*- coding: utf-8 -*-
"""Importación temporal del vehículo, país por país: lo que se paga CON carnet de
passages (CPD) y lo que se paga SIN él.

Por vehículo y por ENTRADA en el país, en euros. Tres partes:
  fija — se paga igual con o sin carnet (tasas de carretera, carbon tax, peajes de
         frontera, permisos de circulación). El seguro local NO va aquí: está en la
         partida «Seguros» del presupuesto.
  con  — lo que se paga además si se entra con carnet (normalmente 0: se sella gratis).
  sin  — lo que se paga además si se entra sin carnet (passavant, laissez-passer, TIP).
         None = no hay importe localizado: el presupuesto lo cuenta como 0 y lo avisa.
  sin_viejo — solo donde el importe sin carnet depende de la antigüedad del vehículo
         (Senegal: vehículos de más de 8 años).
  sin_ok — «si»: se entra sin carnet; «dudoso»: hay entradas sin carnet pero la norma
         lo exige o las fuentes no coinciden; «no»: no hay vía documentada sin carnet.

Investigación del 01-12-2026 sobre la auditoría CPD del 12-09-2026 (data_cpd.py).
Cambio aproximado: 1 USD ≈ 0,87 €; 1 € = 655,957 FCFA; 1 € ≈ 20 ZAR/NAD ≈ 15 BWP ≈
1.000 AOA ≈ 1.500 RWF. Los países que no están aquí toman el coste sin carnet de
data_cpd.py como texto y se cuentan como «sin dato».
"""

# slug: dict(fija, con, sin, [sin_viejo], sin_ok, fiab, fuentes)
#   fija / con / sin / sin_viejo: (euros por entrada y vehículo, texto)
IMPORTACION = {
    # ------------------------------------------------------------- norte y Sáhara
    "marruecos": dict(
        fija=(0, ""), con=(0, "Se puede sellar el carnet, pero no hace falta"),
        sin=(0, "Declaración D16 ter gratuita en frontera (180 días por año natural)"),
        sin_ok="si", fiab="CONFIRMADO", fuentes=[]),
    "sahara-occidental": dict(
        fija=(0, ""), con=(0, "Cubierto por el trámite marroquí"), sin=(0, "Cubierto por el D16 ter marroquí"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "tunez": dict(
        fija=(0, ""), con=(0, "No se usa"),
        sin=(0, "Admisión temporal gratuita anotada en el pasaporte, con registro previo en douane.gov.tn (una tasa de 30 TND citada en 2023 no está confirmada)"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "argelia": dict(
        fija=(0, ""), con=(0, "No se usa"),
        sin=(0, "TIP gratuito en el puerto, 90 días prorrogables otros 90 (MAEC, 07-05-2026)"),
        sin_ok="si", fiab="SIN CONFIRMAR", fuentes=[]),
    "mauritania": dict(
        fija=(10, "Passavant ~10 €: Mauritania no reconoce el carnet, así que se paga igual"),
        con=(0, "El carnet no sustituye al passavant"), sin=(0, ""),
        sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("Horizons Unlimited: «Mauritania is not on the list of countries that acknowledge the carnet»",
                  "https://www.horizonsunlimited.com/hubb/north-africa/mauritania-do-you-need-carnet-61956-print"),
                 ("Saiga Tours (17-10-2025): no hace falta carnet en Mauritania",
                  "https://www.saigatours.com/article/popular-land-border-crossings-of-mauritania")]),
    # ------------------------------------------------------------- África occidental
    "senegal": dict(
        fija=(0, ""),
        con=(0, "Carnet sellado en frontera; hay que validarlo en la aduana de Dakar en 48 h"),
        sin=(8, "Passavant de 5.000 FCFA si el vehículo tiene 8 años o menos"),
        sin_viejo=(250, "~250 € en Rosso y en Diama si el vehículo tiene más de 8 años (documentado de 2017 a 2026)"),
        sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("Horizons Unlimited (2017): más de 8 años sin carnet, «a minimum of 250 euro's for a passavant»",
                  "https://horizonsunlimited.com/hubb/sub-saharan-africa/senegal-diama-without-carnet-90861-print?pp=100"),
                 ("Saiga Tours (17-10-2025): con más de 8 años, carnet o «upwards of 250 Euros» en frontera",
                  "https://www.saigatours.com/article/popular-land-border-crossings-of-mauritania")]),
    "gambia": dict(
        fija=(0, ""), con=(0, "Carnet sellado sin pagar (relato de 2026)"),
        sin=(10, "TIP de ~11 USD (2023)"),
        sin_ok="dudoso", fiab="EN DISPUTA",
        fuentes=[("Rogue Wanderers (17-03-2023): permisos de vehículo sin carnet",
                  "https://www.roguewanderers.com/blog/west-africa-visa-and-vehicle-permit-costs-traveling-wo-carnet")]),
    "guinea-bisau": dict(
        fija=(0, ""), con=(0, "Carnet aceptado"), sin=(4, "Passavant de 2 semanas: 2.500 XOF (2016)"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "guinea": dict(
        fija=(0, ""), con=(0, "Carnet sellado sin pagar nada (febrero de 2025)"),
        sin=(5, "Laissez-passer en frontera: gratis en 2023, 50.000 GNF (~5 €) en 2017"),
        sin_ok="si", fiab="PROBABLE",
        fuentes=[("iOverlander, frontera Senegal–Guinea (02-02-2025): «CPD stamped… No money asked»",
                  "https://www.ioverlander.com/places/c6516bd5-0c4c-4d52-beae-c381001900c2")]),
    "sierra-leona": dict(
        fija=(0, ""), con=(0, "Carnet sellado"), sin=(15, "TIP en frontera: ~17 USD (2023)"),
        sin_ok="si", fiab="PROBABLE",
        fuentes=[("Rogue Wanderers (17-03-2023)", "https://www.roguewanderers.com/blog/west-africa-visa-and-vehicle-permit-costs-traveling-wo-carnet")]),
    "liberia": dict(
        fija=(0, ""), con=(0, "Carnet sellado en 10 minutos (mayo de 2025)"),
        sin=(78, "Laissez-passer de ~90 USD tramitado en la embajada de Liberia en Conakry, no en frontera (2023)"),
        sin_ok="si", fiab="PROBABLE",
        fuentes=[("iOverlander, frontera Liberia–Costa de Marfil (03-05-2025): «took me 10min on both sides (with CDP)»",
                  "https://www.ioverlander.com/places/cb91b537-1bdc-4ade-a623-bc8199cf798e")]),
    "costa-de-marfil": dict(
        fija=(0, ""), con=(0, "Carnet sellado (mayo de 2025)"),
        sin=(None, "Laissez-passer en frontera: sin importe posterior a 2023 (fue gratis en 2017 en Manankoro)"),
        sin_ok="si", fiab="PROBABLE",
        fuentes=[("iOverlander, frontera Liberia–Costa de Marfil (2025)", "https://www.ioverlander.com/places/cb91b537-1bdc-4ade-a623-bc8199cf798e")]),
    "ghana": dict(
        fija=(0, ""), con=(0, "Carnet sellado en la aduana de Aflao"),
        sin=(425, "Permiso de tránsito con localizador GPS: ~490 USD (Elubo, 2023). En 2026 una pareja pagó 150 GHS (~12 €) como excepción y otros, 600 € o más"),
        sin_ok="dudoso", fiab="CONFIRMADO",
        fuentes=[("Rogue Wanderers (17-03-2023): 490 de 795 USD en Ghana", "https://www.roguewanderers.com/blog/west-africa-visa-and-vehicle-permit-costs-traveling-wo-carnet"),
                 ("iOverlander, Aflao: aduana del carnet", "https://ioverlander.com/places/28263-ghana-togo-border")]),
    "togo": dict(
        fija=(0, ""), con=(0, "Carnet sellado"), sin=(10, "TIP de ~11 USD (2023); laissez-passer de 6.000 FCFA en enero de 2025"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "benin": dict(
        fija=(0, ""),
        con=(0, "Carnet sellado. Por confirmar si el laissez-passer digital de CUSTOMS WEBB (desde el 15-09-2026) se pide también con carnet"),
        sin=(14, "Laissez-passer de aduanas: ~16 USD (2023); tarifa de 2026 sin publicar"),
        sin_ok="si", fiab="PROBABLE",
        fuentes=[("Matin Libre (04-09-2026): laissez-passer de vehículos extranjeros en CUSTOMS WEBB",
                  "https://matinlibre.com/2026/09/04/pour-les-vehicules-immatricules-a-letranger-la-douane-dematerialise-le-laissez-passer/")]),
    "nigeria": dict(
        fija=(0, ""),
        con=(0, "Temporary Vehicle Admission Permit de 90 días (+30) con el carnet; gratuito en 2023, importe de 2026 sin publicar"),
        sin=(None, "Nadie ha documentado una entrada sin carnet desde que el permiso entró en vigor (07-01-2026)"),
        sin_ok="no", fiab="EN DISPUTA",
        fuentes=[("Comunicado del Nigeria Customs Service (07-01-2026): pide pasaporte, permiso internacional, matrícula, seguro y CPD",
                  "https://fmino.gov.ng/nigeria-customs-service-commences-implementation-of-safe-passage-for-personal-vehicles-under-temporary-admission/")]),
    # ------------------------------------------------------------- África central
    "camerun": dict(
        fija=(0, ""), con=(0, "Carnet sellado"), sin=(13, "Passavant: ~15 USD (2023); el definitivo se tramita en Banyo"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "gabon": dict(
        fija=(0, ""), con=(0, "Carnet sellado"), sin=(0, "TIP gratuito, tramitado en Bitam (2023)"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "congo": dict(
        fija=(0, ""), con=(0, "Carnet sellado"), sin=(14, "TIP / laissez-passer: ~16 USD (2023, una sola fuente)"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "rd-congo": dict(
        fija=(0, ""), con=(0, "Carnet sellado"), sin=(13, "TIP / laissez-passer: ~15 USD (2023, una sola fuente)"),
        sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "angola": dict(
        fija=(58, "43.236,78 AOA de pase fronterizo y autorización de transporte turístico (aviso oficial, julio de 2025) + portagem fronteriza de 15.000 AOA para vehículos de 750 a 3.500 kg (Decreto Presidencial 147/26, desde el 18-08-2026)"),
        con=(0, "Carnet sellado; que no lo sellen mal a la salida"), sin=(9, "TIP de ~10 USD (2023)"),
        sin_ok="si", fiab="PROBABLE",
        fuentes=[("Ver Angola (08-2026): nuevas portagens en puestos fronterizos, clase B 15.000 AOA",
                  "https://www.verangola.net/va/pt/082026/Transportes/49939/Governo-actualiza-portagens-saiba-quanto-vai-pagar.htm")]),
    # ------------------------------------------------------------- África oriental
    "kenia": dict(
        fija=(0, ""),
        con=(35, "Foreign Vehicle Permit de la NTSA: 40 USD por un mes o 100 USD por tres meses para más de 2000 cc (5.140 / 12.850 KSh)"),
        sin=(None, "El Form C32 es solo para vehículos de la EAC y del COMESA: un vehículo español no tiene vía de entrada sin carnet"),
        sin_ok="no", fiab="CONFIRMADO",
        fuentes=[("KRA, aviso 774: carnet obligatorio fuera de la EAC y el COMESA, y además Foreign Motor Vehicle Permit",
                  "https://kra.go.ke/news-center/public-notices/774-temporary-importation-of-road-vehicles-and-foreign-vehicle-permits"),
                 ("Kenyans.co.ke (17-05-2025): tarifas del permiso de la NTSA",
                  "https://www.kenyans.co.ke/news/112144-what-you-need-drive-car-foreign-number-plate-kenya")]),
    "tanzania": dict(
        fija=(22, "Fuel levy de 5 USD por entrada + FVP levy de 20 USD (los relatos hablan de 25 USD al mes de road tax)"),
        con=(0, "Con carnet no hay TIP"),
        sin=(130, "TIP de 150 USD sin carnet según la AA sudafricana; un relato de 2025 lo cifra en 60.000 TSh (~22 USD)"),
        sin_ok="si", fiab="EN DISPUTA",
        fuentes=[("Automobile Association de Sudáfrica: Tanzania", "https://aa.co.za/tanzania-cross-border")]),
    "uganda": dict(
        fija=(17, "Road User Fee de 20 USD (Temporary Road Licence de la URA, hasta 90 días)"),
        con=(0, "Uganda no reconoce el carnet: se paga igual"), sin=(0, ""),
        sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("Automobile Association de Sudáfrica: Uganda", "https://aa.co.za/uganda-cross-border")]),
    "ruanda": dict(
        fija=(0, ""), con=(0, "Con carnet no hay TIP ni tasa"),
        sin=(10, "TIP de 15 días: 15.000 RWF, sin prórroga en frontera"),
        sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("iOverlander, Rusumo: con carnet «you don't need money at the border except the USD for the VISA»",
                  "https://www.ioverlander.com/places/42422-rusumo-one-stop-border-post"),
                 ("iOverlander, Nemba: «Rwandan TIP- cost RFr 15000»", "https://www.ioverlander.com/places/204615-nemba-one-stop-border-post")]),
    # ------------------------------------------------------------- África austral
    "zambia": dict(
        fija=(35, "Carbon tax de 150–275 ZMW según cilindrada (~6–11 USD), Road Toll de la NRFA (~20 USD) y council levy (30 ZMW o hasta 20 USD según la frontera). No hay TIP de pago"),
        con=(0, ""), sin=(0, ""), sin_ok="si", fiab="CONFIRMADO", fuentes=[]),
    "malaui": dict(
        fija=(17, "Road Access Fee de 20 USD por vehículo"),
        con=(0, "Con carnet no hay TIP"), sin=(4, "TIP de 5.000–10.000 MWK"),
        sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("Visit Malawi: Road Access Fee «$20 per vehicle»", "https://visitmalawi.mw/getting-around-2/")]),
    "mozambique": dict(
        fija=(3, "TIP de ~R15 + formulario de declaración del vehículo de ~R50: obligatorio aunque se lleve carnet"),
        con=(0, "El carnet no ahorra nada"), sin=(0, ""), sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("Automobile Association de Sudáfrica: Mozambique", "https://aa.co.za/mozambique-cross-border")]),
    "zimbabue": dict(
        fija=(26, "Carbon tax de ~10 USD + peajes ZINARA de 10 USD a la entrada y 10 a la salida; TIP gratuito. El Road Access Fee se eliminó en julio de 2026. En Beitbridge, además, R100 de puente"),
        con=(0, ""), sin=(0, ""), sin_ok="si", fiab="CONFIRMADO", fuentes=[]),
    "botsuana": dict(
        fija=(7, "Entrada P50 + Road Fund P20 + levy del National Road Safety Fund P40 (válido hasta fin de año)"),
        con=(0, "El carnet sustituye al TIP, que es gratuito"), sin=(0, "TIP de BURS en frontera"),
        sin_ok="si", fiab="CONFIRMADO", fuentes=[]),
    "namibia": dict(
        fija=(27, "Cross-Border Charge de N$534 por entrada (Road Fund Administration, desde el 01-08-2026)"),
        con=(0, ""), sin=(0, "Permiso temporal en frontera"), sin_ok="si", fiab="CONFIRMADO",
        fuentes=[("Road Fund Administration: tarifas", "https://rfanam.com.na/fees-tariffs/")]),
    "sudafrica": dict(
        fija=(0, ""), con=(0, "Carnet sellado"),
        sin=(0, "TIP gratuito de 6 meses vía SARS (Traveller Management System). El ADAC sostiene que sin carnet piden depósito del arancel y agente aduanero"),
        sin_ok="dudoso", fiab="EN DISPUTA", fuentes=[]),
    "lesoto": dict(
        fija=(2, "Peaje por peso de ~R30"), con=(0, ""), sin=(0, ""), sin_ok="si", fiab="PROBABLE", fuentes=[]),
    "esuatini": dict(
        fija=(3, "Road tax de R50 a la entrada"), con=(0, ""), sin=(0, ""), sin_ok="si", fiab="PROBABLE", fuentes=[]),
}
# Cabinda es Angola a efectos de aduana
IMPORTACION["cabinda"] = dict(IMPORTACION["angola"])

# Cuánto dura cada permiso y si vale para volver a entrar (investigación del 01-12-2026).
# Por defecto cada parte (fija, con, sin, sinv) se paga en CADA entrada. REGLAS cambia eso:
#   reentra — {parte: días}: el mismo papel sirve para volver a entrar durante esos días desde la primera entrada
#   mes     — {parte: €}: se paga además por cada 30 días de estancia a partir del segundo mes
#   anual   — {parte: €}: esa parte de la cuota se paga una vez por año natural, no en cada entrada
#   dias    — {parte: días}: días que cubre el permiso; si la estancia es más larga, la app avisa (prórroga)
#   tope    — (días, "año"): días del vehículo en el país por año natural, sumando estancias
#   txt     — explicación para la tabla; fuentes — como en IMPORTACION
REGLAS = {
    "marruecos": dict(tope=(180, "año"), txt="El D16 ter se declara (gratis) en cada entrada; el vehículo puede estar 180 días por año natural sumando las estancias"),
    "argelia": dict(dias={"sin": 180}, txt="TIP de 90 días prorrogable otros 90"),
    "mauritania": dict(dias={"fija": 30}, txt="Passavant de 10 a 30 días según el agente: pedir el plazo largo si no se va directo a Senegal. Uno por entrada",
                       fuentes=[("Sahara Overland: pedir un TIP largo si no se va directo a Senegal", "https://sahara-overland.com/mauritania/")]),
    "senegal": dict(reentra={"sin": 40, "sinv": 40}, dias={"sin": 40, "sinv": 40},
                    txt="Passavant de 10 días (en Diama y Rosso suelen dar 48 h a 5 días) prorrogable dos veces 15 días gratis en Dakar, Saint-Louis o Ziguinchor. "
                        "Vale para volver a entrar mientras esté vigente (p. ej. tras cruzar Gambia): se paga una vez cada 40 días como máximo",
                    fuentes=[("Aduanas de Senegal: passavant de 10 días con dos prórrogas de 15",
                              "https://senegalcommerce.sec.gouv.sn/Documents/DGD/Proc%C3%A9dure/A%20l'entr%C3%A9e%20au%20S%C3%A9n%C3%A9gal.PDF"),
                             ("Horizons Unlimited (2020): «The passavant is also valid for reentry»",
                              "https://horizonsunlimited.com/hubb/sub-saharan-africa/senegal-diama-without-carnet-90861"),
                             ("iOverlander, Sabi: reentrada en Senegal con el TIP de 250 € de Diama", "https://www.ioverlander.com/places/31362-sabi-border")]),
    "gambia": dict(dias={"sin": 10}, txt="Passavant de 10 días, uno por entrada",
                   fuentes=[("iOverlander, frontera Senegal–Gambia: «passavant for 10 days»", "https://app.ioverlander.com/places/73882-border-crossing")]),
    "guinea-bisau": dict(dias={"sin": 14}, txt="Passavant de 2 semanas, uno por entrada"),
    "nigeria": dict(dias={"con": 120}, txt="Permiso de admisión temporal de 90 días prorrogable 30"),
    "ruanda": dict(dias={"sin": 15}, txt="TIP de 15 días, sin prórroga en frontera"),
    "tanzania": dict(mes={"fija": 17}, txt="Fuel levy de 5 USD por entrada y road tax de 20 USD por cada mes de estancia",
                     fuentes=[("Horizons Unlimited: «$25 including a $5 one-off fuel surcharge… additional months at $20/month»",
                               "https://horizonsunlimited.com/hubb/sub-saharan-africa/long-time-storage-tanzania-problems-90901-post581556")]),
    "kenia": dict(mes={"con": 35}, txt="Foreign Vehicle Permit de la NTSA por meses: 40 USD cada mes (100 USD tres meses)"),
    "uganda": dict(dias={"fija": 90}, txt="Temporary Road Licence de hasta 90 días, una por entrada"),
    "zambia": dict(txt="El certificado de carbon tax de un vehículo en importación temporal caduca al salir: carbon tax, peaje y levy en cada entrada",
                   fuentes=[("Customs and Excise Act de Zambia: el certificado expira con la reexportación",
                             "https://commons.laws.africa/akn/zm/act/2006/3/media/publication/zm-act-2006-3-publication-document.pdf")]),
    "zimbabue": dict(mes={"fija": 9}, dias={"fija": 30},
                     txt="Carbon tax de 10 USD en cada entrada y por cada mes más; peajes ZINARA en cada entrada y salida. El TIP se da por 30 días (ampliable en la ZIMRA hasta 3 meses)",
                     fuentes=[("ZIMRA: carbon tax de 10 USD al mes y por cada mes más", "https://ecustoms.zimra.co.zw/etip/files/TIPRequirements.pdf"),
                              ("The Herald (2026): TIP de 30 días como norma", "https://heraldonline.co.zw/zimra-tightens-temporary-import-permit-rules-for-foreign-vehicles/")]),
    "botsuana": dict(anual={"fija": 3}, txt="El levy del National Road Safety Fund (P40) vale hasta el 31 de diciembre; la entrada y el Road Fund se pagan en cada entrada",
                     fuentes=[("BURS: el levy de P40 caduca a final de diciembre", "https://www.burs.org.bw/index.php/customsexcisemain/customs-clearance/clearance-of-motor-vehicles")]),
    "namibia": dict(txt="Cross-Border Charge en cada entrada: no hay permiso de varias entradas",
                    fuentes=[("4x4 Community: «you'll have to purchase permits on every entry»", "https://www.4x4community.co.za/forum/showthread.php?p=3898244")]),
    "sudafrica": dict(dias={"sin": 180}, txt="TIP de 6 meses de la SARS"),
}
REGLAS["sahara-occidental"] = dict(txt="Lo cubre el D16 ter marroquí: los 180 días al año se cuentan con Marruecos")
REGLAS["cabinda"] = dict(txt="Como Angola")



SIN_OK = {
    "si": "Se entra sin carnet",
    "dudoso": "Hay entradas sin carnet, pero la norma lo exige o las fuentes no coinciden",
    "no": "Sin carnet no hay vía de entrada documentada",
}


def para(slug):
    """Datos de un país listos para el JSON de las páginas. Si el país no está en
    IMPORTACION, se arma desde data_cpd.py: carnet sin coste documentado y el coste
    sin carnet como texto, sin importe."""
    d = IMPORTACION.get(slug)
    if d is None:
        from data_cpd import CPD
        c = CPD.get(slug)
        if not c:
            return None
        nivel, fiab, alt, coste = c[0], c[1], c[2], c[3]
        d = dict(fija=(0, ""), con=(0, "Carnet sellado (sin coste documentado)"),
                 sin=(None, f"{alt}: {coste}"), sin_ok={"obligatorio": "no", "recomendable": "dudoso"}.get(nivel, "si"),
                 fiab=fiab, fuentes=[])
    out = {"fija": d["fija"][0], "fija_txt": d["fija"][1], "con": d["con"][0], "con_txt": d["con"][1],
           "sin": d["sin"][0], "sin_txt": d["sin"][1], "ok": d["sin_ok"], "fiab": d["fiab"],
           "fuentes": [list(f) for f in d.get("fuentes", [])]}
    if "sin_viejo" in d:
        out["sinv"], out["sinv_txt"] = d["sin_viejo"]
    r = REGLAS.get(slug)
    if r:
        out["reglas"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items() if k != "fuentes"}
        out["fuentes"] += [list(f) for f in r.get("fuentes", [])]
    return out
