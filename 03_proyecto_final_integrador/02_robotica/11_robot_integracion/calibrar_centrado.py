#!/usr/bin/env python3
"""Calibra el CENTRADO por camara con la pinza sobre el punto blanco de la caja (la camara detecta bien; el brazo debe llegar a ese mismo punto).

Por cada posicion de la caja negra: la camara da el punto (centro del punto blanco); el brazo va al HOVER que calcula el modelo actual
(10 mm sobre la caja, sin bajar); tu lo mueves con el teclado hasta que el CENTRO DE LA PINZA coincida con el CENTRO DEL PUNTO BLANCO;
el programa guarda cuantos mm hubo que corregir. Con 3 posiciones ajusta la correccion (giro, escala y desfase) y la guarda en
correccion_centrado.json: desde entonces el actuador del servidor la usa.

  python3 calibrar_centrado.py            # en seco: lee la camara y muestra el plan, sin mover
  python3 calibrar_centrado.py --real     # mueve el brazo REAL (una confirmacion; despues cada tecla mueve unos mm en horizontal)
Posiciones sugeridas (centro del punto blanco en la imagen): 1) (341,243)  2) ~(315,243)  3) ~(341,215) o ~(355,265). Todas dentro de +-30 px.
Teclas (direcciones DE LA IMAGEN de la camara 1): a = izquierda  d = derecha  w = arriba  s = abajo | + / - = paso (1, 2, 5, 10 mm)
  ok = centrada (guarda la muestra)   q = cancelar esta posicion (vuelve a la pose inicial)
Con --real: servidor y lanzador DETENIDOS, pinza PUESTA y ABIERTA, brazo en la pose inicial, zona libre, mano en la seta, docente presente.
"""
import argparse
import datetime
import json
import os
import sys
import threading

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import actuador_sobre_caja as ASC  # noqa: E402
import centrado as CT  # noqa: E402
import envio as ENV  # noqa: E402
import prueba_recojo_camara as PR  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402

PASOS = [1.0, 2.0, 5.0, 10.0]
JOG_MAX_MM = 40.0


def vectores_imagen():
    A = np.array(json.load(open(CT.MODELO_CAM))["A_px_a_mm"], float)[:, :2]
    der = A[:, 0] / np.linalg.norm(A[:, 0])           # mm de la base por 1 px a la DERECHA de la imagen (normalizado)
    abajo = A[:, 1] / np.linalg.norm(A[:, 1])         # por 1 px hacia ABAJO
    return der, abajo


def muestra(a, n, cli, act, poses):
    print(f"\n=== Posicion {n}: pon la caja NEGRA donde quieras (dentro de +-30 px de (341,243)) ===")
    color, giro, info, fps, ms = PR.leer_camara()
    centro = info.get("centro_px")
    print(f"  camara: {color.upper()} | centro del punto blanco={centro} | giro={giro}")
    if color != "negro" or not centro:
        print("  no hay una caja negra clara: reintenta")
        return None
    ok, motivo = act.plan_viable(giro, tuple(centro))
    if not ok:
        print("  no alcanzable:", motivo)
        return None
    tramos, prob, total, j6 = act._puntos(giro, tuple(centro))
    m = np.array(CT.desplazamiento_mm(tuple(centro)))
    print(f"  el modelo manda el hover a dx={m[0]:+.1f} dy={m[1]:+.1f} mm respecto al enseñado")
    if not a.real:
        print("  (EN SECO: no se mueve nada)")
        return None
    if input("  ¿Llevar la pinza al hover sobre esa caja? (s/n): ").strip().lower() not in ("s", "si", "sí"):
        return None
    canc = threading.Event()
    ok, msg = act._mover(tramos["A"], canc, "al hover")
    if not ok:
        print("  FALLO:", msg)
        return None
    der, abajo = vectores_imagen()
    jog, paso, q = np.zeros(2), 2.0, [float(v) for v in tramos["A"][-1]]
    while True:
        r = input(f"  [pinza sobre el punto blanco?] jog={jog[0]:+.1f},{jog[1]:+.1f} mm | paso {paso:g} mm | a d w s + - ok q > ").strip().lower()
        if r in ("a", "d", "w", "s"):
            v = {"d": der, "a": -der, "s": abajo, "w": -abajo}[r] * paso
            if np.linalg.norm(jog + v) > JOG_MAX_MM:
                print("  limite del ajuste (40 mm): mueve la caja en vez de seguir")
                continue
            try:
                qn = CT.mover_xy(q, float(v[0]), float(v[1]))
            except ValueError as ex:
                print("  no se puede ir mas alla:", ex)
                continue
            ok, msg = act._mover(P.trocear(q, qn), canc, "ajuste")
            if ok:
                q, jog = qn, jog + v
            else:
                print("  FALLO:", msg)
        elif r in ("+", "-"):
            i = PASOS.index(paso) if paso in PASOS else 1
            paso = PASOS[min(len(PASOS) - 1, i + 1)] if r == "+" else PASOS[max(0, i - 1)]
        elif r in ("ok", "o"):
            dpx = np.array(centro, float) - np.array(CT.CENTRO_REF_PX, float)
            necesario = m + jog
            print(f"  muestra: dpx={dpx.round(1).tolist()} -> mm necesarios {necesario.round(1).tolist()} (el modelo daba {m.round(1).tolist()})")
            act._mover(P.trocear(q, poses["inicio_retraido"]), canc, "volver a la pose inicial")
            return (dpx.tolist(), necesario.tolist())
        elif r == "q":
            act._mover(P.trocear(q, poses["inicio_retraido"]), canc, "volver a la pose inicial")
            return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--ip", default="192.168.125.1")
    a = ap.parse_args()
    poses = ASC.cargar_poses()
    cli = None
    if a.real:
        sys.path.insert(0, P.REPO)
        from vevas.rws_cliente import Cliente
        cli = Cliente(ip=a.ip)
        if input("Zona libre, mano en la seta, docente presente, PINZA puesta y abierta, brazo en la pose inicial. ¿Empezar? (s/n): ").strip().lower() not in ("s", "si", "sí"):
            print("cancelado, no se movio nada")
            return 1
    act = ASC.ActuadorTransporte(cli, poses, dry_run=not a.real, pinza=None)
    muestras = []
    try:
        n = 0
        while True:
            n += 1
            s = muestra(a, n, cli, act, poses)
            if s is not None:
                muestras.append(s)
            if not a.real:
                return 0
            if len(muestras) >= 3 and input(f"  Ya hay {len(muestras)} muestras. ¿Terminar y guardar? (s = guardar / n = otra posicion): ").strip().lower() in ("s", "si", "sí"):
                break
            if len(muestras) < 3 and input("  ¿Otra posicion? (s/n): ").strip().lower() not in ("s", "si", "sí"):
                break
    finally:
        if cli is not None:
            cli.cerrar()
    if len(muestras) < 2:
        print("Hacen falta al menos 2 muestras (mejor 3): no se guardo nada.")
        return 2
    B, o, err = CT.ajustar_correccion(muestras)
    print(f"\nCorreccion ajustada con {len(muestras)} muestras: error medio {err:.1f} mm\n  B={B.round(4).tolist()}  o={o.round(2).tolist()}")
    if input("¿Guardar la correccion? (s/n): ").strip().lower() in ("s", "si", "sí"):
        if os.path.exists(CT.CORRECCION):
            os.replace(CT.CORRECCION, CT.CORRECCION + ".bak")
        with open(CT.CORRECCION, "w", encoding="utf-8") as f:
            json.dump({"B": B.tolist(), "o": o.tolist(), "muestras": muestras, "error_medio_mm": err, "ref_px": list(CT.CENTRO_REF_PX),
                       "fecha": datetime.datetime.now().isoformat(timespec="seconds")}, f, indent=1)
        print("guardada en", CT.CORRECCION)
    return 0


if __name__ == "__main__":
    sys.exit(main())
