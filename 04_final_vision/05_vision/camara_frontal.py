#!/usr/bin/env python3
"""Camara FRONTAL (GENERAL WEBCAM, al frente del piston): clasifica la zona de recogida con el SVM entrenado en 14_camara_frontal.

Clases: negra, blanca, vacia, desplazada, obstruida. Estado FIRME solo si >= 12 de las ultimas 15 lecturas coinciden; si no, «dudosa».
Su papel en el sistema (decidido con el usuario, 2026-12-16), SOLO para la caja NEGRA:
  1. mientras el brazo va a recoger la caja, si la camara deja de verla (estado firme `vacia`) -> ordena volver a la pose inicial
  2. tras un paro, si la camara SIGUE viendo la caja negra -> el brazo continua la recogida
Regla de seguridad: «dudosa», `obstruida`, `desplazada`, sin imagen reciente o fuera de la ventana NO cuentan como «no hay caja» (no se aborta por
duda: el brazo mismo puede tapar la vista; el modelo NO se entreno con el brazo a la vista). Es experimental: no es una funcion de seguridad.
Las caracteristicas son EXACTAMENTE las de 14_camara_frontal/entrenar_modelo.py (se verifica en test_camara_frontal.py).
"""
import collections
import json
import os
import threading
import time

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(os.path.dirname(AQUI), "..", "04_final_vision", "14_camara_frontal")
CLASES = ["negra", "blanca", "vacia", "desplazada", "obstruida"]
RUTA_CAMARA = "/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0"
VENTANA, VOTOS_MIN = 15, 12
EDAD_MAX_S = 1.0          # sin cuadro mas reciente que esto -> estado desconocido (no aborta nada)


class Extractor:
    def __init__(self, carpeta=CARPETA):
        base = os.path.join(carpeta, "referencia_maestra")
        with open(os.path.join(base, "calibracion_doble.json")) as f:
            self.config = json.load(f)
        self.fondo = cv2.imread(os.path.join(base, "vacia.png"), 0)
        if self.fondo is None:
            raise FileNotFoundError("falta referencia_maestra/vacia.png")
        destino = np.array([[0, 0], [95, 0], [95, 95], [0, 95]], np.float32)
        self.zonas = [cv2.getPerspectiveTransform(np.array(self.config[n], np.float32), destino) for n in ("zona_trabajo", "zona_recogida")]

    def caracteristicas(self, gris):
        resultado = []
        for matriz in self.zonas:
            roi = cv2.warpPerspective(gris, matriz, (96, 96))
            ref = cv2.warpPerspective(self.fondo, matriz, (96, 96))
            diferencia = cv2.absdiff(roi, ref)
            bordes = cv2.Canny(roi, 50, 130)
            resultado.extend([roi.mean() / 255, roi.std() / 255, np.median(roi) / 255, np.mean(roi < 60), np.mean(roi > 180),
                              diferencia.mean() / 255, np.mean(diferencia > 30), np.mean(bordes > 0)])
            for imagen in (roi, diferencia, bordes):
                resultado.extend(cv2.resize(imagen, (8, 8), interpolation=cv2.INTER_AREA).flatten() / 255)
        return np.array(resultado, np.float32)


class CamaraFrontal:
    def __init__(self, dispositivo=RUTA_CAMARA, carpeta=CARPETA, hilo=True, verbose=True):
        self.ext = Extractor(carpeta)
        self.modelo = cv2.ml.SVM_load(os.path.join(carpeta, "modelo_frontal_v1", "modelo_svm.xml"))
        self.hist = collections.deque(maxlen=VENTANA)          # (t, clase)
        self.t_cuadro = None
        self.ultimo_bgr = None
        self.fps = 0.0
        self.verbose, self.vivo, self.cap, self.hilo = verbose, True, None, None
        self.lock = threading.Lock()
        if hilo:
            self.cap = cv2.VideoCapture(dispositivo, cv2.CAP_V4L2)
            if not self.cap.isOpened():
                raise RuntimeError(f"No se pudo abrir la camara frontal {dispositivo}")
            self.cap.set(3, 640)
            self.cap.set(4, 480)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.hilo = threading.Thread(target=self._bucle, daemon=True)
            self.hilo.start()

    def clasificar_gris(self, gris):
        X = self.ext.caracteristicas(gris).reshape(1, -1)
        _, r = self.modelo.predict(X)
        return CLASES[int(r[0, 0])]

    def poner_cuadro(self, gris, t=None):
        """Procesa un cuadro en gris 640x480 (lo usa el hilo y las pruebas)."""
        clase = self.clasificar_gris(gris)
        with self.lock:
            self.hist.append((t or time.monotonic(), clase))
            self.t_cuadro = t or time.monotonic()
        return clase

    def _bucle(self):
        previo = time.monotonic()
        while self.vivo:
            ok, frame = self.cap.read()
            if not ok or frame.shape[:2] != (480, 640):
                time.sleep(0.05)
                continue
            self.ultimo_bgr = frame                     # solo para mostrarlo en la interfaz (no se procesa)
            ahora = time.monotonic()
            if ahora - previo > 0.5:
                with self.lock:
                    self.hist.clear()                 # hubo un hueco: no mezclar lecturas viejas
            if ahora > previo:
                self.fps = 0.9 * self.fps + 0.1 / (ahora - previo)
            previo = ahora
            try:
                self.poner_cuadro(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), ahora)
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.03)

    # ------------------------------------------------------------------ estado
    def estado(self):
        """(estado, votos, total, edad_s). estado in CLASES | 'dudosa' | 'sin_imagen'."""
        with self.lock:
            h, t = list(self.hist), self.t_cuadro
        if t is None or time.monotonic() - t > EDAD_MAX_S or not h:
            return "sin_imagen", 0, len(h), None if t is None else time.monotonic() - t
        clase, votos = collections.Counter(c for _, c in h).most_common(1)[0]
        firme = len(h) == VENTANA and votos >= VOTOS_MIN and h[-1][1] == clase
        return (clase if firme else "dudosa"), votos, len(h), time.monotonic() - t

    def ve_caja_negra(self):
        """True solo con estado FIRME `negra`."""
        return self.estado()[0] == "negra"

    def sin_caja(self):
        """True solo con estado FIRME `vacia` (la zona de recogida esta vacia). Cualquier duda -> False (no se aborta por duda)."""
        return self.estado()[0] == "vacia"

    def cerrar(self):
        self.vivo = False
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:  # noqa: BLE001
                pass
