import json
import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "02_robotica", "10_puente_tcp"))
import actuador_sobre_caja as ASC  # noqa: E402
import giro_caja as GC  # noqa: E402

POSES = {"sobre_lectura": [11.61, 40.3, -46.63, -0.09, 75.03, 5.8], "inicio_retraido": [11.61, -5.54, -46.63, -0.1, 75.39, -33.63]}
CAL = {"k": 1.04, "ang_base": 0.0, "j6_en_ang0": 6.3, "residuo_medio_deg": 2.7}


class FakeCliente:
    def __init__(self, q=None, falla_en=None):
        self.q = list(q or POSES["inicio_retraido"])
        self.enviados, self.falla_en = [], falla_en

    def joints_deg(self):
        return list(self.q)

    def enviar_objetivo(self, q, cancelar=None, **kw):
        self.enviados.append(list(q))
        if self.falla_en is not None and len(self.enviados) == self.falla_en:
            return False, -2, "rechazo de prueba"
        self.q = list(q)
        return True, 2, "llego"


class Base(unittest.TestCase):
    def setUp(self):
        self._cargar = GC.cargar
        GC.cargar = lambda: dict(CAL)

    def tearDown(self):
        GC.cargar = self._cargar


class PruebasActuador(Base):
    def test_seco_ok_con_giro(self):
        textos = []
        a = ASC.ActuadorSobreCaja(None, POSES, dry_run=True, eco=textos.append)
        ok, msg = a.retirar_caja(threading.Event(), ang_caja=37.0)
        self.assertTrue(ok, msg)
        self.assertTrue(any("J6 = 44.8" in t for t in textos), "J6 = 6.3 + 1.04*37 = 44.8")
        self.assertTrue(any("cerrara la pinza" in t for t in textos))

    def test_sin_giro_no_se_mueve(self):
        cli = FakeCliente()
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False).retirar_caja(threading.Event(), ang_caja=None)
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [])

    def test_giro_sin_calibracion_no_se_mueve(self):
        GC.cargar = lambda: None
        cli = FakeCliente()
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False).retirar_caja(threading.Event(), ang_caja=30.0)
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [])
        self.assertIn("calibracion", msg)

    def test_caja_recta_sin_calibracion_si_se_mueve(self):
        GC.cargar = lambda: None
        cli = FakeCliente()
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False, pausa_abajo_s=0).retirar_caja(threading.Event(), ang_caja=1.0)
        self.assertTrue(ok, msg)

    def test_brazo_fuera_de_reposo_no_se_mueve(self):
        cli = FakeCliente(q=[11.61, 40.3, -46.63, -0.09, 75.03, 5.8])      # ya esta en sobre_lectura
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False).retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [])
        self.assertIn("reposo", msg)

    def test_real_envia_todo_y_vuelve(self):
        cli = FakeCliente()
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False, pausa_abajo_s=0).retirar_caja(threading.Event(), ang_caja=20.0)
        self.assertTrue(ok, msg)
        self.assertEqual(len(cli.enviados), 6)
        self.assertAlmostEqual(cli.enviados[1][5], 6.3 + 1.04 * 20, delta=0.2)            # J6 alineado en el hover
        for a, b in zip(cli.enviados[-1], POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.2)                                      # termina en reposo

    def test_falla_una_orden_se_detiene_sin_reintentar(self):
        cli = FakeCliente(falla_en=3)
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False, pausa_abajo_s=0).retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)
        self.assertEqual(len(cli.enviados), 3)

    def test_cancelar_detiene_entre_ordenes(self):
        cli = FakeCliente()
        ev = threading.Event()
        orig = cli.enviar_objetivo

        def enviar(q, cancelar=None, **kw):
            r = orig(q, cancelar=cancelar, **kw)
            if len(cli.enviados) == 2:
                ev.set()
            return r
        cli.enviar_objetivo = enviar
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False, pausa_abajo_s=0).retirar_caja(ev, ang_caja=0.0)
        self.assertFalse(ok)
        self.assertEqual(len(cli.enviados), 2)

    def test_tope_de_bajada_por_el_piston(self):
        with self.assertRaises(ValueError):
            ASC.ActuadorSobreCaja(None, POSES, bajar_mm=55)                  # el tope es 50 mm (era 35 hasta el 2026-12-16)
        ASC.ActuadorSobreCaja(None, POSES, bajar_mm=50)                      # 50 mm, validado en el robot real, si se acepta


class PruebaIntegracionServidor(Base):
    def test_la_vision_dispara_el_recorrido_con_el_giro(self):
        import protocolo as P  # noqa: F401
        from servidor_pc import Robot, ServidorPuente
        from cliente_plc_sim import PlcSim
        textos = []
        act = ASC.ActuadorSobreCaja(None, POSES, dry_run=True, eco=textos.append)
        robot = Robot(resultado="negro", retardo_lectura=0.1, retardo_retiro=0.2, actuador=act)
        robot.angulo_fn = lambda: 22.0
        srv = ServidorPuente(robot, host="127.0.0.1", puerto=0, periodo=0.02, timeout_enlace=0.5)
        puerto = srv.iniciar()
        plc = PlcSim("127.0.0.1", puerto, periodo=0.02)
        plc.conectar()
        try:
            plc.esperar(lambda r: r["Listo"], 2)
            self.assertEqual(plc.leer(), "negro")
            self.assertTrue(plc.esperar(lambda r: r["RetiroCompleto"], 5), "el ciclo debe terminar con RetiroCompleto")
            self.assertTrue(any("giro 22" in t or "+22" in t for t in textos))
        finally:
            plc.desconectar()
            srv.detener()


if __name__ == "__main__":
    unittest.main(verbosity=2)
