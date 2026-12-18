#!/usr/bin/env python3
"""Servidor FALSO para probar el lanzador sin hardware. No abre puertos ni camara.
Imprime lineas y responde a SIGINT (salida limpia, codigo 0). Acepta cualquier argumento.
  --ignora-sigint   simula un servidor colgado que ignora Ctrl+C (el lanzador debe usar SIGTERM)
  --muere-en N      sale con codigo 3 tras N segundos (muerte inesperada)
"""
import signal, sys, time

args = sys.argv[1:]
if "--ignora-sigint" in args:
    signal.signal(signal.SIGINT, signal.SIG_IGN)
muere = float(args[args.index("--muere-en") + 1]) if "--muere-en" in args else None
print("SERVIDOR FALSO listo, args:", " ".join(args), flush=True)
t0, i = time.time(), 0
try:
    while True:
        i += 1
        print(f"linea {i}", flush=True)
        if muere is not None and time.time() - t0 > muere:
            print("Traceback: fallo simulado", file=sys.stderr, flush=True)
            sys.exit(3)
        time.sleep(0.2)
except KeyboardInterrupt:
    print("Ctrl+C recibido, cerrando...", flush=True)
    sys.exit(0)
