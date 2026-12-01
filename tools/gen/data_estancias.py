# -*- coding: utf-8 -*-
"""Cuánto dura cada visado y cada permiso, y si sirve para volver a entrar.

El presupuesto ya no cuenta «un visado por estancia» a ciegas: con las fechas
del viaje elige, país por país, la combinación más barata de visados que cubre
todas las estancias (una entrada, varias entradas, validez), y avisa cuando una
estancia pasa de lo permitido.

VISADO[slug] (pasaporte español, turismo):
  libre — sin visado: dict(dias=máximo por entrada, tope=(días, "año"|"12m") o None)
  op    — modalidades de pago: lista de dict(
            n=nombre, ent=entradas (1, 2 o 99 = múltiples),
            vent=días entre la primera entrada y la última salida que cubre,
            est=días máximos por estancia (None = los de vent),
            eur=euros por persona (None = importe sin publicar: no entra en el cálculo),
            entre=países por los que se puede salir y volver con el mismo documento
                  (solo Kenia: la eTA sirve para volver de un país de la EAC))
  nota, fuente=(título, url)
Un país sin entrada aquí se calcula como antes: un visado de una entrada por
estancia al precio de data_presupuesto.VISADOS.

REGIONALES: visados conjuntos (KAZA, EATV). El presupuesto los usa solo si
salen más baratos que los visados sueltos de las estancias que cubren.

Investigación del 01-12-2026. Cambio: el de data_presupuesto (USD_EUR del BCE).
"""
from data_presupuesto import USD_EUR, XOF_EUR

U = lambda usd: round(usd * USD_EUR)          # dólares → euros
X = lambda xof: round(xof * XOF_EUR)          # francos CFA → euros

EAC = ["uganda", "tanzania", "ruanda", "burundi", "rd-congo", "sudan-del-sur", "somalia"]


def op(n, ent, vent, eur, est=None, entre=None):
    d = {"n": n, "ent": ent, "vent": vent, "est": est, "eur": eur}
    if entre:
        d["entre"] = entre
    return d


VISADO = {
    # ------------------------------------------------------------- norte y Sáhara
    "marruecos": dict(libre=dict(dias=90), nota="Sin visado: 90 días por entrada. Cada salida y vuelta abre otros 90."),
    "sahara-occidental": dict(libre=dict(dias=90), nota="Mismo sello que Marruecos: Marruecos y el Sáhara cuentan juntos."),
    "tunez": dict(libre=dict(dias=90), nota="Sin visado: 90 días."),
    "argelia": dict(op=[op("Visado de turismo, una entrada", 1, 30, 65)],
                    nota="Visado presencial en Madrid; la duración la fija el consulado. Una entrada."),
    "mauritania": dict(
        op=[op("eVisa de 30 días, una entrada", 1, 30, 55),
            op("eVisa de 90 días, entradas múltiples", 99, 90, None)],
        nota="El eVisa de la ANRPTS se pide por 30, 60 o 90 días y por una, dos o varias entradas; solo está publicado el de 30 días y una "
             "entrada (55 €). Si se vuelve a cruzar Mauritania antes de 90 días (p. ej. ida y vuelta de Senegal), la ANRPTS indicó a un "
             "viajero que pidiera el de 90 días y entradas múltiples: importe sin publicar. Ida en enero y vuelta en verano: dos visados.",
        fuente=("France Diplomatie: 55 € por un visado de 30 días y una entrada",
                "https://www.diplomatie.gouv.fr/fr/information-par-pays/mauritanie/conseils-aux-voyageurs-entree-sejour")),
    # ------------------------------------------------------------- África occidental
    "senegal": dict(libre=dict(dias=90), nota="Sin visado: 90 días por entrada."),
    "gambia": dict(libre=dict(dias=90), nota="Sin visado: 90 días por entrada."),
    "guinea-bisau": dict(op=[op("Visado de 30 días, una entrada", 1, 30, X(25000))],
                         nota="25.000 FCFA en el consulado de Ziguinchor (2025)."),
    "guinea": dict(
        op=[op("eVisa de una entrada", 1, 30, U(100))],
        nota="Guinea suspendió en 2026 los visados de entradas múltiples para ciudadanos de la UE (reciprocidad): cada entrada, un visado. "
             "Tramitación de hasta 45 días.",
        fuente=("VisasNews: visado a 100 USD, 45 días de trámite y sin entradas múltiples para la UE",
                "https://visasnews.com/guinee-le-visa-passe-a-100-dollars-et-le-delai-a-45-jours-pour-les-ressortissants-de-lue/")),
    "sierra-leona": dict(op=[op("eVisa de una entrada", 1, 30, U(80)), op("eVisa de entradas múltiples", 99, 90, U(160))],
                         nota="80 USD una entrada y 160 USD múltiple (evisa.sl). Validez del múltiple sin confirmar: se cuentan 90 días."),
    "liberia": dict(op=[op("Visado de una entrada", 1, 30, 100), op("Visado de entradas múltiples", 99, 90, 200)],
                    nota="100 € una entrada y 200 € múltiple (MAEC). Validez del múltiple sin confirmar: se cuentan 90 días."),
    "costa-de-marfil": dict(op=[op("Visado de una entrada (embajada en Madrid)", 1, 90, 50)],
                            nota="Visado corto presencial; una entrada. El antiguo «visado Entente» (5 países) ya no se expide."),
    "ghana": dict(
        op=[op("eVisa de una entrada", 1, 60, U(260)), op("eVisa de entradas múltiples", 99, 90, U(468))],
        nota="eVisa desde el 25-05-2026: 260 USD una entrada y 468 USD múltiple (tramitación normal). Estancia de 30 a 90 días según lo concedido.",
        fuente=("VisasNews: tarifas del nuevo eVisa de Ghana", "https://visasnews.com/en/ghana-officially-launches-new-e-visa-portal/")),
    "togo": dict(
        op=[op("eVisa de 1 a 15 días, una entrada", 1, 15, X(25000)),
            op("eVisa de 16 a 30 días, entradas múltiples", 99, 30, X(45000)),
            op("eVisa de 31 a 90 días, entradas múltiples", 99, 90, X(65000))],
        nota="Tres modalidades en voyage.gouv.tg; ya no se da en frontera."),
    "benin": dict(
        op=[op("eVisa de 30 días, una entrada", 1, 30, 50), op("eVisa de 30 días, entradas múltiples", 99, 30, 75),
            op("eVisa de 90 días, entradas múltiples", 99, 90, 100)],
        nota="Tarifa oficial publicada en evisa.bj.",
        fuente=("evisa.bj: costes de los visados", "https://evisa.bj/articles/costs-of-entry-visas-to-benin/8c948600-ca08-443e-bac9-33aae6583b54")),
    "nigeria": dict(op=[op("eVisa de 30 días, una entrada", 1, 30, 250)], nota="Una entrada, 30 días (MAEC, ~250 €)."),
    # ------------------------------------------------------------- África central
    "camerun": dict(op=[op("eVisa (EvisaCam)", 1, 90, 153)],
                    nota="Por el portal sale como entrada única; las múltiples quedan a criterio de la embajada. Validez de hasta 6 meses."),
    "gabon": dict(op=[op("Visado de una entrada (París)", 1, 30, 110)], nota="El eVisa solo vale llegando en avión."),
    "guinea-ecuatorial": dict(op=[op("eVisa, una entrada", 1, 90, 105)]),
    "congo": dict(op=[op("Visado de 15 días, una entrada", 1, 15, 55), op("Visado de 91 días, una entrada", 1, 91, 110),
                      op("Visado de 91 días, entradas múltiples", 99, 91, 220)],
                  nota="Importes de agencia (09-2026); el MAEC solo confirma que se tramita en París."),
    "rd-congo": dict(op=[op("Visado de 3 meses, una entrada", 1, 90, 200), op("Visado de 3 meses, entradas múltiples", 99, 90, 225)],
                     nota="En persona en Madrid. La validez corre desde la emisión."),
    "angola": dict(libre=dict(dias=30, tope=(90, "año")), nota="Sin visado: 30 días por entrada y 90 al año."),
    # ------------------------------------------------------------- África oriental
    "kenia": dict(
        op=[op("eTA (vale para volver de la EAC)", 99, 90, U(30), est=90, entre=EAC)],
        nota="La eTA es de una entrada, pero sirve para volver a Kenia tras pasar solo por países de la EAC (Uganda, Tanzania, Ruanda…) "
             "mientras siga vigente (90 días). Saliendo a otro país hay que pedir otra.",
        fuente=("Wikipedia, política de visados de Kenia: reentrada desde la EAC con la eTA vigente",
                "https://en.wikipedia.org/wiki/Visa_policy_of_Kenya")),
    "tanzania": dict(
        op=[op("eVisa ordinario, una entrada", 1, 90, U(50)), op("eVisa de entradas múltiples (12 meses)", 99, 365, U(100), est=90)],
        nota="50 USD una entrada; 100 USD el de entradas múltiples, válido 12 meses y 90 días por estancia (tarifa de la embajada).",
        fuente=("Embajada de Tanzania: tarifas de visado", "https://www.my.tzembassy.go.tz/services/visa-fee")),
    "uganda": dict(op=[op("eVisa de una entrada", 1, 90, U(50))], nota="Una entrada. Con Kenia y Ruanda, mirar el East Africa Tourist Visa."),
    "ruanda": dict(
        op=[op("Visado de 30 días, una entrada", 1, 30, U(50)), op("Visado de 90 días, entradas múltiples", 99, 90, U(70))],
        nota="A la llegada o por Irembo.",
        fuente=("Dirección de Migración de Ruanda: visado de visitante", "https://www.migration.gov.rw/visa/visitors-visa")),
    "burundi": dict(op=[op("eVisa de un mes", 1, 30, U(90))]),
    # ------------------------------------------------------------- África austral
    "zambia": dict(libre=dict(dias=90, tope=(90, "12m")), nota="Sin visado: 90 días en 12 meses."),
    "zimbabue": dict(
        op=[op("Visado de una entrada", 1, 30, U(30)), op("Visado de dos entradas", 2, 60, U(45), est=30),
            op("Visado de entradas múltiples", 99, 180, U(55), est=30)],
        nota="30 USD una entrada y 45 USD dos entradas en frontera. El múltiple (55 USD) se pide ya en el país con una carta y tarda unos 7 días hábiles.",
        fuente=("Embajada de Zimbabue en Berlín: tarifas", "https://www.zimembassyberlin.gov.zw/?p=791")),
    "malaui": dict(
        op=[op("eVisa de una entrada", 1, 30, U(50)), op("eVisa de entradas múltiples (6 meses)", 99, 180, U(150), est=30),
            op("eVisa de entradas múltiples (12 meses)", 99, 365, U(250), est=30)],
        nota="Portal oficial evisa.gov.mw. Se conceden 30 días por estancia, prorrogables en el país.",
        fuente=("evisa.gov.mw: tarifas", "https://evisa.gov.mw/Faq")),
    "mozambique": dict(op=[op("Exención de 30 días con registro electrónico previo", 1, 30, 9)],
                       nota="Sin visado hasta 30 días por entrada, con permiso electrónico previo (~650 MZN según fuente no oficial)."),
    "botsuana": dict(libre=dict(dias=90, tope=(90, "12m")), nota="Sin visado: 90 días en 12 meses."),
    "namibia": dict(
        op=[op("Visado a la llegada o eVisa (entradas múltiples)", 99, 90, 78)],
        nota="Desde el 01-04-2025: N$1.600. Se concede de entradas múltiples por los días que se pidan, hasta 90 en el año natural: "
             "sirve para salir a Botsuana o Zambia y volver. Pide los días de todo el paso por la región.",
        fuente=("Gondwana Collection: el eVisa sale de entradas múltiples", "https://gondwana-collection.com/visa-namibia-information")),
    "sudafrica": dict(libre=dict(dias=90), nota="Sin visado: 90 días por entrada."),
    "lesoto": dict(libre=dict(dias=14), nota="Sin visado: 14 días por entrada."),
    "esuatini": dict(libre=dict(dias=30), nota="Sin visado: 30 días por entrada."),
}
VISADO["cabinda"] = dict(VISADO["angola"])

REGIONALES = [
    dict(id="kaza", n="KAZA UniVisa (Zambia y Zimbabue)", paises=["zambia", "zimbabue"], tolera=["botsuana"], eur=U(50), vent=30,
         nota="50 USD, 30 días, entradas múltiples entre Zambia y Zimbabue (y excursiones de un día a Botsuana por Kazungula). "
              "Dormir en Botsuana lo anula.",
         fuente=("Departamento de Inmigración de Zambia (vía Travel and Tour World, 2026)",
                 "https://www.travelandtourworld.com/news/article/71l8v4lfeeby/")),
    dict(id="eatv", n="East Africa Tourist Visa (Kenia, Uganda y Ruanda)", paises=["kenia", "uganda", "ruanda"], tolera=[], eur=U(100), vent=90,
         nota="100 USD, 90 días, entradas múltiples mientras no se salga de los tres países.",
         fuente=("Dirección de Migración de Ruanda", "https://migration.gov.rw/index.php?id=11")),
]


def para(slug):
    """Datos de visado de un país para el JSON de las páginas (o None)."""
    v = VISADO.get(slug)
    if not v:
        return None
    out = {}
    if "libre" in v:
        out["libre"] = {"dias": v["libre"]["dias"], "tope": list(v["libre"]["tope"]) if v["libre"].get("tope") else None}
    if "op" in v:
        out["op"] = v["op"]
    out["nota"] = v.get("nota", "")
    if v.get("fuente"):
        out["fuente"] = list(v["fuente"])
    return out


def regionales():
    return [{k: (list(x) if isinstance(x, tuple) else x) for k, x in r.items()} for r in REGIONALES]
