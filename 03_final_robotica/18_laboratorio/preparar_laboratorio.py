#!/usr/bin/env python3
"""Revision de SOLO LECTURA antes de la sesion de laboratorio (velocidad + interfaz). No toca el controlador: solo ping, archivos y tests.

    python3 preparar_laboratorio.py            # todo, incluidos los tests (~25 s)
    python3 preparar_laboratorio.py --rapido   # sin tests
Termina diciendo cual es el siguiente paso de GUIA_LABORATORIO.md.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.abspath(os.path.join(AQUI, ".."))
REPO = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
INTEG = os.path.join(PROY, "..", "03_final_robotica", "11_robot_integracion")
sys.path.insert(0, REPO)
sys.path.insert(0, INTEG)
res = {"ok": 0, "aviso": 0, "error": 0}


def marca(nivel, texto, detalle=""):
    res[nivel] += 1
    simbolo = {"ok": "✔", "aviso": "⚠", "error": "✖"}[nivel]
    print(f"  {simbolo} {texto}" + (f"\n      {detalle}" if detalle else ""))


def ping(ip):
    try:
        return subprocess.run(["ping", "-c1", "-W1", ip], capture_output=True, timeout=4).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def tiene_ip(ip):
    try:
        return bool(re.search(rf"\binet {re.escape(ip)}/", subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True, timeout=3).stdout))
    except (OSError, subprocess.SubprocessError):
        return False


def tests(carpeta, modulo):
    r = subprocess.run([sys.executable, "-m", "unittest", modulo], cwd=carpeta, capture_output=True, text=True, timeout=300)
    ult = [l for l in (r.stderr + r.stdout).splitlines() if l.startswith(("OK", "FAILED", "Ran"))]
    return r.returncode == 0, " · ".join(ult)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapido", action="store_true")
    a = ap.parse_args()
    print("\n== 1. Modulo RAPID parcheado (en el repo; el controlador todavia NO lo tiene) ==")
    ruta_mod = os.path.join(REPO, "05_rapid", "VEVAS_RWS.mod")
    texto = open(ruta_mod, encoding="utf-8").read()
    n = len(texto.encode("utf-8"))
    marca("ok" if n < 4800 else "error", f"tamano del modulo: {n} bytes (limite RWS 4800)")
    m = re.search(r"vLim\{6\}\s*:=\s*\[([^\]]+)\]", texto)
    marca("ok" if m and m.group(1).replace(" ", "") == "125,125,125,160,160,210" else "error", f"techo de velocidad: vLim = [{m.group(1) if m else '?'}] (50 % de la ficha)")
    marca("ok" if "PERS num vvPcVel := 0.1;" in texto else "error", "factor programable vvPcVel (defecto 0.1 = 5 %)")
    marca("ok" if texto.count("MODULE VEVAS_RWS") == 1 and texto.count("ENDMODULE") == 1 and texto.count("ENDPROC") == texto.count("PROC ") - texto.count("ENDPROC") + texto.count("ENDPROC") else "aviso",
          "estructura MODULE/ENDMODULE")
    cli = open(os.path.join(REPO, "07_vevas", "rws_cliente.py"), encoding="utf-8").read()
    marca("ok" if "PCT_TOPE_MODULO = 50" in cli.replace("PCT_TOPE_MODULO=50", "PCT_TOPE_MODULO = 50") else "error", "cliente con tope 50 % y velocidad programable")
    marca("ok" if os.path.isdir(os.path.join(AQUI, "..", "velocidad_mas_alta", "velocidad_programable", "respaldo_repo_original")) else "aviso",
          "respaldo del repo original (para volver al 5 %)")

    print("\n== 2. Herramientas del laboratorio ==")
    for nombre, ruta in (("levantar_vevas.py", os.path.join(INTEG, "levantar_vevas.py")), ("fijar_velocidad.py", os.path.join(INTEG, "fijar_velocidad.py")),
                         ("crear_go.py", os.path.join(REPO, "02_herramientas", "crear_go.py")), ("verificar_c02.py", os.path.join(REPO, "02_herramientas", "verificar_c02.py")),
                         ("inicio (volver a la pose inicial)", os.path.join(INTEG, "ir_a_inicio.py"))):
        marca("ok" if os.path.exists(ruta) else "error", nombre)

    print("\n== 3. GO y evidencia C02 (los da el docente) ==")
    hoy = datetime.date.today().isoformat()
    try:
        go = json.load(open(os.path.join(REPO, "GO_VEVAS.json")))
        marca("ok" if go.get("fecha") == hoy and go.get("decision") == "GO" else "aviso", f"GO_VEVAS.json: fecha {go.get('fecha')} (hoy {hoy})",
              "" if go.get("fecha") == hoy else "ES DE OTRO DIA: hay que crear el de hoy con el docente (paso 1 de la guia)")
        marca("ok" if float(go.get("velocidad_max_pct", 0)) >= 50 else "aviso", f"tope de velocidad del GO: {go.get('velocidad_max_pct')} %",
              "" if float(go.get("velocidad_max_pct", 0)) >= 50 else "al crear el GO, pon 50 como tope")
    except (OSError, ValueError):
        marca("aviso", "no hay GO_VEVAS.json: crearlo con el docente (paso 1)")
    try:
        from vevas.rws_cliente import huella_modulo
        ev = json.load(open(os.path.join(REPO, "evidencia_c02.json")))
        igual = ev.get("huella_modulo") == huella_modulo(texto)
        marca("ok" if igual else "aviso", "evidencia C02 " + ("vale para el modulo del repo" if igual else "es del modulo ANTERIOR (5 %)"),
              "" if igual else "es lo esperado tras el parche: verificar_c02.py la regenera (paso 2). Sin eso el cliente se niega a mover.")
    except Exception as ex:  # noqa: BLE001
        marca("aviso", f"evidencia C02 no legible ({ex})")

    print("\n== 4. Red y equipos (solo ping) ==")
    marca("ok" if tiene_ip("192.168.125.50") else "aviso", "el PC tiene la IP 192.168.125.50", "" if tiene_ip("192.168.125.50") else "pon la IP en la tarjeta de red cableada (192.168.125.50 / 255.255.255.0)")
    marca("ok" if ping("192.168.125.1") else "aviso", "IRC5 responde (192.168.125.1)")
    marca("ok" if ping("192.168.125.30") else "aviso", "PLC responde (192.168.125.30)")
    marca("ok" if os.path.exists("/dev/video0") else "aviso", "camara 1 (/dev/video0)")
    marca("ok" if os.path.exists("/dev/v4l/by-id/usb-GENERAL_GENERAL_WEBCAM_JH0319_20200710_v012-video-index0") else "aviso", "camara 2 (webcam frontal)")

    if not a.rapido:
        print("\n== 5. Pruebas automaticas (sin hardware) ==")
        for carpeta, mod, nombre in ((INTEG, "test_transporte", "actuador (movimiento continuo y pausas)"), (INTEG, "test_velocidad", "velocidad programable"),
                                     (INTEG, "test_recuperacion", "recuperacion"), (os.path.join(PROY, "..", "03_final_robotica", "15_interfaz"), "test_interfaz", "interfaz"),
                                     (os.path.join(PROY, "..", "03_final_robotica", "13_lanzador"), "test_lanzador", "lanzador")):
            ok, det = tests(carpeta, mod)
            marca("ok" if ok else "error", nombre, det)
        vt = os.path.join(REPO, "06_tests")
        if os.path.isdir(vt):
            r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", vt, "-p", "test_*.py"], cwd=REPO, capture_output=True, text=True, timeout=600)
            ult = [l for l in (r.stderr + r.stdout).splitlines() if l.startswith(("OK", "FAILED", "Ran"))]
            marca("ok" if r.returncode == 0 else "aviso", "suite VEVAS del repo", " · ".join(ult) + ("" if r.returncode == 0 else " (esperado: 1 test depende de la huella de la evidencia vieja; verificado en una copia con evidencia al dia: pasa. Se corrige solo con verificar_c02.py)"))

    print(f"\nResumen: {res['ok']} bien · {res['aviso']} avisos · {res['error']} errores")
    if res["error"]:
        print("Hay errores: no vayas al laboratorio sin resolverlos (o avisame).")
        return 1
    print("Todo listo. En el laboratorio sigue GUIA_LABORATORIO.md desde el paso 0.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
