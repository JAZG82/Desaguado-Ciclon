# Revisión cruzada de la ruta Nageswararao (Bond) — por Alfred, 29-12-26

Alcance: /home/claude/ciclones-nageswararao (commit 947e9db), **solo lectura**; no se modificó. Mutaciones de prueba hechas en una copia en /tmp (borrada).
Limitación general: todas las fuentes web se leyeron con WebFetch (resumen de un modelo pequeño, a veces con ecuaciones garbladas). Ningún exponente quedó verificado contra el paper original (Nageswararao, Wiseman y Napier-Munn, *Minerals Eng.* 17, 2004, o Napier-Munn et al. 1996), que no fue accesible. Etiquetas: [V] legible y explícito en la fuente; [P] coincide en ≥2 fuentes o es magnitud sin signo; [NV] no resuelto.

## 1. Exponentes en conflicto: tabla fuente → valor → estado
Fuentes consultadas por mí: **SysCAD** (help.syscad.net/Cyclone y /Hydrocyclone); **Ghadirian** (tesis PhD U. Alberta 2014, §2.2.1, pp. 24–26, ec. 2.9–2.12; era.library.ualberta.ca); **TJS** (Wikedzi y Mütze 2022, *Tanzania J. Sci.* 48(2), ec. 9–15; extracción garblada: solo hay exponentes sueltos, sin signo ni asignación); **AusIMM 1995** (Technical Note "A generalised model for hydrocyclone classifiers", solo la página resumen); **Met Dynamics wiki** (Hydrocyclone (Nageswararao) y Partitions). El Pilón no pude reabrirlo: lo que dice Bond de esa fuente queda **sin re-verificar**.

| Exponente | SysCAD | Ghadirian (2.9–2.12) | TJS (solo magnitudes) | Otras | Estado y recomendación |
|---|---|---|---|---|---|
| d50c: (Du/Dc) | −0,50 | −0,50 | aparece **0,47** | AusIMM 1995: "el exponente de Du/Dc en d50 debe ser negativo (−0,47)"; El Pilón (según Bond): −0,47 | **Inclinación a −0,47** (3 indicios contra 2 que parecen la misma versión antigua). [P], no [V]. Usar −0,47 como valor por defecto y −0,50 como alternativa documentada |
| d50c: (Di/Dc) | +0,20 | +0,20 | el conjunto de exponentes del d50c es {0,52; 0,47; 0,22; 0,5; 0,2; 0,93; 0,15}: asignando 0,52 Do, 0,47 Du, 0,22 H, 0,93 λ, 0,15 θ y 0,2 Lc (consenso), **queda 0,5 para Di** | El Pilón (Bond): −0,50 | La magnitud **0,5** (no 0,2) para Di es [P] (TJS + El Pilón). El **signo** [NV] (TJS no lo da). SysCAD y Ghadirian dan 0,20: probablemente versión previa/error |
| d50c: grupo P/(ρ g Dc) y λ | −0,22 / 0,93 | −0,53 / 0,27 | 0,22 y 0,93 presentes | — | **SysCAD correcto: −0,22 y 0,93 [P]** (SysCAD + TJS). Los −0,53/0,27 de Ghadirian en la ec. d50c son idénticos a los de Rf: copia/error de la tesis o de la extracción. Conflicto resuelto con razonable confianza |
| Rf: (Di/Dc) | −0,50 | +0,50 | aparece 0,51 | — | Magnitud ≈0,5 [P]; **signo [NV]** (SysCAD − vs Ghadirian +). No resuelto. No hay base física concluyente que yo pueda citar |
| Rf: resto | Do −1,19; Du 2,40; Lc 0,22; θ −0,24; H −0,53; λ 0,27; Dc 0 | idénticos | 0,53; 1,19; 2,40; 0,22; 0,24 presentes | — | [P] (3 fuentes en magnitud, 2 con signo) |
| Rv (existe como modelo) | **SysCAD no tiene ecuación de Rv** | Do −0,94; Du +1,83; Di **+0,25**; Lc 0,22; θ −0,24; H −0,31 (sin λ ni Dc) | 0,94; 1,83; 0,31; 0,25; 0,22; 0,24 | Met Dynamics lista KV1 como constante de "volume recovery" | Magnitudes [P] (Ghadirian + TJS). **Bond usa Di −0,25; Ghadirian +0,25: conflicto de signo nuevo [NV]**. Bond lo marca "probable-débil": se justifica |
| Capacidad: Do, Di, Lc, θ, Dc | 0,68; 0,45; 0,20; −0,10; −0,10 | idénticos (la tesis imprime Q/(Dc²·P/ρ) sin raíz: probable pérdida del símbolo en la extracción) | 0,68; 0,45; 0,2; 0,1 | AusIMM 1995 sobre la versión 1995: Do 0,67 (no 0,60), Dc −0,10 (no 0,15) | [P]. Diferencia 0,68 vs 0,67 = versión; irrelevante frente al resto. θ "−0,10 o 0,20" de Bond: no pude confirmar el 0,20 |
| λ (sedimentación impedida) | 10^(1,82 Cv)/(8,05 (1−Cv)²) | Cv/(1−Cv)³ | ec. 10 contiene 1,82; 10; 8,05 | UCT Cv³/(1−Cv)² (según Bond; no re-verificado) | La forma 2004 con 1,82 y 8,05 es [P] (SysCAD + TJS). Cv/(1−Cv)³ de Ghadirian es otra definición (versión anterior): **no son intercambiables**. Usar la de 2004 y no mezclar con constantes K calibradas con otra |

Conclusión: **dos conflictos se resuelven razonablemente** (H/λ en d50c; forma de λ) y **tres quedan abiertos** (signo de Di en d50c, signo de Di en Rf, signo de Di en Rv). Nada se debe "rellenar": dejar los tres como parámetros de entrada obligatorios del usuario o bloquear el uso hasta tener el paper.

## 2. Dimensionalidad
- **El grupo P/(ρp g Dc)** de Bond (`_H`): (kPa/(t/m³·g)) = metros de columna; dividido por Dc en metros → adimensional. **Correcto** y es la única lectura físicamente coherente. SysCAD no declara la conversión; Met Dynamics usa **longitudes en m** (SysCAD en cm).
- Consecuencia importante: **las K no son portables** entre convenciones (cm vs m). Cambiar de cm a m reescala K_D0, K_Q0 y K_W0 por potencias de 100. Bond ya lo anota; falta una **regla dura**: cualquier K tomado de JKSimMet/Met Dynamics debe convertirse, y las K propias deben guardarse con su convención (cm, µm, l/min, kPa).
- `caudal_lmin` (Dc² cm² · √(kPa/(t/m³)) · grupo): la unidad queda absorbida en K_Q0 → consistente con la convención SysCAD. `presion_kpa` es la inversa exacta. Conversión de balance (l/min × 60/1000 → m³/h): **correcta**.
- `d50c_um`: d50c/Dc con Dc en cm y resultado en µm: factor 10⁴ absorbido en K_D0. Correcto por construcción, pero **sin K verificados no hay manera de detectar un error de convención** (ver §3).
- Problema real: `balance_ciclon` recibe `rho_p`, `cv`, `rho_s` y `rho_l` por separado y **no verifica** ρp = cv·ρs + (1−cv)·ρl. Un caso inconsistente pasa en silencio. [Crítico menor, ver §5]

## 3. Tests (9 ok, 1 skip): ¿detectan errores?
Hice **mutaciones** en una copia. Resultado: **los 9 tests siguen pasando** (9 passed, 1 skipped) tras cada uno de estos cambios:
- d_Du −0,50 → −0,47; d_Di +0,20 → −0,50; w_Di −0,50 → +0,50; w_Du 2,40 → 1,00; q_Do 0,68 → 0,20;
- `_H` sin la conversión de Dc a metros (error de unidades).
Es decir: **ningún test comprueba un valor de exponente ni de unidades**. Lo que sí detectan: raíz de P en el caudal (propiedad estructural), la inversa P↔Q, proporcionalidad a K (tautología), signo de d50c vs P, β*·curva pasa por 0,5, bypass = Rf para d→0 con β=0 (útil), monotonía solo con β=0. `test_balance_cierra_agua` es **tautológico** (rf·Qw + (1−rf)·Qw = Qw siempre). Falta: cualquier test de Rv/sólidos, de β>0 (donde está el bug de §5-1), de rangos, de entradas inválidas, o contra un valor externo. Bond lo declara ("solo consistencia interna"): honesto, pero los 9 verdes no dan evidencia de que las ecuaciones sean las correctas. `from ciclones_nr import *` en los tests oculta de dónde viene cada nombre (menor).

## 4. CIRCUITO_DOS_BATERIAS.md
Bien planteado: topología fiel a lo dicho por Jorge; balance por tamaño (sólidos) y agua; Rf como bypass de finos; cierre global F = OV + OF2; la observación clave de que **el agua en OF2 queda fijada por el % sólidos del over** (w_OV = s_OV·(1−x)/x) es correcta y coherente con "65 % medido en el OVER del harnero".
Problemas:
1. **Circularidad del 65 %.** El over se define con x como *parámetro* (w_OV = h·s_OV, h = (1−x)/x); luego §4 dice "validación: x_OV,calc ≥ 0,65; si no, aumentar Rf menor / ápex más cerrado". Con el modelo escrito, **x no es un resultado**: el ciclón no puede cambiar x_OV. Para que sea una verificación real hace falta un modelo/dato independiente de la humedad retenida del harnero (apertura, carga). La sugerencia de cambiar Rf/ápex no se sigue del modelo y debe quitarse o justificarse. El ciclón solo cambia cuántos sólidos/agua llegan al harnero y cuánto sale por OF2.
2. **Grados de libertad:** "cuadrado" es cierto solo si e_i, x, y las K (d50c, α, β, Rf) son datos. Falta decir que la unicidad del estado estacionario requiere que, para cada tamaño, la fracción recirculada r_i = (1−e_i)[y₁ + (1−y₁)·y₂] sea < 1; si no (tamaños que ni el harnero ni OF2 evacuan), el lazo diverge. Debe ser un chequeo explícito.
3. **Convergencia:** con d50c, Rf y y(d) fijos el problema es **lineal por tamaño** (s_A,i = F_i/(1−r_i)) y el agua cierra en forma cerrada; no hace falta iterar ni scipy. Solo el acoplamiento no lineal P_k↔Q_k↔d50c_k↔Cv requiere iteración (punto fijo/Wegstein es razonable). La propuesta de "Newton/least_squares (scipy)" introduce una dependencia que el stack de bombas (solo stdlib) no tiene; evitarla.
4. **Inconsistencia con el módulo:** el circuito reparte sólidos con la curva y(d) por tamaño; `balance_ciclon` reparte sólidos con Rv·Q − Rf·Qw. Son **dos repartos distintos del mismo ciclón** (ver §5-3).
5. Supuestos por confirmar (los listó Bond): lugar de ingreso de UF1/UF2, agua de lavado, ρ del agua de mar. Falta: capacidad de los cajones/bombas (volúmenes y niveles) en el balance, y que la masa que sube por el harnero no exceda su capacidad.

## 5. Bugs y supuestos peligrosos (priorizados)
**CRÍTICOS**
1. **Curva real con fish-hook (β>0) da recuperaciones negativas.** Probado: con (α,β)=(2,1) la corregida llega a −0,18; (3;0,5) a −0,07; (4;2) a −0,85. La curva real de Bond, y = Rf + (1−Rf)·y′, es **idéntica** a la de Met Dynamics (wiki "Partitions": E al overflow = C·(1+ββ*x)(e^α−1)/(e^{αβ*x}+e^α−2), C = fracción de líquido al overflow; en términos de underflow y = 1 − (1−Rf)·[…]) → **la fórmula y la definición de β* (E=0,5·C en d50c; ec. implícita β* = ln[e^α + 2ββ*(e^α−1)]/α) quedan verificadas**, y mi duda sobre "Rf encima de Whiten" queda descartada. Pero esa misma fórmula exige (1−Rf)·[…]max ≤ 1; si no, y<0. **El código no valida ni limita**: un β alto con Rf bajo produce sólidos negativos aguas abajo en el circuito. Agregar verificación y aviso/rechazo (y∈[0,1]) y un test con β>0.
2. **Tests que no detectan nada sobre exponentes/unidades** (§3). Mientras no haya referencia externa, ningún resultado numérico del módulo debe presentarse como validado.
3. **Reparto de sólidos por balance volumétrico (Rv·Q − Rf·Qw) sobredeterminado:** Rf (agua), Rv (pulpa) y la curva y(d) integrada sobre la granulometría de alimentación dan, en general, tres repartos de sólidos distintos. Bond ya avisa si sale fuera de [0, alimentación], pero no si difiere del de la curva. Elegir una sola vía (recomiendo: curva y(d) + Rf; Rv solo como salida de cierre/diagnóstico) y documentar.
4. **Signos de Di en d50c, Rf y Rv sin resolver** y Du −0,50 probablemente desactualizado (§1): los resultados cambian de forma material con ellos (la razón Di/Dc se eleva a exponentes que difieren en 0,7).

**MENORES**
5. `balance_ciclon` no verifica ρp = f(cv, ρs, ρl); Qs usa cv y el resto usa ρp.
6. `_y_whiten`: `math.exp(alfa)` desborda para α > ~709 (OverflowError no capturado); `z>700` protege solo la exponencial en z. `beta_estrella` usa bisección en [1e−6; 50] y solo comprobé una raíz en los casos probados; no hay garantía de unicidad con β grande (usar la ecuación implícita de Met Dynamics por punto fijo como alternativa/verificación).
7. Rf>1 se recorta a 1 con aviso: aceptable, pero un Rf>1 casi siempre indica K_W0 mal calibrada y debería ser error, no aviso, en uso de diseño.
8. Nombres: Met Dynamics usa KW1/KV1/KD0/KQ0; Bond K_W0. Alinear nombres y anotar que Dc^0,00 hace K_W0 = K_W1.
9. Se afirma "Q ∝ √P" sin raíz en la tesis Ghadirian; la raíz es la lectura coherente (Euler), pero queda [P].
10. Spec: "Du ≥ Do" como aviso atípico: sin fuente; marcar como [S] (lo es).

## 6. Veredicto
**Usable tal cual (con la etiqueta [P])**: estructura de entradas y unidades de geometría; ecuación de capacidad y su inversa; grupo H y su conversión; λ de 2004; exponentes de Do, Lc, θ, Dc en d50c/Rf/capacidad; **fórmula Whiten-Beta real y definición de β***; modelo de circuito en sus nodos y su lógica global de agua; honestidad de los avisos de la especificación.
**Usable con cambios**: exponentes de Du (usar −0,47) y Di (magnitud 0,5 en d50c) como valores *configurables* con aviso; balance_ciclon (elegir un solo reparto de sólidos; validar ρp); circuito (resolver lineal por tamaño; quitar la circularidad del 65 %).
**No usar todavía**: cualquier valor numérico de d50c/Rf/Rv (K sin verificar y tres signos en conflicto); Rv; β>0 sin protección; los tests como evidencia de corrección.
**Qué desbloquea todo**: el paper original o el capítulo de Napier-Munn et al. (1996) / manual de JKSimMet; sin eso, la ruta Nageswararao solo puede ofrecerse como "estructura calibrable con planta", no como predicción.
