"""Interfaz PySide6 (offscreen) y modelo de la interfaz. El núcleo debe seguir funcionando sin PySide6."""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = Path(__file__).resolve().parent.parent

from desaguado import circuito as circ  # noqa: E402
from desaguado.gui import modelo as mo  # noqa: E402


# ---------------- sin Qt
def test_nucleo_y_modelo_importables_sin_pyside6():
    cod = ("import sys; sys.modules['PySide6'] = None\n"
           "import desaguado, desaguado.gui.modelo as m\n"
           "r = desaguado.calcular_desaguado({}); assert r['ok'] is True\n"
           "assert not any(k.startswith('PySide6.') for k in sys.modules)\nprint('ok')")
    r = subprocess.run([sys.executable, "-c", cod], capture_output=True, text=True, cwd=RAIZ)
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr


def test_defectos_de_la_gui_son_los_del_nucleo():
    e = mo.Estado()
    for ruta in ("solidos_th", "cw_alim_pct", "rho_s", "rho_l", "cw_over_pct"):
        assert e.valores["caso." + ruta] == circ.DEFECTOS[ruta][0]
    assert e.valores["caso.harnero.apertura_um"] * mo.CAMPOS["caso.harnero.apertura_um"].factor == 500.0 == circ.DEFECTOS["harnero.apertura_um"][0]
    assert e.valores["caso.cw_over_pct"] == 65.0 and e.valores["caso.harnero.apertura_um"] == pytest.approx(0.5) and e.valores["diseno.reserva"] == pytest.approx(20.0)
    assert mo.CAMPOS["caso.harnero.apertura_um"].desde_nucleo(500.0) == 0.5
    assert e.valores["caso.destino_uf1"] == circ.DEFECTOS["destino_uf1"][0] == "harnero"
    assert not any(e.es_dato.values()) and not e.gran_es_dato and e.imputados()


def test_solo_los_datos_viajan_y_unidades():
    e = mo.Estado()
    assert "caso" not in e.a_entradas()
    e.poner("caso.harnero.apertura_um", 0.3)
    e.poner("caso.destino_uf2", "cajon")
    e.poner("diseno.reserva", 25.0)
    x = e.a_entradas()
    assert x["caso"]["harnero"]["apertura_um"] == pytest.approx(300.0) and x["caso"]["destino_uf2"] == "cajon"
    assert x["diseno"]["reserva"] == pytest.approx(0.25) and "solidos_th" not in x.get("caso", {})


def test_guardar_y_cargar_caso_roundtrip(tmp_path):
    e = mo.Estado()
    e.poner("caso.harnero.apertura_um", 0.25)
    e.poner("caso.cw_over_pct", 70.0)
    e.poner("diseno.dP_min", 30.0)
    e.poner("diseno.dP_max", 90.0)
    e.extras = mo.ciclones_demo()[:2]
    e.cotizaciones = [{"marca": "X", "modelo": "Y", "Dc_mm": 250.0, "dP_psi": 7.25, "Q_m3h": 36.0}]
    p = tmp_path / "caso.json"
    mo.guardar_caso(e, p)
    doc = json.loads(p.read_text(encoding="utf-8"))
    assert doc["_fecha"].count("-") == 2 and len(doc["_fecha"]) == 8            # dd-mm-yy
    f = mo.Estado()
    mo.cargar_caso(f, p)
    assert f.valores["caso.harnero.apertura_um"] == pytest.approx(0.25) and f.es_dato["caso.harnero.apertura_um"]
    assert f.valores["caso.cw_over_pct"] == 70.0 and (f.valores["diseno.dP_min"], f.valores["diseno.dP_max"]) == (30.0, 90.0)
    assert not f.es_dato["caso.solidos_th"] and f.extras == e.extras and f.cotizaciones == e.cotizaciones


def test_caso_del_cli_se_puede_cargar():
    f = mo.Estado()
    mo.cargar_caso(f, RAIZ / "casos" / "ejemplo_demostrativo.json")
    assert f.valores["diseno.tolerancia"] == 0.9 and len(f.extras) == 7


def test_cargar_caso_invalido(tmp_path):
    p = tmp_path / "x.json"
    p.write_text("[1,2]", encoding="utf-8")
    with pytest.raises(ValueError):
        mo.cargar_caso(mo.Estado(), p)


def test_capacidad_texto():
    assert mo.parsear_capacidad("30:4,2; 90:7.3") == [{"dP_kPa": 30.0, "Q_Ls": 4.2}, {"dP_kPa": 90.0, "Q_Ls": 7.3}]
    assert mo.parsear_capacidad("") is None
    for mal in ("30", "a:b", "0:5", "30:-1"):
        with pytest.raises(ValueError):
            mo.parsear_capacidad(mal)
    assert mo.formatear_capacidad(mo.parsear_capacidad("30:4.2;90:7.3")) == "30:4.2; 90:7.3"


# ---------------- con Qt (offscreen)
QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="session")
def app():
    from desaguado.gui.ventana import QSS
    a = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    a.setStyleSheet(QSS)
    return a


@pytest.fixture()
def win(app):
    from desaguado.gui.ventana import VentanaPrincipal
    w = VentanaPrincipal()
    w.show()
    yield w
    if w._hilo is not None and w._hilo.isRunning():
        w._hilo.wait(60000)
    w.close()


def test_entradas_todo_imputado_y_defectos_visibles(win):
    assert set(win._filas) == set(mo.CAMPOS)
    for _ed, chk, est in win._filas.values():
        assert est.text() == "imputado" and not chk.isChecked()
    ed = win._filas["caso.harnero.apertura_um"][0]
    assert ed.value() == pytest.approx(0.5)                                    # 0,5 mm
    assert win._filas["caso.cw_over_pct"][0].value() == 65.0
    assert win._filas["caso.destino_uf1"][0].currentData() == "harnero" and win._filas["caso.destino_uf1"][0].count() == 2
    assert "ENTRADA" in mo.CAMPOS["caso.cw_over_pct"].etiqueta
    assert win.tab_gran.rowCount() == 13 and "imputado" in win.est_gran.text()


def test_editar_marca_dato_y_desmarcar_restaura(win):
    ed, chk, est = win._filas["caso.harnero.apertura_um"]
    ed.setValue(0.3)
    assert chk.isChecked() and est.text() == "DATO" and win.estado.a_entradas()["caso"]["harnero"]["apertura_um"] == pytest.approx(300.0)
    chk.setChecked(False)
    assert ed.value() == pytest.approx(0.5) and est.text() == "imputado" and "caso" not in win.estado.a_entradas()
    cb = win._filas["caso.destino_uf1"][0]
    cb.setCurrentIndex(1)
    assert win.estado.valores["caso.destino_uf1"] == "cajon" and win.estado.a_entradas()["caso"]["destino_uf1"] == "cajon"


def test_validacion_muestra_mensaje_del_nucleo(win):
    win._filas["caso.cw_alim_pct"][0].setValue(0.35)
    assert "fuera del rango plausible" in win.lbl_valid.text() and "fracción" in win.lbl_valid.text()
    win.calcular()
    assert win._hilo is None and win.tabs.currentWidget() is win.pag_entradas        # no se lanza el cálculo con entradas inválidas
    win._filas["caso.cw_alim_pct"][0].setValue(35.0)
    assert "Entradas válidas" in win.lbl_valid.text()
    win._filas["caso.harnero.apertura_um"][0].setValue(0.0005)                        # 0,5 µm: ¿mm por µm?
    assert "apertura" in win.lbl_valid.text()


def test_granulometria_editable_marca_dato(win):
    win.tab_gran.item(0, 1).setText("5")
    assert win.chk_gran.isChecked() and win.estado.gran_es_dato and win.estado.granulometria["pct"][0] == 5.0
    assert "Entradas no válidas" in win.lbl_valid.text()                              # la suma ya no es 100


def _calcular_demo(win):
    win.agregar_demo()
    win.calcular()
    return win.esperar_calculo()


def test_calculo_en_hilo_no_congela_la_ventana(win, monkeypatch):
    import desaguado.gui.ventana as v
    evento = threading.Event()
    orig = v.calcular_desaguado

    def lento(e):
        evento.wait(30)
        return orig(e)
    monkeypatch.setattr(v, "calcular_desaguado", lento)
    win.agregar_demo()
    win.calcular()
    assert win._hilo.isRunning() and not win.btn_calc.isEnabled() and win.barra.isVisibleTo(win) and win.resultado is None
    for _ in range(5):
        QtWidgets.QApplication.processEvents()                                         # la interfaz sigue respondiendo
    win.calcular()                                                                     # segundo clic ignorado
    evento.set()
    res = win.esperar_calculo()
    assert res["ok"] and win.btn_calc.isEnabled() and not win.barra.isVisibleTo(win) and win.tabs.currentWidget() is win.pag_resultados


def test_resultados_caja_banner_tablas_y_ficticio_en_rojo(win):
    assert win.lbl_caja.isVisibleTo(win.pag_resultados) and "ANTES DE USAR ESTE RESULTADO" in win.lbl_caja.text()
    assert not win.pag_resultados.findChildren(QtWidgets.QScrollArea)[0].isAncestorOf(win.lbl_caja)      # fuera del scroll: siempre visible
    res = _calcular_demo(win)
    assert res["ok"] and "PRELIMINAR" in win.lbl_banner.text()
    tablas = win.cont_res.findChildren(QtWidgets.QTableWidget)
    cand = [t for t in tablas if t.horizontalHeaderItem(1) and t.horizontalHeaderItem(1).text() == "Marca"]
    assert len(cand) == 2                                                               # baterías 1 y 2
    for t in cand:
        assert t.item(0, 0).text() == "★"
        assert {t.horizontalHeaderItem(j).text() for j in range(t.columnCount())} >= {"n operando", "n + reserva", "ΔP [kPa]", "d50c real [µm]", "Estado datos"}
        col_origen = t.columnCount() - 1
        for i in range(t.rowCount()):
            assert t.item(i, col_origen).text() == "FICTICIO"
            assert t.item(i, 2).background().color().name() == "#c62828" and t.item(i, 9).text() in ("S", "P", "V")
    balance = [t for t in tablas if t.horizontalHeaderItem(0).text() == "Corriente"][0]
    assert balance.rowCount() == 8 and "% sólidos del <b>OF2</b>" in win.cont_res.findChildren(QtWidgets.QLabel)[0].text() + "".join(
        lb.text() for lb in win.cont_res.findChildren(QtWidgets.QLabel))
    assert "Balance global de sólidos y agua" in "".join(lb.text() for lb in win.cont_res.findChildren(QtWidgets.QLabel))
    assert "ANTES DE USAR" in win.txt_informe.toPlainText()


def test_resultado_con_error_muestra_mensaje(win):
    win.mostrar_resultado({"ok": False, "errores": ["algo salió mal <x>"], "avisos": []})
    assert "DISEÑO NO REALIZADO" in win.lbl_banner.text()
    assert any("algo salió mal" in lb.text() for lb in win.cont_res.findChildren(QtWidgets.QLabel))


def test_biblioteca_cotizaciones_y_ciclones(win):
    n0 = win.tab_lib.rowCount()
    assert n0 >= 20 and win.tab_lib.item(0, 8).text().startswith("no")                  # base sin curva: no utilizable
    win.agregar_cotizacion()
    assert win.tab_cot.rowCount() == 1
    for j, v in ((2, "250"), (3, "7,25"), (4, "36")):
        win.tab_cot.item(0, j).setText(v)
    win.tab_cot.item(0, 0).setText("Krebs")
    win.tab_cot.item(0, 1).setText("gMAX")
    win.tab_cot.item(0, 2).setText("25")                                                # 25 mm: sospechoso
    assert win.estado.cotizaciones[0]["Dc_mm"] == 25.0 and "mm donde va cm" in win.tab_cot.item(0, 5).text()
    win.tab_cot.item(0, 2).setText("250")
    assert win.tab_cot.item(0, 5).text() == "ok" and win.estado.a_entradas()["biblioteca"]["cotizaciones"][0]["Q_m3h"] == 36.0
    win.agregar_ciclon()
    f = win.tab_lib.rowCount() - 1
    assert win.tab_lib.item(f, 0).text() == "Usuario"
    win.tab_lib.item(f, 5).setText("30:4,2; 90:7,3")
    assert len(win.estado.extras[0]["capacidad"]) == 2
    win.agregar_demo()
    assert any(win.tab_lib.item(i, 7).text() == "FICTICIO" and win.tab_lib.item(i, 1).background().color().name() == "#c62828" for i in range(win.tab_lib.rowCount()))
    win.tab_cot.setCurrentCell(0, 0)
    win.quitar_cotizacion()
    assert win.tab_cot.rowCount() == 0 and not win.estado.cotizaciones


def test_guardar_cargar_y_exportar(win, tmp_path):
    win._filas["caso.harnero.apertura_um"][0].setValue(0.4)
    win.agregar_demo()
    p = tmp_path / "caso.json"
    win.guardar_caso(str(p))
    win.restaurar_defectos()
    assert win._filas["caso.harnero.apertura_um"][0].value() == pytest.approx(0.5)
    assert win.abrir_caso(str(p)) is True
    assert win._filas["caso.harnero.apertura_um"][0].value() == pytest.approx(0.4) and win._filas["caso.harnero.apertura_um"][2].text() == "DATO"
    win.calcular()
    win.esperar_calculo()
    assert win.exportar_informe(str(tmp_path / "i.txt"), "txt") is True
    txt = (tmp_path / "i.txt").read_text(encoding="utf-8")
    assert "ANTES DE USAR ESTE RESULTADO" in txt and "INFORME DESAGUADOR-CICLÓN" in txt and "Valores NO confirmados" in txt
    assert win.exportar_informe(str(tmp_path / "i.pdf"), "pdf") is True
    assert (tmp_path / "i.pdf").read_bytes()[:4] == b"%PDF"


def test_capturas(win, tmp_path):
    win.resize(1180, 900)
    win.tabs.setCurrentWidget(win.pag_entradas)
    win._filas["caso.harnero.apertura_um"][0].setValue(0.5)
    win.grab().save(str(tmp_path / "gui_entradas.png"))
    win.agregar_demo()
    win.agregar_cotizacion()
    win.tabs.setCurrentWidget(win.pag_biblioteca)
    win.grab().save(str(tmp_path / "gui_biblioteca.png"))
    win.calcular()
    win.esperar_calculo()
    win.grab().save(str(tmp_path / "gui_resultados.png"))
    assert Path(tmp_path / "gui_resultados.png").stat().st_size > 10000


# ---------------- ronda 4: convergencia, cotización vacía, versión, humo
def test_defectos_de_la_gui_con_demo_convergen_y_son_los_del_nucleo():
    """Con los defectos del núcleo (tolerancia 0,15, ΔP 40-70) y los DEMO la selección discreta oscilaba (n=4/5): ahora se fija y converge."""
    from desaguado import calcular_desaguado
    e = mo.Estado()
    e.extras = mo.ciclones_demo()
    e.sensibilidad = False
    r = calcular_desaguado(e.a_entradas())
    assert r["ok"] and r["completo"] and r["convergio"] and any(h.get("congelado") for h in r["historial"])
    assert any("SELECCIÓN DISCRETA OSCILANTE" in a for a in r["avisos"])
    for b in r["baterias"].values():
        assert abs(b["candidatos"][0]["desviacion"]) <= 0.15
    assert r["parametros_diseno"]["tolerancia"] == 0.15 and tuple(r["parametros_diseno"]["dP_rango"]) == (40.0, 70.0)


def test_aviso_de_no_convergencia_explica_que_el_balance_cierra_igual():
    from desaguado import dimensionamiento as dm
    from tests.test_diseno_robusto import BIB
    r = dm.disenar_circuito({}, 150.0, 60.0, BIB, tolerancia=0.9, dP_rango=(30.0, 90.0), con_sensibilidad=False, max_iter=1)
    av = " ".join(r["avisos"])
    assert "NO convergió" in av and "cierra" in av and "NO use estos diámetros" in av


def test_gui_muestra_cuadro_rojo_si_no_converge(win):
    from desaguado import dimensionamiento as dm
    from tests.test_diseno_robusto import BIB
    r = dm.disenar_circuito({}, 150.0, 60.0, BIB, tolerancia=0.9, dP_rango=(30.0, 90.0), con_sensibilidad=False, max_iter=1)
    from desaguado import calcular_desaguado
    e = mo.Estado()
    e.extras = mo.ciclones_demo()
    e.poner("diseno.max_iter", 1)
    e.poner("diseno.tolerancia", 0.9)
    e.sensibilidad = False
    res = calcular_desaguado(e.a_entradas())
    assert res["ok"] and not res["convergio"] and r is not None
    win.mostrar_resultado(res)
    txt = " ".join(lb.text() for lb in win.cont_res.findChildren(QtWidgets.QLabel))
    assert "EL DISEÑO NO CONVERGIÓ" in txt and "cierra» igual" in txt and "No use estos diámetros" in txt


def test_cotizacion_nueva_vacia_y_no_viaja(win):
    win.agregar_cotizacion()
    assert win.tab_cot.rowCount() == 1 and all(win.tab_cot.item(0, j).text() == "" for j in range(5))
    assert "vacía" in win.tab_cot.item(0, 5).text()
    assert "biblioteca" not in win.estado.a_entradas() and mo.validar(win.estado) == []
    win.tab_cot.item(0, 2).setText("250")
    assert win.estado.a_entradas()["biblioteca"]["cotizaciones"][0]["Dc_mm"] == 250.0       # parcial: viaja y el núcleo la rechaza con mensaje
    assert mo.validar(win.estado)


def test_titulo_con_version_y_humo(win, monkeypatch, capsys):
    import desaguado.gui.ventana as v
    assert v.VERSION in win.windowTitle()
    assert v.humo() == 0
    assert "HUMO OK" in capsys.readouterr().out


def test_launcher_humo_subproceso():
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    r = subprocess.run([sys.executable, str(RAIZ / "desaguado_app.py"), "--humo"], capture_output=True, text=True, cwd=RAIZ, env=env, timeout=120)
    assert r.returncode == 0 and "HUMO OK" in r.stdout, r.stdout + r.stderr


def test_ci_workflow_y_gitignore():
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((RAIZ / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8"))
    assert "build" in wf["jobs"]
    txt = (RAIZ / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    assert '"PySide6-Essentials>=6.6"' in txt and "desaguado_app.py --humo" in txt
    assert "desaguado/_version.py" in (RAIZ / ".gitignore").read_text(encoding="utf-8")
