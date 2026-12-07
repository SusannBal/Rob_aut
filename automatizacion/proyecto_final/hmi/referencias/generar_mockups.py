"""Genera los mockups de referencia de la HMI (KTP400 Basic, 480x272) en modo oscuro y claro.
Uso:  python generar_mockups.py     (necesita Microsoft Edge para pasar SVG a PNG)
Salida: svg/*.svg (editables en Inkscape/Figma) y *.png a 960x544 (doble de tamano para verlos bien).
Las coordenadas estan en pixeles reales del panel (480x272); el SVG los amplia x2.
"""
import pathlib, subprocess, shutil

AQUI = pathlib.Path(__file__).parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

TEMAS = {
    "oscuro": dict(bg="#141B26", panel="#1E2735", panel2="#283346", borde="#38475F", texto="#E8EEF6",
                   sub="#8FA0B8", cinta="#222D3E", chev="#4A5C78", hdr="#0B1119", hdrtxt="#FFFFFF",
                   acento="#3FA9F5", verde="#2ECC71", gris="#6B7A90", ambar="#F5A623", rojo="#E74C3C",
                   negra="#05080C", blanca="#F4F6F9", sombra_alarma="#3A1D22", sombra_amb="#3B2E14"),
    "claro":   dict(bg="#EEF2F7", panel="#FFFFFF", panel2="#E3E9F1", borde="#B4C0D0", texto="#1B2635",
                    sub="#5B6B80", cinta="#DCE3EC", chev="#98AAC2", hdr="#1F3B5A", hdrtxt="#FFFFFF",
                    acento="#1E78D6", verde="#16A34A", gris="#94A3B8", ambar="#F59E0B", rojo="#DC2626",
                    negra="#111418", blanca="#FFFFFF", sombra_alarma="#FDE2E2", sombra_amb="#FDF0D5"),
}

def R(x, y, w, h, fill="none", stroke=None, sw=1, rx=0):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{s}/>'

def C(cx, cy, r, fill="none", stroke=None, sw=1):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{s}/>'

def L(x1, y1, x2, y2, stroke, sw=1):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round"/>'

def PL(pts, stroke, sw=1, fill="none"):
    p = " ".join(f"{x},{y}" for x, y in pts)
    return f'<polyline points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>'

def T(x, y, s, size=8, fill="#000", anchor="start", bold=False):
    w = ' font-weight="700"' if bold else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{s}</text>'

# ---------- iconos de la barra de navegacion ----------
def icono(nombre, cx, cy, col):
    if nombre == "mesa":
        return R(cx-7, cy-5, 14, 4, "none", col, 1, 1) + R(cx-7, cy+1, 14, 4, "none", col, 1, 1) + L(cx-4, cy-3, cx-4, cy-3, col)
    if nombre == "ajustes":
        return C(cx, cy, 5, "none", col, 1.6) + C(cx, cy, 1.6, col) + "".join(
            L(cx+dx*5.5, cy+dy*5.5, cx+dx*8, cy+dy*8, col, 1.6) for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)])
    if nombre == "alarmas":
        return PL([(cx-7, cy+6), (cx, cy-7), (cx+7, cy+6), (cx-7, cy+6)], col, 1.4) + L(cx, cy-2, cx, cy+2, col, 1.4) + C(cx, cy+4, .6, col)
    if nombre == "curvas":
        return PL([(cx-8, cy+5), (cx-3, cy-2), (cx+1, cy+2), (cx+8, cy-6)], col, 1.5) + L(cx-8, cy+7, cx+8, cy+7, col, 1)
    if nombre == "recetas":
        return R(cx-5, cy-7, 10, 14, "none", col, 1.3, 1) + L(cx-2.5, cy-3, cx+2.5, cy-3, col, 1.2) + L(cx-2.5, cy, cx+2.5, cy, col, 1.2) + L(cx-2.5, cy+3, cx+1, cy+3, col, 1.2)
    if nombre == "usuario":
        return C(cx, cy-3, 3.2, "none", col, 1.4) + f'<path d="M {cx-7} {cy+7} Q {cx} {cy-1} {cx+7} {cy+7}" fill="none" stroke="{col}" stroke-width="1.4"/>'
    return ""

TABS = [("mesa", "PROCESO"), ("ajustes", "AJUSTES"), ("recetas", "RECETAS"), ("alarmas", "ALARMAS"), ("curvas", "CURVAS"), ("usuario", "USUARIO")]
ESTADOS = {"marcha": ("EN MARCHA", "verde"), "detenido": ("DETENIDO", "gris"), "falla": ("FALLA", "rojo"), "emergencia": ("EMERGENCIA", "rojo")}

def plantilla(t, activa, titulo="PROCESO", estado="marcha", modo="NORMAL", abb_ok=True, alarma=False, tema="oscuro"):
    """Cabecera + barra de navegacion que va en TODAS las pantallas (titulo, fecha/hora, estado general, modo, ABB, alarma, tema)."""
    o = [R(0, 0, 480, 272, t["bg"])]
    o += [R(0, 0, 480, 24, t["hdr"])]
    o += [T(8, 16, titulo, 10, t["hdrtxt"], bold=True)]
    o += [R(110, 5, 106, 14, "#FFFFFF1F", None, 0, 3), T(163, 15, "07/12/2026  11:42:07", 7, "#FFFFFF", "middle", True)]
    txt, col = ESTADOS[estado]
    o += [R(222, 5, 70, 14, t[col], None, 0, 3), T(257, 15, txt, 7.5, "#fff", "middle", True)]
    o += [R(296, 5, 56, 14, t["gris"] if modo == "NORMAL" else t["acento"], None, 0, 3), T(324, 15, modo, 7.5, "#fff", "middle", True)]
    o += [R(356, 5, 44, 14, t["verde"] if abb_ok else t["rojo"], None, 0, 3), T(378, 15, "ABB OK" if abb_ok else "ABB FALLA", 7, "#fff", "middle", True)]
    o += [C(411, 12, 4.5, t["rojo"] if alarma else t["gris"])]
    o += [R(422, 4, 52, 16, "#0000004D" if tema == "oscuro" else "#FFFFFF33", "#FFFFFF66", 0.8, 8)]
    acc = t["acento"]
    sx, mx = 433, 463
    activo_x = mx if tema == "oscuro" else sx
    o += [C(activo_x, 12, 7.2, acc)]
    o += [C(sx, 12, 2.6, "#FFD54A" if tema == "claro" else "#B8C4D6")]
    for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(.7,.7),(-.7,.7),(.7,-.7),(-.7,-.7)]:
        o += [L(sx+dx*4, 12+dy*4, sx+dx*5.4, 12+dy*5.4, "#FFD54A" if tema == "claro" else "#B8C4D6", 1)]
    o += [C(mx, 12, 4.2, "#FFFFFF" if tema == "oscuro" else "#B8C4D6"), C(mx+2, 10.4, 3.7, acc if tema == "oscuro" else "#0000004D")]
    o += [R(0, 244, 480, 28, t["hdr"])]
    for i, (ic, nom) in enumerate(TABS):
        x = i * 80
        act = (ic == activa)
        if act:
            o += [R(x, 244, 80, 28, "#2B4C73" if tema == "claro" else t["panel2"]), R(x, 244, 80, 2, "#5AB4FF" if tema == "claro" else t["acento"])]
        col2 = ("#5AB4FF" if tema == "claro" else t["acento"]) if act else "#9FB0C6"
        o += [icono(ic, x+13, 258, col2), T(x+25, 261, nom, 7, "#FFFFFF" if act else "#9FB0C6", "start", True)]
        if ic == "alarmas" and alarma:
            o += [C(x+74, 251, 4.2, t["rojo"]), T(x+74, 253.3, "1", 6, "#fff", "middle", True)]
    return o

def cinta(t, x, y, w, h, marcha, nombre, motor, motor_lado="izq", nom_motor="", lx=None):
    o = [R(x, y, w, h, t["cinta"], t["borde"], 1, 2)]
    col = t["verde"] if marcha else t["chev"]
    cx = x + 14
    while cx < x + w - 10:
        o += [PL([(cx-3, y+4), (cx+3, y+h/2), (cx-3, y+h-4)], col, 1.2)]
        cx += 20
    o += [T(lx if lx else x + w/2, y - 4, nombre, 7, t["texto"], "middle", True)]
    mxp = x if motor_lado == "izq" else x + w
    o += [C(mxp, y + h/2, 8, t["verde"] if marcha else t["gris"], t["borde"], 1), T(mxp, y + h/2 + 3, "M", 7.5, "#fff", "middle", True)]
    o += [T(mxp, y + h + 9, nom_motor, 6.5, t["sub"], "middle")]
    return o

def sensor(t, cx, cy, nombre, activo, arriba=True):
    o = [C(cx, cy, 5, t["verde"] if activo else t["panel"], t["texto"] if not activo else t["verde"], 1.2)]
    o += [T(cx, cy - 8 if arriba else cy + 14, nombre, 7, t["texto"], "middle", True)]
    return o

def cilindro(t, x, y, w, h, nombre, activo, vertical=False):
    o = [R(x, y, w, h, t["panel2"], t["acento"] if activo else t["borde"], 1.2, 2)]
    if vertical:
        o += [R(x + 2, y + 2 + (h-8 if activo else 0)*0 , w - 4, 12 if not activo else h-4, t["verde"] if activo else t["gris"], None, 0, 1)]
        o += [T(x + w/2, y - 4, nombre, 7, t["acento"], "middle", True)]
    else:
        o += [R(x + 2, y + 2, w - 4, (h-4) if activo else 8, t["verde"] if activo else t["gris"], None, 0, 1)]
        o += [T(x + w/2, y - 4, nombre, 7, t["acento"], "middle", True)]
    return o

def ev(t, x, y, activo):
    return [R(x, y, 9, 9, t["verde"] if activo else t["gris"], t["borde"], 0.8, 1), T(x + 4.5, y + 7, "V", 6, "#fff", "middle", True)]

def boton(t, x, y, w, h, txt, fill, txtc="#fff", borde=None, size=8):
    return [R(x, y, w, h, fill, borde or "none", 1, 4), T(x + w/2, y + h/2 + size*0.36, txt, size, txtc, "middle", True)]

def sinoptico(tema):
    t = TEMAS[tema]
    o = plantilla(t, "mesa", "PROCESO", "marcha", "NORMAL", True, False, tema)
    o += [C(34, 38, 3.5, t["verde"]), T(42, 41, "Etapa 11 · Posicionando en lectura", 8, t["texto"], bold=True)]
    # cintas
    o += cinta(t, 30, 75, 165, 22, False, "Cinta 1 (MA)", True, "izq", "MA", 110)
    o += cinta(t, 208, 75, 132, 22, False, "Cinta 3 (MC)", True, "der", "MC", 300)
    o += cinta(t, 30, 150, 310, 22, True, "Cinta 2 (MB)", True, "izq", "MB", 90)
    # cilindros
    o += cilindro(t, 197, 99, 11, 49, "CZ", False, True)
    o += ev(t, 211, 100, False) + ev(t, 46, 119, False) + ev(t, 334, 119, False)
    o += [T(215, 117, "EV", 5.5, t["sub"]), T(50, 136, "EV", 5.5, t["sub"]), T(338, 136, "EV", 5.5, t["sub"])]
    o += cilindro(t, 30, 119, 13, 20, "CX", False)
    o += cilindro(t, 350, 119, 13, 20, "CW", False)
    # sensores
    o += sensor(t, 65, 68, "P1", False)
    o += sensor(t, 165, 68, "P2", False)
    o += sensor(t, 250, 68, "P3", False)
    o += sensor(t, 150, 179, "P4", False, False)
    o += sensor(t, 260, 179, "P5", False, False)
    o += sensor(t, 300, 179, "P6", True, False)
    # caja detectada en P6
    o += [R(293, 154, 14, 14, t["negra"], t["texto"], 1, 2)]
    # botones
    o += boton(t, 390, 30, 80, 22, "MARCHA", t["verde"])
    o += [R(390, 56, 80, 22, t["panel"], t["borde"], 1, 4), T(402, 70, "Cíclico", 8, t["texto"], bold=True),
          R(440, 62, 24, 10, t["gris"], None, 0, 5), C(445, 67, 4, "#fff")]
    o += boton(t, 390, 82, 80, 22, "RECONOCER", t["ambar"], "#1B1B1B")
    # ultima lectura y robot
    o += [R(375, 110, 95, 26, t["panel"], t["borde"], 1, 4), T(381, 121, "Última lectura", 6.5, t["sub"]),
          R(381, 125, 7, 7, t["negra"], t["texto"], 1, 1), T(392, 132, "NEGRO", 8, t["texto"], bold=True)]
    o += [R(375, 142, 95, 32, t["panel"], t["ambar"], 1.2, 4), C(386, 154, 4, t["verde"]),
          T(394, 157, "Robot ABB · listo", 7.5, t["texto"], bold=True),
          C(386, 166, 3.2, t["verde"]), T(394, 168.5, "Fuera de zona (CW libre)", 6.5, t["sub"])]
    # alarmas (resumen)
    o += [R(350, 178, 120, 58, t["panel"], t["borde"], 1, 4), T(356, 189, "ALARMAS", 7.5, t["sub"], bold=True)]
    for i, (txt, on) in enumerate([("Emergencia", False), ("Falla de comunicación", False), ("Vigilancia vencida", False), ("Robot sin respuesta", False)]):
        o += [C(358, 198 + i*9.5, 2.6, t["rojo"] if on else t["gris"]), T(365, 200.4 + i*9.5, txt, 6.8, t["texto"])]
    # contadores
    for i, (nom, v) in enumerate([("Negras", 4), ("Blancas", 3), ("Recirculaciones", 1)]):
        x = 30 + i * 105
        o += [R(x, 205, 100, 31, t["panel"], t["borde"], 1, 4), T(x + 50, 215, nom, 7, t["sub"], "middle"), T(x + 50, 231, v, 15, t["texto"], "middle", True)]
    return o

def ajustes(tema):
    t = TEMAS[tema]
    o = plantilla(t, "ajustes", "AJUSTES", "detenido", "NORMAL", True, False, tema)
    o += [T(10, 40, "Tiempos de ajuste", 11, t["texto"], bold=True), T(10, 51, "Toca un valor para editarlo. Unidad: milisegundos (ms). Solo el Administrador puede cambiarlos.", 6.8, t["sub"])]
    datos = [("T_Lectura_ms", "Espera en lectura", "1000", "200 – 30000 ms", True), ("T_CZ_ms", "Parada antes de CZ", "1000", "200 – 30000 ms", True), ("T_Fin_ms", "Parada al final (P1)", "1000", "200 – 30000 ms", True),
             ("T_Vigilancia_ms", "Vigilancia por tramo", "10000", "1000 – 120000 ms", False), ("T_Robot_ms", "Respuesta del robot", "15000", "1000 – 120000 ms", False)]
    for i, (tag, desc, val, rng, pos) in enumerate(datos):
        x = 8 + (i % 3) * 156
        y = 58 + (i // 3) * 64
        o += [R(x, y, 148, 58, t["panel"], t["acento"] if pos else t["borde"], 1.6 if pos else 1, 5)]
        o += [T(x + 8, y + 12, desc, 7.8, t["texto"], bold=True), T(x + 8, y + 54, tag, 6.3, t["sub"])]
        o += [R(x + 8, y + 17, 76, 24, t["panel2"], t["borde"], 1, 4), T(x + 40, y + 34, val, 12, t["texto"], "middle", True), T(x + 88, y + 34, "ms", 8, t["sub"])]
        o += [T(x + 8, y + 49, rng, 6.3, t["sub"])]
        if pos:
            o += [R(x + 100, y + 4, 42, 12, t["acento"], None, 0, 6), T(x + 121, y + 13, "POSICIÓN", 5.8, "#fff", "middle", True)]
    x, y = 320, 122
    o += [R(x, y, 148, 58, t["panel"], t["rojo"], 1, 5), T(x + 8, y + 14, "Contadores", 7.8, t["texto"], bold=True), T(x + 8, y + 24, "Negras, blancas y recirculaciones", 6.3, t["sub"])]
    o += boton(t, x + 8, y + 30, 132, 22, "RESET CONTADORES", t["rojo"], "#fff", None, 7.5)
    o += [T(10, 240, "Los cambios se guardan en el PLC al instante. Para varios valores a la vez usa la pantalla RECETAS.", 6.8, t["sub"])]
    return o

def recetas(tema):
    t = TEMAS[tema]
    o = plantilla(t, "recetas", "RECETAS", "detenido", "NORMAL", True, False, tema)
    o += [T(10, 40, "Recetas de tiempos", 11, t["texto"], bold=True)]
    o += [R(8, 46, 464, 150, t["panel"], t["borde"], 1, 5)]
    o += [T(16, 60, "Receta:", 8, t["sub"]), R(54, 50, 150, 16, t["panel2"], t["borde"], 1, 3), T(60, 62, "Normal", 9, t["texto"], bold=True), T(194, 62, "▾", 9, t["sub"], "middle"),
          T(216, 62, "Normal · Rápido · Prueba", 7, t["sub"])]
    o += [R(14, 72, 452, 13, t["panel2"], None), T(20, 82, "Elemento", 7, t["sub"], bold=True), T(380, 82, "Valor", 7, t["sub"], bold=True)]
    filas = [("Espera en lectura (ms)", 1000), ("Parada antes de CZ (ms)", 1000), ("Parada al final P1 (ms)", 1000), ("Vigilancia por tramo (ms)", 10000), ("Respuesta del robot (ms)", 15000)]
    for i, (n, v) in enumerate(filas):
        y = 87 + i * 21
        o += [L(14, y + 20, 466, y + 20, t["borde"], 0.6), T(20, y + 14, n, 8.5, t["texto"]), R(372, y + 3, 80, 15, t["panel2"], t["borde"], 1, 3), T(446, y + 14, v, 8.5, t["texto"], "end", True)]
    o += boton(t, 8, 204, 150, 30, "LEER DEL PLC", t["panel2"], t["texto"], t["borde"], 8.5)
    o += boton(t, 164, 204, 150, 30, "GUARDAR", t["acento"], "#fff", None, 8.5)
    o += boton(t, 320, 204, 152, 30, "CARGAR AL PLC", t["verde"], "#fff", None, 8.5)
    return o

def alarmas(tema):
    t = TEMAS[tema]
    o = plantilla(t, "alarmas", "ALARMAS", "falla", "NORMAL", True, True, tema)
    o += [T(10, 40, "Alarmas", 11, t["texto"], bold=True)]
    o += [R(8, 46, 464, 14, t["panel2"], None), T(14, 56, "Estado", 7, t["sub"], bold=True), T(60, 56, "Hora", 7, t["sub"], bold=True), T(120, 56, "Texto de la alarma", 7, t["sub"], bold=True), T(430, 56, "Clase", 7, t["sub"], bold=True)]
    filas = [("A", "11:42:07", "Mesa: tiempo de vigilancia excedido", "Errors", t["rojo"], t["sombra_alarma"]),
             ("A", "11:41:15", "ABB: sin respuesta a la lectura de color", "Errors", t["rojo"], t["sombra_alarma"]),
             ("AN", "11:40:02", "ABB: falla de comunicación con el robot", "Errors", t["gris"], "none"),
             ("AN", "11:38:50", "Seta: parada de emergencia activada", "Errors", t["gris"], "none")]
    for i, (est, hora, txt, cl, col, bgf) in enumerate(filas):
        y = 62 + i * 27
        o += [R(8, y, 464, 25, bgf if bgf != "none" else t["panel"], t["borde"], 1, 3)]
        o += [R(8, y, 4, 25, col, None, 0, 2)]
        o += [T(20, y + 16, est, 8.5, col, bold=True), T(60, y + 16, hora, 8, t["texto"]), T(120, y + 16, txt, 8.5, t["texto"], bold=True), T(430, y + 16, cl, 7.5, t["sub"])]
    o += [T(10, 178, "A = activa sin reconocer · AN = normalizada y reconocida", 6.8, t["sub"])]
    o += boton(t, 330, 200, 142, 32, "RECONOCER ALARMAS", t["ambar"], "#1B1B1B", size=9)
    o += [R(8, 200, 150, 32, t["panel"], t["borde"], 1, 4), C(22, 216, 4, t["rojo"]), T(32, 219, "2 alarmas activas", 8.5, t["texto"], bold=True)]
    o += [R(164, 200, 160, 32, t["panel"], t["borde"], 1, 4), T(172, 212, "Para reanudar:", 7, t["sub"]), T(172, 224, "reconocer y pulsar MARCHA", 7.5, t["texto"], bold=True)]
    return o

def curvas(tema):
    t = TEMAS[tema]
    o = plantilla(t, "curvas", "CURVAS", "marcha", "NORMAL", True, False, tema)
    o += [T(10, 40, "Curvas (últimos 2 min)", 11, t["texto"], bold=True)]
    px, py, pw, ph = 40, 46, 312, 168
    o += [R(px, py, pw, ph, t["panel"], t["borde"], 1, 3)]
    for i in range(1, 6):
        o += [L(px + i*pw/6, py, px + i*pw/6, py + ph, t["borde"], 0.4)]
    for i in range(1, 4):
        o += [L(px, py + i*ph/4, px + pw, py + i*ph/4, t["borde"], 0.4)]
    for i, v in enumerate(["100", "75", "50", "25", "0"]):
        o += [T(px - 4, py + i*ph/4 + 3, v, 6.5, t["sub"], "end")]
    for i, v in enumerate(["-2:00", "-1:40", "-1:20", "-1:00", "-0:40", "-0:20", "0"]):
        o += [T(px + i*pw/6, py + ph + 9, v, 6.2, t["sub"], "middle")]
    # etapa (numerica): escalones
    e = [(0, 0), (20, 0), (20, 10), (50, 10), (50, 20), (80, 20), (80, 31), (130, 31), (130, 60), (200, 60), (200, 62), (230, 62), (230, 70), (270, 70), (270, 0), (312, 0)]
    pts = [(px + x, py + ph - (v/100.0)*ph) for x, v in e]
    o += [PL(pts, t["acento"], 1.6)]
    # MB (binaria 0-1 en eje derecho, dibujada sobre 0-100 para el ejemplo)
    mb = [(0, 0), (20, 0), (20, 1), (80, 1), (80, 0), (270, 0), (270, 0), (312, 0)]
    pts = [(px + x, py + ph - 4 - v*18) for x, v in mb]
    o += [PL(pts, t["verde"], 1.6)]
    # MA
    ma = [(0, 0), (130, 0), (130, 1), (230, 1), (230, 0), (312, 0)]
    pts = [(px + x, py + ph - 26 - v*18) for x, v in ma]
    o += [PL(pts, t["ambar"], 1.6)]
    # eje derecho
    o += [T(px + pw + 4, py + 8, "1", 6.5, t["sub"]), T(px + pw + 4, py + ph, "0", 6.5, t["sub"])]
    # leyenda / tabla
    lx = 372
    o += [R(lx, 46, 100, 62, t["panel"], t["borde"], 1, 3), T(lx + 6, 57, "Leyenda", 7, t["sub"], bold=True)]
    for i, (nom, col, val) in enumerate([("Etapa", t["acento"], "31"), ("MB (Q0.1)", t["verde"], "0"), ("MA (Q0.0)", t["ambar"], "1")]):
        y = 68 + i * 13
        o += [R(lx + 6, y - 5, 12, 4, col, None, 0, 2), T(lx + 24, y, nom, 7.2, t["texto"]), T(lx + 94, y, val, 7.5, t["texto"], "end", True)]
    o += [R(lx, 116, 100, 98, t["panel"], t["borde"], 1, 3), T(lx + 6, 128, "Escala", 7, t["sub"], bold=True),
          T(lx + 6, 140, "Izq.: etapa 0–100", 6.8, t["texto"]), T(lx + 6, 151, "Der.: bits 0–1", 6.8, t["texto"]),
          T(lx + 6, 162, "Ciclo: 1 s", 6.8, t["texto"]), T(lx + 6, 173, "Ventana: 2 min", 6.8, t["texto"]),
          R(lx + 6, 182, 88, 24, t["panel2"], t["borde"], 1, 3), T(lx + 50, 198, "PAUSA", 8, t["texto"], "middle", True)]
    return o

def usuario(tema):
    t = TEMAS[tema]
    o = plantilla(t, "usuario", "USUARIO", "detenido", "NORMAL", True, False, tema)
    o += [T(10, 40, "Usuario y permisos", 11, t["texto"], bold=True)]
    o += [R(8, 48, 220, 110, t["panel"], t["borde"], 1, 5), C(40, 85, 18, t["acento"]), C(40, 79, 6, "#fff"),
          f'<path d="M 28 98 Q 40 82 52 98" fill="#fff"/>',
          T(70, 78, "operador", 12, t["texto"], bold=True), T(70, 92, "Grupo: Operador", 8, t["sub"]), T(70, 104, "Cierre automático: 5 min", 7, t["sub"])]
    o += boton(t, 20, 124, 96, 24, "CERRAR SESIÓN", t["panel2"], t["texto"], t["borde"], 7.5)
    o += boton(t, 122, 124, 96, 24, "INICIAR SESIÓN", t["acento"], "#fff", None, 7.5)
    o += [R(236, 48, 236, 110, t["panel"], t["borde"], 1, 5), T(246, 62, "Iniciar sesión", 9, t["texto"], bold=True),
          T(246, 76, "Usuario", 7, t["sub"]), R(246, 79, 216, 18, t["panel2"], t["borde"], 1, 3), T(252, 92, "admin", 8.5, t["texto"]),
          T(246, 110, "Contraseña", 7, t["sub"]), R(246, 113, 216, 18, t["panel2"], t["borde"], 1, 3), T(252, 126, "••••••", 9, t["texto"]),
          T(246, 148, "Teclado táctil integrado al tocar el campo", 6.8, t["sub"])]
    # permisos
    o += [R(8, 166, 464, 70, t["panel"], t["borde"], 1, 5), T(16, 178, "Qué puede hacer cada grupo", 8, t["texto"], bold=True)]
    cols = [("Mando", 16), ("Operador", 250), ("Administrador", 360)]
    for n, x in cols:
        o += [T(x, 191, n, 7, t["sub"], bold=True)]
    filas = [("Marcha, Cíclico, Reconocer", True, True), ("Ver todas las pantallas", True, True), ("Editar tiempos de Ajustes", False, True)]
    for i, (n, op, ad) in enumerate(filas):
        y = 203 + i * 12
        o += [T(16, y, n, 7.5, t["texto"]), T(262, y, "✔" if op else "—", 8, t["verde"] if op else t["gris"], "middle", True), T(386, y, "✔" if ad else "—", 8, t["verde"], "middle", True)]
    return o

def svg(elementos):
    cuerpo = "".join(elementos)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 272" width="960" height="544" '
            f'font-family="Segoe UI, Tahoma, Arial, sans-serif">{cuerpo}</svg>')

PANTALLAS = [("01_proceso", sinoptico), ("02_ajustes", ajustes), ("03_recetas", recetas), ("04_alarmas", alarmas), ("05_curvas", curvas), ("06_usuario", usuario)]

def a_png(archivo_svg, png, ancho=960, alto=544):
    subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={ancho},{alto}",
                    f"--screenshot={png}", archivo_svg.resolve().as_uri()], check=True, capture_output=True)

def icono_tema(nombre, tema, activo):
    t = TEMAS[tema]
    s = []
    bg = t["acento"] if activo else t["panel2"]
    s.append(C(24, 24, 22, bg, t["borde"], 1.5))
    if nombre == "sol":
        c = "#FFD54A" if activo else t["sub"]
        s.append(C(24, 24, 8, c))
        for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(.7,.7),(-.7,.7),(.7,-.7),(-.7,-.7)]:
            s.append(L(24+dx*12, 24+dy*12, 24+dx*16.5, 24+dy*16.5, c, 2.5))
    else:
        c = "#FFFFFF" if activo else t["sub"]
        s.append(C(24, 24, 11, c)); s.append(C(29, 19, 9.5, bg))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48">{"".join(s)}</svg>'

if __name__ == "__main__":
    (AQUI / "svg").mkdir(exist_ok=True)
    (AQUI / "iconos").mkdir(exist_ok=True)
    for tema in TEMAS:
        for nombre, fn in PANTALLAS:
            f = AQUI / "svg" / f"{nombre}_{tema}.svg"
            f.write_text(svg(fn(tema)), encoding="utf-8")
            a_png(f, AQUI / f"{nombre}_{tema}.png")
    # iconos 48x48 para el boton de tema (activo / inactivo) en cada tema
    for tema in TEMAS:
        for nom in ("sol", "luna"):
            for act, suf in ((True, "activo"), (False, "inactivo")):
                f = AQUI / "iconos" / f"icono_{nom}_{suf}_{tema}.svg"
                f.write_text(icono_tema(nom, tema, act), encoding="utf-8")
                a_png(f, AQUI / "iconos" / f"icono_{nom}_{suf}_{tema}.png", 48, 48)
    print("listo")
