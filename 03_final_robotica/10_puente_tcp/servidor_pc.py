#!/usr/bin/env python3
"""Lado PC (robot + visión) del enlace TCP con el PLC. El PLC es el cliente (TCON activo).

Hace el papel del robot en el handshake del enunciado (sec. 5.3): cuando el PLC activa
CajaEnLectura, llama a `clasificar()` (aquí simulada; luego será la visión), publica UN solo
bit de resultado hasta el acuse, y si es negra y no hay modo cíclico simula el retiro.

Uso:  python3 servidor_pc.py --puerto 2000 --resultado sec
      --no-responde  (simula robot que no contesta: el PLC debe disparar T_Robot)
"""
import argparse
import json
import random
import socket
import threading
import time

import os
import sys

import protocolo as P

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "03_final_robotica", "11_robot_integracion"))


class Robot:
    def __init__(self, resultado="blanco", retardo_lectura=0.5, retardo_retiro=1.0,
                 responde=True, clasificar=None, archivo=None, actuador=None):
        self.resultado = resultado
        self.retardo_lectura = retardo_lectura
        self.retardo_retiro = retardo_retiro
        self.responde = responde
        self.clasificar = clasificar or self._simulada
        self.archivo = archivo          # si existe, se relee cada 0,5 s para cambiar el resultado en caliente
        self._t_arch = 0.0
        self.colores_actuar = {"negro"}   # colores que disparan el actuador del brazo
        self.ciclico_en_lectura = False  # ModoCiclico CONGELADO al empezar la lectura (el modo vale en el instante de leer, no despues)
        self.registro_fn = None         # callable(color, estado_plc): deja constancia de cada lectura (color, giro, centro...)
        self.centro_fn = None           # callable -> (px, py) del centro de la caja en la camara; None = sin centrado
        self.angulo_fn = None           # callable -> giro de la caja (-45..45) para girar la muneca; None = sin giro
        self.actuador = actuador        # None = retiro simulado por tiempo; si no, objeto con retirar_caja(cancelar)
        self._cancelar = threading.Event()
        self._hilo = None
        self._retiro_res = None
        self._rearmar_visto = False
        self.forzar_nolisto = False     # B1: bajar Listo a mano
        self.forzar_dentro = False      # B5: simular brazo DENTRO de zona (FueraDeZona = 0)
        self.seq = 0
        self.frontal = None               # CamaraFrontal (opcional): decide si SIGUE la caja negra tras un paro
        self._giro_ciclo = self._centro_ciclo = None
        self.recuperacion_auto = True     # tras un paro/falla el brazo se recupera SOLO al liberarse el paro (ver recuperacion.py)
        self._emerg, self._enlace_ok, self._rec_activa = False, True, False
        self.observador = None            # interfaz v2 (solo lee)
        self.forzado = None               # MODO FORZADO (interfaz): None = decide la camara; "negro" | "blanco" | "nosafe" = resultado impuesto (giro 0, sin centrado)
        self._forzado_ciclo = False
        self.estado = "idle"
        self.t0 = 0.0
        self.ultimo = None
        self.out = self._limpio()

    def _recargar(self, ahora):
        """Cambiar el resultado SIN reiniciar el servidor: echo negro > resultado.txt
        Palabras: negro blanco nosafe sec rand dos | noresponde responde | nolisto listo | dentro fuera"""
        if not self.archivo or ahora - self._t_arch < 0.5:
            return
        self._t_arch = ahora
        try:
            with open(self.archivo, encoding="utf-8") as f:
                palabras = f.read().lower().split()
        except OSError:
            return
        for w in palabras:
            if w in ("negro", "blanco", "nosafe", "sec", "rand", "dos"):
                if w != self.resultado:
                    self.resultado, self.seq = w, 0
                    print(f"[{time.strftime('%H:%M:%S')}] resultado simulado -> {w}", flush=True)
            elif w in ("nolisto", "listo"):
                nuevo = (w == "nolisto")
                if nuevo != self.forzar_nolisto:
                    self.forzar_nolisto = nuevo
                    print(f"[{time.strftime('%H:%M:%S')}] Listo forzado a {'0 (nolisto)' if nuevo else 'normal (listo)'}", flush=True)
            elif w in ("dentro", "fuera"):
                nuevo = (w == "dentro")
                if nuevo != self.forzar_dentro:
                    self.forzar_dentro = nuevo
                    print(f"[{time.strftime('%H:%M:%S')}] brazo simulado {'DENTRO de zona (FueraDeZona=0)' if nuevo else 'FUERA de zona (normal)'}", flush=True)
            elif w in ("noresponde", "responde"):
                nuevo = (w == "responde")
                if nuevo != self.responde:
                    self.responde = nuevo
                    print(f"[{time.strftime('%H:%M:%S')}] el robot simulado ahora {'RESPONDE' if nuevo else 'NO RESPONDE'}", flush=True)
        if "rearmar" in palabras and not self._rearmar_visto:
            self._rearmar_visto = True
            self.rearmar()
        elif "rearmar" not in palabras:
            self._rearmar_visto = False

    def reiniciar(self):
        if self.estado == "falla_robot":   # el brazo puede estar a medias: solo 'rearmar' lo libera
            return
        self.out = self._limpio()
        self.estado = "idle"

    def rearmar(self):
        """Libera la falla del robot. Solo si el operador confirma que el brazo está en posición segura."""
        if self._hilo is not None and self._hilo.is_alive():
            print(f"[{time.strftime('%H:%M:%S')}] rearmar RECHAZADO: el brazo sigue ejecutando la secuencia", flush=True)
            return
        self._cancelar.clear()
        self._retiro_res = None
        self.out = self._limpio()
        self.estado = "idle"
        print(f"[{time.strftime('%H:%M:%S')}] robot REARMADO por el operador", flush=True)

    def _iniciar_retiro(self):
        self._cancelar.clear()
        self._retiro_res = None

        def hilo():
            try:
                import inspect
                ang = None
                try:
                    ang = 0.0 if self._forzado_ciclo else (self.angulo_fn() if self.angulo_fn else None)
                except Exception as e:  # noqa: BLE001
                    print(f"[{time.strftime('%H:%M:%S')}] giro de la caja no disponible: {e}", flush=True)
                params = inspect.signature(self.actuador.retirar_caja).parameters
                if "centro_px" in params:
                    centro = None
                    try:
                        centro = None if self._forzado_ciclo else (self.centro_fn() if self.centro_fn else None)
                    except Exception as e:  # noqa: BLE001
                        print(f"[{time.strftime('%H:%M:%S')}] centro de la caja no disponible: {e}", flush=True)
                    self._giro_ciclo, self._centro_ciclo = ang, centro        # se recuerdan para poder CONTINUAR la recogida tras un paro
                    self._retiro_res = self.actuador.retirar_caja(self._cancelar, ang_caja=ang, centro_px=centro)
                elif "ang_caja" in params:
                    self._retiro_res = self.actuador.retirar_caja(self._cancelar, ang_caja=ang)
                else:
                    self._retiro_res = self.actuador.retirar_caja(self._cancelar)
            except Exception as ex:   # cualquier fallo = falla del robot, nunca éxito
                self._retiro_res = (False, f"excepción: {ex}")
        self._hilo = threading.Thread(target=hilo, daemon=True)
        self._hilo.start()

    def _falla(self, motivo):
        self._cancelar.set()
        self.estado = "falla_robot"
        self.out = self._limpio()
        self.out["Listo"] = False
        self.out["FueraDeZona"] = False    # no se sabe dónde está el brazo
        print(f"[{time.strftime('%H:%M:%S')}] FALLA DEL ROBOT: {motivo}", flush=True)
        self._recuperar_auto()

    def _recuperar_auto(self):
        """Recuperacion tras un PARO/falla con el brazo fuera de su pose inicial.
          - al liberarse el paro del PLC (3 s seguidos) y estar el controlador listo:
              * SIN caja negra a la vista -> vuelve SOLO a la pose inicial
              * CON caja negra a la vista (o llevando la caja) -> espera el boton del panel: «Volver a pose inicial» / «Continuar con el recojo»
                (sin panel, en modo terminal, continua sola)
          - si el operador pulsa un boton antes de liberarse el paro, la decision se ejecuta en cuanto se libere."""
        if not self.recuperacion_auto or self.actuador is None or not hasattr(self.actuador, "recuperar") or self._rec_activa:
            return
        self._rec_activa = True
        ctl = getattr(self.actuador, "control", None)
        if ctl is not None:
            ctl.paro_iniciar("PARO: el brazo se detuvo fuera de su pose inicial")

        def hilo():
            try:
                t_fin = time.monotonic() + 90
                while self._hilo is not None and self._hilo.is_alive() and time.monotonic() < t_fin:
                    time.sleep(0.3)
                libre_desde, avisado = None, False
                while self.estado == "falla_robot":
                    ahora = time.monotonic()
                    if self._emerg or not self._enlace_ok:
                        libre_desde = None
                        if not avisado:
                            print(f"[{time.strftime('%H:%M:%S')}] PARO: esperando a que se libere el paro/emergencia del PLC…", flush=True)
                            avisado = True
                    else:
                        libre_desde = libre_desde or ahora
                    listo = libre_desde is not None and ahora - libre_desde >= 3.0
                    if listo:
                        try:
                            e = self.actuador.cliente.leer_estado(con_juntas=False)
                            listo = e["opmode"] == "AUTO" and e["ctrlstate"] == "motoron" and e["exec"] == "running"
                        except Exception:  # noqa: BLE001
                            listo = False
                    if listo:
                        break
                    time.sleep(1.0)
                if self.estado != "falla_robot":
                    return                            # alguien lo rearmo a mano
                caja = False
                try:
                    if self.frontal is not None:
                        caja = self.frontal.ve_caja_negra()          # la camara FRONTAL decide: sigue viendo la caja negra -> continuar la recogida
                    else:
                        caja = self.clasificar() == "negro"
                except Exception:  # noqa: BLE001
                    pass
                ang = centro = None
                try:
                    ang = self.angulo_fn() if self.angulo_fn else None
                    centro = self.centro_fn() if self.centro_fn else None
                except Exception:  # noqa: BLE001
                    pass
                ang = ang if ang is not None else self._giro_ciclo           # el brazo puede tapar la camara de arriba: se usa el giro del ciclo
                centro = centro if centro is not None else self._centro_ciclo
                cliente = self.actuador.cliente
                try:
                    import recuperacion as RC
                    q = [float(v) for v in cliente.joints_deg()]
                    cerrada = bool(self.actuador.pinza is not None and self.actuador.pinza.estado() == 1)
                    plan = RC.planificar(q, self.actuador.poses, cerrada, bool(caja and ang is not None))
                except Exception as ex:  # noqa: BLE001
                    plan, cerrada = {"accion": "imposible", "motivo": str(ex)}, False
                accion = plan["accion"]
                print(f"[{time.strftime('%H:%M:%S')}] PARO liberado | caja negra a la vista: {'SI' if caja else 'no'} | {plan['motivo']}", flush=True)
                forzar = None
                if accion in ("continuar_recogida", "continuar_llevando") and ctl is not None:
                    ctl.paro_set(caja_negra=bool(caja), pinza_cerrada=cerrada, puede_inicio=not cerrada, puede_continuar=True, esperando=True,
                                 texto=("PARO LIBERADO: el brazo lleva la caja; debe continuar hasta el destino." if cerrada else
                                        "PARO LIBERADO: se ve la caja negra. ¿Volver a la pose inicial o continuar con el recojo?"))
                    while self.estado == "falla_robot" and ctl.paro_decision() is None:
                        time.sleep(0.3)
                    forzar = ctl.paro_decision()
                    if self.estado != "falla_robot":
                        return
                elif ctl is not None and ctl.paro_decision() == "inicio":
                    forzar = "inicio"
                self._cancelar.clear()
                if ctl is not None:
                    ctl.cancelar.clear()
                    ctl.paro_set(esperando=False, texto="Recuperando…")
                ok, msg = self.actuador.recuperar(self._cancelar, caja_negra=bool(caja), ang_caja=ang, centro_px=centro, forzar=forzar)
                print(f"[{time.strftime('%H:%M:%S')}] RECUPERACION {'OK' if ok else 'FALLO'}: {msg}", flush=True)
                if ctl is not None:
                    ctl.mensaje("info" if ok else "falla", "Recuperacion: " + msg)
                if ok:
                    self.rearmar()
            except Exception as ex:  # noqa: BLE001
                print(f"[{time.strftime('%H:%M:%S')}] RECUPERACION con excepcion: {ex}", flush=True)
            finally:
                if ctl is not None:
                    ctl.paro_fin()
                self._rec_activa = False
        threading.Thread(target=hilo, daemon=True).start()

    @staticmethod
    def _limpio():
        return {"Listo": True, "ResNegro": False, "ResBlanco": False, "ResNoSeguro": False,
                "RetiroCompleto": False, "FueraDeZona": True}

    def _simulada(self):
        m = self.resultado
        if m == "rand":
            r = random.random()
            return "negro" if r < 0.45 else ("blanco" if r < 0.8 else "nosafe")
        if m == "sec":
            self.seq += 1
            return "nosafe" if self.seq <= 2 else "blanco"
        return m

    def paso(self, plc, ahora, enlace_ok=True):
        self._recargar(ahora)
        self._paso(plc, ahora, enlace_ok)
        if self.forzar_nolisto:
            self.out["Listo"] = False
        if self.forzar_dentro:
            self.out["FueraDeZona"] = False
        if self.observador is not None:
            try:
                self.observador.paso(plc, self.out, self.estado, enlace_ok)
            except Exception:  # noqa: BLE001  (la interfaz nunca debe afectar al enlace con el PLC)
                pass

    def _paso(self, plc, ahora, enlace_ok=True):
        o = self.out
        self._emerg, self._enlace_ok = bool(plc["Emergencia"]), bool(enlace_ok)
        if self.estado == "falla_robot":
            self.out["Listo"] = False
            self.out["FueraDeZona"] = False
            self.out["RetiroCompleto"] = False
            return
        if self.actuador is not None and self.estado == "retirando" and (not enlace_ok or plc["Emergencia"]):
            self._falla("enlace perdido o emergencia durante el retiro")
            return
        if not enlace_ok:  # el PLC dejó de enviar: el robot se declara no listo y se queda quieto
            self.out = self._limpio()
            self.out["Listo"] = False
            self.estado = "idle"
            return
        o["Listo"] = True
        if plc["Emergencia"]:
            self.out = self._limpio()
            self.estado = "idle"
            return
        e = self.estado
        if e == "idle":
            o["FueraDeZona"] = True
            if plc["CajaEnLectura"] and self.responde:
                self.ciclico_en_lectura = bool(plc["ModoCiclico"])
                self.estado, self.t0 = "leyendo", ahora
                o["FueraDeZona"] = False
        elif e == "leyendo":
            o["FueraDeZona"] = False
            if ahora - self.t0 >= self.retardo_lectura:
                self._forzado_ciclo = self.forzado is not None
                r = self.forzado if self._forzado_ciclo else self.clasificar()
                if (r == "negro" and not self._forzado_ciclo and not self.ciclico_en_lectura and r in self.colores_actuar
                        and self.actuador is not None and hasattr(self.actuador, "plan_viable")):
                    ang = centro = None
                    try:        # si el brazo NO alcanza la caja donde esta, se manda NO SEGURO (el PLC la recircula) en vez de dejar que el robot falle
                        ang = self.angulo_fn() if self.angulo_fn else None
                        centro = self.centro_fn() if self.centro_fn else None
                        viable, motivo = self.actuador.plan_viable(ang, centro)
                    except Exception as ex:  # noqa: BLE001
                        viable, motivo = False, f"{type(ex).__name__}: {ex}"
                    if not viable:
                        print(f"[{time.strftime('%H:%M:%S')}] CAJA FUERA DE ALCANCE del brazo (centro={centro}, giro={ang}): {motivo} -> se manda NO SEGURO para recircularla; acomoda la caja cerca del centro de lectura", flush=True)
                        r = "nosafe"
                self.ultimo = r
                if self._forzado_ciclo:
                    actua = r in self.colores_actuar and not self.ciclico_en_lectura
                    print(f"[{time.strftime('%H:%M:%S')}] LECTURA FORZADA -> PLC: {r.upper()} (modo forzado, sin camara) | ciclico={'si' if self.ciclico_en_lectura else 'no'} | brazo={'ACTUA' if actua else 'no actua'}", flush=True)
                    if self.observador is not None:
                        try:
                            self.observador.lectura_hecha({"giro_grados": 0.0, "centro_px": None, "modo_ciclico": self.ciclico_en_lectura, "el_brazo_actuara": actua, "forzado": True}, r)
                        except Exception:  # noqa: BLE001
                            pass
                elif self.registro_fn is not None:
                    try:
                        self.registro_fn(r, dict(plc, ModoCiclico=self.ciclico_en_lectura))
                    except Exception as e:  # noqa: BLE001
                        print(f"[{time.strftime('%H:%M:%S')}] no se pudo registrar la lectura: {e}", flush=True)
                if r == "negro":
                    o["ResNegro"] = True
                elif r == "blanco":
                    o["ResBlanco"] = True
                elif r == "dos":  # error de prueba: dos bits a la vez
                    o["ResNegro"] = o["ResBlanco"] = True
                else:
                    o["ResNoSeguro"] = True
                self.estado = "publicado"
        elif e == "publicado":
            if plc["ResultadoRecibido"]:
                o["ResNegro"] = o["ResBlanco"] = o["ResNoSeguro"] = False
                self.estado = "limpiando"
        elif e == "limpiando":
            if not plc["ResultadoRecibido"]:
                if self.ultimo in self.colores_actuar and not self.ciclico_en_lectura:
                    self.estado, self.t0 = "retirando", ahora
                    if self.actuador is not None:
                        self._iniciar_retiro()
                else:
                    self.estado = "idle"
        elif e == "retirando":
            o["FueraDeZona"] = False
            if self.actuador is None:
                if ahora - self.t0 >= self.retardo_retiro:
                    o["RetiroCompleto"] = True
                    o["FueraDeZona"] = True
                    self.estado, self.t0 = "hecho", ahora
            elif self._retiro_res is not None:
                ok, msg = self._retiro_res
                if ok:
                    print(f"[{time.strftime('%H:%M:%S')}] retiro OK: {msg}", flush=True)
                    o["RetiroCompleto"] = True
                    o["FueraDeZona"] = True
                    self.estado, self.t0 = "hecho", ahora
                else:
                    self._falla(msg)
        elif e == "hecho":
            if ahora - self.t0 >= 1.0:
                o["RetiroCompleto"] = False
                self.estado = "idle"


class ServidorPuente:
    def __init__(self, robot, host="0.0.0.0", puerto=2000, periodo=0.1, timeout_enlace=0.5, verbose=False):
        self.robot, self.host, self.puerto = robot, host, puerto
        self.periodo, self.timeout_enlace = periodo, timeout_enlace
        self.verbose = verbose
        self.sock = None
        self.activo = False
        self.conexiones = 0
        self.log = []
        self._conn = None

    def iniciar(self):
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.puerto))
        self.puerto = self.sock.getsockname()[1]
        self.sock.listen(1)
        self.sock.settimeout(0.2)
        self.activo = True
        threading.Thread(target=self._aceptar, daemon=True).start()
        return self.puerto

    def detener(self):
        self.activo = False
        try:
            self.sock.close()
        except OSError:
            pass

    def _aceptar(self):
        while self.activo:
            try:
                c, addr = self.sock.accept()
            except (socket.timeout, OSError):
                continue
            self.conexiones += 1
            try:
                c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # no retener tramas pequeñas
            except OSError:
                pass
            viejo, self._conn = self._conn, c   # una sola conexión activa: la nueva reemplaza a la vieja
            if viejo is not None:
                try:
                    viejo.close()
                except OSError:
                    pass
            self.robot.reiniciar()
            self.log.append(f"conexión de {addr}")
            print(f"[{time.strftime('%H:%M:%S')}] PLC conectado desde {addr[0]}:{addr[1]}", flush=True)
            threading.Thread(target=self._atender, args=(c,), daemon=True).start()

    def _atender(self, c):
        c.settimeout(self.periodo)
        dec = P.Decodificador()
        plc = {k: False for k in P.PLC_BITS}
        ultimo_rx = time.monotonic()
        seq = 0
        prox = time.monotonic()
        vp, vr = None, None
        ult_trama, n_tramas, n_huecos, hueco_max = time.monotonic(), 0, 0, 0.0
        prox_est = time.monotonic() + 10.0
        while self.activo and self._conn is c:
            try:
                datos = c.recv(64)
                if not datos:
                    break
                if hasattr(socket, "TCP_QUICKACK"):   # confirmar al instante (en Linux hay que repetirlo tras cada recv)
                    try:
                        c.setsockopt(socket.IPPROTO_TCP, socket.TCP_QUICKACK, 1)
                    except OSError:
                        pass
                for _, bits in dec.alimentar(datos):
                    plc = P.desempaquetar(bits, P.PLC_BITS)
                    ultimo_rx = time.monotonic()
                    hueco = ultimo_rx - ult_trama
                    ult_trama = ultimo_rx
                    n_tramas += 1
                    hueco_max = max(hueco_max, hueco)
                    if hueco > 0.3:
                        n_huecos += 1
            except socket.timeout:
                pass
            except OSError:
                break
            ahora = time.monotonic()
            if self.verbose and ahora >= prox_est:
                print(f"[{time.strftime('%H:%M:%S')}] estadística 10 s: tramas del PLC={n_tramas} "
                      f"(~{n_tramas / 10:.1f}/s), huecos>0.3 s={n_huecos}, hueco máx={hueco_max:.2f} s", flush=True)
                n_tramas, n_huecos, hueco_max, prox_est = 0, 0, 0.0, ahora + 10.0
            if ahora >= prox:
                prox = ahora + self.periodo
                self.robot.paso(plc, ahora, enlace_ok=(ahora - ultimo_rx) < self.timeout_enlace)
                if self.verbose:
                    sp = [k for k, v in plc.items() if v]
                    sr = [k for k, v in self.robot.out.items() if v]
                    if sp != vp:
                        print(f"[{time.strftime('%H:%M:%S')}] PLC -> PC : {sp or '-'}", flush=True)
                        vp = sp
                    if sr != vr:
                        print(f"[{time.strftime('%H:%M:%S')}] PC -> PLC : {sr or '-'}  (estado robot: {self.robot.estado})", flush=True)
                        vr = sr
                seq = (seq + 1) & 0xFF
                try:
                    c.sendall(P.codificar(seq, P.empaquetar(self.robot.out, P.RB_BITS)))
                except OSError:
                    break
        c.close()
        self.log.append("conexión cerrada")
        print(f"[{time.strftime('%H:%M:%S')}] conexión cerrada", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="0.0.0.0", help="IP de la PC en la red del PLC (p. ej. 192.168.125.50): escuchar solo ahí")
    ap.add_argument("--puerto", type=int, default=2000)
    ap.add_argument("--resultado", default="blanco", choices=["negro", "blanco", "nosafe", "sec", "rand", "dos"])
    ap.add_argument("--retardo-lectura", type=float, default=1.5)
    ap.add_argument("--no-responde", action="store_true")
    ap.add_argument("--robot", default="sim", choices=["sim", "rws-dry", "rws-real", "sobre-caja-seco", "sobre-caja-real", "transporte-seco", "transporte-real"],
                    help="sim: retiro simulado por tiempo | rws-dry: ensayo en seco de la secuencia de poses (no mueve nada) | rws-real: NO disponible todavía")
    ap.add_argument("--actuar-con", default="negro", choices=["negro", "blanco", "ambos"],
                    help="que color de caja dispara el movimiento del brazo (proyecto: solo la NEGRA; 'blanco'/'ambos' solo para pruebas)")
    ap.add_argument("--pinza", default="ninguna", choices=["ninguna", "seco", "real"],
                    help="pinza neumatica en el ciclo sobre-caja: seco = muestra las escrituras sin hacerlas; real = escribe la DO (solo con sobre-caja-real)")
    ap.add_argument("--pinza-senal", help="salida DO de la valvula de la pinza (p. ej. DO3), tal como esta cableada")
    ap.add_argument("--pinza-tipo", default="mono", choices=["mono", "bi"])
    ap.add_argument("--pinza-senal-abrir", help="segunda DO si la valvula es biestable")
    ap.add_argument("--poses", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "03_final_robotica", "11_robot_integracion", "poses_robot.json"))
    ap.add_argument("--sin-vigilancia", action="store_true",
                    help="transporte con camara: SIN vigilar intrusos (manos) alrededor de la caja antes de mover, bajar y cerrar la pinza (por defecto SI vigila)")
    ap.add_argument("--dashboard", type=int, default=None, metavar="PUERTO",
                    help="levanta el PANEL web (gemelo digital, camara en vivo, registros) en ese puerto; SOLO LECTURA, comparte la camara y los datos de este servidor")
    ap.add_argument("--interfaz", type=int, default=None, metavar="PUERTO",
                    help="interfaz web v2 (15_interfaz): solo OBSERVA y tiene PARAR y VOLVER A CERO; sin armado ni permisos; las confirmaciones AUTORIZO siguen en la terminal")
    ap.add_argument("--config-interfaz", default=None, metavar="JSON", help="configuracion que le impone el lanzador a la interfaz (camaras visibles, forzado, rutas sin probar, rutas iniciales)")
    ap.add_argument("--no-abrir", action="store_true", help="con --interfaz: no abrir el navegador automaticamente")
    ap.add_argument("--interfaz-host", default="127.0.0.1", help="interfaz de red de la interfaz web (127.0.0.1 = solo este equipo)")
    ap.add_argument("--alarma-vueltas", type=int, default=5, help="vueltas seguidas de una caja NO IDENTIFICADA antes de la alarma del panel")
    ap.add_argument("--dashboard-host", default="127.0.0.1", help="interfaz del panel (127.0.0.1 = solo este equipo)")
    ap.add_argument("--camara-frontal", action="store_true", help="usa la CAMARA FRONTAL (14_camara_frontal): si deja de ver la caja negra mientras el brazo va a recogerla, vuelve a la pose inicial; tras un paro, si sigue viendola, continua la recogida")
    ap.add_argument("--velocidad", type=float, default=None, metavar="PCT",
                    help="velocidad efectiva del brazo (5..50 %% de la ficha ABB) con el parche de velocidad programable; sin esta opcion queda en el valor del modulo (5 %%). No pasa del tope del GO de hoy")
    ap.add_argument("--sin-permiso", action="store_true", help="el brazo baja SIN preguntar el permiso s/n en la terminal (para pruebas/videos con docente y seta)")
    ap.add_argument("--sin-recuperacion", action="store_true", help="NO recuperar sola la posicion del brazo tras un paro/falla (por defecto SI: vuelve a la pose inicial o continua la recogida)")
    ap.add_argument("--clasificador", default="simulado", choices=["simulado", "camara"],
                    help="simulado: el color sale de --resultado / resultado.txt | camara: la camara 1 clasifica la caja en la lectura "
                         "(punto + cuadrado de 52 mm; ante la duda 'nosafe'). Ocupa /dev/video0")
    ap.add_argument("--ver-camara", action="store_true", help="con --clasificador camara: abre una ventana con lo que ve y decide la camara (q cierra solo la ventana)")
    ap.add_argument("--archivo", default="resultado.txt",
                    help="archivo que se relee para cambiar el resultado en caliente (echo negro > resultado.txt)")
    ap.add_argument("--timeout-enlace", type=float, default=2.0,
                    help="segundos sin tramas del PLC antes de bajar Listo (2.0 por defecto, porque el PLC manda a ráfagas; 0.5 es lo estricto)")
    a = ap.parse_args()
    try:
        with open(a.archivo, "w", encoding="utf-8") as f:
            f.write(a.resultado + (" noresponde" if a.no_responde else "") + "\n")
    except OSError:
        a.archivo = None
    actuador = None
    if a.robot == "rws-real":
        raise SystemExit("rws-real NO está disponible: faltan las puertas R0-R4 (ejes sincronizados, programa VEVAS cargado, pinza, poses, docente). Ver 11_robot_integracion/PLAN_INTEGRACION_BRAZO.md")
    if a.robot in ("sobre-caja-seco", "sobre-caja-real", "transporte-seco", "transporte-real"):
        transporte = a.robot.startswith("transporte")
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "03_final_robotica", "11_robot_integracion"))
        import actuador_sobre_caja as ASC
        poses = ASC.cargar_poses()
        pinza = None
        if a.pinza != "ninguna":
            import pinza as PZ
            if a.pinza == "real" and not a.robot.endswith("-real"):
                raise SystemExit("--pinza real solo se permite con --robot sobre-caja-real o transporte-real")
            if not a.pinza_senal:
                raise SystemExit("--pinza necesita --pinza-senal DOn (la salida cableada a la valvula)")
        Act = ASC.ActuadorTransporte if transporte else ASC.ActuadorSobreCaja
        control = None
        PANEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "12_dashboard")
        if a.dashboard and transporte and not os.path.isdir(PANEL_DIR):
            print("AVISO: --dashboard pedido, pero no hay panel (la interfaz v1 esta archivada en _archivo/): se usan las confirmaciones de la TERMINAL y no hay panel.", flush=True)
        elif a.interfaz and transporte:
            import control_ciclo as CTRL
            control = CTRL.Control("vivo")                # solo PARAR y estado; pedir_permiso devuelve True siempre (sin permisos)
        elif a.dashboard and transporte:
            try:                                          # control desde un panel web: armado, permiso, ruta, parar (reemplaza los input() de la terminal)
                import control_ciclo as CTRL
                control = CTRL.Control("vivo")
            except Exception as ex:  # noqa: BLE001
                print(f"AVISO: control web no disponible ({type(ex).__name__}: {ex}); se usan las confirmaciones de la terminal", flush=True)
        if a.robot.endswith("-seco"):
            if a.pinza == "seco":
                pinza = PZ.PinzaDO(None, a.pinza_tipo, a.pinza_senal, a.pinza_senal_abrir, dry_run=True)
            actuador = Act(None, poses, dry_run=True, pinza=pinza, **({'control': control, 'permiso': control.pedir_permiso} if (transporte and control is not None and a.interfaz) else {}))
            print("Brazo AUTONOMO en SECO: la vision dispara el recorrido pero NO se mueve nada.")
        else:
            import datetime
            import json as _json
            repo = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
            try:
                ev = _json.load(open(os.path.join(repo, "evidencia_c02.json")))
                go = _json.load(open(os.path.join(repo, "GO_VEVAS.json")))
            except (OSError, ValueError):
                raise SystemExit("sobre-caja-real: faltan evidencia_c02.json o GO_VEVAS.json del repo de Flor")
            if not ev.get("ok") or go.get("decision") != "GO" or go.get("fecha") != datetime.date.today().isoformat():
                raise SystemExit("sobre-caja-real: hace falta C02 verificado y el GO DE HOY (crear_go.py)")
            print("ATENCION: con este modo el BRAZO REAL SE MUEVE SOLO cuando la vision detecta una caja "
                  f"({a.actuar_con}). Condiciones: AUTO con motores ON y servidor VEVAS activo, docente presente, "
                  "zona libre y una persona con la mano en el paro de emergencia.\n"
                  "OJO: el PLC espera T_Robot = 15 s y el recorrido dura ~30 s: ampliar T_Robot (>= 45 s) antes, "
                  "o el PLC declarara falla mientras el brazo se mueve.")
            if a.interfaz:
                print("INTERFAZ: sin confirmaciones por terminal (decision del operador). Siguen vigentes C02 verificado y el GO de hoy, el docente y la seta.", flush=True)
            elif control is not None:
                print("CONTROL WEB: el armado (AUTORIZO / AUTORIZO PINZA / lista de verificacion) y los permisos se dan en el PANEL; sin armar el brazo no se mueve.", flush=True)
            elif input("Escribe AUTORIZO para continuar: ").strip() != "AUTORIZO":
                raise SystemExit("cancelado")
            sys.path.insert(0, repo)
            from vevas.rws_cliente import Cliente
            cli = Cliente(ip="192.168.125.1")
            if a.velocidad is not None:
                sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "03_final_robotica", "11_robot_integracion"))
                import velocidad as VEL
                try:
                    real = VEL.fijar(cli, a.velocidad)
                except Exception as ex:  # noqa: BLE001
                    raise SystemExit(f"NO se pudo programar la velocidad {a.velocidad:g} %: {ex}")
                print(f"VELOCIDAD programada: {real:.1f} % de la ficha ABB (tope del GO de hoy: {VEL.go_tope()}).", flush=True)
            if a.pinza != "ninguna":
                pinza = PZ.PinzaDO(cli, a.pinza_tipo, a.pinza_senal, a.pinza_senal_abrir, dry_run=(a.pinza == "seco"))
                if a.pinza == "real":
                    problemas = pinza.comprobar()
                    if problemas or pinza.estado() != 0:
                        raise SystemExit("pinza: " + "; ".join(problemas or [f"{a.pinza_senal} ya esta en 1 (se espera 0 = abierta)"]))
                    print(f"PINZA REAL: la DO {a.pinza_senal} cerrara la pinza. Valvula monoestable: si se pierde la señal la pinza ABRE "
                          "y la caja cae. Necesita aire a 4 bar y la salida cableada a la bobina (con el docente).")
                    if control is None and not a.interfaz and input("Escribe AUTORIZO PINZA para continuar: ").strip() != "AUTORIZO PINZA":
                        raise SystemExit("cancelado")
            if transporte and control is not None and not a.interfaz:
                print("TRANSPORTE con control WEB: se ARMA en el panel; por defecto el brazo baja SOLO (la vigilancia de zona y la camara lateral sustituyen al permiso); "
                      "el permiso se pide en el panel si lo activas. Windows debe haber ampliado T_Robot.")
            elif transporte:
                print("TRANSPORTE: el brazo pedira UN solo PERMISO en esta terminal: antes de bajar 35 mm (centrado por la camara); despues agarra, lleva, suelta y vuelve solo. "
                      "Mientras espera, el servidor sigue hablando con el PLC: Windows debe haber ampliado T_Robot (los permisos suman tiempo).")
            if transporte and control is not None:
                actuador = Act(cli, poses, dry_run=False, pinza=pinza, permiso=control.pedir_permiso, control=control)
            elif transporte and a.sin_permiso:
                actuador = Act(cli, poses, dry_run=False, pinza=pinza, permiso=lambda p: True)
            else:
                actuador = Act(cli, poses, dry_run=False, pinza=pinza)
    if a.robot == "rws-dry":
        import robot_integracion as RI
        cfg = RI.cargar_poses(a.poses)
        problemas = RI.validar_poses(cfg, necesita_pinza=False)
        if problemas:
            raise SystemExit("poses no válidas para el ensayo en seco:\n  - " + "\n  - ".join(problemas))
        print(f"Tiempo mínimo estimado del retiro: {RI.estimar_tiempo(cfg):.0f} s (velocidad C02 al 5 %)")
        actuador = RI.RobotRWS(None, cfg, dry_run=True)
    clasificar, cam = None, None
    if a.clasificador == "camara":
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "04_final_vision", "05_vision"))
        from clasificador_camara import ClasificadorCamara
        try:                                          # varias camaras: cenital (color/giro) + lateral (solo HAY/NO HAY caja); camaras.json
            if a.camara_frontal:
                raise RuntimeError("con --camara-frontal la webcam la usa la camara frontal: se omite la lateral antigua")
            import camaras as CAMS
            cam = CAMS.abrir_camaras()
            if getattr(cam, "errores", None):
                print(f"AVISO camaras: {cam.errores}", flush=True)
        except Exception as ex:  # noqa: BLE001
            print(f"AVISO: camaras.json no se pudo usar ({type(ex).__name__}: {ex}); solo la camara 1", flush=True)
            cam = ClasificadorCamara()
        cam.mostrar = bool(a.ver_camara)
        clasificar = cam.clasificar
        print("Clasificador: CAMARA 1 (el color ya NO sale de resultado.txt; 'resultado negro/blanco' no tiene efecto)")
    robot = Robot(a.resultado, a.retardo_lectura, responde=not a.no_responde, archivo=a.archivo, actuador=actuador,
                  clasificar=clasificar)
    robot.recuperacion_auto = not a.sin_recuperacion
    if a.camara_frontal:
        try:
            from camara_frontal import CamaraFrontal
            fr = CamaraFrontal()
            robot.frontal = fr
            if actuador is not None and hasattr(actuador, "frontal"):
                actuador.frontal = fr
            print("CAMARA FRONTAL activa: si deja de ver la caja NEGRA mientras el brazo va a recogerla, vuelve a la pose inicial; tras un paro, si SIGUE viendola, continua la recogida.", flush=True)
        except Exception as ex:  # noqa: BLE001
            print(f"AVISO: la camara frontal no arranco ({type(ex).__name__}: {ex}); el servidor sigue sin ella", flush=True)
    robot.colores_actuar = {"negro", "blanco"} if a.actuar_con == "ambos" else {a.actuar_con}
    if cam is not None:
        robot.angulo_fn = cam.ultimo_angulo
        if actuador is not None and hasattr(actuador, "vigilante"):
            if a.sin_vigilancia or a.interfaz:
                print("AVISO: SIN vigilancia de intrusos (--sin-vigilancia o --interfaz: sin pausas de verificacion): solo protege la seta.")
            else:
                from zona_libre import ZonaLibre
                actuador.vigilante = ZonaLibre(cam)
                if getattr(actuador, "control", None) is not None:
                    actuador.control.vigilancia_disponible = True
            lat = getattr(cam, "lateral", None)
            if lat is not None and hasattr(actuador, "presencia"):
                try:
                    actuador.presencia = cam.presencia_caja()
                    if getattr(actuador, "control", None) is not None:
                        actuador.control.presencia_disponible = True
                    print("CAMARA LATERAL activa: confirma que HAY caja (se activa en el panel despues de calibrarla).", flush=True)
                except Exception as ex:  # noqa: BLE001
                    print(f"AVISO: presencia lateral no disponible ({ex})", flush=True)
                print("VIGILANCIA DE ZONA activa: antes de mover, antes de bajar y antes de cerrar la pinza la camara comprueba que nada entre alrededor de la caja "
                      "(capa extra; NO reemplaza la seta).")
        robot.centro_fn = lambda: (tuple(cam.ultima_info["centro_px"]) if cam.ultima_info and cam.ultima_info.get("centro_px") else None)
        carpeta = os.path.dirname(os.path.abspath(__file__))

        def registrar(color, plc):
            info = dict(cam.ultima_info or {})
            bit = {"negro": "ResNegro", "blanco": "ResBlanco"}.get(color, "ResNoSeguro")
            actua = color in robot.colores_actuar and not plc.get("ModoCiclico")
            info.update({"hora": time.strftime("%Y-%m-%d %H:%M:%S"), "color_enviado_al_plc": color, "bit_al_plc": bit,
                         "modo_ciclico": bool(plc.get("ModoCiclico")), "el_brazo_actuara": bool(actua)})
            with open(os.path.join(carpeta, "ultima_lectura.json"), "w", encoding="utf-8") as f:
                json.dump(info, f, ensure_ascii=False, indent=1)
            with open(os.path.join(carpeta, "lecturas.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(info, ensure_ascii=False) + "\n")
            g = info.get("giro_grados")
            print(f"[{time.strftime('%H:%M:%S')}] LECTURA -> PLC: {color.upper()} ({bit}) | giro={'-' if g is None else format(g, '+.0f')} "
                  f"| centro={info.get('centro_px', '-')} | ciclico={'si' if plc.get('ModoCiclico') else 'no'} | brazo={'ACTUA' if actua else 'no actua'}",
                  flush=True)
        def registrar_y_publicar(color, plc):
            registrar(color, plc)
            if robot.observador is not None:
                try:
                    robot.observador.lectura_hecha(dict(cam.ultima_info or {}, modo_ciclico=bool(plc.get("ModoCiclico")),
                                                        el_brazo_actuara=(color in robot.colores_actuar and not plc.get("ModoCiclico"))), color)
                except Exception:  # noqa: BLE001
                    pass
        robot.registro_fn = registrar_y_publicar

        def vigilar_fps():
            while True:
                time.sleep(10.0)
                print(f"[{time.strftime('%H:%M:%S')}] camara 1: {getattr(cam, 'fps', 0):.1f} cuadros/s clasificados, {getattr(cam, 'ms_cuadro', 0):.0f} ms por cuadro "
                      f"(ventana de votos {cam.ventana_s():.1f} s)" if hasattr(cam, "ventana_s") else "", flush=True)
        if hasattr(cam, "ventana_s"):
            threading.Thread(target=vigilar_fps, daemon=True).start()
    if a.dashboard and not os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "12_dashboard")):
        print("AVISO: no hay panel que levantar (interfaz v1 archivada); el servidor sigue sin panel.", flush=True)
    elif a.dashboard:
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "12_dashboard"))
            import dashboard as DB
            est = DB.Estado("vivo", a.alarma_vueltas)
            ctl = getattr(actuador, "control", None)
            if ctl is not None:
                try:
                    ctl.rutas = DB.rutas_para_panel()
                except Exception as ex:  # noqa: BLE001
                    print(f"AVISO: no se pudieron calcular las rutas alternativas ({ex}); solo la enseñada", flush=True)
                    ctl.rutas = [{"id": "ensenada", "nombre": "Enseñada", "criterio": "probada en el robot real", "descripcion": "", "probada_en_real": True, "valida": True, "avisos": [], "metricas": {}}]
                ctl.callbacks["rearmar"] = lambda: (robot.rearmar(), (True, "rearme pedido: el robot queda libre si el brazo no se mueve"))[1]
            if ctl is not None and getattr(actuador, "cliente", None) is not None:
                import inicio_web as IW

                def inicio_desde_panel():
                    if ctl.ocupado:
                        return False, "hay un ciclo en curso"
                    ctl.ciclo(True)

                    def hilo():
                        try:
                            ok, msg = IW.llevar_a_inicio(actuador.cliente, actuador.poses, actuador.pinza, ctl.cancelar)
                        except Exception as ex:  # noqa: BLE001
                            ok, msg = False, f"{type(ex).__name__}: {ex}"
                        finally:
                            ctl.ciclo(False)
                        ctl.mensaje("info" if ok else "falla", "Pose inicial: " + msg)
                        print(f"[{time.strftime('%H:%M:%S')}] POSE INICIAL (panel): {msg}", flush=True)
                    threading.Thread(target=hilo, daemon=True).start()
                    return True, "llevando el brazo a la pose inicial (mira el gemelo)"
                ctl.callbacks["inicio"] = inicio_desde_panel
            panel = DB.Panel(est, a.dashboard, a.dashboard_host, DB.CamaraFuente(cam), None, ctl, getattr(cam, "lateral", None))
            sys.stdout = DB.Tee(sys.stdout, est)          # el panel lee lo que imprime este servidor (sin abrir sesiones RWS propias)
            est.evento("panel conectado a este servidor (EN VIVO)", "info")
            if cam is not None:
                est.camara["ok"] = True

                def vigilar_panel():
                    n_ant = getattr(cam, "_n", 0)
                    while True:
                        time.sleep(1.0)
                        n_ya = getattr(cam, "_n", 0)
                        est.camara["fps"], n_ant = n_ya - n_ant, n_ya      # cuadros clasificados por segundo (si baja de ~8 el clasificador se queda sin votos)
                        est.camara["movida"] = bool(cam.camara_movida)
                        vig = getattr(actuador, "vigilante", None)
                        est.zona_px = None if vig is None else vig.ultimo_conteo
                threading.Thread(target=vigilar_panel, daemon=True).start()
            panel.arrancar()
        except Exception as ex:  # noqa: BLE001  (el panel es opcional: nunca debe impedir que el servidor del PLC arranque)
            print(f"AVISO: el panel no arranco ({type(ex).__name__}: {ex}); el servidor sigue sin panel", flush=True)
    if a.interfaz:
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "03_final_robotica", "15_interfaz"))
            import interfaz as IF
            ctl = getattr(actuador, "control", None)
            cfg_if = IF.cargar_config(a.config_interfaz)
            if ctl is not None:
                ctl.ruta, ctl.ruta_recojo = cfg_if["dejado"], cfg_if["recojo"]        # rutas iniciales elegidas en el lanzador
            if cam is None:
                robot.angulo_fn = lambda: 0.0                                           # sin camara 1: giro 0 y sin centrado (el color sale del clasificador simulado)
                print("SIN camara 1: lectura simulada, giro 0 y sin centrado.", flush=True)
            obs = IF.Observador(robot, ctl, cam, robot.frontal)
            robot.observador = obs
            sys.stdout = IF.Tee(sys.stdout, obs)

            def parar():
                if ctl is None:
                    return False, "sin brazo real conectado: nada que parar"
                ctl.parar()
                return True, "el brazo se detiene al terminar la orden en curso (la seta del PLC sigue siendo la parada de emergencia)"

            def cero():
                if ctl is None or getattr(actuador, "cliente", None) is None:
                    return False, "sin brazo real conectado"
                import inicio_web as IW

                def hilo():
                    try:
                        if ctl.ocupado or robot.estado == "retirando":
                            ctl.parar()                                   # primero detener lo que este en curso
                            t_fin = time.monotonic() + 40
                            while (ctl.ocupado or (robot._hilo is not None and robot._hilo.is_alive())) and time.monotonic() < t_fin:
                                time.sleep(0.3)
                        ctl.ciclo(True)                                   # limpia la orden de parar y marca ocupado
                        ok, msg = IW.llevar_a_inicio(actuador.cliente, actuador.poses, actuador.pinza, ctl.cancelar)
                    except Exception as ex:  # noqa: BLE001
                        ok, msg = False, f"{type(ex).__name__}: {ex}"
                    finally:
                        ctl.ciclo(False)
                    print(f"[{time.strftime('%H:%M:%S')}] POSE INICIAL (interfaz): {msg}", flush=True)
                    if ok:
                        robot.rearmar()
                threading.Thread(target=hilo, daemon=True).start()
                return True, "llevando el brazo a la pose inicial (primero se detiene lo que este en curso)"
            def forzar(modo):
                robot.forzado = None if modo == "camara" else modo
                return True, "decide la camara" if modo == "camara" else f"resultado FORZADO a {modo.upper()} (sin camara, giro 0, sin centrado) desde la proxima lectura"
            IF.Panel(obs, a.interfaz, a.interfaz_host, IF.Camaras(cam, robot.frontal), {"parar": parar, "cero": cero, "forzar": forzar}, config=cfg_if).arrancar()
            if not a.no_abrir:
                try:
                    import webbrowser
                    threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{a.interfaz}")).start()      # se abre sola en el navegador
                except Exception:  # noqa: BLE001
                    pass
        except Exception as ex:  # noqa: BLE001  (la interfaz es opcional: nunca debe impedir que arranque el servidor del PLC)
            print(f"AVISO: la interfaz v2 no arranco ({type(ex).__name__}: {ex}); el servidor sigue sin ella", flush=True)
    s = ServidorPuente(robot, host=a.host, puerto=a.puerto, timeout_enlace=a.timeout_enlace, verbose=True)
    print(f"Escuchando en {a.host}:{s.iniciar()} (PLC = cliente). Ctrl+C para salir.")
    try:
        if cam is not None and cam.mostrar:
            import cv2
            win = "Camara 1 - lo que decide el clasificador (q cierra la ventana)"
            abierta = True
            while True:
                if abierta and cam.vis is not None:
                    cv2.imshow(win, cam.vis)
                    if cv2.waitKey(40) & 0xFF in (ord("q"), 27):
                        cv2.destroyAllWindows()
                        abierta = False
                else:
                    time.sleep(0.04)
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        s.detener()
        if cam is not None:
            cam.cerrar()


if __name__ == "__main__":
    main()
