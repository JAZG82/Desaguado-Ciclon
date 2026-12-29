# Trazabilidad de constantes (generado por `python -m desaguado.trazabilidad > docs/CONSTANTES.md`)
Estados: V verificada contra fuente consultada · P probable (fuente única/secundaria) · S suposición · C conflicto entre fuentes.
**Alcance:** cubre las constantes de Krebs, del circuito/harnero (defectos imputados), de Nageswararao y los umbrales de aviso. Los límites de validación de entradas (rangos de plausibilidad) son [S] y están en el código (`calculo.py`, `biblioteca.py`, `dimensionamiento.py`).
**Ninguna V fue contrastada con un PDF original**: las fuentes se leyeron por resúmenes web (911metallurgist bloqueado por el proxy).

| Módulo | Constante | Valor | Estado | Fuente / nota |
|---|---|---|---|---|
| Krebs | d50c_base_a | 2.84 | V | Arterburn, Eq. 3 (911metallurgist.com) y SysCAD Cyclone eq. 2 |
| Krebs | d50c_base_exp | 0.66 | V | ídem |
| Krebs | c1_cv_max | 53.0 | P | Arterburn Eq. 4 reconstruida (reproduce C1=4,09 del ejemplo) y SysCAD eq. 3. P y no V: una sola familia de fuentes, sin tercera independiente |
| Krebs | c1_exp | -1.43 | P | ídem (transcripción coherente con el ejemplo trabajado, pero fuente única; Arterburn la describe como medida relativa de viscosidad) |
| Krebs | c2_a | 3.27 | V | Arterburn Eq. 5 y SysCAD eq. 4 |
| Krebs | c2_exp | -0.28 | V | ídem |
| Krebs | c3_num | 1.65 | V | Arterburn Eq. 6 reconstruida (reproduce C3=0,93) y SysCAD eq. 5 |
| Krebs | TABLA1 (multiplicador d50c vs % pasante) | [(50.0, 2.78), (60.0, 2.08), (70.0, 1.67), (80.0, 1.25), (90.0, 0.91), | V | Arterburn, Tabla 1 (resumen web; PDF original no leído) |
| Krebs | LIM (ΔP 40-70 kPa, apex 10-35 % Dc, vortex 25-45 % Dc, d50c 40-400 µm, reserva 20-25 %) | {'dP_kPa': (40.0, 70.0), 'cv_uf_primaria': (50.0, 53.0), 'cv_uf_remoli | P | Arterburn vía resumen web; no contrastado con el PDF |
| Krebs | C1 como ecuación única | ((53-Cv)/53)^-1.43 | P | Una sola familia de fuentes (Arterburn/SysCAD); es una medida de viscosidad. Coherente con las filas c1_*: ambas P |
| Krebs | C3: exponente 0,5 (errata de fuente) | 0.5 | C | Una página UAF (millops.community.uaf.edu) imprime exponente −0,5 y «ρm»; no reproduce el ejemplo (C3=0,93 con SG 2,9) y se descarta; Arterburn lo imprime ilegible |
| Krebs | d50c base a: 2,84 vs 2,86 | 2.84 | C | NPTEL (módulo 5, lec. 5) da D50b = 2,86·D^0,66; Arterburn y SysCAD dan 2,84 (se usa 2,84) |
| Krebs | caudal_plitt_referencial: 1,88 Q^1,78 exp(0,0055 Cv)/(Dc^0,37 Di^0,94 h^0,28 (Du²+Do²)^0,87) | ver krebs.py | P | Solo verificada en la documentación de SysCAD, no en Plitt (1976); REFERENCIAL, no se usa para dimensionar (da 23-32 L/s vs 40 L/s del gráfico Krebs) |
| Krebs | CW_UF_REFERENCIA_SIN_CUERDA | 50.0 | P | Notas UAF/AMIT 145: «hasta ~50 %» SIN base declarada (peso o volumen); regla Weir/Linatex 50-52 % VOLUMEN (citada por Robin, no verificada por Alfred). Umbral NO VERIFICADO |
| Krebs | CV_UF_ALERTA_VOL | 45.0 | S | Umbral de alerta de cuerda en % volumen, decisión del programa |
| Krebs | cono de descarga sano | {'Arterburn (leído por Alfred)': (20, 30), 'Weir/AusIMM, citado por Ro | C | Arterburn 20-30° (leído por Alfred) vs Weir/AusIMM 30-40° (citado por Robin, no verificado por Alfred): conflicto sin resolver |
| Circuito | curva Rosin-Rammler corregida y'=1-exp(-ln2 (d/d50c)^m) | m=2 (defecto) | P | SysCAD ec. 15 (fuente única) |
| Circuito | curva de Lynch del harnero | alfa=4 (defecto) | P | forma: Lynch (secundaria); alfa: Suposición |
| Defecto imputado | solidos_th | 35.0 | S | Suposición: ~35 t/h de molino (dato de Jorge); no confirmado que sea lo que llega al desaguado |
| Defecto imputado | cw_alim_pct | 35.0 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta |
| Defecto imputado | rho_s | 2.7 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta; medir con picnómetro |
| Defecto imputado | rho_l | 1.025 | S | Agua de mar; 1,025 por confirmar |
| Defecto imputado | harnero.apertura_um | 500.0 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta; sin datos del harnero (0,5 mm, valor de Robin dentro de su rango 0,1-1 mm). ES EL DATO DE MAYOR SENSIBILIDAD: ver tabla |
| Defecto imputado | harnero.d50_um | None | S | Suposición: d50 del harnero = abertura (sin fuente que relacione ambos) |
| Defecto imputado | harnero.alfa | 4.0 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: nitidez de la curva de Lynch del harnero (rango 2-12 de Robin) |
| Defecto imputado | harnero.e_grueso | 0.95 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: fracción de sólidos gruesos que va al over |
| Defecto imputado | harnero.e_fino | 0.05 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: fracción de sólidos finos al over por arrastre de humedad (rango 0-0,3 de Robin) |
| Defecto imputado | curvas_calibradas | False | S | Las curvas de partición de las baterías (m, Rf, bypass) NO están calibradas con muestreo de planta |
| Defecto imputado | cw_over_pct | 65.0 | S | ENTRADA, no resultado: objetivo de Jorge (>= 65 % en peso en el over). Defecto 65 = caso conservador para OF2 (over más húmedo deja menos agua en OF2); ver sensibilidad a 70 |
| Defecto imputado | bateria1.rf | 0.3 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: fracción del agua de alimentación que va al underflow |
| Defecto imputado | bateria2.rf | 0.3 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: fracción del agua de alimentación que va al underflow |
| Defecto imputado | bateria1.m | 2.0 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: agudeza de la curva Rosin-Rammler |
| Defecto imputado | bateria2.m | 2.0 | S | Suposición de DEMOSTRACIÓN, sin respaldo de planta: agudeza de la curva Rosin-Rammler |
| Defecto imputado | bateria1.bypass | None | S | Por defecto = Rf (bypass de finos igual a la fracción de agua al underflow; relación clásica [P]) |
| Defecto imputado | bateria2.bypass | None | S | Por defecto = Rf (bypass de finos igual a la fracción de agua al underflow; relación clásica [P]) |
| Defecto imputado | destino_uf1 | harnero | S | Opción: 'harnero' (descarga sobre el harnero) o 'cajon' (se suma al cajón de alimentación) |
| Defecto imputado | destino_uf2 | harnero | S | Opción: 'harnero' o 'cajon' |
| Nageswararao | exponente d_Du | -0.47 | C | El Pilón -0.47 / SysCAD -0.50 |
| Nageswararao | exponente d_Di | 0.2 | C | SysCAD +0.20 / El Pilón -0.50 |
| Nageswararao | exponente d_H | -0.22 | C | SysCAD -0.22 / Ghadirian -0.53 (¿error de extracción?) |
| Nageswararao | exponente d_lam | 0.93 | C | SysCAD 0.93 / Ghadirian 0.27 (¿error de extracción?) |
| Nageswararao | exponente w_Di | -0.5 | C | SysCAD -0.50 / Ghadirian +0.50 |
| Nageswararao | exponente q_th | -0.1 | C | SysCAD -0.10 / El Pilón ambiguo (-0.10 o 0.20) |
| Nageswararao | exponente v_Do | -0.94 | P | solo El Pilón |
| Nageswararao | exponente v_Du | 1.83 | P | solo El Pilón |
| Nageswararao | exponente v_Di | -0.25 | P | solo El Pilón |
| Nageswararao | exponente v_H | -0.31 | P | solo El Pilón |
| Nageswararao | exponente d_Dc | -0.65 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente d_Do | 0.52 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente d_Lc | 0.2 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente d_th | 0.15 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente q_Dc | -0.1 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente q_Do | 0.68 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente q_Di | 0.45 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente q_Lc | 0.2 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_Dc | 0.0 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_Do | -1.19 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_Du | 2.4 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_Lc | 0.22 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_th | -0.24 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_H | -0.53 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente w_lam | 0.27 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente v_Lc | 0.22 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | exponente v_th | -0.24 | P | SysCAD (secundaria); paper de 2004 no verificado |
| Nageswararao | λ (hindered settling) variante nageswararao: 10^(1,82 Cv)/(8,05 (1-Cv)²) | 1,82; 8,05 | P | SysCAD/fuente secundaria; paper de 2004 no verificado |
| Nageswararao | λ variante richardson_zaki: (1-Cv)^2,39 | 2,39 | P | Richardson-Zaki clásico adoptado por Bond; no verificado en este proyecto |
| Nageswararao | ALFA_MAX, BETA_MAX | 700; 10 | S | Límites numéricos de seguridad (evitan overflow), no valores de la literatura |
| Nageswararao | K_D0, K_Q0, K_W0, K_V1 | sin valor | S | requieren campaña de calibración (docs/SOLICITUD_DATOS.md); sin K no hay valores absolutos |
