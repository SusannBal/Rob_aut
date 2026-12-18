#!/usr/bin/env python3
"""Aplica (o revierte) el PARCHE «VELOCIDAD PROGRAMABLE» en el repo de VEVAS. NO toca el controlador ni el brazo.

  python3 aplicar_parche.py --estado      muestra el tope/valor del modulo del repo y si el parche esta aplicado
  python3 aplicar_parche.py               aplica: respalda los archivos originales (una sola vez) y copia los parcheados
  python3 aplicar_parche.py --revertir    deja el repo como estaba (5 %)

Que cambia: el modulo VEVAS_RWS.mod pasa a tener un TOPE de 50 % de la ficha y un factor vvPcVel (0.1..1) que fija la PC (el RAPID lo recorta, asi que la PC solo
puede BAJAR la velocidad); sin escribir nada el brazo sigue al 5 %. El cliente (rws_cliente.py) puede escribir vvPcVel con fijar_velocidad_pct().
ATENCION: tras aplicar, el modulo del repo ya NO coincide con el instalado en el IRC5 ni con evidencia_c02.json: los scripts que mueven el brazo se negaran
hasta REINSTALAR el modulo (levantar_vevas.py) y REPETIR C02 (verificar_c02.py) con el docente. Ver INSTRUCCIONES.md.
"""
import os
import re
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
ARCHIVOS = ["05_rapid/VEVAS_RWS.mod", "07_vevas/rws_cliente.py", "07_vevas/backend_rws.py", "06_tests/mock_rws.py", "06_tests/test_c02.py", "06_tests/test_velocidad_programable.py"]
RESPALDO = os.path.join(AQUI, "respaldo_repo_original")


def estado():
    t = open(os.path.join(REPO, ARCHIVOS[0]), encoding="utf-8").read()
    vl = re.search(r"vLim\{6\} := (\[[^\]]*\])", t)
    print("vLim del modulo del repo:", vl.group(1) if vl else "?", "| factor vvPcVel:", "SI (parche aplicado)" if "vvPcVel" in t else "no (modulo antiguo, 5 %)")
    print("respaldo de originales:", "existe" if os.path.isdir(RESPALDO) else "no hay")


def aplicar():
    os.makedirs(RESPALDO, exist_ok=True)
    for rel in ARCHIVOS:
        destino, copia = os.path.join(REPO, rel), os.path.join(RESPALDO, rel)
        os.makedirs(os.path.dirname(copia), exist_ok=True)
        if os.path.exists(destino) and not os.path.exists(copia):        # el respaldo del ORIGINAL se hace una sola vez
            shutil.copy2(destino, copia)
        shutil.copy2(os.path.join(AQUI, "archivos", rel), destino)
    print("parche aplicado al repo.")
    estado()
    print("\nSIGUIENTE (con el docente, brazo en AUTO, zona libre, seta a mano):\n  1) crear el GO de hoy (tope 50 %): python3 02_herramientas/crear_go.py --reemplazar\n"
          "  2) reinstalar el modulo: python3 <proyecto_cajas>/11_robot_integracion/levantar_vevas.py\n  3) velocidad al maximo para la prueba: python3 <proyecto_cajas>/11_robot_integracion/fijar_velocidad.py 50\n"
          "  4) repetir C02: python3 02_herramientas/verificar_c02.py\n  5) programar la velocidad adecuada: python3 fijar_velocidad.py 20   (o servidor_pc.py ... --velocidad 20)")


def revertir():
    if not os.path.isdir(RESPALDO):
        print("no hay respaldo de originales: nada que revertir")
        return 1
    for rel in ARCHIVOS:
        copia, destino = os.path.join(RESPALDO, rel), os.path.join(REPO, rel)
        if os.path.exists(copia):
            shutil.copy2(copia, destino)
        elif os.path.exists(destino):                                    # archivo que no existia antes (la prueba nueva)
            os.remove(destino)
    print("repo revertido al 5 %. Si ya habias instalado el modulo nuevo, reinstala el antiguo con levantar_vevas.py.")
    estado()
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--estado"]:
        estado()
    elif a == ["--revertir"]:
        sys.exit(revertir())
    elif not a:
        aplicar()
    else:
        print(__doc__)
        sys.exit(2)
