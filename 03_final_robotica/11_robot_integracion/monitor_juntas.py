#!/usr/bin/env python3
"""Monitor SOLO LECTURA del robot por RWS: imprime las juntas y el estado cuando cambian.
No escribe nada. Uso: python3 monitor_juntas.py [--ip 192.168.125.1] [--seg 1800]
"""
import argparse
import sys
import time

sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
from vevas.rws_cliente import Cliente  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--ip", default="192.168.125.1")
ap.add_argument("--seg", type=float, default=1800)
a = ap.parse_args()
c = Cliente(ip=a.ip)
ult_q, ult_e, ult_ev = None, None, None
fin = time.time() + a.seg
print("monitor de solo lectura iniciado", flush=True)
while time.time() < fin:
    try:
        q = [round(v, 2) for v in c.joints_deg()]
        e = c.leer_estado(con_juntas=False)
        est = (e["opmode"], e["ctrlstate"], e["exec"])
        if ult_q is None or max(abs(x - y) for x, y in zip(q, ult_q)) >= 0.3:
            print(f"[{time.strftime('%H:%M:%S')}] juntas {q}", flush=True)
            ult_q = q
        if est != ult_e:
            print(f"[{time.strftime('%H:%M:%S')}] estado {est}", flush=True)
            ult_e = est
        ev = c.eventos(1)
        if ev and ev[0]["fecha"] + ev[0]["codigo"] != ult_ev:
            ult_ev = ev[0]["fecha"] + ev[0]["codigo"]
            print(f"[{time.strftime('%H:%M:%S')}] evento {ev[0]['tipo']} {ev[0]['codigo']} {ev[0]['titulo']}", flush=True)
    except Exception as ex:
        print(f"[{time.strftime('%H:%M:%S')}] lectura falló: {type(ex).__name__} {str(ex)[:80]}", flush=True)
    time.sleep(1.0)
c.cerrar()
