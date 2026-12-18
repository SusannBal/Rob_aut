import cv2
import numpy as np
import json
import time
from pathlib import Path

base=Path("referencia_maestra")
dataset=Path("dataset_frontal_v1")

with open(base/"calibracion_doble.json") as f:
    config=json.load(f)

trabajo=np.array(config["zona_trabajo"],np.int32)
recogida=np.array(config["zona_recogida"],np.int32)

clases={
    "n":("negra",40),
    "b":("blanca",25),
    "v":("vacia",25),
    "d":("desplazada",30),
    "o":("obstruida",20)
}

conteo={}

for nombre,meta in clases.values():
    carpeta=dataset/nombre
    carpeta.mkdir(parents=True,exist_ok=True)
    conteo[nombre]=len(list(carpeta.glob("*.png")))

ruta="/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0"

cam=cv2.VideoCapture(ruta,cv2.CAP_V4L2)
cam.set(3,640)
cam.set(4,480)

if not cam.isOpened():
    raise SystemExit("ERROR AL ABRIR CAMARA")

ventana="CAMARA 2 - DATASET"
cv2.namedWindow(ventana)

mask=np.zeros((480,640),np.uint8)
cv2.fillPoly(mask,[recogida],255)

ultimo=0
mensaje=""
poligonos=True

try:
    while True:
        ok,frame=cam.read()

        if not ok:
            print("Error de captura")
            break

        if frame.shape[:2]!=(480,640):
            print("Resolucion incorrecta")
            break

        vista=frame.copy()

        gris=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        valores=gris[mask>0]

        if poligonos:
            cv2.polylines(vista,[trabajo],True,(0,255,0),2)
            cv2.polylines(vista,[recogida],True,(0,255,255),2)

        cv2.rectangle(vista,(0,0),(265,155),(20,20,20),-1)

        for i,(tecla,(nombre,meta)) in enumerate(clases.items()):
            color=(0,255,0) if conteo[nombre]>=meta else (255,255,255)

            texto=f"{tecla.upper()} {nombre.upper()}: {conteo[nombre]}/{meta}"

            cv2.putText(vista,texto,(8,23+i*25),
                        0,0.52,color,1)

        total=sum(conteo.values())

        cv2.putText(vista,f"TOTAL: {total}/140",
                    (8,147),0,0.55,(0,220,255),2)

        cv2.putText(vista,
                    f"Brillo: {valores.mean():.1f}",
                    (380,25),0,0.55,(0,255,255),2)

        cv2.putText(vista,
                    f"Oscuros: {100*np.mean(valores<60):.1f}%",
                    (380,50),0,0.55,(0,255,255),2)

        if time.time()-ultimo<0.7:
            cv2.putText(vista,mensaje,
                        (10,425),0,0.65,(0,255,0),2)

        cv2.putText(vista,
                    "P: POLIGONOS | Q: SALIR",
                    (10,465),0,0.55,(255,255,255),2)

        cv2.imshow(ventana,vista)
        k=cv2.waitKey(20)&255

        if k in (27,81,113):
            break

        if cv2.getWindowProperty(
                ventana,cv2.WND_PROP_VISIBLE)<1:
            break

        tecla=chr(k).lower()

        if tecla=="p":
            poligonos=not poligonos

        if tecla in clases and time.time()-ultimo>0.7:
            nombre,meta=clases[tecla]

            if conteo[nombre]>=meta:
                print("Categoria completa:",nombre)
                continue

            archivo=dataset/nombre/f"{time.time_ns()}.png"

            if cv2.imwrite(str(archivo),frame):
                conteo[nombre]+=1
                ultimo=time.time()

                mensaje=f"GUARDADA {nombre.upper()} {conteo[nombre]}"

                print(
                    mensaje,
                    f"Brillo={valores.mean():.1f}",
                    f"Oscuros={100*np.mean(valores<60):.1f}%",
                    flush=True
                )

        if all(conteo[n]>=m for n,m in clases.values()):
            print("DATASET COMPLETO")
            break

finally:
    cam.release()
    cv2.destroyAllWindows()

    print("\n===== RESUMEN =====")
    for nombre,n in conteo.items():
        print(nombre,n)

    print("TOTAL:",sum(conteo.values()))
