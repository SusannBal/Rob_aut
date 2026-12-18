import collections
import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "03_vision", "05_vision"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "02_robotica", "11_robot_integracion"))

import clasificador_camara as CC  # noqa: E402
from cliente_plc_sim import PlcSim  # noqa: E402
from robot_integracion import RetiroSimulado  # noqa: E402
from servidor_pc import Robot, ServidorPuente  # noqa: E402

PER = 0.02


def clasificador_falso(vistos):
    """ClasificadorCamara sin camara, con un historial de veredictos ya hecho."""
    c = object.__new__(CC.ClasificadorCamara)
    c.hist = collections.deque(maxlen=40)
    now = time.monotonic()
    for v, d, g in vistos:
        c.hist.append((now, v, d, g))
    c.verbose, c.ultimo_ang, c.ultima_info, c.ultima_lectura = False, None, None, None
    return c


class PruebasClasificador(unittest.TestCase):
    def test_negro_con_giro_y_centro(self):
        d = "V=17 std=10 tipo_punto=blanco giro=+37 centro=(333,270)"
        c = clasificador_falso([("negro", d, 37.0 + i * 0.2) for i in range(8)])
        self.assertEqual(c.clasificar(), "negro")
        self.assertAlmostEqual(c.ultimo_angulo(), 37.7, delta=1.0)
        self.assertEqual(c.ultima_info["centro_px"], [333, 270])
        self.assertEqual(c.ultima_info["V"], 17)
        self.assertEqual(c.ultima_info["votos"], [8, 8])

    def test_blanco(self):
        d = "V=241 std=4 tipo_punto=negro giro=-20 centro=(320,248)"
        c = clasificador_falso([("blanco", d, -20.0)] * 7)
        self.assertEqual(c.clasificar(), "blanco")
        self.assertAlmostEqual(c.ultimo_angulo(), -20.0, delta=0.5)

    def test_sin_consenso_es_no_seguro_y_sin_giro(self):
        c = clasificador_falso([("negro", "V=17 centro=(1,1)", 5.0)] * 3 + [("blanco", "V=240 centro=(1,1)", 5.0)] * 3)
        self.assertEqual(c.clasificar(), "nosafe")
        self.assertIsNone(c.ultimo_angulo())

    def test_sin_caja_es_no_seguro(self):
        c = clasificador_falso([("vacio", "sin punto", None)] * 8)
        self.assertEqual(c.clasificar(), "nosafe")


def montar(color, angulo, ciclico=False, actuador=None, colores=("negro",)):
    registro = []
    robot = Robot(resultado="blanco", retardo_lectura=0.1, retardo_retiro=0.2, clasificar=lambda: color, actuador=actuador)
    robot.angulo_fn = lambda: angulo
    robot.registro_fn = lambda r, plc: registro.append((r, plc))
    robot.colores_actuar = set(colores)
    srv = ServidorPuente(robot, host="127.0.0.1", puerto=0, periodo=PER, timeout_enlace=0.5)
    puerto = srv.iniciar()
    plc = PlcSim("127.0.0.1", puerto, periodo=PER)
    plc.conectar()
    plc.esperar(lambda r: r["Listo"], 2)
    return srv, plc, registro


class PruebasServidorLectura(unittest.TestCase):
    def tearDown(self):
        self.plc.desconectar()
        self.srv.detener()

    def test_negro_modo_normal_se_registra_y_dispara_el_brazo_con_el_giro(self):
        recibido = []

        class Act:
            def retirar_caja(self, cancelar, ang_caja=None):
                recibido.append(ang_caja)
                return True, "ok"
        self.srv, self.plc, reg = montar("negro", 33.0, actuador=Act())
        self.assertEqual(self.plc.leer(), "negro")
        self.assertTrue(self.plc.esperar(lambda r: r["RetiroCompleto"], 4))
        self.assertEqual(recibido, [33.0])
        self.assertEqual(reg[0][0], "negro")
        self.assertFalse(reg[0][1]["ModoCiclico"])

    def test_blanco_se_registra_y_el_brazo_no_actua(self):
        recibido = []

        class Act:
            def retirar_caja(self, cancelar, ang_caja=None):
                recibido.append(ang_caja)
                return True, "ok"
        self.srv, self.plc, reg = montar("blanco", -10.0, actuador=Act())
        self.assertEqual(self.plc.leer(), "blanco")
        self.assertFalse(self.plc.esperar(lambda r: r["RetiroCompleto"], 0.8))
        self.assertEqual(recibido, [])
        self.assertEqual(reg[0][0], "blanco")

    def test_negro_en_modo_ciclico_no_mueve_el_brazo(self):
        recibido = []

        class Act:
            def retirar_caja(self, cancelar, ang_caja=None):
                recibido.append(ang_caja)
                return True, "ok"
        self.srv, self.plc, reg = montar("negro", 5.0, actuador=Act())
        self.assertEqual(self.plc.leer(ciclico=True), "negro")
        self.assertFalse(self.plc.esperar(lambda r: r["RetiroCompleto"], 0.8))
        self.assertEqual(recibido, [])
        self.assertTrue(reg[0][1]["ModoCiclico"])

    def _lectura_con_cambio_de_modo(self, ciclico_inicial, ciclico_final):
        """CajaEnLectura con el modo inicial; el modo CAMBIA despues de que el robot leyo, antes de cerrar el apreton de manos."""
        recibido = []

        class Act:
            def retirar_caja(self, cancelar, ang_caja=None):
                recibido.append(ang_caja)
                return True, "ok"
        self.srv, self.plc, reg = montar("negro", 12.0, actuador=Act())
        self.plc.plc["ModoCiclico"] = ciclico_inicial
        self.plc.plc["CajaEnLectura"] = True
        self.assertTrue(self.plc.esperar(lambda r: r["ResNegro"], 3))
        self.plc.plc["ModoCiclico"] = ciclico_final          # el operador cambia el modo despues de la lectura
        self.plc.plc["ResultadoRecibido"] = True
        self.assertTrue(self.plc.esperar(lambda r: not r["ResNegro"], 3))
        self.plc.plc["ResultadoRecibido"] = False
        self.plc.plc["CajaEnLectura"] = False
        time.sleep(0.8)
        return recibido, reg

    def test_el_modo_vale_en_el_instante_de_la_lectura_ciclico_luego_normal(self):
        recibido, reg = self._lectura_con_cambio_de_modo(True, False)
        self.assertEqual(recibido, [], "se leyo en CICLICO: aunque despues pase a normal, el brazo no actua")
        self.assertTrue(reg[0][1]["ModoCiclico"])

    def test_el_modo_vale_en_el_instante_de_la_lectura_normal_luego_ciclico(self):
        recibido, reg = self._lectura_con_cambio_de_modo(False, True)
        self.assertEqual(recibido, [12.0], "se leyo en NORMAL: el brazo actua aunque despues pase a ciclico")
        self.assertFalse(reg[0][1]["ModoCiclico"])

    def test_no_seguro_llega_como_no_seguro(self):
        self.srv, self.plc, reg = montar("nosafe", None)
        self.assertEqual(self.plc.leer(), "nosafe")


if __name__ == "__main__":
    unittest.main(verbosity=2)
