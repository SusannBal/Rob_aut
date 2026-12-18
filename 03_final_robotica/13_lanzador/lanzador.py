#!/usr/bin/env python3
"""Lanzador v2: «admin» de la interfaz. Elige el modo (REAL / SECO / SIMULADO), detecta lo conectado y arranca todo.

- REAL      brazo real + pinza real. Requeridos: PLC y brazo (IRC5).
- SECO      el brazo NO se mueve (ensayo en seco). Requerido: PLC (real o simulado).
- SIMULADO  nada conectado: PLC, robot y camaras simulados (interfaz.py --sim).
Todo lo demas (camaras, calibracion ArUco, red, GO/C02...) es OPCIONAL: si falta, avisa en rojo y deja iniciar.

Solo biblioteca estandar (+ cv2 para la vista de la camara 1). Escucha unicamente en 127.0.0.1:9090.
NUNCA abre sesiones RWS ni toca el robot: lanza el servidor como subproceso, hace comprobaciones de LECTURA (ping, /dev/video*, puertos).
No pide escribir nada: antes de arrancar muestra una pantalla de confirmacion con la configuracion elegida y lo detectado.

Uso:  python3 lanzador.py        y abrir  http://127.0.0.1:9090
"""
import argparse
import collections
import datetime
import errno
import glob
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.abspath(os.path.join(AQUI, ".."))
WEB = os.path.join(AQUI, "web")
SERVIDOR_PC = os.path.join(PROYECTO, "..", "03_final_robotica", "10_puente_tcp", "servidor_pc.py")
INTERFAZ = os.path.join(PROYECTO, "..", "03_final_robotica", "15_interfaz", "interfaz.py")
REGALO = os.path.join(PROYECTO, "..", "03_final_robotica", "16_regalo", "regalo_web.py")      # secuencia regalo: solo brazo
VISION = os.path.join(PROYECTO, "..", "04_final_vision", "05_vision")
CONFIG_JSON = os.path.join(AQUI, "ultima_config.json")
CONFIG_INTERFAZ = os.path.join(AQUI, "config_interfaz.json")
REPO_VEVAS = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
CAMARA2_RUTA = "/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0"
CAMARA1_RUTA = "/dev/video0"
IP_PC, IP_IRC5, IP_PLC = "192.168.125.50", "192.168.125.1", "192.168.125.30"
PUERTO_WEB, PUERTO_PLC = 9090, 2000
MAX_LINEAS = 2000
ESPERA_SIGINT, ESPERA_SIGTERM = 8.0, 4.0

MODOS = ("real", "seco", "simulado")
SECUENCIAS = ("cajas", "regalo")
PLCS = ("real", "simulado")
RECOJOS = ("actual", "giro_primero", "suave")
DEJADOS = ("ensenada", "directa", "alta_segura")
CAMARAS_VISIBLES = ("1", "2", "12")

POR_DEFECTO = {
    "secuencia": "cajas", "modo": "seco", "plc": "real", "cam1": True, "cam2": False, "velocidad": None,
    "recojo": "actual", "dejado": "ensenada",
    "interfaz_camaras": "12", "interfaz_forzado": True, "interfaz_sin_probar": True, "interfaz_abrir": True,
    "puerto_interfaz": 9200, "x_sim": 1.0,
}


class ConfigInvalida(ValueError):
    pass


# ------------------------------------------------------------------ configuracion
def _eleccion(v, nombre, opciones):
    if v not in opciones:
        raise ConfigInvalida(f"{nombre}: valor no permitido ({v!r})")
    return v


def _bool(v, nombre):
    if not isinstance(v, bool):
        raise ConfigInvalida(f"{nombre}: debe ser verdadero/falso")
    return v


def validar_config(d):
    """Devuelve la configuracion completa y validada (lista cerrada de opciones; nada del navegador se ejecuta tal cual)."""
    if not isinstance(d, dict):
        raise ConfigInvalida("la configuracion debe ser un objeto")
    c = dict(POR_DEFECTO)
    c.update({k: v for k, v in d.items() if k in POR_DEFECTO})
    _eleccion(c["modo"], "modo", MODOS)
    _eleccion(c["secuencia"], "secuencia", SECUENCIAS)
    _eleccion(c["plc"], "plc", PLCS)
    _eleccion(c["recojo"], "recojo", RECOJOS)
    _eleccion(c["dejado"], "dejado", DEJADOS)
    _eleccion(c["interfaz_camaras"], "camaras de la interfaz", CAMARAS_VISIBLES)
    for k in ("cam1", "cam2", "interfaz_forzado", "interfaz_sin_probar", "interfaz_abrir"):
        _bool(c[k], k)
    p = c["puerto_interfaz"]
    if not isinstance(p, int) or isinstance(p, bool) or not 1024 <= p <= 65535 or p in (PUERTO_WEB, PUERTO_PLC):
        raise ConfigInvalida("puerto de la interfaz: entero 1024-65535 distinto de 9090 y 2000")
    v = c["velocidad"]
    if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 5 <= v <= 50):
        raise ConfigInvalida("velocidad: entre 5 y 50 % (o vacia = la del modulo)")
    x = c["x_sim"]
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0.25 <= x <= 20:
        raise ConfigInvalida("velocidad de la simulacion: 0.25 a 20")
    c["x_sim"] = float(x)
    if c["modo"] == "simulado":
        c["plc"] = "simulado"
    return c


def es_real(c):
    return c["modo"] == "real"


def config_para_interfaz(c):
    """Lo que el lanzador (admin) le impone a la interfaz."""
    return {"camaras": c["interfaz_camaras"], "forzado": c["interfaz_forzado"], "sin_probar": c["interfaz_sin_probar"],
            "recojo": c["recojo"], "dejado": c["dejado"], "modo": c["modo"], "velocidad": c["velocidad"]}


def escribir_config_interfaz(c, ruta=CONFIG_INTERFAZ):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(config_para_interfaz(c), f, ensure_ascii=False, indent=1)
    os.replace(tmp, ruta)
    return ruta


def armar_comando(c, python=None, ruta_cfg_interfaz=CONFIG_INTERFAZ):
    """Lista de argv a ejecutar. SIMULADO = interfaz.py --sim; SECO/REAL = servidor_pc.py (+ PLC simulado si se pidio)."""
    py = python or sys.executable
    pi = str(c["puerto_interfaz"])
    if c["secuencia"] == "regalo":                      # solo el brazo: sin PLC ni camaras
        if c["modo"] == "simulado":
            return [py, "-u", REGALO, "--sim", pi, "--no-abrir"]
        cmd = [py, "-u", REGALO, "--puerto", pi, "--no-abrir"]
        if es_real(c):
            cmd += ["--real"] + (["--velocidad", f"{float(c['velocidad']):g}"] if c["velocidad"] is not None else [])
        return cmd
    if c["modo"] == "simulado":
        return [py, "-u", INTERFAZ, "--sim", pi, "--x", f"{c['x_sim']:g}", "--config-interfaz", ruta_cfg_interfaz]
    plc_sim = c["plc"] == "simulado"
    cmd = [py, "-u", SERVIDOR_PC, "--host", "127.0.0.1" if plc_sim else IP_PC, "--puerto", str(PUERTO_PLC),
           "--robot", "transporte-real" if es_real(c) else "transporte-seco",
           "--actuar-con", "negro", "--pinza", "real" if es_real(c) else "seco", "--pinza-senal", "DO7", "--pinza-tipo", "mono",
           "--clasificador", "camara" if c["cam1"] else "simulado"]
    if not c["cam1"]:
        cmd += ["--resultado", "rand"]
    if c["cam2"]:
        cmd += ["--camara-frontal"]
    if c["velocidad"] is not None and es_real(c):
        cmd += ["--velocidad", f"{float(c['velocidad']):g}"]
    cmd += ["--interfaz", pi, "--no-abrir", "--config-interfaz", ruta_cfg_interfaz]
    if plc_sim:
        cmd = [py, "-u", next((p for p in (os.path.join(AQUI, "..", "99_simulacion", "herramientas", "lanzar_par.py"), os.path.join(AQUI, "..", "..", "99_simulacion", "herramientas", "lanzar_par.py")) if os.path.exists(p)), os.path.join(AQUI, "..", "99_simulacion", "herramientas", "lanzar_par.py")), "--puerto", str(PUERTO_PLC), "--"] + cmd
    return cmd


def cargar_config(ruta=CONFIG_JSON):
    try:
        with open(ruta, encoding="utf-8") as f:
            return validar_config(json.load(f))
    except (OSError, ValueError):
        return dict(POR_DEFECTO)


def guardar_config(c, ruta=CONFIG_JSON):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ruta)


# ------------------------------------------------------------------ gestor del subproceso
class Gestor:
    def __init__(self, python=None, max_lineas=MAX_LINEAS, espera_sigint=ESPERA_SIGINT, espera_sigterm=ESPERA_SIGTERM, comando=None):
        self.python = python or sys.executable
        self.comando_fijo = comando             # solo para pruebas: lista argv que reemplaza al armado
        self.espera_sigint, self.espera_sigterm = espera_sigint, espera_sigterm
        self.buf = collections.deque(maxlen=max_lineas)
        self.n = 0
        self.lock = threading.RLock()
        self.proc, self.t0, self.cfg, self.deteniendo, self.salida = None, None, None, False, None
        self.archivo_log = None

    def _agregar(self, texto, origen="srv"):
        with self.lock:
            self.n += 1
            self.buf.append({"i": self.n, "t": time.strftime("%H:%M:%S"), "o": origen, "x": texto})
            if self.archivo_log:
                try:
                    self.archivo_log.write(f"{time.strftime('%H:%M:%S')} {texto}\n")
                    self.archivo_log.flush()
                except OSError:
                    pass

    def corriendo(self):
        with self.lock:
            return self.proc is not None and self.proc.poll() is None

    def iniciar(self, cfg):
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                raise RuntimeError("ya hay algo corriendo")
            if self.deteniendo:
                raise RuntimeError("se esta deteniendo")
            escribir_config_interfaz(cfg)
            cmd = self.comando_fijo or armar_comando(cfg, self.python)
            carpeta = os.path.join(AQUI, "sesiones")
            os.makedirs(carpeta, exist_ok=True)
            try:
                self.archivo_log = open(os.path.join(carpeta, time.strftime("%Y-%m-%d_%H%M%S") + f"_{cfg['modo']}.log"), "w", encoding="utf-8")
            except OSError:
                self.archivo_log = None
            self.salida = None
            self._agregar("$ " + " ".join(cmd), "lanzador")
            self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         cwd=PROYECTO, start_new_session=True, env=dict(os.environ, PYTHONUNBUFFERED="1"), bufsize=0)
            self.t0, self.cfg = time.time(), cfg
            proc = self.proc
        threading.Thread(target=self._leer, args=(proc,), daemon=True).start()
        return proc.pid

    def _leer(self, proc):
        pendiente = b""
        try:
            while True:
                trozo = os.read(proc.stdout.fileno(), 65536)
                if not trozo:
                    break
                pendiente += trozo
                *lineas, pendiente = pendiente.split(b"\n")
                for ln in lineas:
                    self._agregar(ln.decode("utf-8", "replace").rstrip("\r"))
        except OSError:
            pass
        if pendiente:
            self._agregar(pendiente.decode("utf-8", "replace"))
        codigo = proc.wait()
        try:
            proc.stdout.close()
        except OSError:
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)               # restos del grupo que retengan puerto o camara
        except (ProcessLookupError, PermissionError):
            pass
        with self.lock:
            if proc is not self.proc:
                return
            pedido = self.deteniendo
            self.salida = {"codigo": codigo, "pedido": pedido, "ultimas": [l["x"] for l in list(self.buf)[-15:]],
                           "cuando": time.strftime("%H:%M:%S"), "duracion": time.time() - (self.t0 or time.time())}
            self._agregar(f"[lanzador] termino con codigo {codigo}" + (" (detenido desde el lanzador)" if pedido else " (inesperado)"), "lanzador")
            self.proc, self.deteniendo = None, False
            if self.archivo_log:
                try:
                    self.archivo_log.close()
                except OSError:
                    pass
                self.archivo_log = None

    def detener(self, bloquear=True):
        with self.lock:
            proc = self.proc
            if proc is None or proc.poll() is not None:
                raise RuntimeError("no hay nada corriendo")
            if self.deteniendo:
                return
            self.deteniendo = True
        if bloquear:
            self._secuencia_parada(proc)
        else:
            threading.Thread(target=self._secuencia_parada, args=(proc,), daemon=True).start()

    def _secuencia_parada(self, proc):
        pid = proc.pid
        for senal, espera, nombre in ((signal.SIGINT, self.espera_sigint, "SIGINT (Ctrl+C)"), (signal.SIGTERM, self.espera_sigterm, "SIGTERM"),
                                      (signal.SIGKILL, 3.0, "SIGKILL")):
            self._agregar(f"[lanzador] enviando {nombre} al grupo {pid}", "lanzador")
            try:
                os.killpg(pid, senal)
            except ProcessLookupError:
                break
            fin = time.time() + espera
            while time.time() < fin and proc.poll() is None:
                time.sleep(0.05)
            if proc.poll() is not None:
                break
        fin = time.time() + 5
        while time.time() < fin:
            with self.lock:
                if self.proc is not proc:
                    return
            time.sleep(0.05)

    def estado(self, desde=0):
        with self.lock:
            corr = self.proc is not None and self.proc.poll() is None
            return {"corriendo": corr, "deteniendo": self.deteniendo and corr, "pid": self.proc.pid if corr else None,
                    "segundos": (time.time() - self.t0) if corr else 0, "config_activa": self.cfg if corr else None,
                    "salida": self.salida, "n": self.n, "lineas": [l for l in self.buf if l["i"] > desde],
                    "primera": self.buf[0]["i"] if self.buf else 0}

    def limpiar_registros(self):
        with self.lock:
            self.buf.clear()


# ------------------------------------------------------------------ deteccion (solo lectura)
def puerto_libre(puerto):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", puerto))
        return True
    except OSError as e:
        return False if e.errno == errno.EADDRINUSE else None
    finally:
        s.close()


def quien_usa_puerto(puerto):
    """[(pid, linea de comando)] de los procesos que escuchan en ese puerto (para ofrecer liberarlo)."""
    try:
        r = subprocess.run(["ss", "-ltnpH", f"sport = :{puerto}"], capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return []
    out = []
    for pid in sorted({int(m) for m in re.findall(r"pid=(\d+)", r.stdout)}):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                out.append((pid, f.read().replace(b"\0", b" ").decode("utf-8", "replace").strip()))
        except OSError:
            pass
    return out


def dispositivo_ocupado(ruta):
    if not os.path.exists(ruta):
        return None
    real = os.path.realpath(ruta)
    try:
        r = subprocess.run(["fuser", real], capture_output=True, text=True, timeout=3)
        return r.returncode == 0
    except FileNotFoundError:
        pass
    except subprocess.SubprocessError:
        return None
    for fd in glob.glob("/proc/[0-9]*/fd/*"):
        try:
            if os.path.realpath(fd) == real:
                return True
        except OSError:
            continue
    return False


def hacer_ping(ip):
    try:
        return subprocess.run(["ping", "-c1", "-W1", ip], capture_output=True, timeout=4).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return None


def tiene_ip(ip):
    try:
        r = subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True, timeout=3)
        return bool(re.search(rf"\binet {re.escape(ip)}/", r.stdout))
    except (OSError, subprocess.SubprocessError):
        return None


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def item(id, nombre, estado, detalle, requerido=False, accion=None):
    """estado: ok | alerta | error | na.  `requerido` solo cuenta si estado == error."""
    return {"id": id, "nombre": nombre, "estado": estado, "detalle": detalle, "requerido": bool(requerido), "accion": accion}


def deteccion_regalo(c, propio, real, sim):
    """Secuencia regalo: solo el brazo. Requerido: IRC5 (si real) y el puerto del panel libre; PLC y camaras no se usan."""
    out = [item("plc", "PLC S7-1200", "na", "no se usa en la secuencia regalo"),
           item("cam1", "Camaras", "na", "no se usan en la secuencia regalo")]
    ruta = os.path.join(PROYECTO, "..", "03_final_robotica", "11_robot_integracion", "ruta_regalo.json")
    rj = leer_json(ruta) or {}
    out.append(item("ruta", "Ruta regalo", "ok" if rj.get("dejado") else "error",
                    "ruta_regalo.json con recoger, alzar, volver y dejar" if rj.get("dejado") else "falta ruta_regalo.json (o sin el dejado)", True))
    if sim:
        out.append(item("brazo", "Brazo ABB IRB 120", "na", "simulado"))
    else:
        irc_ok = hacer_ping(IP_IRC5)
        if real:
            out.append(item("brazo", "Brazo ABB IRB 120", "ok" if irc_ok else "error",
                            f"IRC5 responde en {IP_IRC5}" if irc_ok else f"el IRC5 no responde en {IP_IRC5}: controlador apagado o cable", True))
            hoy = datetime.date.today().isoformat()
            go, ev = leer_json(os.path.join(REPO_VEVAS, "GO_VEVAS.json")), leer_json(os.path.join(REPO_VEVAS, "evidencia_c02.json"))
            go_ok = bool(go) and str(go.get("decision", "")).upper() == "GO" and go.get("fecha") == hoy
            out.append(item("go", "GO de hoy y evidencia C02", "ok" if (go_ok and ev and ev.get("ok")) else "alerta",
                            "GO de hoy y C02 verificado" if (go_ok and ev and ev.get("ok")) else "falta el GO de hoy o la evidencia C02: el panel se negara a mover el robot"))
        else:
            out.append(item("brazo", "Brazo ABB IRB 120", "ok" if irc_ok else "alerta",
                            "en seco: lee el brazo, no lo mueve" + ("" if irc_ok else " (IRC5 no detectado: parte de la pose inicial)")))
    procs = quien_usa_puerto(c["puerto_interfaz"])
    nombre = f"Puerto {c['puerto_interfaz']} (panel)"
    if propio:
        out.append(item("puerto_i", nombre, "ok", "en uso por lo que acabas de lanzar"))
    elif procs:
        pid, cmd = procs[0]
        seguro = any(x in cmd for x in ("servidor_pc.py", "interfaz.py", "regalo_web.py"))
        out.append(item("puerto_i", nombre, "error", f"ocupado por el proceso {pid}" + (" (un servidor anterior)" if seguro else " (ajeno al proyecto)"), True,
                        {"liberar": c["puerto_interfaz"]} if seguro else None))
    else:
        out.append(item("puerto_i", nombre, "ok", "libre"))
    return out


def deteccion(c, gestor=None, vista=None):
    """Lista de items detectados para la configuracion `c`. Solo PLC y brazo son REQUERIDOS (estado error = bloquea Iniciar);
    todo lo demas es opcional: alerta (rojo) pero deja iniciar."""
    propio = gestor is not None and gestor.corriendo()
    real, seco, sim = c["modo"] == "real", c["modo"] == "seco", c["modo"] == "simulado"
    if c["secuencia"] == "regalo":
        return deteccion_regalo(c, propio, real, sim)
    with ThreadPoolExecutor(max_workers=6) as ex:
        f_plc = ex.submit(hacer_ping, IP_PLC)
        f_irc = ex.submit(hacer_ping, IP_IRC5)
        f_ip = ex.submit(tiene_ip, IP_PC)
        f_c1 = ex.submit(dispositivo_ocupado, CAMARA1_RUTA)
        f_c2 = ex.submit(dispositivo_ocupado, CAMARA2_RUTA)
        f_pto = ex.submit(quien_usa_puerto, PUERTO_PLC)
        f_pti = ex.submit(quien_usa_puerto, c["puerto_interfaz"])
        plc_ok, irc_ok, ip_ok, c1_ocup, c2_ocup, pto_plc, pto_int = (f.result() for f in (f_plc, f_irc, f_ip, f_c1, f_c2, f_pto, f_pti))
    out = []
    # --- requeridos
    if sim or c["plc"] == "simulado":
        out.append(item("plc", "PLC S7-1200", "na", "simulado (no hace falta el equipo)"))
    else:
        out.append(item("plc", "PLC S7-1200", "ok" if plc_ok else "error", f"responde en {IP_PLC}" if plc_ok else f"no responde a ping en {IP_PLC}: cable, energia o IP", True))
    if sim:
        out.append(item("brazo", "Brazo ABB IRB 120", "na", "simulado"))
    elif real:
        out.append(item("brazo", "Brazo ABB IRB 120", "ok" if irc_ok else "error", f"IRC5 responde en {IP_IRC5}" if irc_ok else f"el IRC5 no responde en {IP_IRC5}: controlador apagado o cable", True))
    else:
        out.append(item("brazo", "Brazo ABB IRB 120", "ok" if irc_ok else "alerta", "en seco: no se mueve" + (" (IRC5 presente)" if irc_ok else " (IRC5 no detectado, no hace falta)")))
    # --- opcionales
    if not sim:
        out.append(item("red", f"Red del PC ({IP_PC})", "na" if c["plc"] == "simulado" else ("ok" if ip_ok else "alerta"),
                        "no hace falta con PLC simulado" if c["plc"] == "simulado" else (f"la tarjeta tiene {IP_PC}" if ip_ok else f"el PC no tiene la IP {IP_PC}: el PLC no podra conectarse")))
        if c["cam1"]:
            if not os.path.exists(CAMARA1_RUTA):
                out.append(item("cam1", "Camara 1 (cenital)", "alerta", f"no hay {CAMARA1_RUTA}: se lanzara SIN camara (lectura simulada, giro 0)"))
            elif c1_ocup and not propio and not (vista and vista.abierta()):
                out.append(item("cam1", "Camara 1 (cenital)", "alerta", "ocupada por otro programa: cierralo (camara, ensenar...) o se lanzara sin camara"))
            else:
                out.append(item("cam1", "Camara 1 (cenital)", "ok", "detectada" + (" · en uso por la vista previa" if vista and vista.abierta() else "")))
        else:
            out.append(item("cam1", "Camara 1 (cenital)", "na", "desactivada en la configuracion (sin camara: lectura simulada)"))
        if c["cam2"]:
            if not os.path.exists(CAMARA2_RUTA):
                out.append(item("cam2", "Camara 2 (frontal)", "alerta", "no esta conectada: la camara 2 no actuara"))
            elif c2_ocup and not propio:
                out.append(item("cam2", "Camara 2 (frontal)", "alerta", "ocupada por otro programa: cierralo o no actuara"))
            else:
                modelo = os.path.join(PROYECTO, "..", "04_final_vision", "14_camara_frontal", "modelo_frontal_v1", "modelo_svm.xml")
                out.append(item("cam2", "Camara 2 (frontal)", "ok" if os.path.exists(modelo) else "alerta",
                                "detectada con su modelo" if os.path.exists(modelo) else "falta el modelo entrenado"))
        else:
            out.append(item("cam2", "Camara 2 (frontal)", "na", "desactivada: solo la camara 1"))
        ref = leer_json(os.path.join(VISION, "referencias_aruco.json")) or {}
        n_ref = len(ref.get("marcadores", {}))
        if c["cam1"]:
            if vista and vista.abierta():
                e = vista.estado()
                if e.get("movida"):
                    out.append(item("aruco", "Calibracion de la camara 1", "alerta", f"CAMARA MOVIDA ({e['mov_medio']:.1f} px): recalibra antes de arrancar"))
                elif e.get("vistos", 0) < 3:
                    out.append(item("aruco", "Calibracion de la camara 1", "alerta", f"solo se ven {e.get('vistos', 0)}/{e.get('ref', n_ref)} marcadores ArUco"))
                else:
                    out.append(item("aruco", "Calibracion de la camara 1", "ok", f"ArUco {e['vistos']}/{e['ref']} en su sitio ({e['mov_medio']:.1f} px)"))
            else:
                out.append(item("aruco", "Calibracion de la camara 1", "ok" if n_ref >= 3 else "alerta",
                                f"referencia guardada ({n_ref} marcadores); abre la vista previa para verificarla" if n_ref >= 3 else "sin referencia ArUco guardada: calibra en la vista previa"))
        if real:
            hoy = datetime.date.today().isoformat()
            go, ev = leer_json(os.path.join(REPO_VEVAS, "GO_VEVAS.json")), leer_json(os.path.join(REPO_VEVAS, "evidencia_c02.json"))
            go_ok = bool(go) and str(go.get("decision", "")).upper() == "GO" and go.get("fecha") == hoy
            out.append(item("go", "GO de hoy y evidencia C02", "ok" if (go_ok and ev and ev.get("ok")) else "alerta",
                            "GO de hoy y C02 verificado" if (go_ok and ev and ev.get("ok")) else "falta el GO de hoy o la evidencia C02: el servidor se negara a mover el robot (protocolo del docente)"))
    # --- puertos
    for p, procs, nombre in ((PUERTO_PLC, pto_plc, "Puerto 2000 (enlace con el PLC)"), (c["puerto_interfaz"], pto_int, f"Puerto {c['puerto_interfaz']} (interfaz)")):
        if sim and p == PUERTO_PLC:
            continue
        if propio:
            out.append(item(f"puerto{p}", nombre, "ok", "en uso por lo que acabas de lanzar"))
        elif procs:
            pid, cmd = procs[0]
            seguro = ("servidor_pc.py" in cmd or "interfaz.py" in cmd or "plc_simulado" in cmd or "lanzar_par" in cmd or "regalo_web.py" in cmd)
            out.append(item(f"puerto{p}", nombre, "error", f"ocupado por el proceso {pid}" + (" (un servidor anterior)" if seguro else " (ajeno al proyecto)"), True,
                            {"liberar": p} if seguro else None))
        else:
            out.append(item(f"puerto{p}", nombre, "ok", "libre"))
    return out


def requeridos_faltantes(items):
    return [i for i in items if i["requerido"] and i["estado"] == "error"]


def alertas(items):
    return [i for i in items if i["estado"] == "alerta"]


# ------------------------------------------------------------------ vista previa de la camara 1 (ArUco)
class VistaCamara:
    """Abre la camara 1 con los mismos ajustes que el servidor y muestra los ArUco esperados (naranja) y los detectados (celeste).
    SOLO mientras no hay nada lanzado (la camara es exclusiva); se cierra sola a los 90 s sin mirarla y al iniciar."""

    def __init__(self):
        self.cam, self.lock, self.t_uso, self.error = None, threading.RLock(), 0.0, None
        self._cache = (0.0, b"")
        self._vigia = None

    def abierta(self):
        return self.cam is not None

    def abrir(self):
        with self.lock:
            if self.cam is not None:
                return True
            try:
                if VISION not in sys.path:
                    sys.path.insert(0, VISION)
                from clasificador_camara import ClasificadorCamara
                self.cam = ClasificadorCamara(verbose=False, nombre="vista previa")
                self.cam.mostrar = True
                self.error = None
            except Exception as ex:  # noqa: BLE001
                self.cam, self.error = None, f"{type(ex).__name__}: {ex}"
                return False
            self.t_uso = time.monotonic()
            if self._vigia is None or not self._vigia.is_alive():
                self._vigia = threading.Thread(target=self._vigilar, daemon=True)
                self._vigia.start()
            return True

    def _vigilar(self):
        while self.cam is not None:
            time.sleep(2)
            if time.monotonic() - self.t_uso > 90:
                self.cerrar()

    def cerrar(self):
        with self.lock:
            if self.cam is not None:
                try:
                    self.cam.cerrar()
                except Exception:  # noqa: BLE001
                    pass
                self.cam = None
            self._cache = (0.0, b"")

    def _frame_balanceado(self):
        import ver_caja as V
        hist = list(self.cam.bgr_hist)
        return V.balance(hist[-1][1]) if hist else None

    def estado(self):
        import referencias as RF
        with self.lock:
            if self.cam is None:
                return {}
            fb = self._frame_balanceado()
            if fb is None:
                return {"vistos": 0, "ref": len(RF.REF["marcadores"]), "mov_medio": 0.0, "movida": False, "sin_imagen": True}
            e = RF.estado(fb)
            return {"vistos": e["vistos"], "ref": e["ref"], "mov_medio": round(e["mov_medio"], 2), "movida": bool(e["movida"]),
                    "sin_referencia": bool(e["sin_referencia"]), "ids": sorted(e["det"]), "desp": {str(k): round(v, 1) for k, v in e.get("desp", {}).items()}}

    def jpeg(self):
        import cv2
        import numpy as np
        ahora = time.monotonic()
        if ahora - self._cache[0] < 0.1:
            return self._cache[1]
        self.t_uso = ahora
        img = None
        if self.cam is not None:
            self.cam.t_vis = ahora
            img = self.cam.vis
        if img is None:
            img = np.full((480, 640, 3), 28, np.uint8)
            cv2.putText(img, "camara 1 cerrada o sin imagen", (150, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (160, 160, 160), 2)
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
        self._cache = (ahora, buf.tobytes() if ok else b"")
        return self._cache[1]

    def recalibrar(self):
        """Aprende los ArUco visibles (mediana de 10 cuadros; hacen falta >= 3). Devuelve (ok, mensaje)."""
        import referencias as RF
        with self.lock:
            if self.cam is None:
                return False, "abre primero la vista de la camara"
            frames = []
            for _ in range(10):
                f = self._frame_balanceado()
                if f is not None:
                    frames.append(f.copy())
                time.sleep(0.12)
            n = RF.aprender(frames) if frames else 0
            RF.recargar()
            if not n:
                return False, "no se pudo: hacen falta al menos 3 marcadores ArUco visibles y quietos"
            return True, f"calibrada: {n} marcadores guardados"


# ------------------------------------------------------------------ resumen para la pantalla de confirmacion
def resumen(c, items):
    modo = {"real": "REAL · el brazo se moverá", "seco": "SECO · el brazo NO se mueve", "simulado": "SIMULADO · nada conectado"}[c["modo"]]
    if c["secuencia"] == "regalo":
        filas = [("Secuencia", "REGALO · solo el brazo (sin cámara ni PLC)"), ("Modo", modo)]
        if es_real(c):
            filas.append(("Velocidad", f"{c['velocidad']:g} %" if c["velocidad"] is not None else "la del módulo del controlador"))
        filas.append(("Panel", f"puerto {c['puerto_interfaz']}"))
        return {"filas": filas, "alertas": [{"nombre": i["nombre"], "detalle": i["detalle"]} for i in alertas(items)],
                "requeridos": [{"nombre": i["nombre"], "detalle": i["detalle"]} for i in requeridos_faltantes(items)],
                "aviso_real": ("Con el brazo real: docente presente, zona libre (J1 gira hasta 109° a la izquierda), aire a 4 bar y una mano en la seta." if es_real(c) else None)}
    filas = [("Secuencia", "CAJAS · cámara + PLC + brazo"), ("Modo", modo)]
    if c["modo"] != "simulado":
        filas += [("PLC", "real" if c["plc"] == "real" else "simulado"), ("Cámara 1", "con cámara" if c["cam1"] else "sin cámara (lectura simulada)"),
                  ("Cámara 2", "activa (solo paros / caja que desaparece)" if c["cam2"] else "desactivada")]
        if es_real(c):
            filas.append(("Velocidad", f"{c['velocidad']:g} %" if c["velocidad"] is not None else "la del módulo del controlador"))
    else:
        filas.append(("Velocidad de la simulación", f"x{c['x_sim']:g}"))
    filas += [("Recojo", c["recojo"].replace("_", " ")), ("Dejado", c["dejado"].replace("_", " ")),
              ("Interfaz", f"puerto {c['puerto_interfaz']} · cámaras {'1 y 2' if c['interfaz_camaras'] == '12' else c['interfaz_camaras']} · "
                           f"forzado {'sí' if c['interfaz_forzado'] else 'no'} · rutas sin probar {'sí' if c['interfaz_sin_probar'] else 'no'}")]
    return {"filas": filas, "alertas": [{"nombre": i["nombre"], "detalle": i["detalle"]} for i in alertas(items)],
            "requeridos": [{"nombre": i["nombre"], "detalle": i["detalle"]} for i in requeridos_faltantes(items)],
            "aviso_real": ("Con el brazo real: docente presente, zona libre, aire a 4 bar y una mano en la seta." if es_real(c) else None)}


# ------------------------------------------------------------------ servidor HTTP
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}


def post_a_interfaz(puerto, ruta):
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{int(puerto)}{ruta}", data=b"", method="POST")
        with urllib.request.urlopen(req, timeout=3) as r:
            return json.loads(r.read().decode())
    except Exception as ex:  # noqa: BLE001
        return {"ok": False, "msg": f"la interfaz no responde ({type(ex).__name__})"}


def panel_responde(puerto):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{int(puerto)}/api/estado", timeout=0.6) as r:
            return 200 <= r.status < 300
    except Exception:  # noqa: BLE001
        return False


def abrir_interfaz_cuando_responda(puerto, gestor, maximo=60):
    def hilo():
        t0 = time.time()
        while time.time() - t0 < maximo and gestor.corriendo():
            if panel_responde(puerto):
                try:
                    webbrowser.open(f"http://127.0.0.1:{puerto}")
                except Exception:  # noqa: BLE001
                    pass
                return
            time.sleep(0.7)
    threading.Thread(target=hilo, daemon=True).start()


def crear_servidor(gestor, puerto=PUERTO_WEB, ruta_config=CONFIG_JSON, vista=None):
    vista = vista if vista is not None else VistaCamara()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _host_valido(self):
            return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

        def _origen_valido(self):
            o = self.headers.get("Origin")
            return o is None or o.split("://", 1)[-1].split(":")[0] in ("127.0.0.1", "localhost")

        def _enviar(self, codigo, cuerpo, tipo):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(cuerpo)
            except OSError:
                pass

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False).encode(), "application/json")

        def do_GET(self):
            if not self._host_valido():
                return self._json(403, {"error": "host no permitido"})
            ruta, _, consulta = self.path.partition("?")
            if ruta == "/api/estado":
                m = re.search(r"desde=(\d+)", consulta)
                e = gestor.estado(int(m.group(1)) if m else 0)
                e["panel"] = bool(e["corriendo"] and e["config_activa"] and panel_responde(e["config_activa"]["puerto_interfaz"]))
                return self._json(200, e)
            if ruta == "/api/config":
                return self._json(200, cargar_config(ruta_config))
            if ruta == "/api/deteccion":
                c = cargar_config(ruta_config)
                items = deteccion(c, gestor, vista)
                return self._json(200, {"items": items, "bloqueado": bool(requeridos_faltantes(items)), "cam": {"abierta": vista.abierta(), "error": vista.error}})
            if ruta == "/api/cam1.jpg":
                try:
                    return self._enviar(200, vista.jpeg(), "image/jpeg")
                except Exception:  # noqa: BLE001
                    return self._enviar(500, b"", "image/jpeg")
            if ruta == "/api/cam1_estado":
                try:
                    return self._json(200, {"abierta": vista.abierta(), "error": vista.error, **vista.estado()})
                except Exception as ex:  # noqa: BLE001
                    return self._json(200, {"abierta": vista.abierta(), "error": f"{type(ex).__name__}: {ex}"})
            if ruta == "/api/descargar":
                texto = "\n".join(f"{l['t']} {l['x']}" for l in gestor.buf)
                return self._enviar(200, texto.encode(), "text/plain; charset=utf-8")
            if ruta == "/":
                ruta = "/index.html"
            base = os.path.realpath(WEB)
            destino = os.path.realpath(os.path.join(base, ruta.lstrip("/")))
            if not destino.startswith(base + os.sep) or not os.path.isfile(destino):
                return self._json(404, {"error": "no existe"})
            with open(destino, "rb") as f:
                self._enviar(200, f.read(), TIPOS.get(os.path.splitext(destino)[1], "application/octet-stream"))

        def _cuerpo(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > 20000:
                raise ConfigInvalida("cuerpo demasiado grande")
            return json.loads(self.rfile.read(n).decode() or "{}") if n else {}

        def do_POST(self):
            if not self._host_valido() or not self._origen_valido():
                return self._json(403, {"ok": False, "msg": "origen no permitido"})
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                return self._json(415, {"ok": False, "msg": "se espera JSON"})
            try:
                cuerpo = self._cuerpo()
                ruta = self.path
                if ruta == "/api/config":
                    c = validar_config(cuerpo)
                    guardar_config(c, ruta_config)
                    return self._json(200, {"ok": True, "config": c})
                if ruta == "/api/resumen":
                    c = validar_config(cuerpo)
                    return self._json(200, {"ok": True, "resumen": resumen(c, deteccion(c, gestor, vista))})
                if ruta == "/api/iniciar":
                    c = validar_config(cuerpo.get("config", {}))
                    if cuerpo.get("confirmado") is not True:
                        return self._json(400, {"ok": False, "msg": "falta la confirmacion de la pantalla"})
                    vista.cerrar()                                           # la camara es exclusiva: se libera para el servidor
                    time.sleep(0.4)
                    falt = requeridos_faltantes(deteccion(c, gestor, vista))
                    if falt:
                        return self._json(409, {"ok": False, "msg": "falta lo requerido: " + "; ".join(f"{i['nombre']} ({i['detalle']})" for i in falt)})
                    guardar_config(c, ruta_config)
                    pid = gestor.iniciar(c)
                    if c["interfaz_abrir"]:
                        abrir_interfaz_cuando_responda(c["puerto_interfaz"], gestor)
                    return self._json(200, {"ok": True, "pid": pid})
                if ruta == "/api/detener":
                    gestor.detener(bloquear=False)
                    return self._json(200, {"ok": True})
                if ruta == "/api/camara":
                    accion = cuerpo.get("accion")
                    if accion == "abrir":
                        if gestor.corriendo():
                            return self._json(409, {"ok": False, "msg": "la camara la usa el servidor lanzado: mirala en la interfaz"})
                        ok = vista.abrir()
                        return self._json(200, {"ok": ok, "msg": "camara abierta" if ok else (vista.error or "no se pudo abrir")})
                    if accion == "cerrar":
                        vista.cerrar()
                        return self._json(200, {"ok": True, "msg": "camara cerrada"})
                    if accion == "recalibrar":
                        ok, msg = vista.recalibrar()
                        return self._json(200, {"ok": ok, "msg": msg})
                    return self._json(400, {"ok": False, "msg": "accion desconocida"})
                if ruta == "/api/liberar":
                    p = int(cuerpo.get("puerto", 0))
                    cmd = quien_usa_puerto(p)
                    muertos = []
                    for pid, linea in cmd:
                        if any(k in linea for k in ("servidor_pc.py", "interfaz.py", "plc_simulado", "lanzar_par")):
                            try:
                                os.killpg(os.getpgid(pid), signal.SIGTERM)
                            except (ProcessLookupError, PermissionError):
                                try:
                                    os.kill(pid, signal.SIGTERM)
                                except OSError:
                                    continue
                            muertos.append(pid)
                    return self._json(200, {"ok": bool(muertos), "msg": f"liberado (procesos {muertos})" if muertos else "no hay un proceso del proyecto en ese puerto"})
                if ruta in ("/api/parar", "/api/cero"):
                    c = (gestor.cfg or cargar_config(ruta_config))
                    return self._json(200, post_a_interfaz(c["puerto_interfaz"], ruta))
                if ruta == "/api/limpiar":
                    gestor.limpiar_registros()
                    return self._json(200, {"ok": True})
                return self._json(404, {"ok": False, "msg": "no existe"})
            except ConfigInvalida as ex:
                return self._json(400, {"ok": False, "msg": str(ex)})
            except RuntimeError as ex:
                return self._json(409, {"ok": False, "msg": str(ex)})
            except (ValueError, TypeError) as ex:
                return self._json(400, {"ok": False, "msg": f"peticion invalida: {ex}"})

    srv = ThreadingHTTPServer(("127.0.0.1", puerto), H)
    srv.daemon_threads = True
    return srv


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", type=int, default=PUERTO_WEB)
    ap.add_argument("--no-abrir", action="store_true", help="no abrir el navegador")
    a = ap.parse_args()
    g = Gestor()
    try:
        srv = crear_servidor(g, a.puerto)
    except OSError as ex:
        if ex.errno == errno.EADDRINUSE and panel_responde(a.puerto):       # ya hay un lanzador corriendo: solo se abre su pagina
            print(f"Ya hay un lanzador corriendo en http://127.0.0.1:{a.puerto}: abriendo esa pagina (para reiniciarlo, cierra el otro con Ctrl+C).", flush=True)
            if not a.no_abrir:
                webbrowser.open(f"http://127.0.0.1:{a.puerto}")
            return
        raise
    print(f"Lanzador en http://127.0.0.1:{a.puerto}  (Ctrl+C para salir; si hay algo corriendo se detiene)", flush=True)
    if not a.no_abrir:
        threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{a.puerto}")).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if g.corriendo():
            g.detener()


if __name__ == "__main__":
    main()
