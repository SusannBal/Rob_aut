#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
simulador_pc_ubuntu.py  -  "PC Ubuntu falsa" para probar el PLC sin robot.

Solo usa la biblioteca estandar de Python 3 (socket, threading, argparse).
Funciona igual en Windows (tu laptop) y en Ubuntu.

QUE HACE
    Abre un servidor TCP, espera que el PLC se conecte (el PLC es el cliente
    "activo", la PC es la "pasiva": el puerto queda abierto en el receptor,
    como pidio el docente), recibe las tramas del PLC y contesta con las
    senales RB_... respetando el handshake de la rubrica C2.

FORMATO DE TRAMA (el mismo en los dos sentidos): 8 bytes fijos
    Se eligieron 8 bytes fijos porque (1) TCP es un flujo sin limites de
    mensaje y con LEN = 8 fijo, TRCV/TRCV_C del PLC leen exactamente una
    trama; (2) en el PLC es un Array[0..7] of Byte, facil de mapear a bits;
    (3) en Python es struct.unpack("8B"), sin librerias.

    PLC -> PC                          PC -> PLC
    byte 0 (bits):                     byte 0 (bits):
      .0 PLC_CajaEnLectura               .0 RB_Listo
      .1 PLC_ModoCiclico                 .1 RB_ResNegro
      .2 PLC_ResultadoRecibido           .2 RB_ResBlanco
      .3 PLC_Emergencia                  .3 RB_ResNoSeguro
      .4 .. .7 reservados (0)            .4 RB_RetiroCompleto
                                         .5 RB_FueraDeZona
                                         .6 .. .7 reservados (0)
    byte 1: contador de vida PLC       byte 1: contador de vida PC
            (0..255, +1 por envio)             (0..255, +1 por envio)
    bytes 2..7: reservados (0)         bytes 2..7: reservados (0)

    Senal de vida: cada lado incrementa su contador en cada trama. Si el
    contador del otro lado no cambia durante varios segundos, el enlace
    se considera caido (esto lo vigila el PLC y tambien este simulador).

LOGICA DEL HANDSHAKE (C2)
    1. PLC sube PLC_CajaEnLectura (caja detenida frente al robot).
    2. Tras --retraso segundos el simulador sube UN bit de resultado
       (RB_ResNegro / RB_ResBlanco / RB_ResNoSeguro) segun --lectura.
    3. El PLC guarda el resultado, sube PLC_ResultadoRecibido y baja
       PLC_CajaEnLectura.
    4. Al ver PLC_ResultadoRecibido, el simulador BORRA el resultado
       (los 3 bits a 0); entonces el PLC baja PLC_ResultadoRecibido.
    5. Si el resultado fue NEGRO: RB_FueraDeZona baja (el brazo esta
       trabajando), y tras --retraso-retiro sube RB_RetiroCompleto
       (durante --pulso-retiro s) y RB_FueraDeZona vuelve a 1.
    Si PLC_Emergencia = 1: se cancela todo, se borran resultados y retiro.

EJEMPLOS DE EJECUCION
    # Caso normal: siempre responde "negro" a los 2 s, puerto 2000
    python simulador_pc_ubuntu.py --lectura negro --retraso 2

    # Alterna no seguro -> blanco -> negro -> no seguro ...
    python simulador_pc_ubuntu.py --lectura secuencia --orden nosegu,blanco,negro

    # Robot que nunca contesta (probar el temporizador T_Robot del PLC)
    python simulador_pc_ubuntu.py --lectura ninguna

    # Dos bits a la vez (el PLC debe tratarlo como "no seguro")
    python simulador_pc_ubuntu.py --lectura doble

    # Robot NO listo (el PLC debe impedir el arranque)
    python simulador_pc_ubuntu.py --lectura blanco --sin-listo

    # Perdida de enlace: corta la conexion a los 30 s / congela la vida a los 30 s
    python simulador_pc_ubuntu.py --lectura blanco --cortar-tras 30
    python simulador_pc_ubuntu.py --lectura blanco --congelar-vida-tras 30

    # Escuchar en una IP concreta (ej. tu laptop 192.168.125.31) y puerto 2000
    python simulador_pc_ubuntu.py --ip 192.168.125.31 --puerto 2000 --lectura negro

    # Sin PLC: autoprueba interna (un cliente falso hace el papel del PLC)
    python simulador_pc_ubuntu.py --autoprueba

Detener: Ctrl+C.
"""

import argparse
import socket
import struct
import threading
import time

TAM_TRAMA = 8  # bytes, igual en los dos sentidos

# --- bits del byte 0, PLC -> PC ---
P_CAJA_EN_LECTURA = 0x01
P_MODO_CICLICO = 0x02
P_RESULTADO_RECIBIDO = 0x04
P_EMERGENCIA = 0x08

# --- bits del byte 0, PC -> PLC ---
R_LISTO = 0x01
R_RES_NEGRO = 0x02
R_RES_BLANCO = 0x04
R_RES_NOSEGURO = 0x08
R_RETIRO_COMPLETO = 0x10
R_FUERA_DE_ZONA = 0x20

BITS_RESULTADO = R_RES_NEGRO | R_RES_BLANCO | R_RES_NOSEGURO

# Traduce el nombre de --lectura a los bits que se suben
RESULTADOS = {
    "negro": R_RES_NEGRO,
    "blanco": R_RES_BLANCO,
    "nosegu": R_RES_NOSEGURO,
    "doble": R_RES_NEGRO | R_RES_BLANCO,  # prueba de "dos bits = no seguro"
}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


class Robot:
    """Estado y logica del 'robot + nodo ROS' simulado (un solo hilo lo actualiza)."""

    def __init__(self, args):
        self.a = args
        self.lock = threading.Lock()
        self.plc_byte0 = 0           # ultimo byte 0 recibido del PLC
        self.plc_vida = None         # ultimo contador de vida del PLC
        self.plc_vida_t = time.time()  # cuando cambio por ultima vez
        self.rb_byte0 = 0 if args.sin_listo else R_LISTO
        self.rb_byte0 |= R_FUERA_DE_ZONA
        self.vida_pc = 0
        self.vida_congelada = False
        self.t0 = time.time()
        # estado del handshake
        self.t_respuesta = None      # instante en que toca contestar
        self.resultado_pend = 0      # bits a subir
        self.t_retiro = None         # instante en que acaba el retiro (negro)
        self.t_fin_pulso = None      # cuando bajar RetiroCompleto
        self.ultimo_res = 0
        self.indice_sec = 0
        self.orden = [x.strip() for x in args.orden.split(",") if x.strip()]
        self.ant = 0                 # byte 0 PLC anterior (para flancos)

    # ---- recepcion de una trama del PLC ----
    def recibir(self, trama):
        b = struct.unpack("8B", trama)
        with self.lock:
            self.plc_byte0 = b[0]
            if b[1] != self.plc_vida:
                self.plc_vida = b[1]
                self.plc_vida_t = time.time()

    # ---- trama a enviar al PLC (incrementa la vida) ----
    def trama_salida(self):
        with self.lock:
            if not self.vida_congelada:
                self.vida_pc = (self.vida_pc + 1) % 256
            return struct.pack("8B", self.rb_byte0, self.vida_pc, 0, 0, 0, 0, 0, 0)

    def _poner(self, mascara, valor, nombre):
        antes = bool(self.rb_byte0 & mascara)
        if valor:
            self.rb_byte0 |= mascara
        else:
            self.rb_byte0 &= ~mascara & 0xFF
        if antes != bool(valor):
            log("  RB_%s = %d" % (nombre, 1 if valor else 0))

    def _elegir_resultado(self):
        modo = self.a.lectura
        if modo == "secuencia":
            nombre = self.orden[self.indice_sec % len(self.orden)]
            self.indice_sec += 1
            return RESULTADOS[nombre]
        return RESULTADOS.get(modo, 0)

    # ---- un paso de logica (se llama cada 20 ms) ----
    def paso(self):
        ahora = time.time()
        with self.lock:
            p = self.plc_byte0
            flanco_caja = (p & P_CAJA_EN_LECTURA) and not (self.ant & P_CAJA_EN_LECTURA)
            self.ant = p

            # Emergencia: cancela todo y limpia
            if p & P_EMERGENCIA:
                if self.t_respuesta or self.t_retiro or (self.rb_byte0 & (BITS_RESULTADO | R_RETIRO_COMPLETO)):
                    log("PLC_Emergencia=1: cancelo respuesta/retiro y limpio resultados")
                self.t_respuesta = self.t_retiro = self.t_fin_pulso = None
                self._poner(BITS_RESULTADO | R_RETIRO_COMPLETO, 0, "Resultados/Retiro")
                self._poner(R_FUERA_DE_ZONA, 1, "FueraDeZona")
                return

            # 1) Nueva solicitud de lectura
            if flanco_caja:
                log("PLC_CajaEnLectura=1 (caja detenida frente al robot)")
                if self.a.lectura == "ninguna":
                    log("  modo 'ninguna': el robot no contesta")
                else:
                    self.resultado_pend = self._elegir_resultado()
                    self.t_respuesta = ahora + self.a.retraso

            # 2) Subir el resultado cuando se cumple el retraso
            if self.t_respuesta and ahora >= self.t_respuesta:
                self.t_respuesta = None
                self.ultimo_res = self.resultado_pend
                self._poner(self.resultado_pend, 1, "Resultado(%02X)" % self.resultado_pend)

            # 3) El PLC acuso recibo -> borrar el resultado
            if (p & P_RESULTADO_RECIBIDO) and (self.rb_byte0 & BITS_RESULTADO):
                log("PLC_ResultadoRecibido=1 -> borro el resultado")
                self._poner(BITS_RESULTADO, 0, "Resultados")
                if self.ultimo_res == R_RES_NEGRO:
                    # el robot retira la caja negra: sale de la zona de transferencia
                    self._poner(R_FUERA_DE_ZONA, 0, "FueraDeZona")
                    self.t_retiro = ahora + self.a.retraso_retiro

            # 4) Fin del retiro de la caja negra
            if self.t_retiro and ahora >= self.t_retiro:
                self.t_retiro = None
                self._poner(R_RETIRO_COMPLETO, 1, "RetiroCompleto")
                self._poner(R_FUERA_DE_ZONA, 1, "FueraDeZona")
                self.t_fin_pulso = ahora + self.a.pulso_retiro
            if self.t_fin_pulso and ahora >= self.t_fin_pulso:
                self.t_fin_pulso = None
                self._poner(R_RETIRO_COMPLETO, 0, "RetiroCompleto")

            # 5) Vigilancia de la vida del PLC (solo aviso por pantalla)
            if self.plc_vida is not None and ahora - self.plc_vida_t > self.a.timeout_vida:
                if not getattr(self, "_aviso_vida", False):
                    log("AVISO: el contador de vida del PLC no cambia hace > %.1f s" % self.a.timeout_vida)
                    self._aviso_vida = True
            else:
                self._aviso_vida = False

            # 6) Pruebas de falla
            if self.a.congelar_vida_tras and not self.vida_congelada and ahora - self.t0 > self.a.congelar_vida_tras:
                self.vida_congelada = True
                log("PRUEBA: congelo mi contador de vida (el PLC deberia dar alarma)")


def hilo_conexion(conn, addr, robot, args):
    """Atiende una conexion: lee tramas de 8 bytes y envia las nuestras."""
    log("PLC conectado desde %s:%d" % addr)
    conn.settimeout(0.05)
    buf = b""
    t_envio = 0.0
    t_conn = time.time()
    try:
        while True:
            # --- recibir (TCP es flujo: juntamos hasta tener 8 bytes) ---
            try:
                datos = conn.recv(64)
                if not datos:
                    log("El PLC cerro la conexion")
                    return
                buf += datos
                while len(buf) >= TAM_TRAMA:
                    trama, buf = buf[:TAM_TRAMA], buf[TAM_TRAMA:]
                    robot.recibir(trama)
                    if args.verbose:
                        log("RX " + trama.hex(" "))
            except socket.timeout:
                pass
            # --- enviar nuestra trama cada --periodo segundos ---
            if time.time() - t_envio >= args.periodo:
                t_envio = time.time()
                conn.sendall(robot.trama_salida())
            # --- prueba de corte de enlace ---
            if args.cortar_tras and time.time() - t_conn > args.cortar_tras:
                log("PRUEBA: cierro la conexion a proposito")
                return
    except (ConnectionError, OSError) as e:
        log("Conexion perdida: %s" % e)
    finally:
        conn.close()


def hilo_logica(robot):
    while True:
        robot.paso()
        time.sleep(0.02)


def servidor(args):
    robot = Robot(args)
    threading.Thread(target=hilo_logica, args=(robot,), daemon=True).start()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((args.ip, args.puerto))
    srv.listen(1)
    log("Escuchando en %s:%d  (lectura=%s, retraso=%.1fs). Ctrl+C para salir."
        % (args.ip, args.puerto, args.lectura, args.retraso))
    try:
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=hilo_conexion, args=(conn, addr, robot, args), daemon=True).start()
    except KeyboardInterrupt:
        log("Fin.")


def autoprueba(args):
    """Un 'PLC falso' hace el handshake completo contra el servidor. Sin hardware."""
    args.ip = "127.0.0.1"
    threading.Thread(target=servidor, args=(args,), daemon=True).start()
    time.sleep(0.5)
    c = socket.create_connection((args.ip, args.puerto))
    c.settimeout(0.2)
    vida = 0
    byte0 = 0
    estado = "espera"
    rb = (0, 0)
    t0 = time.time()
    log("[PLC falso] conectado; subo CajaEnLectura")
    while time.time() - t0 < 12:
        vida = (vida + 1) % 256
        c.sendall(struct.pack("8B", byte0, vida, 0, 0, 0, 0, 0, 0))
        try:
            d = c.recv(64)
            if len(d) >= 8:
                rb = struct.unpack("8B", d[-8:])[:2]
        except socket.timeout:
            pass
        r = rb[0]
        if estado == "espera" and time.time() - t0 > 1:
            byte0 |= P_CAJA_EN_LECTURA
            estado = "pidiendo"
        elif estado == "pidiendo" and r & BITS_RESULTADO:
            log("[PLC falso] veo resultado %02X -> acuso" % (r & BITS_RESULTADO))
            byte0 = (byte0 & ~P_CAJA_EN_LECTURA) | P_RESULTADO_RECIBIDO
            estado = "acuso"
        elif estado == "acuso" and not (r & BITS_RESULTADO):
            log("[PLC falso] el resultado se borro -> bajo ResultadoRecibido. OK")
            byte0 &= ~P_RESULTADO_RECIBIDO
            estado = "fin"
        time.sleep(0.1)
    log("[PLC falso] estado final: %s (debe ser 'fin')" % estado)


def main():
    ap = argparse.ArgumentParser(description="Simulador de la PC Ubuntu/ROS para probar el PLC sin robot")
    ap.add_argument("--ip", default="0.0.0.0", help="IP donde escuchar (0.0.0.0 = todas)")
    ap.add_argument("--puerto", type=int, default=2000, help="puerto TCP (def. 2000)")
    ap.add_argument("--lectura", default="negro",
                    choices=["negro", "blanco", "nosegu", "ninguna", "secuencia", "doble"],
                    help="que resultado devuelve el 'robot'")
    ap.add_argument("--orden", default="nosegu,blanco,negro",
                    help="orden para --lectura secuencia (separado por comas)")
    ap.add_argument("--retraso", type=float, default=2.0, help="seg. entre CajaEnLectura y el resultado")
    ap.add_argument("--retraso-retiro", dest="retraso_retiro", type=float, default=3.0,
                    help="seg. que tarda el robot en retirar una caja negra")
    ap.add_argument("--pulso-retiro", dest="pulso_retiro", type=float, default=1.0,
                    help="seg. que RB_RetiroCompleto se mantiene en 1")
    ap.add_argument("--periodo", type=float, default=0.1, help="seg. entre tramas enviadas al PLC")
    ap.add_argument("--timeout-vida", dest="timeout_vida", type=float, default=3.0,
                    help="seg. sin cambio de vida del PLC para avisar")
    ap.add_argument("--sin-listo", dest="sin_listo", action="store_true", help="RB_Listo = 0 siempre")
    ap.add_argument("--cortar-tras", dest="cortar_tras", type=float, default=0,
                    help="cierra la conexion tras N seg (prueba de perdida de enlace)")
    ap.add_argument("--congelar-vida-tras", dest="congelar_vida_tras", type=float, default=0,
                    help="deja de incrementar la vida tras N seg")
    ap.add_argument("-v", "--verbose", action="store_true", help="muestra cada trama recibida en hex")
    ap.add_argument("--autoprueba", action="store_true", help="prueba interna con un PLC falso")
    args = ap.parse_args()
    if args.autoprueba:
        autoprueba(args)
    else:
        servidor(args)


if __name__ == "__main__":
    main()
