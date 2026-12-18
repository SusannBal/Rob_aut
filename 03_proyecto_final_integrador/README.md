# 03 · Proyecto Final Integrador · Clasificación de cajas con visión y ABB IRB 120

IMT-342 Robótica · UCB Tarija · diciembre de 2026 · Grupo VEVAS

Una cámara cenital lee cada caja en la estación de lectura de la mesa de tres cintas. La PC responde al PLC S7-1200 por TCP (NEGRO, BLANCO o RECHAZO) y, si la caja es negra, manda al ABB IRB 120 por Robot Web Services una pose de agarre corregida con la posición que midió la cámara.

## Carpetas

| Carpeta | Contenido |
|---|---|
| [`01_informe/`](01_informe/) | [Informe final del PFI](01_informe/Informe_final_PFI.pdf) (formato IEEE), su fuente LaTeX, los datos procesados (`03_datos/`) y los scripts que generan cada cifra y figura (`02_scripts/`) |
| [`02_robotica/`](02_robotica/) | Integración del brazo, enlace PLC–PC, lanzador, interfaz web, programa del PLC, módulo RAPID, secuencia del regalo y parche de velocidad. Incluye sus [pruebas reales](02_robotica/pruebas_reales/) |
| [`03_vision/`](03_vision/) | Cámara 1 cenital (punto central, tapa, giro, ArUco, color) y cámara 2 frontal (SVM). Incluye sus [pruebas reales](03_vision/pruebas_reales/) |
| [`04_defensa/`](04_defensa/) | Guías de estudio de la defensa, una por integrante |
| [`99_simulacion/`](99_simulacion/) | Herramientas, registros y pruebas automáticas **simuladas**. Se guardan como respaldo y **no se usan** para ningún dato, figura o resultado |

## Datos

Todos los resultados del informe y de los LEEME salen **solo de las pruebas reales** con la mesa, el PLC, las cámaras y el robot de los días 14 a 17 de diciembre de 2026. Las pruebas simuladas están separadas en `99_simulacion/` y no se mezclan con ellas.

## Cómo se ejecuta

```
python3 02_robotica/13_lanzador/lanzador.py
```

Antes, con el docente: GO del día (`crear_go.py` del proyecto VEVAS), evidencia C02 vigente, controlador en AUTO, `02_robotica/11_robot_integracion/levantar_vevas.py` y «Iniciar» en el FlexPendant. El módulo VEVAS (con el parche de velocidad programable y el recorrido continuo que se usaron en el PFI) y las herramientas de seguridad están en [`02_robotica/01_proyecto_vevas/04_hito3_4_control_real/`](../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/).

Las guías de `02_robotica/18_laboratorio` y `02_robotica/01_documentacion` se escribieron con la carpeta de trabajo original (`proyecto_cajas`): donde dicen `11_robot_integracion/...`, aquí es `02_robotica/11_robot_integracion/...`, y `05_vision/...` es `03_vision/05_vision/...`.

## Marcadores ArUco

IDs 3, 4 y 5 del diccionario `DICT_4X4_50`, fijos en la mesa. Vigilan que la cámara no se mueva; la referencia está en `03_vision/05_vision/referencias_aruco.json`.
