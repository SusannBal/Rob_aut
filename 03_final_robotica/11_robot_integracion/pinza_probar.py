#!/usr/bin/env python3
"""Probar la salida digital de la pinza SIN mover el brazo. Por defecto solo LEE.

  python3 pinza_probar.py --listar                       lista las DO de la placa DSQC 652 y su valor (solo lectura)
  python3 pinza_probar.py --senal DO3                    en seco: muestra lo que haria
  python3 pinza_probar.py --senal DO3 --real [--pulso 2] cierra, espera y ABRE (confirmacion con 's'); lee la DO cada vez

Antes de --real (con el docente): saber que DO esta cableada a la bobina de la valvula (via rele de interfaz), la
presion de aire (4 bar), dedos libres, nada entre ellos, y que el brazo NO se mueve durante la prueba.
Si algo falla, la prueba termina siempre dejando la DO en 0 (pinza ABIERTA).
"""
import argparse
import json
import sys
import time

sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
from vevas.rws_cliente import Cliente  # noqa: E402

import pinza as PZ  # noqa: E402


def listar(c):
    ruta, filas = "/rw/iosystem/signals?json=1", []
    for _ in range(6):
        d = json.loads(c.get(ruta))
        filas += d["_embedded"]["_state"]
        nxt = d.get("_links", {}).get("next")
        if not nxt:
            break
        ruta = "/rw/iosystem/" + nxt["href"]
    do = sorted((s for s in filas if s["type"] == "DO" and "d652" in s["_title"]), key=lambda s: int(s["name"][2:]))
    print("Salidas digitales de la placa DSQC 652 (DeviceNet/d652):")
    for s in do:
        print(f"  {s['name']:5s} valor={s['lvalue']}  {s['lstate']}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--senal", help="DO de la valvula (p. ej. DO3)")
    ap.add_argument("--tipo", default="mono", choices=["mono", "bi"])
    ap.add_argument("--senal-abrir")
    ap.add_argument("--pulso", type=float, default=2.0, help="segundos con la pinza cerrada en la prueba")
    ap.add_argument("--energizada-abre", action="store_true", help="si al probar la valvula resulta que energizar ABRE la pinza")
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    c = Cliente(ip=a.ip)
    try:
        if a.listar or not a.senal:
            return listar(c)
        p = PZ.PinzaDO(c, a.tipo, a.senal, a.senal_abrir, dry_run=not a.real, energizada_cierra=not a.energizada_abre)
        problemas = p.comprobar()
        print(f"{a.senal}: valor actual = {p.estado()}")
        if problemas:
            print("PROBLEMAS:", *problemas, sep="\n  - ")
            return 2
        reposo = 0 if not a.energizada_abre else 1
        if p.estado() != 0:
            print("La DO ya esta en 1: se espera 0 (sin energizar) antes de la prueba.")
            return 2
        if not a.real:
            print(f"(en seco) cerraria {a.senal}=1 durante {a.pulso:.1f} s y volveria a {a.senal}=0. Para ejecutar: --real")
            return 0
        r = input(f"Se pondra {a.senal}=1 (CIERRA la pinza) {a.pulso:.1f} s y luego 0. Dedos libres, aire a 4 bar, brazo quieto, "
                  "docente presente. ¿Continuar? (s/n): ").strip().lower()
        if r not in ("s", "si", "sí"):
            print("cancelado")
            return 1
        try:
            p.cerrar()
            print(f"  cerrada: {a.senal} = {p.estado()}")
            time.sleep(a.pulso)
        finally:
            p.abrir()
            print(f"  abierta: {a.senal} = {p.estado()}")
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
