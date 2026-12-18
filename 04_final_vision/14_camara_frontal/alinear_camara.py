import cv2
import numpy as np
import json
import time
from pathlib import Path

base=Path("referencia_maestra")
salida=Path("verificaciones")
salida.mkdir(exist_ok=True)

ref=cv2.imread(str(base/"vacia.png"))

if ref is None:
    raise SystemExit("FALTA REFERENCIA MAESTRA")

config=base/"calibracion_doble.json"
zonas={}

if config.exists():
    with open(config) as f:
        zonas=json.load(f)

ruta="/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0"

cam=cv2.VideoCapture(ruta,cv2.CAP_V4L2)

if not cam.isOpened():
    raise SystemExit("ERROR AL ABRIR CAMARA")

h,w=ref.shape[:2]

cam.set(cv2.CAP_PROP_FRAME_WIDTH,w)
cam.set(cv2.CAP_PROP_FRAME_HEIGHT,h)

ventana="CAMARA 2 - ALINEACION"
cv2.namedWindow(ventana)

modo=1
alpha=0.5
mostrar_zonas=True

print("1 Superposicion")
print("2 Diferencias")
print("3 Referencia original")
print("4 Imagen actual")
print("5 Comparacion de bordes")
print("P Poligonos")
print("+/- Transparencia")
print("S Guardar verificacion")
print("Q Salir")

try:
    while True:
        ok,frame=cam.read()
        if not ok:
            break

        if frame.shape!=ref.shape:
            print("Resolucion incorrecta")
            break

        g1=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY)
        g2=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)

        g1=cv2.GaussianBlur(g1,(5,5),0)
        g2=cv2.GaussianBlur(g2,(5,5),0)

        diff=cv2.absdiff(g1,g2)
        cambio=100*np.mean(diff>30)

        if modo==1:
            vista=cv2.addWeighted(
                ref,alpha,frame,1-alpha,0
            )
            titulo="SUPERPOSICION"

        elif modo==2:
            vista=cv2.applyColorMap(
                diff,cv2.COLORMAP_JET
            )
            titulo="DIFERENCIAS"

        elif modo==3:
            vista=ref.copy()
            titulo="REFERENCIA ORIGINAL"

        elif modo==4:
            vista=frame.copy()
            titulo="IMAGEN ACTUAL"

        else:
            e1=cv2.Canny(g1,60,140)
            e2=cv2.Canny(g2,60,140)

            vista=np.zeros_like(frame)
            vista[:,:,2]=e1
            vista[:,:,1]=e2
            titulo="ROJO ORIGINAL / VERDE ACTUAL"

        if mostrar_zonas:
            for nombre,color in [
                ("zona_trabajo",(255,180,0)),
                ("zona_recogida",(0,255,255))
            ]:
                if nombre in zonas:
                    pts=np.array(zonas[nombre],np.int32)
                    cv2.polylines(
                        vista,[pts],True,color,2
                    )

        cv2.rectangle(vista,(0,0),(w,58),(20,20,20),-1)

        cv2.putText(vista,titulo,(10,22),
                    0,0.55,(255,255,255),1)

        cv2.putText(vista,
                    f"Cambio visual: {cambio:.1f}%",
                    (10,45),0,0.55,(0,220,255),1)

        cv2.rectangle(vista,(0,h-35),(w,h),(20,20,20),-1)

        cv2.putText(vista,
                    "1-5 Modos | P Zonas | S Guardar | Q Salir",
                    (10,h-12),0,0.47,(255,255,255),1)

        cv2.imshow(ventana,vista)
        k=cv2.waitKey(20)&255

        if cv2.getWindowProperty(
                ventana,cv2.WND_PROP_VISIBLE)<1:
            break

        if k in (27,ord("q"),ord("Q")):
            break

        if k in range(49,54):
            modo=k-48

        if k in (ord("p"),ord("P")):
            mostrar_zonas=not mostrar_zonas

        if k in (ord("+"),ord("=")):
            alpha=min(1.0,alpha+0.1)

        if k==ord("-"):
            alpha=max(0.0,alpha-0.1)

        if k in (ord("s"),ord("S")):
            fecha=time.strftime("%Y%m%d_%H%M%S")

            archivo=salida/f"verificacion_{fecha}.png"

            if cv2.imwrite(str(archivo),frame):
                datos={
                    "fecha":fecha,
                    "cambio_visual_porcentaje":float(cambio),
                    "diferencia_media":float(diff.mean()),
                    "resolucion":[w,h]
                }

                with open(salida/f"verificacion_{fecha}.json","w") as f:
                    json.dump(datos,f,indent=4)

                print("VERIFICACION GUARDADA")
                print(datos,flush=True)

finally:
    cam.release()
    cv2.destroyAllWindows()
