"""Pruebas de rutas.py (todo offline: no se conecta al robot).  Correr: python3 test_rutas.py"""
import json
import os
import sys
import unittest

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import actuador_sobre_caja as A  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402
import rutas as R  # noqa: E402
from vevas.rws_cliente import LIMITES_DEG, rechazo_local  # noqa: E402

POSES = json.load(open(os.path.join(AQUI, "poses_robot.json"), encoding="utf-8"))["poses"]
ACT = A.ActuadorTransporte(None, POSES, dry_run=True)
TRAMOS_ACTUALES, _problemas, _total, _j6 = ACT._puntos(0.0)
Q_ALTO = TRAMOS_ACTUALES["C"][0]
Q_REPOSO = POSES["inicio_retraido"]
RUTAS = R.generar_rutas(POSES, Q_ALTO)
POR_ID = {r.id: r for r in RUTAS}


def _secuencia(r):
    return r.llevar + [r.soltar] + r.volver


class PruebasRutas(unittest.TestCase):
    def test_hay_al_menos_cuatro_rutas_con_ids(self):
        self.assertGreaterEqual(len(RUTAS), 4)
        for k in ("ensenada", "directa", "alta_segura", "suave"):
            self.assertIn(k, POR_ID)
        self.assertEqual(len({r.id for r in RUTAS}), len(RUTAS))

    def test_campos_y_probada_en_real(self):
        for r in RUTAS:
            for campo in ("nombre", "criterio", "descripcion"):
                self.assertTrue(getattr(r, campo), (r.id, campo))
            self.assertEqual(r.probada_en_real, r.id == "ensenada", r.id)
            for m in ("tiempo_c02_s", "recorrido_articular_deg", "n_ordenes", "pico_dq_por_orden", "sigma_min", "z_min_fondo_caja_mm",
                      "holgura_min_cajas_mesa_mm", "margen_min_limites_deg", "inclinacion_max_deg"):
                self.assertIn(m, r.metricas, (r.id, m))
            self.assertIsInstance(r.avisos, list)

    def test_todas_validas(self):
        for r in RUTAS:
            self.assertTrue(r.valida, (r.id, r.avisos))

    def test_ensenada_identica_a_la_actual(self):
        e = POR_ID["ensenada"]
        self.assertEqual(len(e.llevar) + 1, len(TRAMOS_ACTUALES["C"]))
        for a, b in zip(e.llevar + [e.soltar], TRAMOS_ACTUALES["C"]):
            np.testing.assert_allclose(a, b, atol=1e-9)
        self.assertEqual(len(e.volver), len(TRAMOS_ACTUALES["D"]))
        for a, b in zip(e.volver, TRAMOS_ACTUALES["D"]):
            np.testing.assert_allclose(a, b, atol=1e-9)
        np.testing.assert_allclose(e.soltar, POSES["soltar_caja"], atol=1e-9)
        np.testing.assert_allclose(e.volver[-1], POSES["inicio_retraido"], atol=1e-9)

    def test_terminan_en_soltar_y_en_reposo(self):
        for r in RUTAS:
            np.testing.assert_allclose(r.soltar, POSES["soltar_caja"], atol=1e-6, err_msg=r.id)
            np.testing.assert_allclose(r.volver[-1], POSES["inicio_retraido"], atol=1e-6, err_msg=r.id)
            np.testing.assert_allclose(r.llevar[0], Q_ALTO, atol=1e-9, err_msg=r.id)

    def test_limites_de_junta(self):
        for r in RUTAS:
            for q in _secuencia(r):
                for v, (lo, hi) in zip(q, LIMITES_DEG):
                    self.assertTrue(lo <= v <= hi, (r.id, q))

    def test_pasos_maximos_y_cliente_acepta(self):
        for r in RUTAS:
            sec = _secuencia(r)
            for prev, q in zip(sec, sec[1:]):
                self.assertLessEqual(float(np.abs(np.array(q) - np.array(prev)).max()), 35.0 + 1e-6, r.id)
                self.assertIsNone(rechazo_local(q, prev), (r.id, q))

    def test_umbrales_de_seguridad(self):
        for r in RUTAS:
            self.assertLessEqual(r.metricas["inclinacion_max_deg"], R.INCLINACION_MAX_DEG, r.id)
            self.assertGreaterEqual(r.metricas["z_min_fondo_caja_mm"], R.FONDO_MIN_MM - R.FONDO_TOL_MM - 0.5, r.id)
            self.assertGreaterEqual(r.metricas["holgura_min_cajas_mesa_mm"], R.HOLGURA_MIN_MM, r.id)
            self.assertGreaterEqual(r.metricas["holgura_min_volver_mm"], R.HOLGURA_MIN_MM, r.id)

    def test_las_rutas_son_distintas_y_cumplen_su_criterio(self):
        m = {k: v.metricas for k, v in POR_ID.items()}
        self.assertLess(m["directa"]["tiempo_c02_s"], m["ensenada"]["tiempo_c02_s"])
        self.assertLess(m["directa"]["n_ordenes"], m["ensenada"]["n_ordenes"])
        self.assertGreater(m["alta_segura"]["z_min_fondo_transito_mm"], m["ensenada"]["z_min_fondo_transito_mm"])
        self.assertGreater(m["alta_segura"]["holgura_min_transito_mm"], m["ensenada"]["holgura_min_transito_mm"])
        self.assertLess(m["suave"]["pico_dq_por_orden"], m["ensenada"]["pico_dq_por_orden"])
        firmas = {json.dumps(_secuencia(r), sort_keys=True) for r in RUTAS}
        self.assertEqual(len(firmas), len(RUTAS))

    def test_ruta_invalida_se_detecta(self):
        # una ruta que pasa pegada a los aros (alto -> soltar_caja directo, volver directo) debe poder marcarse inválida
        # y una con J2 fuera de límites también
        mala = R.Ruta("mala", "mala", "x", "x", False, [[0, 200, 0, 0, 0, 0]], [list(Q_REPOSO)])
        R._evaluar(mala, Q_ALTO, Q_REPOSO)
        self.assertFalse(mala.valida)
        self.assertTrue(any("INVÁLIDA" in a for a in mala.avisos))

    def test_json_serializable(self):
        for r in RUTAS:
            d = R.describir(r)
            s = json.dumps(d)
            self.assertEqual(json.loads(s)["id"], r.id)
            self.assertIn("metricas", d)
            self.assertIsInstance(d["llevar"][0][0], float)

    def test_tramos_para_coincide_y_es_usable(self):
        for r in RUTAS:
            t = R.tramos_para(r, Q_ALTO, Q_REPOSO)
            self.assertEqual(set(t), {"llevar", "soltar", "volver"})
            np.testing.assert_allclose(t["llevar"], r.llevar, atol=1e-9)
            np.testing.assert_allclose(t["soltar"], r.soltar, atol=1e-9)
            np.testing.assert_allclose(t["volver"], r.volver, atol=1e-9)
        e = R.tramos_para(POR_ID["ensenada"], Q_ALTO, Q_REPOSO)
        for a, b in zip(e["llevar"] + [e["soltar"]], TRAMOS_ACTUALES["C"]):
            np.testing.assert_allclose(a, b, atol=1e-9)

    def test_tramos_para_otro_alto_y_reposo(self):
        alto2 = list(Q_ALTO)
        alto2[5] = 20.0                      # caja girada: otro J6
        t = R.tramos_para(POR_ID["directa"], alto2, Q_REPOSO)
        self.assertAlmostEqual(t["llevar"][0][5], 20.0)
        reposo2 = list(Q_REPOSO)
        reposo2[0] += 1.0
        t = R.tramos_para(POR_ID["suave"], Q_ALTO, reposo2)
        np.testing.assert_allclose(t["volver"][-1], reposo2)

    def test_tramos_para_rechaza_alto_fuera_de_limites(self):
        malo = list(Q_ALTO)
        malo[1] = 170.0
        with self.assertRaises(ValueError):
            R.tramos_para(POR_ID["ensenada"], malo, Q_REPOSO)

    def test_giro_j6(self):
        rs = R.generar_rutas(POSES, Q_ALTO, giro_j6=15.0)
        for r in rs:
            self.assertAlmostEqual(r.llevar[0][5], 15.0)
            self.assertTrue(r.valida, (r.id, r.avisos))


class PruebasElegir(unittest.TestCase):
    def test_ensenada(self):
        self.assertEqual(R.elegir(RUTAS, "enseñada").id, "ensenada")
        self.assertEqual(R.elegir(RUTAS, "ensenada").id, "ensenada")

    def test_tiempo(self):
        r = R.elegir(RUTAS, "tiempo")
        self.assertEqual(r.metricas["tiempo_c02_s"], min(x.metricas["tiempo_c02_s"] for x in RUTAS if x.valida))
        self.assertEqual(r.id, "directa")

    def test_suavidad(self):
        r = R.elegir(RUTAS, "suavidad")
        self.assertEqual(r.metricas["pico_dq_por_orden"], min(x.metricas["pico_dq_por_orden"] for x in RUTAS if x.valida))
        self.assertEqual(r.id, "suave")

    def test_seguridad(self):
        r = R.elegir(RUTAS, "seguridad")
        self.assertEqual(r.id, "alta_segura")

    def test_solo_validas(self):
        import copy
        rs = copy.deepcopy(RUTAS)
        for x in rs:
            if x.id == "directa":
                x.valida = False
        self.assertNotEqual(R.elegir(rs, "tiempo").id, "directa")

    def test_ninguna_valida_devuelve_ensenada(self):
        import copy
        rs = copy.deepcopy(RUTAS)
        for x in rs:
            x.valida = False
        for c in ("tiempo", "suavidad", "seguridad", "enseñada"):
            self.assertEqual(R.elegir(rs, c).id, "ensenada")

    def test_criterio_desconocido(self):
        with self.assertRaises(ValueError):
            R.elegir(RUTAS, "rapidisimo")


if __name__ == "__main__":
    unittest.main(verbosity=2)
