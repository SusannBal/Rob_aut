#!/usr/bin/env python3
"""Reglas de trayectoria segura para retirar la caja (regla del grupo, 2026-12-11):
   1) Se SUBE RECTO primero; 2) se VIAJA a altura constante y SOLO ENTONCES se gira/acomoda; 3) lo ÚLTIMO es BAJAR RECTO.
   Igual al soltar: agarrar -> subir recto -> acomodar sobre el destino -> bajar recto -> soltar -> subir recto.
Usa la cinemática (FK/IK) del repo de Flor para medir cada tramo (interpolación en el espacio de juntas, como hace MoveAbsJ).
NO mueve nada: solo calcula.  Uso:
   python3 trayectoria_segura.py --proponer          # propone sobre_lectura y sobre_destino a altura de viaje constante
   python3 trayectoria_segura.py --analizar          # revisa la secuencia de poses_robot.json contra las reglas
"""
import argparse
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
sys.path.insert(0, AQUI)
from vevas import pieper  # noqa: E402
from vevas.robot_irb120 import Robot  # noqa: E402

R = Robot()
TRABAJO = ("agarre", "soltar")
SOBRE = {"agarre": "sobre_lectura", "soltar": "sobre_destino"}
TOL_XY = 15.0      # mm: deriva horizontal permitida en un movimiento "recto"
TOL_Z = 8.0        # mm: cuánto puede salirse la altura del tramo respecto a sus extremos
HOLGURA_MIN = 40.0  # mm: altura mínima de "sobre_*" por encima de la pose de trabajo


def T_de(q_deg):
    return np.array(R.fk_tcp(np.radians(q_deg)))


def xyz(q_deg):
    return T_de(q_deg)[:3, 3] * 1000.0


def muestras(a, b, n=40):
    return [[x + (y - x) * k / n for x, y in zip(a, b)] for k in range(n + 1)]


def medir(a, b):
    """Recorrido de la brida entre dos poses interpoladas en juntas."""
    pts = np.array([xyz(q) for q in muestras(a, b)])
    z0, z1 = pts[0, 2], pts[-1, 2]
    return {
        "z0": z0, "z1": z1, "dz": z1 - z0,
        "dxy": float(np.hypot(*(pts[-1, :2] - pts[0, :2]))),
        "deriva_xy": float(np.max(np.hypot(*(pts[:, :2] - pts[0, :2]).T))),
        "z_min": float(pts[:, 2].min()), "z_max": float(pts[:, 2].max()),
        "salto_max_junta": float(max(abs(x - y) for x, y in zip(a, b))),
    }


def analizar(cfg):
    """Devuelve (informe, problemas) para la secuencia de movimientos."""
    P = cfg["poses"]
    seq = [p[1] for p in cfg["secuencia_retiro"] if p[0] == "mover"]
    informe, problemas = [], []
    for i in range(len(seq) - 1):
        a, b = seq[i], seq[i + 1]
        qa, qb = P.get(a), P.get(b)
        if qa is None or qb is None:
            problemas.append(f"{a} -> {b}: falta enseñar {a if qa is None else b}")
            continue
        m = medir(qa, qb)
        tipo = "viaje"
        if b in TRABAJO:
            tipo = "BAJAR a pose de trabajo"
        elif a in TRABAJO:
            tipo = "SUBIR desde pose de trabajo"
        informe.append((a, b, tipo, m))
        if b in TRABAJO:
            if a != SOBRE[b]:
                problemas.append(f"{a} -> {b}: lo último antes de {b} debe ser bajar recto desde {SOBRE[b]}")
            if m["dz"] >= 0:
                problemas.append(f"{a} -> {b}: no baja (dz = {m['dz']:.0f} mm)")
            if m["deriva_xy"] > TOL_XY:
                problemas.append(f"{a} -> {b}: la bajada no es recta (deriva horizontal {m['deriva_xy']:.0f} mm > {TOL_XY:.0f})")
            if m["dz"] > -HOLGURA_MIN:
                problemas.append(f"{a} -> {b}: la altura sobre la pose de trabajo es de solo {-m['dz']:.0f} mm (< {HOLGURA_MIN:.0f})")
        elif a in TRABAJO:
            if b != SOBRE[a]:
                problemas.append(f"{a} -> {b}: lo primero después de {a} debe ser subir recto a {SOBRE[a]}")
            if m["dz"] <= 0:
                problemas.append(f"{a} -> {b}: no sube (dz = {m['dz']:.0f} mm)")
            if m["deriva_xy"] > TOL_XY:
                problemas.append(f"{a} -> {b}: la subida no es recta (deriva horizontal {m['deriva_xy']:.0f} mm > {TOL_XY:.0f})")
        else:
            piso = min(m["z0"], m["z1"]) - TOL_Z
            if m["z_min"] < piso:
                problemas.append(f"{a} -> {b}: el viaje se hunde hasta Z={m['z_min']:.0f} mm (extremos {m['z0']:.0f}/{m['z1']:.0f}): no viaja a altura constante")
    return informe, problemas


def _mejor_rama(T_obj, q_ref_deg):
    res = pieper.resolver(R, T_obj, np.radians(q_ref_deg))
    ramas = res["ramas"]
    pieper.elegir_rama(ramas, 1e-6, 1e-5, math.radians(5.0), 0.02)
    ok = [r for r in ramas if r.valida]
    if not ok:
        return None, [m for r in ramas if r.existe for m in r.motivos][:4]
    mejor = min(ok, key=lambda r: r.puntaje)
    return [round(math.degrees(v), 2) for v in mejor.q], []


def proponer(cfg, dz_min=80.0):
    """sobre_lectura y sobre_destino a UNA MISMA altura de viaje, misma orientación que la pose de trabajo."""
    P = cfg["poses"]
    z_viaje = max(xyz(P[t])[2] for t in TRABAJO if P.get(t)) + dz_min
    out = {}
    for t in TRABAJO:
        if not P.get(t):
            continue
        T = T_de(P[t]).copy()
        T[2, 3] = z_viaje / 1000.0           # misma X, Y y orientación, solo cambia la altura
        q, motivos = _mejor_rama(T, P[t])
        out[SOBRE[t]] = (q, motivos, z_viaje)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proponer", action="store_true")
    ap.add_argument("--analizar", action="store_true")
    ap.add_argument("--dz", type=float, default=80.0, help="mm mínimos por encima de la pose de trabajo más alta")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(AQUI, "poses_robot.json"), encoding="utf-8"))
    if a.proponer or not a.analizar:
        prop = proponer(cfg, a.dz)
        print(f"== PROPUESTA (altura de viaje constante, solo cálculo; hay que comprobarla moviendo el brazo)")
        for nombre, (q, motivos, zv) in prop.items():
            base = [k for k, v in SOBRE.items() if v == nombre][0]
            if q is None:
                print(f"  {nombre}: sin solución válida ({'; '.join(motivos)})")
                continue
            m = medir(cfg["poses"][base], q)
            print(f"  {nombre}: {q}   (Z de viaje {zv:.0f} mm; sube {m['dz']:.0f} mm desde {base}; deriva horizontal {m['deriva_xy']:.1f} mm; salto máx de junta {m['salto_max_junta']:.0f}°)")
        if all(v[0] for v in prop.values()) and len(prop) == 2:
            q1, q2 = prop["sobre_lectura"][0], prop["sobre_destino"][0]
            m = medir(q1, q2)
            print(f"  viaje sobre_lectura -> sobre_destino: la brida va de Z={m['z0']:.0f} a Z={m['z1']:.0f}, mínima {m['z_min']:.0f} mm, giro horizontal {m['dxy']:.0f} mm, salto máx de junta {m['salto_max_junta']:.0f}°")
    if a.analizar:
        informe, problemas = analizar(cfg)
        print("== ANÁLISIS de poses_robot.json")
        for x, y, tipo, m in informe:
            print(f"  {x:14s} -> {y:14s} {tipo:28s} dz={m['dz']:7.1f} deriva_xy={m['deriva_xy']:6.1f} mm  salto_junta_max={m['salto_max_junta']:5.1f}°")
        print("\nProblemas:" if problemas else "\nSin problemas contra las reglas.")
        for p in problemas:
            print("  -", p)


if __name__ == "__main__":
    main()
