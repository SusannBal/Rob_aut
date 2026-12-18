import threading
import unittest

import actuador_sobre_caja as ASC
import giro_caja as GC
from test_autonomo import CAL, POSES, FakeCliente


class FakePinzaReg:
    def __init__(self, eventos):
        self.e = eventos

    def abrir(self):
        self.e.append("pinza:abrir")

    def cerrar(self):
        self.e.append("pinza:cerrar")


class FakeVig:
    """Vigilante de prueba: libre() responde segun la lista (True = libre) en cada llamada."""
    def __init__(self, respuestas):
        self.r = list(respuestas)
        self.llamadas = []

    def referencia(self, centro, espera_s=0.6):
        self.llamadas.append(("ref", tuple(centro)))
        return True

    def libre(self, duracion_s=1.5):
        self.llamadas.append(("libre", duracion_s))
        ok = self.r.pop(0)
        return ok, "libre" if ok else "intruso de prueba"


class Base(unittest.TestCase):
    def setUp(self):
        self._c = GC.cargar
        GC.cargar = lambda: dict(CAL)

    def tearDown(self):
        GC.cargar = self._c

    def montar(self, respuestas, **kw):
        eventos, preguntas = [], []
        cli = FakeCliente()
        enviar = cli.enviar_objetivo
        cli.enviar_objetivo = lambda q, **k: (eventos.append("mover"), enviar(q, **k))[1]

        def permiso(p):
            preguntas.append(p)
            eventos.append("permiso")
            return respuestas.pop(0)
        act = ASC.ActuadorTransporte(cli, POSES, dry_run=False, pinza=FakePinzaReg(eventos), permiso=permiso,
                                     pausa_abajo_s=0, espera_antes_volver_s=0, eco=lambda *_: None, **kw)
        act.espera_hover_s = act.espera_soltar_s = 0     # los tests no esperan
        return act, cli, eventos, preguntas


class PruebasTransporte(Base):
    def test_solo_dos_permisos_en_el_orden_correcto(self):
        """Con pedir_soltar=True (modo antiguo) hay dos permisos: bajar y soltar."""
        act, cli, ev, preg = self.montar([True, True], pedir_soltar=True)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=10.0)
        self.assertTrue(ok, msg)
        self.assertEqual(len(preg), 2)
        self.assertIn("BAJAR", preg[0])
        self.assertIn("SOLTAR", preg[1])
        i1, i2 = [i for i, e in enumerate(ev) if e == "permiso"]
        self.assertEqual(ev[0], "pinza:abrir")                                 # abierta antes de empezar
        self.assertNotIn("pinza:cerrar", ev[:i1])                             # no cierra antes del permiso 1
        self.assertEqual(ev.count("pinza:cerrar"), 1)
        self.assertGreater(ev.index("pinza:cerrar"), i1)                      # cierra DESPUES del permiso de bajar
        self.assertLess(ev.index("pinza:cerrar"), i2)
        self.assertEqual(ev[i2 + 1], "pinza:abrir")                           # abre justo despues del permiso de soltar
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.2)                           # termina en reposo

    def test_pasa_por_la_pose_cero_y_gira_j1(self):
        act, cli, ev, preg = self.montar([True, True])
        act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertTrue(any(abs(q[0]) < 0.01 and abs(q[1]) < 0.01 and abs(q[2]) < 0.01 for q in cli.enviados), "pasa por J1=J2=J3=0")
        self.assertTrue(any(abs(q[0] - 30.0) < 0.01 and abs(q[1]) < 0.01 for q in cli.enviados), "gira J1 +30 en la pose cero")
        cero = [q for q in cli.enviados if abs(q[0]) < 0.01 and abs(q[1]) < 0.01][0]
        import prueba_sobre_caja as P
        esperado = P.bajar_vertical(P.bajar_vertical(POSES["sobre_lectura"], -10.0), act.bajar_mm)     # la pose de agarre (50 mm bajo el hover)
        abajo = min(cli.enviados, key=lambda q: max(abs(a - b) for a, b in zip(q, esperado)))
        self.assertLess(max(abs(a - b) for a, b in zip(abajo, esperado)), 0.5)
        self.assertAlmostEqual(cero[4], abajo[4], delta=0.05)                 # J5 igual al del agarre

    def test_negar_bajar_vuelve_al_reposo_sin_cerrar(self):
        act, cli, ev, preg = self.montar([False])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)
        self.assertNotIn("pinza:cerrar", ev)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.2)

    def test_negar_soltar_mantiene_la_caja_y_no_vuelve(self):
        act, cli, ev, preg = self.montar([True, False], pedir_soltar=True)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)
        self.assertIn("agarrada", msg)
        self.assertEqual(ev.count("pinza:abrir"), 1, "solo la apertura inicial: no suelta la caja en el aire")
        self.assertEqual(ev[-1], "permiso")                                    # nada despues de negar
        self.assertNotAlmostEqual(cli.q[1], POSES["inicio_retraido"][1], delta=2.0)

    def test_por_defecto_un_solo_permiso_y_suelta_solo(self):
        act, cli, ev, preg = self.montar([True])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertTrue(ok, msg)
        self.assertEqual(len(preg), 1)
        self.assertIn("BAJAR", preg[0])
        self.assertEqual(ev.count("pinza:cerrar"), 1)
        self.assertEqual(ev.count("pinza:abrir"), 2)                           # apertura inicial + soltar sin preguntar

    def test_centrado_desplaza_el_hover_y_termina_en_reposo(self):
        import centrado as CT
        act, cli, ev, preg = self.montar([True])
        centro = (314, 244)                                                     # a unos 50 px de la referencia (341,243)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=centro)
        self.assertTrue(ok, msg)
        dx, dy = act.desplazamiento_mm
        ex, ey = CT.desplazamiento_mm(centro)
        self.assertAlmostEqual(dx, ex, delta=0.05)
        self.assertAlmostEqual(dy, ey, delta=0.05)
        self.assertGreater(abs(dx) + abs(dy), 5.0)                              # de verdad se desplazo
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.2)

    def test_centrado_rechaza_caja_muy_lejos_de_la_referencia(self):
        act, cli, ev, preg = self.montar([True])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(250, 244))   # ~31 mm
        self.assertFalse(ok)
        self.assertIn("no se centra", msg)
        self.assertEqual(ev, [])                                              # no movio ni abrio nada

    def test_vigilancia_libre_todo_normal(self):
        act, cli, ev, preg = self.montar([True])
        act.vigilante = FakeVig([True, True, True])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertTrue(ok, msg)
        self.assertEqual(sum(1 for c in act.vigilante.llamadas if c[0] == "libre"), 3)   # antes de mover, antes de bajar, antes de cerrar

    def test_intruso_antes_de_mover_no_mueve_nada(self):
        act, cli, ev, preg = self.montar([True])
        act.vigilante = FakeVig([False])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertIn("no se movio", msg)
        self.assertEqual(ev, [])

    def test_intruso_en_el_hover_no_baja_y_vuelve_sin_cerrar(self):
        act, cli, ev, preg = self.montar([True])
        act.vigilante = FakeVig([True, False])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertIn("antes de bajar", msg)
        self.assertNotIn("pinza:cerrar", ev)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.2)

    def test_intruso_abajo_no_cierra_sube_y_vuelve(self):
        act, cli, ev, preg = self.montar([True])
        act.vigilante = FakeVig([True, True, False])
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertIn("antes de cerrar", msg)
        self.assertNotIn("pinza:cerrar", ev)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.2)

    def _control(self, ruta):
        import sys, os
        import control_ciclo as CTRL
        c = CTRL.Control("demo")
        c.rutas = [{"id": i} for i in ("ensenada", "directa", "alta_segura", "suave")]
        c.armar({i: True for i, _ in CTRL.CHECKLIST}, "AUTORIZO", "AUTORIZO PINZA")
        c.configurar(ruta=ruta)
        return c

    def test_control_web_sin_armar_no_mueve(self):
        act, cli, ev, preg = self.montar([True])
        import sys, os
        import control_ciclo as CTRL
        act.control = CTRL.Control("demo")
        act.control.desarmar()
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)
        self.assertIn("DESARMADO", msg)
        self.assertEqual(ev, [])

    def test_cada_ruta_termina_en_reposo_y_suelta_una_vez(self):
        for ruta in ("ensenada", "directa", "alta_segura", "suave"):
            act, cli, ev, preg = self.montar([True])
            act.poses = dict(POSES, cero_alto=[0.0, -8.0, 0.0, 0.0, 75.0, 0.0], sobre_destino=[-76.0, -8.0, 0.0, 0.0, 75.0, 0.0], soltar_caja=[-76.0, 52.3, -35.6, 0.0, 75.0, 0.0])
            act.control = self._control(ruta)
            ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
            self.assertTrue(ok, f"{ruta}: {msg}")
            self.assertEqual(act.ruta_usada, ruta)
            self.assertEqual(ev.count("pinza:cerrar"), 1, ruta)
            for a, b in zip(cli.q, POSES["inicio_retraido"]):
                self.assertAlmostEqual(a, b, delta=0.3, msg=ruta)

    def _presencia(self, falla_en):
        class PC:
            def __init__(self):
                self.llamadas = []
            def _r(self, fase, centro, color):
                self.llamadas.append(fase)
                return (fase != falla_en), ("simulado: no hay caja" if fase == falla_en else "hay caja")
            def en_reposo(self, centro, color=None): return self._r("en_reposo", centro, color)
            def en_hover(self, centro, color=None): return self._r("en_hover", centro, color)
            def abajo(self, centro, color=None): return self._r("abajo", centro, color)
        return PC()

    def _montar_presencia(self, falla_en):
        act, cli, ev, preg = self.montar([True])
        act.control = self._control("ensenada")
        act.control.presencia_disponible = True
        act.control.configurar(presencia=True)
        act.presencia = self._presencia(falla_en)
        return act, cli, ev

    def test_presencia_ok_en_las_tres_fases_y_ciclo_completo(self):
        act, cli, ev = self._montar_presencia(None)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertTrue(ok, msg)
        self.assertEqual(act.presencia.llamadas, ["en_reposo", "en_hover", "abajo"])

    def test_no_hay_caja_en_reposo_no_mueve_y_avisa(self):
        act, cli, ev = self._montar_presencia("en_reposo")
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertEqual(ev, [])
        self.assertEqual(act.control.mensaje_actual["tipo"], "no_hay_caja")

    def test_no_hay_caja_en_hover_no_baja_y_vuelve(self):
        act, cli, ev = self._montar_presencia("en_hover")
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertNotIn("pinza:cerrar", ev)
        self.assertEqual(act.control.mensaje_actual["tipo"], "no_hay_caja")
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_no_hay_caja_abajo_no_cierra_sube_y_vuelve(self):
        act, cli, ev = self._montar_presencia("abajo")
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertNotIn("pinza:cerrar", ev)
        self.assertEqual(act.control.mensaje_actual["tipo"], "no_hay_caja")
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_presencia_desactivada_no_consulta(self):
        act, cli, ev = self._montar_presencia("en_reposo")
        act.control.configurar(presencia=False)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertTrue(ok, msg)
        self.assertEqual(act.presencia.llamadas, [])

    def test_falso_aviso_de_llegada_no_corta_el_ciclo(self):
        """Visto en el robot real: 'Acuse sin llegada medida: faltan 0.063 grados' a mitad del traslado con la caja agarrada."""
        act, cli, ev, preg = self.montar([True])
        enviar = cli.enviar_objetivo
        n = [0]

        def con_falso_aviso(q, **k):
            n[0] += 1
            r = enviar(q, **k)
            return (False, 2, "Acuse sin llegada medida: faltan 0.063°.") if n[0] in (5, 9) else r
        cli.enviar_objetivo = con_falso_aviso
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertTrue(ok, msg)

    def test_un_fallo_real_de_llegada_si_corta(self):
        act, cli, ev, preg = self.montar([True])
        enviar, n = cli.enviar_objetivo, [0]

        def falla(q, **k):
            n[0] += 1
            r = enviar(q, **k)
            return (False, 2, "Acuse sin llegada medida: faltan 3.2°.") if n[0] == 5 else r
        cli.enviar_objetivo = falla
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)

    # ---------------- camara FRONTAL: si deja de ver la caja negra al ir a recogerla, vuelve a la pose inicial
    def _frontal(self, sin_caja_desde=None):
        """Frontal falsa: sin_caja() es False hasta que se le han pedido `sin_caja_desde` consultas; entonces es True."""
        class F:
            def __init__(self):
                self.n = 0
            def sin_caja(self):
                self.n += 1
                return sin_caja_desde is not None and self.n >= sin_caja_desde
        return F()

    def test_frontal_ve_la_caja_todo_normal(self):
        act, cli, ev, preg = self.montar([True])
        act.frontal = self._frontal(None)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertTrue(ok, msg)
        self.assertEqual(ev.count("pinza:cerrar"), 1)

    def test_frontal_sin_caja_antes_de_mover_no_mueve(self):
        act, cli, ev, preg = self.montar([True])
        act.frontal = self._frontal(1)                          # desde la primera consulta ya no ve la caja
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA NEGRA", msg)
        self.assertNotIn("pinza:cerrar", ev)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_frontal_pierde_la_caja_a_mitad_del_camino_y_vuelve_a_inicio(self):
        act, cli, ev, preg = self.montar([True])
        act.frontal = self._frontal(3)                          # la ve en las 2 primeras ordenes y luego desaparece
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertIn("NO HAY CAJA NEGRA", msg)
        self.assertNotIn("pinza:cerrar", ev)                    # nunca cerro la pinza
        self.assertGreater(len(cli.enviados), 2)                # si se movio y luego regreso
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_frontal_pierde_la_caja_abajo_no_cierra_la_pinza(self):
        act, cli, ev, preg = self.montar([True])
        act.frontal = self._frontal(4)                          # desaparece justo al final de la bajada (2 ordenes al hover + 1 de bajada = 3 consultas)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0, centro_px=(341, 243))
        self.assertFalse(ok)
        self.assertNotIn("pinza:cerrar", ev)
        for a, b in zip(cli.q, POSES["inicio_retraido"]):
            self.assertAlmostEqual(a, b, delta=0.3)

    def test_parar_del_panel_detiene_entre_ordenes(self):
        act, cli, ev, preg = self.montar([True])
        act.control = self._control("ensenada")
        enviar, n = cli.enviar_objetivo, [0]

        def con_parar(q, **k):
            n[0] += 1
            if n[0] == 3:
                act.control.parar()                  # el operador pulsa PARAR a mitad del movimiento
            return enviar(q, **k)
        cli.enviar_objetivo = con_parar
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=0.0)
        self.assertFalse(ok)
        self.assertIn("cancelado", msg)
        self.assertLessEqual(n[0], 4)                # se detuvo entre ordenes, no siguio
        self.assertNotIn("pinza:cerrar", ev)

    def test_sin_giro_o_fuera_de_reposo_no_se_mueve(self):
        act, cli, ev, preg = self.montar([True, True])
        self.assertFalse(act.retirar_caja(threading.Event(), ang_caja=None)[0])
        cli.q = [11.61, 40.3, -46.63, -0.09, 75.03, 6.0]
        self.assertFalse(act.retirar_caja(threading.Event(), ang_caja=0.0)[0])
        self.assertEqual(cli.enviados, [])
        self.assertEqual(preg, [])

    def test_en_seco_no_pregunta_ni_usa_el_cliente(self):
        act = ASC.ActuadorTransporte(None, POSES, dry_run=True, eco=lambda *_: None, espera_antes_volver_s=0)
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=20.0)
        self.assertTrue(ok, msg)

    def test_cancelar_detiene_la_secuencia(self):
        act, cli, ev, preg = self.montar([True, True])
        evt = threading.Event()
        evt.set()
        ok, msg = act.retirar_caja(evt, ang_caja=0.0)
        self.assertFalse(ok)
        self.assertEqual(cli.enviados, [])


class FakeClienteContinuo(FakeCliente):
    """Como FakeCliente pero con recorrido continuo (zonas): registra los recorridos enviados."""
    def __init__(self):
        super().__init__()
        self.recorridos = []

    def enviar_recorrido(self, puntos, cancelar=None, al_progreso=None, **kw):
        self.recorridos.append([list(p) for p in puntos])
        for i, p in enumerate(puntos, 1):
            if cancelar is not None and cancelar.is_set():
                return False, None, "Recorrido cancelado"
            self.q = list(p)
            if al_progreso:
                al_progreso(i, len(puntos))
        return True, 2, "ok"


class Continuo(Base):
    def test_trayectoria_en_recorridos_continuos_con_las_unicas_pausas(self):
        eventos = []
        cli = FakeClienteContinuo()
        cli.q = list(ASC.cargar_poses()["inicio_retraido"])
        act = ASC.ActuadorTransporte(cli, ASC.cargar_poses(), dry_run=False, pinza=FakePinzaReg(eventos), permiso=lambda p: True, eco=eventos.append)   # con las poses enseñadas
        act.espera_hover_s, act.espera_soltar_s, act.pausa_abajo_s = 0.2, 0.2, 0.0
        ok, msg = act.retirar_caja(threading.Event(), ang_caja=10.0)
        self.assertTrue(ok, msg)
        self.assertEqual(len(cli.recorridos), 3)                  # hover | levantar+llevar | volver  (la bajada de 1 punto va suelta)
        self.assertGreater(len(cli.recorridos[1]), 3)
        txt = [e for e in eventos if isinstance(e, str)]
        i_hover = next(i for i, e in enumerate(txt) if "espero" in e and "antes de bajar" in e)
        i_soltar = next(i for i, e in enumerate(txt) if "pose de soltar: espero" in e)
        self.assertLess(i_hover, i_soltar)
        self.assertEqual(sum("espero" in e for e in txt), 2)      # solo dos esperas: hover y soltar
        self.assertFalse(any("MANOS" in e for e in txt))          # sin espera de 5 s al volver

    def test_parar_en_el_hover_no_baja(self):
        cli = FakeClienteContinuo()
        ev = []
        act = ASC.ActuadorTransporte(cli, POSES, dry_run=False, pinza=FakePinzaReg(ev), permiso=lambda p: True, eco=lambda *_: None)
        act.espera_hover_s = 5.0
        canc = threading.Event()
        threading.Timer(0.4, canc.set).start()
        ok, msg = act.retirar_caja(canc, ang_caja=0.0)
        self.assertFalse(ok)
        self.assertNotIn("pinza:cerrar", ev)


class Alcance(unittest.TestCase):
    """Si el brazo no alcanza la caja, el plan lo dice SIN mover nada (el servidor manda NO SEGURO y la caja recircula)."""

    def setUp(self):
        self.a = ASC.ActuadorTransporte(None, ASC.cargar_poses(), dry_run=True, eco=lambda *_: None)

    def test_centro_de_lectura_es_viable(self):
        self.assertTrue(self.a.plan_viable(0.0, (341, 243))[0])
        self.assertTrue(self.a.plan_viable(-2.0, (311, 243))[0])

    def test_caja_fuera_de_alcance_no_es_viable_y_no_da_angulos_absurdos(self):
        ok, motivo = self.a.plan_viable(-2.0, (300, 238))          # inalcanzable con la herramienta vertical (a ~24 mm de la referencia); antes daba angulos absurdos
        self.assertFalse(ok)
        self.assertIn("solucion vertical", motivo)

    def test_sin_giro_o_demasiado_lejos_no_es_viable(self):
        self.assertFalse(self.a.plan_viable(None, (341, 243))[0])
        self.assertFalse(self.a.plan_viable(0.0, (290, 238))[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
