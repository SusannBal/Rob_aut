import copy
import threading
import unittest

import robot_integracion as RI

BASE = {
    "poses": {
        "home": [0, 0, 0, 0, 0, 0],
        "sobre_lectura": [30, 20, -20, 0, 30, 0],
        "agarre": [30, 35, -30, 0, 40, 0],
        "sobre_destino": [-10, 20, -20, 0, 30, 0],
        "soltar": [-10, 35, -30, 0, 40, 0],
    },
    "secuencia_retiro": [["mover", "home"], ["mover", "sobre_lectura"], ["mover", "agarre"], ["pinza", "cerrar"],
                         ["mover", "sobre_lectura"], ["mover", "sobre_destino"], ["mover", "soltar"],
                         ["pinza", "abrir"], ["mover", "sobre_destino"], ["mover", "home"]],
    "pinza": {"tipo": "neumatica", "valvula": "mono", "senal_cerrar": "DO1"},
}


class FakeCliente:
    def __init__(self, falla_en=None):
        self.enviados, self.falla_en = [], falla_en

    def enviar_objetivo(self, q, cancelar=None, **kw):
        self.enviados.append(list(q))
        if self.falla_en is not None and len(self.enviados) == self.falla_en:
            return False, -2, "límites (prueba)"
        return True, 2, "llegó"


class FakePinza:
    def __init__(self):
        self.llamadas = []

    def cerrar(self):
        self.llamadas.append("cerrar")

    def abrir(self):
        self.llamadas.append("abrir")


class Pruebas(unittest.TestCase):
    def test_poses_validas(self):
        self.assertEqual(RI.validar_poses(BASE), [])

    def test_pose_sin_ensenar(self):
        c = copy.deepcopy(BASE)
        c["poses"]["agarre"] = None
        self.assertTrue(any("sin enseñar" in p for p in RI.validar_poses(c)))

    def test_limite_de_junta(self):
        c = copy.deepcopy(BASE)
        c["poses"]["agarre"][2] = 80          # J3 máx 70 - 2
        self.assertTrue(any("fuera de" in p for p in RI.validar_poses(c)))

    def test_tramo_mayor_de_45_se_parte_solo(self):
        c = copy.deepcopy(BASE)
        c["poses"]["sobre_destino"][0] = -90   # de +30 a -90 = 120°
        self.assertEqual(RI.validar_poses(c), [])
        pasos = [p for p in RI.pasos_expandidos(c) if p[0] == "mover"]
        self.assertGreater(len(pasos), len([x for x in c["secuencia_retiro"] if x[0] == "mover"]))
        for a, b in zip(pasos[:-1], pasos[1:]):
            self.assertLessEqual(max(abs(x - y) for x, y in zip(a[2], b[2])), RI.PASO_SEGURO + 1e-6)
        self.assertEqual(pasos[-1][2], c["poses"]["home"], "el último paso debe llegar a la pose final exacta")

    def test_pinza_sin_definir_bloquea_el_modo_real(self):
        c = copy.deepcopy(BASE)
        c["pinza"] = {"valvula": None, "senal_cerrar": None}
        self.assertTrue(any("pinza" in p for p in RI.validar_poses(c, necesita_pinza=True)))
        self.assertEqual(RI.validar_poses(c, necesita_pinza=False), [])

    def test_estimar_tiempo_usa_la_formula_del_rapid(self):
        t = RI.estimar_tiempo(BASE)
        self.assertGreater(t, 30)              # a 5 % de velocidad un retiro tarda decenas de segundos
        mini = {"poses": {"a": [0] * 6, "b": [10, 0, 0, 0, 0, 0]}, "secuencia_retiro": [["mover", "a"], ["mover", "b"]]}
        self.assertAlmostEqual(RI.estimar_tiempo(mini), 2.5 * 10 / 12.5, places=3)

    def test_ensayo_en_seco_no_llama_al_cliente(self):
        cli = FakeCliente()
        r = RI.RobotRWS(cli, BASE, dry_run=True, eco=lambda *_: None)
        ok, msg = r.retirar_caja(threading.Event())
        self.assertTrue(ok, msg)
        self.assertEqual(cli.enviados, [])
        self.assertEqual(len(r.registro), 10)

    def test_modo_real_envia_las_poses_en_orden_y_usa_la_pinza(self):
        cli, pz = FakeCliente(), FakePinza()
        r = RI.RobotRWS(cli, BASE, pinza=pz, dry_run=False, eco=lambda *_: None)
        ok, msg = r.retirar_caja(threading.Event())
        self.assertTrue(ok, msg)
        self.assertEqual(len(cli.enviados), 8)
        self.assertEqual(pz.llamadas, ["cerrar", "abrir"])

    def test_si_el_robot_rechaza_se_detiene_y_no_sigue(self):
        cli, pz = FakeCliente(falla_en=3), FakePinza()
        r = RI.RobotRWS(cli, BASE, pinza=pz, dry_run=False, eco=lambda *_: None)
        ok, msg = r.retirar_caja(threading.Event())
        self.assertFalse(ok)
        self.assertEqual(len(cli.enviados), 3)
        self.assertEqual(pz.llamadas, [], "no debe cerrar la pinza si no llegó a la pose de agarre")

    def test_modo_real_sin_pinza_configurada_se_niega_antes_de_mover(self):
        cli = FakeCliente()
        c = copy.deepcopy(BASE)
        c["pinza"] = {}
        r = RI.RobotRWS(cli, c, dry_run=False, eco=lambda *_: None)
        ok, msg = r.retirar_caja(threading.Event())
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [], "no debe mover nada si la pinza no está definida")

    def test_cancelacion_entre_pasos(self):
        cli = FakeCliente()
        ev = threading.Event()
        ev.set()
        ok, msg = RI.RobotRWS(cli, BASE, dry_run=False, pinza=FakePinza(), eco=lambda *_: None).retirar_caja(ev)
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [])


class FakePost:
    def __init__(self, codigo=200):
        self.llamadas, self.codigo = [], codigo

    def post(self, ruta, params=None, datos=None, esperados=(200, 204), que=""):
        self.llamadas.append((ruta, datos))
        return self.codigo, ""


class PruebasPinza(unittest.TestCase):
    def test_mono_cerrar_y_abrir(self):
        c = FakePost()
        p = RI.PinzaRWS(c, "mono", "DO1", dry_run=False, espera_s=0, eco=lambda *_: None)
        p.cerrar(); p.abrir()
        self.assertEqual([d["lvalue"] for _, d in c.llamadas], ["1", "0"])
        self.assertTrue(all(r.endswith("DO1?action=set") for r, _ in c.llamadas))

    def test_biestable_apaga_la_contraria(self):
        c = FakePost()
        p = RI.PinzaRWS(c, "bi", "DO1", "DO2", dry_run=False, espera_s=0, eco=lambda *_: None)
        p.cerrar()
        self.assertEqual([(r.split("/")[-1].split("?")[0], d["lvalue"]) for r, d in c.llamadas], [("DO2", "0"), ("DO1", "1")])

    def test_en_seco_no_escribe(self):
        c = FakePost()
        p = RI.PinzaRWS(c, "mono", "DO1", dry_run=True, eco=lambda *_: None)
        p.cerrar(); p.abrir()
        self.assertEqual(c.llamadas, [])

    def test_si_el_controlador_rechaza_lanza_error(self):
        p = RI.PinzaRWS(FakePost(403), "mono", "DO1", dry_run=False, espera_s=0, eco=lambda *_: None)
        with self.assertRaises(RI.ErrorRobot):
            p.cerrar()

    def test_biestable_sin_segunda_senal_es_invalido(self):
        with self.assertRaises(RI.ErrorRobot):
            RI.PinzaRWS(FakePost(), "bi", "DO1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
