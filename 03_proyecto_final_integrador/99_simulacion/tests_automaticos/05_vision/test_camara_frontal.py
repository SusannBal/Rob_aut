import glob
import os
import sys
import time
import unittest

import cv2

import camara_frontal as CF

DATASET = os.path.join(CF.CARPETA, "dataset_frontal_v1")


def fotos(clase, n):
    return [cv2.imread(f, 0) for f in sorted(glob.glob(os.path.join(DATASET, clase, "*.png")))[:n]]


class PruebasFrontal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cf = CF.CamaraFrontal(hilo=False)

    def nueva(self):
        c = CF.CamaraFrontal.__new__(CF.CamaraFrontal)
        c.__dict__.update(self.cf.__dict__)
        import collections
        c.hist, c.t_cuadro = collections.deque(maxlen=CF.VENTANA), None
        return c

    def test_las_caracteristicas_son_las_del_entrenamiento(self):
        os.chdir(CF.CARPETA)
        sys.path.insert(0, CF.CARPETA)
        import entrenar_modelo as EM
        img = fotos("negra", 1)[0]
        self.assertEqual(float(abs(self.cf.ext.caracteristicas(img) - EM.caracteristicas(img)).max()), 0.0)

    def test_estado_firme_negra(self):
        c = self.nueva()
        for img in fotos("negra", 15):
            c.poner_cuadro(img)
        self.assertEqual(c.estado()[0], "negra")
        self.assertTrue(c.ve_caja_negra())
        self.assertFalse(c.sin_caja())

    def test_estado_firme_vacia(self):
        c = self.nueva()
        for img in fotos("vacia", 15):
            c.poner_cuadro(img)
        self.assertTrue(c.sin_caja())
        self.assertFalse(c.ve_caja_negra())

    def test_mezcla_es_dudosa_y_no_cuenta_como_sin_caja(self):
        c = self.nueva()
        imgs = fotos("negra", 8) + fotos("vacia", 7)
        for img in imgs:
            c.poner_cuadro(img)
        self.assertEqual(c.estado()[0], "dudosa")
        self.assertFalse(c.sin_caja())                       # la duda NO aborta
        self.assertFalse(c.ve_caja_negra())

    def test_obstruida_no_cuenta_como_sin_caja(self):
        c = self.nueva()
        for img in fotos("obstruida", 15):
            c.poner_cuadro(img)
        self.assertFalse(c.sin_caja())

    def test_sin_imagen_reciente_no_aborta(self):
        c = self.nueva()
        for img in fotos("vacia", 15):
            c.poner_cuadro(img, t=time.monotonic() - 10)     # cuadros viejos
        self.assertEqual(c.estado()[0], "sin_imagen")
        self.assertFalse(c.sin_caja())
        self.assertEqual(self.nueva().estado()[0], "sin_imagen")


if __name__ == "__main__":
    unittest.main()
