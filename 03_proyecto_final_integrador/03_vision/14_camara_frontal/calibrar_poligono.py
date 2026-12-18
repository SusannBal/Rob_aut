import cv2
import numpy as np
import json
import sys

img = cv2.imread("negra.jpg")

if img is None:
    sys.exit("ERROR: No se encontro negra.jpg")

puntos = []
ventana = "CAMARA 2 - CALIBRACION"

def click(event,x,y,flags,param):
    if event == cv2.EVENT_LBUTTONDOWN and len(puntos)<4:
        puntos.append([x,y])
    elif event == cv2.EVENT_RBUTTONDOWN and puntos:
        puntos.pop()

cv2.namedWindow(ventana)
cv2.setMouseCallback(ventana,click)

while True:
    vista = img.copy()

    for i,p in enumerate(puntos):
        cv2.circle(vista,tuple(p),4,(0,255,0),-1)
        cv2.putText(vista,str(i+1),(p[0]+6,p[1]-6),
                    0,0.5,(0,255,255),2)

    if len(puntos)>1:
        cv2.polylines(vista,[np.array(puntos,np.int32)],
                      len(puntos)==4,(0,255,0),2)

    cv2.imshow(ventana,vista)
    k=cv2.waitKey(20)&255

    if cv2.getWindowProperty(ventana,cv2.WND_PROP_VISIBLE)<1:
        cv2.destroyAllWindows()
        sys.exit()

    if k in (13,10) and len(puntos)==4:
        break

    if k in (ord('r'),ord('R')):
        puntos.clear()

    if k in (27,ord('q'),ord('Q')):
        cv2.destroyAllWindows()
        sys.exit()

cv2.destroyAllWindows()

pts=np.array(puntos,np.int32)

if not cv2.isContourConvex(pts):
    sys.exit("Poligono invalido. Repetir seleccion.")

mask=np.zeros(img.shape[:2],np.uint8)
cv2.fillPoly(mask,[pts],255)

with open("roi_poligono.json","w") as f:
    json.dump({"puntos":puntos},f,indent=4)

print("\nPUNTOS:",puntos)

for nombre in ["vacia","negra","blanca"]:
    foto=cv2.imread(nombre+".jpg")

    if foto is None:
        print("Falta",nombre)
        continue

    gris=cv2.cvtColor(foto,cv2.COLOR_BGR2GRAY)
    valores=gris[mask>0]

    print("\n---",nombre.upper(),"---")
    print("Brillo:",round(valores.mean(),2))
    print("Contraste:",round(valores.std(),2))
    print("Oscuros %:",round(100*np.mean(valores<60),2))
    print("Claros %:",round(100*np.mean(valores>180),2))
    print("Mediana:",np.median(valores))

    cv2.polylines(foto,[pts],True,(0,255,0),2)
    cv2.imwrite("poligono_"+nombre+".jpg",foto)

print("\nCALIBRACION GUARDADA")
