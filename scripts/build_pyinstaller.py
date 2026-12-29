"""Empaqueta Desaguado-Ciclon con PyInstaller. Uso: python scripts/build_pyinstaller.py [--entrada desaguado_app.py]
Datos incluidos: biblioteca/*.json, casos/*.json, parametros/*.json (solo ejemplos/datos de fabricante ya versionados).
Se EXCLUYE todo lo demás (resultados reales, planillas, .env, etc.): solo se copian archivos de la lista blanca."""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LISTA_BLANCA = {"biblioteca": "*.json", "casos": "ejemplo*.json", "parametros": "*.json"}
SEP = os.pathsep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default="desaguado_app.py")
    ap.add_argument("--nombre", default="Desaguado_Ciclon")
    a = ap.parse_args()
    stage = RAIZ / "build" / "datos"
    shutil.rmtree(stage, ignore_errors=True)
    args = []
    for carpeta, patron in LISTA_BLANCA.items():
        for f in sorted((RAIZ / carpeta).glob(patron)):
            dst = stage / carpeta
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst / f.name)
        if (stage / carpeta).exists():
            args += ["--add-data", f"{stage / carpeta}{SEP}{carpeta}"]
    cmd = [sys.executable, "-m", "PyInstaller", "--windowed", "--noconfirm", "--name", a.nombre,
           "--exclude-module", "tkinter", "--exclude-module", "PySide6.QtWebEngineCore", *args, a.entrada]
    print(" ".join(cmd))
    sys.exit(subprocess.call(cmd, cwd=RAIZ))


if __name__ == "__main__":
    main()
