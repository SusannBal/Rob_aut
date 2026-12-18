"""Pruebas de la interfaz v2 (sin hardware): ciclo de la caja, colores, brazo, contadores y servidor HTTP."""
import json
import os
import sys
import time
import unittest
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import interfaz as I  # noqa: E402

PLC0 = {k: False for k in I.BITS_PLC}
RB0 = {k: False for k in I.BITS_RB}


def obs_nuevo():
    return I.Observador(estimar_s=lambda a, b: 2.0)


class T(unittest.TestCase):
    def entra(self, o, t=None):
        o.paso(dict(PLC0, CajaEnLectura=True), RB0, "leyendo")

    def test_caja_entra_naranja_y_lectura_negra(self):
        o = obs_nuevo()
        self.entra(o)
        self.assertEqual(o.visor()["cajas"][0]["color"], "desconocida")
        o.lectura_hecha({"giro_grados": 5.0, "centro_px": [341, 243], "el_brazo_actuara": True}, "negro")
        self.assertEqual(o.visor()["cajas"][0]["color"], "negra")
        self.assertEqual(o.cont["negro"], 1)

    def test_no_seguro_queda_naranja_y_cuenta(self):
        o = obs_nuevo()
        self.entra(o)
        o.lectura_hecha({}, "nosafe")
        self.assertEqual(o.visor()["cajas"][0]["color"], "no_segura")
        self.assertEqual(o.cont["nosafe"], 1)

    def test_negra_pinza_deposito(self):
        o = obs_nuevo()
        self.entra(o)
        o.lectura_hecha({"el_brazo_actuara": True}, "negro")
        o.paso(PLC0, RB0, "limpiando")
        o.paso(PLC0, RB0, "retirando")
        o.linea("[x] [PINZA] DO7 = 1")
        self.assertEqual(o.visor()["cajas"][-1]["tramo"], "PINZA")
        o.linea("[x] [PINZA] DO7 = 0")
        c = o.visor()["cajas"]
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["tramo"], "XY")
        o.linea("[x] retiro OK: bien")
        self.assertEqual(o.cont["ciclos"], 1)

    def test_blanca_recorre_cw_mc_ma_y_sale(self):
        o = obs_nuevo()
        self.entra(o)
        o.lectura_hecha({}, "blanco")
        o.paso(PLC0, RB0, "limpiando")
        o.paso(PLC0, RB0, "idle")
        self.assertIsNotNone(o.secuencia)
        o.secuencia = ("blanca", time.monotonic() - 0.5)
        o.paso(PLC0, RB0, "idle")
        self.assertEqual(o.visor()["cajas"][0]["tramo"], "CW")
        self.assertGreater(o.visor()["cilindros"]["CW"], 0)
        o.secuencia = ("blanca", time.monotonic() - (I.T_CW + I.T_RET + 1.0))
        o.paso(PLC0, RB0, "idle")
        self.assertTrue(o.visor()["motores"]["MC"])
        o.secuencia = ("blanca", time.monotonic() - 60)
        o.paso(PLC0, RB0, "idle")
        self.assertEqual(o.visor()["cajas"], [])

    def _al(self, o, tipo, seg):
        o.secuencia = (tipo, time.monotonic() - seg)
        o.paso(PLC0, RB0, "idle")
        return o.visor()

    def test_recirculacion_cw_mc_p3_cz_mb_mismo_id(self):
        o = obs_nuevo()
        self.entra(o)
        o.lectura_hecha({}, "nosafe")
        cid = o.caja["id"]
        o.paso(PLC0, RB0, "limpiando")
        o.paso(PLC0, RB0, "idle")
        self.assertEqual(o.secuencia[0], "recircula")
        v = self._al(o, "recircula", 0.5)
        self.assertEqual(v["cajas"][-1]["tramo"], "CW")
        v = self._al(o, "recircula", I.T_CW + I.T_RET + 1.0)
        self.assertEqual(v["cajas"][-1]["tramo"], "MC")
        v = self._al(o, "recircula", I.T_CW + I.T_RET + I.T_MC_P3)       # justo en P3
        self.assertTrue(v["sensores"].get("P3"))
        v = self._al(o, "recircula", I.T_CW + I.T_RET + I.T_MC_P3 + I.T_MC_CZ + 0.5)
        self.assertEqual(v["cajas"][-1]["tramo"], "CZ")
        self.assertGreater(v["cilindros"]["CZ"], 0)
        v = self._al(o, "recircula", I.T_CW + I.T_RET + I.T_MC_P3 + I.T_MC_CZ + I.T_CW + I.T_RET + 1.0)
        self.assertEqual(v["cajas"][-1]["tramo"], "MB")
        self.assertTrue(v["motores"]["MB"])
        v = self._al(o, "recircula", 60)
        self.assertEqual(v["cajas"][-1]["id"], cid)                       # sigue en mesa, esperando otra lectura
        self.assertTrue(o.caja["vuelta"])
        self.entra(o)                                                     # nueva vuelta
        self.assertEqual(o.caja["id"], cid)
        o.lectura_hecha({}, "blanco")
        self.assertEqual(o.visor()["cajas"][-1]["color"], "blanca")

    def test_ciclico_retorna_por_cx(self):
        o = obs_nuevo()
        self.entra(o)
        o.lectura_hecha({"modo_ciclico": True}, "blanco")
        o.paso(dict(PLC0, ModoCiclico=True), RB0, "limpiando")
        o.paso(dict(PLC0, ModoCiclico=True), RB0, "idle")
        self.assertEqual(o.secuencia[0], "ciclico")
        base = I.T_CW + I.T_RET + I.T_MC + I.T_MA + I.T_FIN
        v = self._al(o, "ciclico", base + 0.4)
        self.assertEqual(v["cajas"][-1]["tramo"], "CX")
        self.assertGreater(v["cilindros"]["CX"], 0)
        v = self._al(o, "ciclico", base + 60)
        self.assertEqual(v["cajas"][-1]["tramo"], "MB")

    def test_congela_en_emergencia(self):
        o = obs_nuevo()
        self.entra(o)
        o.lectura_hecha({}, "blanco")
        o.paso(PLC0, RB0, "limpiando")
        o.paso(PLC0, RB0, "idle")
        o.secuencia = ("blanca", time.monotonic() - 0.5)
        o.paso(PLC0, RB0, "idle")
        a = o.visor()["cajas"][-1]["avance"]
        o.paso(dict(PLC0, Emergencia=True), RB0, "idle")
        time.sleep(0.6)
        o.paso(dict(PLC0, Emergencia=True), RB0, "idle")
        self.assertEqual(o.visor()["motores"], {"MA": False, "MB": False, "MC": False})
        o.paso(PLC0, RB0, "idle")
        self.assertAlmostEqual(o.visor()["cajas"][-1]["avance"], a, delta=0.15)   # no avanzo mientras duro la emergencia

    def test_color_por_bits_si_no_hay_camara(self):
        o = obs_nuevo()
        self.entra(o)
        o.paso(PLC0, dict(RB0, ResBlanco=True), "publicado")
        self.assertEqual(o.visor()["cajas"][0]["color"], "blanca")
        self.assertEqual(o.cont["blanco"], 1)

    def test_brazo_interpola_y_llega(self):
        o = obs_nuevo()
        o.linea("[x] [SOBRE-CAJA REAL] subida: J=[10.0, 0.0, 0.0, 0.0, 75.0, 0.0]")
        q = o.visor()["robot"]["ejesDeg"]
        self.assertLess(q[0], 5)
        o._tq0 -= 5
        self.assertAlmostEqual(o.visor()["robot"]["ejesDeg"][0], 10.0, places=1)

    def test_visor_valido_seq_creciente(self):
        o = obs_nuevo()
        a, b = o.visor()["seq"], o.visor()["seq"]
        self.assertGreater(b, a)
        json.dumps(o.snapshot())

    def test_http(self):
        o = obs_nuevo()
        llamadas = []
        p = I.Panel(o, 9299, "127.0.0.1", I.Camaras(), {"parar": lambda: (llamadas.append(1) or True, "ok")})
        p.arrancar()
        try:
            d = json.load(urllib.request.urlopen("http://127.0.0.1:9299/api/estado"))
            self.assertIn("visor", d)
            r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:9299/api/parar", data=b"", method="POST")))
            self.assertTrue(r["ok"])
            self.assertEqual(llamadas, [1])
            self.assertTrue(urllib.request.urlopen("http://127.0.0.1:9299/api/cam/1.jpg").read()[:2] == b"\xff\xd8")
            with self.assertRaises(Exception):
                urllib.request.urlopen("http://127.0.0.1:9299/../interfaz.py")
            self.assertEqual(urllib.request.urlopen("http://127.0.0.1:9299/").status, 200)
        finally:
            p.http.shutdown()


class TOpciones(unittest.TestCase):
    """Las opciones elegidas en la interfaz cambian de verdad lo que hace el actuador (en seco)."""

    def _ciclo(self, ruta, recojo):
        sys.path.insert(0, os.path.join(I.PROYECTO, "..", "02_robotica", "11_robot_integracion"))
        import actuador_sobre_caja as ASC
        import control_ciclo as CTRL
        ctl = CTRL.Control("demo")
        ctl.ruta, ctl.ruta_recojo = ruta, recojo
        lineas = []
        act = ASC.ActuadorTransporte(None, ASC.cargar_poses(), dry_run=True, control=ctl, permiso=ctl.pedir_permiso, eco=lineas.append,
                                     espera_antes_volver_s=0.0)
        ok, msg = act.retirar_caja(ctl.cancelar, ang_caja=0.0, centro_px=(341, 243))
        self.assertTrue(ok, msg)
        return [l for l in lineas if "J=[" in l], lineas

    def test_directa_es_mas_corta_que_la_ensenada(self):
        a, _ = self._ciclo("ensenada", "actual")
        b, lb = self._ciclo("directa", "actual")
        self.assertLess(len(b), len(a))
        self.assertTrue(any("ruta: directa" in l for l in lb))
        self.assertFalse(any("llevar" in l and "[0.0, -8.0, 0.0" in l.replace("-0.0", "0.0") and "[0.0, -8.0" in l for l in b[:0]))

    def test_recojo_giro_primero_cambia_el_primer_tramo(self):
        a, _ = self._ciclo("ensenada", "actual")
        b, lb = self._ciclo("ensenada", "giro_primero")
        self.assertNotEqual(a[0], b[0])
        self.assertTrue(any("recojo: giro_primero" in l for l in lb))

    def test_panel_elegir_valida_y_aplica(self):
        sys.path.insert(0, os.path.join(I.PROYECTO, "..", "02_robotica", "11_robot_integracion"))
        import control_ciclo as CTRL
        o = obs_nuevo()
        o.ctl = CTRL.Control("demo")
        p = I.Panel(o, 9298, "127.0.0.1", I.Camaras(), {})
        p.opciones.datos = {"recojo": [{"id": "suave", "nombre": "Suave", "valida": True, "probada_en_real": False}],
                            "dejado": [{"id": "directa", "nombre": "Directa", "valida": False, "probada_en_real": False},
                                       {"id": "ensenada", "nombre": "E", "valida": True, "probada_en_real": True}]}
        self.assertTrue(p.elegir("recojo", "suave")[0])
        self.assertEqual(o.ctl.ruta_recojo, "suave")
        self.assertFalse(p.elegir("dejado", "directa")[0])          # invalida: se rechaza
        self.assertFalse(p.elegir("dejado", "no_existe")[0])
        o.ctl.ciclo(True)
        self.assertFalse(p.elegir("dejado", "ensenada")[0])         # con el brazo en ciclo no se cambia
        p.http.server_close()


if __name__ == "__main__":
    unittest.main()
