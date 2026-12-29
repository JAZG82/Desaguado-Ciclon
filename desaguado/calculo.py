"""Punto de entrada del núcleo: calcular_desaguado(entradas) -> dict. Sin GUI.

entradas (todas las claves son opcionales; lo no ingresado se IMPUTA y queda registrado como supuesto):
  caso:        solidos_th, cw_alim_pct, rho_s, rho_l, granulometria{tamanos_um,pct}, harnero{apertura_um|d50_um|e, alfa, e_fino, e_grueso},
               cw_over_pct (ENTRADA, defecto 65), bateria1/2{rf,m,bypass}, destino_uf1/2 ('harnero'|'cajon_alimentacion')
  objetivos:   d50c1_um, d50c2_um (cortes de aplicación buscados; defecto imputado 150 y 60 µm)
  diseno:      reserva (0,20), tolerancia (0,15), dP_rango [40,70], escalado_sqrt (False), max_iter (20)
  biblioteca:  ruta, extras[], cotizaciones[]  (ver biblioteca.py)
  nageswararao: K{K_D0,K_Q0,K_W0[,K_V1]}, calibracion{...}, alfa, beta, geometrias{modelo:{Di_cm,Do_cm,Du_cm,Lc_cm,theta_deg}}
  sensibilidad: True/False, aperturas_um[]
"""
from . import dimensionamiento as dm
from .biblioteca import cargar_biblioteca
from .circuito import ErrorDeDiseno
from .comparacion import comparar_bateria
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
    r["alternativas"] = [{k: x[k] for k in ("marca", "modelo", "Dc_cm", "n_operando", "n_total_reserva", "dP_kPa", "d50c_real_um")} for x in p["candidatos"][1:5]]
    return r


def calcular_desaguado(entradas=None):
    """Nunca lanza por errores de entrada/diseño: devuelve {'ok': False, 'errores': [...]}."""
    e = dict(entradas or {})
    parcial = {k: e[k] for k in CLAVES_CASO if k in e}
    if isinstance(e.get("caso"), dict):
        parcial.update(e["caso"])
    obj, dis, nr = e.get("objetivos") or {}, e.get("diseno") or {}, e.get("nageswararao")
    b = e.get("biblioteca") or {}
    imput = {}
    for k, (v, nota) in OBJ_DEFECTO.items():
        if obj.get(k) is None:
            imput["objetivos." + k] = (v, nota)
    d1, d2 = obj.get("d50c1_um") or OBJ_DEFECTO["d50c1_um"][0], obj.get("d50c2_um") or OBJ_DEFECTO["d50c2_um"][0]
    try:
        lib, info_lib = cargar_biblioteca(b.get("ruta"), b.get("extras"), b.get("cotizaciones"))
        kw = {"reserva": dis.get("reserva", 0.20), "tolerancia": dis.get("tolerancia", 0.15),
              "dP_rango": tuple(dis.get("dP_rango", (dm.DP_MIN, dm.DP_MAX))), "escalado_sqrt": bool(dis.get("escalado_sqrt", False))}
        res = dm.disenar_circuito(parcial, d1, d2, lib, max_iter=dis.get("max_iter", 20), con_sensibilidad=e.get("sensibilidad", True),
                                  aperturas=tuple(e.get("aperturas_um") or dm.APERTURAS_SENS), **kw)
    except (ErrorDeDiseno, KeyError, TypeError, ValueError) as ex:
        return {"ok": False, "errores": [f"{type(ex).__name__}: {ex}"], "avisos": []}
    res["biblioteca_info"] = info_lib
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
