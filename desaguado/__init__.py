"""desaguado: preselección de hidrociclones para un circuito de desaguado (harnero + 2 baterías). Núcleo sin GUI.

PRESELECCIÓN PRELIMINAR. No usa datos de planta: todo valor no ingresado por el usuario es un supuesto registrado.
"""
from .calculo import calcular_desaguado, informe_completo  # noqa: F401

__version__ = "0.1.0"
