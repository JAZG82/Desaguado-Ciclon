import sys, pathlib
import numpy as np, pytest
from desaguado.externos.lynchrao import harnero as h
from desaguado.externos.lynchrao.unidades import Fraccion

D = np.array([100., 300., 600., 1500.])
S = np.array([20., 30., 30., 20.])       # t/h por clase (100 t/h)
W = 120.0                                # t/h de agua alimentada


def run(**kw):
    a = dict(solidos_th_por_clase=S, d_um=D, agua_alim_th=W, cw_over=Fraccion(65, "pct"), abertura_mm=0.5)
    a.update(kw)
    return h.partir_harnero(**a)


def test_eficiencia_entre_extremos_y_monotona():
    e = h.eficiencia_over(np.logspace(0, 5, 60), 500.0)
    assert e.min() >= 0.05 - 1e-12 and e.max() <= 0.95 + 1e-12
    assert np.all(np.diff(e) >= 0)
    zona = h.eficiencia_over(np.logspace(np.log10(50), np.log10(5000), 40), 500.0)   # 0,1×–10× d50: estrictamente creciente
    assert np.all(np.diff(zona) > 0)
    assert h.eficiencia_over(500.0, 500.0) == pytest.approx(0.05 + 0.9 * 0.5)   # en d50: punto medio


def test_defectos_de_la_convencion():
    assert h.DEFECTOS["e_fino"] == 0.05 and h.DEFECTOS["e_grueso"] == 0.95 and h.DEFECTOS["alfa"] == 4.0
    assert h.DEFECTOS["cw_over_pct"] == 65.0 and h.DEFECTOS["cw_over_sensibilidad_pct"] == 70.0


def test_abertura_se_usa_de_verdad():
    assert h.d50_um(abertura_mm=0.5) == pytest.approx(500.0)
    assert h.d50_um(abertura_mm=1.0, d50_directo_um=300.0) == 300.0   # el directo manda
    a, b = run(abertura_mm=0.2), run(abertura_mm=1.0)
    assert a["d50_um"] == pytest.approx(200.0) and b["d50_um"] == pytest.approx(1000.0)
    assert a["solidos_over_th"] > b["solidos_over_th"]                 # abertura mayor → más sólidos pasan al under
    with pytest.raises(ValueError):
        run(abertura_mm=None)
    with pytest.raises(ValueError):
        run(abertura_mm=-1)


def test_cierre_de_masa_y_agua_y_cw_over():
    r = run()
    assert r["solidos_over_th"] + r["solidos_under_th"] == pytest.approx(100.0)
    assert r["agua_over_th"] + r["agua_under_th"] == pytest.approx(W)
    assert 100 * r["solidos_over_th"] / (r["solidos_over_th"] + r["agua_over_th"]) == pytest.approx(65.0)


def test_calculo_a_mano_para_valores_conocidos():
    # d=d50 en todas las clases: e = 0.5 → over = 50 t/h; agua over = 50*(35/65)
    r = h.partir_harnero(np.array([100.0]), np.array([500.0]), 120.0, Fraccion(65, "pct"), abertura_mm=0.5, e_fino=0.0, e_grueso=1.0)
    assert r["solidos_over_th"] == pytest.approx(50.0)
    assert r["agua_over_th"] == pytest.approx(50 * 35 / 65)


def test_cw_over_mayor_deja_mas_agua_en_under():
    assert run(cw_over=Fraccion(70, "pct"))["agua_under_th"] > run(cw_over=Fraccion(65, "pct"))["agua_under_th"]


def test_agua_infactible_es_error_nunca_recorte():
    with pytest.raises(ValueError, match="agua infactible"):
        run(cw_over=Fraccion(30, "pct"), agua_alim_th=5.0)
    r = run(agua_alim_th=run()["agua_over_th"])                      # justo factible
    assert r["agua_under_th"] == pytest.approx(0.0, abs=1e-9)


def test_entradas_invalidas():
    with pytest.raises(TypeError):
        run(cw_over=65.0)
    with pytest.raises(ValueError):
        h.eficiencia_over(500.0, 500.0, e_fino=0.9, e_grueso=0.1)
    with pytest.raises(ValueError):
        run(solidos_th_por_clase=np.array([1., 2.]))


def test_agua_infactible_umbral_exacto():
    need = run()["agua_over_th"]
    with pytest.raises(ValueError, match="agua infactible"):
        run(agua_alim_th=need * 0.99)
