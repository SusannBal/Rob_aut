#!/usr/bin/env python3
"""Reune TODAS las muestras con brazo (agarre y giro) en un conjunto de datos para entrenar/validar y analiza los angulos.

Salida (carpeta datos_entrenamiento/):
  robot_camara_muestras.csv  una fila por muestra: sesion, fase, calidad, J1..J6, brida XYZ, punta XY (con L), inclinacion,
                             pixel del punto, giro de la caja, error de la calibracion provisional pixel->mm
  RESUMEN_ENTRENAMIENTO.md   estadisticas, relaciones encontradas y errores de validacion (se reescribe cada vez)
Calidad:  A = el brazo siguio a la caja y se alineo con cuidado (sesiones camplana_121132, camplana_13*)
          B = alineacion a ojo con ruido (camplana_104234, camplana_114537)
          X = descartada (el brazo no siguio a la caja o la pinza estaba horizontal)
Uso: python3 exportar_entrenamiento.py [--L 170]      (no mueve nada; solo lee los archivos de capturas_robot)
"""
import argparse
import csv
import glob
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ajustar_camara_robot as AJ  # noqa: E402

SALIDA = os.path.join(AQUI, "datos_entrenamiento")


def calidad(sesion, r):
    if r.get("descartada") or sesion.startswith("sesion_cam1_"):      # camara anterior (inclinada): no vale para la actual
        return "X"
    if "121132" in sesion or "camplana_13" in sesion or "camplana_14" in sesion or "camplana_15" in sesion:
        return "A"
    return "B"


def cargar(L):
    filas = []
    for f in sorted(glob.glob(os.path.join(AQUI, "capturas_robot", "sesion_cam*", "muestras.jsonl"))):
        ses = os.path.basename(os.path.dirname(f))
        for linea in open(f):
            r = json.loads(linea)
            if r.get("fase") not in ("agarre", "giro") or not r.get("juntas_deg") or not r.get("punto_px"):
                continue
            q = r["juntas_deg"]
            tip = AJ.punta(q, L)
            filas.append({
                "sesion": ses, "n": r["n"], "hora": r["hora"], "fase": r["fase"], "calidad": calidad(ses, r),
                **{f"J{i + 1}": q[i] for i in range(6)},
                "brida_X": r["brida_mm"][0], "brida_Y": r["brida_mm"][1], "brida_Z": r["brida_mm"][2],
                "punta_X": round(float(tip[0]), 1), "punta_Y": round(float(tip[1]), 1), "punta_Z": round(float(tip[2]), 1),
                "inclin_deg": r.get("inclin_deg"), "px": r["punto_px"][0], "py": r["punto_px"][1],
                "angulo_caja": r.get("angulo_caja"), "fuente_punto": r.get("punto_fuente"),
            })
    return filas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--L", type=float, default=170.0, help="distancia brida -> puntas de los dedos (mm)")
    a = ap.parse_args()
    filas = cargar(a.L)
    os.makedirs(SALIDA, exist_ok=True)

    # error de la calibracion provisional (similitud pixel -> mm) sobre cada muestra
    cal = None
    for nombre in sorted(glob.glob(os.path.join(AQUI, "camara_robot_camplana_PROVISIONAL*.json"))):
        cal = json.load(open(nombre))
    if cal:
        A = np.array(cal["A_px_a_mm"])
        for r in filas:
            est = A @ np.array([r["px"], r["py"], 1.0])
            r["err_calib_mm"] = round(float(np.hypot(est[0] - r["punta_X"], est[1] - r["punta_Y"])), 1)
    campos = list(filas[0].keys()) + (["err_calib_mm"] if cal and "err_calib_mm" not in filas[0] else [])
    with open(os.path.join(SALIDA, "robot_camara_muestras.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)

    L = []
    L.append("# Resumen del entrenamiento brazo + cámara (se reescribe al ejecutar exportar_entrenamiento.py)\n")
    L.append(f"Muestras con brazo: **{len(filas)}** (largo brida->dedos usado: {a.L:.0f} mm)\n")
    for cal_ in "ABX":
        n = sum(1 for r in filas if r["calidad"] == cal_)
        L.append(f"- calidad {cal_}: {n}")
    L.append("")
    buenas = [r for r in filas if r["calidad"] == "A"]
    L.append("## Angulos del robot (muestras de calidad A)\n")
    L.append("| junta | mín | máx | rango |\n|---|---|---|---|")
    for j in range(1, 7):
        v = [r[f"J{j}"] for r in buenas]
        L.append(f"| J{j} | {min(v):.1f} | {max(v):.1f} | {max(v) - min(v):.1f} |")
    L.append("\nJ4 y J5 se dejan fijos (J4≈0, J5≈75): el brazo trabaja con J1, J2, J3 y la muñeca J6 (giro). "
             "J2+J3+J5 mantiene la pinza casi vertical.\n")
    if len(buenas) >= 5:
        P = np.array([[r["px"], r["py"], 1.0] for r in buenas])
        L.append("## Modelo aprendido: pixel de la caja -> juntas J1, J2, J3 (regresión lineal, validación dejando uno fuera)\n")
        L.append("| junta | error medio (°) | error máx (°) |\n|---|---|---|")
        err_all = []
        for j in (1, 2, 3):
            y = np.array([r[f"J{j}"] for r in buenas])
            e = []
            for i in range(len(buenas)):
                m = np.arange(len(buenas)) != i
                c, *_ = np.linalg.lstsq(P[m], y[m], rcond=None)
                e.append(abs(P[i] @ c - y[i]))
            err_all.append(e)
            L.append(f"| J{j} | {np.mean(e):.2f} | {np.max(e):.2f} |")
        L.append("\n1° de J2 o J3 desplaza la punta unos 3-5 mm, así que errores < 0,5° son ~2 mm. "
                 "Con pocas muestras esto es orientativo: mejora al sumar más posiciones.\n")
    if len(buenas) >= 5:
        Pm = np.array([[r["px"], r["py"]] for r in buenas], float)
        Qm = [[r[f"J{i}"] for i in range(1, 7)] for r in buenas]
        errs = []
        for i in range(len(buenas)):
            m = [k for k in range(len(buenas)) if k != i]
            Ac, e_, _ = AJ.ajustar(Pm[m], [Qm[k] for k in m], a.L)
            M_i = AJ.punta(Qm[i], a.L)[:2]
            est = Ac @ np.array([Pm[i][0], Pm[i][1], 1.0])
            errs.append(float(np.hypot(*(est - M_i))))
        L.append("## Validación honesta de la calibración píxel→mm (dejando una muestra fuera)\n")
        L.append(f"- error medio {np.mean(errs):.1f} mm, máximo {np.max(errs):.1f} mm sobre {len(errs)} muestras de calidad A "
                 "(esto es lo que se esperaría en una caja nueva, a diferencia del error dentro de la muestra)\n")
    if cal:
        e = [r["err_calib_mm"] for r in filas if r["calidad"] == "A" and "err_calib_mm" in r]
        eb = [r["err_calib_mm"] for r in filas if r["calidad"] == "B" and "err_calib_mm" in r]
        L.append("## Calibración provisional píxel→mm sobre cada grupo\n")
        if e:
            L.append(f"- calidad A: error medio {np.mean(e):.1f} mm (máx {np.max(e):.1f}) sobre {len(e)} muestras")
        if eb:
            L.append(f"- calidad B: error medio {np.mean(eb):.1f} mm (máx {np.max(eb):.1f}) sobre {len(eb)} muestras: la alineación a ojo era ruidosa")
        L.append("")
    giros = [r for r in filas if r["fase"] == "giro" and r.get("angulo_caja") not in (None, "")]
    if giros:
        L.append("## Giro de la muñeca J6 vs giro de la caja\n")
        L.append("| caja (°) | J6 (°) | muestra |\n|---|---|---|")
        for r in giros:
            L.append(f"| {float(r['angulo_caja']):+.1f} | {r['J6']:.1f} | {r['sesion'][-6:]}#{r['n']} |")
        if len(giros) >= 4:
            L.append("\n(ajuste completo: `python3 giro_caja.py`)")
        else:
            L.append("\nCon menos de 4 giros distintos no se puede ajustar k; faltan muestras.")
    open(os.path.join(SALIDA, "RESUMEN_ENTRENAMIENTO.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))
    print("\nguardado en", SALIDA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
