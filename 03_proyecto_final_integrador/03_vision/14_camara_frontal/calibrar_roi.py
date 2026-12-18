import cv2
import numpy as np
import json

img = cv2.imread("negra.jpg")

if img is None:
    raise SystemExit("No se encontro negra.jpg")

x,y,w,h = map(int, cv2.selectROI(
    "Selecciona la zona de la caja",
    img,
    False, False
))

cv2.destroyAllWindows()

if w == 0 or h == 0:
    raise SystemExit("Seleccion cancelada")

with open("roi_frontal.json","w") as f:
    json.dump({"x":x,"y":y,"w":w,"h":h}, f)

print("\nROI:", x,y,w,h)

for nombre in ["vacia","negra","blanca"]:
    img = cv2.imread(nombre+".jpg")
    if img is None:
        print("Falta", nombre)
        continue

    roi = img[y:y+h,x:x+w]
    gris = cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY)

    print(f"\n--- {nombre.upper()} ---")
    print("Brillo:", round(gris.mean(),2))
    print("Contraste:", round(gris.std(),2))
    print("Oscuros %:", round(100*np.mean(gris<60),2))
    print("Claros %:", round(100*np.mean(gris>180),2))
    print("Mediana:", np.median(gris))

    cv2.imwrite("roi_"+nombre+".jpg",roi)

print("\nCalibracion guardada")
