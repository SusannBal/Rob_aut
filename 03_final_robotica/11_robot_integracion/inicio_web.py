"""Lleva el brazo REAL a la pose inicial desde el panel web (sin input() de terminal): misma logica que ir_a_inicio.py.

Seguridad (igual que ir_a_inicio.py): pinza ABIERTA, salto maximo 100 grados, camino por la ruta enseñada si el brazo esta en el destino,
validacion de limites, evidencia C02 y GO de hoy. La confirmacion la da el operador en el panel (boton + sistema ARMADO).
"""
import json
import os
import sys
import threading

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import envio as ENV  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402

SALTO_MAX_DEG = 100.0


def llevar_a_inicio(cliente, poses, pinza=None, cancelar=None, eco=print):
    """(ok, mensaje). `pinza` = objeto con estado() (1 = cerrada) o None."""
    destino = poses.get("inicio_retraido")
    if destino is None:
        return False, "falta la pose inicio_retraido"
    cancelar = cancelar or threading.Event()
    try:
        ev = json.load(open(P.EVIDENCIA))
    except (OSError, ValueError):
        ev = {}
    if not ev.get("ok"):
        return False, "evidencia_c02.json no aprobada"
    go = P.go_de_hoy()
    if go:
        return False, f"GO: {go}"
    if pinza is not None:
        try:
            if pinza.estado() == 1:
                return False, "la pinza esta CERRADA (puede llevar una caja): abrela antes de volver a la pose inicial"
        except Exception as ex:  # noqa: BLE001
            return False, f"no se pudo leer la pinza: {ex}"
    q_ini = [float(v) for v in cliente.joints_deg()]
    dif = max(abs(x - y) for x, y in zip(q_ini, destino))
    if dif < 0.5:
        return True, "el brazo ya esta en la pose inicial"
    if dif > SALTO_MAX_DEG:
        return False, f"una junta debe cambiar {dif:.0f} grados (> {SALTO_MAX_DEG:.0f}): llevalo a mano con el FlexPendant (MANR) a una postura cercana"
    cerca = lambda k: poses.get(k) is not None and max(abs(x - y) for x, y in zip(q_ini, poses[k])) < 3.0  # noqa: E731
    ruta = ["sobre_destino", "cero_alto"] if cerca("soltar_caja") else (["cero_alto"] if cerca("sobre_destino") else [])
    pasos, prev = [], q_ini
    for k in ruta + ["__inicio__"]:
        q_k = destino if k == "__inicio__" else poses[k]
        pasos += [("pose inicial" if k == "__inicio__" else "por " + k, q) for q in P.trocear(prev, q_k)]
        prev = q_k
    problemas, total = P.validar([("volver", pasos)], q_ini)
    if problemas:
        return False, "plan no valido: " + "; ".join(problemas[:3])
    eco(f"pose inicial: {len(pasos)} ordenes, ~{total:.0f} s")
    for d, q in pasos:
        if cancelar.is_set():
            return False, "cancelado por el operador (PARAR)"
        ok, codigo, msg = ENV.enviar(cliente, q, cancelar=cancelar)
        if not ok or codigo != 2:
            return False, f"el robot no llego en '{d}': {msg}"
    qf = [float(v) for v in cliente.joints_deg()]
    dm = max(abs(x - y) for x, y in zip(qf, destino))
    return True, f"el brazo llego a la pose inicial (diferencia maxima {dm:.3f} grados)"
