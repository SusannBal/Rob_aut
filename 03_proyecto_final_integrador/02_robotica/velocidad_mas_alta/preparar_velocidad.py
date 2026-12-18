#!/usr/bin/env python3
"""Prepara (SIN instalar nada, SIN tocar el repo ni el brazo) los archivos con otro tope de velocidad.

  python3 preparar_velocidad.py 50      -> modificados_50pct/VEVAS_RWS.mod y rws_cliente.py (vLim = 50 % de la ficha ABB IRB120)
  python3 preparar_velocidad.py 35

Ficha ABB IRB 120-3/0.6: 250, 250, 250, 320, 320, 420 grados/s. vLim = porcentaje * ficha.
El texto del .mod debe seguir por debajo de 4800 caracteres (limite del RAPID/RWS del proyecto).
"""
import difflib
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHA = (250, 250, 250, 320, 320, 420)


def num(v):
    return f"{v:g}"


def main():
    pct = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
    if not 5 <= pct <= 50:
        print("porcentaje entre 5 y 50 (tope del GO de hoy: 50)")
        return 2
    v = [round(f * pct / 100.0, 1) for f in FICHA]
    salida = os.path.join(AQUI, f"modificados_{num(pct)}pct")
    os.makedirs(salida, exist_ok=True)
    mod = open(os.path.join(AQUI, "originales_5pct", "VEVAS_RWS.mod")).read()
    cli = open(os.path.join(AQUI, "originales_5pct", "rws_cliente.py")).read()
    nuevo_mod = re.sub(r"(LOCAL CONST num vLim\{6\} := )\[[^\]]*\];", lambda m: m.group(1) + "[" + ",".join(num(x) for x in v) + "];", mod, count=1)
    nuevo_mod = nuevo_mod.replace("(vLim = 5 % ficha)", f"(vLim = {num(pct)} % ficha)")
    nuevo_cli = re.sub(r"VLIM_DEG_S_DEFECTO = \([^)]*\)", "VLIM_DEG_S_DEFECTO = (" + ", ".join(f"{x:.1f}" for x in v) + ")", cli, count=1)
    if nuevo_mod == mod or nuevo_cli == cli:
        print("no se pudo aplicar el cambio (cambio el formato de los archivos?)")
        return 3
    if len(nuevo_mod) >= 4800:
        print(f"AVISO: el modulo mide {len(nuevo_mod)} caracteres (limite 4800)")
    open(os.path.join(salida, "VEVAS_RWS.mod"), "w").write(nuevo_mod)
    open(os.path.join(salida, "rws_cliente.py"), "w").write(nuevo_cli)
    d = "".join(difflib.unified_diff(mod.splitlines(1), nuevo_mod.splitlines(1), "VEVAS_RWS.mod (5 %)", "VEVAS_RWS.mod", n=0)) + \
        "".join(difflib.unified_diff(cli.splitlines(1), nuevo_cli.splitlines(1), "rws_cliente.py (5 %)", "rws_cliente.py", n=0))
    open(os.path.join(salida, "cambio.diff"), "w").write(d)
    print(f"vLim = {v} grados/s ({num(pct)} % de la ficha); modulo {len(nuevo_mod)} caracteres")
    print(d)
    print(f"Archivos en {salida}. NO se instalo nada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
