import cv2
import numpy as np
import time
from pathlib import Path

ruta="/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0"

cam=cv2.VideoCapture(ruta,cv2.CAP_V4L2)
cam.set(3,640)
cam.set(4,480)

if not cam.isOpened():
    raise SystemExit("ERROR AL ABRIR CAMARA")

ventana="CAMARA 2 - POSICIONAMIENTO"
cv2.namedWindow(ventana)

carpeta=Path("calibraciones")/time.strftime("%Y%m%d_%H%M%S")
carpeta.mkdir(parents=True,exist_ok=True)

print("Carpeta:",carpeta,flush=True)

try:
    while True:
        ok,frame=cam.read()
        if not ok:
            break

        vista=frame.copy()
        h,w=vista.shape[:2]

        for x in range(0,w,40):
            cv2.line(vista,(x,0),(x,h),(100,100,100),1)

        for y in range(0,h,40):
            cv2.line(vista,(0,y),(w,y),(100,100,100),1)

        cv2.line(vista,(w//2,0),(w//2,h),(0,255,0),1)
        cv2.line(vista,(0,h//2),(w,h//2),(0,255,0),1)

        cv2.circle(vista,(w//2,h//2),5,(0,0,255),-1)

        cv2.putText(vista,"V: VACIA | N: NEGRA | B: BLANCA",
                    (10,25),0,0.55,(0,255,255),2)

        cv2.putText(vista,"Q / ESC: SALIR",
                    (10,h-15),0,0.5,(255,255,255),1)

        cv2.imshow(ventana,vista)
        k=cv2.waitKey(20)&255

        if k in (27,ord("q"),ord("Q")):
            break

        if cv2.getWindowProperty(
                ventana,cv2.WND_PROP_VISIBLE)<1:
            break

        nombres={"v":"vacia","n":"negra","b":"blanca"}

        tecla=chr(k).lower()

        if tecla in nombres:
            nombre=nombres[tecla]
            archivo=carpeta/f"{nombre}.png"

            if cv2.imwrite(str(archivo),frame):
                print("GUARDADA:",archivo,flush=True)

finally:
    cam.release()
    cv2.destroyAllWindows()
