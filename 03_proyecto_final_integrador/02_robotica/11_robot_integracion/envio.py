"""Envio de una orden de movimiento al robot, tolerante al FALSO AVISO «Acuse sin llegada medida».

El IRC5 confirma la llegada (codigo 2) pero la lectura de juntas puede diferir unas centesimas de grado del objetivo
(faltan 0.05-0.1 grados); el cliente VEVAS lo reporta como fallo y cortaba el ciclo (visto el 2026-12-15 a mitad del traslado con la caja
agarrada). Si el robot acuso llegada y faltan <= TOL_LLEGADA_DEG, se acepta. Cualquier otro fallo se devuelve tal cual.
"""
import re

TOL_LLEGADA_DEG = 0.5


def enviar_recorrido(cliente, puntos, **kw):
    """Recorrido CONTINUO (puntos intermedios con zona, sin paradas; el ultimo con fine). Misma tolerancia al falso aviso de llegada."""
    ok, codigo, msg = cliente.enviar_recorrido(puntos, **kw)
    if not ok and "Acuse sin llegada medida" in str(msg):
        m = re.search(r"faltan\s+([\d.]+)", str(msg))
        if m and float(m.group(1)) <= TOL_LLEGADA_DEG:
            return True, 2, f"llegada aceptada (acuse del robot; faltan {m.group(1)} grados)"
    return ok, codigo, msg


def enviar(cliente, q, cancelar=None, **kw):
    ok, codigo, msg = cliente.enviar_objetivo(q, cancelar=cancelar, **kw)
    if not ok and codigo == 2 and "Acuse sin llegada medida" in str(msg):
        m = re.search(r"faltan\s+([\d.]+)", str(msg))
        if m and float(m.group(1)) <= TOL_LLEGADA_DEG:
            return True, 2, f"llegada aceptada (acuse del robot; faltan {m.group(1)} grados)"
    return ok, codigo, msg
