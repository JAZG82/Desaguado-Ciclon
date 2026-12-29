import sys, pathlib
import pytest
from desaguado.externos.lynchrao.unidades import Presion, Longitud, Caudal, Fraccion, exigir
from desaguado.externos.lynchrao import balance as bal


def test_sin_unidad_por_defecto():
    with pytest.raises(TypeError):
        Presion(40)
    with pytest.raises(ValueError):
        Presion(40, "kpa")          # mayúsculas importan: unidad desconocida
    with pytest.raises(ValueError):
        Longitud(5, "")


def test_conversiones_con_valores_de_referencia():
    assert Presion(10, "psi").kPa == pytest.approx(68.9476, rel=1e-5)   # 1 psi = 6,894757 kPa
    assert Presion(100, "kPa").psi == pytest.approx(14.5038, rel=1e-4)
    assert Presion(1, "bar").kPa == pytest.approx(100.0)
    assert Longitud(26, "in").mm == pytest.approx(660.4)
    assert Longitud(250, "mm").cm == pytest.approx(25.0)
    assert Caudal(3.6, "m3/h").Ls == pytest.approx(1.0)
    assert Caudal(1, "m3/s").m3h == pytest.approx(3600.0)
    assert Caudal(60, "L/min").Ls == pytest.approx(1.0)
    assert Caudal(1000, "gpm").m3h == pytest.approx(227.1247, rel=1e-5)   # 1 gpm US = 3,785412 L/min


def test_kpa_psi_y_mm_in_no_se_confunden():
    assert Presion(40, "psi").kPa != pytest.approx(Presion(40, "kPa").kPa)       # 275,8 vs 40
    assert Longitud(25, "in").mm != pytest.approx(Longitud(25, "mm").mm)         # 635 vs 25


def test_fraccion_detecta_porcentaje_declarado_como_fraccion():
    assert Fraccion(65, "pct").frac == pytest.approx(0.65)
    with pytest.raises(ValueError):
        Fraccion(65, "frac")


def test_valores_invalidos():
    for f in (lambda: Presion(float("nan"), "kPa"), lambda: Presion(-1, "kPa"), lambda: Longitud(0, "mm"),
              lambda: Caudal(-1, "m3/h"), lambda: Presion(True, "kPa")):
        with pytest.raises(ValueError):
            f()


def test_balance_rechaza_floats_desnudos():
    with pytest.raises(TypeError):
        bal.balance_global(100, 50, 80, 66.7, 20, 25)
    with pytest.raises(TypeError):
        exigir(5.0, Longitud, "x")


def test_balance_global_cierra_y_detecta_error():
    F = lambda v: Fraccion(v, "pct")
    # alimentación 100 t/h al 50 %: agua 100. Over 80 t/h al 66,67 %: agua 40. OF2 20 t/h al 25 %: agua 60.
    assert bal.balance_global(100, F(50), 80, F(200 / 3), 20, F(25))["cierra"]
    assert not bal.balance_global(100, F(50), 80, F(200 / 3), 20, F(30))["cierra"]
    assert bal.agua_para_cw_of2_minimo(100, F(50), 80, F(200 / 3)) == pytest.approx(60)
    with pytest.raises(ValueError):
        bal.agua_para_cw_of2_minimo(100, F(90), 80, F(50))
