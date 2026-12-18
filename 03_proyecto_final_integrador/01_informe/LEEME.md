# 01 · Informe final del PFI

- [`Informe_final_PFI.pdf`](Informe_final_PFI.pdf): informe en formato IEEE Transactions.
- `fuente/`: LaTeX del informe (`pdflatex informe_final_pfi.tex`, dos veces) con sus figuras.
- `03_datos/`: datos procesados de las pruebas reales del 14 al 16 de diciembre de 2026.
  - `sesiones.json`: 150 lecturas de la cámara, 377 mediciones de rendimiento, 437 resúmenes del enlace con el PLC y los 7 intentos de retiro con sus consignas articulares.
  - `vision.json`: 89 fotos de calibración de color, 12 pares de calibración píxel–milímetro, ajuste del giro y SVM de la cámara 2.
  - `robot.json`, `rutas.json`, `tiempos_rutas.json`: poses, prueba C02, rutas y modelo de tiempos.
- `02_scripts/`: `parsear.py` arma `03_datos/` a partir de los registros reales; `analisis_vision.py`, `analisis_robot.py` y `figuras.py` calculan cada cifra y figura.

Los datos provienen únicamente de las pruebas reales (`../02_robotica/pruebas_reales/` y `../03_vision/pruebas_reales/`). Ningún registro de `../99_simulacion/` entra en estos datos.

Las rutas al inicio de cada script (`B`, `REPO`) apuntan a las carpetas de trabajo donde se ejecutaron; para volver a correrlos, cámbialas por `../../02_robotica` y la carpeta del proyecto VEVAS.
