# Pruebas reales · robótica

Pruebas con la mesa, el PLC S7-1200 y el ABB IRB 120 reales (14 a 17 de diciembre de 2026). Son la única fuente de los datos del informe. En `sesiones_lanzador/`, un nombre que termina en `_plc_simulado` es una sesión con el brazo real y el PLC reemplazado por el simulador (secuencia del regalo).

| Carpeta | Archivos |
|---|---|
| `01_enlace_plc_pc/` | 6 |
| `04_brazo_ensenanza_y_calibracion/` | 1 |
| `05_seguridad_c02_go/` | 4 |
| `06_ciclos_con_brazo_real/` | 20 |
| `07_regalo/` | 2 |
| `sesiones_lanzador/` | 16 |

Las capturas, poses y trayectorias reales que usa el código no se repiten aquí. Están en [`11_robot_integracion/`](../11_robot_integracion/): las fotos de la cámara en `capturas_robot/`, las trayectorias enseñadas en `trayectorias/`, y `giro_j6.json` y `poses_registro.jsonl` en la raíz de esa carpeta.
