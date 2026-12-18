#!/usr/bin/env python3
"""Clasifica la caja en la posición de lectura: NEGRO / BLANCO / NO_SEGURO.

Regla de seguridad: ante la duda devuelve NO_SEGURO (la caja recircula).
Solo mira una región fija (ROI) y usa el brillo (canal V de HSV) y la
uniformidad. Los umbrales hay que ajustarlos con fotos reales de la mesa.

Uso:
  python3 clasificar_color.py --prueba                 # autoprueba con imágenes sintéticas
  python3 clasificar_color.py --imagen foto.jpg        # una foto
  python3 clasificar_color.py --camara 0               # cámara en /dev/video0
  python3 clasificar_color.py --camara 0 --roi 200 120 240 240 --mostrar
"""
import argparse
import sys

import cv2
import numpy as np

NEGRO, BLANCO, NO_SEGURO = "NEGRO", "BLANCO", "NO_SEGURO"

# Umbrales iniciales (ajustar en la mesa): brillo medio 0-255
V_NEGRO_MAX = 70      # por debajo: negro
V_BLANCO_MIN = 170    # por encima: blanco
STD_MAX = 45          # si la ROI no es uniforme (reflejos, sombra, mano): dudoso
S_BLANCO_MAX = 60     # blanco con mucha saturación = color, no blanco
FRAC_VALIDA_MIN = 0.80  # fracción de píxeles que deben coincidir con la clase


def clasificar(bgr, roi=None):
    """Devuelve (resultado, detalle). roi = (x, y, w, h) o None para toda la imagen."""
    if bgr is None or bgr.size == 0:
        return NO_SEGURO, {"motivo": "sin imagen"}
    if roi:
        x, y, w, h = roi
        bgr = bgr[y:y + h, x:x + w]
        if bgr.size == 0:
            return NO_SEGURO, {"motivo": "roi fuera de la imagen"}
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    v = hsv[:, :, 2].astype(np.float32)
    s = hsv[:, :, 1].astype(np.float32)
    v_med, v_std, s_med = float(v.mean()), float(v.std()), float(s.mean())
    frac_negro = float((v < V_NEGRO_MAX).mean())
    frac_blanco = float((v > V_BLANCO_MIN).mean())
    det = {"v_medio": round(v_med, 1), "v_std": round(v_std, 1),
           "s_medio": round(s_med, 1), "frac_negro": round(frac_negro, 2),
           "frac_blanco": round(frac_blanco, 2)}
    if v_std > STD_MAX:
        det["motivo"] = "no uniforme (reflejo/sombra/objeto)"
        return NO_SEGURO, det
    if v_med < V_NEGRO_MAX and frac_negro >= FRAC_VALIDA_MIN:
        return NEGRO, det
    if v_med > V_BLANCO_MIN and s_med < S_BLANCO_MAX and frac_blanco >= FRAC_VALIDA_MIN:
        return BLANCO, det
    det["motivo"] = "brillo intermedio"
    return NO_SEGURO, det


def autoprueba():
    rng = np.random.default_rng(0)
    def img(valor, ruido=6):
        a = np.clip(valor + rng.normal(0, ruido, (240, 320, 3)), 0, 255)
        return a.astype(np.uint8)
    casos = [
        ("negra", img(25), NEGRO),
        ("blanca", img(225), BLANCO),
        ("gris dudoso", img(120), NO_SEGURO),
        ("blanca con reflejo", np.where(np.arange(320)[None, :, None] < 160, img(235), img(40)).astype(np.uint8), NO_SEGURO),
        ("sin imagen", None, NO_SEGURO),
    ]
    ok = True
    for nombre, im, esperado in casos:
        r, d = clasificar(im)
        marca = "OK " if r == esperado else "MAL"
        ok &= r == esperado
        print(f"{marca} {nombre:20s} -> {r:10s} {d}")
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--prueba", action="store_true")
    g.add_argument("--imagen")
    g.add_argument("--camara", type=int)
    p.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    p.add_argument("--mostrar", action="store_true", help="abre una ventana (q para salir)")
    a = p.parse_args()
    if a.prueba:
        return autoprueba()
    roi = tuple(a.roi) if a.roi else None
    if a.imagen:
        r, d = clasificar(cv2.imread(a.imagen), roi)
        print(r, d)
        return 0
    cap = cv2.VideoCapture(a.camara)
    if not cap.isOpened():
        print(f"No se pudo abrir la cámara {a.camara}. Mira: ls /dev/video*")
        return 2
    while True:
        ok, frame = cap.read()
        if not ok:
            print(NO_SEGURO, {"motivo": "fallo de lectura de cámara"})
            break
        r, d = clasificar(frame, roi)
        print(r, d)
        if a.mostrar:
            if roi:
                x, y, w, h = roi
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, r, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imshow("lectura", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    cap.release()
    return 0


if __name__ == "__main__":
    sys.exit(main())
