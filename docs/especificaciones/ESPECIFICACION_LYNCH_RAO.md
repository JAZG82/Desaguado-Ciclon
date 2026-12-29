# Especificación — Método Lynch-Rao para hidrociclones (Robin, ruta 3)
Fecha: 29-12-26 · Estado: FASE 1 (sin cálculos de planta) · Idioma: español

Etiquetas: **[V]** verificado en fuente consultada (se indica cuál y si es primaria o secundaria) · **[P]** probable (una sola fuente secundaria o ilegible) · **[S]** suposición · **[NV]** no verificado/no disponible.

## 0. Resumen honesto
- **No pude acceder al texto primario** (Lynch & Rao, 1975, 11th IMPC, Cagliari). Solo leí fuentes secundarias vía WebFetch (el entorno bloquea descargas directas; varias páginas muestran las ecuaciones como imágenes o texto corrupto).
- Las fuentes secundarias **no coinciden entre sí** en capacidad, split de agua y d50c: hay al menos **tres formulaciones** (§2). Por eso **no puedo declarar verificada ninguna constante de esas tres ecuaciones**; solo la curva de partición (§2.4) y el linaje del modelo.
- **No encontré ejemplo resuelto publicado y verificable.** Los tests verifican propiedades matemáticas, NO reproducen un ejemplo publicado.
- Es un modelo **empírico, calibrado planta por planta**. Sin granulometrías de la planta no predice.

## 1. Fuente y versiones
| Ref. | Dato | Estado |
|---|---|---|
| Lynch, A.J. & Rao, T.C. (1975), "Modelling and scale-up of hydrocyclone classifiers", Proc. XI IMPC, Cagliari | Fuente principal. **Páginas discrepan:** pp. 9-25 (core.ac.uk/43353089) vs pp. 245-270 (core.ac.uk/129782377, con título "Modeling and scaling up…") | [V] existencia; [NV] páginas |
| Lynch & Rao (1968), "Studies on the operating characteristics of hydrocyclone classifiers", Indian J. Technol. 6, 106-114 | Antecedente | [V] como cita (core.ac.uk/43353089) |
| Lynch, Rao & Bailey (1975), "The influence of design and operating variables on the capacities of hydrocyclone classifiers", Int. J. Miner. Process. 2, 29-37 | Capacidad | [V] como cita; texto no leído |
| Nageswararao (1978, JKMRC) "se basó en el trabajo previo de Lynch y Rao (1975a)" | Linaje Lynch-Rao → Nageswararao (JKSimMet) | [V] Waters 2012, tesis UCT, sec. 1.3 |
| Napier-Munn et al. (1996) *Mineral Comminution Circuits*; Gupta & Yan (2006) | Libros que reproducen el modelo (citados por un artículo de Tanzania, Tanz. J. Sci.) | [P], no abiertos |
| Springer, "An Evaluation of the Plitt and Lynch & Rao Models for the Hydrocyclones" (10.1007/978-94-015-7981-0_5) | Existe en buscador; página no accesible | [NV] contenido |

## 2. Estructura (4 componentes)
> **RECLASIFICACIÓN 29-12-26 (observación de Bond): las tres formulaciones de capacidad, split de agua y d50c de §2.1–2.3 son «NO VERIFICADAS, NO USAR».** Las fuentes secundarias discrepan y la primaria no se leyó. El código las bloquea por defecto (`permitir_no_verificado=True` solo para pruebas) y valida unidades (psi, pulgadas). Solo la curva de partición §2.4 se considera utilizable.

Resúmenes secundarios (Scribd 396923610, Prezi): cuatro ecuaciones empíricas para ciclones industriales — **capacidad volumétrica, distribución de agua, d50 corregido, eficiencia corregida** — para **pulpas 0-70 % sólidos peso y presión > 4 psi** [P]; Prezi añade **ciclones de 15-26 pulg** [P, fuente única].

### 2.1 Capacidad [P, formas en conflicto]
- Prezi: Q = A0·P^A1·VF^A2·(100−PSF)^A3; A1=0,5; A2=1,0; A3=0,125; A0 se calibra. (Q m³/h, P psi, VF pulg, PSF % sólidos peso).
- Waters 2012 (UCT, Eq. 13.2, legible en parte): Q = K·P^0,42·Do^0,73·Di^0,86, "K = 6 para caliza"; asignación de exponentes inferida por orden. Smith 2000 (UCT): forma similar descrita como relación general sin constantes ajustadas, solo diseño aproximado.
- **Las dos no son equivalentes.** No sé cuál es la de 1975.

### 2.2 Split de agua [P, formas en conflicto]
- Prezi: WOF = B0 + B1·WF + B2·SPIG; B1=1,1; B2=−10,0 (WOF agua en rebose t/h, WF agua alimentación t/h, SPIG ápex pulg).
- Smith 2000 / Waters 2012: Rf (bypass de agua al underflow) como función de la fracción volumétrica de sólidos de alimentación con K1..K3 (supone Kelsall). Waters: K1=193, K2=271,6, K3=1,61 **para caliza**; ecuación ilegible → [NV].
- Coinciden en que el split se **ajusta a datos**, no se deriva.

### 2.3 d50 corregido [P/NV]
- Prezi: ln d50c = C0 + C1·VF + C2·SPIG + C3·P + C4·WOF; C1=0,3846; C2=−0,2857; C3=0,0935; C4=−0,0192 (µm). Los C0 y A0, B0 no se publican (se calibran).
- Smith 2000: log d50c, función logarítmica del % sólidos másico, K4..K8. Waters: log d50c = K1+… con Dc/Do/Du/Di, Q, % sólidos (ilegible). Artículo Tanzania Eq. 7: coeficientes −4,18; 5,43; 3,04; 0,0319; 3,6; 4,2e-3; 4e-4 con Z1 (+420 µm) y Z2 (−53 µm) — extracción corrupta [NV].

### 2.4 Curva de partición reducida [V, secundaria]
Fuente: help.syscad.net/Cyclone ("Lynch efficiency curve"); core.ac.uk/43353089 indica que la ecuación de Whiten (Lynch y Rao, 1975) se usó para nitidez.

y′(d) = (exp(α·d/d50c) − 1)/(exp(α·d/d50c) + exp(α) − 2) ; y(d) = y′ + Rf·(1 − y′)

d = media geométrica del intervalo; α = nitidez, **sin ecuación predictiva** en el modelo: se determina por ensayo (Smith 2000). Propiedad: y′(d50c)=0,5. α de referencia (911metallurgist, un ensayo de laboratorio): 3,9 (I=0,27), 2,0 y 12,0 como límites del 90 % [P]; **no son constantes del método**.
Confirmar con primaria que Rf = fracción del **agua** de alimentación que va al underflow.

## 3. Variables y unidades (a confirmar)
Dc, Di, Do(VF), Du(SPIG) en **cm** (Waters/Tanzania) o **pulg** (Prezi); P en psi (Prezi) o kPa (Smith); Q m³/h; PSF %; WF/WOF t/h; d50c µm; α adim.; Rf fracción. Unidades mezcladas entre fuentes: riesgo de error.

## 4. Validez y limitaciones
- 0-70 % sólidos, P>4 psi; 15-26" [P]. Smith 2000: válido para **distribución de alimentación estrecha** [V-sec.].
- Constantes dependen del mineral y la planta. No tiene ecuación de nitidez ni de presión geométrica general.
- Ciclones de desaguado podrían quedar **fuera de 15-26"** [S].
- **Régimen de underflow muy denso (relevante a la meta de Jorge): no hay evidencia de validez**; el modelo no predice roping ni % sólidos de underflow de forma verificada.
- Agua de mar (ρ≈1,025): sin tratamiento en las fuentes [S].

## 5. Entradas / salidas
Entradas: sólidos t/h, % sólidos peso, ρs, ρl, geometría, presión, granulometría de alimentación, constantes calibradas (obligatorias, sin defaults).
Salidas: Q, d50c, Rf, partición, balance O/U (sólidos y agua), granulometría de O/U, % sólidos de underflow.

## 6. Comparación breve (solo lo verificado)
| | Lynch-Rao | Plitt (1976) | Nageswararao | Krebs |
|---|---|---|---|---|
| Tipo | empírico, 4 ecuaciones calibrables | empírico, geometría completa | empírico, escalas geométricas + constantes de material KQ, Kd, Kw | d50 desde Dc con factores de corrección (Tarr, Plitt) |
| Nitidez | α por ensayo | ecuación para m (Du/Do, retención) | incluida (Whiten) | — |
| Presión | ecuación de capacidad | sí (Blasius) | sí | — |
| Split | ajustado | S y Rf, iterativo | ecuaciones agua/vol. | — |
Fuentes: Smith 2000, Waters 2012 (UCT), help.syscad.net/Cyclone. Krebs y Nageswararao los verifican los otros agentes; aquí solo lo leído.

## 7. Ejemplo resuelto publicado
**No hay uno verificable.** Waters 2012 / artículo Tanzania listan d50c ajustados (280, 280, 320 µm) pero sin datos de entrada reproducibles y con una tabla sospechosa.

## 8. Para cerrar la verificación
Necesito el texto primario: Proc. XI IMPC 1975, Lynch (1977) *Mineral Crushing and Grinding Circuits*, Napier-Munn et al. (1996) o Gupta & Yan (2006). Una foto de las páginas de ecuaciones basta.
