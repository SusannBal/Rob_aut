#!/usr/bin/env python3
"""Recupera el brazo REAL tras un paro, desde la terminal (misma logica que la recuperacion automatica del servidor).

  - pinza CERRADA (lleva una caja): continua al destino enseñado, la SUELTA alli (espera 2 s, abre, 5 s para retirarla) y vuelve a la pose inicial
  - pinza ABIERTA: vuelve a la pose inicial por el camino mas seguro
Primero muestra donde esta el brazo y el plan, y pide `s`. Usar con el servidor DETENIDO (una sola sesion RWS), zona libre, mano en la seta y docente presente.
No necesita que la pinza este abierta (a diferencia del arranque del servidor).
"""
import json
import os
import sys
import threading

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import actuador_sobre_caja as ASC  # noqa: E402
import pinza as PZ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402
import recuperacion as RC  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402


def main():
    poses = json.load(open(os.path.join(AQUI, "poses_robot.json")))["poses"]
    try:
        ev = json.load(open(P.EVIDENCIA))
    except (OSError, ValueError):
        ev = {}
    if not ev.get("ok"):
        print("evidencia_c02.json no aprobada")
        return 2
    go = P.go_de_hoy()
    if go:
        print("GO:", go)
        return 2
    c = Cliente(ip="192.168.125.1")
    try:
        q = [float(v) for v in c.joints_deg()]
        pz = PZ.PinzaDO(c, "mono", "DO7", dry_run=False)
        cerrada = pz.estado() == 1
        plan = RC.planificar(q, poses, cerrada, False)
        print("juntas ahora:", [round(v, 2) for v in q])
        print(f"pinza DO7: {'CERRADA (lleva una caja)' if cerrada else 'abierta'}")
        print("plan:", plan["accion"], "-", plan["motivo"], f"({len(plan['etapas'])} ordenes)")
        if plan["accion"] in ("en_inicio",):
            return 0
        if plan["accion"] == "imposible":
            print("No hay plan seguro: llevalo a mano con el FlexPendant (MANR).")
            return 2
        if cerrada:
            print("OJO: llevara la caja al destino y la SOLTARA alli: retira las manos de la zona del destino.")
        r = input("\nZona libre, mano en la seta, docente presente. ¿Ejecutar? (s/n): ").strip().lower()
        if r not in ("s", "si", "sí"):
            print("cancelado, no se movio nada")
            return 1
        act = ASC.ActuadorTransporte(c, poses, dry_run=False, pinza=pz, permiso=lambda p: True, eco=print)
        ok, msg = act.recuperar(threading.Event(), caja_negra=False)
        print(("OK: " if ok else "FALLO: ") + msg)
        if ok:
            qf = [float(v) for v in c.joints_deg()]
            print("juntas al final:", [round(v, 2) for v in qf], "| diferencia maxima con la pose inicial %.3f grados" % max(abs(a - b) for a, b in zip(qf, poses["inicio_retraido"])))
        return 0 if ok else 3
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
