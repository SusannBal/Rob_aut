#!/usr/bin/env python3
"""Lista y fija los controles V4L2 de una cámara (p. ej. PS3 Eye) SIN instalar v4l-utils (usa ioctl directo).
Uso:  python3 camara_ctl.py --lista [--dev /dev/video0]
      python3 camara_ctl.py --set "Gain, Automatic=0" --set "Exposure=120"   (nombre exacto de --lista)
      python3 camara_ctl.py --fijar [--exposicion N] [--ganancia N]          (apaga auto-ganancia/auto-blancos y fija valores)
"""
import argparse
import fcntl
import struct
import sys

VIDIOC_QUERYCTRL, VIDIOC_G_CTRL, VIDIOC_S_CTRL = 0xC0445624, 0xC008561B, 0xC008561C
NEXT = 0x80000000


def controles(fd):
    out, cid = [], NEXT
    while True:
        buf = bytearray(struct.pack("=II32siiiiI8x", cid, 0, b"", 0, 0, 0, 0, 0))
        try:
            fcntl.ioctl(fd, VIDIOC_QUERYCTRL, buf)
        except OSError:
            break
        id_, tipo, nombre, mn, mx, paso, defecto, flags = struct.unpack("=II32siiiiI8x", bytes(buf))
        nombre = nombre.split(b"\0")[0].decode(errors="replace")
        if not (flags & 1):  # no deshabilitado
            out.append((id_, nombre, mn, mx, paso, defecto))
        cid = id_ | NEXT
    return out


def leer(fd, cid):
    b = bytearray(struct.pack("=Ii", cid, 0))
    fcntl.ioctl(fd, VIDIOC_G_CTRL, b)
    return struct.unpack("=Ii", bytes(b))[1]


def poner(fd, cid, v):
    fcntl.ioctl(fd, VIDIOC_S_CTRL, struct.pack("=Ii", cid, int(v)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dev", default="/dev/video0")
    ap.add_argument("--lista", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="NOMBRE=VALOR")
    ap.add_argument("--fijar", action="store_true")
    ap.add_argument("--exposicion", type=int)
    ap.add_argument("--ganancia", type=int)
    a = ap.parse_args()
    fd = open(a.dev, "rb", buffering=0)
    ctr = controles(fd)
    por_nombre = {n.lower(): (i, n) for i, n, *_ in ctr}
    if a.lista or not (a.set or a.fijar):
        print(f"Controles de {a.dev}:")
        for i, n, mn, mx, p, d in ctr:
            try:
                v = leer(fd, i)
            except OSError:
                v = "?"
            print(f"  {n:34s} valor={v!s:>6}  rango [{mn}..{mx}] paso {p} defecto {d}")
    pedidos = list(a.set)
    if a.fijar:
        for n, i, *_ in [(n, i) for i, n, *_ in ctr]:
            nl = n.lower()
            if nl == "auto exposure":          # menú V4L2: 0 = automática, 1 = MANUAL
                pedidos.append(f"{n}=1")
            elif "auto" in nl and ("gain" in nl or "white" in nl):
                pedidos.append(f"{n}=0")
        if a.exposicion is not None:
            pedidos.append(f"Exposure={a.exposicion}")
        if a.ganancia is not None:
            pedidos.append(f"Gain={a.ganancia}")
    for p in pedidos:
        nom, _, val = p.rpartition("=")
        clave = nom.strip().lower()
        if clave not in por_nombre:
            cand = [k for k in por_nombre if k == clave or k.startswith(clave)]
            if not cand:
                print(f"  no existe el control '{nom}'")
                continue
            clave = cand[0]
        cid, nombre = por_nombre[clave]
        poner(fd, cid, val)
        print(f"  {nombre} = {leer(fd, cid)}")


if __name__ == "__main__":
    sys.exit(main())
