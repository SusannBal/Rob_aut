"""Interfaz v2 (fase 1): panel web LIGERO que OBSERVA el servidor del PLC. No cambia la logica de la ultima prueba por terminal.

- Observador: recibe del servidor (a) cada paso del enlace (bits del PLC / del PC / estado del robot), (b) cada lectura de la camara 1,
  (c) las lineas que imprime el actuador (objetivos del brazo, pinza, retiro OK, fallas). Con eso arma el estado para la pagina.
- Panel: servidor HTTP (solo lectura, salvo PARAR y VOLVER A CERO). Sirve web/, /api/estado (JSON), /api/cam/1.jpg y /api/cam/2.jpg.
- Sin armado, sin permisos, sin abrir sesiones RWS propias (usa solo el cliente del actuador, igual que `inicio`).

Lo que NO se mide hoy (el PLC solo manda 4 bits y el PC 6): motores de cinta, cilindros y sensores. La animacion de la mesa los ESTIMA
con tiempos fijos y la pagina lo dice («animacion estimada»). Cuando Windows exponga esas variables (03_plc_tia/HMI_PC_para_Windows.md)
pasan a ser medidos sin tocar la pagina.

Prueba sin hardware:  python3 interfaz.py --demo 9200   y abrir http://127.0.0.1:9200
"""
import collections
import json
import math
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.abspath(os.path.join(AQUI, ".."))
WEB = os.path.join(AQUI, "web")
POSES = os.path.join(PROYECTO, "..", "03_final_robotica", "11_robot_integracion", "poses_robot.json")

BITS_PLC = ("CajaEnLectura", "ModoCiclico", "ResultadoRecibido", "Emergencia")
NOMBRES_BIT = {"CajaEnLectura": "caja en lectura", "ModoCiclico": "modo cíclico", "ResultadoRecibido": "resultado recibido", "Emergencia": "EMERGENCIA"}
BITS_RB = ("Listo", "ResNegro", "ResBlanco", "ResNoSeguro", "RetiroCompleto", "FueraDeZona")
COLOR_VISOR = {"negro": "negra", "blanco": "blanca"}      # cualquier otra cosa = "no_segura" (signo ? ambar)
DEPOSITO = (1467.5, 475.0)
HUECOS_DEPOSITO = [(-62, -32), (0, -32), (62, -32), (-62, 32), (0, 32), (62, 32)]
# tiempos ESTIMADOS de la animacion de la mesa (no medidos): s
T_ENTRADA, T_CW, T_RET, T_MC, T_MA, T_FIN = 0.7, 0.95, 0.65, 2.9, 2.8, 0.9
# recirculacion por CZ (medidas del modelo del visor): P3 y CZ sobre MC, salida de CZ sobre MB
AV_P3, AV_CZ_MC, AV_CZ_MB = (1055 - 400) / (1055 - 120), (1055 - 204) / (1055 - 120), (204 + 779) / (1055 + 779)
T_MC_P3, T_MC_CZ, T_MB_VUELTA = 2.05, 0.62, 2.6
SENSORES_MB = {"P4": -230, "P5": 398, "P6": 840}
SENSORES_MA_MC = {"P1": -669, "P2": -270, "P3": 400}
EXTREMOS = {"MB": (-779, 1055), "MC": (1055, 120), "MA": (120, -779)}
VLIM_DEG_S = 6.25          # solo para estimar cuanto dura un movimiento si no se puede usar tiempo_movimiento (5 % de la ficha)


def _poses():
    try:
        return json.load(open(POSES))["poses"]
    except (OSError, ValueError, KeyError):
        return {"inicio_retraido": [0, 0, 0, 0, 75.0, 0]}


class Observador:
    def __init__(self, robot=None, control=None, cam1=None, cam2=None, estimar_s=None):
        self.robot, self.ctl, self.cam1, self.cam2 = robot, control, cam1, cam2
        self.lock = threading.RLock()
        self.t0 = time.time()
        self.plc = {k: False for k in BITS_PLC}
        self.rb = {k: False for k in BITS_RB}
        self.plc_conectado, self.robot_estado, self.enlace_ok = False, "idle", True
        self.seq = 0
        self.eventos = collections.deque(maxlen=80)
        self.cont = {"negro": 0, "blanco": 0, "nosafe": 0, "ciclos": 0, "fallas": 0}
        self.lectura = None
        self.pinza = 0
        self.fase = ""
        self.caja = None                       # dict(id,color,tramo,avance,t,giro) o None
        self.depositadas = []                  # [(id, color)]
        self.n_caja = 0
        self.secuencia = None                  # ("blanca"|"recircula", t0) tras la decision
        self.cilindros = {"CX": 0.0, "CZ": 0.0, "CW": 0.0}
        self.motores = {"MA": False, "MB": False, "MC": False}
        self.sensores = {}
        self.q = list(_poses()["inicio_retraido"])
        self._q0, self._q1, self._tq0, self._tq_est = list(self.q), list(self.q), 0.0, 0.5
        self.q_hist = collections.deque(maxlen=40)       # (t, q) para velocidades
        self.mov_t = None                                # inicio del movimiento en curso
        self.ciclo_t0 = None
        self.duraciones = collections.deque(maxlen=30)
        self.mensaje_ctl = None
        self.forzado = None                              # None = camara; "negro" | "blanco" | "nosafe"
        self.accion = None                               # {"texto","t"}: ultima accion de los botones
        self.estimar = estimar_s or self._estimar_defecto
        self._prev_caja_lectura = False
        self._prev_estado = "idle"

    # ------------------------------------------------------------------ utilidades
    @staticmethod
    def _estimar_defecto(a, b):
        try:
            from vevas.rws_cliente import tiempo_movimiento
            return float(tiempo_movimiento(list(a), list(b)))
        except Exception:  # noqa: BLE001
            return max(0.5, 2.5 * max(abs(x - y) for x, y in zip(a, b)) / VLIM_DEG_S)

    def evento(self, texto, nivel="info"):
        with self.lock:
            self.eventos.append({"t": time.time(), "nivel": nivel, "texto": str(texto)[:220]})

    def _q_ahora(self, ahora=None):
        ahora = ahora or time.monotonic()
        f = 1.0 if self._tq_est <= 0 else min(1.0, max(0.0, (ahora - self._tq0) / self._tq_est))
        f = f * f * (3 - 2 * f)                       # arranque y frenado suaves
        return [a + (b - a) * f for a, b in zip(self._q0, self._q1)]

    # ------------------------------------------------------------------ entradas desde el servidor
    def paso(self, plc, rb, estado, enlace_ok=True):
        """Se llama en cada ciclo del enlace (cada 0,1 s)."""
        ahora = time.monotonic()
        with self.lock:
            nuevo_plc = {k: bool(plc.get(k)) for k in BITS_PLC}
            if self.plc_conectado:
                for k, v in nuevo_plc.items():
                    if v != self.plc[k]:
                        self.evento(f"PLC → {NOMBRES_BIT[k]} {'▲' if v else '▼'}", "err" if (k == "Emergencia" and v) else "info")
            else:
                self.evento("PLC conectado al servidor", "ok")
            self.plc = nuevo_plc
            self.rb = {k: bool(rb.get(k)) for k in BITS_RB}
            self.plc_conectado, self.enlace_ok = True, bool(enlace_ok)
            viejo = self.robot_estado
            self.robot_estado = estado
            subio = self.plc["CajaEnLectura"] and not self._prev_caja_lectura
            self._prev_caja_lectura = self.plc["CajaEnLectura"]
            if subio and estado in ("leyendo", "idle"):
                self._nueva_caja(ahora)
            c = self.caja
            if c is not None and c["color"] in ("desconocida", "no_segura") and self.rb["ResNoSeguro"] and not (self.rb["ResNegro"] or self.rb["ResBlanco"]) and c["color"] == "desconocida":
                c["color"] = "no_segura"
                self.cont["nosafe"] += 1
            if c is not None and c["color"] == "desconocida" and self.rb["ResNegro"] != self.rb["ResBlanco"]:
                # respaldo: si la lectura no llego por la camara (p. ej. clasificador simulado), el color sale del bit que se manda al PLC
                col = "negro" if self.rb["ResNegro"] else "blanco"
                c["color"] = COLOR_VISOR[col]
                c["ciclico"] = self.plc["ModoCiclico"]
                self.cont[col] += 1
                self.lectura = {"color": col, "giro": None, "centro": None, "hora": time.strftime("%H:%M:%S"), "modo_ciclico": self.plc["ModoCiclico"], "actua": False}
            if viejo != estado:
                self.evento(f"robot: {estado}", "info")
                if viejo == "limpiando" and estado in ("idle", "retirando"):
                    self._decidido(estado, ahora)
            self._avanzar(ahora)

    def _nueva_caja(self, ahora):
        c = self.caja
        if c is not None and c.get("vuelta") and c["tramo"] == "MB":      # la caja que recircula vuelve a leerse: MISMO identificador
            c["vuelta"], c["t"] = False, ahora
            self.secuencia = None
            self.evento(f"la caja {c['id']} vuelve a la estacion de lectura (nueva vuelta)", "info")
            return
        self.n_caja += 1
        self.secuencia = None
        self.caja = {"id": f"C{self.n_caja}", "color": "desconocida", "tramo": "MB", "avance": 0.0, "t": ahora, "giro": 0.0}
        self.evento(f"entra la caja C{self.n_caja} a la estacion de lectura", "info")

    def lectura_hecha(self, info, color):
        """Camara 1 ya publico su resultado (color = negro | blanco | otra cosa = no seguro)."""
        with self.lock:
            info = dict(info or {})
            self.lectura = {"color": color, "giro": info.get("giro_grados"), "centro": info.get("centro_px"),
                            "hora": time.strftime("%H:%M:%S"), "modo_ciclico": bool(info.get("modo_ciclico")),
                            "actua": bool(info.get("el_brazo_actuara"))}
            clave = color if color in ("negro", "blanco") else "nosafe"
            self.cont[clave] += 1
            if self.caja is None:
                self._nueva_caja(time.monotonic())
            self.caja["color"] = COLOR_VISOR.get(color, "no_segura")
            self.caja["ciclico"] = bool(info.get("modo_ciclico"))
            self.caja["giro"] = float(info.get("giro_grados") or 0.0)
            self.evento(f"lectura: {color.upper()} (giro {info.get('giro_grados', '-')})", "ok" if clave != "nosafe" else "warn")
            if self.lectura["actua"]:
                self.ciclo_t0 = time.monotonic()

    def _decidido(self, estado, ahora):
        c = self.caja
        if c is None:
            return
        if estado == "retirando":
            return                                   # negra: la pinza y el brazo mueven la caja
        if c["color"] == "no_segura":
            self.secuencia = ("recircula", ahora)            # ruta 3: CW -> MC -> P3 -> CZ -> MB (otra lectura)
        elif c["color"] == "blanca":
            self.secuencia = ("blanca", ahora)
        elif c["color"] == "negra" and c.get("ciclico"):
            self.secuencia = ("ciclico", ahora)              # ESTIMADO: en modo ciclico el brazo no actua y la caja da la vuelta completa por CX
        if c["color"] == "blanca" and c.get("ciclico"):
            self.secuencia = ("ciclico", ahora)              # retorno ciclico por CX (distinto de la recirculacion por CZ)

    def linea(self, s):
        """Cada linea que imprime el servidor (el actuador, la pinza...)."""
        m = re.search(r"\[SOBRE-CAJA \w+\] (.*)$", s)
        if m:
            texto = m.group(1)
            with self.lock:
                self.fase = texto[:140]
            mq = re.search(r"J=\[([-\d.,\s]+)\]", texto)
            if mq:
                try:
                    self.mover([float(v) for v in mq.group(1).split(",")])
                except ValueError:
                    pass
            return
        m = re.search(r"\[PINZA(?: SECO)?\] \w+ = (\d)", s)
        if m:
            self._pinza(int(m.group(1)))
            return
        if "retiro OK" in s:
            self._fin_ciclo(True)
            return
        if "FALLA DEL ROBOT" in s:
            with self.lock:
                self.cont["fallas"] += 1
                self.mov_t = None
            self.evento(re.sub(r"^\[[\d:]+\]\s*", "", s), "err")
            return
        if any(k in s for k in ("RECUPERACION", "PARO", "POSE INICIAL", "CAMARA FRONTAL", "NO HAY CAJA", "FUERA DE ALCANCE")):
            self.evento(re.sub(r"^\[[\d:]+\]\s*", "", s), "warn")

    def mover(self, q):
        """Nuevo objetivo del brazo: se interpola desde donde esta hasta `q` en el tiempo estimado."""
        ahora = time.monotonic()
        with self.lock:
            q0 = self._q_ahora(ahora)
            est = self.estimar(q0, q)
            self._q0, self._q1, self._tq0, self._tq_est = q0, [float(v) for v in q], ahora, max(0.3, est)
            self.mov_t = ahora

    def _pinza(self, v):
        with self.lock:
            self.pinza = v
            self.evento(f"pinza {'CERRADA' if v else 'abierta'}", "info")
            c = self.caja
            if c is None:
                return
            if v == 1 and c["color"] == "negra" and c["tramo"] == "MB":
                c["tramo"] = "PINZA"
            elif v == 0 and c["tramo"] == "PINZA":
                self._depositar()

    def _depositar(self):
        c = self.caja
        self.depositadas.append((c["id"], c["color"]))
        self.depositadas = self.depositadas[-len(HUECOS_DEPOSITO):]
        self.caja = None

    def _fin_ciclo(self, ok):
        with self.lock:
            if self.caja is not None and self.caja["tramo"] in ("PINZA", "DEPOSITO"):
                self._depositar()
            if ok:
                self.cont["ciclos"] += 1
                if self.ciclo_t0:
                    self.duraciones.append(time.monotonic() - self.ciclo_t0)
                    self.ciclo_t0 = None
            self.mov_t = None
            self._q0 = self._q_ahora()
            self._q1, self._tq0, self._tq_est = list(self._q1), time.monotonic(), 0.0
            self.evento("ciclo del brazo terminado", "ok")

    def accion_boton(self, texto):
        with self.lock:
            self.accion = {"texto": texto, "t": time.time()}
        self.evento(texto, "warn")

    # ------------------------------------------------------------------ animacion estimada de la mesa
    def _avanzar(self, ahora):
        mot = {"MA": False, "MB": False, "MC": False}
        cil = {"CX": 0.0, "CZ": 0.0, "CW": 0.0}
        prev, self._t_prev = getattr(self, "_t_prev", ahora), ahora
        c = self.caja
        if self.plc["Emergencia"] or not self.enlace_ok or not self.plc_conectado:
            # emergencia o perdida del enlace: la animacion se CONGELA donde estaba (los relojes no avanzan)
            d = ahora - prev
            if self.secuencia is not None:
                self.secuencia = (self.secuencia[0], self.secuencia[1] + d)
            if c is not None:
                c["t"] += d
            self.motores, self.cilindros = mot, cil
            return
        if c is not None and c["tramo"] == "MB" and self.secuencia is None and not c.get("vuelta"):
            f = min(1.0, (ahora - c["t"]) / T_ENTRADA)
            c["avance"] = 0.86 + 0.14 * f
            mot["MB"] = f < 1.0
        if self.secuencia is not None and c is not None:
            tipo, t0 = self.secuencia
            dt = ahora - t0
            if tipo in ("blanca", "recircula", "ciclico"):
                # CW empuja la caja a MC (comun a las tres rutas)
                if dt < T_CW:
                    c["tramo"], c["avance"], cil["CW"] = "CW", dt / T_CW, dt / T_CW
                    dt = None
                else:
                    dt -= T_CW
                    if dt < T_RET:
                        c["tramo"], c["avance"], cil["CW"] = "MC", 0.0, 1 - dt / T_RET
                        dt = None
                    else:
                        dt -= T_RET
                if dt is not None:
                    if tipo == "recircula":
                        self._tramo_recircula(c, dt, mot, cil)
                    else:
                        self._tramo_blanca(c, dt, mot, cil, tipo == "ciclico")
        # sensores P1..P6 segun la posicion de la caja (igual que el modelo del visor)
        sen = {}
        if c is not None and c["tramo"] in EXTREMOS:
            a, b = EXTREMOS[c["tramo"]]
            x = a + (b - a) * c["avance"]
            for k, xs in (SENSORES_MB if c["tramo"] == "MB" else SENSORES_MA_MC).items():
                sen[k] = abs(x - xs) <= 25
        self.sensores = sen
        self.motores, self.cilindros = mot, cil

    def _tramo_recircula(self, c, dt, mot, cil):
        """MC hasta P3, posiciona frente a CZ, CZ devuelve la caja a MB, MB la lleva a la camara. Despues espera la nueva lectura."""
        if dt < T_MC_P3:
            c["tramo"], c["avance"], mot["MC"] = "MC", AV_P3 * dt / T_MC_P3, True
            return
        dt -= T_MC_P3
        if dt < T_MC_CZ:
            c["tramo"], c["avance"], mot["MC"] = "MC", AV_P3 + (AV_CZ_MC - AV_P3) * dt / T_MC_CZ, True
            return
        dt -= T_MC_CZ
        if dt < T_CW:
            c["tramo"], c["avance"], cil["CZ"] = "CZ", dt / T_CW, dt / T_CW
            return
        dt -= T_CW
        if dt < T_RET:
            c["tramo"], c["avance"], cil["CZ"] = "MB", AV_CZ_MB, 1 - dt / T_RET
            return
        dt -= T_RET
        if dt < T_MB_VUELTA:
            c["tramo"], c["avance"], mot["MB"] = "MB", AV_CZ_MB + (1 - AV_CZ_MB) * dt / T_MB_VUELTA, True
            return
        c["tramo"], c["avance"], c["vuelta"] = "MB", 1.0, True     # espera la siguiente lectura (CajaEnLectura) con el mismo id
        self.secuencia = None

    def _tramo_blanca(self, c, dt, mot, cil, ciclico):
        if dt < T_MC:
            c["tramo"], c["avance"], mot["MC"] = "MC", dt / T_MC, True
            return
        dt -= T_MC
        if dt < T_MA:
            c["tramo"], c["avance"], mot["MA"] = "MA", dt / T_MA, True
            return
        dt -= T_MA
        if dt < T_FIN:
            c["tramo"], c["avance"] = "MA", 1.0
            return
        if not ciclico:
            self.caja, self.secuencia = None, None
            return
        dt -= T_FIN                                         # modo ciclico: retorno por CX (no por CZ)
        if dt < T_CW:
            c["tramo"], c["avance"], cil["CX"] = "CX", dt / T_CW, dt / T_CW
        elif dt < T_CW + T_RET:
            c["tramo"], c["avance"], cil["CX"] = "MB", 0.0, 1 - (dt - T_CW) / T_RET
        else:
            c["tramo"], c["avance"], c["vuelta"] = "MB", 0.0, True
            self.secuencia = None

    # ------------------------------------------------------------------ salida
    def visor(self):
        """Instantanea para el visor de planta (ver 15_interfaz/web/visor/LEEME_INTEGRACION.md)."""
        with self.lock:
            self.seq += 1
            cajas = []
            for i, (cid, col) in enumerate(self.depositadas):
                dx, dy = HUECOS_DEPOSITO[i % len(HUECOS_DEPOSITO)]
                cajas.append({"id": f"D{cid}", "color": col, "tramo": "XY", "xMm": DEPOSITO[0] + dx, "yMm": DEPOSITO[1] + dy})
            c = self.caja
            if c is not None:
                d = {"id": c["id"], "color": c["color"], "tramo": c["tramo"], "avance": max(0.0, min(1.0, c["avance"])), "giroDeg": c["giro"]}
                if c["tramo"] == "PINZA":
                    d.pop("avance")
                cajas.append(d)
            q = self._q_ahora()
            return {"seq": self.seq, "motores": dict(self.motores), "cilindros": dict(self.cilindros), "sensores": dict(self.sensores),
                    "robot": {"ejesDeg": [round(v, 3) for v in q]}, "cajas": cajas}

    def snapshot(self):
        with self.lock:
            q = self._q_ahora()
            if self.q_hist and time.monotonic() - self.q_hist[-1][0] < 0.09:
                pass
            else:
                self.q_hist.append((time.monotonic(), q))
            vel = [0.0] * 6
            if len(self.q_hist) >= 2:
                (ta, qa), (tb, qb) = self.q_hist[-6 if len(self.q_hist) >= 6 else 0], self.q_hist[-1]
                if tb > ta:
                    vel = [round((b - a) / (tb - ta), 2) for a, b in zip(qa, qb)]
            est = self._tq_est if self.mov_t is not None else 0.0
            f2 = None
            if self.cam2 is not None:
                try:
                    e = self.cam2.estado()
                    f2 = {"estado": e[0], "votos": e[1], "total": e[2]}
                except Exception:  # noqa: BLE001
                    f2 = {"estado": "sin_imagen", "votos": 0, "total": 0}
            ctl = self.ctl
            paro = None if ctl is None else (ctl.paro and dict(ctl.paro))
            return {"t": time.time(), "uptime": round(time.time() - self.t0, 1),
                    "plc": dict(self.plc), "rb": dict(self.rb), "plc_conectado": self.plc_conectado, "enlace_ok": self.enlace_ok,
                    "robot_estado": self.robot_estado, "fase": self.fase, "pinza": self.pinza,
                    "lectura": self.lectura, "contador": dict(self.cont),
                    "q": [round(v, 2) for v in q], "vel": vel, "mov_est_s": round(est, 2),
                    "ciclo_s": round(time.monotonic() - self.ciclo_t0, 1) if self.ciclo_t0 else None,
                    "duraciones": [round(v, 1) for v in self.duraciones],
                    "ocupado": bool(ctl and ctl.ocupado), "paro": paro or None,
                    "cam1_fps": round(getattr(self.cam1, "fps", 0.0), 1) if self.cam1 is not None else None, "cam2": f2, "cam2_disponible": self.cam2 is not None, "cam1_disponible": self.cam1 is not None,
                    "caja": None if self.caja is None else {"id": self.caja["id"], "color": self.caja["color"], "tramo": self.caja["tramo"]},
                    "depositadas": len(self.depositadas),
                    "forzado": self.forzado, "accion": self.accion, "eventos": list(self.eventos)[-14:],
                    "visor": self.visor()}


class Tee:
    """Duplica lo que imprime el servidor: sigue en la terminal y alimenta al observador. Nunca debe tumbar al servidor."""

    def __init__(self, original, obs):
        self.original, self.obs, self.buf = original, obs, ""

    def write(self, s):
        self.original.write(s)
        self.buf += s
        while "\n" in self.buf:
            linea, self.buf = self.buf.split("\n", 1)
            try:
                self.obs.linea(linea)
            except Exception:  # noqa: BLE001
                pass
        return len(s)

    def flush(self):
        self.original.flush()

    def __getattr__(self, n):
        return getattr(self.original, n)


# ---------------------------------------------------------------------- camaras (JPEG)
class Camaras:
    def __init__(self, cam1=None, cam2=None):
        self.cam1, self.cam2 = cam1, cam2
        self._cache = {}
        self._aviso = {}

    def _aviso_img(self, texto, sub):
        import cv2
        import numpy as np
        img = np.full((480, 640, 3), 28, np.uint8)
        cv2.putText(img, texto, (max(10, 320 - 11 * len(texto)), 240), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (160, 160, 160), 2)
        cv2.putText(img, sub, (max(10, 320 - 6 * len(sub)), 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (120, 120, 120), 1)
        return img

    def _frame(self, n):
        if n == 1:
            c = self.cam1
            if c is None:
                return None
            c.mostrar = True
            c.t_vis = time.monotonic()                   # el clasificador dibuja solo mientras alguien mira
            return getattr(c, "vis", None)
        c = self.cam2
        if c is None:
            return None
        import cv2
        import numpy as np
        f = getattr(c, "ultimo_bgr", None)
        if f is None:
            return None
        img = f.copy()
        try:
            for nombre, col in (("zona_trabajo", (0, 255, 0)), ("zona_recogida", (255, 180, 0))):
                cv2.polylines(img, [np.array(c.ext.config[nombre], np.int32)], True, col, 2)
            est = c.estado()
            cv2.putText(img, f"CAMARA 2: {est[0].upper()} {est[1]}/{est[2]}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
        except Exception:  # noqa: BLE001
            pass
        return img

    def jpeg(self, n):
        import cv2
        ahora = time.monotonic()
        viejo = self._cache.get(n)
        if viejo and ahora - viejo[0] < 0.1:
            return viejo[1]
        img = self._frame(n)
        if img is None:
            if n not in self._aviso:
                self._aviso[n] = self._aviso_img(f"camara {n} sin imagen", "(no conectada, ocupada o aun arrancando)")
            img = self._aviso[n]
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 68])
        datos = buf.tobytes() if ok else b""
        self._cache[n] = (ahora, datos)
        return datos


# ---------------------------------------------------------------------- calculos y opciones de ruta (offline, no tocan el robot)
INTEGRACION = os.path.join(PROYECTO, "..", "03_final_robotica", "11_robot_integracion")


class Calculos:
    """FK, matriz de transformacion, punta, Jacobiano y singularidades de la pose actual (el mismo modelo VEVAS que usa el robot)."""

    def __init__(self, obs):
        self.obs, self._c, self._t, self._robot = obs, None, 0.0, None

    def dar(self):
        ahora = time.monotonic()
        if self._c is not None and ahora - self._t < 0.4:
            return self._c
        import numpy as np
        if INTEGRACION not in sys.path:
            sys.path.insert(0, INTEGRACION)
        import ajustar_camara_robot as AJ
        import prueba_sobre_caja as P
        from vevas.jacobiano import analisis_singularidad
        from vevas.robot_irb120 import Robot
        if self._robot is None:
            self._robot = Robot()
        q = self.obs.snapshot()["q"]
        T = np.array(P.FK(list(q)))
        a = analisis_singularidad(self._robot, np.radians(q))
        incl = math.degrees(math.acos(max(-1.0, min(1.0, -T[2, 2]))))
        sm = float(a["sigma_min"])
        estado = "cerca de una singularidad" if sm < 0.05 else "sin singularidad cercana"
        self._c = {"q": [round(v, 2) for v in q], "T06": [[round(float(v), 4) for v in f] for f in T],
                   "tcp_mm": [round(float(v), 1) for v in AJ.punta(list(q), 170.0)], "inclinacion_deg": round(incl, 1),
                   "sigma": [round(float(v), 4) for v in a["sigma"]], "sigma_min": round(sm, 4), "condicion": round(float(a["condicion"]), 2),
                   "det_J": round(float(a["det_J"]), 5), "J": [[round(float(v), 3) for v in f] for f in a["J"]], "estado": estado}
        self._t = ahora
        return self._c


class Opciones:
    """Opciones de RECOJO (3) y DEJADO (3) con sus metricas. Se calculan una sola vez, en segundo plano, al primer pedido."""

    def __init__(self):
        self.datos, self.error, self._hilo = None, None, None

    def _calc(self):
        try:
            if INTEGRACION not in sys.path:
                sys.path.insert(0, INTEGRACION)
            import prueba_sobre_caja as P
            import rutas as RT
            ps = _poses()
            alto = P.bajar_vertical(P.bajar_vertical(ps["sobre_lectura"], -10.0), -25.0)
            dejado = []
            for r in RT.generar_rutas(ps, alto):
                if r.id == "suave":
                    continue
                d = RT.describir(r)
                d["pasos"] = [[round(float(v), 2) for v in q] for q in [alto] + r.llevar[1:] + [r.soltar] + r.volver]
                for k in ("llevar", "volver", "soltar"):
                    d.pop(k, None)
                dejado.append(d)
            self.datos = {"recojo": RT.generar_recojos(ps), "dejado": dejado}
        except Exception as ex:  # noqa: BLE001
            self.error = f"{type(ex).__name__}: {ex}"

    def dar(self):
        if self._hilo is None:
            self._hilo = threading.Thread(target=self._calc, daemon=True)
            self._hilo.start()
        return {"listo": self.datos is not None, "error": self.error, **(self.datos or {})}


CONFIG_DEFECTO = {"camaras": "12", "forzado": True, "sin_probar": True, "recojo": "actual", "dejado": "ensenada", "modo": None, "velocidad": None}


def cargar_config(ruta):
    """Configuracion que impone el lanzador (admin). Sin archivo: todo permitido."""
    c = dict(CONFIG_DEFECTO)
    if ruta:
        try:
            with open(ruta, encoding="utf-8") as f:
                c.update({k: v for k, v in json.load(f).items() if k in CONFIG_DEFECTO})
        except (OSError, ValueError):
            pass
    return c


# ---------------------------------------------------------------------- servidor HTTP
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".webp": "image/webp", ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json", ".md": "text/plain; charset=utf-8"}


class Panel:
    def __init__(self, obs, puerto=9200, host="127.0.0.1", camaras=None, acciones=None, config=None):
        """acciones: {"parar": fn()->(ok,msg), "cero": fn()->(ok,msg)} (las pone el servidor)."""
        self.obs, self.puerto, self.host = obs, puerto, host
        self.camaras = camaras or Camaras()
        self.acciones = acciones or {}
        self.calculos, self.opciones = Calculos(obs), Opciones()
        self.config = dict(CONFIG_DEFECTO, **(config or {}))
        self.seleccion = {"recojo": self.config["recojo"], "dejado": self.config["dejado"]}
        panel = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _enviar(self, codigo, cuerpo, tipo, extra=None):
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "no-store")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                try:
                    self.wfile.write(cuerpo)
                except OSError:
                    pass

            def do_GET(self):
                ruta = self.path.split("?")[0]
                if ruta == "/api/estado":
                    return self._enviar(200, json.dumps(panel.obs.snapshot()).encode(), "application/json")
                if ruta == "/api/config":
                    return self._enviar(200, json.dumps(panel.config).encode(), "application/json")
                if ruta == "/api/calculos":
                    try:
                        return self._enviar(200, json.dumps(panel.calculos.dar()).encode(), "application/json")
                    except Exception as ex:  # noqa: BLE001
                        return self._enviar(200, json.dumps({"error": f"{type(ex).__name__}: {ex}"}).encode(), "application/json")
                if ruta == "/api/rutas":
                    d = panel.opciones.dar()
                    d["seleccion"] = dict(panel.seleccion)
                    return self._enviar(200, json.dumps(d).encode(), "application/json")
                m = re.fullmatch(r"/api/cam/([12])\.jpg", ruta)
                if m:
                    return self._enviar(200, panel.camaras.jpeg(int(m.group(1))), "image/jpeg")
                if ruta == "/":
                    ruta = "/index.html"
                base = os.path.realpath(WEB)
                destino = os.path.realpath(os.path.join(base, ruta.lstrip("/")))
                if not destino.startswith(base + os.sep) or not os.path.isfile(destino):
                    return self._enviar(404, b"no existe", "text/plain")
                with open(destino, "rb") as f:
                    self._enviar(200, f.read(), TIPOS.get(os.path.splitext(destino)[1], "application/octet-stream"))

            def do_POST(self):
                if self.path.startswith("/api/ruta?"):
                    from urllib.parse import parse_qs, urlparse
                    q = parse_qs(urlparse(self.path).query)
                    ok, msg = panel.elegir((q.get("tipo") or [""])[0], (q.get("id") or [""])[0])
                    return self._enviar(200, json.dumps({"ok": ok, "msg": msg}).encode(), "application/json")
                if self.path.startswith("/api/forzar?"):
                    from urllib.parse import parse_qs, urlparse
                    modo = (parse_qs(urlparse(self.path).query).get("modo") or [""])[0]
                    fn = panel.acciones.get("forzar")
                    if modo != "camara" and not panel.config["forzado"]:
                        return self._enviar(200, json.dumps({"ok": False, "msg": "el modo forzado esta desactivado en el lanzador"}).encode(), "application/json")
                    if modo not in ("camara", "negro", "blanco", "nosafe") or fn is None:
                        return self._enviar(200, json.dumps({"ok": False, "msg": "modo no disponible"}).encode(), "application/json")
                    ok, msg = fn(modo)
                    if ok:
                        panel.obs.forzado = None if modo == "camara" else modo
                        panel.obs.evento(("MODO FORZADO: " + modo.upper()) if modo != "camara" else "modo forzado apagado: decide la camara", "warn")
                    return self._enviar(200, json.dumps({"ok": ok, "msg": msg}).encode(), "application/json")
                nombre = {"/api/parar": "parar", "/api/cero": "cero"}.get(self.path)
                fn = panel.acciones.get(nombre) if nombre else None
                if fn is None:
                    return self._enviar(404, json.dumps({"ok": False, "msg": "accion no disponible"}).encode(), "application/json")
                try:
                    ok, msg = fn()
                except Exception as ex:  # noqa: BLE001
                    ok, msg = False, f"{type(ex).__name__}: {ex}"
                panel.obs.accion_boton(("PARAR: " if nombre == "parar" else "VOLVER A CERO: ") + str(msg))
                self._enviar(200, json.dumps({"ok": bool(ok), "msg": msg}).encode(), "application/json")

        self.http = ThreadingHTTPServer((host, puerto), H)
        self.http.daemon_threads = True

    def elegir(self, tipo, id):
        """Elige la opcion de recojo o de dejado para los PROXIMOS ciclos (no cambia nada mientras el brazo trabaja)."""
        d = self.opciones.dar()
        if not d["listo"]:
            return False, "las opciones aun se estan calculando"
        if tipo not in ("recojo", "dejado"):
            return False, "tipo desconocido"
        cand = next((x for x in d[tipo] if x["id"] == id), None)
        if cand is None:
            return False, "opcion desconocida"
        if not cand["valida"]:
            return False, "esa opcion no es valida (ver avisos)"
        if not cand["probada_en_real"] and not self.config["sin_probar"]:
            return False, "las rutas sin probar estan desactivadas en el lanzador"
        ctl = self.obs.ctl
        if ctl is not None and ctl.ocupado:
            return False, "el brazo esta en un ciclo: cambia la opcion cuando termine"
        if ctl is not None:
            if tipo == "recojo":
                ctl.ruta_recojo = id
            else:
                ctl.ruta = id
        self.seleccion[tipo] = id
        self.obs.evento(f"{'recojo' if tipo == 'recojo' else 'dejado'}: opcion «{cand['nombre']}»" + ("" if cand["probada_en_real"] else " (NO probada en el robot real)"), "warn" if not cand["probada_en_real"] else "info")
        return True, f"{tipo}: {cand['nombre']}"

    def arrancar(self):
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        print(f"INTERFAZ v2 en http://{self.host}:{self.puerto}  (solo observa; botones: PARAR y VOLVER A CERO)", flush=True)


# ---------------------------------------------------------------------- demo sin hardware
def demo(puerto, x=1.0, config=None):
    """Genera un ciclo negro y uno blanco alternados con el MISMO camino de datos que el servidor real (paso/lectura/linea)."""
    sys.path.insert(0, os.path.join(PROYECTO, "..", "03_final_robotica", "11_robot_integracion"))
    import actuador_sobre_caja as ASC
    import control_ciclo as CTRL
    import pinza as PZ
    ps = _poses()
    obs = Observador(estimar_s=lambda a, b: Observador._estimar_defecto(a, b) / x)     # x = veces mas rapido que el robot real
    sys.stdout = Tee(sys.stdout, obs)                 # igual que en el servidor real: todo lo que imprime el actuador llega a la interfaz
    ctl = CTRL.Control("demo")
    obs.ctl = ctl
    act = ASC.ActuadorTransporte(None, ASC.cargar_poses(), dry_run=True, control=ctl, permiso=ctl.pedir_permiso,
                                 pinza=PZ.PinzaDO(None, "mono", "DO7", None, dry_run=True), espera_antes_volver_s=1.0,
                                 eco=lambda t: (print(t, flush=True), time.sleep(obs._tq_est) if "J=[" in t else None))

    act.espera_seco_escala = 1.0 / max(x, 0.1)          # la simulacion muestra las dos pausas (3 s y 2 s) escaladas por --x

    def parar():
        ctl.parar()
        return True, "simulacion: el brazo se detiene al terminar la orden en curso"

    def cero():
        def h():
            ctl.cancelar.clear()
            obs.mover(list(ps["inicio_retraido"]))
        threading.Thread(target=h, daemon=True).start()
        return True, "simulacion: llevando el brazo a la pose inicial"
    panel = Panel(obs, puerto, "127.0.0.1", Camaras(), {"parar": parar, "cero": cero, "forzar": lambda m: (True, "simulacion: " + m)}, config=cargar_config(config))
    panel.arrancar()
    plc = {k: False for k in BITS_PLC}
    rb = {k: False for k in BITS_RB}

    def paso(estado, dur, **cambios):
        t = time.monotonic()
        while time.monotonic() - t < dur:
            plc.update({k: v for k, v in cambios.items() if k in BITS_PLC})
            rb.update({k: v for k, v in cambios.items() if k in BITS_RB})
            obs.paso(plc, rb, estado)
            time.sleep(0.1)

    n = 0
    while True:
        n += 1
        negro = n % 3 == 1
        dudosa = n % 3 == 0
        if obs.forzado:
            negro, dudosa = obs.forzado == "negro", obs.forzado == "nosafe"                    # 1.ª lectura no segura -> recircula por CZ -> 2.ª lectura blanca (mismo id)
        paso("idle", 1.5, CajaEnLectura=False, ResultadoRecibido=False)
        paso("leyendo", 1.5, CajaEnLectura=True)
        obs.lectura_hecha({"giro_grados": 12.0 if negro else -8.0, "centro_px": [341, 243], "modo_ciclico": False, "el_brazo_actuara": negro},
                          "negro" if negro else "nosafe" if dudosa else "blanco")
        paso("publicado", 0.6, ResNegro=negro, ResBlanco=not negro and not dudosa, ResNoSeguro=dudosa)
        paso("publicado", 0.3, ResultadoRecibido=True)
        paso("limpiando", 0.4, ResNegro=False, ResBlanco=False, ResultadoRecibido=False)
        if negro:
            paso("retirando", 0.2, CajaEnLectura=True)
            res = {}
            th = threading.Thread(target=lambda: res.update(r=act.retirar_caja(ctl.cancelar, ang_caja=12.0, centro_px=(341, 243))), daemon=True)
            ctl.ciclo(True)
            th.start()
            while th.is_alive():
                paso("retirando", 0.2, CajaEnLectura=True)
            ctl.ciclo(False)
            ok = bool(res.get("r") and res["r"][0])
            if not ok:
                print(f"FALLA DEL ROBOT: {res.get('r')}", flush=True)
                paso("falla_robot", 3.0, CajaEnLectura=False)
                continue
            print("[x] retiro OK: simulacion", flush=True)
            paso("hecho", 1.0, CajaEnLectura=False)
        elif dudosa:
            paso("idle", 9.5, CajaEnLectura=False)            # recirculacion completa
            paso("leyendo", 1.5, CajaEnLectura=True)
            obs.lectura_hecha({"giro_grados": -8.0, "modo_ciclico": False, "el_brazo_actuara": False}, "blanco")
            paso("publicado", 0.6, ResBlanco=True, ResNoSeguro=False)
            paso("publicado", 0.3, ResultadoRecibido=True)
            paso("limpiando", 0.4, ResBlanco=False, ResultadoRecibido=False)
            paso("idle", 9.0, CajaEnLectura=False)
        else:
            paso("idle", 8.5, CajaEnLectura=False)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", "--demo", dest="demo", type=int, metavar="PUERTO", required=True, help="MODO SIMULACION: panel con PLC y robot simulados (usa el actuador real en seco: mismas rutas y poses, sin mover nada)")
    ap.add_argument("--config-interfaz", default=None, metavar="JSON")
    ap.add_argument("--x", type=float, default=1.0, help="simulacion x veces mas rapida que el robot real (1 = tiempo real, ~90 s por caja negra)")
    a = ap.parse_args()
    import signal
    signal.signal(signal.SIGINT, lambda *_: os._exit(0))        # el lanzador detiene la simulacion con SIGINT/SIGTERM: salir al instante
    signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
    demo(a.demo, a.x, a.config_interfaz)
