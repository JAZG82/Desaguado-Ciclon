"""Pruebas de dimensionamiento. FIXTURE: la tabla de capacidad de prueba NO es de ningún fabricante; se construyó con Q = 40 L/s a 50 kPa
(valor leído del gráfico del ejemplo de Arterburn) y Q ∝ dP^0,5 solo para poder ejercitar el código."""

import pytest

from desaguado import krebs as k
from desaguado import dimensionamiento as dm


def tabla(q50=40.0, exp=0.5, dps=(30.0, 40.0, 50.0, 60.0, 70.0, 90.0)):
    return [{"dP_kPa": p, "Q_Ls": q50 * (p / 50.0) ** exp} for p in dps]


def lib(dc=51.0, **kw):
    d = {"marca": "FIXTURE", "modelo": f"F{dc:g}", "Dc_cm": dc, "capacidad": tabla(), "estado": "S", "fuente": "fixture de prueba", "fixture": True}
    d.update(kw)
    return d


def test_inversion_tabla_exacta_en_ley_de_potencia():
    cap = tabla(40.0, 0.5)
    for p in (31.0, 45.0, 50.0, 66.6, 88.0):
        assert dm.dP_para_caudal(cap, 40.0 * (p / 50.0) ** 0.5) == pytest.approx(p, rel=1e-9)


def test_no_extrapola_y_valida_tabla():
    cap = tabla()
    assert dm.dP_para_caudal(cap, 1.0) is None and dm.dP_para_caudal(cap, 1e6) is None
    with pytest.raises(ValueError):
        dm.dP_para_caudal([{"dP_kPa": 50, "Q_Ls": 40}], 40)
    with pytest.raises(ValueError):
        dm.dP_para_caudal([{"dP_kPa": 50, "Q_Ls": 40}, {"dP_kPa": 40, "Q_Ls": 45}], 40)


def test_ejemplo_arterburn_con_fixture():
    r = dm.proponer_bateria(154.0, 234.0, 33.2, 2.9, 1.0, [lib(51.0)], reserva=0.20, tolerancia=0.10, q_uf_Ls=106.0)
    c6 = [c for c in r["candidatos"] if c["n_operando"] == 6]
    assert c6, r
    c = c6[0]
    assert c["dP_kPa"] == pytest.approx(50.0 * (234.0 / 6 / 40.0) ** 2, rel=1e-9)
    assert c["n_total_reserva"] == 8                                   # ceil(6 x 1,2) = ceil(7,2)
    assert c["q_uf_por_ciclon_Ls"] == pytest.approx(106.0 / 6)
    assert r["teorico"][1]["d50c_base_um"] == pytest.approx(37.0, abs=0.8)   # a 50 kPa, valor del libro


def test_candidatos_respetan_presion_40_70_y_tolerancia():
    r = dm.proponer_bateria(150.0, 120.0, 20.0, 2.7, 1.025, [lib(51.0), lib(40.0, modelo="F40"), lib(61.0, modelo="F61")], tolerancia=0.6)
    assert r["candidatos"]
    for c in r["candidatos"]:
        assert 40.0 <= c["dP_kPa"] <= 70.0 and abs(c["desviacion"]) <= 0.6
        assert c["d50c_real_um"] == pytest.approx(k.d50c_aplicacion(c["Dc_cm"], 20.0, c["dP_kPa"], 2.7, 1.025))
    ordenado = [abs(c["desviacion"]) for c in r["candidatos"]]
    assert ordenado == sorted(ordenado)
    r2 = dm.proponer_bateria(150.0, 120.0, 20.0, 2.7, 1.025, [lib(51.0)], tolerancia=1e-6)
    assert not r2["candidatos"] and any("Ningún ciclón" in a for a in r2["avisos"])


def test_reserva_se_calcula_con_la_fraccion_dada():
    for frac, n, esp in ((0.20, 6, 8), (0.25, 6, 8), (0.20, 10, 12), (0.25, 10, 13), (0.0, 7, 7), (0.20, 1, 2)):
        assert k.reserva_equipos(n, frac) == esp
    r = dm.proponer_bateria(154.0, 234.0, 33.2, 2.9, 1.0, [lib(51.0)], reserva=0.25, tolerancia=0.1)
    assert [c["n_total_reserva"] for c in r["candidatos"] if c["n_operando"] == 6][0] == 8
    with pytest.raises(ValueError):
        k.reserva_equipos(0, 0.2)
    with pytest.raises(ValueError):
        k.reserva_equipos(6, 1.5)


def test_diga_que_falta():
    r = dm.proponer_bateria(100.0, 50.0, 15.0, 2.7, 1.025, [])
    assert any("Sin ciclones válidos" in f for f in r["faltan"]) and any("ápex" in f for f in r["faltan"])
    assert len(r["teorico"]) == 4 and not r["candidatos"]
    r = dm.proponer_bateria(100.0, 50.0, 15.0, 2.7, 1.025, [{"marca": "X", "modelo": "Y", "Dc_cm": 25, "estado": "S"}])
    assert r["rechazadas"] and "X Y" in r["rechazadas"][0][0] and "sin datos de capacidad" in r["rechazadas"][0][1]


def test_d50c_fuera_de_rango_y_cv_alto_avisan():
    r = dm.proponer_bateria(20.0, 50.0, 45.0, 2.7, 1.025, [])
    assert any("fuera del rango práctico" in a for a in r["avisos"]) and any("Cv de alimentación" in a for a in r["avisos"])
    with pytest.raises(ValueError, match="C1 diverge"):
        dm.proponer_bateria(100.0, 50.0, 60.0, 2.7, 1.025, [])     # C1 diverge >= 53 %


def test_verificar_operacion_modos():
    d = k.verificar_operacion(51, modo="desaguado")
    assert len(d) == 1 and "sin rango verificado" in d[0] and "cuerda" in d[0].lower()
    assert not any("fuera de 50" in a for a in k.verificar_operacion(51, 30.0, modo="desaguado"))   # no aplica rango de molienda
    assert any("fuera de 50-53" in a for a in k.verificar_operacion(51, 30.0, modo="primaria"))
    assert any("fuera de 40-45" in a for a in k.verificar_operacion(51, 30.0, modo="remolienda"))
    assert k.verificar_operacion(51, 45.0, modo="remolienda") == []
    assert any("cuerda" in a for a in k.verificar_operacion(51, cw_u_pct=55.0)) and \
        not any("riesgo de cuerda" in a for a in k.verificar_operacion(51, cw_u_pct=45.0))
    with pytest.raises(ValueError):
        k.verificar_operacion(51, modo="otro")
    with pytest.raises(ValueError):
        k.verificar_operacion(51, modo="primaria")           # primaria exige cv_u


def test_limites_apex_y_vortex_inclusivos():
    assert k.verificar_operacion(50, apex_cm=5.0, vortex_cm=12.5) == k.verificar_operacion(50)    # 10 % y 25 % exactos: sin aviso extra
    assert any("Ápex" in a for a in k.verificar_operacion(50, apex_cm=4.9))
    assert any("Ápex" in a for a in k.verificar_operacion(50, apex_cm=17.6))
    assert any("Vortex" in a for a in k.verificar_operacion(50, vortex_cm=22.6))
    assert not any("Vortex" in a for a in k.verificar_operacion(50, vortex_cm=22.5))


def test_discrepancia_de_cono_documentada():
    vals = list(k.CONO_DESCARGA_DEG.values())
    assert (20, 30) in vals and (30, 40) in vals
    assert any("NO verificado" in n for n in k.CONO_DESCARGA_DEG)


def test_diseno_de_dos_baterias_extremo_a_extremo():
    r = dm.disenar_circuito({}, 150.0, 60.0, [lib(40.0, modelo="F40"), lib(51.0), lib(61.0, modelo="F61")], tolerancia=0.6)
    assert r["ok"] and set(r["baterias"]) == {"bateria1", "bateria2"}
    b1, b2 = r["baterias"]["bateria1"], r["baterias"]["bateria2"]
    cor = r["solucion_objetivo"]["corrientes"]
    assert b1["alimentacion"]["q_Ls"] == pytest.approx(cor["US"]["q_Ls"]) and b2["alimentacion"]["q_Ls"] == pytest.approx(cor["OF1"]["q_Ls"])
    assert cor is r["solucion"]["corrientes"]
    assert len(r["registro"].supuestos()) >= 15
    txt = dm.informe(r)
    assert "SUPUESTOS IMPUTADOS" in txt and "NO usar para decidir compra" in txt and "FALTA:" in txt
    if r["completo"]:
        real = [b["candidatos"][0]["d50c_real_um"] for b in r["baterias"].values()]
        assert real[0] > 0 and r["solucion"]["corrientes"]["OF2"]["s_th"] > 0


def test_informe_sin_supuestos_lo_dice():
    caso = {"solidos_th": 35.0, "cw_alim_pct": 35.0, "rho_s": 2.7, "rho_l": 1.025,
            "granulometria": {"tamanos_um": [200.0, 50.0], "pct": [50.0, 50.0]}, "harnero": {"e": [0.9, 0.1]}, "cw_over_pct": 65.0,
            "bateria1": {"rf": 0.3, "m": 2.0, "bypass": 0.3}, "bateria2": {"rf": 0.3, "m": 2.0, "bypass": 0.3},
            "destino_uf1": "cajon", "destino_uf2": "harnero"}
    caso["harnero"] = {"e": [0.9, 0.1]}
    caso["curvas_calibradas"] = True
    r = dm.disenar_circuito(caso, 150.0, 60.0, [lib(51.0, estado="V", fixture=False, fuente="catálogo X p. 3")], tolerancia=0.9, con_sensibilidad=False)
    assert r["ok"] and not r["registro"].supuestos()
    assert "ninguno" in r["registro"].texto() and "RESULTADO PRELIMINAR" not in dm.informe(r)


def test_presion_fuera_de_40_70_se_excluye():
    # 100 L/s: n=2 pide 78 kPa y n=3 pide 34,7 kPa con la tabla de prueba -> ninguno entra en 40-70 kPa
    r = dm.proponer_bateria(100.0, 100.0, 20.0, 2.7, 1.025, [lib(51.0)], tolerancia=1.0)
    assert r["candidatos"] == []
    r = dm.proponer_bateria(100.0, 120.0, 20.0, 2.7, 1.025, [lib(51.0)], tolerancia=1.0)
    assert [c["n_operando"] for c in r["candidatos"]] == [3]
    assert r["candidatos"][0]["dP_kPa"] == pytest.approx(50.0)


def test_reserva_por_defecto_es_20_pct():
    r = dm.proponer_bateria(154.0, 234.0, 33.2, 2.9, 1.0, [lib(51.0)], tolerancia=0.1)
    assert [c["n_total_reserva"] for c in r["candidatos"] if c["n_operando"] == 6] == [8]
    assert [c["n_total_reserva"] for c in r["candidatos"] if c["n_operando"] == 5] in ([], [6])


def test_teorico_usa_rho_l_y_es_consistente():
    t = dm.proponer_bateria(100.0, 50.0, 15.0, 2.7, 1.025, [])["teorico"][1]
    esperado = 100.0 / (k.c1_concentracion(15.0) * k.c2_presion(50.0) * k.c3_gravedad(2.7, 1.025))
    assert t["d50c_base_um"] == pytest.approx(esperado)
    assert k.d50c_base(t["Dc_teorico_cm"]) == pytest.approx(esperado)
    agua = dm.proponer_bateria(100.0, 50.0, 15.0, 2.7, 1.0, [])["teorico"][1]
    assert agua["d50c_base_um"] != pytest.approx(t["d50c_base_um"], rel=1e-4)


def test_riesgo_de_cuerda_solo_sobre_el_umbral():
    assert any("riesgo de cuerda" in a for a in k.verificar_operacion(51, cw_u_pct=55.0))
    assert not any("riesgo de cuerda" in a for a in k.verificar_operacion(51, cw_u_pct=49.0))


def test_rango_de_presion_es_parametro():
    # tabla de prueba con 100 L/s -> n=2 a 78 kPa: fuera de 40-70 por defecto, dentro si se amplía el rango
    r0 = dm.proponer_bateria(100.0, 100.0, 20.0, 2.7, 1.025, [lib(51.0)], tolerancia=1.0)
    r1 = dm.proponer_bateria(100.0, 100.0, 20.0, 2.7, 1.025, [lib(51.0)], tolerancia=1.0, dP_rango=(40.0, 90.0))
    assert r0["candidatos"] == [] and [c["n_operando"] for c in r1["candidatos"]] == [2]
    assert r1["candidatos"][0]["dP_kPa"] == pytest.approx(50.0 * (50.0 / 40.0) ** 2)
