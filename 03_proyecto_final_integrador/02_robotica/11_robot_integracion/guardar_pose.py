#!/usr/bin/env python3
"""Guarda la pose ARTICULAR actual del brazo (grados J1..J6) leyéndola por RWS. SOLO LECTURA: no mueve ni escribe en el robot.

Uso:  python3 guardar_pose.py NOMBRE            (p. ej. home, sobre_lectura, agarre, sobre_destino, soltar)
      python3 guardar_pose.py --ver              (lista las poses guardadas y lo que falta)
Antes de guardar comprueba que el brazo está QUIETO (varias lecturas casi idénticas). Guarda en poses_robot.json
(se crea desde poses_plantilla.json la primera vez) y añade cada captura a poses_registro.jsonl con fecha y estado.
"""
import argparse
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
sys.path.insert(0, AQUI)
from vevas.rws_cliente import Cliente  # noqa: E402
import robot_integracion as RI  # noqa: E402

POSES = os.path.join(AQUI, "poses_robot.json")
PLANTILLA = os.path.join(AQUI, "poses_plantilla.json")
REGISTRO = os.path.join(AQUI, "poses_registro.jsonl")


def tool0_mm(q_deg):
    """Posición de la brida (tool0) en mm respecto a la base, calculada con el modelo FK del repo (NO leída del controlador)."""
    try:
        import numpy as np
        from vevas.robot_irb120 import Robot
        T = np.array(Robot().fk_tool0(np.radians(q_deg)))
        return [round(float(v) * 1000.0, 1) for v in T[:3, 3]]
    except Exception:
        return None


def info_pinza(q_deg, L=170.0):
    """Punta de la pinza (mm), inclinacion respecto a 'recto hacia abajo' y z del fondo de una caja agarrada (89 mm de alto, 25 mm bajo la tapa)."""
    try:
        import math
        import numpy as np
        from vevas.robot_irb120 import Robot
        T = np.array(Robot().fk_tool0(np.radians(q_deg)))
        tp = T[:3, 3] * 1000.0 + L * T[:3, 2]
        incl = math.degrees(math.acos(max(-1.0, min(1.0, -T[2, 2]))))
        return f"punta=({tp[0]:.0f},{tp[1]:.0f},{tp[2]:.0f}) inclin={incl:.0f} fondo_caja_z={tp[2] - 64:.0f}"
    except Exception:
        return ""


def cargar():
    ruta = POSES if os.path.exists(POSES) else PLANTILLA
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def ver():
    cfg = cargar()
    print(f"Poses ({'poses_robot.json' if os.path.exists(POSES) else 'solo plantilla'}):")
    for n, q in cfg["poses"].items():
        print(f"  {n:15s} {q if q is not None else '-- sin enseñar --'}")
    p = RI.validar_poses(cfg, necesita_pinza=False)
    print("\nPendiente / problemas:" if p else "\nSin problemas.")
    for x in p:
        print("  -", x)


def leer_quieto(c, n=6, pausa=0.25, tol=0.05):
    """Lee n veces; devuelve (q_media, quieto, dispersion)."""
    muestras = []
    for _ in range(n):
        muestras.append([float(v) for v in c.joints_deg()])
        time.sleep(pausa)
    media = [sum(m[j] for m in muestras) / n for j in range(6)]
    disp = max(max(m[j] for m in muestras) - min(m[j] for m in muestras) for j in range(6))
    return media, disp <= tol, disp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nombre", nargs="?")
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--ver", action="store_true")
    ap.add_argument("--forzar", action="store_true", help="guardar aunque el brazo parezca moverse")
    ap.add_argument("--ahora", action="store_true", help="solo muestra la pose actual y su diferencia con home (no guarda)")
    ap.add_argument("--vivo", action="store_true", help="muestra las juntas en vivo mientras mueves el brazo (Ctrl+C para salir; no guarda)")
    a = ap.parse_args()
    if a.ahora or a.vivo:
        c = Cliente(ip=a.ip)
        home = cargar()["poses"].get("home")
        try:
            while True:
                q = [round(float(v), 2) for v in c.joints_deg()]
                dif = [round(x - h, 2) for x, h in zip(q, home)] if home else None
                print(f"[{time.strftime('%H:%M:%S')}] J1..J6 = {q}   {info_pinza(q)}" + (f"   vs home: {dif}" if dif and not a.vivo else ""), flush=True)
                if not a.vivo:
                    break
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            c.cerrar()
        return 0
    if a.ver or not a.nombre:
        ver()
        return 0
    if not a.nombre.replace("_", "").isalnum():
        print("El nombre solo puede tener letras, números y _")
        return 2
    c = Cliente(ip=a.ip)
    try:
        q, quieto, disp = leer_quieto(c)
        e = c.leer_estado(con_juntas=False)
    finally:
        c.cerrar()
    q = [round(v, 2) for v in q]
    print(f"Lectura: {q}  (dispersión {disp:.3f}°)  estado {e['opmode']}/{e['ctrlstate']}/{e['exec']}")
    if not quieto and not a.forzar:
        print("NO guardo: el brazo parece estar moviéndose (las lecturas cambian). Espera a que pare y repite.")
        return 1
    xyz = tool0_mm(q)
    cfg = cargar()
    anterior = cfg["poses"].get(a.nombre)
    cfg["poses"][a.nombre] = q
    with open(POSES, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(json.dumps({"fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "pose": a.nombre, "q_deg": q,
                            "estado": [e["opmode"], e["ctrlstate"], e["exec"]], "dispersion_deg": round(disp, 4), "tool0_mm_fk": xyz,
                            "anterior": anterior}, ensure_ascii=False) + "\n")
    xyz = tool0_mm(q)
    if xyz:
        print(f"Brida (tool0) respecto a la base, por cinemática del modelo: X={xyz[0]} Y={xyz[1]} Z={xyz[2]} mm  (referencia, no leída del controlador)")
    print(f"GUARDADA la pose '{a.nombre}'" + (f" (sustituye a {anterior})" if anterior else "") + f" en {os.path.basename(POSES)}")
    print()
    ver()
    return 0


if __name__ == "__main__":
    sys.exit(main())
