#!/usr/bin/env python3
"""Aplica un DESFASE a UNA junta (por defecto J1) en las poses enseñadas (poses_robot.json), por un cambio en su calibracion en el robot.
Solo toca esa junta. NO mueve el robot. Por defecto es EN SECO: muestra lo que cambiaria.

  python3 aplicar_offset_j1.py --grados 3.4              # J1, en seco: tabla antes/despues
  python3 aplicar_offset_j1.py --junta 2 --grados 0.8 --aplicar   # J2
  python3 aplicar_offset_j1.py --grados 3.4 --aplicar    # escribe poses_robot.json (copia de seguridad antes)
  python3 aplicar_offset_j1.py --grados -3.4 --aplicar   # deshace el cambio anterior

Poses que se desplazan por defecto (las que apuntan a un lugar de la mesa): sobre_lectura, agarre, sobre_destino, soltar, soltar_caja.
`--tambien cero_alto,inicio_retraido` agrega otras (cero_alto es un paso intermedio con el brazo recogido; inicio_retraido es el reposo).
El signo es el de la junta en el FlexPendant: positivo = el sentido en que crece su valor.
"""
import argparse
import datetime
import json
import os
import shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(AQUI, "poses_robot.json")
POR_DEFECTO = ["sobre_lectura", "agarre", "sobre_destino", "soltar", "soltar_caja"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--junta", type=int, default=1, choices=range(1, 7), help="numero de junta (1..6)")
    ap.add_argument("--grados", type=float, required=True, help="grados a SUMAR a esa junta en esas poses")
    ap.add_argument("--tambien", default="", help="poses extra, separadas por coma")
    ap.add_argument("--solo", default="", help="aplicar SOLO a estas poses (separadas por coma) en vez de la lista por defecto")
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()
    if abs(a.grados) > 10:
        raise SystemExit("desfase mayor que 10 grados: parece un error; revisalo antes de aplicar")
    d = json.load(open(RUTA, encoding="utf-8"))
    nombres = [n.strip() for n in a.solo.split(",") if n.strip()] or POR_DEFECTO
    nombres += [n.strip() for n in a.tambien.split(",") if n.strip()]
    ix = a.junta - 1
    LIM = [(-165, 165), (-110, 110), (-110, 70), (-160, 160), (-120, 120), (-400, 400)][ix]
    print(f"Sumar {a.grados:+g}° a J{a.junta} de {len(nombres)} poses ({'SE ESCRIBE' if a.aplicar else 'en seco'}):")
    for n in nombres:
        q = d["poses"].get(n)
        if q is None:
            print(f"  {n:20s} (no existe)")
            continue
        nuevo = round(q[ix] + a.grados, 3)
        lim = not LIM[0] + 5 <= nuevo <= LIM[1] - 5
        print(f"  {n:20s} J{a.junta} {q[ix]:8.2f} -> {nuevo:8.2f}" + ("   ¡FUERA DE LIMITES!" if lim else ""))
        if lim:
            raise SystemExit("una pose quedaria fuera de limites: no se cambia nada")
    if not a.aplicar:
        print("\n(EN SECO: no se escribio nada. Agrega --aplicar)")
        return 0
    copia = RUTA.replace(".json", f"_antes_offset_j1_{datetime.datetime.now():%Y%m%d_%H%M%S}.json")
    shutil.copy(RUTA, copia)
    for n in nombres:
        if d["poses"].get(n) is not None:
            d["poses"][n][ix] = round(d["poses"][n][ix] + a.grados, 3)
    hist = d.setdefault("offset_j1_historial", [])
    hist.append({"fecha": datetime.datetime.now().isoformat(timespec="seconds"), "junta": a.junta, "grados": a.grados, "poses": nombres,
                 "motivo": f"cambio en la calibracion de J{a.junta} del robot"})
    d["offset_total_deg"] = {f"J{j}": round(sum(h["grados"] for h in hist if h.get("junta", 1) == j), 3) for j in range(1, 7) if any(h.get("junta", 1) == j for h in hist)}
    d.pop("offset_j1_total_deg", None)
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
    print(f"\nEscrito. Copia de seguridad: {os.path.basename(copia)} | desfase acumulado: {d['offset_total_deg']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
