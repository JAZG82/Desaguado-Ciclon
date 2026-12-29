"""Balance global de sólidos y agua del circuito de desaguado (cajón→harnero→ciclones 1 y 2).
Todo el circuito se cierra por fuera: entra la alimentación; sale el OVER del harnero (relave) y el OVERFLOW de la
batería 2 (retorna a planta). Los underflow y el under del harnero son internos."""
import math

from .unidades import Fraccion, exigir


def agua(solidos_th, cw: Fraccion):
    exigir(cw, Fraccion, 'cw')
    return solidos_th * (1.0 - cw.frac) / cw.frac


def balance_global(sol_alim, cw_alim: Fraccion, sol_over, cw_over: Fraccion, sol_of2, cw_of2: Fraccion, tol=1e-6):
    """Devuelve cierre de sólidos y agua (t/h). Deficit>0 significa que sale menos de lo que entra."""
    for c in (cw_alim, cw_over, cw_of2):
        exigir(c, Fraccion, "cw")
        if not 0 < c.frac < 1:
            raise ValueError("fracción de sólidos fuera de (0,1)")
    for x in (sol_alim, sol_over, sol_of2):
        if not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0:
            raise ValueError("flujos de sólidos (t/h) deben ser números finitos >= 0")
    ds = sol_alim - sol_over - sol_of2
    dw = agua(sol_alim, cw_alim) - agua(sol_over, cw_over) - agua(sol_of2, cw_of2)
    return {"deficit_solidos_th": ds, "deficit_agua_th": dw, "cierra": abs(ds) <= tol and abs(dw) <= tol,
            "agua_alim": agua(sol_alim, cw_alim), "agua_over": agua(sol_over, cw_over), "agua_of2": agua(sol_of2, cw_of2)}


def agua_para_cw_of2_minimo(sol_alim, cw_alim: Fraccion, sol_over, cw_over: Fraccion):
    """Dado cw_over (meta ≥65 %) el agua que sale con el over queda fijada; el resto del agua debe salir en OF2.
    Devuelve el agua (t/h) que obligatoriamente sale por OF2 (balance de agua). Con los sólidos de OF2 se obtiene su % sólidos."""
    w = agua(sol_alim, cw_alim) - agua(sol_over, cw_over)
    if w < 0:
        raise ValueError("el over retiene más agua que la alimentada")
    return w
