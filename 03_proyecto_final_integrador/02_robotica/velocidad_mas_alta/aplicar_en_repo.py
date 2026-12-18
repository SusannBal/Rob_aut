#!/usr/bin/env python3
"""Aplica (o revierte) el tope de velocidad en el REPO de VEVAS. NO toca el controlador ni el brazo.

  python3 aplicar_en_repo.py 35            copia modificados_35pct/ al repo (antes guarda respaldo del actual en respaldo_repo/)
  python3 aplicar_en_repo.py --revertir    deja el repo como estaba en originales_5pct/ (5 %)
  python3 aplicar_en_repo.py --estado      muestra el vLim que tiene hoy el repo

ATENCION: tras aplicar, el modulo del repo ya NO coincide con el instalado en el IRC5 ni con evidencia_c02.json: los scripts que mueven el brazo
(inicio, servidor, pruebas) se negaran hasta instalar el modulo (levantar_vevas.py) y repetir C02 (verificar_c02.py) con el docente.
"""
import os
import re
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
DESTINOS = {"VEVAS_RWS.mod": os.path.join(REPO, "05_rapid", "VEVAS_RWS.mod"), "rws_cliente.py": os.path.join(REPO, "07_vevas", "rws_cliente.py")}


def vlim_actual():
    t = open(DESTINOS["VEVAS_RWS.mod"], encoding="utf-8").read()
    m = re.search(r"vLim\{6\} := (\[[^\]]*\])", t)
    return m.group(1) if m else "?"


def copiar(origen):
    for nombre, destino in DESTINOS.items():
        shutil.copy2(os.path.join(origen, nombre), destino)


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    a = sys.argv[1]
    if a == "--estado":
        print("vLim del repo:", vlim_actual())
        return 0
    if a == "--revertir":
        copiar(os.path.join(AQUI, "originales_5pct"))
        print("repo revertido al 5 %: vLim =", vlim_actual(), "\nReinstala el modulo (levantar_vevas.py) si ya habias instalado el nuevo.")
        return 0
    origen = os.path.join(AQUI, f"modificados_{float(a):g}pct")
    if not os.path.isdir(origen):
        print(f"no existe {origen}: corre primero  python3 preparar_velocidad.py {a}")
        return 2
    resp = os.path.join(AQUI, "respaldo_repo")
    os.makedirs(resp, exist_ok=True)
    for nombre, destino in DESTINOS.items():
        shutil.copy2(destino, os.path.join(resp, nombre))
    copiar(origen)
    print(f"repo actualizado: vLim = {vlim_actual()}  (respaldo del anterior en {resp})")
    print("SIGUIENTE (con el docente, brazo en AUTO, zona libre, seta a mano):\n  1) python3 11_robot_integracion/levantar_vevas.py\n  2) python3 02_herramientas/verificar_c02.py   (en el repo VEVAS)\n  Para volver atras: python3 aplicar_en_repo.py --revertir")
    return 0


if __name__ == "__main__":
    sys.exit(main())
