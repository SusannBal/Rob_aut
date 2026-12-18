"""Pruebas del lanzador v2 (sin hardware): configuracion, comandos por modo, requisitos y ciclo de vida del subproceso."""
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanzador as L  # noqa: E402


def cfg(**kw):
    return L.validar_config(kw)


class Config(unittest.TestCase):
    def test_defectos_y_validacion(self):
        c = cfg()
        self.assertEqual((c["modo"], c["plc"]), ("seco", "real"))
        for malo in ({"modo": "x"}, {"plc": "otro"}, {"recojo": "../../x"}, {"puerto_interfaz": 2000}, {"puerto_interfaz": 80},
                     {"velocidad": 90}, {"cam1": "si"}, {"x_sim": 0}, {"interfaz_camaras": "3"}):
            with self.assertRaises(L.ConfigInvalida, msg=str(malo)):
                cfg(**malo)

    def test_simulado_fuerza_plc_simulado(self):
        self.assertEqual(cfg(modo="simulado", plc="real")["plc"], "simulado")

    def test_claves_desconocidas_se_ignoran(self):
        self.assertNotIn("rm", cfg(rm="-rf"))


class Comandos(unittest.TestCase):
    def test_real(self):
        cmd = L.armar_comando(cfg(modo="real", cam2=True, velocidad=20))
        self.assertIn("transporte-real", cmd)
        self.assertEqual(cmd[cmd.index("--pinza") + 1], "real")
        self.assertIn("--camara-frontal", cmd)
        self.assertEqual(cmd[cmd.index("--velocidad") + 1], "20")
        self.assertEqual(cmd[cmd.index("--host") + 1], L.IP_PC)
        self.assertIn("--interfaz", cmd)
        self.assertNotIn("AUTORIZO", " ".join(cmd))

    def test_seco_no_mueve_y_sin_velocidad(self):
        cmd = L.armar_comando(cfg(modo="seco", velocidad=30))
        self.assertIn("transporte-seco", cmd)
        self.assertEqual(cmd[cmd.index("--pinza") + 1], "seco")
        self.assertNotIn("--velocidad", cmd)

    def test_seco_plc_simulado_sin_camara(self):
        cmd = L.armar_comando(cfg(modo="seco", plc="simulado", cam1=False))
        self.assertTrue(cmd[2].endswith("lanzar_par.py"))
        self.assertIn("--clasificador", cmd)
        self.assertEqual(cmd[cmd.index("--clasificador") + 1], "simulado")
        self.assertEqual(cmd[cmd.index("--host") + 1], "127.0.0.1")

    def test_simulado_no_usa_el_servidor(self):
        cmd = L.armar_comando(cfg(modo="simulado", x_sim=4))
        self.assertTrue(cmd[2].endswith("interfaz.py"))
        self.assertIn("--sim", cmd)
        self.assertNotIn("transporte-real", cmd)


class Requisitos(unittest.TestCase):
    def setUp(self):
        self._p = (L.hacer_ping, L.tiene_ip, L.dispositivo_ocupado, L.quien_usa_puerto)
        L.hacer_ping = lambda ip: False
        L.tiene_ip = lambda ip: False
        L.dispositivo_ocupado = lambda r: False
        L.quien_usa_puerto = lambda p: []

    def tearDown(self):
        L.hacer_ping, L.tiene_ip, L.dispositivo_ocupado, L.quien_usa_puerto = self._p

    def faltan(self, c):
        return {i["id"] for i in L.requeridos_faltantes(L.deteccion(c))}

    def test_real_requiere_plc_y_brazo(self):
        self.assertEqual(self.faltan(cfg(modo="real")), {"plc", "brazo"})

    def test_seco_requiere_solo_plc_real(self):
        self.assertEqual(self.faltan(cfg(modo="seco")), {"plc"})
        self.assertEqual(self.faltan(cfg(modo="seco", plc="simulado")), set())

    def test_simulado_no_requiere_nada(self):
        self.assertEqual(self.faltan(cfg(modo="simulado")), set())

    def test_lo_opcional_solo_alerta(self):
        items = L.deteccion(cfg(modo="seco", plc="simulado", cam2=True))
        por = {i["id"]: i for i in items}
        self.assertEqual(por["cam2"]["estado"], "alerta")
        self.assertFalse(por["cam2"]["requerido"])
        self.assertEqual(L.requeridos_faltantes(items), [])
        self.assertTrue(L.alertas(items))

    def test_resumen_con_alertas_y_aviso_real(self):
        c = cfg(modo="real")
        r = L.resumen(c, L.deteccion(c))
        self.assertTrue(r["aviso_real"])
        self.assertTrue(r["requeridos"])


class Proceso(unittest.TestCase):
    def test_gestor_inicia_y_detiene_el_grupo(self):
        g = L.Gestor(comando=[sys.executable, "-u", os.path.join(os.path.dirname(L.__file__), "servidor_falso.py")], espera_sigint=3)
        L.CONFIG_INTERFAZ_ORIG = L.CONFIG_INTERFAZ
        with tempfile.TemporaryDirectory() as d:
            L.CONFIG_INTERFAZ = os.path.join(d, "ci.json")
            try:
                pid = g.iniciar(cfg())
            finally:
                L.CONFIG_INTERFAZ = L.CONFIG_INTERFAZ_ORIG
        self.assertTrue(g.corriendo())
        time.sleep(1.0)
        self.assertTrue(g.estado()["lineas"])
        g.detener()
        t0 = time.time()
        while g.corriendo() and time.time() - t0 < 10:
            time.sleep(0.1)
        self.assertFalse(g.corriendo())
        with self.assertRaises(OSError):
            os.kill(pid, 0)

    def test_http_exige_confirmacion_y_rechaza_origen_ajeno(self):
        g = L.Gestor(comando=[sys.executable, "-c", "print('hola')"])
        with tempfile.TemporaryDirectory() as d:
            srv = L.crear_servidor(g, 9391, os.path.join(d, "c.json"), vista=L.VistaCamara())
            import threading
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                def post(ruta, cuerpo, cab=None):
                    req = urllib.request.Request(f"http://127.0.0.1:9391{ruta}", data=json.dumps(cuerpo).encode(), method="POST",
                                                 headers=dict({"Content-Type": "application/json"}, **(cab or {})))
                    try:
                        with urllib.request.urlopen(req) as r:
                            return r.status, json.loads(r.read())
                    except urllib.error.HTTPError as e:
                        return e.code, json.loads(e.read())
                self.assertEqual(post("/api/iniciar", {"config": {"modo": "simulado"}})[0], 400)           # sin confirmar
                self.assertEqual(post("/api/config", {"modo": "seco"}, {"Origin": "http://malo.example"})[0], 403)
                self.assertEqual(post("/api/config", {"modo": "borrar"})[0], 400)
                self.assertTrue(post("/api/config", {"modo": "seco", "plc": "simulado"})[1]["ok"])
            finally:
                srv.shutdown()


if __name__ == "__main__":
    unittest.main()
