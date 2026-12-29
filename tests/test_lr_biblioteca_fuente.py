"""La biblioteca se contrasta contra valores COPIADOS A MANO de las fuentes (no contra el propio JSON).
Lectura vía extractor web (resumen de página); por eso estado máximo 'P'."""
import sys, pathlib, json
import pytest
from desaguado.externos.lynchrao import biblioteca as b
from desaguado.externos.lynchrao.unidades import Presion, Longitud, Caudal

RAIZ = pathlib.Path(__file__).parent.parent / "biblioteca"
CIC = b.cargar(RAIZ / "ciclones.json")["ciclones"]
POR = {c["modelo"]: c for c in CIC}

# Brochure Metso MHC 3827-07-25-EN-MNG, "technical specifications" tabla p. 6 (y 3827-10-24):
# modelo: (diámetro mm, altura mm, peso kg, inlet in, overflow in)
BROCHURE_MHC = {"MHC-100": (100, 876, 8, 2, 2), "MHC-150": (150, 1064, 18.5, 3, 3), "MHC-250": (250, 1491, 125, 4, 5),
                "MHC-375": (375, 1708, 210, 6, 8), "MHC-500": (500, 2001, 375, 8, 10), "MHC-650": (650, 2441.3, 800, 10, 14),
                "MHC-800": (800, 2943.3, 1225, 12, 18)}
# Metso Handbook "Basics in Mineral Processing" Edición 12, sec. 4.18, p. 94: modelo: (presión nominal kPa, caudal máx. m3/h)
HANDBOOK_MHC = {"MHC-100": (200, 24.7), "MHC-150": (150, 47.5), "MHC-250": (120, 114.9), "MHC-375": (100, 239.8),
                "MHC-500": (90, 398.1), "MHC-650": (80, 759.0), "MHC-800": (75, 1171.0)}
# Weir Cavex brochure WMD0192, pp. 8-9: modelo: diámetro nominal en pulgadas
CAVEX_IN = {"40CVX": 2, "100CVX": 4, "150CVX": 6, "250CVX": 10, "400CVX": 15, "500CVX": 20, "650CVX": 26, "700CVX": 28, "800CVX": 33}
# Weir CVXT spec sheet WMD0183/201609: diámetros mm
CVXT_MM = [250, 400, 500, 650, 800, 1000, 1150, 1300, 1450]


def test_esquema_valido_y_estados():
    assert b.validar({"ciclones": CIC}) == []
    assert all(c["estado"] in ("P", "S") for c in CIC)          # nada 'V'


@pytest.mark.parametrize("m", BROCHURE_MHC)
def test_metso_geometria_igual_al_brochure(m):
    d, h, w, i, o = BROCHURE_MHC[m]
    c = POR[m]
    assert c["Dc_cm"] == pytest.approx(d / 10)
    g = c["geometria"]
    assert (g["altura_mm"], g["peso_kg"], g["inlet_in"], g["overflow_in"]) == (h, w, i, o)


@pytest.mark.parametrize("m", HANDBOOK_MHC)
def test_metso_punto_nominal_igual_al_handbook(m):
    p, q = HANDBOOK_MHC[m]
    pn = POR[m]["punto_nominal"]
    assert pn["dP_kPa"] == p and pn["Q_m3h_fuente"] == q
    assert pn["Q_Ls"] == pytest.approx(q / 3.6, rel=1e-3)
    assert "NO es una curva" in pn["semantica"] and "Probable" in pn["semantica"]
    assert POR[m]["capacidad"] is None                           # un punto no es curva


def test_metso_advertencia_de_procedencia_y_pesos_discrepantes():
    for m in HANDBOOK_MHC:
        a = POR[m]["advertencia_procedencia"]
        assert "7 kg" in a and "1125" in a and "ediciones" in a


def test_no_hay_curva_inventada_en_ninguna_marca():
    assert all(c["capacidad"] is None for c in CIC)             # no se encontró ninguna tabla con ≥2 puntos


def test_cavex_diametros_del_brochure():
    for m, i in CAVEX_IN.items():
        assert POR["Cavex " + m]["Dc_cm"] == pytest.approx(i * 2.54, abs=0.01)
    assert POR["Cavex 700CVX"]["advertencia_procedencia"].count("26")


def test_cvxt_diametros():
    got = sorted(c["Dc_cm"] * 10 for c in CIC if c["modelo"].startswith("Cavex CVXT"))
    assert got == CVXT_MM


def test_gmax_y_referencias_fuera_de_ciclones():
    assert not any("gMAX" in c["modelo"] or c["marca"].startswith("Krebs") for c in CIC)
    ref = b.cargar(RAIZ / "referencias.json")
    assert any("250" in r["descripcion"] for r in ref["referencias_grafico"])
    can = b.cargar(RAIZ / "canisters.json")["canisters"]
    assert {c["modelo"]: c["Q_m3h_rango"] for c in can} == {"Cavex 40CVX canister": [30, 50], "Cavex 100CVX canister": [100, 150]}
    assert not any("canister" in c["modelo"].lower() for c in CIC)


def test_multotec_gama_reverificada():
    ref = b.cargar(RAIZ / "referencias.json")["gamas_marca"]
    m = next(x for x in ref if x["marca"] == "Multotec")
    assert "25 a 1 400 mm" in m["datos"] and "27-05-14" in m["fuente_ubicacion"]


def test_validar_detecta_errores_de_edicion():
    malo = [{"tipo": "ciclon", "marca": "X", "modelo": "Y", "Dc_cm": 25, "estado": "Z", "fuente": "", "capacidad": [{"dP_kPa": 50, "Q_Ls": 10}]},
            {"tipo": "canister", "marca": "X", "modelo": "C", "Dc_cm": None, "estado": "P", "fuente": "f",
             "capacidad": [{"dP_kPa": 50, "Q_Ls": 10}, {"dP_kPa": 60, "Q_Ls": 9}]}]
    e = " ".join(b.validar({"ciclones": malo}))
    for frag in ("estado", "sin fuente", "≥2 puntos", "tipo", "Dc_cm", "creciente"):
        assert frag in e


def test_caudal_a_presion_solo_con_curva_y_dentro_de_rango():
    c = {"capacidad": [{"dP_kPa": 40, "Q_Ls": 10.0}, {"dP_kPa": 160, "Q_Ls": 20.0}]}   # fixture, no dato de fabricante
    assert b.caudal_a_presion(c, Presion(40, "kPa")).Ls == pytest.approx(10.0)
    assert b.caudal_a_presion(c, Presion(160, "kPa")).Ls == pytest.approx(20.0)
    assert b.caudal_a_presion(c, Presion(80, "kPa")).Ls == pytest.approx(10 * 2 ** 0.5)  # log-log: Q∝P^0,5
    assert b.caudal_a_presion(c, Presion(10, "psi")).Ls == pytest.approx(10 * (68.94757 / 40) ** 0.5, rel=1e-6)
    assert b.caudal_a_presion(c, Presion(300, "kPa")) is None                           # no extrapola
    assert b.caudal_a_presion(POR["MHC-250"], Presion(120, "kPa")) is None              # punto nominal ≠ curva
    with pytest.raises(TypeError):
        b.caudal_a_presion(c, 80.0)


def test_diametro_y_nominal_tipados():
    assert b.diametro(POR["MHC-650"]).mm == pytest.approx(650)
    pn, q = b.caudal_nominal(POR["MHC-800"])
    assert pn.kPa == 75 and q.m3h == pytest.approx(1171.0, rel=1e-3)


def test_estado_solo_v_p_s():
    for x in ("X", "Probable", ""):
        assert any("estado" in e for e in b.validar({"ciclones": [{"tipo": "ciclon", "marca": "a", "modelo": "b", "Dc_cm": 10, "estado": x, "fuente": "f"}]}))
