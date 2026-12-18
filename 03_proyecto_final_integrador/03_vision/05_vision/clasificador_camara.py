#!/usr/bin/env python3
"""Clasificador NEGRO / BLANCO / NO SEGURO con la camara 1 (PS3 Eye), para el servidor del puente TCP.

Como decide (regla de seguridad: ante la duda -> 'nosafe', la caja recircula):
  1. Busca el punto de referencia del centro de la tapa y el cuadrado de 52 mm a su alrededor (CUADRO medido).
     Sin punto + cuadrado = no hay caja a la vista -> nosafe.
  2. Mide el brillo medio V y la variacion (std) del 80 % central de la tapa, sin el punto.
  3. V < V_NEGRO_MAX y std <= STD_MAX -> negro;  V > V_BLANCO_MIN y std <= STD_MAX -> blanco;  si no, nosafe.
  4. Vota sobre los ultimos cuadros (>= MIN_VOTOS iguales entre los de los ultimos 0.8 s). Sin consenso -> nosafe.
Umbrales medidos con 30 fotos negras (V 13-44) y 30 blancas (V 220-248), camara plana, exposicion 70, ganancia 0.

Uso suelto:  python3 clasificador_camara.py            (imprime el veredicto cada segundo; Ctrl+C sale)
             python3 clasificador_camara.py --fotos ../11_robot_integracion/capturas_robot   (prueba sin camara)
En el servidor:  servidor_pc.py ... --clasificador camara     (la camara queda ocupada: cerrar `camara`/`ensenar`)
"""
import argparse
import collections
import glob
import os
import re
import sys
import threading
import time

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ver_caja as V  # noqa: E402
import referencias as RF  # noqa: E402
import iluminacion as IL  # noqa: E402

V_NEGRO_MAX = 80.0
V_BLANCO_MIN = 170.0
STD_MAX = 35.0
VENTANA_S = 0.8
ZONA_LECTURA_CENTRO = (341.0, 243.0)   # donde queda la caja en la posicion de lectura (px); el hover del brazo se enseño ahi
ZONA_LECTURA_RADIO_PX = 90.0           # ~50 mm: una caja negra/blanca FUERA de esta zona no es la de la posicion de lectura -> nosafe
MIN_VOTOS = 5
# 2026-12-16 noche: tope de cuadros CLASIFICADOS por segundo. Con la laptop cargada la camara clasificaba a 5-6 cuadros/s
# y le quitaba CPU al servidor (PLC + RWS). 10/s junta de sobra los 5 votos en 0,8 s. Se cambia sin tocar el codigo con la
# variable de entorno BV_MAX_FPS (por ejemplo BV_MAX_FPS=8). 0 = sin tope (comportamiento anterior).
MAX_FPS = float(os.environ.get("BV_MAX_FPS", "10"))


def _pixeles_tapa(frame, punto, L, ang):
    """Grises del 80 % central de la tapa, sin el punto (frame ya con balance de blancos); None si son muy pocos."""
    px, py, rad = punto[0], punto[1], punto[2]
    mk = np.zeros(frame.shape[:2], np.uint8)
    cv2.fillPoly(mk, [np.intp(cv2.boxPoints(((px, py), (L * 0.8, L * 0.8), ang)))], 255)
    cv2.circle(mk, (int(px), int(py)), int(max(6, rad * 2)), 0, -1)
    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    sel = gris[mk > 0]
    return None if sel.size < 50 else sel


def medir_tapa(frame, punto, L, ang):
    """Brillo medio y std del 80 % central de la tapa, sin el punto (frame ya con balance de blancos)."""
    sel = _pixeles_tapa(frame, punto, L, ang)
    if sel is None:
        return None, None
    return float(sel.mean()), float(sel.std())


def medir_tapa_pixeles(frame, punto, L, ang):
    """Estadisticos robustos de la tapa (mediana, std por MAD, % de reflejos) para iluminacion.decidir_robusto."""
    return IL.estadisticos_tapa(_pixeles_tapa(frame, punto, L, ang))


def _veredicto_punto(frame_bal, p, lado, geom=None):
    """Veredicto para UN candidato a punto de referencia p (ya detectado)."""
    L, ang, medido = V.cuadro_desde_punto(frame_bal, p, lado)
    if geom is not None:
        geom.update(p=p, L=L, ang=ang, medido=medido)
    if not medido:
        return "vacio", "punto sin cuadrado", None
    v, sd = medir_tapa(frame_bal, p, L, ang)
    if v is None:
        return "nosafe", "tapa muy pequena", ang
    d = f"V={v:.0f} std={sd:.0f} tipo_punto={p[4]} giro={ang:+.0f} centro=({p[0]:.0f},{p[1]:.0f})"
    if v < V_NEGRO_MAX and p[4] == "blanco" and sd <= STD_MAX:
        return "negro", d, ang
    if v > V_BLANCO_MIN and p[4] == "negro" and sd <= STD_MAX:
        return "blanco", d, ang
    # Luz fuerte / reflejos: la media y la std de la tapa las estropean unos pocos pixeles brillantes. Se mira la MEDIANA y la
    # desviacion robusta (ver iluminacion.py); mismos umbrales de brillo, solo se ignora una minoria de reflejos.
    tapa = medir_tapa_pixeles(frame_bal, p, L, ang)
    if tapa is not None:
        rob = IL.decidir_robusto(tapa, p[4], V_NEGRO_MAX, V_BLANCO_MIN, STD_MAX)
        if rob is not None:
            return rob[0], d + f" | robusto: {rob[1]}", ang
    if sd > STD_MAX:
        return "nosafe", d + " (tapa no uniforme)", ang
    return "nosafe", d + " (brillo intermedio o punto incoherente)", ang


def veredicto_cuadro(frame_bal, lado, geom=None, ignorar=None, excluir=None):
    """('negro'|'blanco'|'nosafe'|'vacio', detalle, giro_grados|None) para UN cuadro ya balanceado.

    ignorar / excluir: puntos fijos y zonas ArUco propios de la camara (por defecto los de la principal).
    Si el mejor candidato (criterio estricto) no da color pero el candidato por contraste local (luz nublada) si, se usa
    ese: el color siempre lo respalda la tapa (brillo, uniformidad) y la coherencia del tipo de punto."""
    cands = V.detectar_puntos(frame_bal, ignorar, excluir)
    if not cands:
        return "vacio", "sin punto", None
    geoms = [{} for _ in cands]
    res = [_veredicto_punto(frame_bal, p, lado, g) for (p, _m), g in zip(cands, geoms)]
    elegido = 0
    if cands[0][1] == "estricto" and res[0][0] in ("negro", "blanco"):
        pass                                   # criterio original con color: se usa tal cual
    else:
        # sin color del criterio estricto: se miran los candidatos del modo relajado; vale solo si TODOS los que dan color
        # coinciden (dos candidatos con color distinto = duda = nosafe)
        col = [i for i in range(len(res)) if cands[i][1] == "relajado" and res[i][0] in ("negro", "blanco")]
        if col:
            if len({res[i][0] for i in col}) == 1:
                elegido = col[0]
                res[elegido] = (res[elegido][0], res[elegido][1] + " | punto por contraste local (luz dificil)", res[elegido][2])
            else:
                return "nosafe", "candidatos a punto con colores distintos (luz dificil): " + \
                    ", ".join(f"{res[i][0]}@({cands[i][0][0]:.0f},{cands[i][0][1]:.0f})" for i in col), None
    if geom is not None:
        geom.update(geoms[elegido])
    return res[elegido]


def giro_consenso(angs):
    """Giro medio (-45..45) de varios cuadros, tratando el cuadrado como periodico de 90 grados."""
    angs = [a for a in angs if a is not None]
    if not angs:
        return None
    z = np.mean(np.exp(1j * np.radians(np.array(angs) * 4.0)))
    return float((np.degrees(np.angle(z)) / 4.0 + 45.0) % 90.0 - 45.0)


def anotar(fb, geom, veredicto, detalle, ultima=None, ref=None, referencias=None, etiqueta=None):
    """Imagen para ver en vivo lo que decide el clasificador: cuadro, centro, giro, color, ultima lectura y marcadores."""
    vis = fb.copy()
    cols = {"negro": (60, 60, 60), "blanco": (255, 255, 255), "nosafe": (0, 165, 255), "vacio": (120, 120, 120)}
    if geom and geom.get("p") is not None:
        p, L, ang = geom["p"], geom["L"], geom["ang"]
        cv2.drawContours(vis, [np.intp(cv2.boxPoints(((p[0], p[1]), (L, L), ang)))], -1,
                         (0, 255, 0) if geom.get("medido") else (0, 165, 255), 2)
        V.cruz(vis, (p[0], p[1]), (0, 0, 255))
    cv2.rectangle(vis, (0, 0), (vis.shape[1], 44), (0, 0, 0), -1)
    nombre = {"vacio": "SIN CAJA", "nosafe": "NO SEGURO"}.get(veredicto, veredicto.upper())
    cv2.rectangle(vis, (6, 6), (150, 38), cols.get(veredicto, (120, 120, 120)), -1)
    cv2.putText(vis, nombre, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (255, 255, 255) if veredicto in ("negro", "nosafe", "vacio") else (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(vis, detalle[:80], (160, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    if ultima is not None and time.monotonic() - ultima[0] < 20:
        txt = f"ULTIMA LECTURA AL PLC {time.strftime('%H:%M:%S')}: {ultima[1].upper()}  giro={'-' if ultima[2] is None else format(ultima[2], '+.0f')}"
        cv2.rectangle(vis, (0, vis.shape[0] - 24), (vis.shape[1], vis.shape[0]), (0, 0, 0), -1)
        cv2.putText(vis, txt, (8, vis.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    if etiqueta:
        cv2.putText(vis, etiqueta, (vis.shape[1] - 150, vis.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)
    try:
        if referencias is False:
            pass
        elif referencias is None:
            RF.dibujar(vis, ref if ref is not None else RF.estado(fb))
        else:
            referencias.dibujar(vis, ref if ref is not None else referencias.estado(fb))
    except Exception:  # noqa: BLE001
        pass
    return vis


class ClasificadorCamara:
    """Lee la camara en un hilo y clasifica cada cuadro; clasificar() devuelve el consenso al instante."""

    def __init__(self, indice=None, exposicion=45, ganancia=0, dispositivo="/dev/video0", verbose=True,
                 nombre="principal", lado=None, fijos=None, referencias=None, auto_exposicion=False):
        """Varias instancias a la vez (una por camara): cada una con su dispositivo, su exposicion/ganancia (se fijan por
        dispositivo, V4L2), y opcionalmente SU lado en px (`lado`), SUS puntos fijos (`fijos`: lista de (x, y); None = los de la
        principal) y SU referencia ArUco (`referencias`: referencias.Referencias o None = la global de la principal;
        False = sin referencia: no avisa de camara movida ni excluye zonas).
        indice: numero de /dev/videoN; por defecto se deduce de `dispositivo` (antes eran dos parametros que podian discrepar)."""
        if indice is None:
            m = re.search(r"/dev/video(\d+)$", str(dispositivo))
            indice = int(m.group(1)) if m else 0
        self.nombre = nombre
        self.dispositivo = dispositivo
        self.cap = cv2.VideoCapture(indice, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            raise RuntimeError(f"No se pudo abrir la camara {nombre} ({dispositivo}) (cierra `camara`/`ensenar` si estan abiertos)")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        try:                                          # la PS3 Eye admite 15 cuadros/s a 640x480: menos USB y menos conversion YUYV
            self.cap.set(cv2.CAP_PROP_FPS, 15)
        except Exception:  # noqa: BLE001
            pass
        self.max_fps = MAX_FPS
        self.exposicion, self.ganancia = exposicion, ganancia
        V.fijar(exposicion, ganancia, dispositivo)          # camara_ctl.py --dev: solo toca ESTE dispositivo
        self.lado = V.cargar_lado() if lado is None else float(lado)
        self.fijos = fijos
        self.referencias = referencias
        self.auto_exposicion = auto_exposicion
        self.nivel_luz = "normal"
        self._t_exp = 0.0
        self.hist = collections.deque(maxlen=40)     # (t, veredicto, detalle)
        self.gris_hist = collections.deque(maxlen=12)  # (t, gris 320x240 suavizado): lo usa ZonaLibre para vigilar intrusos
        self.bgr_hist = collections.deque(maxlen=6)    # (t, cuadro BGR crudo 640x480): lo usa PresenciaCaja
        self.verbose = verbose
        self.vivo = True
        self.camara_movida = False
        self.fps = 15.0                              # cuadros clasificados por segundo (se mide en el bucle)
        self.ms_cuadro = 60.0                        # coste medio de clasificar un cuadro (ms)
        self.mostrar = False
        self.t_vis = None                           # ultima vez que un visor (panel web) pidio la imagen anotada; None = mostrar fijo (ventana)
        self.vis = None
        self.ultima_lectura = None
        self._n = 0
        self._malas = 0
        self.ultimo_ang = None
        self.ultima_info = None
        self._t_ref = 0.0
        self.hilo = threading.Thread(target=self._bucle, daemon=True)
        self.hilo.start()

    def _estado_ref(self, fb):
        if self.referencias is False:
            return None
        return RF.estado(fb) if self.referencias is None else self.referencias.estado(fb)

    def _bucle(self):
        t_prev = None
        while self.vivo:
            ok, f = self.cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            t_ini = time.monotonic()
            if t_prev is not None and t_ini - t_prev < 1.0:           # cuadros clasificados por segundo (media movil): la ventana de votos se adapta a esto
                self.fps = 0.85 * self.fps + 0.15 / max(t_ini - t_prev, 1e-3)
            t_prev = t_ini
            self.gris_hist.append((time.monotonic(), cv2.GaussianBlur(cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (320, 240)), (5, 5), 0)))
            self.bgr_hist.append((time.monotonic(), f))
            try:
                fb = V.balance(f)
                if time.monotonic() - self._t_ref > 2.0:       # cada 2 s: la camara no se ha movido?
                    self._t_ref = time.monotonic()
                    e = self._estado_ref(fb)
                    if e is not None:
                        # histeresis: avisa tras 3 comprobaciones seguidas fuera (>umbral) y avisa de la vuelta a la normalidad
                        self._malas = self._malas + 1 if e["movida"] else 0
                        if self._malas >= 3 and not self.camara_movida:
                            self.camara_movida = True
                            print(f"AVISO: la CAMARA {self.nombre.upper()} SE MOVIO ({e['mov_medio']:.0f} px respecto a la referencia ArUco); recalibrar", flush=True)
                        elif self.camara_movida and not e["movida"] and e["vistos"] >= 2 and e["mov_medio"] < 0.6 * RF.UMBRAL_MOVIDA_PX:
                            self.camara_movida = False
                            print(f"la camara {self.nombre} volvio a su sitio (referencia ArUco OK)", flush=True)
                    self._luz_y_exposicion(f)
                geom = {}
                excluir = None
                if self.referencias is False:
                    excluir = (lambda x, y: False)
                elif self.referencias is not None:
                    excluir = self.referencias.dentro_de_marcador
                res = veredicto_cuadro(fb, self.lado, geom, self.fijos, excluir)
                self.hist.append((time.monotonic(), *res))
                self._n += 1
                self.ms_cuadro = 0.9 * self.ms_cuadro + 0.1 * 1000 * (time.monotonic() - t_ini)
                if self.mostrar and self._n % 2 == 0 and (self.t_vis is None or time.monotonic() - self.t_vis < 3.0):   # sin visor no se dibuja (ahorra CPU: el clasificador es lo critico)
                    self.vis = anotar(fb, geom, res[0], res[1], self.ultima_lectura, referencias=self.referencias, etiqueta=self.nombre)
            except Exception as e:  # noqa: BLE001
                self.hist.append((time.monotonic(), "nosafe", f"error: {e}", None))
            if self.max_fps and self.max_fps > 0:          # tope de cuadros/s: libera CPU para el servidor (PLC + RWS)
                resto = 1.0 / self.max_fps - (time.monotonic() - t_ini)
                if resto > 0:
                    time.sleep(resto)

    def _luz_y_exposicion(self, f_crudo):
        """Cada ~2 s: nivel de luz (baja/normal/fuerte) y, SOLO si auto_exposicion y la mesa esta sin caja, un paso de exposicion."""
        est = IL.estadisticos_escena(f_crudo)
        self.nivel_luz = IL.clasificar_nivel_luz(est)
        if not self.auto_exposicion or time.monotonic() - self._t_exp < 10.0:
            return
        ahora = time.monotonic()
        rec = [v for t, v, *_ in list(self.hist) if ahora - t <= 2.0]
        if len(rec) < 10 or any(v != "vacio" for v in rec):      # nunca mientras hay (o puede haber) una caja a la vista
            return
        nueva = IL.exposicion_sugerida(est, self.exposicion)
        self._t_exp = ahora
        if nueva != self.exposicion:
            print(f"camara {self.nombre}: luz {self.nivel_luz}, exposicion {self.exposicion} -> {nueva}", flush=True)
            self.exposicion = nueva
            V.fijar(nueva, self.ganancia, self.dispositivo)

    def clasificar(self):
        ahora = time.monotonic()
        ventana = self.ventana_s()
        rec = [(v, d, g) for t, v, d, g in list(self.hist) if ahora - t <= ventana]
        ang = None
        if len(rec) < MIN_VOTOS:
            res, det = "nosafe", f"camara sin imagen suficiente ({len(rec)} cuadros en {ventana:.1f} s; ~{getattr(self, 'fps', 0.0):.1f} cuadros/s, {getattr(self, 'ms_cuadro', 0.0):.0f} ms/cuadro)"
        else:
            cuenta = collections.Counter(v for v, _, _ in rec)
            ganador, n = cuenta.most_common(1)[0]
            if ganador in ("negro", "blanco") and n >= MIN_VOTOS:
                res = ganador
                ang = giro_consenso([g for v, _, g in rec if v == ganador])
                det = next(d for v, d, _ in reversed(rec) if v == ganador) + f" | votos {n}/{len(rec)}"
            else:
                motivo = next((d for v, d, _ in reversed(rec) if v == "nosafe"), rec[-1][1])
                res, det = "nosafe", f"sin consenso {dict(cuenta)} | ultimo motivo: {motivo}"
        if res in ("negro", "blanco"):
            m = re.search(r"centro=\((\d+),(\d+)\)", det)
            if m and ((int(m.group(1)) - ZONA_LECTURA_CENTRO[0]) ** 2 + (int(m.group(2)) - ZONA_LECTURA_CENTRO[1]) ** 2) ** 0.5 > ZONA_LECTURA_RADIO_PX:
                det = f"caja FUERA de la zona de lectura (centro=({m.group(1)},{m.group(2)}), maximo {ZONA_LECTURA_RADIO_PX:.0f} px de {tuple(int(v) for v in ZONA_LECTURA_CENTRO)}) | " + det
                res, ang = "nosafe", None
        self.ultimo_ang = ang
        self.ultima_lectura = (time.monotonic(), res, ang)
        info = {"color": res, "giro_grados": None if ang is None else round(float(ang), 1), "detalle": det,
                "luz": getattr(self, "nivel_luz", "normal")}
        for clave, patron in (("centro_px", r"centro=\((\d+),(\d+)\)"), ("V", r"V=(\d+)"), ("std", r"std=(\d+)"), ("votos", r"votos (\d+)/(\d+)")):
            m = re.search(patron, det)
            if m:
                g = [int(x) for x in m.groups()]
                info[clave] = g if len(g) > 1 else g[0]
        self.ultima_info = info
        if self.verbose:
            print(f"[{time.strftime('%H:%M:%S')}] vision: {res.upper()}  ({det})", flush=True)
        return res

    def ventana_s(self):
        """Ventana de votos: 0.8 s si la camara va sobrada; si clasifica pocos cuadros por segundo se alarga (hasta 2 s) para juntar
        MIN_VOTOS+1 cuadros. Antes, con ~4-5 cuadros/s, todas las lecturas salian NO SEGURO aunque la camara viera la caja."""
        return min(2.0, max(VENTANA_S, (MIN_VOTOS + 1.5) / max(getattr(self, 'fps', 15.0), 1.0)))

    def veredictos_recientes(self, ventana_s=VENTANA_S):
        """[(veredicto, detalle, giro)] de los cuadros de los ultimos `ventana_s` s, SIN efectos secundarios (no imprime ni
        cambia ultima_info/ultimo_ang). Lo usan PresenciaCaja y camaras.py."""
        ahora = time.monotonic()
        return [(v, d, g) for t, v, d, g in list(self.hist) if ahora - t <= ventana_s]

    def ultimo_angulo(self):
        """Giro (-45..45) de la caja en la ultima clasificacion negro/blanco; None si no hay."""
        return self.ultimo_ang

    def cerrar(self):
        self.vivo = False
        time.sleep(0.1)
        self.cap.release()


def probar_con_fotos(carpeta):
    """Sin camara: clasifica las fotos guardadas por `ensenar` (ya balanceadas) y compara con su etiqueta."""
    lado = V.cargar_lado()
    ok = mal = 0
    por = collections.defaultdict(collections.Counter)
    for etiqueta, esperado in (("foto_negra", "negro"), ("foto_blanca", "blanco"), ("foto_vacia", "nosafe")):
        for ruta in sorted(glob.glob(os.path.join(carpeta, "sesion_*", f"*_{etiqueta}.jpg"))):
            v, det, _g = veredicto_cuadro(cv2.imread(ruta), lado)
            final = "nosafe" if v == "vacio" else v
            por[etiqueta][final] += 1
            ok += final == esperado
            mal += final != esperado
    for e, c in por.items():
        print(f"{e}: {dict(c)}")
    print(f"aciertos {ok}, fallos {mal}  (nosafe en una foto negra/blanca = prudente; negro<->blanco = grave)")
    graves = sum(c["negro"] for e, c in por.items() if e == "foto_blanca") + \
        sum(c["blanco"] for e, c in por.items() if e == "foto_negra")
    print("errores GRAVES (negro<->blanco):", graves)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fotos", metavar="CARPETA", help="probar con las fotos guardadas, sin camara")
    a = ap.parse_args()
    if a.fotos:
        probar_con_fotos(a.fotos)
        return 0
    c = ClasificadorCamara(verbose=False)
    print("Ctrl+C para salir")
    try:
        while True:
            time.sleep(1.0)
            ahora = time.monotonic()
            rec = [(v, d) for t, v, d, _g in list(c.hist) if ahora - t <= VENTANA_S]
            print(f"{c.clasificar().upper():7s}  ultimos cuadros: {collections.Counter(v for v, _ in rec)}  "
                  f"{rec[-1][1] if rec else ''}")
    except KeyboardInterrupt:
        pass
    c.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
