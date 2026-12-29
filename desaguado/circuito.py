"""Circuito de desaguado: harnero + batería 1 + batería 2 (núcleo de cálculo, sin GUI, solo stdlib).

Topología (dato de Jorge): alimentación -> cajón A -> harnero.  OVER = relave final (>= 65 % sólidos en peso, medido en el over).
Undersize -> cajón B -> batería 1: UF1 vuelve al harnero; OF1 -> cajón C -> batería 2: UF2 vuelve al harnero; OF2 regresa a planta.
Sin agua de lavado. UF1/UF2 pueden descargar 'sobre el harnero' o 'al cajón de alimentación' (opción por batería).

Solución EXACTA y lineal por tamaño (curvas y_i, e_i y fracciones de agua fijas):
    r_i = (1 - e_i) * [y1_i + (1 - y1_i) * y2_i]      s_A,i = F_i / (1 - r_i)      requiere r_i < 1
El agua cierra en forma explícita (ver resolver_circuito). El acoplamiento no lineal (d50c depende de Cv, presión) se maneja
en dimensionamiento.disenar_circuito.
"""
import math

from .externos.lynchrao.lynch_rao import particion_reducida
from .supuestos import Registro


class ErrorDeDiseno(ValueError):
    """Error CONTROLADO de entrada o de factibilidad de diseño (mensaje claro en español). Subclase de ValueError."""

# Curva de partición corregida (a underflow), Rosin-Rammler: y' = 1 - exp(-ln2 (d/d50c)^m)  [P: SysCAD, ec. 15]. Pasa por 0,5 en d = d50c.
LN2 = 0.693147
CV_UF_DUDOSO = 60.0   # [Suposición] umbral de plausibilidad (Arterburn da 50-53 % vol típico en molienda); NO es un límite verificado


def particion_rr(d_um, d50c_um, m, bypass):
    """Recuperación REAL a underflow: bypass + (1 - bypass) * y'(d/d50c). bypass = fracción de finos al underflow (clásico: = Rf)."""
    if d50c_um <= 0 or m <= 0 or not 0 <= bypass < 1:
        raise ErrorDeDiseno("d50c > 0, m > 0 y 0 <= bypass < 1")
    y = 1.0 - math.exp(-LN2 * (d_um / d50c_um) ** m)
    return bypass + (1.0 - bypass) * y


def particion_lynch(x, alfa):
    """Curva de partición reducida de Lynch y'(x), x = d/d50. Delega en la implementación de Robin (externos/lynchrao/lynch_rao.py):
    una sola curva en el cálculo. Pasa por 0,5 en x = 1. (La curva Whiten-Beta de Bond es otra familia y no se mezcla.)"""
    if alfa <= 0 or x < 0:
        raise ErrorDeDiseno("alfa > 0 y x >= 0")
    if alfa * x > 700 or alfa > 700:
        return 1.0
    return float(particion_reducida(x, 1.0, alfa))


# ---------- valores por defecto (TODOS son supuestos, no datos) ----------
def _granulometria_defecto(p80_um=150.0, n=1.0):
    lim = [1180.0, 850.0, 600.0, 425.0, 300.0, 212.0, 150.0, 106.0, 75.0, 53.0, 38.0, 25.0, 15.0, 0.0]
    d0 = p80_um / (-math.log(0.2)) ** (1.0 / n)
    f = [1.0 - math.exp(-((b / d0) ** n)) if b > 0 else 0.0 for b in lim]
    pct = [100.0 * (f[k] - f[k + 1]) for k in range(len(lim) - 1)]
    pct[0] += 100.0 * (1.0 - f[0])
    tam = [math.sqrt(lim[k] * lim[k + 1]) if lim[k + 1] > 0 else lim[k] / 2.0 for k in range(len(lim) - 1)]
    tot = sum(pct)
    return tam, [p * 100.0 / tot for p in pct]


NOTA_DEMO = "Suposición de DEMOSTRACIÓN, sin respaldo de planta"
DEFECTOS = {
    "solidos_th": (35.0, "Suposición: ~35 t/h de molino (dato de Jorge); no confirmado que sea lo que llega al desaguado"),
    "cw_alim_pct": (35.0, NOTA_DEMO),
    "rho_s": (2.7, NOTA_DEMO + "; medir con picnómetro"),
    "rho_l": (1.025, "Agua de mar; 1,025 por confirmar"),
    "harnero.apertura_um": (500.0, NOTA_DEMO + "; sin datos del harnero (0,5 mm, valor de Robin dentro de su rango 0,1-1 mm). ES EL DATO DE MAYOR SENSIBILIDAD: ver tabla"),
    "harnero.d50_um": (None, "Suposición: d50 del harnero = abertura (sin fuente que relacione ambos)"),
    "harnero.alfa": (4.0, NOTA_DEMO + ": nitidez de la curva de Lynch del harnero (rango 2-12 de Robin)"),
    "harnero.e_grueso": (0.95, NOTA_DEMO + ": fracción de sólidos gruesos que va al over"),
    "harnero.e_fino": (0.05, NOTA_DEMO + ": fracción de sólidos finos al over por arrastre de humedad (rango 0-0,3 de Robin)"),
    "curvas_calibradas": (False, "Las curvas de partición de las baterías (m, Rf, bypass) NO están calibradas con muestreo de planta"),
    "cw_over_pct": (65.0, "ENTRADA, no resultado: objetivo de Jorge (>= 65 % en peso en el over). Defecto 65 = caso conservador para OF2 (over más húmedo deja menos agua en OF2); ver sensibilidad a 70"),
    "bateria1.rf": (0.30, NOTA_DEMO + ": fracción del agua de alimentación que va al underflow"),
    "bateria2.rf": (0.30, NOTA_DEMO + ": fracción del agua de alimentación que va al underflow"),
    "bateria1.m": (2.0, NOTA_DEMO + ": agudeza de la curva Rosin-Rammler"),
    "bateria2.m": (2.0, NOTA_DEMO + ": agudeza de la curva Rosin-Rammler"),
    "bateria1.bypass": (None, "Por defecto = Rf (bypass de finos igual a la fracción de agua al underflow; relación clásica [P])"),
    "bateria2.bypass": (None, "Por defecto = Rf (bypass de finos igual a la fracción de agua al underflow; relación clásica [P])"),
    "destino_uf1": ("harnero", "Opción: 'harnero' (descarga sobre el harnero) o 'cajon' (se suma al cajón de alimentación)"),
    "destino_uf2": ("harnero", "Opción: 'harnero' o 'cajon'"),
}


def _get(d, ruta):
    for k in ruta.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _set(d, ruta, v):
    ks = ruta.split(".")
    for k in ks[:-1]:
        d = d.setdefault(k, {})
    d[ks[-1]] = v


def completar_caso(parcial):
    """Completa un caso parcial con valores por defecto REGISTRADOS como supuestos. Devuelve (caso, Registro). No pisa lo ingresado.
    Claves: solidos_th, cw_alim_pct, rho_s, rho_l, granulometria{tamanos_um,pct}, harnero{e | apertura_um,e_grueso,e_fino},
    cw_over_pct, bateria1/2{rf,m,bypass}, destino_uf1/2."""
    caso, reg = {}, Registro()
    for ruta, (val, nota) in DEFECTOS.items():
        if ruta.startswith("harnero.") and _get(parcial, "harnero.e") is not None:
            continue
        if ruta == "curvas_calibradas" and _get(parcial, ruta) is not None:
            caso[ruta] = _get(parcial, ruta)
            reg.dato(ruta, caso[ruta])
            continue
        v = _get(parcial, ruta)
        if v is None:
            reg.imputar(ruta, val, nota)
            _set(caso, ruta, val)
        else:
            reg.dato(ruta, v)
            _set(caso, ruta, v)
    g = _get(parcial, "granulometria")
    if g is None:
        tam, pct = _granulometria_defecto()
        g = {"tamanos_um": tam, "pct": pct}
        reg.imputar("granulometria", pct, "DEMOSTRACIÓN: distribución Rosin-Rammler con P80 = 150 µm, 13 clases; REEMPLAZAR con la de planta")
    else:
        reg.dato("granulometria", g["pct"])
    caso["granulometria"] = {"tamanos_um": list(g["tamanos_um"]), "pct": list(g["pct"])}
    if _get(parcial, "harnero.e") is not None:
        reg.dato("harnero.e", parcial["harnero"]["e"])
        caso.setdefault("harnero", {})["e"] = list(parcial["harnero"]["e"])
    validar_caso(caso)
    return caso, reg


def validar_caso(c):
    def num(x, nombre, lo, hi, estricto_lo=True):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ErrorDeDiseno(f"{nombre}: número finito requerido")
        if (x <= lo if estricto_lo else x < lo) or x > hi:
            raise ErrorDeDiseno(f"{nombre}: fuera de rango ({lo}, {hi}]")
    num(c["solidos_th"], "solidos_th", 0, 1e5)
    num(c["cw_alim_pct"], "cw_alim_pct", 0, 99.9)
    num(c["rho_l"], "rho_l", 0.5, 1.6)
    num(c["rho_s"], "rho_s", c["rho_l"], 12)
    num(c["cw_over_pct"], "cw_over_pct", 0, 99.9)
    g = c["granulometria"]
    if len(g["tamanos_um"]) != len(g["pct"]) or not g["pct"]:
        raise ErrorDeDiseno("granulometría: largos distintos o vacía")
    for t in g["tamanos_um"]:
        num(t, "tamaño", 0, 1e5)
    for p in g["pct"]:
        num(p, "pct", -1e-12, 100.0, estricto_lo=False)
    if abs(sum(g["pct"]) - 100.0) > 0.5:
        raise ErrorDeDiseno("granulometría: pct debe sumar 100 (±0,5)")
    n = len(g["pct"])
    h = c["harnero"]
    if "e" in h:
        if len(h["e"]) != n or any(not 0 <= x <= 1 for x in h["e"]):
            raise ErrorDeDiseno("harnero.e: un valor 0-1 por clase")
    else:
        for k in ("e_grueso", "e_fino"):
            num(h[k], "harnero." + k, -1e-12, 1.0, estricto_lo=False)
        if h["e_fino"] > h["e_grueso"]:
            raise ErrorDeDiseno("harnero: e_fino no puede superar a e_grueso")
        num(h["apertura_um"], "harnero.apertura_um", 0, 1e5)
        num(h["alfa"], "harnero.alfa", 0, 50)
        if h.get("d50_um") is not None:
            num(h["d50_um"], "harnero.d50_um", 0, 1e5)
    for b in ("bateria1", "bateria2"):
        num(c[b]["rf"], b + ".rf", -1e-12, 0.999, estricto_lo=False)
        num(c[b]["m"], b + ".m", 0, 50)
        if c[b].get("bypass") is not None:
            num(c[b]["bypass"], b + ".bypass", -1e-12, 0.999, estricto_lo=False)
    for k in ("destino_uf1", "destino_uf2"):
        if c[k] not in ("harnero", "cajon"):
            raise ErrorDeDiseno(f"{k}: 'harnero' o 'cajon'")


def particion_harnero(caso):
    """Fracción de sólidos de cada clase que va al OVER (e_i). CONVENCIÓN ÚNICA:
    e_i = e_fino + (e_grueso - e_fino) * y'(d_i/d50; alfa), y' = curva de Lynch; d50 = abertura si no se imputa otro valor [Suposición].
    Si se da 'harnero.e' (lista) se usa tal cual."""
    h = caso["harnero"]
    if "e" in h:
        return list(h["e"])
    d50 = h.get("d50_um") or h["apertura_um"]
    return [h["e_fino"] + (h["e_grueso"] - h["e_fino"]) * particion_lynch(d / d50, h["alfa"]) for d in caso["granulometria"]["tamanos_um"]]


def _corriente(s_i, w, rho_s, rho_l):
    s = sum(s_i)
    q = s / rho_s + w / rho_l           # m3/h
    return {"s_i": s_i, "s_th": s, "w_th": w, "cw_pct": 100.0 * s / (s + w) if s + w > 0 else float("nan"),
            "cv_pct": 100.0 * (s / rho_s) / q if q > 0 else float("nan"), "q_m3h": q, "q_Ls": q / 3.6,
            "rho_t_m3": (s + w) / q if q > 0 else float("nan")}


def resolver_circuito(caso, d50c1_um, d50c2_um, umbral_aviso_r=0.95):
    """Resuelve el circuito para cortes REALES (de aplicación) d50c1 y d50c2. Lanza ValueError si el sistema es infactible
    (r_i >= 1 para algún tamaño, o el harnero retiene más agua que la alimentada). Devuelve dict con corrientes y avisos."""
    validar_caso(caso)
    g = caso["granulometria"]
    d = g["tamanos_um"]
    n = len(d)
    rs, rl = caso["rho_s"], caso["rho_l"]
    F = [caso["solidos_th"] * p / 100.0 for p in g["pct"]]
    wF = caso["solidos_th"] * (100.0 - caso["cw_alim_pct"]) / caso["cw_alim_pct"]
    e = particion_harnero(caso)
    b1, b2 = caso["bateria1"], caso["bateria2"]
    by1 = b1["rf"] if b1.get("bypass") is None else b1["bypass"]
    by2 = b2["rf"] if b2.get("bypass") is None else b2["bypass"]
    y1 = [particion_rr(x, d50c1_um, b1["m"], by1) for x in d]
    y2 = [particion_rr(x, d50c2_um, b2["m"], by2) for x in d]
    avisos = []
    r = [(1 - e[i]) * (y1[i] + (1 - y1[i]) * y2[i]) for i in range(n)]
    for i in range(n):
        if F[i] > 0 and r[i] >= 1.0 - 1e-12:
            raise ErrorDeDiseno(f"Circuito inestable en la clase {d[i]:.0f} µm: r={r[i]:.6f} >= 1 (ni el harnero ni OF2 evacuan ese tamaño)")
        if F[i] > 0 and r[i] > umbral_aviso_r:
            avisos.append(f"Clase {d[i]:.0f} µm: r={r[i]:.3f}; la carga circulante de ese tamaño se amplifica x{1 / (1 - r[i]):.0f}")
    sA = [F[i] / (1 - r[i]) for i in range(n)]
    sOV = [e[i] * sA[i] for i in range(n)]
    sUS = [(1 - e[i]) * sA[i] for i in range(n)]
    sUF1 = [y1[i] * sUS[i] for i in range(n)]
    sOF1 = [sUS[i] - sUF1[i] for i in range(n)]
    sUF2 = [y2[i] * sOF1[i] for i in range(n)]
    sOF2 = [sOF1[i] - sUF2[i] for i in range(n)]
    # agua: w_OV fijada por el % sólidos del over; g = fracción del agua del undersize que vuelve al harnero vía UF1/UF2
    wOV = sum(sOV) * (100.0 - caso["cw_over_pct"]) / caso["cw_over_pct"]
    if wOV > wF:
        raise ErrorDeDiseno("Infactible: el over retiene más agua que la alimentación; el cw del over pedido no es alcanzable con esta alimentación")
    gg = b1["rf"] + (1 - b1["rf"]) * b2["rf"]
    wUS = (wF - wOV) / (1 - gg)
    wUF1 = b1["rf"] * wUS
    wOF1 = wUS - wUF1
    wUF2 = b2["rf"] * wOF1
    wOF2 = wOF1 - wUF2
    wA = wUS + wOV
    if abs(wA - (wF + wUF1 + wUF2)) > 1e-9 * max(1.0, wA):
        raise ValueError("Error interno: el balance de agua no cierra")
    cor = {"F": _corriente(F, wF, rs, rl), "A": _corriente(sA, wA, rs, rl), "OV": _corriente(sOV, wOV, rs, rl),
           "US": _corriente(sUS, wUS, rs, rl), "UF1": _corriente(sUF1, wUF1, rs, rl), "OF1": _corriente(sOF1, wOF1, rs, rl),
           "UF2": _corriente(sUF2, wUF2, rs, rl), "OF2": _corriente(sOF2, wOF2, rs, rl)}
    # cajón A recibe la alimentación fresca y los UF cuyo destino sea 'cajon'; los 'harnero' caen directo sobre el harnero
    qA = cor["F"]["q_Ls"] + sum(cor[k]["q_Ls"] for k, dest in (("UF1", caso["destino_uf1"]), ("UF2", caso["destino_uf2"])) if dest == "cajon")
    qdir = sum(cor[k]["q_Ls"] for k, dest in (("UF1", caso["destino_uf1"]), ("UF2", caso["destino_uf2"])) if dest == "harnero")
    if cor["OF2"]["s_th"] > 0 and cor["OF2"]["cw_pct"] > cor["F"]["cw_pct"]:
        avisos.append("OF2 sale con más % sólidos que la alimentación: revisar los supuestos")
    for k in ("UF1", "UF2"):
        if cor[k]["s_th"] > 0 and cor[k]["cv_pct"] > CV_UF_DUDOSO:
            avisos.append(f"{k}: {cor[k]['cv_pct']:.0f} % sólidos en volumen (> {CV_UF_DUDOSO:g} %, umbral [S] de plausibilidad física): "
                          "probable sobreestimación de sólidos al underflow o Rf demasiado bajo")
    return {"corrientes": cor, "r_i": r, "e_i": e, "y1_i": y1, "y2_i": y2, "tamanos_um": list(d),
            "q_cajon_A_Ls": qA, "q_directo_harnero_Ls": qdir, "q_alim_harnero_Ls": cor["A"]["q_Ls"],
            "carga_circulante_UF1_pct": 100 * cor["UF1"]["s_th"] / cor["F"]["s_th"],
            "carga_circulante_UF2_pct": 100 * cor["UF2"]["s_th"] / cor["F"]["s_th"],
            "cw_over_pct": cor["OV"]["cw_pct"], "cumple_65_over": cor["OV"]["cw_pct"] >= 65.0 - 1e-9,
            "cw_over_es_entrada": True, "margen_65_pts": cor["OV"]["cw_pct"] - 65.0, "cortes_um": (d50c1_um, d50c2_um),
            "cw_of2_pct": cor["OF2"]["cw_pct"], "avisos": avisos,
            "nota_65": "El 65 % de sólidos del over es una ENTRADA (supuesto sobre el harnero), NO un resultado calculado."}
