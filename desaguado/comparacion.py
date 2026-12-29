"""Comparación Krebs vs Nageswararao (Bond) para cada batería, usando las fórmulas de Bond SIN modificar (externos/nageswararao).

Frontera de unidades: este módulo habla las unidades del núcleo (cm, L/s, %, µm) y convierte al SI de Bond con contrato_unidades.
Sin constantes K calibradas (no hay datos de planta) NO hay comparación absoluta: se entrega solo una TENDENCIA relativa
(sensibilidad del d50c a ±20 % de presión, en la que K se cancela) y se dice por qué. Con K del usuario se compara ΔP y d50c y se
proponen candidatos con el hook calc_fn (Nageswararao como método alternativo de dimensionamiento).
"""
import math
import warnings

from . import contrato_unidades as cu
from .dimensionamiento import ErrorDeDiseno, proponer_bateria
from .externos.nageswararao.nageswararao import ALFA_MAX, BETA_MAX
from .externos.nageswararao import (Calibracion, Constantes, ErrorEntrada, Geometria, ResultadoNoFisico, banner, constantes_placeholder, d50c_um, densidad_pulpa, evaluar_ciclon, presion_kpa)
from .externos.nageswararao.adaptador import entrada_biblioteca

# [Suposición] proporciones geométricas cuando no se entrega la geometría del modelo (puntos medios de los rangos Krebs/Arterburn)
PROP_GEOMETRIA = {"Di": 0.20, "Do": 0.35, "Du": 0.225, "Lc": 1.0, "theta_deg": 20.0}
NOTA_GEOMETRIA = ("Geometría interna (Di, Do, Du, Lc, θ) imputada con proporciones de Dc "
                  f"{PROP_GEOMETRIA} [Suposición]; el fabricante no la entrega en la biblioteca. Entregar nageswararao.geometrias para reemplazar.")


def geometria_de(Dc_cm, modelo=None, geometrias=None):
    """Geometria de Bond para un diámetro. geometrias: {modelo: {Di_cm, Do_cm, Du_cm, Lc_cm, theta_deg}} (dato del usuario) o proporciones [S]."""
    g = (geometrias or {}).get(modelo)
    if g:
        return Geometria.desde_cm(Dc_cm, g["Di_cm"], g["Do_cm"], g["Du_cm"], g["Lc_cm"], g["theta_deg"]), "dato del usuario"
    p = PROP_GEOMETRIA
    return Geometria.desde_cm(Dc_cm, p["Di"] * Dc_cm, p["Do"] * Dc_cm, p["Du"] * Dc_cm, p["Lc"] * Dc_cm, p["theta_deg"]), "imputada [Suposición]"


def constantes_de(cfg):
    """cfg: {K_D0,K_Q0,K_W0[,K_V1], calibracion{...}} -> Constantes, o None si no hay K."""
    if not cfg or not cfg.get("K"):
        return None
    K = cfg["K"]
    cal = None
    if cfg.get("calibracion"):
        c = dict(cfg["calibracion"])
        c["rango_validez"] = {k: tuple(v) for k, v in c.get("rango_validez", {}).items()}
        cal = Calibracion(**c)
    return Constantes(K["K_D0"], K["K_Q0"], K["K_W0"], K.get("K_V1"), calibracion=cal)


def tendencia_relativa(geo, cv_pct, rho_s, rho_l, dP_kPa):
    """d50c relativo a ±20 % de presión con K=1 (K se cancela en el cociente). NO es un valor absoluto."""
    cv = cu.pct_a_frac(cv_pct)
    rho = densidad_pulpa(cv, rho_s, rho_l)
    k1 = _k_unidad()
    d0 = d50c_um(geo, dP_kPa, rho, cv, k1)
    return {"d50c_rel_a_0.8P": d50c_um(geo, 0.8 * dP_kPa, rho, cv, k1) / d0, "d50c_rel_a_1.2P": d50c_um(geo, 1.2 * dP_kPa, rho, cv, k1) / d0}


def _k_unidad():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return constantes_placeholder()


UMBRAL_DIF_NR_PCT = 20.0  # [S]
N_NR_MAX = 20           # [S] igual que N_ANOMALO de dimensionamiento
RANGO_DC_NR = (0.5, 2.0)  # [S] diámetro de candidatos Nageswararao dentro de 0,5x-2x el del candidato Krebs


def filtrar_candidatos_nr(cands, Dc_krebs_cm):
    """Descarta candidatos absurdos del método alternativo (p. ej. 54 ciclones de 5 cm): n > N_NR_MAX, Dc fuera de 0,5-2x el de Krebs o modelo no
    aplicable. Umbrales [Suposición]. Devuelve (candidatos, descartados) con descartados = {'n_mayor_20': k, 'dc_fuera_de_rango': k, 'no_aplicable': k}."""
    lo, hi = RANGO_DC_NR
    out, desc = [], {"n_mayor_20": 0, "dc_fuera_de_rango": 0, "no_aplicable": 0}
    for c in cands:
        if not c.get("validez_modelo", {}).get("aplicable", True):
            desc["no_aplicable"] += 1
        elif c["n_operando"] > N_NR_MAX:
            desc["n_mayor_20"] += 1
        elif not lo * Dc_krebs_cm <= c["Dc_cm"] <= hi * Dc_krebs_cm:
            desc["dc_fuera_de_rango"] += 1
        else:
            out.append(c)
    return out, desc


def _pos(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0


def validar_cfg_nr(cfg):
    """Valida la configuración nageswararao del usuario sin lanzar. Devuelve lista de errores."""
    if not isinstance(cfg, dict):
        return ["nageswararao debe ser un objeto (dict)"]
    err = []
    if "alfa" in cfg and not (_pos(cfg["alfa"]) and cfg["alfa"] <= ALFA_MAX):
        err.append(f"nageswararao.alfa debe estar en (0, {ALFA_MAX:g}]")
    if "beta" in cfg and not (isinstance(cfg["beta"], (int, float)) and not isinstance(cfg["beta"], bool) and 0 <= cfg["beta"] <= BETA_MAX):
        err.append(f"nageswararao.beta debe estar en [0, {BETA_MAX:g}]")
    K = cfg.get("K")
    if K is not None:
        if not isinstance(K, dict):
            err.append("nageswararao.K debe ser un objeto {K_D0, K_Q0, K_W0[, K_V1]}")
        else:
            for n in ("K_D0", "K_Q0", "K_W0"):
                if n not in K:
                    err.append(f"nageswararao.K incompleta: falta {n}")
                elif not _pos(K[n]):
                    err.append(f"nageswararao.K.{n} debe ser un número > 0 (recibido {K[n]!r})")
            if K.get("K_V1") is not None and not _pos(K["K_V1"]):
                err.append("nageswararao.K.K_V1 debe ser > 0 o ausente")
    elif cfg.get("calibracion"):
        err.append("nageswararao.calibracion sin K: ingrese K junto con la calibración")
    g = cfg.get("geometrias")
    if g is not None:
        if not isinstance(g, dict):
            err.append("nageswararao.geometrias debe ser un objeto {modelo: {...}}")
        else:
            for m, d in g.items():
                falt = [c for c in ("Di_cm", "Do_cm", "Du_cm", "Lc_cm", "theta_deg") if not (isinstance(d, dict) and _pos(d.get(c)))]
                if falt:
                    err.append(f"nageswararao.geometrias[{m!r}] incompleta o inválida: {', '.join(falt)} (números > 0)")
    if not err and K is not None:
        try:
            constantes_de(cfg)
        except Exception as ex:  # noqa: BLE001 - calibración mal formada: se informa como error de entrada
            err.append(f"nageswararao.calibracion mal formada ({type(ex).__name__}): {ex}")
    return err


def comparar_bateria(nombre, prop, d50c_objetivo_um, rho_s, rho_l, cfg=None, biblioteca=None, reserva=0.20, tolerancia=0.15, dP_rango=(40.0, 70.0)):
    """prop: dict de una batería de disenar_circuito (candidatos, alimentacion); d50c_objetivo_um: corte de aplicación buscado. Devuelve dict de comparación."""
    out = {"bateria": nombre, "estado": None, "avisos": [], "nota_geometria": NOTA_GEOMETRIA}
    if not prop["candidatos"]:
        out["estado"] = "sin_candidato_krebs"
        return out
    c0 = prop["candidatos"][0]
    feed = prop["alimentacion"]
    geometrias = (cfg or {}).get("geometrias")
    try:
        geo, orig = geometria_de(c0["Dc_cm"], c0.get("modelo"), geometrias)
    except ErrorEntrada as e:
        out.update(estado="error_geometria", avisos=[str(e)])
        return out
    out["geometria_origen"] = orig
    k = constantes_de(cfg)
    if k is None:
        out["estado"] = "sin_K_calibradas"
        out["avisos"].append("Sin constantes K calibradas con datos de planta: Nageswararao NO entrega valores absolutos. "
                             "Solo tendencia relativa (K se cancela). Para comparar, ingrese nageswararao.K tras una campaña (docs/SOLICITUD_DATOS.md).")
        try:
            out["tendencia"] = tendencia_relativa(geo, feed["cv_pct"], rho_s, rho_l, c0["dP_kPa"])
        except (ErrorEntrada, ResultadoNoFisico, ValueError) as e:
            out["avisos"].append(f"tendencia no calculable: {e}")
        return out
    alfa, beta = cfg.get("alfa", 2.5), cfg.get("beta", 0.0)
    cv = cu.pct_a_frac(feed["cv_pct"])
    q_c = cu.Ls_a_m3s(c0["q_por_ciclon_Ls"])
    try:
        rho = densidad_pulpa(cv, rho_s, rho_l)
        P_nr = presion_kpa(geo, q_c, rho, k)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = evaluar_ciclon(geo, P_nr, cv, rho_s, k, rho_l=rho_l, alfa=alfa, beta=beta)
    except (ErrorEntrada, ResultadoNoFisico, ValueError) as e:
        out.update(estado="no_aplicable", avisos=[f"Nageswararao no aplicable a este punto: {e}"])
        return out
    out.update(estado="comparado", dP_nr_kPa=P_nr, dP_krebs_kPa=c0["dP_kPa"], dif_dP_pct=100.0 * (P_nr - c0["dP_kPa"]) / c0["dP_kPa"],
               d50c_nr_um=r.d50c_um, d50c_krebs_um=c0["d50c_real_um"], dif_d50c_pct=100.0 * (r.d50c_um - c0["d50c_real_um"]) / c0["d50c_real_um"],
               rf_nr=r.Rf, valido_absoluto=r.valido_absoluto, exponentes_en_conflicto=r.exponentes_en_conflicto, motivos=list(r.motivos_no_absoluto),
               banner=banner(r))
    if abs(out["dif_d50c_pct"]) > UMBRAL_DIF_NR_PCT:
        out["avisos"].append(f"Nageswararao y Krebs difieren {out['dif_d50c_pct']:+.0f} % en d50c (> {UMBRAL_DIF_NR_PCT:g} %, umbral [Suposición]): "
                             "las rutas NO concuerdan; sin K calibradas ninguna es confiable")
    if not 40.0 <= P_nr <= 70.0:
        out["avisos"].append(f"ΔP de Nageswararao ({P_nr:.0f} kPa) fuera de 40-70 kPa del rango Krebs: las dos rutas no son comparables en este punto")
    # Nageswararao como método de dimensionamiento (hook calc_fn): una entrada por diámetro de la biblioteca
    dcs = sorted({b["Dc_cm"] for b in (biblioteca or []) if isinstance(b.get("Dc_cm"), (int, float)) and b["Dc_cm"] > 0} | {c0["Dc_cm"]})
    ent = []
    for dc in dcs:
        try:
            g, _ = geometria_de(dc, None, geometrias)
        except ErrorEntrada:
            continue
        ent.append(entrada_biblioteca("NR", f"NR-{dc:g}", g, k, alfa, beta))
    try:
        pr = proponer_bateria(d50c_objetivo_um, feed["q_Ls"], feed["cv_pct"], rho_s, rho_l, ent, reserva, tolerancia, dP_rango=dP_rango)
        bruto = len(pr["candidatos"])
        pr["candidatos"], desc = filtrar_candidatos_nr(pr["candidatos"], c0["Dc_cm"])
        out["descartados_nr"] = desc
        if sum(desc.values()):
            out["avisos"].append(f"Candidatos Nageswararao descartados por plausibilidad [Suposición]: {sum(desc.values())} de {bruto} "
                                 f"(n>{N_NR_MAX}: {desc['n_mayor_20']}; Dc fuera de {RANGO_DC_NR[0]}-{RANGO_DC_NR[1]}x el de Krebs: {desc['dc_fuera_de_rango']}; no aplicable: {desc['no_aplicable']})")
            if not pr["candidatos"]:
                out["avisos"].append("Nageswararao: ningún candidato plausible tras el filtro (no es 'sin datos': todos los candidatos eran absurdos)")
        out["candidatos_nr"] = [{kk: c[kk] for kk in ("modelo", "Dc_cm", "n_operando", "n_total_reserva", "dP_kPa", "d50c_real_um", "validez_modelo") if kk in c}
                                for c in pr["candidatos"][:3]]
    except ErrorDeDiseno as e:
        out["avisos"].append(f"dimensionamiento Nageswararao no disponible: {e}")
    return out
