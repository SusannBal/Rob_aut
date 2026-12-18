"""Lanza el servidor del PC y, cuando escucha, el PLC simulado, en el mismo grupo de procesos (para detenerlos juntos).
Uso: python3 lanzar_par.py --puerto 2000 -- <comando del servidor...>"""
import os
import signal
import socket
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    i = sys.argv.index("--")
    puerto = int(sys.argv[sys.argv.index("--puerto") + 1]) if "--puerto" in sys.argv[:i] else 2000
    srv = subprocess.Popen(sys.argv[i + 1:], stdin=subprocess.DEVNULL)

    def parar(*_):
        srv.terminate()
        try:
            srv.wait(8)
        except subprocess.TimeoutExpired:
            srv.kill()
        sys.exit(0)
    signal.signal(signal.SIGINT, parar)
    signal.signal(signal.SIGTERM, parar)
    t0 = time.time()
    while time.time() - t0 < 40 and srv.poll() is None:
        try:
            socket.create_connection(("127.0.0.1", puerto), timeout=0.3).close()
            break
        except OSError:
            time.sleep(0.3)
    if srv.poll() is not None:
        sys.exit(srv.returncode)
    sys.path.insert(0, AQUI)
    import plc_simulado
    plc_simulado.correr("127.0.0.1", puerto)
    srv.terminate()


if __name__ == "__main__":
    main()
