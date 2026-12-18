"""PLC simulado (cliente TCP) para probar el lado PC sin hardware. Implementa el handshake 5.3."""
import socket
import threading
import time

import protocolo as P


class PlcSim:
    def __init__(self, host="127.0.0.1", puerto=2000, periodo=0.1):
        self.host, self.puerto, self.periodo = host, puerto, periodo
        self.plc = {k: False for k in P.PLC_BITS}
        self.rb = {k: False for k in P.RB_BITS}
        self.ultimo_rx = None
        self.activo = False
        self.callar = False  # True: deja de enviar tramas (simula pérdida del PLC)
        self.lock = threading.Lock()

    def conectar(self):
        self.s = socket.create_connection((self.host, self.puerto), timeout=2)
        self.s.settimeout(self.periodo)
        self.activo = True
        threading.Thread(target=self._bucle, daemon=True).start()

    def desconectar(self):
        self.activo = False
        try:
            self.s.close()
        except OSError:
            pass

    def _bucle(self):
        dec, seq, prox = P.Decodificador(), 0, time.monotonic()
        while self.activo:
            try:
                d = self.s.recv(64)
                if not d:
                    break
                for _, bits in dec.alimentar(d):
                    with self.lock:
                        self.rb = P.desempaquetar(bits, P.RB_BITS)
                    self.ultimo_rx = time.monotonic()
            except socket.timeout:
                pass
            except OSError:
                break
            if time.monotonic() >= prox:
                prox = time.monotonic() + self.periodo
                if not self.callar:
                    seq = (seq + 1) & 0xFF
                    with self.lock:
                        b = P.empaquetar(self.plc, P.PLC_BITS)
                    try:
                        self.s.sendall(P.codificar(seq, b))
                    except OSError:
                        break

    def enlace_ok(self, limite=0.5):
        return self.ultimo_rx is not None and time.monotonic() - self.ultimo_rx < limite

    def esperar(self, cond, timeout):
        t = time.monotonic()
        while time.monotonic() - t < timeout:
            with self.lock:
                if cond(self.rb):
                    return True
            time.sleep(0.01)
        return False

    def leer(self, t_robot=3.0, ciclico=False):
        """Handshake de lectura. Devuelve 'negro' | 'blanco' | 'nosafe' | 'timeout'."""
        self.plc["ModoCiclico"] = ciclico
        self.plc["CajaEnLectura"] = True
        ok = self.esperar(lambda r: r["ResNegro"] or r["ResBlanco"] or r["ResNoSeguro"], t_robot)
        if not ok:
            self.plc["CajaEnLectura"] = False
            return "timeout"
        with self.lock:
            r = dict(self.rb)
        n = r["ResNegro"] + r["ResBlanco"] + r["ResNoSeguro"]
        res = "nosafe" if n > 1 else ("negro" if r["ResNegro"] else ("blanco" if r["ResBlanco"] else "nosafe"))
        self.plc["ResultadoRecibido"] = True
        self.plc["CajaEnLectura"] = False
        self.esperar(lambda r: not (r["ResNegro"] or r["ResBlanco"] or r["ResNoSeguro"]), 2)
        self.plc["ResultadoRecibido"] = False
        return res
