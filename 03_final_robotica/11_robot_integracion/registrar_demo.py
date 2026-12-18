#!/usr/bin/env python3
"""Enseñar a mano con la camara mirando: SOLO LECTURA del robot (RWS) + camara.

Mueves el brazo a mano (o con el FlexPendant). Este programa NUNCA mueve el brazo ni escribe en el controlador.
Cada muestra guarda: foto de la camara, juntas J1..J6, posicion de la brida (FK, mm), fase y pixel del punto de la caja.

Teclas (en la ventana):
  5 foto_negra  6 foto_blanca  7 foto_vacia (fotos para el clasificador de color, sin brazo)
  1 agarre   2 sobre_lectura   3 sobre_destino   4 soltar   0 libre   -> fase actual (etiqueta de las muestras)
  k = calibrar escala px/mm con la caja vista (CUADRO medido)   m = MEMORIZAR el punto de la caja (con el brazo FUERA de la imagen); luego en fase 1, g usa ese punto aunque el brazo lo tape
  f = aprender puntos fijos (acumula, mesa SIN caja)   x = vaciarlos   a = fase agarre (igual que 1)   j = fase GIRO (calibrar el giro de la muneca J6 con las cajas giradas)   g = guardar UNA muestra ahora      r = grabar continuo (cada --cada s) on/off
  q / ESC = salir
Salida: capturas_robot/sesion_HHMMSS/  (fotos + muestras.jsonl)
Luego:  python3 ajustar_camara_robot.py  para calibrar pixel -> mm del robot con las muestras de 'agarre'.
"""
import argparse
import collections
import json
import os
import sys
import threading
import time

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
VISION = os.path.join(os.path.dirname(AQUI), "..", "04_final_vision", "05_vision")
sys.path.insert(0, "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio")
sys.path.insert(0, AQUI)
sys.path.insert(0, VISION)
import ver_caja as V  # noqa: E402
import referencias as RF  # noqa: E402
import clasificador_camara as CC  # noqa: E402
from guardar_pose import tool0_mm, cargar as cargar_poses  # noqa: E402
from vevas.robot_irb120 import Robot as _RobotFK  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402

_FK = _RobotFK()
_cache_incl = {}


def inclinacion(q):
    """Angulo (grados) entre el eje de la pinza (eje z de la brida) y 'recto hacia abajo'. 0 = vertical hacia abajo; 90 = horizontal."""
    k = tuple(q)
    if k not in _cache_incl:
        z = np.array(_FK.fk_tool0(np.radians(q)))[:3, 2]
        _cache_incl[k] = round(float(np.degrees(np.arccos(np.clip(-z[2], -1, 1)))), 1)
    return _cache_incl[k]


def inclinacion_agarre():
    try:
        return inclinacion(cargar_poses()["poses"]["agarre"])
    except Exception:
        return 17.0


TOL_INCL = 14.0   # grados respecto a la pinza de la pose agarre (la calibracion corrige la inclinacion usando la punta de la pinza)

FASES = {ord("0"): "libre", ord("1"): "agarre", ord("2"): "sobre_lectura", ord("3"): "sobre_destino", ord("4"): "soltar",
         ord("j"): "giro", ord("5"): "foto_negra", ord("6"): "foto_blanca", ord("7"): "foto_vacia"}


class UltimoCuadro(threading.Thread):
    """Lee la camara sin parar y conserva SOLO el cuadro mas reciente (evita el retraso por la cola del driver)."""

    def __init__(self, cap):
        super().__init__(daemon=True)
        self.cap, self.f, self.id, self.vivo = cap, None, 0, True
        self.lock = threading.Lock()

    def run(self):
        while self.vivo:
            ok, f = self.cap.read()
            if ok:
                with self.lock:
                    self.f, self.id = f, self.id + 1
            else:
                time.sleep(0.02)

    def nuevo(self, ultimo_id):
        with self.lock:
            if self.f is None or self.id == ultimo_id:
                return None, ultimo_id
            return self.f.copy(), self.id


class LectorJuntas(threading.Thread):
    """Lee juntas por RWS (solo GET) ~4 veces por segundo."""

    def __init__(self, ip):
        super().__init__(daemon=True)
        self.c = Cliente(ip=ip)
        self.q = None
        self.t = 0.0
        self.hist = []
        self.error = ""
        self.vivo = True

    def quieto(self, ventana=1.5, tol=0.2):
        """True si en el ultimo segundo ninguna junta cambio mas de tol grados (y hay >= 2 lecturas)."""
        h = [q for t, q in self.hist if time.monotonic() - t <= ventana]
        if len(h) < 2:
            return False
        return max(max(x[j] for x in h) - min(x[j] for x in h) for j in range(6)) <= tol

    def run(self):
        while self.vivo:
            try:
                self.q = [round(float(v), 2) for v in self.c.joints_deg()]
                self.t = time.monotonic()
                self.hist = [h for h in self.hist if self.t - h[0] < 2.0] + [(self.t, self.q)]
                self.error = ""
            except Exception as e:  # noqa: BLE001
                self.error = str(e)[:60]
            time.sleep(0.25)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--cada", type=float, default=0.5, help="segundos entre muestras en grabacion continua")
    ap.add_argument("--permitir-solo-punto", action="store_true",
                    help="aceptar un punto aunque no se vea el cuadrado (mas falsos positivos)")
    ap.add_argument("--guardar-cada", type=float, default=0, help="segundos entre fotos automaticas capturas_robot/ensenar_ultima.jpg (0 = no)")
    ap.add_argument("--camara", default="cam1", help="etiqueta de la camara (cam1, cam2...) para comparar despues")
    ap.add_argument("--exposicion", type=int, default=70)
    ap.add_argument("--ganancia", type=int, default=0)
    a = ap.parse_args()

    cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        print("No se pudo abrir la camara (cierra el visor `camara` si esta abierto).")
        return 1
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    V.fijar(a.exposicion, a.ganancia, "/dev/video0")
    cam = UltimoCuadro(cap)
    cam.start()
    id_visto = 0

    lector = LectorJuntas(a.ip)
    lector.start()
    carpeta = os.path.join(AQUI, "capturas_robot", f"sesion_{a.camara}_" + time.strftime("%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    json.dump({"camara": a.camara, "cara_mm": V.CARA_MM, "punto_mm": V.PUNTO_MM, "exposicion": a.exposicion,
               "ganancia": a.ganancia, "resolucion": [640, 480]}, open(os.path.join(carpeta, "meta.json"), "w"))
    salida = open(os.path.join(carpeta, "muestras.jsonl"), "a")
    print("Carpeta:", carpeta)

    fase, grabando, t_ult, n = "libre", False, 0.0, 0
    hist_px = []
    L_med = None
    cuadro_ok = False
    caja_geom = None
    conteo = {}
    mem = [None]     # punto de la caja recordado mientras el brazo tapa la camara: (x, y, t)
    lado = V.cargar_lado()
    INCL_REF = inclinacion_agarre()
    nf, t_fps, fps = 0, time.monotonic(), 0.0
    est_ref = None
    t_auto = 0.0
    col_txt = ""
    ultimos = collections.deque(maxlen=10)
    win = "Ensenar con camara (1-4 fase, g muestra, r continuo, q salir)"
    cv2.namedWindow(win)

    def guardar_foto_vision(frame_crudo, vis, punto):
        """Fotos para el CLASIFICADOR de color (no necesitan el brazo). negra/blanca: exige CUADRO medido y caja quieta;
        vacia: exige que NO se detecte caja. Guarda el brillo medio de la tapa (V) y su desviacion."""
        nonlocal n
        if fase == "foto_vacia":
            if punto is not None:
                print("NO guardo: hay una caja/punto a la vista; la foto vacia debe ser SIN caja")
                return
            v_tapa = std = None
        else:
            quieto = len(hist_px) >= 5 and max(max(p[0] for p in hist_px) - min(p[0] for p in hist_px),
                                               max(p[1] for p in hist_px) - min(p[1] for p in hist_px)) <= 1.5
            if not (quieto and cuadro_ok and caja_geom):
                print("NO guardo: hace falta CUADRO medido y la caja quieta")
                return
            px, py, L, ang = caja_geom
            mk = np.zeros(frame_crudo.shape[:2], np.uint8)
            cv2.fillPoly(mk, [np.intp(cv2.boxPoints(((px, py), (L * 0.8, L * 0.8), ang)))], 255)   # 80 % central de la tapa
            cv2.circle(mk, (int(px), int(py)), int(max(6, punto[2] * 2)), 0, -1)                   # sin el punto
            gris = cv2.cvtColor(frame_crudo, cv2.COLOR_BGR2GRAY)
            v_tapa, std = float(gris[mk > 0].mean()), float(gris[mk > 0].std())
        n += 1
        nombre = f"{n:04d}_{fase}.jpg"
        cv2.imwrite(os.path.join(carpeta, nombre), frame_crudo)
        cv2.imwrite(os.path.join(carpeta, f"{n:04d}_{fase}_anot.jpg"), vis)
        reg = {"n": n, "hora": time.strftime("%H:%M:%S"), "fase": fase, "foto": nombre,
               "v_tapa": None if v_tapa is None else round(v_tapa, 1), "std_tapa": None if std is None else round(std, 1),
               "punto_px": None if punto is None else [round(punto[0], 1), round(punto[1], 1)],
               "lado_px": None if caja_geom is None else round(caja_geom[2], 1),
               "angulo": None if caja_geom is None else round(caja_geom[3], 1)}
        salida.write(json.dumps(reg) + "\n")
        salida.flush()
        conteo[fase] = conteo.get(fase, 0) + 1
        print(f"#{n} {fase} (van {conteo[fase]}): V_tapa={reg['v_tapa']} std={reg['std_tapa']}")

    def guardar(frame_crudo, vis, punto, manual=True):
        nonlocal n
        if fase.startswith("foto_"):
            if manual:
                guardar_foto_vision(frame_crudo, vis, punto)
            return
        fuente = "vivo"
        if fase in ("agarre", "giro") and mem[0] is not None:
            # La caja se midio con el brazo fuera (m): ese punto es la verdad. Si ademas se ve el punto en vivo,
            # debe coincidir (si no, la caja se movio al bajar el brazo).
            if punto is not None and ((punto[0] - mem[0][0]) ** 2 + (punto[1] - mem[0][1]) ** 2) ** 0.5 > 6:
                print(f"NO guardo: el punto en vivo ({punto[0]:.0f},{punto[1]:.0f}) ya no coincide con el memorizado "
                      f"({mem[0][0]:.0f},{mem[0][1]:.0f}): la caja se movio. Sube el brazo, vuelve a ponerla y pulsa m.")
                return
            punto = (mem[0][0], mem[0][1], 3.0, 0.0, "memoria")
            fuente = "memoria"
        elif fase in ("agarre", "giro") and punto is None:
            print("NO guardo: no hay punto memorizado ni visible. Con el brazo FUERA de la imagen pulsa m primero.")
            return
        if fuente == "memoria":
            quieto = lector.quieto()
            motivo = "el brazo se esta moviendo (o faltan lecturas de las juntas); espera 2 s quieto"
        else:
            quieto = lector.quieto() and punto is not None and len(hist_px) >= 5 and \
                max(max(p[0] for p in hist_px) - min(p[0] for p in hist_px),
                    max(p[1] for p in hist_px) - min(p[1] for p in hist_px)) <= 1.5
            motivo = "brazo o caja en movimiento, o no se ve el punto; espera 2 s quieto"
        if manual and not quieto:
            print("NO guardo:", motivo)
            return
        q = lector.q
        if q is None or time.monotonic() - lector.t > 1.5:
            print("sin lectura fresca de juntas; no guardo")
            return
        incl = inclinacion(q)
        if fase in ("agarre", "giro") and abs(incl - INCL_REF) > TOL_INCL:
            print(f"NO guardo: la pinza esta inclinada {incl:.0f} grados (la pose agarre usa {INCL_REF:.0f}). "
                  f"Ponla vertical como en 'agarre' (mantén J2+J3+J5 cerca de 73).")
            return
        n += 1
        nombre = f"{n:04d}_{fase}.jpg"
        cv2.imwrite(os.path.join(carpeta, nombre), frame_crudo)
        cv2.imwrite(os.path.join(carpeta, f"{n:04d}_{fase}_anot.jpg"), vis)
        reg = {"n": n, "hora": time.strftime("%H:%M:%S"), "fase": fase, "juntas_deg": q, "inclin_deg": incl,
               "brida_mm": tool0_mm(q),
               "punto_px": None if punto is None else [round(punto[0], 1), round(punto[1], 1)],
               "tipo_punto": None if punto is None else punto[4], "foto": nombre,
               "quieto": bool(quieto), "cuadro_medido": bool(cuadro_ok or fuente == "memoria"), "punto_fuente": fuente,
               "angulo_caja": (None if mem[0] is None or len(mem[0]) < 4 else (None if mem[0][3] is None else round(float(mem[0][3]), 1)))}
        salida.write(json.dumps(reg) + "\n")
        salida.flush()
        if fase in ("agarre", "giro") and fuente == "memoria":
            mem[0] = None            # la siguiente posicion de la caja exige un m nuevo
        print(f"#{n} {fase}: J={q} brida={reg['brida_mm']} punto={reg['punto_px']} ({fuente})")

    while True:
        crudo, id_visto = cam.nuevo(id_visto)
        if crudo is None:
            cv2.waitKey(5)
            continue
        frame = V.balance(crudo)
        vis = frame.copy()
        punto = V.detectar_punto(frame)
        descartado = None
        res_cuadro = None
        if punto is not None:
            res_cuadro = V.cuadro_desde_punto(frame, punto, lado)
            if not a.permitir_solo_punto and not res_cuadro[2]:     # sin cuadrado alrededor = no es una caja
                descartado, punto = punto, None
        cuadro_ok = False
        L_med = None
        caja_geom = None
        ang_txt = ""
        ang_actual = None
        if punto is None:
            hist_px.clear()
        else:
            hist_px.append((punto[0], punto[1]))
            del hist_px[:-8]
        if punto is not None:
            px, py, rad, _v, tipo = punto
            L, ang, cuadro_ok = res_cuadro
            ang_txt = f"  giro={ang:+.0f}" if cuadro_ok else ""
            ang_actual = ang if cuadro_ok else None
            L_med = L if cuadro_ok else None
            caja_geom = (px, py, L, ang) if cuadro_ok else None
            cv2.drawContours(vis, [np.intp(cv2.boxPoints(((px, py), (L, L), ang)))], -1, (0, 255, 0), 2)
            V.cruz(vis, (px, py), (0, 0, 255))
        q = lector.q
        fresco = q is not None and time.monotonic() - lector.t < 1.5
        l1 = (f"fase={fase} muestras={n} [N{conteo.get('foto_negra', 0)} B{conteo.get('foto_blanca', 0)} V{conteo.get('foto_vacia', 0)}] {'GRABANDO' if grabando else ''} | "
              f"{'CUADRO medido' if cuadro_ok else ('solo punto' if punto else ('descartado' if descartado else 'sin caja'))} | "
              f"{'QUIETO' if lector.quieto() else 'moviendo'}")
        l2 = (f"J={q}  inclin={inclinacion(q):.0f}/{INCL_REF:.0f}" if fresco else f"sin juntas: {lector.error or 'esperando'}")
        cv2.rectangle(vis, (0, 0), (vis.shape[1], 40), (0, 0, 0), -1)
        cv2.putText(vis, l1, (6, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(vis, l2, (6, 33), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        nf += 1
        if time.monotonic() - t_fps >= 1.0:
            fps, nf_ant, t_fps = (nf - getattr(main, "_nf0", 0)) / (time.monotonic() - t_fps), nf, time.monotonic()
            main._nf0 = nf
        cv2.putText(vis, f"cuadro#{nf} {fps:.0f}fps", (vis.shape[1] - 150, vis.shape[0] - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
        if punto is not None:
            cv2.putText(vis, f"punto=({punto[0]:.0f},{punto[1]:.0f}){ang_txt}", (6, vis.shape[0] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        if mem[0] is not None:
            V.cruz(vis, (mem[0][0], mem[0][1]), (0, 140, 255), 10)
            cv2.putText(vis, f"MEM=({mem[0][0]:.0f},{mem[0][1]:.0f})", (230, vis.shape[0] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 140, 255), 1, cv2.LINE_AA)
        ultimos.append(frame.copy()) if nf % 3 == 0 else None
        if nf % 3 == 0:
            try:
                vcol, dcol, _g = CC.veredicto_cuadro(frame, lado)
                col_txt = f"COLOR: {vcol.upper()}  {dcol}"
            except Exception as e:  # noqa: BLE001
                col_txt = f"COLOR: error {e}"
        cv2.putText(vis, col_txt, (6, vis.shape[0] - 26), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1, cv2.LINE_AA)
        if a.guardar_cada and time.monotonic() - t_auto >= a.guardar_cada:
            cv2.imwrite(os.path.join(AQUI, "capturas_robot", "ensenar_ultima.jpg"), vis)
            cv2.imwrite(os.path.join(AQUI, "capturas_robot", "ensenar_ultima_cruda.jpg"), frame)
            t_auto = time.monotonic()
        if nf % 5 == 0 or est_ref is None:
            est_ref = RF.estado(frame)
        RF.dibujar(vis, est_ref)
        cv2.imshow(win, vis)

        if grabando and time.monotonic() - t_ult >= a.cada:
            guardar(frame, vis, punto, manual=False)
            t_ult = time.monotonic()
        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), 27):
            break
        if k in FASES:
            fase = FASES[k]
        elif k == ord("k"):
            if L_med:
                lado = L_med
                V.guardar_lado(lado)
                print(f"escala calibrada: cara {V.CARA_MM:.0f} mm = {lado:.1f} px  ({lado / V.CARA_MM:.2f} px/mm)")
            else:
                print("k: hace falta ver 'CUADRO medido' para calibrar la escala")
        elif k == ord("r"):
            nref = RF.aprender(list(ultimos)) if len(ultimos) >= 6 else 0
            RF.recargar()
            est_ref = None
            print(f"referencias ArUco aprendidas: {nref} marcadores" if nref else "no se aprendieron referencias (>= 3 marcadores visibles)")
        elif k == ord("a"):
            fase = "agarre"
        elif k == ord("m"):
            quieta = len(hist_px) >= 5 and max(max(p[0] for p in hist_px) - min(p[0] for p in hist_px),
                                               max(p[1] for p in hist_px) - min(p[1] for p in hist_px)) <= 1.5
            if punto is not None and cuadro_ok and quieta:
                mem[0] = (punto[0], punto[1], time.monotonic(), ang_actual)
                if fase == "libre":
                    fase = "agarre"            # m solo tiene sentido para las muestras de agarre
                    print("fase cambiada automaticamente a AGARRE")
                print(f"MEMORIZADO punto de la caja = ({punto[0]:.1f}, {punto[1]:.1f}). Ahora lleva el brazo sobre el punto, pulsa 1 y g.")
            else:
                print("m: hace falta CUADRO medido y la caja quieta (con el brazo FUERA de la imagen)")
        elif k == ord("f"):
            print(f"puntos fijos ignorados (acumulados): {V.aprender_fijos(frame)} (con la mesa SIN caja)")
        elif k == ord("x"):
            V.borrar_fijos()
            print("lista de puntos fijos vaciada")
        elif k == ord("g"):
            guardar(frame, vis, punto)
        elif k == ord("r"):
            grabando = not grabando

    cam.vivo = False
    lector.vivo = False
    salida.close()
    cap.release()
    cv2.destroyAllWindows()
    if n == 0:
        for f in ("muestras.jsonl", "meta.json"):
            try:
                os.remove(os.path.join(carpeta, f))
            except OSError:
                pass
        try:
            os.rmdir(carpeta)
        except OSError:
            pass
    print(f"{n} muestras" + (f" en {carpeta}" if n else " (carpeta vacia eliminada)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
