"""Registro de datos y supuestos. Todo valor imputado queda registrado y se muestra en la salida (nada se inventa en silencio)."""


class Registro:
    def __init__(self):
        self.items = {}   # nombre -> {"valor", "origen": "dato"|"supuesto", "nota"}

    def dato(self, nombre, valor):
        self.items[nombre] = {"valor": valor, "origen": "dato", "nota": ""}

    def imputar(self, nombre, valor, nota):
        self.items[nombre] = {"valor": valor, "origen": "supuesto", "nota": nota}

    def supuestos(self):
        return {k: v for k, v in self.items.items() if v["origen"] == "supuesto"}

    def texto(self):
        s = self.supuestos()
        if not s:
            return "SUPUESTOS IMPUTADOS: ninguno (todos los valores fueron ingresados por el usuario)."
        lineas = ["SUPUESTOS IMPUTADOS (valores por defecto, NO son datos de la planta; reemplazar cuando haya dato):"]
        for k, v in s.items():
            val = v["valor"]
            if isinstance(val, (list, tuple)) and len(val) > 6:
                val = f"[{len(val)} valores]"
            lineas.append(f"  - {k} = {val}  [{v['nota']}]")
        return "\n".join(lineas)
