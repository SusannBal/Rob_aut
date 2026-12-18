#!/usr/bin/env python3
"""R3: un movimiento minimo del brazo REAL desde nuestro cliente (el que usara RobotRWS): una junta +delta grados y vuelta.

Por defecto es EN SECO: solo lee las juntas y muestra lo que haria. Con --real mueve el brazo, y solo despues de:
  - evidencia_c02.json del repo de Flor con ok=true (C02 verificado hoy),
  - controlador en AUTO con motores ON y el servidor VEVAS activo (RAPID running),
  - una confirmacion escrita (s) de la persona que tiene la mano en el paro de emergencia.
No usa poses ni la pinza. Velocidad: la del RAPID (5 % de la ficha, verificada por C02).

Uso:  python3 prueba_r3.py                      (en seco)
      python3 prueba_r3.py --real --junta 1 --delta 3
"""
import argparse
import json
import os
import sys
import threading
import time

REPO = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
sys.path.insert(0, REPO)
from vevas.rws_cliente import Cliente  # noqa: E402

EVIDENCIA = os.path.join(REPO, "evidencia_c02.json")
DELTA_MAX = 5.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--junta", type=int, default=1, choices=range(1, 7))
    ap.add_argument("--delta", type=float, default=3.0)
    ap.add_argument("--real", action="store_true", help="mover de verdad el brazo (pide confirmacion)")
    a = ap.parse_args()
    if not 0 < abs(a.delta) <= DELTA_MAX:
        print(f"delta fuera de rango (0 < |delta| <= {DELTA_MAX})")
        return 2

    try:
        ev = json.load(open(EVIDENCIA))
    except (OSError, ValueError):
        print("No hay evidencia_c02.json: primero hay que pasar C02 (verificar_c02.py).")
        return 2
    if not ev.get("ok"):
        print("evidencia_c02.json no esta aprobada (ok != true).")
        return 2

    c = Cliente(ip=a.ip)
    try:
        q0 = [float(v) for v in c.joints_deg()]
        q1 = list(q0)
        q1[a.junta - 1] += a.delta
        print("juntas ahora :", [round(v, 2) for v in q0])
        print(f"objetivo     : J{a.junta} {q0[a.junta - 1]:.2f} -> {q1[a.junta - 1]:.2f}  y vuelta")
        if not a.real:
            print("(en seco: no se movio nada; usa --real para mover)")
            return 0
        r = input("Zona despejada, mano en el paro de emergencia y docente presente. ¿Mover el brazo real? (s/n): ").strip().lower()
        if r not in ("s", "si", "sí"):
            print("cancelado, no se movio nada")
            return 1
        cancelar = threading.Event()
        for nombre, q in (("ida", q1), ("vuelta", q0)):
            t = time.monotonic()
            ok, codigo, msg = c.enviar_objetivo(q, cancelar=cancelar, eco=print)
            print(f"{nombre}: ok={ok} codigo={codigo} ({time.monotonic() - t:.1f} s) {msg}")
            if not ok or codigo != 2:
                print("el robot no llego: se detiene la prueba (revisar el FlexPendant; la seta sigue a mano)")
                return 3
            time.sleep(0.5)
        qf = [float(v) for v in c.joints_deg()]
        err = max(abs(x - y) for x, y in zip(qf, q0))
        print("juntas al final:", [round(v, 2) for v in qf], f"| diferencia maxima con el inicio {err:.3f} grados")
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
