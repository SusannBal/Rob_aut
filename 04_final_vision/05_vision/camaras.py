#!/usr/bin/env python3
"""Varias camaras para el clasificador de cajas: configuracion, apertura tolerante, fusion conservadora y JPEG para el panel.

Config: camaras.json (lista de camaras: id, nombre, dispositivo, rol principal/secundaria/presencia, exposicion, ganancia, ...).
Rol 'presencia' = camara LATERAL (/dev/video1): solo confirma HAY/NO HAY caja (presencia_lateral.PresenciaLateral); no clasifica color ni da giro
y NO entra en la fusion de colores. cams.lateral / cams.presencia_caja() / jpeg_anotado('lateral').

Uso tipico (en el servidor, en lugar de ClasificadorCamara()):
    import camaras
    cams = camaras.abrir_camaras()          # abre las disponibles; si falta la secundaria sigue con la principal
    cams.mostrar = True                     # para que existan las imagenes anotadas
    color = cams.clasificar()               # 'negro' | 'blanco' | 'nosafe'  (veredicto FUSIONADO)
    cams.ultimo_angulo(); cams.ultima_info  # giro y {color, giro_grados, centro_px, detalle, camaras:{id: info}, fusion: motivo}
    jpg = camaras.jpeg_anotado("cam2")      # bytes JPEG para <img> del panel web (placeholder si la camara no esta)
    cams.estado()                           # lista para el panel: id, nombre, rol, disponible, error, camara_movida, luz...
    cams.cerrar()
`Camaras` imita a ClasificadorCamara (clasificar, ultimo_angulo, ultima_info, mostrar, vis, camara_movida, gris_hist, bgr_hist, hist,
lado, cerrar) apoyandose en la PRINCIPAL, asi ZonaLibre y PresenciaCaja funcionan con ella sin cambios.

Regla de fusion (conservadora; ante la duda -> nosafe):
  * secundaria ausente (nunca se abrio)        -> manda la principal
  * ambas dan el MISMO color                   -> ese color; giro = media circular (modulo 90) si coinciden (<= tol_giro)
  * colores distintos, o una es nosafe         -> nosafe
  * giro discrepante (> tol_giro_grados)       -> nosafe
  * centro discrepante (> tol_centro_px, solo con homografia configurada) -> nosafe
  * una camara que SE ABRIO pero dejo de dar imagen cuenta como nosafe (fallo seguro), no como ausente
El centro_px que se devuelve es SIEMPRE el de la principal (el modelo pixel->mm del robot es de esa camara).
"""
import json
import os
import re
import sys
import threading
import time

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

RUTA_CONFIG = os.path.join(AQUI, "camaras.json")
TOL_GIRO_GRADOS = 15.0
TOL_CENTRO_PX = 25.0
COLORES = ("negro", "blanco")

ACTUAL = None            # ultimo conjunto abierto con abrir_camaras (lo usa jpeg_anotado(id) a nivel de modulo)


# ----------------------------------------------------------------------------- configuracion
def cargar_config(ruta=None):
    """Lee camaras.json -> dict con 'camaras' (lista) y 'fusion'. Valida lo basico; lanza ValueError si esta mal."""
    ruta = ruta or RUTA_CONFIG
    with open(ruta, encoding="utf-8") as f:
        cfg = json.load(f)
    cams = cfg.get("camaras")
    if not isinstance(cams, list) or not cams:
        raise ValueError(f"{ruta}: falta la lista 'camaras'")
    ids = [c.get("id") for c in cams]
    if len(set(ids)) != len(ids) or not all(ids):
        raise ValueError(f"{ruta}: ids de camara repetidos o vacios: {ids}")
    for c in cams:
        if c.get("rol") not in ("principal", "secundaria", "presencia"):
            raise ValueError(f"{ruta}: camara {c.get('id')}: rol debe ser 'principal', 'secundaria' o 'presencia'")
    if [c["rol"] for c in cams].count("principal") != 1:
        raise ValueError(f"{ruta}: debe haber exactamente UNA camara principal")
    if [c["rol"] for c in cams].count("presencia") > 1:
        raise ValueError(f"{ruta}: como mucho UNA camara de presencia (lateral)")
    cfg.setdefault("fusion", {})
    return cfg


def listar_dispositivos():
    """[(ruta /dev/videoN, nombre)] de los nodos de CAPTURA (index 0) segun sysfs. No abre ninguna camara."""
    out = []
    base = "/sys/class/video4linux"
    try:
        for d in sorted(os.listdir(base)):
            try:
                idx = open(os.path.join(base, d, "index")).read().strip()
                nombre = open(os.path.join(base, d, "name")).read().strip()
            except OSError:
                continue
            if idx == "0":
                out.append((f"/dev/{d}", nombre))
    except OSError:
        pass
    return out


def _dispositivo_real(ruta):
    """Resuelve enlaces (/dev/v4l/by-id/...) a /dev/videoN; None si no existe."""
    if not ruta or not os.path.exists(ruta):
        return None
    real = os.path.realpath(ruta)
    return real if re.search(r"/dev/video\d+$", real) else None


# ----------------------------------------------------------------------------- fusion
def _dif_giro(a, b):
    """Diferencia circular (periodo 90 grados) entre dos giros, en grados (0..45)."""
    d = abs(a - b) % 90.0
    return min(d, 90.0 - d)


def _media_giro(a, b):
    z = np.mean(np.exp(1j * np.radians(np.array([a, b]) * 4.0)))
    return float((np.degrees(np.angle(z)) / 4.0 + 45.0) % 90.0 - 45.0)


def fusionar(v1, v2, tol_giro=TOL_GIRO_GRADOS, tol_centro=TOL_CENTRO_PX, giro_offset2=0.0, homografia2=None):
    """Combina los veredictos de la principal (v1) y la secundaria (v2). Cada uno: dict con 'color' ('negro'|'blanco'|'nosafe'),
    'giro_grados' (o None), 'centro_px' ([x, y] o None) y 'detalle'; v2 None = secundaria ausente.
    giro_offset2: se suma al giro de v2 (si su imagen esta girada respecto a la principal).
    homografia2: matriz 3x3 px(cam2) -> px(cam1); si se da, se exige que los centros coincidan (<= tol_centro).
    Devuelve un dict nuevo con color, giro_grados, centro_px (siempre el de la principal), detalle, fusion (motivo)."""
    def nosafe(motivo, base=None):
        out = {"color": "nosafe", "giro_grados": None, "centro_px": (base or {}).get("centro_px") if base else None,
               "detalle": motivo, "fusion": motivo}
        return out

    if v1 is None:
        return nosafe("sin veredicto de la camara principal")
    if v2 is None:
        out = dict(v1)
        out["fusion"] = "solo camara principal (secundaria ausente)"
        return out
    c1, c2 = v1.get("color"), v2.get("color")
    if c1 not in COLORES or c2 not in COLORES:
        return nosafe(f"nosafe por fusion: principal={c1}, secundaria={c2}", v1)
    if c1 != c2:
        return nosafe(f"nosafe por fusion: las camaras discrepan (principal={c1}, secundaria={c2})", v1)
    g1 = v1.get("giro_grados")
    g2 = v2.get("giro_grados")
    g2 = None if g2 is None else ((g2 + giro_offset2 + 45.0) % 90.0) - 45.0
    if g1 is not None and g2 is not None:
        if _dif_giro(g1, g2) > tol_giro:
            return nosafe(f"nosafe por fusion: giro discrepante ({g1:+.0f} vs {g2:+.0f} grados, tolerancia {tol_giro:.0f})", v1)
        giro = _media_giro(g1, g2)
    else:
        giro = g1 if g1 is not None else g2
    c1px, c2px = v1.get("centro_px"), v2.get("centro_px")
    if homografia2 is not None and c1px is not None and c2px is not None:
        p = np.array(homografia2, float) @ np.array([c2px[0], c2px[1], 1.0])
        if abs(p[2]) > 1e-9:
            d = float(np.hypot(p[0] / p[2] - c1px[0], p[1] / p[2] - c1px[1]))
            if d > tol_centro:
                return nosafe(f"nosafe por fusion: centro discrepante ({d:.0f} px, tolerancia {tol_centro:.0f})", v1)
    out = dict(v1)
    out["color"] = c1
    out["giro_grados"] = None if giro is None else round(float(giro), 1)
    out["fusion"] = f"ambas camaras coinciden: {c1}"
    return out


# ----------------------------------------------------------------------------- conjunto de camaras
class Camaras:
    """Conjunto de ClasificadorCamara (uno por camara abierta) con la interfaz de uno solo."""

    def __init__(self, camaras, config, errores=None):
        self.camaras = camaras            # {id: clasificador}
        self.config = config              # lista de dicts de camaras.json
        self.errores = errores or {}      # {id: motivo} de las que no se abrieron
        self._cfg = {c["id"]: c for c in config}
        self.id_principal = next(c["id"] for c in config if c["rol"] == "principal")
        sec = [c["id"] for c in config if c["rol"] == "secundaria" and c["id"] in camaras]
        self.id_secundaria = sec[0] if sec else None
        pres = [c["id"] for c in config if c["rol"] == "presencia" and c["id"] in camaras]
        self.id_lateral = pres[0] if pres else None       # camara lateral: PresenciaLateral (solo HAY/NO HAY, no clasifica)
        self._presencia = None
        self.tol_giro = TOL_GIRO_GRADOS
        self.tol_centro = TOL_CENTRO_PX
        self.ultima_info = None
        self.ultima_fusion = None
        self._ultimo_ang = None
        self._mostrar = False
        self._lock = threading.Lock()

    # --- interfaz tipo ClasificadorCamara (delegada en la principal)
    @property
    def principal(self):
        return self.camaras[self.id_principal]

    @property
    def secundaria(self):
        return self.camaras.get(self.id_secundaria) if self.id_secundaria else None

    @property
    def lateral(self):
        """PresenciaLateral de la camara de rol 'presencia', o None si no esta conectada."""
        return self.camaras.get(self.id_lateral) if self.id_lateral else None

    def presencia_caja(self):
        """PresenciaCaja(cenital principal, lateral=esta lateral): lateral manda, cenital apoya. Una sola instancia."""
        if self._presencia is None:
            from presencia_caja import PresenciaCaja
            self._presencia = PresenciaCaja(self, lateral=self.lateral)
        return self._presencia

    def __getattr__(self, nombre):
        # gris_hist, bgr_hist, hist, lado, vis, camara_movida, nivel_luz...: los de la principal
        if nombre in ("gris_hist", "bgr_hist", "hist", "lado", "vis", "camara_movida", "nivel_luz", "veredictos_recientes", "verbose", "fps", "ms_cuadro", "ventana_s"):
            return getattr(self.__dict__["camaras"][self.__dict__["id_principal"]], nombre)
        raise AttributeError(nombre)

    @property
    def mostrar(self):
        return self._mostrar

    @mostrar.setter
    def mostrar(self, v):
        self._mostrar = bool(v)
        for c in self.camaras.values():
            if hasattr(c, "mostrar") or not hasattr(c, "poner_cuadro"):
                c.mostrar = bool(v)

    def clasificar(self):
        """Veredicto fusionado ('negro'|'blanco'|'nosafe'). Actualiza ultima_info (con el detalle de cada camara)."""
        with self._lock:
            p = self.principal
            col1 = p.clasificar()
            v1 = dict(p.ultima_info or {"color": col1, "giro_grados": None, "detalle": ""})
            v2 = None
            if self.secundaria is not None:
                s = self.secundaria
                s.clasificar()
                v2 = dict(s.ultima_info or {"color": "nosafe", "giro_grados": None, "detalle": "sin datos"})
            cfg2 = self._cfg.get(self.id_secundaria, {}) if self.id_secundaria else {}
            f = fusionar(v1, v2, self.tol_giro, self.tol_centro, float(cfg2.get("giro_offset_grados") or 0.0), cfg2.get("homografia"))
            f["camaras"] = {self.id_principal: v1}
            if v2 is not None:
                f["camaras"][self.id_secundaria] = v2
            self.ultima_info = f
            self.ultima_fusion = f["fusion"]
            self._ultimo_ang = f.get("giro_grados") if f["color"] in COLORES else None
            if f["color"] != col1 or v2 is not None:
                print(f"[{time.strftime('%H:%M:%S')}] vision FUSION: {f['color'].upper()}  ({f['fusion']})", flush=True)
            return f["color"]

    def ultimo_angulo(self):
        return self._ultimo_ang

    def cerrar(self):
        for c in self.camaras.values():
            try:
                c.cerrar()
            except Exception:  # noqa: BLE001
                pass

    # --- panel
    def estado(self):
        """Lista de dicts (una por camara del json, abierta o no) para el panel web."""
        out = []
        for cfg in self.config:
            c = self.camaras.get(cfg["id"])
            e = {"id": cfg["id"], "nombre": cfg.get("nombre", cfg["id"]), "rol": cfg["rol"], "dispositivo": cfg.get("dispositivo"),
                 "disponible": c is not None, "error": self.errores.get(cfg["id"])}
            if c is not None and cfg["rol"] == "presencia":
                u = getattr(c, "ultimo", None) or {}
                e.update(estado=getattr(c, "estado", None), hay=u.get("hay"), motivo=u.get("motivo"),
                         calibrada=bool(getattr(c, "roi", None) and getattr(c, "fases", None)))
            elif c is not None:
                ult = getattr(c, "ultima_info", None) or {}
                e.update(camara_movida=bool(getattr(c, "camara_movida", False)), luz=getattr(c, "nivel_luz", "normal"),
                         ultimo_color=ult.get("color"))
            out.append(e)
        return out

    def jpeg_anotado(self, id_camara, calidad=80):
        """JPEG (bytes) de la imagen ANOTADA de esa camara (cuadro, giro, color, referencias). Si la camara no esta abierta, o aun
        no hay imagen, devuelve un JPEG con el aviso (nunca None: el <img> del panel siempre muestra algo)."""
        c = self.camaras.get(id_camara)
        if c is None:
            motivo = self.errores.get(id_camara, "camara no disponible")
            return _placeholder(f"{id_camara}: {motivo}", calidad)
        if hasattr(c, "poner_cuadro"):           # lateral: PresenciaLateral dibuja la ROI y HAY/NO HAY
            return c.jpeg_anotado(calidad)
        if not getattr(c, "mostrar", False):
            c.mostrar = True       # activa la anotacion; la imagen aparece en ~0.1 s
        vis = getattr(c, "vis", None)
        if vis is None:
            h = list(getattr(c, "bgr_hist", []))
            if h:
                vis = h[-1][1]
            else:
                return _placeholder(f"{id_camara}: esperando imagen...", calidad)
        ok, buf = cv2.imencode(".jpg", vis, [cv2.IMWRITE_JPEG_QUALITY, int(calidad)])
        return buf.tobytes() if ok else _placeholder(f"{id_camara}: error al codificar", calidad)


def _placeholder(texto, calidad=80):
    im = np.full((240, 320, 3), 40, np.uint8)
    cv2.putText(im, texto[:38], (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, int(calidad)])[1].tobytes()


def abrir_camaras(ruta_config=None, fabrica=None, verbose=True):
    """Abre las camaras del json. Tolerante: una camara inactiva, sin dispositivo o que no abre se anota en .errores y se sigue.
    La PRINCIPAL es obligatoria: si no abre -> RuntimeError (sin ella no hay clasificacion).
    fabrica: funcion(cfg_camara, dispositivo_real) -> objeto tipo ClasificadorCamara (para simulaciones; por defecto la real)."""
    global ACTUAL
    cfg = cargar_config(ruta_config)
    lista = cfg["camaras"]
    if fabrica is None:
        fabrica = _fabrica_real
    abiertas, errores = {}, {}
    # la principal primero (si la segunda estorba al abrir, la principal ya esta)
    for c in sorted(lista, key=lambda c: c["rol"] != "principal"):
        cid = c["id"]
        if c.get("activa", True) is False:
            errores[cid] = "desactivada en camaras.json (activa=false)"
            continue
        dev = _dispositivo_real(c.get("dispositivo"))
        if dev is None and fabrica is _fabrica_real:
            errores[cid] = f"dispositivo {c.get('dispositivo')} no existe (camara desconectada)"
            continue
        try:
            abiertas[cid] = fabrica(c, dev or c.get("dispositivo"))
        except Exception as e:  # noqa: BLE001
            errores[cid] = f"no se pudo abrir: {e}"
    pr = next(c["id"] for c in lista if c["rol"] == "principal")
    if pr not in abiertas:
        for cc in abiertas.values():
            try:
                cc.cerrar()
            except Exception:  # noqa: BLE001
                pass
        raise RuntimeError(f"la camara PRINCIPAL ({pr}) no esta disponible: {errores.get(pr)}")
    cams = Camaras(abiertas, lista, errores)
    fu = cfg.get("fusion", {})
    cams.tol_giro = float(fu.get("tol_giro_grados", TOL_GIRO_GRADOS))
    cams.tol_centro = float(fu.get("tol_centro_px", TOL_CENTRO_PX))
    if verbose:
        for cid, m in errores.items():
            print(f"camaras: {cid} no se usa: {m}", flush=True)
        print(f"camaras: abiertas {sorted(abiertas)}", flush=True)
    ACTUAL = cams
    return cams


def _fabrica_real(c, dispositivo):
    if c["rol"] == "presencia":
        import presencia_lateral as PL
        pl = PL.PresenciaLateral(dispositivo, nombre=c["id"])
        if c.get("exposicion") is not None:         # null = no tocar (la webcam usa su exposicion automatica)
            import ver_caja as V
            V.fijar(int(c["exposicion"]), int(c.get("ganancia") or 0), dispositivo)
        return pl
    import clasificador_camara as CC
    import referencias as RF
    principal = c["rol"] == "principal"
    aruco = c.get("aruco")
    if aruco:
        ref = RF.Referencias(aruco if os.path.isabs(aruco) else os.path.join(AQUI, aruco))
    else:
        ref = None if principal else False          # la secundaria sin archivo propio: sin referencia ArUco
    fijos = c.get("fijos")
    if fijos is None and not principal:
        fijos = []                                   # los puntos fijos de la principal no valen para otra camara
    fijos = None if fijos is None else [tuple(p) for p in fijos]
    return CC.ClasificadorCamara(exposicion=int(c.get("exposicion", 70)), ganancia=int(c.get("ganancia", 0)), dispositivo=dispositivo,
                                 verbose=False, nombre=c["id"], lado=c.get("lado_px"), fijos=fijos, referencias=ref)


def jpeg_anotado(id_camara, calidad=80):
    """JPEG de la camara `id_camara` del ultimo conjunto abierto con abrir_camaras(). Placeholder si no hay conjunto."""
    if ACTUAL is None:
        return _placeholder("camaras no abiertas", calidad)
    return ACTUAL.jpeg_anotado(id_camara, calidad)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Lista de camaras / prueba de apertura (usa la camara: cierra el servidor antes)")
    ap.add_argument("--lista", action="store_true", help="solo lista los dispositivos /dev/video* (no abre nada)")
    ap.add_argument("--probar", action="store_true", help="abre las camaras del json e imprime el veredicto fusionado cada segundo")
    a = ap.parse_args()
    if a.lista or not a.probar:
        for d, n in listar_dispositivos():
            print(f"{d}  {n}")
        cfg = cargar_config()
        for c in cfg["camaras"]:
            print(f"json: {c['id']:6s} {c['rol']:11s} {c['dispositivo']:18s} activa={c.get('activa', True)}")
        return 0
    cams = abrir_camaras()
    try:
        while True:
            time.sleep(1.0)
            print(cams.clasificar(), cams.ultima_info.get("fusion"))
    except KeyboardInterrupt:
        pass
    cams.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
