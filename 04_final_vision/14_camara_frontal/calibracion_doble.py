import cv2
import numpy as np
import json
from pathlib import Path

base=Path("referencia_maestra")
img=cv2.imread(str(base/"negra.png"))

if img is None:
    raise SystemExit("Falta negra.png")

ventana="CAMARA 2 - CALIBRACION"
cv2.namedWindow(ventana)

def seleccionar(titulo,color,previo=None):
    puntos=[]

    def mouse(event,x,y,flags,param):
        if event==cv2.EVENT_LBUTTONDOWN and len(puntos)<4:
            puntos.append([x,y])
        elif event==cv2.EVENT_RBUTTONDOWN and puntos:
            puntos.pop()

    cv2.setMouseCallback(ventana,mouse)

    while True:
        vista=img.copy()

        if previo is not None:
            cv2.polylines(vista,[previo],True,(0,255,0),2)

        cv2.putText(vista,titulo,(10,25),0,0.6,color,2)

        for i,p in enumerate(puntos):
            cv2.circle(vista,tuple(p),4,color,-1)
            cv2.putText(vista,str(i+1),
                        (p[0]+5,p[1]-5),0,0.5,color,2)

        if len(puntos)>1:
            pts=np.array(puntos,np.int32)
            cv2.polylines(vista,[pts],len(puntos)==4,color,2)

        cv2.imshow(ventana,vista)
        k=cv2.waitKey(20)&255

        if k in (27,81,113):
            cv2.destroyAllWindows()
            raise SystemExit()

        if cv2.getWindowProperty(ventana,cv2.WND_PROP_VISIBLE)<1:
            raise SystemExit()

        if k in (82,114):
            puntos.clear()

        if k in (10,13) and len(puntos)==4:
            pts=np.array(puntos,np.int32)

            if not cv2.isContourConvex(pts) or cv2.contourArea(pts)<100:
                print("Poligono invalido")
                puntos.clear()
                continue

            if previo is not None and any(
                cv2.pointPolygonTest(previo,(float(x),float(y)),False)<0
                for x,y in pts
            ):
                print("La zona amarilla debe estar dentro de la verde")
                puntos.clear()
                continue

            return pts

trabajo=seleccionar(
    "1/2 ZONA DE TRABAJO",(0,255,0)
)

recogida=seleccionar(
    "2/2 CONTORNO CAJA NEGRA",(0,255,255),trabajo
)

cv2.destroyAllWindows()

datos={
    "resolucion":[img.shape[1],img.shape[0]],
    "zona_trabajo":trabajo.tolist(),
    "zona_recogida":recogida.tolist()
}

with open(base/"calibracion_doble.json","w") as f:
    json.dump(datos,f,indent=4)

print("\nTRABAJO:",trabajo.tolist())
print("RECOGIDA:",recogida.tolist())

fondo=cv2.imread(str(base/"vacia.png"),0)

for zona,pts in [("TRABAJO",trabajo),("RECOGIDA",recogida)]:
    mask=np.zeros(img.shape[:2],np.uint8)
    cv2.fillPoly(mask,[pts],255)

    print("\n======",zona,"======")

    for nombre in ["vacia","negra","blanca"]:
        gris=cv2.imread(str(base/(nombre+".png")),0)
        v=gris[mask>0]
        d=cv2.absdiff(gris,fondo)[mask>0]

        print("\n",nombre.upper())
        print("Brillo:",round(v.mean(),2))
        print("Contraste:",round(v.std(),2))
        print("Oscuros %:",round(100*np.mean(v<60),2))
        print("Claros %:",round(100*np.mean(v>180),2))
        print("Cambio fondo %:",round(100*np.mean(d>30),2))

vista=img.copy()
cv2.polylines(vista,[trabajo],True,(0,255,0),2)
cv2.polylines(vista,[recogida],True,(0,255,255),2)
cv2.imwrite(str(base/"zonas_calibradas.png"),vista)

print("\nCALIBRACION GUARDADA CORRECTAMENTE")
