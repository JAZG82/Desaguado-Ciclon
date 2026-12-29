"""Trazabilidad de constantes: cada constante del programa con su valor, estado de verificación y fuente.
Estados: V = verificada contra fuente consultada; P = probable (fuente única/secundaria o inferida); S = suposición / sin fuente; C = conflicto entre fuentes."""
from dataclasses import fields

from . import circuito as circ
from . import krebs as k
from .externos.nageswararao.nageswararao import ESTADO_EXPONENTES, PRESET_DEFECTO


def tabla():
    f = []
    for n, (v, est, fuente) in k.CONSTANTES.items():
        f.append(("Krebs", n, v, est, fuente))
    f.append(("Krebs", "TABLA1 (multiplicador d50c vs % pasante)", str(k.TABLA1), "V", "Arterburn, Tabla 1 (resumen web; PDF original no leído)"))
    f.append(("Krebs", "LIM (ΔP 40-70 kPa, apex 10-35 % Dc, vortex 25-45 % Dc, d50c 40-400 µm, reserva 20-25 %)", str(k.LIM), "P",
              "Arterburn vía resumen web; no contrastado con el PDF"))
    f.append(("Krebs", "C1 como ecuación única", "((53-Cv)/53)^-1.43", "P", "Una sola familia de fuentes (Arterburn/SysCAD); es una medida de viscosidad"))
    f.append(("Circuito", "curva Rosin-Rammler corregida y'=1-exp(-ln2 (d/d50c)^m)", "m=2 (defecto)", "P", "SysCAD ec. 15 (fuente única)"))
    f.append(("Circuito", "curva de Lynch del harnero", "alfa=4 (defecto)", "P", "forma: Lynch (secundaria); alfa: Suposición"))
    for ruta, (v, nota) in circ.DEFECTOS.items():
        f.append(("Defecto imputado", ruta, v, "S", nota))
    for n, d in ESTADO_EXPONENTES.items():
        f.append(("Nageswararao", f"exponente {n}", getattr(PRESET_DEFECTO, n), "C" if d["estado"] == "conflicto" else "P", d["fuentes"]))
    resto = [x.name for x in fields(PRESET_DEFECTO) if x.name not in ESTADO_EXPONENTES]
    for n in resto:
        f.append(("Nageswararao", f"exponente {n}", getattr(PRESET_DEFECTO, n), "P", "SysCAD (secundaria); paper de 2004 no verificado"))
    f.append(("Nageswararao", "K_D0, K_Q0, K_W0, K_V1", "sin valor", "S", "requieren campaña de calibración (docs/SOLICITUD_DATOS.md); sin K no hay valores absolutos"))
    return f


def texto():
    L = ["| Módulo | Constante | Valor | Estado | Fuente / nota |", "|---|---|---|---|---|"]
    for m, n, v, e, s in tabla():
        L.append(f"| {m} | {n} | {str(v)[:70]} | {e} | {str(s)[:200].replace('|', '/')} |")
    return "\n".join(L)


if __name__ == "__main__":
    print(texto())
