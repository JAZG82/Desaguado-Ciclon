"""Dimensionamiento Krebs de una batería y diseño iterativo de las dos baterías del circuito de desaguado (núcleo sin GUI).

BIBLIOTECA (entrada; viene de Robin vía adaptador_biblioteca.py): lista de dicts
  {"marca": str, "modelo": str, "Dc_cm": float (2,5-150),
   "capacidad": [{"dP_kPa": x, "Q_Ls": y}, ...]        # por CICLÓN, >= 2 puntos, catálogo del fabricante
   o "capacidad_puntual": {"dP_kPa": x, "Q_Ls": y}      # UN punto (p. ej. cotización); sin curva solo se evalúa a esa presión
   "factor_geom": 1.0 (0,5-2; opcional), "fuente": str (obligatoria si estado V o P),
   "estado": "V"|"P"|"S" (conjunto cerrado), "fixture": bool (opcional; datos de prueba)}
Regla de escalado Q ∝ sqrt(dP) a partir de un punto: DESACTIVADA por defecto (escalado_sqrt=False); si se activa es [Suposición].
"""
import math

from . import krebs as k
from . import circuito as circ
from .circuito import ErrorDeDiseno

DP_MIN, DP_MAX = k.LIM["dP_kPa"]
ESTADOS = ("V", "P", "S")
DC_RANGO_CM = (2.5, 150.0)          # [S] rango físico de ciclones comerciales (1 pulg a ~60 pulg)
FACTOR_GEOM_RANGO = (0.5, 2.0)      # [S]
# Capacidad específica normalizada a 50 kPa con Q ∝ sqrt(dP): L/s por cm² de Dc². Referencias: Arterburn 40 L/s a 50 kPa con 51 cm = 0,0154;
# Metso MHC (handbook) 0,033-0,042. Cota amplia [S] solo para detectar tablas incoherentes con el diámetro (error de unidades/diámetro).
CAP_ESPECIFICA_RANGO = (0.005, 0.10)
N_ANOMALO = 20                      # [S] n° de ciclones por batería sobre el cual se avisa
TOL_UN_PUNTO = 0.05                 # con un solo punto: el caudal por ciclón debe estar a ±5 % del nominal


def dP_para_caudal(capacidad, q_Ls):
    """Presión (kPa) a la que un ciclón pasa q_Ls, por interpolación log-log de la tabla del fabricante. None si q fuera de la tabla."""
    pts = sorted((float(p["dP_kPa"]), float(p["Q_Ls"])) for p in capacidad)
    if len(pts) < 2:
        raise ErrorDeDiseno("la tabla de capacidad necesita >= 2 puntos")
    if any(p[0] <= 0 or p[1] <= 0 for p in pts) or any(b[0] <= a[0] or b[1] <= a[1] for a, b in zip(pts, pts[1:], strict=False)):
        raise ErrorDeDiseno("tabla de capacidad: dP y Q deben ser positivos y estrictamente crecientes")
    if not pts[0][1] <= q_Ls <= pts[-1][1]:
        return None
    for (p0, q0), (p1, q1) in zip(pts, pts[1:], strict=False):
        if q0 <= q_Ls <= q1:
            t = (math.log(q_Ls) - math.log(q0)) / (math.log(q1) - math.log(q0))
            return math.exp(math.log(p0) + t * (math.log(p1) - math.log(p0)))
    raise AssertionError("inalcanzable")  # pragma: no cover


def _num(x, lo=None, hi=None):
    return (isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
            and (lo is None or x >= lo) and (hi is None or x <= hi))


def validar_entrada_biblioteca(b):
    """Devuelve lista de motivos de rechazo (vacía = aceptable). No lanza excepciones."""
    m = []
    if not isinstance(b, dict):
        return ["entrada no es un diccionario"]
    if not _num(b.get("Dc_cm"), *DC_RANGO_CM):
        m.append(f"Dc_cm fuera del rango físico {DC_RANGO_CM[0]}-{DC_RANGO_CM[1]} cm o no numérico")
    fg = b.get("factor_geom", 1.0)
    if not _num(fg, *FACTOR_GEOM_RANGO):
        m.append(f"factor_geom fuera de {FACTOR_GEOM_RANGO[0]}-{FACTOR_GEOM_RANGO[1]}")
    if b.get("estado") not in ESTADOS:
        m.append(f"estado {b.get('estado')!r} no está en {ESTADOS}")
    elif b["estado"] in ("V", "P") and not (isinstance(b.get("fuente"), str) and b["fuente"].strip()):
        m.append(f"estado {b['estado']} exige 'fuente' no vacía")
    if callable(b.get("calc_fn")):      # método alternativo (p. ej. Nageswararao): sin tabla de capacidad
        return m
    pts = []
    cap, pu = b.get("capacidad"), b.get("capacidad_puntual")
    if cap is not None:
        try:
            pts = [(float(p["dP_kPa"]), float(p["Q_Ls"])) for p in cap]
        except (TypeError, KeyError, ValueError):
            m.append("capacidad: puntos mal formados")
            pts = []
        else:
            if len(pts) < 2:
                m.append("capacidad: se necesitan >= 2 puntos (use capacidad_puntual para uno)")
            elif (any(not (_num(p[0], 0) and _num(p[1], 0)) or p[0] <= 0 or p[1] <= 0 for p in pts)
                  or any(y[0] <= x[0] or y[1] <= x[1] for x, y in zip(sorted(pts), sorted(pts)[1:], strict=False))):
                m.append("capacidad: dP y Q deben ser positivos y estrictamente crecientes")
                pts = []
    if pu is not None:
        try:
            pts = pts + [(float(pu["dP_kPa"]), float(pu["Q_Ls"]))]
        except (TypeError, KeyError, ValueError):
            m.append("capacidad_puntual mal formada")
        else:
            if not (_num(pu["dP_kPa"]) and _num(pu["Q_Ls"]) and pu["dP_kPa"] > 0 and pu["Q_Ls"] > 0):
                m.append("capacidad_puntual: dP y Q deben ser positivos")
                pts = []
    if not pts and not m:
        m.append("sin datos de capacidad")
    if pts and _num(b.get("Dc_cm"), *DC_RANGO_CM):
        for dp, q in pts:
            if dp > 0 and q > 0:
                esp = q * math.sqrt(50.0 / dp) / b["Dc_cm"] ** 2
                if not CAP_ESPECIFICA_RANGO[0] <= esp <= CAP_ESPECIFICA_RANGO[1]:
                    m.append(f"capacidad incoherente con el diámetro: {esp:.4f} L/s/cm² a 50 kPa fuera de {CAP_ESPECIFICA_RANGO} [S]; ¿unidades o diámetro?")
                    break
    return m


def _dP_n(entrada, q_por_ciclon, escalado_sqrt):
    """(dP, estado_forzado|None, nota|None) o None si no se puede evaluar a ese caudal."""
    cap, pu = entrada.get("capacidad"), entrada.get("capacidad_puntual")
    if cap and len(cap) >= 2:
        dP = dP_para_caudal(cap, q_por_ciclon)
        return None if dP is None else (dP, None, None)
    if pu:
        dP0, Q0 = float(pu["dP_kPa"]), float(pu["Q_Ls"])
        if escalado_sqrt:
            return dP0 * (q_por_ciclon / Q0) ** 2, "S", "Presión por escalado Q∝√ΔP desde UN punto [Suposición]"
        if abs(q_por_ciclon / Q0 - 1.0) <= TOL_UN_PUNTO:
            return dP0, None, "Solo evaluado a la presión de cotización (un punto, sin curva)"
    return None


def proponer_bateria(d50c_app_um, q_alim_Ls, cv_f_pct, rho_s, rho_l, biblioteca, reserva=0.20, tolerancia=0.15,
                     n_max=60, q_uf_Ls=None, dP_teoricos=(40.0, 50.0, 60.0, 70.0), dP_rango=(DP_MIN, DP_MAX), escalado_sqrt=False):
    """Dado el corte de aplicación y el caudal, propone diámetro(s) y n° de ciclones y dice qué falta.
    Devuelve {'teorico', 'candidatos', 'faltan', 'avisos', 'rechazadas'}. Las entradas inválidas de la biblioteca se RECHAZAN con motivo (no se usan).
    Errores de entrada (valores absurdos, Cv >= 53 %) -> ErrorDeDiseno."""
    for x, nom in ((d50c_app_um, "d50c"), (q_alim_Ls, "caudal")):
        if not _num(x) or x <= 0:
            raise ErrorDeDiseno(nom + " debe ser un número > 0")
    if not _num(reserva, 0, 1):
        raise ErrorDeDiseno("reserva debe estar entre 0 y 1")
    if not _num(tolerancia) or not 0 < tolerancia <= 1:
        raise ErrorDeDiseno("tolerancia debe estar en (0, 1]")
    if not (isinstance(n_max, int) and 1 <= n_max <= 500):
        raise ErrorDeDiseno("n_max debe ser un entero entre 1 y 500")
    if not (_num(dP_rango[0], 0) and _num(dP_rango[1], 0) and dP_rango[0] < dP_rango[1]):
        raise ErrorDeDiseno("dP_rango inválido")
    if not _num(cv_f_pct, 0) or cv_f_pct >= 53.0:
        raise ErrorDeDiseno(f"Cv de alimentación {cv_f_pct} % fuera del método Krebs (C1 diverge en 53 %): la batería recibe una pulpa demasiado densa")
    if not (_num(rho_s) and _num(rho_l) and rho_s > rho_l > 0):
        raise ErrorDeDiseno("densidades inválidas (ρs > ρl > 0)")
    avisos, faltan, rechazadas = [], [], []
    c1, c3 = k.c1_concentracion(cv_f_pct), k.c3_gravedad(rho_s, rho_l)
    lo, hi = k.LIM["d50c_um"]
    if not lo <= d50c_app_um <= hi:
        avisos.append(f"d50c pedido {d50c_app_um:.0f} µm fuera del rango práctico {lo:g}-{hi:g} µm de Arterburn (hasta 5-1000 µm 'remoto')")
    if cv_f_pct > 40:
        avisos.append(f"Cv de alimentación {cv_f_pct:.1f} %: C1 crece muy rápido; confirmar con el fabricante")
    teorico = []
    for dp in dP_teoricos:
        base = d50c_app_um / (c1 * k.c2_presion(dp) * c3)
        teorico.append({"dP_kPa": dp, "d50c_base_um": base, "Dc_teorico_cm": k.diametro_desde_d50c_base(base)})
    cand = []
    validas = []
    for b in biblioteca or []:
        motivos = validar_entrada_biblioteca(b)
        nombre = f"{b.get('marca', '?')} {b.get('modelo', '?')}" if isinstance(b, dict) else "?"
        if motivos:
            rechazadas.append((nombre, "; ".join(motivos)))
        else:
            validas.append(b)
    if not validas:
        faltan.append("Sin ciclones válidos en la biblioteca: faltan, por marca/modelo, diámetro y TABLA de caudal por ciclón vs presión (catálogo) o un punto de cotización.")
    for b in validas:
        for n in range(1, n_max + 1):
            calc_fn = b.get("calc_fn")
            if callable(calc_fn):
                r_ = calc_fn(q_alim_Ls / n, cv_f_pct, rho_s, rho_l)     # (dP_kPa, d50c_um, rf) | None
                if r_ is None:
                    continue
                try:
                    dP, d50, _rf = r_
                    ok_ = all(isinstance(v, (int, float)) and math.isfinite(v) for v in (dP, d50, _rf)) and dP > 0 and d50 > 0 and 0.0 <= _rf <= 1.0
                except (TypeError, ValueError):
                    ok_ = False
                if not ok_:
                    raise ErrorDeDiseno(f"calc_fn de {b.get('modelo')} devolvió un resultado inválido {r_!r}; se espera (dP_kPa>0, d50c_um>0, 0<=Rf<=1)")
                est_forz, nota = None, "método alternativo: " + str(b.get("fuente", "?"))
            else:
                ev = _dP_n(b, q_alim_Ls / n, escalado_sqrt)
                if ev is None:
                    continue
                dP, est_forz, nota = ev
            if not dP_rango[0] <= dP <= dP_rango[1]:
                continue
            if not callable(calc_fn):
                d50 = k.d50c_aplicacion(b["Dc_cm"], cv_f_pct, dP, rho_s, rho_l, b.get("factor_geom", 1.0))
            desv = (d50 - d50c_app_um) / d50c_app_um
            if abs(desv) <= tolerancia:
                c = {"marca": b.get("marca"), "modelo": b.get("modelo"), "Dc_cm": b["Dc_cm"], "n_operando": n,
                     "n_total_reserva": k.reserva_equipos(n, reserva), "dP_kPa": dP, "d50c_real_um": d50, "desviacion": desv,
                     "q_por_ciclon_Ls": q_alim_Ls / n, "estado_datos": est_forz or b.get("estado", "?"), "fixture": bool(b.get("fixture")),
                     "fuente": b.get("fuente", "?"), "nota": nota,
                     "apex_rango_cm": (k.LIM["apex_frac_D"][0] * b["Dc_cm"], k.LIM["apex_frac_D"][1] * b["Dc_cm"]),
                     "vortex_rango_cm": (k.LIM["vortex_frac_D"][0] * b["Dc_cm"], k.LIM["vortex_frac_D"][1] * b["Dc_cm"])}
                if callable(b.get("validez_fn")):
                    c["validez_modelo"] = b["validez_fn"](q_alim_Ls / n, cv_f_pct, rho_s, rho_l)   # banderas del modelo alternativo
                    c["rf_modelo"] = _rf if callable(calc_fn) else None
                if q_uf_Ls is not None:
                    c["q_uf_por_ciclon_Ls"] = q_uf_Ls / n
                if n > N_ANOMALO:
                    c["aviso"] = f"{n} ciclones operando (> {N_ANOMALO}, umbral [S]): configuración anómala"
                cand.append(c)
    cand.sort(key=lambda c: (abs(c["desviacion"]), c["n_operando"]))
    for b in validas:
        if not b.get("capacidad") and b.get("capacidad_puntual") and not escalado_sqrt and not any(c["modelo"] == b.get("modelo") for c in cand):
            avisos.append(f"{b.get('marca')} {b.get('modelo')}: un solo punto de capacidad y ningún n da el caudal nominal ±{TOL_UN_PUNTO:.0%}; "
                          "ingrese más puntos o active escalado_sqrt [Suposición]")
    if validas and not cand:
        avisos.append("Ningún ciclón de la biblioteca cumple presión y corte dentro de la tolerancia: ampliar la biblioteca, el rango de presión o la tolerancia")
    faltan.append("Tabla de ápex del fabricante (caudal de underflow por ciclón vs diámetro de ápex): el método Krebs la da solo en gráfico; "
                  "aquí solo se informa el rango 10-35 % de Dc.")
    return {"teorico": teorico, "candidatos": cand[:10], "faltan": faltan, "avisos": avisos, "rechazadas": rechazadas}


APERTURAS_SENS = (100.0, 150.0, 212.0, 300.0, 500.0, 750.0, 1000.0)


def _wegstein(x, gx, previo):
    """Siguiente punto del lazo x -> g(x) por Wegstein por componente (acelera/estabiliza la sustitución directa, que aquí oscila)."""
    if previo is None:
        return tuple(gx)
    xp, gp = previo
    out = []
    for i in range(len(x)):
        dx = x[i] - xp[i]
        if abs(dx) < 1e-15:
            out.append(gx[i])
            continue
        sl = (gx[i] - gp[i]) / dx
        q = sl / (sl - 1.0) if sl != 1.0 else 0.0
        q = max(-5.0, min(0.9, q))
        out.append(q * x[i] + (1.0 - q) * gx[i])
    return tuple(out)


def _candidato_fijo(biblioteca, firma, d50c, feed, uf, rs, rl, reserva, dP_rango, escalado_sqrt):
    """Evalúa el diseño FIJO (marca, modelo, n) con los caudales/Cv actuales, sin filtro de tolerancia. None si ese n ya no cae en el rango de ΔP."""
    marca, modelo, n = firma
    ents = [b for b in biblioteca if b.get("marca") == marca and b.get("modelo") == modelo]
    if not ents:
        return None
    p = proponer_bateria(d50c, feed["q_Ls"], feed["cv_pct"], rs, rl, ents, reserva, 1.0, n_max=max(n, 1), q_uf_Ls=uf["q_Ls"],
                         dP_rango=dP_rango, escalado_sqrt=escalado_sqrt)
    return next((c for c in p["candidatos"] if c["n_operando"] == n), None)


def _un_diseno(caso, reg, d50c1, d50c2, biblioteca, reserva, tolerancia, dP_rango, escalado_sqrt, max_iter, tol_conv):
    """Iteración: los cortes REALES de los candidatos cambian caudales y Cv de cada batería, que cambian el d50c de aplicación y la selección.
    La selección es DISCRETA (modelo, n entero): puede oscilar entre dos diseños (ciclo límite) sin que exista punto fijo. Si se detecta un ciclo,
    se FIJA el diseño (modelo, n) de ambas baterías y se sigue iterando solo los cortes (mapa continuo); el resultado marca 'congelado'."""
    rs, rl = caso["rho_s"], caso["rho_l"]
    cortes = (d50c1, d50c2)
    historial, convergio, props, sol, previo = [], False, {}, None, None
    firmas, congelado = [], None
    for it in range(1, max_iter + 1):
        sol = circ.resolver_circuito(caso, *cortes)
        cor = sol["corrientes"]
        props = {}
        for idx, (nom, feed, uf, d50c) in enumerate((("bateria1", "US", "UF1", d50c1), ("bateria2", "OF1", "UF2", d50c2))):
            p = proponer_bateria(d50c, cor[feed]["q_Ls"], cor[feed]["cv_pct"], rs, rl, biblioteca, reserva, tolerancia,
                                 q_uf_Ls=cor[uf]["q_Ls"], dP_rango=dP_rango, escalado_sqrt=escalado_sqrt)
            if congelado is not None:
                fijo = _candidato_fijo(biblioteca, congelado[idx], d50c, cor[feed], cor[uf], rs, rl, reserva, dP_rango, escalado_sqrt)
                if fijo is None:              # el diseño fijado ya no es evaluable: se abandona el congelado (queda sin converger)
                    congelado = None
                else:
                    fijo["desviacion"] = (fijo["d50c_real_um"] - d50c) / d50c
                    p["candidatos"] = [fijo] + [c for c in p["candidatos"] if (c["marca"], c["modelo"], c["n_operando"]) != congelado[idx]]
            p["alimentacion"] = {"q_Ls": cor[feed]["q_Ls"], "cv_pct": cor[feed]["cv_pct"], "cw_pct": cor[feed]["cw_pct"], "s_th": cor[feed]["s_th"]}
            p["underflow"] = {"q_Ls": cor[uf]["q_Ls"], "cw_pct": cor[uf]["cw_pct"], "cv_pct": cor[uf]["cv_pct"]}
            props[nom] = p
        if not all(p["candidatos"] for p in props.values()):
            historial.append({"iter": it, "cortes": cortes, "sin_candidatos": True})
            break
        nuevos = tuple(p["candidatos"][0]["d50c_real_um"] for p in props.values())
        delta = max(abs(nuevos[i] - cortes[i]) / cortes[i] for i in range(2))
        firma = tuple((p["candidatos"][0]["marca"], p["candidatos"][0]["modelo"], p["candidatos"][0]["n_operando"]) for p in props.values())
        historial.append({"iter": it, "cortes": cortes, "nuevos": nuevos, "delta_rel": delta, "firma": tuple((f[1], f[2]) for f in firma),
                          "congelado": congelado is not None})
        if delta < tol_conv:
            convergio = True
            break
        if congelado is None and firmas and firma != firmas[-1] and firma in firmas[:-1]:
            congelado = firma                 # ciclo detectado: fijar este diseño y seguir solo con los cortes
            previo = None
        firmas.append(firma)
        cortes = _wegstein(cortes, nuevos, previo)
        previo = (historial[-1]["cortes"], nuevos)
    return sol, props, cortes, historial, convergio


def disenar_circuito(parcial, d50c1_um, d50c2_um, biblioteca, reserva=0.20, tolerancia=0.15, dP_rango=(DP_MIN, DP_MAX),
                     escalado_sqrt=False, max_iter=20, tol_conv=1e-6, con_sensibilidad=True, aperturas=APERTURAS_SENS):
    """Diseña las dos baterías ITERANDO hasta que los cortes reales usados para resolver el circuito coincidan con los de los candidatos
    elegidos (convergencia de Cv y caudales de diseño). Nunca lanza por errores de diseño/entrada: devuelve {'ok': False, 'errores': [...]}.
    """
    from .supuestos import Registro
    res = {"ok": True, "errores": [], "avisos": [], "baterias": {}, "registro": Registro(), "completo": False, "convergio": False,
           "escalado_sqrt": escalado_sqrt, "tolerancia": tolerancia, "reserva": reserva, "dP_rango": tuple(dP_rango)}
    try:
        for x, nom in ((d50c1_um, "d50c batería 1"), (d50c2_um, "d50c batería 2")):
            if not _num(x) or x <= 0:
                raise ErrorDeDiseno(nom + " debe ser un número > 0")
        if not (isinstance(max_iter, int) and 1 <= max_iter <= 200):
            raise ErrorDeDiseno("max_iter debe estar entre 1 y 200")
        caso, reg = circ.completar_caso(parcial)
        res["registro"], res["caso"] = reg, caso
        sol, props, cortes, hist, conv = _un_diseno(caso, reg, d50c1_um, d50c2_um, biblioteca, reserva, tolerancia, dP_rango, escalado_sqrt, max_iter, tol_conv)
    except ErrorDeDiseno as e:
        res["ok"] = False
        res["errores"].append(str(e))
        return res
    res.update({"solucion": sol, "baterias": props, "historial": hist, "cortes_finales": cortes, "convergio": conv,
                "completo": all(p["candidatos"] for p in props.values())})
    res["solucion_objetivo"] = sol
    res["solucion_real"] = sol if res["completo"] else None
    if res["completo"] and conv and any(h.get("congelado") for h in hist):
        res["avisos"].append("SELECCIÓN DISCRETA OSCILANTE: al elegir el ciclón y el n entero el diseño saltaba entre dos configuraciones (ciclo límite, sin punto fijo). "
                             "Se FIJÓ el diseño de ambas baterías y se convergió solo en los cortes. Revise que la desviación respecto al corte buscado sea aceptable.")
        for nom, p in props.items():
            c0 = p["candidatos"][0]
            if abs(c0["desviacion"]) > tolerancia:
                res["avisos"].append(f"{nom}: el diseño fijado desvía {c0['desviacion']:+.0%} del corte buscado, FUERA de la tolerancia {tolerancia:g}")
    if res["completo"] and not conv:
        res["avisos"].append(f"*** El diseño NO convergió en {max_iter} iteraciones (último cambio relativo de corte {hist[-1]['delta_rel']:.2e}). *** "
                             "Los cortes con que se resolvió el circuito no coinciden con los de los ciclones elegidos, así que los caudales y Cv de diseño de las baterías "
                             "NO son consistentes con el balance mostrado. El balance «cierra» igual (cierra para cualquier valor de los cortes: no prueba consistencia). "
                             "Causa habitual: la selección discreta (modelo, n entero) oscila. NO use estos diámetros: amplíe la biblioteca/tolerancia o ingrese cotizaciones.")
    res["avisos"].extend(sol["avisos"])
    for p in props.values():
        c0 = p["candidatos"][0] if p["candidatos"] else None
        p["avisos_operacion"] = k.verificar_operacion(c0["Dc_cm"] if c0 else 1.0, p["underflow"]["cv_pct"], modo="desaguado", cw_u_pct=p["underflow"]["cw_pct"])
        if c0 and c0.get("aviso"):
            p["avisos"].append(c0["aviso"])
    if con_sensibilidad:
        res["sensibilidad"] = tabla_sensibilidad_apertura(parcial, d50c1_um, d50c2_um, biblioteca, aperturas, reserva=reserva, tolerancia=tolerancia,
                                                           dP_rango=dP_rango, escalado_sqrt=escalado_sqrt, max_iter=max_iter, tol_conv=tol_conv)
    return res


def tabla_sensibilidad_apertura(parcial, d50c1_um, d50c2_um, biblioteca, aperturas=APERTURAS_SENS, **kw):
    """Repite el diseño variando la abertura del harnero (d50 del harnero = abertura [S]). La abertura es el dato de mayor sensibilidad.
    Filas: abertura, carga circulante UF1/UF2 (% de la alimentación), Dc propuesto (cm, o teórico a 50 kPa si no hay candidato), n, % sólidos OF2."""
    if _num(((parcial or {}).get("harnero") or {}).get("d50_um")) or (parcial or {}).get("harnero", {}).get("e") is not None:
        return {"filas": [], "nota": "El harnero se ingresó con d50 o con e_i explícitos: la sensibilidad a la abertura no aplica."}
    filas = []
    for ap in aperturas:
        p = {**(parcial or {}), "harnero": {**((parcial or {}).get("harnero") or {}), "apertura_um": ap}}
        r = disenar_circuito(p, d50c1_um, d50c2_um, biblioteca, con_sensibilidad=False, **kw)
        fila = {"apertura_um": ap, "ok": r["ok"]}
        if not r["ok"]:
            fila["error"] = r["errores"][0]
        else:
            s = r["solucion"]
            fila.update({"cc1_pct": s["carga_circulante_UF1_pct"], "cc2_pct": s["carga_circulante_UF2_pct"], "cw_of2_pct": s["cw_of2_pct"], "convergio": r["convergio"]})
            for nom in ("bateria1", "bateria2"):
                pb = r["baterias"][nom]
                if pb["candidatos"]:
                    c = pb["candidatos"][0]
                    fila[nom] = {"Dc_cm": c["Dc_cm"], "n": c["n_operando"], "teorico": False}
                else:
                    fila[nom] = {"Dc_cm": pb["teorico"][1]["Dc_teorico_cm"], "n": None, "teorico": True}
        filas.append(fila)
    return {"filas": filas, "nota": "d50 del harnero = abertura [Suposición]; el resto de supuestos sin cambio."}


def motivos_preliminar(res):
    m = []
    n_sup = len(res["registro"].supuestos())
    if n_sup:
        m.append(f"{n_sup} valores imputados (supuestos) en lugar de datos de planta")
    for p in res.get("baterias", {}).values():
        for c in p["candidatos"][:1]:
            if c["estado_datos"] != "V":
                m.append(f"datos de ciclón con estado {c['estado_datos']} (no verificado): {c['marca']} {c['modelo']}")
            if c["fixture"]:
                m.append(f"biblioteca de PRUEBA (fixture): {c['marca']} {c['modelo']}")
    if res.get("caso") and not res["caso"].get("curvas_calibradas"):
        m.append("curvas de partición de las baterías sin calibrar con muestreo de planta")
    if res.get("escalado_sqrt"):
        m.append("capacidad obtenida por escalado Q∝√ΔP [Suposición]")
    return list(dict.fromkeys(m))


CAJA_ANTES_DE_USAR = """\
=== ANTES DE USAR ESTE RESULTADO ===
1. Es una preselección preliminar. No sirve para comprar ni para firmar un diseño.
2. El 65 % de sólidos es un dato que usted fija para el relave (over del harnero); el programa no lo «logra»: lo usa como condición y calcula
   qué debe pasar en las dos baterías para cumplirla.
3. No se usaron datos de su planta (granulometría, harnero, bombas, densidad del agua de mar). Todo valor «imputado» es un supuesto: revíselo.
4. Los ciclones «DEMO» son FICTICIOS. Ninguna marca real tiene curva de capacidad cargada: para Krebs/Metso/Weir pida cotización
   (diámetro, ΔP y caudal POR CICLÓN, idealmente ≥2 puntos).
5. Varias constantes del modelo vienen de fuentes secundarias y no se contrastaron con el texto original (ver docs/CONSTANTES.md; estados V/P/S/C).
=================================="""
TOLERANCIA_DEFECTO = 0.15


def _unicos_por_modelo(cands):
    """Un candidato por modelo (el primero = mejor): el mismo modelo con otro n aparece como alternativa, no como fila repetida."""
    vistos, out = set(), []
    for c in cands:
        clave = (c["marca"], c["modelo"])
        if clave not in vistos:
            vistos.add(clave)
            out.append(c)
    return out


def informe(res):
    """Texto en español. Siempre dice que el 65 % es ENTRADA y muestra los supuestos."""
    L = [CAJA_ANTES_DE_USAR, ""]
    mot = motivos_preliminar(res) if res.get("registro") else []
    if mot:
        L.append("*** RESULTADO PRELIMINAR - NO usar para decidir compra. Motivos: " + "; ".join(mot) + ". ***")
    L.append("NOTA 65 %: el 65 % de sólidos en el over del harnero es una ENTRADA (supuesto sobre el harnero), NO un resultado calculado.")
    if not res["ok"]:
        L.append("DISEÑO NO REALIZADO:")
        L += ["  ERROR: " + e for e in res["errores"]]
        L.append("\n" + res["registro"].texto())
        return "\n".join(L)
    sol = res["solucion"]
    c = sol["corrientes"]
    if res.get("tolerancia") is not None:
        tol = res["tolerancia"]
        L.append(f"Parámetros de diseño: tolerancia de d50c {tol:g} (defecto {TOLERANCIA_DEFECTO:g})" + (
            f"  *** DISTINTA DEL DEFECTO: acepta candidatos con hasta ±{tol:.0%} de desviación del corte buscado; con datos reales volver a {TOLERANCIA_DEFECTO:g} ***"
            if abs(tol - TOLERANCIA_DEFECTO) > 1e-12 else "")
                 + f"; reserva {res['reserva']:g}; ΔP admitido {res['dP_rango'][0]:g}-{res['dP_rango'][1]:g} kPa.")
    L.append(f"Circuito ({'cortes reales' if res['completo'] else 'cortes pedidos; sin candidatos'}; "
             f"{'convergió' if res['convergio'] else 'NO convergió'} en {len(res['historial'])} iteración(es)): over {c['OV']['cw_pct']:.1f} % sólidos (entrada), "
             f"OF2 {c['OF2']['cw_pct']:.1f} % sólidos, {c['OF2']['s_th']:.1f} t/h de SÓLIDOS (pulpa {c['OF2']['s_th'] + c['OF2']['w_th']:.1f} t/h); carga circulante UF1 {sol['carga_circulante_UF1_pct']:.0f} %, UF2 {sol['carga_circulante_UF2_pct']:.0f} %.")
    L.append(f"Cajón de alimentación: {sol['q_cajon_A_Ls']:.1f} L/s; directo al harnero: {sol['q_directo_harnero_Ls']:.1f} L/s "
             "(las dos opciones de destino de UF son equivalentes en masa; difieren en la hidráulica del cajón/bomba y en la carga del harnero, que no se calcula).")
    for nom, b in res["baterias"].items():
        L.append(f"\n{nom}: alimenta {b['alimentacion']['q_Ls']:.1f} L/s, Cv {b['alimentacion']['cv_pct']:.1f} %.")
        for t in b["teorico"]:
            L.append(f"  Teórico a {t['dP_kPa']:g} kPa: d50c base {t['d50c_base_um']:.1f} µm -> Dc {t['Dc_teorico_cm']:.1f} cm")
        for cd in _unicos_por_modelo(b["candidatos"])[:3]:
            L.append(f"  Candidato {'FICTICIO (DEMO) ' if cd['fixture'] else ''}{cd['marca']} {cd['modelo']} Dc {cd['Dc_cm']:g} cm: {cd['n_operando']} operando + reserva = {cd['n_total_reserva']}, "
                     f"{cd['dP_kPa']:.0f} kPa, d50c real {cd['d50c_real_um']:.0f} µm ({cd['desviacion']:+.0%}) [datos {cd['estado_datos']}: {cd['fuente']}]"
                     + (f" [{cd['nota']}]" if cd.get("nota") else ""))
        rech = b["rechazadas"]
        if len(rech) > 4:     # agrupar por motivo: evita decenas de líneas iguales
            por_motivo = {}
            for nombre, motivo in rech:
                por_motivo.setdefault(motivo, []).append(nombre)
            for motivo, nombres in por_motivo.items():
                L.append(f"  BIBLIOTECA RECHAZADA ({len(nombres)} entradas, p. ej. {', '.join(nombres[:3])}): {motivo}")
        else:
            for nombre, motivo in rech:
                L.append(f"  BIBLIOTECA RECHAZADA {nombre}: {motivo}")
        for f in b["faltan"]:
            L.append("  FALTA: " + f)
        for a in b["avisos"] + b["avisos_operacion"]:
            L.append("  AVISO: " + a)
    for a in res["avisos"]:
        L.append("AVISO: " + a)
    sens = res.get("sensibilidad")
    if sens and sens["filas"]:
        L.append("\nSENSIBILIDAD A LA ABERTURA DEL HARNERO (dato de mayor sensibilidad; " + sens["nota"] + ")")
        L.append("  abertura µm | CC UF1 % | CC UF2 % | Dc B1 cm (n) | Dc B2 cm (n) | % sól. OF2")
        for f in sens["filas"]:
            if not f["ok"]:
                L.append(f"  {f['apertura_um']:>10.0f} | ERROR: {f['error']}")
                continue
            def cel(b):
                return f"{b['Dc_cm']:.1f}{'*' if b['teorico'] else ''} ({b['n'] if b['n'] else '-'})"
            L.append(f"  {f['apertura_um']:>10.0f} | {f['cc1_pct']:>8.0f} | {f['cc2_pct']:>8.0f} | {cel(f['bateria1']):>12} | {cel(f['bateria2']):>12} | {f['cw_of2_pct']:>8.1f}")
        hay_t = any(f["ok"] and (f["bateria1"]["teorico"] or f["bateria2"]["teorico"]) for f in sens["filas"])
        sin_conv = [f["apertura_um"] for f in sens["filas"] if f["ok"] and not f.get("convergio", True)]
        L.append("  (* = diámetro teórico a 50 kPa; no hay candidato de biblioteca)" if hay_t else "  (todas las filas tienen candidato de biblioteca; ninguna marcada con *)")
        if sin_conv:
            L.append(f"  AVISO: sin convergencia en las aberturas {', '.join(f'{a:g}' for a in sin_conv)} µm: esas filas son aproximadas")
        L.append("  Los diámetros dependen de la biblioteca cargada (con ciclones FICTICIOS o cotizaciones): no son una recomendación.")
    L.append("\nNota: los % de sólidos de UF1/UF2 resultan de Rf (agua al underflow) y m supuestos, NO de la geometría del ápex "
             "(Krebs no da tabla de ápex): son solo una alerta, no un resultado.")
    L.append("\n" + res["registro"].texto())
    return "\n".join(L)
