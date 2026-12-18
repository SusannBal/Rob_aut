"""Velocidad PROGRAMABLE del brazo (parche «velocidad programable» del repo VEVAS; ver velocidad_mas_alta/).

El modulo del controlador tiene un TOPE fijo (50 % de la ficha ABB, verificado por C02) y un factor vvPcVel (0.1..1) que fija la PC; el RAPID lo
recorta a ese rango, asi que la PC solo puede BAJAR la velocidad respecto del tope. Sin escribir nada el brazo va al 5 % (vvPcVel = 0.1).
Aqui se programa la velocidad efectiva (5..50 % de la ficha) y se respeta el TOPE DEL GO DE HOY: sin GO de hoy no se sube de 5 %.
"""
import datetime
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import prueba_sobre_caja as P  # noqa: E402

PCT_MIN, PCT_TOPE_MODULO = 5.0, 50.0


def go_tope():
    """Tope de velocidad (% de la ficha) del GO de HOY; None si no hay GO de hoy o no es GO."""
    try:
        go = json.load(open(os.path.join(P.REPO, "GO_VEVAS.json")))
    except (OSError, ValueError):
        return None
    if go.get("decision") != "GO" or go.get("fecha") != datetime.date.today().isoformat():
        return None
    try:
        return float(go.get("velocidad_max_pct"))
    except (TypeError, ValueError):
        return None


def fijar(cliente, pct):
    """Programa la velocidad efectiva en % de la ficha. Devuelve el valor leido de vuelta. No mueve el brazo."""
    if not hasattr(cliente, "fijar_velocidad_pct"):
        raise RuntimeError("el repo VEVAS no tiene el parche de velocidad programable (velocidad_mas_alta/): sin el, el brazo va al tope del modulo instalado")
    pct = float(pct)
    if pct > PCT_MIN:
        tope = go_tope()
        if tope is None:
            raise RuntimeError("no hay GO de hoy: no se sube de 5 %. Crear el GO con el docente (crear_go.py).")
    else:
        tope = None
    real = cliente.fijar_velocidad_pct(pct, tope_go_pct=tope)
    P.FACTOR_VEL = real / PCT_MIN                      # las estimaciones de tiempo siguen la velocidad programada (1.0 = 5 %)
    return real
