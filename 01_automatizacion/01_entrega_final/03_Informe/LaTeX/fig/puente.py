"""Puente PLC-robot sin dependencias de ROS: handshake y servidor TCP."""

import select
import socket
import threading
import time

from protocolo import BITS_PLC, BITS_ROBOT, armar_trama, extraer_tramas

RESULTADOS = {
    "negro": "RB_ResNegro",
    "blanco": "RB_ResBlanco",
    "no_seguro": "RB_ResNoSeguro",
}


class Handshake:
    """Estado de las señales, según la sección 5.3 del enunciado.

    El estado del robot (listo, fuera de zona) caduca si no se renueva: si el
    nodo del robot se cae, el PLC recibe FALSE y la mesa se detiene.
    """

    def __init__(self, caducidad=1.0, reloj=time.monotonic):
        self._lock = threading.RLock()
        self._reloj = reloj
        self._caducidad = caducidad
        self._plc = {n: False for n in BITS_PLC}
        self._estado = {"RB_Listo": (False, None), "RB_FueraDeZona": (False, None)}
        self._resultado = None
        self._atendida = False   # ya se dio un resultado para esta solicitud
        self._retiro = False

    # ---------- lado robot ----------
    def fijar_estado(self, nombre, valor):
        with self._lock:
            self._estado[nombre] = (bool(valor), self._reloj())

    def fijar_resultado(self, texto):
        """Acepta UN resultado y solo si el PLC tiene una solicitud activa."""
        with self._lock:
            if texto not in RESULTADOS:
                return False
            if not self._plc["PLC_CajaEnLectura"] or self._atendida:
                return False
            self._resultado = texto
            self._atendida = True
            return True

    def fijar_retiro(self, valor):
        """Retiro de la caja negra; solo vale en modo normal y tras leer negro."""
        with self._lock:
            if valor and not self._espera_retiro:
                return False
            self._retiro = bool(valor)
            return True

    # ---------- lado PLC ----------
    _espera_retiro = False

    def recibir_plc(self, nuevas):
        with self._lock:
            antes, self._plc = self._plc, dict(nuevas)
            if nuevas["PLC_Emergencia"]:
                self._limpiar()
                return
            # Solicitud nueva: se descarta todo lo de la caja anterior
            if nuevas["PLC_CajaEnLectura"] and not antes["PLC_CajaEnLectura"]:
                self._limpiar()
            # El PLC ya guardó el resultado: se borra (paso 4 del handshake)
            if nuevas["PLC_ResultadoRecibido"] and self._resultado:
                self._espera_retiro = (
                    self._resultado == "negro" and not nuevas["PLC_ModoCiclico"]
                )
                self._resultado = None

    def desconectado(self):
        with self._lock:
            self._plc = {n: False for n in BITS_PLC}
            self._limpiar()

    def _limpiar(self):
        self._resultado = None
        self._atendida = False
        self._retiro = False
        self._espera_retiro = False

    # ---------- lectura ----------
    def senales_plc(self):
        with self._lock:
            return dict(self._plc)

    def senales_robot(self):
        with self._lock:
            ahora = self._reloj()
            salida = {n: False for n in BITS_ROBOT}
            for nombre, (valor, cuando) in self._estado.items():
                vigente = cuando is not None and ahora - cuando <= self._caducidad
                salida[nombre] = valor and vigente
            if self._resultado:
                salida[RESULTADOS[self._resultado]] = True
            salida["RB_RetiroCompleto"] = self._retiro
            return salida


class ServidorPLC(threading.Thread):
    """Servidor TCP de un solo cliente. Envía una trama cada `periodo` segundos.

    El PLC corta si pasa 500 ms sin una trama válida. Aquí se esperan 1,5 s,
    porque el PLC puede tardar hasta 1 s en soltar un TSEND bloqueado (tWd).
    """

    def __init__(self, handshake, ip="0.0.0.0", puerto=2000, periodo=0.1,
                 limite=1.5, ip_plc=None, registro=print):
        super().__init__(daemon=True)
        self.hs, self.periodo, self.limite = handshake, periodo, limite
        self.ip_plc, self.registro = ip_plc, registro
        self.conectado = False
        self._fin = threading.Event()
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind((ip, puerto))
        self._srv.listen(1)
        self._srv.settimeout(0.5)
        self.puerto = self._srv.getsockname()[1]

    def run(self):
        while not self._fin.is_set():
            try:
                cliente, origen = self._srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            if self.ip_plc and origen[0] != self.ip_plc:
                self.registro(f"Conexión rechazada desde {origen[0]}")
                cliente.close()
                continue
            self.registro(f"PLC conectado desde {origen[0]}")
            self.conectado = True
            try:
                self._atender(cliente)
            except OSError as error:
                self.registro(f"Error de enlace: {error}")
            finally:
                self.conectado = False
                cliente.close()
                self.hs.desconectado()
                self.registro("PLC desconectado")

    def _atender(self, cliente):
        cliente.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        cliente.settimeout(self.limite)
        buffer, secuencia = bytearray(), 0
        ultima = time.monotonic()
        proximo = ultima
        while not self._fin.is_set():
            ahora = time.monotonic()
            if ahora >= proximo:
                cliente.sendall(
                    armar_trama(secuencia, self.hs.senales_robot(), BITS_ROBOT))
                secuencia = (secuencia + 1) & 0xFF
                proximo = ahora + self.periodo
            listo, _, _ = select.select([cliente], [], [], max(0, proximo - ahora))
            if listo:
                datos = cliente.recv(256)
                if not datos:
                    return
                buffer += datos
                for trama in extraer_tramas(buffer, BITS_PLC):
                    self.hs.recibir_plc(trama)
                    ultima = time.monotonic()
            if time.monotonic() - ultima > self.limite:
                self.registro("Sin tramas válidas del PLC: se cierra el enlace")
                return

    def detener(self):
        self._fin.set()
        self._srv.close()
