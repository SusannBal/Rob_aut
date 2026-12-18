import collections
import time
import unittest

import numpy as np

from zona_libre import ZonaLibre


class FakeCam:
    def __init__(self):
        self.gris_hist = collections.deque(maxlen=12)

    def poner(self, img, n=6):
        for _ in range(n):
            self.gris_hist.append((time.monotonic(), img.copy()))


def escena():
    return np.full((240, 320), 80, np.uint8)


class PruebasZona(unittest.TestCase):
    def test_escena_quieta_es_libre(self):
        cam = FakeCam()
        cam.poner(escena())
        z = ZonaLibre(cam)
        self.assertTrue(z.referencia((341, 243), espera_s=0.05))
        ok, msg = z.libre(0.3, 0.05)
        self.assertTrue(ok, msg)

    def test_mano_en_el_anillo_es_intruso(self):
        cam = FakeCam()
        cam.poner(escena())
        z = ZonaLibre(cam)
        z.referencia((341, 243), espera_s=0.05)
        con_mano = escena()
        con_mano[60:120, 40:100] = 200          # mancha clara de 60x60 px (reducida) en el anillo
        cam.poner(con_mano)
        ok, msg = z.libre(0.3, 0.05)
        self.assertFalse(ok)
        self.assertIn("entro", msg)

    def test_cambio_en_el_centro_se_ignora(self):
        cam = FakeCam()
        cam.poner(escena())
        z = ZonaLibre(cam)
        z.referencia((341, 243), espera_s=0.05)
        centro = escena()
        centro[100:140, 140:190] = 200           # junto a la caja / pinza: dentro del radio interior
        cam.poner(centro)
        ok, msg = z.libre(0.3, 0.05)
        self.assertTrue(ok, msg)

    def test_sin_imagen_no_es_libre(self):
        z = ZonaLibre(FakeCam())
        self.assertFalse(z.referencia((341, 243), espera_s=0.05))
        ok, msg = z.libre(0.2, 0.05)
        self.assertFalse(ok)

    def test_imagen_vieja_no_es_libre(self):
        cam = FakeCam()
        cam.gris_hist.extend([(time.monotonic() - 5, escena())] * 6)
        z = ZonaLibre(cam)
        self.assertFalse(z.referencia((341, 243), espera_s=0.05))


if __name__ == "__main__":
    unittest.main(verbosity=1)
