#!/usr/bin/env python3
"""Levanta el SERVIDOR VEVAS en el IRC5 (NO mueve el brazo): instala VEVAS_RWS.mod si falta, pone el PP en VevasServidor y arranca RAPID.

Pasos (los mismos que hace verificar_c02.py antes de sus movimientos, pero SIN ningun movimiento):
  1. exige: controlador en AUTO, GO de HOY, evidencia_c02.json ok (el modulo instalado debe coincidir con el verificado)
  2. pide confirmacion 's' en esta terminal
  3. motores OFF unos segundos (solo para escribir el modulo), instala VEVAS_RWS.mod, motores ON, PP -> VEVAS_RWS/VevasServidor, Start
  4. el FlexPendant pregunta «Aceptar objetivos enviados por la PC?»: pulsar «Iniciar» (hay 30 s)
Despues: el servidor espera ordenes; las poses se mandan con los scripts (inicio, prueba_*, servidor transporte-real).
"""
import argparse
import json
import os
import sys

REPO = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
sys.path.insert(0, AQUI)
import prueba_sobre_caja as P  # noqa: E402
from vevas.rws_cliente import Cliente, Falla  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    a = ap.parse_args()
    c = Cliente(ip=a.ip)
    try:
        e = c.leer_estado(con_juntas=False)
        print(f"Controlador: modo {e['opmode']}, motores {e['ctrlstate']}, RAPID {e['exec']}, PP {e['pp_modulo']}/{e['pp_rutina']}, "
              f"VEVAS_RWS cargado: {e['modulo_vevas']}")
        if e["opmode"] != "AUTO":
            print("El controlador debe estar en AUTO.")
            return 2
        if e["exec"] == "running":
            print("RAPID ya esta corriendo; si es VevasServidor no hace falta nada.")
            return 0
        try:
            ev = json.load(open(P.EVIDENCIA))
        except (OSError, ValueError):
            ev = {}
        if not ev.get("ok"):
            print("evidencia_c02.json no aprobada.")
            return 2
        if P.go_de_hoy():
            print("GO:", P.go_de_hoy())
            return 2
        r = input("\nSe va a (1) apagar motores unos segundos, (2) instalar VEVAS_RWS.mod si falta, (3) encender motores, (4) poner el PP en "
                  "VevasServidor y arrancar RAPID. El brazo NO se mueve. Ten el FlexPendant a la vista: tendras 30 s para pulsar «Iniciar». "
                  "¿Continuar? (s/n): ").strip().lower()
        if r not in ("s", "si", "sí"):
            print("cancelado, no se toco nada")
            return 1
        ruta = os.path.join(REPO, "05_rapid", "VEVAS_RWS.mod")
        print("instalando modulo:", c.instalar_modulo(ruta, eco=print))
        print(">>> Si el FlexPendant pregunta «Aceptar objetivos enviados por la PC?», pulsa «Iniciar» (30 s).")
        c.preparar_y_arrancar(eco=print)
        activo = c.esperar_servidor(timeout=45)
        e = c.leer_estado(con_juntas=False)
        print(f"\nServidor VEVAS activo: {activo} | RAPID {e['exec']}, PP {e['pp_modulo']}/{e['pp_rutina']}, motores {e['ctrlstate']}")
        if not activo:
            print("NO esta activo: revisa el FlexPendant (¿pulsaste «Iniciar» a tiempo?) o repite este script.")
            return 3
        return 0
    except Falla as ex:
        print("ERROR:", ex)
        return 3
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
