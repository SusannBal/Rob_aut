"""Protocolo TCP entre el PLC S7-1200 (cliente) y la PC Ubuntu (servidor).

Trama de 4 bytes en ambos sentidos, igual que en el bloque FB_Comm_PC:
    byte 0: cabecera fija 0x5A
    byte 1: contador de secuencia (0 a 255)
    byte 2: bits de señales
    byte 3: verificación = byte0 XOR byte1 XOR byte2
"""

CABECERA = 0x5A
LARGO = 4

# Señales PLC -> robot (posición del bit en el byte 2)
BITS_PLC = {
    "PLC_CajaEnLectura": 0x01,
    "PLC_ModoCiclico": 0x02,
    "PLC_ResultadoRecibido": 0x04,
    "PLC_Emergencia": 0x08,
}

# Señales robot -> PLC
BITS_ROBOT = {
    "RB_Listo": 0x01,
    "RB_ResNegro": 0x02,
    "RB_ResBlanco": 0x04,
    "RB_ResNoSeguro": 0x08,
    "RB_RetiroCompleto": 0x10,
    "RB_FueraDeZona": 0x20,
}


def armar_trama(secuencia, senales, mapa):
    """Convierte un diccionario de señales en una trama de 4 bytes."""
    bits = 0
    for nombre, mascara in mapa.items():
        if senales.get(nombre, False):
            bits |= mascara
    secuencia &= 0xFF
    return bytes((CABECERA, secuencia, bits, CABECERA ^ secuencia ^ bits))


def extraer_tramas(buffer, mapa):
    """Saca del buffer (bytearray) todas las tramas válidas.

    TCP no respeta los límites de los mensajes: una trama puede llegar partida
    o varias juntas. Si hay basura, se avanza byte a byte hasta resincronizar.
    Devuelve una lista de diccionarios de señales.
    """
    tramas = []
    while len(buffer) >= LARGO:
        b0, b1, b2, b3 = buffer[:LARGO]
        if b0 == CABECERA and b3 == (b0 ^ b1 ^ b2):
            tramas.append({n: bool(b2 & m) for n, m in mapa.items()})
            del buffer[:LARGO]
        else:
            del buffer[0]
    return tramas
