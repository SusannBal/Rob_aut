#!/usr/bin/env python3
"""Lleva el brazo REAL a la POSE INICIAL guardada (poses_robot.json -> inicio_retraido).

"Pon la pose inicial" = ejecutar esto. Por defecto es EN SECO: lee las juntas, muestra el recorrido y no mueve nada.
Con --real mueve el brazo en pasos de <= 35 grados por junta (a la velocidad de C02, 5 %), pidiendo confirmacion.

Seguridad:
  - la pinza debe estar ABIERTA (DO de la pinza en 0): si esta cerrada podria llevar una caja agarrada; se niega salvo --pinza-cerrada-ok
  - muestra la altura de la punta a lo largo del camino y avisa si pasa por debajo de 330 mm (cerca de la banda)
  - controlador en AUTO con motores ON y servidor VEVAS activo, C02 verificado (evidencia_c02.json ok)
  - un movimiento articular directo desde una postura muy distinta puede barrer zonas no previstas: si alguna junta debe cambiar
    mas de 100 grados, se niega (llevarlo a mano con el FlexPendant en MANR)
"""
import argparse
import json
import math
import os
import sys
import threading
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ajustar_camara_robot as AJ  # noqa: E402
import envio as ENV  # noqa: E402
import pinza as PZ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402

SALTO_MAX_DEG = 100.0
Z_AVISO = 330.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--pinza", default="DO7")
    ap.add_argument("--pinza-cerrada-ok", action="store_true")
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    poses = json.load(open(os.path.join(AQUI, "poses_robot.json")))["poses"]
    destino = poses.get("inicio_retraido")
    if destino is None:
        print("falta la pose inicio_retraido (guardarla con: pose inicio_retraido)")
        return 2
    c = Cliente(ip=a.ip)
    try:
        q_ini = [float(v) for v in c.joints_deg()]
        dif = max(abs(x - y) for x, y in zip(q_ini, destino))
        print("juntas ahora :", [round(v, 2) for v in q_ini])
        print("pose inicial :", [round(v, 2) for v in destino], f"| mayor diferencia {dif:.1f} grados")
        if dif < 0.5:
            print("el brazo ya esta en la pose inicial: no hay nada que mover")
            return 0
        if dif > SALTO_MAX_DEG:
            print(f"Una junta debe cambiar {dif:.0f} grados (> {SALTO_MAX_DEG:.0f}): llevarlo a mano con el FlexPendant en MANR hasta una postura cercana.")
            return 2
        cerca = lambda k: poses.get(k) is not None and max(abs(x - y) for x, y in zip(q_ini, poses[k])) < 3.0  # noqa: E731
        ruta = []                                                  # waypoints del recorrido ENSEÑADO a mano (soltar -> sobre_destino -> cero_alto -> inicio)
        if cerca("soltar_caja"):
            ruta = ["sobre_destino", "cero_alto"]
        elif cerca("sobre_destino"):
            ruta = ["cero_alto"]
        pasos, prev_q = [], q_ini
        for k in ruta + ["__inicio__"]:
            q_k = destino if k == "__inicio__" else poses[k]
            pasos += [(("por " + k) if k != "__inicio__" else "a la pose inicial", q) for q in P.trocear(prev_q, q_k)]
            prev_q = q_k
        if ruta:
            print("recorrido de vuelta: " + " -> ".join(ruta + ["pose inicial"]) + " (el mismo que se enseño a mano, al reves)")
        problemas, total = P.validar([("volver", pasos)], q_ini)
        prev, zs = list(q_ini), []
        for _, q in pasos:
            for s in np.linspace(0, 1, 13):
                zs.append(float(AJ.punta(list(np.array(prev) + (np.array(q) - np.array(prev)) * s), 170)[2]))
            prev = q
        for i, (d, q) in enumerate(pasos, 1):
            print(f"   orden {i}: {d:20s} J={[round(v, 1) for v in q]}")
        print(f"altura de la punta en el camino: {min(zs):.0f} .. {max(zs):.0f} mm | ~{total:.0f} s")
        if min(zs) < Z_AVISO:
            print(f"AVISO: la punta baja hasta {min(zs):.0f} mm (< {Z_AVISO:.0f}): cerca de la banda; revisar que el camino este libre")
        if problemas:
            print("PROBLEMAS (no se mueve):", *problemas, sep="\n  - ")
            return 2
        pz = PZ.PinzaDO(c, "mono", a.pinza, dry_run=True)
        try:
            cerrada = pz.estado() == 1
        except Exception as ex:  # noqa: BLE001
            print("no se pudo leer la pinza:", ex)
            cerrada = True
        print(f"pinza {a.pinza}: {'CERRADA' if cerrada else 'abierta'}")
        if not a.real:
            print("\n(EN SECO: no se movio nada. Para ejecutar: --real)")
            return 0
        if cerrada and not a.pinza_cerrada_ok:
            print("La pinza esta CERRADA (podria llevar una caja). Abrirla primero (pinza_probar.py) o usar --pinza-cerrada-ok.")
            return 2
        try:
            ev = json.load(open(P.EVIDENCIA))
        except (OSError, ValueError):
            ev = {}
        if not ev.get("ok"):
            print("evidencia_c02.json no aprobada: primero C02.")
            return 2
        if P.go_de_hoy():
            print("GO:", P.go_de_hoy())
            return 2
        r = input("\nZona libre, mano en la seta, docente presente. ¿Llevar el brazo a la POSE INICIAL? (s/n): ").strip().lower()
        if r not in ("s", "si", "sí"):
            print("cancelado, no se movio nada")
            return 1
        cancelar = threading.Event()
        for d, q in pasos:
            t = time.monotonic()
            ok, codigo, msg = ENV.enviar(c, q, cancelar=cancelar, eco=print)
            print(f"   {d}: ok={ok} codigo={codigo} ({time.monotonic() - t:.1f} s) {msg}")
            if not ok or codigo != 2:
                print("el robot no llego: SE DETIENE (revisar FlexPendant; la seta sigue a mano)")
                return 3
        qf = [float(v) for v in c.joints_deg()]
        print("juntas al final:", [round(v, 2) for v in qf], "| diferencia maxima con la pose inicial %.3f grados" % max(abs(x - y) for x, y in zip(qf, destino)))
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
