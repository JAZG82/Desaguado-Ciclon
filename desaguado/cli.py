"""CLI: python -m desaguado caso.json [--json salida.json] [--lib carpeta_o_archivo] [--sin-sensibilidad]"""
import argparse
import json
import sys

from .calculo import calcular_desaguado, informe_completo


def _limpio(o):
    if isinstance(o, dict):
        return {str(k): _limpio(v) for k, v in o.items() if k not in ("registro",)}
    if isinstance(o, (list, tuple)):
        return [_limpio(x) for x in o]
    if isinstance(o, float) and o != o:
        return None
    if isinstance(o, (int, float, str, bool)) or o is None:
        return o
    return str(o)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="desaguado", description="Preselección PRELIMINAR de ciclones de desaguado (no usa datos de planta).")
    ap.add_argument("caso", help="JSON de entradas (ver casos/ejemplo_demostrativo.json)")
    ap.add_argument("--json", help="guardar el resultado completo en este archivo JSON")
    ap.add_argument("--lib", help="biblioteca de ciclones (carpeta con ciclones.json, o el archivo)")
    ap.add_argument("--sin-sensibilidad", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.caso, encoding="utf-8") as f:
            ent = json.load(f)
    except (OSError, ValueError) as e:
        print(f"No se pudo leer {a.caso}: {e}", file=sys.stderr)
        return 2
    if a.lib:
        ent.setdefault("biblioteca", {})["ruta"] = a.lib
    if a.sin_sensibilidad:
        ent["sensibilidad"] = False
    res = calcular_desaguado(ent)
    print(informe_completo(res))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(_limpio(res), f, indent=1, ensure_ascii=False)
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
