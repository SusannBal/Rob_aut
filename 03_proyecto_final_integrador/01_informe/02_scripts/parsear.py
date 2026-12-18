"""Extrae de los registros reales del 16-dic: ciclos, fases, FPS, lecturas. Salida: datos/sesiones.json"""
import re, json, glob, os, sys
B = sys.argv[1]
def s(h): hh,mm,ss = map(int,h.split(':')); return hh*3600+mm*60+ss
out = {"sesiones": [], "ciclos": [], "fps": [], "lecturas": [], "plc": []}
for f in sorted(glob.glob(os.path.join(B, "13_lanzador/sesiones/*_real.log"))):
    L = open(f, encoding="utf-8").read().splitlines()
    vel = re.search(r"--velocidad (\d+)", L[0]); vel = int(vel.group(1)) if vel else None
    out["sesiones"].append({"archivo": os.path.basename(f), "velocidad": vel, "lineas": len(L)})
    cur = None
    for ln in L:
        m = re.match(r"(\d\d:\d\d:\d\d) (.*)", ln)
        if not m: continue
        t, txt = s(m.group(1)), m.group(2)
        mf = re.search(r"camara 1: ([\d.]+) cuadros/s clasificados, (\d+) ms por cuadro \(ventana de votos ([\d.]+) s\)", txt)
        if mf: out["fps"].append({"t": t, "vel": vel, "ses": os.path.basename(f), "fps": float(mf.group(1)), "ms": int(mf.group(2)), "ventana": float(mf.group(3))})
        mp = re.search(r"tramas del PLC=(\d+) \(~([\d.]+)/s\), huecos>0.3 s=(\d+), hueco máx=([\d.]+) s", txt)
        if mp: out["plc"].append({"t": t, "tramas_s": float(mp.group(2)), "huecos": int(mp.group(3)), "hueco_max": float(mp.group(4))})
        ml = re.search(r"LECTURA -> PLC: (\w+) \(\w+\) \| giro=([^ ]+) \| centro=(\[[^\]]*\]|-) \| ciclico=(\w+) \| brazo=(.+)", txt)
        if ml:
            out["lecturas"].append({"t": t, "ses": os.path.basename(f), "color": ml.group(1), "giro": ml.group(2), "centro": ml.group(3), "actua": "ACTUA" in ml.group(5)})
            if "ACTUA" in ml.group(5):
                cur = {"ses": os.path.basename(f), "vel": vel, "t_lectura": t, "fases": {}, "resultado": None}
                out["ciclos"].append(cur)
        if cur and cur["resultado"] is None:
            for clave, pat in [("plan", r"centrado por camara"), ("hover", r"sobre la caja: espero"), ("abajo", r"abajo: CERRAR"),
                               ("llevar", r"levantar y llevar a un costado: recorrido"), ("soltar_pose", r"en la pose de soltar"),
                               ("abrir", r"SOLTAR: abrir"), ("volver", r"volver al reposo: recorrido")]:
                if re.search(pat, txt) and clave not in cur["fases"]: cur["fases"][clave] = t
            mc = re.search(r"centrado por camara: caja en pixel \((\d+), (\d+)\) -> hover desplazado dx=([+-][\d.]+) mm, dy=([+-][\d.]+) mm", txt)
            if mc: cur["centrado"] = {"px": [int(mc.group(1)), int(mc.group(2))], "dx": float(mc.group(3)), "dy": float(mc.group(4))}
            mg = re.search(r"caja con giro ([+-]?\d+) grados -> J6 = ([\d.-]+); ~(\d+) s de movimiento", txt)
            if mg: cur["giro"], cur["j6"], cur["t_modelo"] = int(mg.group(1)), float(mg.group(2)), int(mg.group(3))
            if "retiro OK" in txt: cur["resultado"], cur["t_fin"] = "OK", t
            if "FALLA DEL ROBOT" in txt: cur["resultado"], cur["t_fin"], cur["motivo"] = "FALLA", t, txt.split("FALLA DEL ROBOT:")[1].strip()[:160]
            mj = re.search(r"\[SOBRE-CAJA REAL\] [^:]+: J=\[([^\]]+)\]", txt)
            if mj: cur.setdefault("J", []).append([t] + [float(x) for x in mj.group(1).split(",")])
for c in out["ciclos"]:
    if c.get("t_fin"): c["duracion_s"] = c["t_fin"] - c["t_lectura"]
lec = [json.loads(x) for x in open(os.path.join(B, "10_puente_tcp/lecturas.jsonl"), encoding="utf-8") if x.strip()]
out["lecturas_jsonl"] = lec
json.dump(out, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
for c in out["ciclos"]: print(c["ses"], c["vel"], c["resultado"], c.get("duracion_s"), c.get("fases"), c.get("centrado"), c.get("motivo","")[:80])
import statistics as st
print("fps n", len(out["fps"]), "mediana", st.median(x["fps"] for x in out["fps"]), "min", min(x["fps"] for x in out["fps"]), "max", max(x["fps"] for x in out["fps"]))
print("ms mediana", st.median(x["ms"] for x in out["fps"]))
print("plc tramas/s mediana", st.median(x["tramas_s"] for x in out["plc"]), "hueco max", max(x["hueco_max"] for x in out["plc"]))
from collections import Counter
print("lecturas logs", Counter(x["color"] for x in out["lecturas"]))
print("jsonl", len(lec), Counter(x["color"] for x in lec), lec[0]["hora"], lec[-1]["hora"])
