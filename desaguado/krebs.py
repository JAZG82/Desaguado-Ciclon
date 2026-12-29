"""Método Krebs (Arterburn / Mular-Jull) de dimensionamiento de hidrociclones.

Módulo SIN interfaz gráfica. Solo biblioteca estándar (math). Español, SI.

Estado de verificación de cada constante: ver docs/ESPECIFICACION_KREBS.md y el diccionario CONSTANTES.
Herramienta de preselección: el método usa gráficos (capacidad por ciclón, ápex) que NO están
como ecuación en las fuentes verificadas; esos valores deben ingresarse desde el catálogo del fabricante.
"""
import math

VERSION = "0.1.0-fase1"

# Estado: V = verificado contra fuente consultada (ver ESPECIFICACION_KREBS.md), P = probable, S = suposición.
CONSTANTES = {
    "d50c_base_a": (2.84, "V", "Arterburn, Eq. 3 (911metallurgist.com) y SysCAD Cyclone eq. 2"),
    "d50c_base_exp": (0.66, "V", "ídem"),
    "c1_cv_max": (53.0, "P", "Arterburn Eq. 4 reconstruida (reproduce C1=4,09 del ejemplo) y SysCAD eq. 3. P y no V: una sola familia de fuentes, sin tercera independiente"),
    "c1_exp": (-1.43, "P", "ídem (transcripción coherente con el ejemplo trabajado, pero fuente única; Arterburn la describe como medida relativa de viscosidad)"),
    "c2_a": (3.27, "V", "Arterburn Eq. 5 y SysCAD eq. 4"),
    "c2_exp": (-0.28, "V", "ídem"),
    "c3_num": (1.65, "V", "Arterburn Eq. 6 reconstruida (reproduce C3=0,93) y SysCAD eq. 5"),
}

# Tabla 1 de Arterburn: % pasante del rebose -> multiplicador (d50c = multiplicador x tamaño pasante).
TABLA1 = [(50.0, 2.78), (60.0, 2.08), (70.0, 1.67), (80.0, 1.25), (90.0, 0.91), (95.0, 0.73), (98.8, 0.54)]

# Límites citados por Arterburn (ver especificación).
LIM = {
    "dP_kPa": (40.0, 70.0), "cv_uf_primaria": (50.0, 53.0), "cv_uf_remolienda": (40.0, 45.0),
    "apex_frac_D": (0.10, 0.35), "vortex_frac_D": (0.25, 0.45), "d50c_um": (40.0, 400.0),
    "reserva_equipos": (0.20, 0.25),
}
# Objetivo de Jorge (29-12-26): relave final con >= 65 % sólidos en peso, MEDIDO EN EL OVER (rechazo desaguado) DEL HARNERO.
# El underflow de los ciclones solo alimenta el harnero: el 65 % NO es un límite del underflow del ciclón.
OBJETIVO_CW_RELAVE = 65.0


def _fin(x, nombre, positivo=True):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{nombre}: debe ser un número finito")
    if positivo and x <= 0:
        raise ValueError(f"{nombre}: debe ser > 0")
    return float(x)


# ---------- propiedades de pulpa ----------
def densidad_pulpa(cw_pct, rho_s, rho_l=1.0):
    """Densidad de pulpa (t/m3) a partir de % sólidos en peso. rho_s, rho_l en t/m3."""
    cw = _fin(cw_pct, "% sólidos peso"); rs = _fin(rho_s, "densidad sólido"); rl = _fin(rho_l, "densidad líquido")
    if not 0 < cw < 100:
        raise ValueError("% sólidos peso debe estar entre 0 y 100")
    if rs <= rl:
        raise ValueError("densidad del sólido debe ser mayor que la del líquido")
    return 100.0 / (cw / rs + (100.0 - cw) / rl)


def cv_desde_cw(cw_pct, rho_s, rho_l=1.0):
    """% sólidos en volumen a partir de % sólidos en peso."""
    return cw_pct * densidad_pulpa(cw_pct, rho_s, rho_l) / rho_s


def cw_desde_cv(cv_pct, rho_s, rho_l=1.0):
    """% sólidos en peso a partir de % sólidos en volumen."""
    cv = _fin(cv_pct, "Cv (%)")
    if cv >= 100:
        raise ValueError("Cv debe ser < 100")
    return 100.0 * cv * rho_s / (cv * rho_s + (100.0 - cv) * rho_l)


def verificar_objetivo_relave(cw_pct, objetivo=OBJETIVO_CW_RELAVE):
    """Compara el % sólidos en peso del OVER del harnero (relave final, dato de Jorge) con el objetivo (>= 65 %).
    El % sólidos del over del harnero lo da el balance del circuito/harnero, no este método de ciclones."""
    return {"cw_pct": cw_pct, "objetivo": objetivo, "cumple": cw_pct >= objetivo, "margen_pts": cw_pct - objetivo}


# ---------- balance alrededor de la batería ----------
def balance_bateria(th_rebose, cw_rebose, rho_s, carga_circ_pct, cw_under, rho_l=1.0):
    """Balance de una batería (datos del ejemplo de Arterburn: circuito de molienda).
    th_rebose: t/h de sólidos por el rebose; cw_rebose: % sólidos peso del rebose; carga_circ_pct: t sólidos underflow /
    t sólidos rebose x 100; cw_under: % sólidos peso del underflow (SUPUESTO de diseño: el método no lo calcula).
    Devuelve flujos másicos (t/h), volumétricos (L/s) y concentraciones."""
    th_o = _fin(th_rebose, "t/h rebose"); cc = _fin(carga_circ_pct, "carga circulante", positivo=False)
    if cc < 0:
        raise ValueError("carga circulante no puede ser negativa")
    th_u = th_o * cc / 100.0
    th_f = th_o + th_u
    rho_o = densidad_pulpa(cw_rebose, rho_s, rho_l); rho_u = densidad_pulpa(cw_under, rho_s, rho_l)
    m_o, m_u = th_o * 100.0 / cw_rebose, th_u * 100.0 / cw_under
    m_f = m_o + m_u
    q_o, q_u = m_o / rho_o / 3.6, m_u / rho_u / 3.6     # t/h / (t/m3) = m3/h ; /3,6 = L/s
    q_f = q_o + q_u
    return {
        "th_f": th_f, "th_o": th_o, "th_u": th_u, "m_f": m_f, "m_o": m_o, "m_u": m_u,
        "cw_f": 100.0 * th_f / m_f, "rho_f": m_f / (q_f * 3.6), "q_f": q_f, "q_o": q_o, "q_u": q_u,
        "cv_f": 100.0 * th_f / rho_s / (q_f * 3.6), "cv_u": 100.0 * th_u / rho_s / (q_u * 3.6),
        "cv_o": 100.0 * th_o / rho_s / (q_o * 3.6),
    }


# ---------- corte requerido ----------
def multiplicador_tabla1(pct_pasante):
    """Multiplicador de la Tabla 1 de Arterburn. Entre puntos interpola ln(mult) lineal en % [SUPOSICIÓN de interpolación].
    Fuera de 50-98,8 % lanza ValueError (no se extrapola)."""
    p = _fin(pct_pasante, "% pasante")
    if not TABLA1[0][0] <= p <= TABLA1[-1][0]:
        raise ValueError("% pasante fuera del rango de la Tabla 1 (50 a 98,8 %)")
    for (p0, m0), (p1, m1) in zip(TABLA1, TABLA1[1:], strict=False):
        if p0 <= p <= p1:
            t = (p - p0) / (p1 - p0)
            return math.exp(math.log(m0) + t * (math.log(m1) - math.log(m0)))
    raise AssertionError("inalcanzable")  # pragma: no cover


def d50c_requerido(tamano_um, pct_pasante):
    """d50c (µm) requerido para que el rebose tenga pct_pasante % bajo tamano_um (Arterburn, Tabla 1)."""
    return _fin(tamano_um, "tamaño (µm)") * multiplicador_tabla1(pct_pasante)


# ---------- ecuaciones de Krebs ----------
def d50c_base(Dc_cm):
    """Eq. 3: d50c base (µm) = 2,84 Dc^0,66, Dc en cm. Condiciones base: agua 20 °C, sólido SG 2,65, <1 % sólidos vol., 69 kPa."""
    return 2.84 * _fin(Dc_cm, "diámetro (cm)") ** 0.66


def diametro_desde_d50c_base(d50c_base_um):
    """Inversa de Eq. 3: Dc (cm) para un d50c base dado."""
    return (_fin(d50c_base_um, "d50c base") / 2.84) ** (1.0 / 0.66)


def c1_concentracion(cv_pct):
    """[LIMITACIÓN DE FUENTES] C1 se apoya en UNA sola familia de fuentes (Arterburn/Tarr -> SysCAD; la copia de studfile no es
    independiente). Ni Wills ni Mular-Jull 1978 pudieron leerse. Arterburn la describe como "medida relativa de la viscosidad de la
    pulpa": arcillas la desplazan a corte más grueso, y la viscosidad del líquido (agua de mar) la afecta sin corrección publicada.
    C1 = ((53 - Cv)/53)^-1,43, Cv = % sólidos en volumen de la alimentación. Válido solo para Cv < 53."""
    cv = _fin(cv_pct, "Cv (%)", positivo=False)
    if not 0 <= cv < 53.0:
        raise ValueError("Cv debe estar entre 0 y 53 % (C1 diverge en 53 %)")
    return ((53.0 - cv) / 53.0) ** -1.43


def c2_presion(dP_kPa):
    """C2 = 3,27 x dP^-0,28, dP en kPa."""
    return 3.27 * _fin(dP_kPa, "caída de presión (kPa)") ** -0.28


def c3_gravedad(rho_s, rho_l=1.0):
    """C3 = (1,65/(rho_s - rho_l))^0,5 (rho en t/m3). Da 1 para rho_s = 2,65 con agua (rho_l = 1)."""
    rs, rl = _fin(rho_s, "densidad sólido"), _fin(rho_l, "densidad líquido")
    if rs <= rl:
        raise ValueError("densidad del sólido debe ser mayor que la del líquido")
    return (1.65 / (rs - rl)) ** 0.5


def d50c_aplicacion(Dc_cm, cv_pct, dP_kPa, rho_s, rho_l=1.0, factor_geom=1.0):
    """Eq. 2: d50c(aplicación) = d50c(base) x C1 x C2 x C3 (x factor_geom; 1 = geometría estándar)."""
    return d50c_base(Dc_cm) * c1_concentracion(cv_pct) * c2_presion(dP_kPa) * c3_gravedad(rho_s, rho_l) * _fin(factor_geom, "factor geometría")


def seleccionar_diametro(d50c_base_req_um, diametros_cm):
    """Diámetro teórico y vecinos inferior/superior de la lista de diámetros disponibles (catálogo/biblioteca, cm)."""
    if not diametros_cm:
        raise ValueError("lista de diámetros vacía")
    Dt = diametro_desde_d50c_base(d50c_base_req_um)
    ds = sorted(float(d) for d in diametros_cm)
    inf = [d for d in ds if d <= Dt]; sup = [d for d in ds if d >= Dt]
    res = {"Dc_teorico_cm": Dt}
    for k, d in (("inferior", inf[-1] if inf else None), ("superior", sup[0] if sup else None)):
        res[k] = None if d is None else {"Dc_cm": d, "d50c_base_um": d50c_base(d)}
    return res


def dimensionar(tamano_um, pct_pasante, cv_f, dP_kPa, rho_s, q_f_Ls, q_u_Ls, q_por_ciclon_Ls, diametros_cm=None, rho_l=1.0):
    """Procedimiento completo de Arterburn. q_por_ciclon_Ls es lectura del gráfico/tabla del FABRICANTE a ese dP y diámetro
    (el método no tiene ecuación de capacidad). Devuelve pasos intermedios y 'avisos'."""
    avisos = []
    d_req = d50c_requerido(tamano_um, pct_pasante)
    c1, c2, c3 = c1_concentracion(cv_f), c2_presion(dP_kPa), c3_gravedad(rho_s, rho_l)
    d_base = d_req / (c1 * c2 * c3)
    Dc = diametro_desde_d50c_base(d_base)
    n_op = math.ceil(_fin(q_f_Ls, "caudal alimentación") / _fin(q_por_ciclon_Ls, "caudal por ciclón") - 1e-9)
    res = {"d50c_req_um": d_req, "C1": c1, "C2": c2, "C3": c3, "d50c_base_um": d_base, "Dc_teorico_cm": Dc,
           "n_operando": n_op, "n_con_reserva": (reserva_equipos(n_op, LIM["reserva_equipos"][0]),
                                                   reserva_equipos(n_op, LIM["reserva_equipos"][1])),
           "q_under_por_ciclon_Ls": _fin(q_u_Ls, "caudal underflow") / n_op}
    if diametros_cm:
        res["seleccion"] = seleccionar_diametro(d_base, diametros_cm)
    lo, hi = LIM["dP_kPa"]
    if not lo <= dP_kPa <= hi:
        avisos.append(f"dP {dP_kPa:g} kPa fuera del rango recomendado {lo:g}-{hi:g} kPa")
    lo, hi = LIM["d50c_um"]
    if not lo <= d_req <= hi:
        avisos.append(f"d50c requerido {d_req:.0f} µm fuera del rango práctico {lo:g}-{hi:g} µm (aplicación 'remota' 5-1000 µm)")
    if cv_f > 40:
        avisos.append("Cv de alimentación alto: C1 crece muy rápido; confirmar con el fabricante")
    res["avisos"] = avisos
    return res


# ---------- verificaciones de operación ----------
# Descarga del ápex (criterio CUALITATIVO; no hay umbral numérico de % sólidos verificado).
CRITERIO_CUERDA = (
    "Descarga sana: cono hueco con ángulo de 20-30° a presión atmosférica (Arterburn). Cono abierto/alto ángulo = ápex "
    "demasiado grande (baja la densidad del underflow). Descarga en cuerda, sin centro hueco = ápex demasiado chico: "
    "gruesos pasan al overflow (Arterburn). Sin umbral numérico verificado de % sólidos para cuerda: confirmar con el fabricante."
)
# Discrepancia documentada del ángulo del cono de descarga
CONO_DESCARGA_DEG = {
    "Arterburn (leído por Alfred)": (20, 30),
    "Weir/AusIMM, citado por Robin; NO verificado por Alfred": (30, 40),
}
# Referencia de contexto no especificado (notas AMIT 145, UAF): hasta ~50 % de sólidos SIN base declarada (peso o volumen) sin cuerda. [P]
CW_UF_REFERENCIA_SIN_CUERDA = 50.0   # base NO declarada en la fuente: no afirmar que es % en peso
CV_UF_ALERTA_VOL = 45.0              # [Suposición] se alerta desde 45 % vol (la regla de vendor, 50-52 % vol, no está verificada)


def verificar_operacion(Dc_cm, cv_u_pct=None, apex_cm=None, vortex_cm=None, modo="desaguado", cw_u_pct=None):
    """Avisos de operación. modo: 'desaguado' (por defecto; circuito de Jorge), 'primaria' o 'remolienda'.
    Los rangos de Cv del underflow de Arterburn (50-53 % primaria, 40-45 % remolienda) son de MOLIENDA: en modo 'desaguado'
    no se aplican (no hay rango verificado) y solo se emiten notas cualitativas. Devuelve lista de textos."""
    if modo not in ("desaguado", "primaria", "remolienda"):
        raise ValueError("modo debe ser 'desaguado', 'primaria' o 'remolienda'")
    av = []
    if modo != "desaguado":
        if cv_u_pct is None:
            raise ValueError("cv_u_pct requerido en modo " + modo)
        lo, hi = LIM["cv_uf_primaria" if modo == "primaria" else "cv_uf_remolienda"]
        if not lo <= cv_u_pct <= hi:
            av.append(f"Cv del underflow {cv_u_pct:.1f} % fuera de {lo:g}-{hi:g} % vol. (Arterburn, {modo})")
    else:
        av.append("Modo desaguado: sin rango verificado de % sólidos del underflow (los de Arterburn son de molienda). " + CRITERIO_CUERDA)
        if cw_u_pct is not None:
            vol_txt = f" (≈ {cv_u_pct:.1f} % en volumen)" if cv_u_pct is not None else " (% en volumen no disponible)"
            cerca = cv_u_pct >= CV_UF_ALERTA_VOL if cv_u_pct is not None else cw_u_pct > CW_UF_REFERENCIA_SIN_CUERDA
            if cerca:
                av.append(f"Underflow {cw_u_pct:.1f} % sólidos en peso{vol_txt}: posible riesgo de cuerda. UMBRAL NO VERIFICADO: una nota UAF de contexto "
                          f"no especificado da «hasta ~{CW_UF_REFERENCIA_SIN_CUERDA:g} %» sin declarar la base [P]; la regla de Weir/Linatex es 50-52 % en VOLUMEN "
                          "[P, citada por Robin, no verificada por Alfred]. Confirmar capacidad del ápex con el fabricante")
    if apex_cm is not None:
        lo, hi = LIM["apex_frac_D"]
        if not lo * Dc_cm <= apex_cm <= hi * Dc_cm:
            av.append(f"Ápex {apex_cm:g} cm = {apex_cm / Dc_cm:.0%} de Dc, fuera de {lo:.0%}-{hi:.0%}")
    if vortex_cm is not None:
        lo, hi = LIM["vortex_frac_D"]
        if not lo * Dc_cm <= vortex_cm <= hi * Dc_cm:
            av.append(f"Vortex {vortex_cm:g} cm = {vortex_cm / Dc_cm:.0%} de Dc, fuera de {lo:.0%}-{hi:.0%} (estándar 35 %)")
    return av


def reserva_equipos(n_operando, fraccion):
    """N° total con reserva = ceil(n_operando x (1 + fraccion)). fraccion en [0, 1]. Arterburn recomienda 20-25 %."""
    if not isinstance(n_operando, int) or n_operando < 1:
        raise ValueError("n_operando debe ser entero >= 1")
    if not 0 <= fraccion <= 1:
        raise ValueError("fracción de reserva entre 0 y 1")
    return math.ceil(n_operando * (1 + fraccion) - 1e-9)


# ---------- referencia secundaria: capacidad por ecuación de Plitt (NO es Krebs) ----------
def caudal_plitt_referencial(dP_kPa, Dc_cm, Di_cm, Do_cm, Du_cm, h_cm, cv_pct):
    """Caudal (L/s) invirtiendo dP = 1,88 Q^1,78 exp(0,0055 Cv) / (Dc^0,37 Di^0,94 h^0,28 (Du²+Do²)^0,87), Q en L/min.
    [PROBABLE: solo verificada en la documentación de SysCAD, no en Plitt (1976)]. En el ejemplo de Arterburn da 23-32 L/s
    contra 40 L/s del gráfico Krebs: NO usar para dimensionar; solo orden de magnitud."""
    num = dP_kPa * Dc_cm ** 0.37 * Di_cm ** 0.94 * h_cm ** 0.28 * (Du_cm ** 2 + Do_cm ** 2) ** 0.87
    return (num / (1.88 * math.exp(0.0055 * cv_pct))) ** (1 / 1.78) / 60.0
