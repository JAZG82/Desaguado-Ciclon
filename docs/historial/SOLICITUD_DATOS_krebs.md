# Solicitud de datos a Jorge (método Krebs) — 29-12-26

## A. Datos de diseño (mínimo para correr el método)
1. Tonelaje de sólidos y % sólidos (peso) de: alimentación al cajón, **over del harnero (relave, ≥ 65 % — confirmar valor de diseño y si es el mínimo)**, undersize del harnero, overflow de cada batería. Flujos de t/h con base horaria real (molino ~35 t/h: ¿es lo que llega al desaguado?).
2. Densidad del sólido (picnómetro) y del líquido (agua de mar, ¿1,025?, temperatura). Viscosidad si hay lamas/arcillas.
3. Granulometría por mallas (serie Tyler/ASTM, de 100 mesh hasta ≤ 400 mesh o láser) de: alimentación a batería 1, overflow 1, underflow 1, overflow 2, underflow 2, undersize del harnero y over del harnero.
4. **Objetivo del corte**: tamaño y % pasante deseado en el overflow de la batería 2 (el que "regresa a planta"). ¿Qué exige planta del overflow? (si es deslame/desagüe de espesamiento, ¿qué corte?).
5. Harnero desaguador: apertura, ancho, largo, capacidad y humedad típica del over. Sin esto no se puede traducir el 65 % del over a una exigencia del ciclón.
6. Presión de alimentación disponible o altura de bomba; límite de ΔP.
7. Geometría de los ciclones existentes (si los hay): diámetro, inlet, vortex, ápex, largo, cono, marca/modelo.
8. Marcas a comparar, en orden (Krebs primero) y si Jorge ya tiene cotizaciones o catálogos; **tablas de capacidad y corte por modelo del fabricante** (el método Krebs las necesita).
9. Preferencias de diseño: reserva (20–25 %), material de revestimiento, restricciones de espacio.

## B. Datos para calibrar (si los ciclones existen o hay piloto)
Por batería, con la planta estable: caudal volumétrico de alimentación (flujómetro), presión de entrada (manómetro), densidad de pulpa por Marcy (%/peso de sólidos), Cv; muestras de alimentación, overflow y underflow con granulometría; diámetro actual de ápex y vortex; caudal y densidad de underflow. Con ellos se calcula d50c real, partición y se ajusta un factor de calibración (el módulo admite `factor_geom`).

## C. Campaña de muestreo (si no existe)
- Duración: 1–2 turnos en operación estable, 4–6 incrementos por corriente por turno (cortes completos de la corriente, no puntuales), combinar cada corriente en una muestra por turno; duplicar un punto para estimar error.
- Puntos: alimentación, overflow y underflow de cada batería; undersize y over del harnero. Anotar hora, presión, caudal y densidad en cada corte.
- Balance de masas con ajuste de datos (cierre de sólidos y agua); descartar muestras con cierre > ±10 % [S, criterio a acordar].
- Pedir al laboratorio de PSD: % sólidos, SG y granulometría húmeda (tamizado 400 mesh) por corriente.
- Un factor de seguridad y un plan de contraste con el proveedor (prueba en banco o piloto del fabricante).

## D. Preguntas abiertas
Q1 ¿Cómo se calcula el % sólidos del over del harnero en el diseño (humedad del rechazo)? Q2 ¿Cuál es el corte deseado (d50c y % pasante) en cada batería? Q3 ¿Agua de mar a 1,025 en todo el circuito? Q4 ¿El 65 % es mínimo promedio o instantáneo? Q5 ¿Qué criterio de cuerda en ápex exige el fabricante?
