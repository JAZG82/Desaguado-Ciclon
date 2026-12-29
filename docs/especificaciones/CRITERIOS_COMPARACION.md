# Criterios de comparación — métodos y marcas · validaciones (Robin, tercera mirada)
Fecha: 29-12-26. Etiquetas: [V] verificado en fuente nombrada · [P] probable · [S] suposición/criterio de especialista por validar.

## 1. Meta que gobierna la selección
**Relave final ≥ 65 % sólidos en peso en el OVER del harnero (Jorge).** Es el único dato de la meta; los criterios se evalúan contra esa salida, no contra el d50c por sí solo. Pregunta abierta: ¿% medido en peso, y con qué método (§SOLICITUD_DATOS A2)?
Variables del ciclón que influyen en ese %:
1. **% sólidos del underflow de cada batería** (alimenta el harnero): más denso → menos agua al harnero. Depende de ápex (Du), vortex (Do), presión, % sólidos de alimentación y d50c. Límite: ápex muy chico → roping.
2. **Finos en el underflow (bypass Rf)**: el agua y los finos que arrastra el U/F suben la humedad del over del harnero (finos retienen agua, y una parte pasa por el harnero). Un d50c más fino y mayor Rf agravan.
3. **Carga de agua total al harnero**: U/F de ambas baterías vuelven al harnero; sumar agua de U/F1 + U/F2 + alimentación.
4. **Granulometría del U/F**: la fracción −malla del harnero que pasa al under vuelve a ciclón (recirculación); si el harnero deja pasar mucho fino, la carga circulante crece.
5. Eficiencia del harnero (abertura, inclinación, área) — fuera del ciclón pero decide el % final.
Por tanto el modelo debe incluir el **balance de agua y sólidos del lazo cerrado** (ciclón↔harnero), no un ciclón aislado.

## 2. Elegir entre los tres métodos
| Criterio | Krebs | Nageswararao | Lynch-Rao |
|---|---|---|---|
| Datos de entrada sin planta | d50 base por Dc y factores (Tarr/Plitt per SysCAD [V]) | requiere constantes de material (KQ, Kd, Kw) [V SysCAD] | requiere calibración total; formas en conflicto entre fuentes (ver especificación) |
| Predice % sólidos U/F | no verificado | ecuaciones de agua/volumen [V Smith 2000] | split ajustado a datos |
| Nitidez | — | incluida | α por ensayo |
| Validez a U/F muy denso | [NV] | [NV] | [NV]; sin evidencia |
| Disponibilidad de fuente verificable | alta (SysCAD/FLS) | media (JKSimMet; poco publicado, Smith 2000) | baja (primaria no accesible) |
Recomendación metodológica [S]: usar Krebs (público y de proveedor preferido) para pre-dimensionar; usar Nageswararao/Plitt para verificar presión y split; Lynch-Rao solo cuando haya datos de planta para calibrar. Ningún método sustituye la validación con datos propios.
Criterios de decisión: (a) disponibilidad de fuente primaria; (b) constantes sin calibración; (c) rango de validez vs. el caso; (d) concordancia entre los tres en d50c y presión (dispersión > 20 % → pedir datos al proveedor) [S]; (e) sensibilidad a Rf para la meta ≥ 65 %.

## 3. Marcas — qué es público hoy (lectura 29-12-26, vía extractor web; nada «Verificado» contra el original)
Ver `biblioteca/ciclones.json` (editable). Resumen:
| Marca | Público | Requiere cotización/documento |
|---|---|---|
| **Krebs gMAX (FLSmidth)** | solo materiales de revestimiento y un tamaño de 250 mm en un gráfico de partición (brochures 2023/2024). La página fls.com del producto no da datos | tamaños, capacidades, presión, vortex, ápex, clusters |
| **Weir Cavex (hidrociclones)** | brochure WMD0192: modelos 40CVX…800CVX y diámetros (2″–33″); caudal de canisters 40CVX 30–50 m³/h y 100CVX 100–150 m³/h; existe gráfico caudal-presión por modelo (valores no legibles por el extractor) | tabla de capacidad por modelo y presión, vortex/ápex, presión máxima |
| **Metso MHC** (procedencia mixta: geometría del brochure, presión/caudal del handbook ed. 12; pesos discrepan) | tabla de dimensiones (100–800 mm, inlet/overflow, peso) y, en el handbook «Basics in Mineral Processing» (sec. 4.18, p. 94), **un punto** nominal presión–caudal máximo por modelo, p. ej. MHC-250: 120 kPa → 114,9 m³/h [Probable; semántica «caudal máximo a presión nominal» inferida; un punto, no curva] | vortex/ápex, curva Q–ΔP, cortes |
| **Multotec** | gama 25–1400 mm y materiales (artículo 2014) | todo lo demás |
| McLanahan | 100–900 mm; sin tablas en la página | tablas/manuales |
**Weir Cavex ≠ Linatex.** Cavex es la línea de hidrociclones de Weir Minerals; Linatex es la marca de caucho/bombas de Weir. La guía AusIMM «sect7a» (introducción a ciclones) proviene de **Weir Minerals/Linatex**: sus reglas son **orientativas de ese fabricante**, no normas generales: presión máx. 300 kPa (≤400 mm), 200 kPa (400–600 mm), 150 kPa (>600 mm); underflow estándar ≈50–52 % sólidos **en volumen** (separadores 58 %); cono de descarga 30–40°. Contrastan con Arterburn (cono ~20–30°) y con la presión nominal de Metso MHC (75–200 kPa según tamaño). **No usarlas como límite universal.**
Conversión sólidos: 50–52 % vol ≠ 65 %peso comparable sin ρs (con ρs 2,9 son ≈74 % peso, calculado) y NO es el % del over del harnero.

## 4. Validaciones de especialista para dar por buena la selección
1. **Cuerda (roping)**: el U/F debe salir en paraguas (cono ~30-40° [V sect7a]); calcular % sólidos y tonelaje por ápex; capacidad de ápex ≥ sólidos del U/F; sobredimensionar ápex si es necesario.
2. **Sólidos en descarga (U/F)**: comparar % sólidos calculado vs. límite (≈50-52 % vol [V]); ver impacto en meta ≥ 65 % del over del harnero.
3. **Nº ciclones en cluster + reserva**: n = Q total / Q por ciclón a presión de diseño; +1 de reserva [S]; revisar que el mínimo de ciclones operando mantenga presión estable.
4. **Presión de alimentación vs. bomba**: ΔP del ciclón (Plitt/Nageswararao/Krebs) + pérdidas de tubería/cajón vs. curva de bomba; la presión de diseño dentro del límite por diámetro [V sect7a]; punto de operación sobre BEP; margen por desgaste.
5. **Desgaste/revestimientos**: elección (caucho/PU/cerámica) por abrasividad y tamaño; cambios de vortex/ápex con desgaste (modifica d50c, Rf y % sólidos U/F); intervalo de recambio.
6. **Doble batería**: verificar balance global (masa sólidos y agua en cada nodo) y estabilidad de carga circulante del lazo ciclón-harnero.
7. **Sensibilidad**: ±20 % caudal, ±5 pts sólidos de alimentación, desgaste de ápex; ver el % del over.
8. **Prueba en planta**: campaña de §SOLICITUD_DATOS; criterio de aceptación: balance de masa < 10 % [S], d50c dentro de ±15 % [S], ≥ 65 % sólidos en over durante N turnos.
9. Agua de mar: efecto sobre viscosidad/densidad [S, sin fuente].

## 4b. Criterios del harnero desaguador y balance global de agua (nuevo)
1. **Meta:** ≥65 % sólidos peso en el OVER del harnero (relave). Parámetros del harnero imputables en `parametros/harnero.json`, todos [Suposición]: cw_over, abertura, d50, α, bypass de finos. Cualquier resultado con parámetros imputados debe mostrarse «condicionado a supuesto».
2. **Destino del underflow elegible:** sobre el harnero o al cajón de alimentación (sin agua de lavado). Cambia la carga hidráulica del harnero: validar caudal total sobre el harnero contra su capacidad (dato del proveedor; no hay cifra pública verificada).
3. **Balance global de agua:** al fijar cw_over, el agua que sale con el over queda determinada; **todo el resto del agua de la alimentación debe salir por el overflow de la batería 2** (que vuelve a planta). Por tanto el % sólidos del OF2 resulta de esa agua y de los sólidos que pasan al OF2: para minimizar el % de sólidos de OF2 (objetivo de Jorge) hay que maximizar el agua enviada a OF2 y los sólidos retenidos en el over. Implementado en `balance.py` (`balance_global`, `agua_para_cw_of2_minimo`); el cierre de sólidos y agua debe ser ≈0 en cada nodo.
4. Validar que la suma de agua devuelta con los UF al harnero no supere lo que el harnero puede evacuar por el under.
5. Unidades: presiones en kPa/psi y diámetros en mm/pulg con validación automática de magnitud (`unidades.py`).

## 5. Preguntas abiertas
¿Cómo se mide el 65 %? ¿Tonelaje de relave? ¿Marca/diámetro de ciclones actuales (¿hay ciclón instalado?). ¿Presupuesto de presión de bomba? ¿Tamaño de abertura del harnero?


## Actualización Ronda 3
Harnero con convención única e_i (ver HARNERO_PARAMETROS.md); biblioteca v2 (BIBLIOTECA_ESQUEMA.md); unidades con tipos explícitos; documentos priorizados en DOCUMENTOS_A_CONSEGUIR.md. Búsqueda de curvas Q–ΔP públicas: sin resultado en texto.
