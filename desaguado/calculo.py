"""Punto de entrada del núcleo: calcular_desaguado(entradas) -> dict. Sin GUI.

entradas (todas las claves son opcionales; lo no ingresado se IMPUTA y queda registrado como supuesto):
  caso:        solidos_th, cw_alim_pct, rho_s, rho_l, granulometria{tamanos_um,pct}, harnero{apertura_um|d50_um|e, alfa, e_fino, e_grueso},
               cw_over_pct (ENTRADA, defecto 65), bateria1/2{rf,m,bypass}, destino_uf1/2 ('harnero'|'cajon': se suma al cajón de alimentación)
  objetivos:   d50c1_um, d50c2_um (cortes de aplicación buscados; defecto imputado 150 y 60 µm)
  diseno:      reserva (0,20), tolerancia (0,15), dP_rango [40,70], escalado_sqrt (False), max_iter (20)
  biblioteca:  ruta, extras[], cotizaciones[]  (ver biblioteca.py)
  nageswararao: K{K_D0,K_Q0,K_W0[,K_V1]}, calibracion{...}, alfa, beta, geometrias{modelo:{Di_cm,Do_cm,Du_cm,Lc_cm,theta_deg}}
  sensibilidad: True/False, aperturas_um[]
"""
import math
import os

from . import dimensionamiento as dm
from .biblioteca import cargar_biblioteca
from .circuito import ErrorDeDiseno
from .comparacion import comparar_bateria, validar_cfg_nr
from .externos.lynchrao.balance import balance_global
from .externos.lynchrao.unidades import Fraccion

CLAVES_CASO = ("solidos_th", "cw_alim_pct", "rho_s", "rho_l", "granulometria", "harnero", "cw_over_pct", "bateria1", "bateria2",
               "destino_uf1", "destino_uf2", "curvas_calibradas")
OBJ_DEFECTO = {"d50c1_um": (150.0, "[Suposición] corte de aplicación de la batería 1; definir según la granulometría del relave"),
               "d50c2_um": (60.0, "[Suposición] corte de aplicación de la batería 2 (más fino: menos sólidos en el OF2 que vuelve a planta)")}


def _resumen_bateria(nombre, p, comp):
    c = p["candidatos"][0] if p["candidatos"] else None
    r = {"bateria": nombre, "alimentacion": p["alimentacion"], "underflow": p["underflow"], "avisos": list(p["avisos"]), "faltan": list(p["faltan"]),
         "rechazadas": list(p.get("rechazadas", [])), "comparacion_nageswararao": comp}
    if c is None:
        r["seleccion"] = None
        return r
    r["seleccion"] = {"marca": c["marca"], "modelo": c["modelo"], "diametro_cm": c["Dc_cm"], "n_operando": c["n_operando"],
                      "n_con_reserva": c["n_total_reserva"], "presion_kPa": c["dP_kPa"], "d50c_real_um": c["d50c_real_um"],
                      "q_por_ciclon_Ls": c["q_por_ciclon_Ls"], "estado_datos": c["estado_datos"], "fixture": c["fixture"], "fuente": c["fuente"],
                      "apex_rango_cm": c["apex_rango_cm"], "vortex_rango_cm": c["vortex_rango_cm"], "aviso": c.get("aviso")}
    r["alternativas"] = [{k: x[k] for k in ("marca", "modelo", "Dc_cm", "n_operando", "n_total_reserva", "dP_kPa", "d50c_real_um")} for x in p["candidatos"][1:5]]  # mismo modelo con otro n es válido
    return r


def _num(x, nombre, lo=None, hi=None, ayuda=""):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        return f"{nombre}: debe ser un número finito (recibido {x!r})"
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        return f"{nombre}={x:g} fuera del rango plausible [{lo if lo is not None else '-'}, {hi if hi is not None else '-'}]. {ayuda}".strip()
    return None


def validar_entradas(e):
    """Estructura y plausibilidad de las entradas (unidades de usuario). Devuelve lista de errores (vacía = ok). No lanza."""
    err = []
    if not isinstance(e, dict):
        return ["las entradas deben ser un dict/JSON de objeto"]
    for k_ in ("caso", "objetivos", "diseno", "biblioteca"):
        if e.get(k_) is not None and not isinstance(e[k_], dict):
            err.append(f"{k_} debe ser un objeto (dict), no {type(e[k_]).__name__}")
    if err:
        return err
    c = {k_: e[k_] for k_ in CLAVES_CASO if k_ in e}
    c.update(e.get("caso") or {})
    plaus = (("cw_alim_pct", 1.0, 85.0, "¿ingresó una fracción 0-1 en vez de %?"), ("solidos_th", 0.0, 2000.0, "¿kg/h en vez de t/h?"),
             ("cw_over_pct", 30.0, 94.99, "el over de un harnero desaguador no llega a ≥95 % sólidos"), ("rho_s", 1.0, 12.0, "t/m³"), ("rho_l", 0.5, 1.6, "t/m³"))
    for nombre, lo, hi, ayuda in plaus:
        if c.get(nombre) is not None:
            m = _num(c[nombre], nombre, lo, hi, ayuda)
            if m:
                err.append(m)
    h = c.get("harnero")
    if h is not None and not isinstance(h, dict):
        err.append("harnero debe ser un objeto")
    elif h and h.get("apertura_um") is not None:
        m = _num(h["apertura_um"], "harnero.apertura_um", 5.0, 20000.0, "¿mm en vez de µm? (0,5 mm = 500 µm)")
        if m:
            err.append(m)
    for k_ in ("d50c1_um", "d50c2_um"):
        if k_ in (e.get("objetivos") or {}) and e["objetivos"][k_] is not None:
            m = _num(e["objetivos"][k_], "objetivos." + k_, 5.0, 2000.0, "no se sustituye por el defecto: ingrese un corte en µm o elimine la clave para imputarlo")
            if m:
                err.append(m)
    d = e.get("diseno") or {}
    if "dP_rango" in d:
        r = d["dP_rango"]
        if not (isinstance(r, (list, tuple)) and len(r) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in r) and 0 < r[0] < r[1]):
            err.append("diseno.dP_rango debe ser [mínimo, máximo] en kPa, 0 < mín < máx")
    b = e.get("biblioteca") or {}
    if b.get("ruta") is not None and not isinstance(b["ruta"], (str, os.PathLike)):
        err.append("biblioteca.ruta debe ser texto")
    for k_ in ("extras", "cotizaciones"):
        v = b.get(k_)
        if v is not None and not (isinstance(v, list) and all(isinstance(x, dict) for x in v)):
            err.append(f"biblioteca.{k_} debe ser una lista de objetos")
    if e.get("nageswararao") is not None:
        err += validar_cfg_nr(e["nageswararao"])
    return err


def calcular_desaguado(entradas=None):
    """Nunca lanza: errores de entrada/diseño -> {'ok': False, 'errores': [...]}. Último recurso: cualquier excepción inesperada también se devuelve
    como error (con su tipo) para no mostrar un traceback al usuario; eso es un defecto del programa y debe reportarse."""
    e = {} if entradas is None else entradas
    errs = validar_entradas(e)
    if errs:
        return {"ok": False, "errores": errs, "avisos": []}
    try:
        return _calcular(dict(e))
    except Exception as ex:  # noqa: BLE001 - frontera pública: no exponer trazas crudas
        return {"ok": False, "errores": [f"ERROR INTERNO NO PREVISTO ({type(ex).__name__}): {ex}. Reportar con el caso de entrada."], "avisos": []}


def _calcular(e):
    parcial = {k: e[k] for k in CLAVES_CASO if k in e}
    if isinstance(e.get("caso"), dict):
        parcial.update(e["caso"])
    obj, dis, nr = e.get("objetivos") or {}, e.get("diseno") or {}, e.get("nageswararao")
    b = e.get("biblioteca") or {}
    imput = {}
    for k, (v, nota) in OBJ_DEFECTO.items():
        if obj.get(k) is None:
            imput["objetivos." + k] = (v, nota)
    d1 = OBJ_DEFECTO["d50c1_um"][0] if obj.get("d50c1_um") is None else obj["d50c1_um"]      # 0 NO se sustituye: la validación previa lo rechaza
    d2 = OBJ_DEFECTO["d50c2_um"][0] if obj.get("d50c2_um") is None else obj["d50c2_um"]
    try:
        lib, info_lib = cargar_biblioteca(b.get("ruta"), b.get("extras"), b.get("cotizaciones"))
        kw = {"reserva": dis.get("reserva", 0.20), "tolerancia": dis.get("tolerancia", 0.15),
              "dP_rango": tuple(dis.get("dP_rango", (dm.DP_MIN, dm.DP_MAX))), "escalado_sqrt": bool(dis.get("escalado_sqrt", False))}
        res = dm.disenar_circuito(parcial, d1, d2, lib, max_iter=dis.get("max_iter", 20), con_sensibilidad=e.get("sensibilidad", True),
                                  aperturas=tuple(e.get("aperturas_um") or dm.APERTURAS_SENS), **kw)
    except (ErrorDeDiseno, KeyError, TypeError, ValueError, AttributeError, IndexError) as ex:
        return {"ok": False, "errores": [f"{type(ex).__name__}: {ex}"], "avisos": []}
    res["biblioteca_info"] = info_lib
    res["avisos"].extend(info_lib.get("avisos", []))
    res["parametros_diseno"] = kw
    if not res["ok"]:
        return res
    for k, (v, nota) in imput.items():
        res["registro"].imputar(k, v, nota)
    res["objetivos"] = {"d50c1_um": d1, "d50c2_um": d2}
    comps = {}
    for nom, d in (("bateria1", d1), ("bateria2", d2)):
        comps[nom] = comparar_bateria(nom, res["baterias"][nom], d, res["caso"]["rho_s"], res["caso"]["rho_l"], nr, lib,
                                      kw["reserva"], kw["tolerancia"], kw["dP_rango"])
    res["resumen_baterias"] = {n: _resumen_bateria(n, res["baterias"][n], comps[n]) for n in ("bateria1", "bateria2")}
    sol = res["solucion"]
    cor = sol["corrientes"]
    res["objetivo_jorge"] = {"cw_of2_pct": sol["cw_of2_pct"], "cw_over_pct": sol["cw_over_pct"], "cw_over_es_entrada": True,
                             "nota": "La 2ª batería debe minimizar el % de sólidos del OF2 (retorna a planta). El % del over (65) es ENTRADA."}
    try:
        bg = balance_global(cor["F"]["s_th"], Fraccion(cor["F"]["cw_pct"], "pct"), cor["OV"]["s_th"], Fraccion(cor["OV"]["cw_pct"], "pct"),
                            cor["OF2"]["s_th"], Fraccion(cor["OF2"]["cw_pct"], "pct"), tol=1e-6 * max(1.0, cor["F"]["s_th"] + cor["F"]["w_th"]))
        res["balance_global"] = bg
        if not bg["cierra"]:
            res["avisos"].append(f"El balance global (Robin) NO cierra: déficit sólidos {bg['deficit_solidos_th']:.3g} t/h, agua {bg['deficit_agua_th']:.3g} t/h")
    except ValueError as ex:
        res["avisos"].append(f"balance global no calculable: {ex}")
    mot = dm.motivos_preliminar(res)
    if nr is None or not nr.get("K"):
        mot.append("Nageswararao sin constantes K calibradas: sin comparación absoluta con Krebs")
    res["motivos_preliminar"] = mot
    res["preliminar"] = bool(mot)
    return res


def informe_completo(res):
    """Texto en español del resultado completo (núcleo del informe + 2ª batería + comparación)."""
    if not res.get("ok"):
        return "DISEÑO NO REALIZADO:\n" + "\n".join("  - " + x for x in res.get("errores", []))
    L = [dm.informe(res), ""]
    L.append("=== RESUMEN POR BATERÍA ===")
    for n, r in res["resumen_baterias"].items():
        s = r["seleccion"]
        if s is None:
            L.append(f"{n}: SIN selección. " + " | ".join(r["faltan"][:2] + r["avisos"][:2]))
        else:
            L.append(f"{n}: {s['marca']} {s['modelo']}  Dc {s['diametro_cm']:g} cm, {s['n_operando']} operando + reserva = {s['n_con_reserva']}, "
                     f"ΔP {s['presion_kPa']:.0f} kPa, d50c real {s['d50c_real_um']:.0f} µm, {s['q_por_ciclon_Ls']:.1f} L/s por ciclón "
                     f"[datos estado {s['estado_datos']}{', FIXTURE' if s['fixture'] else ''}]")
        c = r["comparacion_nageswararao"]
        if c["estado"] == "comparado":
            L.append(f"   Nageswararao: ΔP {c['dP_nr_kPa']:.0f} kPa ({c['dif_dP_pct']:+.0f} %), d50c {c['d50c_nr_um']:.0f} µm ({c['dif_d50c_pct']:+.0f} %) - {c['banner']}")
        else:
            L.append(f"   Nageswararao: {c['estado']}. " + " ".join(c["avisos"][:1]))
    o = res["objetivo_jorge"]
    L.append(f"\n% sólidos del OF2 (2ª batería, retorna a planta; objetivo: el menor): {o['cw_of2_pct']:.1f} %")
    L.append(f"% sólidos del over del harnero: {o['cw_over_pct']:.0f} % (ENTRADA, no resultado)")
    L.append("\nPRESELECCIÓN. No usa datos de planta. " + ("PRELIMINAR: " + "; ".join(res["motivos_preliminar"]) if res["preliminar"] else ""))
    return "\n".join(L)
