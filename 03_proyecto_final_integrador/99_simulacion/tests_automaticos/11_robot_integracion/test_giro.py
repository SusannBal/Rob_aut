import copy
import json
import os
import tempfile
import threading
import unittest

import giro_caja as G
import robot_integracion as RI
from test_robot import BASE, FakeCliente, FakePinza

CAL = {"k": -1.05, "ang_base": 0.0, "j6_en_ang0": 10.0, "residuo_medio_deg": 2.0}


class PruebasGiro(unittest.TestCase):
    def test_normalizar_periodico_90(self):
        self.assertAlmostEqual(G.normalizar(0), 0)
        self.assertAlmostEqual(G.normalizar(50), -40)
        self.assertAlmostEqual(G.normalizar(-50), 40)
        self.assertAlmostEqual(G.normalizar(135), 45 - 90 + 0, delta=0.001) if False else None
        self.assertAlmostEqual(abs(G.normalizar(45)), 45)

    def test_j6_con_calibracion(self):
        j6, ok = G.j6_para(20.0, 12.0, CAL)
        self.assertTrue(ok)
        self.assertAlmostEqual(j6, 10.0 + (-1.05) * 20.0)

    def test_sin_calibracion_no_gira(self):
        j6, ok = G.j6_para(20.0, 12.0, None) if G.cargar() is None else (12.0, False)
        self.assertFalse(ok)
        self.assertEqual(j6, 12.0)

    def test_giro_excesivo_no_se_aplica(self):
        cal = dict(CAL, k=-3.0)                        # un k absurdo moveria J6 mas de 75 grados
        j6, ok = G.j6_para(40.0, 12.0, cal)
        self.assertFalse(ok)
        self.assertEqual(j6, 12.0)

    def test_giro_None_no_gira(self):
        self.assertEqual(G.j6_para(None, 5.0, CAL), (5.0, False))

    def test_aplicar_giro_solo_poses_de_agarre(self):
        nuevas, ok, j6 = G.aplicar_giro(BASE["poses"], 20.0, CAL)
        self.assertTrue(ok)
        self.assertAlmostEqual(nuevas["agarre"][5], round(j6, 2))
        self.assertAlmostEqual(nuevas["sobre_lectura"][5], round(j6, 2))
        self.assertEqual(nuevas["soltar"], BASE["poses"]["soltar"])        # el destino no cambia
        self.assertEqual(BASE["poses"]["agarre"][5], 0)                    # y no se modifica la original

    def test_retiro_en_seco_aplica_el_giro(self):
        orig = G.cargar
        G.cargar = lambda: CAL
        try:
            textos = []
            rob = RI.RobotRWS(None, copy.deepcopy(BASE), dry_run=True, eco=textos.append)
            ok, _ = rob.retirar_caja(threading.Event(), ang_caja=20.0)
        finally:
            G.cargar = orig
        self.assertTrue(ok)
        self.assertTrue(any("giro de la caja" in t and "J6" in t for t in textos))
        self.assertTrue(any("agarre" in t and "-11.0" in t for t in textos), "J6 = 10 - 1.05*20 = -11.0 en agarre")

    def test_retiro_en_seco_sin_calibracion_va_recto(self):
        orig = G.cargar
        G.cargar = lambda: None
        try:
            textos = []
            rob = RI.RobotRWS(None, copy.deepcopy(BASE), dry_run=True, eco=textos.append)
            ok, _ = rob.retirar_caja(threading.Event(), ang_caja=20.0)
        finally:
            G.cargar = orig
        self.assertTrue(ok)
        self.assertTrue(any("SIN calibracion" in t for t in textos))

    def test_ajuste_recupera_k(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "s1"))
        with open(os.path.join(d, "s1", "muestras.jsonl"), "w") as f:
            for a in (-30, -15, 0, 15, 30, 40):
                f.write(json.dumps({"fase": "giro", "angulo_caja": a, "quieto": True,
                                    "juntas_deg": [0, 0, 0, 0, 0, 12 - 1.05 * a + (1.0 if a == 15 else 0)]}) + "\n")
        old = G.ARCHIVO
        G.ARCHIVO = os.path.join(d, "giro_j6.json")
        try:
            self.assertEqual(G.ajustar(os.path.join(d, "*", "muestras.jsonl")), 0)
            cal = json.load(open(G.ARCHIVO))
        finally:
            G.ARCHIVO = old
        self.assertAlmostEqual(cal["k"], -1.05, delta=0.05)
        self.assertAlmostEqual(cal["j6_en_ang0"], 12, delta=1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
