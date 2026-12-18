#!/usr/bin/env python3
"""Abre la pinza (DO7 = 0) o muestra su estado. Con la valvula monoestable, DO7 = 1 es CERRADA y 0 es ABIERTA.
Si la pinza lleva una caja, la SUELTA (cae). No mueve el brazo. Usar con el servidor del PC detenido (una sola sesion RWS).

  python3 abrir_pinza.py            muestra el estado (solo lectura)
  python3 abrir_pinza.py --abrir    pide confirmacion con 's' y abre
"""
import argparse
import sys

sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
from vevas.rws_cliente import Cliente  # noqa: E402

import pinza as PZ  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--senal", default="DO7")
    ap.add_argument("--abrir", action="store_true")
    a = ap.parse_args()
    c = Cliente(ip=a.ip)
    try:
        p = PZ.PinzaDO(c, "mono", a.senal, None, dry_run=not a.abrir)
        v = p.estado()
        print(f"{a.senal} = {v}  ({'CERRADA' if v == 1 else 'abierta'})")
        if not a.abrir:
            return 0
        if v == 0:
            print("ya esta abierta: no hace falta nada")
            return 0
        if input("Se va a ABRIR la pinza: si lleva una caja, CAE. Mano lejos de los dedos. ¿Continuar? (s/n): ").strip().lower() not in ("s", "si", "sí"):
            print("cancelado, no se toco nada")
            return 1
        p.abrir()
        print(f"{a.senal} = {p.estado()}  (abierta)")
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
