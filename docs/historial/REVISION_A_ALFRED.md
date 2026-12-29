# Revisión cruzada de Robin al trabajo de Alfred (método Krebs)
Fecha: 29-12-26 · Repo revisado: /home/claude/ciclones-krebs (solo lectura; no se modificó. Copia de trabajo para mutaciones en /tmp/mut_robin).
Etiquetas: [V] contrastado en fuente nombrada · [P] una sola fuente/ilegible · [S] suposición · [NV] no verificado.
Límite: todo se leyó vía WebFetch (resúmenes de página; los PDF crudos están bloqueados). **No logré una fuente realmente independiente del tronco Arterburn/Tarr/SysCAD para C1.**

## 1. Ecuaciones: fuente → valor → estado
| Constante | Arterburn (911metallurgist PDF) | SysCAD (help.syscad.net/Cyclone) | Otras | Estado |
|---|---|---|---|---|
| d50c base = 2,84·Dc^0,66 (cm→µm) | 2,84; ej. 25,4 cm→24 µm | 2,84·Dc^0,66 | Notas AMIT 145 (UAF, millops.community.uaf.edu): 2,84 y 0,66; **NPTEL (módulo 5, lec. 5): "D50b = 2,86 D^0,66"** | [V] 2,84 en 3 fuentes; **2,86 en NPTEL** (discrepancia 0,7 %, inmaterial, anotar) |
| C1 = ((53−Cv)/53)^−1,43 | exponente −1,43 inferido (layout ilegible), reproduce 4,09 con Cv=33,2 | idéntica, texto claro | copia Arterburn en studfile.net (no independiente) | [V] Arterburn+SysCAD; **no hay tercera fuente independiente** |
| C2 = 3,27·ΔP^−0,28 (kPa) | símbolo ΔP faltante; reproduce ≈1,1 a 50 kPa | idéntica | AMIT 145 UAF: 3,27·P^−0,28, P en kPa | [V] 3 fuentes |
| C3 = (1,65/(ρs−ρl))^**+0,5** | exponente inferido por ejemplo (0,93 con SG 2,9) | **+0,5**, texto claro | AMIT 145 UAF: exponente **−0,5** y "ρm" | [V] +0,5 (Arterburn+SysCAD+ejemplo numérico). UAF es erróneo: con −0,5 daría 1,07, no 0,93, y su propia explicación es incoherente |
| Tabla 1 (98,8→0,54 … 50→2,78) | sí | — | AMIT 145 UAF: mismos 7 pares; studfile idem | [V] 2 fuentes |
| Validez Cv<53 | implícita | "debe ser <53" en nota teórica, pero la página de entrada dice ">53 %" (contradicción interna de SysCAD) | — | [V] <53 por matemática; el código rechaza ≥53: correcto |
Wills y Mular-Jull originales: **no los pude abrir** [NV]; el nombre "Mular y Jull 1978" proviene de Arterburn, no de lectura directa.
**Veredicto ecuaciones:** coherentes y bien elegidas, incluida la decisión de descartar el exponente −0,5 de UAF. Alfred acierta.

## 2. ¿El ejemplo de los tests es el publicado?
Sí. Re-leí Arterburn: 250 t/h sólidos, 40 % sólidos peso en rebose, 60 % −74 µm, SG 2,9, carga circulante 225 %, UF supuesto 75 % peso, ΔP 50 kPa; resultados 1374 t/h, 59,1 % peso, 33,2 % vol, SG 1,632, 234 L/s, UF 106 L/s, d50c req. 154 µm, C1 4,09; C2 1,1; C3 0,93; base 37 µm; 51 cm; 40 L/s; 6 ciclones; ≈18 L/s UF/ciclón; ápex 9,5 cm [V]. Los valores esperados en los tests (1374, 59,1, 33,2, 1,632, 234, 106, 154, 4,09, 1,1, 0,93, 37, 6, 18) **vienen del texto**, no de la implementación (verifiqué que el balance de Arterburn cierra). Tolerancias razonables.
Matices: (a) 40 L/s/ciclón y el 51 cm salen de gráficos, no de ecuación → se pasan como entrada; (b) el test "seleccion superior = 51" es casi tautológico, porque la lista incluye 51; (c) un único ejemplo, de **molienda**, no de desaguado.

## 3. ρl = 1,025 en C3 y agua de mar
- Con la fórmula de Arterburn (GL = SG del líquido, "normalmente 1,0") usar la SG real del líquido es coherente con el texto [V texto; aplicación a agua de mar = S, sin validación publicada].
- Efecto cuantitativo (calculado con el módulo de Alfred, ejemplo con Cw 59,1 %, SG 2,9): C3 pasa de 0,932 a 0,938 (+0,7 %, casi nulo). **El efecto mayor es indirecto:** a igual Cw, Cv sube de 33,26 a 33,81 % y C1 de 4,10 a 4,27 (+4 %). C1·C3 +4,8 % → d50c base requerido ~5 % menor → Dc ~7 % menor. No es despreciable y exige usar ρl en toda la cadena (Cw↔Cv), como hace el código.
- Viscosidad: Arterburn describe C1 como medida relativa de viscosidad de la pulpa y menciona la viscosidad del líquido como factor; **no trae corrección**. Temperatura base 20 °C/1 cP [V UAF/Arterburn]. No hay fuente sobre agua de mar en Krebs [NV].

## 4. Tests (12 pasan): ¿detectan errores reales?
Hice 16 mutaciones en copia temporal. **Muertas (detectadas):** d50c base 2,86; exponente C1; exponente C2; signo C3; constante 53; filas de Tabla 1; exponente 0,66; interpolación; división por n_op. **Sobrevivieron (no detectadas):** reserva de equipos (20–25 %), límites de ΔP, umbral de aviso Cv>40, límite de fracción de ápex y el rango de reserva calculado. Conclusión: las ecuaciones centrales están bien protegidas; **la capa de avisos/límites y reserva no está probada.** Faltan: valores intermedios de Tabla 1 contra fuente (solo 60 y 80 %), un caso de Cv alto con C1 conocido, un test del balance con ρl=1,025 contra valor independiente.

## 5. ARQUITECTURA_PROPUESTA.md
Realista y bien alineada con el selector de bombas (tkinter, estilo de funciones puras, JSON atómico, CI). Observaciones:
- **Crítico:** el solver de dos recirculaciones por punto fijo está bien planteado, pero el harnero es un bloque sin método verificado; sin él el 65 % del over (meta de Jorge) no se puede verificar. Debe nacer como módulo con datos de entrada (humedad del over y partición de agua/finos medidos), no como modelo supuesto.
- Biblioteca editable: correcto; añadir **versión de esquema y checksum**, y distinguir "dato de catálogo del fabricante" vs "calculado".
- tkinter vs PySide6: el repo de bombas usa tkinter (Alfred lo constató; el encargo decía PySide6). Pedir confirmación a Jorge, no asumir.
- Falta: manejo de **no convergencia** con criterios por corriente (sólidos y agua), y límite máximo de iteraciones (lo menciona; ok).

## 6. SOLICITUD_DATOS.md — faltantes que pediría un especialista
Cubre bien lo básico. Añadiría: (1) **temperatura del agua/pulpa** y viscosidad (base 20 °C); (2) **ρs por corriente/mineral** y variación; (3) **curva de bomba y NPSH, rpm, VDF** y pérdidas de línea; (4) **variación de caudal/%sólidos (picos, arranques)**; (5) estado de **desgaste** de ápex/vortex; (6) **fotos de la descarga del ápex** (cuerda vs paraguas); (7) % de arcillas/finos y ley de lodos (viscosidad); (8) objetivo de agua a recuperar; (9) disponibilidad de **datos del fabricante por modelo**: Q vs ΔP y tabla de ápex; (10) volumen de cajones y tiempos de retención. El criterio ">±10 %" de cierre de balance está marcado [S]: correcto.

## 7. Lista priorizada
**Críticos**
1. Una sola familia de fuentes sostiene C1 (Arterburn/SysCAD); ni Wills ni Mular-Jull se leyeron. Declararlo en la especificación (hoy dice "[V]" sin precisar que la fuente independiente falta).
2. El método Krebs fue calibrado para **molienda**; la especificación lo dice. Para **desaguado** (UF muy denso, corte fino) está fuera de lo ilustrado: no usar como resultado final sin calibrar.
3. El criterio de "cuerda" **sí existe cualitativamente en Arterburn** (descarga en cuerda sin núcleo hueco = ápex chico; cono ~20–30°; Weir/AusIMM dice 30–40°): Alfred escribió que no lo encontró [NV]. Incorporarlo como aviso cualitativo con fuente y notar la discrepancia de ángulo.
4. Capacidad por ciclón y ápex son gráficos del fabricante: el programa depende de datos de catálogo Krebs que hoy no tiene.
**Menores**
5. NPTEL da 2,86 (no 2,84): anotar.
6. Ecuación Plitt: UAF imprime una forma de caudal distinta (Q = 0,021·P^0,56·Dc^0,21·Di^0,53·h^0,16·(Du²+Do²)^…/exp(0,0031V)); con exponente 0,49 y las proporciones óptimas da ≈43 en unidades no confirmadas; la inversión de la ΔP de SysCAD da 23 L/s [P/NV]. Plitt (1976) dio dos ajustes independientes, no inversos exactos: aclarar unidades antes de usar. Por su parte, la ΔP de SysCAD en el ejemplo (51 cm, 40 L/s, geometría óptima) da ≈131 kPa contra 50 kPa de Arterburn: confirma que **no sirve como atajo** (Alfred lo trató bien).
7. Tests de avisos/reserva ausentes (ver §4). 8. `verificar_operacion` por defecto "primaria": puede dar falsos avisos en desaguado. 9. Test de selección tautológico.

## 8. Veredicto
**Se puede usar tal cual:** ecuaciones d50c base, C1, C2, C3, Tabla 1 (valores) y balance de ejemplo; estructura de módulo y de tests centrales; arquitectura general; solicitud de datos (con los añadidos).
**No usar aún / corregir:** (a) cualquier resultado de dimensionamiento de Jorge sin datos de catálogo del fabricante y sin calibración de desaguado; (b) el criterio de underflow 50–53 % vol del método (es de molienda); (c) la afirmación "no hay criterio de cuerda"; (d) el atajo Plitt/SysCAD para capacidad; (e) la capa de avisos hasta tener tests.
