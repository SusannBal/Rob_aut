#!/usr/bin/env python3
"""Prueba SOLA (no mueve nada) del vigilante de intrusos: pon la caja en su sitio, corre esto y mete/saca la mano alrededor.

  python3 probar_zona_libre.py            (cierra el servidor y `camara` antes: la camara es exclusiva; Ctrl+C sale)
Imprime cada 0.3 s los pixeles cambiados y LIBRE / INTRUSO. Sirve para ajustar MIN_PX y UMBRAL_GRIS en zona_libre.py.
"""
import sys
import time

from clasificador_camara import ClasificadorCamara
from zona_libre import ZonaLibre


def main():
    centro = (341, 243)
    cam = ClasificadorCamara(verbose=False)
    time.sleep(2)
    cam.clasificar()
    info = cam.ultima_info or {}
    if info.get("centro_px"):
        centro = tuple(info["centro_px"])
    z = ZonaLibre(cam)
    print(f"centro de la caja {centro}; tomando referencia (nadie se mueva) ...")
    if not z.referencia(centro):
        print("sin imagen de la camara")
        return 1
    print(f"referencia lista. Minimo para INTRUSO = {z.min_px} px (una mano suele dar > 2000). Ctrl+C para salir.")
    try:
        while True:
            n = z.conteo()
            print(("INTRUSO " if n is not None and n > z.min_px else "libre   ") + f"{n} px", flush=True)
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        cam.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
