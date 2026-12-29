"""Lanzador delgado de Desaguador-Ciclón (también es el punto de entrada de PyInstaller).
Uso:  python desaguado_app.py            abre la ventana
      python desaguado_app.py --humo     prueba de humo: crea la ventana (offscreen), calcula el caso demo, imprime «HUMO OK» y sale con 0
"""
import os
import sys


def main(argv):
    if "--humo" in argv:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from desaguado.gui.ventana import humo
        return humo()
    from desaguado.gui.ventana import main as abrir
    return abrir(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
