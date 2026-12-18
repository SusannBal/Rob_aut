"""Robótica con datos reales: FK de poses, sigma, Pieper vs LM, modelo de tiempos, ajuste t(v), C02."""
import sys, json, math
import numpy as np
REPO = '/home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio'
sys.path.insert(0, REPO); sys.path.insert(0, '/home/claude/bv/src/brazovision/proyecto_cajas/11_robot_integracion')
from vevas.robot_irb120 import Robot
from vevas import pieper
from vevas.jacobiano import analisis_singularidad, jacobiano, errores_jacobiano
from vevas.rws_cliente import tiempo_movimiento, VLIM_DEG_S_DEFECTO
import prueba_sobre_caja as P
R = Robot()
D = '/home/claude/informe/datos/'
rut = json.load(open(D + 'rutas.json')); ses = json.load(open(D + 'sesiones.json'))
ps = rut["poses"]; res = {}
# 1) poses: posicion de brida y sigma_min
tab = {}
for k in ("inicio_retraido", "sobre_lectura", "agarre", "cero_alto", "sobre_destino", "soltar_caja"):
    q = np.radians(ps[k]); T = R.fk_tool0(q); a = analisis_singularidad(R, q)
    tab[k] = {"q": ps[k], "p_mm": (T[:3, 3] * 1000).round(1).tolist(), "sigma_min": a["sigma_min"], "cond": a["condicion"], "detJ": a["det_J"]}
    print(k, tab[k]["p_mm"], round(a["sigma_min"], 4), round(a["condicion"], 1))
res["poses"] = tab
# 2) Pieper (propio, Hito 2) vs IK numerica LM en las poses REALES del ciclo (hover y abajo del log)
c = [x for x in ses["ciclos"] if x["resultado"] == "OK" and x["vel"] == 25][0]
Js = [j[1:] for j in c["J"]]
comp = []
for nombre, q in (("hover", Js[1]), ("abajo", Js[2])):
    T = R.fk_tool0(np.radians(q))
    sol = pieper.resolver(R, T, np.radians(q))
    ramas = sol.get("ramas", [])
    best = None
    for r in ramas:
        qq = getattr(r, "q", None) if not isinstance(r, dict) else r.get("q")
        if qq is None: continue
        d = float(np.max(np.abs(np.degrees(np.array(qq)) - np.array(q))))
        ep = float(np.linalg.norm(R.fk_tool0(np.array(qq))[:3, 3] - T[:3, 3]) * 1000)
        if best is None or d < best[0]: best = (d, ep, np.degrees(qq).tolist())
    comp.append({"pose": nombre, "q_lm": q, "n_ramas": len(ramas), "dif_max_deg": best[0] if best else None, "e_p_mm": best[1] if best else None, "q_pieper": best[2] if best else None})
    print(nombre, "ramas", len(ramas), "dif max deg vs LM", best[0] if best else None, "e_p", best[1] if best else None)
res["pieper_vs_lm"] = comp
# bajada: deriva lateral de la brida al interpolar en juntas hover->abajo
qa, qb = np.array(Js[1]), np.array(Js[2]); pa = R.fk_tool0(np.radians(qa))[:3, 3]; pb = R.fk_tool0(np.radians(qb))[:3, 3]
der = []
for s in np.linspace(0, 1, 51):
    p = R.fk_tool0(np.radians(qa + s * (qb - qa)))[:3, 3]
    lin = pa + s * (pb - pa); der.append(float(np.linalg.norm(p - lin) * 1000))
res["bajada"] = {"dz_mm": float((pa[2] - pb[2]) * 1000), "dxy_mm": float(np.linalg.norm((pb - pa)[:2]) * 1000), "deriva_max_mm": max(der)}
print("bajada", res["bajada"])
# 3) Jacobiano: verificacion analitico vs diferencias finitas en el hover
e = errores_jacobiano(R, np.radians(Js[1])); res["jac_err"] = {k: float(v) for k, v in e.items() if isinstance(v, (int, float))}
print("jac err", res["jac_err"])
# 4) Modelo de tiempo del RAPID sobre la secuencia REAL ejecutada y comparación con lo medido
def seq_tiempo(seq, f, tmin_first=0.5, tz=0.2):
    vl = [v * f for v in VLIM_DEG_S_DEFECTO]   # VLIM defecto = 5 % de la ficha; f = vel/5
    return sum(tiempo_movimiento(b, a, vl, 2.5, tz if i > 0 else tmin_first) for i, (a, b) in enumerate(zip(seq[:-1], seq[1:])))
modelo = []
for cc in ses["ciclos"]:
    if cc["resultado"] != "OK": continue
    f = cc["vel"] / 5.0
    J = [j[1:] for j in cc["J"]]
    q0 = ps["inicio_retraido"]
    hover_tr = [q0] + J[:1] if True else None
    # tramos: reposo->hover (puntos logueados antes de 'sobre la caja'), hover->abajo, abajo->...->soltar, soltar->...->reposo
    tA = seq_tiempo([q0] + J[:2], f); tB = seq_tiempo(J[1:3], f); tC = seq_tiempo(J[2:12], f); tD = seq_tiempo(J[11:], f)
    tm = tA + tB + tC + tD
    fs = cc["fases"]; med = {"A": fs["hover"] - fs["plan"], "B": fs["abajo"] - fs["hover"] - 3, "C": fs["soltar_pose"] - fs["llevar"], "D": cc["t_fin"] - fs["volver"]}
    print("  tramos modelo", [round(x,1) for x in (tA,tB,tC,tD)], "medido", med)
    pausas = 3.0 + 2.0
    modelo.append({"tramos_modelo": [tA, tB, tC, tD], "tramos_medidos": med, "vel": cc["vel"], "medido_s": cc["duracion_s"], "modelo_mov_s": tm, "pausas_s": pausas, "fases": cc["fases"], "t_lectura": cc["t_lectura"]})
    print("vel", cc["vel"], "medido", cc["duracion_s"], "modelo mov", round(tm, 1), "+pausas", pausas)
res["modelo_tiempos"] = modelo
v = np.array([m["vel"] for m in modelo], float); t = np.array([m["medido_s"] for m in modelo], float)
A = np.c_[np.ones_like(v), 1 / v]; (a0, b0), *_ = np.linalg.lstsq(A, t, rcond=None)
res["ajuste_tv"] = {"a": float(a0), "b": float(b0), "r2": float(1 - np.sum((A @ [a0, b0] - t) ** 2) / np.sum((t - t.mean()) ** 2)),
                    "t50": float(a0 + b0 / 50), "t100": float(a0 + b0 / 100)}
print("ajuste t = %.2f + %.1f/v  R2=%.3f  t(50)=%.1f" % (a0, b0, res['ajuste_tv']['r2'], res['ajuste_tv']['t50']))
# 5) C02
c02 = json.load(open('/home/claude/bv/src/brazovision/datos_reales/evidencia_c02_2026-12-16.json'))
mov = [m for m in c02["movimientos"] if "vmax_deg_s" in m]
res["c02"] = [{"junta": m["junta"], "tramo": m["tramo"], "vmax": m["vmax_deg_s"][m["junta"] - 1], "t_esp": m["t_esperado_s"], "t_obs": m["duracion_observada_s"], "periodo": m["periodo_medio_s"]} for m in mov]
res["c02_stream"] = c02["streaming"]
res["c02_vlim"] = c02["vlim_deg_s"]
for x in res["c02"]: print(x)
json.dump(res, open(D + 'robot.json', 'w'), indent=1, default=float)
