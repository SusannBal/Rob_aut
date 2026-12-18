"""Figuras del informe final a partir de datos/*.json (todos medidos o calculados de datos reales)."""
import json, sys, math
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
REPO = '/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio'
sys.path.insert(0, REPO); sys.path.insert(0, '/home/claude/bv/src/brazovision/proyecto_cajas/11_robot_integracion')
from vevas.robot_irb120 import Robot
from vevas.jacobiano import analisis_singularidad
from vevas.rws_cliente import tiempo_movimiento, VLIM_DEG_S_DEFECTO
D = '/home/claude/informe/datos/'; O = '/home/claude/informe/tex/01_img/'
ses, vis, rob, rut = (json.load(open(D + f)) for f in ('sesiones.json', 'vision.json', 'robot.json', 'rutas.json'))
R = Robot()
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5, "legend.fontsize": 6.5,
                     "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.grid": True, "grid.alpha": 0.3, "grid.linewidth": 0.5,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "lines.linewidth": 1.1})
C1, C2, C3, C4, C5, C6 = "#1f4e79", "#c0504d", "#4f8f3a", "#d08c1f", "#7a5195", "#5a5a5a"
W1 = 3.45
def guardar(fig, n): fig.savefig(O + n + ".pdf"); plt.close(fig)

# ---------- F: histograma de brillo de la tapa
fig, ax = plt.subplots(1, 1, figsize=(W1, 1.75))
fo = vis["fotos"]; lec = ses["lecturas_jsonl"]
bins = np.arange(0, 256, 6)
ax.hist([f["V"] for f in fo if f["etiqueta"] == "foto_negra"], bins, color=C6, alpha=.85, label="fotos negras (n=30)")
ax.hist([f["V"] for f in fo if f["etiqueta"] == "foto_blanca"], bins, color=C4, alpha=.85, label="fotos blancas (n=30)")
ax.hist([l["V"] for l in lec if l["color"] == "negro" and "V" in l], bins, histtype="step", color="k", lw=1.2, label="en línea: NEGRO (n=58)")
ax.hist([l["V"] for l in lec if l["color"] == "blanco" and "V" in l], bins, histtype="step", color=C2, lw=1.2, label="en línea: BLANCO (n=36)")
for x, t in ((80, r"$V_{N}=80$"), (170, r"$V_{B}=170$")):
    ax.axvline(x, color=C1, ls="--", lw=.9); ax.text(x + 2, ax.get_ylim()[1] * .9, t, color=C1, fontsize=6.5)
ax.axvspan(80, 170, color=C1, alpha=.07); ax.text(100, ax.get_ylim()[1] * .45, "NO SEGURO", color=C1, fontsize=6.5)
ax.set_xlabel("brillo medio $V$ del 80 % central de la tapa (0–255)"); ax.set_ylabel("cuadros"); ax.legend(loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(.5, 1.32))
guardar(fig, "fig_brillo")

# ---------- F: FPS y ventana adaptativa
fps = [x for x in ses["fps"] if x["ses"].startswith("2026-12-16_162743")]
t0 = fps[0]["t"]
fig, (a, b) = plt.subplots(1, 2, figsize=(W1 * 2.05, 1.4), gridspec_kw={"width_ratios": [2.2, 1], "wspace": .45})
a.plot([(x["t"] - t0) / 60 for x in fps], [x["fps"] for x in fps], color=C1, label="cuadros clasificados/s")
a2 = a.twinx(); a2.plot([(x["t"] - t0) / 60 for x in fps], [x["ms"] for x in fps], color=C2, lw=.8, alpha=.8, label="ms por cuadro"); a2.set_ylabel("ms/cuadro", color=C2); a2.grid(False)
for c in ses["ciclos"]:
    if c["ses"].startswith("2026-12-16_162743") and c["resultado"] == "OK":
        a.axvspan((c["t_lectura"] - t0) / 60, (c["t_fin"] - t0) / 60, color=C4, alpha=.25)
a.text(5.2, 1.2, "← franjas: 2 ciclos del brazo", fontsize=6, color=C4, bbox=dict(fc="white", ec="none", pad=.5))
a.axhline(17.6, color=C6, ls=":", lw=.8); a.text(20, 16.7, "captura sin procesar: 17,6 fps", fontsize=6, color=C6)
a.set_xlabel("tiempo de la sesión real del 16-dic, 16:27 (min)"); a.set_ylabel("fps", color=C1); a.set_ylim(0, 19)
v = np.array(vis["ventana"]); b.plot(v[:, 0], v[:, 1], color=C1); b.plot(v[:, 0], 6.5 / v[:, 0], color=C6, ls=":", lw=.8)
mf = np.median([x["fps"] for x in ses["fps"]]); b.axvline(mf, color=C2, ls="--", lw=.8); b.text(mf + .3, 1.6, f"mediana\n{mf:.1f} fps", color=C2, fontsize=6)
b.set_xlabel("fps"); b.set_ylabel(r"ventana de votos $T_w$ (s)"); b.set_ylim(0, 2.2)
guardar(fig, "fig_fps")

# ---------- F: calibración píxel->mm (afín vs DLT)
h = vis["homografia"]; P = np.array(h["P"]); Q = np.array(h["Q"]); Pr = np.array(h["pred"])
fig, (a, b) = plt.subplots(1, 2, figsize=(W1 * 2.05, 1.55))
a.scatter(P[:, 0], P[:, 1], s=10, color=C1, zorder=3, label="muestras calidad A (n=12)")
a.add_patch(plt.Circle((341, 243), 90, fill=False, ls="--", color=C2, lw=.8)); a.plot(341, 243, "+", color=C2, ms=7)
a.text(341, 243 - 100, "zona de lectura (r = 90 px)", color=C2, ha="center", fontsize=6)
cyc = [c["centrado"]["px"] for c in ses["ciclos"] if c.get("centrado")]
a.scatter([p[0] for p in cyc], [p[1] for p in cyc], s=14, marker="x", color=C4, label="cajas de los ciclos reales", zorder=4)
a.set_xlim(180, 480); a.set_ylim(360, 130); a.set_aspect("equal"); a.set_xlabel("$u$ (px)"); a.set_ylabel("$v$ (px)"); a.legend(frameon=False, loc="lower left", fontsize=5.8)
x = np.arange(len(h["loo"])); b.bar(x - .2, h["afin_loo"], .4, color=C1, label=f"afín 6 GDL: media {h['afin_loo_media_mm']:.1f} mm")
b.bar(x + .2, h["loo"], .4, color=C2, label=f"homografía DLT+SVD 8 GDL: media {h['loo_media_mm']:.1f} mm")
b.axhline(1.5, color="k", ls="--", lw=.8); b.text(11.5, 1.25, "KPI-1: 1,5 mm", ha="right", va="top", fontsize=6, bbox=dict(fc="white", ec="none", pad=.5))
b.set_yscale("log"); b.set_xlabel("muestra dejada fuera"); b.set_ylabel(r"error $\Delta E$ (mm)"); b.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.25), fontsize=5.8); b.set_xticks(x); b.set_ylim(.15, 60)
guardar(fig, "fig_calibracion")

# ---------- F: trayectoria articular del ciclo real (25 %)
c = [x for x in ses["ciclos"] if x["resultado"] == "OK" and x["vel"] == 25][0]
J = np.array([j[1:] for j in c["J"]]); tl = np.array([j[0] for j in c["J"]]) - c["t_lectura"]
q0 = rut["poses"]["inicio_retraido"]; f = 25 / 5.0; vl = [v * f for v in VLIM_DEG_S_DEFECTO]
fs = {k: v - c["t_lectura"] for k, v in c["fases"].items()}
def lspb(qa, qb, T, n=30, frac=0.25):
    tb = frac * T; ts = np.linspace(0, T, n); vc = (np.array(qb) - np.array(qa)) / (T - tb); acc = vc / tb
    out = []
    for t in ts:
        if t < tb: s = .5 * acc * t * t
        elif t <= T - tb: s = .5 * acc * tb * tb + vc * (t - tb)
        else: s = (np.array(qb) - np.array(qa)) - .5 * acc * (T - t) ** 2
        out.append(np.array(qa) + s)
    return ts, np.array(out)
tramos = [(fs["plan"], [q0] + J[:2].tolist(), "al hover"), (fs["hover"] + 3, J[1:3].tolist(), "bajada"),
          (fs["llevar"], J[2:12].tolist(), "levantar y llevar"), (fs["volver"], J[11:].tolist(), "volver")]
fig, ax = plt.subplots(1, 1, figsize=(W1 * 2.05, 1.75))
cols = [C1, C2, C3, C4, C5, C6]
fin_prev = None
for k, (tini, seq, nom) in enumerate(tramos):
    if fin_prev is not None:                       # brazo quieto entre tramos (esperas, pinza)
        for j in range(6): ax.plot([fin_prev[0], tini], [fin_prev[1][j]] * 2, color=cols[j], lw=1.1, ls=(0, (1, 1)))
    t = tini; tt = [t]; qq = [seq[0]]
    for i, (qa, qb) in enumerate(zip(seq[:-1], seq[1:])):
        T = tiempo_movimiento(qb, qa, vl, 2.5, 0.5 if i == 0 else 0.2)
        ts, qs = lspb(qa, qb, T)
        for j in range(6): ax.plot(t + ts, qs[:, j], color=cols[j], lw=1.1, label=f"$q_{j+1}$" if (k == 0 and i == 0) else None)
        t += T; tt.append(t); qq.append(qb)
    fin_prev = (t, seq[-1])
    qq = np.array(qq)
    for j in range(6): ax.scatter(tt[1:], qq[1:, j], s=7, color=cols[j], zorder=5, edgecolor="k", linewidth=.25)
    ax.annotate("", xy=(t, -80), xytext=(tini, -80), arrowprops=dict(arrowstyle="<->", lw=.6, color="k"))
    ax.text((tini + t) / 2, -77, nom + f" ({t - tini:.1f} s)", ha="center", fontsize=5.6)
for k, txt in (("hover", "llega al hover"), ("abajo", "abajo: cierra"), ("soltar_pose", "llega a soltar"), ("abrir", "abre")):
    ax.axvline(fs[k], color="k", lw=.5, ls=":"); ax.text(fs[k] + .2, 93, txt, fontsize=5.6, rotation=90, va="top")
ax.axvline(c["duracion_s"], color="k", lw=.8); ax.text(c["duracion_s"] + .3, -60, f"retiro OK\n{c['duracion_s']} s", ha="left", fontsize=6.2)
ax.set_xlabel("tiempo desde la lectura NEGRO (s) — ciclo real 16-dic 16:28:33, velocidad 25 %"); ax.set_ylabel("ángulo (°)")
ax.legend(ncol=6, frameon=False, loc="upper center", bbox_to_anchor=(.5, 1.17)); ax.set_ylim(-88, 97); ax.set_xlim(-0.5, c["duracion_s"] + 3.2)
guardar(fig, "fig_trayectoria_real")

# ---------- F: rutas de dejado vistas desde arriba + sigma_min a lo largo
alto = rut["alto"]
fig, (a, b) = plt.subplots(1, 2, figsize=(W1 * 2.05, 1.8), gridspec_kw={"width_ratios": [1.1, 1]})
for (x0, y0, x1, y1) in ((502.5, -400, 552.5, 400), (-247.5, -400, -197.5, 400), (-197.5, 350, 502.5, 400), (-197.5, -400, 502.5, -350)):
    a.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, color=C6, alpha=.25, lw=0))
a.text(170, -448, "aros de la mesa (z = 140–190 mm)", fontsize=5.8, ha="center", color=C6)
estilo = {"ensenada": (C1, "-"), "directa": (C2, "--"), "alta_segura": (C3, "-."), "suave": (C4, ":")}
for r in rut["dejado"]:
    qs = np.array(r["pasos"]); dense = []
    for qa, qb in zip(qs[:-1], qs[1:]):
        for s_ in np.linspace(0, 1, 12): dense.append(qa + s_ * (qb - qa))
    dense = np.array(dense)
    pts = np.array([R.fk_tool0(np.radians(q))[:3, 3] * 1000 for q in dense])
    sig = [analisis_singularidad(R, np.radians(q))["sigma_min"] for q in dense]
    col, ls = estilo[r["id"]]
    a.plot(pts[:, 1], pts[:, 0], color=col, ls=ls, label=r["nombre"].split("·")[0].strip()[:22])
    b.plot(np.linspace(0, 1, len(sig)), sig, color=col, ls=ls, label=f"{r['id']}: {r['metricas']['tiempo_c02_s']:.0f} s a 5 %")
a.plot(0, 0, "ks", ms=4); a.text(-25, -40, "base", fontsize=6)
for n, k in (("lectura", "sobre_lectura"), ("destino", "soltar_caja")):
    p = R.fk_tool0(np.radians(rut["poses"][k]))[:3, 3] * 1000; a.plot(p[1], p[0], "o", color="k", ms=3); a.text(p[1] - 15, p[0] - 45, n, fontsize=6, ha="left" if n == "destino" else "right")
a.set_xlabel("$y$ base (mm)"); a.set_ylabel("$x$ base (mm)"); a.set_aspect("equal"); a.invert_xaxis(); a.set_ylim(-470, 560); a.legend(frameon=False, fontsize=5.6, loc="lower right", bbox_to_anchor=(1.0, 0.0))
b.axhline(0.05, color="k", ls="--", lw=.8); b.text(.98, .056, r"aviso $\sigma_{min}=0{,}05$", ha="right", fontsize=6)
b.set_xlabel("avance normalizado de la ruta (alto → soltar → reposo)"); b.set_ylabel(r"$\sigma_{min}(J_s)$"); b.set_ylim(0, .62); b.legend(frameon=False, fontsize=5.6, loc="upper center", ncol=2)
guardar(fig, "fig_rutas")

# ---------- F: tiempos de ciclo
ok = [x for x in ses["ciclos"] if x["resultado"] == "OK"]
fig, (a, b) = plt.subplots(1, 2, figsize=(W1 * 2.05, 1.55), gridspec_kw={"width_ratios": [1.5, 1]})
nombres = [("plan", "hover", "al hover", C1), ("hover", "abajo", "espera + bajada", C4), ("abajo", "llevar", "cerrar pinza", C6),
           ("llevar", "soltar_pose", "levantar y llevar", C2), ("soltar_pose", "volver", "espera + soltar", C5), ("volver", "fin", "volver al reposo", C3)]
for i, cc in enumerate(ok):
    fs_ = dict(cc["fases"], fin=cc["t_fin"]); t0_ = cc["t_lectura"]
    a.barh(i, fs_["plan"] - t0_, left=0, color="#bbbbbb", edgecolor="w", lw=.4, label="lectura → plan" if i == 0 else None)
    for k0, k1, lab, col in nombres:
        a.barh(i, fs_[k1] - fs_[k0], left=fs_[k0] - t0_, color=col, edgecolor="w", lw=.4, label=lab if i == 0 else None)
    a.text(cc["duracion_s"] + .5, i, f"{cc['duracion_s']} s", va="center", fontsize=6)
hh = lambda t: f"{t // 3600:02d}:{t % 3600 // 60:02d}"
a.set_yticks(range(len(ok))); a.set_yticklabels([f"{c['vel']} %  ({hh(c['t_lectura'])})" for c in ok]); a.invert_yaxis()
a.axvline(8, color="k", ls="--", lw=.8); a.text(8.4, -.75, "KPI-2: 8 s", fontsize=6)
a.set_xlabel("tiempo desde la lectura NEGRO (s)"); a.legend(ncol=4, frameon=False, fontsize=5.4, loc="upper center", bbox_to_anchor=(.5, 1.38)); a.set_xlim(0, 47)
aj = rob["ajuste_tv"]; vv = np.linspace(10, 100, 200)
b.plot(vv, aj["a"] + aj["b"] / vv, color=C1, label=fr"ajuste $t={aj['a']:.1f}+{aj['b']:.0f}/v$ ($R^2$={aj['r2']:.3f})")
b.scatter([c["vel"] for c in ok], [c["duracion_s"] for c in ok], color=C2, zorder=4, s=14, label="ciclos reales (n=5)")
b.axvline(50, color=C6, ls=":", lw=.8); b.text(51, 25, "tope GO\n50 %", fontsize=6, color=C6)
b.axhline(8, color="k", ls="--", lw=.8); b.axhline(aj["a"], color=C4, ls="-.", lw=.8); b.text(98, aj["a"] + 1, f"parte fija {aj['a']:.1f} s", ha="right", fontsize=6, color=C4)
b.set_xlabel("velocidad programada $v$ (% de la ficha)"); b.set_ylabel("ciclo (s)"); b.set_ylim(0, 48); b.legend(frameon=False, fontsize=5.6, loc="upper center", bbox_to_anchor=(.5, 1.3))
guardar(fig, "fig_ciclos")

# ---------- F: C02
cc2 = rob["c02"]; fig, ax = plt.subplots(1, 1, figsize=(W1, 1.25))
x = np.arange(6)
ida = [m["vmax"] for m in cc2 if m["tramo"] == "ida"]; vue = [m["vmax"] for m in cc2 if m["tramo"] == "vuelta"]
ax.bar(x - .2, ida, .4, color=C1, label="ida (+5°)"); ax.bar(x + .2, vue, .4, color=C4, label="vuelta (−5°)")
ax.axhline(10, color=C2, ls="--", lw=.8); ax.text(5.6, 10.6, r"$\Delta q/t_{min}=10$ °/s", ha="right", fontsize=6, color=C2)
ax.set_xticks(x); ax.set_xticklabels([f"J{i+1}" for i in x]); ax.set_ylabel(r"$\dot q_{max}$ medida (°/s)"); ax.set_ylim(0, 13)
ax.legend(frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(0, 1.22), fontsize=6)
guardar(fig, "fig_c02")

# ---------- F: matriz de confusión cámara 2
cm = np.array(json.load(open('/home/claude/bv/src/brazovision/proyecto_cajas/14_camara_frontal/modelo_frontal_v1/resultados.json'))["matriz_confusion"])
cl = ["negra", "blanca", "vacía", "desplaz.", "obstruida"]
fig, ax = plt.subplots(1, 1, figsize=(W1 * .62, 1.6)); ax.grid(False)
ax.imshow(cm / cm.sum(1, keepdims=True), cmap="Blues", vmin=0, vmax=1)
for i in range(5):
    for j in range(5): ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=6.5, color="w" if cm[i, j] / cm[i].sum() > .5 else "k")
ax.set_xticks(range(5)); ax.set_xticklabels(cl, rotation=35, ha="right"); ax.set_yticks(range(5)); ax.set_yticklabels(cl)
ax.set_xlabel("predicción"); ax.set_ylabel("real")
guardar(fig, "fig_cam2")
print("ok")

# ---------- F: fotos reales (cámara 1 cruda con ArUco, cámara 1 anotada, cámara 2 zonas)
import cv2
Bc = '/home/claude/bv/src/brazovision/proyecto_cajas/'
ims = [cv2.imread(Bc + '11_robot_integracion/capturas_robot/ensenar_ultima_cruda.jpg'),
       cv2.imread(Bc + '11_robot_integracion/capturas_robot/sesion_cam1_085306/0035_foto_negra_anot.jpg'),
       cv2.imread(Bc + '14_camara_frontal/referencia_maestra/zonas_calibradas.png')]
tit = ["(a) Cám. 1: ArUco fijos de la mesa", "(b) Cám. 1: punto, cuadro verde, centro", "(c) Cám. 2: zonas poligonales"]
fig, axs = plt.subplots(1, 3, figsize=(W1 * 2.05, 1.62))
for a, im, t in zip(axs, ims, tit):
    a.imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)); a.set_title(t, fontsize=6.8); a.axis("off")
axs[1].set_xlim(215, 505); axs[1].set_ylim(420, 150)
guardar(fig, "fig_fotos")
print("fotos ok")
