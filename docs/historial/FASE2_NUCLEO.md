# Fase 2: núcleo de cálculo (Alfred, 29-12-26)
Módulos (sin GUI, solo stdlib): `circuito.py` (harnero + 2 baterías), `dimensionamiento.py` (Krebs por batería y diseño del circuito), `supuestos.py` (registro), `ciclon_krebs.py` (ecuaciones y verificaciones). `pytest -q`: 40 pruebas.

## Circuito
- Topología de Jorge; sin agua de lavado; opción por batería `destino_uf1/2` = `'harnero'` (cae sobre el harnero) o `'cajon'` (se suma al cajón de alimentación). **El balance de masa es el mismo**: ambas llegan al harnero; solo cambia el caudal que pasa por el cajón/bomba de alimentación (`q_cajon_A_Ls` vs `q_directo_harnero_Ls`). No se inventó otra diferencia.
- Solución exacta por tamaño: r_i = (1−e_i)[y1_i + (1−y1_i)·y2_i], s_A,i = F_i/(1−r_i); error si r_i ≥ 1; aviso si r_i > 0,95 (amplificación de carga circulante). Agua en forma cerrada: el agua del over la fija su % sólidos (entrada), `w_OF2 = w_F − w_OV` exacto; se verifica que el over no retenga más agua que la alimentación.
- Curva de cada ciclón: Rosin-Rammler corregida y' = 1−exp(−ln2·(d/d50c)^m) [P: SysCAD ec. 15, una fuente] con bypass = Rf por defecto [P, relación clásica]. El **método Krebs no trae curva verificada** (Eq. 1 ilegible): m y bypass son supuestos hasta calibrar.
- Objetivo de Jorge (2ª batería con el menor % sólidos en OF2): como el agua de OF2 queda fijada por el over, bajar los sólidos de OF2 es la única vía; el programa entrega `cw_of2_pct` para barrer el corte de la batería 2 (hay test: corte más fino ⇒ menor cw).
- El ≥ 65 % en el over es **entrada** (supuesto sobre el harnero), no resultado. El programa lo dice en `nota_65` y en el informe.

## Dimensionamiento
`proponer_bateria(d50c, Q, Cv, ρs, ρl, biblioteca)`: diámetro teórico a 40/50/60/70 kPa y, con la biblioteca, candidatos (Dc, n operando, n con reserva, ΔP, d50c real y desviación). ΔP se obtiene **invirtiendo la tabla del fabricante** (log-log, sin extrapolar; 40–70 kPa). Sin tabla: lo dice en `faltan`. Formato de biblioteca en el docstring del módulo (para Robin). La tabla del test es un *fixture*, no datos de fabricante.
`disenar_circuito(parcial, d50c1, d50c2, biblioteca)`: resuelve con los cortes pedidos, dimensiona ambas baterías con sus caudales, y re-resuelve con los cortes reales del primer candidato. El d50c de aplicación es la variable de diseño (no hay ecuación Krebs de capacidad ni de ápex).

## Supuestos imputados (todos registrados y mostrados en `informe()`)
t/h frescas 35, % sólidos de alimentación 35, ρs 2,7, ρl 1,025, granulometría de demostración (P80 150 µm), harnero (apertura 75 µm, e_grueso 0,95, e_fino 0,05), cw_over 65, Rf 0,30 y m 2,0 por batería, bypass = Rf, destinos = 'harnero'. **Ninguno es dato de planta**; con cualquiera imputado el informe marca "RESULTADO PRELIMINAR: NO usar para decidir compra". Con los valores por defecto los resultados son demostrativos.

## Pendiente / límites
Biblioteca real de Robin (capacidad por modelo) y tabla de ápex; curva de partición Krebs verificada; modelo del harnero; calibración con muestreo; método Krebs es de molienda (no ilustrado en desaguado).


## Actualización Ronda 3
- Harnero: convención única `e_i = e_fino + (e_grueso − e_fino)·y'(d_i/d50; α)` con curva Lynch. Defectos [Suposición]: e_fino 0,05; e_grueso 0,95; α 4; d50 = abertura imputada (defecto 500 µm, ya NO 75 µm). `cw_over` es ENTRADA (defecto 65 %), no resultado.
- `disenar_circuito` itera (Wegstein, máx. 20 iter.) hasta que Cv/caudales converjan con los cortes reales; avisa si no converge.
- Validación de biblioteca (Dc, factor_geom, estado V/P/S, coherencia tabla Q–ΔP vs diámetro). Errores controlados (`ErrorDeDiseno`), sin excepciones crudas.
- Ruta de capacidad: tabla Q–ΔP, capacidad puntual (cotización) o escalado Q∝√ΔP [Suposición], desactivado por defecto.
- Informe: banner PRELIMINAR ampliado y tabla de sensibilidad a la abertura del harnero.
- Unidades: ver `CONTRATO_UNIDADES.md`.
