# Arquitectura de la integración
```
entradas (JSON/dict) ──► calculo.calcular_desaguado
   biblioteca.py  (Robin v2 JSON + extras + cotizaciones; validación)
   circuito.py    (harnero + 2 baterías, solución lineal por tamaño; convención de harnero única)
   dimensionamiento.py (Krebs: d50c, Dc, n, ΔP; iteración Wegstein con cortes reales; sensibilidad a la abertura)
   comparacion.py (Nageswararao de Bond vía hook calc_fn / adaptador; banderas de validez)
   externos/lynchrao   (curva de Lynch [usada], harnero y balance global [verificación cruzada], unidades tipadas, biblioteca)
   externos/nageswararao (fórmulas de Bond, sin modificar)
   supuestos.py   (registro único) · trazabilidad.py · contrato_unidades.py
salida: dict + informe_completo(res)   |   CLI: python -m desaguado caso.json
```
- Krebs es la ruta de dimensionamiento. Nageswararao es ALTERNATIVA: se evalúa en el diseño de Krebs (ΔP y d50c) y se usa como método de candidatos con el hook `calc_fn` (parche de Bond aplicado en `dimensionamiento.proponer_bateria`).
- Lynch-Rao: `circuito.py` calcula el harnero con su propia convención (`particion_harnero`) y llama a la curva de Lynch de Robin (`externos/lynchrao/lynch_rao.particion_reducida`): una sola curva en el cálculo. `externos/lynchrao/harnero.py` y `balance.py` se conservan como **verificación cruzada** (test de equivalencia y balance global), no para dimensionar. Sus formas de capacidad/d50c están **no verificadas** y NO se usan para diseñar (`permitir_no_verificado`). La curva Whiten-Beta de Bond es otra familia y vive solo en `externos/nageswararao`.
- El código de Bond y Robin está copiado sin cambios de fórmula (`externos/`); solo se corrigieron imports.
- GUI: `desaguado/gui/` (PySide6, dependencia opcional `[gui]`). `modelo.py` no usa Qt (estado imputado/dato, armado de entradas, guardar/cargar caso, informe); `ventana.py` es la ventana con el cálculo en un `QThread`. No modifica el núcleo.
