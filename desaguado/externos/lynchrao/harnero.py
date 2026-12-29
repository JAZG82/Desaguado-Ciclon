"""Harnero desaguador, CONVENCIÓN ÚNICA (propuesta de Alfred): e_i = e_fino + (e_grueso - e_fino)·y'(d_i/d50; alfa),
con y' = curva de Lynch (particion_reducida), d50 = abertura (imputada, [Suposición]) salvo que se entregue d50_um.
e_i = fracción de los sólidos de la clase i que va al OVER (relave). Sin agua de lavado.
cw_over (entrada, defecto 65 %; sensibilidad 70 %) fija el agua que sale con el over. Agua infactible ⇒ ValueError."""
import numpy as np

from .lynch_rao import particion_reducida
from .unidades import Fraccion, exigir

DEFECTOS = {"e_fino": 0.05, "e_grueso": 0.95, "alfa": 4.0, "abertura_mm": 0.5, "cw_over_pct": 65.0, "cw_over_sensibilidad_pct": 70.0}


def d50_um(abertura_mm=None, d50_directo_um=None):
    """d50 del harnero: el directo si se imputa; si no, la abertura (mm→µm). Sin ninguno: error."""
    if d50_directo_um is not None:
        if d50_directo_um <= 0:
            raise ValueError("d50 debe ser > 0")
        return float(d50_directo_um)
    if abertura_mm is None or abertura_mm <= 0:
        raise ValueError("falta abertura_mm (>0) o d50_um")
    return float(abertura_mm) * 1000.0


def eficiencia_over(d_um, d50, alfa=DEFECTOS["alfa"], e_fino=DEFECTOS["e_fino"], e_grueso=DEFECTOS["e_grueso"]):
    """e_i por clase (fracción al over)."""
    if not 0.0 <= e_fino <= e_grueso <= 1.0:
        raise ValueError("se exige 0 <= e_fino <= e_grueso <= 1")
    return e_fino + (e_grueso - e_fino) * particion_reducida(d_um, d50, alfa)


def partir_harnero(solidos_th_por_clase, d_um, agua_alim_th, cw_over: Fraccion, abertura_mm=None, d50_directo_um=None,
                   alfa=DEFECTOS["alfa"], e_fino=DEFECTOS["e_fino"], e_grueso=DEFECTOS["e_grueso"]):
    """Devuelve sólidos y agua (t/h) en over y under. Lanza ValueError si el agua que exige cw_over supera el agua alimentada."""
    exigir(cw_over, Fraccion, "cw_over")
    s = np.asarray(solidos_th_por_clase, float)
    d = np.asarray(d_um, float)
    if s.shape != d.shape or (s < 0).any() or agua_alim_th < 0:
        raise ValueError("clases inconsistentes o negativas")
    if not 0.0 < cw_over.frac < 1.0:
        raise ValueError("cw_over debe estar en (0,1)")
    d50 = d50_um(abertura_mm, d50_directo_um)
    e = eficiencia_over(d, d50, alfa, e_fino, e_grueso)
    s_over = float((s * e).sum())
    s_under = float(s.sum()) - s_over
    agua_over = s_over * (1.0 - cw_over.frac) / cw_over.frac
    if agua_over > agua_alim_th + 1e-9:
        raise ValueError(f"agua infactible: cw_over={cw_over.pct:g} % exige {agua_over:.3f} t/h de agua en el over y solo se alimentan "
                         f"{agua_alim_th:.3f} t/h (cambie cw_over, la abertura o la alimentación)")
    agua_under = agua_alim_th - agua_over
    tot_u = s_under + agua_under
    return {"solidos_over_th": s_over, "solidos_under_th": s_under, "agua_over_th": agua_over, "agua_under_th": agua_under,
            "cw_over_pct": cw_over.pct, "cw_under_pct": 100.0 * s_under / tot_u if tot_u > 0 else float("nan"),
            "e_i": e.tolist(), "d50_um": d50, "imputado": True}
