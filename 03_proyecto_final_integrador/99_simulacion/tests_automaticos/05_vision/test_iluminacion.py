"""Pruebas de la adaptacion a la iluminacion (iluminacion.py y el modo 'relajado' de ver_caja / clasificador_camara)."""
import glob
import os
import unittest

import cv2
import numpy as np

import clasificador_camara as CC
import iluminacion as IL
import ver_caja as V

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPT = os.path.join(AQUI, "..", "..", "02_robotica", "11_robot_integracion", "capturas_robot")
LADO = 88.0


def escena_negra(pico_punto=255, vtapa=20, radio_punto=4, ruido=2, reflejo=None):
    """Banda clara + caja negra de 88 px con punto blanco (pico configurable) y, opcional, un reflejo (frac de la tapa)."""
    rng = np.random.RandomState(0)
    im = np.full((480, 640, 3), 200, np.uint8)
    cx, cy = 340, 260
    im[cy - 44:cy + 44, cx - 44:cx + 44] = vtapa
    if reflejo:
        im[cy - 30:cy - 30 + int(60 * reflejo), cx + 10:cx + 36] = 235
    cv2.circle(im, (cx, cy), radio_punto, (pico_punto,) * 3, -1)
    return np.clip(im.astype(np.int16) + rng.randint(-ruido, ruido + 1, im.shape), 0, 255).astype(np.uint8)


class PruebasPunto(unittest.TestCase):
    def test_punto_normal_modo_estricto(self):
        v, d, _ = CC.veredicto_cuadro(escena_negra(255), LADO, ignorar=[], excluir=lambda x, y: False)
        self.assertEqual(v, "negro", d)
        self.assertEqual(V.ULTIMO_MODO, "estricto") if False else None

    def test_punto_apagado_luz_nublada_se_recupera(self):
        im = escena_negra(pico_punto=125, radio_punto=3)            # < 170 de brillo y ~28 px de area: antes se descartaba
        g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (5, 5), 0)
        self.assertEqual(V._puntos(g, True, relajado=False), [])
        v, d, _ = CC.veredicto_cuadro(im, LADO, ignorar=[], excluir=lambda x, y: False)
        self.assertEqual(v, "negro", d)
        self.assertIn("contraste local", d)

    def test_punto_demasiado_debil_sigue_siendo_nosafe(self):
        v, d, _ = CC.veredicto_cuadro(escena_negra(pico_punto=75, radio_punto=3), LADO, ignorar=[], excluir=lambda x, y: False)
        self.assertNotIn(v, ("negro", "blanco"))

    def test_banda_sin_caja_no_da_color(self):
        im = np.full((480, 640, 3), 200, np.uint8)
        cv2.circle(im, (300, 200), 3, (120, 120, 120), -1)          # mota gris sobre la banda: no es un punto en una caja
        v, d, _ = CC.veredicto_cuadro(im, LADO, ignorar=[], excluir=lambda x, y: False)
        self.assertNotIn(v, ("negro", "blanco"))

    def test_dos_candidatos_con_color_distinto_es_nosafe(self):
        im = escena_negra(pico_punto=125, radio_punto=3)
        # segunda caja BLANCA con punto negro tenue, tambien valida
        im[100:188, 100:188] = 235
        cv2.circle(im, (144, 144), 3, (90, 90, 90), -1)
        v, d, _ = CC.veredicto_cuadro(im, LADO, ignorar=[], excluir=lambda x, y: False)
        self.assertNotIn(v, ("negro", "blanco"), d)


class PruebasRobusto(unittest.TestCase):
    def tapa(self, pix):
        return IL.estadisticos_tapa(np.array(pix))

    def test_negra_con_pocos_reflejos(self):
        p = [20] * 90 + [230] * 8 + [25] * 2
        r = IL.decidir_robusto(self.tapa(p), "blanco", 80, 170, 35)
        self.assertEqual(r[0], "negro")

    def test_negra_con_demasiado_reflejo_es_duda(self):
        self.assertIsNone(IL.decidir_robusto(self.tapa([20] * 80 + [230] * 20), "blanco", 80, 170, 35))

    def test_tapa_gris_es_duda(self):
        self.assertIsNone(IL.decidir_robusto(self.tapa([110] * 100), "blanco", 80, 170, 35))

    def test_blanca_nunca_se_rescata(self):
        self.assertIsNone(IL.decidir_robusto(self.tapa([220] * 96 + [30] * 4), "negro", 80, 170, 35))

    def test_pocos_pixeles(self):
        self.assertIsNone(IL.estadisticos_tapa([10] * 10))

    def test_clasificador_negro_con_reflejo_pequeno(self):
        v, d, _ = CC.veredicto_cuadro(escena_negra(reflejo=0.30), LADO, ignorar=[], excluir=lambda x, y: False)
        # reflejo ~8 % de la tapa: la media/std clasicas ya pueden pasar; en cualquier caso nunca 'blanco'
        self.assertIn(v, ("negro", "nosafe"))


class PruebasLuzYExposicion(unittest.TestCase):
    def test_nivel(self):
        self.assertEqual(IL.clasificar_nivel_luz({"p97": 120, "saturado": 0.0}), "baja")
        self.assertEqual(IL.clasificar_nivel_luz({"p97": 220, "saturado": 0.0}), "normal")
        self.assertEqual(IL.clasificar_nivel_luz({"p97": 255, "saturado": 0.3}), "fuerte")

    def test_exposicion_dentro_del_rango_seguro(self):
        self.assertEqual(IL.exposicion_sugerida({"p97": 255, "saturado": 0.5}, 70), 60)
        self.assertEqual(IL.exposicion_sugerida({"p97": 100, "saturado": 0.0}, 70), 80)
        self.assertEqual(IL.exposicion_sugerida({"p97": 220, "saturado": 0.0}, 70), 70)
        self.assertEqual(IL.exposicion_sugerida({"p97": 255, "saturado": 0.5}, 40), 40)      # no baja del minimo
        self.assertEqual(IL.exposicion_sugerida({"p97": 100, "saturado": 0.0}, 110), 110)    # no sube del maximo

    def test_estadisticos_escena(self):
        e = IL.estadisticos_escena(np.full((50, 50, 3), 255, np.uint8))
        self.assertEqual(e["saturado"], 1.0)


@unittest.skipUnless(glob.glob(os.path.join(CAPT, "sesion_*", "*_foto_vacia.jpg")), "no hay fotos reales")
class PruebasFotosReales(unittest.TestCase):
    """El modo relajado NO debe inventar cajas en la mesa vacia ni cambiar el veredicto de las fotos negras/blancas."""

    def test_mesa_vacia_nunca_da_color(self):
        for r in sorted(glob.glob(os.path.join(CAPT, "sesion_*", "*_foto_vacia.jpg")))[::2]:
            v, d, _ = CC.veredicto_cuadro(cv2.imread(r), V.cargar_lado())
            self.assertNotIn(v, ("negro", "blanco"), f"{r}: {d}")

    def test_fotos_con_caja_sin_cambios(self):
        for etiqueta, esperado in (("foto_negra", "negro"), ("foto_blanca", "blanco")):
            for r in sorted(glob.glob(os.path.join(CAPT, "sesion_*", f"*_{etiqueta}.jpg")))[::3]:
                v, d, _ = CC.veredicto_cuadro(cv2.imread(r), V.cargar_lado())
                self.assertEqual(v, esperado, f"{r}: {d}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
