"""Tests Ronda 3. Valores LITERALES calculados con script independiente (logaritmos) — ver Fase 2.
No validan el modelo contra el paper (sin ejemplo publicado verificable): detectan errores de implementación.
Las K y la Calibracion de estos tests son ARBITRARIAS y sólo ejercitan la mecánica de validación."""
import dataclasses
import math
import warnings

import pytest

from desaguado.externos import nageswararao as nr
from desaguado.externos.nageswararao import (Calibracion, Constantes, ErrorEntrada, Exponentes, Geometria, ResultadoNoFisico, entrada)
from desaguado.externos.nageswararao import nageswararao as nm

GEO = Geometria.desde_cm(25.0, 5.0, 7.5, 3.75, 40.0, 10.0)
K1 = Constantes(1.0, 1.0, 1.0)
P, RHO, CV = 100.0, 1.3, 0.10
LAM, H, D50C, QLMIN, RF = 0.2331949282620191, 31.365168979847873, 0.5475319217645533, 741.0444996655051, 0.006845466341306704
YP_X2 = 0.9294905393387949
TS = [20.0, 50.0, 100.0, 300.0, 800.0]       # µm
FR = [0.1, 0.2, 0.3, 0.25, 0.15]
KFIS = Constantes(183.0, 1.1, 40.0)          # arbitrarias; dan un balance físicamente plausible
CALIB = Calibracion("campaña de prueba (ficticia)", "29-12-26", "datos ficticios de test", 5,
                    {"Dc_m": (0.1, 0.6), "P_kpa": (40.0, 200.0), "cv": (0.05, 0.30)}, 0.1, 2.5, 0.0, Exponentes())


@pytest.fixture(autouse=True)
def _w():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        yield


def kcal(**kw):
    return dataclasses.replace(KFIS, calibracion=CALIB, **kw)


# ---------------------------------------------------------------- ecuaciones (literales)
def test_ecuaciones_literales():
    assert nr.hindered_settling(CV) == pytest.approx(LAM, rel=1e-12)
    assert nr.hindered_settling(0.0) == pytest.approx(1 / 8.05)
    assert nr.hindered_settling(CV, "richardson_zaki") == pytest.approx(0.9 ** 2.39)
    assert nm._H(P, RHO, 0.25) == pytest.approx(H, rel=1e-12)
    assert nr.d50c_um(GEO, P, RHO, CV, K1) == pytest.approx(D50C, rel=1e-9)
    assert nr.caudal_m3s(GEO, P, RHO, K1) * 60000 == pytest.approx(QLMIN, rel=1e-9)
    assert nr.recuperacion_agua(GEO, P, RHO, CV, K1) == pytest.approx(RF, rel=1e-9)
    assert nr.curva_reducida(200.0, 100.0, 2.5, 0.0) == pytest.approx(YP_X2, rel=1e-12)


def test_dimensionalidad_y_unidades():
    assert Geometria.desde_mm(250, 50, 75, 37.5, 400, 10) == GEO
    assert nm._H(2 * P, RHO, 0.5) == pytest.approx(nm._H(P, RHO, 0.25))
    g2 = Geometria.desde_cm(50, 10, 15, 7.5, 80, 10)
    assert nr.caudal_m3s(g2, P, RHO, K1) / nr.caudal_m3s(GEO, P, RHO, K1) == pytest.approx(2 ** 1.9, rel=1e-9)
    assert nr.d50c_m(GEO, P, RHO, CV, K1) == pytest.approx(D50C * 1e-6, rel=1e-9)
    assert nr.caudal_m3s(GEO, 4 * P, RHO, K1) / nr.caudal_m3s(GEO, P, RHO, K1) == pytest.approx(2.0)
    assert nr.presion_kpa(GEO, nr.caudal_m3s(GEO, P, RHO, K1), RHO, K1) == pytest.approx(P)
    assert entrada.psi_a_kpa(14.5037738) == pytest.approx(100.0, rel=1e-6)
    assert entrada.Ls_a_m3s(40) == 0.04 and entrada.m3h_a_m3s(3600) == 1.0 and entrada.lmin_a_m3s(60000) == 1.0
    assert entrada.th_a_kgs(36) == pytest.approx(10.0) and entrada.pct_a_frac(65) == 0.65
    with pytest.raises(ValueError):
        entrada.pct_a_frac(101)


@pytest.mark.parametrize("campo", [f.name for f in dataclasses.fields(Exponentes)])
def test_cada_exponente_se_detecta(campo):
    fam = {"d_": lambda e: nr.d50c_um(GEO, P, RHO, CV, dataclasses.replace(K1, exp=e)),
           "q_": lambda e: nr.caudal_m3s(GEO, P, RHO, dataclasses.replace(K1, exp=e)),
           "w_": lambda e: nr.recuperacion_agua(GEO, P, RHO, CV, dataclasses.replace(K1, exp=e)),
           "v_": lambda e: nr.recuperacion_pulpa(GEO, P, RHO, dataclasses.replace(K1, exp=e, K_V1=2.0))}[campo[:2]]
    base = Exponentes()
    assert fam(dataclasses.replace(base, **{campo: getattr(base, campo) + 0.05})) != pytest.approx(fam(base), rel=1e-4)


# ---------------------------------------------------------------- validaciones físicas de entrada
@pytest.mark.parametrize("kw", [
    dict(Dc=250.0), dict(Dc=0.0025),                                  # mm o cm tomados como m
    dict(Du=0.075), dict(Do=0.30), dict(Di=0.30),                     # Du==Do, Do>Dc, Di>=Dc
    dict(theta=0.0), dict(theta=500.0), dict(Lc=5.0),
    dict(Dc=float("nan")), dict(Do=float("inf")), dict(Du=-0.01)])
def test_geometria_invalida(kw):
    base = dict(Dc=0.25, Di=0.05, Do=0.075, Du=0.0375, Lc=0.40, theta=10.0)
    base.update(kw)
    with pytest.raises(ErrorEntrada):
        Geometria(**base)


def test_geometria_borde_Du_menor_que_Do():
    Geometria(0.25, 0.05, 0.075, 0.075 - 1e-6, 0.4, 10.0)
    with pytest.raises(ErrorEntrada):
        Geometria(0.25, 0.05, 0.075, 0.075, 0.4, 10.0)
    with pytest.raises(ErrorEntrada):
        Geometria(0.25, 0.05, 0.25, 0.0375, 0.4, 10.0)        # Do == Dc


@pytest.mark.parametrize("ks", [(0, 1, 1), (-1, 1, 1), (float("nan"), 1, 1), (1, float("inf"), 1), (1, 0, 1), (1, 1, 0)])
def test_K_invalidas(ks):
    with pytest.raises(ErrorEntrada):
        Constantes(*ks)


def test_cv_limite():
    nr.hindered_settling(0.999)
    for bad in (1.0, 1.5, -0.01, float("nan")):
        with pytest.raises(ErrorEntrada):
            nr.hindered_settling(bad)
    with pytest.raises(ErrorEntrada):
        nr.d50c_um(GEO, 0.0, RHO, CV, K1)                      # P=0
    with pytest.raises(ErrorEntrada):
        nr.densidad_pulpa(0.1, 2.7, 1.025, 1.6)                # rho_p inconsistente
    with pytest.raises(ErrorEntrada):
        nr.densidad_pulpa(0.1, 1.0, 1.025)


# ---------------------------------------------------------------- valido_absoluto DERIVADO
def test_valido_absoluto_derivado_no_declarable():
    with pytest.raises(TypeError):
        Constantes(1.5, 1.5, 1.5, calibrada=True)
    r = nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, KFIS)
    assert r.valido_absoluto is False and any("sin registro" in m for m in r.motivos_no_absoluto)


def test_calibracion_completa_habilita():
    r = nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, kcal())
    assert r.valido_absoluto is True and r.motivos_no_absoluto == []
    assert r.exponentes_en_conflicto is False          # resuelto por calibración (exponentes_calibrados == usados)
    assert "VÁLIDO COMO VALOR ABSOLUTO" in nr.banner(r)


@pytest.mark.parametrize("cambio,texto", [
    (dict(fecha="2026-12-29"), "fecha"), (dict(n_ensayos=2), "n_ensayos"), (dict(datos_planta=" "), "datos de planta"),
    (dict(fuente=""), "sin fuente"), (dict(rango_validez={"Dc_m": (0.1, 0.6)}), "rango"),
    (dict(rango_validez={"Dc_m": (0.6, 0.1), "P_kpa": (1, 2), "cv": (0, 1)}), "rango"),
    (dict(alfa_calibrado=None), "alfa no calibrado"), (dict(beta_calibrado=None), "beta no calibrado"),
    (dict(alfa_calibrado=3.0), "alfa usado distinto"),
    (dict(exponentes_calibrados=dataclasses.replace(Exponentes(), d_Du=-0.50)), "conflicto")])
def test_calibracion_incompleta_invalida(cambio, texto):
    k = dataclasses.replace(KFIS, calibracion=dataclasses.replace(CALIB, **cambio))
    r = nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, k)
    assert not r.valido_absoluto and any(texto in m for m in r.motivos_no_absoluto), r.motivos_no_absoluto


@pytest.mark.parametrize("P_, cv_, texto", [(300.0, 0.1, "P_kpa"), (20.0, 0.1, "P_kpa"), (100.0, 0.4, "cv")])
def test_fuera_de_rango_de_validez(P_, cv_, texto):
    r = nr.evaluar_ciclon(GEO, P_, cv_, 2.7, kcal())
    assert not r.valido_absoluto and any(texto in m and "rango de validez" in m for m in r.motivos_no_absoluto)
    gfuera = Geometria.desde_cm(70, 14, 21, 10, 100, 12)
    r2 = nr.evaluar_ciclon(gfuera, 100.0, 0.1, 2.7, kcal())
    assert any("Dc_m" in m for m in r2.motivos_no_absoluto)


def test_K_igual_1_nunca_absoluto_aun_con_calibracion():
    for k in (dataclasses.replace(kcal(), K_D0=1.0), dataclasses.replace(kcal(), K_Q0=1.0), dataclasses.replace(kcal(), K_W0=1.0)):
        r = nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, k)
        assert not r.valido_absoluto and any("placeholder" in m for m in r.motivos_no_absoluto)
    assert nr.constantes_placeholder().es_placeholder
    with pytest.warns(UserWarning):
        warnings.simplefilter("always")
        nr.constantes_placeholder()


def test_beta_positivo_bloqueado_y_con_bandera():
    with pytest.raises(ErrorEntrada):
        nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, kcal(), beta=0.3)
    with pytest.raises(ErrorEntrada):
        nr.curva_real(100.0, 100.0, 2.5, 0.3, 0.2)
    r = nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, kcal(), beta=0.3, permitir_beta_positivo=True)
    assert r.beta_no_verificado and not r.valido_absoluto and r.advertencias
    assert "BETA>0" in nr.banner(r)


# ---------------------------------------------------------------- exponentes: bandera y valor real
def test_exponentes_bandera_valor_real():
    a = nr.analizar_exponentes(Exponentes())
    assert a.en_conflicto and any("d_Du=-0.47" in d and "valor por defecto" in d for d in a.detalle)
    a2 = nr.analizar_exponentes(dataclasses.replace(Exponentes(), d_Du=-0.50))
    assert any("d_Du=-0.5" in d and "alternativa documentada" in d for d in a2.detalle)
    a3 = nr.analizar_exponentes(dataclasses.replace(Exponentes(), d_Du=5.0))
    assert a3.en_conflicto and any("d_Du=5.0" in f and "NO aparece" in f for f in a3.fuera_de_fuentes)
    a4 = nr.analizar_exponentes(dataclasses.replace(Exponentes(), d_Do=0.9))
    assert any("d_Do=0.9" in f for f in a4.fuera_de_fuentes)
    e = dataclasses.replace(Exponentes(), d_Du=-0.50)
    assert not nr.analizar_exponentes(e, e).en_conflicto


def test_bandera_no_depende_de_warnings():
    warnings.simplefilter("ignore")
    r = nr.evaluar_ciclon(GEO, 100.0, 0.1, 2.7, KFIS)
    assert r.exponentes_en_conflicto is True and "EXPONENTES EN CONFLICTO" in nr.banner(r)
    b = nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, KFIS, 4, TS, FR)
    assert b.resultado.exponentes_en_conflicto and "EXPONENTES EN CONFLICTO" in nr.banner(b)
    assert any("d_Du" in d for d in r.exponentes_detalle)


# ---------------------------------------------------------------- Rf una sola vez, curva y recortes
def test_Rf_se_aplica_una_vez():
    d50 = 100.0
    assert nr.curva_real(0.0, d50, 2.5, 0.0, 0.3) == pytest.approx(0.3, abs=1e-12)
    assert nr.curva_real(d50, d50, 2.5, 0.0, 0.3) == pytest.approx(0.3 + 0.7 * 0.5, abs=1e-12)      # (1+Rf)/2
    assert nr.curva_real(1e5, d50, 2.5, 0.0, 0.3) == pytest.approx(1.0)
    # forma 1−(1−Rf)·A(x): idéntica (misma curva, una sola aplicación)
    a = nm._A(2.0, 2.5, 0.0, 1.0)
    assert nr.curva_real(2 * d50, d50, 2.5, 0.0, 0.3) == pytest.approx(1 - 0.7 * a, abs=1e-12)
    assert nr.curva_reducida(d50, d50, 2.5, 0.0) == pytest.approx(0.5)


def test_balance_usa_curva_real_sin_reaplicar_Rf():
    b = nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, KFIS, 4, TS, FR)
    r = b.resultado
    esperado = sum(b.solidos_alim_kgs * f * nr.curva_real(d, r.d50c_um, 2.5, 0.0, r.Rf) for d, f in zip(TS, FR))
    assert b.solidos_uf_kgs == pytest.approx(esperado, rel=1e-12)
    assert b.solidos_uf_kgs + b.solidos_of_kgs == pytest.approx(b.solidos_alim_kgs)
    assert b.agua_uf_kgs + b.agua_of_kgs == pytest.approx(4 * r.Q_m3s * 0.9 * 1025.0)
    assert b.solidos_alim_kgs == pytest.approx(4 * r.Q_m3s * 0.1 * 2700.0)
    with pytest.raises(ErrorEntrada):
        nr.reparto_solidos([0.5, 1.2], [1.0, 1.0])            # y fuera de [0,1] no se acepta ni se recorta


def test_curva_beta0_nunca_requiere_recorte():
    for a in (0.5, 2.5, 10.0, 700.0):
        for x in (0.0, 1e-9, 0.01, 0.5, 1.0, 2.0, 10.0, 1e6):
            y = nr.curva_reducida(x * 100.0, 100.0, a, 0.0)
            assert 0.0 <= y <= 1.0
    for bad in (0.0, 701.0, float("nan")):
        with pytest.raises(ErrorEntrada):
            nr.curva_reducida(100.0, 100.0, bad, 0.0)


def test_beta_positivo_reducida_negativa_y_real_recortada_una_vez():
    raw = nr.curva_reducida(5.0, 100.0, 2.5, 0.5, permitir_beta_positivo=True)
    assert raw < 0                                              # sin recorte en la reducida
    y = nr.curva_real(5.0, 100.0, 2.5, 0.5, 0.0, permitir_beta_positivo=True)
    assert y == 0.0                                             # recortada una sola vez en la real
    y2 = nr.curva_real(5.0, 100.0, 2.5, 0.5, 0.2, permitir_beta_positivo=True)
    assert y2 == pytest.approx(max(0.0, 0.2 + 0.8 * raw))
    with pytest.raises(ErrorEntrada):
        nr.curva_real(100.0, 100.0, 2.5, 20.0, 0.1, permitir_beta_positivo=True)   # beta > BETA_MAX


# ---------------------------------------------------------------- no físico
def test_placeholder_da_resultado_no_fisico_y_falla():
    with pytest.raises(ResultadoNoFisico):
        nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, K1, 4, TS, FR)
    b = nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, K1, 4, TS, FR, permitir_no_fisico=True)
    assert not b.valido_fisico and not b.valido_absoluto and b.motivos_no_fisico
    assert "NO FÍSICO" in nr.banner(b)


def test_balance_fisico_y_aviso_roping():
    b = nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, KFIS, 4, TS, FR)
    assert b.valido_fisico and not b.valido_absoluto            # sin calibración
    assert 0 < b.cv_uf < nm.CV_UF_AVISO and 0 < b.cw_uf < 1
    bk = nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, kcal(), 4, TS, FR)
    assert bk.valido_absoluto                                   # calibración completa de test + físico


def test_umbral_Rf_mayor_que_1():
    # K calculado a partir del propio Rf del modelo con Cv=0,1 (rho_p derivado)
    rf0 = nr.recuperacion_agua(GEO, P, 0.1 * 2.7 + 0.9 * 1.025, 0.1, K1)
    nr.evaluar_ciclon(GEO, P, 0.1, 2.7, dataclasses.replace(K1, K_W0=(1 / rf0) * (1 - 1e-6)))
    with pytest.raises(ResultadoNoFisico):
        nr.evaluar_ciclon(GEO, P, 0.1, 2.7, dataclasses.replace(K1, K_W0=(1 / rf0) * (1 + 1e-6)))


def test_validaciones_de_balance():
    for kw in (dict(n_ciclones=0), dict(n_ciclones=2.5), dict(tamanos_um=[]), dict(frac_masa_alim=[0.5] * 5),
               dict(tamanos_um=[-100.0] * 5), dict(frac_masa_alim=[-0.1, 0.3, 0.3, 0.3, 0.2])):
        a = dict(n_ciclones=4, tamanos_um=TS, frac_masa_alim=FR)
        a.update(kw)
        with pytest.raises(ErrorEntrada):
            nr.balance_ciclon(GEO, 100.0, 0.1, 2.7, KFIS, **a)


# ---------------------------------------------------------------- dimensionamiento
@pytest.mark.parametrize("n_op,res,esperado", [(6, 0.20, 8), (10, 0.20, 12), (5, 0.25, 7), (20, 0.20, 24), (1, 0.20, 2), (3, 0.0, 3)])
def test_reserva_porcentual(n_op, res, esperado):
    q = nr.caudal_m3s(GEO, 100.0, 1.3, KFIS)
    d = nr.dimensionar_n_ciclones(GEO, q * (n_op - 0.5), 100.0, 1.3, KFIS, res)
    assert d.n_operando == n_op and d.n_instalado == esperado


def test_dimensionar_errores_controlados_y_avisos():
    q = nr.caudal_m3s(GEO, 100.0, 1.3, KFIS)
    for Q in (0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ErrorEntrada):
            nr.dimensionar_n_ciclones(GEO, Q, 100.0, 1.3, KFIS)
    with pytest.raises(ErrorEntrada):
        nr.dimensionar_n_ciclones(GEO, q, 0.0, 1.3, KFIS)
    for r in (-0.1, 1.5, float("nan"), True):
        with pytest.raises(ErrorEntrada):
            nr.dimensionar_n_ciclones(GEO, q, 100.0, 1.3, KFIS, r)
    with pytest.raises(ErrorEntrada):
        dataclasses.replace(KFIS, K_Q0=0.0)
    assert nr.dimensionar_n_ciclones(GEO, q * 3.2, 100.0, 1.3, KFIS, 0.10).advertencias
    assert not nr.dimensionar_n_ciclones(GEO, q * 3.2, 100.0, 1.3, KFIS, 0.22).advertencias
    d = nr.dimensionar_n_ciclones(GEO, 1e-9, 100.0, 1.3, KFIS)
    assert d.n_operando == 1 and d.n_instalado == 2


def test_adaptador_hook():
    from desaguado.externos.nageswararao.adaptador import entrada_biblioteca
    e = entrada_biblioteca("NR", "G25", GEO, kcal())
    assert e["Dc_cm"] == pytest.approx(25.0) and e["estado"] == "P"
    qLs = 1000 * nr.caudal_m3s(GEO, 100.0, 0.1 * 2.7 + 0.9 * 1.025, kcal())
    dP, d50, rf = e["calc_fn"](qLs, 10.0, 2.7, 1.025)
    assert dP == pytest.approx(100.0) and d50 == pytest.approx(nr.d50c_um(GEO, 100.0, 0.1 * 2.7 + 0.9 * 1.025, 0.1, kcal()))
    v = e["validez_fn"](qLs, 10.0, 2.7, 1.025)
    assert v["valido_absoluto"] is True and v["aplicable"]
    e2 = entrada_biblioteca("NR", "G25", GEO, KFIS)
    assert e2["estado"] == "S" and e2["validez_fn"](qLs, 10.0, 2.7, 1.025)["valido_absoluto"] is False
    assert e2["calc_fn"](qLs, 150.0, 2.7, 1.025) is None        # entrada absurda: no aplicable, no excepción
