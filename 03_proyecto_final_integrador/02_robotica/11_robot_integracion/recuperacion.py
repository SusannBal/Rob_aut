"""Recuperacion AUTOMATICA del brazo cuando se detiene fuera de su pose inicial (paro, emergencia o falla a mitad de ciclo).

Regla (decidida con el usuario, 2026-12-15): al liberarse el paro, el brazo se recupera SOLO:
  - si la camara AUN ve la caja negra y el brazo se paro ANTES de agarrar (pinza abierta, cerca de la zona de lectura) -> CONTINUA la recogida
  - si lleva la caja (pinza cerrada) -> CONTINUA hacia el destino, la suelta y vuelve (nunca la deja caer en el camino)
  - en cualquier otro caso (no hay caja, duda, lejos de la banda) -> VUELVE a la pose inicial por el camino mas seguro
Este modulo solo PLANIFICA (calculo puro, sin tocar el robot); el actuador ejecuta. Todo movimiento se valida (limites, pasos <= 35 grados).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ajustar_camara_robot as AJ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402

TOL_INICIO_DEG = 1.0          # por debajo de esto el brazo ya esta en su pose inicial
TOL_RUTA_DEG = 3.0            # "cerca" de una pose enseñada
RADIO_ZONA_LECTURA_MM = 200.0  # a esta distancia del hover se considera «aun en la zona de recogida»


def _cerca(q, ref, tol=TOL_RUTA_DEG):
    return ref is not None and max(abs(a - b) for a, b in zip(q, ref)) < tol


def _punta(q):
    return AJ.punta(list(q), 170.0)


def _validar(etapas, q0):
    problemas, total = P.validar([("recuperar", [("mover", q) for q in etapas])], list(q0))
    return problemas, total


def _camino(q0, vias):
    out, prev = [], list(q0)
    for v in vias:
        out += P.trocear(prev, v)
        prev = list(v)
    return out


def planificar(q_act, poses, pinza_cerrada=False, caja_negra=False):
    """Devuelve dict: accion in {"en_inicio","continuar_recogida","continuar_llevando","volver_inicio","imposible"},
    `etapas` (lista de q ya troceadas, para volver/lleva), `motivo`, `problemas`."""
    q0 = [float(v) for v in q_act]
    ini = poses["inicio_retraido"]
    ca, sd, sc = poses.get("cero_alto"), poses.get("sobre_destino"), poses.get("soltar_caja")
    if max(abs(a - b) for a, b in zip(q0, ini)) < TOL_INICIO_DEG:
        return {"accion": "en_inicio", "etapas": [], "motivo": "el brazo ya esta en la pose inicial", "problemas": []}
    sobre = list(poses["sobre_lectura"])
    hover = P.bajar_vertical(sobre, -10.0)
    alto = P.bajar_vertical(hover, -25.0)
    tip, tip_hover = _punta(q0), _punta(hover)
    dist_hover = float(((tip[0] - tip_hover[0]) ** 2 + (tip[1] - tip_hover[1]) ** 2 + (tip[2] - tip_hover[2]) ** 2) ** 0.5)
    en_zona_lectura = dist_hover < RADIO_ZONA_LECTURA_MM

    if pinza_cerrada:                               # lleva la caja: seguir al destino por la ruta enseñada
        if None in (ca, sd, sc):
            return {"accion": "imposible", "etapas": [], "motivo": "pinza cerrada y no hay ruta enseñada al destino", "problemas": []}
        vias = []
        if en_zona_lectura and tip[2] < tip_hover[2] + 3:
            vias.append(alto)                       # abajo cerca de la banda: subir primero con la caja
        if not (_cerca(q0, ca) or _cerca(q0, sd) or _cerca(q0, sc)):
            vias.append(ca)
        if not _cerca(q0, sc):
            if not _cerca(q0, sd):
                vias.append(sd)
            vias.append(sc)
        etapas = _camino(q0, vias)
        problemas, _ = _validar(etapas, q0)
        return {"accion": "continuar_llevando" if not problemas else "imposible", "etapas": etapas, "problemas": problemas,
                "motivo": "lleva la caja: continua al destino, la suelta y vuelve" if not problemas else "ruta al destino no valida: " + "; ".join(problemas[:2])}

    if caja_negra and en_zona_lectura and not pinza_cerrada:
        return {"accion": "continuar_recogida", "etapas": [], "problemas": [],
                "motivo": "la camara aun ve la caja negra y el brazo se paro antes de agarrar: continua la recogida"}

    # volver a la pose inicial
    if _cerca(q0, sc) and None not in (sd, ca):
        vias = [sd, ca, ini]
    elif _cerca(q0, sd) and ca is not None:
        vias = [ca, ini]
    else:
        vias = []
        if en_zona_lectura and tip[2] < tip_hover[2] - 3:
            vias.append(hover)                      # abajo, cerca de la caja/banda: subir al hover antes de volver
        vias.append(ini)
    etapas = _camino(q0, vias)
    problemas, _ = _validar(etapas, q0)
    return {"accion": "volver_inicio" if not problemas else "imposible", "etapas": etapas, "problemas": problemas,
            "motivo": "no hay caja que recoger: vuelve a la pose inicial" if not problemas else "camino de vuelta no valido: " + "; ".join(problemas[:2])}
