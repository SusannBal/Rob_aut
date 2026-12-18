import json
import threading
import unittest

import actuador_sobre_caja as ASC
import giro_caja as GC
import pinza as PZ
from test_autonomo import CAL, POSES, FakeCliente


class FakeRWS:
    """Controlador simulado: DO d652/DO0..15 con valor; get/post como el cliente real."""

    def __init__(self, ignora_escrituras=False, tipo="DO", simulada=False):
        self.valores = {f"DO{i}": 0 for i in range(16)}
        self.escrituras, self.ignora, self.tipo, self.simulada = [], ignora_escrituras, tipo, simulada

    def get(self, ruta, **kw):
        nombre = ruta.rstrip("/").split("/")[-1]
        if nombre not in self.valores:
            raise PZ.ErrorPinza("no existe " + nombre)
        return json.dumps({"_embedded": {"_state": [{"name": nombre, "type": self.tipo, "lvalue": self.valores[nombre],
                                                      "lstate": "simulated" if self.simulada else "not simulated"}]}})

    def post(self, ruta, params=None, datos=None, esperados=(200, 204), que=""):
        nombre = ruta.split("?")[0].rstrip("/").split("/")[-1]
        self.escrituras.append((nombre, datos["lvalue"]))
        if not self.ignora:
            self.valores[nombre] = int(datos["lvalue"])
        return 200, ""


def pinza(c, **kw):
    kw.setdefault("espera_cerrar_s", 0)
    kw.setdefault("espera_abrir_s", 0)
    kw.setdefault("eco", lambda *_: None)
    return PZ.PinzaDO(c, "mono", "DO3", dry_run=False, **kw)


class PruebasPinzaDO(unittest.TestCase):
    def test_cerrar_y_abrir_verifican(self):
        c = FakeRWS()
        p = pinza(c)
        p.cerrar()
        self.assertEqual(c.valores["DO3"], 1)
        p.abrir()
        self.assertEqual(c.valores["DO3"], 0)
        self.assertEqual(c.escrituras, [("DO3", "1"), ("DO3", "0")])

    def test_si_la_lectura_no_confirma_lanza_error(self):
        p = pinza(FakeRWS(ignora_escrituras=True))
        with self.assertRaises(PZ.ErrorPinza):
            p.cerrar()

    def test_en_seco_no_escribe(self):
        c = FakeRWS()
        p = PZ.PinzaDO(c, "mono", "DO3", dry_run=True, eco=lambda *_: None)
        p.cerrar()
        self.assertEqual(c.escrituras, [])
        self.assertEqual(p.estado(), 1 if False else c.valores["DO3"])

    def test_comprobar_detecta_simulada_y_tipo(self):
        self.assertEqual(pinza(FakeRWS()).comprobar(), [])
        self.assertTrue(pinza(FakeRWS(simulada=True)).comprobar())
        self.assertTrue(pinza(FakeRWS(tipo="DI")).comprobar())
        self.assertTrue(PZ.PinzaDO(FakeRWS(), "mono", "DO99", dry_run=False).comprobar())

    def test_biestable_apaga_la_contraria(self):
        c = FakeRWS()
        p = PZ.PinzaDO(c, "bi", "DO3", "DO4", dry_run=False, espera_cerrar_s=0, espera_abrir_s=0, eco=lambda *_: None)
        p.cerrar()
        self.assertEqual(c.escrituras, [("DO4", "0"), ("DO3", "1")])

    def test_configuracion_invalida(self):
        with self.assertRaises(PZ.ErrorPinza):
            PZ.PinzaDO(FakeRWS(), "mono", None)
        with self.assertRaises(PZ.ErrorPinza):
            PZ.PinzaDO(FakeRWS(), "bi", "DO3")


class PruebasCicloConPinza(unittest.TestCase):
    def setUp(self):
        self._c = GC.cargar
        GC.cargar = lambda: dict(CAL)

    def tearDown(self):
        GC.cargar = self._c

    def test_orden_abrir_bajar_cerrar_abrir_subir(self):
        eventos = []

        class P:
            def abrir(self):
                eventos.append("abrir")

            def cerrar(self):
                eventos.append("cerrar")
        cli = FakeCliente()
        enviar = cli.enviar_objetivo
        cli.enviar_objetivo = lambda q, **kw: (eventos.append("mover"), enviar(q, **kw))[1]
        a = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False, pinza=P(), pausa_abajo_s=0)
        ok, msg = a.retirar_caja(threading.Event(), ang_caja=10.0)
        self.assertTrue(ok, msg)
        self.assertEqual(eventos[0], "abrir")                      # abierta antes de moverse
        i = eventos.index("cerrar")
        self.assertEqual(eventos[i - 1], "mover")                   # cierra justo tras llegar abajo
        self.assertEqual(eventos[i + 1], "abrir")                   # prueba: suelta en el sitio
        self.assertEqual(eventos[i + 2], "mover")                   # y solo despues sube
        self.assertEqual(eventos.count("cerrar"), 1)

    def test_si_la_pinza_falla_el_ciclo_se_detiene_y_avisa(self):
        class P:
            def abrir(self):
                pass

            def cerrar(self):
                raise PZ.ErrorPinza("no confirmo")
        cli = FakeCliente()
        ok, msg = ASC.ActuadorSobreCaja(cli, POSES, dry_run=False, pinza=P(), pausa_abajo_s=0).retirar_caja(threading.Event(), 0.0)
        self.assertFalse(ok)
        self.assertIn("pinza", msg)
        self.assertEqual(len(cli.enviados), 3)                      # no siguio subiendo


if __name__ == "__main__":
    unittest.main(verbosity=2)
