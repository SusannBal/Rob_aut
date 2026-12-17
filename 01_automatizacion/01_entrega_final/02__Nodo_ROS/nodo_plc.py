#!/usr/bin/env python3
"""Nodo ROS 2 que comunica el PLC de la mesa con los nodos del robot.

Publica  (PLC -> robot), std_msgs/Bool:
    /plc/caja_en_lectura  /plc/modo_ciclico  /plc/resultado_recibido
    /plc/emergencia       /plc/enlace_ok
Escucha  (robot -> PLC):
    /robot/listo            Bool    publicar al menos 2 veces por segundo
    /robot/fuera_de_zona    Bool    publicar al menos 2 veces por segundo
    /robot/resultado        String  "negro", "blanco" o "no_seguro"
    /robot/retiro_completo  Bool    TRUE al terminar de retirar la caja negra

Este nodo NO mueve el robot: solo transporta señales.
Uso:  python3 nodo_plc.py --ros-args -p ip_plc:=<IP del PLC>
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String

from puente import Handshake, ServidorPLC

TOPICOS_PLC = {
    "PLC_CajaEnLectura": "/plc/caja_en_lectura",
    "PLC_ModoCiclico": "/plc/modo_ciclico",
    "PLC_ResultadoRecibido": "/plc/resultado_recibido",
    "PLC_Emergencia": "/plc/emergencia",
}


class NodoPLC(Node):
    def __init__(self):
        super().__init__("nodo_plc")
        puerto = self.declare_parameter("puerto", 2000).value
        ip_plc = self.declare_parameter("ip_plc", "").value or None
        self.hs = Handshake()
        self.servidor = ServidorPLC(
            self.hs, puerto=puerto, ip_plc=ip_plc,
            registro=lambda texto: self.get_logger().info(texto))

        self.salidas = {s: self.create_publisher(Bool, t, 10)
                        for s, t in TOPICOS_PLC.items()}
        self.pub_enlace = self.create_publisher(Bool, "/plc/enlace_ok", 10)

        self.create_subscription(
            Bool, "/robot/listo",
            lambda m: self.hs.fijar_estado("RB_Listo", m.data), 10)
        self.create_subscription(
            Bool, "/robot/fuera_de_zona",
            lambda m: self.hs.fijar_estado("RB_FueraDeZona", m.data), 10)
        self.create_subscription(
            Bool, "/robot/retiro_completo",
            lambda m: self.hs.fijar_retiro(m.data), 10)
        self.create_subscription(String, "/robot/resultado", self.al_resultado, 10)

        self.create_timer(0.05, self.publicar)
        self.servidor.start()

    def al_resultado(self, mensaje):
        texto = mensaje.data.strip().lower()
        if not self.hs.fijar_resultado(texto):
            self.get_logger().warning(f"Resultado ignorado: '{texto}'")

    def publicar(self):
        for senal, valor in self.hs.senales_plc().items():
            self.salidas[senal].publish(Bool(data=valor))
        self.pub_enlace.publish(Bool(data=self.servidor.conectado))


def main():
    rclpy.init()
    nodo = NodoPLC()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.servidor.detener()
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
