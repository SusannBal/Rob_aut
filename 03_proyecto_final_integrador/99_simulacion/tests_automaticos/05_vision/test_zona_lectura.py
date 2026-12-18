import time
import unittest

import clasificador_camara as CC


class ClasFalso(CC.ClasificadorCamara):
    """Sin camara: se le inyectan veredictos en el historial."""
    def __init__(self):
        import collections
        self.hist = collections.deque(maxlen=40)
        self.verbose = False
        self.ultimo_ang = self.ultima_lectura = self.ultima_info = None


class PruebasZonaLectura(unittest.TestCase):
    def _lectura(self, centro, color="negro"):
        c = ClasFalso()
        det = f"V=9 std=7 tipo_punto=blanco giro=+4 centro=({centro[0]},{centro[1]})"
        for _ in range(10):
            c.hist.append((time.monotonic(), color, det, 4.0))
        return c, c.clasificar()

    def test_caja_en_la_posicion_de_lectura_se_acepta(self):
        c, r = self._lectura((334, 251))
        self.assertEqual(r, "negro")

    def test_caja_en_una_esquina_se_rechaza(self):
        c, r = self._lectura((25, 383))
        self.assertEqual(r, "nosafe")
        self.assertIn("FUERA de la zona", c.ultima_info["detalle"])
        self.assertIsNone(c.ultimo_angulo())

    def test_blanca_fuera_tambien_se_rechaza(self):
        c, r = self._lectura((500, 100), "blanco")
        self.assertEqual(r, "nosafe")


if __name__ == "__main__":
    unittest.main()
