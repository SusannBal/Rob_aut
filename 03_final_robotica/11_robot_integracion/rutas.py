"""Rutas alternativas para LLEVAR la caja, SOLTARLA y VOLVER a la pose inicial (todo cálculo offline: no toca el robot).

Hoy el brazo sigue UNA sola ruta enseñada a mano (ActuadorTransporte._puntos):
    alto -> cero_alto -> sobre_destino -> bajar a soltar_caja -> (suelta) -> sobre_destino -> cero_alto -> inicio_retraido
Aquí se generan variantes y se calculan sus métricas para elegir por criterio de ingeniería.  La ruta por defecto
sigue siendo la enseñada (la única probada en el robot real).

Criterios de validez (referencia = la propia ruta enseñada, medida con este mismo módulo):
  * límites de junta y orden aceptada por el cliente (`rechazo_local`: incluye margen de 5° y paso <= 35°/junta).
  * inclinación de la herramienta con la caja <= 25°      (la enseñada llega a 23.0°; 25° deja 2° de holgura).
  * fondo de la caja >= 122 mm sobre la base del robot    (la enseñada baja a 122 mm SOLO al soltar, junto al destino;
    más abajo no hay referencia probada).
  * holgura >= 25 mm entre la caja/herramienta (radio 30 mm de GO_VEVAS) y los aros de la mesa (la enseñada tiene ~51 mm
    al bajar a soltar_caja; 25 mm ~ la mitad).  La holgura de la caja es solo en el eje (la caja real es más ancha: no
    se conoce su ancho) -> son números relativos, no una garantía de no-colisión.
"""
import json
import math
import os

import numpy as np

import prueba_sobre_caja as P  # noqa: E402  (arma sys.path con el repo VEVAS)
import ajustar_camara_robot as AJ  # noqa: E402
from vevas.jacobiano import analisis_singularidad  # noqa: E402
from vevas.robot_irb120 import Robot  # noqa: E402
from vevas.rws_cliente import LIMITES_DEG, rechazo_local, tiempo_movimiento  # noqa: E402

PASO_MAX_DEG = 35.0            # tope por junta y orden
INCLINACION_MAX_DEG = 25.0     # herramienta con la caja (enseñada: 23.0)
FONDO_MIN_MM = 122.0           # fondo de la caja (enseñada: 122.3 al soltar en coordenadas del modelo; era 130.0 antes del desfase J2 +0.80° del 2026-12-16,
                               # que compensa la calibracion de J2 y deja la MISMA posicion fisica de ayer)
FONDO_TOL_MM = 1.0             # tolerancia numérica sobre el mínimo enseñado
HOLGURA_MIN_MM = 25.0          # a los aros de la mesa
LARGO_CAJA_BAJO_PUNTA_MM = 64.0
LARGO_PUNTA_MM = 170.0
RADIO_HERRAMIENTA_MM = 30.0    # por defecto; se lee de GO_VEVAS.json -> entorno.herramienta.radio_mm
SIGMA_CERCA = 0.05             # igual que el panel (archivado)
ALTURA_EXTRA_MM = 100.0        # waypoint alto de `alta_segura` sobre cero_alto / sobre_destino
PASO_SUAVE_DEG = 12.0          # troceo fino de `suave`
MUESTRAS_POR_PASO = 7
ID_DEFECTO = "ensenada"

_ROBOT = Robot()
_ENTORNO = None


class Ruta:
    """Una ruta completa.  `via_llevar`/`via_volver` son los puntos clave (sin alto / sin soltar_caja); las listas
    `llevar`/`volver` son los mismos tramos ya troceados en pasos (lo que se envía al robot)."""

    def __init__(self, id, nombre, criterio, descripcion, probada_en_real, via_llevar, via_volver, paso=PASO_MAX_DEG):
        self.id, self.nombre, self.criterio, self.descripcion = id, nombre, criterio, descripcion
        self.probada_en_real = probada_en_real
        self.via_llevar, self.via_volver, self.paso = via_llevar, via_volver, paso
        self.llevar, self.soltar, self.volver = [], None, []
        self.metricas, self.valida, self.avisos = {}, False, []

    def __repr__(self):
        return f"Ruta({self.id!r}, valida={self.valida})"


# ---------------------------------------------------------------- utilidades
def _entorno():
    global _ENTORNO
    if _ENTORNO is None:
        try:
            with open(os.path.join(P.REPO, "GO_VEVAS.json"), encoding="utf-8") as f:
                e = json.load(f).get("entorno", {})
            cajas = [(np.array(c["min_mm"], float), np.array(c["max_mm"], float), c.get("nombre", "caja")) for c in e.get("cajas", [])]
            radio = float((e.get("herramienta") or {}).get("radio_mm", RADIO_HERRAMIENTA_MM))
            _ENTORNO = (cajas, radio)
        except (OSError, ValueError):
            _ENTORNO = ([], RADIO_HERRAMIENTA_MM)
    return _ENTORNO


def _trocear_via(q_ini, vias, paso):
    """Trocea q_ini -> vias[0] -> vias[1] ... en pasos <= paso por junta."""
    out, prev = [], list(q_ini)
    for v in vias:
        out += P.trocear(prev, v, paso)
        prev = list(v)
    return out


def _construir_tramos(q_alto, via_llevar, via_volver, paso):
    """(llevar, soltar, volver): llevar empieza en q_alto y termina justo ANTES de soltar."""
    q_alto = [float(v) for v in q_alto]
    todo = [q_alto] + _trocear_via(q_alto, via_llevar, paso)
    volver = _trocear_via(via_llevar[-1], via_volver, paso)
    return todo[:-1], todo[-1], volver


def _muestras(prev, q):
    return [np.array(prev) + (np.array(q) - np.array(prev)) * s for s in np.linspace(0, 1, MUESTRAS_POR_PASO)]


def _dist_caja(p, lo, hi):
    return float(np.linalg.norm(p - np.clip(p, lo, hi)))


def _holgura(q, con_caja):
    """Distancia mínima (mm) de la herramienta (brida->punta) y, si lleva caja, del fondo, a los aros, menos el radio."""
    cajas, radio = _entorno()
    if not cajas:
        return None
    T = P.FK(list(q))
    br = T[:3, 3] * 1000.0
    pu = AJ.punta(list(q), LARGO_PUNTA_MM)
    pts = [br + (pu - br) * t for t in np.linspace(0, 1, 15)]
    if con_caja:
        fo = pu - np.array([0, 0, LARGO_CAJA_BAJO_PUNTA_MM])
        pts += [pu + (fo - pu) * t for t in np.linspace(0, 1, 7)]
    return min(_dist_caja(p, lo, hi) for p in pts for lo, hi, _ in cajas) - radio


def _inclinacion(q):
    T = P.FK(list(q))
    return math.degrees(math.acos(max(-1.0, min(1.0, -T[2, 2]))))


def _sigma(q):
    return float(analisis_singularidad(_ROBOT, np.radians(q))["sigma_min"])


def _barrer(pasos, q_ini, con_caja, lejos_de=None):
    """Recorre los pasos (con muestras intermedias) y devuelve mínimos/máximos de las métricas geométricas.
    Con `lejos_de`=q se ignoran las muestras a menos de 35° (en cualquier junta) de esa pose: así se mide la ruta SIN la
    salida de `alto`, que es común a todas (σ~0.01) y es independiente de cómo se trocee."""
    r = dict(z_fondo=1e9, holgura=None, incl=0.0, sigma=1e9, margen=1e9)
    prev = list(q_ini)
    for q in pasos:
        for qq in _muestras(prev, q):
            if lejos_de is not None and np.abs(qq - np.array(lejos_de)).max() < PASO_MAX_DEG:
                continue
            pu = AJ.punta(list(qq), LARGO_PUNTA_MM)
            r["z_fondo"] = min(r["z_fondo"], float(pu[2]) - LARGO_CAJA_BAJO_PUNTA_MM)
            h = _holgura(qq, con_caja)
            if h is not None:
                r["holgura"] = h if r["holgura"] is None else min(r["holgura"], h)
            r["incl"] = max(r["incl"], _inclinacion(qq))
            r["sigma"] = min(r["sigma"], _sigma(qq))
        r["margen"] = min(r["margen"], min(min(v - lo, hi - v) for v, (lo, hi) in zip(q, LIMITES_DEG)))
        prev = list(q)
    return r


def _evaluar(ruta, q_alto, q_reposo):
    """Rellena llevar/soltar/volver, métricas, valida y avisos de la ruta."""
    ruta.llevar, ruta.soltar, ruta.volver = _construir_tramos(q_alto, ruta.via_llevar, ruta.via_volver, ruta.paso)
    secuencia = ruta.llevar + [ruta.soltar] + ruta.volver
    avisos, problemas = [], []

    # --- tiempo, recorrido y pico por orden (desde alto: el levantado previo es común a todas las rutas)
    t = rec = 0.0
    picos = []
    prev = secuencia[0]
    for q in secuencia[1:]:
        d = np.abs(np.array(q) - np.array(prev))
        ti = tiempo_movimiento(prev, q)
        t += ti
        rec += float(d.sum())
        picos.append(float(d.max()))
        prev = q

    # --- validez por orden (límites con margen + paso, tal cual lo haría el cliente)
    prev = secuencia[0]
    for i, q in enumerate(secuencia[1:], 1):
        for j, (v, (lo, hi)) in enumerate(zip(q, LIMITES_DEG), 1):
            if not lo <= v <= hi:
                problemas.append(f"orden {i}: J{j}={v:.1f} fuera de límites ({lo},{hi})")
        if max(abs(a - b) for a, b in zip(q, prev)) > PASO_MAX_DEG + 1e-6:
            problemas.append(f"orden {i}: paso > {PASO_MAX_DEG:.0f}° en una junta")
        r = rechazo_local(q, prev)
        if r:
            problemas.append(f"orden {i}: el cliente lo rechazaría ({r[1]})")
        prev = q
    rq = rechazo_local(secuencia[0], secuencia[0])
    if rq:
        problemas.append(f"alto no es una orden aceptable ({rq[1]})")

    # --- geometría: llevando la caja (llevar + soltar) y volviendo sin caja
    # "tránsito" = la parte del recorrido hasta que J1 llega al destino (el barrido sobre la mesa); lo que sigue es el descenso final a soltar_caja, igual en todas
    n_tr = next((i + 1 for i, q in enumerate(ruta.llevar) if abs(q[0] - ruta.soltar[0]) < 1.0), len(ruta.llevar))
    lleva = _barrer(ruta.llevar[1:] + [ruta.soltar], ruta.llevar[0], True)
    transito = _barrer(ruta.llevar[1:n_tr], ruta.llevar[0], True, lejos_de=ruta.llevar[0])
    vuelta = _barrer(ruta.volver, ruta.soltar, False)
    tras_salir = _barrer(secuencia[1:], secuencia[0], True, lejos_de=secuencia[0])

    if lleva["incl"] > INCLINACION_MAX_DEG:
        problemas.append(f"la herramienta se inclina {lleva['incl']:.1f}° con la caja (máx {INCLINACION_MAX_DEG:.0f}°)")
    if lleva["z_fondo"] < FONDO_MIN_MM - FONDO_TOL_MM:
        problemas.append(f"el fondo de la caja baja a {lleva['z_fondo']:.0f} mm (mín {FONDO_MIN_MM:.0f} mm)")
    for nombre, b in (("llevando la caja", lleva), ("volviendo", vuelta)):
        if b["holgura"] is not None and b["holgura"] < HOLGURA_MIN_MM:
            problemas.append(f"holgura a los aros {b['holgura']:.0f} mm {nombre} (mín {HOLGURA_MIN_MM:.0f} mm)")
    if lleva["holgura"] is None:
        avisos.append("no se pudo leer GO_VEVAS.json -> entorno.cajas: holgura a los aros SIN verificar")

    sigma_all = min(lleva["sigma"], vuelta["sigma"])
    sigma_tras = min(tras_salir["sigma"], vuelta["sigma"])
    if sigma_all < SIGMA_CERCA:
        avisos.append(f"pasa cerca de una singularidad (σmin={sigma_all:.3f} < {SIGMA_CERCA}): es la pose `alto` de la que se sale en la primera orden (común a todas las rutas)"
                      if sigma_tras >= SIGMA_CERCA else f"pasa cerca de una singularidad incluso tras salir de `alto` (σmin={sigma_tras:.3f})")
    if not ruta.probada_en_real:
        avisos.append("NO probada en el robot real: validar en simulación y a baja velocidad antes de usarla")
    if lleva["z_fondo"] < 200:
        avisos.append(f"el fondo de la caja baja a {lleva['z_fondo']:.0f} mm al soltar (aros a 190 mm): es el descenso enseñado junto al destino, común a todas")

    ruta.metricas = {
        "tiempo_c02_s": round(t, 2),
        "recorrido_articular_deg": round(rec, 1),
        "n_ordenes": len(secuencia),
        "pico_dq_por_orden": round(max(picos), 2),
        "sigma_min": round(sigma_all, 4),
        "sigma_min_tras_salir_de_alto": round(sigma_tras, 4),
        "z_min_fondo_caja_mm": round(lleva["z_fondo"], 1),
        "z_min_fondo_transito_mm": round(transito["z_fondo"], 1),     # sin el descenso final a soltar_caja
        "holgura_min_cajas_mesa_mm": None if lleva["holgura"] is None else round(lleva["holgura"], 1),
        "holgura_min_transito_mm": None if transito["holgura"] is None else round(transito["holgura"], 1),
        "holgura_min_volver_mm": None if vuelta["holgura"] is None else round(vuelta["holgura"], 1),
        "margen_min_limites_deg": round(min(lleva["margen"], vuelta["margen"]), 1),
        "inclinacion_max_deg": round(lleva["incl"], 1),
    }
    ruta.valida = not problemas
    ruta.avisos = avisos + [f"INVÁLIDA: {p}" for p in problemas]
    return ruta


# ---------------------------------------------------------------- generación
def generar_rutas(poses, q_alto, giro_j6=None):
    """Lista de rutas evaluadas.  `poses`: campo "poses" de poses_robot.json; `q_alto`: pose tras agarrar (hover+25 mm);
    `giro_j6`: si se da, fija el J6 de `alto` (el de la caja girada)."""
    q_alto = [float(v) for v in q_alto]
    if giro_j6 is not None:
        q_alto[5] = float(giro_j6)
    ca, sd, sc = (list(poses[k]) for k in ("cero_alto", "sobre_destino", "soltar_caja"))
    r0 = list(poses["inicio_retraido"])
    ca_hi = P.bajar_vertical(ca, -ALTURA_EXTRA_MM)
    sd_hi = P.bajar_vertical(sd, -ALTURA_EXTRA_MM)

    def nueva(id, nombre, criterio, desc, real, nl, ll, nv, vv, paso=PASO_MAX_DEG):
        r = Ruta(id, nombre, criterio, desc, real, ll, vv, paso)
        return _evaluar(r, q_alto, r0)

    ens = nueva("ensenada", "Enseñada (actual)", "Referencia probada en el robot real",
                "alto -> cero_alto -> sobre_destino -> bajar a soltar_caja; vuelve por sobre_destino -> cero_alto -> inicio_retraido. "
                "Es la ruta enseñada a mano, idéntica a ActuadorTransporte._puntos.",
                True, ["cero_alto", "sobre_destino", "soltar_caja"], [ca, sd, sc], ["sobre_destino", "cero_alto", "inicio_retraido"], [sd, ca, r0])

    # directa: se prueba primero la interpolación en juntas alto->soltar_caja (y soltar_caja->reposo); si pasa muy cerca de
    # los aros (holgura < mínimo) se baja a la alternativa segura que solo omite cero_alto, pasando por sobre_destino.
    cand = [
        (["soltar_caja"], [sc], ["inicio_retraido"], [r0],
         "Interpola en juntas alto -> soltar_caja y soltar_caja -> inicio_retraido, sin pasar por cero_alto ni sobre_destino."),
        (["sobre_destino", "soltar_caja"], [sd, sc], ["inicio_retraido"], [r0],
         "Interpola en juntas alto -> sobre_destino -> soltar_caja (sin cero_alto); vuelve soltar_caja -> inicio_retraido directo."),
        (["sobre_destino", "soltar_caja"], [sd, sc], ["sobre_destino", "inicio_retraido"], [sd, r0],
         "Interpola en juntas desde alto sin pasar por cero_alto: alto -> sobre_destino -> soltar_caja; vuelve soltar_caja -> sobre_destino -> inicio_retraido."),
    ]
    directa = None
    for nl, ll, nv, vv, desc in cand:
        directa = nueva("directa", "Directa (mínimo tiempo)", "Menor tiempo y recorrido articular", desc, False, nl, ll, nv, vv)
        if directa.valida:
            break

    alta = nueva("alta_segura", "Alta segura", "Máxima holgura de altura sobre mesa, aros y banda",
                 f"Sale de alto directo a {ALTURA_EXTRA_MM:.0f} mm sobre cero_alto (sin pasar por la altura baja de cero_alto), cruza a {ALTURA_EXTRA_MM:.0f} mm sobre sobre_destino (misma orientación de herramienta) "
                 "y baja en vertical a soltar_caja; vuelve por el mismo pasillo alto.",
                 False, ["cero_alto_alto", "sobre_destino_alto", "sobre_destino", "soltar_caja"], [ca_hi, sd_hi, sd, sc],
                 ["sobre_destino", "sobre_destino_alto", "cero_alto_alto", "inicio_retraido"], [sd, sd_hi, ca_hi, r0])

    suave = nueva("suave", "Suave", "Menor pico por orden (arranques y frenadas más suaves), sin pasar cerca de singularidades",
                  f"Mismo recorrido que la enseñada pero troceado en pasos <= {PASO_SUAVE_DEG:.0f}° por junta: cada orden mueve menos (menor pico de dq, "
                  "arranques/frenadas más suaves).  Cuesta más órdenes (el tiempo del modelo C02 es igual porque va a velocidad constante; en el robot real "
                  "cada orden con parada añade un poco).  El σmin es el mismo que el de la enseñada (misma trayectoria).",
                  False, ["cero_alto", "sobre_destino", "soltar_caja"], [ca, sd, sc], ["sobre_destino", "cero_alto", "inicio_retraido"], [sd, ca, r0],
                  paso=PASO_SUAVE_DEG)
    return [ens, directa, alta, suave]


# ---------------------------------------------------------------- elección
_ALIAS = {"ensenada": "ensenada", "enseñada": "ensenada", "tiempo": "tiempo", "suavidad": "suavidad", "suave": "suavidad",
          "seguridad": "seguridad", "segura": "seguridad"}


def _sin_none(v, peor=-1e9):
    return peor if v is None else v


def elegir(rutas, criterio):
    """Mejor ruta VÁLIDA según el criterio ("enseñada", "tiempo", "suavidad", "seguridad"); si ninguna cumple, la enseñada."""
    c = _ALIAS.get(str(criterio).strip().lower())
    if c is None:
        raise ValueError(f"criterio desconocido: {criterio!r} (use enseñada, tiempo, suavidad o seguridad)")
    ens = next((r for r in rutas if r.id == ID_DEFECTO), rutas[0])
    validas = [r for r in rutas if r.valida]
    if not validas or c == "ensenada":
        return ens
    m = lambda r: r.metricas  # noqa: E731
    if c == "tiempo":
        clave = lambda r: (m(r)["tiempo_c02_s"], m(r)["recorrido_articular_deg"], not r.probada_en_real)  # noqa: E731
    elif c == "suavidad":
        clave = lambda r: (m(r)["pico_dq_por_orden"], -m(r)["sigma_min_tras_salir_de_alto"], m(r)["tiempo_c02_s"])  # noqa: E731
    else:
        clave = lambda r: (-m(r)["z_min_fondo_transito_mm"], -_sin_none(m(r)["holgura_min_transito_mm"]), m(r)["tiempo_c02_s"])  # noqa: E731
    return min(validas, key=clave)


# ---------------------------------------------------------------- uso por el actuador / panel
def tramos_para(ruta, q_alto, q_reposo):
    """{"llevar": [q...], "soltar": q, "volver": [q...]} para el `alto` y el reposo REALES.  `llevar` empieza en q_alto
    (como el tramo "C" actual) y `llevar + [soltar]` equivale a ese tramo completo.  ValueError si no es ejecutable."""
    q_alto = [float(v) for v in q_alto]
    vv = [list(v) for v in ruta.via_volver]
    vv[-1] = [float(v) for v in q_reposo]               # el reposo real manda
    llevar, soltar, volver = _construir_tramos(q_alto, ruta.via_llevar, vv, ruta.paso)
    prev = llevar[0]
    for q in llevar[1:] + [soltar] + volver:
        for j, (v, (lo, hi)) in enumerate(zip(q, LIMITES_DEG), 1):
            if not lo <= v <= hi:
                raise ValueError(f"ruta {ruta.id}: J{j}={v:.1f} fuera de límites")
        r = rechazo_local(q, prev)
        if r:
            raise ValueError(f"ruta {ruta.id}: el cliente la rechazaría ({r[1]})")
        prev = q
    return {"llevar": llevar, "soltar": soltar, "volver": volver}


def _lim(v):
    if isinstance(v, (np.floating, np.integer)):
        return v.item()
    return v


def describir(ruta):
    """Resumen serializable a JSON (sin numpy) para el panel web."""
    q = lambda lista: [[round(float(v), 2) for v in p] for p in lista]  # noqa: E731
    return {
        "id": ruta.id, "nombre": ruta.nombre, "criterio": ruta.criterio, "descripcion": ruta.descripcion,
        "probada_en_real": bool(ruta.probada_en_real), "valida": bool(ruta.valida), "defecto": ruta.id == ID_DEFECTO,
        "avisos": [str(a) for a in ruta.avisos],
        "metricas": {k: _lim(v) for k, v in ruta.metricas.items()},
        "llevar": q(ruta.llevar), "soltar": [round(float(v), 2) for v in ruta.soltar], "volver": q(ruta.volver),
        "umbrales": {"inclinacion_max_deg": INCLINACION_MAX_DEG, "fondo_min_mm": FONDO_MIN_MM, "holgura_min_mm": HOLGURA_MIN_MM,
                     "paso_max_deg": PASO_MAX_DEG},
    }


# ---------------------------------------------------------------- recojo (pose inicial -> hover sobre la caja)
RECOJOS = {
    "actual": ("Actual · todas las juntas", "Referencia (la usada hasta ahora)",
               "Interpola todas las juntas a la vez desde la pose inicial hasta el hover (pasos <= 35°).", True),
    "giro_primero": ("Giro primero", "Seguridad: gira con el brazo recogido",
                     "Primero gira J1 y J6 con el brazo recogido (J2 y J3 en la pose inicial) y despues baja J2/J3/J5 hasta el hover.", False),
    "suave": ("Suave", "Suavidad: menor pico por orden",
              f"Mismo camino que el actual pero troceado en pasos <= {PASO_SUAVE_DEG:.0f}°: arranques y frenadas mas suaves, mas ordenes.", False),
}
ID_RECOJO_DEFECTO = "actual"


def tramo_recojo(id, q_ini, hover):
    """Lista de poses (troceadas) para ir de q_ini al hover segun la opcion de recojo."""
    q_ini, hover = [float(v) for v in q_ini], [float(v) for v in hover]
    if id == "actual":
        return P.trocear(q_ini, hover)
    if id == "suave":
        return P.trocear(q_ini, hover, PASO_SUAVE_DEG)
    if id == "giro_primero":
        a = list(q_ini)
        a[0], a[5] = hover[0], hover[5]
        return P.trocear(q_ini, a) + P.trocear(a, hover)
    raise ValueError(f"opcion de recojo desconocida: {id!r}")


def generar_recojos(poses, q_ini=None, hover=None):
    """Opciones de recojo evaluadas (tiempo del modelo C02, recorrido, pico, sigma, holgura a los aros). Todo offline."""
    q_ini = list(poses["inicio_retraido"]) if q_ini is None else [float(v) for v in q_ini]
    hover = P.bajar_vertical(poses["sobre_lectura"], -10.0) if hover is None else [float(v) for v in hover]
    out = []
    for id, (nombre, criterio, desc, real) in RECOJOS.items():
        pasos = tramo_recojo(id, q_ini, hover)
        t = rec = pico = 0.0
        prev, problemas = list(q_ini), []
        for i, q in enumerate(pasos, 1):
            d = np.abs(np.array(q) - np.array(prev))
            t += tiempo_movimiento(prev, q)
            rec += float(d.sum())
            pico = max(pico, float(d.max()))
            r = rechazo_local(q, prev)
            if r:
                problemas.append(f"orden {i}: el cliente la rechazaria ({r[1]})")
            prev = q
        b = _barrer(pasos, q_ini, False)
        if b["holgura"] is not None and b["holgura"] < HOLGURA_MIN_MM:
            problemas.append(f"holgura a los aros {b['holgura']:.0f} mm (min {HOLGURA_MIN_MM:.0f} mm)")
        avisos = [] if real else ["NO probada en el robot real: validar a baja velocidad antes de usarla"]
        out.append({"id": id, "nombre": nombre, "criterio": criterio, "descripcion": desc, "probada_en_real": real,
                    "valida": not problemas, "defecto": id == ID_RECOJO_DEFECTO, "avisos": avisos + [f"INVALIDA: {x}" for x in problemas],
                    "metricas": {"tiempo_c02_s": round(t, 2), "recorrido_articular_deg": round(rec, 1), "n_ordenes": len(pasos),
                                 "pico_dq_por_orden": round(pico, 2), "sigma_min": round(b["sigma"], 4),
                                 "holgura_min_mm": None if b["holgura"] is None else round(b["holgura"], 1),
                                 "margen_min_limites_deg": round(b["margen"], 1)},
                    "pasos": [[round(float(v), 2) for v in q] for q in [q_ini] + pasos]})
    return out


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    poses = json.load(open(os.path.join(base, "poses_robot.json")))["poses"]
    alto = P.bajar_vertical(P.bajar_vertical(poses["sobre_lectura"], -10.0), -25.0)
    for r in generar_rutas(poses, alto):
        print(r.id, "VALIDA" if r.valida else "INVALIDA", json.dumps(r.metricas, ensure_ascii=False))
        for a in r.avisos:
            print("   -", a)
