"""Carga y validación de biblioteca/ (esquema v2, compatible con dimensionamiento.proponer_bateria de Alfred).
Archivos: ciclones.json (solo ciclones con Dc_cm), canisters.json (grupos), referencias.json (gamas y gráficos)."""
import json
import math

from .unidades import Caudal, Longitud, Presion, exigir

ESTADOS = {"V", "P", "S"}


def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0


def validar(doc):
    """Lista de errores (vacía = ok) para ciclones.json v2."""
    err = []
    for c in doc.get("ciclones", []):
        n = f"{c.get('marca')} {c.get('modelo')}"
        if c.get("tipo") != "ciclon":
            err.append(f"{n}: tipo debe ser 'ciclon' (canisters/gráficos van en otros archivos)")
        if not _num(c.get("Dc_cm")):
            err.append(f"{n}: Dc_cm numérico > 0 obligatorio")
        if c.get("estado") not in ESTADOS:
            err.append(f"{n}: estado debe ser 'V'|'P'|'S'")
        if not c.get("fuente"):
            err.append(f"{n}: sin fuente")
        if not _num(c.get("factor_geom", 1.0)):
            err.append(f"{n}: factor_geom debe ser > 0")
        cap = c.get("capacidad")
        if cap is not None:
            if not isinstance(cap, list) or len(cap) < 2:
                err.append(f"{n}: capacidad debe ser null o ≥2 puntos (un punto no es curva)")
            else:
                pts = []
                for p in cap:
                    if not (_num(p.get("dP_kPa")) and _num(p.get("Q_Ls"))):
                        err.append(f"{n}: punto de capacidad inválido")
                    else:
                        pts.append((p["dP_kPa"], p["Q_Ls"]))
                pts.sort()
                if any(b[0] <= a[0] or b[1] <= a[1] for a, b in zip(pts, pts[1:], strict=False)):
                    err.append(f"{n}: capacidad debe ser estrictamente creciente")
        pn = c.get("punto_nominal")
        if pn is not None and not (_num(pn.get("dP_kPa")) and _num(pn.get("Q_Ls")) and pn.get("semantica")):
            err.append(f"{n}: punto_nominal inválido (requiere dP_kPa, Q_Ls y semántica)")
    return err


def diametro(c) -> Longitud:
    return Longitud(c["Dc_cm"], "cm")


def caudal_nominal(c):
    """(Presion, Caudal) del punto nominal [Probable], o None. NO es una curva."""
    pn = c.get("punto_nominal")
    return None if not pn else (Presion(pn["dP_kPa"], "kPa"), Caudal(pn["Q_Ls"], "L/s"))


def caudal_a_presion(c, dP: Presion):
    """Caudal por ciclón a una presión: solo si hay curva (≥2 puntos) y dP cae DENTRO de ella (log-log).
    Sin curva o fuera de rango → None (no se extrapola ni se usa el punto nominal)."""
    exigir(dP, Presion, "dP")
    cap = c.get("capacidad")
    if not cap or len(cap) < 2:
        return None
    pts = sorted((p["dP_kPa"], p["Q_Ls"]) for p in cap)
    x = dP.kPa
    if not pts[0][0] <= x <= pts[-1][0]:
        return None
    for (p0, q0), (p1, q1) in zip(pts, pts[1:], strict=False):
        if p0 <= x <= p1:
            t = (math.log(x) - math.log(p0)) / (math.log(p1) - math.log(p0))
            return Caudal(math.exp(math.log(q0) + t * (math.log(q1) - math.log(q0))), "L/s")
    return None
