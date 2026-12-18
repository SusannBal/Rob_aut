import cv2
import numpy as np

cam = cv2.VideoCapture(0, cv2.CAP_V4L2)
if not cam.isOpened():
    raise SystemExit("Error al abrir cámara")

while True:
    ok, frame = cam.read()
    if not ok:
        break

    vista = frame.copy()
    h, w = frame.shape[:2]

    cv2.putText(vista, "V: Vacia | N: Negra | B: Blanca | Q: Salir",
                (10,25), 0, 0.5, (0,255,0), 1)

    cv2.imshow("Inspeccion frontal", vista)
    k = cv2.waitKey(1) & 0xFF

    if k in (ord('v'),ord('n'),ord('b')):
        nombre = {118:'vacia',110:'negra',98:'blanca'}[k]
        cv2.imwrite(nombre+'.jpg', frame)
        gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        print(f"{nombre}: {w}x{h} brillo={gris.mean():.1f} "
              f"contraste={gris.std():.1f}", flush=True)

    if k == ord('q'):
        break

cam.release()
cv2.destroyAllWindows()
