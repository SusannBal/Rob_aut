#!/usr/bin/env python3
"""Giro de la caja (visto por la camara) -> giro de la muneca J6 para que los dedos queden alineados con las caras.

Modelo:  J6 = J6_base + k * (ang - ang_base),   ang = giro de la tapa entre -45 y +45 grados (el cuadrado repite cada 90).
  - J6_base: el J6 de la pose 'agarre' enseñada (con la caja recta, ang_base ~ 0).
  - k: se mide con el brazo (signo y ganancia dependen de como esta montada la pinza y de la inclinacion de la herramienta;
       con la herramienta inclinada ~20 grados se espera |k| ~ 1.06).
Como se calibra:
  1. ensenar --camara camplana ; con el brazo FUERA pon la caja con su punto a un giro (p. ej. -30, -15, 0, 15, 30, 45);
     m (memoriza punto y giro);
  2. lleva la pinza sobre la caja y gira J6 hasta que los dedos queden PARALELOS a las caras; quieto 2 s;
  3. j (fase giro) y g.   Repetir con 5 o 6 giros.
  4. python3 giro_caja.py   -> ajusta k y guarda giro_j6.json
Seguridad: sin giro_j6.json (o con un ajuste malo) NO se gira la muneca: la pinza va recta como en 'agarre'.
"""
import glob
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
ARCHIVO = os.path.join(AQUI, "giro_j6.json")
LIMITE_J6 = (-400.0, 400.0)
MAX_GIRO_J6 = 75.0          # nunca mas de 75 grados respecto a la pose enseñada (la caja ya viene en -45..45)
RESIDUO_MAX = 8.0           # grados: si el ajuste tiene un error medio peor, no se usa


def normalizar(ang):
    """Lleva un giro a -45..45 (un cuadrado se repite cada 90 grados)."""
    return (float(ang) + 45.0) % 90.0 - 45.0


def cargar():
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("residuo_medio_deg", 99) > RESIDUO_MAX or not d.get("k"):
            return None
        return d
    except (OSError, ValueError):
        return None


def j6_para(ang_caja, j6_base, cal=None):
    """J6 que alinea los dedos con una caja girada ang_caja. Sin calibracion buena: devuelve j6_base (sin girar)."""
    cal = cal if cal is not None else cargar()
    if cal is None or ang_caja is None:
        return float(j6_base), False
    a = normalizar(ang_caja - cal.get("ang_base", 0.0))
    j6 = float(cal.get("j6_en_ang0", j6_base)) + cal["k"] * a      # J6 medido para la caja recta + giro
    if abs(j6 - j6_base) > MAX_GIRO_J6 or not (LIMITE_J6[0] <= j6 <= LIMITE_J6[1]):
        return float(j6_base), False
    return j6, True


def aplicar_giro(poses, ang_caja, cal=None, nombres=("sobre_lectura", "agarre")):
    """Copia de las poses con J6 girado en las poses de agarre. Devuelve (poses_nuevas, aplicado, j6)."""
    nuevas = {k: (list(v) if v is not None else None) for k, v in poses.items()}
    base = poses.get("agarre")
    if base is None:
        return nuevas, False, None
    j6, ok = j6_para(ang_caja, base[5], cal)
    if ok:
        for n in nombres:
            if nuevas.get(n) is not None:
                nuevas[n][5] = round(j6, 2)
    return nuevas, ok, j6


def ajustar(patron=None):
    patron = patron or os.path.join(AQUI, "capturas_robot", "sesion_*", "muestras.jsonl")
    A, J = [], []
    for f in sorted(glob.glob(patron)):
        for linea in open(f):
            r = json.loads(linea)
            if r.get("fase") == "giro" and not r.get("descartada") and r.get("quieto", True) \
                    and r.get("angulo_caja") is not None:
                A.append(float(r["angulo_caja"]))
                J.append(float(r["juntas_deg"][5]))
    print(f"{len(A)} muestras de giro")
    if len(A) < 4:
        print("Hacen falta >= 4 muestras con cajas a giros distintos (ver el modo de empleo arriba).")
        return 1
    A, J = np.array(A), np.array(J)
    if np.ptp(A) < 30:
        print("Los giros de la caja casi no varian (<30 grados): no se puede estimar k.")
        return 1
    # Una caja cuadrada se agarra igual con los dedos en cualquiera de sus dos pares de caras: J6 vale "modulo 90".
    # Se lleva cada J6 al representante mas cercano al modelo (empezando con k=1) y se reajusta.
    mejor = None
    for k0 in (1.0, -1.0):                     # el signo de k depende del montaje de la pinza: se prueban ambos
        k = k0
        b = float(np.degrees(np.angle(np.mean(np.exp(1j * np.radians((J - k0 * A) * 4.0))))) / 4.0)
        for _ in range(6):
            Ju_ = J + 90.0 * np.round((k * A + b - J) / 90.0)
            (k, b), *_ = np.linalg.lstsq(np.vstack([A, np.ones_like(A)]).T, Ju_, rcond=None)
        r_ = np.abs(Ju_ - (k * A + b)).mean()
        if mejor is None or r_ < mejor[0]:
            mejor = (r_, k, b, Ju_)
    _, k, b, Ju = mejor
    for a_, j_, u_ in zip(A, J, Ju):
        if abs(u_ - j_) > 1e-6:
            print(f"  (giro {a_:+.1f}: J6 {j_:.1f} se interpreta como {u_:.1f}, igual alineacion con el otro par de caras)")
    J = Ju
    res = J - (k * A + b)
    print(f"J6 = {b:.1f} + {k:.3f} * giro   | residuo medio {np.abs(res).mean():.1f} grados, max {np.abs(res).max():.1f}")
    for a, j, r_ in zip(A, J, res):
        print(f"  giro caja {a:+6.1f}  J6 {j:7.1f}  residuo {r_:+5.1f}")
    if abs(abs(k) - 1.0) > 0.35:
        print("AVISO: |k| deberia estar cerca de 1 (1.0-1.1). Revisa las muestras (alineacion de los dedos, signo del giro).")
    d = {"k": round(float(k), 4), "ang_base": 0.0, "j6_en_ang0": round(float(b), 2),
         "residuo_medio_deg": round(float(np.abs(res).mean()), 2), "n": int(len(A))}
    json.dump(d, open(ARCHIVO, "w"), indent=1)
    print("guardado", ARCHIVO)
    return 0


if __name__ == "__main__":
    sys.exit(ajustar())
