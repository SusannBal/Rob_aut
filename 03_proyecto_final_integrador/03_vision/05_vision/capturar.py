#!/usr/bin/env python3
"""Toma fotos etiquetadas para calibrar los umbrales (negra / blanca / vacia / dudosa).

Uso:  .venv/bin/python capturar.py --camara 0 --etiqueta negra --n 10
Guarda en capturas/<etiqueta>_NN.jpg. Mueve un poco la caja entre fotos y cambia la luz.
Añade --mostrar para ver una ventana con vista previa (q para salir sin guardar más).
"""
import argparse
import os
import time

import cv2

p = argparse.ArgumentParser()
p.add_argument("--camara", type=int, default=0)
p.add_argument("--etiqueta", required=True)
p.add_argument("--n", type=int, default=10)
p.add_argument("--pausa", type=float, default=1.0, help="segundos entre fotos")
p.add_argument("--mostrar", action="store_true")
a = p.parse_args()

os.makedirs("capturas", exist_ok=True)
cap = cv2.VideoCapture(a.camara, cv2.CAP_V4L2)
if not cap.isOpened():
    raise SystemExit(f"No abre la cámara {a.camara}. Mira: ls /dev/video*")
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
for _ in range(15):  # autoexposición
    cap.read()
    time.sleep(0.05)
guardadas = 0
while guardadas < a.n:
    ok, f = cap.read()
    if not ok:
        print("fallo de lectura")
        break
    if a.mostrar:
        cv2.imshow("captura", f)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    ruta = f"capturas/{a.etiqueta}_{guardadas:02d}.jpg"
    cv2.imwrite(ruta, f)
    print("guardada", ruta)
    guardadas += 1
    time.sleep(a.pausa)
cap.release()
