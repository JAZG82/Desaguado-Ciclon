# Planteamiento de balance — circuito de desaguado (harnero + 2 baterías)
Agente Bond · 29-12-26 · Solo planteamiento, sin números de planta.

## 1. Topología (dato de Jorge)
F (alimentación fresca, pulpa) → **Cajón A** (+ UF1 + UF2) → **Harnero desaguador**: **OVER = relave final (objetivo ≥ 65 % sólidos en peso, medido en el over del harnero, confirmado por Jorge)**; undersize (US) → **Cajón B** → bomba → **Batería 1**: UF1 → vuelve al harnero (cajón A); OF1 → **Cajón C** → bomba → **Batería 2**: UF2 → vuelve al harnero; **OF2 → regresa a planta**.
Supuesto de lectura [por confirmar]: UF1 y UF2 se unen a la alimentación del harnero (descargan sobre él o en el cajón A); no hay agua de lavado en el harnero; densidad del agua de mar para ρl.

## 2. Nodos, corrientes e incógnitas
Corrientes: F, A (alim. harnero), OV (over), US, UF1, OF1, UF2, OF2. Para cada una y cada tamaño i: caudal másico de sólidos s_{k,i} y de agua w_k (8 corrientes).
Incógnitas "de proceso": harnero (partición de sólidos por tamaño a OV, e_i; humedad/agua en OV), baterías (d50c, α, β, Rf, Rv por batería, via método del ciclón: esta ruta usa Nageswararao).
Especificado/medible: F (sólidos t/h, agua, granulometría); objetivo OV ≥ 65 % sólidos peso: w_OV ≤ (35/65)·s_OV.

## 3. Ecuaciones de cierre (por tamaño i; k=1,2 baterías)
- Nodo A (mezcla): A = F + UF1 + UF2 (sólidos por tamaño, agua).
- Harnero: s_OV,i = e_i·s_A,i ; s_US,i = (1−e_i)·s_A,i ; agua: w_OV = h·(s_OV total) con h = (1−x)/x, x = % sólidos peso en over (≥0,65); w_US = w_A − w_OV.
- US → Batería 1 (alimentación = US, sin otra entrada, cajón B es pasivo): s_UF1,i = y1(d_i)·s_US,i ; s_OF1,i = (1−y1)·s_US,i ; w_UF1 = Rf1·w_US ; w_OF1 = (1−Rf1)·w_US. Análogo para batería 2 con OF1.
- Curva y_k(d) = Rf_k + (1−Rf_k)·y′_k(d/d50c,k; α_k, β_k) ; d50c_k, Rf_k, Q_k de §ecuaciones del modelo (ESPECIFICACION).
- Restricción hidráulica: Q_k = N_k·Q(P_k,geometría) = caudal volumétrico de la corriente de alimentación de la batería k (liga P_k con el balance).
- Cierre global: F = OV + OF2 (sólidos por tamaño y agua).
- Densidad: pulpa por corriente con ρs, ρl (agua de mar) → m³/h, %sólidos peso y volumen.

## 4. Grados de libertad y qué se resuelve con datos mínimos
Conocidos F y la geometría/P de cada batería con K calibradas (Rf_k, d50c_k, α_k, β_k) y e_i (partición del harnero) y x (≥ 0,65): el sistema es **cuadrado** con lazo de recirculación → determinado. Datos mínimos: (1) F sólidos y granulometría, % sólidos F; (2) apertura y eficiencia del harnero (o su curva e_i y la humedad del over); (3) geometría y P de cada batería; (4) constantes de calibración del ciclón (necesitan campaña). Sin calibración se puede resolver solo *globalmente*: sólidos y agua totales (ignorando tamaño): OV sólidos = F sólidos − sólidos en OF2; con x=0,65 el agua en OV queda fijada, y el agua restante (F_agua − w_OV) sale por OF2 → **el agua que debe salir por OF2 es consecuencia directa del objetivo en el over**. Pregunta clave: ¿el over alcanza 65 % solo por escurrimiento (depende de la humedad que retiene el harnero, no del ciclón)? El harnero fija el %; el ciclón decide cuánto fino recircula y cuánta agua se saca vía OF2.
Importante: el criterio de 65 % es sobre el OVER; el UF del ciclón no necesita ser ≥ 65 %, pero su sólido recirculado afecta la carga al harnero y su humedad. Validación: x_OV,calc ≥ 0,65 con holgura; si no, aumentar Rf menor / ápex más cerrado o cambiar harnero.

## 5. Método de resolución
**Sustitución sucesiva:** (1) suponer UF1=UF2=0; (2) calcular A=F; harnero → US; batería 1 → UF1, OF1; batería 2 → UF2, OF2; (3) recalcular A = F + UF1 + UF2 y repetir hasta que ‖ΔUF‖/‖UF‖ < 1e−6 (convergencia por tamaño y agua; la recirculación de gruesos suele ser lenta → usar Wegstein/aceleración). (4) Verificar cierre y x_OV. Con presión/caudal acoplado: dentro del lazo recalcular P_k desde Q_k (Q∝√P) y d50c_k, Rf_k.
**Solver:** unificar variables (s_{k,i}, w_k, P_k) y resolver con Newton/least_squares (scipy) incluyendo el objetivo x_OV ≥ 0,65 como restricción; útil para dimensionar N_k, Do, Du.
**Datos con ruido:** conciliar con mínimos cuadrados ponderados antes de calibrar.

## 6. Preguntas para Jorge
¿Ubicación exacta de entrada de UF1/UF2 (cajón A o sobre el harnero)? ¿Hay agua de lavado en el harnero? ¿%sólidos 65 % se mide en peso en el over (confirmado) — con qué método de muestreo? ¿El caudal OF2 que vuelve a planta se limita (balance de agua de la planta)? ¿Qué tonelaje de F entra al circuito (no necesariamente 35 t/h de molino)?

## 7. Actualización Fase 2 (respuestas de Jorge, 29-12-26)
- **Destino de UF1 y UF2 elegible**: (a) descarga sobre el harnero o (b) se suma al cajón de alimentación; matemáticamente ambos suman a A (mismo balance); cambia solo la hidráulica/mezcla. No hay agua de lavado.
- **Datos imputables**: alimentación fresca y datos del harnero (e_i, humedad del over) se pueden imputar, marcados como [SUPUESTO] en toda salida.
- **Criterio principal de la 2ª batería**: mínimo % de sólidos en su OVERFLOW (OF2, retorna a planta); el resto de variables son grados de libertad de diseño. El ≥ 65 % en el over del harnero se mantiene como restricción/validación (dato del harnero imputable).
- Objetivo del programa: calcular las dos baterías necesarias (nº ciclones, geometría, presión) bajo los supuestos; la resolución del lazo (§5) y la comparación Krebs/Nageswararao/Lynch-Rao se integran en la fase siguiente.
