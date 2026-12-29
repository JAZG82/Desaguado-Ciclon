# Especificación — Método Nageswararao para selección de hidrociclones
Agente: Bond (ruta alternativa) · Fecha: 29-12-26 · Estado: FASE 1 (sin datos de planta)

## 0. Leyenda de verificación y advertencia principal
- **[Verificado: fuente]** contrastado con una fuente accesible. **[Probable]** coincide en ≥1 fuente secundaria pero no en el original. **[Suposición]** decisión mía. **[No verificado]** no se pudo comprobar.
- **ADVERTENCIA:** el paper original (Nageswararao, Wiseman & Napier-Munn, *Minerals Engineering* 17 (2004) 671–687, título "Two empirical hydrocyclone models revisited") **no fue accesible** (hosts bloqueados / PDF sin texto). Volumen y páginas provienen de mi memoria: **[No verificado]**; sí está verificado que el título existe y que lo citan terceros (resultados de búsqueda: catálogos bibliográficos; tesis Ghadirian, U. Alberta 2014 §2.2.1, y tesis U. Cape Town §2.10.2.3 que lo describe como "Nageswararao (1978)" y cita versiones 1995/2001/2004).
- Las ecuaciones de abajo provienen de la **documentación SysCAD** (help.syscad.net, páginas "Cyclone" e "Hydrocyclone", que cita a Nageswararao et al. 2004) → **[Probable]**, fuente secundaria. Otras fuentes secundarias (tesis Ghadirian 2014; artículo Buzwagi, *Tanzania J. Sci.* 48(2), DOI 10.4314/tjs.v48i2.24; estudio El Pilón) coinciden en la estructura pero **difieren en algunos exponentes** (§3). Las extracciones de texto de esas fuentes están degradadas.
- **Nombre:** "modelo de Nageswararao" (JKMRC; base: Nageswararao 1978 y tesis PhD 1995, ampliación de Lynch & Rao). Implementado en JKSimMet; SysCAD y Met Dynamics lo llaman "Hydrocyclone (Nageswararao)". Años 1978/1995 [Probable: tesis UCT]. No hay "variantes" verificadas salvo: (a) factor de sedimentación impedida λ alternativo (Nageswararao vs Richardson–Zaki, SysCAD) y (b) calibración de K por diámetro (K_D1 = K_D0·Dc^−0.65, K_Q1 = K_Q0·Dc^−0.10), [Probable].

## 1. Variables y unidades (convención SysCAD) [Probable]
| Símbolo | Significado | Unidad |
|---|---|---|
| Dc, Di, Do, Du, Lc | diámetro cilindro, alimentación (equiv.), vortex finder, ápex, largo cilindro | cm |
| θ | ángulo total del cono | grados |
| P | presión de alimentación | kPa |
| ρp | densidad de pulpa alimentación | t/m³ |
| Cv | fracción volumétrica de sólidos en alimentación | 0–1 |
| Q | caudal de pulpa por ciclón | l/min |
| d50c | tamaño de corte corregido (por bypass) | µm |
| Rf | fracción del agua de alimentación que va al underflow | 0–1 |
| Rv | fracción del volumen de pulpa que va al underflow | 0–1 |
| α, β, β* | agudeza, "fish-hook", normalizador de la curva Whiten-Beta | – |
| K_D0, K_Q0, K_W0, K_V1 | constantes de calibración (dependen de la alimentación) | – |

## 2. Ecuaciones [Probable: SysCAD "Cyclone" ec. 12–14, 18 y "Hydrocyclone"]
1. **Capacidad:** Q / (Dc²·√(P/ρp)) = K_Q0 · Dc^−0.10 · (Do/Dc)^0.68 · (Di/Dc)^0.45 · (Lc/Dc)^0.20 · θ^−0.10
   (→ Q ∝ √P; invertible para P dado Q).
2. **Corte corregido:** d50c/Dc = K_D0 · Dc^−0.65 · (Do/Dc)^0.52 · (Du/Dc)^−0.50 · (Di/Dc)^0.20 · (Lc/Dc)^0.20 · θ^0.15 · [P/(ρp·g·Dc)]^−0.22 · λ^0.93
3. **Sedimentación impedida:** λ = 10^(1.82·Cv) / (8.05·(1−Cv)²) (Nageswararao) ; alternativa λ = (1−Cv)^2.39 (Richardson–Zaki). La tesis UCT lista el símbolo λ = Cv³/(1−Cv)² y la tesis Ghadirian Cv/(1−Cv)³: **discrepancia sin resolver** (probablemente versiones antiguas 1978/1995 vs 2004).
4. **Agua al underflow:** Rf = K_W0 · Dc^0.00 · (Do/Dc)^−1.19 · (Du/Dc)^2.40 · (Di/Dc)^−0.50 · (Lc/Dc)^0.22 · θ^−0.24 · [P/(ρp·g·Dc)]^−0.53 · λ^0.27
5. **Pulpa al underflow (Rv):** Rv = K_V1 · (Do/Dc)^−0.94 · (Du/Dc)^1.83 · (Di/Dc)^−0.25 · (Lc/Dc)^0.22 · θ^−0.24 · [P/(ρp·g·Dc)]^−0.31 — **[Probable-débil]**: solo estudio El Pilón (extracción parcial) y lista de exponentes del artículo Buzwagi (0.94, 1.83, 0.31, 0.25, 0.22); sin confirmar signos.
6. **Curva Whiten-Beta (corregida, a underflow):** y′(x) = 1 − [(e^α −1)/(e^{αβ*x} + e^α −2)]·(1+ββ*x), x = d/d50c. [Probable: SysCAD ec. 18]. β* **[Suposición]**: raíz de y′(1)=0,5 (con β=0, β*=1). SysCAD dice que β* "preserva la definición de d50" sin dar fórmula.
7. **Curva real:** y(d) = Rf + (1−Rf)·y′(d) (bypass de finos = Rf, definición clásica; SysCAD la declara para Rosin-Rammler/Lynch; su aplicación a Whiten-Beta aquí es **[Suposición]** — SysCAD indica que su curva Whiten "ya es real"; reconciliar con el original).
8. **Reparto de sólidos (derivado, base volumétrica):** V_sólido,UF = Rv·Q_pulpa − Rf·Q_agua. Es consecuencia de balance, no del paper. Rv y Rf son modelos independientes → puede dar sólidos fuera de [0, alimentación]: se avisa.

## 3. Exponentes en conflicto entre fuentes (NO resueltos)
| Término | SysCAD (usado) | Otra fuente |
|---|---|---|
| d50c: (Du/Dc) | −0.50 | −0.47 (El Pilón) |
| d50c: (Di/Dc) | +0.20 | −0.50 (El Pilón) |
| d50c: P-grupo / λ | −0.22 / 0.93 | −0.53 / 0.27 (Ghadirian; parece copia de Rf, probable error de extracción) |
| Rf: (Di/Dc) | −0.50 | +0.50 (Ghadirian) |
| Capacidad: θ | −0.10 | "−0.10 o 0.20" ambiguo (El Pilón) |
La implementación deja todos los exponentes en la clase `Exponentes` para sustituirlos tras obtener el paper original (**acción: Jorge o Alfred/Robin con acceso a Elsevier/JKMRC**).

## 4. Supuestos y unidades dudosas [Suposición]
- SysCAD da longitudes en cm pero el grupo P/(ρp g Dc) mezcla kPa, t/m³, m/s² y cm; yo lo evalúo como (P/ρg [m]) / (Dc [m]). Un cambio de convención reescala K_D0/K_W0 (afecta solo la calibración, no la forma). Hay que fijarlo con el original.
- Las K **no tienen valor por defecto**: ningún valor publicado fue verificado. Todo K debe calibrarse con planta (§6).
- Geometría tipo Krebs: las relaciones se calibraron con ciclones Krebs [Probable: El Pilón, Buzwagi]; para otra marca K cambia.

## 5. Entradas / salidas
- Entradas: geometría (Dc, Di, Do, Du, Lc, θ, n° ciclones), P o Q, ρp, Cv, ρs, K y exponentes, α, β.
- Salidas: Q por ciclón y batería, P (inversa), d50c, Rf, Rv, reparto de agua/sólidos a UF y OF, %sólidos UF (peso y volumen), curva de partición real y corregida, bypass (=Rf), agudeza (α).
- Rango de validez: **[No verificado]**. Los ejemplos accesibles son ciclones industriales de 0,25–0,66 m aprox. (El Pilón 0,508 m; no se confirmó el rango del original). No extrapolar a Dc pequeños sin verificar.

## 6. Límites operacionales
- Cuerda (roping) en ápex, % sólidos máximo en descarga, relación Du/Do (vortex/ápex): el modelo **asume descarga libre** [Probable: SysCAD] y **no predice roping**. JKSimMet/Met Dynamics reportan criterios de Plitt (SPOC) y Bustamante/Concha para spray/cuerda, **sin fórmulas accesibles** → **[No verificado]**; no incluyo umbrales numéricos. El código acepta límites solo como parámetros del usuario (no implementado en fase 1, solo avisos Du ≥ Do y Rf>1).
- Aviso "fish-hook": si el Rf es bajo, algunos tamaños irían 100% a overflow (SysCAD) → reducir β o validar el % sólidos UF requerido.
- **Criterio de proyecto (Jorge):** relave final ≥ 65 % sólidos en peso, medido en el OVER del harnero (no en la descarga del ciclón). Los límites de ápex del ciclón deben verificarse en el balance completo (ver CIRCUITO_DOS_BATERIAS.md).

## 7. Comparación con Plitt (1976)
Ecuaciones Plitt [Probable: SysCAD]: d50 = 50.5·Dc^0.46·Di^0.6·Do^1.21·e^{0.063Cv}/(Du^0.71·h^0.38·Q^0.45·(ρs−ρl)^0.5); ΔP = 1.88·Q^1.78·e^{0.0055Cv}/(Dc^0.37·Di^0.94·h^0.28·(Du²+Do²)^0.87); S = 1.9·(Du/Do)^3.31·h^0.54·(Du²+Do²)^0.36·e^{0.0054Cv}/(H^0.24·Dc^1.11), Rv=S/(S+1); m = 1.94·e^{−1.58Rv}·(Dc²h/Q)^0.15 (Cv en % vol.; cm; µm).
| Aspecto | Nageswararao | Plitt |
|---|---|---|
| Origen | empírico JKMRC, multi-geometría Krebs | empírico (Plitt 1976, rev. Flintoff 1987), 1976 |
| d50 | grupos adimensionales + λ (sed. impedida) | potencias directas + e^{0.063Cv} y ρs−ρl |
| Caudal–presión | Q ∝ √P (K_Q0) | ΔP ∝ Q^1.78 (no raíz) |
| Split | Rf (agua) y Rv (pulpa) separados | un solo S/Rv (pulpa) |
| Agudeza | α y β libres (Whiten-Beta, fish-hook) calibrados | m = f(Rv, Q, geometría) predicha |
| Calibración | K_D0, K_Q0, K_W0, K_V1 obligatorias | factores de corrección opcionales |
| Parecido | ambos ciclones tipo Krebs, descarga libre, requieren sintonía con planta |
Nota: la ecuación de Plitt cita "h" (altura libre de vórtice); en Nageswararao SysCAD dice que se deriva de la geometría.

## 8. Ejemplo resuelto publicado
**No se encontró ninguno verificable** (el paper original no accesible; las fuentes secundarias dan tablas de resultados de cortes, p. ej. Buzwagi 221,20/251,10/204,15 µm, pero **no** los K ajustados ni la geometría completa para reproducirlos). Los tests solo comprueban consistencia interna; `test_ejemplo_publicado` está en *skip* con esa razón.

## 9. Limitaciones y calibración
Modelo empírico sin física de mezcla fina/viscosidad (crítica en tesis UCT: considera solo ρ y λ). Con agua de mar (ρ≈1,025 [por confirmar]) usar ρl real. Calibrar K_D0 y α,β con curva de partición de planta, K_Q0 con curva Q–P, K_W0/K_V1 con balance de agua/pulpa en UF/OF.

## 10. Cambios de la Fase 2 (29-12-26)
- Curva real acotada a [0,1]; `exp(α)` protegido (α ∈ (0,700], si no, error); β ∈ [0,10] (tope numérico [Suposición]); si no existe β*, error explícito.
- **Una sola vía de reparto de sólidos**: curva y(d)+Rf (`reparto_solidos`). Rv solo diagnóstico (no se usa en el balance). Se valida ρp = cv·ρs + (1−cv)·ρl (tolerancia 1 %).
- Exponentes en conflicto configurables con registro (`ESTADO_EXPONENTES`, `estado_exponentes`) y avisos en cada evaluación; defecto d50c Du = −0,47 (El Pilón, recomendado, **[Probable]**, no verificado) y presets `PRESET_SYSCAD` (Du −0,50) y `PRESET_ELPILON` (Du −0,47, Di −0,50). Los signos de Di (d50c, Rf) y Rv quedan marcados "conflicto/débil". λ: fórmula 2004 (SysCAD) [Probable].
- `evaluar_ciclon(geo, P, cv, ρs, K, …)`: d50c, Q, Rf y curva; método alternativo calibrable a Krebs. `dimensionar_n_ciclones`: n operando/instalado para un caudal dado.
- Tests: 48 (valores literales calculados de forma independiente, dimensionalidad cm/m, sensibilidad por exponente, 6 mutantes). **Limitación:** los literales validan la implementación contra la transcripción de SysCAD, no contra el paper (sigue sin existir un ejemplo publicado verificable).

## 11. Ronda 3 (29-12-26) — correcciones por la revisión de Robin
- **Contrato de unidades (SI):** m, kPa, m³/s, kg/s, fracciones 0–1, tamaños de partícula en µm (alineado con `contrato_unidades.py` de Alfred; su `docs/CONTRATO_UNIDADES.md` aún no existía: si difiere, ajustar solo `ciclones_nr/entrada.py`). K y exponentes siguen en la convención de la fuente (cm, l/min, kPa, t/m³, µm); la conversión es interna y está testeada (`Geometria.desde_cm/desde_mm`, `caudal_m3s`).
- **`valido_absoluto` es DERIVADO**, ya no se declara: requiere `Calibracion` completa (fuente, fecha dd-mm-yy, datos de planta, ≥3 ensayos, rango de validez Dc/P/Cv, α y β calibrados, exponentes calibrados si hay conflicto), operación dentro del rango, K ≠ 1,0 exacto y finitas, y β=0 (o β calibrado). Sin eso la lista `motivos_no_absoluto` dice por qué. Validaciones físicas: Du < Do < Dc, Di < Dc, θ ∈ [3°, 45°] y Dc ∈ [2 cm, 1,5 m] (**[Suposición]** de plausibilidad; detectan mm/cm/m mezclados), NaN/inf y K ≤ 0 → `ErrorEntrada`.
- **Resultados no físicos fallan:** Rf > 1 (ya no se limita), OF sin sólidos o sin agua, UF sin agua, o cv del UF > 0,64 (empaquetamiento aleatorio, **[Probable]**) → `ResultadoNoFisico` (o `permitir_no_fisico=True` ⇒ `valido_fisico=False`). Aviso por cv_UF > 0,52 (Weir/Linatex, AusIMM `sect7a`, **[V-sec]**: 50–52 % vol).
- **Bypass Rf: UNA sola aplicación.** Fuentes: SysCAD "Cyclone" ec. 17 aplica y = y′ + Rf(1−y′) a las curvas de Lynch/Rosin-Rammler; dice que la Whiten-Beta (ec. 18) "ya es la recuperación real". Pero la ec. 18 transcrita da y(0)=0 (sin bypass de finos), lo que contradice esa frase salvo que el factor C = 1−Rf (el estudio El Pilón escribe "C = 100 − Rf (%)") multiplique el término de overflow. Álgebra: Rf + (1−Rf)·y′ ≡ 1 − (1−Rf)·A(x), **la misma curva**; por tanto el código aplica Rf **solo** en `curva_real`; `reparto_solidos` recibe y_real ya hecha y no vuelve a aplicarlo (test). **[Suposición]** que C = 1−Rf; sin el paper no se puede confirmar. Si el original usara Rf distinto en la Whiten, el cambio es local a `curva_real`.
- **β>0 deshabilitado** por defecto (`ErrorEntrada`); con `permitir_beta_positivo=True` se marca `beta_no_verificado`, no es absoluto, y se recorta a [0,1] **una vez**, en `curva_real`. Motivo: Robin mostró que con la ecuación transcrita β>0 *reduce* la recuperación de finos (negativa a tamaños finos) en vez de producir un fish-hook; probablemente falta un término (p. ej. '−β') o el signo de β*: **[No verificado]**. Con β=0 la curva está en [0,1) por construcción (se afirma, no se recorta).
- **Exponentes en conflicto = bandera booleana** `exponentes_en_conflicto` + `exponentes_detalle` en todo resultado (`ResultadoCiclon`, `BalanceBateria` vía `banner()`); mira el **valor real usado** (por defecto / alternativa documentada / fuera de toda fuente / resuelto por calibración); no depende de `warnings`.
- **`dimensionar_n_ciclones`:** reserva porcentual (defecto 20 %, aviso fuera de 20–25 % de Arterburn), errores controlados (Q≤0, P≤0, NaN, K_Q0≤0, reserva fuera de [0,1]).
- **Integración:** `ciclones_nr/adaptador.py` (`entrada_biblioteca`) + `proto/hook_calc_fn.patch` (aplica a `dimensionamiento.py` de Alfred; `calc_fn` y `validez_fn`; probado en `tests/test_integracion_hook.py`).
- **Tests:** 84; `tools/mutar.py` aplica 35 mutantes (incluye los 5 de Robin y los de la nueva lógica): 35 muertos, 0 sobreviven. `max(1,…)` ya no existe (Q>0 validado ⇒ n ≥ 1). Se eliminaron los tests que solo afirmaban «la salida cambia».
