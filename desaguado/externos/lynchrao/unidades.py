"""Tipos con unidad EXPLÍCITA. Contrato SI interno (fallback: docs/CONTRATO_UNIDADES.md de Alfred aún no existe):
longitud m, presión kPa, caudal volumétrico m³/s, fracciones 0-1 (internamente), flujos másicos t/h con sufijo _th.
No hay unidad por defecto: Presion(40) lanza error; las funciones rechazan floats desnudos (TypeError).
Así no existe el error silencioso kPa↔psi ni mm↔pulg: quien llama declara la unidad."""
from dataclasses import dataclass
import math

PSI_KPA = 6.894757293168
_L = {"m": 1.0, "cm": 0.01, "mm": 0.001, "in": 0.0254}
_P = {"kPa": 1.0, "Pa": 0.001, "bar": 100.0, "psi": PSI_KPA}
_Q = {"m3/s": 1.0, "L/s": 1e-3, "m3/h": 1.0 / 3600.0, "L/min": 1e-3 / 60.0, "gpm": 3.785411784e-3 / 60.0}
_F = {"frac": 1.0, "pct": 0.01}


def _chk(valor, unidad, tabla, nombre):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"{nombre}: valor debe ser un número finito")
    if unidad not in tabla:
        raise ValueError(f"{nombre}: unidad {unidad!r} no válida; use una de {sorted(tabla)}")


@dataclass(frozen=True)
class Presion:
    valor: float
    unidad: str  # obligatoria

    def __post_init__(self):
        _chk(self.valor, self.unidad, _P, "Presion")
        if self.valor < 0:
            raise ValueError("Presion no puede ser negativa")

    @property
    def kPa(self):
        return self.valor * _P[self.unidad]

    @property
    def psi(self):
        return self.kPa / PSI_KPA


@dataclass(frozen=True)
class Longitud:
    valor: float
    unidad: str

    def __post_init__(self):
        _chk(self.valor, self.unidad, _L, "Longitud")
        if self.valor <= 0:
            raise ValueError("Longitud debe ser > 0")

    @property
    def m(self):
        return self.valor * _L[self.unidad]

    @property
    def cm(self):
        return self.m * 100.0

    @property
    def mm(self):
        return self.m * 1000.0

    @property
    def inch(self):
        return self.m / 0.0254


@dataclass(frozen=True)
class Caudal:
    valor: float
    unidad: str

    def __post_init__(self):
        _chk(self.valor, self.unidad, _Q, "Caudal")
        if self.valor < 0:
            raise ValueError("Caudal no puede ser negativo")

    @property
    def m3s(self):
        return self.valor * _Q[self.unidad]

    @property
    def Ls(self):
        return self.m3s * 1000.0

    @property
    def m3h(self):
        return self.m3s * 3600.0


@dataclass(frozen=True)
class Fraccion:
    """Concentración/fracción: Fraccion(65,'pct') o Fraccion(0.65,'frac'). Interno 0-1."""
    valor: float
    unidad: str

    def __post_init__(self):
        _chk(self.valor, self.unidad, _F, "Fraccion")
        if not 0.0 <= self.frac <= 1.0:
            raise ValueError("Fraccion fuera de [0,1] (¿% declarado como frac?)")

    @property
    def frac(self):
        return self.valor * _F[self.unidad]

    @property
    def pct(self):
        return self.frac * 100.0


def exigir(x, tipo, nombre):
    """Rechaza floats desnudos: obliga a declarar unidad."""
    if not isinstance(x, tipo):
        raise TypeError(f"{nombre}: use {tipo.__name__}(valor, unidad); no se aceptan números sin unidad")
    return x
