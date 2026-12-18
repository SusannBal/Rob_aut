#!/usr/bin/env python3
"""Ventana en vivo de la PS3 Eye: detecta la caja y marca el centro de su cara superior.

Teclas:  PUNTO en el centro de la tapa = referencia (blanco en caja negra, negro en caja blanca) (cuadro verde); k = calibrar el lado en px
         (sin fondo detecta la caja NEGRA por lo oscuro; [ ] cambian el umbral oscuro; w = filtro de color on/off; n = quitar fondo)
         b = guardar fondo (banda VACIA, modo cualquier color)   s = guardar foto anotada
         + / - = umbral de diferencia      e = fijar exposicion otra vez; f = aprender puntos fijos (acumula), x = vaciarlos
         q o ESC = salir
Marcas:  cruz ROJA  = centro del rectangulo minimo (minAreaRect)
         cruz VERDE = punto mas interior de la caja (centro de la cara superior vista desde arriba)
         punto AZUL = centroide de la mancha
Clic izquierdo en la imagen: imprime el pixel (x, y) en la terminal.
"""
import argparse
import math
import os
import subprocess
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import referencias as R  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
CARA_MM = 52.0    # cara superior de la caja: 52 x 52 mm (medida del usuario, 2026-12-14)
PUNTO_MM = 4.0    # punto de referencia en el centro de la tapa: 4 mm de diametro
CAPT = os.path.join(AQUI, "capturas")


def fijar(exp, gan, dev):
    subprocess.run([sys.executable, os.path.join(AQUI, "camara_ctl.py"), "--fijar",
                    "--exposicion", str(exp), "--ganancia", str(gan), "--dev", dev],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def detectar(frame, fondo, umbral, area_min):
    g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (7, 7), 0)
    d = cv2.absdiff(g, fondo)
    _, m = cv2.threshold(d, umbral, 255, cv2.THRESH_BINARY)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cs = [c for c in cs if cv2.contourArea(c) >= area_min]
    if not cs:
        return m, None
    return m, max(cs, key=cv2.contourArea)


def balance(frame):
    """Balance de blancos por parche blanco (percentil 97 por canal): quita el tinte de la PS3 Eye."""
    f = frame.astype(np.float32)
    p = np.percentile(f.reshape(-1, 3), 97, axis=0)
    f *= 235.0 / np.maximum(p, 1)
    return np.clip(f, 0, 255).astype(np.uint8)


def detectar_oscura(frame, umbral_v, area_min):
    """Prueba varios umbrales (el brillo de la caja cambia con la luz) y devuelve el primero que da un cuadrado."""
    for t in (umbral_v, 15, 20, 30, 40, 50, 60, 75):
        m, c = _oscura(frame, t, area_min)
        if c is not None:
            return m, c
    return m, None


def _oscura(frame, umbral_v, area_min):
    """Caja NEGRA sin fondo: mancha oscura compacta y casi cuadrada (descarta cables, sombras largas)."""
    g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (7, 7), 0)
    m = (g < umbral_v).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mejor, pm = None, 0
    for c in cs:
        ar = cv2.contourArea(c)
        if ar < area_min:
            continue
        (w, h) = cv2.minAreaRect(c)[1]
        if min(w, h) < 1 or max(w, h) / min(w, h) > 1.6:
            continue
        sol = ar / max(cv2.contourArea(cv2.convexHull(c)), 1)
        pt = ar * sol if sol > 0.85 else 0
        if pt > pm:
            mejor, pm = c, pt
    return m, mejor


def _puntos(g, claro, relajado=False):
    """Manchas pequenas y redondas: claras (punto blanco) u oscuras (punto negro), con su anillo.

    relajado=False: criterio ORIGINAL (umbrales absolutos 170 / 100, area >= 8 px, anillo <= 90 / >= 150).
    relajado=True (iluminacion dificil: luz nublada o luz fuerte con reflejos; ver iluminacion.py): el punto se busca por
        CONTRASTE LOCAL (mucho mas claro/oscuro que su entorno), area >= 5 px y anillo mas permisivo, pero se exige que el
        punto destaque >= CONTRASTE_PUNTO_MIN niveles sobre su anillo. Solo se usa si el criterio estricto no encontro nada."""
    if relajado:
        bg = cv2.blur(g, (41, 41)).astype(np.int16)
        gi = g.astype(np.int16)
        if claro:
            m = ((gi >= 95) & (gi - bg >= 55)).astype(np.uint8) * 255
        else:
            m = ((gi <= 125) & (bg - gi >= 55)).astype(np.uint8) * 255
        area_min = 5
    elif claro:
        _, m = cv2.threshold(g, 170, 255, cv2.THRESH_BINARY)
        area_min = 8
    else:
        _, m = cv2.threshold(g, 100, 255, cv2.THRESH_BINARY_INV)
        area_min = 8
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    yy, xx = np.ogrid[:g.shape[0], :g.shape[1]]
    out = []
    for c in cs:
        ar = cv2.contourArea(c)
        per = cv2.arcLength(c, True)
        if not area_min <= ar <= 1500 or per == 0:
            continue
        circ = 4 * np.pi * ar / per ** 2
        if circ < (0.45 if ar < 40 else 0.6):
            continue
        (x, y), rad = cv2.minEnclosingCircle(c)
        if min(x, y, g.shape[1] - x, g.shape[0] - y) < 3 * rad:     # anillo cortado por el borde
            continue
        re = max(rad, 3.5)          # el halo borroso de un punto de ~5 px no debe contar como anillo
        r_max = int(2.6 * re) + 2   # ventana LOCAL (los mismos pixeles que antes, sin calcular distancias de toda la imagen: mucho mas rapido)
        x0, x1 = max(0, int(x) - r_max), min(g.shape[1], int(x) + r_max + 1)
        y0, y1 = max(0, int(y) - r_max), min(g.shape[0], int(y) + r_max + 1)
        sub = g[y0:y1, x0:x1]
        d2 = (xx[:, x0:x1] - x) ** 2 + (yy[y0:y1, :] - y) ** 2
        ring = sub[(d2 > (1.5 * re) ** 2) & (d2 < (2.6 * re) ** 2)]
        if ring.size < 20:
            continue
        v_ring = float(np.median(ring))
        if relajado:
            pico = float(np.percentile(sub[d2 <= (rad + 1) ** 2], 90 if claro else 10))
            if claro:      # punto blanco sobre tapa oscura/gris: anillo <= 135 y el punto >= 70 niveles por encima
                if v_ring > 135 or np.percentile(ring, 85) > 165 or ring.std() > 30 or pico - v_ring < CONTRASTE_PUNTO_MIN:
                    continue
                pt = circ * (pico - v_ring)
            else:          # punto negro sobre tapa clara
                if v_ring < 120 or np.percentile(ring, 15) < 95 or ring.std() > 30 or v_ring - pico < CONTRASTE_PUNTO_MIN:
                    continue
                pt = circ * (v_ring - pico)
        elif claro:      # punto blanco: debe estar rodeado de oscuro
            if v_ring > 90 or np.percentile(ring, 85) > 120 or ring.std() > 25:
                continue
            pt = circ * (170 - v_ring)
        else:          # punto negro: debe estar rodeado de claro
            if v_ring < 150 or np.percentile(ring, 15) < 110 or ring.std() > 25:
                continue
            pt = circ * (v_ring - 60)
        out.append((pt, (x, y, rad, v_ring, "blanco" if claro else "negro")))
    return out


CONTRASTE_PUNTO_MIN = 70.0    # modo relajado: el punto debe superar a su anillo en >= 70 niveles de gris
MAX_CAND_RELAJADOS = 8        # candidatos del modo relajado que se evaluan (el real puede no ser el de mayor puntuacion)
ULTIMO_MODO = "estricto"      # 'estricto' | 'relajado': con que criterio se encontro el ultimo punto (informativo)


FIJOS_JSON = os.path.join(AQUI, "puntos_fijos.json")


def _cargar_fijos():
    try:
        import json
        return [tuple(p) for p in json.load(open(FIJOS_JSON))]
    except Exception:
        return []


IGNORAR = _cargar_fijos()   # agujeros/tornillos de la mesa que parecen un punto; se aprenden con la tecla f (mesa SIN caja)


def aprender_fijos(frame, acumular=True):
    """Guarda como 'ignorar' todo lo que parezca un punto en una escena SIN caja. Acumula con lo ya guardado
    (un candidato que parpadea entre fotogramas termina entrando tras varias pulsaciones)."""
    import json
    global IGNORAR
    g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    nuevos = [(round(c[1][0], 1), round(c[1][1], 1)) for c in _puntos(g, True) + _puntos(g, False)]
    lista = list(IGNORAR) if acumular else []
    for n in nuevos:
        if all((n[0] - x) ** 2 + (n[1] - y) ** 2 > 36 for x, y in lista):
            lista.append(n)
    IGNORAR = lista
    json.dump(IGNORAR, open(FIJOS_JSON, "w"))
    return len(IGNORAR)


def borrar_fijos():
    global IGNORAR
    IGNORAR = []
    try:
        os.remove(FIJOS_JSON)
    except OSError:
        pass


def detectar_puntos(frame, ignorar=None, excluir=None):
    """Hasta 1+MAX_CAND_RELAJADOS candidatos [(punto, modo)]: el mejor del criterio ESTRICTO (original) y los mejores (en otros lugares) del
    RELAJADO por contraste local (iluminacion nublada / reflejos). El estricto va siempre primero.

    ignorar: lista de (x, y) de puntos fijos de la mesa (por defecto IGNORAR, los de la camara principal).
    excluir: funcion (x, y) -> bool para descartar zonas de marcadores ArUco (por defecto R.dentro_de_marcador)."""
    ignorar = IGNORAR if ignorar is None else ignorar
    excluir = R.dentro_de_marcador if excluir is None else excluir
    g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    out = []
    for relajado in (False, True):
        cand = [c for c in _puntos(g, True, relajado) + _puntos(g, False, relajado)
                if all((c[1][0] - fx) ** 2 + (c[1][1] - fy) ** 2 > 36 for fx, fy in ignorar)
                and not excluir(c[1][0], c[1][1])]      # los marcadores ArUco de la mesa no son cajas
        for _pt, p in sorted(cand, key=lambda t: -t[0])[:MAX_CAND_RELAJADOS if relajado else 1]:
            if all((p[0] - q[0][0]) ** 2 + (p[1] - q[0][1]) ** 2 > 36 for q in out):
                out.append((p, "relajado" if relajado else "estricto"))
    return out


def detectar_punto(frame, ignorar=None, excluir=None):
    """Punto de referencia en el centro de la tapa: BLANCO sobre caja negra, NEGRO sobre caja blanca.
    Primero el criterio estricto (original); solo si no hay candidato, el relajado. ULTIMO_MODO dice cual funciono."""
    global ULTIMO_MODO
    c = detectar_puntos(frame, ignorar, excluir)
    if not c:
        return None
    ULTIMO_MODO = c[0][1]
    return c[0][0]


def caja_desde_punto(frame, punto):
    """Mancha de la tapa alrededor del punto (umbral adaptativo segun el anillo). Devuelve contorno o None."""
    x, y, rad, v_ring, tipo = punto
    g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (7, 7), 0)
    if tipo == "blanco":
        # techo 110 (original); solo si el anillo ya es gris (>90, modo relajado por reflejos) sube hasta 135
        m = (g < min(v_ring + 40, 110 if v_ring <= 90 else 135)).astype(np.uint8) * 255
    else:
        m = (g > max(v_ring - 35, 100)).astype(np.uint8) * 255
    cv2.circle(m, (int(x), int(y)), int(rad) + 2, 255, -1)          # el punto forma parte de la tapa
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab = cv2.connectedComponents((m > 0).astype(np.uint8))
    if lab[int(y), int(x)] == 0:
        return None
    mk = (lab == lab[int(y), int(x)]).astype(np.uint8) * 255
    cs, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return max(cs, key=cv2.contourArea) if cs else None


def angulo_por_gradientes(frame, px, py, lado):
    """Giro de la tapa a partir de los BORDES alrededor del punto (sirve aunque la caja blanca casi no contraste con la banda).
    Los bordes de la tapa estan a +-lado/2 del punto; se toma la direccion dominante de los gradientes (modulo 90 grados).
    Devuelve (angulo entre -45 y 45, coherencia 0-1) o (None, 0)."""
    # 2026-12-16 noche: solo una VENTANA alrededor del punto (antes Sobel + mgrid de los 640x480 por cada candidato = 58 % del
    # tiempo de la camara). Margen de 8 px fuera del anillo: el Gauss 5x5 y el Sobel 3x3 dan exactamente los mismos valores.
    H, W = frame.shape[:2]
    m = int(math.ceil(0.66 * lado)) + 8
    x0, x1 = max(0, int(px) - m), min(W, int(px) + m + 1)
    y0, y1 = max(0, int(py) - m), min(H, int(py) + m + 1)
    g = cv2.GaussianBlur(cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    h, w = g.shape
    yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w]
    r = np.hypot(xx - px, yy - py)
    sel = (r > 0.33 * lado) & (r < 0.66 * lado)
    mag = np.hypot(gx, gy)
    sel &= mag > 12
    if sel.sum() < 40:
        return None, 0.0
    a = np.arctan2(gy[sel], gx[sel])
    wt = mag[sel]
    z = (wt * np.exp(4j * a)).sum()
    coh = float(abs(z) / wt.sum())
    ang = float(np.degrees(np.angle(z) / 4.0))
    ang = (ang + 45.0) % 90.0 - 45.0
    return ang, coh


COH_MIN = 0.35


def _por_bordes(frame, punto, lado):
    """Plan B cuando la mancha no da un cuadrado limpio (caja blanca girada): angulo por bordes y lado calibrado."""
    ang, coh = angulo_por_gradientes(frame, punto[0], punto[1], lado)
    if ang is not None and coh >= COH_MIN:
        return lado, ang, True
    return lado, 0.0, False


def cuadro_desde_punto(frame, punto, lado):
    """Cuadrado de la tapa centrado en el punto, aunque la caja llegue GIRADA.
    Angulo = direccion dominante de los bordes de la mancha (modulo 90 grados), que son paralelos a los de la tapa.
    Lado  = 2 x la menor distancia del punto al borde de la mancha en las 4 direcciones de la caja (las caras laterales
            que se ven por perspectiva alargan solo 1-2 direcciones, el minimo es el borde de la tapa).
    Devuelve (L_px, angulo_grados, medido)."""
    cc = caja_desde_punto(frame, punto)
    if cc is None:
        return _por_bordes(frame, punto, lado)
    per = cv2.arcLength(cc, True)
    poly = cv2.approxPolyDP(cc, 0.015 * per, True).reshape(-1, 2).astype(np.float64)
    sx = sy = 0.0
    for i in range(len(poly)):
        d = poly[(i + 1) % len(poly)] - poly[i]
        w = float(np.hypot(*d))
        a = np.arctan2(d[1], d[0])
        sx += w * np.cos(4 * a)
        sy += w * np.sin(4 * a)
    if sx == 0 and sy == 0:
        return _por_bordes(frame, punto, lado)
    th = np.arctan2(sy, sx) / 4.0
    mk = np.zeros(frame.shape[:2], np.uint8)
    cv2.drawContours(mk, [cc], -1, 255, -1)
    x0, y0 = punto[0], punto[1]
    dist = []
    for k in range(4):
        a = th + k * np.pi / 2
        r = 0
        while r < 3 * lado:
            xx, yy = int(round(x0 + r * np.cos(a))), int(round(y0 + r * np.sin(a)))
            if not (0 <= xx < mk.shape[1] and 0 <= yy < mk.shape[0]) or mk[yy, xx] == 0:
                break
            r += 1
        dist.append(r)
    L = 2.0 * min(dist)
    ang = float(np.degrees(th)) % 90.0
    if ang > 45:
        ang -= 90.0          # un cuadrado repite cada 90 grados: se informa entre -45 y +45
    if 0.6 * lado <= L <= 1.5 * lado:
        ag, coh = angulo_por_gradientes(frame, punto[0], punto[1], lado)
        if ag is not None and coh >= 0.5:       # bordes claros: el angulo por bordes es mas fiel que el de la mancha
            ang = ag
        return L, ang, True
    return _por_bordes(frame, punto, lado)


def cruz(img, p, color, t=14):
    x, y = int(p[0]), int(p[1])
    cv2.line(img, (x - t, y), (x + t, y), color, 2)
    cv2.line(img, (x, y - t), (x, y + t), color, 2)


LADO_JSON = os.path.join(AQUI, "lado_caja.json")


def cargar_lado():
    try:
        import json
        return float(json.load(open(LADO_JSON))["lado_px"])
    except Exception:
        return 70.0   # estimado: cara de 52 mm a ~1.35 px/mm; calibrar con k o con ajustar_camara_robot


def guardar_lado(v):
    import json
    json.dump({"lado_px": round(v, 1)}, open(LADO_JSON, "w"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default="/dev/video0")
    ap.add_argument("--indice", type=int, default=0)
    ap.add_argument("--exposicion", type=int, default=70)
    ap.add_argument("--ganancia", type=int, default=0)
    ap.add_argument("--umbral", type=int, default=25)
    ap.add_argument("--modo-oscuro", action="store_true",
                    help="sin punto, buscar cualquier mancha oscura cuadrada (da falsos positivos: marcadores, piezas negras)")
    ap.add_argument("--permitir-solo-punto", action="store_true",
                    help="aceptar un punto aunque no se vea el cuadrado de la caja (mas falsos positivos)")
    ap.add_argument("--area-min", type=int, default=1500)
    ap.add_argument("--guardar-cada", type=float, default=0,
                    help="segundos entre fotos automaticas a capturas/ver_caja_ultima.jpg (0 = no)")
    a = ap.parse_args()

    os.makedirs(CAPT, exist_ok=True)
    cap = cv2.VideoCapture(a.indice, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        print("No se pudo abrir la camara. Cierra otros programas que la usen.")
        return 1
    fijar(a.exposicion, a.ganancia, a.dev)

    fondo = None
    filtro = True
    ultimo_lado = None
    lado = cargar_lado()
    vneg = 25
    umbral = a.umbral
    t_auto = 0
    est_ref = None
    n = 0
    t0 = time.monotonic()
    win = "Camara - caja (b=fondo s=foto +/-=umbral q=salir)"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, lambda e, x, y, f, p: print(f"pixel x={x} y={y}") if e == cv2.EVENT_LBUTTONDOWN else None)

    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.05)
            continue
        n += 1
        frame = balance(frame) if filtro else frame
        vis = frame.copy()
        info = ""
        punto = detectar_punto(frame)
        descartado = None
        if punto is not None and not a.permitir_solo_punto:
            if not cuadro_desde_punto(frame, punto, lado)[2]:      # sin cuadrado alrededor = no es una caja
                descartado, punto = punto, None
        if punto is not None:
            px, py, prad, _v, tipo = punto
            L, ang, medido = cuadro_desde_punto(frame, punto, lado)
            lado_det = L if medido else None
            caja = ((px, py), (L, L), ang)
            cv2.drawContours(vis, [np.intp(cv2.boxPoints(caja))], -1, (0, 255, 0), 2)
            cv2.circle(vis, (int(px), int(py)), int(prad) + 3, (255, 0, 255), 2)
            cruz(vis, (px, py), (0, 0, 255))
            ultimo_lado = lado_det
            info = (f"PUNTO {tipo.upper()} centro=({px:.0f},{py:.0f}) lado={L:.0f}px ang={ang:.0f} "
                    f"[{'medido' if lado_det else 'estimado'}]  (k = calibrar lado)")
            m, c = None, None
        else:
            ultimo_lado = None
            m, c = (detectar(frame, fondo, umbral, a.area_min) if fondo is not None
                    else (detectar_oscura(frame, vneg, a.area_min) if a.modo_oscuro else (None, None)))
        if punto is None:
            if c is not None:
                cv2.drawContours(vis, [c], -1, (0, 255, 255), 2)
                r = cv2.minAreaRect(c)
                cv2.drawContours(vis, [np.intp(cv2.boxPoints(r))], -1, (255, 0, 0), 1)
                cruz(vis, r[0], (0, 0, 255))
                M = cv2.moments(c)
                if M["m00"] > 0:
                    cv2.circle(vis, (int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"])), 4, (255, 128, 0), -1)
                mk = np.zeros(m.shape, np.uint8)
                cv2.drawContours(mk, [c], -1, 255, -1)
                dt = cv2.distanceTransform(mk, cv2.DIST_L2, 5)
                _, mx, _, loc = cv2.minMaxLoc(dt)
                cruz(vis, loc, (0, 220, 0))
                cv2.circle(vis, loc, int(mx), (0, 220, 0), 1)
                (w, h) = r[1]
                info = (f"centro rect=({r[0][0]:.0f},{r[0][1]:.0f}) interior=({loc[0]},{loc[1]}) "
                        f"{max(w, h):.0f}x{min(w, h):.0f}px ang={r[2]:.0f} area={cv2.contourArea(c):.0f}")
            else:
                info = ("Punto descartado: sin cuadrado alrededor" if descartado else ("Sin caja (modo fondo)" if fondo is not None else "Sin caja (busca el punto de la tapa)"))
        cv2.rectangle(vis, (0, 0), (vis.shape[1], 22), (0, 0, 0), -1)
        cv2.putText(vis, info, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        if n % 5 == 0 or est_ref is None:
            est_ref = R.estado(frame)
        R.dibujar(vis, est_ref)
        cv2.imshow(win, vis)

        if a.guardar_cada and time.monotonic() - t_auto >= a.guardar_cada:
            cv2.imwrite(os.path.join(CAPT, "ver_caja_ultima.jpg"), vis)
            cv2.imwrite(os.path.join(CAPT, "ver_caja_ultima_cruda.jpg"), frame)
            t_auto = time.monotonic()

        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), 27):
            break
        if k == ord("b"):
            acc = []
            for _ in range(10):
                ok2, f2 = cap.read()
                if ok2:
                    acc.append(cv2.GaussianBlur(cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY), (7, 7), 0).astype(np.float32))
            if acc:
                fondo = np.mean(acc, axis=0).astype(np.uint8)
                print("fondo guardado")
        elif k == ord("s"):
            ruta = os.path.join(CAPT, time.strftime("ver_caja_%H%M%S.jpg"))
            cv2.imwrite(ruta, vis)
            print("foto:", ruta)
        elif k in (ord("+"), ord("=")):
            umbral = min(120, umbral + 3)
        elif k == ord("-"):
            umbral = max(5, umbral - 3)
        elif k == ord("f"):
            print(f"puntos fijos ignorados (acumulados): {aprender_fijos(frame)} (hazlo con la mesa SIN caja)")
        elif k == ord("x"):
            borrar_fijos()
            print("lista de puntos fijos vaciada")
        elif k == ord("k"):
            if ultimo_lado:
                lado = ultimo_lado
                guardar_lado(lado)
                print(f"lado de la caja calibrado: {lado:.1f} px")
            else:
                print("k: hace falta el punto blanco y la caja medida para calibrar")
        elif k == ord("r"):
            acc = []
            for _ in range(10):
                ok2, f2 = cap.read()
                if ok2:
                    acc.append(balance(f2) if filtro else f2)
            nref = R.aprender(acc)
            R.recargar()
            est_ref = None
            print(f"referencias ArUco aprendidas: {nref} marcadores (necesita >= 3 visibles)" if nref else
                  "no se aprendieron referencias: hacen falta >= 3 marcadores visibles")
        elif k == ord("w"):
            filtro = not filtro
        elif k == ord("n"):
            fondo = None
        elif k in (ord("["),):
            vneg = max(10, vneg - 5)
        elif k in (ord("]"),):
            vneg = min(150, vneg + 5)
        elif k == ord("e"):
            fijar(a.exposicion, a.ganancia, a.dev)

    cap.release()
    cv2.destroyAllWindows()
    print(f"{n / (time.monotonic() - t0):.1f} fps promedio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
