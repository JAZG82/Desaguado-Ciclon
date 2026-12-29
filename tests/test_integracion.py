"""Integración de las tres rutas: núcleo Krebs + circuito, Nageswararao (Bond, hook calc_fn) y harnero/unidades/biblioteca (Robin)."""
import copy
import json
import warnings
from pathlib import Path

import pytest

from desaguado import calcular_desaguado, informe_completo
from desaguado import contrato_unidades as cu
from desaguado import dimensionamiento as dm
from desaguado.biblioteca import cargar_biblioteca, entrada_desde_cotizacion
from desaguado.cli import main
from desaguado.externos.lynchrao import harnero as hr
from desaguado.externos.lynchrao.unidades import Fraccion
from desaguado.externos import nageswararao as nr
from desaguado.externos.nageswararao import entrada as nr_ent
from desaguado.externos.nageswararao.adaptador import entrada_biblioteca

DEMO = Path(__file__).resolve().parent.parent / "casos" / "ejemplo_demostrativo.json"


@pytest.fixture(scope="module")
def entrada():
    return json.loads(DEMO.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def res(entrada):
    return calcular_desaguado(copy.deepcopy(entrada))


def test_demo_completo_y_preliminar(res):
    assert res["ok"] and res["completo"] and res["convergio"]
    assert res["preliminar"] and res["motivos_preliminar"]
    for n in ("bateria1", "bateria2"):
        s = res["resumen_baterias"][n]["seleccion"]
        assert s["diametro_cm"] > 0 and s["n_operando"] >= 1 and s["n_con_reserva"] >= s["n_operando"]
        assert 30 <= s["presion_kPa"] <= 90 and s["d50c_real_um"] > 0 and s["fixture"] is True


def test_objetivo_of2_y_65_es_entrada(res):
    o = res["objetivo_jorge"]
    assert 0 < o["cw_of2_pct"] < 65 and o["cw_over_es_entrada"] is True and o["cw_over_pct"] == 65.0
    txt = informe_completo(res)
    assert "PRELIMINAR" in txt and "ENTRADA" in txt and "% sólidos del OF2" in txt and "SENSIBILIDAD A LA ABERTURA" in txt


def test_balance_global_de_robin_cierra(res):
    assert res["balance_global"]["cierra"]


def test_objetivos_imputados_quedan_en_el_registro():
    r = calcular_desaguado({"sensibilidad": False, "biblioteca": {"extras": json.loads(DEMO.read_text(encoding="utf-8"))["biblioteca"]["extras"]},
                            "diseno": {"tolerancia": 0.9, "dP_rango": [30, 90]}})
    assert r["ok"]
    sup = r["registro"].supuestos()
    assert "objetivos.d50c1_um" in sup and "objetivos.d50c2_um" in sup


def test_biblioteca_base_no_trae_curvas_y_no_se_usa_para_dimensionar():
    lib, info = cargar_biblioteca()
    assert info["n_base"] > 20 and not info["errores_esquema"]
    assert all(b["estado"] != "V" for b in lib)                     # ninguna entrada verificada contra el catálogo
    assert len(info["sin_uso"]) == info["n_base"]                  # hoy ninguna tiene tabla Q-ΔP (si Robin las consigue, actualizar)
    r = calcular_desaguado({"sensibilidad": False})
    assert r["ok"] and not r["completo"]
    assert "Sin ciclones válidos" in " ".join(r["baterias"]["bateria1"]["faltan"])


def test_cotizacion_conversion_de_unidades():
    e = entrada_desde_cotizacion({"marca": "X", "modelo": "Y", "Dc_mm": 250, "dP_psi": 7.25, "Q_m3h": 36.0})
    assert e["Dc_cm"] == pytest.approx(25.0)
    assert e["capacidad_puntual"]["dP_kPa"] == pytest.approx(7.25 * 6.894757293168)
    assert e["capacidad_puntual"]["Q_Ls"] == pytest.approx(10.0)
    assert e["estado"] == "P" and "usuario" in e["fuente"]


def test_cotizacion_incompleta_es_error_controlado():
    r = calcular_desaguado({"biblioteca": {"cotizaciones": [{"marca": "X", "Dc_cm": 25}]}})
    assert not r["ok"] and "cotización inválida" in r["errores"][0]


def test_ruta_cotizacion_con_escalado_sqrt_es_supuesto():
    cot = [{"marca": "COT", "modelo": f"C{d}", "Dc_cm": d, "dP_kPa": 50, "Q_Ls": 0.0154 * d * d, "fixture": True} for d in (15, 20, 25, 30, 40, 51)]
    r = calcular_desaguado({"biblioteca": {"cotizaciones": cot}, "diseno": {"escalado_sqrt": True, "tolerancia": 0.9, "dP_rango": [30, 90]},
                            "sensibilidad": False})
    assert r["ok"] and r["completo"]
    assert any("√ΔP" in m or "escalado" in m for m in r["motivos_preliminar"])


def test_un_punto_sin_escalado_solo_vale_en_su_caudal_nominal():
    cot = [{"marca": "COT", "modelo": "C30", "Dc_cm": 30, "dP_kPa": 50, "Q_Ls": 13.86, "fixture": True}]
    r = calcular_desaguado({"biblioteca": {"cotizaciones": cot}, "diseno": {"tolerancia": 0.9, "dP_rango": [30, 90]}, "sensibilidad": False})
    assert r["ok"]
    cand = r["baterias"]["bateria1"]["candidatos"]
    assert all(abs(c["dP_kPa"] - 50) < 1e-6 for c in cand)           # nunca extrapola fuera del punto cotizado


# ---- Robin: harnero (convención única) cruzado con el circuito de Krebs
def test_harnero_de_robin_coincide_con_el_circuito(res):
    caso, cor = res["caso"], res["solucion"]["corrientes"]
    d = caso["granulometria"]["tamanos_um"]
    h = caso["harnero"]
    e_robin = hr.eficiencia_over(d, h["apertura_um"], h["alfa"], h["e_fino"], h["e_grueso"])
    assert list(e_robin) == pytest.approx(res["solucion"]["e_i"], rel=1e-12)
    p = hr.partir_harnero(cor["A"]["s_i"], d, cor["A"]["w_th"], Fraccion(caso["cw_over_pct"], "pct"), d50_directo_um=h["apertura_um"],
                          alfa=h["alfa"], e_fino=h["e_fino"], e_grueso=h["e_grueso"])
    assert p["solidos_over_th"] == pytest.approx(cor["OV"]["s_th"], rel=1e-9)
    assert p["agua_over_th"] == pytest.approx(cor["OV"]["w_th"], rel=1e-9)
    assert p["agua_under_th"] == pytest.approx(cor["US"]["w_th"], rel=1e-9)


# ---- Un solo contrato de unidades: la capa de entrada de Bond coincide con la de Alfred
@pytest.mark.parametrize("a,b,x", [("cm_a_m", "cm_a_m", 51.0), ("mm_a_m", "mm_a_m", 250.0), ("Ls_a_m3s", "Ls_a_m3s", 37.388), ("m3h_a_m3s", "m3h_a_m3s", 134.598),
                                   ("psi_a_kpa", "psi_a_kPa", 7.25), ("pct_a_frac", "pct_a_frac", 35.0), ("m3s_a_Ls", "m3s_a_Ls", 0.0374)])
def test_contrato_de_bond_igual_al_de_alfred(a, b, x):
    assert getattr(nr_ent, a)(x) == pytest.approx(getattr(cu, b)(x), rel=1e-12)


def test_unidades_tipadas_de_robin_coinciden():
    from desaguado.externos.lynchrao.unidades import Presion
    assert Presion(1, "psi").kPa == pytest.approx(cu.psi_a_kPa(1), rel=1e-12)


# ---- Bond: hook calc_fn
def test_hook_nageswararao_entrega_candidato_con_banderas():
    geo = nr.Geometria.desde_cm(51, 10, 17, 7, 51, 15)
    k = nr.Constantes(183.0, 1.1, 40.0)               # K de PRUEBA, no calibradas
    e = entrada_biblioteca("NR", "G51", geo, k)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        q = nr.caudal_m3s(geo, 55, 0.2 * 2.7 + 0.8 * 1.025, k) * 1000
        p = dm.proponer_bateria(100.0, q, 7.0, 2.7, 1.025, [e], tolerancia=1.0, dP_rango=(20, 120))
    assert p["candidatos"] and p["candidatos"][0]["validez_modelo"]["valido_absoluto"] is False
    assert "exponentes_en_conflicto" in p["candidatos"][0]["validez_modelo"]


def test_comparacion_sin_K_dice_por_que_no_y_da_tendencia(res):
    c = res["resumen_baterias"]["bateria1"]["comparacion_nageswararao"]
    assert c["estado"] == "sin_K_calibradas" and "tendencia" in c and "Suposición" in c["nota_geometria"]
    assert any("sin constantes K" in m for m in res["motivos_preliminar"])


def test_comparacion_con_K_marca_no_absoluto(entrada):
    e = copy.deepcopy(entrada)
    e["sensibilidad"] = False
    e["nageswararao"] = {"K": {"K_D0": 183.0, "K_Q0": 1.1, "K_W0": 40.0}}          # K de PRUEBA
    r = calcular_desaguado(e)
    estados = {n: x["comparacion_nageswararao"]["estado"] for n, x in r["resumen_baterias"].items()}
    assert set(estados.values()) <= {"comparado", "no_aplicable"}
    for x in r["resumen_baterias"].values():
        c = x["comparacion_nageswararao"]
        if c["estado"] == "comparado":
            assert c["valido_absoluto"] is False and c["exponentes_en_conflicto"] is True and "NO VÁLIDO" in c["banner"]
    assert "Nageswararao" in informe_completo(r)


# ---- errores controlados y CLI
@pytest.mark.parametrize("ent", [{"caso": {"cw_alim_pct": 120}}, {"caso": {"solidos_th": -5}}, {"objetivos": {"d50c1_um": -1}},
                                 {"biblioteca": {"ruta": "/no/existe"}}, {"caso": {"harnero": {"alfa": 0}}}, {"diseno": {"reserva": 5}}])
def test_entradas_absurdas_dan_error_controlado(ent):
    r = calcular_desaguado(ent)
    assert r["ok"] is False and r["errores"]
    assert "DISEÑO NO REALIZADO" in informe_completo(r)


def test_cli(tmp_path, capsys):
    out = tmp_path / "r.json"
    assert main([str(DEMO), "--json", str(out), "--sin-sensibilidad"]) == 0
    assert "PRELIMINAR" in capsys.readouterr().out
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["ok"] and d["objetivo_jorge"]["cw_of2_pct"] > 0
    assert main([str(tmp_path / "no.json")]) == 2


def test_biblioteca_editable_por_el_usuario(tmp_path):
    base = json.loads((Path(DEMO).parent.parent / "biblioteca" / "ciclones.json").read_text(encoding="utf-8"))
    c = base["ciclones"][0]
    c["capacidad"] = [{"dP_kPa": 30, "Q_Ls": 1.0}, {"dP_kPa": 60, "Q_Ls": 1.4}]
    (tmp_path / "ciclones.json").write_text(json.dumps(base), encoding="utf-8")
    lib, info = cargar_biblioteca(tmp_path)
    assert len(info["sin_uso"]) == info["n_base"] - 1          # la entrada editada pasa a ser utilizable


def test_comparacion_usa_el_caudal_por_ciclon_de_krebs_en_SI(entrada):
    """ΔP de Nageswararao recalculado a mano con la fórmula de Bond y el caudal por ciclón de Krebs convertido L/s -> m³/s."""
    e = copy.deepcopy(entrada)
    e["sensibilidad"] = False
    e["nageswararao"] = {"K": {"K_D0": 183.0, "K_Q0": 1.1, "K_W0": 40.0}}
    r = calcular_desaguado(e)
    x = r["resumen_baterias"]["bateria2"]
    c, s = x["comparacion_nageswararao"], x["seleccion"]
    assert c["estado"] == "comparado"
    from desaguado.comparacion import geometria_de
    geo, _ = geometria_de(s["diametro_cm"], s["modelo"])
    k = nr.Constantes(183.0, 1.1, 40.0)
    cv = x["alimentacion"]["cv_pct"] / 100.0
    rho = nr.densidad_pulpa(cv, r["caso"]["rho_s"], r["caso"]["rho_l"])
    esperado = nr.presion_kpa(geo, s["q_por_ciclon_Ls"] / 1000.0, rho, k)
    assert c["dP_nr_kPa"] == pytest.approx(esperado, rel=1e-9)
    assert c["dif_dP_pct"] == pytest.approx(100 * (esperado - s["presion_kPa"]) / s["presion_kPa"], rel=1e-9)


def test_trazabilidad_cada_constante_tiene_estado_y_fuente():
    from desaguado import trazabilidad as t
    filas = t.tabla()
    assert len(filas) > 40
    for m, n, _v, e, s in filas:
        assert e in ("V", "P", "S", "C") and s, (m, n)
    assert any(f[0] == "Nageswararao" and f[3] == "C" for f in filas)        # los conflictos de exponentes quedan visibles
    assert not any(f[3] == "V" and f[0] in ("Defecto imputado", "Nageswararao") for f in filas)
