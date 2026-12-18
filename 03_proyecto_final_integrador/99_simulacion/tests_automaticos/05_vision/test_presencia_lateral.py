"""Pruebas de presencia_lateral.PresenciaLateral y su uso por PresenciaCaja / camaras.py, con imagenes sinteticas (sin camara)."""
import json
import os
import tempfile
import time
import unittest

import cv2
import numpy as np

import camaras as C
import presencia_caja as P
import presencia_lateral as PL
from test_presencia_caja import FakeCam, escena, CENTRO
from test_camaras import FakeClas

ROI = (220, 260, 120, 90)


def fondo(semilla=0, brillo=0):
    rng = np.random.RandomState(semilla)
    im = np.zeros((480, 640, 3), np.uint8)
    im[:] = (150, 160, 170)
    cv2.line(im, (0, 250), (640, 230), (90, 90, 90), 6)         # un tubo de fondo
    im = im.astype(np.int16) + rng.randint(-3, 4, im.shape) + brillo
    return np.clip(im, 0, 255).astype(np.uint8)


def con_caja(semilla=0, brillo=0, tapada=1.0, color=(30, 30, 30)):
    im = fondo(semilla, brillo)
    x, y, w, h = ROI
    cv2.rectangle(im, (x + 5, y + 5), (x + 5 + int((w - 10) * tapada), y + h - 5), color, -1)
    return im


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.arch = os.path.join(self.d.name, "pl.json")
        self.pl = PL.PresenciaLateral(archivo=self.arch, hilo=False)
        self.pl.set_roi_rect(*ROI)

    def tearDown(self):
        self.d.cleanup()

    def alimentar(self, f, n=6):
        self.pl.bgr_hist.clear()
        for i in range(n):
            self.pl.poner_cuadro(f(i))

    def calibrar(self, fase="reposo"):
        self.alimentar(lambda i: fondo(i))
        self.pl.calibrar_vacio(fase)
        self.alimentar(lambda i: con_caja(i))
        r = self.pl.calibrar_con_caja(fase)
        self.assertTrue(r["ok"], r)
        return r


class PruebasLateral(Base):
    def test_sin_roi(self):
        pl = PL.PresenciaLateral(archivo=os.path.join(self.d.name, "otro.json"), hilo=False)
        ok, m = pl.hay()
        self.assertFalse(ok)
        self.assertIn("ROI", m)

    def test_sin_referencia(self):
        self.alimentar(lambda i: con_caja(i))
        ok, m = self.pl.hay("reposo")
        self.assertFalse(ok)
        self.assertIn("calibrar_vacio", m)

    def test_hay_y_no_hay(self):
        self.calibrar()
        self.alimentar(lambda i: con_caja(i + 10))
        ok, m = self.pl.hay("reposo")
        self.assertTrue(ok, m)
        self.assertEqual(self.pl.estado, "HAY")
        self.alimentar(lambda i: fondo(i + 20))
        ok, m = self.pl.hay("reposo")
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA", m)
        self.assertEqual(self.pl.estado, "NO HAY")

    def test_sin_imagen_o_vieja(self):
        self.calibrar()
        self.pl.bgr_hist.clear()
        ok, m = self.pl.hay()
        self.assertFalse(ok)
        self.assertIn("sin imagen", m)
        for i in range(6):
            self.pl.bgr_hist.append((time.monotonic() - 5, con_caja(i)))
        self.assertFalse(self.pl.hay()[0])

    def test_pocos_cuadros(self):
        self.calibrar()
        self.alimentar(lambda i: con_caja(i), n=2)
        self.assertFalse(self.pl.hay()[0])

    def test_caja_parcial_es_duda(self):
        self.calibrar()
        self.alimentar(lambda i: con_caja(i, tapada=0.3))       # caja medio retirada / a un lado
        ok, m = self.pl.hay()
        self.assertFalse(ok)

    def test_cambio_de_brillo_global_se_compensa(self):
        self.calibrar()
        self.alimentar(lambda i: fondo(i, brillo=25))           # nubes / autoexposicion: todo mas claro, sin caja
        ok, m = self.pl.hay()
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA", m)                          # no es 'dudoso' ni 'hay'
        self.alimentar(lambda i: con_caja(i, brillo=25))
        self.assertTrue(self.pl.hay()[0])

    def test_movimiento_lejos_de_la_roi_no_afecta(self):
        self.calibrar()
        def f(i):
            im = fondo(i)
            cv2.rectangle(im, (450, 20), (600, 200), (20, 20, 20), -1)       # persona al fondo
            return im
        self.alimentar(f)
        ok, m = self.pl.hay()
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA", m)

    def test_un_cuadro_parpadeante_se_tolera_dos_no(self):
        self.calibrar()
        self.alimentar(lambda i: fondo(i) if i == 0 else con_caja(i), n=6)       # 5/6 = 0.83
        self.assertTrue(self.pl.hay()[0])
        self.alimentar(lambda i: fondo(i) if i < 2 else con_caja(i), n=6)        # 4/6
        self.assertFalse(self.pl.hay()[0])

    def test_estado_estable_mantiene_en_duda(self):
        self.calibrar()
        self.alimentar(lambda i: con_caja(i))
        self.pl.hay()
        self.alimentar(lambda i: con_caja(i, tapada=0.3))
        self.pl.hay()
        self.assertEqual(self.pl.estado, "HAY")                 # histeresis del panel; hay() sigue siendo estricto

    def test_fase_sin_referencia_no_usa_la_de_otra(self):
        self.calibrar("reposo")
        self.alimentar(lambda i: con_caja(i))
        ok, m = self.pl.hay("hover")
        self.assertFalse(ok)
        self.assertIn("hover", m)

    def test_calibrar_con_caja_sin_margen(self):
        self.alimentar(lambda i: fondo(i))
        self.pl.calibrar_vacio("hover")
        self.alimentar(lambda i: fondo(i + 1))                    # 'con caja' pero no hay nada distinto
        r = self.pl.calibrar_con_caja("hover")
        self.assertFalse(r["ok"])
        self.assertIn("sin margen", r["motivo"])

    def test_calibrar_sin_imagen_o_orden_incorrecto(self):
        with self.assertRaises(RuntimeError):
            self.pl.calibrar_con_caja("reposo")                    # antes de calibrar_vacio
        self.pl.bgr_hist.clear()
        with self.assertRaises(RuntimeError):
            self.pl.calibrar_vacio("reposo", espera_s=0.2)

    def test_persistencia_json_y_png(self):
        r = self.calibrar()
        self.assertTrue(os.path.exists(os.path.join(self.d.name, "presencia_lateral_ref_reposo.png")))
        d = json.load(open(self.arch))
        self.assertEqual(d["roi"][0], [220.0, 260.0])
        pl2 = PL.PresenciaLateral(archivo=self.arch, hilo=False)          # recarga
        for i in range(6):
            pl2.poner_cuadro(con_caja(i))
        self.assertTrue(pl2.hay("reposo")[0])
        self.assertAlmostEqual(pl2.fases["reposo"]["u_alto"], r["u_alto"])

    def test_roi_poligono_invalido(self):
        with self.assertRaises(ValueError):
            self.pl.set_roi([(0, 0), (1, 1)])

    def test_jpeg_anotado(self):
        self.assertTrue(self.pl.jpeg_anotado().startswith(b"\xff\xd8"))          # placeholder sin imagen
        self.calibrar()
        self.alimentar(lambda i: con_caja(i))
        b = self.pl.jpeg_anotado(fase="reposo")
        im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(im.shape[:2], (480, 640))
        verde = (im[..., 1] > 150) & (im[..., 0] < 80) & (im[..., 2] < 80)
        self.assertGreater(int(verde.sum()), 100)                               # ROI en verde = HAY
        self.alimentar(lambda i: fondo(i))
        im = cv2.imdecode(np.frombuffer(self.pl.jpeg_anotado(), np.uint8), cv2.IMREAD_COLOR)
        rojo = (im[..., 2] > 200) & (im[..., 0] < 60) & (im[..., 1] < 60)
        self.assertGreater(int(rojo.sum()), 100)                                # rojo = NO HAY


class PruebasConPresenciaCaja(Base):
    """La lateral manda, la cenital apoya."""

    def setUp(self):
        super().setUp()
        for fase in PL.FASES:
            self.calibrar(fase)
        self.cam = FakeCam()
        self.p = P.PresenciaCaja(self.cam, balancear=False, lateral=self.pl)

    def test_lateral_hay_y_cenital_confirma(self):
        self.alimentar(lambda i: con_caja(i)); self.cam.poner(escena("negra"))
        for f in (self.p.en_hover, self.p.abajo):
            ok, m = f(CENTRO)
            self.assertTrue(ok, m)
            self.assertIn("cenital confirma", m)
        self.cam.veredicto("negro")
        self.assertTrue(self.p.en_reposo(CENTRO)[0])

    def test_lateral_dice_no_hay_aunque_la_cenital_vea_caja(self):
        self.alimentar(lambda i: fondo(i)); self.cam.poner(escena("negra")); self.cam.veredicto("negro")
        for f in (self.p.en_hover, self.p.abajo, self.p.en_reposo):
            ok, m = f(CENTRO)
            self.assertFalse(ok)
            self.assertIn("lateral: NO HAY CAJA", m)

    def test_lateral_hay_pero_cenital_ve_ausencia_clara(self):
        self.alimentar(lambda i: con_caja(i)); self.cam.poner(escena(None))
        ok, m = self.p.en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("AUSENCIA", m)

    def test_lateral_hay_cenital_en_duda_no_veta(self):
        self.alimentar(lambda i: con_caja(i)); self.cam.poner(escena("negra", dedos_en_centro=True))   # pinza tapa el centro
        ok, m = self.p.en_hover(CENTRO)
        self.assertTrue(ok, m)
        self.assertIn("sin confirmar", m)

    def test_lateral_hay_cenital_sin_imagen(self):
        self.alimentar(lambda i: con_caja(i))
        ok, m = self.p.abajo(CENTRO)
        self.assertTrue(ok, m)

    def test_lateral_sin_imagen_es_false_aunque_cenital_vea_caja(self):
        self.pl.bgr_hist.clear(); self.cam.poner(escena("negra"))
        ok, m = self.p.en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("sin imagen", m)

    def test_lateral_sin_calibrar_fase_es_false(self):
        self.alimentar(lambda i: con_caja(i)); self.cam.poner(escena("negra"))
        pl2 = PL.PresenciaLateral(archivo=os.path.join(self.d.name, "n.json"), hilo=False)
        pl2.set_roi_rect(*ROI)
        pl2.bgr_hist.extend(self.pl.bgr_hist)
        p = P.PresenciaCaja(self.cam, balancear=False, lateral=pl2)
        self.assertFalse(p.en_hover(CENTRO)[0])

    def test_error_de_la_lateral_es_false(self):
        class Rota:
            def hay(self, fase):
                raise OSError("usb")
        self.cam.poner(escena("negra"))
        ok, m = P.PresenciaCaja(self.cam, balancear=False, lateral=Rota()).en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("error", m)


class PruebasCamarasConLateral(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        cfg = {"camaras": [
            {"id": "cam1", "dispositivo": "/dev/x0", "rol": "principal"},
            {"id": "lateral", "dispositivo": "/dev/x1", "rol": "presencia"}]}
        self.ruta = os.path.join(self.d.name, "c.json")
        with open(self.ruta, "w") as f:
            json.dump(cfg, f)
        self.pl = PL.PresenciaLateral(archivo=os.path.join(self.d.name, "pl.json"), hilo=False)

    def tearDown(self):
        self.d.cleanup()

    def fabrica(self, falla=False):
        def f(cfg, dev):
            if cfg["rol"] == "presencia":
                if falla:
                    raise RuntimeError("no abre")
                return self.pl
            return FakeClas(cfg, dev)
        return f

    def test_lateral_no_entra_en_la_fusion_de_color(self):
        cams = C.abrir_camaras(self.ruta, self.fabrica(), verbose=False)
        self.assertIs(cams.lateral, self.pl)
        self.assertIsNone(cams.secundaria)
        self.assertEqual(cams.clasificar(), "negro")
        self.assertIn("secundaria ausente", cams.ultima_info["fusion"])

    def test_lateral_ausente_se_tolera(self):
        cams = C.abrir_camaras(self.ruta, self.fabrica(falla=True), verbose=False)
        self.assertIsNone(cams.lateral)
        self.assertIn("lateral", cams.errores)
        self.assertEqual(cams.clasificar(), "negro")
        # sin lateral, PresenciaCaja cae a la cenital sola
        self.assertIsNone(cams.presencia_caja().lateral)

    def test_jpeg_lateral_y_estado(self):
        cams = C.abrir_camaras(self.ruta, self.fabrica(), verbose=False)
        self.assertTrue(C.jpeg_anotado("lateral").startswith(b"\xff\xd8"))
        self.pl.hay()
        est = {e["id"]: e for e in cams.estado()}
        self.assertTrue(est["lateral"]["disponible"])
        self.assertFalse(est["lateral"]["calibrada"])
        self.assertIn("estado", est["lateral"])

    def test_presencia_caja_de_camaras_usa_la_lateral(self):
        cams = C.abrir_camaras(self.ruta, self.fabrica(), verbose=False)
        p = cams.presencia_caja()
        self.assertIs(p.lateral, self.pl)
        self.assertIs(cams.presencia_caja(), p)
        ok, m = p.en_hover(CENTRO)
        self.assertFalse(ok)                                       # lateral sin ROI: falla segura

    def test_dos_presencia_es_config_invalida(self):
        with open(self.ruta, "w") as f:
            json.dump({"camaras": [{"id": "a", "rol": "principal"}, {"id": "b", "rol": "presencia"}, {"id": "c", "rol": "presencia"}]}, f)
        with self.assertRaises(ValueError):
            C.cargar_config(self.ruta)

    def test_mostrar_no_rompe_con_lateral(self):
        cams = C.abrir_camaras(self.ruta, self.fabrica(), verbose=False)
        cams.mostrar = True
        self.assertTrue(cams.principal.mostrar)


if __name__ == "__main__":
    unittest.main(verbosity=1)
