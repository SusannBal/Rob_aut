#!/usr/bin/env python3
"""Control desde la WEB del ciclo del brazo: armado, permiso (el antiguo `s`), modo, ruta, rearmar, pose inicial, parar.

Todo lo que antes se escribia en la terminal (AUTORIZO, AUTORIZO PINZA, s/n, rearmar, inicio) pasa por aqui. El servidor solo se levanta
desde la terminal; lo demas se hace en el panel. Piezas:
  - Control: estado compartido + metodos que usa el panel (HTTP) y el actuador del brazo (pedir_permiso, mensaje, ruta elegida).
  - Seguridad: sin ARMAR no se mueve nada; armar exige la lista de verificacion completa y las dos frases escritas; desarmar o PARAR
    niegan cualquier permiso pendiente; un permiso sin respuesta vence (se niega) a los `timeout_s`.
"""
import threading
import time

FRASE_ARMAR = "AUTORIZO"
FRASE_PINZA = "AUTORIZO PINZA"
FRASE_AUTO = "SIN PERMISO"
CHECKLIST = [
    ("docente", "Docente presente"),
    ("zona", "Zona libre alrededor del brazo y de la ruta al destino"),
    ("seta", "Una persona con la mano en el paro de emergencia"),
    ("controlador", "Controlador en AUTO, motores ON y servidor VEVAS activo (GO de hoy)"),
    ("pinza", "Pinza abierta y aire a 4 bar"),
]


class Control:
    def __init__(self, modo="demo", timeout_permiso_s=120.0):
        self.modo = modo
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self.armado, self.armado_desde = True, time.time()   # SIEMPRE LISTO: ya no hay que armar en el panel (la seta y el docente son la proteccion)
        self.paro, self._decision = None, None               # estado de PARO: dict con textos y botones; decision del operador ('inicio' | 'continuar')
        self.modo_permiso = "auto"           # "auto" (por defecto, decision del usuario) = sin pregunta; "pedir" = el operador confirma en la web antes de bajar
        self.presencia, self.presencia_disponible = False, False   # confirmar con la camara LATERAL que hay caja (se activa tras calibrarla)
        self.vigilancia_disponible = False   # lo pone el servidor cuando hay camara + ZonaLibre; sin ella el modo auto vuelve a pedir permiso
        self.vigilancia = True
        self.ruta = "ensenada"
        self.ruta_recojo = "actual"          # opcion de RECOJO (rutas.RECOJOS); la elige la interfaz v2
        self.rutas = []                      # lista de dicts (la llena el servidor con rutas.py): id, nombre, criterio, metricas, valida...
        self.timeout_permiso_s = timeout_permiso_s
        self._permiso, self._respuesta, self._n = None, None, 0
        self.mensaje_actual = None
        self.cancelar = threading.Event()    # PARAR: lo mira el actuador entre ordenes
        self.ocupado = False
        self.robot_estado = "idle"
        self.callbacks = {}                  # "rearmar", "inicio": funciones del servidor (se registran al arrancar)

    # ---------------------------------------------------------------- estado para el panel
    def estado(self):
        with self.lock:
            p = None if self._permiso is None else dict(self._permiso)
            return {"armado": self.armado, "armado_desde": self.armado_desde, "modo_permiso": self.modo_permiso, "vigilancia": self.vigilancia, "vigilancia_disponible": self.vigilancia_disponible, "presencia": self.presencia, "presencia_disponible": self.presencia_disponible,
                    "auto_efectivo": self.modo_permiso == "auto" and self.vigilancia and self.vigilancia_disponible,
                    "ruta": self.ruta, "rutas": [dict(r) for r in self.rutas], "permiso": p, "mensaje": self.mensaje_actual,
                    "ocupado": self.ocupado, "robot": self.robot_estado, "modo": self.modo, "paro": None if self.paro is None else dict(self.paro),
                    "checklist": [{"id": i, "texto": t} for i, t in CHECKLIST], "frases": {"armar": FRASE_ARMAR, "pinza": FRASE_PINZA, "auto": FRASE_AUTO},
                    "acciones": sorted(self.callbacks)}

    # ---------------------------------------------------------------- acciones del operador (panel)
    def armar(self, checklist, frase1, frase2):
        faltan = [t for i, t in CHECKLIST if not (checklist or {}).get(i)]
        if faltan:
            return False, "falta marcar: " + "; ".join(faltan)
        if (frase1 or "").strip() != FRASE_ARMAR or (frase2 or "").strip() != FRASE_PINZA:
            return False, f"escribe exactamente «{FRASE_ARMAR}» y «{FRASE_PINZA}»"
        with self.lock:
            self.armado, self.armado_desde = True, time.time()
            self.cancelar.clear()
        return True, "sistema ARMADO: el brazo puede moverse cuando llegue una caja negra en modo normal"

    def desarmar(self, motivo="el operador desarmo el sistema"):
        with self.cond:
            self.armado, self.armado_desde = False, None
            self._respuesta = False           # niega cualquier permiso pendiente
            self.cond.notify_all()
        return True, motivo

    def parar(self):
        """PARAR: el actuador se detiene entre ordenes (termina la orden en curso). Despues aparece el estado de PARO con sus dos botones. No reemplaza la seta."""
        self.cancelar.set()
        return True, "PARAR: el brazo termina la orden en curso y se detiene"

    # ---------------------------------------------------------------- estado de PARO (decision del operador)
    def paro_iniciar(self, texto):
        with self.cond:
            self.paro = {"texto": texto, "caja_negra": None, "pinza_cerrada": None, "puede_inicio": True, "puede_continuar": False,
                         "esperando": False, "desde": time.time()}
            self._decision = None

    def paro_set(self, **kw):
        with self.cond:
            if self.paro is not None:
                self.paro.update(kw)

    def paro_fin(self):
        with self.cond:
            self.paro, self._decision = None, None

    def paro_decision(self):
        with self.lock:
            return self._decision

    def decidir(self, accion):
        """El operador elige en el panel: 'inicio' (volver a la pose inicial) o 'continuar' (continuar con el recojo / llevar la caja)."""
        with self.cond:
            if self.paro is None:
                return False, "no hay ningun paro pendiente"
            if accion not in ("inicio", "continuar"):
                return False, "accion desconocida"
            if accion == "inicio" and not self.paro.get("puede_inicio", True):
                return False, "el brazo lleva la caja: solo puede continuar hasta el destino"
            if accion == "continuar" and not self.paro.get("puede_continuar"):
                return False, "no se detecta la caja negra: no se puede continuar con el recojo"
            self._decision = accion
            self.cond.notify_all()
        return True, "volviendo a la pose inicial" if accion == "inicio" else "continuando"

    def responder_permiso(self, pid, ok):
        with self.cond:
            if self._permiso is None or self._permiso["id"] != pid:
                return False, "ese permiso ya no esta pendiente"
            if ok and not self.armado:
                return False, "el sistema no esta armado"
            self._respuesta = bool(ok)
            self.cond.notify_all()
        return True, "permiso concedido" if ok else "permiso negado"

    def configurar(self, modo_permiso=None, ruta=None, vigilancia=None, frase=None, presencia=None):
        with self.lock:
            if presencia is not None:
                if presencia and not self.presencia_disponible:
                    return False, "no hay camara lateral disponible para confirmar la caja"
                self.presencia = bool(presencia)
            if ruta is not None:
                if ruta not in {r["id"] for r in self.rutas}:
                    return False, "ruta desconocida"
                if self.ocupado:
                    return False, "hay un ciclo en curso: la ruta se cambia entre ciclos"
                self.ruta = ruta
            if vigilancia is not None:
                self.vigilancia = bool(vigilancia)
            if modo_permiso is not None:
                if modo_permiso == "auto":
                    if not self.vigilancia:
                        return False, "el modo automatico exige la vigilancia de zona activa"
                    self.modo_permiso = "auto"
                elif modo_permiso == "pedir":
                    self.modo_permiso = "pedir"
                else:
                    return False, "modo de permiso desconocido"
        return True, "configuracion actualizada"

    def accion(self, nombre):
        fn = self.callbacks.get(nombre)
        if fn is None:
            return False, f"la accion «{nombre}» no esta disponible en este modo"
        if nombre == "inicio" and not self.armado:
            return False, "primero arma el sistema"
        return fn()

    # ---------------------------------------------------------------- lo que usa el actuador
    def puede_mover(self):
        with self.lock:
            return self.armado

    def recojo_elegido(self):
        with self.lock:
            return self.ruta_recojo

    def ruta_elegida(self):
        with self.lock:
            return self.ruta

    def pedir_permiso(self, pregunta):
        """Bloquea hasta que el operador responda en la web. Sin armar, con PARAR o al vencer el tiempo -> False."""
        return not self.cancelar.is_set()         # SIN permisos (decision del usuario): la seguridad es la vigilancia de zona, la seta y el docente
        with self.cond:
            if not self.armado:
                return False
            self._n += 1
            self._permiso = {"id": self._n, "pregunta": pregunta, "desde": time.time(), "timeout_s": self.timeout_permiso_s}
            self._respuesta = None
            limite = time.monotonic() + self.timeout_permiso_s
            while self._respuesta is None and self.armado and not self.cancelar.is_set():
                resto = limite - time.monotonic()
                if resto <= 0:
                    break
                self.cond.wait(timeout=min(resto, 0.5))
            ok = bool(self._respuesta) and self.armado and not self.cancelar.is_set()
            self._permiso, self._respuesta = None, None
            return ok

    def mensaje(self, tipo, texto):
        """Mensaje para el operador en el panel: 'no_hay_caja', 'falla', 'info'."""
        with self.lock:
            self.mensaje_actual = {"tipo": tipo, "texto": texto, "t": time.time()}

    def mensaje_leido(self):
        with self.lock:
            self.mensaje_actual = None
        return True, "ok"

    def ciclo(self, ocupado):
        with self.lock:
            self.ocupado = bool(ocupado)
            if ocupado:
                self.cancelar.clear()
