"""Pruebas del circuito harnero + 2 baterías. Los valores de entrada son de PRUEBA (no datos de planta)."""

import pytest

from desaguado import circuito as c


def caso_simple(**kw):
    """3 clases, números redondos para verificar a mano."""
    base = {"solidos_th": 100.0, "cw_alim_pct": 50.0, "rho_s": 2.7, "rho_l": 1.0,
            "granulometria": {"tamanos_um": [500.0, 100.0, 10.0], "pct": [30.0, 40.0, 30.0]},
            "harnero": {"e": [0.9, 0.2, 0.1]}, "cw_over_pct": 65.0,
            "bateria1": {"rf": 0.2, "m": 2.0, "bypass": 0.0}, "bateria2": {"rf": 0.2, "m": 2.0, "bypass": 0.0},
            "destino_uf1": "harnero", "destino_uf2": "harnero"}
    base.update(kw)
    caso, _ = c.completar_caso(base)
    return caso


def iterar(caso, d1, d2, n=5000):
    """Solución independiente por sustitución sucesiva de sólidos (no usa la fórmula cerrada)."""
    g = caso["granulometria"]; d = g["tamanos_um"]
    F = [caso["solidos_th"] * p / 100 for p in g["pct"]]
    e = c.particion_harnero(caso)
    b1, b2 = caso["bateria1"], caso["bateria2"]
    y1 = [c.particion_rr(x, d1, b1["m"], b1["rf"] if b1["bypass"] is None else b1["bypass"]) for x in d]
    y2 = [c.particion_rr(x, d2, b2["m"], b2["rf"] if b2["bypass"] is None else b2["bypass"]) for x in d]
    uf = [0.0] * len(d)
    for _ in range(n):
        A = [F[i] + uf[i] for i in range(len(d))]
        us = [(1 - e[i]) * A[i] for i in range(len(d))]
        uf = [y1[i] * us[i] + y2[i] * (1 - y1[i]) * us[i] for i in range(len(d))]
    return [F[i] + uf[i] for i in range(len(d))]


def test_solucion_cerrada_igual_a_iteracion_independiente():
    caso = caso_simple()
    sol = c.resolver_circuito(caso, 80.0, 30.0)
    ref = iterar(caso, 80.0, 30.0)
    for a, b in zip(sol["corrientes"]["A"]["s_i"], ref, strict=True):
        assert a == pytest.approx(b, rel=1e-9)


def test_r_a_mano_clase_unica():
    # una clase: e=0.5, y1=1 (d>>d50c), y2 irrelevante -> r = 0.5 ; sA = F/(1-0.5) = 2F
    caso = c.completar_caso({"solidos_th": 10.0, "cw_alim_pct": 50.0, "rho_s": 2.7, "rho_l": 1.0,
                             "granulometria": {"tamanos_um": [1000.0], "pct": [100.0]}, "harnero": {"e": [0.5]},
                             "bateria1": {"rf": 0.2, "m": 2.0, "bypass": 0.0}, "bateria2": {"rf": 0.2, "m": 2.0, "bypass": 0.0}})[0]
    sol = c.resolver_circuito(caso, 1.0, 1.0)     # d >> d50c -> y ~ 1
    assert sol["corrientes"]["A"]["s_th"] == pytest.approx(20.0, rel=1e-9)
    assert sol["corrientes"]["OV"]["s_th"] == pytest.approx(10.0, rel=1e-9)   # todo sólido sale por el over en régimen
    assert sol["corrientes"]["OF2"]["s_th"] == pytest.approx(0.0, abs=1e-9)


def test_cierre_global_solidos_y_agua():
    sol = c.resolver_circuito(caso_simple(), 80.0, 30.0)
    cr = sol["corrientes"]
    for i in range(3):
        assert cr["F"]["s_i"][i] == pytest.approx(cr["OV"]["s_i"][i] + cr["OF2"]["s_i"][i], rel=1e-9)
    assert cr["F"]["w_th"] == pytest.approx(cr["OV"]["w_th"] + cr["OF2"]["w_th"], rel=1e-9)
    assert cr["OF2"]["w_th"] == pytest.approx(cr["F"]["w_th"] - cr["OV"]["w_th"], rel=1e-9)   # el agua de OF2 la fija el over
    assert cr["A"]["w_th"] == pytest.approx(cr["F"]["w_th"] + cr["UF1"]["w_th"] + cr["UF2"]["w_th"], rel=1e-9)
    assert cr["US"]["w_th"] == pytest.approx(cr["UF1"]["w_th"] + cr["OF1"]["w_th"], rel=1e-9)


def test_cw_over_es_la_entrada_y_cambia_el_agua():
    a = c.resolver_circuito(caso_simple(cw_over_pct=65.0), 80, 30)["corrientes"]
    b = c.resolver_circuito(caso_simple(cw_over_pct=75.0), 80, 30)["corrientes"]
    assert a["OV"]["cw_pct"] == pytest.approx(65.0) and b["OV"]["cw_pct"] == pytest.approx(75.0)
    assert b["OV"]["w_th"] < a["OV"]["w_th"] and b["OF2"]["w_th"] > a["OF2"]["w_th"]


def test_inestabilidad_r_mayor_igual_1():
    caso = caso_simple(harnero={"e": [0.0, 0.0, 0.0]})
    with pytest.raises(ValueError, match="inestable"):
        c.resolver_circuito(caso, 1.0, 1.0)         # todo va al underflow y el harnero no deja salir nada


def test_aviso_amplificacion_cerca_de_1():
    caso = caso_simple(harnero={"e": [0.9, 0.2, 0.01]}, bateria1={"rf": 0.2, "m": 2.0, "bypass": 0.9}, bateria2={"rf": 0.2, "m": 2.0, "bypass": 0.9})
    sol = c.resolver_circuito(caso, 80, 30)
    assert any("amplifica" in a for a in sol["avisos"])


def test_agua_infactible():
    with pytest.raises(ValueError, match="Infactible"):
        c.resolver_circuito(caso_simple(cw_alim_pct=95.0, cw_over_pct=40.0), 80, 30)


def test_destino_uf_solo_cambia_el_cajon_no_el_balance():
    s_h = c.resolver_circuito(caso_simple(), 80, 30)
    s_c = c.resolver_circuito(caso_simple(destino_uf1="cajon", destino_uf2="cajon"), 80, 30)
    for k in s_h["corrientes"]:
        assert s_h["corrientes"][k]["s_th"] == pytest.approx(s_c["corrientes"][k]["s_th"])
    q = s_h["corrientes"]
    assert s_h["q_cajon_A_Ls"] == pytest.approx(q["F"]["q_Ls"])
    assert s_c["q_cajon_A_Ls"] == pytest.approx(q["F"]["q_Ls"] + q["UF1"]["q_Ls"] + q["UF2"]["q_Ls"])
    mixto = c.resolver_circuito(caso_simple(destino_uf1="cajon"), 80, 30)
    assert mixto["q_cajon_A_Ls"] == pytest.approx(q["F"]["q_Ls"] + q["UF1"]["q_Ls"])
    assert mixto["q_directo_harnero_Ls"] == pytest.approx(q["UF2"]["q_Ls"])


def test_corte_mas_fino_en_bateria2_reduce_solidos_de_of2():
    # objetivo de Jorge: OF2 con el menor % de sólidos. Con agua de OF2 fija, menos sólidos <=> menor cw.
    cw = [c.resolver_circuito(caso_simple(), 80, d2)["cw_of2_pct"] for d2 in (60.0, 30.0, 15.0)]
    assert cw[0] > cw[1] > cw[2]


def test_curva_rr_valores_conocidos():
    assert c.particion_rr(50.0, 50.0, 2.0, 0.0) == pytest.approx(0.5, abs=1e-5)         # en d50c vale 0,5
    assert c.particion_rr(50.0, 50.0, 2.0, 0.2) == pytest.approx(0.2 + 0.8 * 0.5, abs=1e-5)
    assert c.particion_rr(1e-9, 50.0, 2.0, 0.2) == pytest.approx(0.2, abs=1e-6)         # finos: bypass
    assert c.particion_rr(1e6, 50.0, 2.0, 0.2) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        c.particion_rr(10, 0, 2, 0)


def test_imputacion_registrada_y_no_pisa_datos():
    caso, reg = c.completar_caso({"solidos_th": 40.0})
    assert caso["solidos_th"] == 40.0
    assert reg.items["solidos_th"]["origen"] == "dato"
    sup = reg.supuestos()
    for k in ("cw_alim_pct", "rho_s", "harnero.apertura_um", "cw_over_pct", "bateria1.rf", "granulometria", "destino_uf1"):
        assert k in sup and sup[k]["nota"]
    assert "solidos_th" not in sup
    assert abs(sum(caso["granulometria"]["pct"]) - 100.0) < 1e-9
    t = reg.texto()
    assert "cw_alim_pct" in t and "SUPUESTOS IMPUTADOS" in t


def test_validacion_rechaza_basura():
    for malo in ({"solidos_th": -1}, {"solidos_th": float("nan")}, {"cw_alim_pct": 100}, {"destino_uf1": "otro"},
                 {"rho_s": 0.9}, {"harnero": {"e": [0.5]}}):
        with pytest.raises(ValueError):
            c.completar_caso(malo)
