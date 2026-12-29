# Especificación del método Krebs de selección de hidrociclones (Fase 1)

Autor: Alfred · Fecha: 29-12-26 · Estado: borrador para revisión cruzada. **No contiene cálculos de la planta de Jorge.**

Etiquetas: **[V]** verificado contra fuente consultada (lectura vía WebFetch, que entrega un resumen del documento, no el PDF crudo: el acceso directo al PDF fue bloqueado por la red); **[P]** probable (una sola fuente secundaria); **[S]** suposición; **[NV]** no verificado.

## 1. Alcance y naturaleza del método
- Método de dimensionamiento tipo "d50c base × factores de corrección" asociado a Krebs Engineers (Tarr, 1965; Arterburn, 1976/1982; Mular y Jull, 1978). Fuente principal consultada: R. A. Arterburn, *The Sizing and Selection of Hydrocyclones* (texto en 911metallurgist.com, PDF `SIZING-AND-SELECTION-OF-HYDROCYCLONES.pdf`; cita Krebs Engineers 1976 y Mular y Jull 1978). La primera página consultada no muestra año ni nombre de la publicación. Referencia cruzada: documentación de SysCAD, página "Cyclone" (help.syscad.net/Cyclone), que reproduce las mismas ecuaciones y atribuye la fuente a Arterburn y a Tarr (Krebs, oct. 1965).
- **Público o propietario**: las ecuaciones d50c base y C1–C3 son públicas. Las lecturas de **capacidad por ciclón (Fig. 9) y diámetro de ápex (Fig. 10)** son gráficos; Krebs/FLSmidth entrega el dimensionamiento final con sus ingenieros (el folleto gMAX consultado dice que sus ingenieros "evalúan y entregan recomendaciones y estimaciones de desempeño", sin nombrar software ni dar capacidades). Por tanto el método es **parcialmente público**; el selector real de Krebs (software y datos de capacidad por modelo) es propietario [V para lo dicho en el folleto].
- No se pudo obtener el texto completo de Mular y Jull (1978; AIME, 28 pp., de pago en OneMine). No se usó su contenido.

## 2. Ecuaciones (Arterburn, numeración del documento)
Variables: Dc diámetro del ciclón (cm); d50c (µm); Cv % sólidos en volumen de la alimentación; ΔP caída de presión de alimentación (kPa); ρs, ρl densidad de sólido y líquido (t/m³; el texto usa GS y GL); Dc en cm.

| Eq. | Fórmula | Estado |
|---|---|---|
| 2 | d50c(aplicación) = d50c(base) · C1 · C2 · C3 | [V] |
| 3 | d50c(base) = 2,84 · Dc^0,66 (µm, Dc en cm). Ejemplo del texto: 25,4 cm → 24 µm | [V] (Arterburn y SysCAD coinciden) |
| 4 | C1 = ((53 − Cv)/53)^−1,43, Cv < 53 | [V] el texto de Arterburn está ilegible; la forma coincide con SysCAD y reproduce C1 = 4,09 del ejemplo (Cv = 33,2) |
| 5 | C2 = 3,27 · ΔP^−0,28 (ΔP en kPa) | [V] ambas fuentes; ejemplo C2 ≈ 1,1 a 50 kPa |
| 6 | C3 = (1,65/(ρs − ρl))^0,5 | [V] SysCAD; Arterburn lo imprime ilegible; reproduce C3 = 1 con SG 2,65 y 0,93 con SG 2,9. **Discrepancia**: una página (millops.community.uaf.edu) imprime exponente −0,5 y "ρm"; no reproduce el ejemplo, se descarta |
| 1 | Recuperación reducida al underflow en función de d/d50c (curva de partición) | [NV] fórmula ilegible en la fuente; **no implementada** |
| Tabla 1 | % pasante del rebose → multiplicador: 98,8→0,54; 95→0,73; 90→0,91; 80→1,25; 70→1,67; 60→2,08; 50→2,78. d50c = multiplicador × tamaño | [V] (transcrita por resumen); la **interpolación** entre filas (ln lineal) es [S] |

Condiciones base de las ecuaciones [V]: agua a 20 °C, sólidos SG 2,65, < 1 % sólidos en volumen, 69 kPa (10 psi).
**Caudal por ciclón (Fig. 9) y ápex (Fig. 10): sin ecuación en la fuente** [V]. Se deben leer del catálogo del fabricante; el módulo los exige como entrada.

## 3. Procedimiento (Arterburn)
1. d50c requerido = multiplicador (Tabla 1) × tamaño objetivo.
2. Balance del circuito para obtener caudal y Cv de alimentación y caudal de underflow (requiere supuesto de densidad del underflow).
3. d50c(base) = d50c requerido / (C1·C2·C3).
4. Dc de la Eq. 3 invertida; se redondea a diámetro comercial (el ejemplo lee 51 cm; la Eq. 3 da ≈ 49 cm).
5. N° de ciclones = caudal de alimentación / caudal por ciclón (gráfico a la ΔP elegida); reserva 20–25 % [V].
6. Ápex: caudal de underflow por ciclón → gráfico (Fig. 10).

## 4. Entradas y salidas
Entradas: tamaño objetivo y % pasante del rebose; t/h de sólidos y % sólidos de cada corriente; densidades de sólido y líquido; ΔP; diámetros disponibles; caudal por ciclón del fabricante.
Salidas: d50c requerido, C1, C2, C3, d50c base, Dc teórico y vecinos comerciales, n° de ciclones (operando y con reserva), caudal de underflow por ciclón, avisos de rango. **El método no da** curva de partición completa [NV], ni split de agua (se supone % sólidos del underflow), ni capacidad por ecuación.

## 5. Ejemplo resuelto publicado (usado en los tests)
Arterburn, molienda primaria: 250 t/h sólidos en rebose, 40 % sólidos peso, 60 % −74 µm, SG 2,9, carga circulante 225 %, underflow supuesto 75 % peso. El texto da: pulpa de alimentación 1374 t/h, 59,1 % peso, 33,2 % vol, SG 1,632, 234 L/s; d50c requerido 154 µm; C1 4,09, C2 1,1 (50 kPa), C3 0,93; d50c base 37 µm; ciclón de 51 cm (20 pulg); 40 L/s por ciclón → 6 operando; underflow 106 L/s → 18 L/s por ciclón; ápex 9,5 cm. Los tests reproducen el balance, Tabla 1, C1–C3, d50c base y n° de ciclones (12 pruebas pasan). Se verificó por balance propio que el texto es internamente consistente (106 + 128 = 234 L/s). Lo no reproducible por ecuación: 51 cm (gráfico), 40 L/s y 9,5 cm de ápex (gráficos).

## 6. Límites de operación citados [V, Arterburn]
Rango práctico de d50c 40–400 µm (remoto 5–1000 µm); ΔP recomendada 40–70 kPa; geometría estándar: área de entrada ≈ 0,05 Dc², vortex 0,35 Dc (ajustable 25–45 %), cilindro 1 Dc, cono 10–20°, ápex 10–35 % de Dc; Cv del underflow 50–53 % (molienda primaria) y 40–45 % (remolienda); velocidad en línea 200–300 cm/s (60–90 en manifold). Se omite el efecto del aumento de capacidad por sólidos (sobreestima levemente el n° de ciclones). La fuente recomienda consultar al proveedor y usar planta piloto si la pulpa es dudosa; la mayoría de la investigación es con alimentación involuta.
**Corregido en Fase 2 (Robin lo señaló y lo verifiqué en Arterburn):** SÍ existe un criterio CUALITATIVO de descarga: cono hueco de 20–30° es sano; ángulo alto = ápex demasiado grande; cuerda sin centro hueco = ápex demasiado chico (gruesos al overflow). No hay umbral numérico verificado de % sólidos ni relación vortex/ápex [NV]. Discrepancia: Weir/AusIMM (citado por Robin, no verificado por mí) da 30–40° (`ciclon_krebs.CONO_DESCARGA_DEG`).

## 7. Criterio de Jorge: relave ≥ 65 % sólidos en peso
- **Dato aclarado (29-12-26): se mide en el OVER del harnero desaguador (relave final).** El underflow de los ciclones solo alimenta el harnero.
- Consecuencia: el 65 % **no es** un límite del underflow del ciclón. El método Krebs no modela el harnero; el % sólidos del over depende del harnero (apertura, humedad del rechazo) y del balance del circuito. Aporte del ciclón: mientras más denso y grueso el underflow, más fácil alcanzar el 65 % en el over. **Verificación ≥ 65 % requiere un modelo/dato del harnero (pregunta abierta Q1).**
- Referencia: el límite de Arterburn de 50–53 % vol en el underflow equivale a ≈ 74–77 % en peso con SG 2,9 (calculado), pero es un criterio de molienda, no de desaguado [NV para esta aplicación].
- Capacidad de descarga del ápex: se verifica con Cv del underflow y el diámetro de ápex (10–35 % Dc); sin criterio de cuerda verificado (ver §6).

## 8. Supuestos y limitaciones
- [S] Interpolación de Tabla 1. [S] Uso de ρl = 1,025 (agua de mar) en C3; no verificado que el método esté calibrado para ello. Con agua de mar la viscosidad, no considerada en C1–C3, también cambia [NV].
- El método fue desarrollado para **clasificación en circuitos de molienda**; un circuito de **desaguado/deslame** (cortes finos, alta recirculación al harnero) está fuera del uso ilustrado: el rango de d50c y Cv puede quedar fuera de lo validado. **Hay que calibrar con muestreo de planta.**
- C1 diverge en Cv → 53 %; el código lo rechaza.
- Capacidad por ecuación de Plitt (ΔP = 1,88 Q^1,78 exp(0,0055 Cv)/(Dc^0,37 Di^0,94 h^0,28 (Du²+Do²)^0,87); Q L/min, dimensiones cm, ΔP kPa) **[P]: solo en SysCAD**, no verificada en Plitt (CIM Bulletin, dic. 1976; de pago). En el ejemplo da 23–32 L/s frente a 40 L/s del gráfico Krebs: **no sirve para dimensionar**; implementada solo como `caudal_plitt_referencial`. Una tesis (UCT) imprime una constante distinta (397 en vez de 50,5) en el d50c de Plitt: ruta de Robin/Bond, no resuelta aquí.
- Marcas: la única comparación posible es con datos de catálogo del fabricante (Krebs gMAX u otros), que no obtuve (el folleto gMAX consultado solo trae un ciclón de 250 mm sin tabla).


## 9. Correcciones de Fase 2 (29-12-26)
- **C1 se apoya en una sola familia de fuentes** (Arterburn/Tarr → SysCAD; studfile copia a Arterburn; Wills y Mular-Jull no se leyeron). Arterburn la describe como "medida relativa de la viscosidad de la pulpa"; no hay corrección publicada para agua de mar. Esto está en el docstring de `c1_concentracion`. NPTEL da 2,86 (no 2,84) en d50c base: diferencia inmaterial (0,7 %), anotada.
- `verificar_operacion` ahora tiene `modo`: **'desaguado' por defecto**. Los rangos de Cv del underflow de Arterburn (50–53 % primaria, 40–45 % remolienda) son de molienda y solo se aplican en esos modos. En desaguado solo hay notas cualitativas y un aviso informativo sobre ~50 % sólidos peso (nota UAF, contexto no especificado, [P]).
- Reserva de equipos: `reserva_equipos(n, fracción)` con redondeo hacia arriba (20–25 % de Arterburn), con tests.
- El método Krebs sigue siendo de **molienda**; el uso en desaguado está fuera de lo ilustrado: todo resultado exige calibración y confirmación del fabricante.
