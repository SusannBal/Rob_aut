#!/usr/bin/env python3
"""Ruta REGALO DEFINITIVA: vuelve a pose_inicial_regalo, va a recoger el regalo y se queda ahi (ruta_regalo.json, 17-dic).

Por defecto EN SECO: lee las juntas, muestra el plan y NO mueve nada. Con --real mueve, pidiendo confirmacion en cada fase:
  1. VOLVER a pose_inicial_regalo (pose inicial con J5 tal que la pinza queda ECHADA). Desde el regalo o el alzado:
     primero LEVANTA J3 a 0 con J5 sincronizado (la pinza no cambia de inclinacion), SUBE 150 mm en vertical y despues GIRA todo a la pose inicial
     manteniendo la pinza echada. Desde inicio_retraido: solo gira J5. Si ya esta ahi, no hace nada.
  2. LLEGAR al regalo: en juntas hasta 5 cm antes (sobre el eje de la pinza) y los ultimos 5 cm en recta, pinza ABIERTA.
  3. CERRAR la pinza (DO7 = 1).                       [se puede saltar con --sin-pinza]
  4. ALZAR: avanzar 5 cm hacia donde apunta la pinza manteniendo la altura de la punta (z = 237 mm).
  5. SE QUEDA AHI.   Solo volver a pose_inicial_regalo (con el regalo agarrado o no):  --volver
  DEJAR el regalo (desde pose_inicial_regalo):  --dejar   retrae J2/J3, gira J1, extiende hasta la pose de dejado
     (J5 sincronizado: pinza SIEMPRE horizontal), pregunta si ABRIR la pinza y se queda ahi. --volver regresa desde el dejado.

Seguridad: AUTO, motores ON y servidor VEVAS activo; GO de HOY; evidencia C02 ok; docente presente y mano en la seta.
Velocidad: la que este programada (recomendado 10 %:  python3 fijar_velocidad.py 10). La ruta NO esta probada en el robot real.
"""
import argparse
import json
import os
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import envio as ENV  # noqa: E402
import pinza as PZ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402
from vevas.rws_cliente import Cliente  # noqa: E402

TOL_CERCA_DEG = 3.0


def dist(a, b):
    return max(abs(float(x) - float(y)) for x, y in zip(a, b))


def plan_volver(q_ini, ruta, reposo):
    """Pasos para ir a pose_inicial_regalo desde q_ini, o (None, motivo) si no es seguro calcularlo.
    Reconoce cualquier punto de cualquier tramo de la secuencia (por ejemplo tras un PARAR a mitad de camino):
    los tramos que TERMINAN en pose_inicial_regalo se continuan; los que SALEN de ella se deshacen al reves."""
    pir = list(ruta["pose_inicial_regalo"])
    if dist(q_ini, pir) < 0.5:
        return [], "ya esta en pose_inicial_regalo"
    dj = ruta.get("dejado") or {}
    obj, alz = ruta["objetivo_ensenado"], ruta["pasos_alzar"]
    cands = []                                                  # (distancia, pasos, motivo)
    def hacia_adelante(tramo, nombre):                         # tramos que terminan en pir: seguir desde el punto k
        for k, q in enumerate(tramo):
            cands.append((dist(q_ini, q), list(tramo[k + 1:]) or [], f"continua {nombre} hasta pose_inicial_regalo"))
    def al_reves(tramo, nombre, inicio, cola=None):            # tramos que salen de `inicio`: deshacer
        for k, q in enumerate(tramo):
            vuelta = list(reversed(tramo[:k])) + [list(inicio)] + (cola or [])
            cands.append((dist(q_ini, q), vuelta, f"{nombre} al reves"))
    if dj:
        cands.append((dist(q_ini, dj["pose_dejado"]), dj["pasos_volver_desde_dejado"], "desde el dejado: la misma ruta al reves (pinza horizontal)"))
        hacia_adelante(dj["pasos_volver_desde_dejado"], "la vuelta del dejado")
        al_reves(dj["pasos_dejar"], "el dejado", pir)
    cands.append((dist(q_ini, alz[-1]), ruta["pasos_volver_desde_alzado"], "desde el alzado: levanta J3 (J5 sincronizado), sube 150 mm y gira a la pose inicial"))
    cands.append((dist(q_ini, obj), ruta["pasos_volver_desde_objetivo"], "desde el regalo: levanta J3 (J5 sincronizado), sube 150 mm y gira a la pose inicial"))
    hacia_adelante(ruta["pasos_volver_desde_alzado"], "la vuelta del alzado")
    hacia_adelante(ruta["pasos_volver_desde_objetivo"], "la vuelta del regalo")
    al_reves(alz, "el alzado", obj, list(ruta["pasos_volver_desde_objetivo"]))
    al_reves(ruta["pasos_llegar"], "la llegada", pir)
    cands.append((dist(q_ini, reposo), ruta["pasos_inicio_a_pose_inicial_regalo"], "desde inicio_retraido: gira J5"))
    hacia_adelante(ruta["pasos_inicio_a_pose_inicial_regalo"], "el giro de J5")
    d, pasos, motivo = min(cands, key=lambda c: c[0])
    if d < TOL_CERCA_DEG:
        return pasos, motivo
    if dist(q_ini, reposo) < 35.0:
        return P.trocear(q_ini, pir), "cerca de la pose inicial: directo"
    return None, ("el brazo no esta en ningun tramo de la secuencia regalo ni cerca de la pose inicial: llevarlo con 'inicio' "
                  "(ir_a_inicio.py) o a mano con el FlexPendant")


def enviar(c, pasos, nombre, cancelar):
    """UN recorrido continuo (zona z1 en los puntos intermedios, fine solo al final): el brazo no se detiene entre ordenes.
    Si el modulo RAPID no soporta zonas, cae a punto por punto."""
    if not pasos:
        return True
    t = time.monotonic()

    def progreso(tomados, n):
        print(f"   {nombre}: {tomados}/{n} puntos tomados", flush=True)
    ok, codigo, msg = ENV.enviar_recorrido(c, pasos, cancelar=cancelar, al_progreso=progreso)
    if ok:
        print(f"   {nombre}: {len(pasos)} puntos en un recorrido continuo ({time.monotonic() - t:.1f} s)")
        return True
    if "no soporta movimiento continuo" not in str(msg):
        print(f"   {nombre}: {msg}\nel robot no llego: SE DETIENE (revisar FlexPendant; la seta sigue a mano)")
        return False
    print("   (el modulo RAPID no soporta zonas: punto por punto)")
    for i, q in enumerate(pasos, 1):
        t = time.monotonic()
        ok, codigo, msg = ENV.enviar(c, q, cancelar=cancelar, eco=print)
        print(f"   {nombre} {i}/{len(pasos)}: ok={ok} codigo={codigo} ({time.monotonic() - t:.1f} s) {msg}")
        if not ok or codigo != 2:
            print("el robot no llego: SE DETIENE (revisar FlexPendant; la seta sigue a mano)")
            return False
    return True


def confirmar(txt):
    return input(f"\n{txt} (s/n): ").strip().lower() in ("s", "si", "sí")


def dejar(c, a, ruta, q_ini):
    """pose_inicial_regalo -> retraido -> giro J1 -> pose de dejado (pinza horizontal), abrir pinza con confirmacion."""
    dj = ruta["dejado"]
    if dist(q_ini, ruta["pose_inicial_regalo"]) >= TOL_CERCA_DEG:
        print("NO SE MUEVE: para dejar el regalo el brazo debe estar en pose_inicial_regalo (usar --volver primero)")
        return 2
    pasos = dj["pasos_dejar"]
    n1, n2, n3 = dj["ordenes_por_fase"]
    print(f"DEJAR: {len(pasos)} ordenes = {n1} retraer (J2 atras + J3 baja) + {n2} girar J1 a {dj['pose_dejado'][0]:.1f} + {n3} extender; "
          f"pinza horizontal todo el camino -> punta {dj['punta_dejado_mm']} mm")
    problemas, total = P.validar([("dejar", [("d", q) for q in pasos])], q_ini)
    print(f"tiempo estimado a la velocidad del modelo: ~{total:.0f} s")
    if problemas:
        print("PROBLEMAS (no se mueve):", *problemas, sep="\n  - ")
        return 2
    pz = PZ.PinzaDO(c, "mono", a.pinza, dry_run=not a.real)
    if not a.real:
        print("\n(EN SECO: no se movio nada. Para ejecutar: --dejar --real)")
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
    if not confirmar("Zona libre (lado izquierdo de la mesa, J1 gira 109 grados), mano en la seta, docente presente. ¿Llevar el regalo a la pose de DEJADO?"):
        return 1
    if not enviar(c, pasos, "dejar", threading.Event()):
        return 3
    if confirmar("En la pose de dejado. ¿ABRIR la pinza (soltar el regalo)?"):
        pz.abrir()
        print("pinza abierta")
    print("LISTO: se queda en la pose de dejado. Para volver: --volver --real")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--pinza", default="DO7")
    ap.add_argument("--sin-pinza", action="store_true", help="no cerrar la pinza (solo llegar y alzar)")
    ap.add_argument("--volver", action="store_true", help="solo volver a pose_inicial_regalo y quedarse ahi")
    ap.add_argument("--dejar", action="store_true", help="desde pose_inicial_regalo, llevar el regalo a la pose de dejado")
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    ruta = json.load(open(os.path.join(AQUI, "ruta_regalo.json"), encoding="utf-8"))
    reposo = json.load(open(os.path.join(AQUI, "poses_robot.json"), encoding="utf-8"))["poses"]["inicio_retraido"]
    llegar, alzar = ruta["pasos_llegar"], ruta["pasos_alzar"]
    c = Cliente(ip=a.ip)
    try:
        q_ini = [float(v) for v in c.joints_deg()]
        print("juntas ahora:", [round(v, 2) for v in q_ini])
        if a.dejar:
            return dejar(c, a, ruta, q_ini)
        volver, motivo = plan_volver(q_ini, ruta, reposo)
        if volver is None:
            print("NO SE MUEVE:", motivo)
            return 2
        print(f"1. VOLVER a pose_inicial_regalo {ruta['pose_inicial_regalo']}: {len(volver)} ordenes ({motivo})")
        if a.volver:
            llegar, alzar = [], []
        if not a.volver:
            print(f"2. LLEGAR al regalo: {len(llegar)} ordenes (juntas hasta 5 cm antes, ultimos 5 cm en recta)")
            print(f"3. CERRAR la pinza {a.pinza}" + (" (saltado: --sin-pinza)" if a.sin_pinza else ""))
            print(f"4. ALZAR: {len(alzar)} ordenes, avanza 5 cm hacia donde apunta la pinza a z constante -> punta {ruta['punta_alzado_mm']} mm")
            print("5. se queda ahi")
        problemas, total = P.validar([("volver", [("v", q) for q in volver]), ("llegar", [("l", q) for q in llegar])], q_ini)
        p2, t2 = P.validar([("alzar", [("a", q) for q in alzar])], llegar[-1]) if alzar else ([], 0.0)
        problemas += p2
        print(f"tiempo estimado de movimiento a la velocidad del modelo: ~{total + t2:.0f} s")
        if problemas:
            print("PROBLEMAS (no se mueve):", *problemas, sep="\n  - ")
            return 2
        pz = PZ.PinzaDO(c, "mono", a.pinza, dry_run=not a.real)
        try:
            cerrada = pz.estado() == 1
        except Exception as ex:  # noqa: BLE001
            print("no se pudo leer la pinza:", ex)
            cerrada = True
        print(f"pinza {a.pinza}: {'CERRADA' if cerrada else 'abierta'}")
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
        cancelar = threading.Event()
        if volver:
            if cerrada and not confirmar("La pinza esta CERRADA (lleva el regalo). ¿Volver con el regalo a pose_inicial_regalo?"):
                return 1
            if not confirmar("Zona libre, mano en la seta, docente presente." + (" OJO: al levantar J3 la punta sale ~16 cm mas hacia afuera "
                             "de la mesa y sube." if "levanta J3" in motivo else "") + " ¿1. VOLVER a pose_inicial_regalo?"):
                return 1
            if not enviar(c, volver, "volver", cancelar):
                return 3
        if a.volver:
            print("LISTO: en pose_inicial_regalo (pinza " + ("CERRADA" if cerrada else "abierta") + ")")
            return 0
        if not confirmar("¿2. LLEGAR al regalo (pinza abierta)?"):
            return 1
        if cerrada:
            pz.abrir()
        if not enviar(c, llegar, "llegar", cancelar):
            return 3
        if not a.sin_pinza:
            if not confirmar("Pinza alrededor del regalo. ¿3. CERRAR la pinza?"):
                print("se queda en la pose del regalo con la pinza abierta")
                return 0
            pz.cerrar()
            time.sleep(1.0)
        if not confirmar("¿4. ALZAR (avanzar 5 cm a la misma altura)?"):
            print("se queda en la pose del regalo")
            return 0
        if not enviar(c, alzar, "alzar", cancelar):
            return 3
        qf = [float(v) for v in c.joints_deg()]
        print("LISTO: se queda en el alzado. juntas:", [round(v, 2) for v in qf])
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
