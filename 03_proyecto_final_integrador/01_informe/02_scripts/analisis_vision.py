"""Análisis de visión con datos reales: brillo de tapa, FPS, lecturas, escala, homografía DLT+SVD propia."""
import sys, os, json, glob, re
import numpy as np, cv2
if not hasattr(cv2.aruco, 'DetectorParameters_create'):
    cv2.aruco.DetectorParameters_create = cv2.aruco.DetectorParameters
    _det = cv2.aruco.ArucoDetector
    cv2.aruco.detectMarkers = lambda g, d, parameters=None: _det(d, parameters).detectMarkers(g)
B = '/home/claude/bv/src/brazovision/proyecto_cajas'
sys.path.insert(0, B + '/05_vision')
import clasificador_camara as C, ver_caja as V
OUT = '/home/claude/informe/datos/vision.json'
res = {}
# 1) Fotos etiquetadas: V y std de la tapa
lado = V.cargar_lado()
fotos = []
for et in ("foto_negra", "foto_blanca", "foto_vacia"):
    for r in sorted(glob.glob(B + f'/11_robot_integracion/capturas_robot/sesion_*/*_{et}.jpg')):
        v, det, g = C.veredicto_cuadro(cv2.imread(r), lado)
        mV = re.search(r"V=(\d+) std=(\d+)", det)
        fotos.append({"etiqueta": et, "veredicto": v, "V": int(mV.group(1)) if mV else None, "std": int(mV.group(2)) if mV else None, "giro": g})
res["fotos"] = fotos
for et in ("foto_negra", "foto_blanca"):
    Vs = [f["V"] for f in fotos if f["etiqueta"] == et and f["V"] is not None]
    Ss = [f["std"] for f in fotos if f["etiqueta"] == et and f["std"] is not None]
    print(et, len(Vs), "V", min(Vs), max(Vs), np.mean(Vs), "std", min(Ss), max(Ss))
# 2) lecturas reales enviadas al PLC (14 y 16 dic)
lec = [json.loads(x) for x in open(B + '/10_puente_tcp/lecturas.jsonl') if x.strip()]
for col in ("negro", "blanco"):
    Vs = [l["V"] for l in lec if l["color"] == col and "V" in l]
    vo = [l["votos"][0] for l in lec if l["color"] == col and "votos" in l]
    print("online", col, len(Vs), "V", min(Vs), max(Vs), round(np.mean(Vs),1), "votos med", np.median(vo), "min", min(vo))
ns = [l for l in lec if l["color"] == "nosafe"]
motivos = {}
for l in ns:
    d = l["detalle"]
    k = ("fuera de zona" if "FUERA de la zona" in d else "sin imagen suficiente" if "sin imagen" in d else
         "sin consenso" if "sin consenso" in d else "otro")
    motivos[k] = motivos.get(k, 0) + 1
print("nosafe motivos", motivos)
res["motivos_nosafe"] = motivos
# 3) escala
L_px = json.load(open(B + '/05_vision/lado_caja.json'))["lado_px"]
res["escala_tapa_mm_px"] = 52.0 / L_px
cal = json.load(open(B + '/11_robot_integracion/camara_robot_camplana_PROVISIONAL_6blancas_L170_similitud.json'))
res["escala_cal_mm_px"] = cal["escala_mm_px"]
print("escala tapa", 52.0 / L_px, "escala calibracion", cal["escala_mm_px"])
# 4) Homografía DLT + SVD propia con las muestras reales de calidad A
import csv
rows = [r for r in csv.DictReader(open(B + '/11_robot_integracion/datos_entrenamiento/robot_camara_muestras.csv'))]
A_ = [r for r in rows if r["calidad"] == "A" and r["px"] and r["punta_X"]]
P = np.array([[float(r["px"]), float(r["py"])] for r in A_]); Q = np.array([[float(r["punta_X"]), float(r["punta_Y"])] for r in A_])
def normalizar(X):
    c = X.mean(0); s = np.sqrt(2) / np.mean(np.linalg.norm(X - c, axis=1))
    return np.array([[s, 0, -s * c[0]], [0, s, -s * c[1]], [0, 0, 1]])
def dlt(p, q):
    """H (3x3) con q ~ H p: matriz A de 2N x 9 y espacio nulo por SVD (sin cv2.findHomography)."""
    Tp, Tq = normalizar(p), normalizar(q)
    ph = (Tp @ np.c_[p, np.ones(len(p))].T).T; qh = (Tq @ np.c_[q, np.ones(len(q))].T).T
    A = []
    for (x, y, _), (u, v, _) in zip(ph, qh):
        A.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        A.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    A = np.array(A)
    _, S, Vt = np.linalg.svd(A)
    Hn = Vt[-1].reshape(3, 3)
    H = np.linalg.inv(Tq) @ Hn @ Tp
    return H / H[2, 2], S, A.shape
def aplicar(H, p):
    ph = (H @ np.c_[p, np.ones(len(p))].T).T
    return ph[:, :2] / ph[:, 2:]
def afin(p, q):
    M = np.c_[p, np.ones(len(p))]; sol, *_ = np.linalg.lstsq(M, q, rcond=None); return sol
H, S, forma = dlt(P, Q)
err_in = np.linalg.norm(aplicar(H, P) - Q, axis=1)
loo_h, loo_a = [], []
for i in range(len(P)):
    m = np.arange(len(P)) != i
    Hi, *_ = dlt(P[m], Q[m]); loo_h.append(float(np.linalg.norm(aplicar(Hi, P[i:i+1])[0] - Q[i])))
    Ai = afin(P[m], Q[m]); loo_a.append(float(np.linalg.norm(np.r_[P[i], 1] @ Ai - Q[i])))
ea = np.linalg.norm(np.c_[P, np.ones(len(P))] @ afin(P, Q) - Q, axis=1)
res["homografia"] = {"n": len(P), "forma_A": forma, "sigmas": S.tolist(), "H": H.tolist(),
    "rmse_in_mm": float(np.sqrt(np.mean(err_in ** 2))), "max_in_mm": float(err_in.max()),
    "loo_media_mm": float(np.mean(loo_h)), "loo_max_mm": float(np.max(loo_h)), "loo": loo_h,
    "afin_rmse_in_mm": float(np.sqrt(np.mean(ea ** 2))), "afin_loo_media_mm": float(np.mean(loo_a)), "afin_loo_max_mm": float(np.max(loo_a)), "afin_loo": loo_a,
    "P": P.tolist(), "Q": Q.tolist(), "pred": aplicar(H, P).tolist()}
# comparación con cv2 SOLO como verificación externa (no se usa en el sistema)
Hcv, _ = cv2.findHomography(P, Q, 0)
res["homografia"]["dif_vs_opencv_mm"] = float(np.max(np.linalg.norm(aplicar(H, P) - aplicar(Hcv / Hcv[2, 2], P), axis=1)))
print("DLT n", len(P), "A", forma, "s9/s8", S[-1] / S[-2], "RMSE in", res["homografia"]["rmse_in_mm"], "LOO", np.mean(loo_h), np.max(loo_h), "afin LOO", np.mean(loo_a), np.max(loo_a), "dif cv", res["homografia"]["dif_vs_opencv_mm"])
# 5) giro J6 vs caja
pares = [(29.2, 36.8), (0.2, 5.8), (-15.5, -8.0), (-30.2, -23.0), (-44.7, -49.8), (14.2, -76.4), (44.0, -33.6)]
res["giro_pares"] = pares
x = np.array([p[0] for p in pares[:5]]); y = np.array([p[1] for p in pares[:5]])
k, b = np.polyfit(x, y, 1); res["giro_fit"] = [float(k), float(b), float(np.max(np.abs(k * x + b - y)))]
print("J6 = %.3f*giro + %.2f, err max %.1f" % (k, b, res['giro_fit'][2]))
# 6) ventana de votos adaptativa
res["ventana"] = [[f, C.ClasificadorCamara.ventana_s(type("o", (), {"fps": f})())] for f in np.linspace(2, 18, 33)]
json.dump(res, open(OUT, "w"), indent=1, default=float)
