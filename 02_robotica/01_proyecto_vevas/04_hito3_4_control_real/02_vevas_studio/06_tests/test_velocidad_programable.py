"""Velocidad PROGRAMABLE: tope del modulo al 50 % de la ficha y factor vvPcVel (0.1..1) que fija la PC y que solo puede BAJAR."""
import os
import re
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from vevas.rws_cliente import (Cliente, Falla, PCT_MIN, PCT_TOPE_MODULO, VLIM_DEG_S_DEFECTO, huella_modulo, limites_c02,  # noqa: E402
                               tiempo_movimiento)

RUTA_MOD = os.path.join(os.path.dirname(AQUI), "05_rapid", "VEVAS_RWS.mod")
TEXTO = open(RUTA_MOD, encoding="utf-8").read()


class PruebasModulo(unittest.TestCase):
    def test_el_tope_es_el_50_por_ciento_de_la_ficha(self):
        vlim, k = limites_c02(TEXTO)
        self.assertEqual(tuple(vlim), (125.0, 125.0, 125.0, 160.0, 160.0, 210.0))
        for efectiva, tope in zip(VLIM_DEG_S_DEFECTO, vlim):
            self.assertAlmostEqual(efectiva, tope * 0.1)                       # el valor por defecto del cliente = tope x 0.1 = 5 %
        ficha = (250, 250, 250, 320, 320, 420)
        for v, f in zip(vlim, ficha):
            self.assertAlmostEqual(v / f * 100, PCT_TOPE_MODULO)

    def test_cabe_en_el_limite_de_texto(self):
        self.assertLess(len(TEXTO), 4800)

    def test_el_valor_por_defecto_equivale_al_5_por_ciento(self):
        m = re.search(r"PERS num vvPcVel := ([\d.]+);", TEXTO)
        self.assertIsNotNone(m)
        self.assertAlmostEqual(float(m.group(1)) * PCT_TOPE_MODULO, PCT_MIN)         # sin que la PC escriba nada, sigue al 5 %

    def test_el_rapid_recorta_el_factor_a_0_1_1(self):
        self.assertIn("vvPcVel >= 0.1 AND vvPcVel <= 1", TEXTO)                       # fuera de rango -> queda en 0.1
        self.assertIn("VAR num f := 0.1;", TEXTO)

    def test_la_huella_no_depende_del_valor_actual_del_factor(self):
        otro = TEXTO.replace("PERS num vvPcVel := 0.1;", "PERS num vvPcVel := 0.7;")
        self.assertEqual(huella_modulo(TEXTO), huella_modulo(otro))

    def test_tiempo_con_el_factor(self):
        dq = [30, 0, 0, 0, 0, 0]
        vlim, _ = limites_c02(TEXTO)
        t_tope = tiempo_movimiento(dq, [0] * 6, vlim)
        t_5 = tiempo_movimiento(dq, [0] * 6, VLIM_DEG_S_DEFECTO)
        self.assertAlmostEqual(t_5 / t_tope, 10.0, places=1)


class ClienteFalso(Cliente):
    """Cliente sin red: guarda lo que se escribe y lo devuelve al leer."""
    def __init__(self):
        self.pers = {"vvPcVel": 0.1}
        self.escrituras = []

    def mantener_rmmp(self):
        pass

    def _pedir(self, metodo, ruta, datos=None, params=None, cancelar=None, antes_de_enviar=None):
        nombre = ruta.rsplit("/", 1)[-1]
        self.pers[nombre] = float(datos["value"])
        self.escrituras.append((nombre, datos["value"]))
        return 204, ""

    def _num(self, nombre):
        return self.pers[nombre]


class PruebasSetter(unittest.TestCase):
    def test_programa_la_velocidad_y_la_lee_de_vuelta(self):
        c = ClienteFalso()
        self.assertEqual(c.fijar_velocidad_pct(25), 25.0)
        self.assertEqual(c.escrituras[-1], ("vvPcVel", "0.5"))
        self.assertAlmostEqual(c.velocidad_pct(), 25.0)

    def test_rechaza_fuera_de_rango(self):
        c = ClienteFalso()
        for pct in (0, 4.9, 50.1, 100):
            with self.assertRaises(Falla):
                c.fijar_velocidad_pct(pct)
        self.assertEqual(c.escrituras, [])

    def test_respeta_el_tope_del_go(self):
        c = ClienteFalso()
        with self.assertRaises(Falla):
            c.fijar_velocidad_pct(40, tope_go_pct=35)
        self.assertEqual(c.fijar_velocidad_pct(35, tope_go_pct=35), 35.0)

    def test_solo_se_pueden_escribir_los_simbolos_permitidos(self):
        c = ClienteFalso()
        with self.assertRaises(Falla):
            c._escribir("vLim", "1")
        c._escribir("vvPcVel", "0.3")


if __name__ == "__main__":
    unittest.main()
