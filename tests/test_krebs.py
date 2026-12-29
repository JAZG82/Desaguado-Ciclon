"""Pruebas del método Krebs. Ejemplo resuelto: Arterburn, 'The Sizing and Selection of Hydrocyclones'
(911metallurgist.com/blog/wp-content/uploads/2015/10/SIZING-AND-SELECTION-OF-HYDROCYCLONES.pdf),
circuito de molienda primaria barras/bolas. C1, C2, C3 del libro vienen de gráficos: tolerancia de lectura."""
import math

import pytest

from desaguado import krebs as k

TH_O, CW_O, SG_S, CC, CW_U = 250.0, 40.0, 2.9, 225.0, 75.0


def test_balance_ejemplo_arterburn():
    b = k.balance_bateria(TH_O, CW_O, SG_S, CC, CW_U)
    assert b["m_f"] == pytest.approx(1374, abs=1)
    assert b["cw_f"] == pytest.approx(59.1, abs=0.05)
    assert b["cv_f"] == pytest.approx(33.2, abs=0.15)
    assert b["rho_f"] == pytest.approx(1.632, abs=0.002)
    assert b["q_f"] == pytest.approx(234, abs=1)
    assert b["q_u"] == pytest.approx(106, abs=1)


def test_tabla1_y_d50c_requerido():
    assert k.multiplicador_tabla1(60) == 2.08
    assert k.d50c_requerido(74, 60) == pytest.approx(154, abs=0.5)
    assert k.d50c_requerido(149, 80) == pytest.approx(186, abs=0.5)


def test_tabla1_monotona_y_rango():
    ms = [k.multiplicador_tabla1(50 + i * 0.5) for i in range(98)]
    assert all(a > b for a, b in zip(ms, ms[1:], strict=False))
    for malo in (49.9, 98.9, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            k.multiplicador_tabla1(malo)


def test_factores_ejemplo():
    assert k.c1_concentracion(33.2) == pytest.approx(4.09, abs=0.01)
    assert k.c2_presion(50) == pytest.approx(1.1, abs=0.01)
    assert k.c3_gravedad(2.9) == pytest.approx(0.93, abs=0.005)


def test_condiciones_base():
    assert k.c3_gravedad(2.65, 1.0) == pytest.approx(1.0)
    assert k.c1_concentracion(0) == pytest.approx(1.0)
    assert k.c2_presion(69) == pytest.approx(0.99, abs=0.02)
    assert k.d50c_base(25.4) == pytest.approx(24, abs=0.5)


def test_dimensionamiento_ejemplo():
    b = k.balance_bateria(TH_O, CW_O, SG_S, CC, CW_U)
    r = k.dimensionar(74, 60, b["cv_f"], 50, SG_S, b["q_f"], b["q_u"], q_por_ciclon_Ls=40.0, diametros_cm=[40, 51, 61])
    assert r["d50c_req_um"] == pytest.approx(154, abs=0.5)
    assert r["d50c_base_um"] == pytest.approx(37, abs=0.8)
    # el libro lee 51 cm (20 pulg) del gráfico Fig. 5; la Eq. 3 da ~49 cm: redondeo a tamaño comercial
    assert r["Dc_teorico_cm"] == pytest.approx(49, abs=1.5)
    assert r["seleccion"]["superior"]["Dc_cm"] == 51
    assert r["n_operando"] == 6
    assert r["q_under_por_ciclon_Ls"] == pytest.approx(18, abs=0.5)
    assert r["avisos"] == []


def test_ida_y_vuelta():
    for d in (5, 25.4, 51, 100):
        assert k.diametro_desde_d50c_base(k.d50c_base(d)) == pytest.approx(d)
    assert k.cw_desde_cv(k.cv_desde_cw(65, 2.9, 1.025), 2.9, 1.025) == pytest.approx(65)


def test_rechazos():
    for f, a in ((k.c1_concentracion, (53,)), (k.c1_concentracion, (60,)), (k.c2_presion, (0,)),
                 (k.c3_gravedad, (1.0, 1.025)), (k.d50c_base, (float("nan"),)), (k.d50c_base, (True,))):
        with pytest.raises(ValueError):
            f(*a)


def test_avisos_fuera_de_rango():
    r = k.dimensionar(74, 60, 33.2, 20, 2.9, 234, 106, 40.0)
    assert any("dP" in a for a in r["avisos"])
    assert k.verificar_operacion(51, 30.0, modo="primaria")
    assert k.verificar_operacion(51, 51.0, apex_cm=9.5, vortex_cm=18, modo="primaria") == []
    assert k.verificar_operacion(51, 51.0, apex_cm=2.0, modo="primaria")


def test_objetivo_relave_65():
    assert k.verificar_objetivo_relave(65.0)["cumple"]
    assert not k.verificar_objetivo_relave(64.9)["cumple"]
    # el underflow de 50-53 % vol de Arterburn (sólido SG 2,9) equivale a >= 74 % en peso: el 65 % no es limitante por ese criterio
    assert k.cw_desde_cv(50, 2.9) > 74


def test_c3_agua_de_mar_direccion():
    assert k.c3_gravedad(2.9, 1.025) > k.c3_gravedad(2.9, 1.0)  # líquido más denso -> menor diferencia de densidad -> C3 mayor


def test_plitt_referencial_orden_de_magnitud():
    Dc = 51.0
    q = k.caudal_plitt_referencial(50, Dc, 0.2 * Dc, 0.3 * Dc, 0.15 * Dc, 1.5 * Dc, 33.2)
    assert 10 < q < 60 and not math.isnan(q)
