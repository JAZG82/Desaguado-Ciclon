"""Modelo empírico de hidrociclón tipo Nageswararao (JKMRC) — Ronda 3 (SI, validado, con registro de calibración).

ESTADO DE VERIFICACIÓN (docs/ESPECIFICACION_NAGESWARARAO.md): ecuaciones y exponentes TRANSCRITOS de fuente SECUNDARIA
(SysCAD, citando a Nageswararao, Wiseman & Napier-Munn 2004). El paper original NO fue leído por nadie del equipo.
=> Ningún resultado es "absoluto" salvo que exista un registro de calibración COMPLETO y las condiciones se cumplan;
   `valido_absoluto` se DERIVA (no se declara).

Contrato interno: SI (ver entrada.py y contrato de Alfred): m, kPa, m³/s, fracciones 0–1, kg/s; tamaños de partícula en µm. Las K y exponentes están en la convención de la fuente (cm, l/min, kPa, t/m³, µm).
"""
from __future__ import annotations

import datetime
import math
import warnings
from dataclasses import dataclass, field, fields, replace

G = 9.81  # m/s2


class ErrorEntrada(ValueError):
    """Entrada inválida o fuera de rango físico."""


class ResultadoNoFisico(ValueError):
    """El modelo con estas entradas produce un resultado físicamente imposible o absurdo."""


def _fin(x, nombre, positivo=True):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ErrorEntrada(f"{nombre}: número finito requerido (recibido {x!r})")
    if positivo and x <= 0:
        raise ErrorEntrada(f"{nombre}: debe ser > 0 (recibido {x})")
    return float(x)


# ----------------------------------------------------------------------------- geometría (SI: metros)
DC_RANGO_M = (0.02, 1.5)      # [Suposición] plausibilidad de un hidrociclón industrial/laboratorio; detecta mm↔cm↔m
THETA_RANGO = (3.0, 45.0)     # [Suposición] plausibilidad del ángulo total del cono (grados)


@dataclass(frozen=True)
class Geometria:
    Dc: float      # m
    Di: float      # m, diámetro equivalente de alimentación
    Do: float      # m, vortex finder
    Du: float      # m, ápex
    Lc: float      # m, largo cilindro
    theta: float   # grados, ángulo total del cono

    def __post_init__(self):
        for n in ("Dc", "Di", "Do", "Du", "Lc", "theta"):
            _fin(getattr(self, n), n)
        if not DC_RANGO_M[0] <= self.Dc <= DC_RANGO_M[1]:
            raise ErrorEntrada(f"Dc={self.Dc} m fuera de {DC_RANGO_M}: ¿mm o cm en vez de m? (usar Geometria.desde_mm/desde_cm)")
        if not self.Du < self.Do < self.Dc:
            raise ErrorEntrada(f"Se exige Du < Do < Dc (Du={self.Du}, Do={self.Do}, Dc={self.Dc})")
        if not self.Di < self.Dc:
            raise ErrorEntrada("Se exige Di < Dc")
        if self.Lc > 10 * self.Dc:
            raise ErrorEntrada("Lc > 10·Dc: ¿unidades mezcladas?")
        if not THETA_RANGO[0] <= self.theta <= THETA_RANGO[1]:
            raise ErrorEntrada(f"theta={self.theta}° fuera de {THETA_RANGO}")

    @classmethod
    def desde_cm(cls, Dc, Di, Do, Du, Lc, theta):
        return cls(Dc / 100.0, Di / 100.0, Do / 100.0, Du / 100.0, Lc / 100.0, theta)

    @classmethod
    def desde_mm(cls, Dc, Di, Do, Du, Lc, theta):
        return cls(Dc / 1000.0, Di / 1000.0, Do / 1000.0, Du / 1000.0, Lc / 1000.0, theta)

    @property
    def Dc_cm(self): return self.Dc * 100.0


# ----------------------------------------------------------------------------- exponentes + registro
@dataclass(frozen=True)
class Exponentes:
    """Defaults: SysCAD (secundaria), salvo d_Du=-0,47 (El Pilón). NINGUNO verificado contra el paper de 2004."""
    d_Dc: float = -0.65
    d_Do: float = 0.52
    d_Du: float = -0.47
    d_Di: float = 0.20
    d_Lc: float = 0.20
    d_th: float = 0.15
    d_H: float = -0.22
    d_lam: float = 0.93
    q_Dc: float = -0.10
    q_Do: float = 0.68
    q_Di: float = 0.45
    q_Lc: float = 0.20
    q_th: float = -0.10
    w_Dc: float = 0.00
    w_Do: float = -1.19
    w_Du: float = 2.40
    w_Di: float = -0.50
    w_Lc: float = 0.22
    w_th: float = -0.24
    w_H: float = -0.53
    w_lam: float = 0.27
    v_Do: float = -0.94
    v_Du: float = 1.83
    v_Di: float = -0.25
    v_Lc: float = 0.22
    v_th: float = -0.24
    v_H: float = -0.31

    def __post_init__(self):
        for f in fields(self):
            _fin(getattr(self, f.name), f.name, positivo=False)


ESTADO_EXPONENTES: dict[str, dict] = {
    "d_Du": {"estado": "conflicto", "alternativas": [-0.50], "fuentes": "El Pilón -0.47 / SysCAD -0.50"},
    "d_Di": {"estado": "conflicto", "alternativas": [-0.50], "fuentes": "SysCAD +0.20 / El Pilón -0.50"},
    "d_H": {"estado": "conflicto", "alternativas": [-0.53], "fuentes": "SysCAD -0.22 / Ghadirian -0.53 (¿error de extracción?)"},
    "d_lam": {"estado": "conflicto", "alternativas": [0.27], "fuentes": "SysCAD 0.93 / Ghadirian 0.27 (¿error de extracción?)"},
    "w_Di": {"estado": "conflicto", "alternativas": [0.50], "fuentes": "SysCAD -0.50 / Ghadirian +0.50"},
    "q_th": {"estado": "conflicto", "alternativas": [0.20], "fuentes": "SysCAD -0.10 / El Pilón ambiguo (-0.10 o 0.20)"},
    "v_Do": {"estado": "debil", "alternativas": [], "fuentes": "solo El Pilón"},
    "v_Du": {"estado": "debil", "alternativas": [], "fuentes": "solo El Pilón"},
    "v_Di": {"estado": "debil", "alternativas": [], "fuentes": "solo El Pilón"},
    "v_H": {"estado": "debil", "alternativas": [], "fuentes": "solo El Pilón"},
}
PRESET_DEFECTO = Exponentes()
PRESET_SYSCAD = replace(PRESET_DEFECTO, d_Du=-0.50)
PRESET_ELPILON = replace(PRESET_DEFECTO, d_Du=-0.47, d_Di=-0.50)
_TOL = 1e-12


@dataclass(frozen=True)
class AnalisisExponentes:
    en_conflicto: bool                 # True si algún exponente conflictivo/débil está SIN resolver por calibración
    detalle: tuple[str, ...]
    fuera_de_fuentes: tuple[str, ...]  # exponentes con valor que no aparece en NINGUNA fuente


def analizar_exponentes(e: Exponentes, calibrados: Exponentes | None = None) -> AnalisisExponentes:
    """Mira el VALOR REAL usado (no una etiqueta). Si `calibrados` coincide con `e`, los conflictos se consideran resueltos
    POR CALIBRACIÓN (no por verificación de la fuente)."""
    det, fuera, hay = [], [], False
    base = Exponentes()
    for f in fields(e):
        v = getattr(e, f.name)
        info = ESTADO_EXPONENTES.get(f.name)
        resuelto = calibrados is not None and abs(getattr(calibrados, f.name) - v) < _TOL
        if info is None:
            if abs(v - getattr(base, f.name)) > _TOL and not resuelto:
                fuera.append(f"{f.name}={v}: modificado respecto de la transcripción (sin fuente)")
            continue
        conocidos = [getattr(base, f.name)] + list(info["alternativas"])
        if not any(abs(v - c) < _TOL for c in conocidos):
            if not resuelto:
                fuera.append(f"{f.name}={v}: NO aparece en ninguna fuente (conocidos: {conocidos})")
                hay = True
            continue
        if resuelto:
            det.append(f"{f.name}={v}: conflicto resuelto por calibración con datos de planta")
        else:
            hay = True
            tipo = "valor por defecto" if abs(v - getattr(base, f.name)) < _TOL else "alternativa documentada"
            det.append(f"{f.name}={v} [{info['estado']}] {tipo}; {info['fuentes']}")
    return AnalisisExponentes(hay or bool(fuera), tuple(det), tuple(fuera))


# ----------------------------------------------------------------------------- registro de calibración
@dataclass(frozen=True)
class Calibracion:
    """Registro de calibración con datos de planta. Sin esto, ningún resultado puede ser 'absoluto'."""
    fuente: str                       # p. ej. "campaña de muestreo PSD, batería 1"
    fecha: str                        # dd-mm-yy
    datos_planta: str                 # descripción/identificador de los datos usados
    n_ensayos: int
    rango_validez: dict               # {"Dc_m": (lo,hi), "P_kpa": (lo,hi), "cv": (lo,hi)}
    error_rel: float | None = None    # error relativo del ajuste (informativo)
    alfa_calibrado: float | None = None
    beta_calibrado: float | None = None
    exponentes_calibrados: Exponentes | None = None

    def problemas(self) -> list[str]:
        p = []
        if not isinstance(self.fuente, str) or not self.fuente.strip():
            p.append("calibración sin fuente")
        if not isinstance(self.datos_planta, str) or not self.datos_planta.strip():
            p.append("calibración sin descripción de datos de planta")
        try:
            datetime.datetime.strptime(self.fecha, "%d-%m-%y")
        except (ValueError, TypeError):
            p.append("fecha de calibración inválida (dd-mm-yy)")
        if not isinstance(self.n_ensayos, int) or isinstance(self.n_ensayos, bool) or self.n_ensayos < 3:
            p.append("n_ensayos < 3 (mínimo de la campaña de calibración)")
        for clave in ("Dc_m", "P_kpa", "cv"):
            r = self.rango_validez.get(clave) if isinstance(self.rango_validez, dict) else None
            if (not isinstance(r, (tuple, list)) or len(r) != 2 or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in r)
                    or not r[0] < r[1]):
                p.append(f"rango de validez '{clave}' ausente o inválido")
        if self.alfa_calibrado is None:
            p.append("alfa no calibrado")
        if self.beta_calibrado is None:
            p.append("beta no calibrado")
        return p


@dataclass(frozen=True)
class Constantes:
    K_D0: float
    K_Q0: float
    K_W0: float
    K_V1: float | None = None
    exp: Exponentes = field(default_factory=Exponentes)
    lam_variante: str = "nageswararao"
    calibracion: Calibracion | None = None

    def __post_init__(self):
        for n in ("K_D0", "K_Q0", "K_W0"):
            _fin(getattr(self, n), n)
        if self.K_V1 is not None:
            _fin(self.K_V1, "K_V1")
        if self.lam_variante not in ("nageswararao", "richardson_zaki"):
            raise ErrorEntrada("lam_variante desconocida")

    @property
    def es_placeholder(self) -> bool:
        ks = [self.K_D0, self.K_Q0, self.K_W0] + ([self.K_V1] if self.K_V1 is not None else [])
        return any(k == 1.0 for k in ks)


def constantes_placeholder(K_V1=None) -> Constantes:
    """K=1 SUPUESTO: sólo tendencias relativas; JAMÁS resultados absolutos (valido_absoluto siempre False)."""
    warnings.warn("Constantes K=1 SUPUESTAS (sin calibrar): sólo tendencias relativas.", UserWarning, stacklevel=2)
    return Constantes(1.0, 1.0, 1.0, K_V1)


def motivos_no_absoluto(geo: Geometria, P_kpa: float, cv: float, k: Constantes, alfa: float, beta: float,
                        beta_flag: bool = False) -> list[str]:
    """Lista de motivos por los que el resultado NO es válido como valor absoluto. Lista vacía ⇒ valido_absoluto."""
    m: list[str] = []
    c = k.calibracion
    if c is None:
        m.append("sin registro de calibración con datos de planta (ecuaciones de fuente secundaria; paper de 2004 no verificado)")
    else:
        m.extend(c.problemas())
        r = c.rango_validez if isinstance(c.rango_validez, dict) else {}
        for clave, val in (("Dc_m", geo.Dc), ("P_kpa", P_kpa), ("cv", cv)):
            rr = r.get(clave)
            if isinstance(rr, (tuple, list)) and len(rr) == 2 and not rr[0] <= val <= rr[1]:
                m.append(f"{clave}={val:.4g} fuera del rango de validez de la calibración {tuple(rr)}")
        if c.alfa_calibrado is not None and abs(c.alfa_calibrado - alfa) > 1e-9:
            m.append("alfa usado distinto del calibrado")
        if c.beta_calibrado is not None and abs(c.beta_calibrado - beta) > 1e-9:
            m.append("beta usado distinto del calibrado")
    if k.es_placeholder:
        m.append("K igual a 1,0 exacto (placeholder): resultado sólo relativo")
    an = analizar_exponentes(k.exp, c.exponentes_calibrados if c else None)
    if an.en_conflicto:
        m.append("exponentes en conflicto sin resolver por calibración")
    if beta_flag or beta > 0:
        m.append("beta>0 habilitado sin verificar (¿fish-hook?)")
    return m


# ----------------------------------------------------------------------------- ecuaciones
def hindered_settling(cv: float, variante: str = "nageswararao") -> float:
    """λ(Cv); cv fracción 0–1 estrictamente < 1."""
    if isinstance(cv, bool) or not isinstance(cv, (int, float)) or not (0 <= cv < 1):
        raise ErrorEntrada("cv debe estar en [0,1)")
    if variante == "nageswararao":
        return 10 ** (1.82 * cv) / (8.05 * (1 - cv) ** 2)
    if variante == "richardson_zaki":
        return (1 - cv) ** 2.39
    raise ErrorEntrada(variante)


def _H(P_kpa: float, rho_p: float, Dc_m: float) -> float:
    """P/(ρ g Dc): altura de pulpa [m] / Dc [m] (adimensional) [Suposición de unidades de la fuente]."""
    return (P_kpa / (rho_p * G)) / Dc_m


def _validar_op(P_kpa, rho_p, cv):
    _fin(P_kpa, "P_kpa")
    _fin(rho_p, "rho_p")
    hindered_settling(cv)


def densidad_pulpa(cv: float, rho_s: float, rho_l: float, rho_p: float | None = None, tol: float = 0.01) -> float:
    cv = float(cv)
    _fin(rho_s, "rho_s")
    _fin(rho_l, "rho_l")
    hindered_settling(cv)
    if rho_s <= rho_l:
        raise ErrorEntrada("rho_s debe ser > rho_l")
    calc = cv * rho_s + (1 - cv) * rho_l
    if rho_p is not None:
        _fin(rho_p, "rho_p")
        if abs(rho_p - calc) > tol * calc:
            raise ErrorEntrada(f"rho_p={rho_p} inconsistente con cv/rho_s/rho_l (esperado {calc:.4f} t/m3)")
    return calc


def d50c_um(geo: Geometria, P_kpa: float, rho_p: float, cv: float, k: Constantes) -> float:
    _validar_op(P_kpa, rho_p, cv)
    e = k.exp
    Dc = geo.Dc_cm
    lam = hindered_settling(cv, k.lam_variante)
    r = k.K_D0 * Dc ** e.d_Dc
    r *= (geo.Do / geo.Dc) ** e.d_Do * (geo.Du / geo.Dc) ** e.d_Du * (geo.Di / geo.Dc) ** e.d_Di
    r *= (geo.Lc / geo.Dc) ** e.d_Lc * geo.theta ** e.d_th * _H(P_kpa, rho_p, geo.Dc) ** e.d_H * lam ** e.d_lam
    return r * Dc


def d50c_m(geo, P_kpa, rho_p, cv, k) -> float:
    return d50c_um(geo, P_kpa, rho_p, cv, k) * 1e-6


def _grupo_q(geo: Geometria, k: Constantes) -> float:
    e = k.exp
    return (k.K_Q0 * geo.Dc_cm ** e.q_Dc * (geo.Do / geo.Dc) ** e.q_Do * (geo.Di / geo.Dc) ** e.q_Di
            * (geo.Lc / geo.Dc) ** e.q_Lc * geo.theta ** e.q_th)


def caudal_m3s(geo: Geometria, P_kpa: float, rho_p: float, k: Constantes) -> float:
    """Caudal de pulpa por ciclón [m³/s]. (Fuente: l/min con Dc en cm; convertido aquí.)"""
    _fin(P_kpa, "P_kpa")
    _fin(rho_p, "rho_p")
    q_lmin = geo.Dc_cm ** 2 * math.sqrt(P_kpa / rho_p) * _grupo_q(geo, k)
    return q_lmin / 60000.0


def presion_kpa(geo: Geometria, Q_m3s: float, rho_p: float, k: Constantes) -> float:
    _fin(Q_m3s, "Q_m3s")
    _fin(rho_p, "rho_p")
    g = geo.Dc_cm ** 2 * _grupo_q(geo, k)
    if g <= 0 or not math.isfinite(g):
        raise ErrorEntrada("grupo de capacidad no positivo/finito")
    return rho_p * (Q_m3s * 60000.0 / g) ** 2


def recuperacion_agua(geo: Geometria, P_kpa: float, rho_p: float, cv: float, k: Constantes) -> float:
    """Rf sin limitar (puede salir >1 con K absurdas: quien llama decide; balance/evaluar lo tratan como NO FÍSICO)."""
    _validar_op(P_kpa, rho_p, cv)
    e = k.exp
    lam = hindered_settling(cv, k.lam_variante)
    return (k.K_W0 * geo.Dc_cm ** e.w_Dc * (geo.Do / geo.Dc) ** e.w_Do * (geo.Du / geo.Dc) ** e.w_Du
            * (geo.Di / geo.Dc) ** e.w_Di * (geo.Lc / geo.Dc) ** e.w_Lc * geo.theta ** e.w_th
            * _H(P_kpa, rho_p, geo.Dc) ** e.w_H * lam ** e.w_lam)


def recuperacion_pulpa(geo: Geometria, P_kpa: float, rho_p: float, k: Constantes) -> float:
    """Rv: SÓLO diagnóstico (no reparte sólidos)."""
    if k.K_V1 is None:
        raise ErrorEntrada("K_V1 no definido")
    _fin(P_kpa, "P_kpa")
    _fin(rho_p, "rho_p")
    e = k.exp
    return (k.K_V1 * (geo.Do / geo.Dc) ** e.v_Do * (geo.Du / geo.Dc) ** e.v_Du
            * (geo.Di / geo.Dc) ** e.v_Di * (geo.Lc / geo.Dc) ** e.v_Lc * geo.theta ** e.v_th
            * _H(P_kpa, rho_p, geo.Dc) ** e.v_H)


# ----------------------------------------------------------------------------- curva de partición (Rf se aplica UNA vez)
ALFA_MAX = 700.0
BETA_MAX = 10.0


def _A(x: float, alfa: float, beta: float, bstar: float) -> float:
    """Fracción (de lo que pasa al overflow, sin bypass): A(x) = (e^α−1)/(e^{αβ*x}+e^α−2) · (1+ββ*x)."""
    if not 0 < alfa <= ALFA_MAX:
        raise ErrorEntrada(f"alfa debe estar en (0, {ALFA_MAX}]")
    a = math.exp(alfa)
    z = alfa * bstar * x
    if z > ALFA_MAX:
        return 0.0
    return (a - 1.0) / (math.exp(z) + a - 2.0) * (1.0 + beta * bstar * x)


def beta_estrella(alfa: float, beta: float) -> float:
    """β* tal que y'(1)=0,5 [Suposición: definición inferida]. β=0 → 1."""
    if not 0 <= beta <= BETA_MAX:
        raise ErrorEntrada(f"beta debe estar en [0, {BETA_MAX}]")
    if beta == 0:
        return 1.0
    f = lambda b: (1.0 - _A(1.0, alfa, beta, b)) - 0.5  # noqa: E731
    lo, hi = 1e-6, 50.0
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise ErrorEntrada("beta fuera de rango: no existe beta*")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return 0.5 * (lo + hi)


def curva_reducida(d_um: float, d50c_um_: float, alfa: float, beta: float = 0.0, permitir_beta_positivo: bool = False) -> float:
    """y'(d): recuperación a underflow de la curva CORREGIDA (sin bypass). Para β=0 ∈ [0,1) sin recortes."""
    _fin(d50c_um_, "d50c_um")
    if not (isinstance(d_um, (int, float)) and math.isfinite(d_um) and d_um >= 0):
        raise ErrorEntrada("d_um >= 0 finito")
    if beta > 0 and not permitir_beta_positivo:
        raise ErrorEntrada("beta>0 deshabilitado por defecto (comportamiento no verificado; ver ESPECIFICACION §curva). "
                           "Use permitir_beta_positivo=True bajo su responsabilidad.")
    y = 1.0 - _A(d_um / d50c_um_, alfa, beta, beta_estrella(alfa, beta))
    if beta == 0 and not -1e-12 <= y <= 1 + 1e-12:   # invariante matemático: si falla es un bug, no se recorta
        raise AssertionError(f"curva reducida fuera de [0,1]: {y}")
    return y


def curva_real(d_um: float, d50c_um_: float, alfa: float, beta: float, rf: float, permitir_beta_positivo: bool = False) -> float:
    """ÚNICO lugar donde Rf entra a la curva: y = Rf + (1−Rf)·y'. Equivale a 1 − (1−Rf)·A(x) (C = 1−Rf, como en el
    factor 'C = 100−Rf' del estudio El Pilón) — NO se vuelve a aplicar Rf en ningún otro punto. Con β>0 (habilitado) se
    recorta a [0,1] una sola vez, aquí."""
    if isinstance(rf, bool) or not isinstance(rf, (int, float)) or not 0.0 <= rf <= 1.0:
        raise ErrorEntrada("Rf debe estar en [0,1]")
    y = rf + (1.0 - rf) * curva_reducida(d_um, d50c_um_, alfa, beta, permitir_beta_positivo)
    if beta > 0:
        return min(1.0, max(0.0, y))
    assert -1e-12 <= y <= 1 + 1e-12
    return y


# ----------------------------------------------------------------------------- evaluación de un ciclón
@dataclass
class ResultadoCiclon:
    P_kpa: float
    Q_m3s: float
    d50c_um: float
    Rf: float
    rho_p: float
    valido_absoluto: bool
    motivos_no_absoluto: list[str]
    exponentes_en_conflicto: bool
    exponentes_detalle: tuple[str, ...]
    beta_no_verificado: bool
    Rv_diagnostico: float | None = None
    curva_um: list[float] = field(default_factory=list)
    curva_y_real: list[float] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    @property
    def d50c_m(self) -> float:
        return self.d50c_um * 1e-6


def banner(r) -> str:
    """Texto de alto nivel con las banderas; usar en TODA salida (informe, GUI)."""
    res = getattr(r, "resultado", r)
    partes = ["VÁLIDO COMO VALOR ABSOLUTO" if res.valido_absoluto else "NO VÁLIDO COMO VALOR ABSOLUTO (sólo comparación relativa)"]
    if res.exponentes_en_conflicto:
        partes.append("EXPONENTES EN CONFLICTO entre fuentes")
    if res.beta_no_verificado:
        partes.append("BETA>0 NO VERIFICADO")
    if hasattr(r, "valido_fisico") and not r.valido_fisico:
        partes.append("RESULTADO NO FÍSICO")
    return " | ".join(partes)


def evaluar_ciclon(geo: Geometria, P_kpa: float, cv: float, rho_s: float, k: Constantes, rho_l: float = 1.025,
                   rho_p: float | None = None, alfa: float = 2.5, beta: float = 0.0,
                   permitir_beta_positivo: bool = False, tamanos_um: list[float] | None = None) -> ResultadoCiclon:
    """d50c, Q, Rf y curva de un ciclón. cv fracción 0–1. valido_absoluto se DERIVA del registro de calibración."""
    rho = densidad_pulpa(cv, rho_s, rho_l, rho_p)
    _fin(P_kpa, "P_kpa")
    q = caudal_m3s(geo, P_kpa, rho, k)
    rf = recuperacion_agua(geo, P_kpa, rho, cv, k)
    d50 = d50c_um(geo, P_kpa, rho, cv, k)
    for n, v in (("Q", q), ("Rf", rf), ("d50c", d50)):
        if not math.isfinite(v) or v <= 0:
            raise ResultadoNoFisico(f"{n} no finito/positivo ({v}): K o geometría absurdas")
    if rf > 1.0:
        raise ResultadoNoFisico(f"Rf={rf:.3f} > 1: K_W0 inconsistente (no se limita en silencio)")
    if beta > 0 and not permitir_beta_positivo:
        raise ErrorEntrada("beta>0 deshabilitado por defecto: pase permitir_beta_positivo=True")
    adv = []
    mot = motivos_no_absoluto(geo, P_kpa, cv, k, alfa, beta, permitir_beta_positivo)
    an = analizar_exponentes(k.exp, k.calibracion.exponentes_calibrados if k.calibracion else None)
    if beta > 0:
        adv.append("beta>0: la forma fish-hook no está verificada (la transcripción puede carecer del término '−β'); curva recortada a [0,1]")
    rv = recuperacion_pulpa(geo, P_kpa, rho, k) if k.K_V1 is not None else None
    if tamanos_um is None:
        tamanos_um = [d50 * f for f in (0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0)]
    ys = [curva_real(d, d50, alfa, beta, rf, permitir_beta_positivo) for d in tamanos_um]
    r = ResultadoCiclon(P_kpa, q, d50, rf, rho, not mot, mot, an.en_conflicto, an.detalle + an.fuera_de_fuentes,
                        beta > 0, rv, list(tamanos_um), ys, adv)
    if not r.valido_absoluto:
        warnings.warn("evaluar_ciclon: " + banner(r), UserWarning, stacklevel=2)
    return r


# ----------------------------------------------------------------------------- dimensionamiento
@dataclass
class DimensionBateria:
    n_operando: int
    n_instalado: int
    q_por_ciclon_m3s: float
    reserva_pct: float
    advertencias: list[str]


RESERVA_ARTERBURN = (0.20, 0.25)   # [V según Alfred/Arterburn: 20–25 %]


def dimensionar_n_ciclones(geo: Geometria, Q_total_m3s: float, P_kpa: float, rho_p: float, k: Constantes,
                           reserva_pct: float = 0.20) -> DimensionBateria:
    """n operando = ceil(Q_total/q); instalado = ceil(n·(1+reserva)). Errores controlados (Q≤0, P≤0, NaN)."""
    _fin(Q_total_m3s, "Q_total_m3s")
    _fin(P_kpa, "P_kpa")
    _fin(rho_p, "rho_p")
    if isinstance(reserva_pct, bool) or not isinstance(reserva_pct, (int, float)) or not 0.0 <= reserva_pct <= 1.0:
        raise ErrorEntrada("reserva_pct debe estar en [0,1] (fracción, p. ej. 0,20)")
    q = caudal_m3s(geo, P_kpa, rho_p, k)
    if not math.isfinite(q) or q <= 0:
        raise ResultadoNoFisico("caudal por ciclón no positivo/finito")
    n = math.ceil(Q_total_m3s / q - 1e-9)
    inst = math.ceil(round(n * (1.0 + reserva_pct), 9))
    adv = []
    if not RESERVA_ARTERBURN[0] <= reserva_pct <= RESERVA_ARTERBURN[1]:
        adv.append(f"reserva {reserva_pct:.0%} fuera del 20–25 % de Arterburn")
    return DimensionBateria(n, inst, q, reserva_pct, adv)


# ----------------------------------------------------------------------------- reparto de sólidos y balance
def reparto_solidos(y_real: list[float], masa_alim: list[float]) -> tuple[list[float], list[float]]:
    """(UF, OF) por clase usando una curva REAL ya calculada (Rf ya incluida; NO se aplica de nuevo)."""
    if len(y_real) != len(masa_alim):
        raise ErrorEntrada("largos distintos")
    if any(not 0.0 <= y <= 1.0 for y in y_real):
        raise ErrorEntrada("y_real fuera de [0,1]")
    uf = [m * y for m, y in zip(masa_alim, y_real)]
    return uf, [m - u for m, u in zip(masa_alim, uf)]


CV_UF_MAX_FISICO = 0.64   # [Probable] empaquetamiento aleatorio denso ≈ 0,64: por encima es físicamente imposible
CV_UF_AVISO = 0.52        # [V-sec] Weir/Linatex: UF estándar máx. 50–52 % vol (sect7a, AusIMM)


@dataclass
class BalanceBateria:
    resultado: ResultadoCiclon
    Q_total_m3s: float
    solidos_alim_kgs: float
    solidos_uf_kgs: float
    solidos_of_kgs: float
    agua_uf_kgs: float
    agua_of_kgs: float
    cw_uf: float            # fracción másica
    cw_of: float
    cv_uf: float            # fracción volumétrica
    por_tamano_uf: list[float]
    por_tamano_of: list[float]
    valido_fisico: bool
    motivos_no_fisico: list[str]
    avisos: list[str]

    @property
    def valido_absoluto(self) -> bool:
        return self.resultado.valido_absoluto and self.valido_fisico


def balance_ciclon(geo: Geometria, P_kpa: float, cv: float, rho_s: float, k: Constantes, n_ciclones: int,
                   tamanos_um: list[float], frac_masa_alim: list[float], alfa: float = 2.5, beta: float = 0.0,
                   rho_l: float = 1.025, rho_p: float | None = None, permitir_beta_positivo: bool = False,
                   permitir_no_fisico: bool = False) -> BalanceBateria:
    """Balance de una batería. Un resultado NO FÍSICO lanza ResultadoNoFisico (por defecto); con
    permitir_no_fisico=True se devuelve marcado valido_fisico=False (y valido_absoluto=False)."""
    if isinstance(n_ciclones, bool) or not isinstance(n_ciclones, int) or n_ciclones < 1:
        raise ErrorEntrada("n_ciclones debe ser entero >= 1")
    if not tamanos_um or len(tamanos_um) != len(frac_masa_alim):
        raise ErrorEntrada("tamaños y fracciones: no vacíos y de igual largo")
    if any(not (isinstance(t, (int, float)) and math.isfinite(t) and t > 0) for t in tamanos_um):
        raise ErrorEntrada("tamaños deben ser > 0 y finitos")
    if any(not (isinstance(f, (int, float)) and math.isfinite(f) and f >= 0) for f in frac_masa_alim) or abs(sum(frac_masa_alim) - 1.0) > 1e-6:
        raise ErrorEntrada("frac_masa_alim: >= 0 y suma 1")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # el aviso ya queda en banderas del resultado; no se depende de warnings
        r = evaluar_ciclon(geo, P_kpa, cv, rho_s, k, rho_l, rho_p, alfa, beta, permitir_beta_positivo, tamanos_um)
    Qtot = r.Q_m3s * n_ciclones
    ms = Qtot * cv * rho_s * 1000.0                    # kg/s sólidos
    mw = Qtot * (1 - cv) * rho_l * 1000.0              # kg/s agua
    uf, of = reparto_solidos(r.curva_y_real, [ms * f for f in frac_masa_alim])
    s_uf, s_of = sum(uf), sum(of)
    w_uf, w_of = r.Rf * mw, (1 - r.Rf) * mw
    cw = lambda s, w: s / (s + w) if s + w > 0 else float("nan")  # noqa: E731
    vol_uf = s_uf / (rho_s * 1000.0) + w_uf / (rho_l * 1000.0)
    cv_uf = (s_uf / (rho_s * 1000.0)) / vol_uf if vol_uf > 0 else float("nan")
    nf, av = [], []
    if s_of <= 0:
        nf.append("overflow sin sólidos (0 kg/s): todos los sólidos al underflow")
    if w_of <= 0:
        nf.append("overflow sin agua")
    if w_uf <= 0:
        nf.append("underflow sin agua")
    if not math.isfinite(cv_uf) or cv_uf > CV_UF_MAX_FISICO:
        nf.append(f"sólidos en volumen del UF = {cv_uf:.3f} > {CV_UF_MAX_FISICO} (empaquetamiento imposible)")
    elif cv_uf > CV_UF_AVISO:
        av.append(f"UF con {cv_uf:.0%} sólidos en volumen: sobre el 50–52 % típico (Weir) → riesgo de cuerda (roping)")
    b = BalanceBateria(r, Qtot, ms, s_uf, s_of, w_uf, w_of, cw(s_uf, w_uf), cw(s_of, w_of), cv_uf, uf, of, not nf, nf, av)
    if nf and not permitir_no_fisico:
        raise ResultadoNoFisico("; ".join(nf))
    return b
