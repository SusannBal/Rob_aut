import cv2
import numpy as np
import time
import json
from collections import deque, Counter
from entrenar_modelo import caracteristicas, clases, config

modelo=cv2.ml.SVM_load("modelo_frontal_v1/modelo_svm.xml")

ruta="/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0"

cam=cv2.VideoCapture(ruta,cv2.CAP_V4L2)
cam.set(3,640)
cam.set(4,480)

if not cam.isOpened():
    raise SystemExit("ERROR AL ABRIR CAMARA")

trabajo=np.array(config["zona_trabajo"],np.int32)
recogida=np.array(config["zona_recogida"],np.int32)

historial=deque(maxlen=15)

colores={
    "negra":(255,180,0),
    "blanca":(255,255,255),
    "vacia":(160,160,160),
    "desplazada":(0,165,255),
    "obstruida":(0,0,255),
    "dudosa":(0,255,255)
}

ventana="VISION ARTIFICIAL - CAMARA 2"
cv2.namedWindow(ventana)

mostrar=True
anterior=time.monotonic()
fps=0
ultimo_estado=""

try:
    while True:
        ok,frame=cam.read()

        if not ok:
            print("Error de lectura")
            break

        if frame.shape[:2]!=(480,640):
            print("Resolucion incompatible")
            break

        ahora=time.monotonic()
        dt=ahora-anterior
        anterior=ahora

        if dt>0:
            fps=0.9*fps+0.1/dt

        if dt>0.5:
            historial.clear()

        gris=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)

        X=caracteristicas(gris).reshape(1,-1)

        _,resultado=modelo.predict(X)

        actual=clases[int(resultado[0,0])]

        historial.append(actual)

        candidato,votos=Counter(
            historial
        ).most_common(1)[0]

        estabilidad=100*votos/len(historial)

        if (len(historial)==15 and votos>=12
                and actual==candidato):
            estado=candidato
        else:
            estado="dudosa"

        color=colores[estado]

        if estado!=ultimo_estado:
            print(
                time.strftime("%H:%M:%S"),
                estado.upper(),
                f"Estabilidad: {estabilidad:.1f}%",
                flush=True
            )
            ultimo_estado=estado

        vista=frame.copy()

        if mostrar:
            cv2.polylines(
                vista,[trabajo],True,(0,255,0),2
            )
            cv2.polylines(
                vista,[recogida],True,color,2
            )

        panel=np.full((480,320,3),22,np.uint8)

        def texto(t,y,c=(230,230,230),s=0.55):
            cv2.putText(
                panel,t,(15,y),0,s,c,1,cv2.LINE_AA
            )

        texto("CAMARA 2 - FRONTAL",30,(255,200,60),0.7)

        texto("CLASIFICACION",75)
        texto(estado.upper(),110,color,0.9)

        texto("Lectura instantanea:",150)
        texto(actual.upper(),178,colores[actual],0.7)

        texto(f"Estabilidad: {estabilidad:.1f}%",220)

        cv2.rectangle(
            panel,(15,235),(300,250),(60,60,60),-1
        )

        cv2.rectangle(
            panel,(15,235),
            (15+int(285*estabilidad/100),250),
            color,-1
        )

        texto(f"Votos: {votos}/{len(historial)}",280)
        texto(f"FPS: {fps:.1f}",310)

        texto("MODELO SVM V1",350,(255,200,60))
        texto("SOLO OBSERVACION",375,(0,180,255))

        texto("P - Mostrar zonas",410)
        texto("R - Reiniciar historial",435)
        texto("Q - Salir",460)

        pantalla=np.hstack((vista,panel))

        cv2.imshow(ventana,pantalla)

        k=cv2.waitKey(1)&255

        if k in (27,81,113):
            break

        if k in (80,112):
            mostrar=not mostrar

        if k in (82,114):
            historial.clear()

        if cv2.getWindowProperty(
                ventana,cv2.WND_PROP_VISIBLE)<1:
            break

finally:
    cam.release()
    cv2.destroyAllWindows()
