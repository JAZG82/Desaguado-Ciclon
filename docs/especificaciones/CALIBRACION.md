# Calibración del método Nageswararao con datos de planta (Fase 2, 29-12-26)
Ninguna K, α ni β tiene valor verificado. El módulo exige `Constantes(K_D0, K_Q0, K_W0[, K_V1])` y marca `calibrada=False` por defecto: el resultado lleva `valido_absoluto=False` y un aviso visible (UserWarning + `advertencias`). `constantes_placeholder()` (K=1) sirve solo para comparar tendencias.

| Parámetro | Qué mide / ajusta | Datos de planta necesarios | Cómo |
|---|---|---|---|
| K_Q0 | capacidad Q(P) | P (manómetro calibrado) y Q (flujómetro o volumen de cajón/tiempo) en ≥3 presiones, ρ pulpa, nº ciclones operando, geometría | K_Q0 = Q medio / [Dc²·√(P/ρ)·grupo geométrico]; verificar Q∝√P |
| K_D0 | d50c | granulometría por mallas de alimentación, OF y UF (≥10 mallas), balance de masa, Rf | curva de partición real → corregir por bypass → d50c; K_D0 = d50c medido / predicho con K=1 |
| α, β | agudeza y fish-hook | misma curva de partición corregida | ajuste de la curva Whiten-Beta por mínimos cuadrados (d50c fijado por K_D0) |
| K_W0 | agua al UF (Rf) | % sólidos peso en alimentación, OF y UF, densidades, caudal | Rf medido = agua UF / agua alimentación; K_W0 = Rf medido / predicho con K=1; Rf ≈ valor de la curva en finos |
| K_V1 | Rv (diagnóstico) | volumen de pulpa UF/alimentación | solo diagnóstico: no reparte sólidos |
| exponentes en conflicto (d_Du, d_Di, d_H, d_lam, w_Di, q_th) | forma del modelo | ≥2–3 condiciones de operación distintas (presión, ápex, % sólidos) | comparar PRESET_DEFECTO / PRESET_SYSCAD / PRESET_ELPILON contra datos; elegir el de menor error; **solo así pasan a ser "calibrados", no verificados contra la fuente** |
Mínimo de campaña: ≥3 condiciones × (3 repeticiones) por batería, balance de masa cerrado (<10 % [S]); datos conciliados antes de ajustar. Si solo hay 1 punto: calibra K y deja α, β como supuesto declarado.
Para el harnero (no es parte de este método): % sólidos del over y humedad; es dato imputable por Jorge.

## Registro de calibración (Ronda 3)
`valido_absoluto` ya no es un booleano declarado: se deriva de `Constantes.calibracion = Calibracion(fuente, fecha dd-mm-yy, datos_planta, n_ensayos≥3, rango_validez{Dc_m,P_kpa,cv}, alfa_calibrado, beta_calibrado, exponentes_calibrados, error_rel)`. Llenarlo requiere haber hecho la campaña de arriba; K=1,0 exacto, α/β distintos de los calibrados, operación fuera del rango o exponentes en conflicto sin calibrar ⇒ no absoluto. Los exponentes pasan a "resueltos por calibración" solo si `exponentes_calibrados` coincide con los usados (no equivale a verificación del paper).
