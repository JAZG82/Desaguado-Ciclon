"""Contrato de unidades (ver docs/CONTRATO_UNIDADES.md): conversiones entre la capa de entrada/salida y el SI interno del contrato.
SI interno: longitudes en m (tamaños de partícula en µm), presión en kPa, caudal en m3/s, fracciones 0-1, masa en kg/s o t/h declarada, densidad en t/m3.
Los módulos Krebs (ciclon_krebs, circuito, dimensionamiento) mantienen por ahora cm, L/s, % y t/h INTERNAMENTE (legado); se convierten en el borde con estas funciones."""
import math


def _f(x, nombre):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{nombre}: número finito requerido")
    return float(x)


def cm_a_m(x): return _f(x, "cm") / 100.0
def m_a_cm(x): return _f(x, "m") * 100.0
def mm_a_m(x): return _f(x, "mm") / 1000.0
def in_a_m(x): return _f(x, "in") * 0.0254
def Ls_a_m3s(x): return _f(x, "L/s") / 1000.0
def m3s_a_Ls(x): return _f(x, "m3/s") * 1000.0
def m3h_a_m3s(x): return _f(x, "m3/h") / 3600.0
def m3s_a_m3h(x): return _f(x, "m3/s") * 3600.0
def psi_a_kPa(x): return _f(x, "psi") * 6.894757293168
def kPa_a_psi(x): return _f(x, "kPa") / 6.894757293168


def pct_a_frac(x):
    v = _f(x, "%")
    if not 0.0 <= v <= 100.0:
        raise ValueError("porcentaje fuera de 0-100")
    return v / 100.0


def frac_a_pct(x):
    v = _f(x, "fracción")
    if not 0.0 <= v <= 1.0:
        raise ValueError("fracción fuera de 0-1")
    return v * 100.0
