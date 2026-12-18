#!/usr/bin/env python3
"""Vigilante de INTRUSOS (manos, objetos) alrededor de la caja, con la camara cenital. Capa EXTRA de seguridad: NO reemplaza la seta.

Idea: con el brazo QUIETO (en reposo, en el hover o abajo) se toma una REFERENCIA de la imagen (mediana de unos cuadros) y se
compara con lo que llega despues, solo en un ANILLO alrededor de la caja (el centro, donde esta la pinza y la caja, se ignora).
Si cambian demasiados pixeles durante varios cuadros seguidos -> hay algo nuevo en la zona -> NO esta libre.

Limites (decirlos siempre):
  - detecta lo que ENTRA o SE MUEVE despues de tomar la referencia; una mano que ya estaba quieta al tomarla no se ve
  - no hay vigilancia mientras el brazo se mueve (el propio brazo cambia la imagen); se comprueba con el brazo quieto
  - sin imagen reciente de la camara -> NO libre (falla segura)
  - una orden de movimiento ya enviada al robot se ejecuta completa: la comprobacion es ANTES de cada fase critica
"""
import time

import cv2
import numpy as np

R_IN_PX = 100          # radio interior del anillo (px de la imagen completa): se ignora la caja + pinza
R_OUT_PX = 260         # radio exterior
UMBRAL_GRIS = 30       # cambio de gris minimo para contar un pixel (0-255)
MIN_PX = 1000          # pixeles cambiados (en la imagen reducida 320x240) para decir "intruso" (una mano ~2500; 453 px fue un FALSO positivo el 2026-12-15 tras bajar 35 mm)
SEGUIDOS = 3           # comprobaciones seguidas por encima del minimo
EDAD_MAX_S = 1.0       # imagen mas vieja que esto = camara sin imagen


class ZonaLibre:
    def __init__(self, cam, r_in=R_IN_PX, r_out=R_OUT_PX, umbral=UMBRAL_GRIS, min_px=MIN_PX, seguidos=SEGUIDOS):
        self.cam, self.r_in, self.r_out, self.umbral, self.min_px, self.seguidos = cam, r_in, r_out, umbral, min_px, seguidos
        self.ref = None
        self.mascara = None
        self.ultimo_conteo = 0

    def _imagen(self, n):
        """Mediana de los ultimos n cuadros; None si la camara no entrega imagen reciente."""
        h = list(self.cam.gris_hist)
        if len(h) < n or time.monotonic() - h[-1][0] > EDAD_MAX_S:
            return None
        return np.median(np.stack([g for _, g in h[-n:]]), axis=0).astype(np.uint8)

    def referencia(self, centro_px, espera_s=0.6):
        """Toma la referencia con todo QUIETO. centro_px = (x, y) en la imagen completa 640x480."""
        t0 = time.monotonic()
        while time.monotonic() - t0 < espera_s:
            time.sleep(0.05)
        img = self._imagen(5)
        if img is None:
            self.ref = None
            return False
        self.ref = img
        yy, xx = np.ogrid[:img.shape[0], :img.shape[1]]
        d2 = (xx - centro_px[0] / 2.0) ** 2 + (yy - centro_px[1] / 2.0) ** 2
        self.mascara = (d2 >= (self.r_in / 2.0) ** 2) & (d2 <= (self.r_out / 2.0) ** 2)
        return True

    def conteo(self):
        """Pixeles cambiados en el anillo respecto a la referencia; None si no hay imagen/referencia."""
        if self.ref is None:
            return None
        img = self._imagen(3)
        if img is None:
            return None
        dif = cv2.absdiff(img, self.ref) > self.umbral
        self.ultimo_conteo = int(np.count_nonzero(dif & self.mascara))
        return self.ultimo_conteo

    def libre(self, duracion_s=1.5, intervalo=0.1):
        """(True, '') si durante `duracion_s` no hubo intruso; (False, motivo) si lo hubo o si no hay imagen/referencia."""
        t0, racha, pico = time.monotonic(), 0, 0
        while True:
            n = self.conteo()
            if n is None:
                return False, "camara sin imagen reciente o sin referencia (no se puede garantizar la zona libre)"
            pico = max(pico, n)
            racha = racha + 1 if n > self.min_px else 0
            if racha >= self.seguidos:
                return False, f"algo entro en la zona de la caja ({n} px cambiados, minimo {self.min_px})"
            if time.monotonic() - t0 >= duracion_s:
                return True, f"zona libre (pico {pico} px)"
            time.sleep(intervalo)
