import datetime
import json
import os
import tempfile
import unittest
from unittest import mock

import prueba_sobre_caja as P
import velocidad as V


class ClienteFalso:
    def __init__(self):
        self.escrito = []

    def fijar_velocidad_pct(self, pct, tope_go_pct=None):
        if tope_go_pct is not None and pct > tope_go_pct:
            raise RuntimeError(f"el GO permite hasta {tope_go_pct}")
        self.escrito.append(pct)
        return pct


def con_go(decision="GO", fecha=None, tope=35.0):
    carpeta = tempfile.mkdtemp()
    with open(os.path.join(carpeta, "GO_VEVAS.json"), "w") as f:
        json.dump({"decision": decision, "fecha": fecha or datetime.date.today().isoformat(), "velocidad_max_pct": tope}, f)
    return carpeta


class PruebasVelocidad(unittest.TestCase):
    def tearDown(self):
        P.FACTOR_VEL = 1.0

    def test_tope_del_go_de_hoy(self):
        with mock.patch.object(P, "REPO", con_go(tope=35.0)):
            self.assertEqual(V.go_tope(), 35.0)

    def test_go_de_otro_dia_o_sin_go_no_da_tope(self):
        with mock.patch.object(P, "REPO", con_go(fecha="2020-01-01")):
            self.assertIsNone(V.go_tope())
        with mock.patch.object(P, "REPO", con_go(decision="NO-GO")):
            self.assertIsNone(V.go_tope())
        with mock.patch.object(P, "REPO", tempfile.mkdtemp()):
            self.assertIsNone(V.go_tope())

    def test_fijar_respeta_el_tope_del_go(self):
        c = ClienteFalso()
        with mock.patch.object(P, "REPO", con_go(tope=35.0)):
            self.assertEqual(V.fijar(c, 30), 30)
            with self.assertRaises(RuntimeError):
                V.fijar(c, 40)
        self.assertEqual(c.escrito, [30])

    def test_sin_go_de_hoy_no_sube_de_5(self):
        c = ClienteFalso()
        with mock.patch.object(P, "REPO", tempfile.mkdtemp()):
            with self.assertRaises(RuntimeError):
                V.fijar(c, 20)
            self.assertEqual(V.fijar(c, 5), 5)                    # el minimo siempre se puede

    def test_cliente_sin_el_parche_da_un_mensaje_claro(self):
        with self.assertRaises(RuntimeError) as cm:
            V.fijar(object(), 10)
        self.assertIn("parche", str(cm.exception))

    def test_las_estimaciones_de_tiempo_siguen_la_velocidad_programada(self):
        dq = [30, 0, 0, 0, 0, 0]
        c = ClienteFalso()
        with mock.patch.object(P, "REPO", con_go(tope=50.0)):
            V.fijar(c, 5)
            t5 = P.tiempo_movimiento(dq, [0] * 6)
            V.fijar(c, 50)
            t50 = P.tiempo_movimiento(dq, [0] * 6)
        self.assertAlmostEqual(t5 / t50, 10.0, places=1)              # 50 % es 10 veces mas rapido que 5 %


if __name__ == "__main__":
    unittest.main()
