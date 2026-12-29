# Desaguador-Ciclón

Preselección de **hidrociclones para un circuito de desaguado de relaves** (Planta Santo Domingo): cajón → harnero desaguador → 2 baterías de ciclones.
El under del harnero alimenta la batería 1; su UF vuelve al harnero y su OF alimenta la batería 2; el UF2 vuelve al harnero y el **OF2 retorna a planta**.
El relave final es el **over del harnero** (meta: ≥ 65 % sólidos en peso). Sin agua de lavado.

> ## ⚠ ADVERTENCIA
> **Es una herramienta de PRESELECCIÓN. NO usa datos de planta.** Todo valor que no se ingresa se imputa como supuesto (listado en cada informe).
> Los resultados son PRELIMINARES y **no deben usarse para decidir una compra**: hay que contrastarlos con el fabricante.
> - El **65 %** del over del harnero es una **ENTRADA** (supuesto sobre el harnero), no un resultado calculado.
> - La **abertura del harnero** domina el resultado (en el caso demostrativo la carga circulante de la batería 1 varía 73–373 % entre 100 y 1000 µm): la tabla de sensibilidad lo muestra.
> - La biblioteca incluida **no trae curvas Q–ΔP** de fabricante: hay que ingresar curvas o **cotizaciones** (Q por ciclón a una presión).
> - Las ecuaciones provienen de fuentes secundarias leídas por resúmenes web; ninguna se contrastó con el paper/PDF original (ver `docs/CONSTANTES.md`).
> - Nageswararao sin constantes K calibradas **no entrega valores absolutos**.

## Qué calcula
- Circuito resuelto (corrientes, carga circulante, % sólidos del over y del **OF2**; objetivo: el menor % sólidos en el OF2).
- Para cada batería: diámetro, n° operando y con reserva, presión, d50c real, caudal por ciclón.
- Comparación **Krebs** (método principal) vs **Nageswararao** (alternativo) con sus banderas de validez; **Lynch-Rao** aporta la curva del harnero (lo verificado).
- Iteración hasta que los cortes reales sean consistentes con los caudales y Cv de diseño (aviso si no converge).
- Tabla de sensibilidad a la abertura del harnero; registro de supuestos; balance global de cierre.

## Uso
```bash
pip install -e .[dev]                     # numpy; pytest y ruff para desarrollo
python -m desaguado casos/ejemplo_demostrativo.json            # informe en español
python -m desaguado caso.json --json resultado.json --lib mi_biblioteca/
pytest -q && ruff check .
```
```python
from desaguado import calcular_desaguado, informe_completo
res = calcular_desaguado({"caso": {"solidos_th": 40, "harnero": {"apertura_um": 300}},
                          "objetivos": {"d50c1_um": 150, "d50c2_um": 60},
                          # un solo punto cotizado solo vale a su caudal nominal ±5 % (o con diseno.escalado_sqrt [Suposición])
                          "biblioteca": {"cotizaciones": [{"marca": "X", "modelo": "Y", "Dc_mm": 250, "dP_kPa": 50, "Q_Ls": 9.6}]}})
print(informe_completo(res))
```
Formato de entrada: ver docstring de `desaguado/calculo.py` y `casos/ejemplo_demostrativo.json`
(**ese caso es DEMOSTRATIVO: valores imputados y ciclones ficticios «DEMO», no son datos reales**).

## Estructura
`desaguado/` núcleo sin GUI · `desaguado/externos/` fórmulas de Bond (Nageswararao) y de Robin (Lynch-Rao, harnero, unidades) sin cambios de fórmula ·
`biblioteca/` biblioteca editable (JSON, esquema v2; `null` = dato no público) · `parametros/harnero.json` rangos de los parámetros del harnero ·
`casos/` ejemplos · `tests/` · `docs/` (contrato de unidades, supuestos, constantes con estado de verificación, solicitud de datos, documentos a conseguir, especificaciones, historial de revisiones).

## Estado de verificación
Cada constante lleva estado V/P/S/C y fuente (`docs/CONSTANTES.md`, `desaguado/trazabilidad.py`). Sin GUI: la librería de interfaz aún no está decidida.
