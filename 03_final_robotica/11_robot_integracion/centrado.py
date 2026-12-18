#!/usr/bin/env python3
"""Centrado de la pinza por camara (lo usan prueba_transporte.py y el actuador del servidor)."""
import json
import math
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
import prueba_sobre_caja as P  # noqa: E402

# Centrado por camara: el hover enseñado corresponde a la caja en CENTRO_REF_PX; si la caja esta en otro pixel, se desplaza el hover
# en X,Y (base) con la parte lineal (giro+escala) del modelo pixel->mm ya medido. Solo se usa el DESPLAZAMIENTO, no la posicion
# absoluta (que con la camara movida no es fiable). Limite CENTRAR_MAX_MM: mas alla se rechaza.
CENTRO_REF_PX = (341.0, 243.0)
CENTRAR_MAX_MM = 25.0
MODELO_CAM = os.path.join(AQUI, "camara_robot_camplana_PROVISIONAL_6blancas_L170_similitud.json")


CORRECCION = os.path.join(AQUI, "correccion_centrado.json")     # la escribe calibrar_centrado.py (ajuste con la pinza sobre el punto blanco)


def cargar_correccion():
    try:
        with open(CORRECCION, encoding="utf-8") as f:
            d = json.load(f)
        return np.array(d["B"], float), np.array(d["o"], float)
    except (OSError, ValueError, KeyError):
        return None


def desplazamiento_mm(centro_px, ref_px=CENTRO_REF_PX):
    """Desplazamiento (dx, dy) en mm de la base respecto al hover enseñado para una caja en `centro_px`.
    Si existe correccion_centrado.json (calibrada con la pinza sobre el punto blanco) se usa ese ajuste afin; si no, el modelo provisional."""
    d_px = np.array(centro_px, float) - np.array(ref_px, float)
    corr = cargar_correccion() if tuple(ref_px) == tuple(CENTRO_REF_PX) else None
    if corr is not None:
        B, o = corr
        d = B @ d_px + o
    else:
        A = np.array(json.load(open(MODELO_CAM))["A_px_a_mm"], float)
        d = A[:, :2] @ d_px
    return float(d[0]), float(d[1])


def ajustar_correccion(muestras):
    """muestras = [(dpx(2), mm_necesarios(2))]: ajusta mm = B @ dpx + o por minimos cuadrados.
    Con >= 3 muestras (no alineadas) ajusta B y o; con 2, solo B (o = 0). Devuelve (B 2x2, o 2, error_medio_mm)."""
    X = np.array([m[0] for m in muestras], float)
    Y = np.array([m[1] for m in muestras], float)
    if len(muestras) >= 3:
        M = np.hstack([X, np.ones((len(X), 1))])
        sol, *_ = np.linalg.lstsq(M, Y, rcond=None)
        B, o = sol[:2].T, sol[2]
    else:
        sol, *_ = np.linalg.lstsq(X, Y, rcond=None)
        B, o = sol.T, np.zeros(2)
    err = float(np.mean(np.linalg.norm(X @ B.T + o - Y, axis=1)))
    return B, o, err


def mover_xy(q0, dx, dy):
    """Juntas para desplazar la brida dx,dy mm en la base SIN cambiar su altura ni su orientacion (IK numerica robusta)."""
    Tg = P.FK(q0).copy()
    Tg[0, 3] += dx / 1000.0
    Tg[1, 3] += dy / 1000.0
    return P.ik_pose(Tg, q0, f"el desplazamiento de {dx:+.1f},{dy:+.1f} mm")
