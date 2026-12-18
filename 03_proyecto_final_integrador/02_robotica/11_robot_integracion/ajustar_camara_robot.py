#!/usr/bin/env python3
"""Calibra pixel de la camara -> X,Y del robot (mm, base) con las muestras de fase 'agarre'.

Cada muestra de 'agarre' une: pixel del punto de la caja + juntas del brazo cuando la pinza esta sobre ese punto.
Se usa el PUNTO DE LA PINZA (no la brida): punta = brida + L * (eje z de la herramienta), con L = distancia de la brida
al centro de los dedos. Asi una pequena inclinacion distinta entre muestras NO estropea la calibracion
(1 grado de inclinacion con L = 150 mm son 2.6 mm de error si se usara la brida a secas).

Uso:  python3 ajustar_camara_robot.py [cam1|camplana|carpeta ...] [--tcp L_mm]
  sin --tcp: busca la L (0..300 mm) que da menor error (hace falta variedad de posiciones e inclinaciones).
Modelo: afin (6 parametros) pixel -> mm. No mueve nada.
"""
import argparse
import glob
import json
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
from vevas.robot_irb120 import Robot  # noqa: E402

_FK = Robot()


def punta(q_deg, L):
    T = np.array(_FK.fk_tool0(np.radians(q_deg)))
    return T[:3, 3] * 1000.0 + L * T[:3, 2]


MODELO = "sim"   # "sim": giro + UNA escala + traslacion (lo fisico para una camara plana; estable con pocas muestras)
                 # "afin": 6 parametros libres (se vuelve inestable si las muestras apenas varian en un eje)


def _sim(P, M, espejo):
    """Mejor similitud (giro + escala unica + traslacion) de P a M; con espejo=True se invierte y antes (imagen y hacia abajo)."""
    P = P.copy()
    if espejo:
        P[:, 1] = -P[:, 1]
    mp, mm = P.mean(0), M.mean(0)
    a, b = P - mp, M - mm
    U, S, Vt = np.linalg.svd(b.T @ a)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        Vt[-1] *= -1
        R = U @ Vt
    s = S.sum() / (a ** 2).sum()
    Rm = s * R
    if espejo:
        Rm = Rm @ np.diag([1.0, -1.0])
    A2 = Rm
    t = M.mean(0) - A2 @ P_orig_mean(P, espejo)
    return np.hstack([A2, t.reshape(2, 1)])


def P_orig_mean(Pm, espejo):
    m = Pm.mean(0)
    return np.array([m[0], -m[1]]) if espejo else m


def ajustar(P, Q, L):
    """Pixel -> mm con la punta a distancia L. Devuelve (matriz 2x3, errores por muestra, puntas XY)."""
    M = np.array([punta(q, L)[:2] for q in Q], np.float64)
    X = np.hstack([P, np.ones((len(P), 1))])
    if MODELO == "sim":
        mejor = None
        for esp in (False, True):
            Ac = _sim(P, M, esp)
            e = np.linalg.norm(X @ Ac.T - M, axis=1).mean()
            if mejor is None or e < mejor[0]:
                mejor = (e, Ac)
        A = mejor[1]
    else:
        sol, *_ = np.linalg.lstsq(X, M, rcond=None)
        A = sol.T
    est = X @ A.T
    return A, np.linalg.norm(est - M, axis=1), M


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("destino", nargs="*")
    ap.add_argument("--afin", action="store_true", help="modelo afin libre en vez de giro + escala unica")
    ap.add_argument("--tcp", type=float, default=None, help="distancia brida -> centro de los dedos en mm (si se conoce)")
    a = ap.parse_args()
    global MODELO
    MODELO = "afin" if a.afin else "sim"

    pref = a.destino[0] if len(a.destino) == 1 and a.destino[0].startswith("cam") else None
    if pref or not a.destino:
        sesiones = sorted(glob.glob(os.path.join(AQUI, "capturas_robot", f"sesion_{pref or '*'}_*")))
    else:
        sesiones = a.destino
    P, Q = [], []
    for s in sesiones:
        ruta = os.path.join(s, "muestras.jsonl")
        if not os.path.exists(ruta):
            continue
        for linea in open(ruta):
            r = json.loads(linea)
            if r["fase"] == "agarre" and r.get("punto_px") and r.get("juntas_deg") and r.get("quieto", True) \
                    and not r.get("descartada"):
                P.append(r["punto_px"])
                Q.append(r["juntas_deg"])
    print(f"{len(P)} muestras de 'agarre' validas")
    if len(P) < 4:
        print("Faltan muestras: >= 4 posiciones distintas de la caja con el brazo sobre ella.")
        return 1
    P = np.array(P, np.float64)
    rango = (np.ptp(P[:, 0]) / 1.73, np.ptp(P[:, 1]) / 1.73)
    mov = [float(np.ptp([punta(q, 0)[k] for q in Q])) for k in range(2)]
    print(f"las cajas cubren {rango[0]:.0f} x {rango[1]:.0f} mm de imagen; la brida se movio {mov[0]:.0f} x {mov[1]:.0f} mm")
    if max(rango) > 15 and max(mov) < 0.4 * max(rango):
        print("AVISO: la brida se movio mucho menos que las cajas: el brazo NO siguio a las cajas. Calibracion no fiable.")

    if a.tcp is not None:
        L = a.tcp
    else:
        mejor = None
        for Lc in range(0, 301, 5):
            _, e, _ = ajustar(P, Q, Lc)
            if mejor is None or e.mean() < mejor[1]:
                mejor = (Lc, e.mean())
        L = mejor[0]
        print(f"L estimada (brida -> dedos): {L} mm (error medio {mejor[1]:.1f} mm). "
              f"Si no coincide con la medida fisica, usa --tcp.")
    A, err, M = ajustar(P, Q, L)
    esc = float(np.sqrt(abs(np.linalg.det(A[:, :2]))))
    for p, m, e in zip(P, M, err):
        print(f"  px=({p[0]:.0f},{p[1]:.0f})  punta=({m[0]:.1f},{m[1]:.1f}) mm  error={e:.1f} mm")
    print(f"error medio {err.mean():.1f} mm, maximo {err.max():.1f} mm | escala del ajuste {esc:.3f} mm/px (esperado ~0.58)")
    nombre = "camara_robot" + (("_" + pref) if pref else "") + ".json"
    json.dump({"A_px_a_mm": A.tolist(), "L_mm": L, "n": len(P), "error_medio_mm": round(float(err.mean()), 2),
               "escala_mm_px": round(esc, 4)}, open(os.path.join(AQUI, nombre), "w"), indent=1)
    print("guardado", nombre)
    return 0


if __name__ == "__main__":
    sys.exit(main())
