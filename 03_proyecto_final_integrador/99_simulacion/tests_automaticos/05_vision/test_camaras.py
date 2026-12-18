"""Pruebas de camaras.py y del soporte multi-instancia de ClasificadorCamara SIN hardware (camaras simuladas)."""
import collections
import json
import os
import tempfile
import time
import unittest
from unittest import mock

import cv2
import numpy as np

import camaras as C


def v(color, giro=None, centro=(340, 245), detalle="x"):
    return {"color": color, "giro_grados": giro, "centro_px": None if centro is None else list(centro), "detalle": detalle}


class PruebasFusion(unittest.TestCase):
    def test_secundaria_ausente_manda_la_principal(self):
        f = C.fusionar(v("negro", 7), None)
        self.assertEqual((f["color"], f["giro_grados"]), ("negro", 7))
        self.assertIn("secundaria ausente", f["fusion"])

    def test_secundaria_ausente_principal_nosafe(self):
        self.assertEqual(C.fusionar(v("nosafe"), None)["color"], "nosafe")

    def test_ambas_coinciden(self):
        f = C.fusionar(v("blanco", 10), v("blanco", 14))
        self.assertEqual(f["color"], "blanco")
        self.assertAlmostEqual(f["giro_grados"], 12, delta=0.5)
        self.assertEqual(f["centro_px"], [340, 245])           # el de la principal

    def test_colores_distintos_nosafe(self):
        f = C.fusionar(v("negro", 0), v("blanco", 0))
        self.assertEqual(f["color"], "nosafe")
        self.assertIn("discrepan", f["fusion"])

    def test_una_nosafe_es_nosafe(self):
        self.assertEqual(C.fusionar(v("negro", 0), v("nosafe"))["color"], "nosafe")
        self.assertEqual(C.fusionar(v("nosafe"), v("negro", 0))["color"], "nosafe")
        self.assertEqual(C.fusionar(v("nosafe"), v("nosafe"))["color"], "nosafe")

    def test_giro_discrepante_nosafe(self):
        f = C.fusionar(v("negro", -30), v("negro", 0))
        self.assertEqual(f["color"], "nosafe")
        self.assertIn("giro", f["fusion"])

    def test_giro_periodico_90(self):
        # +44 y -44 son casi el mismo giro de un cuadrado (periodo 90): no discrepan
        f = C.fusionar(v("negro", 44), v("negro", -44))
        self.assertEqual(f["color"], "negro")
        self.assertGreater(abs(f["giro_grados"]), 40)

    def test_offset_de_giro_de_la_segunda(self):
        f = C.fusionar(v("negro", 10), v("negro", 40), giro_offset2=-30)
        self.assertEqual(f["color"], "negro")
        self.assertAlmostEqual(f["giro_grados"], 10, delta=0.5)

    def test_un_giro_none_usa_el_otro(self):
        self.assertEqual(C.fusionar(v("negro", None), v("negro", 5))["giro_grados"], 5)
        self.assertEqual(C.fusionar(v("negro", 5), v("negro", None))["giro_grados"], 5)

    def test_centro_con_homografia(self):
        H = [[1, 0, 100], [0, 1, 0], [0, 0, 1]]            # px cam2 + 100 en x = px cam1
        ok = C.fusionar(v("negro", 0, (240, 245)), v("negro", 0, (340, 245)), homografia2=None)
        self.assertEqual(ok["color"], "negro")             # sin homografia no se compara
        bien = C.fusionar(v("negro", 0, (340, 245)), v("negro", 0, (240, 247)), homografia2=H)
        self.assertEqual(bien["color"], "negro")
        mal = C.fusionar(v("negro", 0, (340, 245)), v("negro", 0, (150, 245)), homografia2=H)
        self.assertEqual(mal["color"], "nosafe")
        self.assertIn("centro", mal["fusion"])

    def test_sin_principal(self):
        self.assertEqual(C.fusionar(None, v("negro"))["color"], "nosafe")

    def test_no_modifica_las_entradas(self):
        a, b = v("negro", 1), v("negro", 2)
        C.fusionar(a, b)
        self.assertEqual(a, v("negro", 1))


class FakeClas:
    """Imita a ClasificadorCamara sin hardware."""

    def __init__(self, cfg, dispositivo, color="negro", giro=3.0, imagen=True):
        self.nombre, self.dispositivo, self.cerrada = cfg["id"], dispositivo, False
        self.color, self.giro = color, giro
        self.mostrar = False
        self.vis = None
        self.camara_movida = False
        self.nivel_luz = "normal"
        self.ultima_info = None
        self.lado = 88.0
        self.hist = collections.deque(maxlen=5)
        self.gris_hist = collections.deque(maxlen=5)
        self.bgr_hist = collections.deque(maxlen=5)
        if imagen:
            self.bgr_hist.append((time.monotonic(), np.full((480, 640, 3), 90, np.uint8)))

    def clasificar(self):
        self.ultima_info = {"color": self.color, "giro_grados": self.giro if self.color in C.COLORES else None,
                            "centro_px": [340, 245], "detalle": "sim"}
        return self.color

    def cerrar(self):
        self.cerrada = True


def escribir_cfg(d, activa2=True, dev1="/dev/null_no", dev2="/dev/null_no2"):
    cfg = {"camaras": [
        {"id": "cam1", "nombre": "P", "dispositivo": dev1, "rol": "principal", "exposicion": 70, "ganancia": 0},
        {"id": "cam2", "nombre": "S", "dispositivo": dev2, "rol": "secundaria", "exposicion": 60, "ganancia": 0, "activa": activa2}],
        "fusion": {"tol_giro_grados": 10}}
    ruta = os.path.join(d, "camaras.json")
    json.dump(cfg, open(ruta, "w"))
    return ruta


def fabrica_con(colores, falla=()):
    creadas = {}

    def f(cfg, dev):
        if cfg["id"] in falla:
            raise RuntimeError("no abre")
        creadas[cfg["id"]] = FakeClas(cfg, dev, **colores.get(cfg["id"], {}))
        return creadas[cfg["id"]]
    f.creadas = creadas
    return f


class PruebasAbrir(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.ruta = escribir_cfg(self.d.name)

    def tearDown(self):
        self.d.cleanup()

    def test_ambas_abiertas_y_fusion(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}), verbose=False)
        self.assertEqual(sorted(cams.camaras), ["cam1", "cam2"])
        self.assertEqual(cams.clasificar(), "negro")
        self.assertIn("coinciden", cams.ultima_info["fusion"])
        self.assertEqual(set(cams.ultima_info["camaras"]), {"cam1", "cam2"})
        self.assertEqual(cams.ultimo_angulo(), 3.0)
        self.assertEqual(cams.tol_giro, 10.0)

    def test_segunda_ausente_tolerada(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}, falla=("cam2",)), verbose=False)
        self.assertEqual(list(cams.camaras), ["cam1"])
        self.assertIn("cam2", cams.errores)
        self.assertEqual(cams.clasificar(), "negro")
        self.assertIn("secundaria ausente", cams.ultima_info["fusion"])
        self.assertFalse(cams.estado()[1]["disponible"])

    def test_segunda_desactivada(self):
        ruta = escribir_cfg(self.d.name, activa2=False)
        cams = C.abrir_camaras(ruta, fabrica_con({}), verbose=False)
        self.assertEqual(list(cams.camaras), ["cam1"])
        self.assertIn("desactivada", cams.errores["cam2"])

    def test_dispositivo_inexistente_con_fabrica_real_se_tolera(self):
        # la fabrica real exige que exista /dev/videoN; aqui ninguna existe -> la principal falla y es error claro
        with self.assertRaises(RuntimeError) as cm:
            C.abrir_camaras(self.ruta, verbose=False)
        self.assertIn("PRINCIPAL", str(cm.exception))

    def test_principal_ausente_es_error_y_cierra_la_otra(self):
        f = fabrica_con({}, falla=("cam1",))
        with self.assertRaises(RuntimeError):
            C.abrir_camaras(self.ruta, f, verbose=False)
        self.assertTrue(f.creadas["cam2"].cerrada)

    def test_discrepancia_entre_camaras_nosafe(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({"cam2": {"color": "blanco"}}), verbose=False)
        self.assertEqual(cams.clasificar(), "nosafe")
        self.assertIsNone(cams.ultimo_angulo())

    def test_secundaria_nosafe_aunque_la_principal_vea_color(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({"cam2": {"color": "nosafe"}}), verbose=False)
        self.assertEqual(cams.clasificar(), "nosafe")

    def test_delegacion_en_la_principal_y_mostrar(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}), verbose=False)
        self.assertIs(cams.bgr_hist, cams.principal.bgr_hist)
        self.assertEqual(cams.lado, 88.0)
        cams.mostrar = True
        self.assertTrue(all(c.mostrar for c in cams.camaras.values()))
        with self.assertRaises(AttributeError):
            cams.no_existe

    def test_cerrar(self):
        f = fabrica_con({})
        cams = C.abrir_camaras(self.ruta, f, verbose=False)
        cams.cerrar()
        self.assertTrue(all(c.cerrada for c in f.creadas.values()))

    def test_estado_para_el_panel(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}), verbose=False)
        cams.clasificar()
        est = cams.estado()
        self.assertEqual([e["id"] for e in est], ["cam1", "cam2"])
        self.assertTrue(est[0]["disponible"])
        self.assertEqual(est[0]["ultimo_color"], "negro")


class PruebasJpeg(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.ruta = escribir_cfg(self.d.name)

    def tearDown(self):
        self.d.cleanup()

    def decodifica(self, b):
        self.assertIsInstance(b, bytes)
        im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
        self.assertIsNotNone(im)
        return im

    def test_jpeg_de_camara_con_vis(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}), verbose=False)
        cams.principal.vis = np.full((480, 640, 3), 200, np.uint8)
        im = self.decodifica(C.jpeg_anotado("cam1"))
        self.assertEqual(im.shape[:2], (480, 640))

    def test_jpeg_sin_vis_usa_el_ultimo_cuadro_y_activa_mostrar(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}), verbose=False)
        self.decodifica(cams.jpeg_anotado("cam2"))
        self.assertTrue(cams.camaras["cam2"].mostrar)

    def test_jpeg_camara_ausente_da_placeholder(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({}, falla=("cam2",)), verbose=False)
        self.decodifica(C.jpeg_anotado("cam2"))
        self.decodifica(cams.jpeg_anotado("cam9"))

    def test_jpeg_sin_imagen_todavia(self):
        cams = C.abrir_camaras(self.ruta, fabrica_con({"cam2": {"imagen": False}}), verbose=False)
        self.decodifica(cams.jpeg_anotado("cam2"))


class PruebasConfig(unittest.TestCase):
    def test_camaras_json_del_proyecto_es_valido(self):
        cfg = C.cargar_config()
        roles = [c["rol"] for c in cfg["camaras"]]
        self.assertEqual(roles.count("principal"), 1)

    def test_config_invalida(self):
        with tempfile.TemporaryDirectory() as d:
            for mal in ({"camaras": []},
                        {"camaras": [{"id": "a", "rol": "secundaria"}]},
                        {"camaras": [{"id": "a", "rol": "principal"}, {"id": "a", "rol": "secundaria"}]},
                        {"camaras": [{"id": "a", "rol": "principal"}, {"id": "b", "rol": "principal"}]}):
                r = os.path.join(d, "x.json")
                json.dump(mal, open(r, "w"))
                with self.assertRaises(ValueError):
                    C.cargar_config(r)


class FakeCap:
    """cv2.VideoCapture simulado: entrega cuadros sinteticos."""
    abiertas = []

    def __init__(self, indice, api=None):
        self.indice = indice
        FakeCap.abiertas.append(indice)

    def isOpened(self):
        return True

    def set(self, *a):
        return True

    def read(self):
        time.sleep(0.01)
        return True, np.full((480, 640, 3), 120, np.uint8)

    def release(self):
        pass


class PruebasMultiInstancia(unittest.TestCase):
    """Dos ClasificadorCamara a la vez no se pisan: dispositivo/indice, exposicion, lado, puntos fijos y referencias propios."""

    def test_dos_instancias_independientes(self):
        import clasificador_camara as CC
        FakeCap.abiertas = []
        llamadas = []
        with mock.patch.object(CC.cv2, "VideoCapture", FakeCap), \
                mock.patch.object(CC.V, "fijar", lambda e, g, d: llamadas.append((e, g, d))):
            a = CC.ClasificadorCamara(exposicion=70, ganancia=0, dispositivo="/dev/video0", verbose=False, nombre="cam1")
            b = CC.ClasificadorCamara(exposicion=50, ganancia=2, dispositivo="/dev/video4", verbose=False, nombre="cam2",
                                      lado=60, fijos=[(10, 10)], referencias=False)
            try:
                time.sleep(0.3)
                self.assertEqual(FakeCap.abiertas, [0, 4])                     # indice deducido del dispositivo
                self.assertEqual(llamadas, [(70, 0, "/dev/video0"), (50, 2, "/dev/video4")])   # exposicion por dispositivo
                self.assertEqual(b.lado, 60.0)
                self.assertNotEqual(a.lado, b.lado)
                self.assertEqual(b.fijos, [(10, 10)])
                self.assertIsNone(a.fijos)
                self.assertIs(b.referencias, False)
                self.assertIsNot(a.hist, b.hist)
                self.assertIsNot(a.bgr_hist, b.bgr_hist)
                self.assertGreater(len(a.bgr_hist), 0)
                self.assertGreater(len(b.hist), 0)
                self.assertFalse(b.camara_movida)                              # sin referencia no hay aviso de movimiento
                self.assertEqual(a.veredictos_recientes()[-1][0], "vacio")     # cuadro gris sin caja
            finally:
                a.cerrar()
                b.cerrar()

    def test_indice_explicito_manda(self):
        import clasificador_camara as CC
        FakeCap.abiertas = []
        with mock.patch.object(CC.cv2, "VideoCapture", FakeCap), mock.patch.object(CC.V, "fijar", lambda *a: None):
            c = CC.ClasificadorCamara(indice=3, dispositivo="/dev/video0", verbose=False)
            c.cerrar()
        self.assertEqual(FakeCap.abiertas, [3])


if __name__ == "__main__":
    unittest.main(verbosity=1)
