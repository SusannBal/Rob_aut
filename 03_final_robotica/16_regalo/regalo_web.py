#!/usr/bin/env python3
"""Panel de la SECUENCIA REGALO: solo el brazo (sin camara ni PLC). Lo lanza el lanzador (Secuencia: Regalo) o a mano:

    python3 regalo_web.py --sim 9200            simulado (nada conectado)
    python3 regalo_web.py --puerto 9200         en seco: lee el brazo real si responde, NO lo mueve
    python3 regalo_web.py --puerto 9200 --real --velocidad 10     brazo REAL

Pasos (ruta_regalo.json, probados en el robot real el 17-dic):
    ir al regalo (pinza abierta) -> cerrar pinza -> alzar 5 cm -> volver a pose_inicial_regalo (J3 sube con J5 sincronizado)
    -> dejar (retrae J2/J3, gira J1, extiende; pinza horizontal) -> abrir pinza -> volver a pose_inicial_regalo
Cada paso valida su punto de partida; el panel propone el SIGUIENTE segun donde esta el brazo y la pinza.
Movimiento: cada paso es UN recorrido continuo (zona z1, sin paradas; solo frena al final). Al volver desde el alzado o el regalo
el brazo SUBE 150 mm en vertical antes de girar J1.
Seguridad (real): GO de hoy + evidencia C02, confirmacion en pantalla en cada paso, PARAR corta el envio (el brazo termina lo ya
encolado, <= 2 tramos, y frena), la seta cableada sigue siendo la parada de seguridad. Mismos endpoints que la interfaz: /api/estado, /api/parar, /api/cero.
"""
import argparse
import json
import math
import os
import re
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(AQUI)
INTEG = os.path.join(PROYECTO, "..", "03_final_robotica", "11_robot_integracion")
WEB = os.path.join(AQUI, "web")
sys.path.insert(0, INTEG)
import prueba_sobre_caja as P  # noqa: E402  (arma sys.path con el repo VEVAS)
import ajustar_camara_robot as AJ  # noqa: E402
import ir_a_regalo as IR  # noqa: E402
from vevas.robot_irb120 import Robot  # noqa: E402
from vevas.jacobiano import analisis_singularidad  # noqa: E402
from vevas.rws_cliente import tiempo_movimiento, VLIM_DEG_S_DEFECTO  # noqa: E402

TOL = IR.TOL_CERCA_DEG
NOMBRES = {
    "llegar": "Ir al regalo", "cerrar": "Cerrar pinza", "alzar": "Alzar 5 cm", "volver": "Volver a pose inicial",
    "dejar": "Llevar a la pose de dejado", "abrir": "Abrir pinza (soltar)",
}
ORDEN = ["llegar", "cerrar", "alzar", "volver", "dejar", "abrir", "volver2"]
ROBOT = Robot()


def cargar_ruta():
    with open(os.path.join(INTEG, "ruta_regalo.json"), encoding="utf-8") as f:
        ruta = json.load(f)
    with open(os.path.join(INTEG, "poses_robot.json"), encoding="utf-8") as f:
        reposo = json.load(f)["poses"]["inicio_retraido"]
    return ruta, reposo


# ---------------------------------------------------------------------- robots
class RobotSim:
    """Robot simulado: interpola las juntas con la duracion del modelo C02 a la velocidad pedida."""
    real = False

    def __init__(self, q0, velocidad=10.0, etiqueta="SIMULADO"):
        self.q, self.pinza, self.vel, self.etiqueta = [float(v) for v in q0], 0, float(velocidad or 10.0), etiqueta

    def juntas(self):
        return list(self.q)

    def leer_pinza(self):
        return self.pinza

    def set_pinza(self, v):
        time.sleep(0.4)
        self.pinza = int(v)

    def mover(self, pasos, cancelar, al_q):
        """Simula el recorrido CONTINUO: frena solo al final (los puntos intermedios se pasan sin detenerse)."""
        vl = [v * self.vel / 5.0 for v in VLIM_DEG_S_DEFECTO]
        if not pasos:
            return True, "llegada"
        tramos, prev = [], list(self.q)
        for i, q in enumerate(pasos):
            t = tiempo_movimiento(q, prev, vl, 2.5, 0.5 if i == len(pasos) - 1 else 0.2)
            tramos.append((prev, q, t))
            prev = q
        for i, (a, q, t) in enumerate(tramos):
            if cancelar.is_set():
                return False, f"PARAR: detenido antes de la orden {i + 1}/{len(pasos)}"
            n = max(2, int(t / 0.05))
            for k in range(1, n + 1):                                   # velocidad constante: no frena entre puntos
                self.q = [x + (y - x) * k / n for x, y in zip(a, q)]
                al_q(self.q, i + 1, len(pasos))
                time.sleep(t / n)
        return True, "llegada (recorrido continuo)"

    def cerrar(self):
        pass


class RobotReal:
    """Brazo real por RWS (cliente VEVAS). Una sola sesion; las lecturas y las ordenes no se cruzan (lock)."""
    real = True
    etiqueta = "REAL"

    def __init__(self, ip, senal="DO7"):
        from vevas.rws_cliente import Cliente
        import envio as ENV
        import pinza as PZ
        self.c, self.ENV = Cliente(ip=ip), ENV
        self.pz = PZ.PinzaDO(self.c, "mono", senal, dry_run=False)
        self.lock = threading.Lock()

    def juntas(self):
        with self.lock:
            return [float(v) for v in self.c.joints_deg()]

    def leer_pinza(self):
        with self.lock:
            return int(self.pz.estado())

    def set_pinza(self, v):
        with self.lock:
            (self.pz.cerrar if v else self.pz.abrir)()

    def mover(self, pasos, cancelar, al_q):
        """Recorrido CONTINUO: puntos intermedios con zona z1 (el brazo no para) y solo el ultimo con fine.
        Si el modulo RAPID no soporta zonas, cae a punto por punto."""
        if not pasos:
            return True, "llegada"
        if cancelar.is_set():
            return False, "PARAR: detenido antes de empezar"
        n = len(pasos)

        def progreso(tomados, total):
            if 0 < tomados <= n:
                al_q(pasos[tomados - 1], tomados, n)
        with self.lock:
            ok, codigo, msg = self.ENV.enviar_recorrido(self.c, pasos, cancelar=cancelar, al_progreso=progreso)
        if ok:
            al_q(pasos[-1], n, n)
            return True, "llegada (recorrido continuo, sin paradas)"
        if "no soporta movimiento continuo" not in str(msg):
            return False, f"recorrido continuo: {msg}"
        return self._mover_punto_a_punto(pasos, cancelar, al_q)

    def _mover_punto_a_punto(self, pasos, cancelar, al_q):
        patron = re.compile(r"J1=\s*([-\d.]+) J2=\s*([-\d.]+) J3=\s*([-\d.]+) J4=\s*([-\d.]+) J5=\s*([-\d.]+) J6=\s*([-\d.]+)")
        for i, q in enumerate(pasos, 1):
            if cancelar.is_set():
                return False, f"PARAR: detenido antes de la orden {i}/{len(pasos)}"

            def eco(txt, i=i):
                m = patron.search(str(txt))
                if m:
                    al_q([float(x) for x in m.groups()], i, len(pasos))
            with self.lock:
                ok, codigo, msg = self.ENV.enviar(self.c, q, cancelar=cancelar, eco=eco)
            if not ok or codigo != 2:
                return False, f"orden {i}/{len(pasos)}: {msg}"
            al_q(q, i, len(pasos))
        return True, "llegada"

    def fijar_velocidad(self, pct):
        import velocidad as V
        with self.lock:
            return V.fijar(self.c, pct)

    def cerrar(self):
        self.c.cerrar()


# ---------------------------------------------------------------------- logica de la secuencia
class Secuencia:
    def __init__(self, robot, modo):
        self.robot, self.modo = robot, modo
        self.ruta, self.reposo = cargar_ruta()
        self.dj = self.ruta["dejado"]
        self.q = robot.juntas()
        self.pinza = robot.leer_pinza()
        self.ocupado, self.accion, self.progreso = None, None, (0, 0)
        self.cancelar = threading.Event()
        self.eventos, self.n_ev = [], 0
        self.lock = threading.Lock()
        threading.Thread(target=self._sondeo, daemon=True).start()

    # --- estado
    def evento(self, txt, nivel="info"):
        with self.lock:
            self.n_ev += 1
            self.eventos.append({"n": self.n_ev, "t": time.strftime("%H:%M:%S"), "txt": txt, "nivel": nivel})
            self.eventos = self.eventos[-200:]
        print(f"[{time.strftime('%H:%M:%S')}] {txt}", flush=True)

    def _sondeo(self):
        while True:
            if not self.ocupado:
                try:
                    self.q = self.robot.juntas()
                    self.pinza = self.robot.leer_pinza()
                except Exception as ex:  # noqa: BLE001
                    self.error_lectura = f"{type(ex).__name__}: {ex}"
                else:
                    self.error_lectura = None
            time.sleep(0.5)

    def donde(self, q=None):
        q = self.q if q is None else q
        d = IR.dist
        for nombre, ref in (("pose_inicial_regalo", self.ruta["pose_inicial_regalo"]), ("regalo", self.ruta["objetivo_ensenado"]),
                            ("alzado", self.ruta["pasos_alzar"][-1]), ("dejado", self.dj["pose_dejado"]), ("inicio_retraido", self.reposo)):
            if d(q, ref) < TOL:
                return nombre
        return None

    def siguiente(self):
        """Paso sugerido segun la pose y la pinza."""
        lugar, cerrada = self.donde(), self.pinza == 1
        if lugar == "pose_inicial_regalo":
            return "dejar" if cerrada else "llegar"
        if lugar == "regalo":
            return "alzar" if cerrada else "cerrar"
        if lugar == "alzado":
            return "volver"
        if lugar == "dejado":
            return "volver" if not cerrada else "abrir"
        return "volver"

    def plan(self, accion):
        """(pasos, motivo) o (None, motivo_del_rechazo)."""
        lugar, cerrada = self.donde(), self.pinza == 1
        if accion == "volver":
            pasos, motivo = IR.plan_volver(self.q, self.ruta, self.reposo)
            return pasos, motivo
        if accion == "llegar":
            if lugar != "pose_inicial_regalo":
                return None, "para ir al regalo el brazo debe estar en pose_inicial_regalo (Volver primero)"
            if cerrada:
                return None, "la pinza esta CERRADA: para ir a buscar el regalo debe estar abierta"
            return self.ruta["pasos_llegar"], "pose inicial -> 5 cm antes (juntas) -> ultimos 5 cm en recta"
        if accion == "alzar":
            if lugar != "regalo":
                return None, "alzar solo desde la pose del regalo"
            return self.ruta["pasos_alzar"], "avanza 5 cm hacia donde apunta la pinza a la misma altura"
        if accion == "dejar":
            if lugar != "pose_inicial_regalo":
                return None, "para dejar el regalo el brazo debe estar en pose_inicial_regalo (Volver primero)"
            return self.dj["pasos_dejar"], "retrae J2/J3, gira J1, extiende; pinza horizontal todo el camino"
        if accion in ("cerrar", "abrir"):
            return [], ("cierra la pinza (DO7 = 1)" if accion == "cerrar" else "abre la pinza (DO7 = 0): el regalo se suelta")
        return None, "accion desconocida"

    def tiempo(self, pasos):
        vel = getattr(self.robot, "vel", None) or self.velocidad or 10.0
        vl = [v * vel / 5.0 for v in VLIM_DEG_S_DEFECTO]
        prev, t = self.q, 0.0
        for q in pasos:
            t += tiempo_movimiento(q, prev, vl, 2.5, 0.5)
            prev = q
        return t

    velocidad = None

    def ejecutar(self, accion):
        if self.ocupado:
            return False, f"el brazo esta ocupado ({NOMBRES.get(self.ocupado, self.ocupado)})"
        pasos, motivo = self.plan(accion)
        if pasos is None:
            return False, motivo
        if pasos:
            problemas, _t = P.validar([(accion, [(accion, q) for q in pasos])], self.q)
            if problemas:
                return False, "plan rechazado: " + "; ".join(problemas)
        if self.robot.real:
            try:
                ev = json.load(open(P.EVIDENCIA))
            except (OSError, ValueError):
                ev = {}
            if not ev.get("ok"):
                return False, "evidencia_c02.json no aprobada: primero C02"
            go = P.go_de_hoy()
            if go:
                return False, "GO: " + str(go)
        self.cancelar.clear()
        self.ocupado, self.progreso = accion, (0, len(pasos))
        threading.Thread(target=self._hilo, args=(accion, pasos, motivo), daemon=True).start()
        return True, f"{NOMBRES[accion]}: {motivo}"

    def _hilo(self, accion, pasos, motivo):
        try:
            self.evento(f"{NOMBRES[accion]} · {motivo}" + (f" · {len(pasos)} ordenes" if pasos else ""), "warn" if self.robot.real else "info")
            if accion in ("cerrar", "abrir"):
                self.robot.set_pinza(1 if accion == "cerrar" else 0)
                self.pinza = self.robot.leer_pinza()
                self.evento(f"pinza {'CERRADA' if self.pinza else 'abierta'}", "ok")
                return

            def al_q(q, i, n):
                self.q, self.progreso = list(q), (i, n)
            t0 = time.monotonic()
            ok, msg = self.robot.mover(pasos, self.cancelar, al_q)
            if ok:
                self.evento(f"{NOMBRES[accion]}: listo en {time.monotonic() - t0:.1f} s ({self.donde() or 'pose intermedia'})", "ok")
            else:
                self.evento(f"{NOMBRES[accion]}: {msg}", "error")
        except Exception as ex:  # noqa: BLE001
            self.evento(f"{NOMBRES[accion]}: {type(ex).__name__}: {ex}", "error")
        finally:
            self.ocupado = None
            try:
                self.q = self.robot.juntas()
            except Exception:  # noqa: BLE001
                pass

    def parar(self):
        self.cancelar.set()
        return True, "PARAR: el brazo termina la orden en curso y se detiene (la seta sigue a mano)"

    # --- foto para el panel
    def snapshot(self, desde=0):
        q = [float(v) for v in self.q]
        T = P.FK(q)
        punta = [round(float(v), 1) for v in AJ.punta(q, 170.0)]
        incl = math.degrees(math.acos(max(-1.0, min(1.0, -T[2, 2]))))
        M = ROBOT.marcos([math.radians(v) for v in q])
        cadena = [[round(float(m[0, 3]) * 1000, 1), round(float(m[1, 3]) * 1000, 1), round(float(m[2, 3]) * 1000, 1)] for m in M] + [punta]
        try:
            sigma = analisis_singularidad(ROBOT, [math.radians(v) for v in q])["sigma_min"]
        except Exception:  # noqa: BLE001
            sigma = None
        sig = None if self.ocupado else self.siguiente()
        planes = {}
        for a in ("llegar", "cerrar", "alzar", "volver", "dejar", "abrir"):
            pasos, motivo = self.plan(a)
            planes[a] = {"nombre": NOMBRES[a], "posible": pasos is not None and not self.ocupado, "motivo": motivo,
                         "ordenes": None if pasos is None else len(pasos), "t_s": None if not pasos else round(self.tiempo(pasos), 1)}
        with self.lock:
            ev = [e for e in self.eventos if e["n"] > desde]
        return {"modo": self.modo, "q": [round(v, 2) for v in q], "pinza": self.pinza, "punta": punta, "inclinacion": round(incl, 1),
                "horizontal_err": round(incl - 90.0, 1), "pitch_q235": round(q[1] + q[2] + q[4], 2), "sigma_min": None if sigma is None else round(sigma, 3),
                "cadena": cadena, "donde": self.donde(), "siguiente": sig, "ocupado": self.ocupado,
                "progreso": list(self.progreso), "planes": planes, "eventos": ev, "n_ev": self.n_ev,
                "error_lectura": getattr(self, "error_lectura", None), "velocidad": self.velocidad,
                "aros": [[502.5, -400, 552.5, 400], [-247.5, -400, -197.5, 400], [-197.5, 350, 502.5, 400], [-197.5, -400, 502.5, -350]]}


# ---------------------------------------------------------------------- HTTP
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}


def servidor(seq, puerto, host="127.0.0.1"):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, d, codigo=200):
            b = json.dumps(d).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            ruta = self.path.split("?")[0]
            if ruta == "/api/estado":
                m = re.search(r"desde=(\d+)", self.path)
                return self._json(seq.snapshot(int(m.group(1)) if m else 0))
            if ruta == "/":
                ruta = "/index.html"
            base = os.path.realpath(WEB)
            destino = os.path.realpath(os.path.join(base, ruta.lstrip("/")))
            if not destino.startswith(base + os.sep) or not os.path.isfile(destino):
                self.send_response(404)
                self.end_headers()
                return
            with open(destino, "rb") as f:
                b = f.read()
            self.send_response(200)
            self.send_header("Content-Type", TIPOS.get(os.path.splitext(destino)[1], "application/octet-stream"))
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_POST(self):
            origen = self.headers.get("Origin")
            if origen and origen not in (f"http://127.0.0.1:{puerto}", f"http://localhost:{puerto}"):
                return self._json({"ok": False, "msg": "origen no permitido"}, 403)
            n = int(self.headers.get("Content-Length") or 0)
            try:
                cuerpo = json.loads(self.rfile.read(n) or b"{}") if n else {}
            except ValueError:
                cuerpo = {}
            if self.path == "/api/parar":
                ok, msg = seq.parar()
            elif self.path == "/api/cero":                         # el boton «Volver a cero» del lanzador
                ok, msg = seq.ejecutar("volver") if cuerpo.get("confirmado", True) else (False, "sin confirmar")
            elif self.path == "/api/accion":
                a = cuerpo.get("accion")
                if a not in NOMBRES:
                    ok, msg = False, "accion desconocida"
                elif not cuerpo.get("confirmado"):
                    ok, msg = False, "falta confirmar en pantalla"
                else:
                    ok, msg = seq.ejecutar(a)
            else:
                return self._json({"ok": False, "msg": "no existe"}, 404)
            if not ok:
                seq.evento(str(msg), "error")
            self._json({"ok": bool(ok), "msg": msg})

    http = ThreadingHTTPServer((host, puerto), H)
    http.daemon_threads = True
    return http


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", type=int, default=9200)
    ap.add_argument("--sim", type=int, metavar="PUERTO", help="simulado (nada conectado) en ese puerto")
    ap.add_argument("--real", action="store_true", help="mueve el brazo REAL")
    ap.add_argument("--velocidad", type=float, help="5..50 % de la ficha (solo --real)")
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--no-abrir", action="store_true")
    a = ap.parse_args()
    ruta, _ = cargar_ruta()
    puerto = a.sim or a.puerto
    if a.sim:
        robot, modo = RobotSim(ruta["pose_inicial_regalo"], a.velocidad or 10.0), "simulado"
    elif a.real:
        robot, modo = RobotReal(a.ip), "real"
    else:
        q0 = ruta["pose_inicial_regalo"]
        try:
            from vevas.rws_cliente import Cliente
            c = Cliente(ip=a.ip)
            q0 = [float(v) for v in c.joints_deg()]
            c.cerrar()
            print("EN SECO: parto de las juntas reales del brazo; NO se movera", flush=True)
        except Exception as ex:  # noqa: BLE001
            print(f"EN SECO: el brazo no responde ({type(ex).__name__}); parto de pose_inicial_regalo", flush=True)
        robot, modo = RobotSim(q0, a.velocidad or 10.0, "SECO"), "seco"
    seq = Secuencia(robot, modo)
    if a.real:
        print("ATENCION: SECUENCIA REGALO con el BRAZO REAL. Docente presente, zona libre (J1 gira hasta 109 grados hacia la izquierda), "
              "aire a 4 bar y una mano en la seta. Sin camara ni PLC.", flush=True)
        if a.velocidad:
            try:
                seq.velocidad = robot.fijar_velocidad(a.velocidad)
                print(f"VELOCIDAD programada: {seq.velocidad:g} % de la ficha", flush=True)
            except Exception as ex:  # noqa: BLE001
                print(f"NO se pudo programar la velocidad {a.velocidad:g} %: {ex}", flush=True)
    else:
        seq.velocidad = a.velocidad or 10.0
    http = servidor(seq, puerto)
    print(f"PANEL REGALO ({modo.upper()}) en http://127.0.0.1:{puerto}", flush=True)
    seq.evento(f"panel listo · modo {modo} · brazo en {seq.donde() or 'una pose fuera de la secuencia'} · pinza {'CERRADA' if seq.pinza else 'abierta'}")
    if not a.no_abrir:
        threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{puerto}")).start()
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        seq.cancelar.set()
        robot.cerrar()
        print("panel regalo cerrado", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
