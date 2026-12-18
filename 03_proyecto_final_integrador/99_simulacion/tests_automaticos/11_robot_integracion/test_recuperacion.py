import json
import os
import threading
import unittest

import actuador_sobre_caja as ASC
import giro_caja as GC
import prueba_sobre_caja as P
import recuperacion as R
from test_autonomo import CAL, FakeCliente

POSES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "poses_robot.json")))["poses"]
HOVER = P.bajar_vertical(POSES["sobre_lectura"], -10.0)
ABAJO = P.bajar_vertical(HOVER, 35.0)
MEDIO_HOVER = [5.6, 23.68, -30.16, -0.01, 78.33, 0.67]        # donde quedo el brazo en la emergencia real de hoy


class PinzaFake:
    def __init__(self, cerrada=False):
        self.c, self.eventos = int(cerrada), []

    def estado(self):
        return self.c

    def abrir(self):
        self.c = 0
        self.eventos.append("abrir")

    def cerrar(self):
        self.c = 1
        self.eventos.append("cerrar")


class PruebasPlanificador(unittest.TestCase):
    def test_en_inicio_no_hace_nada(self):
        self.assertEqual(R.planificar(POSES["inicio_retraido"], POSES)["accion"], "en_inicio")

    def test_medio_camino_sin_caja_vuelve_a_inicio(self):
        p = R.planificar(MEDIO_HOVER, POSES, False, False)
        self.assertEqual(p["accion"], "volver_inicio")
        for a, b in zip(p["etapas"][-1], POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.01)

    def test_medio_camino_con_caja_negra_continua_la_recogida(self):
        self.assertEqual(R.planificar(MEDIO_HOVER, POSES, False, True)["accion"], "continuar_recogida")

    def test_con_caja_negra_pero_lejos_de_la_banda_vuelve(self):
        p = R.planificar([-45.0, -8.0, 0.0, 0.0, 75.0, 0.0], POSES, False, True)
        self.assertEqual(p["accion"], "volver_inicio")

    def test_pinza_cerrada_continua_al_destino_y_termina_en_soltar(self):
        p = R.planificar(ABAJO, POSES, True, True)
        self.assertEqual(p["accion"], "continuar_llevando")
        for a, b in zip(p["etapas"][-1], POSES["soltar_caja"]):
            self.assertAlmostEqual(a, b, delta=0.01)

    def test_abajo_sin_caja_sube_primero_al_hover(self):
        p = R.planificar(ABAJO, POSES, False, False)
        self.assertEqual(p["accion"], "volver_inicio")
        mas_alto = max(R._punta(q)[2] for q in p["etapas"][:2])
        self.assertGreater(mas_alto, R._punta(ABAJO)[2])

    def test_todos_los_pasos_son_validos(self):
        for q in (MEDIO_HOVER, ABAJO, [-45.0, -8.0, 0.0, 0.0, 75.0, 0.0], POSES["soltar_caja"], POSES["sobre_destino"]):
            for cerrada in (False, True):
                p = R.planificar(q, POSES, cerrada, False)
                self.assertEqual(p["problemas"], [], (q, cerrada))
                prev = q
                for e in p["etapas"]:
                    self.assertLessEqual(max(abs(a - b) for a, b in zip(e, prev)), P.PASO_MAX + 1e-6)
                    prev = e


class PruebasActuador(unittest.TestCase):
    def setUp(self):
        self._c = GC.cargar
        GC.cargar = lambda: dict(CAL)

    def tearDown(self):
        GC.cargar = self._c

    def montar(self, q, cerrada=False):
        cli = FakeCliente(q=q)
        pz = PinzaFake(cerrada)
        act = ASC.ActuadorTransporte(cli, POSES, dry_run=False, pinza=pz, permiso=lambda p: True, pausa_abajo_s=0, espera_antes_volver_s=0, eco=lambda *_: None)
        return act, cli, pz

    def test_recuperar_sin_caja_vuelve_a_la_pose_inicial(self):
        act, cli, pz = self.montar(MEDIO_HOVER)
        ok, msg = act.recuperar(threading.Event(), caja_negra=False)
        self.assertTrue(ok, msg)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.1)
        self.assertEqual(pz.eventos, ["abrir"])

    def test_recuperar_con_caja_negra_reanuda_la_recogida_y_termina_en_reposo(self):
        act, cli, pz = self.montar(MEDIO_HOVER)
        ok, msg = act.recuperar(threading.Event(), caja_negra=True, ang_caja=0.0, centro_px=(341, 243))
        self.assertTrue(ok, msg)
        self.assertEqual(pz.eventos.count("cerrar"), 1)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_recuperar_con_caja_agarrada_la_lleva_la_suelta_y_vuelve(self):
        act, cli, pz = self.montar(ABAJO, cerrada=True)
        ok, msg = act.recuperar(threading.Event(), caja_negra=False)
        self.assertTrue(ok, msg)
        self.assertEqual(pz.eventos, ["abrir"])                       # la suelta una sola vez, en el destino
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_recuperar_respeta_el_sistema_desarmado(self):
        import sys
        import control_ciclo as CTRL
        act, cli, pz = self.montar(MEDIO_HOVER)
        act.control = CTRL.Control("demo")
        act.control.desarmar()
        ok, msg = act.recuperar(threading.Event())
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
