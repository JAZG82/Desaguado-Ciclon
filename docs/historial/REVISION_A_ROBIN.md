# Revisión cruzada de Bond al trabajo de Robin (Lynch-Rao) — 29-12-26
Revisado (solo lectura, repo sin cambios): `/home/claude/ciclones-lynchrao` (commit 9fca01f): ESPECIFICACION_LYNCH_RAO, CRITERIOS_COMPARACION, `lynch_rao.py`, tests (10 ok, reejecutados). Etiquetas: [V-sec] fuente secundaria leída por mí; [P] probable; [NV] no verificado; [S] suposición.
**Límite de esta revisión:** tampoco tuve acceso al paper primario (Lynch & Rao 1975; Lynch, Rao & Bailey 1975 existe como Int. J. Miner. Process. 2, 29-37, solo carátula en Scribd). No pude abrir Prezi ni Smith 2000; Waters 2012 (UCT) solo en resumen.

## Veredicto
**APROBADO CON OBSERVACIONES.** Robin es honesto y no inventó constantes: la curva de partición está correcta y bien etiquetada. Pero las tres ecuaciones de capacidad/agua/d50c **siguen sin ser utilizables** y la causa más probable de las "contradicciones" es que se mezclaron modelos distintos (ver §1). Los criterios de comparación son en general técnicamente correctos, con 3 omisiones importantes para la meta ≥65 % (§5).

## 1. Formulaciones contradictorias: tabla fuente → formulación → estado
| Fuente | Qué da | Qué modelo es realmente | Estado |
|---|---|---|---|
| Prezi (vía Robin; no abierta por mí) | Q=A0·P^0,5·VF·(100−PSF)^0,125; WOF=B0+B1·WF+B2·SPIG; ln d50c=C0+C1·VF+C2·SPIG+C3·P+C4·WOF | Regresiones tipo planta (variables de operación y de planta, no adimensionales) | [P] fuente única, sin verificar |
| Waters 2012 UCT (vía Robin) | Q=K·P^0,42·Do^0,73·Di^0,86; Rf con K1..K3; log d50c=K1+… | Regresión por mineral ("K=6 caliza"): ajuste a una planta | [P] ecuaciones ilegibles; sin reconciliar |
| Artículo Buzwagi (*Tanz. J. Sci.* 48(2)) — leído por mí | Lynch-Rao **solo** predice x_T: log x_T = f(Do, Di, Cw(F), V, Z1(+420 µm), Z2(−53 µm)); coeficientes −4,18; 5,43; 3,04; 0,0319; 3,6; 4,2e-3; 4e-4 (asignación ilegible). **No** da capacidad/agua/d50c Lynch-Rao: sus ecs. 12–15 (KQ, Rf, RV) son la extensión **Nageswararao** | Forma log-lineal con variables de alimentación (incluye granulometría Z1,Z2) | [V-sec] la atribución; [NV] los coeficientes |
| SysCAD "Cyclone" (leída por mí) | Capacidad, d50c y Rf con exponentes (Do/Dc)^0,68 … | **Es Nageswararao**, no Lynch-Rao (la página no cita Lynch para esas ecs.) | [V-sec] |
| SysCAD "Cyclone" ec. 16–17 | Curva de Lynch: y′=(e^{αd/d50}−1)/(e^{αd/d50}+e^α−2); y=y′+Rf(1−y′); Rf = fracción del **líquido** de alimentación al underflow | Curva de Lynch | [V-sec] — **responde la duda de Robin: sí, Rf es agua al UF** |
**Conclusión:** las tres "formulaciones" no son rivales de una misma ecuación. (a) Prezi y Waters son regresiones calibradas para plantas distintas con variables distintas; (b) el artículo Buzwagi muestra que Lynch-Rao es una ecuación de d50c con variables de alimentación y que lo demás pertenece a Nageswararao; (c) lo que Robin llama "capacidad Waters P^0,42…" no coincide con la capacidad Nageswararao (Q∝P^0,5), por lo que **probablemente son modelos distintos**, no contradicciones de la misma fórmula. Sigue sin resolverse cuál es la ecuación original de 1975 [NV]. Recomendación: en la especificación reclasificar §2.1–2.3 como "formas regresionales publicadas, no verificadas, no usar" y no presentarlas como "las ecuaciones de Lynch-Rao".

## 2. Relación Lynch-Rao → Nageswararao
- [V-sec] UCT (Waters 2012 §1.3): modelo de Nageswararao (1978) "se basó en el trabajo de Lynch y Rao (1975)". Buzwagi: Nageswararao es "extensión" del modelo original de Lynch-Rao (añade K_D por alimentación, λ de sedimentación impedida, geometría y presión).
- La curva de Lynch de Robin = mi curva Whiten-Beta con β=0. Verificado numéricamente: diferencia máxima 1e-16 entre su `particion_reducida` y mi `particion_corregida_whiten(β=0)`. Nageswararao añade β (fish-hook) y β*.
- Los **exponentes de capacidad/d50c/Rf (0,68; 0,52; −1,19; 2,40…) son de Nageswararao** (mi `ESPECIFICACION_NAGESWARARAO`), no de Lynch-Rao; ninguno de los tres conjuntos de Robin coincide con ellos (Q∝P^0,5 coincide solo en Prezi).
- Consecuencia práctica: Lynch-Rao y Nageswararao **comparten la curva de partición**; difieren en cómo se obtienen d50c, Rf y Q. No son dos métodos independientes para validar entre sí la curva.

## 3. Unidades y dimensionalidad del código
- [Menor] La curva usa d/d50c: sin unidades; correcta.
- [Menor] `capacidad` y `d50c_forma` usan psi y pulgadas de Prezi, sin conversión ni validación; si alguien pasa kPa/cm (Waters, Smith, SysCAD) el resultado es silenciosamente erróneo. Añadir tipo/unidad explícita o conversores.
- [Menor] `capacidad` con PSF ≥ 100 da base ≤ 0 (error o NaN); `d50c_forma` mezcla ln con µm sin verificar. `particion_reducida`: no protege `exp(alfa)` para α>709 (overflow).
- [Menor] Dimensionalmente las regresiones tipo Prezi no son adimensionales (A0 absorbe las unidades): válidas solo con las unidades de calibración. Robin lo avisa en §3 de la especificación.

## 4. Tests (10 ok, reejecutados)
- Detectan errores reales en la curva: y′(d50c)=0,5, límites, monotonía, nitidez, bypass, validaciones.
- **No detectan** errores en `capacidad`, `agua_rebose`, `d50c_forma`: solo hay un test de TypeError (`test_formas_probables_sin_defaults`) que prueba la firma de Python, no la física. `test_balance_masa` es una identidad por construcción (u+o=m). No hay test de overflow (t>700, α grande). El docstring reconoce que no reproduce un ejemplo publicado: correcto y honesto.
- Sugerencia: test de equivalencia con Whiten β=0 (ya verificado aquí) y tests de propiedades (Q∝√P si A1=0,5; d50c baja con P si C3<0 etc.).

## 5. CRITERIOS_COMPARACION.md
**Correcto [V-sec]:** presiones máximas Weir/Linatex 300 kPa (≤400 mm), 200 kPa (400-600), 150 kPa (>600); UF máx. 50-52 % vol (estándar), 58 % separador; cono ideal 30-40°, cono colapsa a cuerda si el ápex es muy pequeño — todo en `sect7a.pdf` de AusIMM, que es **documento de Weir Minerals/Linatex (2011)**, y no menciona Cavex. Mi cálculo: 50-52 % vol equivale a ~72-76 % peso (ρs 2,6-2,9; ρl 1,0-1,025): el "≈70-75 %" de Robin es correcto, y 65 % peso ≈ 40 % vol (ρs 2,7-2,9), dentro del límite. Brochure Cavex de Weir existe (40CVX-800CVX, 2"-33"), sin datos de densidad de descarga (por si Robin quiere ampliar). Krebs gMAX/FLS: existencia confirmada por Robin; no revisé de nuevo el PDF.
**Críticos:**
1. [Crítico] El **% de sólidos del OVER del harnero no lo fija el ciclón** sino la humedad que retiene el harnero (abertura, área abierta, carga, pendiente, finos). Los criterios 1-5 de §1 lo atribuyen en buena parte al UF del ciclón; falta un criterio y datos del **harnero** (humedad del over vs. tamaño/finos, capacidad t/h·m², agua que escurre). Sin esto el modelo "cierra" una meta que depende de otro equipo.
2. [Crítico] Falta el criterio de **cierre del balance de agua completo** (agua en over = agua alimentación fresca − agua en OF2); el OF2 que vuelve a planta debe poder absorber esa agua y los finos: verificar capacidad de la planta (véase mi `CIRCUITO_DOS_BATERIAS.md`).
3. [Crítico] Las reglas Weir (presión/UF) se aplican a **otras marcas** (Krebs) sin fuente: debe decir "[S] extrapolación"; la tabla de marcas lo da como dato general.
**Menores:**
4. Tabla §6 pone Krebs "Presión —", pero SysCAD usa la ΔP de Plitt dentro del modelo Krebs/Tarr (d50 base=2,84·Dc^0,66, C1, C2=3,27·ΔP^-0,28, C3; leído por mí): corregir. "Presión sí (Blasius)" para Plitt: no verificado.
5. Pide d50c ±15 %, balance <10 %, dispersión >20 % entre métodos: marcados [S], aceptable, pero no tienen base; dispersión entre métodos de d50c esperable ya que K sin calibrar (sin calibración la comparación no es válida).
6. "Weir (Cavex/Linatex)": Linatex = revestimientos/bombas; Cavex = hidrociclones; separar. Metso/Multotec [NV]: correcto declararlo.
7. Validaciones útiles que faltan: **abrasión/desgaste del ápex cambia % sólidos en el tiempo**, estabilidad ante variación del caudal de alimentación fresca, agua de mar (corrosión/viscosidad; lo marcan [S]), y nivel de cajones/arranque-parada.

## 6. Lista priorizada
**Crítico:** (1) reclasificar las 3 formulaciones de §2 como no verificadas/no usar y explicar que Lynch-Rao verificable = curva + d50c log-lineal (coeficientes ilegibles); (2) añadir criterio del harnero para la meta de 65 % en el over; (3) balance de agua global y capacidad de OF2; (4) marcar reglas Weir como no transferibles a Krebs sin dato del fabricante.
**Menor:** unidades/validaciones del código; tests de comportamiento de las 3 formas o eliminarlas; corregir tabla Krebs/presión; separar Cavex/Linatex; ampliar validaciones.
