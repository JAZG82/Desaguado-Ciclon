# Arquitectura propuesta — programa de selección de ciclones (Alfred, 29-12-26)

## 1. Qué es el selector de bombas (revisado, solo lectura)
- Un solo archivo `selector_bombas.py` (1275 líneas), **solo biblioteca estándar y `tkinter`** (no PySide6, a diferencia de lo indicado en la tarea). Requisitos: pytest, hypothesis, ruff; PyInstaller en build.
- Funciones puras de cálculo arriba (`errores_caso`, `leer_caso`, `sistema`, `evaluar`, `mejores`, `verificaciones`, `esquema_svg`, `filas_csv`) y clase `App` (GUI) al final; el cálculo se puede probar sin pantalla.
- Casos guardados: JSON atómico (`guardar_atomico`), validación con límites por campo (`CAMPOS`), descarte de claves desconocidas, rechazo de NaN/inf, tope de 64 KB. Exporta CSV (anti-inyección de fórmulas) y diagrama SVG.
- Pestañas: entradas (Caso, Línea, Pulpa, Verif., K) y resultados (Opciones que sirven, Bomba y curva, Diámetros, Verificaciones, Línea y bombas, Todos los modelos, **Supuestos**).
- Tests: validación, fuzz con hypothesis, continuidad, round-trip JSON, CSV. Build: GitHub Actions (pruebas + ruff → PyInstaller Windows, Mac Apple Silicon, Mac Intel → `--prueba` de arranque → release con SHA256). Guardia de confidencialidad `caso_local_no_subir/`.
- Biblioteca de equipos: constantes en el código (`BOMBAS`, `CURVAS`); no editable por el usuario → **limitación a corregir en ciclones**.

## 2. Reutilizar
Patrón cálculo/GUI separado; validación de caso con límites; guardado atómico JSON; pestaña Supuestos; CSV/SVG; pruebas + fuzz; CI con ruff y pytest; guardia de datos locales; ejecutable con `--prueba`; etiquetado de origen de cada dato ("fuente") en la tabla de equipos.

## 3. Cambios específicos para ciclones
1. **Módulos** (no un archivo gigante): `nucleo/` (propiedades, balance, métodos `krebs`, `nageswararao`, `lynch_rao` con interfaz común `dimensionar(caso, ciclon) -> resultado`), `circuito/` (solver), `biblioteca/` , `gui/`, `exportar/`. Tkinter (sin dependencias extra) como en bombas, salvo que Jorge pida otra cosa.
2. **Circuito de dos baterías en serie con harnero y recirculaciones**: modelar como grafo de nodos (cajón, harnero, bomba, batería 1, batería 2) con corrientes; el underflow de ambas baterías retorna al harnero, así que hay **dos recirculaciones**: resolver por iteración de punto fijo (sustitución sucesiva con tolerancia en t/h y % sólidos, tope de iteraciones y aviso de no convergencia). El harnero necesita su propio modelo (eficiencia por tamaño, humedad del over) o datos de entrada: es el elemento que fija el 65 % del over y hoy no hay método verificado.
3. **Pestañas propuestas**: Circuito (diagrama SVG), Datos de corrientes (t/h, % sólidos, granulometría), Batería 1, Batería 2, Harnero, Comparación de métodos (Krebs / Nageswararao / Lynch-Rao lado a lado, con diferencia relativa y bandera si divergen > x %), Comparación de marcas, Biblioteca, Verificaciones (≥ 65 % en over del harnero, ΔP, Cv del underflow, ápex), Supuestos, Calibración.
4. **Biblioteca editable** en `biblioteca/ciclones.json` (y importación/exportación Excel `.xlsx`/CSV): campos `marca, modelo, Dc_mm, inlet, vortex, apex_min/max, largo, cono, Qmax, ΔP_rango, material, fuente, estado_verificacion, fecha_dd-mm-yy`. Validación de esquema al cargar, límites por campo y avisos de datos sin fuente; **la plantilla se entrega vacía de capacidades inventadas** (solo diámetros y geometrías con fuente). Marcas: Krebs primero, pero mismo esquema para cualquier otra.
5. **Supuestos explícitos** en cada resultado: cada dato con etiqueta [V]/[P]/[S] y fuente (como la especificación). Un resultado con un supuesto [S] no verificado se marca en pantalla.
6. **Casos guardados**: JSON versionado (`version_esquema`), un caso por circuito; carpeta `caso_local_no_subir/` ignorada por git; fechas dd-mm-yy.
7. **Tests**: ejemplos publicados por método; propiedades (balance de masas cierra, monotonicidad de d50c con ΔP, round-trip del caso); fuzz de entradas; test de convergencia del circuito con recirculaciones; comparación cruzada entre métodos con tolerancias declaradas.
8. **Build**: copiar `compilar.yml` cambiando nombres; matriz Windows/Mac; `--prueba`; release con sumas SHA256. Es lo que Jorge ya conoce; añadir `numpy` solo si hace falta (el módulo Krebs no lo necesita).
9. **Riesgos de diseño**: tres métodos con constantes distintas pueden dar resultados dispares; mostrarlos juntos con el aviso de calibración. El criterio del over del harnero no tiene fuente verificada.
