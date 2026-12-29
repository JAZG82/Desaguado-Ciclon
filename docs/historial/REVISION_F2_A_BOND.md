# Revisión cruzada Fase 2 de Robin al trabajo de Bond (Nageswararao)
Fecha: 29-12-26 · Repo: /home/claude/ciclones-nageswararao (solo lectura; pruebas en copia /tmp/rb_nr; los 48 tests pasan). Etiquetas: [V] contrastado · [P] probable · [S] suposición · [NV] no verificado.
Límite: lo "contrastado" es contra la misma página secundaria (help.syscad.net/Cyclone, re-leída hoy). El paper original (Nageswararao, Wiseman & Napier-Munn 2004) no está leído por nadie.

## 1. Reproducción independiente (script propio con logaritmos/potencias, sin importar el módulo)
| Magnitud (geometría 25/5/7,5/3,75/40 cm, 10°; P=100 kPa, ρp=1,3, Cv=0,10, K=1) | Mío | Literal de Bond | |
|---|---|---|---|
| λ | 0,2331949282620191 | 0,2331949282620191 | ✔ |
| H = (P/ρg)/(Dc/100) | 31,36516898 | 31,36516898 | ✔ |
| d50c (Du −0,47) | 0,547531921764553 | 0,5475319217645533 | ✔ |
| Q (l/min) | 741,04449966 | 741,0444996655 | ✔ |
| Rf | 0,006845466341 | 0,006845466341 | ✔ |
| y′(x=2, α=2,5, β=0) | 0,92949053934 | 0,9294905393387949 | ✔ |
Puntos extra: P=50, Cv=0,2 → λ=0,4488, H=14,99, Q≈512,3; P=200, Cv=0,3 → λ=0,8913, Q≈966,8 (el módulo coincide). Direcciones físicas correctas: d50c baja con P, sube con Cv, Rf baja con P.
**Transcripción vs SysCAD (re-leída hoy):** capacidad, Rf, λ (ambas variantes) y d50c coinciden, salvo que Bond usa por defecto Du = −0,47 (El Pilón) y SysCAD dice −0,50 (declarado). Confirmo que SysCAD **no da ecuación de Rv** en la sección Nageswararao (la fórmula S/(S+1) es de Plitt), así que el Rv de Bond viene solo de El Pilón/Buzwagi: "débil" es correcto.
**Mutantes:** los 6 listados fueron **detectados por la suite real** (los apliqué al fuente y corrí pytest). Ojo: `test_mutantes_son_detectados` solo afirma que la salida del mutante difiere; la detección real la hacen los literales. De 14 mutantes extra que probé, **sobrevivieron**: `max(1, …)` en n° de ciclones (Q=0 da 1), umbral Rf>1, umbral Du≥Do, validación cv<1, y la acotación [0,1] de la curva (se acota dos veces).

## 2. Exponentes en conflicto: ¿advertencia visible y no silenciable por accidente?
- **Visible, pero débil.** Los conflictos viven solo en `ResultadoCiclon.advertencias` (lista de ~13 líneas); el único `warnings.warn` es el de K sin calibrar. Las funciones de bajo nivel (`d50c_um`, `caudal_lmin`, `recuperacion_agua`) **no advierten nada**.
- **`warnings` silenciable** con `simplefilter("ignore")` (el campo `advertencias` persiste).
- **El registro no mira el valor real:** con `d_Du=5,0` (absurdo) el mensaje sigue diciendo "conflicto: El Pilón −0,47 / SysCAD −0,50"; no detecta que el usuario cambió el exponente ni que está fuera de las alternativas conocidas. `PRESET_SYSCAD/PRESET_ELPILON` son solo valores; no hay bandera «preset activo».
- **No hay una bandera booleana** `exponentes_en_conflicto`/`apto_para_diseño` que el resto del programa pueda exigir; todo depende de leer texto.

## 3. `Constantes` y `valido_absoluto`: ¿número «absoluto» engañoso?
**Sí.** `valido_absoluto = k.calibrada`, y `calibrada` es un booleano que **el usuario declara**. Pruebas:
| Entrada | Resultado |
|---|---|
| K=1 con `calibrada=True` | d50c 0,537 µm, `valido_absoluto=True` sin aviso de K |
| K_D0 = NaN, calibrada=True | d50c = NaN, `valido_absoluto=True` |
| K=1e9 | d50c 5,4e8 µm, Q 7,7e11 l/min, `True` |
| K_W0=1000 | Rf limitado a 1,0; `valido_absoluto=True` (solo un texto en advertencias) |
| Dc=250 (mm en vez de cm) | acepta; Q 61 459 l/min, `True` |
| Du > Dc; Do > Dc | acepta; Rf=1,0 / sin error |
| θ=0,0001° o 500° | acepta |
| Cv=0,9999 | acepta; d50c 4,9e8 |
| geometría NaN | falla con mensaje confuso («Rf debe estar en [0,1]») |
| P<0, P=0, P=inf | error, pero P=0 da `ZeroDivisionError` crudo |
| P=1e9 kPa | acepta |
| `tamanos_um=[]` | acepta, curva vacía |
Peor caso real: `balance_ciclon` con K=1 (placeholder) entrega **97,8 % sólidos en peso en el UF y 0 t/h al OF** (d50c = 0,5 µm) solo con un `UserWarning`. Un resultado así, copiado a una hoja, parece creíble.
**Recomendaciones:** (a) `calibrada` no debe ser booleano libre: exigir un objeto de calibración (fecha, planta, n.º de ensayos, error) o al menos validar K finitas y > 0 y rangos físicos (θ 5–40°, Du<Do<Dc, Di<Dc, cm vs mm por plausibilidad como en `unidades.py`); (b) `valido_absoluto` debe ser False si algún exponente está en conflicto o difiere de un preset documentado; (c) el balance debe rechazar/marcar UF > 80 % sólidos o OF=0 como no físico.

## 4. Compatibilidad con mi curva de Lynch, `balance.py` y `unidades.py`
- **Curva:** con β=0 la curva de Bond es **idéntica** a mi `particion_real` de Lynch (comprobado en rejilla α∈{2; 3,9; 12}, x∈{0,1…5}, Rf∈{0; 0,2} a 1e-12). Ambas usan y = Rf + (1−Rf)·y′.
- **Definición de Rf:** Bond y SysCAD: fracción del **líquido** de alimentación que va al UF, usada además como bypass de finos. Mi Lynch usa lo mismo, pero en Smith 2000 el Rf de Lynch-Rao se describe como *bypass* y está sin confirmar si es de líquido o de sólidos [NV]. **Es una definición única en el código, pero no verificada**; no mezclar con Plitt (donde Rf se calcula de S).
- **Doble conteo posible (CRÍTICO a resolver con el paper):** SysCAD dice que la curva Whiten-Fishhook (ec. 18) **ya entrega la recuperación real**, y que solo Lynch y Rosin-Rammler pasan por y = y′ + Rf(1−y′). Bond aplica Rf **sobre** la Whiten-Beta (lo declara [Suposición]). Podría contar el bypass dos veces.
- **El β>0 no produce «fish-hook»:** calculé y′ para α=2,5: β=0 → y′(0,05)=0,0118; β=0,1 → 0,0074; β=0,3 → −0,0035; β=0,5 → −0,0167. Es decir, β>0 **reduce** la recuperación de finos al UF (y la hace negativa, luego acotada a 0), lo contrario a un anzuelo (que la aumenta). Convención de signo o definición de β* por confirmar; mientras tanto β=0 es lo único consistente.
- **Interfaces incompatibles para integrar:** Bond usa Cv como **fracción 0–1**, Krebs (Alfred) Cv en **%**, yo Cw en **% peso**; longitudes en cm (Bond/Alfred) y pulgadas (Lynch no verificado); presión kPa vs psi; caudal l/min vs m³/h vs L/s. Mi `balance.agua()` reproduce exactamente el agua del balance de Bond (171,30 t/h en el caso de prueba), así que la conversión es posible, pero hace falta **un contrato único de unidades** (propongo SI: m³/h, kPa, mm, fracción másica 0–1 internamente, % solo en la interfaz).

## 5. `dimensionar_n_ciclones`
Funciona para el caso normal y está probada (n=ceil(Q/q), instalado=n+reserva). Problemas:
- `reserva` es un **número entero fijo** (default 1): con 3 operando = 33 %, con 20 operando = 5 %; Arterburn recomienda 20–25 % (porcentaje). No valida entero ≥ 0: acepta −3 (→ (3, 0)) y 0,2 (→ 3,2).
- Q_total ≤ 0 devuelve (1, 2) sin error; NaN lanza error críptico; P=0 o K_Q0=0 → `ZeroDivisionError` sin traducir.
- No comprueba que Q por ciclón sea razonable ni que la presión caiga en el rango del modelo; usa el ρp recibido sin validarlo contra Cv/ρs (en `evaluar_ciclon` sí lo hace).
- No retorna advertencias (heredaría las de `evaluar_ciclon` si se llamara a través de él).

## 6. Lista priorizada
**Críticos**
1. `valido_absoluto` depende de un booleano autodeclarado; K=1/NaN/1e9 y geometrías absurdas dan `True` (§3).
2. Posible doble conteo de Rf con Whiten-Beta y β>0 no produce fish-hook (§4). Dejar β=0 como único modo permitido hasta ver el paper.
3. Todos los exponentes son [P] de una página secundaria (SysCAD); el paper de 2004 no fue leído. Ningún resultado absoluto debe presentarse como diseño.
4. Placeholders K=1 dan resultados físicamente imposibles con solo un `UserWarning` (UF 97,8 % sólidos).
5. Falta bandera booleana de «conflicto de exponentes» y las funciones de bajo nivel no advierten (§2).
**Menores**
6. Validaciones geométricas (Du<Do<Dc, θ, mm vs cm), NaN/inf y `ZeroDivisionError` crudos.
7. `reserva` entero fijo; añadir reserva porcentual y validación; Q≤0.
8. `test_mutantes_son_detectados` es parcialmente tautológico; añadir mutantes de reserva, umbrales y clamp.
9. Unificar Cv (fracción vs %) y unidades con el resto de módulos.
10. Plitt en la especificación (50,5·Dc^0,46…) difiere de otra forma impresa en notas UAF (14,8·Dc^0,6…); constantes de Plitt sin verificar (tema ya abierto con Alfred).

## 7. Veredicto
**Se puede usar tal cual:** ecuaciones de λ, d50c, Q, Rf **como implementación fiel de la transcripción de SysCAD** (reproducida independientemente), la curva con β=0 (idéntica a Lynch/Whiten), el balance de masa/agua del ciclón (cierra y coincide con `balance.py`), la separación «una sola vía de reparto» y el registro de exponentes como documentación.
**No usar todavía:** cualquier número absoluto de d50c, Q o Rf (K sin calibrar y exponentes sin verificar); `valido_absoluto=True` con K declaradas a mano; β>0; Rf aplicado sobre Whiten-Beta; `dimensionar_n_ciclones` sin validación de entradas; el método como criterio de decisión de marca/diámetro. Uso válido hoy: **comparación relativa** y análisis de sensibilidad, con las advertencias visibles.
