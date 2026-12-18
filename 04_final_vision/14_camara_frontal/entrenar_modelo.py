import cv2
import numpy as np
import json
import time
from pathlib import Path

base=Path("referencia_maestra")
dataset=Path("dataset_frontal_v1")
salida=Path("modelo_frontal_v1")
salida.mkdir(exist_ok=True)

clases=["negra","blanca","vacia","desplazada","obstruida"]

with open(base/"calibracion_doble.json") as f:
    config=json.load(f)

fondo=cv2.imread(str(base/"vacia.png"),0)

if fondo is None:
    raise SystemExit("Falta referencia vacia")

zonas=[]

for nombre in ["zona_trabajo","zona_recogida"]:
    pts=np.array(config[nombre],np.float32)

    destino=np.array([
        [0,0],[95,0],[95,95],[0,95]
    ],np.float32)

    matriz=cv2.getPerspectiveTransform(pts,destino)
    zonas.append(matriz)

def caracteristicas(gris):
    resultado=[]

    for matriz in zonas:
        roi=cv2.warpPerspective(gris,matriz,(96,96))
        ref=cv2.warpPerspective(fondo,matriz,(96,96))

        diferencia=cv2.absdiff(roi,ref)
        bordes=cv2.Canny(roi,50,130)

        resultado.extend([
            roi.mean()/255,
            roi.std()/255,
            np.median(roi)/255,
            np.mean(roi<60),
            np.mean(roi>180),
            diferencia.mean()/255,
            np.mean(diferencia>30),
            np.mean(bordes>0)
        ])

        for imagen in [roi,diferencia,bordes]:
            mini=cv2.resize(
                imagen,(8,8),
                interpolation=cv2.INTER_AREA
            )
            resultado.extend(mini.flatten()/255)

    return np.array(resultado,np.float32)

def entrenar(X,y):
    svm=cv2.ml.SVM_create()
    svm.setType(cv2.ml.SVM_C_SVC)
    svm.setKernel(cv2.ml.SVM_LINEAR)
    svm.setC(1.0)

    svm.setTermCriteria((
        cv2.TERM_CRITERIA_MAX_ITER |
        cv2.TERM_CRITERIA_EPS,
        5000,1e-6
    ))

    if not svm.train(X,cv2.ml.ROW_SAMPLE,y):
        raise RuntimeError("Fallo el entrenamiento")

    return svm

if __name__=="__main__":

    X=[]
    y=[]
    grupos=[]
    cantidades={}

    print("\n===== CARGANDO DATASET =====")

    for i,clase in enumerate(clases):
        fotos=sorted((dataset/clase).glob("*.png"))
        validas=[]

        for foto in fotos:
            img=cv2.imread(str(foto),0)

            if img is None or img.shape!=fondo.shape:
                print("Imagen invalida:",foto)
                continue

            validas.append(caracteristicas(img))

        n=len(validas)
        cantidades[clase]=n

        if n<5:
            raise SystemExit("Pocas muestras: "+clase)

        for j,vector in enumerate(validas):
            X.append(vector)
            y.append(i)
            grupos.append(min(4,j*5//n))

        print(clase.upper(),n)

    X=np.array(X,np.float32)
    y=np.array(y,np.int32)
    grupos=np.array(grupos)

    print("\nTOTAL:",len(X))
    print("CARACTERISTICAS:",X.shape[1])

    print("\n===== VALIDACION CRUZADA =====")

    confusion=np.zeros((5,5),dtype=int)
    exactitudes=[]

    for fold in range(5):
        train=grupos!=fold
        test=grupos==fold

        modelo=entrenar(X[train],y[train])

        _,pred=modelo.predict(X[test])
        pred=pred.flatten().astype(int)

        reales=y[test]

        acc=100*np.mean(pred==reales)
        exactitudes.append(float(acc))

        for real,p in zip(reales,pred):
            confusion[real,p]+=1

        print(f"Particion {fold+1}: {acc:.2f}%")

    global_acc=100*np.trace(confusion)/confusion.sum()

    print("\n===== MATRIZ DE CONFUSION =====")
    print("Orden: NEGRA BLANCA VACIA DESPLAZADA OBSTRUIDA")

    for nombre,fila in zip(clases,confusion):
        print(f"{nombre:12s}",fila)

    print("\n===== RESULTADOS =====")
    print(f"EXACTITUD GLOBAL: {global_acc:.2f}%")

    metricas={}

    for i,nombre in enumerate(clases):
        tp=int(confusion[i,i])
        fp=int(confusion[:,i].sum()-tp)
        fn=int(confusion[i,:].sum()-tp)

        precision=100*tp/max(tp+fp,1)
        recall=100*tp/max(tp+fn,1)
        f1=2*precision*recall/max(precision+recall,1e-9)

        metricas[nombre]={
            "precision":precision,
            "recall":recall,
            "f1":f1,
            "falsos_positivos":fp,
            "falsos_negativos":fn
        }

        print("\n",nombre.upper())
        print(f"Precision: {precision:.2f}%")
        print(f"Deteccion: {recall:.2f}%")
        print(f"F1: {f1:.2f}%")
        print("Falsos positivos:",fp)
        print("Falsos negativos:",fn)

    print("\n===== ENTRENAMIENTO FINAL =====")

    modelo=entrenar(X,y)
    modelo.save(str(salida/"modelo_svm.xml"))

    resumen={
        "fecha":time.strftime("%Y-%m-%d %H:%M:%S"),
        "clases":clases,
        "cantidad":cantidades,
        "total":len(X),
        "caracteristicas":X.shape[1],
        "exactitud_global":float(global_acc),
        "particiones":exactitudes,
        "matriz_confusion":confusion.tolist(),
        "metricas":metricas,
        "calibracion":config
    }

    with open(salida/"resultados.json","w") as f:
        json.dump(resumen,f,indent=4)

    with open(salida/"REPORTE_ENTRENAMIENTO_CAMARA2.md",
              "w",encoding="utf-8") as f:

        f.write("# Entrenamiento de cámara frontal 2\n\n")
        f.write(f"Fecha de entrenamiento: {resumen['fecha']}\n\n")
        f.write("## Objetivo\n\n")
        f.write("Reconocer cajas y condiciones de la zona de recogida ")
        f.write("desde una perspectiva frontal complementaria.\n\n")

        f.write("## Configuración\n\n")
        f.write("- Cámara GENERAL WEBCAM\n")
        f.write("- Resolución de 640 × 480 píxeles\n")
        f.write("- Clasificador SVM lineal con C=1\n")
        f.write("- Dos regiones poligonales rectificadas\n")
        f.write(f"- {X.shape[1]} características por imagen\n")
        f.write(f"- {len(X)} imágenes válidas\n\n")

        f.write("## Dataset\n\n")
        f.write("| Categoría | Fotografías |\n")
        f.write("|---|---:|\n")

        for nombre,n in cantidades.items():
            f.write(f"| {nombre} | {n} |\n")

        f.write("\n## Validación cruzada\n\n")
        f.write(f"Exactitud global de {global_acc:.2f} %.\n\n")
        f.write("| Clase | Precisión | Recall | F1 | FP | FN |\n")
        f.write("|---|---:|---:|---:|---:|---:|\n")

        for nombre,m in metricas.items():
            f.write(
                f"| {nombre} | {m['precision']:.2f}% "
                f"| {m['recall']:.2f}% | {m['f1']:.2f}% "
                f"| {m['falsos_positivos']} "
                f"| {m['falsos_negativos']} |\n"
            )

        f.write("\n## Matriz de confusión\n\n")
        f.write("| Real / Predicción | "+" | ".join(clases)+" |\n")
        f.write("|---|---:|---:|---:|---:|---:|\n")

        for nombre,fila in zip(clases,confusion):
            f.write("| "+nombre+" | "+
                    " | ".join(map(str,fila))+" |\n")

        f.write("\n## Limitaciones\n\n")
        f.write("Validación interna mediante cinco particiones ")
        f.write("consecutivas por categoría. Las imágenes pertenecen ")
        f.write("a la misma sesión de captura y pueden estar correlacionadas. ")
        f.write("Queda pendiente una prueba independiente en tiempo real. ")
        f.write("El modelo es experimental y no constituye una función ")
        f.write("de seguridad industrial ni autoriza movimientos del robot.\n")

    print("\nMODELO GUARDADO CORRECTAMENTE")
    print("REPORTE MARKDOWN GENERADO")
    print("Carpeta:",salida)
