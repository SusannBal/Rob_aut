#!/usr/bin/env python3
"""Marcadores ArUco FIJOS de la mesa (DICT_4X4_50) como referencia de la camara.

Para que sirven:
  1. Avisar si la camara se MOVIO (los marcadores cambian de pixel respecto a cuando se calibro).
  2. Que el detector de la caja NO confunda un marcador (cuadros blancos y negros) con una caja o con su punto:
     las zonas de los marcadores se excluyen de la busqueda del punto.
No se usan sobre la caja (el patron estropearia la medida de brillo de la tapa).

Archivo: referencias_aruco.json  (se aprende con la tecla r en `camara`/`ensenar`, o: python3 referencias.py --aprender FOTO.jpg)
"""
import json
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
ARCHIVO = os.path.join(AQUI, "referencias_aruco.json")
UMBRAL_MOVIDA_PX = 6.0       # desplazamiento medio de los marcadores a partir del cual se avisa
MARGEN_EXCLUSION_PX = 14

_DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
_PR = cv2.aruco.DetectorParameters_create()


def detectar(frame):
    """{id: esquinas 4x2} de los marcadores visibles."""
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    c, ids, _ = cv2.aruco.detectMarkers(g, _DICT, parameters=_PR)
    out = {}
    if ids is not None:
        for cc, i in zip(c, ids.flatten()):
            out[int(i)] = cc[0].astype(float)
    return out


def _cargar(archivo=None):
    try:
        with open(archivo or ARCHIVO, encoding="utf-8") as f:
            d = json.load(f)
        return {"marcadores": {int(k): np.array(v, float) for k, v in d.get("marcadores", {}).items()},
                "zonas_extra": [np.array(z, float) for z in d.get("zonas_extra", [])]}
    except (OSError, ValueError):
        return {"marcadores": {}, "zonas_extra": []}


REF = _cargar()


def guardar(marcadores, zonas_extra=None):
    global REF
    if zonas_extra is None:
        zonas_extra = REF["zonas_extra"]
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump({"marcadores": {str(k): np.round(v, 1).tolist() for k, v in marcadores.items()},
                   "zonas_extra": [np.round(z, 1).tolist() for z in zonas_extra],
                   "nota": "marcadores fijos de la mesa; zonas_extra = marcadores tapados que no se pueden leer pero hay que ignorar"},
                  f, indent=1)
    REF = _cargar()


def aprender(frames, minimo=3):
    """Mediana de las esquinas de cada marcador sobre varios cuadros. Devuelve cuantos marcadores quedaron."""
    acum = {}
    for fr in frames:
        for i, q in detectar(fr).items():
            acum.setdefault(i, []).append(q)
    marc = {i: np.median(np.array(v), axis=0) for i, v in acum.items() if len(v) >= max(2, len(frames) // 2)}
    if len(marc) < minimo:
        return 0
    guardar(marc)
    return len(marc)


def zonas(margen=MARGEN_EXCLUSION_PX, ref=None):
    """Poligonos (marcadores de referencia agrandados + zonas extra) donde NO se busca el punto de una caja."""
    ref = REF if ref is None else ref
    zs = []
    for q in ref["marcadores"].values():
        c = q.mean(0)
        v = q - c
        zs.append(c + v * (1 + margen / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6)))
    zs.extend(ref["zonas_extra"])
    return [z.astype(np.float32) for z in zs]


_ZONAS = None


def dentro_de_marcador(x, y):
    global _ZONAS
    if _ZONAS is None:
        _ZONAS = zonas()
    return any(cv2.pointPolygonTest(z.reshape(-1, 1, 2), (float(x), float(y)), False) >= 0 for z in _ZONAS)


def recargar():
    global _ZONAS
    _ZONAS = None


def estado(frame, ref=None):
    """Compara los marcadores vistos con la referencia. Devuelve dict con vistos, ref, desplazamiento medio/max y 'movida'.
    ref: referencia propia de otra camara (dict como REF); por defecto la de la camara principal."""
    REF_ = REF if ref is None else ref
    det = detectar(frame)
    comunes = [i for i in det if i in REF_["marcadores"]]
    if not REF_["marcadores"]:
        return {"det": det, "sin_referencia": True, "movida": False, "vistos": len(det), "ref": 0, "mov_medio": 0.0}
    desp = {i: float(np.linalg.norm(det[i].mean(0) - REF_["marcadores"][i].mean(0))) for i in comunes}
    medio = float(np.mean(list(desp.values()))) if desp else 0.0
    return {"det": det, "sin_referencia": False, "vistos": len(comunes), "ref": len(REF_["marcadores"]), "desp": desp,
            "mov_medio": medio, "movida": len(comunes) >= 2 and medio > UMBRAL_MOVIDA_PX}


def dibujar(vis, est, ref=None):
    """Contorno de los marcadores y estado arriba a la derecha."""
    for i, q in (REF if ref is None else ref)["marcadores"].items():          # donde DEBERIAN estar (naranja): alinea la camara hasta que coincidan
        cv2.polylines(vis, [q.astype(np.int32)], True, (0, 140, 255), 2)
    for i, q in est["det"].items():
        cv2.polylines(vis, [q.astype(np.int32)], True, (255, 255, 0), 1)
        cv2.putText(vis, f"id{i}", tuple(int(v) for v in q[0]), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1, cv2.LINE_AA)
    if est["sin_referencia"]:
        txt, col = "REF: sin referencia (pulsa r)", (180, 180, 180)
    elif est["movida"]:
        txt, col = f"CAMARA MOVIDA {est['mov_medio']:.0f}px! recalibrar", (0, 0, 255)
    elif est["vistos"] < 2:
        txt, col = f"REF: solo {est['vistos']}/{est['ref']} visibles", (0, 200, 255)
    else:
        txt, col = f"REF OK {est['vistos']}/{est['ref']} ({est['mov_medio']:.1f}px)", (0, 220, 0)
    cv2.putText(vis, txt, (vis.shape[1] - 260, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1, cv2.LINE_AA)


class Referencias:
    """Referencia ArUco PROPIA de una camara (la segunda tiene otros pixeles). Archivo json con el mismo formato.
    Sin archivo o sin marcadores: no avisa de camara movida y no excluye zonas (sin_referencia)."""

    def __init__(self, archivo):
        self.archivo = archivo
        self.ref = _cargar(archivo)
        self._zonas = None

    def estado(self, frame):
        return estado(frame, self.ref)

    def dentro_de_marcador(self, x, y):
        if self._zonas is None:
            self._zonas = zonas(ref=self.ref)
        return any(cv2.pointPolygonTest(z.reshape(-1, 1, 2), (float(x), float(y)), False) >= 0 for z in self._zonas)

    def dibujar(self, vis, est):
        dibujar(vis, est, self.ref)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--aprender":
        fr = cv2.imread(sys.argv[2])
        n = aprender([fr, fr])
        print("marcadores guardados:", n, sorted(REF["marcadores"]))
    else:
        print(__doc__)
