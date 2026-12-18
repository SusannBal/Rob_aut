# 04 · Visión final · Proyecto Final Integrador

IMT-342 Robótica · UCB Tarija · diciembre de 2026 · Grupo VEVAS

Visión artificial del clasificador de cajas. La usa la integración del brazo en [`../03_final_robotica/`](../03_final_robotica/).

| Carpeta | Contenido |
|---|---|
| `05_vision/` | Cámara 1 cenital (PS3 Eye): punto central de 4 mm, contorno de la tapa, giro, decisión de color con dos umbrales (V < 80 negro, V > 170 blanco) y votación; marcadores ArUco; configuración de cámaras (`camaras.json`) |
| `14_camara_frontal/` | Cámara 2 frontal: captura del dataset, entrenamiento de la SVM lineal (5 clases, 140 fotos), modelo (`modelo_frontal_v1/modelo_svm.xml`), calibración de zonas e inspección |
| `pruebas_reales/` | Fotos y registros de las cámaras reales sobre la mesa |

## Marcadores ArUco

IDs 3, 4 y 5 del diccionario `DICT_4X4_50`, fijos en la mesa. Vigilan que la cámara no se mueva; la referencia está en `05_vision/referencias_aruco.json`.

## Cámara 1

Foco manual, 640×480, exposición y ganancia fijas por V4L2 (`camaras.json`), balance de blancos propio por percentil 97. Escala en el plano de la tapa: 0,591 mm/px (52 mm = 88 px).
