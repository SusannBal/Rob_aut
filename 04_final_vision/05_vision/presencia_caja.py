#!/usr/bin/env python3
"""PRESENCIA de la caja: detecta que la caja DESAPARECIO cuando el brazo ya iba a agarrarla (alguien la retiro).

Se pregunta en 3 momentos y SIEMPRE se devuelve (hay: bool, motivo: str):
  1. en_reposo(centro_px)   brazo en su pose inicial: la camara ve el punto de referencia y el cuadro de la tapa
                            (usa los veredictos del ClasificadorCamara; 'vacio' = no hay caja).
  2. en_hover(centro_px)    pinza QUIETA a 10 mm sobre la tapa: la pinza tapa parte de la caja, asi que no se busca el punto
                            ni el cuadro entero. Se mira el NUCLEO de la huella (disco alrededor del centro, entre los dedos):
                            caja negra = nucleo oscuro, caja blanca = nucleo claro-neutro, sin caja = se ve la BANDA de madera
                            (amarillo saturado). Ademas, la HUELLA mayor (sin contar los pixeles de la pinza) no debe ser banda.
                            Opcional: referencia_hover(centro_px) al llegar y se compara el nucleo con esa referencia.
  3. abajo(centro_px)       tras bajar 35 mm y antes de cerrar la pinza: misma idea con la huella entre los dedos.

REGLA DE SEGURIDAD: sin imagen reciente, sin suficientes cuadros, o cualquier duda -> hay=False (NO cerrar la pinza).
Criterio de hay=True: >= FRAC_CUADROS_OK de los cuadros recientes dicen 'hay' (un cuadro dudoso cuenta como 'no hay').

Fuente de imagen: cam.bgr_hist = deque de (t_monotonic, cuadro BGR crudo 640x480), que llena ClasificadorCamara
(en pruebas, un objeto con bgr_hist y hist). El cuadro se pasa por ver_caja.balance() como hace el clasificador.

Limites conocidos (decirlos siempre):
  - Caja BLANCA + cuerpo blanco de la pinza dentro del nucleo: no se distinguen por color (en la practica la pinza esta a un lado,
    no encima del centro). Mitigacion: referencia_hover() y/o pasar `color=` para exigir el color esperado.
  - Umbrales ajustados con 35 fotos reales de agarre (caja negra/blanca entre los dedos) y fotos de la banda vacia, pero NO hay
    fotos reales con la pinza en hover y SIN caja: ese caso se validó con imagenes sinteticas (caja recortada sobre la banda).
    Ejecutar calibrar_presencia() / calibrar_desde_imagenes() con la camara real y la pinza en hover sin caja.
  - Se asume iluminacion con la banda amarilla saturada (S >= 70); con otra superficie hay que recalibrar MADERA_*.
"""
import re
import time

import cv2
import numpy as np

import ver_caja as V

# ----------------------------------------------------------------------------- umbrales ajustables
EDAD_MAX_S = 0.7            # un cuadro mas viejo que esto no cuenta
MIN_CUADROS = 3             # cuadros recientes minimos para decidir
VENTANA_S = 0.6             # ventana de cuadros recientes
FRAC_CUADROS_OK = 0.8       # fraccion de cuadros que deben decir 'hay'

# reposo (clasificador)
TOL_CENTRO_PX = 40          # el punto visto debe estar a menos de esto del centro esperado
MIN_VEREDICTOS = 5          # veredictos del clasificador en la ventana
FRAC_VEREDICTOS_OK = 0.6

# huella / nucleo (fracciones del lado de la caja en px: cargado de cam.lado, por defecto 88)
LADO_PX_DEFECTO = 88.0
R_NUCLEO = {"hover": 0.30, "abajo": 0.30, "reposo": 0.30}   # radio del nucleo / lado
R_HUELLA = {"hover": 0.42, "abajo": 0.42, "reposo": 0.42}   # radio de la huella / lado

# clases de color (OpenCV: H 0-179, S y V 0-255), sobre el cuadro balanceado
MADERA_H = (12, 40)
MADERA_S_MIN = 70
MADERA_V_MIN = 110
OSCURO_V_MAX = 80
CLARO_S_MAX = 60
CLARO_V_MIN = 150
AZUL_H = (95, 125)
AZUL_S_MIN = 120

NUCLEO_AZUL_MAX = 0.25      # > 25 % de dedos azules en el nucleo: la pinza tapa el centro -> duda
NUCLEO_MADERA_MAX = 0.12    # > 12 % de banda en el nucleo -> se ve la banda -> no hay caja
NUCLEO_CAJA_MIN = 0.75      # >= 75 % oscuro (negra) o claro-neutro (blanca) -> hay caja
NUCLEO_CLARO_MADERA_MAX = 0.05   # la caja blanca exige casi nada de banda en el nucleo
HUELLA_MADERA_MAX = 0.25    # banda > 25 % de la huella (sin contar la pinza) -> no hay caja
REF_DV_MAX = 45.0           # el brillo medio del nucleo no puede cambiar mas de esto respecto a la referencia
REF_TOL_CENTRO_PX = 20      # la referencia solo vale si el centro es parecido


def _mascara_disco(forma, centro, radio):
    yy, xx = np.ogrid[:forma[0], :forma[1]]
    return (xx - centro[0]) ** 2 + (yy - centro[1]) ** 2 <= radio ** 2


def clases_color(bgr_bal):
    """Mascaras booleanas de un cuadro balanceado: madera (banda), oscuro, claro-neutro, azul (dedos de la pinza)."""
    hsv = cv2.cvtColor(bgr_bal, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return {"madera": (h >= MADERA_H[0]) & (h <= MADERA_H[1]) & (s >= MADERA_S_MIN) & (v >= MADERA_V_MIN),
            "oscuro": v < OSCURO_V_MAX,
            "claro": (s < CLARO_S_MAX) & (v > CLARO_V_MIN),
            "azul": (h >= AZUL_H[0]) & (h <= AZUL_H[1]) & (s >= AZUL_S_MIN),
            "v": v}


def medir_huella(bgr_bal, centro_px, lado_px=LADO_PX_DEFECTO, fase="hover"):
    """Fracciones de cada clase en el nucleo y en la huella de la caja alrededor de centro_px (cuadro balanceado)."""
    c = clases_color(bgr_bal)
    nuc = _mascara_disco(bgr_bal.shape[:2], centro_px, R_NUCLEO[fase] * lado_px)
    hue = _mascara_disco(bgr_bal.shape[:2], centro_px, R_HUELLA[fase] * lado_px)
    n = max(int(nuc.sum()), 1)
    m = {k: float(c[k][nuc].sum()) / n for k in ("madera", "oscuro", "claro", "azul")}
    m["v_medio"] = float(c["v"][nuc].mean()) if nuc.any() else 0.0
    m["n_nucleo"] = int(nuc.sum())
    # huella: banda sobre lo que NO es pinza (azul; y lo claro-neutro cuando la caja esperada es negra, que seria el cuerpo blanco)
    no_pinza = hue & ~c["azul"]
    m["n_huella"] = int(hue.sum())
    m["huella_madera"] = float((c["madera"] & no_pinza).sum()) / max(int(no_pinza.sum()), 1)
    m["huella_madera_sin_claro"] = float((c["madera"] & no_pinza & ~c["claro"]).sum()) / max(int((no_pinza & ~c["claro"]).sum()), 1)
    m["huella_oscuro"] = float((c["oscuro"] & hue).sum()) / max(int(hue.sum()), 1)
    return m


def decidir_huella(m, color=None):
    """(hay, clase, motivo) para UN cuadro a partir de medir_huella(). clase: 'negro'|'blanco'|None.
    color: si se da ('negro'|'blanco'), la caja vista debe ser de ese color."""
    if m["n_nucleo"] < 30:
        return False, None, "nucleo de la huella fuera de la imagen o demasiado pequeno"
    if m["azul"] > NUCLEO_AZUL_MAX:
        return False, None, f"los dedos de la pinza tapan el centro ({m['azul'] * 100:.0f} % azul): no se ve la caja"
    if m["madera"] > NUCLEO_MADERA_MAX:
        return False, None, f"se ve la banda de madera en el centro ({m['madera'] * 100:.0f} %): NO HAY CAJA"
    if m["oscuro"] >= NUCLEO_CAJA_MIN:
        clase = "negro"
        if m["huella_madera_sin_claro"] > HUELLA_MADERA_MAX:
            return False, None, f"nucleo oscuro pero {m['huella_madera_sin_claro'] * 100:.0f} % de la huella es banda: duda (sombra o caja movida)"
    elif m["claro"] >= NUCLEO_CAJA_MIN and m["madera"] <= NUCLEO_CLARO_MADERA_MAX:
        clase = "blanco"
        if m["huella_madera"] > HUELLA_MADERA_MAX:
            return False, None, f"nucleo claro pero {m['huella_madera'] * 100:.0f} % de la huella es banda: duda"
    else:
        return False, None, (f"nucleo ni oscuro ni claro-neutro (osc {m['oscuro'] * 100:.0f} %, claro {m['claro'] * 100:.0f} %, "
                             f"banda {m['madera'] * 100:.0f} %): no se puede asegurar que haya caja")
    if color in ("negro", "blanco") and clase != color:
        return False, clase, f"se ve una caja {clase} pero se esperaba {color}"
    return True, clase, f"hay caja {clase} (osc {m['oscuro'] * 100:.0f} %, claro {m['claro'] * 100:.0f} %, banda {m['madera'] * 100:.0f} %)"


class PresenciaCaja:
    def __init__(self, cam, balancear=True, lateral=None):
        """cam: ClasificadorCamara cenital (o un objeto con bgr_hist, hist y lado). balancear=False si los cuadros ya vienen balanceados.
        lateral: presencia_lateral.PresenciaLateral (camara lateral baja). Si se da, es la FUENTE PRINCIPAL de 'hay caja' en
        en_reposo/en_hover/abajo y la cenital solo APOYA: la caja se da por presente solo si la lateral dice HAY y la cenital no ve
        una AUSENCIA clara (banda de madera en el centro / sin punto ni cuadro). Si la lateral dice no/duda/sin imagen -> hay=False
        aunque la cenital vea caja. Sin lateral (None) se usa solo la cenital, como antes."""
        self.lateral = lateral
        self.cam = cam
        self.balancear = balancear
        self.ref = None          # {'centro', 'v_medio', 'clase'}
        self.ultimo = None       # dict de la ultima comprobacion, para el panel/bitacora

    # ------------------------------------------------------------------ utilidades
    def _lado(self):
        return float(getattr(self.cam, "lado", None) or LADO_PX_DEFECTO)

    def _cuadros(self):
        """[cuadro balanceado] de los ultimos VENTANA_S s con edad <= EDAD_MAX_S (vacio si la camara no entrega imagen)."""
        ahora = time.monotonic()
        h = [(t, f) for t, f in list(getattr(self.cam, "bgr_hist", []))
             if ahora - t <= max(VENTANA_S, 0.0) and ahora - t <= EDAD_MAX_S]
        return [V.balance(f) if self.balancear else f for _, f in h]

    def _decidir(self, centro_px, fase, color=None):
        frames = self._cuadros()
        if len(frames) < MIN_CUADROS:
            return self._fin(False, f"camara sin imagen reciente ({len(frames)} cuadros en {VENTANA_S} s): no se puede asegurar la caja", fase)
        res = [decidir_huella(medir_huella(f, centro_px, self._lado(), fase), color) for f in frames]
        n_ok = sum(1 for r in res if r[0])
        if n_ok / len(res) < FRAC_CUADROS_OK:
            motivo = next((r[2] for r in reversed(res) if not r[0]), res[-1][2])
            return self._fin(False, f"{motivo} [{n_ok}/{len(res)} cuadros dicen 'hay']", fase)
        clases = {r[1] for r in res if r[0]}
        if len(clases) > 1:
            return self._fin(False, f"cuadros con color distinto de caja {sorted(clases)}: duda", fase)
        m = medir_huella(frames[-1], centro_px, self._lado(), fase)
        # comparacion con la referencia tomada al llegar al hover (si hay y es del mismo sitio)
        r = self.ref
        if r is not None and np.hypot(r["centro"][0] - centro_px[0], r["centro"][1] - centro_px[1]) <= REF_TOL_CENTRO_PX:
            if abs(m["v_medio"] - r["v_medio"]) > REF_DV_MAX:
                return self._fin(False, f"el centro cambio respecto a la referencia (V {r['v_medio']:.0f} -> {m['v_medio']:.0f}): la caja ya no esta", fase)
            if next(iter(clases)) != r["clase"]:
                return self._fin(False, f"el color de la caja cambio respecto a la referencia ({r['clase']} -> {next(iter(clases))})", fase)
        return self._fin(True, res[-1][2] + f" [{n_ok}/{len(res)} cuadros]", fase, m)

    def _fin(self, hay, motivo, fase, medida=None):
        self.ultimo = {"fase": fase, "hay": hay, "motivo": motivo, "t": time.time(), "medida": medida}
        self._cenital = (hay, motivo)
        return hay, motivo

    @staticmethod
    def _ausencia_clara(motivo):
        """True si el motivo de la cenital indica AUSENCIA clara (no solo duda: pinza tapando, sin imagen, etc.)."""
        return any(k in motivo for k in ("NO HAY CAJA", "ya no esta", "centro es banda"))

    def _combinar(self, fase, hay_c, mot_c):
        """Lateral = principal, cenital = apoyo (ver __init__). Devuelve (hay, motivo) y deja el detalle en self.ultimo."""
        if self.lateral is None:
            return hay_c, mot_c
        try:
            hay_l, mot_l = self.lateral.hay(fase)
        except Exception as e:  # noqa: BLE001
            hay_l, mot_l = False, f"lateral: error {e}"
        if not hay_l:
            return self._fin2(False, f"{mot_l} | cenital: {mot_c}", fase, hay_c, hay_l)
        if not hay_c and self._ausencia_clara(mot_c):
            return self._fin2(False, f"la lateral dice HAY pero la cenital ve AUSENCIA clara: {mot_c} | {mot_l}", fase, hay_c, hay_l)
        apoyo = "cenital confirma" if hay_c else f"cenital sin confirmar ({mot_c})"
        return self._fin2(True, f"{mot_l} | {apoyo}", fase, hay_c, hay_l)

    def _fin2(self, hay, motivo, fase, hay_c, hay_l):
        medida = (self.ultimo or {}).get("medida")
        self.ultimo = {"fase": fase, "hay": hay, "motivo": motivo, "t": time.time(), "medida": medida,
                       "lateral": hay_l, "cenital": hay_c}
        return hay, motivo

    # ------------------------------------------------------------------ API publica
    def en_reposo(self, centro_px, color=None):
        """Brazo en la pose inicial. Con lateral: lateral.hay('reposo') manda y la cenital apoya. Sin ella: la cenital debe ver
        punto + cuadro (veredictos del clasificador) cerca de centro_px."""
        return self._combinar("reposo", *self._reposo_cenital(centro_px, color))

    def _reposo_cenital(self, centro_px, color=None):
        try:
            if hasattr(self.cam, "veredictos_recientes"):
                rec = self.cam.veredictos_recientes(0.8)
            else:
                ahora = time.monotonic()
                rec = [(v, d, g) for t, v, d, g in list(self.cam.hist) if ahora - t <= 0.8]
        except Exception as e:  # noqa: BLE001
            return self._fin(False, f"error leyendo la camara: {e}", "reposo")
        if len(rec) < MIN_VEREDICTOS:
            return self._fin(False, f"camara sin imagen suficiente ({len(rec)} veredictos): no se puede asegurar la caja", "reposo")
        buenos, lejos, vacios = 0, 0, 0
        for v, d, _g in rec:
            if v == "vacio":
                vacios += 1
                continue
            m = re.search(r"centro=\((\d+),(\d+)\)", d)
            if not m:
                continue
            dist = float(np.hypot(int(m.group(1)) - centro_px[0], int(m.group(2)) - centro_px[1]))
            if dist <= TOL_CENTRO_PX:
                if color in ("negro", "blanco") and v in ("negro", "blanco") and v != color:
                    continue
                buenos += 1
            else:
                lejos += 1
        if buenos / len(rec) < FRAC_VEREDICTOS_OK:
            if vacios / len(rec) >= 0.5:
                motivo = f"NO HAY CAJA: sin punto de referencia ni cuadro en {vacios}/{len(rec)} cuadros"
            elif lejos:
                motivo = f"hay una caja pero lejos del centro esperado (>{TOL_CENTRO_PX} px) en {lejos}/{len(rec)} cuadros"
            else:
                motivo = f"caja no confirmada: solo {buenos}/{len(rec)} cuadros con punto y cuadro en el centro esperado"
            return self._fin(False, motivo, "reposo")
        # refuerzo con el color del nucleo, si hay imagen: la banda en el centro contradice al clasificador
        frames = self._cuadros()
        if frames:
            m = medir_huella(frames[-1], centro_px, self._lado(), "reposo")
            if m["madera"] > NUCLEO_MADERA_MAX:
                return self._fin(False, f"el clasificador ve caja pero el centro es banda ({m['madera'] * 100:.0f} %): duda", "reposo")
        return self._fin(True, f"caja a la vista ({buenos}/{len(rec)} cuadros con punto y cuadro)", "reposo")

    def referencia_hover(self, centro_px):
        """Tomar al LLEGAR al hover con la caja todavia presente. True si se guardo; False (y sin referencia) si no se
        ve caja ahora. Las siguientes en_hover()/abajo() cerca de ese centro tambien se comparan con esta referencia."""
        self.ref = None
        hay, motivo = self._decidir(centro_px, "hover")
        if not hay:
            self.ultimo = dict(self.ultimo or {}, motivo="sin referencia: " + motivo)
            return False
        m = self.ultimo["medida"]
        self.ref = {"centro": tuple(centro_px), "v_medio": m["v_medio"], "clase": "negro" if m["oscuro"] >= NUCLEO_CAJA_MIN else "blanco"}
        return True

    def en_hover(self, centro_px, color=None):
        """Pinza quieta a 10 mm sobre la tapa (lateral manda, cenital apoya)."""
        return self._combinar("hover", *self._decidir(centro_px, "hover", color))

    def abajo(self, centro_px, color=None):
        """Tras bajar 35 mm y antes de cerrar la pinza (la caja entre los dedos). Lateral manda, cenital apoya."""
        return self._combinar("abajo", *self._decidir(centro_px, "abajo", color))

    def olvidar_referencia(self):
        self.ref = None

    # ------------------------------------------------------------------ calibracion
    def calibrar_presencia(self, centro_px, con_caja, fase="hover", n=5, espera_s=1.5):
        """Mide con la camara REAL las fracciones del nucleo/huella; devuelve su media. Procedimiento (brazo quieto, pinza en la
        pose que se quiere calibrar, camara libre):
            p = PresenciaCaja(cam)
            a = p.calibrar_presencia((341, 243), con_caja=True,  fase='hover')   # caja puesta
            b = p.calibrar_presencia((341, 243), con_caja=False, fase='hover')   # quitarla (pinza igual)
            print(PresenciaCaja.sugerir_umbrales([a], [b]))
        No cambia las constantes: imprime/devuelve valores para copiarlos a mano al inicio del archivo."""
        t0, medidas = time.monotonic(), []
        while time.monotonic() - t0 < espera_s and len(medidas) < n:
            fr = self._cuadros()
            if fr:
                medidas.append(medir_huella(fr[-1], centro_px, self._lado(), fase))
            time.sleep(0.1)
        if not medidas:
            raise RuntimeError("sin imagen de la camara")
        out = {k: float(np.mean([m[k] for m in medidas])) for k in medidas[0]}
        out["con_caja"] = bool(con_caja)
        return out

    @staticmethod
    def calibrar_desde_imagenes(rutas_con_caja, rutas_sin_caja, centro_px, lado_px=LADO_PX_DEFECTO, fase="hover", balancear=False):
        """Igual que calibrar_presencia pero con fotos guardadas (p. ej. las de capturas_robot, ya balanceadas).
        Devuelve (medidas_con_caja, medidas_sin_caja) para PresenciaCaja.sugerir_umbrales."""
        def medir(rutas):
            out = []
            for r in rutas:
                f = cv2.imread(r)
                if f is not None:
                    out.append(medir_huella(V.balance(f) if balancear else f, centro_px, lado_px, fase))
            return out
        return medir(rutas_con_caja), medir(rutas_sin_caja)

    @staticmethod
    def sugerir_umbrales(con_caja, sin_caja):
        """Con listas de medidas (medir_huella) con caja y sin caja, propone NUCLEO_MADERA_MAX (punto medio entre el maximo de
        banda con caja y el minimo sin caja) y NUCLEO_CAJA_MIN; avisa si no hay margen. Devuelve un texto para copiar a mano."""
        mx_con = max((m["madera"] for m in con_caja), default=0.0)
        mn_sin = min((m["madera"] for m in sin_caja), default=1.0)
        if mx_con >= mn_sin:
            return f"SIN MARGEN: con caja la banda llega a {mx_con:.2f} y sin caja baja hasta {mn_sin:.2f}; cambiar la pose o el criterio"
        txt = f"NUCLEO_MADERA_MAX = {(mx_con + mn_sin) / 2:.2f}   (con caja max {mx_con:.2f}, sin caja min {mn_sin:.2f})"
        if con_caja:
            peor = min(max(m["oscuro"], m["claro"]) for m in con_caja)
            txt += f"; NUCLEO_CAJA_MIN = {max(0.5, peor * 0.9):.2f}   (peor nucleo con caja {peor:.2f})"
        return txt
