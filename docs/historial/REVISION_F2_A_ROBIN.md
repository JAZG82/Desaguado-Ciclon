# Revisión cruzada Fase 2 al trabajo de Robin — por Alfred, 29-12-26
Repo revisado: /home/claude/ciclones-lynchrao (commit b27b7a2), solo lectura. Mutaciones en copia de /tmp (borrada). Fuentes leídas con WebFetch (resúmenes; no PDF crudo).

## 1. biblioteca/ciclones.json: fuentes y estado
Contraste con las fuentes citadas (muestra Metso, Weir, Krebs, más McLanahan):
| Entrada | Lo que dice la fuente (mi lectura) | Veredicto |
|---|---|---|
| Metso MHC-100…800: diámetro, altura, peso, inlet/overflow (in), material | Brochure MHC: **coincide fila por fila** (100/876/8/2/2 … 800/2943,3/1225/12/18). Mi lectura no vio la tabla "garbada": el brochure **no contiene presión ni caudal** | Geometría [Probable→casi Verificado]. Robin acierta en no inventar vortex/ápex |
| Metso: dP y Q (200 kPa/24,7 m³/h … 75 kPa/1171 m³/h) | Salen del Handbook sec. 4.18 p. 94, y **coinciden** con la biblioteca. El extractor dice que los encabezados de columna se perdieron y que su asignación (A/B/C, presión, "max feed slurry flow") es inferencia suya | Dato [Probable] correcto en valores; **semántica (caudal MÁXIMO a presión NOMINAL) sin verificar**: Robin lo etiqueta bien como "un solo punto, no curva" |
| Mezcla de dos documentos | El handbook trae otras dimensiones/pesos (MHC-100: 7 kg, MHC-150: 12 kg, MHC-375: 201 kg, MHC-800: 1125 kg y alturas distintas) que el brochure (8; 18,5; 210; 1225). **Cada ciclón junta geometría del brochure 2024 con caudal del handbook (otra edición)**; nada lo advierte | **Falla de procedencia (media):** anotar que son dos ediciones y que los pesos difieren |
| Weir Cavex 40…800CVX | Brochure WMD0192: solo pulgadas (2, 4, 6, 10, 15, 20, 26, 28, 33); Robin convierte a mm correctamente (×25,4). Canister 30–50 y 100–150 m³/h: correcto. Gráfico p. 9 ilegible → `q_dp: null`. Inconsistencias de 650/700/800 reales en el brochure | Honesto. La nota de "26 pulg" de 700CVX es del brochure, no un error de Robin |
| Krebs gMAX (serie) y "250 mm" | Único tamaño nombrado 250 mm, en el gráfico de la p. 5; materiales p. 7 (BPC, neopreno, nitrilo, clorobutilo, alúmina y 3 cerámicas SiC; inox, dúplex, Monel, Inconel, Hastelloy, poliuretano). Sin capacidades/presiones | Exacto y honesto ("REQUIERE COTIZACIÓN"). **Problema:** "gMAX 250 mm (referencia de gráfico)" figura como entrada de ciclón con `diametro_mm: 250`; no es una ficha |
| McLanahan 100–900 mm (4–36 in), caucho/uretano/cerámica | Coincide; sin capacidad/presión | Correcto |
| Multotec 25–1400 mm (IM Mining 2014) | No lo reabrí | Sin verificar por mí |

**Datos inventados: no encontré ninguno.** Unidades mezcladas: los campos son consistentes por nombre (`_in`, `_mm`, `_kPa`, `_m3h`); `validar` revisa mm vs pulg con 1 mm de tolerancia. Detalles menores: todo marca "Probable" aunque la geometría Metso coincide exactamente con el brochure (honesto por prudencia); los textos "garbado" en las notas Metso se refieren al handbook, no al brochure (preciso la nota); `valid` nunca marca estado "Verificado", lo cual es correcto.

## 2. Compatibilidad con `dimensionamiento.py` — **decisiva**
Probé la biblioteca real de Robin en mi módulo.
- **Directo:** no rompe (no hay excepción) pero es **inutilizable**: sus claves son `diametro_mm`, `q_dp[].Q_m3h`, `fuente_url`, `estado` ("Probable"…); las mías, `Dc_cm`, `capacidad[].Q_Ls`, `fuente`, `estado` ("V/P/S"). Resultado: 0 candidatos, mensajes de "sin tabla".
- **Con adaptador** (nuevo `adaptador_biblioteca.py`, solo lee su JSON; conversiones mm→cm, m³/h→L/s, "Probable"→"P"): **0 de 23 entradas utilizables**, por:
  1. **Metso: 1 punto por ciclón**; mi interpolación exige ≥2 y no extrapola (un solo punto no es curva; aceptarlo sería inventar el exponente).
  2. Weir y Krebs: `q_dp` nulo. Canisters: no son ciclones. Multotec/McLanahan/gMAX serie: sin diámetro.
  3. **Rango de presión incompatible:** las presiones nominales Metso (75–200 kPa) están **fuera de mi filtro 40–70 kPa** (Arterburn). Corregido: `proponer_bateria(..., dP_rango=(40, 70))` ahora es parámetro (41 pruebas pasan). Es una decisión de ingeniería explícita ampliar el rango; los coeficientes C2 de Arterburn cubren gráfico hasta ~100 psi (690 kPa) según su Fig. 7 [lectura de extractor].
- **Qué falta para integrar:** (a) curvas Q–ΔP ≥2 puntos por modelo (o una regla de escalado verificada, p. ej. Q∝ΔP^n con n fuente); (b) un esquema único: propongo adoptar el de Robin (`diametro_mm`, `Q_m3h`) y que `dimensionamiento` lo lea con el adaptador, para no mantener dos formatos; (c) campos de ápex/vortex numéricos (todos `null`); (d) separar "canister" y "referencia de gráfico" en otra sección. Hoy el programa **no puede dimensionar ninguna marca** con datos de la biblioteca.

## 3. Parámetros del harnero: incoherencias y UNA convención
Comparación (Robin `parametros/harnero.json` + `harnero.py` vs. mi `circuito.py`):
| Parámetro | Robin | Alfred | Problema |
|---|---|---|---|
| cw_over | 70 % (rango 60–80) | 65 % | Definiciones distintas: el mío usa el valor límite como valor de diseño |
| abertura | 0,5 mm | 75 µm (**fuera del rango 0,1–1 mm de Robin**) | **`abertura_mm` no se usa en ningún código de Robin** (grep); `d50_harnero_um` es `null` y la relación abertura→d50 no existe |
| Partición | continua Lynch, α=4, d50 a imputar; e_i = y + b(1−y), y→1 en grueso | escalón: e_grueso 0,95 / e_fino 0,05 | Robin: fino→over = b=0,10 y grueso→over = 100 %; mío 5 % y 95 %; dos formas funcionales |
| Agua infactible | `agua_o` se **recorta** a la alimentada y sigue (con advertencia) → el cw_over resultante ya no es el pedido | `ValueError` | Robin puede devolver un cw_over distinto del imputado |
Efecto numérico (mi circuito, cortes 60/40 µm, alimentación de demostración): con la convención de Robin (d50 = 500 µm, α4, b 0,10, 70 %) la carga circulante de UF1 es **339 %** (r máx 0,88) frente a 144 % con mis valores; con d50 = 100 µm baja a 75 %. El % sólidos de OF2 cambia poco (16–21 %). **La abertura domina el diseño de las baterías y no hay dato.**
**Convención propuesta (única):**
1. Entradas del harnero: `d50_harnero_um` (por defecto = abertura imputada; la igualdad es [S], sin fuente), `alfa` (4, [S], rango 2–12 de Robin), `e_fino` (fracción de sólidos finos al over por arrastre; defecto **0,05**, rango 0–0,3) y `e_grueso` (defecto **0,95**; Robin asume 1,0, sin respaldo).
2. e_i = e_fino + (e_grueso − e_fino)·y′(d_i/d50; α), con y′ la curva de Lynch (la que Robin tiene verificada) — contiene mi escalón como α→∞ y la de Robin con e_grueso = 1.
3. `cw_over_pct` es **entrada** (supuesto). Defecto de diseño = **65** (objetivo de Jorge y caso conservador para la meta de la 2ª batería: un over más húmedo deja menos agua en OF2 y sube su % sólidos); reportar sensibilidad a 70. No llamar "cumple" a algo que es una entrada.
4. Infactible ⇒ error, nunca recorte silencioso.
5. Abertura por defecto: **sin valor fiable**. Mantener 0,5 mm solo como supuesto marcado, y pedir a Jorge/proveedor la abertura real (dato más sensible).
Esta convención aún no está implementada en `circuito.py` (decisión del coordinador); Robin y yo coincidimos en que son supuestos, pero sin una sola definición los resultados de ambos no son comparables.

## 4. `balance.py`, `unidades.py` y tests: mutaciones
22 mutaciones (constantes de conversión, signos, tolerancias, fórmulas de agua, guardas, validación de biblioteca, exactitud de presión): **21 detectadas, 1 sobrevivió** (límite inferior de `validar_presion_psi` 1,0→0,0). Los tests son **mejores que los míos de Fase 1** y matan los errores relevantes de balance y harnero. Debilidades reales:
- **Los validadores de unidades solo detectan errores groseros:** `validar_presion_psi` acepta 1–100; los kPa típicos de Arterburn (40–70) y de Metso (75–100) **pasan como psi**; `validar_diametro_in` acepta 0,2–60 pulg: apex/vortex de 10–60 **mm pasan como pulgadas**. El test solo prueba 150 y 125. Sirven contra 100× pero no contra el error real kPa/psi o mm/pulg en la zona de operación; mejor exigir el sufijo de unidad en los nombres (como ya hace la biblioteca) y no confiar en rangos.
- `test_caudal_no_interpola_un_solo_punto` y la verificación "sin capacidades inventadas" comparan el JSON contra sí mismo (114,9 contra 114,9): no detectan un número mal copiado de la fuente. La verificación contra el origen solo puede ser manual (lo hice arriba para Metso).
- Faltan: test de que `abertura_mm` se use (hoy es letra muerta); test de que el harnero recortado conserve el cw pedido (hoy lo contrario es lo que ocurre); `from … import *` en los tests.

## 5. Lista priorizada
**Críticos**
1. **Ninguna entrada de la biblioteca sirve para dimensionar** (Metso 1 punto; Weir/Krebs sin capacidad); mi sizer y su formato no coinciden y Metso nominal está fuera de 40–70 kPa. Sin curvas Q–ΔP el programa no puede cumplir el objetivo de Jorge con datos.
2. **Dos convenciones de harnero incompatibles** y `abertura_mm` sin uso; la abertura (dato ausente) decide la carga circulante (75–339 %).
3. Recorte silencioso de agua en `partir_harnero` (resultado distinto del cw imputado).
**Menores**
4. Geometría Metso (brochure) y caudal (handbook) de ediciones distintas, pesos que difieren, sin aviso.
5. Entrada "gMAX 250 mm (referencia de gráfico)" no es una ficha de ciclón.
6. Validadores de unidades débiles en la zona de operación (kPa/psi, mm/pulg).
7. Metso: la semántica "caudal máximo a presión nominal" se infiere del extractor.
8. Tests de biblioteca autorreferentes.
**Qué usar tal cual:** geometría Metso/Weir y notas "REQUIERE COTIZACIÓN" de Krebs, McLanahan y Multotec (excepto lo marcado); la estructura de la biblioteca (campos, fuentes, estados, validación, nulos sin inventar); `balance.py`; `partir_harnero` salvo el recorte; los tests de balance/harnero. **No usar aún:** los puntos Metso como curva; Multotec (no reverificado); cualquier resultado de dimensionamiento con marcas hasta tener curvas Q–ΔP.
