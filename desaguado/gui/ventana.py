"""Ventana PySide6 de Desaguador-Ciclón. Pestañas: Entradas · Resultados · Biblioteca. El cálculo corre en un hilo aparte (QThread)."""
import json
import sys

from PySide6.QtCore import QEventLoop, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QPageLayout, QPageSize, QPdfWriter, QTextDocument
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox,
                               QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from .. import dimensionamiento as dm
from ..biblioteca import cargar_biblioteca, entrada_desde_cotizacion
from ..calculo import calcular_desaguado
from ..circuito import ErrorDeDiseno
from . import modelo as mo

try:
    from .._version import VERSION      # lo escribe el CI (no se versiona)
except ImportError:
    VERSION = "desarrollo"

# paleta tomada de psd_app.py (tema oscuro)
INK, INK2, GRID, SURFACE = "#f2f2f0", "#c9c8c3", "#3d3d3a", "#1a1a19"
ROJO_FONDO, ROJO_LETRA = "#c62828", "#ffeb3b"        # ESTADO_ALTA de psd_app
NARANJA, VERDE = "#f2b632", "#2fbf71"
QSS = f"""
QWidget {{ background:{SURFACE}; color:{INK}; }}
QGroupBox {{ border:1px solid {GRID}; margin-top:10px; padding-top:8px; font-weight:600; }}
QGroupBox::title {{ subcontrol-origin: margin; left:8px; padding:0 4px; }}
QTableWidget {{ background:#2b2b2b; color:#ffffff; gridline-color:#555555; }}
QHeaderView::section {{ background:#333331; color:{INK}; border:1px solid {GRID}; padding:3px; }}
QPushButton {{ background:#333331; border:1px solid #6b6a65; padding:4px 10px; }}
QPushButton:disabled {{ color:#777; }}
QPlainTextEdit {{ background:#222221; }}
QTabBar::tab {{ padding:6px 14px; background:#262625; }} QTabBar::tab:selected {{ background:#3a3a37; }}
QToolTip {{ background:#2b2b29; color:{INK}; border:1px solid #6b6a65; }}
"""


class _Hilo(QThread):
    """Ejecuta calcular_desaguado fuera del hilo de la interfaz (la convergencia puede tardar varios segundos)."""
    listo = Signal(object)

    def __init__(self, entradas, parent=None):
        super().__init__(parent)
        self._entradas = entradas

    def run(self):
        try:
            res = calcular_desaguado(self._entradas)
        except Exception as ex:  # noqa: BLE001 - calcular_desaguado no debería lanzar; red de seguridad del hilo
            res = {"ok": False, "errores": [f"ERROR INTERNO EN EL HILO ({type(ex).__name__}): {ex}"], "avisos": []}
        self.listo.emit(res)


def _item(txt, editable=False, fondo=None, letra=None, negrita=False):
    it = QTableWidgetItem(str(txt))
    if not editable:
        it.setFlags(it.flags() & ~Qt.ItemIsEditable)
    if fondo:
        it.setBackground(QColor(fondo))
    if letra:
        it.setForeground(QColor(letra))
    if negrita:
        f = it.font()
        f.setBold(True)
        it.setFont(f)
    return it


def _tabla(cols, filas_max=None):
    t = QTableWidget(0, len(cols))
    t.setHorizontalHeaderLabels(cols)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    t.horizontalHeader().setStretchLastSection(False)
    t.verticalHeader().setVisible(False)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    return t


def _ajustar_alto(t):
    h = t.horizontalHeader().height() + 4 + sum(t.rowHeight(i) for i in range(t.rowCount()))
    t.setFixedHeight(min(h + 4, 420))


class VentanaPrincipal(QMainWindow):
    def __init__(self, estado=None):
        super().__init__()
        self.setWindowTitle(f"Desaguador-Ciclón {VERSION} — preselección PRELIMINAR")
        self.resize(1180, 820)
        self.estado = estado or mo.Estado()
        self.resultado = None
        self._hilo = None
        self._cargando = False
        self._filas = {}
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self._armar_entradas()
        self._armar_resultados()
        self._armar_biblioteca()
        self._armar_menu()
        self.tabs.addTab(self.pag_entradas, "Entradas")
        self.tabs.addTab(self.pag_resultados, "Resultados")
        self.tabs.addTab(self.pag_biblioteca, "Biblioteca")
        self.statusBar().showMessage("Sin calcular. Todos los valores son IMPUTADOS hasta que usted los confirme.")
        self._refrescar_todo()

    # ------------------------------------------------------------------ menú
    def _armar_menu(self):
        m = self.menuBar().addMenu("&Archivo")
        for txt, fn, atajo in (("&Calcular", self.calcular, "F5"), ("&Abrir caso…", self.abrir_caso, "Ctrl+O"), ("&Guardar caso…", self.guardar_caso, "Ctrl+S"),
                               ("Exportar informe (&TXT)…", lambda: self.exportar_informe(None, "txt"), None),
                               ("Exportar informe (&PDF)…", lambda: self.exportar_informe(None, "pdf"), None),
                               ("Restaurar &defectos", self.restaurar_defectos, None), ("&Salir", self.close, "Ctrl+Q")):
            a = QAction(txt, self)
            if atajo:
                a.setShortcut(atajo)
            a.triggered.connect(lambda _=False, f=fn: f())
            m.addAction(a)

    # ------------------------------------------------------------------ pestaña Entradas
    def _armar_entradas(self):
        self.pag_entradas = QWidget()
        lay = QVBoxLayout(self.pag_entradas)
        aviso = QLabel("Todos los valores parten <b>IMPUTADOS</b> (supuestos del programa, no datos de su planta). Al editar un valor pasa a <b>DATO</b>; "
                       "desmarque «dato» para volver al valor imputado. Solo los datos viajan al cálculo; el resto lo imputa el núcleo y lo lista como supuesto.")
        aviso.setWordWrap(True)
        lay.addWidget(aviso)
        cont = QWidget()
        cl = QVBoxLayout(cont)
        for titulo, campos in mo.GRUPOS:
            gb = QGroupBox(titulo)
            g = QGridLayout(gb)
            for i, c in enumerate(campos):
                lab = QLabel(c.etiqueta)
                lab.setToolTip(c.ayuda or c.etiqueta)
                ed = self._editor(c)
                ed.setToolTip(c.ayuda or c.etiqueta)
                uni = QLabel(c.unidad)
                chk = QCheckBox("dato")
                est = QLabel()
                est.setMinimumWidth(80)
                chk.toggled.connect(lambda on, k=c.clave: self._toggle_dato(k, on))
                self._filas[c.clave] = (ed, chk, est)
                for j, w in enumerate((lab, ed, uni, chk, est)):
                    g.addWidget(w, i, j)
            g.setColumnStretch(0, 3)
            cl.addWidget(gb)
        # granulometría
        gb = QGroupBox("Granulometría de la alimentación fresca (clases)")
        gl = QVBoxLayout(gb)
        self.tab_gran = _tabla(["Tamaño de clase [µm] (límite superior)", "% en la clase"])
        self.tab_gran.setMaximumHeight(240)
        self.tab_gran.cellChanged.connect(self._gran_editada)
        self.chk_gran = QCheckBox("dato (granulometría ingresada por el usuario)")
        self.chk_gran.toggled.connect(self._toggle_gran)
        self.est_gran = QLabel()
        h = QHBoxLayout()
        h.addWidget(self.chk_gran)
        h.addWidget(self.est_gran)
        h.addStretch()
        gl.addLayout(h)
        gl.addWidget(self.tab_gran)
        cl.addWidget(gb)
        self.chk_sens = QCheckBox("Incluir tabla de sensibilidad a la abertura del harnero (más lenta)")
        self.chk_sens.setChecked(True)
        self.chk_sens.toggled.connect(lambda on: setattr(self.estado, "sensibilidad", on))
        cl.addWidget(self.chk_sens)
        cl.addStretch()
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(cont)
        lay.addWidget(sc, 1)
        self.lbl_valid = QLabel()
        self.lbl_valid.setWordWrap(True)
        lay.addWidget(self.lbl_valid)
        fila = QHBoxLayout()
        self.btn_calc = QPushButton("Calcular (F5)")
        self.btn_calc.clicked.connect(self.calcular)
        self.btn_rest = QPushButton("Restaurar defectos")
        self.btn_rest.clicked.connect(self.restaurar_defectos)
        self.barra = QProgressBar()
        self.barra.setRange(0, 0)
        self.barra.setVisible(False)
        self.barra.setMaximumWidth(220)
        for w in (self.btn_calc, self.btn_rest, self.barra):
            fila.addWidget(w)
        fila.addStretch()
        lay.addLayout(fila)

    def _editor(self, c):
        if c.tipo == "choice":
            w = QComboBox()
            for txt, val in c.opciones:
                w.addItem(txt, val)
            w.currentIndexChanged.connect(lambda _=0, k=c.clave: self._valor_editado(k))
        elif c.tipo == "bool":
            w = QCheckBox()
            w.toggled.connect(lambda _=False, k=c.clave: self._valor_editado(k))
        elif c.tipo == "int":
            w = QSpinBox()
            w.setRange(int(c.minimo), int(c.maximo))
            w.valueChanged.connect(lambda _=0, k=c.clave: self._valor_editado(k))
        else:
            w = QDoubleSpinBox()
            w.setDecimals(c.decimales)
            w.setRange(-1e9, 1e9)         # el rango plausible lo valida el núcleo y muestra el mensaje (no se recorta en silencio)
            w.setSingleStep(10 ** (-max(c.decimales - 1, 0)))
            w.valueChanged.connect(lambda _=0, k=c.clave: self._valor_editado(k))
        return w

    @staticmethod
    def _leer(ed, c):
        if c.tipo == "choice":
            return ed.currentData()
        if c.tipo == "bool":
            return ed.isChecked()
        return ed.value()

    @staticmethod
    def _escribir(ed, c, v):
        if c.tipo == "choice":
            ed.setCurrentIndex(max(ed.findData(v), 0))
        elif c.tipo == "bool":
            ed.setChecked(bool(v))
        else:
            ed.setValue(v)

    def _valor_editado(self, clave):
        if self._cargando:
            return
        ed, chk, _ = self._filas[clave]
        self.estado.valores[clave] = self._leer(ed, mo.CAMPOS[clave])
        if not chk.isChecked():
            chk.setChecked(True)            # dispara _toggle_dato (ya con el valor nuevo)
        else:
            self._validar()

    def _toggle_dato(self, clave, on):
        if self._cargando:
            return
        c = mo.CAMPOS[clave]
        self.estado.es_dato[clave] = on
        if not on:
            self.estado.valores[clave] = c.defecto
            self._cargando = True
            self._escribir(self._filas[clave][0], c, c.defecto)
            self._cargando = False
        self._pintar_estado(clave)
        self._validar()

    def _pintar_estado(self, clave):
        _, chk, est = self._filas[clave]
        dato = self.estado.es_dato[clave]
        est.setText("DATO" if dato else "imputado")
        est.setStyleSheet(f"color:{VERDE if dato else NARANJA}; font-weight:600;")

    def _gran_editada(self, fila, col):
        if self._cargando:
            return
        try:
            tam = [float(self.tab_gran.item(i, 0).text().replace(",", ".")) for i in range(self.tab_gran.rowCount())]
            pct = [float(self.tab_gran.item(i, 1).text().replace(",", ".")) for i in range(self.tab_gran.rowCount())]
        except (ValueError, AttributeError):
            self.lbl_valid.setText("<span style='color:#ef5350'>Granulometría: hay una celda que no es número.</span>")
            return
        self.estado.granulometria = {"tamanos_um": tam, "pct": pct}
        if not self.chk_gran.isChecked():
            self.chk_gran.setChecked(True)
        else:
            self._validar()

    def _toggle_gran(self, on):
        if self._cargando:
            return
        self.estado.gran_es_dato = on
        if not on:
            self.estado.granulometria = mo.granulometria_defecto()
            self._poblar_gran()
        self._pintar_gran()
        self._validar()

    def _pintar_gran(self):
        d = self.estado.gran_es_dato
        self.est_gran.setText("DATO" if d else "imputado (demostración: Rosin-Rammler P80 = 150 µm)")
        self.est_gran.setStyleSheet(f"color:{VERDE if d else NARANJA}; font-weight:600;")

    def _poblar_gran(self):
        self._cargando = True
        g = self.estado.granulometria
        self.tab_gran.setRowCount(len(g["pct"]))
        for i, (t, p) in enumerate(zip(g["tamanos_um"], g["pct"], strict=False)):
            self.tab_gran.setItem(i, 0, _item(f"{t:g}", True))
            self.tab_gran.setItem(i, 1, _item(f"{p:.4f}".rstrip("0").rstrip("."), True))
        self._cargando = False

    def _validar(self):
        errs = mo.validar(self.estado)
        if errs:
            self.lbl_valid.setText("<b style='color:#ef5350'>Entradas no válidas:</b><br>" + "<br>".join("• " + e.replace("<", "&lt;") for e in errs))
        else:
            imp = len(self.estado.imputados())
            self.lbl_valid.setText(f"<span style='color:{VERDE}'>Entradas válidas.</span> {imp} valores siguen IMPUTADOS (se listarán como supuestos).")
        return errs

    def _refrescar_todo(self):
        self._cargando = True
        for k, c in mo.CAMPOS.items():
            self._escribir(self._filas[k][0], c, self.estado.valores[k])
            self._filas[k][1].setChecked(self.estado.es_dato[k])
        self.chk_sens.setChecked(self.estado.sensibilidad)
        self.chk_gran.setChecked(self.estado.gran_es_dato)
        self._cargando = False
        for k in mo.CAMPOS:
            self._pintar_estado(k)
        self._poblar_gran()
        self._pintar_gran()
        self._poblar_biblioteca()
        self._validar()

    def restaurar_defectos(self):
        self.estado.restaurar_defectos()
        self._refrescar_todo()
        self.statusBar().showMessage("Defectos restaurados: todo vuelve a IMPUTADO.")

    # ------------------------------------------------------------------ pestaña Resultados
    def _armar_resultados(self):
        self.pag_resultados = QWidget()
        lay = QVBoxLayout(self.pag_resultados)
        self.lbl_caja = QLabel(dm.CAJA_ANTES_DE_USAR.replace("<", "&lt;").replace("\n", "<br>").replace("=== ANTES DE USAR ESTE RESULTADO ===", "<b>ANTES DE USAR ESTE RESULTADO</b>")
                               .replace("==================================", ""))
        self.lbl_caja.setTextFormat(Qt.RichText)
        self.lbl_caja.setWordWrap(True)
        self.lbl_caja.setStyleSheet(f"border:2px solid {ROJO_FONDO}; padding:6px; background:#2a1a1a;")
        lay.addWidget(self.lbl_caja)                       # SIEMPRE visible: fuera del área con scroll
        self.lbl_banner = QLabel("Sin resultados todavía. Use la pestaña Entradas → Calcular.")
        self.lbl_banner.setWordWrap(True)
        lay.addWidget(self.lbl_banner)
        self.sub = QTabWidget()
        self.cont_res = QWidget()
        self.lay_res = QVBoxLayout(self.cont_res)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(self.cont_res)
        self.txt_informe = QPlainTextEdit()
        self.txt_informe.setReadOnly(True)
        self.txt_informe.setFont(QFont("Monospace", 9))
        self.sub.addTab(sc, "Resumen")
        self.sub.addTab(self.txt_informe, "Informe completo")
        lay.addWidget(self.sub, 1)
        fila = QHBoxLayout()
        for txt, fn in (("Exportar TXT…", lambda: self.exportar_informe(None, "txt")), ("Exportar PDF…", lambda: self.exportar_informe(None, "pdf"))):
            b = QPushButton(txt)
            b.clicked.connect(lambda _=False, f=fn: f())
            fila.addWidget(b)
        fila.addStretch()
        lay.addLayout(fila)

    def _limpiar_res(self):
        while self.lay_res.count():
            w = self.lay_res.takeAt(0).widget()
            if w:
                w.deleteLater()

    def _titulo(self, txt):
        lab = QLabel(f"<b>{txt}</b>")
        lab.setStyleSheet("font-size:13px; padding-top:8px;")
        self.lay_res.addWidget(lab)

    def _texto(self, txt, color=None):
        lab = QLabel(txt)
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.RichText)
        if color:
            lab.setStyleSheet(f"color:{color};")
        self.lay_res.addWidget(lab)
        return lab

    def mostrar_resultado(self, res):
        self.resultado = res
        self._limpiar_res()
        self.txt_informe.setPlainText(mo.texto_informe(res, self.estado))
        esc = lambda s: str(s).replace("<", "&lt;")  # noqa: E731
        if not res.get("ok"):
            self.lbl_banner.setText("<b style='color:#ef5350'>DISEÑO NO REALIZADO</b>")
            self._titulo("Errores")
            for e in res.get("errores", []):
                self._texto("• " + esc(e), "#ef5350")
            self.lay_res.addStretch()
            return
        mot = res.get("motivos_preliminar", [])
        self.lbl_banner.setText(f"<b style='color:{ROJO_LETRA}; background:{ROJO_FONDO}'>&nbsp;RESULTADO PRELIMINAR — NO usar para decidir compra.&nbsp;</b> "
                                f"Motivos: {esc('; '.join(mot))}.")
        if not res.get("convergio"):
            cajaconv = self._texto(
                "<b>⚠ EL DISEÑO NO CONVERGIÓ.</b> Los cortes con que se resolvió el circuito NO coinciden con los de los ciclones elegidos: los caudales y Cv de diseño de las "
                "baterías <b>no son consistentes</b> con el balance que se muestra. <b>El balance «cierra» igual</b> (cierra para cualquier valor de los cortes: no prueba "
                "consistencia). Causa habitual: la selección discreta (modelo, n entero) oscila. <b>No use estos diámetros</b>; amplíe la biblioteca, la tolerancia o ingrese cotizaciones.")
            cajaconv.setStyleSheet(f"border:2px solid {ROJO_FONDO}; background:{ROJO_FONDO}; color:{ROJO_LETRA}; padding:6px; font-size:13px;")
        elif any(h.get("congelado") for h in res["historial"]):
            self._texto("<b>Nota:</b> la selección oscilaba entre dos diseños; se FIJÓ el diseño de ambas baterías y se convergió solo en los cortes (ver avisos).", NARANJA)
        o = res["objetivo_jorge"]
        self._titulo("Objetivo del circuito")
        self._texto(f"% sólidos del <b>OF2</b> (2ª batería, vuelve a planta; objetivo: el menor): <b>{o['cw_of2_pct']:.1f} %</b> &nbsp;|&nbsp; "
                    f"% sólidos del over del harnero: <b>{o['cw_over_pct']:.1f} %</b> (<b>ENTRADA</b>, no resultado).")
        self._texto(("Parámetros: tolerancia de d50c %g (defecto %g); reserva %g; ΔP %g–%g kPa." % (
            res["tolerancia"], dm.TOLERANCIA_DEFECTO, res["reserva"], res["dP_rango"][0], res["dP_rango"][1])) +
            ("  <b style='color:%s'>Tolerancia distinta del defecto.</b>" % NARANJA if abs(res["tolerancia"] - dm.TOLERANCIA_DEFECTO) > 1e-12 else ""))
        sol = res["solucion"]
        self._titulo(f"Balance del circuito ({'convergió' if res['convergio'] else 'NO convergió'} en {len(res['historial'])} iteraciones)")
        t = _tabla(["Corriente", "Sólidos [t/h]", "Agua [t/h]", "% sólidos peso", "Q [L/s]", "Cv [% vol]"])
        nombres = {"F": "Alimentación fresca", "A": "Alimentación al harnero", "OV": "Over del harnero (relave)", "US": "Under del harnero → batería 1",
                   "UF1": "Underflow batería 1", "OF1": "Overflow batería 1 → batería 2", "UF2": "Underflow batería 2", "OF2": "Overflow batería 2 → planta"}
        for k, nom in nombres.items():
            c = sol["corrientes"][k]
            t.insertRow(t.rowCount())
            for j, v in enumerate((nom, f"{c['s_th']:.2f}", f"{c['w_th']:.2f}", f"{c['cw_pct']:.1f}", f"{c['q_Ls']:.1f}", f"{c['cv_pct']:.1f}")):
                t.setItem(t.rowCount() - 1, j, _item(v))
        _ajustar_alto(t)
        self.lay_res.addWidget(t)
        bg = res.get("balance_global")
        if bg:
            self._texto(("Balance global de sólidos y agua: <b style='color:%s'>cierra</b> (por construcción: no prueba que el diseño haya convergido)" % VERDE) if bg["cierra"] else
                        "<b style='color:#ef5350'>El balance global NO cierra</b> (déficit sólidos %.3g, agua %.3g t/h)" % (bg["deficit_solidos_th"], bg["deficit_agua_th"]))
        self._texto(f"Carga circulante UF1 {sol['carga_circulante_UF1_pct']:.0f} %, UF2 {sol['carga_circulante_UF2_pct']:.0f} %. Los % de sólidos de UF1/UF2 resultan de "
                    "Rf y m supuestos, NO de la geometría del ápex: son una alerta, no un resultado.")
        for nom, titulo in (("bateria1", "Batería 1 (under del harnero → UF1 vuelve al harnero)"), ("bateria2", "Batería 2 (OF1 → OF2 retorna a planta)")):
            self._bateria(res, nom, titulo)
        self._titulo("Avisos")
        avisos = list(res.get("avisos", [])) + [a for n in ("bateria1", "bateria2") for a in res["baterias"][n]["avisos"] + res["baterias"][n].get("avisos_operacion", [])]
        self._texto("<br>".join("• " + esc(a) for a in dict.fromkeys(avisos)) or "Sin avisos.")
        self._titulo("Faltantes")
        falt = list(dict.fromkeys(f for n in ("bateria1", "bateria2") for f in res["baterias"][n]["faltan"]))
        self._texto("<br>".join("• " + esc(f) for f in falt) or "Sin faltantes.")
        sens = res.get("sensibilidad")
        if sens and sens["filas"]:
            self._titulo("Sensibilidad a la abertura del harnero (dato de mayor sensibilidad) — " + esc(sens["nota"]))
            t = _tabla(["Abertura [µm]", "CC UF1 [%]", "CC UF2 [%]", "Dc B1 [cm] (n)", "Dc B2 [cm] (n)", "% sólidos OF2"])
            for f in sens["filas"]:
                t.insertRow(t.rowCount())
                if not f["ok"]:
                    vals = (f"{f['apertura_um']:g}", "ERROR: " + f["error"], "", "", "", "")
                else:
                    cel = lambda b: f"{b['Dc_cm']:.1f}{'*' if b['teorico'] else ''} ({b['n'] or '-'})"  # noqa: E731
                    vals = (f"{f['apertura_um']:g}", f"{f['cc1_pct']:.0f}", f"{f['cc2_pct']:.0f}", cel(f["bateria1"]), cel(f["bateria2"]), f"{f['cw_of2_pct']:.1f}")
                for j, v in enumerate(vals):
                    t.setItem(t.rowCount() - 1, j, _item(v))
            _ajustar_alto(t)
            self.lay_res.addWidget(t)
            self._texto("* = diámetro teórico a 50 kPa (sin candidato de biblioteca). Los diámetros dependen de la biblioteca cargada.")
        self._titulo("Supuestos imputados")
        self._texto("<pre>" + esc(res["registro"].texto()) + "</pre>")
        self.lay_res.addStretch()

    def _bateria(self, res, nom, titulo):
        p = res["baterias"][nom]
        self._titulo(titulo)
        self._texto(f"Alimenta {p['alimentacion']['q_Ls']:.1f} L/s, Cv {p['alimentacion']['cv_pct']:.1f} %, sólidos {p['alimentacion']['s_th']:.1f} t/h.")
        cands = p["candidatos"]
        if not cands:
            self._texto("<b style='color:#ef5350'>SIN candidatos.</b> " + " ".join(f.replace("<", "&lt;") for f in p["faltan"][:1]))
            return
        t = _tabla(["", "Marca", "Modelo", "Dc [cm]", "n operando", "n + reserva", "ΔP [kPa]", "d50c real [µm]", "Desv. [%]", "Estado datos", "Origen"])
        for i, c in enumerate(cands):
            t.insertRow(i)
            fic = c["fixture"]
            fondo, letra = (ROJO_FONDO, ROJO_LETRA) if fic else (None, None)
            vals = ("★" if i == 0 else "", c["marca"], c["modelo"], f"{c['Dc_cm']:g}", c["n_operando"], c["n_total_reserva"], f"{c['dP_kPa']:.0f}",
                    f"{c['d50c_real_um']:.0f}", f"{100 * c['desviacion']:+.0f}", c["estado_datos"], "FICTICIO" if fic else ("cotización" if "cotizaci" in str(c["fuente"]).lower() else "biblioteca"))
            for j, v in enumerate(vals):
                it = _item(v, fondo=fondo, letra=letra, negrita=(i == 0))
                it.setToolTip(str(c["fuente"]) + (f" | {c['nota']}" if c.get("nota") else "") + (f" | {c['aviso']}" if c.get("aviso") else ""))
                t.setItem(i, j, it)
        _ajustar_alto(t)
        self.lay_res.addWidget(t)
        r = res["resumen_baterias"][nom]["comparacion_nageswararao"]
        if r["estado"] == "comparado":
            self._texto(f"Nageswararao: ΔP {r['dP_nr_kPa']:.0f} kPa ({r['dif_dP_pct']:+.0f} %), d50c {r['d50c_nr_um']:.0f} µm ({r['dif_d50c_pct']:+.0f} %). {r['banner']}")
        else:
            self._texto(f"Nageswararao: {r['estado']}. " + " ".join(r["avisos"][:1]).replace("<", "&lt;"))
        if p.get("rechazadas"):
            self._texto(f"{len(p['rechazadas'])} entradas de la biblioteca rechazadas (p. ej. sin curva Q–ΔP): ver pestaña Biblioteca.")

    # ------------------------------------------------------------------ cálculo en hilo aparte
    def calcular(self):
        if self._hilo is not None and self._hilo.isRunning():
            return
        errs = self._validar()
        if errs:
            self.tabs.setCurrentWidget(self.pag_entradas)
            self.statusBar().showMessage("Corrija las entradas marcadas antes de calcular.")
            return
        self.btn_calc.setEnabled(False)
        self.barra.setVisible(True)
        self.statusBar().showMessage("Calculando… (la ventana sigue activa)")
        self._hilo = _Hilo(self.estado.a_entradas(), self)
        self._hilo.listo.connect(self._calculo_listo)
        self._hilo.finished.connect(self._hilo_termino)
        self._hilo.start()

    def _calculo_listo(self, res):
        self.mostrar_resultado(res)
        self.tabs.setCurrentWidget(self.pag_resultados)
        self.statusBar().showMessage(("Listo (PRELIMINAR)." if res.get("convergio") else "ATENCIÓN: el diseño NO convergió; no use los diámetros.") if res.get("ok") else "Cálculo no realizado: ver errores.")

    def _hilo_termino(self):
        self.btn_calc.setEnabled(True)
        self.barra.setVisible(False)

    def esperar_calculo(self, ms=60000):
        """Para pruebas y scripts: procesa eventos hasta que termine el hilo."""
        t = QTimer()
        t.setSingleShot(True)
        loop = QEventLoop()
        t.timeout.connect(loop.quit)
        if self._hilo is not None:
            self._hilo.finished.connect(loop.quit)
            if self._hilo.isRunning():
                t.start(ms)
                loop.exec()
        QApplication.processEvents()
        return self.resultado

    # ------------------------------------------------------------------ pestaña Biblioteca
    def _armar_biblioteca(self):
        self.pag_biblioteca = QWidget()
        lay = QVBoxLayout(self.pag_biblioteca)
        self.lbl_lib = QLabel()
        self.lbl_lib.setWordWrap(True)
        lay.addWidget(self.lbl_lib)
        fila = QHBoxLayout()
        for txt, fn in (("Cargar biblioteca JSON…", self.cargar_biblioteca_json), ("Usar biblioteca del repo", self.usar_biblioteca_repo),
                        ("Agregar ciclones DEMO (FICTICIOS)", self.agregar_demo), ("Agregar ciclón", self.agregar_ciclon),
                        ("Quitar ciclón del usuario", self.quitar_ciclon), ("Guardar biblioteca combinada…", self.guardar_biblioteca)):
            b = QPushButton(txt)
            b.clicked.connect(lambda _=False, f=fn: f())
            fila.addWidget(b)
        fila.addStretch()
        lay.addLayout(fila)
        lay.addWidget(QLabel("<b>Ciclones</b> — filas de la biblioteca base solo lectura; las del usuario/DEMO se editan. Capacidad: «ΔP_kPa:Q_L/s» por UN ciclón, separados por «;»."))
        self.tab_lib = _tabla(["Origen", "Marca", "Modelo", "Dc [cm]", "Factor geom.", "Capacidad [kPa:L/s por ciclón]", "Estado", "Ficticio", "¿Utilizable?"])
        self.tab_lib.cellChanged.connect(self._lib_editada)
        lay.addWidget(self.tab_lib, 3)
        lay.addWidget(QLabel("<b>Cotizaciones</b> — datos del fabricante: <b>Q es el caudal POR UN ciclón</b> (no de la batería), a una presión. Un punto solo vale a su caudal nominal ±5 %."))
        self.tab_cot = _tabla(["Marca", "Modelo", "Dc [mm]", "ΔP [psi]", "Q por ciclón [m³/h]", "Avisos"])
        self.tab_cot.cellChanged.connect(self._cot_editada)
        lay.addWidget(self.tab_cot, 2)
        fila = QHBoxLayout()
        b1, b2 = QPushButton("Agregar cotización"), QPushButton("Quitar cotización")
        b1.clicked.connect(self.agregar_cotizacion)
        b2.clicked.connect(self.quitar_cotizacion)
        fila.addWidget(b1)
        fila.addWidget(b2)
        fila.addStretch()
        lay.addLayout(fila)

    def _base(self):
        try:
            lib, info = cargar_biblioteca(self.estado.biblioteca_ruta)
            return lib, info
        except (ErrorDeDiseno, OSError, ValueError) as e:
            return [], {"ruta": None, "errores_esquema": [str(e)], "n_base": 0, "sin_uso": [], "avisos": []}

    def _poblar_biblioteca(self):
        self._cargando = True
        base, info = self._base()
        self._n_base = len(base)
        self.lbl_lib.setText(f"Biblioteca base: <b>{info.get('ruta') or '(no disponible)'}</b> — {len(base)} ciclones, ninguno con curva Q–ΔP salvo que usted la agregue. "
                             + ("<span style='color:#ef5350'>Errores de esquema: " + "; ".join(info["errores_esquema"]).replace("<", "&lt;") + "</span>" if info["errores_esquema"] else ""))
        filas = [("Base", b, False) for b in base] + [("DEMO" if e.get("fixture") else "Usuario", e, True) for e in self.estado.extras]
        self.tab_lib.setRowCount(len(filas))
        for i, (orig, b, ed) in enumerate(filas):
            fic = bool(b.get("fixture"))
            fondo, letra = (ROJO_FONDO, ROJO_LETRA) if fic else (None, None)
            mot = dm.validar_entrada_biblioteca(b)
            cells = [(orig, False), (b.get("marca", ""), ed), (b.get("modelo", ""), ed), (b.get("Dc_cm", ""), ed), (b.get("factor_geom", 1.0), ed),
                     (mo.formatear_capacidad(b.get("capacidad") or ([b["capacidad_puntual"]] if b.get("capacidad_puntual") else None)), ed),
                     (b.get("estado", "S"), ed), ("FICTICIO" if fic else "no", False), ("sí" if not mot else "no: " + "; ".join(mot), False)]
            for j, (v, e) in enumerate(cells):
                it = _item(v, e, fondo, letra)
                if j == 8 and mot:
                    it.setToolTip("; ".join(mot))
                self.tab_lib.setItem(i, j, it)
        self.tab_cot.setRowCount(len(self.estado.cotizaciones))
        for i, c in enumerate(self.estado.cotizaciones):
            for j, k in enumerate(("marca", "modelo", "Dc_mm", "dP_psi", "Q_m3h")):
                self.tab_cot.setItem(i, j, _item(c.get(k, ""), True))
            self.tab_cot.setItem(i, 5, _item(self._avisos_cot(c)))
        self._cargando = False

    def _avisos_cot(self, c):
        if mo.fila_cotizacion_vacia(c):
            return "fila vacía (se ignora)"
        try:
            e = entrada_desde_cotizacion({k: c[k] for k in ("marca", "modelo", "Dc_mm", "dP_psi", "Q_m3h") if c.get(k) not in (None, "")})
            return " ".join(e["avisos"]) or "ok"
        except ErrorDeDiseno as ex:
            return str(ex)

    def _lib_editada(self, fila, col):
        if self._cargando or fila < self._n_base:
            return
        i = fila - self._n_base
        g = lambda j: self.tab_lib.item(fila, j).text().strip()  # noqa: E731
        try:
            e = dict(self.estado.extras[i])
            e.update(marca=g(1), modelo=g(2), Dc_cm=float(g(3).replace(",", ".")), factor_geom=float(g(4).replace(",", ".")), estado=g(6).upper() or "S")
            cap = mo.parsear_capacidad(g(5))
            e.pop("capacidad", None)
            e.pop("capacidad_puntual", None)
            if cap and len(cap) >= 2:
                e["capacidad"] = cap
            elif cap:
                e["capacidad_puntual"] = cap[0]
            e.setdefault("fuente", "Ingresado por el usuario (no verificado por el programa)")
            self.estado.extras[i] = e
            self.statusBar().showMessage("Ciclón actualizado.")
        except (ValueError, IndexError) as ex:
            self.statusBar().showMessage(f"Fila no válida: {ex}")
        self._poblar_biblioteca()
        self._validar()

    def _cot_editada(self, fila, col):
        if self._cargando:
            return
        c = {}
        for j, k in enumerate(("marca", "modelo", "Dc_mm", "dP_psi", "Q_m3h")):
            it = self.tab_cot.item(fila, j)
            v = it.text().strip().replace(",", ".") if it else ""
            if k in ("Dc_mm", "dP_psi", "Q_m3h"):
                try:
                    v = float(v)
                except ValueError:
                    v = v          # texto no numérico: el aviso de la fila lo dirá
            c[k] = v
        self.estado.cotizaciones[fila] = c
        self._cargando = True
        self.tab_cot.setItem(fila, 5, _item(self._avisos_cot(c)))
        self._cargando = False
        self._validar()

    def agregar_cotizacion(self):
        self.estado.cotizaciones.append({"marca": "", "modelo": "", "Dc_mm": "", "dP_psi": "", "Q_m3h": ""})      # fila vacía: sin valores de ejemplo
        self._poblar_biblioteca()

    def quitar_cotizacion(self):
        f = self.tab_cot.currentRow()
        if 0 <= f < len(self.estado.cotizaciones):
            del self.estado.cotizaciones[f]
            self._poblar_biblioteca()
            self._validar()

    def agregar_ciclon(self):
        self.estado.extras.append({"marca": "Usuario", "modelo": f"U{len(self.estado.extras) + 1}", "Dc_cm": 25.0, "factor_geom": 1.0, "estado": "S",
                                   "fuente": "Ingresado por el usuario (no verificado por el programa)"})
        self._poblar_biblioteca()

    def quitar_ciclon(self):
        i = self.tab_lib.currentRow() - self._n_base
        if 0 <= i < len(self.estado.extras):
            del self.estado.extras[i]
            self._poblar_biblioteca()
            self._validar()

    def agregar_demo(self):
        nombres = {(e.get("marca"), e.get("modelo")) for e in self.estado.extras}
        self.estado.extras += [e for e in mo.ciclones_demo() if (e.get("marca"), e.get("modelo")) not in nombres]
        self._poblar_biblioteca()
        self.statusBar().showMessage("Se agregaron ciclones DEMO: son FICTICIOS (en rojo) y no representan a ningún fabricante.")

    def cargar_biblioteca_json(self, ruta=None):
        ruta = ruta or QFileDialog.getOpenFileName(self, "Biblioteca de ciclones (JSON)", "", "JSON (*.json)")[0]
        if ruta:
            try:
                cargar_biblioteca(ruta)
            except (ErrorDeDiseno, OSError, ValueError) as e:
                QMessageBox.warning(self, "Biblioteca", f"No se pudo cargar: {e}")
                return
            self.estado.biblioteca_ruta = ruta
            self._poblar_biblioteca()

    def usar_biblioteca_repo(self):
        self.estado.biblioteca_ruta = None
        self._poblar_biblioteca()

    def guardar_biblioteca(self, ruta=None):
        ruta = ruta or QFileDialog.getSaveFileName(self, "Guardar biblioteca combinada", f"biblioteca_{mo.fecha_hoy()}.json", "JSON (*.json)")[0]
        if ruta:
            base, _ = self._base()
            doc = {"version_esquema": 2, "fecha": mo.fecha_hoy(), "advertencia": "Biblioteca combinada guardada por la interfaz. EDITABLE. Entradas FICTICIAS marcadas fixture=true.",
                   "ciclones": [dict(b, tipo=b.get("tipo", "ciclon")) for b in base + self.estado.extras]}
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=1, ensure_ascii=False)
            self.statusBar().showMessage(f"Biblioteca guardada en {ruta}")

    # ------------------------------------------------------------------ casos e informes
    def guardar_caso(self, ruta=None):
        ruta = ruta or QFileDialog.getSaveFileName(self, "Guardar caso", f"caso_{mo.fecha_hoy()}.json", "JSON (*.json)")[0]
        if ruta:
            mo.guardar_caso(self.estado, ruta)
            self.statusBar().showMessage(f"Caso guardado en {ruta}")

    def abrir_caso(self, ruta=None):
        ruta = ruta or QFileDialog.getOpenFileName(self, "Abrir caso", "", "JSON (*.json)")[0]
        if ruta:
            try:
                mo.cargar_caso(self.estado, ruta)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
                QMessageBox.warning(self, "Abrir caso", f"No se pudo leer el caso: {e}")
                return False
            self._refrescar_todo()
            self.statusBar().showMessage(f"Caso cargado: {ruta}")
            return True

    def exportar_informe(self, ruta=None, formato="txt"):
        if self.resultado is None:
            QMessageBox.information(self, "Informe", "Todavía no hay resultados: calcule primero.")
            return False
        ruta = ruta or QFileDialog.getSaveFileName(self, "Exportar informe", f"informe_{mo.fecha_hoy()}.{formato}", f"{formato.upper()} (*.{formato})")[0]
        if not ruta:
            return False
        texto = mo.texto_informe(self.resultado, self.estado)
        if formato == "pdf":
            doc = QTextDocument()
            doc.setDefaultFont(QFont("Monospace", 7))
            doc.setPlainText(texto)
            w = QPdfWriter(ruta)
            w.setPageSize(QPageSize(QPageSize.A4))
            w.setPageOrientation(QPageLayout.Landscape)
            doc.print_(w)
        else:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(texto)
        self.statusBar().showMessage(f"Informe exportado: {ruta}")
        return True

    def closeEvent(self, ev):
        if self._hilo is not None and self._hilo.isRunning():
            self._hilo.wait(120000)
        super().closeEvent(ev)


def humo():
    """Prueba de humo (CI): crea la ventana, calcula el caso demo con ciclones FICTICIOS y confirma un resultado completo. Devuelve el código de salida."""
    app = QApplication.instance() or QApplication(sys.argv[:1])
    w = VentanaPrincipal()
    w.agregar_demo()
    w.calcular()
    res = w.esperar_calculo()
    base_ok = w._n_base > 0            # la biblioteca de datos (biblioteca/ciclones.json) se encontró: comprueba el empaquetado
    ok = bool(res and res.get("ok") and res.get("completo") and res.get("convergio") and w.lbl_banner.text() and base_ok)
    w.close()
    del app
    print(f"HUMO OK (versión {VERSION})" if ok else f"HUMO FALLA: {(res or {}).get('errores') or ('biblioteca base no encontrada' if not base_ok else 'resultado incompleto o sin convergencia')}")
    return 0 if ok else 1


def main(argv=None):
    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setStyleSheet(QSS)
    w = VentanaPrincipal()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
