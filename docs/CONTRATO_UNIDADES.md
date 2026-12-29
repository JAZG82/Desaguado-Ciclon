# Contrato de unidades (único, del paquete `desaguado`)

## SI interno
| Magnitud | Unidad interna | Notas |
|---|---|---|
| Longitudes de equipo (Dc, apex, vortex) | m | las ecuaciones Krebs aún usan cm (ver «Estado») |
| Tamaños de partícula / aberturas de harnero | µm | única excepción |
| Presión | kPa | psi/bar solo en E/S |
| Caudal volumétrico | m³/s | L/s y m³/h solo en E/S y en el núcleo Krebs |
| Flujo másico | t/h | excepción del balance de planta |
| Fracciones (Cv, Cw, Rf, Rv, e, y) | 0–1 | los % solo en E/S |
| Densidades | t/m³ | |

## Estado por módulo (frontera)
| Módulo | Unidades que habla | Cómo cumple el contrato |
|---|---|---|
| `krebs`, `circuito`, `dimensionamiento` (Alfred) | cm, L/s, kPa, %, µm, t/h (legado: las ecuaciones de Arterburn están en cm/kPa/%) | la conversión al SI ocurre en la frontera (`contrato_unidades`); migrar el interior es trabajo pendiente |
| `externos/nageswararao` (Bond) | SI interno puro (m, kPa, m³/s, fracción, µm) | `entrada.py` de Bond es equivalente a `contrato_unidades` (test `test_contrato_de_bond_igual_al_de_alfred`); `comparacion.py` convierte cm→m, L/s→m³/s, %→fracción |
| `externos/lynchrao` (Robin) | tipos con unidad obligatoria (`Presion`, `Longitud`, `Caudal`, `Fraccion`); SI interno | `calculo.py` entrega `Fraccion(x, "pct")`; la biblioteca JSON v2 está en cm, kPa, L/s |
| Biblioteca JSON | `Dc_cm`, `dP_kPa`, `Q_Ls` | las cotizaciones aceptan `Dc_mm`, `dP_psi`, `Q_m3h` y se convierten con `contrato_unidades` |
| Entradas del usuario / informe | %, L/s, t/h, µm | capa de E/S |

## Reglas
1. Variables con sufijo de unidad si no son SI interno (`Dc_cm`, `Q_Ls`, `cw_pct`).
2. Ninguna conversión suelta (`/3.6`, `*100`): usar `contrato_unidades`.
3. Cada frontera tiene un test con un valor conocido (p. ej. 134,598 m³/h = 37,388 L/s).
4. Las constantes K de Nageswararao no son portables entre convenciones cm y m: cada K declara su unidad.
