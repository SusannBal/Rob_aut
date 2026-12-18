#!/usr/bin/env python3
"""Adaptacion a la ILUMINACION del clasificador de cajas (tarea C). Regla de oro: ante la duda -> 'nosafe'.

Problemas reales de 2026-12-15:
  1. Luz nublada: el punto blanco de 4 mm quedo por debajo de 170 de brillo y con < 8 px de area -> se descarto -> "sin caja".
  2. Luz fuerte: la tapa negra se vio gris con reflejos (anillo del punto > 90) -> el punto se descarto o la tapa dio std > 35.

Cambios (cada uno documentado donde se usa):
  A. ver_caja._puntos(relajado=True) / ver_caja.detectar_puntos: SEGUNDO intento, solo si el criterio original no da un
     veredicto de color. Busca el punto por CONTRASTE LOCAL (>= 70 niveles sobre su anillo, en vez del 170 absoluto), area >= 5 px
     y anillo <= 135 (antes <= 90). El criterio original queda intacto y siempre va primero.
  B. decidir_robusto(): SOLO caja negra. La tapa se mide con MEDIANA y desviacion robusta (MAD) y se tolera una MINORIA (<= 10 %)
     de pixeles de reflejo, exigiendo >= 80 % de tapa oscura y media <= 90. Mismo umbral de brillo (V<80): solo se evita que unos
     pixeles de brillo especular estropeen la media/std. La caja blanca conserva la regla original (ver decidir_robusto).
  C. exposicion_sugerida(): corrige la exposicion de la camara DENTRO de un rango seguro [EXP_MIN, EXP_MAX], por pasos pequenos
     y solo con la mesa sin caja (opt-in: ClasificadorCamara(auto_exposicion=True); apagado por defecto porque cambiar la
     exposicion mueve la calibracion fina).
  D. clasificar_nivel_luz(): informa de 'baja' / 'normal' / 'fuerte' (para el panel y para decidir C).

Constantes ajustables abajo. Nada de esto afloja los umbrales V_NEGRO_MAX / V_BLANCO_MIN / STD_MAX del clasificador.
"""
import numpy as np

# --- B. tapa robusta ---
FRAC_REFLEJO_MAX = 0.10       # como mucho el 10 % de la tapa negra puede ser reflejo (pixeles > 170)
FRAC_OSCURO_MIN = 0.80        # y al menos el 80 % debe ser realmente oscuro (< 80)
MEDIA_NEGRO_MAX = 90.0        # aunque la mediana sea < 80, la media no puede pasar de 90 (muchos reflejos = duda)
STD_ROB_NEGRO_MAX = 25.0
MIN_PIXELES = 50

# --- C. exposicion segura ---
EXP_MIN = 40
EXP_MAX = 110
EXP_PASO = 10
SATURADO_MAX = 0.20           # > 20 % de pixeles a 250+ en la mesa vacia = sobreexpuesta -> bajar
P97_MIN_CRUDO = 150           # percentil 97 de gris CRUDO por debajo = muy oscura (nublado) -> subir

# --- D. nivel de luz (sobre el cuadro CRUDO, sin balance de blancos) ---
P97_LUZ_BAJA = 170
SATURADO_LUZ_FUERTE = 0.10


def estadisticos_tapa(pixeles_gris):
    """dict con mediana, std robusta (1.4826*MAD), media y fracciones de pixeles brillantes (>170) y oscuros (<80)."""
    p = np.asarray(pixeles_gris, np.float32).ravel()
    if p.size < MIN_PIXELES:
        return None
    med = float(np.median(p))
    mad = float(np.median(np.abs(p - med)))
    return {"mediana": med, "std_rob": 1.4826 * mad, "media": float(p.mean()),
            "frac_brillante": float((p > 170).mean()), "frac_oscuro": float((p < 80).mean()), "n": int(p.size)}


def decidir_robusto(tapa, tipo_punto, v_negro_max, v_blanco_min, std_max):
    """('negro', motivo) si la tapa es CLARAMENTE negra y solo la estropean unos reflejos; None si hay cualquier duda.

    Solo se llama cuando el criterio clasico (media + std) no dio color. Condiciones (TODAS):
      punto blanco, mediana < v_negro_max, std robusta <= 25, media <= 90, >= 80 % de la tapa oscura (< 80)
      y reflejos (pixeles > 170) <= 10 %.
    Solo para la caja NEGRA: el brillo especular (luz fuerte) es lo que hace gris/ruidosa una tapa negra. Una tapa BLANCA con
    sombras u objetos encima NO se rescata (mide el 2026-12-15 en la mesa vacia: una mancha clara con 4 % de pixeles oscuros daba
    std 42 y un 'blanco' falso si se usaba la std robusta); por eso para el blanco siempre se mantiene la regla original."""
    if tapa is None or tipo_punto != "blanco":
        return None
    if (tapa["mediana"] < v_negro_max and tapa["std_rob"] <= STD_ROB_NEGRO_MAX and tapa["media"] <= MEDIA_NEGRO_MAX
            and tapa["frac_oscuro"] >= FRAC_OSCURO_MIN and tapa["frac_brillante"] <= FRAC_REFLEJO_MAX):
        return "negro", (f"mediana={tapa['mediana']:.0f} stdrob={tapa['std_rob']:.0f} media={tapa['media']:.0f} "
                         f"oscuro={tapa['frac_oscuro'] * 100:.0f}% reflejos={tapa['frac_brillante'] * 100:.0f}%")
    return None


def estadisticos_escena(frame_bgr):
    """Sobre un cuadro CRUDO: percentil 97 de gris y fraccion de pixeles saturados (>= 250)."""
    g = frame_bgr if frame_bgr.ndim == 2 else (frame_bgr.astype(np.float32) @ np.array([0.114, 0.587, 0.299], np.float32))
    return {"p97": float(np.percentile(g, 97)), "saturado": float((g >= 250).mean())}


def clasificar_nivel_luz(est):
    if est["saturado"] > SATURADO_LUZ_FUERTE:
        return "fuerte"
    if est["p97"] < P97_LUZ_BAJA:
        return "baja"
    return "normal"


def exposicion_sugerida(est, exp_actual, exp_min=EXP_MIN, exp_max=EXP_MAX, paso=EXP_PASO):
    """Exposicion a fijar (dentro de [exp_min, exp_max], un paso cada vez). Sobreexpuesta -> baja; muy oscura -> sube.
    Si ya esta bien (o fuera del rango seguro y no se puede mejorar) devuelve exp_actual: no toca nada."""
    nueva = exp_actual
    if est["saturado"] > SATURADO_MAX:
        nueva = exp_actual - paso
    elif est["p97"] < P97_MIN_CRUDO:
        nueva = exp_actual + paso
    return int(min(max(nueva, exp_min), exp_max)) if nueva != exp_actual else int(exp_actual)
