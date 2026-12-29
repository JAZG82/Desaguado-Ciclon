"""Implementación mínima Lynch-Rao (FASE 1). Sin GUI. Formas de capacidad/split/d50c
son [PROBABLE] (docs/ESPECIFICACION_LYNCH_RAO.md); constantes siempre explícitas.
Solo la curva de partición reducida está verificada (fuente secundaria)."""
import numpy as np


def particion_reducida(d, d50c, alfa):
    """y'(d) = (exp(a d/d50c) - 1) / (exp(a d/d50c) + exp(a) - 2)."""
    d = np.asarray(d, dtype=float)
    if d50c <= 0 or alfa <= 0:
        raise ValueError("d50c y alfa deben ser > 0")
    t = alfa * np.asarray(d, dtype=float) / d50c
    t = np.minimum(t, 700.0)  # evita overflow; y' -> 1 para t grande
    x = np.exp(t)
    return (x - 1.0) / (x + np.exp(alfa) - 2.0)


def particion_real(d, d50c, alfa, rf):
    """y = y' + Rf (1 - y'); Rf = fracción de agua al underflow."""
    if not 0.0 <= rf < 1.0:
        raise ValueError("Rf debe estar en [0, 1)")
    yp = particion_reducida(d, d50c, alfa)
    return yp + rf * (1.0 - yp)


def d50c_desde_curva(d, y_red):
    """Tamaño con y'=0.5, interpolación log-lineal de una curva reducida creciente."""
    return float(np.exp(np.interp(0.5, np.asarray(y_red, float), np.log(np.asarray(d, float)))))


def balance_tamano(masa_alim, y_real):
    """(underflow, overflow) por clase."""
    m = np.asarray(masa_alim, float)
    u = m * np.asarray(y_real, float)
    return u, m - u


# --- FORMAS NO VERIFICADAS: NO USAR (reclasificadas 29-12-26) ---
# Las fuentes secundarias discrepan entre sí (ver ESPECIFICACION §2). Exigen permitir_no_verificado=True
# y magnitudes con unidad explícita (Presion, Longitud, Fraccion): no hay conversión implícita.
from .unidades import Fraccion, Longitud, Presion, exigir


def _puerta(permitir):
    if not permitir:
        raise RuntimeError("Formulación Lynch-Rao NO VERIFICADA: no usar para diseño. "
                           "Pasar permitir_no_verificado=True solo para pruebas de comparación.")


def capacidad(P: Presion, VF: Longitud, PSF: Fraccion, A0, A1, A2, A3, permitir_no_verificado=False):
    """[NO VERIFICADA] Q = A0 P^A1 VF^A2 (100-PSF)^A3, evaluada con P en psi, VF en pulgadas, PSF en % (forma de la fuente)."""
    _puerta(permitir_no_verificado)
    exigir(P, Presion, "P"); exigir(VF, Longitud, "VF"); exigir(PSF, Fraccion, "PSF")
    return A0 * P.psi**A1 * VF.inch**A2 * (100.0 - PSF.pct) ** A3


def agua_rebose(WF_th, SPIG: Longitud, B0, B1, B2, permitir_no_verificado=False):
    """[NO VERIFICADA] WOF = B0 + B1 WF + B2 SPIG (SPIG en pulgadas)."""
    _puerta(permitir_no_verificado)
    exigir(SPIG, Longitud, "SPIG")
    return B0 + B1 * WF_th + B2 * SPIG.inch


def d50c_forma(VF: Longitud, SPIG: Longitud, P: Presion, WOF_th, C0, C1, C2, C3, C4, permitir_no_verificado=False):
    """[NO VERIFICADA] ln d50c = C0 + C1 VF + C2 SPIG + C3 P + C4 WOF (VF, SPIG en pulgadas; P en psi)."""
    _puerta(permitir_no_verificado)
    exigir(VF, Longitud, "VF"); exigir(SPIG, Longitud, "SPIG"); exigir(P, Presion, "P")
    return float(np.exp(C0 + C1 * VF.inch + C2 * SPIG.inch + C3 * P.psi + C4 * WOF_th))
