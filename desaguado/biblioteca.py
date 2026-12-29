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


def entrada_desde_cotizacion(c):
    """Cotización del usuario -> entrada de biblioteca con UN punto de capacidad.
    Campos: marca, modelo, Dc_cm (o Dc_mm), dP_kPa (o dP_psi) y Q_Ls (o Q_m3h). Estado 'P' (dato del usuario no verificado por nosotros)."""
    try:
        if c.get("Dc_cm") is not None:
            dc = float(c["Dc_cm"])
        elif c.get("Dc_mm") is not None:
            dc = cu.m_a_cm(cu.mm_a_m(c["Dc_mm"]))
        else:
            raise ValueError("falta Dc_cm o Dc_mm")
        if c.get("dP_kPa") is not None:
            dp = float(c["dP_kPa"])
        elif c.get("dP_psi") is not None:
            dp = cu.psi_a_kPa(c["dP_psi"])
        else:
            raise ValueError("falta dP_kPa o dP_psi")
        if c.get("Q_Ls") is not None:
            q = float(c["Q_Ls"])
        elif c.get("Q_m3h") is not None:
            q = cu.m3s_a_Ls(cu.m3h_a_m3s(c["Q_m3h"]))
        else:
            raise ValueError("falta Q_Ls o Q_m3h")
    except (ValueError, TypeError) as e:
        raise ErrorDeDiseno(f"cotización inválida ({c.get('marca')} {c.get('modelo')}): {e}") from e
    return {"marca": c.get("marca", "?"), "modelo": c.get("modelo", f"COT-{dc:g}"), "Dc_cm": dc, "factor_geom": float(c.get("factor_geom", 1.0)),
            "capacidad_puntual": {"dP_kPa": dp, "Q_Ls": q}, "estado": "P",
            "fuente": c.get("fuente") or "Cotización ingresada por el usuario (no verificada por el programa)",
            "fixture": bool(c.get("fixture", False)), "cotizacion": True}


def cargar_biblioteca(ruta=None, extras=None, cotizaciones=None):
    """Devuelve (entradas, info). ruta: carpeta con ciclones.json (defecto: biblioteca/ del repo) o el archivo; None y ruta ausente -> sin base.
    info: {'ruta', 'errores_esquema', 'n_base', 'n_extras', 'n_cotizaciones', 'sin_uso' (entradas que no se pueden usar para dimensionar, con motivos)}."""
    entradas, info = [], {"ruta": None, "errores_esquema": [], "n_base": 0, "n_extras": 0, "n_cotizaciones": 0, "sin_uso": []}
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
    for c in cotizaciones or []:
        entradas.append(entrada_desde_cotizacion(c))
        info["n_cotizaciones"] += 1
    for b in entradas:
        if callable(b.get("calc_fn")):
            continue
        mot = validar_entrada_biblioteca(b)
        if mot:
            info["sin_uso"].append((f"{b.get('marca')} {b.get('modelo')}", mot))
    return entradas, info
