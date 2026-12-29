"""Ronda 3: tests que matan los mutantes señalados por Bond + validaciones, iteración, errores controlados, banner, harnero, capacidad."""
import math

import pytest

from desaguado import circuito as c
from desaguado import contrato_unidades as cu
from desaguado import dimensionamiento as dm
from tests.test_dimensionamiento import lib, tabla  # noqa: E402


def libesc(*dcs, **kw):
    """Fixtures con capacidad proporcional a Dc² (0,0154 L/s/cm² a 50 kPa, como el ejemplo de Arterburn). NO son datos de fabricante."""
    return [lib(d, modelo=f"F{d:g}", capacidad=tabla(0.0154 * d * d), **kw) for d in dcs]


BIB = libesc(15.0, 20.0, 25.0, 30.0, 40.0, 51.0, 61.0)


def caso(**kw):
    base = {"solidos_th": 100.0, "cw_alim_pct": 50.0, "rho_s": 2.7, "rho_l": 1.025,
            "granulometria": {"tamanos_um": [500.0, 100.0, 10.0], "pct": [30.0, 40.0, 30.0]},
            "harnero": {"e": [0.9, 0.2, 0.1]}, "cw_over_pct": 65.0,
            "bateria1": {"rf": 0.2, "m": 2.0, "bypass": 0.0}, "bateria2": {"rf": 0.2, "m": 2.0, "bypass": 0.0}}
    base.update(kw)
    return c.completar_caso(base)[0]


# ---- mutantes de Bond ----
def test_forma_de_la_curva_rr_valores_literales():
    # y' = 1 - exp(-ln2 x^m); en x=2: m=1 -> 0,75 ; m=2 -> 1-2^-4 ; m=3 -> 1-2^-8
    assert c.particion_rr(100.0, 50.0, 1.0, 0.0) == pytest.approx(0.75, abs=1e-5)
    assert c.particion_rr(100.0, 50.0, 2.0, 0.0) == pytest.approx(0.9375, abs=1e-5)
    assert c.particion_rr(100.0, 50.0, 3.0, 0.0) == pytest.approx(0.99609375, abs=1e-5)
    assert c.particion_rr(25.0, 50.0, 2.0, 0.0) == pytest.approx(1 - 2 ** -0.25, abs=1e-5)


def test_caudal_usa_rho_l_y_convierte_a_Ls():
    cr = c.resolver_circuito(caso(), 80.0, 30.0)["corrientes"]["F"]
    q_m3h = 50.0 / 2.7 + 50.0 / 1.025            # 100 t/h sólidos al 50 %: 50 t/h de sólidos (la mitad de la pulpa)... ver abajo
    # F: 100 t/h de sólidos con cw 50 % -> 100 t/h de agua
    q_m3h = 100.0 / 2.7 + 100.0 / 1.025
    assert cr["q_m3h"] == pytest.approx(q_m3h, rel=1e-12) and q_m3h == pytest.approx(134.598, abs=0.001)
    assert cr["q_Ls"] == pytest.approx(37.388, abs=0.001)          # /3,6 y no /3,0
    assert cr["cv_pct"] == pytest.approx(100 * (100 / 2.7) / q_m3h, rel=1e-12)
    assert cr["rho_t_m3"] == pytest.approx(200.0 / q_m3h, rel=1e-12)


def test_cumple_65_depende_de_la_entrada_y_declara_que_es_entrada():
    ok = c.resolver_circuito(caso(cw_over_pct=65.0), 80, 30)
    mal = c.resolver_circuito(caso(cw_over_pct=60.0), 80, 30)
    assert ok["cumple_65_over"] is True and mal["cumple_65_over"] is False
    assert ok["cw_over_es_entrada"] is True and "ENTRADA" in ok["nota_65"] and "NO un resultado" in ok["nota_65"]
    assert mal["margen_65_pts"] == pytest.approx(-5.0) and ok["margen_65_pts"] == pytest.approx(0.0, abs=1e-9)


def test_limite_de_agua_del_over_es_exacto():
    base = c.resolver_circuito(caso(), 80, 30)["corrientes"]
    sOV, wF = base["OV"]["s_th"], base["F"]["w_th"]
    cw_justo_dentro = 100 * sOV / (sOV + 0.99 * wF)
    cw_justo_fuera = 100 * sOV / (sOV + 1.01 * wF)
    c.resolver_circuito(caso(cw_over_pct=cw_justo_dentro), 80, 30)
    with pytest.raises(c.ErrorDeDiseno, match="Infactible"):
        c.resolver_circuito(caso(cw_over_pct=cw_justo_fuera), 80, 30)


def test_aviso_cv_underflow_dudoso_solo_sobre_60_pct():
    denso = c.resolver_circuito(caso(bateria1={"rf": 0.02, "m": 2.0, "bypass": 0.0}), 200.0, 30)
    assert denso["corrientes"]["UF1"]["cv_pct"] > c.CV_UF_DUDOSO
    assert any("UF1" in a and "sólidos en volumen" in a for a in denso["avisos"])
    diluido = c.resolver_circuito(caso(bateria1={"rf": 0.6, "m": 2.0, "bypass": 0.0}), 200.0, 30)
    assert diluido["corrientes"]["UF1"]["cv_pct"] < c.CV_UF_DUDOSO
    assert not any("UF1" in a and "sólidos en volumen" in a for a in diluido["avisos"])


def test_cortes_reales_se_usan_en_su_bateria():
    r = dm.disenar_circuito({}, 150.0, 60.0, BIB, tolerancia=0.9, con_sensibilidad=False, dP_rango=(30.0, 90.0))
    assert r["ok"] and r["completo"]
    b1, b2 = r["baterias"]["bateria1"]["candidatos"][0], r["baterias"]["bateria2"]["candidatos"][0]
    assert b1["d50c_real_um"] != pytest.approx(b2["d50c_real_um"], rel=0.01)
    sol = r["solucion"]
    assert sol["cortes_um"] == pytest.approx((b1["d50c_real_um"], b2["d50c_real_um"]), rel=1e-5)    # no intercambiados, ni los pedidos
    assert sol["cortes_um"][0] != pytest.approx(150.0, rel=1e-3)
    d = r["caso"]["granulometria"]["tamanos_um"]
    m1, by1 = r["caso"]["bateria1"]["m"], r["caso"]["bateria1"]["rf"]
    assert sol["y1_i"] == pytest.approx([c.particion_rr(x, sol["cortes_um"][0], m1, by1) for x in d])


# ---- convención única del harnero ----
def test_harnero_convencion_e_i():
    cs = c.completar_caso({})[0]
    h = cs["harnero"]
    assert (h["apertura_um"], h["e_fino"], h["e_grueso"], h["alfa"]) == (500.0, 0.05, 0.95, 4.0) and h["d50_um"] is None
    assert cs["cw_over_pct"] == 65.0
    e = c.particion_harnero({**cs, "granulometria": {"tamanos_um": [500.0], "pct": [100.0]}})
    assert e[0] == pytest.approx(0.05 + 0.90 * 0.5)                       # en d = d50 la curva de Lynch vale 0,5
    e = c.particion_harnero({**cs, "granulometria": {"tamanos_um": [1e-6, 1e6], "pct": [50.0, 50.0]}})
    assert e[0] == pytest.approx(0.05, abs=1e-6) and e[1] == pytest.approx(0.95)
    cs2 = {**cs, "harnero": {**h, "d50_um": 250.0}, "granulometria": {"tamanos_um": [250.0], "pct": [100.0]}}
    assert c.particion_harnero(cs2)[0] == pytest.approx(0.5)                # d50 explícito manda sobre la abertura
    x = 0.8
    esperado = (math.exp(4 * x) - 1) / (math.exp(4 * x) + math.exp(4) - 2)
    assert c.particion_lynch(x, 4.0) == pytest.approx(esperado) and c.particion_lynch(1.0, 7.0) == pytest.approx(0.5)
    assert c.particion_lynch(1e4, 4.0) == 1.0 and c.particion_lynch(1.0, 1e4) == 1.0


def test_harnero_validaciones():
    with pytest.raises(c.ErrorDeDiseno):
        c.completar_caso({"harnero": {"apertura_um": 500, "e_fino": 0.9, "e_grueso": 0.5, "alfa": 4}})
    with pytest.raises(c.ErrorDeDiseno):
        c.completar_caso({"harnero": {"apertura_um": -5, "e_fino": 0.1, "e_grueso": 0.9, "alfa": 4}})
    imputados = c.completar_caso({})[1].supuestos()
    for kx in ("harnero.apertura_um", "harnero.d50_um", "harnero.alfa", "harnero.e_fino", "harnero.e_grueso", "curvas_calibradas"):
        assert kx in imputados


def test_sensibilidad_a_la_apertura_cambia_el_resultado_y_se_imprime():
    r = dm.disenar_circuito({}, 150.0, 60.0, BIB, tolerancia=0.9, dP_rango=(30.0, 90.0))
    filas = r["sensibilidad"]["filas"]
    assert [f["apertura_um"] for f in filas] == list(dm.APERTURAS_SENS)
    cc = [f["cc1_pct"] for f in filas if f["ok"]]
    assert len(cc) >= 3 and max(cc) > 1.5 * min(cc)          # la abertura mueve fuertemente la carga circulante
    txt = dm.informe(r)
    assert "SENSIBILIDAD A LA ABERTURA" in txt and "CC UF1" in txt
    # la fila de 500 µm coincide con el diseño base (abertura por defecto 500)
    f500 = next(f for f in filas if f["apertura_um"] == 500.0)
    assert f500["cc1_pct"] == pytest.approx(r["solucion"]["carga_circulante_UF1_pct"], rel=1e-9)
    # con e_i explícitos no aplica
    r2 = dm.disenar_circuito({"harnero": {"e": [0.5] * 13}}, 150.0, 60.0, BIB, tolerancia=0.9)
    assert r2["sensibilidad"]["filas"] == [] and "no aplica" in r2["sensibilidad"]["nota"]


# ---- validación de la biblioteca ----
def prop(entrada, **kw):
    return dm.proponer_bateria(154.0, 234.0, 33.2, 2.9, 1.0, [entrada], tolerancia=0.2, **kw)


@pytest.mark.parametrize("cambio,texto", [
    ({"Dc_cm": 0.5}, "Dc_cm"), ({"Dc_cm": 500.0}, "Dc_cm"), ({"Dc_cm": float("nan")}, "Dc_cm"), ({"Dc_cm": "51"}, "Dc_cm"),
    ({"factor_geom": 0.1}, "factor_geom"), ({"factor_geom": 20.6}, "factor_geom"),
    ({"estado": "Verificado"}, "estado"), ({"estado": None}, "estado"),
    ({"estado": "V", "fuente": ""}, "fuente"), ({"estado": "P", "fuente": "   "}, "fuente"),
    ({"capacidad": [{"dP_kPa": 50, "Q_Ls": 40}]}, ">= 2 puntos"),
    ({"capacidad": [{"dP_kPa": 50, "Q_Ls": 40}, {"dP_kPa": 40, "Q_Ls": 45}]}, "crecientes"),
    ({"capacidad": [{"dP_kPa": -5, "Q_Ls": 40}, {"dP_kPa": 40, "Q_Ls": 45}]}, "positivos"),
    ({"capacidad": [{"dP_kPa": 50}]}, "mal formados"),
])
def test_biblioteca_rechaza_entradas_malas(cambio, texto):
    r = prop(lib(51.0, **cambio))
    assert not r["candidatos"] and r["rechazadas"] and texto in r["rechazadas"][0][1]


def test_biblioteca_rechaza_tabla_incoherente_con_el_diametro():
    # 40 L/s a 50 kPa con un ciclón de 0,5 cm: imposible (como el caso 'Dc 0,5 con factor compensado' que detectó Bond)
    r = prop(lib(2.5, capacidad=tabla_x()))
    assert any("incoherente con el diámetro" in m for _, m in r["rechazadas"])
    r = prop(lib(51.0, capacidad=[{"dP_kPa": 50, "Q_Ls": 0.5}, {"dP_kPa": 70, "Q_Ls": 0.6}]))
    assert any("incoherente" in m for _, m in r["rechazadas"])
    assert not prop(lib(51.0))["rechazadas"]               # la del ejemplo de Arterburn sí es coherente


def tabla_x():
    return [{"dP_kPa": 30.0, "Q_Ls": 31.0}, {"dP_kPa": 70.0, "Q_Ls": 47.3}]


@pytest.mark.parametrize("kw", [{"reserva": -0.1}, {"reserva": 1.5}, {"tolerancia": 0.0}, {"tolerancia": 100.0}, {"n_max": 0},
                                 {"n_max": 10_000}, {"dP_rango": (70, 40)}])
def test_parametros_absurdos_dan_error_controlado(kw):
    with pytest.raises(c.ErrorDeDiseno):
        dm.proponer_bateria(154.0, 234.0, 33.2, 2.9, 1.0, [lib(51.0)], **kw)


def test_entradas_absurdas_de_caudal_densidad_y_cv():
    for a in ((0, 234, 33.2, 2.9, 1.0), (154, -1, 33.2, 2.9, 1.0), (154, 234, 53.0, 2.9, 1.0), (154, 234, 60.0, 2.9, 1.0),
              (154, 234, 33.2, 0.9, 1.0), (154, 234, float("nan"), 2.9, 1.0), (154, 234, -1.0, 2.9, 1.0)):
        with pytest.raises(c.ErrorDeDiseno):
            dm.proponer_bateria(*a, [])


# ---- ruta de capacidad sin curva ----
def test_un_punto_sin_escalado_solo_a_presion_de_cotizacion():
    e = {"marca": "COT", "modelo": "P1", "Dc_cm": 51.0, "capacidad_puntual": {"dP_kPa": 50.0, "Q_Ls": 40.0}, "estado": "S", "fuente": "cotización"}
    r = dm.proponer_bateria(154.0, 240.0, 33.2, 2.9, 1.0, [e], tolerancia=0.2)          # 240/6 = 40 L/s exactos
    assert [x["n_operando"] for x in r["candidatos"]] == [6] and r["candidatos"][0]["dP_kPa"] == 50.0
    assert "un punto" in r["candidatos"][0]["nota"]
    r = dm.proponer_bateria(154.0, 234.0, 33.2, 2.9, 1.0, [e], tolerancia=0.2)          # 234/6 = 39 L/s (2,5 %): aún dentro de ±5 %
    assert [x["n_operando"] for x in r["candidatos"]] == [6]
    r = dm.proponer_bateria(154.0, 100.0, 33.2, 2.9, 1.0, [e], tolerancia=0.2)          # 100/n nunca cae a ±5 % de 40 -> sin candidatos
    assert not r["candidatos"] and any("un solo punto" in a for a in r["avisos"])


def test_escalado_sqrt_desactivado_por_defecto_y_marcado_suposicion():
    e = {"marca": "COT", "modelo": "P1", "Dc_cm": 51.0, "capacidad_puntual": {"dP_kPa": 50.0, "Q_Ls": 40.0}, "estado": "P", "fuente": "cotización"}
    r = dm.proponer_bateria(154.0, 100.0, 33.2, 2.9, 1.0, [e], tolerancia=1.0, dP_rango=(40.0, 90.0), escalado_sqrt=True)
    c2 = next(x for x in r["candidatos"] if x["n_operando"] == 2)
    assert c2["dP_kPa"] == pytest.approx(50.0 * (50.0 / 40.0) ** 2) and c2["estado_datos"] == "S" and "Suposición" in c2["nota"]
    sin = dm.proponer_bateria(154.0, 100.0, 33.2, 2.9, 1.0, [e], tolerancia=1.0, dP_rango=(40.0, 90.0))
    assert not sin["candidatos"]
    res = dm.disenar_circuito({}, 150.0, 60.0, [lib(51.0)], tolerancia=0.9, escalado_sqrt=True, con_sensibilidad=False)
    assert any("escalado" in m for m in dm.motivos_preliminar(res))


# ---- iteración ----
def test_diseno_itera_hasta_converger_y_el_resultado_es_punto_fijo():
    r = dm.disenar_circuito({}, 150.0, 60.0, BIB, tolerancia=0.9, dP_rango=(30.0, 90.0), con_sensibilidad=False)
    assert r["ok"] and r["convergio"] and len(r["historial"]) >= 2
    for nom, cut in zip(("bateria1", "bateria2"), r["cortes_finales"], strict=True):
        assert r["baterias"][nom]["candidatos"][0]["d50c_real_um"] == pytest.approx(cut, rel=1e-5)   # los cortes reales reproducen el circuito
    cor = r["solucion"]["corrientes"]
    assert r["baterias"]["bateria1"]["alimentacion"]["q_Ls"] == pytest.approx(cor["US"]["q_Ls"])        # caudal de diseño = caudal de la solución final


def test_sin_convergencia_avisa():
    r = dm.disenar_circuito({}, 150.0, 60.0, BIB, tolerancia=0.9, dP_rango=(30.0, 90.0), con_sensibilidad=False, max_iter=1)
    assert r["ok"] and not r["convergio"] and any("NO convergió" in a for a in r["avisos"])
    assert "NO convergió" in dm.informe(r)
    assert dm.disenar_circuito({}, 150.0, 60.0, BIB, max_iter=0)["ok"] is False


# ---- errores controlados ----
@pytest.mark.parametrize("parcial,d1,d2", [
    ({"cw_alim_pct": 75.0}, 150.0, 60.0),              # Cv de batería >= 53 % o agua infactible
    ({"solidos_th": -5.0}, 150.0, 60.0), ({"solidos_th": "abc"}, 150.0, 60.0), ({"cw_alim_pct": float("nan")}, 150.0, 60.0),
    ({"rho_s": 0.5}, 150.0, 60.0), ({"destino_uf1": "otro"}, 150.0, 60.0), ({}, -1.0, 60.0), ({}, 150.0, 0.0),
    ({"cw_over_pct": 5.0}, 150.0, 60.0), ({"granulometria": {"tamanos_um": [100.0], "pct": [50.0]}}, 150.0, 60.0)])
def test_disenar_nunca_lanza_por_entradas_absurdas(parcial, d1, d2):
    r = dm.disenar_circuito(parcial, d1, d2, [lib(51.0)], con_sensibilidad=False)
    assert r["ok"] is False and r["errores"] and "DISEÑO NO REALIZADO" in dm.informe(r) and "ENTRADA" in dm.informe(r)


def test_cv_sobre_53_da_mensaje_de_diseno():
    # alimentación muy densa y UF1 casi sin agua: la batería 2 o la 1 recibe Cv >= 53 -> error claro de método, no traza
    r = dm.disenar_circuito({"cw_alim_pct": 72.0, "cw_over_pct": 66.0}, 150.0, 60.0, [lib(51.0)], con_sensibilidad=False)
    assert r["ok"] is False
    assert any(("C1 diverge" in e) or ("Infactible" in e) or ("inestable" in e) for e in r["errores"])


# ---- banner ----
def lib_ok(**kw):
    return libesc(15.0, 20.0, 25.0, 30.0, 40.0, 51.0, 61.0, estado="V", fixture=False, fuente="catálogo X p. 3", **kw)


def completo_sin_supuestos():
    p = {"solidos_th": 35.0, "cw_alim_pct": 35.0, "rho_s": 2.7, "rho_l": 1.025,
         "granulometria": {"tamanos_um": [200.0, 50.0], "pct": [50.0, 50.0]}, "harnero": {"e": [0.9, 0.1]}, "cw_over_pct": 65.0,
         "bateria1": {"rf": 0.3, "m": 2.0, "bypass": 0.3}, "bateria2": {"rf": 0.3, "m": 2.0, "bypass": 0.3},
         "destino_uf1": "cajon", "destino_uf2": "harnero", "curvas_calibradas": True}
    return p


def test_banner_por_cada_motivo_y_nota_65_siempre():
    limpio = dm.disenar_circuito(completo_sin_supuestos(), 150.0, 60.0, lib_ok(), tolerancia=0.9, con_sensibilidad=False)
    assert limpio["ok"] and limpio["completo"] and not limpio["registro"].supuestos()
    t = dm.informe(limpio)
    assert "RESULTADO PRELIMINAR" not in t and "NOTA 65 %" in t and "ENTRADA" in t        # la nota 65 % sale siempre
    assert dm.motivos_preliminar(limpio) == []
    s = dm.informe(dm.disenar_circuito(completo_sin_supuestos(), 150.0, 60.0, libesc(15.0, 20.0, 25.0, 30.0, 40.0, 51.0, 61.0, estado="P", fixture=False, fuente="x"), tolerancia=0.9, con_sensibilidad=False))
    assert "RESULTADO PRELIMINAR" in s and "estado P" in s
    f = dm.informe(dm.disenar_circuito(completo_sin_supuestos(), 150.0, 60.0, libesc(15.0, 20.0, 25.0, 30.0, 40.0, 51.0, 61.0, estado="V", fuente="x"), tolerancia=0.9, con_sensibilidad=False))
    assert "biblioteca de PRUEBA" in f
    sc = completo_sin_supuestos()
    sc["curvas_calibradas"] = False
    n = dm.informe(dm.disenar_circuito(sc, 150.0, 60.0, lib_ok(), tolerancia=0.9, con_sensibilidad=False))
    assert "sin calibrar" in n and "RESULTADO PRELIMINAR" in n
    d = dm.informe(dm.disenar_circuito({}, 150.0, 60.0, lib_ok(), tolerancia=0.9, con_sensibilidad=False))
    assert "valores imputados" in d


# ---- contrato de unidades ----
def test_conversiones_del_contrato():
    assert cu.cm_a_m(51.0) == pytest.approx(0.51) and cu.m_a_cm(0.51) == pytest.approx(51.0)
    assert cu.Ls_a_m3s(40.0) == pytest.approx(0.04) and cu.m3s_a_Ls(0.04) == pytest.approx(40.0)
    assert cu.m3h_a_m3s(114.9) == pytest.approx(114.9 / 3600) and cu.m3s_a_m3h(cu.m3h_a_m3s(7.0)) == pytest.approx(7.0)
    assert cu.psi_a_kPa(10.0) == pytest.approx(68.9476, rel=1e-5) and cu.kPa_a_psi(cu.psi_a_kPa(3.3)) == pytest.approx(3.3)
    assert cu.in_a_m(26) == pytest.approx(0.6604) and cu.mm_a_m(250) == pytest.approx(0.25)
    assert cu.pct_a_frac(65.0) == pytest.approx(0.65) and cu.frac_a_pct(0.65) == pytest.approx(65.0)
    for f, a in ((cu.pct_a_frac, 101), (cu.frac_a_pct, 1.5), (cu.cm_a_m, float("nan")), (cu.Ls_a_m3s, True)):
        with pytest.raises(ValueError):
            f(a)
