#!/usr/bin/env python3
"""Prueba del brazo REAL: AGARRAR la caja, LLEVARLA a otro lugar y SOLTARLA (primer transporte, con la pinza real).

Secuencia (cada etapa pide confirmacion 's'; con 'n' se detiene donde esta y avisa si la pinza esta cerrada):
  1  ir al hover (10 mm sobre la tapa)
  2  bajar 50 mm en vertical (TOPE por el piston)
  3  CERRAR la pinza (DO7) y sostener 2 s
  4  [pregunta para LEVANTAR] subir con la caja (+25 mm), ir a la POSE CERO (J1=J2=J3=J4=J6=0, J5 igual al del agarre),
     girar J1 +30 grados (alli estara la caja de destino) y BAJAR 100 mm en vertical
  5  [pregunta para SOLTAR] ABRIR la pinza
  6  subir 100 mm sin la caja, girar J1 de vuelta, ir al reposo inicial

Con J5 igual al del agarre (J2+J3 = 0 en el agarre), la pose cero conserva la MISMA inclinacion de la herramienta: la caja no se inclina.
Por defecto es EN SECO. Con --real mueve el brazo y escribe la salida DO de la pinza.
Condiciones: AUTO + motores ON + servidor VEVAS + C02 de hoy; zona libre (incluido el camino hacia la base y el destino),
mano en el paro de emergencia, docente presente. La caja en la zona de lectura y --giro con el valor de la camara.
"""
import argparse
import json
import math
import os
import sys
import threading
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ajustar_camara_robot as AJ  # noqa: E402
import centrado as CT  # noqa: E402
import envio as ENV  # noqa: E402
import giro_caja as GC  # noqa: E402
import pinza as PZ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402

LARGO_CAJA_BAJO_PUNTA_MM = 64     # 89 mm de caja - 25 mm bajo la tapa donde agarra la pinza
BANDA_Z = 284.0

def construir(q_ini, sobre, q_reposo, giro_j1, bajar_final, subir_mm=10.0, bajar_mm=50.0, levantar_mm=25.0, sostener_s=2.0, poses_ens=None, sobre_alto=None):
    hover = P.bajar_vertical(sobre, -subir_mm)
    abajo = P.bajar_vertical(hover, bajar_mm)
    # al levantar se sale hacia la pose enseñada (sin centrado): con el brazo estirado no cabe subir 25 mm en vertical desde un hover desplazado
    alto = P.bajar_vertical(P.bajar_vertical(sobre_alto, -subir_mm), -levantar_mm) if sobre_alto else P.bajar_vertical(hover, -levantar_mm)
    cero = [0.0, 0.0, 0.0, 0.0, abajo[4], 0.0]                 # J5 igual al del agarre
    cero_rot = list(cero)
    cero_rot[0] = giro_j1
    final = P.bajar_vertical(cero_rot, bajar_final)
    ens = [poses_ens.get(k) for k in ("cero_alto", "sobre_destino", "soltar_caja")] if poses_ens else [None]
    if all(t is not None for t in ens):                       # destino ENSEÑADO a mano
        ca, sd, sc = ens
        E = [
            ("1 subir un poco (cero_alto) y ir al HOVER (10 mm sobre la tapa)",
             [("subir un poco", q) for q in P.trocear(q_ini, ca)] + [("al hover", q) for q in P.trocear(ca, hover)]),
            ("2 bajar 50 mm en vertical", [("bajada vertical", abajo)]),
            ("3 CERRAR la pinza y sostener %.0f s" % sostener_s, [("cerrar pinza", "CERRAR"), ("sostener", ("PAUSA", sostener_s))]),
            ("4 LEVANTAR con la caja y llevarla al DESTINO ENSEÑADO (cero_alto -> sobre_destino -> soltar_caja)",
             [("subir con la caja", alto)] + [("hacia cero_alto", q) for q in P.trocear(alto, ca)]
             + [("hacia sobre_destino", q) for q in P.trocear(ca, sd)] + [("bajar al destino", q) for q in P.trocear(sd, sc)]
             + [("esperar 2 s", ("PAUSA", 2.0))]),
            ("5 SOLTAR: ABRIR la pinza", [("abrir pinza", "ABRIR"), ("retirar manos / caja", ("PAUSA", 5.0))]),
            ("6 subir sin la caja y volver al reposo inicial",
             [("a sobre_destino", q) for q in P.trocear(sc, sd)] + [("a cero_alto", q) for q in P.trocear(sd, ca)]
             + [("al reposo inicial", q) for q in P.trocear(ca, q_reposo)]),
        ]
        return E, dict(hover=hover, abajo=abajo, alto=alto, cero_alto=ca, sobre_destino=sd, soltar_caja=sc, cero=cero, cero_rot=cero_rot, final=sc)
    E = [
        ("1 ir al hover (10 mm sobre la tapa)", [("al hover", q) for q in P.trocear(q_ini, hover)]),
        ("2 bajar 50 mm en vertical", [("bajada vertical", abajo)]),
        ("3 CERRAR la pinza y sostener %.0f s" % sostener_s, [("cerrar pinza", "CERRAR"), ("sostener", ("PAUSA", sostener_s))]),
        ("4 LEVANTAR con la caja, ir a la POSE CERO (J5 igual), girar J1 %+.0f y BAJAR %.0f mm" % (giro_j1, bajar_final),
         [("subir con la caja", alto)] + [("a la pose cero", q) for q in P.trocear(alto, cero)]
         + [("girar J1 %+.0f" % giro_j1, q) for q in P.trocear(cero, cero_rot)] + [("bajar %.0f mm" % bajar_final, final)]),
        ("5 SOLTAR: ABRIR la pinza", [("abrir pinza", "ABRIR")]),
        ("6 subir sin la caja y volver al reposo inicial",
         [("subir %.0f mm" % bajar_final, cero_rot)] + [("girar J1 de vuelta", q) for q in P.trocear(cero_rot, cero)]
         + [("al reposo inicial", q) for q in P.trocear(cero, q_reposo)]),
    ]
    return E, dict(hover=hover, abajo=abajo, alto=alto, cero=cero, cero_rot=cero_rot, final=final)


def revisar_camino(E, q_ini):
    """Altura de la punta y del fondo de la caja a lo largo de las etapas con la caja agarrada (4)."""
    prev, filas = list(q_ini), []
    llevando = False
    for nombre, pasos in E:
        for desc, q in pasos:
            if isinstance(q, str):
                llevando = (q == "CERRAR") or (llevando and q != "ABRIR")
                continue
            if isinstance(q, tuple):
                continue
            for s in np.linspace(0, 1, 13)[1:]:
                qq = np.array(prev) + (np.array(q) - np.array(prev)) * s
                tp = AJ.punta(list(qq), 170)
                if llevando:
                    filas.append((desc, float(tp[2] - LARGO_CAJA_BAJO_PUNTA_MM), float(tp[0]), float(tp[1])))
            prev = q
    return filas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--giro", type=float, default=None, help="giro de la caja (camara); OBLIGATORIO con --real")
    ap.add_argument("--centro", default=None, metavar="PX,PY",
                    help="centro del punto de la caja en la camara (ej. 314,244): desplaza el hover para centrar la pinza sobre la caja")
    ap.add_argument("--pinza", default="DO7")
    ap.add_argument("--energizada-abre", action="store_true")
    ap.add_argument("--girar-j1", type=float, default=30.0, help="giro de la base en la pose cero (positivo = el lado del destino antiguo 'soltar')")
    ap.add_argument("--bajar-final-mm", type=float, default=100.0)
    ap.add_argument("--solo-volver", action="store_true",
                    help="el brazo ya esta en el destino con la pinza ABIERTA: ejecuta solo la etapa 6 (subir, girar de vuelta, reposo)")
    ap.add_argument("--permisos", choices=["solo-bajar", "todos"], default="solo-bajar",
                    help="solo-bajar (por defecto): UN permiso, antes de bajar 35 mm; despues agarra, levanta, lleva, suelta y vuelve solo. "
                         "todos: pregunta en cada etapa (y LIBRE antes de volver)")
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    if a.real and a.giro is None:
        print("Con --real indica --giro (0 si la caja esta recta).")
        return 2
    if not 0 < a.bajar_final_mm <= 150 or abs(a.girar_j1) > 60:
        print("rango: --bajar-final-mm 0..150 y --girar-j1 -60..60")
        return 2
    poses = json.load(open(os.path.join(AQUI, "poses_robot.json")))["poses"]
    sobre_ref = None
    sobre, q_reposo = list(poses["sobre_lectura"]), poses["inicio_retraido"]
    if a.centro:
        try:
            cpx = [float(v) for v in a.centro.split(",")]
            assert len(cpx) == 2
        except (ValueError, AssertionError):
            print("--centro PX,PY (ej. 314,244)")
            return 2
        dx, dy = CT.desplazamiento_mm(cpx)
        print(f"CENTRADO POR CAMARA: caja en pixel ({cpx[0]:.0f},{cpx[1]:.0f}) vs referencia ({CT.CENTRO_REF_PX[0]:.0f},{CT.CENTRO_REF_PX[1]:.0f}) "
              f"-> hover desplazado dx={dx:+.1f} mm, dy={dy:+.1f} mm (base)")
        if math.hypot(dx, dy) > CT.CENTRAR_MAX_MM:
            print(f"Desplazamiento mayor que {CT.CENTRAR_MAX_MM:.0f} mm: no se acepta (revisar la lectura o reponer la caja).")
            return 2
        sobre_ref = list(sobre)
        sobre = CT.mover_xy(sobre, dx, dy)
    if a.giro is not None:
        j6, ok = GC.j6_para(a.giro, sobre[5])
        if not ok and abs(GC.normalizar(a.giro)) > 3:
            print("Sin calibracion valida del giro de J6 para esa caja.")
            return 2
        if ok:
            sobre[5] = j6
            if sobre_ref:
                sobre_ref[5] = j6
    c = Cliente(ip=a.ip)
    try:
        q_ini = [float(v) for v in c.joints_deg()]
        E, pz = construir(q_ini, sobre, q_reposo, a.girar_j1, a.bajar_final_mm, poses_ens=poses, sobre_alto=sobre_ref)
        if a.solo_volver:
            dif = max(abs(x - y) for x, y in zip(q_ini, pz["final"]))
            if dif > 3.0:
                print(f"--solo-volver: el brazo no esta en la pose de destino (diferencia {dif:.1f} grados)")
                return 2
            E = [E[5]]
        problemas, total = P.validar(E, q_ini)
        print("juntas ahora:", [round(v, 2) for v in q_ini])
        for k, q in pz.items():
            tp = AJ.punta(q, 170)
            print(f"  {k:9s} J={[round(v, 1) for v in q]}  punta=({tp[0]:.0f},{tp[1]:.0f},{tp[2]:.0f}) mm")
        n = 0
        for nombre, pasos in E:
            print(f"\n[{nombre}]")
            for desc, q in pasos:
                n += 1
                if isinstance(q, str):
                    print(f"   orden {n}: {desc:22s} PINZA {q} ({a.pinza})")
                elif isinstance(q, tuple):
                    print(f"   orden {n}: {desc:22s} espera {q[1]:.0f} s")
                else:
                    print(f"   orden {n}: {desc:22s} J={[round(v, 1) for v in q]}")
        filas = revisar_camino(E, q_ini)
        if filas:
            peor = min(filas, key=lambda f: f[1])
            print(f"\nCON LA CAJA: el fondo de la caja baja como minimo a z = {peor[1]:.0f} mm ({peor[1] - BANDA_Z:+.0f} mm respecto a la banda) en '{peor[0]}' "
                  f"(punta XY=({peor[2]:.0f},{peor[3]:.0f}))")
            if peor[1] < BANDA_Z + 15 and "bajar" not in peor[0] and "bajada" not in peor[0]:
                problemas.append(f"el fondo de la caja pasa a menos de 15 mm de la altura de la banda en '{peor[0]}'")
        print(f"\n{n} ordenes, tiempo estimado ~{total:.0f} s a la velocidad de C02 (5 %)")
        if problemas:
            print("PROBLEMAS (no se mueve):", *problemas, sep="\n  - ")
            return 2
        print("validacion: limites de juntas OK y ningun paso rechazado por el cliente")
        if not a.real:
            print("\n(EN SECO: no se movio nada. Para ejecutar: --real)")
            return 0
        try:
            ev = json.load(open(P.EVIDENCIA))
        except (OSError, ValueError):
            ev = {}
        if not ev.get("ok"):
            print("evidencia_c02.json no aprobada: primero C02.")
            return 2
        if P.go_de_hoy():
            print("GO:", P.go_de_hoy())
            return 2
        pzo = PZ.PinzaDO(c, "mono", a.pinza, dry_run=False, energizada_cierra=not a.energizada_abre)
        pp = pzo.comprobar()
        if pp or pzo.estado() != 0:
            print("PINZA: " + "; ".join(pp or [f"{a.pinza} ya esta en 1"]))
            return 2
        pzo.abrir()
        cancelar = threading.Event()
        cerrada = (1 if not a.energizada_abre else 0)
        lado = "ANTIHORARIO" if a.girar_j1 > 0 else "HORARIO"
        for nombre, pasos in E:
            etapa = nombre[0]
            if a.permisos == "solo-bajar":
                if etapa == "2":
                    print(f"\n>>> El brazo esta en el HOVER (10 mm sobre la tapa). Mira que la pinza este centrada y con los dedos paralelos a la caja.")
                    r = input("UNICO PERMISO: ¿esta bien? Si contestas s, el brazo BAJA 50 mm, CIERRA la pinza, LEVANTA la caja a una altura segura, "
                              "la LLEVA a la caja de destino (J1 hacia el lado enseñado), espera 2 s, SUELTA y VUELVE a la pose inicial, todo solo "
                              "(seta a mano). (s/n): ").strip().lower()
                else:
                    r = "s"
                    print(f"\n[{nombre}] (automatico)")
            elif etapa == "4":
                print(f"\n>>> El brazo va a llevar la caja al destino enseñado. Confirma que ese lado y esa zona estan libres.")
                r = input(f"ETAPA [{nombre}]. ¿LEVANTAR la caja y llevarla? Zona libre, mano en la seta, docente presente. (s/n): ").strip().lower()
            elif etapa == "5":
                r = input(f"\nETAPA [{nombre}]. La pinza se ABRIRA y la caja se suelta. Mano del paro de emergencia lista. ¿SOLTAR? (s/n): ").strip().lower()
            elif etapa == "6":
                r = input(f"\nETAPA [{nombre}]. El brazo se va a MOVER. NADIE debe tener manos ni cuerpo dentro del alcance. Escribe LIBRE si ya estan fuera: ").strip()
                r = "s" if r.strip().upper() == "LIBRE" else "n"
            else:
                r = input(f"\nETAPA [{nombre}]. Caja puesta, zona libre, mano en la seta, docente presente. ¿Ejecutar? (s/n): ").strip().lower()
            if r not in ("s", "si", "sí"):
                print("detenido por el operador; el brazo queda donde esta")
                if pzo.estado() == cerrada:
                    print(f"OJO: LA PINZA ESTA CERRADA ({a.pinza}); no se abre sola. Para abrirla: python3 pinza_probar.py --senal {a.pinza}")
                return 1
            for desc, q in pasos:
                t = time.monotonic()
                if isinstance(q, str):
                    (pzo.cerrar if q == "CERRAR" else pzo.abrir)()
                    print(f"   {desc}: pinza {a.pinza} = {pzo.estado()} ({time.monotonic() - t:.1f} s)")
                    continue
                if isinstance(q, tuple):
                    for resto in range(int(q[1]), 0, -1):
                        print(f"   {desc}: {resto} s" + ("  <<< retiren manos y caja: el brazo se movera despues" if "retirar" in desc else ""), flush=True)
                        time.sleep(1.0)
                    continue
                ok, codigo, msg = ENV.enviar(c, q, cancelar=cancelar, eco=print)
                print(f"   {desc}: ok={ok} codigo={codigo} ({time.monotonic() - t:.1f} s) {msg}")
                if not ok or codigo != 2:
                    print("el robot no llego: SE DETIENE todo (revisar FlexPendant; la seta sigue a mano)")
                    if pzo.estado() == cerrada:
                        print(f"OJO: LA PINZA ESTA CERRADA ({a.pinza}); no se abre sola para no soltar la caja en el aire.")
                    return 3
                time.sleep(0.3)
        qf = [float(v) for v in c.joints_deg()]
        print("\njuntas al final:", [round(v, 2) for v in qf])
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
