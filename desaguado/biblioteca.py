"""Carga de la biblioteca de ciclones (esquema v2 de Robin, JSON editable por el usuario) y de cotizaciones.

Una sola biblioteca: `biblioteca/ciclones.json` (+ entradas extra del usuario + cotizaciones). Las entradas sin curva Q-ΔP NO se usan para
dimensionar: `proponer_bateria` las rechaza con motivo. Ruta de capacidad por COTIZACIÓN: el usuario entrega Q por ciclón a una presión.
"""
from pathlib import Path

from . import contrato_unidades as cu
from .dimensionamiento import ErrorDeDiseno, validar_entrada_biblioteca
from .externos.lynchrao import biblioteca as bib_robin

RAIZ = Path(__file__).resolve().parent.parent
DIR_DEFECTO = RAIZ / "biblioteca"


DC_COT_AVISO_CM = (5.0, 100.0)       # [S] fuera de este rango se avisa «¿mm en vez de cm?»
DP_COT_AVISO_KPA = (20.0, 300.0)     # [S] fuera de este rango se avisa «¿psi en vez de kPa?»


def _cercanos(a, b, tol=0.01):
    return abs(a - b) <= tol * max(abs(a), abs(b))


def _un_valor(c, pares, nombre):
    """pares: [(clave, conversión a unidad interna)]. Si vienen dos formas, deben coincidir (1 %); si no, ERROR (no gana una en silencio)."""
    vals = [(k, f(c[k])) for k, f in pares if c.get(k) is not None]
    if not vals:
        raise ValueError(f"falta {' o '.join(k for k, _ in pares)}")
    for k2, v2 in vals[1:]:
        if not _cercanos(vals[0][1], v2):
            raise ValueError(f"{nombre} dado en dos unidades que NO coinciden ({vals[0][0]}={c[vals[0][0]]} vs {k2}={c[k2]}): deje solo una")
    return vals[0][0], vals[0][1]


def entrada_desde_cotizacion(c):
    """Cotización del usuario -> entrada de biblioteca con UN punto de capacidad. **Q es el caudal POR UN SOLO CICLÓN** (no de la batería).
    Campos: marca, modelo, Dc_cm (o Dc_mm), dP_kPa (o dP_psi) y Q_Ls (o Q_m3h); dar solo una unidad por magnitud. Estado 'P' (dato del usuario
    no verificado por nosotros). La entrada lleva 'avisos' (plausibilidad de unidades) que calcular_desaguado copia al resultado."""
    avisos = []
    try:
        kc, dc = _un_valor(c, [("Dc_cm", float), ("Dc_mm", lambda x: cu.m_a_cm(cu.mm_a_m(x)))], "Dc")
        kp, dp = _un_valor(c, [("dP_kPa", float), ("dP_psi", cu.psi_a_kPa)], "ΔP")
        kq, q = _un_valor(c, [("Q_Ls", float), ("Q_m3h", lambda x: cu.m3s_a_Ls(cu.m3h_a_m3s(x)))], "Q")
        fg = float(c.get("factor_geom", 1.0))
        if not fg > 0:
            raise ValueError(f"factor_geom debe ser > 0 (recibido {fg})")
        if not (dc > 0 and dp > 0 and q > 0):
            raise ValueError("Dc, ΔP y Q deben ser > 0")
    except (ValueError, TypeError) as e:
        raise ErrorDeDiseno(f"cotización inválida ({c.get('marca')} {c.get('modelo')}): {e}") from e
    n = f"{c.get('marca', '?')} {c.get('modelo', '')}".strip()
    if not DC_COT_AVISO_CM[0] <= dc <= DC_COT_AVISO_CM[1]:
        avisos.append(f"Cotización {n}: Dc = {dc:g} cm es inusual (plausible {DC_COT_AVISO_CM[0]:g}-{DC_COT_AVISO_CM[1]:g} cm): ¿puso mm donde va cm, o al revés?")
    if not DP_COT_AVISO_KPA[0] <= dp <= DP_COT_AVISO_KPA[1]:
        avisos.append(f"Cotización {n}: ΔP = {dp:.0f} kPa es inusual (plausible {DP_COT_AVISO_KPA[0]:g}-{DP_COT_AVISO_KPA[1]:g}): ¿psi o bar donde va kPa?")
    return {"marca": c.get("marca", "?"), "modelo": c.get("modelo", f"COT-{dc:g}"), "Dc_cm": dc, "factor_geom": fg,
            "capacidad_puntual": {"dP_kPa": dp, "Q_Ls": q}, "estado": "P",
            "fuente": c.get("fuente") or "Cotización ingresada por el usuario (no verificada por el programa)",
            "fixture": bool(c.get("fixture", False)), "cotizacion": True, "avisos": avisos}


def cargar_biblioteca(ruta=None, extras=None, cotizaciones=None):
    """Devuelve (entradas, info). ruta: carpeta con ciclones.json (defecto: biblioteca/ del repo) o el archivo; None y ruta ausente -> sin base.
    info: {'ruta', 'errores_esquema', 'n_base', 'n_extras', 'n_cotizaciones', 'sin_uso' (entradas que no se pueden usar para dimensionar, con motivos)}."""
    entradas, info = [], {"ruta": None, "errores_esquema": [], "n_base": 0, "n_extras": 0, "n_cotizaciones": 0, "sin_uso": [], "avisos": []}
    p = Path(ruta) if ruta else DIR_DEFECTO
    f = p if p.suffix == ".json" else p / "ciclones.json"
    if f.exists():
        doc = bib_robin.cargar(f)
        info["ruta"] = str(f)
        info["errores_esquema"] = bib_robin.validar(doc)
        entradas.extend(doc.get("ciclones", []))
        info["n_base"] = len(doc.get("ciclones", []))
    elif ruta:
        raise ErrorDeDiseno(f"no existe la biblioteca {f}")
    for e in extras or []:
        entradas.append(e)
        info["n_extras"] += 1
    vistas = {}
    for c in cotizaciones or []:
        e = entrada_desde_cotizacion(c)
        info["avisos"].extend(e["avisos"])
        k_ = (e["marca"], e["modelo"])
        if k_ in vistas and (not _cercanos(vistas[k_]["Dc_cm"], e["Dc_cm"]) or not _cercanos(vistas[k_]["capacidad_puntual"]["Q_Ls"], e["capacidad_puntual"]["Q_Ls"])
                             or not _cercanos(vistas[k_]["capacidad_puntual"]["dP_kPa"], e["capacidad_puntual"]["dP_kPa"])):
            info["avisos"].append(f"Cotización duplicada y en CONFLICTO para {k_[0]} {k_[1]}: se usan ambas filas; revise cuál es la correcta")
        vistas[k_] = e
        entradas.append(e)
        info["n_cotizaciones"] += 1
    for b in entradas:
        if callable(b.get("calc_fn")):
            continue
        mot = validar_entrada_biblioteca(b)
        if mot:
            info["sin_uso"].append((f"{b.get('marca')} {b.get('modelo')}", mot))
    return entradas, info
