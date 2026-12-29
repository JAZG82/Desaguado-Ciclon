"""Tests de la curva de partición y de las formas Lynch-Rao NO VERIFICADAS (bloqueadas)."""
import sys, pathlib
import numpy as np, pytest
from desaguado.externos.lynchrao.lynch_rao import *
from desaguado.externos.lynchrao.unidades import Presion, Longitud, Fraccion


@pytest.mark.parametrize("alfa", [2.0, 3.9, 12.0])
def test_punto_de_corte_es_050(alfa):
    assert particion_reducida(100.0, 100.0, alfa) == pytest.approx(0.5)


def test_limites_y_estabilidad_numerica():
    assert particion_reducida(0.0, 100, 3.9) == pytest.approx(0.0)
    assert particion_reducida(1e9, 100, 3.9) == pytest.approx(1.0)


def test_valor_conocido_independiente():
    # (e^(2.5*2)-1)/(e^(2.5*2)+e^2.5-2) = 0.9294905393 (calculado a mano con logaritmos)
    assert particion_reducida(200.0, 100.0, 2.5) == pytest.approx(0.9294905393, rel=1e-9)


def test_monotona_y_nitidez():
    y = particion_reducida(np.logspace(1, 3, 50), 100, 3.9)
    assert np.all(np.diff(y) > 0)
    assert particion_reducida(150, 100, 12) > particion_reducida(150, 100, 2)


def test_bypass_y_balance_masa():
    assert particion_real(0.0, 100, 3.9, 0.2) == pytest.approx(0.2)
    uf, of = balance_tamano(np.array([10., 20., 30.]), particion_real([50, 100, 200], 100, 3.9, 0.1))
    assert (uf + of).sum() == pytest.approx(60.0)


def test_recuperar_d50c():
    d = np.logspace(1, 3, 400)
    assert d50c_desde_curva(d, particion_reducida(d, 137.0, 3.9)) == pytest.approx(137.0, rel=1e-3)


def test_valores_invalidos():
    with pytest.raises(ValueError):
        particion_reducida(100, -1, 3)
    with pytest.raises(ValueError):
        particion_real(100, 100, 3, 1.0)


def test_formas_no_verificadas_bloqueadas_y_exigen_unidades():
    P, VF, PSF = Presion(10, "psi"), Longitud(5, "in"), Fraccion(40, "pct")
    with pytest.raises(RuntimeError):
        capacidad(P, VF, PSF, 1, 0.5, 1, 0.125)
    with pytest.raises(TypeError):
        capacidad(10.0, VF, PSF, 1, 0.5, 1, 0.125, permitir_no_verificado=True)   # float desnudo
    with pytest.raises(TypeError):
        capacidad(P, 5.0, PSF, 1, 0.5, 1, 0.125, permitir_no_verificado=True)
    q_psi = capacidad(Presion(40, "psi"), VF, PSF, 1, 0.5, 1, 0.125, permitir_no_verificado=True)
    q_kpa = capacidad(Presion(40, "kPa"), VF, PSF, 1, 0.5, 1, 0.125, permitir_no_verificado=True)
    assert q_psi / q_kpa == pytest.approx((40 / (40 / 6.894757293168)) ** 0.5, rel=1e-9)  # no se confunden
    # 5 pulgadas == 127 mm: misma respuesta
    assert capacidad(P, Longitud(127, "mm"), PSF, 1, 0.5, 1, 0.125, permitir_no_verificado=True) == pytest.approx(
        capacidad(P, Longitud(5, "in"), PSF, 1, 0.5, 1, 0.125, permitir_no_verificado=True))
