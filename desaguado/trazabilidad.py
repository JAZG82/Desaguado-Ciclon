"""Trazabilidad de constantes: cada constante del programa con su valor, estado de verificación y fuente.
Estados: V = verificada contra fuente consultada; P = probable (fuente única/secundaria o inferida); S = suposición / sin fuente; C = conflicto entre fuentes."""
from dataclasses import fields

from . import circuito as circ
from . import krebs as k
from .externos.nageswararao.nageswararao import ALFA_MAX, BETA_MAX, ESTADO_EXPONENTES, PRESET_DEFECTO


def tabla():
    f = []
    for n, (v, est, fuente) in k.CONSTANTES.items():
        f.append(("Krebs", n, v, est, fuente))
    f.append(("Krebs", "TABLA1 (multiplicador d50c vs % pasante)", str(k.TABLA1), "V", "Arterburn, Tabla 1 (resumen web; PDF original no leído)"))
    f.append(("Krebs", "LIM (ΔP 40-70 kPa, apex 10-35 % Dc, vortex 25-45 % Dc, d50c 40-400 µm, reserva 20-25 %)", str(k.LIM), "P",
              "Arterburn vía resumen web; no contrastado con el PDF"))
    f.append(("Krebs", "C1 como ecuación única", "((53-Cv)/53)^-1.43", "P", "Una sola familia de fuentes (Arterburn/SysCAD); es una medida de viscosidad. Coherente con las filas c1_*: ambas P"))
    f.append(("Krebs", "C3: exponente 0,5 (errata de fuente)", "0.5", "C", "Una página UAF (millops.community.uaf.edu) imprime exponente −0,5 y «ρm»; no reproduce el ejemplo (C3=0,93 con SG 2,9) y se descarta; Arterburn lo imprime ilegible"))
    f.append(("Krebs", "d50c base a: 2,84 vs 2,86", "2.84", "C", "NPTEL (módulo 5, lec. 5) da D50b = 2,86·D^0,66; Arterburn y SysCAD dan 2,84 (se usa 2,84)"))
    f.append(("Krebs", "caudal_plitt_referencial: 1,88 Q^1,78 exp(0,0055 Cv)/(Dc^0,37 Di^0,94 h^0,28 (Du²+Do²)^0,87)", "ver krebs.py", "P",
              "Solo verificada en la documentación de SysCAD, no en Plitt (1976); REFERENCIAL, no se usa para dimensionar (da 23-32 L/s vs 40 L/s del gráfico Krebs)"))
    f.append(("Krebs", "CW_UF_REFERENCIA_SIN_CUERDA", k.CW_UF_REFERENCIA_SIN_CUERDA, "P", "Notas UAF/AMIT 145: «hasta ~50 %» SIN base declarada (peso o volumen); regla Weir/Linatex 50-52 % VOLUMEN (citada por Robin, no verificada por Alfred). Umbral NO VERIFICADO"))
    f.append(("Krebs", "CV_UF_ALERTA_VOL", k.CV_UF_ALERTA_VOL, "S", "Umbral de alerta de cuerda en % volumen, decisión del programa"))
    f.append(("Krebs", "cono de descarga sano", str(k.CONO_DESCARGA_DEG), "C", "Arterburn 20-30° (leído por Alfred) vs Weir/AusIMM 30-40° (citado por Robin, no verificado por Alfred): conflicto sin resolver"))
    f.append(("Circuito", "curva Rosin-Rammler corregida y'=1-exp(-ln2 (d/d50c)^m)", "m=2 (defecto)", "P", "SysCAD ec. 15 (fuente única)"))
    f.append(("Circuito", "curva de Lynch del harnero", "alfa=4 (defecto)", "P", "forma: Lynch (secundaria); alfa: Suposición"))
    for ruta, (v, nota) in circ.DEFECTOS.items():
        f.append(("Defecto imputado", ruta, v, "S", nota))
    for n, d in ESTADO_EXPONENTES.items():
        f.append(("Nageswararao", f"exponente {n}", getattr(PRESET_DEFECTO, n), "C" if d["estado"] == "conflicto" else "P", d["fuentes"]))
    resto = [x.name for x in fields(PRESET_DEFECTO) if x.name not in ESTADO_EXPONENTES]
    for n in resto:
        f.append(("Nageswararao", f"exponente {n}", getattr(PRESET_DEFECTO, n), "P", "SysCAD (secundaria); paper de 2004 no verificado"))
    f.append(("Nageswararao", "λ (hindered settling) variante nageswararao: 10^(1,82 Cv)/(8,05 (1-Cv)²)", "1,82; 8,05", "P", "SysCAD/fuente secundaria; paper de 2004 no verificado"))
    f.append(("Nageswararao", "λ variante richardson_zaki: (1-Cv)^2,39", "2,39", "P", "Richardson-Zaki clásico adoptado por Bond; no verificado en este proyecto"))
    f.append(("Nageswararao", "ALFA_MAX, BETA_MAX", f"{ALFA_MAX:g}; {BETA_MAX:g}", "S", "Límites numéricos de seguridad (evitan overflow), no valores de la literatura"))
    f.append(("Nageswararao", "K_D0, K_Q0, K_W0, K_V1", "sin valor", "S", "requieren campaña de calibración (docs/SOLICITUD_DATOS.md); sin K no hay valores absolutos"))
    return f


def texto():
    L = ["| Módulo | Constante | Valor | Estado | Fuente / nota |", "|---|---|---|---|---|"]
    for m, n, v, e, s in tabla():
        L.append(f"| {m} | {n} | {str(v)[:70]} | {e} | {str(s)[:200].replace('|', '/')} |")
    return "\n".join(L)


HEADER = '# Trazabilidad de constantes (generado por `python -m desaguado.trazabilidad > docs/CONSTANTES.md`)\nEstados: V verificada contra fuente consultada · P probable (fuente única/secundaria) · S suposición · C conflicto entre fuentes.\n**Alcance:** cubre las constantes de Krebs, del circuito/harnero (defectos imputados), de Nageswararao y los umbrales de aviso. Los límites de validación de entradas (rangos de plausibilidad) son [S] y están en el código (`calculo.py`, `biblioteca.py`, `dimensionamiento.py`).\n**Ninguna V fue contrastada con un PDF original**: las fuentes se leyeron por resúmenes web (911metallurgist bloqueado por el proxy).\n\n'


if __name__ == "__main__":
    print(HEADER + texto())
