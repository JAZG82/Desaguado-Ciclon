# Parámetros imputables del harnero desaguador — convención única (29-12-26)
Fuente de valores: `parametros/harnero.json`. **Todos son suposiciones; no hay cifra pública verificada.**
Convención (propuesta de Alfred, adoptada): **e_i = e_fino + (e_grueso − e_fino)·y′(d_i/d50; α)**, con y′ la curva de Lynch (`particion_reducida`), d50 = abertura imputada (o `d50_um` explícito), e_i = fracción de sólidos de la clase al OVER.
Defectos [Suposición]: e_fino 0,05; e_grueso 0,95; α 4 (rango 2–12); abertura 0,5 mm (0,1–1); cw_over 65 % (meta ≥65 %), sensibilidad 70 %.
Reglas: `cw_over` es una ENTRADA con tipo `Fraccion` (unidad explícita); si el agua que exige el cw_over supera el agua alimentada se lanza **ValueError** (nunca recorte silencioso); `abertura_mm` se usa de verdad (d50 = abertura×1000 µm) y está cubierto por tests.
Anclas (no son datos de harnero): McLanahan alimenta a ≥50 % sólidos con descarga «drip-free»; underflow de ciclón de relave 70–80 % peso (Kruyswijk & Kilcullen, Paste 2024).
