#!/usr/bin/env python3
"""Detector de PRESENCIA con la camara LATERAL baja (GENERAL WEBCAM, /dev/video1): ¿hay caja en el punto de agarre?

Solo responde HAY / NO HAY (no da color ni giro). Principio: se guarda una REFERENCIA de la imagen SIN caja (mediana de varios
cuadros) y se cuenta, dentro de una ROI (poligono/rectangulo donde queda la caja en la posicion de lectura), la fraccion de pixeles
que CAMBIARON (gris o color) respecto a esa referencia. Mucha fraccion = hay algo (la caja); poca = vacio.

Detalles para que no parpadee ni se engañe:
  - Compensacion de brillo global: el desplazamiento mediano de los pixeles FUERA de la ROI (exposicion automatica de la webcam,
    nubes) se resta antes de comparar.
  - Histeresis + votos: dos umbrales (U_BAJO < U_ALTO) y una ventana de cuadros recientes. HAY solo si >= 80 % de los cuadros
    estan por encima de U_ALTO; NO HAY si >= 60 % estan por debajo de U_BAJO; en medio = DUDOSO.
  - hay() es ESTRICTO: solo devuelve True con HAY claro. DUDOSO, sin imagen reciente, sin ROI o sin referencia -> False con motivo
    (no cerrar la pinza). El estado "estable" (para mostrar en el panel) si usa histeresis (mantiene el ultimo estado en DUDOSO).
  - Una referencia y unos umbrales POR FASE ('reposo', 'hover', 'abajo'): el brazo/pinza aparece distinto en la imagen en cada
    una, asi que se calibra cada fase con el brazo en esa pose (sin caja y luego con caja).

Archivos (en 05_vision/): presencia_lateral.json (ROI, umbrales) y presencia_lateral_ref_<fase>.png (referencias sin caja).

Calibracion (camara libre, brazo QUIETO en la pose de la fase):
    pl = PresenciaLateral("/dev/video1")
    pl.set_roi_rect(x, y, w, h)            # o pl.set_roi([(x,y),...]);  python3 presencia_lateral.py --ver  ayuda a verla
    pl.calibrar_vacio("reposo")            # SIN caja
    pl.calibrar_con_caja("reposo")         # CON caja puesta
    (repetir para 'hover' y 'abajo' con la pinza en esa pose)
    pl.hay("reposo")  ->  (True, "HAY caja ...") | (False, motivo)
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
ARCHIVO = os.path.join(AQUI, "presencia_lateral.json")

# ----------------------------------------------------------------------------- umbrales ajustables
UMBRAL_GRIS = 28            # cambio de gris (tras compensar brillo global) para contar un pixel como cambiado
UMBRAL_COLOR = 40           # cambio de color (maximo de canales B,G,R) idem
U_BAJO_DEFECTO = 0.12       # fraccion de la ROI cambiada <= esto = vacio (si no se calibro con caja)
U_ALTO_DEFECTO = 0.30       # fraccion >= esto = hay caja
EDAD_MAX_S = 0.7            # un cuadro mas viejo no cuenta
MIN_CUADROS = 3
VENTANA_S = 0.6
FRAC_VOTOS_HAY = 0.8
FRAC_VOTOS_VACIO = 0.6
MARGEN_MIN = 0.10           # calibrar_con_caja exige que con caja supere al vacio en >= 10 % de la ROI
OFFSET_MAX = 40.0           # tope de la compensacion global de brillo
FASES = ("reposo", "hover", "abajo")


def _placeholder(texto, calidad=80):
    im = np.full((240, 320, 3), 40, np.uint8)
    cv2.putText(im, texto[:38], (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, int(calidad)])[1].tobytes()


def _suave(bgr):
    return cv2.GaussianBlur(bgr, (7, 7), 0)


class PresenciaLateral:
    def __init__(self, dispositivo="/dev/video1", archivo=ARCHIVO, cap=None, hilo=True, nombre="lateral"):
        """cap: objeto tipo cv2.VideoCapture (pruebas); None = abre `dispositivo`. hilo=False: sin hilo (se alimenta con
        poner_cuadro(), para pruebas). Lanza RuntimeError si la camara no abre."""
        self.nombre, self.dispositivo, self.archivo = nombre, dispositivo, archivo
        self.cap = None
        if hilo:
            if cap is None:
                m = __import__("re").search(r"(\d+)$", os.path.realpath(dispositivo))
                cap = cv2.VideoCapture(int(m.group(1)) if m else 0, cv2.CAP_V4L2)
            if not cap.isOpened():
                raise RuntimeError(f"No se pudo abrir la camara lateral {dispositivo}")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.cap = cap
        self.bgr_hist = collections.deque(maxlen=16)     # (t, cuadro BGR)
        self.roi = None                                   # [[x, y], ...]
        self.fases = {}                                   # fase -> {"ref": archivo png, "u_bajo", "u_alto", "ruido_vacio", "con_caja_min"}
        self._ref = {}                                    # fase -> imagen BGR suavizada (en memoria)
        self._mask = None
        self._fuera = None
        self.estado = "DUDOSO"                            # estado estable con histeresis (para el panel)
        self.ultimo = None                                # ultimo resultado de hay()
        self._fase_vis = "reposo"
        self.vivo = True
        self._cargar()
        self.hilo = None
        if self.cap is not None:
            self.hilo = threading.Thread(target=self._bucle, daemon=True)
            self.hilo.start()

    # ------------------------------------------------------------------ captura
    def _bucle(self):
        while self.vivo:
            ok, f = self.cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            self.poner_cuadro(f)

    def poner_cuadro(self, frame):
        self.bgr_hist.append((time.monotonic(), frame))

    def cerrar(self):
        self.vivo = False
        time.sleep(0.1)
        if self.cap is not None:
            self.cap.release()

    # ------------------------------------------------------------------ ROI y persistencia
    def set_roi(self, poligono):
        """ROI como lista de (x, y) en px de la imagen lateral (>= 3 puntos). Guarda el json."""
        p = [[float(x), float(y)] for x, y in poligono]
        if len(p) < 3:
            raise ValueError("la ROI necesita al menos 3 puntos")
        self.roi = p
        self._mask = self._fuera = None
        self.guardar()

    def set_roi_rect(self, x, y, w, h):
        self.set_roi([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])

    def _mascaras(self, forma):
        if self._mask is None or self._mask.shape != forma[:2]:
            m = np.zeros(forma[:2], np.uint8)
            cv2.fillPoly(m, [np.round(np.array(self.roi)).astype(np.int32)], 255)
            self._mask = m > 0
            self._fuera = ~(cv2.dilate(m, np.ones((51, 51), np.uint8)) > 0)
        return self._mask, self._fuera

    def guardar(self):
        with open(self.archivo, "w", encoding="utf-8") as f:
            json.dump({"roi": self.roi, "umbral_gris": UMBRAL_GRIS, "umbral_color": UMBRAL_COLOR, "fases": self.fases}, f, indent=1)

    def _cargar(self):
        try:
            with open(self.archivo, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        self.roi = d.get("roi")
        self.fases = d.get("fases", {})
        for fase, c in self.fases.items():
            ruta = os.path.join(os.path.dirname(self.archivo), c.get("ref", ""))
            im = cv2.imread(ruta) if c.get("ref") else None
            if im is not None:
                self._ref[fase] = im

    # ------------------------------------------------------------------ medida
    def medir(self, frame, fase):
        """Fraccion (0-1) de la ROI cambiada respecto a la referencia sin caja de `fase`, y el brillo global compensado.
        None si falta ROI o referencia."""
        ref = self._ref.get(fase)
        if self.roi is None or ref is None or ref.shape != frame.shape:
            return None
        mask, fuera = self._mascaras(frame.shape)
        suave = _suave(frame)
        # brillo global: mediana por canal de una rejilla (1 de cada 8 px) FUERA de la ROI (rapido y robusto)
        sub_f, sub_s, sub_r = fuera[::8, ::8], suave[::8, ::8], ref[::8, ::8]
        if int(sub_f.sum()) > 100:
            off = np.clip(np.median(sub_s[sub_f].astype(np.int16) - sub_r[sub_f].astype(np.int16), axis=0), -OFFSET_MAX, OFFSET_MAX)
        else:
            off = np.zeros(3)
        ys, xs = np.where(mask)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        d = suave[y0:y1, x0:x1].astype(np.int16) - ref[y0:y1, x0:x1].astype(np.int16)
        dc = np.abs(d - off)
        cambiado = (dc.mean(axis=2) > UMBRAL_GRIS) | (dc.max(axis=2) > UMBRAL_COLOR)
        mask = mask[y0:y1, x0:x1]
        return {"frac": float(cambiado[mask].mean()), "offset": float(np.mean(off))}

    def _cuadros(self, edad_max=EDAD_MAX_S, ventana=VENTANA_S):
        ahora = time.monotonic()
        return [f for t, f in list(self.bgr_hist) if ahora - t <= min(edad_max, ventana)]

    def _umbrales(self, fase):
        c = self.fases.get(fase, {})
        return c.get("u_bajo", U_BAJO_DEFECTO), c.get("u_alto", U_ALTO_DEFECTO)

    # ------------------------------------------------------------------ decision
    def hay(self, fase="reposo"):
        """(hay: bool, motivo: str). True SOLO con HAY claro; cualquier duda, falta de imagen, ROI o referencia -> False."""
        self._fase_vis = fase
        if self.roi is None:
            return self._fin(False, "lateral: ROI sin calibrar (set_roi_rect)")
        if fase not in self._ref:
            return self._fin(False, f"lateral: sin referencia SIN caja para la fase '{fase}' (calibrar_vacio('{fase}'))")
        frames = self._cuadros()
        if len(frames) < MIN_CUADROS:
            return self._fin(False, f"lateral: sin imagen reciente ({len(frames)} cuadros en {VENTANA_S} s): no se puede asegurar la caja")
        ms = [self.medir(f, fase) for f in frames]
        if any(m is None for m in ms):
            return self._fin(False, "lateral: el cuadro no coincide con la referencia (resolucion distinta)")
        fr = [m["frac"] for m in ms]
        u_bajo, u_alto = self._umbrales(fase)
        n = len(fr)
        alto = sum(x >= u_alto for x in fr) / n
        bajo = sum(x <= u_bajo for x in fr) / n
        med = float(np.median(fr))
        if alto >= FRAC_VOTOS_HAY:
            self.estado = "HAY"
            return self._fin(True, f"lateral: HAY caja ({med * 100:.0f} % de la ROI cambiada, umbral {u_alto * 100:.0f} %, {n} cuadros)", med)
        if bajo >= FRAC_VOTOS_VACIO:
            self.estado = "NO HAY"
            return self._fin(False, f"lateral: NO HAY CAJA ({med * 100:.0f} % de la ROI cambiada, vacio <= {u_bajo * 100:.0f} %)", med)
        return self._fin(False, f"lateral: DUDOSO ({med * 100:.0f} % cambiada entre {u_bajo * 100:.0f} % y {u_alto * 100:.0f} %; {alto * 100:.0f} % de cuadros altos): no se asegura la caja", med)

    def _fin(self, hay, motivo, frac=None):
        self.ultimo = {"hay": hay, "motivo": motivo, "frac": frac, "estado": self.estado, "t": time.time()}
        return hay, motivo

    # ------------------------------------------------------------------ calibracion
    def _tomar(self, n, espera_s):
        t0 = time.monotonic()
        while True:
            fr = self._cuadros(edad_max=3.0, ventana=3.0)
            if len(fr) >= min(n, MIN_CUADROS + 2) or time.monotonic() - t0 > espera_s:
                break
            time.sleep(0.05)
        if len(fr) < MIN_CUADROS:
            raise RuntimeError("sin imagen de la camara lateral para calibrar")
        return fr[-n:]

    def calibrar_vacio(self, fase="reposo", n=12, espera_s=3.0):
        """Toma la referencia SIN caja (mediana de n cuadros, brazo QUIETO en la pose de la fase). Mide el ruido residual y guarda
        referencia (png) + json. Devuelve {'fase','n','ruido_vacio'}. Reinicia los umbrales de esa fase (repetir calibrar_con_caja)."""
        if self.roi is None:
            raise RuntimeError("primero set_roi_rect()/set_roi()")
        fr = self._tomar(n, espera_s)
        ref = np.median(np.stack([_suave(f) for f in fr]), axis=0).astype(np.uint8)
        ruta = f"presencia_lateral_ref_{fase}.png"
        cv2.imwrite(os.path.join(os.path.dirname(self.archivo), ruta), ref)
        self._ref[fase] = ref
        ruido = max(self.medir(f, fase)["frac"] for f in fr)
        self.fases[fase] = {"ref": ruta, "u_bajo": max(U_BAJO_DEFECTO, ruido * 2 + 0.03), "u_alto": U_ALTO_DEFECTO,
                            "ruido_vacio": ruido, "con_caja_min": None}
        self.guardar()
        return {"fase": fase, "n": len(fr), "ruido_vacio": ruido}

    def calibrar_con_caja(self, fase="reposo", n=12, espera_s=3.0):
        """Con la caja puesta (misma pose). Fija U_BAJO/U_ALTO entre el ruido del vacio y lo medido con caja. Si no hay margen
        (>= 10 % de la ROI) NO guarda y devuelve ok=False con el motivo (ROI mal puesta, caja poco visible, luz)."""
        if fase not in self._ref:
            raise RuntimeError(f"primero calibrar_vacio('{fase}')")
        fr = self._tomar(n, espera_s)
        fracs = [self.medir(f, fase)["frac"] for f in fr]
        c_min = float(np.percentile(fracs, 5))
        v_max = float(self.fases[fase].get("ruido_vacio") or 0.0)
        gap = c_min - v_max
        if gap < MARGEN_MIN:
            return {"ok": False, "fase": fase, "con_caja_min": c_min, "ruido_vacio": v_max,
                    "motivo": f"sin margen: con caja solo {c_min * 100:.0f} % de la ROI cambia y el vacio llega a {v_max * 100:.0f} %"}
        u_bajo = v_max + 0.30 * gap
        u_alto = v_max + 0.60 * gap
        self.fases[fase].update(u_bajo=u_bajo, u_alto=u_alto, con_caja_min=c_min)
        self.guardar()
        return {"ok": True, "fase": fase, "con_caja_min": c_min, "ruido_vacio": v_max, "u_bajo": u_bajo, "u_alto": u_alto}

    # ------------------------------------------------------------------ panel
    def anotado(self, fase=None):
        """Imagen BGR con la ROI y el estado (HAY / NO HAY / DUDOSO); None si no hay ningun cuadro."""
        h = list(self.bgr_hist)
        if not h:
            return None
        vis = h[-1][1].copy()
        fase = fase or self._fase_vis
        ok, motivo = self.hay(fase)
        est = "HAY CAJA" if ok else ("NO HAY CAJA" if self.ultimo and "NO HAY CAJA" in motivo else "SIN CONFIRMAR")
        col = (0, 200, 0) if ok else ((0, 0, 255) if est == "NO HAY CAJA" else (0, 165, 255))
        if self.roi is not None:
            cv2.polylines(vis, [np.round(np.array(self.roi)).astype(np.int32)], True, col, 2)
        cv2.rectangle(vis, (0, 0), (vis.shape[1], 26), (0, 0, 0), -1)
        cv2.putText(vis, f"LATERAL [{fase}] {est}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, 2, cv2.LINE_AA)
        cv2.putText(vis, motivo[:70], (6, vis.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
        return vis

    def jpeg_anotado(self, calidad=80, fase=None):
        """Bytes JPEG de anotado() (placeholder si aun no hay imagen)."""
        try:
            vis = self.anotado(fase)
        except Exception as e:  # noqa: BLE001
            return _placeholder(f"lateral: error {e}", calidad)
        if vis is None:
            return _placeholder("lateral: esperando imagen...", calidad)
        return cv2.imencode(".jpg", vis, [cv2.IMWRITE_JPEG_QUALITY, int(calidad)])[1].tobytes()


def main():
    ap = argparse.ArgumentParser(description="Calibracion de la camara lateral de presencia (abre /dev/video1)")
    ap.add_argument("--dev", default="/dev/video1")
    ap.add_argument("--roi", metavar="X,Y,W,H", help="fijar la ROI rectangular")
    ap.add_argument("--vacio", metavar="FASE", help="tomar la referencia SIN caja de la fase (reposo|hover|abajo)")
    ap.add_argument("--con-caja", metavar="FASE", help="calibrar umbrales con la caja puesta")
    ap.add_argument("--ver", action="store_true", help="imprime HAY/NO HAY cada segundo (Ctrl+C)")
    ap.add_argument("--foto", metavar="RUTA", help="guarda una foto anotada y sale")
    a = ap.parse_args()
    pl = PresenciaLateral(a.dev)
    time.sleep(1.0)
    try:
        if a.roi:
            pl.set_roi_rect(*[float(v) for v in a.roi.split(",")])
        if a.vacio:
            print(pl.calibrar_vacio(a.vacio))
        if a.con_caja:
            print(pl.calibrar_con_caja(a.con_caja))
        if a.foto:
            cv2.imwrite(a.foto, pl.anotado() if pl.anotado() is not None else np.zeros((10, 10, 3), np.uint8))
        if a.ver:
            fase = a.con_caja or a.vacio or "reposo"
            while True:
                time.sleep(1.0)
                print(pl.hay(fase))
    except KeyboardInterrupt:
        pass
    finally:
        pl.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
