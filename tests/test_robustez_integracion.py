"""Robustez de la integración (revisiones de Bond y Robin): entradas basura, hook calc_fn, filtro NR, avisos, docs sincronizados con el código."""
import copy
import json
import math
from pathlib import Path

import pytest

from desaguado import calcular_desaguado, informe_completo
from desaguado import dimensionamiento as dm
from desaguado import krebs as k
from desaguado.biblioteca import cargar_biblioteca, entrada_desde_cotizacion
from desaguado.circuito import ErrorDeDiseno
from desaguado.comparacion import filtrar_candidatos_nr, validar_cfg_nr
from desaguado.externos import nageswararao as nr

RAIZ = Path(__file__).resolve().parent.parent
DEMO = json.loads((RAIZ / "casos" / "ejemplo_demostrativo.json").read_text(encoding="utf-8"))
K_PRUEBA = {"K_D0": 183.0, "K_Q0": 1.1, "K_W0": 40.0}      # K de PRUEBA, no calibradas


def demo(**kw):
    e = copy.deepcopy(DEMO)
    e["sensibilidad"] = False
    e.update(kw)
    return e


# ---------- 1) nunca excepciones crudas
BASURA = [
    {"nageswararao": {"K": {"K_D0": -1, "K_Q0": 1, "K_W0": 1}}}, {"nageswararao": {"K": {"K_D0": 1}}}, {"nageswararao": {"K": "x"}},
    {"nageswararao": {"K": K_PRUEBA, "geometrias": {"DEMO-A": {"Di_cm": 3}}}}, {"nageswararao": {"K": K_PRUEBA, "geometrias": []}},
    {"nageswararao": {"K": K_PRUEBA, "calibracion": {"fuente": "x"}}}, {"nageswararao": {"K": K_PRUEBA, "calibracion": 5}},
    {"nageswararao": {"calibracion": {"fuente": "x"}}}, {"nageswararao": {"alfa": -1}}, {"nageswararao": {"beta": 99}}, {"nageswararao": [1]},
    {"biblioteca": {"extras": [1, "x", None]}}, {"biblioteca": {"extras": "x"}}, {"biblioteca": []}, {"biblioteca": {"ruta": 5}},
    {"diseno": {"dP_rango": [50]}}, {"diseno": {"dP_rango": "ab"}}, {"diseno": {"dP_rango": [90, 30]}}, {"diseno": []}, {"caso": 5}, {"objetivos": "x"},
    [], "texto", 5,
]


@pytest.mark.parametrize("ent", BASURA)
def test_nunca_lanza_excepcion_cruda(ent):
    if isinstance(ent, dict):
        base = demo()
        base.update(ent)
        ent = base
    r = calcular_desaguado(ent)
    assert r["ok"] is False and r["errores"] and "INTERNO" not in r["errores"][0]
    assert "DISEÑO NO REALIZADO" in informe_completo(r)


def test_ultimo_recurso_convierte_excepcion_inesperada(monkeypatch):
    import desaguado.calculo as cal
    monkeypatch.setattr(cal, "_calcular", lambda e: 1 / 0)
    r = cal.calcular_desaguado({})
    assert r["ok"] is False and "ERROR INTERNO" in r["errores"][0] and "ZeroDivisionError" in r["errores"][0]


# ---------- 3) plausibilidad de unidades
@pytest.mark.parametrize("caso", [{"cw_alim_pct": 0.35}, {"solidos_th": 35000}, {"harnero": {"apertura_um": 0.5}}, {"cw_over_pct": 99.9}, {"cw_over_pct": 95}])
def test_unidades_implausibles_se_rechazan(caso):
    r = calcular_desaguado(demo(caso=caso))
    assert r["ok"] is False and ("fuera del rango plausible" in r["errores"][0])


def test_d50c_cero_no_se_sustituye_en_silencio():
    r = calcular_desaguado(demo(objetivos={"d50c1_um": 0, "d50c2_um": 60}))
    assert r["ok"] is False and "no se sustituye" in r["errores"][0]
    r = calcular_desaguado(demo(objetivos={"d50c1_um": 1e6, "d50c2_um": 60}))
    assert r["ok"] is False
    r = calcular_desaguado(demo(objetivos={"d50c2_um": 60}))              # ausente = imputado y registrado
    assert r["ok"] and "objetivos.d50c1_um" in r["registro"].supuestos()


# ---------- 2) hook calc_fn
def _entrada_hook(calc_fn=None, validez_fn=None, Dc=30.0):
    e = {"marca": "NR", "modelo": f"H{Dc:g}", "Dc_cm": Dc, "estado": "S", "fuente": "prueba"}
    if calc_fn:
        e["calc_fn"] = calc_fn
    if validez_fn:
        e["validez_fn"] = validez_fn
    return e


def test_hook_recibe_caudal_por_ciclon_y_rf_se_propaga():
    vistos = []

    def calc(q, cv, rs, rl):
        vistos.append((q, cv, rs, rl))
        return 50.0, 100.0, 0.31

    def val(q, cv, rs, rl):
        return {"aplicable": True, "valido_absoluto": False}
    p = dm.proponer_bateria(100.0, 40.0, 20.0, 2.7, 1.025, [_entrada_hook(calc, val)], tolerancia=0.5, n_max=4)
    assert p["candidatos"]
    for c in p["candidatos"]:
        assert c["rf_modelo"] == 0.31 and c["validez_modelo"]["aplicable"] is True
    assert {round(q, 6) for q, *_ in vistos} == {round(40.0 / n, 6) for n in (1, 2, 3, 4)}     # Q/n, no Q·n ni Q
    assert all(v[1:] == (20.0, 2.7, 1.025) for v in vistos)


def test_validez_fn_sin_calc_fn_no_revienta_ni_reutiliza_rf():
    ent = [_entrada_hook(lambda q, cv, rs, rl: (50.0, 100.0, 0.5), lambda *a: {"aplicable": True}, Dc=25.0),
           {"marca": "T", "modelo": "T", "Dc_cm": 20.0, "estado": "S", "fuente": "x", "fixture": True,
            "capacidad": [{"dP_kPa": 30, "Q_Ls": 4.0}, {"dP_kPa": 70, "Q_Ls": 6.1}], "validez_fn": lambda *a: {"aplicable": True}}]
    p = dm.proponer_bateria(100.0, 20.0, 20.0, 2.7, 1.025, ent, tolerancia=1.0, n_max=6, dP_rango=(20, 120))
    for c in p["candidatos"]:
        assert c["rf_modelo"] == (0.5 if c["modelo"] == "H25" else None)


@pytest.mark.parametrize("ret", [(1, 2), "texto", (50.0, float("nan"), 0.3), (50.0, -3.0, 0.3), (50.0, 100.0, 1.5), (0.0, 100.0, 0.3), (50, 100, "x"), (1, 2, 3, 4)])
def test_hook_con_retorno_invalido_es_error_controlado(ret):
    with pytest.raises(ErrorDeDiseno, match="resultado inválido"):
        dm.proponer_bateria(100.0, 40.0, 20.0, 2.7, 1.025, [_entrada_hook(lambda *a: ret)])


def test_aviso_mas_de_20_ciclones():
    p = dm.proponer_bateria(100.0, 300.0, 20.0, 2.7, 1.025, [_entrada_hook(lambda q, *a: (50.0, 100.0 * q / 12.0, 0.3))], tolerancia=0.5, n_max=40)
    n_altos = [c for c in p["candidatos"] if c["n_operando"] > 20]
    assert n_altos and all("anómala" in c["aviso"] for c in n_altos)
    assert all("aviso" not in c for c in p["candidatos"] if c["n_operando"] <= 20)


# ---------- 4) filtro NR y 5) avisos de comparación
def test_filtro_nr_descarta_y_cuenta():
    cands = [{"n_operando": 54, "Dc_cm": 5.0}, {"n_operando": 3, "Dc_cm": 5.0}, {"n_operando": 3, "Dc_cm": 40.0},
             {"n_operando": 3, "Dc_cm": 30.0, "validez_modelo": {"aplicable": False}}, {"n_operando": 20, "Dc_cm": 40.0}]
    ok, d = filtrar_candidatos_nr(cands, 30.0)
    assert [(c["n_operando"], c["Dc_cm"]) for c in ok] == [(3, 40.0), (20, 40.0)]
    assert d == {"n_mayor_20": 1, "dc_fuera_de_rango": 1, "no_aplicable": 1}


def test_comparacion_informa_descartes_y_discrepancia():
    r = calcular_desaguado(demo(nageswararao={"K": K_PRUEBA}))
    assert r["ok"]
    b2 = r["resumen_baterias"]["bateria2"]["comparacion_nageswararao"]
    assert b2["estado"] == "comparado"
    assert abs(b2["dif_d50c_pct"]) > 20 and any("NO concuerdan" in a for a in b2["avisos"])
    assert sum(b2["descartados_nr"].values()) > 0 and any("descartados" in a for a in b2["avisos"])
    for c in b2.get("candidatos_nr", []):
        assert c["n_operando"] <= 20


def test_d50c_objetivo_se_usa_en_la_comparacion():
    """Los candidatos NR se buscan con el corte OBJETIVO de la batería (mutante: usar uno fijo)."""
    e1 = demo(nageswararao={"K": K_PRUEBA})
    e2 = copy.deepcopy(e1)
    e2["objetivos"]["d50c2_um"] = 200.0
    a = calcular_desaguado(e1)["resumen_baterias"]["bateria2"]["comparacion_nageswararao"]
    b = calcular_desaguado(e2)["resumen_baterias"]["bateria2"]["comparacion_nageswararao"]
    assert a.get("candidatos_nr") != b.get("candidatos_nr") or a.get("descartados_nr") != b.get("descartados_nr")


def test_motivos_y_banderas_nr_vienen_del_modelo():
    r = calcular_desaguado(demo(nageswararao={"K": K_PRUEBA}))
    c = r["resumen_baterias"]["bateria2"]["comparacion_nageswararao"]
    assert any("calibración" in m for m in c["motivos"]) and any("exponentes" in m for m in c["motivos"])
    assert isinstance(c["motivos"], list) and c["valido_absoluto"] is False


def test_aviso_si_balance_global_no_cierra(monkeypatch):
    import desaguado.calculo as cal
    monkeypatch.setattr(cal, "balance_global", lambda *a, **kw: {"deficit_solidos_th": 1.0, "deficit_agua_th": 2.0, "cierra": False})
    r = cal.calcular_desaguado(demo())
    assert r["ok"] and any("NO cierra" in a for a in r["avisos"])
    assert "NO cierra" in informe_completo(r)


def test_validar_cfg_nr():
    assert validar_cfg_nr({"K": K_PRUEBA, "alfa": 2.5, "beta": 0.0}) == []
    assert validar_cfg_nr({"alfa": 0})                       # alfa/beta inválidos se avisan aunque no haya K
    assert validar_cfg_nr({"K": {**K_PRUEBA, "K_V1": -1}})


# ---------- informe: tolerancia, etiquetas, caja, sensibilidad
def test_informe_muestra_tolerancia_y_rango_dP():
    txt = informe_completo(calcular_desaguado(demo()))
    assert "tolerancia de d50c 0.9 (defecto 0.15)" in txt and "DISTINTA DEL DEFECTO" in txt and "ΔP admitido 30-90 kPa" in txt
    e = demo(diseno={"tolerancia": 0.15, "dP_rango": [40, 70], "max_iter": 50})
    assert "DISTINTA DEL DEFECTO" not in informe_completo(calcular_desaguado(e))


def test_informe_etiqueta_solidos_y_caja():
    r = calcular_desaguado(demo())
    txt = informe_completo(r)
    of2 = r["solucion"]["corrientes"]["OF2"]
    assert f"{of2['s_th']:.1f} t/h de SÓLIDOS (pulpa {of2['s_th'] + of2['w_th']:.1f} t/h)" in txt
    assert of2["s_th"] + of2["w_th"] > of2["s_th"] * 2                  # 19,4 t/h son sólidos, no pulpa
    assert txt.startswith("=== ANTES DE USAR ESTE RESULTADO ===") and txt.count("\n   (diámetro") == 1
    assert "FICTICIO" in txt and "Rf (agua al underflow) y m supuestos" in txt


def test_sin_filas_repetidas_del_mismo_modelo():
    txt = informe_completo(calcular_desaguado(demo()))
    lineas = [ln.split(" Dc ")[0] for ln in txt.splitlines() if ln.startswith("  Candidato")]
    b1, b2 = lineas[:3], lineas[3:]
    assert len(set(b1)) == len(b1) and len(set(b2)) == len(b2)


def test_leyenda_de_asteriscos_solo_si_hay_teoricos():
    e = demo(sensibilidad=True)
    txt = informe_completo(calcular_desaguado(e))
    assert "ninguna marcada con *" in txt
    e2 = copy.deepcopy(e)
    e2["biblioteca"]["extras"] = e2["biblioteca"]["extras"][:1]           # solo el ciclón de 15 cm: casi todo queda sin candidato
    txt2 = informe_completo(calcular_desaguado(e2))
    assert "* = diámetro teórico" in txt2 or "sin candidatos" in txt2.lower() or "SIN selección" in txt2


# ---------- C3 cuerda en las dos bases
def test_aviso_de_cuerda_muestra_ambas_bases_y_umbral_no_verificado():
    av = " ".join(k.verificar_operacion(40, cv_u_pct=49.8, cw_u_pct=72.3))
    assert "72.3 % sólidos en peso" in av and "49.8 % en volumen" in av and "NO VERIFICADO" in av and "50-52 % en VOLUMEN" in av
    assert "UAF" in av and "peso (referencia UAF" not in av
    assert not any("riesgo de cuerda" in a for a in k.verificar_operacion(40, cv_u_pct=30.0, cw_u_pct=55.0))   # con volumen conocido se compara en volumen
    assert any("riesgo de cuerda" in a for a in k.verificar_operacion(40, cw_u_pct=55.0))
    assert "no disponible" in " ".join(k.verificar_operacion(40, cw_u_pct=55.0))


# ---------- I2 cotizaciones
@pytest.mark.parametrize("cot,msg", [({"Dc_cm": 25, "Dc_mm": 300, "dP_kPa": 50, "Q_Ls": 9}, "NO coinciden"),
                                     ({"Dc_cm": 25, "dP_kPa": 50, "dP_psi": 50, "Q_Ls": 9}, "NO coinciden"),
                                     ({"Dc_cm": 25, "dP_kPa": 50, "Q_Ls": 9, "Q_m3h": 100}, "NO coinciden"),
                                     ({"Dc_cm": 25, "dP_kPa": 50, "Q_Ls": 9, "factor_geom": -1}, "factor_geom"),
                                     ({"Dc_cm": 25, "dP_kPa": 50, "Q_Ls": 0}, "> 0"), ({"Dc_cm": 25, "dP_kPa": 50}, "falta")])
def test_cotizacion_invalida(cot, msg):
    with pytest.raises(ErrorDeDiseno, match=msg):
        entrada_desde_cotizacion({"marca": "X", "modelo": "Y", **cot})


def test_cotizacion_dos_unidades_coincidentes_ok():
    e = entrada_desde_cotizacion({"Dc_cm": 25, "Dc_mm": 250, "dP_kPa": 50, "Q_Ls": 10, "Q_m3h": 36})
    assert e["Dc_cm"] == 25 and e["avisos"] == []


def test_cotizacion_avisa_unidades_sospechosas_y_duplicados():
    assert "mm donde va cm" in entrada_desde_cotizacion({"Dc_mm": 25, "dP_kPa": 50, "Q_Ls": 1})["avisos"][0]
    assert "psi o bar" in entrada_desde_cotizacion({"Dc_cm": 25, "dP_psi": 50, "Q_Ls": 9})["avisos"][0]
    _, info = cargar_biblioteca(None, None, [{"marca": "X", "modelo": "Y", "Dc_cm": 25, "dP_kPa": 50, "Q_Ls": 9},
                                             {"marca": "X", "modelo": "Y", "Dc_cm": 25, "dP_kPa": 50, "Q_Ls": 12}])
    assert any("CONFLICTO" in a for a in info["avisos"])
    r = calcular_desaguado({"biblioteca": {"cotizaciones": [{"marca": "X", "modelo": "Y", "Dc_mm": 25, "dP_kPa": 50, "Q_Ls": 1}]}, "sensibilidad": False})
    assert r["ok"] and any("mm donde va cm" in a for a in r["avisos"])


# ---------- documentación sincronizada con el código
def test_constantes_md_coincide_con_el_generador():
    from desaguado import trazabilidad as t
    assert (RAIZ / "docs" / "CONSTANTES.md").read_text(encoding="utf-8") == t.HEADER + t.texto() + "\n"


def test_trazabilidad_incluye_lo_que_faltaba_y_es_coherente():
    from desaguado import trazabilidad as t
    nombres = " ".join(str(f[1]) for f in t.tabla())
    for x in ("λ (hindered settling)", "ALFA_MAX", "plitt", "CW_UF_REFERENCIA_SIN_CUERDA", "cono de descarga", "errata", "2,84 vs 2,86"):
        assert x.lower() in nombres.lower(), x
    estado = {f[1]: f[3] for f in t.tabla()}
    assert estado["c1_exp"] == estado["C1 como ecuación única"] == "P"


def test_cifras_de_sensibilidad_en_readme_y_supuestos_coinciden_con_la_salida():
    e = demo(sensibilidad=True)
    filas = calcular_desaguado(e)["sensibilidad"]["filas"]
    cc = [f["cc1_pct"] for f in filas if f["ok"]]
    txt = f"{min(cc):.0f}–{max(cc):.0f} %"
    assert txt in (RAIZ / "README.md").read_text(encoding="utf-8")
    assert txt.replace(" %", "") in (RAIZ / "docs" / "SUPUESTOS.md").read_text(encoding="utf-8").replace(" %", "")


def test_curva_de_lynch_del_circuito_es_la_de_robin():
    from desaguado import circuito as c
    from desaguado.externos.lynchrao.lynch_rao import particion_reducida
    for x in (0.2, 1.0, 2.5):
        assert c.particion_lynch(x, 4.0) == pytest.approx(float(particion_reducida(x, 1.0, 4.0)), rel=1e-15)
    assert math.isclose(c.particion_lynch(1.0, 4.0), 0.5, rel_tol=1e-12)
    assert nr is not None


def test_comparacion_pasa_el_corte_objetivo_a_proponer_bateria(monkeypatch):
    import desaguado.comparacion as cmp
    r = calcular_desaguado(demo())
    prop = r["baterias"]["bateria2"]
    capt = {}

    def falso(d50c, q, cv, rs, rl, ent, reserva, tol, dP_rango):
        capt.update(d50c=d50c, q=q, cv=cv, rs=rs, rl=rl, tol=tol, dP=dP_rango)
        return {"candidatos": []}
    monkeypatch.setattr(cmp, "proponer_bateria", falso)
    cmp.comparar_bateria("bateria2", prop, 77.0, 2.7, 1.025, {"K": K_PRUEBA}, [], 0.2, 0.3, (30, 90))
    assert capt["d50c"] == 77.0 and capt["q"] == prop["alimentacion"]["q_Ls"] and capt["cv"] == prop["alimentacion"]["cv_pct"]
    assert capt["tol"] == 0.3 and capt["dP"] == (30, 90) and (capt["rs"], capt["rl"]) == (2.7, 1.025)
