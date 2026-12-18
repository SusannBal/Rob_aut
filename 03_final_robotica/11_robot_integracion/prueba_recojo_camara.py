#!/usr/bin/env python3
"""Prueba SOLO del recojo, con la camara 1: lee la caja, y si es NEGRA y alcanzable hace
   inicio -> hover (+10 mm sobre la caja, centrado por la camara) -> espera 3 s -> baja 50 mm -> espera 2 s -> sube al hover -> vuelve a la pose inicial.
SIN pinza (no se abre ni se cierra nada) y SIN transporte. Por defecto EN SECO: lee la camara y muestra el plan, sin mover el brazo.

  python3 prueba_recojo_camara.py            # en seco: camara + plan
  python3 prueba_recojo_camara.py --real     # mueve el brazo REAL (una confirmacion con 's')
Con --real: servidor/lanzador DETENIDOS (una sola sesion RWS y la camara libre), brazo en la pose inicial, AUTO con servidor VEVAS activo,
docente presente, zona libre y mano en la seta. La caja negra sobre la posicion de lectura (centro ~ (341,243) en la camara).
"""
import argparse
import os
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "..", "04_final_vision", "05_vision"))
import actuador_sobre_caja as ASC  # noqa: E402
import ajustar_camara_robot as AJ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402


def leer_camara(segundos=2.5, intentos=3):
    from clasificador_camara import ClasificadorCamara
    cam = ClasificadorCamara(verbose=False, nombre="prueba")
    try:
        time.sleep(segundos)
        for _ in range(intentos):
            r = cam.clasificar()
            info = dict(cam.ultima_info or {})
            if r in ("negro", "blanco"):
                break
            time.sleep(0.7)
        return r, cam.ultimo_angulo(), info, cam.fps, cam.ms_cuadro
    finally:
        cam.cerrar()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--solo-hover", action="store_true", help="va al hover, espera y VUELVE sin bajar: sirve para ver si la pinza queda sobre el punto blanco")
    ap.add_argument("--bajar-mm", type=float, default=50.0, help="bajada bajo el hover (mm); el tope del sistema es 50")
    ap.add_argument("--espera-hover", type=float, default=3.0)
    ap.add_argument("--espera-abajo", type=float, default=2.0)
    a = ap.parse_args()

    print("Leyendo la camara 1 (unos 3 s)…")
    color, giro, info, fps, ms = leer_camara()
    centro = info.get("centro_px")
    print(f"  camara: {color.upper()} | giro={giro} | centro={centro} | {fps:.1f} cuadros/s, {ms:.0f} ms/cuadro")
    print(f"  detalle: {info.get('detalle', '')[:150]}")
    if color != "negro":
        print("NO es una caja NEGRA reconocida con claridad: no se mueve nada.")
        return 2
    poses = ASC.cargar_poses()
    cli = None
    if a.real:
        sys.path.insert(0, P.REPO)
        from vevas.rws_cliente import Cliente
        cli = Cliente(ip=a.ip)
    act = ASC.ActuadorTransporte(cli, poses, dry_run=not a.real, pinza=None)
    if not 5 <= a.bajar_mm <= 50:
        raise SystemExit("--bajar-mm debe estar entre 5 y 50")
    act.bajar_mm = a.bajar_mm
    act.espera_hover_s = a.espera_hover
    ok, motivo = act.plan_viable(giro, tuple(centro) if centro else None)
    if not ok:
        print(f"La caja NO es alcanzable / el plan no es valido: {motivo}\n  -> acomoda la caja cerca del centro de lectura (341,243) y repite. No se mueve nada.")
        return 3
    try:
        tramos, problemas, total, j6 = act._puntos(giro, tuple(centro))
    except ValueError as ex:
        print("No se pudo calcular el plan:", ex)
        return 3
    hover, abajo = tramos["A"][-1], tramos["B"][0]
    z = lambda q: AJ.punta(list(q), 170.0)[2]  # noqa: E731
    print(f"\nPLAN: desplazamiento por la camara dx={act.desplazamiento_mm[0]:+.1f} mm dy={act.desplazamiento_mm[1]:+.1f} mm | J6={j6:.1f}")
    print(f"  hover  J={[round(v, 1) for v in hover]}  altura de la punta {z(hover):.0f} mm")
    print(f"  abajo  J={[round(v, 1) for v in abajo]}  altura de la punta {z(abajo):.0f} mm  ({a.bajar_mm:g} mm mas abajo)")
    print(f"  ordenes al hover: {len(tramos['A'])}; tiempo estimado total ~{total:.0f} s")
    if problemas:
        print("PROBLEMAS:", *problemas, sep="\n  - ")
        return 3
    if not a.real:
        print("\n(EN SECO: no se movio nada. Para ejecutar: --real)")
        return 0
    try:
        if input("\nZona libre, mano en la seta, docente presente, caja negra en su posicion. ¿" + ("Solo hover (sin bajar)" if a.solo_hover else f"Hover y bajada de {a.bajar_mm:g} mm") + "? (s/n): ").strip().lower() not in ("s", "si", "sí"):
            print("cancelado, no se movio nada")
            return 1
        canc = threading.Event()
        if a.solo_hover:
            pasos = [("al hover (10 mm sobre la caja)", tramos["A"]), None, ("volver a la pose inicial", tramos["volver_A"])]
            esperas = iter([(max(a.espera_hover, 6.0), "arriba: MIRA si el centro de la pinza esta sobre el punto blanco")])
        else:
            pasos = [("al hover (10 mm sobre la caja)", tramos["A"]), None, (f"bajada vertical {a.bajar_mm:g} mm", tramos["B"]), None,
                     ("subir al hover", [hover]), ("volver a la pose inicial", tramos["volver_A"])]
            esperas = iter([(a.espera_hover, "arriba, espero antes de bajar"), (a.espera_abajo, "abajo, espero")])
        for p in pasos:
            if p is None:
                seg, txt = next(esperas)
                print(f"  {txt} {seg:.0f} s")
                if not act._dormir(seg, canc):
                    print("PARAR")
                    return 1
                continue
            desc, qs = p
            print(f"  {desc}…")
            ok, msg = act._mover(qs, canc, desc)
            if not ok:
                print("FALLO:", msg)
                return 4
        print("Listo: " + ("fue al hover y volvio a la pose inicial." if a.solo_hover else f"bajo {a.bajar_mm:g} mm y volvio a la pose inicial."))
        return 0
    except KeyboardInterrupt:
        print("\ninterrumpido: el brazo termina la orden en curso")
        return 1
    finally:
        if cli is not None:
            cli.cerrar()


if __name__ == "__main__":
    sys.exit(main())
