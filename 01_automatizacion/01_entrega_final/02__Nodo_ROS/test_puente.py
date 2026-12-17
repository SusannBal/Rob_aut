"""Pruebas con un PLC simulado por TCP. Ejecutar: python -m unittest -v"""

import socket
import time
import unittest

from protocolo import BITS_PLC, BITS_ROBOT, armar_trama, extraer_tramas
from puente import Handshake, ServidorPLC


class PruebaTrama(unittest.TestCase):
    def test_valores_del_plc(self):
        # 0x5A, seq 1, CajaEnLectura + Emergencia = 0x09
        t = armar_trama(1, {"PLC_CajaEnLectura": True, "PLC_Emergencia": True}, BITS_PLC)
        self.assertEqual(t, bytes((0x5A, 0x01, 0x09, 0x5A ^ 0x01 ^ 0x09)))

    def test_partidas_juntas_y_basura(self):
        t = armar_trama(7, {"RB_Listo": True}, BITS_ROBOT)
        b = bytearray(b"\x00\x5a\x13" + t + t + t[:2])
        self.assertEqual(len(extraer_tramas(b, BITS_ROBOT)), 2)
        b += t[2:]
        self.assertTrue(extraer_tramas(b, BITS_ROBOT)[0]["RB_Listo"])


class PruebaEnlace(unittest.TestCase):
    def setUp(self):
        self.hs = Handshake(caducidad=0.3)
        self.srv = ServidorPLC(self.hs, ip="127.0.0.1", puerto=0, registro=lambda t: None)
        self.srv.start()
        self.plc = socket.create_connection(("127.0.0.1", self.srv.puerto))
        self.plc.settimeout(1)
        self.buf, self.seq = bytearray(), 0

    def tearDown(self):
        self.plc.close()
        self.srv.detener()
        self.srv.join(2)

    def ciclo(self, n=4, **senales):
        """El PLC envía sus señales y devuelve la última trama del robot."""
        ultima = None
        for _ in range(n):
            self.plc.sendall(armar_trama(self.seq, senales, BITS_PLC))
            self.seq += 1
            self.buf += self.plc.recv(64)
            for ultima in extraer_tramas(self.buf, BITS_ROBOT):
                pass
        return ultima

    def test_negro_normal_completo(self):
        self.ciclo()
        self.assertFalse(self.hs.fijar_resultado("negro"))          # sin solicitud
        self.ciclo(PLC_CajaEnLectura=True)
        self.assertTrue(self.hs.fijar_resultado("negro"))
        self.assertFalse(self.hs.fijar_resultado("blanco"))         # solo uno
        r = self.ciclo(PLC_CajaEnLectura=True)
        self.assertTrue(r["RB_ResNegro"])
        self.assertFalse(self.hs.fijar_retiro(True))                # aún no
        r = self.ciclo(PLC_ResultadoRecibido=True)
        self.assertFalse(r["RB_ResNegro"])                          # borrado
        self.assertTrue(self.hs.fijar_retiro(True))
        self.assertTrue(self.ciclo()["RB_RetiroCompleto"])
        # la caja siguiente no hereda el retiro anterior
        self.assertFalse(self.ciclo(PLC_CajaEnLectura=True)["RB_RetiroCompleto"])

    def test_negro_ciclico_no_retira(self):
        self.ciclo(PLC_CajaEnLectura=True, PLC_ModoCiclico=True)
        self.hs.fijar_resultado("negro")
        self.ciclo(PLC_ResultadoRecibido=True, PLC_ModoCiclico=True)
        self.assertFalse(self.hs.fijar_retiro(True))

    def test_dos_lecturas_seguidas(self):
        for _ in range(2):
            self.ciclo(PLC_CajaEnLectura=True)
            self.assertTrue(self.hs.fijar_resultado("no_seguro"))
            self.assertTrue(self.ciclo(PLC_CajaEnLectura=True)["RB_ResNoSeguro"])
            self.ciclo(PLC_ResultadoRecibido=True)
            self.ciclo()

    def test_emergencia_borra_resultado(self):
        self.ciclo(PLC_CajaEnLectura=True)
        self.hs.fijar_resultado("blanco")
        self.assertFalse(self.ciclo(PLC_Emergencia=True)["RB_ResBlanco"])

    def test_estado_caduca(self):
        self.hs.fijar_estado("RB_Listo", True)
        self.assertTrue(self.ciclo(2)["RB_Listo"])
        time.sleep(0.35)
        self.assertFalse(self.ciclo(4)["RB_Listo"])

    def test_plc_mudo_y_reconexion(self):
        self.ciclo()
        time.sleep(2.0)
        self.assertFalse(self.srv.conectado)
        self.plc.close()
        self.plc = socket.create_connection(("127.0.0.1", self.srv.puerto))
        self.plc.settimeout(1)
        self.buf.clear()
        self.assertIsNotNone(self.ciclo())


if __name__ == "__main__":
    unittest.main()
