"""Capa de ENTRADA: convierte unidades de planta -> contrato SI interno de ciclones_nr.

Contrato interno (declarado aquí porque /home/claude/ciclones-krebs/docs/CONTRATO_UNIDADES.md no existía al
escribir esto; si aparece y difiere, ajustar SOLO este módulo):
  longitudes m · presión kPa · caudal volumétrico m³/s · flujo másico kg/s · densidades t/m³ (=kg/L)
  fracciones 0–1 (cv, Rf, Rv, frac. de masa) · tamaños de partícula µm (como el contrato de Alfred) · ángulo grados.
Las constantes K y exponentes del modelo están referidos a la convención de la fuente (cm, l/min, kPa, t/m³, µm);
la conversión ocurre DENTRO de nageswararao.py y está cubierta por tests de dimensionalidad.
"""
import math


def _f(x, nombre):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{nombre}: número finito requerido (recibido {x!r})")
    return float(x)


def cm_a_m(x): return _f(x, "cm") / 100.0
def mm_a_m(x): return _f(x, "mm") / 1000.0
def um_a_m(x): return _f(x, "µm") * 1e-6
def m_a_um(x): return _f(x, "m") * 1e6
def pulg_a_m(x): return _f(x, "pulg") * 0.0254
def psi_a_kpa(x): return _f(x, "psi") * 6.894757293168
def Ls_a_m3s(x): return _f(x, "L/s") / 1000.0
def lmin_a_m3s(x): return _f(x, "l/min") / 60000.0
def m3h_a_m3s(x): return _f(x, "m3/h") / 3600.0
def m3s_a_Ls(x): return _f(x, "m3/s") * 1000.0
def th_a_kgs(x): return _f(x, "t/h") * 1000.0 / 3600.0
def kgs_a_th(x): return _f(x, "kg/s") * 3600.0 / 1000.0


def pct_a_frac(x):
    """% (0–100) -> fracción 0–1."""
    v = _f(x, "%")
    if not 0.0 <= v <= 100.0:
        raise ValueError(f"porcentaje fuera de 0–100: {v}")
    return v / 100.0
