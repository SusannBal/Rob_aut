"""Protocolo PLC <-> PC por TCP: tramas de 4 bytes [0x5A, seq, bits, chk].
chk = 0x5A ^ seq ^ bits. Cada lado envía su trama cada `periodo` (100 ms por defecto),
aunque nada cambie: sirve de latido. Sin tramas válidas en 500 ms = enlace perdido.
"""
MAGIC = 0x5A
PLC_BITS = {"CajaEnLectura": 0, "ModoCiclico": 1, "ResultadoRecibido": 2, "Emergencia": 3}
RB_BITS = {"Listo": 0, "ResNegro": 1, "ResBlanco": 2, "ResNoSeguro": 3, "RetiroCompleto": 4, "FueraDeZona": 5}


def empaquetar(d, mapa):
    v = 0
    for k, b in mapa.items():
        if d.get(k):
            v |= 1 << b
    return v


def desempaquetar(v, mapa):
    return {k: bool(v >> b & 1) for k, b in mapa.items()}


def codificar(seq, bits):
    seq &= 0xFF
    bits &= 0xFF
    return bytes([MAGIC, seq, bits, MAGIC ^ seq ^ bits])


class Decodificador:
    """Extrae tramas válidas de un flujo TCP; descarta basura y tramas con checksum malo."""

    def __init__(self):
        self.buf = bytearray()
        self.descartados = 0

    def alimentar(self, datos):
        self.buf += datos
        salida = []
        while len(self.buf) >= 4:
            if self.buf[0] != MAGIC:
                del self.buf[0]
                self.descartados += 1
                continue
            _, seq, bits, chk = self.buf[:4]
            if chk == MAGIC ^ seq ^ bits:
                salida.append((seq, bits))
                del self.buf[:4]
            else:
                del self.buf[0]
                self.descartados += 1
        return salida
