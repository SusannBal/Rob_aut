#!/usr/bin/env python3
"""Prueba del brazo REAL sobre la caja (v2): ir a un HOVER seguro (sobre_lectura + --subir-mm, por defecto 10 mm mas alto),
bajar en vertical (--bajadas, profundidades acumuladas bajo el hover; TOPE 50 mm por el piston), volver a subir y regresar al reposo
('inicio_retraido'). SIN pinza (no se abre ni se cierra nada).
Medida del operador (2026-12-14): en sobre_lectura la punta quedaba "al ras" de la tapa; por seguridad se sube 10 mm y para
agarrar hay que bajar unos 30 mm bajo la tapa (la pose 'agarre' antigua tambien estaba ~26 mm bajo sobre_lectura).

Por defecto es EN SECO: calcula y muestra todos los pasos (juntas, tiempos, altura de la punta) y no mueve nada.
Con --real mueve el brazo, pidiendo confirmacion (s) antes de cada etapa:
  etapa 1  inicio -> sobre_lectura   (varias ordenes de <= 40 grados por junta)
  etapa 2  bajar en VERTICAL --bajar-mm (la orientacion de la pinza y la X,Y de la punta no cambian)
  etapa 3  subir a sobre_lectura y volver al inicio
Condiciones (las confirma una persona): controlador en AUTO, motores ON, servidor VEVAS activo y C02 verificado hoy;
zona libre, mano en el paro de emergencia, docente presente y la caja puesta en la zona de lectura (punto en ~(333,270)).
NO usa la pose 'agarre' antigua (16 mm descentrada y mas baja: podria rozar la caja).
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
REPO = "/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio"
sys.path.insert(0, REPO)
sys.path.insert(0, AQUI)
import ajustar_camara_robot as AJ  # noqa: E402
import giro_caja as GC  # noqa: E402
import pinza as PZ  # noqa: E402
from vevas.rws_cliente import LIMITES_DEG, VLIM_DEG_S_DEFECTO as _VLIM_TOPE, Cliente, rechazo_local  # noqa: E402
from vevas.rws_cliente import tiempo_movimiento as _tiempo_movimiento  # noqa: E402

# Factor de velocidad con que se ESTIMAN los tiempos, relativo al valor efectivo por defecto del cliente (12.5 grados/s = 5 %): 1.0 = 5 %.
# velocidad.fijar() lo actualiza al programar otra velocidad (p. ej. 20 % -> 4.0).
FACTOR_VEL = 1.0


def tiempo_movimiento(objetivo, actual, vlim=None, *a, **kw):
    vlim = tuple(v * FACTOR_VEL for v in _VLIM_TOPE) if vlim is None else vlim
    return _tiempo_movimiento(objetivo, actual, vlim, *a, **kw)

EVIDENCIA = os.path.join(REPO, "evidencia_c02.json")
PASO_MAX = 35.0          # grados por junta y orden (el cliente acepta hasta 40)
BAJAR_MAX_MM = 50.0      # TOPE: mas abajo la pinza podria chocar con el piston. Era 35 mm (operador, 2026-12-14); el 2026-12-16 se probo y valido 50 mm en el robot real
FK = lambda q: np.array(AJ._FK.fk_tool0(np.radians(q)))  # noqa: E731


def _rotvec(R):
    c = (np.trace(R) - 1) / 2
    a = math.acos(max(-1, min(1, c)))
    if a < 1e-9:
        return np.zeros(3)
    return a / (2 * math.sin(a)) * np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])


def _bajar_vertical_v1(q0, dz_mm):
    """Version anterior (Newton sin amortiguacion): se conserva solo para comparar en las pruebas."""
    Tg = FK(q0).copy()
    Tg[2, 3] -= dz_mm / 1000.0
    q = np.array(q0, float)
    for _ in range(80):
        T = FK(list(q))
        e = np.concatenate([Tg[:3, 3] - T[:3, 3], _rotvec(Tg[:3, :3] @ T[:3, :3].T)])
        if np.linalg.norm(e[:3]) < 1e-7 and np.linalg.norm(e[3:]) < 1e-7:
            break
        J = np.zeros((6, 6))
        for j in range(6):
            dq = q.copy()
            dq[j] += 1e-4
            Tj = FK(list(dq))
            J[:, j] = np.concatenate([Tj[:3, 3] - T[:3, 3], _rotvec(Tj[:3, :3] @ T[:3, :3].T)]) / math.radians(1e-4)
        q += np.degrees(np.linalg.lstsq(J.T @ J + 1e-9 * np.eye(6), J.T @ e, rcond=None)[0])
    return [float(v) for v in q]


IK_TOL_M = 1e-6          # error de posicion tras converger (1 micra)
IK_TOL_ROT = 1e-6
IK_PASO_MAX_DEG = 3.0    # tope de cambio por iteracion y por junta
IK_SALTO_MAX_DEG = 45.0  # una bajada/subida vertical corta nunca debe mover una junta mas que esto


def _jacobiano(q, T):
    J = np.zeros((6, 6))
    for j in range(6):
        dq = np.array(q, float)
        dq[j] += 1e-4
        Tj = FK(list(dq))
        J[:, j] = np.concatenate([Tj[:3, 3] - T[:3, 3], _rotvec(Tj[:3, :3] @ T[:3, :3].T)]) / math.radians(1e-4)
    return J


def ik_pose(Tg, q0, etiqueta="la pose pedida"):
    """IK numerica desde q0 hasta la pose homogenea Tg (4x4, metros): Levenberg-Marquardt con paso limitado y verificacion.
    ValueError si no converge o si exige un salto grande de junta (antes: Newton sin amortiguacion que podia dar angulos absurdos)."""
    q = np.array(q0, float)

    def error(qq):
        T = FK(list(qq))
        return T, np.concatenate([Tg[:3, 3] - T[:3, 3], _rotvec(Tg[:3, :3] @ T[:3, :3].T)])
    T, e = error(q)
    lam = 1e-3
    for _ in range(200):
        if np.linalg.norm(e[:3]) < IK_TOL_M and np.linalg.norm(e[3:]) < IK_TOL_ROT:
            break
        J = _jacobiano(q, T)
        for _intento in range(12):
            paso = np.degrees(np.linalg.solve(J.T @ J + lam * np.eye(6), J.T @ e))
            m = float(np.abs(paso).max())
            if m > IK_PASO_MAX_DEG:
                paso *= IK_PASO_MAX_DEG / m
            T2, e2 = error(q + paso)
            if np.linalg.norm(e2) < np.linalg.norm(e):
                q, T, e, lam = q + paso, T2, e2, max(lam * 0.3, 1e-9)
                break
            lam *= 5.0
        else:
            break
    if not (np.linalg.norm(e[:3]) < 1e-5 and np.linalg.norm(e[3:]) < 1e-5):
        raise ValueError(f"no hay solucion vertical para {etiqueta} desde esa pose (fuera de alcance o cerca de una singularidad)")
    salto = float(np.abs(q - np.array(q0, float)).max())
    if salto > IK_SALTO_MAX_DEG:
        raise ValueError(f"{etiqueta} exige mover una junta {salto:.0f} grados: pose no valida")
    return [float(v) for v in q]


def bajar_vertical(q0, dz_mm):
    """Juntas para llevar la brida dz_mm hacia abajo SIN cambiar su orientacion (IK numerica desde q0)."""
    Tg = FK(q0).copy()
    Tg[2, 3] -= dz_mm / 1000.0
    return ik_pose(Tg, q0, f"la bajada vertical de {dz_mm:+.0f} mm")


def trocear(a, b, paso=PASO_MAX):
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, int(math.ceil(np.abs(b - a).max() / paso)))
    return [list(a + (b - a) * i / n) for i in range(1, n + 1)]


def go_de_hoy():
    """None si hay un GO_VEVAS.json del dia de HOY con decision GO; si no, el motivo (hay que correr crear_go.py con el docente)."""
    import datetime
    try:
        go = json.load(open(os.path.join(REPO, "GO_VEVAS.json")))
    except (OSError, ValueError):
        return "no hay GO_VEVAS.json: correr crear_go.py con el docente"
    if go.get("decision") != "GO" or go.get("fecha") != datetime.date.today().isoformat():
        return f"el GO es del {go.get('fecha')} y hoy es {datetime.date.today().isoformat()}: correr crear_go.py con el docente"
    return None


def _con(q, idx, delta):
    q = list(q)
    q[idx] += delta
    return q


def construir_plan(q_ini, sobre, q_reposo, subir_mm, bajadas, pinza=False, levantar=False, sostener_s=2.0,
                   girar=None, levantar_mm=25.0, dejar_abajo=False):
    """Etapas = [(nombre, [(descripcion, q | 'CERRAR' | 'ABRIR' | ('PAUSA', s))])].
    girar = ('j1'|'j6', grados): con --pinza, tras CERRAR: levanta la caja (hover + levantar_mm), la gira y pregunta para SOLTAR."""
    hover = bajar_vertical(sobre, -abs(subir_mm)) if subir_mm else list(sobre)
    etapas = [("1 ir al hover (%.0f mm sobre sobre_lectura)" % subir_mm, [("al hover", q) for q in trocear(q_ini, hover)])]
    prof = []
    for dz in bajadas:
        q = bajar_vertical(hover, dz)
        prof.append((dz, q))
        etapas.append(("bajar a %.0f mm bajo el hover (en vertical)" % dz, [("bajada vertical %.0f mm" % dz, q)]))
    retorno = [("subir al hover", list(hover))]
    if pinza and prof:
        q_abajo = prof[-1][1]
        etapas.append(("CERRAR la pinza y sostener %.0f s" % sostener_s, [("cerrar pinza", "CERRAR"), ("sostener", ("PAUSA", sostener_s))]))
        if girar:
            eje, grados = girar
            idx = 0 if eje == "j1" else 5
            alto = bajar_vertical(hover, -abs(levantar_mm))
            rot_alto = _con(alto, idx, grados)
            pasos = [("subir con la caja", alto)] + [(f"girar {eje.upper()} {grados:+.0f}", q) for q in trocear(alto, rot_alto)]
            if dejar_abajo:
                pasos += [("bajar la caja girada", _con(q_abajo, idx, grados))]
            etapas.append((f"LEVANTAR con la caja (+{levantar_mm:.0f} mm), GIRAR {eje.upper()} {grados:+.0f} grados" +
                           (" y BAJARLA" if dejar_abajo else ""), pasos))
            etapas.append(("ABRIR la pinza (soltar la caja)", [("abrir pinza", "ABRIR")]))
            if dejar_abajo:
                retorno = [("subir sin la caja", _con(hover, idx, grados))] + [(f"girar de vuelta {eje.upper()}", q) for q in trocear(_con(hover, idx, grados), hover)]
            else:
                retorno = [(f"girar de vuelta {eje.upper()}", q) for q in trocear(rot_alto, alto)] + [("bajar al hover", list(hover))]
        else:
            if levantar:
                etapas.append(("LEVANTAR con la caja al hover, esperar y volver a bajarla",
                               [("subir con la caja", list(hover)), ("sostener en el aire", ("PAUSA", sostener_s)), ("bajar la caja", q_abajo)]))
            etapas.append(("ABRIR la pinza (soltar la caja en su sitio)", [("abrir pinza", "ABRIR")]))
    etapas.append(("subir y volver al reposo", retorno + [("volver al reposo", q) for q in trocear(hover, q_reposo)]))
    return etapas, hover, prof


def validar(etapas, q_ini):
    problemas, prev, total = [], list(q_ini), 0.0
    for nombre, pasos in etapas:
        for desc, q in pasos:
            if isinstance(q, (str, tuple)):          # acciones de pinza y pausas: no son movimientos
                continue
            for j, (v, (lo, hi)) in enumerate(zip(q, LIMITES_DEG), 1):
                if not lo <= v <= hi:
                    problemas.append(f"{desc}: J{j}={v:.1f} fuera de limites ({lo},{hi})")
            r = rechazo_local(q, prev)
            if r:
                problemas.append(f"{desc}: el cliente lo rechazaria ({r})")
            total += tiempo_movimiento(prev, q)
            prev = q
    return problemas, total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default="192.168.125.1")
    ap.add_argument("--subir-mm", type=float, default=10.0, help="hover = sobre_lectura mas esto, en vertical")
    ap.add_argument("--bajadas", default="35", help="profundidades ACUMULADAS bajo el hover (mm), p. ej. 10,40; cada una pide confirmacion")
    ap.add_argument("--giro", type=float, default=None,
                    help="giro de la caja en grados (-45..45) como lo muestra la camara (giro=); 0 = recta. OBLIGATORIO con --real: gira la muneca J6 para alinear los dedos")
    ap.add_argument("--pinza", help="DO de la valvula de la pinza (p. ej. DO7): suma las etapas de cerrar y abrir")
    ap.add_argument("--energizada-abre", action="store_true", help="la valvula ABRE al energizar (por defecto cierra)")
    ap.add_argument("--levantar", action="store_true", help="con --pinza: tras cerrar, sube con la caja al hover, espera y la vuelve a bajar antes de soltarla")
    ap.add_argument("--sostener-s", type=float, default=2.0)
    ap.add_argument("--girar", help="con --pinza: tras cerrar, LEVANTA la caja y la gira: j6:30 (la muneca, la caja gira sobre si misma) "
                    "o j1:-30 (la BASE: la caja se desplaza en arco ~290 mm). Positivo = antihorario visto desde arriba en J1 y horario en J6")
    ap.add_argument("--levantar-mm", type=float, default=25.0, help="cuanto se levanta la caja por encima del hover (maximo alcanzable ~25)")
    ap.add_argument("--dejar-abajo", action="store_true", help="tras girar, vuelve a bajar la caja a la altura del agarre antes de soltarla")
    ap.add_argument("--real", action="store_true", help="mover de verdad el brazo (pide confirmacion en cada etapa)")
    a = ap.parse_args()
    try:
        bajadas = sorted(float(x) for x in a.bajadas.split(",") if x.strip())
    except ValueError:
        print("--bajadas: lista de numeros separados por comas")
        return 2
    if not 0 <= a.subir_mm <= 20 or any(not 0 < b <= BAJAR_MAX_MM for b in bajadas):
        print(f"rango: --subir-mm 0..20 y cada bajada 0..{BAJAR_MAX_MM:.0f} mm bajo el hover (TOPE por el piston)")
        return 2
    poses = json.load(open(os.path.join(AQUI, "poses_robot.json")))["poses"]
    sobre, q_reposo = poses["sobre_lectura"], poses.get("inicio_retraido")
    if a.real and a.giro is None:
        print("Con --real indica el giro de la caja: --giro 0 si esta recta, o el valor que muestra la camara (giro=±NN).\n"
              "Con la caja girada y la muneca sin girar, un dedo podria caer sobre la tapa al bajar.")
        return 2
    if a.giro is not None and sobre is not None:
        j6, ok = GC.j6_para(a.giro, sobre[5])
        if not ok and abs(GC.normalizar(a.giro)) > 3:
            print(f"Sin calibracion valida del giro de J6 (giro_j6.json): no se puede alinear una caja girada {a.giro:+.0f} grados.")
            return 2
        if ok:
            sobre = list(sobre)
            print(f"giro de la caja {a.giro:+.0f} grados -> J6 = {j6:.1f} (antes {sobre[5]:.1f}); el modelo tiene un error de alineacion de ~5-9 grados")
            sobre[5] = j6

    if sobre is None or q_reposo is None:
        print("faltan poses: sobre_lectura o inicio_retraido")
        return 2
    try:
        ev = json.load(open(EVIDENCIA))
    except (OSError, ValueError):
        ev = {}
    c = Cliente(ip=a.ip)
    try:
        q_ini = [float(v) for v in c.joints_deg()]
        girar = None
        if a.girar:
            try:
                eje, g = a.girar.lower().split(":")
                girar = (eje, float(g))
                assert eje in ("j1", "j6") and abs(girar[1]) <= 90 and 0 <= a.levantar_mm <= 25
            except (ValueError, AssertionError):
                print("--girar j6:30 | j1:-30 (maximo 90 grados) y --levantar-mm 0..25 (mas no se alcanza)")
                return 2
            if not a.pinza:
                print("--girar necesita --pinza")
                return 2
        etapas, hover, prof = construir_plan(q_ini, sobre, q_reposo, a.subir_mm, bajadas, bool(a.pinza), a.levantar, a.sostener_s,
                                             girar, a.levantar_mm, a.dejar_abajo)
        problemas, total = validar(etapas, q_ini)
        ts, th = AJ.punta(sobre, 170), AJ.punta(hover, 170)
        print("juntas ahora (inicio):", [round(v, 2) for v in q_ini])
        print(f"sobre_lectura (al ras de la tapa): {[round(v, 2) for v in sobre]}   punta=({ts[0]:.0f},{ts[1]:.0f},{ts[2]:.0f}) mm")
        print(f"HOVER seguro (+{a.subir_mm:.0f} mm)        : {[round(v, 2) for v in hover]}   punta=({th[0]:.0f},{th[1]:.0f},{th[2]:.0f}) mm")
        for dz, q in prof:
            tb = AJ.punta(q, 170)
            print(f"  bajar {dz:3.0f} mm bajo el hover  : {[round(v, 2) for v in q]}   punta z={tb[2]:.0f} mm  ({dz - a.subir_mm:+.0f} mm respecto a la tapa)")
        n = 0
        for nombre, pasos in etapas:
            print(f"\n[{nombre}]")
            for desc, q in pasos:
                n += 1
                if isinstance(q, str):
                    print(f"   orden {n}: {desc:22s} PINZA {q} ({a.pinza})")
                elif isinstance(q, tuple):
                    print(f"   orden {n}: {desc:22s} espera {q[1]:.0f} s")
                else:
                    print(f"   orden {n}: {desc:22s} J={[round(v, 1) for v in q]}")
        print(f"\n{n} ordenes, tiempo estimado ~{total:.0f} s a la velocidad de C02 (5 %)")
        if problemas:
            print("PROBLEMAS (no se mueve):")
            for p in problemas:
                print("  -", p)
            return 2
        print("validacion: limites de juntas OK y ningun paso rechazado por el cliente")
        if not a.real:
            print("\n(EN SECO: no se movio nada. Para ejecutar: --real)")
            return 0
        if not ev.get("ok"):
            print("evidencia_c02.json no aprobada: primero C02.")
            return 2
        pz = None
        if a.pinza:
            pz = PZ.PinzaDO(c, "mono", a.pinza, dry_run=False, energizada_cierra=not a.energizada_abre)
            problemas_p = pz.comprobar()
            if problemas_p or pz.estado() != 0:
                print("PINZA: " + "; ".join(problemas_p or [f"{a.pinza} ya esta en 1 (se espera 0)"]))
                return 2
            print(f"pinza {a.pinza}: comprobada, en reposo (0). Se abre antes de empezar.")
            pz.abrir()
        cancelar = threading.Event()
        for nombre, pasos in etapas:
            r = input(f"\nETAPA [{nombre}]. Caja puesta, zona libre, mano en la seta, docente presente. ¿Ejecutar? (s/n): ").strip().lower()
            if r not in ("s", "si", "sí"):
                print("detenido por el operador; el brazo queda donde esta (retomar con la seta a mano)")
                if pz is not None and pz.estado() == (1 if not a.energizada_abre else 0):
                    print(f"OJO: LA PINZA ESTA CERRADA ({a.pinza}). Para abrirla: python3 pinza_probar.py --senal {a.pinza} (o ponla en 0)")
                return 1
            for desc, q in pasos:
                t = time.monotonic()
                if isinstance(q, str):
                    (pz.cerrar if q == "CERRAR" else pz.abrir)()
                    print(f"   {desc}: pinza {a.pinza} = {pz.estado()} ({time.monotonic() - t:.1f} s)")
                    continue
                if isinstance(q, tuple):
                    print(f"   {desc}: espera {q[1]:.0f} s")
                    time.sleep(q[1])
                    continue
                ok, codigo, msg = c.enviar_objetivo(q, cancelar=cancelar, eco=print)
                print(f"   {desc}: ok={ok} codigo={codigo} ({time.monotonic() - t:.1f} s) {msg}")
                if not ok or codigo != 2:
                    print("el robot no llego: SE DETIENE todo (revisar FlexPendant; la seta sigue a mano)")
                    if pz is not None and pz.estado() == (1 if not a.energizada_abre else 0):
                        print(f"OJO: LA PINZA ESTA CERRADA ({a.pinza}); no se abre sola para no soltar la caja en el aire.")
                    return 3
                time.sleep(0.3)
        qf = [float(v) for v in c.joints_deg()]
        print("\njuntas al final:", [round(v, 2) for v in qf], "| diferencia maxima con el inicio %.3f grados" % max(abs(x - y) for x, y in zip(qf, q_ini)))
        return 0
    finally:
        c.cerrar()


if __name__ == "__main__":
    sys.exit(main())
