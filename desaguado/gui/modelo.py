"""Modelo de la interfaz SIN Qt: campos de entrada, estado «imputado/dato», armado de las entradas del núcleo, carga/guardado de casos, informe exportable.

Los defectos se leen del núcleo (`circuito.DEFECTOS`, `calculo.OBJ_DEFECTO`): la GUI no puede divergir de lo que el núcleo imputa.
Un campo solo viaja al núcleo si el usuario lo marcó como DATO; los demás se omiten y el núcleo los imputa y los registra como supuestos.
"""
import datetime as dt
import json
import math

from .. import circuito as circ
from .. import dimensionamiento as dm
from ..calculo import OBJ_DEFECTO, calcular_desaguado, informe_completo, validar_entradas  # noqa: F401  (re-export)


def fecha_hoy():
    return dt.date.today().strftime("%d-%m-%y")


class Campo:
    """clave: ruta en las entradas del núcleo (p. ej. 'caso.harnero.apertura_um'); factor: valor_núcleo = valor_mostrado * factor."""

    def __init__(self, clave, etiqueta, unidad, defecto, tipo="float", factor=1.0, minimo=0.0, maximo=1e6, decimales=3, opciones=None, ayuda=""):
        self.clave, self.etiqueta, self.unidad, self.tipo = clave, etiqueta, unidad, tipo
        self.defecto = defecto           # se entrega en unidades del NÚCLEO y se guarda en las mostradas
        self.factor, self.minimo, self.maximo, self.decimales, self.opciones, self.ayuda = factor, minimo, maximo, decimales, opciones, ayuda
        self.defecto = self.desde_nucleo(defecto)

    def a_nucleo(self, v):
        return v if self.tipo in ("choice", "bool", "int") else float(v) * self.factor

    def desde_nucleo(self, v):
        return v if self.tipo in ("choice", "bool", "int") else float(v) / self.factor


def _d(ruta):
    return circ.DEFECTOS[ruta][0]


GRUPOS = [
    ("Alimentación", [
        Campo("caso.solidos_th", "Sólidos frescos", "t/h", _d("solidos_th"), decimales=2, maximo=2000, ayuda="Tonelaje de sólidos a desaguar (¿los ~35 t/h del molino?)."),
        Campo("caso.cw_alim_pct", "% sólidos en peso de la alimentación", "% peso", _d("cw_alim_pct"), decimales=1, minimo=1, maximo=85),
        Campo("caso.rho_s", "Densidad del sólido", "t/m³", _d("rho_s"), decimales=3, minimo=1, maximo=12),
        Campo("caso.rho_l", "Densidad del líquido (agua de mar)", "t/m³", _d("rho_l"), decimales=3, minimo=0.5, maximo=1.6),
    ]),
    ("Harnero desaguador", [
        Campo("caso.harnero.apertura_um", "Abertura del harnero", "mm", _d("harnero.apertura_um"), factor=1000.0, decimales=3, minimo=0.005, maximo=20,
              ayuda="DATO DE MAYOR SENSIBILIDAD. Se ingresa en mm (0,5 mm = 500 µm); d50 del harnero = abertura [Suposición]."),
        Campo("caso.harnero.alfa", "Nitidez α (curva de Lynch)", "–", _d("harnero.alfa"), decimales=2, minimo=0.5, maximo=50),
        Campo("caso.harnero.e_fino", "Finos al over (arrastre)", "fracción", _d("harnero.e_fino"), decimales=3, maximo=1),
        Campo("caso.harnero.e_grueso", "Gruesos al over", "fracción", _d("harnero.e_grueso"), decimales=3, maximo=1),
        Campo("caso.cw_over_pct", "% sólidos del over del harnero (ENTRADA)", "% peso", _d("cw_over_pct"), decimales=1, minimo=30, maximo=94.99,
              ayuda="Es una ENTRADA que usted fija (meta ≥ 65 %); el programa no la «logra», la usa como condición."),
    ]),
    ("Baterías de ciclones y destino de los underflow", [
        Campo("caso.destino_uf1", "Descarga del UF1", "", "harnero", tipo="choice", opciones=[("Sobre el harnero", "harnero"), ("Al cajón de alimentación", "cajon")]),
        Campo("caso.destino_uf2", "Descarga del UF2", "", "harnero", tipo="choice", opciones=[("Sobre el harnero", "harnero"), ("Al cajón de alimentación", "cajon")]),
        Campo("caso.bateria1.rf", "Batería 1: fracción de agua al underflow (Rf)", "fracción", _d("bateria1.rf"), decimales=3, maximo=0.99),
        Campo("caso.bateria1.m", "Batería 1: agudeza m (Rosin-Rammler)", "–", _d("bateria1.m"), decimales=2, minimo=0.2, maximo=20),
        Campo("caso.bateria2.rf", "Batería 2: fracción de agua al underflow (Rf)", "fracción", _d("bateria2.rf"), decimales=3, maximo=0.99),
        Campo("caso.bateria2.m", "Batería 2: agudeza m (Rosin-Rammler)", "–", _d("bateria2.m"), decimales=2, minimo=0.2, maximo=20),
    ]),
    ("Cortes buscados y criterios de diseño", [
        Campo("objetivos.d50c1_um", "Corte de aplicación batería 1", "µm", OBJ_DEFECTO["d50c1_um"][0], decimales=1, minimo=5, maximo=2000),
        Campo("objetivos.d50c2_um", "Corte de aplicación batería 2 (OF2 a planta)", "µm", OBJ_DEFECTO["d50c2_um"][0], decimales=1, minimo=5, maximo=2000),
        Campo("diseno.reserva", "Reserva de ciclones", "%", 0.20, factor=0.01, decimales=1, maximo=100),
        Campo("diseno.tolerancia", "Tolerancia de d50c aceptada", "fracción", dm.TOLERANCIA_DEFECTO, decimales=2, minimo=0.01, maximo=1,
              ayuda="Defecto 0,15. Valores altos aceptan candidatos lejos del corte buscado."),
        Campo("diseno.dP_min", "ΔP mínima admitida", "kPa", dm.DP_MIN, decimales=0, minimo=1, maximo=1000),
        Campo("diseno.dP_max", "ΔP máxima admitida", "kPa", dm.DP_MAX, decimales=0, minimo=1, maximo=1000),
        Campo("diseno.escalado_sqrt", "Escalar capacidad Q∝√ΔP desde un punto [Suposición]", "", False, tipo="bool"),
        Campo("diseno.max_iter", "Iteraciones máximas", "", 50, tipo="int", minimo=1, maximo=200),
    ]),
]
CAMPOS = {c.clave: c for _, cs in GRUPOS for c in cs}


def granulometria_defecto():
    tam, pct = circ._granulometria_defecto()
    return {"tamanos_um": list(tam), "pct": list(pct)}


def fila_cotizacion_vacia(c):
    return all(str(c.get(k, "")).strip() == "" for k in ("marca", "modelo", "Dc_mm", "dP_psi", "Q_m3h"))


class Estado:
    """Valores mostrados + marca de DATO por campo. Todo parte imputado (valor por defecto, es_dato=False)."""

    def __init__(self):
        self.valores = {k: c.defecto for k, c in CAMPOS.items()}
        self.es_dato = dict.fromkeys(CAMPOS, False)
        self.granulometria = granulometria_defecto()
        self.gran_es_dato = False
        self.sensibilidad = True
        self.biblioteca_ruta = None          # None = biblioteca/ciclones.json del repo
        self.extras = []                     # ciclones agregados por el usuario (esquema de la biblioteca v2)
        self.cotizaciones = []               # {marca, modelo, Dc_mm, dP_psi, Q_m3h}  (Q POR UN ciclón)

    def poner(self, clave, valor, dato=True):
        self.valores[clave] = valor
        self.es_dato[clave] = dato

    def restaurar_defectos(self):
        for k, c in CAMPOS.items():
            self.valores[k], self.es_dato[k] = c.defecto, False
        self.granulometria, self.gran_es_dato = granulometria_defecto(), False

    def imputados(self):
        return [CAMPOS[k].etiqueta for k, d in self.es_dato.items() if not d] + ([] if self.gran_es_dato else ["Granulometría"])

    # ---- hacia el núcleo
    def a_entradas(self):
        """Solo los campos marcados como DATO viajan; el resto lo imputa el núcleo (y queda en el registro de supuestos)."""
        e = {"sensibilidad": bool(self.sensibilidad)}
        for k, c in CAMPOS.items():
            if not self.es_dato[k] or k in ("diseno.dP_min", "diseno.dP_max", "diseno.max_iter"):
                continue
            sec, _, ruta = k.partition(".")
            d = e.setdefault(sec, {})
            sub = d
            ks = ruta.split(".")
            for kk in ks[:-1]:
                sub = sub.setdefault(kk, {})
            sub[ks[-1]] = c.a_nucleo(self.valores[k])
        e.setdefault("diseno", {})["max_iter"] = int(self.valores["diseno.max_iter"])      # parámetro técnico: siempre viaja (50 en vez de 20: el demo converge en ~27)
        if self.es_dato["diseno.dP_min"] or self.es_dato["diseno.dP_max"]:
            e.setdefault("diseno", {})["dP_rango"] = [self.valores["diseno.dP_min"], self.valores["diseno.dP_max"]]
        if self.gran_es_dato:
            e.setdefault("caso", {})["granulometria"] = {"tamanos_um": list(self.granulometria["tamanos_um"]), "pct": list(self.granulometria["pct"])}
        b = {}
        if self.biblioteca_ruta:
            b["ruta"] = self.biblioteca_ruta
        if self.extras:
            b["extras"] = list(self.extras)
        if self.cotizaciones:
            llenas = [dict(c) for c in self.cotizaciones if not fila_cotizacion_vacia(c)]       # las filas vacías no viajan
            if llenas:
                b["cotizaciones"] = llenas
        if b:
            e["biblioteca"] = b
        return e

    # ---- desde un caso guardado (formato del núcleo/CLI)
    def desde_entradas(self, e):
        self.restaurar_defectos()
        for k, c in CAMPOS.items():
            sec, _, ruta = k.partition(".")
            if k in ("diseno.dP_min", "diseno.dP_max"):
                r = (e.get("diseno") or {}).get("dP_rango")
                if r:
                    self.poner(k, r[0 if k.endswith("min") else 1])
                continue
            v = e.get(sec) or {}
            for kk in ruta.split("."):
                v = v.get(kk) if isinstance(v, dict) else None
            if v is not None:
                self.poner(k, c.desde_nucleo(v))
        g = (e.get("caso") or {}).get("granulometria")
        if g:
            self.granulometria, self.gran_es_dato = {"tamanos_um": list(g["tamanos_um"]), "pct": list(g["pct"])}, True
        self.sensibilidad = bool(e.get("sensibilidad", True))
        b = e.get("biblioteca") or {}
        self.biblioteca_ruta = b.get("ruta")
        self.extras = list(b.get("extras") or [])
        self.cotizaciones = [dict(c) for c in (b.get("cotizaciones") or [])]


def guardar_caso(estado, ruta):
    """JSON en el MISMO formato que lee la CLI (`python -m desaguado caso.json`), más metadatos."""
    doc = {"_AVISO": "Caso guardado por la interfaz. Solo contiene los valores marcados como DATO; el resto lo imputa el programa.",
           "_fecha": fecha_hoy(), **estado.a_entradas()}
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)


def cargar_caso(estado, ruta):
    with open(ruta, encoding="utf-8") as f:
        doc = json.load(f)
    if not isinstance(doc, dict):
        raise ValueError("el archivo no es un caso (se esperaba un objeto JSON)")
    estado.desde_entradas(doc)


# ---- tabla de capacidad escrita a mano: "30:4,2; 90:7,3" (kPa:L/s)
def parsear_capacidad(txt):
    txt = (txt or "").strip()
    if not txt:
        return None
    pts = []
    for tr in txt.replace(",", ".").split(";"):
        if not tr.strip():
            continue
        a, sep, b = tr.partition(":")
        if not sep:
            raise ValueError(f"punto «{tr.strip()}» sin ':' (use ΔP_kPa:Q_L/s por UN ciclón, separados por «;»)")
        x, y = float(a), float(b)
        if not (math.isfinite(x) and math.isfinite(y) and x > 0 and y > 0):
            raise ValueError(f"punto «{tr.strip()}»: ΔP y Q deben ser > 0")
        pts.append({"dP_kPa": x, "Q_Ls": y})
    return pts or None


def formatear_capacidad(cap):
    return "; ".join(f"{p['dP_kPa']:g}:{p['Q_Ls']:g}" for p in cap) if cap else ""


def ciclones_demo():
    """Los 7 ciclones FICTICIOS del caso demostrativo (para ver cómo se ve un resultado)."""
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "casos" / "ejemplo_demostrativo.json"
    with open(p, encoding="utf-8") as f:
        return json.load(f)["biblioteca"]["extras"]


def texto_informe(res, estado=None):
    """Informe exportable (texto): cabecera con fecha dd-mm-yy + informe completo del núcleo."""
    cab = [f"INFORME DESAGUADOR-CICLÓN — {fecha_hoy()}", "PRESELECCIÓN PRELIMINAR. No usa datos de planta.", ""]
    if estado is not None:
        cab.append("Valores NO confirmados por el usuario (imputados): " + (", ".join(estado.imputados()) or "ninguno"))
        cab.append("")
    return "\n".join(cab) + informe_completo(res)


def validar(estado):
    """Errores de las entradas: los rechazos de unidades/plausibilidad del núcleo + la validación del caso (p. ej. la granulometría debe sumar 100 %)."""
    from ..calculo import CLAVES_CASO
    e = estado.a_entradas()
    errs = validar_entradas(e)
    from ..biblioteca import entrada_desde_cotizacion
    for c in (e.get("biblioteca") or {}).get("cotizaciones", []):
        try:
            entrada_desde_cotizacion({k: v for k, v in c.items() if v not in (None, "")})
        except circ.ErrorDeDiseno as ex:
            errs.append(str(ex))
    if not errs:
        parcial = {k: e[k] for k in CLAVES_CASO if k in e}
        parcial.update(e.get("caso") or {})
        try:
            circ.completar_caso(parcial)
        except (circ.ErrorDeDiseno, ValueError, KeyError, TypeError) as ex:
            errs.append(str(ex))
    return errs
