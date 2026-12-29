# Supuestos imputados (registro único)
Todo valor que el usuario no ingresa se IMPUTA y queda en `res["registro"]` (clase `Registro`, `desaguado/supuestos.py`), se imprime en el informe
y activa el rótulo PRELIMINAR. Los valores por defecto están en `desaguado/circuito.py::DEFECTOS` y `calculo.py::OBJ_DEFECTO`; ninguno es dato de planta.

| Supuesto | Defecto | Efecto / comentario |
|---|---|---|
| `harnero.apertura_um` (d50 del harnero = abertura) | 500 µm | **DATO DE MAYOR SENSIBILIDAD**: carga circulante UF1 de 68–371 % entre 100 y 1000 µm en el caso demostrativo (tabla de sensibilidad del informe; un test comprueba que esta cifra coincide con la salida) |
| `harnero.alfa`, `e_fino`, `e_grueso` | 4; 0,05; 0,95 | convención única `e_i = e_fino + (e_grueso − e_fino)·y'(d/d50; α)` con curva de Lynch |
| `cw_over_pct` | 65 % | **ENTRADA**, no resultado; sensibilidad a 70 %. Agua infactible ⇒ error |
| `solidos_th`, `cw_alim_pct`, `rho_s`, `rho_l` | 35 t/h; 35 %; 2,7; 1,025 | demostración; ρl de agua de mar por confirmar |
| `granulometria` | Rosin-Rammler P80 = 150 µm, 13 clases | demostración |
| `bateriaN.rf`, `m`, `bypass` | 0,30; 2,0; = Rf | curvas de partición sin calibrar |
| `destino_uf1/2` | `harnero` | opción `cajon_alimentacion`: equivalente en masa; difiere en hidráulica (no calculada) |
| `objetivos.d50c1_um`, `d50c2_um` | 150; 60 µm | cortes de aplicación buscados por batería |
| Geometría interna para Nageswararao | proporciones de Dc | solo si no se entrega `nageswararao.geometrias` |
| `reserva`, `tolerancia`, `dP_rango` | 20 %; 15 %; 40–70 kPa | reserva 20–25 % (Arterburn, resumen web) |

Constantes de las ecuaciones con su estado de verificación: `docs/CONSTANTES.md`.

**Tolerancia de d50c:** defecto 0,15. El caso demostrativo usa 0,9 y ΔP 30–90 kPa solo para que cierre con ciclones ficticios; el informe imprime siempre la tolerancia y el rango de ΔP usados y marca si difieren del defecto.
**% sólidos de UF1/UF2:** resultan de Rf=0,3 y m=2 supuestos, no de la geometría del ápex.
