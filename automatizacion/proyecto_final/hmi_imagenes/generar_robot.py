"""Renderiza el ABB IRB 120 en varias poses usando las mallas ROS-Industrial (Apache-2.0)
que ya estan en el repo de Robotica (08_web/03_modelo). Salida: robot_reposo.png, robot_lectura.png, robot_retiro.png
Uso: python generar_robot.py
"""
import json
import struct
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BASE = Path(r"C:\Users\Susann\Documents\UCB\8-SEMESTRE\proy_roborica_automatizacion\git_rob_auto\Rob_aut\robotica\04_hito3_4_control_real\02_vevas_studio\08_web\03_modelo")
OUT = Path(__file__).parent

names = ["base_link", "link_1", "link_2", "link_3", "link_4", "link_5", "link_6"]
align = [np.array(m).reshape(4, 4) for m in json.load(open(BASE / "alineacion.json"))]


def load_stl(path):
    data = path.read_bytes()
    if data[:5] == b"solid" and b"facet" in data[:300]:
        tris = []
        cur = []
        for line in data.decode("ascii", "ignore").splitlines():
            line = line.strip()
            if line.startswith("vertex"):
                cur.append([float(x) for x in line.split()[1:4]])
                if len(cur) == 3:
                    tris.append(cur)
                    cur = []
        return np.array(tris)
    n = struct.unpack("<I", data[80:84])[0]
    arr = np.frombuffer(data, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=n, offset=84)
    return arr["v"].reshape(-1, 3, 3).astype(float)


meshes = []
for i, nm in enumerate(names):
    t = load_stl(BASE / f"{nm}.stl")
    # a coordenadas de mundo en pose cero
    meshes.append(t)

PI = np.pi
DH = ((0.0, -PI/2, 0.290, 0.0), (0.270, 0.0, 0.0, -PI/2), (0.070, -PI/2, 0.0, 0.0),
      (0.0, PI/2, 0.302, 0.0), (0.0, -PI/2, 0.0, 0.0), (0.0, 0.0, 0.072, 0.0))


def matriz_dh(a, al, d, th):
    ct, st, ca, sa = np.cos(th), np.sin(th), np.cos(al), np.sin(al)
    return np.array([[ct, -st*ca, st*sa, a*ct], [st, ct*ca, -ct*sa, a*st], [0, sa, ca, d], [0, 0, 0, 1]])


def marcos(q):
    T = np.eye(4); out = [T.copy()]
    for (a, al, d, off), qi in zip(DH, q):
        T = T @ matriz_dh(a, al, d, qi + off); out.append(T.copy())
    return out


def render(q_deg, fname, elev=24, azim=-58):
    q = np.radians(q_deg)
    fig = plt.figure(figsize=(2.4, 2.4), dpi=100)
    ax = fig.add_subplot(111, projection="3d")
    ax.set_axis_off()
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    F = marcos(q)
    light = np.array([0.4, -0.5, 0.8])
    light /= np.linalg.norm(light)
    for k, tri in enumerate(meshes):
        M = F[k] @ align[k]
        v = np.hstack([tri.reshape(-1, 3), np.ones((tri.shape[0] * 3, 1))]) @ M.T
        tv = v[:, :3].reshape(-1, 3, 3)
        n = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0])
        n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
        shade = 0.35 + 0.65 * np.clip(n @ light, 0, 1)
        if k == 0:
            base = np.array([0.30, 0.34, 0.42])
        elif k in (2, 4):
            base = np.array([0.96, 0.62, 0.14])  # naranja ABB
        else:
            base = np.array([0.93, 0.95, 0.98])
        cols = np.clip(shade[:, None] * base[None, :], 0, 1)
        pc = Poly3DCollection(tv, facecolors=cols, edgecolor="none", linewidth=0)
        ax.add_collection3d(pc)
    ax.set_xlim(-0.35, 0.55)
    ax.set_ylim(-0.45, 0.45)
    ax.set_zlim(0.0, 0.9)
    ax.set_box_aspect((0.9, 0.9, 0.9))
    ax.view_init(elev=elev, azim=azim)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(OUT / fname, transparent=True)
    plt.close(fig)


render([0, 0, 0, 0, 0, 0], "robot_reposo.png")
render([-35, 35, 20, 0, 35, 0], "robot_lectura.png")
render([75, 40, 15, 0, 35, 0], "robot_retiro.png")
print("ok")
