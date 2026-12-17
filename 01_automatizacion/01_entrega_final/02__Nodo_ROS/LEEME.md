# Nodo PLC-robot (ROS 2, Python)

Servidor TCP para el PLC. Usa la misma trama de 4 bytes que `FB_Comm_PC`. No mueve el robot: solo transporta señales.

| Archivo | Contenido |
|---|---|
| `protocolo.py` | Trama: armar, validar y resincronizar |
| `puente.py` | Handshake y servidor TCP, sin ROS |
| `nodo_plc.py` | Nodo ROS 2 |
| `test_puente.py` | 8 pruebas con un PLC simulado |

## Uso en la PC Ubuntu (192.168.125.50)

```bash
python3 -m unittest -v          # pruebas, sin PLC ni ROS
source /opt/ros/jazzy/setup.bash
python3 nodo_plc.py --ros-args -p ip_plc:=192.168.125.30
```

No lo ejecutes a la vez que `servidor_pc.py`: los dos usan el puerto 2000.

## Probar sin el robot, en otras terminales

```bash
ros2 topic pub -r 5 /robot/listo std_msgs/msg/Bool "{data: true}"
ros2 topic pub -r 5 /robot/fuera_de_zona std_msgs/msg/Bool "{data: true}"
# cuando /plc/caja_en_lectura sea true:
ros2 topic pub --once /robot/resultado std_msgs/msg/String "{data: blanco}"
```

`listo` y `fuera_de_zona` caducan en 1 s. Si el nodo del robot se cae, el PLC recibe FALSE y detiene la mesa.
Con el brazo real, `fuera_de_zona` debe salir de su posición medida, nunca de un valor fijo.
