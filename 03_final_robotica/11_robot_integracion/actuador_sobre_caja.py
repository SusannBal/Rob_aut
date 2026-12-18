#!/usr/bin/env python3
"""Actuador AUTONOMO del brazo: cuando la vision detecta una caja (color + giro), lleva la pinza sobre ella, baja y vuelve.

Es el mismo recorrido de prueba_sobre_caja.py, sin preguntas:
   reposo -> hover (sobre_lectura +10 mm, J6 girado segun la caja) -> bajar 50 mm en vertical -> [aqui ira la pinza]
   -> subir al hover -> reposo
Lo usa el servidor del puente TCP (--robot sobre-caja-seco | sobre-caja-real). Aun SIN pinza: no abre ni cierra nada.

Reglas de seguridad (ante cualquier duda NO se mueve y devuelve (False, motivo); el servidor entonces declara falla y
solo `rearmar` la libera):
  - sin giro valido de la vision, o sin calibracion de J6 para un giro > 3 grados  -> no se mueve
  - el brazo debe estar en su pose de reposo ('inicio_retraido', tolerancia 3 grados por junta) al empezar
  - limites de juntas y paso maximo por orden validados antes de enviar la primera orden
  - cada orden debe terminar con codigo 2 (llegada); si no, se detiene y NO reintenta
  - 'cancelar' (emergencia del PLC o enlace perdido) detiene la secuencia entre ordenes
La bajada es de 50 mm bajo el hover (TOPE 50 mm por el piston; era 35 hasta el 2026-12-16, validado en el robot real).
"""
import json
import math
import os
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import centrado as CT  # noqa: E402
import envio as ENV  # noqa: E402
import recuperacion as RC  # noqa: E402
import giro_caja as GC  # noqa: E402
import pinza as PZ  # noqa: E402
import prueba_sobre_caja as P  # noqa: E402

TOL_REPOSO_DEG = 3.0


class _Cancelar:
    """Cancelacion combinada (la del ciclo y la del PARAR de la interfaz) con la unica interfaz que usa el cliente: is_set()."""

    def __init__(self, *otros):
        self.ev, self.otros = threading.Event(), otros

    def is_set(self):
        return self.ev.is_set() or any(o.is_set() for o in self.otros)

    def set(self):
        self.ev.set()


class ActuadorSobreCaja:
    def __init__(self, cliente, poses, subir_mm=10.0, bajar_mm=50.0, dry_run=True, eco=print, pausa_abajo_s=1.0, pinza=None, soltar_abajo=True):
        if bajar_mm > P.BAJAR_MAX_MM:
            raise ValueError(f"bajar_mm {bajar_mm} supera el tope de {P.BAJAR_MAX_MM} mm (piston)")
        self.cliente, self.poses, self.subir_mm, self.bajar_mm = cliente, poses, subir_mm, bajar_mm
        self.dry_run, self.eco, self.pausa_abajo_s, self.pinza = dry_run, eco, pausa_abajo_s, pinza
        self.soltar_abajo = soltar_abajo   # PRUEBA: abre otra vez abajo (sin transportar); cuando haya destino, se pone False
        for n in ("sobre_lectura", "inicio_retraido"):
            if poses.get(n) is None:
                raise ValueError(f"falta la pose {n}")
        self.ciclos = 0

    def _hacer(self, texto):
        self.eco(("[SOBRE-CAJA SECO] " if self.dry_run else "[SOBRE-CAJA REAL] ") + texto)

    def plan(self, ang_caja):
        """(etapas, hover, problemas, total_s) o lanza ValueError con el motivo."""
        if ang_caja is None:
            raise ValueError("la vision no entrego el giro de la caja")
        sobre = list(self.poses["sobre_lectura"])
        j6, ok = GC.j6_para(ang_caja, sobre[5])
        if ok:
            sobre[5] = j6
        elif abs(GC.normalizar(ang_caja)) > 3:
            raise ValueError(f"sin calibracion valida de J6 para una caja girada {ang_caja:+.0f} grados")
        q_reposo = list(self.poses["inicio_retraido"])
        q_act = q_reposo if self.dry_run else [float(v) for v in self.cliente.joints_deg()]
        dif = max(abs(a - b) for a, b in zip(q_act, q_reposo))
        if dif > TOL_REPOSO_DEG:
            raise ValueError(f"el brazo no esta en su pose de reposo (diferencia {dif:.1f} grados): llevarlo a mano/con la consola y rearmar")
        etapas, hover, _ = P.construir_plan(q_act, sobre, q_reposo, self.subir_mm, [self.bajar_mm])
        problemas, total = P.validar(etapas, q_act)
        return etapas, hover, problemas, total, j6 if ok else sobre[5]

    def retirar_caja(self, cancelar, ang_caja=None):
        try:
            etapas, hover, problemas, total, j6 = self.plan(ang_caja)
        except ValueError as ex:
            return False, str(ex)
        if problemas:
            return False, "plan no valido: " + "; ".join(problemas)
        self._hacer(f"caja con giro {ang_caja:+.0f} grados -> J6 = {j6:.1f}; {sum(len(p) for _, p in etapas)} ordenes, ~{total:.0f} s")
        if self.pinza is not None:
            try:
                self.pinza.abrir()                      # los dedos deben estar ABIERTOS antes de bajar
            except PZ.ErrorPinza as ex:
                return False, f"pinza: {ex}"
        for nombre, pasos in etapas:
            for desc, q in pasos:
                if cancelar.is_set():
                    return False, f"cancelado antes de '{desc}'"
                self._hacer(f"{desc}: J={[round(v, 1) for v in q]}")
                if not self.dry_run:
                    ok, codigo, msg = ENV.enviar(self.cliente, q, cancelar=cancelar)
                    if not ok or codigo != 2:
                        return False, f"el robot no llego en '{desc}' (codigo {codigo}): {msg}"
                else:
                    time.sleep(0.05)
                if desc.startswith("bajada vertical"):
                    if self.pinza is None:
                        self._hacer("abajo: aqui se cerrara la pinza (no hay pinza conectada)")
                        time.sleep(self.pausa_abajo_s if not self.dry_run else 0.05)
                    else:
                        try:
                            self._hacer("abajo: CERRAR la pinza")
                            self.pinza.cerrar()
                            time.sleep(self.pausa_abajo_s if not self.dry_run else 0.05)
                            if self.soltar_abajo:
                                self._hacer("abajo: ABRIR la pinza (prueba: se suelta en el mismo sitio)")
                                self.pinza.abrir()
                        except PZ.ErrorPinza as ex:
                            return False, f"pinza: {ex} (la pinza puede haber quedado cerrada: revisar antes de rearmar)"
        self.ciclos += 1
        return True, "ciclo sobre-caja completado" + (" (en seco)" if self.dry_run else "")


def cargar_poses(ruta=None):
    return json.load(open(ruta or os.path.join(AQUI, "poses_robot.json")))["poses"]


def pedir_permiso_terminal(pregunta):
    """Pide s/n en la terminal del servidor (lo ejecuta el hilo del brazo; el resto del servidor sigue hablando con el PLC)."""
    print(f"\n>>> PERMISO: {pregunta} (s/n): ", end="", flush=True)
    try:
        r = input().strip().lower()
    except EOFError:
        return False
    return r in ("s", "si", "sí")


class ActuadorTransporte(ActuadorSobreCaja):
    """Ciclo con el brazo: hover (centrado por camara si hay centro) -> [PERMISO bajar 50 mm] -> bajar, cerrar -> levantar ->
    destino enseñado -> espera 2 s -> abrir -> espera -> volver al reposo.
    Por defecto hay UN solo permiso (bajar 50 mm); `pedir_soltar=True` agrega el de soltar. Si se NIEGA el primero, vuelve al
    reposo (pinza abierta); si se NIEGA el de soltar, se queda con la caja agarrada y devuelve falla.
    Tras abrir la pinza espera `espera_antes_volver_s` segundos avisando, para que se retire la caja y las manos."""

    def __init__(self, cliente, poses, giro_j1=30.0, levantar_mm=25.0, permiso=None, espera_antes_volver_s=0.0,
                 pedir_en_seco=False, pedir_soltar=False, vigilante=None, control=None, presencia=None, frontal=None, **kw):
        kw.setdefault("soltar_abajo", False)
        kw.setdefault("pausa_abajo_s", 0.5)          # lo minimo para que la pinza cierre antes de subir
        super().__init__(cliente, poses, **kw)
        self.continuo = True               # recorridos SIN paradas intermedias (zonas del RAPID); si el modulo no los soporta, cae a punto por punto
        self._cache_rutas = {}
        self.espera_soltar_s = 2.0         # UNICA pausa al dejar: en la pose de soltar, antes de abrir la pinza
        self.espera_hover_s = 3.0          # UNICA pausa al acercarse: sobre la caja, antes de bajar 35 mm
        self.espera_seco_escala = 0.0      # en simulacion (dry_run): 0 = casi sin espera; >0 = espera real * escala
        if abs(giro_j1) > 60 or not 0 <= levantar_mm <= 25:
            raise ValueError("giro_j1 maximo 60 grados y levantar_mm 0..25")
        self.giro_j1, self.levantar_mm = giro_j1, levantar_mm
        self.permiso = permiso or pedir_permiso_terminal
        self.espera_volver, self.pedir_en_seco, self.pedir_soltar = espera_antes_volver_s, pedir_en_seco, pedir_soltar
        self.ruta_usada = "ensenada"
        self.frontal = frontal         # CamaraFrontal (05_vision/camara_frontal.py): si deja de ver la caja NEGRA mientras el brazo va a recogerla -> vuelve a la pose inicial
        self._sin_caja = False
        self.presencia = presencia     # PresenciaCaja (camara lateral + cenital): confirma que HAY caja; None = sin confirmacion
        self.espera_antes_soltar = 0.0
        self.control = control         # Control del ciclo (11_robot_integracion/control_ciclo.py): armado, permiso, PARAR, mensajes; None = sin control web
        self.vigilante = vigilante     # ZonaLibre (camara): detecta intrusos con el brazo quieto; None = sin vigilancia

    def _puntos(self, ang_caja, centro_px=None, q_inicio=None, solo_ensenada=False):
        if ang_caja is None:
            raise ValueError("la vision no entrego el giro de la caja")
        sobre = list(self.poses["sobre_lectura"])
        sobre_ref = list(sobre)                       # el levantado sale hacia la pose enseñada (el brazo estirado no sube 25 mm en vertical)
        self.desplazamiento_mm = (0.0, 0.0)
        if centro_px is not None:
            dx, dy = CT.desplazamiento_mm(centro_px)
            if math.hypot(dx, dy) > CT.CENTRAR_MAX_MM:
                raise ValueError(f"la caja esta a {math.hypot(dx, dy):.0f} mm de la posicion de referencia (> {CT.CENTRAR_MAX_MM:.0f} mm): no se centra")
            self.desplazamiento_mm = (dx, dy)
            sobre = CT.mover_xy(sobre, dx, dy)
        j6, ok = GC.j6_para(ang_caja, sobre[5])
        if ok:
            sobre[5] = j6
            sobre_ref[5] = j6
        elif abs(GC.normalizar(ang_caja)) > 3:
            raise ValueError(f"sin calibracion valida de J6 para una caja girada {ang_caja:+.0f} grados")
        q_reposo = list(self.poses["inicio_retraido"])
        q_act = list(q_inicio) if q_inicio is not None else (q_reposo if self.dry_run else [float(v) for v in self.cliente.joints_deg()])
        dif = 0.0 if q_inicio is not None else max(abs(a - b) for a, b in zip(q_act, q_reposo))   # al reanudar la recogida el brazo NO esta en reposo
        if dif > TOL_REPOSO_DEG:
            raise ValueError(f"el brazo no esta en su pose de reposo (diferencia {dif:.1f} grados)")
        hover = P.bajar_vertical(sobre, -self.subir_mm)
        abajo = P.bajar_vertical(hover, self.bajar_mm)
        alto = P.bajar_vertical(P.bajar_vertical(sobre_ref, -self.subir_mm), -self.levantar_mm) if centro_px is not None else P.bajar_vertical(hover, -self.levantar_mm)
        cero = [0.0, 0.0, 0.0, 0.0, abajo[4], 0.0]
        lado = list(cero)
        lado[0] = self.giro_j1
        tramos = {"A": P.trocear(q_act, hover), "B": [abajo], "C": [alto] + P.trocear(alto, cero) + P.trocear(cero, lado),
                  "D": P.trocear(lado, cero) + P.trocear(cero, q_reposo), "volver_A": P.trocear(hover, q_reposo)}
        self.recojo_usado = "actual"
        rid = self.control.recojo_elegido() if (self.control is not None and hasattr(self.control, "recojo_elegido")) else "actual"
        if rid != "actual":                                          # opcion de recojo elegida en la interfaz (rutas.py)
            import rutas as RT
            tramos["A"] = RT.tramo_recojo(rid, q_act, hover)
            self.recojo_usado = rid
        self.espera_antes_soltar = 0.0
        taught = [self.poses.get(k) for k in ("cero_alto", "sobre_destino", "soltar_caja")]
        if all(t is not None for t in taught):                       # destino ENSEÑADO a mano: se sigue su recorrido
            ca, sd, sc = taught
            tramos["C"] = [alto] + P.trocear(alto, ca) + P.trocear(ca, sd) + P.trocear(sd, sc)
            tramos["D"] = P.trocear(sc, sd) + P.trocear(sd, ca) + P.trocear(ca, q_reposo)
            self.espera_antes_soltar = self.espera_soltar_s          # llega, espera 2 s y entonces suelta
            self.ruta_usada = "ensenada"
            ruta_id = self.control.ruta_elegida() if (self.control is not None and not solo_ensenada) else "ensenada"
            if ruta_id != "ensenada":                                # ruta alternativa elegida en el panel (rutas.py): llevar -> soltar -> volver
                import rutas as RT
                clave = tuple(round(float(v), 3) for v in alto)
                if clave not in self._cache_rutas:                 # generar_rutas tarda decenas de segundos: una sola vez por pose `alto`
                    self._cache_rutas[clave] = {r.id: r for r in RT.generar_rutas(self.poses, alto)}
                cand = self._cache_rutas[clave]
                if ruta_id not in cand or not cand[ruta_id].valida:
                    raise ValueError(f"la ruta «{ruta_id}» no es valida para esta caja: " + "; ".join(cand[ruta_id].avisos[:2] if ruta_id in cand else ["desconocida"]))
                tr = RT.tramos_para(cand[ruta_id], alto, q_reposo)
                tramos["C"] = tr["llevar"] + [tr["soltar"]]
                tramos["D"] = tr["volver"]
                self.ruta_usada = ruta_id
        subida = P.trocear(abajo, alto, 39.0)            # abajo -> alto en pasos <= 35 grados (con la caja descentrada, el salto directo superaba el limite del cliente)
        tramos["C"] = subida[:-1] + tramos["C"]
        etapas = [("A", [("hover", q) for q in tramos["A"]]), ("B", [("bajar", q) for q in tramos["B"]]),
                  ("C", [("llevar", q) for q in tramos["C"]]), ("D", [("volver", q) for q in tramos["D"]])]
        problemas, total = P.validar(etapas, q_act)
        return tramos, problemas, total, j6 if ok else sobre[5]

    def plan_viable(self, ang_caja, centro_px):
        """(ok, motivo): el recorrido de recogida se puede calcular y es valido para esa caja? NO toca el robot ni abre sesiones RWS
        (parte de la pose inicial). Lo usa el servidor para mandar NO SEGURO si el brazo no alcanza la caja."""
        try:
            tramos, problemas, total, j6 = self._puntos(ang_caja, centro_px, q_inicio=list(self.poses["inicio_retraido"]), solo_ensenada=True)
        except ValueError as ex:
            return False, str(ex)
        return (not problemas), "; ".join(problemas[:2])

    def _caja_desaparecio(self):
        """True SOLO si la camara frontal ve la zona de recogida VACIA de forma firme. Duda, obstruida, sin imagen -> False (no se aborta por duda)."""
        f = self.frontal
        if f is None:
            return False
        try:
            return bool(f.sin_caja())
        except Exception:  # noqa: BLE001
            return False

    def _abortar_sin_caja(self, donde, cancelar):
        """La camara frontal dejo de ver la caja negra antes de agarrarla: el brazo vuelve a la pose inicial (pinza abierta, nunca cerro)."""
        self._hacer(f"CAMARA FRONTAL: ya no se ve la caja negra ({donde}): vuelvo a la pose inicial")
        ok, msg = True, ""
        if not self.dry_run:
            try:
                q_act = [float(v) for v in self.cliente.joints_deg()]
                plan = RC.planificar(q_act, self.poses, False, False)
                ok, msg = self._mover(plan["etapas"], cancelar, "volver a la pose inicial") if plan["etapas"] else (True, "")
            except Exception as ex:  # noqa: BLE001
                ok, msg = False, f"no se pudo volver: {ex}"
        txt = f"NO HAY CAJA NEGRA ({donde}): la camara frontal ya no la ve. El brazo vuelve a la pose inicial sin agarrar." + ("" if ok else f" Ademas: {msg}")
        if self.control is not None:
            self.control.mensaje("no_hay_caja", txt)
        return False, txt

    def _dormir(self, seg, cancelar, texto=None):
        """Espera `seg` s (en simulacion, segun `espera_seco_escala`). True si termino; False si se pidio PARAR."""
        if texto:
            self._hacer(texto)
        total = seg if not self.dry_run else seg * getattr(self, "espera_seco_escala", 0.0)
        t_fin = time.monotonic() + total
        while True:
            if self._parado(cancelar):
                return False
            resto = t_fin - time.monotonic()
            if resto <= 0:
                return True
            time.sleep(min(0.1, resto))

    def _mover_continuo(self, qs, cancelar, desc, vigilar_caja):
        """Todos los puntos de `qs` en UN recorrido continuo (sin paradas intermedias). None = no disponible (se usa punto por punto)."""
        if self._parado(cancelar):
            return False, f"cancelado antes de '{desc}'"
        if vigilar_caja and self._caja_desaparecio():
            self._sin_caja = True
            return False, f"NO HAY CAJA (camara frontal) antes de '{desc}'"
        canc = _Cancelar(cancelar, *( [self.control.cancelar] if self.control is not None else [] ))
        self._hacer(f"{desc}: recorrido continuo, {len(qs)} puntos sin paradas")

        def progreso(tomados, n):
            if 0 < tomados <= len(qs):
                self._hacer(f"{desc}: J={[round(v, 1) for v in qs[tomados - 1]]}")
            if vigilar_caja and self._caja_desaparecio():          # la camara frontal ya no ve la caja: se corta el envio (el brazo frena)
                self._sin_caja = True
                canc.set()
        ok, codigo, msg = ENV.enviar_recorrido(self.cliente, qs, cancelar=canc, al_progreso=progreso)
        if ok:
            return True, ""
        if "no soporta movimiento continuo" in str(msg):
            self.continuo = False
            self._hacer("el modulo RAPID no soporta movimiento continuo: se usa punto por punto")
            return None
        return False, f"el robot no llego en '{desc}' (recorrido continuo, codigo {codigo}): {msg}"

    def _mover(self, qs, cancelar, desc, vigilar_caja=False):
        if getattr(self, "continuo", False) and not self.dry_run and len(qs) > 1 and hasattr(self.cliente, "enviar_recorrido"):
            r = self._mover_continuo(qs, cancelar, desc, vigilar_caja)
            if r is not None:
                return r
        for q in qs:
            if cancelar.is_set() or (self.control is not None and self.control.cancelar.is_set()):
                return False, f"cancelado antes de '{desc}'"
            if vigilar_caja and self._caja_desaparecio():
                self._sin_caja = True
                return False, f"NO HAY CAJA (camara frontal) antes de '{desc}'"
            self._hacer(f"{desc}: J={[round(v, 1) for v in q]}")
            if not self.dry_run:
                ok, codigo, msg = ENV.enviar(self.cliente, q, cancelar=cancelar)
                if not ok or codigo != 2:
                    return False, f"el robot no llego en '{desc}' (codigo {codigo}): {msg}"
            else:
                time.sleep(0.05)
        return True, ""

    def _zona_libre(self, etiqueta, centro_px, duracion_s=1.5, espera_s=0.6):
        """Con el brazo QUIETO: toma una referencia y vigila `duracion_s` que nada entre en la zona. (True, msg) si esta libre."""
        if self.vigilante is None or (self.control is not None and not self.control.vigilancia):
            return True, "sin vigilancia"
        if not self.vigilante.referencia(centro_px or CT.CENTRO_REF_PX, espera_s=espera_s):
            ok, msg = False, "camara sin imagen (no se puede garantizar la zona libre)"
        else:
            ok, msg = self.vigilante.libre(duracion_s)
        self._hacer(f"vigilancia de zona ({etiqueta}): {msg}")
        return ok, msg

    def recuperar(self, cancelar, caja_negra=False, ang_caja=None, centro_px=None, forzar=None):
        """Recuperacion tras un paro/falla (ver recuperacion.py): continua la recogida, termina de llevar la caja o vuelve a la pose inicial.
        Devuelve (ok, mensaje). Solo mueve con el sistema ARMADO (si hay control web) y con todo validado antes de la primera orden."""
        c = self.control
        if c is not None and not c.puede_mover():
            return False, "sistema desarmado: arma el sistema en el panel para recuperar el brazo"
        try:
            q_act = [float(v) for v in self.cliente.joints_deg()]
            cerrada = bool(self.pinza is not None and self.pinza.estado() == 1)
        except Exception as ex:  # noqa: BLE001
            return False, f"no se pudo leer el estado del brazo: {ex}"
        if forzar == "inicio" and not cerrada:
            caja_negra = False                       # el operador pidio volver a la pose inicial aunque se vea la caja
        plan = RC.planificar(q_act, self.poses, cerrada, caja_negra and ang_caja is not None)
        accion = plan["accion"]
        self._hacer(f"RECUPERACION: {plan['motivo']}")
        if accion == "en_inicio":
            return True, plan["motivo"]
        if accion == "imposible":
            return False, plan["motivo"] + ". Usa «Ir a pose inicial» en el panel o muevelo a mano (MANR)."
        if c is not None:
            c.ciclo(True)
        try:
            if accion == "continuar_recogida":
                ok, msg = self._retirar_caja_impl(cancelar, ang_caja, centro_px, q_inicio=q_act)
                return ok, ("recogida reanudada: " + msg) if ok else msg
            if self.pinza is not None and accion == "volver_inicio":
                try:
                    self.pinza.abrir()           # pinza vacia: asegura que este abierta
                except PZ.ErrorPinza as ex:
                    return False, f"pinza: {ex}"
            ok, msg = self._mover(plan["etapas"], cancelar, "recuperacion")
            if not ok:
                return False, msg
            if accion == "continuar_llevando":
                if self._parado(cancelar):
                    return False, "cancelado (PARAR) antes de soltar: la caja sigue agarrada"
                self._hacer("en el destino: espero y SUELTO la caja")
                time.sleep(2.0 if not self.dry_run else 0.05)
                try:
                    if self.pinza is not None:
                        self.pinza.abrir()
                except PZ.ErrorPinza as ex:
                    return False, f"pinza: {ex} (puede seguir cerrada)"
                for resto in range(int(self.espera_volver), 0, -1):
                    if cancelar.is_set():
                        return False, "cancelado esperando para volver"
                    self._hacer(f"retiren la caja y las MANOS: el brazo se movera en {resto} s")
                    time.sleep(1.0 if not self.dry_run else 0.01)
                vuelta = RC.planificar([float(v) for v in self.cliente.joints_deg()] if not self.dry_run else self.poses["soltar_caja"], self.poses, False, False)
                if vuelta["accion"] == "imposible":
                    return False, vuelta["motivo"]
                ok, msg = self._mover(vuelta["etapas"], cancelar, "volver al reposo")
                if not ok:
                    return False, msg
            return True, plan["motivo"]
        finally:
            if c is not None:
                c.ciclo(False)

    def _parado(self, cancelar):
        """True si el operador pulso PARAR (panel) o hay cancelacion del servidor: se revisa antes de CERRAR y de SOLTAR, no solo entre ordenes."""
        return cancelar.is_set() or (self.control is not None and self.control.cancelar.is_set())

    def _hay_caja(self, metodo, centro_px):
        """Confirma con la camara lateral (y la cenital de apoyo) que la caja sigue ahi. (True, msg) si hay, o si la confirmacion esta desactivada."""
        c = self.control
        if self.presencia is None or c is None or not c.presencia:
            return True, "sin confirmacion de presencia"
        try:
            hay, motivo = getattr(self.presencia, metodo)(centro_px or CT.CENTRO_REF_PX, "negro")
        except Exception as ex:  # noqa: BLE001
            hay, motivo = False, f"error al confirmar: {ex}"
        self._hacer(f"presencia de la caja ({metodo}): {'HAY' if hay else 'NO HAY'} · {motivo}")
        return hay, motivo

    def _aviso_sin_caja(self, donde, motivo):
        txt = f"NO HAY CAJA {donde}: {motivo}. El brazo vuelve a su sitio sin agarrar."
        if self.control is not None:
            self.control.mensaje("no_hay_caja", txt)
        return txt

    def _pedir(self, pregunta):
        if self.dry_run and not self.pedir_en_seco:
            self._hacer(f"(en seco: permiso concedido automaticamente) {pregunta}")
            return True
        return bool(self.permiso(pregunta))

    def retirar_caja(self, cancelar, ang_caja=None, centro_px=None):
        """Envoltura con el control web: sin ARMAR no se mueve; PARAR corta entre ordenes; el resultado se avisa en el panel."""
        c = self.control
        if c is None:
            return self._retirar_caja_impl(cancelar, ang_caja, centro_px)
        if not c.puede_mover():
            msg = "sistema DESARMADO: arma el sistema en el panel web para que el brazo retire cajas"
            c.mensaje("falla", msg)
            return False, msg
        c.ciclo(True)
        try:
            ok, msg = self._retirar_caja_impl(cancelar, ang_caja, centro_px)
        finally:
            c.ciclo(False)
        if not ok and not (c.mensaje_actual and c.mensaje_actual.get("tipo") == "no_hay_caja"):
            c.mensaje("falla", msg)
        return ok, msg

    def _retirar_caja_impl(self, cancelar, ang_caja=None, centro_px=None, q_inicio=None):
        try:
            tramos, problemas, total, j6 = self._puntos(ang_caja, centro_px, q_inicio)
        except ValueError as ex:
            return False, str(ex)
        if problemas:
            return False, "plan no valido: " + "; ".join(problemas)
        self._hacer(f"caja con giro {ang_caja:+.0f} grados -> J6 = {j6:.1f}; ~{total:.0f} s de movimiento (sin contar permisos); ruta: {getattr(self, 'ruta_usada', 'ensenada')}; recojo: {getattr(self, 'recojo_usado', 'actual')}")
        if centro_px is not None:
            self._hacer(f"centrado por camara: caja en pixel {tuple(centro_px)} -> hover desplazado dx={self.desplazamiento_mm[0]:+.1f} mm, dy={self.desplazamiento_mm[1]:+.1f} mm")
        else:
            self._hacer("sin centro de la caja de la camara: hover en la pose enseñada (sin centrar)")
        libre, m = self._zona_libre("antes de mover", centro_px)
        if not libre:
            return False, f"zona NO libre, el brazo no se movio: {m}"
        hay, m = self._hay_caja("en_reposo", centro_px)
        if not hay:
            return False, self._aviso_sin_caja("en la posicion de lectura", m) + " (el brazo no se movio)"
        if self.pinza is not None:
            try:
                self.pinza.abrir()
            except PZ.ErrorPinza as ex:
                return False, f"pinza: {ex}"
        self._sin_caja = False
        ok, msg = self._mover(tramos["A"], cancelar, "al hover", vigilar_caja=True)
        if not ok:
            if self._sin_caja:
                return self._abortar_sin_caja("de camino al hover", cancelar)
            return False, msg
        if self.espera_hover_s > 0 and not self._dormir(self.espera_hover_s, cancelar, f"sobre la caja: espero {self.espera_hover_s:.0f} s antes de bajar {self.bajar_mm:.0f} mm"):
            return False, "cancelado (PARAR) sobre la caja: el brazo queda en el hover con la pinza ABIERTA"
        if not self._pedir(f"BAJAR la herramienta {self.bajar_mm:g} mm sobre la caja"):
            self._hacer("permiso de bajar NEGADO: vuelvo al reposo (pinza abierta)")
            ok, msg = self._mover(tramos["volver_A"], cancelar, "volver al reposo")
            return False, "permiso de bajar negado" + ("" if ok else f"; ademas: {msg}")
        libre, m = self._zona_libre("en el hover, antes de bajar", centro_px)
        if not libre:
            self._hacer("INTRUSO en la zona: NO bajo, vuelvo al reposo (pinza abierta)")
            ok, msg = self._mover(tramos["volver_A"], cancelar, "volver al reposo")
            return False, f"zona NO libre antes de bajar: {m}" + ("" if ok else f"; ademas: {msg}")
        hay, m = self._hay_caja("en_hover", centro_px)
        if not hay:
            self._hacer("NO HAY CAJA en el hover: NO bajo, vuelvo al reposo")
            ok, msg = self._mover(tramos["volver_A"], cancelar, "volver al reposo")
            return False, self._aviso_sin_caja("en el hover (antes de bajar)", m) + ("" if ok else f" Ademas: {msg}")
        ok, msg = self._mover(tramos["B"], cancelar, f"bajada vertical {self.bajar_mm:g} mm", vigilar_caja=True)
        if not ok:
            if self._sin_caja:
                return self._abortar_sin_caja("antes de bajar", cancelar)
            return False, msg
        libre, m = self._zona_libre("abajo, antes de cerrar la pinza", centro_px, duracion_s=1.0, espera_s=1.5)   # espera mas: la manguera y el brazo se asientan tras bajar
        if not libre:
            self._hacer("INTRUSO en la zona: NO cierro la pinza, subo al hover y vuelvo al reposo")
            ok, msg = self._mover([tramos["A"][-1]], cancelar, "subir al hover")
            if ok:
                ok, msg = self._mover(tramos["volver_A"], cancelar, "volver al reposo")
            return False, f"zona NO libre antes de cerrar la pinza: {m}" + ("" if ok else f"; ademas: {msg}")
        hay, m = self._hay_caja("abajo", centro_px)
        if not hay:
            self._hacer("NO HAY CAJA abajo: NO cierro la pinza, subo al hover y vuelvo al reposo")
            ok, msg = self._mover([tramos["A"][-1]], cancelar, "subir al hover")
            if ok:
                ok, msg = self._mover(tramos["volver_A"], cancelar, "volver al reposo")
            return False, self._aviso_sin_caja("abajo (antes de cerrar la pinza)", m) + ("" if ok else f" Ademas: {msg}")
        if self._caja_desaparecio():
            self._hacer("CAMARA FRONTAL: la caja ya no esta: NO cierro la pinza, subo al hover y vuelvo a la pose inicial")
            ok, msg = self._mover([tramos["A"][-1]], cancelar, "subir al hover")
            ar = self._abortar_sin_caja("abajo, antes de cerrar la pinza", cancelar) if ok else (False, msg)
            return ar
        if self._parado(cancelar):
            return False, "cancelado (PARAR) antes de cerrar la pinza: el brazo queda abajo con la pinza ABIERTA"
        try:
            if self.pinza is not None:
                self._hacer("abajo: CERRAR la pinza")
                self.pinza.cerrar()
            time.sleep(self.pausa_abajo_s if not self.dry_run else 0.05)
        except PZ.ErrorPinza as ex:
            return False, f"pinza: {ex} (la pinza puede haber quedado cerrada: revisar antes de rearmar)"
        ok, msg = self._mover(tramos["C"], cancelar, "levantar y llevar a un costado")
        if not ok:
            return False, msg + " (la caja sigue agarrada)"
        if self.espera_antes_soltar:
            if not self._dormir(self.espera_antes_soltar, cancelar, f"en la pose de soltar: espero {self.espera_antes_soltar:.0f} s"):
                return False, "cancelado (PARAR) antes de soltar: la caja sigue agarrada (pinza cerrada)"
        if self._parado(cancelar):
            return False, "cancelado (PARAR) antes de soltar: la caja sigue agarrada (pinza cerrada)"
        if self.pedir_soltar and not self._pedir("SOLTAR la caja en el destino"):
            self._hacer("permiso de soltar NEGADO: la caja sigue agarrada en el aire")
            return False, "permiso de soltar negado: la caja sigue agarrada (pinza cerrada)"
        try:
            if self.pinza is not None:
                self._hacer("SOLTAR: abrir la pinza")
                self.pinza.abrir()
        except PZ.ErrorPinza as ex:
            return False, f"pinza: {ex} (puede seguir cerrada)"
        for resto in range(int(self.espera_volver), 0, -1):
            if cancelar.is_set():
                return False, "cancelado esperando para volver"
            self._hacer(f"retiren la caja y las MANOS: el brazo se movera en {resto} s")
            time.sleep(1.0 if not self.dry_run else 0.01)
        ok, msg = self._mover(tramos["D"], cancelar, "volver al reposo")
        if not ok:
            return False, msg
        self.ciclos += 1
        return True, "ciclo de transporte completado" + (" (en seco)" if self.dry_run else "")
