#!/usr/bin/env python3
"""Pinza neumatica accionada por una salida digital (DO) de la placa DSQC 652 del IRC5, via RWS, CON VERIFICACION.

Diferencias con PinzaRWS (robot_integracion.py, que se conserva):
  - comprueba antes de escribir que la señal existe, es una DO y NO esta simulada;
  - despues de cada orden LEE la señal y comprueba que cambio (si no, ErrorPinza);
  - tiempos de espera distintos para cerrar y abrir;
  - estado() para consultar sin escribir; por defecto EN SECO (dry_run=True): no escribe nada.
Logica de la valvula (isla del tablero, MICRO 5/2 monoestable): bobina energizada = CIERRA, sin señal = ABRE por resorte.
  -> si se pierde la señal o el aire de control, la pinza ABRE y la caja CAE. No hay sensor de presion ni de agarre.
Tipo "bi" (biestable, dos señales): se activa una y se apaga la otra; conserva el estado si se pierde la señal.
"""
import json
import time

RUTA_BASE = "/rw/iosystem/signals/DeviceNet/d652/"


class ErrorPinza(Exception):
    pass


class PinzaDO:
    def __init__(self, cliente, tipo="mono", senal_cerrar=None, senal_abrir=None, ruta_base=RUTA_BASE,
                 espera_cerrar_s=1.0, espera_abrir_s=0.8, dry_run=True, verificar=True, eco=print, energizada_cierra=True):
        if tipo not in ("mono", "bi"):
            raise ErrorPinza("tipo debe ser 'mono' o 'bi'")
        if not senal_cerrar:
            raise ErrorPinza("falta senal_cerrar (que salida DO maneja la valvula)")
        if tipo == "bi" and not senal_abrir:
            raise ErrorPinza("una valvula biestable necesita senal_abrir")
        self.cliente, self.tipo = cliente, tipo
        self.cerrar_do, self.abrir_do = senal_cerrar, senal_abrir
        self.ruta_base, self.dry_run, self.verificar, self.eco = ruta_base, dry_run, verificar, eco
        self.espera_cerrar_s, self.espera_abrir_s = espera_cerrar_s, espera_abrir_s
        self._estado_simulado = 0
        # valvula monoestable: normalmente bobina energizada = CIERRA. Si al probar resulta al reves (energizar ABRE), poner False
        self.energizada_cierra = energizada_cierra

    # ---- lectura (siempre permitida)
    def _leer(self, senal):
        txt = self.cliente.get(f"{self.ruta_base}{senal}")
        d = json.loads(txt)
        est = d["_embedded"]["_state"][0]
        return est

    def estado(self, senal=None):
        """Valor (0/1) de la DO de cerrar (o de la indicada). En seco devuelve el valor simulado."""
        if self.dry_run and self.cliente is None:
            return self._estado_simulado
        return int(self._leer(senal or self.cerrar_do)["lvalue"])

    def comprobar(self):
        """Lista de problemas antes de usarla (vacia = bien). Solo lee."""
        if self.cliente is None:
            return []
        problemas = []
        for s in filter(None, (self.cerrar_do, self.abrir_do)):
            try:
                est = self._leer(s)
            except Exception as ex:  # noqa: BLE001
                problemas.append(f"{s}: no se pudo leer ({ex})")
                continue
            if est.get("type") != "DO":
                problemas.append(f"{s}: no es una salida digital (tipo {est.get('type')})")
            if est.get("lstate") != "not simulated":
                problemas.append(f"{s}: esta simulada")
        return problemas

    # ---- escritura
    def _set(self, senal, valor):
        etiqueta = "[PINZA SECO] " if self.dry_run else "[PINZA] "
        self.eco(f"{etiqueta}{senal} = {valor}")
        if self.dry_run:
            self._estado_simulado = valor if senal == self.cerrar_do else self._estado_simulado
            return
        codigo, _ = self.cliente.post(f"{self.ruta_base}{senal}?action=set", datos={"lvalue": str(valor)},
                                      que=f"poner {senal}={valor}")
        if codigo not in (200, 204):
            raise ErrorPinza(f"el controlador rechazo {senal}={valor} (HTTP {codigo})")
        if self.verificar:
            t0 = time.monotonic()
            while True:
                leido = int(self._leer(senal)["lvalue"])
                if leido == valor:
                    return
                if time.monotonic() - t0 > 1.0:
                    raise ErrorPinza(f"{senal}: se escribio {valor} pero la lectura dice {leido}")
                time.sleep(0.05)

    def cerrar(self):
        if self.tipo == "bi":
            self._set(self.abrir_do, 0)
        self._set(self.cerrar_do, 1 if self.energizada_cierra else 0)
        time.sleep(0 if self.dry_run else self.espera_cerrar_s)

    def abrir(self):
        if self.tipo == "bi":
            self._set(self.cerrar_do, 0)
            self._set(self.abrir_do, 1)
        else:
            self._set(self.cerrar_do, 0 if self.energizada_cierra else 1)
        time.sleep(0 if self.dry_run else self.espera_abrir_s)
