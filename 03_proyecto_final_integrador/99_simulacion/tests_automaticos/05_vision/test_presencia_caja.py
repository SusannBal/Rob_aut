"""Pruebas de PresenciaCaja SIN camara: imagenes sinteticas y (si existen) fotos reales de capturas_robot."""
import collections
import glob
import json
import os
import tempfile
import time
import unittest

import cv2
import numpy as np

import presencia_caja as P

CENTRO = (340, 245)
AQUI = os.path.dirname(os.path.abspath(__file__))
CAPT = os.path.join(AQUI, "..", "..", "02_robotica", "11_robot_integracion", "capturas_robot")


def _bgr_hsv(h, s, v):
    return tuple(int(x) for x in cv2.cvtColor(np.uint8([[[h, s, v]]]), cv2.COLOR_HSV2BGR)[0, 0])


def escena(caja=None, dedos=True, cuerpo=True, centro=CENTRO, lado=88, ruido=4, semilla=0, dedos_en_centro=False):
    """Banda de madera + (opcional) caja 'negra'/'blanca' + dedos azules a los lados + cuerpo blanco de la pinza a la derecha."""
    rng = np.random.RandomState(semilla)
    im = np.zeros((480, 640, 3), np.uint8)
    im[:] = _bgr_hsv(24, 150, 200)
    cx, cy = centro
    h = lado // 2
    if caja == "negra":
        im[cy - h:cy + h, cx - h:cx + h] = (14, 14, 14)
        cv2.circle(im, centro, 4, (255, 255, 255), -1)
    elif caja == "blanca":
        im[cy - h:cy + h, cx - h:cx + h] = (235, 235, 235)
        cv2.circle(im, centro, 4, (10, 10, 10), -1)
    if dedos:
        azul = _bgr_hsv(108, 220, 220)
        im[cy - h - 10:cy - h + 8, cx - 40:cx + 40] = azul
        im[cy + h - 8:cy + h + 10, cx - 40:cx + 40] = azul
    if dedos_en_centro:
        im[cy - 30:cy + 30, cx - 30:cx + 30] = _bgr_hsv(108, 220, 220)
    if cuerpo:
        im[cy - 60:cy + 60, cx + h + 6:cx + h + 120] = (240, 240, 240)
    im = np.clip(im.astype(np.int16) + rng.randint(-ruido, ruido + 1, im.shape), 0, 255).astype(np.uint8)
    return im


class FakeCam:
    def __init__(self, lado=88.0):
        self.bgr_hist = collections.deque(maxlen=6)
        self.hist = collections.deque(maxlen=40)
        self.lado = lado

    def poner(self, img, n=5, edad=0.0):
        for i in range(n):
            self.bgr_hist.append((time.monotonic() - edad, img.copy()))

    def veredicto(self, v, centro=CENTRO, n=8, detalle=None):
        for _ in range(n):
            d = detalle if detalle is not None else (f"V=17 std=12 tipo_punto=blanco giro=+5 centro=({centro[0]},{centro[1]})" if v != "vacio" else "sin punto")
            self.hist.append((time.monotonic(), v, d, 5.0 if v != "vacio" else None))


def presencia(cam):
    return P.PresenciaCaja(cam, balancear=False)


class PruebasHover(unittest.TestCase):
    def test_caja_negra_con_pinza_hay(self):
        c = FakeCam(); c.poner(escena("negra"))
        ok, m = presencia(c).en_hover(CENTRO)
        self.assertTrue(ok, m)

    def test_caja_blanca_con_pinza_hay(self):
        c = FakeCam(); c.poner(escena("blanca"))
        ok, m = presencia(c).en_hover(CENTRO)
        self.assertTrue(ok, m)

    def test_sin_caja_ve_la_banda(self):
        c = FakeCam(); c.poner(escena(None))
        ok, m = presencia(c).en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA", m)

    def test_sin_caja_con_pinza_sin_dedos_ni_cuerpo(self):
        c = FakeCam(); c.poner(escena(None, dedos=False, cuerpo=False))
        self.assertFalse(presencia(c).abajo(CENTRO)[0])

    def test_dedos_tapan_el_centro_es_duda(self):
        c = FakeCam(); c.poner(escena("negra", dedos_en_centro=True))
        ok, m = presencia(c).en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("dedos", m)

    def test_abajo_igual_que_hover(self):
        c = FakeCam(); c.poner(escena("negra"))
        p = presencia(c)
        self.assertTrue(p.abajo(CENTRO)[0])
        c.bgr_hist.clear()
        c.poner(escena(None))
        self.assertFalse(p.abajo(CENTRO)[0])

    def test_sin_imagen_no_hay(self):
        ok, m = presencia(FakeCam()).en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("sin imagen", m)

    def test_imagen_vieja_no_hay(self):
        c = FakeCam(); c.poner(escena("negra"), edad=5.0)
        self.assertFalse(presencia(c).en_hover(CENTRO)[0])

    def test_pocos_cuadros_no_hay(self):
        c = FakeCam(); c.poner(escena("negra"), n=2)
        self.assertFalse(presencia(c).en_hover(CENTRO)[0])

    def test_un_cuadro_malo_de_cinco_se_tolera_dos_no(self):
        c = FakeCam(); c.poner(escena("negra", semilla=1), n=4); c.poner(escena(None), n=1)
        self.assertTrue(presencia(c).en_hover(CENTRO)[0])          # 4/5 = 0.8
        c2 = FakeCam(); c2.poner(escena("negra"), n=3); c2.poner(escena(None), n=2)
        self.assertFalse(presencia(c2).en_hover(CENTRO)[0])        # 3/5

    def test_centro_fuera_de_imagen(self):
        c = FakeCam(); c.poner(escena("negra"))
        self.assertFalse(presencia(c).en_hover((-100, -100))[0])

    def test_color_esperado(self):
        c = FakeCam(); c.poner(escena("negra"))
        p = presencia(c)
        self.assertTrue(p.en_hover(CENTRO, color="negro")[0])
        self.assertFalse(p.en_hover(CENTRO, color="blanco")[0])

    def test_nucleo_gris_intermedio_es_duda(self):
        im = escena(None)
        cv2.rectangle(im, (300, 205), (380, 285), (120, 120, 120), -1)    # tapa gris: ni negra ni blanca ni banda
        c = FakeCam(); c.poner(im)
        self.assertFalse(presencia(c).en_hover(CENTRO)[0])


class PruebasReferencia(unittest.TestCase):
    def test_referencia_y_caja_retirada(self):
        c = FakeCam(); c.poner(escena("blanca"))
        p = presencia(c)
        self.assertTrue(p.referencia_hover(CENTRO))
        self.assertTrue(p.en_hover(CENTRO)[0])
        c.bgr_hist.clear()
        c.poner(escena(None, cuerpo=True))
        self.assertFalse(p.en_hover(CENTRO)[0])

    def test_referencia_detecta_cambio_de_color_de_la_caja(self):
        c = FakeCam(); c.poner(escena("negra"))
        p = presencia(c)
        self.assertTrue(p.referencia_hover(CENTRO))
        c.bgr_hist.clear()
        c.poner(escena("blanca"))              # otra caja (o la pinza blanca) en el centro
        ok, m = p.en_hover(CENTRO)
        self.assertFalse(ok)
        self.assertIn("referencia", m)

    def test_referencia_sin_caja_no_se_guarda(self):
        c = FakeCam(); c.poner(escena(None))
        p = presencia(c)
        self.assertFalse(p.referencia_hover(CENTRO))
        self.assertIsNone(p.ref)

    def test_referencia_de_otro_sitio_se_ignora(self):
        c = FakeCam(); c.poner(escena("negra"))
        p = presencia(c)
        p.referencia_hover(CENTRO)
        c.poner(escena("blanca", centro=(200, 200)))
        self.assertTrue(p.en_hover((200, 200))[0])


class PruebasReposo(unittest.TestCase):
    def test_caja_a_la_vista(self):
        c = FakeCam(); c.veredicto("negro")
        self.assertTrue(presencia(c).en_reposo(CENTRO)[0])

    def test_nosafe_con_punto_cuenta_como_caja_presente(self):
        c = FakeCam(); c.veredicto("nosafe")
        self.assertTrue(presencia(c).en_reposo(CENTRO)[0])

    def test_vacio_no_hay_caja(self):
        c = FakeCam(); c.veredicto("vacio")
        ok, m = presencia(c).en_reposo(CENTRO)
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA", m)

    def test_caja_en_otro_sitio(self):
        c = FakeCam(); c.veredicto("negro", centro=(150, 150))
        ok, m = presencia(c).en_reposo(CENTRO)
        self.assertFalse(ok)
        self.assertIn("lejos", m)

    def test_pocos_veredictos(self):
        c = FakeCam(); c.veredicto("negro", n=2)
        self.assertFalse(presencia(c).en_reposo(CENTRO)[0])

    def test_sin_hist(self):
        self.assertFalse(presencia(FakeCam()).en_reposo(CENTRO)[0])

    def test_color_esperado_distinto(self):
        c = FakeCam(); c.veredicto("negro")
        self.assertFalse(presencia(c).en_reposo(CENTRO, color="blanco")[0])

    def test_clasificador_ve_caja_pero_el_centro_es_banda(self):
        c = FakeCam(); c.veredicto("negro"); c.poner(escena(None))
        self.assertFalse(presencia(c).en_reposo(CENTRO)[0])

    def test_veredictos_viejos(self):
        c = FakeCam()
        for _ in range(8):
            c.hist.append((time.monotonic() - 10, "negro", "centro=(340,245)", 0.0))
        self.assertFalse(presencia(c).en_reposo(CENTRO)[0])


class PruebasCalibracion(unittest.TestCase):
    def test_sugerir_umbrales_desde_imagenes(self):
        with tempfile.TemporaryDirectory() as d:
            con, sin = [], []
            for i in range(3):
                for nombre, im, lista in (("c", escena("negra", semilla=i), con), ("s", escena(None, semilla=i), sin)):
                    r = os.path.join(d, f"{nombre}{i}.png")
                    cv2.imwrite(r, im)
                    lista.append(r)
            a, b = P.PresenciaCaja.calibrar_desde_imagenes(con, sin, CENTRO)
            txt = P.PresenciaCaja.sugerir_umbrales(a, b)
            self.assertIn("NUCLEO_MADERA_MAX", txt)
            self.assertNotIn("SIN MARGEN", txt)

    def test_sin_margen(self):
        malo = {"madera": 0.5, "oscuro": 0.0, "claro": 0.0}
        self.assertIn("SIN MARGEN", P.PresenciaCaja.sugerir_umbrales([malo], [dict(malo, madera=0.4)]))

    def test_calibrar_presencia_con_camara_simulada(self):
        c = FakeCam(); c.poner(escena("negra"))
        out = presencia(c).calibrar_presencia(CENTRO, True, n=2, espera_s=0.5)
        self.assertGreater(out["oscuro"], 0.9)
        with self.assertRaises(RuntimeError):
            presencia(FakeCam()).calibrar_presencia(CENTRO, True, n=1, espera_s=0.2)


def _borrar_caja(img, centro, radio=55):
    """Quita la caja de una foto real: lo oscuro / claro-neutro (que no sea la pinza azul) del disco -> banda amarilla."""
    im = img.copy()
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    cl = P.clases_color(im)
    disco = P._mascara_disco(im.shape[:2], centro, radio)
    quitar = disco & (cl["oscuro"] | cl["claro"]) & ~cl["azul"]
    quitar = cv2.dilate(quitar.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & disco & ~cl["azul"]
    rng = np.random.RandomState(1)
    madera = _bgr_hsv(24, 150, 200)
    relleno = np.clip(np.array(madera, np.int16) + rng.randint(-6, 7, im.shape), 0, 255).astype(np.uint8)
    im[quitar] = relleno[quitar]
    return im


@unittest.skipUnless(glob.glob(os.path.join(CAPT, "sesion_camplana_*", "muestras.jsonl")), "no hay fotos reales de capturas_robot")
class PruebasFotosReales(unittest.TestCase):
    """Fotos reales de 'agarre' (caja entre los dedos): con caja -> hay; con la caja borrada digitalmente -> no hay."""

    def muestras(self):
        out = []
        for d in sorted(glob.glob(os.path.join(CAPT, "sesion_camplana_104234")) + glob.glob(os.path.join(CAPT, "sesion_camplana_121132"))):
            with open(os.path.join(d, "muestras.jsonl")) as fh:
                for linea in fh:
                    m = json.loads(linea)
                    if m["fase"] == "agarre" and m.get("punto_px") and 300 < m["punto_px"][0] < 360:
                        out.append((os.path.join(d, m["foto"]), m["punto_px"]))
        return out

    def test_fotos_con_caja_hay_y_sin_caja_no(self):
        ms = self.muestras()
        self.assertGreaterEqual(len(ms), 6)
        for ruta, pto in ms:
            img = cv2.imread(ruta)
            c = FakeCam(); c.poner(img)
            self.assertTrue(presencia(c).abajo(pto)[0], ruta)
            c2 = FakeCam(); c2.poner(_borrar_caja(img, pto))
            ok, m = presencia(c2).abajo(pto)
            self.assertFalse(ok, f"{ruta}: {m}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
