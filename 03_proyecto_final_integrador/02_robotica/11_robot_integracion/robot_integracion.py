"""Capa de integración del brazo ABB IRB 120 para retirar la caja NEGRA.

Estado: probado SOLO en simulación y en modo "ensayo en seco" (dry-run). NO PROBADO CON EL BRAZO REAL.
No mover el brazo hasta pasar las puertas R0-R4 de PLAN_INTEGRACION_BRAZO.md (ejes sincronizados,
programa VEVAS_RWS cargado, pinza definida, poses enseñadas, docente presente).

Piezas:
  RetiroSimulado   - espera un tiempo y dice "listo" (lo que hacía el servidor hasta ahora)
  RobotRWS         - ejecuta la secuencia de poses por RWS con el cliente del repo de Flor
                     (Cliente.enviar_objetivo). dry_run=True por defecto: solo escribe lo que haría.
  validar_poses    - revisa límites de junta, tramos > 45 grados y poses sin enseñar
  estimar_tiempo   - tiempo mínimo del retiro con la MISMA fórmula del RAPID (5 % de velocidad, C02)
"""
import json
import threading
import time

# Límites del RAPID VEVAS_RWS.mod (grados) con su margen de 2 grados y el paso máximo por orden.
LIMITES = [(-165, 165), (-110, 110), (-110, 70), (-160, 160), (-120, 120), (-400, 400)]
MARGEN = 2.0
PASO_MAX = 45.0
V_LIM = [12.5, 12.5, 12.5, 16.0, 16.0, 21.0]   # grados/s: 5 % de la ficha por junta (C02)
K_PICO = 2.5
T_MIN = 0.5


class ErrorRobot(Exception):
    pass


def cargar_poses(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def validar_poses(cfg, necesita_pinza=True):
    """Devuelve la lista de problemas (vacía = utilizable)."""
    p = []
    poses = cfg.get("poses", {})
    seq = cfg.get("secuencia_retiro", [])
    if not seq:
        p.append("secuencia_retiro vacía")
    for paso in seq:
        if paso[0] == "mover" and paso[1] not in poses:
            p.append(f"la secuencia usa la pose '{paso[1]}' que no existe")
    for nombre, q in poses.items():
        if q is None:
            p.append(f"pose '{nombre}' sin enseñar (null)")
            continue
        if len(q) != 6:
            p.append(f"pose '{nombre}' debe tener 6 valores")
            continue
        for j, (v, (lo, hi)) in enumerate(zip(q, LIMITES), 1):
            if v < lo + MARGEN or v > hi - MARGEN:
                p.append(f"pose '{nombre}': J{j}={v} fuera de [{lo + MARGEN}, {hi - MARGEN}]")
    # Los tramos con saltos > PASO_MAX por junta NO son un error: pasos_expandidos() los parte solos en pasos de PASO_SEGURO.
    if necesita_pinza and any(x[0] == "pinza" for x in seq):
        pz = cfg.get("pinza", {})
        if pz.get("valvula") not in ("mono", "bi") or not pz.get("senal_cerrar"):
            p.append("pinza sin definir (valvula 'mono'/'bi' y senal_cerrar): el RAPID VEVAS no la maneja")
        elif pz.get("valvula") == "bi" and not pz.get("senal_abrir"):
            p.append("válvula biestable: falta senal_abrir")
    return p


PASO_SEGURO = 40.0   # grados por junta y orden (el RAPID acepta hasta 45)


def subdividir(a, b, paso_max=PASO_SEGURO):
    """Puntos intermedios (sin incluir a, incluyendo b) en línea recta en el espacio de juntas, cada paso <= paso_max."""
    n = max(1, int(-(-max(abs(x - y) for x, y in zip(a, b)) // paso_max)))
    return [[round(x + (y - x) * k / n, 3) for x, y in zip(a, b)] for k in range(1, n + 1)]


def pasos_expandidos(cfg):
    """Secuencia de pasos con los movimientos largos partidos: [("mover", nombre, q) | ("pinza", accion, None)]."""
    poses, out, ant = cfg["poses"], [], None
    for paso in cfg["secuencia_retiro"]:
        if paso[0] == "mover":
            q = poses[paso[1]]
            if ant is None:
                out.append(("mover", paso[1], q))
            else:
                trozos = subdividir(ant, q)
                for k, qq in enumerate(trozos, 1):
                    nombre = paso[1] if k == len(trozos) else f"{paso[1]}(paso {k}/{len(trozos)})"
                    out.append(("mover", nombre, qq))
            ant = q
        else:
            out.append((paso[0], paso[1], None))
    return out


def estimar_tiempo(cfg):
    """Tiempo mínimo de los movimientos (s), fórmula del RAPID por orden: max(0.5, 2.5*|dq|/vLim), con los tramos largos partidos."""
    total, ant = 0.0, None
    for tipo, _, q in pasos_expandidos(cfg):
        if tipo != "mover":
            continue
        if ant is not None:
            t = T_MIN
            for j in range(6):
                t = max(t, K_PICO * abs(q[j] - ant[j]) / V_LIM[j])
            total += t
        ant = q
    return total


class RetiroSimulado:
    """Sin brazo: espera y responde éxito."""

    def __init__(self, retardo=1.0):
        self.retardo = retardo

    def retirar_caja(self, cancelar, ang_caja=None):
        t = time.monotonic()
        while time.monotonic() - t < self.retardo:
            if cancelar.is_set():
                return False, "cancelado"
            time.sleep(0.05)
        return True, "retiro simulado"


class PinzaNoConfigurada:
    def cerrar(self):
        raise ErrorRobot("La pinza no está configurada: no se puede cerrar")

    def abrir(self):
        raise ErrorRobot("La pinza no está configurada: no se puede abrir")


class PinzaRWS:
    """Pinza neumática accionada con salidas digitales del controlador por RWS (POST ...?action=set).

    NO PROBADO CON EL ROBOT REAL. El servidor RAPID VEVAS no maneja la pinza: esta clase escribe la señal DO
    directamente. Hay que validar con el docente (1) que el usuario RWS tiene permiso de escritura en IO,
    (2) que el controlador lo acepta en el modo en que se trabaje, (3) qué señal es y qué tipo de válvula hay.
      tipo "mono": una señal; 1 = cerrar, 0 = abrir (válvula con resorte de retorno)
      tipo "bi"  : dos señales (cerrar y abrir); se activa la correspondiente y se apaga la otra
    """

    def __init__(self, cliente, tipo, senal_cerrar, senal_abrir=None, ruta_base="/rw/iosystem/signals/DeviceNet/d652/",
                 espera_s=0.8, eco=print, dry_run=True):
        if tipo not in ("mono", "bi"):
            raise ErrorRobot("tipo de pinza debe ser 'mono' o 'bi'")
        if tipo == "bi" and not senal_abrir:
            raise ErrorRobot("una válvula biestable necesita senal_abrir")
        self.cliente, self.tipo = cliente, tipo
        self.cerrar_do, self.abrir_do = senal_cerrar, senal_abrir
        self.ruta_base, self.espera_s, self.eco, self.dry_run = ruta_base, espera_s, eco, dry_run

    def _set(self, senal, valor):
        ruta = f"{self.ruta_base}{senal}?action=set"
        self.eco(("[ENSAYO EN SECO] " if self.dry_run else "[PINZA] ") + f"POST {ruta} lvalue={valor}")
        if self.dry_run:
            return
        codigo, _ = self.cliente.post(ruta, datos={"lvalue": str(valor)}, que=f"poner {senal}={valor}")
        if codigo not in (200, 204):
            raise ErrorRobot(f"el controlador rechazó {senal}={valor} (HTTP {codigo})")

    def cerrar(self):
        if self.tipo == "bi":
            self._set(self.abrir_do, 0)
        self._set(self.cerrar_do, 1)
        time.sleep(0 if self.dry_run else self.espera_s)

    def abrir(self):
        if self.tipo == "bi":
            self._set(self.cerrar_do, 0)
            self._set(self.abrir_do, 1)
        else:
            self._set(self.cerrar_do, 0)
        time.sleep(0 if self.dry_run else self.espera_s)


class RobotRWS:
    """Retira la caja con la secuencia de poses. cliente = vevas.rws_cliente.Cliente (o un doble en pruebas)."""

    def __init__(self, cliente, cfg, pinza=None, dry_run=True, eco=print):
        self.cliente, self.cfg, self.dry_run, self.eco = cliente, cfg, dry_run, eco
        self.pinza = pinza or PinzaNoConfigurada()
        self.registro = []

    def _hacer(self, texto):
        self.registro.append(texto)
        self.eco(("[ENSAYO EN SECO] " if self.dry_run else "[ROBOT] ") + texto)

    def retirar_caja(self, cancelar, ang_caja=None):
        cfg = self.cfg
        if ang_caja is not None:
            import giro_caja
            poses_g, aplicado, j6 = giro_caja.aplicar_giro(self.cfg["poses"], ang_caja)
            if aplicado:
                cfg = dict(self.cfg)
                cfg["poses"] = poses_g
                self._hacer(f"giro de la caja {ang_caja:+.0f} grados -> J6 = {j6:.1f} en sobre_lectura y agarre")
            else:
                self._hacer(f"giro de la caja {ang_caja:+.0f} grados: SIN calibracion de J6 valida -> pinza recta (J6 de 'agarre')")
        problemas = validar_poses(cfg, necesita_pinza=not self.dry_run)
        if problemas:
            return False, "poses/pinza no válidas: " + "; ".join(problemas)
        for tipo, nombre, q in pasos_expandidos(cfg):
            if cancelar.is_set():
                return False, "cancelado entre pasos"
            if tipo == "mover":
                self._hacer(f"mover a {nombre} {[round(v, 2) for v in q]}")
                if not self.dry_run:
                    ok, codigo, msg = self.cliente.enviar_objetivo(q, cancelar=cancelar)
                    if not ok or codigo != 2:
                        return False, f"el robot no llegó a '{nombre}' (código {codigo}): {msg}"
            elif tipo == "pinza":
                self._hacer(f"pinza {nombre}")
                if not self.dry_run:
                    try:
                        getattr(self.pinza, nombre)()
                    except ErrorRobot as ex:
                        return False, str(ex)
            else:
                return False, f"paso desconocido {tipo}"
        return True, "retiro completado" + (" (en seco)" if self.dry_run else "")
