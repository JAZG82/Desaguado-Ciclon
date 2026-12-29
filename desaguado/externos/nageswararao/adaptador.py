"""Adaptador para integrar el método Nageswararao como método ALTERNATIVO en dimensionamiento.proponer_bateria (Alfred).

Hook esperado en `proponer_bateria` (ver proto/hook_calc_fn.patch): clave opcional en la entrada de biblioteca
  calc_fn(q_por_ciclon_Ls, cv_pct, rho_s, rho_l) -> (dP_kPa, d50c_um, rf) | None   # None = no aplicable (se omite)
  validez_fn(q_por_ciclon_Ls, cv_pct, rho_s, rho_l) -> dict con banderas (valido_absoluto, exponentes_en_conflicto, motivos…)
El hook habla las unidades del código de Alfred (L/s, %, µm); la conversión al contrato SI ocurre aquí, en la capa de entrada.
La entrada nunca se declara 'V': estado "S" (sin calibrar) o "P" (calibración completa); nunca verificado contra el paper.
"""
import warnings

from . import entrada as ent
from .nageswararao import (Constantes, ErrorEntrada, Geometria, ResultadoNoFisico, banner, evaluar_ciclon,
                           presion_kpa, densidad_pulpa)


def _evaluar(geo, k, alfa, beta, q_Ls, cv_pct, rho_s, rho_l):
    cv = ent.pct_a_frac(cv_pct)
    rho = densidad_pulpa(cv, rho_s, rho_l)
    P = presion_kpa(geo, ent.Ls_a_m3s(q_Ls), rho, k)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # las banderas viajan en validez_fn; no se depende de warnings
        return P, evaluar_ciclon(geo, P, cv, rho_s, k, rho_l=rho_l, alfa=alfa, beta=beta)


def entrada_biblioteca(marca: str, modelo: str, geo: Geometria, k: Constantes, alfa: float = 2.5, beta: float = 0.0) -> dict:
    def calc_fn(q_Ls, cv_pct, rho_s, rho_l):
        try:
            P, r = _evaluar(geo, k, alfa, beta, q_Ls, cv_pct, rho_s, rho_l)
        except (ErrorEntrada, ResultadoNoFisico, ValueError):
            return None
        return P, r.d50c_um, r.Rf

    def validez_fn(q_Ls, cv_pct, rho_s, rho_l):
        try:
            P, r = _evaluar(geo, k, alfa, beta, q_Ls, cv_pct, rho_s, rho_l)
        except (ErrorEntrada, ResultadoNoFisico, ValueError) as e:
            return {"aplicable": False, "motivo": str(e), "valido_absoluto": False}
        return {"aplicable": True, "valido_absoluto": r.valido_absoluto, "exponentes_en_conflicto": r.exponentes_en_conflicto,
                "beta_no_verificado": r.beta_no_verificado, "motivos": list(r.motivos_no_absoluto), "banner": banner(r)}

    return {"marca": marca, "modelo": modelo, "Dc_cm": geo.Dc_cm, "calc_fn": calc_fn, "validez_fn": validez_fn,
            "estado": "P" if k.calibracion is not None and not k.calibracion.problemas() else "S",
            "fuente": "Nageswararao (fuente secundaria SysCAD); " + ("calibración registrada" if k.calibracion else "K SIN CALIBRAR")}
