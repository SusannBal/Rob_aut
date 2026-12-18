#!/usr/bin/env python3
"""Graba la trayectoria que haces A MANO con el FlexPendant (SOLO LECTURA: no mueve ni escribe nada en el robot).

Lee las juntas ~4 veces por segundo, las muestra en vivo (juntas, punta de la pinza, inclinacion, altura del fondo de una caja agarrada)
y las guarda en trayectorias/ensenanza_HHMMSS.jsonl. Detecta las PARADAS (brazo quieto >= --parada-s segundos) y las numera:
haz una pausa de unos 3-4 s en cada pose importante (p. ej. 1 = inicial, 2 = sobre el destino, 3 = donde se suelta la caja).

  python3 grabar_trayectoria.py            graba hasta Ctrl+C
  python3 grabar_trayectoria.py --resumen  lista las paradas del ultimo archivo
"""
import argparse
import glob
import json
import math
import os
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ajustar_camara_robot as AJ  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402

CARPETA = os.path.join(AQUI, "trayectorias")


def info(q, L=170.0):
    T = np.array(AJ._FK.fk_tool0(np.radians(q)))
    tp = AJ.punta(q, L)
    return [round(float(v), 1) for v in tp], round(math.degrees(math.acos(max(-1.0, min(1.0, -T[2, 2])))), 1)


def paradas(muestras, parada_s=3.0, tol=0.15):
    """Lista de (t_ini, t_fin, pose media) donde ninguna junta cambio mas de `tol` grados durante >= parada_s."""
    out, i, n = [], 0, len(muestras)
    while i < n:
        j = i
        while j + 1 < n and max(abs(a - b) for a, b in zip(muestras[j + 1]["q"], muestras[i]["q"])) <= tol:
            j += 1
        if muestras[j]["t"] - muestras[i]["t"] >= parada_s:
            q = np.mean([m["q"] for m in muestras[i:j + 1]], axis=0)
            out.append((muestras[i]["t"], muestras[j]["t"], [round(float(v), 2) for v in q]))
            i = j + 1
        else:
            i += 1
    return out


def resumen(archivo, parada_s):
    m = [json.loads(l) for l in open(archivo)]
    print(f"{os.path.basename(archivo)}: {len(m)} muestras, {m[-1]['t'] - m[0]['t']:.0f} s")
    for k, (a, b, q) in enumerate(paradas(m, parada_s), 1):
        tp, inc = info(q)
        print(f"  parada {k}: {b - a:4.1f} s  J={q}  punta={tp} inclin={inc}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--parada-s", type=float, default=3.0)
    ap.add_argument("--resumen", action="store_true")
    a = ap.parse_args()
    if a.resumen:
        arch = sorted(glob.glob(os.path.join(CARPETA, "ensenanza_*.jsonl")))
        if not arch:
            print("no hay trayectorias grabadas")
            return 1
        resumen(arch[-1], a.parada_s)
        return 0
    os.makedirs(CARPETA, exist_ok=True)
    ruta = os.path.join(CARPETA, time.strftime("ensenanza_%H%M%S.jsonl"))
    c = Cliente(ip=a.ip)
    muestras, n_par, en_parada = [], 0, False
    t0 = time.monotonic()
    print(f"Grabando en {ruta}  (Ctrl+C para terminar). Haz una pausa de >= {a.parada_s:.0f} s en cada pose importante.")
    try:
        with open(ruta, "w") as f:
            while True:
                try:
                    q = [round(float(v), 3) for v in c.joints_deg()]
                except Exception as ex:  # noqa: BLE001
                    print("sin lectura:", str(ex)[:70])
                    time.sleep(0.5)
                    continue
                t = round(time.monotonic() - t0, 2)
                muestras.append({"t": t, "q": q})
                f.write(json.dumps({"t": t, "q": q}) + "\n")
                f.flush()
                tp, inc = info(q)
                reciente = [m for m in muestras if t - m["t"] <= a.parada_s]
                quieto = len(reciente) > 3 and reciente[0]["t"] <= t - a.parada_s + 0.4 and \
                    max(abs(x - y) for m in reciente for x, y in zip(m["q"], q)) <= 0.15
                marca = ""
                if quieto and not en_parada:
                    n_par += 1
                    en_parada = True
                    marca = f"   <<< PARADA #{n_par}"
                elif not quieto:
                    en_parada = False
                print(f"[{time.strftime('%H:%M:%S')}] J={q}  punta=({tp[0]:.0f},{tp[1]:.0f},{tp[2]:.0f}) inclin={inc:.0f} "
                      f"fondo_caja_z={tp[2] - 64:.0f}{marca}", flush=True)
                time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        c.cerrar()
    print("\nResumen de paradas:")
    resumen(ruta, a.parada_s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
