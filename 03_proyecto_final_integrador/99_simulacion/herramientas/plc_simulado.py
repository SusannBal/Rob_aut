"""PLC simulado (cliente TCP) para el modo «PLC simulado» del lanzador: repite el handshake de lectura contra el servidor del PC.
Uso: python3 plc_simulado.py [--host 127.0.0.1] [--puerto 2000] [--pausa 4] [--ciclico]"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "02_robotica", "10_puente_tcp"))
from cliente_plc_sim import PlcSim  # noqa: E402


def correr(host="127.0.0.1", puerto=2000, pausa=4.0, ciclico=False):
    plc = PlcSim(host, puerto)
    while True:
        try:
            plc.conectar()
            break
        except OSError:
            time.sleep(0.5)
    print(f"[plc simulado] conectado a {host}:{puerto}", flush=True)
    try:
        while True:
            time.sleep(pausa)
            res = plc.leer(t_robot=10.0, ciclico=ciclico)
            print(f"[plc simulado] lectura -> {res}", flush=True)
            if res == "negro" and not ciclico:                  # el brazo retira la caja: espera «RetiroCompleto»
                plc.esperar(lambda r: r["RetiroCompleto"], 150)
                print("[plc simulado] retiro completo", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        plc.desconectar()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=2000)
    ap.add_argument("--pausa", type=float, default=4.0)
    ap.add_argument("--ciclico", action="store_true")
    a = ap.parse_args()
    correr(a.host, a.puerto, a.pausa, a.ciclico)
