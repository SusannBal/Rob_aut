#!/usr/bin/env python3
"""Programa o lee la velocidad efectiva del brazo (5..50 % de la ficha ABB). NO mueve el brazo; solo escribe/lee vvPcVel.

  python3 fijar_velocidad.py 20      fija el 20 %   (no pasa del tope del GO de hoy ni de 50 %)
  python3 fijar_velocidad.py --leer  muestra la velocidad actual
Requisitos: modulo VEVAS con el parche instalado (levantar_vevas.py) y RAPID corriendo; para pasar de 5 % hace falta el GO de hoy.
Usar con el servidor DETENIDO (una sola sesion RWS).
"""
import argparse
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import velocidad as V  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pct", nargs="?", type=float)
    ap.add_argument("--leer", action="store_true")
    a = ap.parse_args()
    if a.pct is None and not a.leer:
        ap.print_help()
        return 2
    c = Cliente(ip="192.168.125.1")
    try:
        if a.leer:
            print(f"velocidad actual: {c.velocidad_pct():.1f} % de la ficha (tope del GO de hoy: {V.go_tope()})")
            return 0
        real = V.fijar(c, a.pct)
        print(f"velocidad programada: {real:.1f} % de la ficha ABB (tope del modulo {V.PCT_TOPE_MODULO:g} %)")
        return 0
    except Exception as ex:  # noqa: BLE001
        print("NO SE PUDO:", ex)
        return 3
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
