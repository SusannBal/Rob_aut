# 03 · Robótica final · Proyecto Final Integrador

IMT-342 Robótica · UCB Tarija · diciembre de 2026 · Grupo VEVAS

Integración del ABB IRB 120 con la mesa de clasificación: la PC recibe del PLC S7-1200 la orden de lectura por TCP, consulta la visión ([`../04_final_vision/`](../04_final_vision/)) y, si la caja es negra, manda al IRC5 por Robot Web Services la pose de agarre corregida con la posición medida en la imagen.

| Carpeta | Contenido |
|---|---|
| `01_documentacion/` | Estado del sistema, conexiones y notas de integración |
| `03_plc_tia/` | Bloques del PLC para el enlace con la PC |
| `04_robot_abb/` | Notas del programa del robot |
| `07_bitacora/` | Bitácora de las sesiones |
| `08_respaldos/` | `red_mesa.sh`: configuración de red de la PC |
| `10_puente_tcp/` | `servidor_pc.py` y `protocolo.py`: enlace PLC–PC (trama de 4 bytes, puerto 2000) |
| `11_robot_integracion/` | Poses, cinemática de la bajada, pinza, rutas, velocidad, `levantar_vevas.py` y calibración cámara–robot |
| `13_lanzador/` | Lanzador web para arrancar el sistema |
| `15_interfaz/` | Interfaz web del clasificador (planta, PLC, brazo, cámaras y eventos) |
| `16_regalo/` | Secuencia del regalo con su panel |
| `18_laboratorio/` | Preparación del laboratorio |
| `velocidad_mas_alta/` | Parche de velocidad programable del módulo VEVAS |
| `pruebas_reales/` | Pruebas con la mesa, el PLC y el brazo reales |

## Cómo se ejecuta

```
python3 03_final_robotica/13_lanzador/lanzador.py
```

Antes, con el docente: GO del día (`crear_go.py`), evidencia C02 vigente, controlador en AUTO, `03_final_robotica/11_robot_integracion/levantar_vevas.py` y «Iniciar» en el FlexPendant. El módulo VEVAS y las herramientas de seguridad están en [`../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/`](../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/).

Las guías de `18_laboratorio` y `01_documentacion` se escribieron con la carpeta de trabajo original (`proyecto_cajas`): donde dicen `11_robot_integracion/...`, aquí es `03_final_robotica/11_robot_integracion/...`, y `05_vision/...` es `04_final_vision/05_vision/...`.
