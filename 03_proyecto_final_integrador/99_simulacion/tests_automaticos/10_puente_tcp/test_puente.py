import time
import unittest

import protocolo as P
from cliente_plc_sim import PlcSim
from servidor_pc import Robot, ServidorPuente

PER = 0.02


def montar(**kw):
    robot = Robot(retardo_lectura=0.1, retardo_retiro=0.2, **kw)
    srv = ServidorPuente(robot, host="127.0.0.1", puerto=0, periodo=PER, timeout_enlace=0.3)
    puerto = srv.iniciar()
    plc = PlcSim("127.0.0.1", puerto, periodo=PER)
    plc.conectar()
    plc.esperar(lambda r: r["Listo"], 2)
    return srv, plc


class Pruebas(unittest.TestCase):
    def tearDown(self):
        if hasattr(self, "plc"):
            self.plc.desconectar()
        if hasattr(self, "srv"):
            self.srv.detener()

    def test_p02_negra_se_retira(self):
        self.srv, self.plc = montar(resultado="negro")
        self.assertEqual(self.plc.leer(), "negro")
        self.assertTrue(self.plc.esperar(lambda r: r["RetiroCompleto"], 2), "debe llegar RB_RetiroCompleto")

    def test_p03_blanca_no_se_retira(self):
        self.srv, self.plc = montar(resultado="blanco")
        self.assertEqual(self.plc.leer(), "blanco")
        self.assertFalse(self.plc.esperar(lambda r: r["RetiroCompleto"], 0.6))
        self.assertTrue(self.plc.rb["FueraDeZona"])

    def test_p04_no_segura_repetida(self):
        self.srv, self.plc = montar(resultado="sec")
        self.assertEqual([self.plc.leer() for _ in range(3)], ["nosafe", "nosafe", "blanco"])

    def test_p05_ciclico_robot_no_retira(self):
        self.srv, self.plc = montar(resultado="negro")
        self.assertEqual(self.plc.leer(ciclico=True), "negro")
        self.assertFalse(self.plc.esperar(lambda r: r["RetiroCompleto"], 0.6))

    def test_p11_dos_bits_es_no_segura(self):
        self.srv, self.plc = montar(resultado="dos")
        self.assertEqual(self.plc.leer(), "nosafe")

    def test_p07_robot_no_responde(self):
        self.srv, self.plc = montar(resultado="blanco", responde=False)
        t = time.monotonic()
        self.assertEqual(self.plc.leer(t_robot=0.5), "timeout")
        self.assertGreaterEqual(time.monotonic() - t, 0.45)

    def test_p09_perdida_de_enlace_lado_plc(self):
        self.srv, self.plc = montar(resultado="blanco")
        self.assertTrue(self.plc.enlace_ok())
        self.srv.detener()
        self.srv.activo = False
        self.plc.s.close()
        time.sleep(0.6)
        self.assertFalse(self.plc.enlace_ok(0.5))

    def test_p10_pc_pierde_al_plc_baja_listo(self):
        self.srv, self.plc = montar(resultado="blanco")
        self.plc.callar = True
        self.assertTrue(self.plc.esperar(lambda r: not r["Listo"], 1.5), "RB_Listo debe caer sin latido del PLC")
        self.plc.callar = False
        self.assertTrue(self.plc.esperar(lambda r: r["Listo"], 1.5), "RB_Listo debe volver al reanudar")

    def test_p12_emergencia_aborta_lectura(self):
        self.srv, self.plc = montar(resultado="blanco")
        self.plc.plc["CajaEnLectura"] = True
        time.sleep(0.05)
        self.plc.plc["Emergencia"] = True
        time.sleep(0.4)
        r = self.plc.rb
        self.assertFalse(r["ResNegro"] or r["ResBlanco"] or r["ResNoSeguro"])
        self.assertTrue(r["FueraDeZona"])

    def test_reconexion_con_conexion_vieja_colgada(self):
        """El PLC se reinicia sin cerrar la conexión anterior: la nueva debe quedar estable."""
        self.srv, self.plc = montar(resultado="blanco")
        self.plc.callar = True                      # el PLC viejo deja de hablar pero su socket sigue abierto
        time.sleep(0.5)
        nuevo = PlcSim("127.0.0.1", self.srv.puerto, periodo=PER)
        nuevo.conectar()
        try:
            self.assertTrue(nuevo.esperar(lambda r: r["Listo"], 2))
            caidas = 0
            t = time.monotonic()
            while time.monotonic() - t < 1.0:
                if not nuevo.rb["Listo"]:
                    caidas += 1
                time.sleep(0.01)
            self.assertEqual(caidas, 0, "RB_Listo no debe parpadear por culpa de la conexión vieja")
            self.assertEqual(nuevo.leer(), "blanco")
        finally:
            nuevo.desconectar()

    def test_resultado_en_caliente(self):
        import os, tempfile
        d = tempfile.mkdtemp()
        ruta = os.path.join(d, "resultado.txt")
        open(ruta, "w").write("blanco\n")
        self.srv, self.plc = montar(resultado="blanco", archivo=ruta)
        self.assertEqual(self.plc.leer(), "blanco")
        open(ruta, "w").write("negro\n")
        time.sleep(0.8)
        self.assertEqual(self.plc.leer(), "negro")
        open(ruta, "w").write("noresponde\n")
        time.sleep(0.8)
        self.assertEqual(self.plc.leer(t_robot=0.5), "timeout")

    def test_forzar_listo_y_zona(self):
        import os, tempfile
        ruta = os.path.join(tempfile.mkdtemp(), "resultado.txt")
        open(ruta, "w").write("blanco\n")
        self.srv, self.plc = montar(resultado="blanco", archivo=ruta)
        self.assertTrue(self.plc.rb["Listo"] and self.plc.rb["FueraDeZona"])
        open(ruta, "w").write("nolisto dentro\n")
        self.assertTrue(self.plc.esperar(lambda r: not r["Listo"] and not r["FueraDeZona"], 2))
        open(ruta, "w").write("listo fuera\n")
        self.assertTrue(self.plc.esperar(lambda r: r["Listo"] and r["FueraDeZona"], 2))

    # ---- integración con el actuador del brazo (retiro de la caja negra) ----
    def test_retiro_con_actuador_ok(self):
        from robot_integracion import RetiroSimulado
        self.srv, self.plc = montar(resultado="negro", actuador=RetiroSimulado(0.4))
        self.assertEqual(self.plc.leer(), "negro")
        self.assertTrue(self.plc.esperar(lambda r: not r["FueraDeZona"], 1), "mientras retira, el brazo está en zona")
        self.assertTrue(self.plc.esperar(lambda r: r["RetiroCompleto"] and r["FueraDeZona"], 3))

    def test_retiro_con_actuador_falla_y_solo_rearmar_libera(self):
        import os, tempfile

        class Falla:
            def retirar_caja(self, cancelar):
                return False, "rechazo de prueba"
        ruta = os.path.join(tempfile.mkdtemp(), "resultado.txt")
        open(ruta, "w").write("negro\n")
        self.srv, self.plc = montar(resultado="negro", actuador=Falla(), archivo=ruta)
        self.assertEqual(self.plc.leer(), "negro")
        self.assertTrue(self.plc.esperar(lambda r: not r["Listo"] and not r["FueraDeZona"], 3))
        self.assertFalse(self.plc.rb["RetiroCompleto"])
        # reconectar NO libera la falla: el brazo puede estar a medias
        self.plc.desconectar()
        nuevo = PlcSim("127.0.0.1", self.srv.puerto, periodo=PER)
        nuevo.conectar()
        try:
            time.sleep(0.6)
            self.assertFalse(nuevo.rb["Listo"])
            open(ruta, "w").write("negro rearmar\n")
            self.assertTrue(nuevo.esperar(lambda r: r["Listo"] and r["FueraDeZona"], 3))
        finally:
            nuevo.desconectar()

    def test_emergencia_durante_el_retiro_cancela_y_marca_falla(self):
        from robot_integracion import RetiroSimulado
        act = RetiroSimulado(3.0)
        self.srv, self.plc = montar(resultado="negro", actuador=act)
        self.assertEqual(self.plc.leer(), "negro")
        t0 = time.monotonic()
        while self.srv.robot.estado != "retirando" and time.monotonic() - t0 < 3:
            time.sleep(0.02)
        self.assertEqual(self.srv.robot.estado, "retirando")
        self.plc.plc["Emergencia"] = True
        self.assertTrue(self.plc.esperar(lambda r: not r["Listo"] and not r["FueraDeZona"], 2))
        self.assertTrue(self.srv.robot._cancelar.is_set(), "la secuencia del brazo debe cancelarse")

    def test_trama_corrupta_se_descarta(self):
        d = P.Decodificador()
        buena = P.codificar(7, 0b101)
        mala = bytes([P.MAGIC, 8, 1, 0])
        self.assertEqual(d.alimentar(b"\x00" + mala + buena), [(7, 0b101)])
        self.assertGreater(d.descartados, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
