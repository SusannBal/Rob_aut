#!/usr/bin/env python3
"""Prueba SOLO LECTURA del S7-1200 con Snap7. No escribe nada.

Uso:  .venv/bin/python probar_plc.py [--ip 192.168.1.33] [--rack 0] [--slot 1]

Si falla la conexión con 'CLI : Job pending' o 'Function not available':
 - En TIA Portal, propiedades de la CPU > Protección y seguridad > Mecanismos de
   conexión: activar 'Permitir acceso vía comunicación PUT/GET del interlocutor remoto'.
 - Los bloques de datos a leer deben ser NO optimizados (acceso estándar).
Habilitar PUT/GET es un cambio de configuración del PLC: hacerlo con permiso del docente.
"""
import argparse
import sys

import snap7


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ip", default="192.168.1.33")
    p.add_argument("--rack", type=int, default=0)
    p.add_argument("--slot", type=int, default=1)
    a = p.parse_args()
    c = snap7.Client()
    try:
        c.connect(a.ip, a.rack, a.slot)
    except Exception as e:
        print(f"NO conecta con {a.ip} rack {a.rack} slot {a.slot}: {e}")
        return 1
    try:
        print("Conectado:", c.get_connected())
        try:
            info = c.get_cpu_info()
            print("CPU:", getattr(info, "ModuleTypeName", info))
        except Exception as e:
            print("get_cpu_info:", e)
        try:
            print("Estado CPU:", c.get_cpu_state())
        except Exception as e:
            print("get_cpu_state:", e)
        # Lectura de la imagen de entradas (I0.0-I0.7) y salidas (Q0.0-Q0.5): solo lectura
        try:
            ent = c.read_area(snap7.Area.PE, 0, 0, 1)
            sal = c.read_area(snap7.Area.PA, 0, 0, 1)
            print(f"Entradas IB0 = {ent[0]:08b}  (I0.7..I0.0)")
            print(f"Salidas  QB0 = {sal[0]:08b}  (Q0.7..Q0.0)")
        except Exception as e:
            print("Lectura de E/S falló (¿PUT/GET desactivado?):", e)
    finally:
        c.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
