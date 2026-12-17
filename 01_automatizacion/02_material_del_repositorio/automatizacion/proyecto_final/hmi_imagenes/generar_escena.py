"""Genera la escena de fondo de la pantalla Proceso (392x208 px, HMI KTP400).
Coordenadas = coordenadas HMI (X, Y) con la escena colocada en X=0, Y=24 (se resta 24 a Y).
Ejecutar: python generar_escena.py  -> escena_proceso.png
"""
from PIL import Image, ImageDraw, ImageFilter

S = 4  # supersampling
W, H, OY = 392, 208, 24


def P(v):
    return int(round(v * S))


def rect(d, x, y, w, h, fill, outline=None, r=0, width=1):
    box = [P(x), P(y - OY), P(x + w), P(y - OY + h)]
    if r:
        d.rounded_rectangle(box, radius=P(r), fill=fill, outline=outline, width=P(width) if outline else 0)
    else:
        d.rectangle(box, fill=fill, outline=outline, width=P(width) if outline else 0)


def vgrad(img, x, y, w, h, c1, c2, r=0):
    g = Image.new("RGB", (P(w), P(h)))
    gd = ImageDraw.Draw(g)
    for i in range(P(h)):
        t = i / max(1, P(h) - 1)
        c = tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))
        gd.line([(0, i), (P(w), i)], fill=c)
    m = Image.new("L", g.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, g.size[0] - 1, g.size[1] - 1], radius=P(r), fill=255)
    img.paste(g, (P(x), P(y - OY)), m)


img = Image.new("RGB", (P(W), P(H)), (14, 20, 30))
# fondo con degradado
vgrad(img, 0, OY, W, H, (22, 30, 44), (11, 16, 25))
d = ImageDraw.Draw(img)

# cuadricula tenue
for gx in range(0, W, 16):
    d.line([(P(gx), 0), (P(gx), P(H))], fill=(24, 33, 48), width=1)
for gy in range(0, H, 16):
    d.line([(0, P(gy)), (P(W), P(gy))], fill=(24, 33, 48), width=1)

# mesa de la celda
vgrad(img, 2, 28, 376, 160, (44, 58, 82), (28, 38, 56), r=8)
d = ImageDraw.Draw(img)
rect(d, 2, 28, 376, 160, None, outline=(63, 169, 245), r=8, width=1.2)
# patas (marco azul)
for lx in (10, 360):
    rect(d, lx, 186, 8, 6, (30, 70, 120), r=1)


def belt(x, y, w, h, label):
    # sombra
    rect(d, x + 1, y + 3, w, h, (10, 14, 22), r=3)
    # estructura lateral
    vgrad(img, x - 2, y - 3, w + 4, h + 6, (120, 135, 160), (70, 82, 104), r=3)
    # banda
    vgrad(img, x, y, w, h, (46, 52, 64), (26, 30, 40), r=2)
    # ranuras de la banda
    for k in range(int(x) + 6, int(x + w) - 2, 8):
        d.line([(P(k), P(y - OY + 1)), (P(k), P(y - OY + h - 1))], fill=(64, 72, 90), width=P(0.6))
    # rodillo extremo
    rect(d, x - 3, y - 1, 5, h + 2, (150, 160, 180), r=2)
    rect(d, x + w - 2, y - 1, 5, h + 2, (150, 160, 180), r=2)


# belt(46, 60, 130, 18, "C1")
# belt(206, 60, 100, 18, "C3")
# belt C2 (viva)

d = ImageDraw.Draw(img)


def cylinder(x, y1, y2):
    # cilindro neumatico vertical: cuerpo + vastago + tapa
    rect(d, x - 5, y1, 10, (y2 - y1) * 0.55, (170, 180, 200), outline=(90, 100, 122), r=2, width=0.8)
    rect(d, x - 5, y1 + 2, 10, 3, (63, 169, 245), r=1)
    rect(d, x - 2, y1 + (y2 - y1) * 0.55, 4, (y2 - y1) * 0.35, (205, 212, 225), r=1)
    rect(d, x - 6, y2 - 6, 12, 6, (245, 166, 35), r=2)


# cylinder(86, 84, 128)
# cylinder(146, 84, 128)
# cylinder(262, 84, 128)

# portico de sensores (barra transversal sobre las cintas)
rect(d, 52, 49, 250, 3, (100, 112, 136), r=1)
for sx in (76, 136, 252):
    rect(d, sx - 1, 50, 2, 8, (100, 112, 136))
    rect(d, sx - 4, 56, 8, 5, (63, 169, 245), r=1)
for sx in (76, 192, 288):
    rect(d, sx - 1, 119, 2, 8, (100, 112, 136))
    rect(d, sx - 4, 117, 8, 5, (63, 169, 245), r=1)
rect(d, 52, 117, 250, 2, (100, 112, 136), r=1)

# cajas sobre cintas (decorativo)
# rect(d, 100, 62, 12, 14, (5, 8, 12), outline=(90, 100, 122), r=2, width=0.8)
# rect(d, 156, 62, 12, 14, (244, 246, 249), outline=(160, 170, 190), r=2, width=0.8)
# rect(d, 230, 62, 12, 14, (5, 8, 12), outline=(90, 100, 122), r=2, width=0.8)
# rect(d, 120, 132, 12, 14, (244, 246, 249), outline=(160, 170, 190), r=2, width=0.8)
# rect(d, 210, 132, 12, 14, (5, 8, 12), outline=(90, 100, 122), r=2, width=0.8)

# zona del robot: tarjeta con arco de alcance
vgrad(img, 314, 40, 62, 140, (30, 42, 62), (18, 26, 40), r=8)
d = ImageDraw.Draw(img)
rect(d, 314, 40, 62, 140, None, outline=(245, 166, 35), r=8, width=1)
cx, cy = 345, 118
for rr, col in ((28, (60, 76, 104)), (18, (60, 76, 104))):
    d.ellipse([P(cx - rr), P(cy - OY - rr), P(cx + rr), P(cy - OY + rr)], outline=col, width=P(0.8))
# base y brazo estilizado IRB 120 (vista superior)
d.ellipse([P(cx - 11), P(cy - OY - 11), P(cx + 11), P(cy - OY + 11)], fill=(235, 238, 244), outline=(150, 160, 180), width=P(1))
d.line([(P(cx), P(cy - OY)), (P(cx - 20), P(cy - OY - 18))], fill=(245, 245, 250), width=P(7))
d.line([(P(cx - 20), P(cy - OY - 18)), (P(cx - 36), P(cy - OY - 2))], fill=(225, 230, 240), width=P(5))
d.ellipse([P(cx - 3), P(cy - OY - 3), P(cx + 3), P(cy - OY + 3)], fill=(245, 166, 35))
d.ellipse([P(cx - 39), P(cy - OY - 5), P(cx - 33), P(cy - OY + 1)], fill=(245, 166, 35))
# mesa de la base del robot
rect(d, 322, 160, 46, 14, (22, 32, 48), outline=(63, 169, 245), r=3, width=0.8)

# panel inferior para contadores
vgrad(img, 2, 188, 376, 44, (18, 24, 36), (12, 17, 26), r=6)

img = img.resize((W * 2, H * 2), Image.LANCZOS)
img = img.filter(ImageFilter.SMOOTH_MORE)
img = img.resize((W, H), Image.LANCZOS)
img.save("escena_proceso.png")
print("ok", img.size)


