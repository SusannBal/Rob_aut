# 03 · Comunicación PLC ↔ PC Ubuntu (criterio C de la rúbrica)

Para la encargada del PLC, sin experiencia previa. Aquí: arquitectura, trama, TIA V20 paso a paso, handshake en Ladder, pérdida de enlace, pruebas sin robot y qué hace Robótica.
Archivos: simulador `automatizacion/proyecto_final/comunicacion/simulador_pc_ubuntu.py` (probado en autoprueba local; **no** probado contra un PLC real).

Leyenda: **NO VERIFICADO** = escrito de memoria / sin poder comprobarlo en la documentación Siemens. Se confirma en el laboratorio.

## 1. Arquitectura y red (C1)

```
                 Switch Ethernet (misma subred 192.168.125.0 / 255.255.255.0)
   ┌───────────────┬───────────────────┬──────────────────┬────────────────┐
   │               │                   │                  │                │
 PLC S7-1200     HMI KTP400        PC Ubuntu + ROS      Robot ABB       Laptop (tú)
 .125.30         .125.67           .125.1  (servidor    (a la PC,        .125.31
 CPU 1212C       (PROFINET/S7)     TCP, puerto 2000)    no al PLC)       (simulador)
```

- PLC, HMI y PC van al **mismo switch**, IP fijas, máscara 255.255.255.0, sin gateway.
- Quien escucha (servidor) es la **PC**; el **PLC se conecta** a 192.168.125.1:2000 (conexión «activa»). Así se cumple lo del docente: el puerto debe estar abierto en el receptor.
- Para probar, tu laptop toma el papel de la PC: IP 192.168.125.31 y el simulador escuchando en el 2000. En el PLC cambias solo la IP remota (125.1 ↔ 125.31).

## 2. Decisión de protocolo

| Opción | Pros | Contras |
| --- | --- | --- |
| **TCP con trama fija de 8 bytes (elegida)** | Simple, fiable, ordenada; fácil en Python (`socket`) | Es un flujo: hay que fijar el largo (LEN = 8) |
| UDP | Sin conexión | Pierde datos sin avisar; el handshake necesita fiabilidad |
| Modbus TCP, S7 (snap7) | Estándares | Más librerías y configuración; no hay beneficio aquí |

**Bloques TIA: elijo TCON + TSEND + TRCV** (una sola conexión bidireccional) en vez de TSEND_C + TRCV_C.
- TSEND_C y TRCV_C crean *cada uno su propia conexión* (dos puertos, dos configuraciones) — NO VERIFICADO que puedan compartir una. El simulador y el nodo de la PC usarían dos puertos.
- Con TCON creas la conexión una vez y TSEND/TRCV la comparten por el `ID`. Es un bloque más, pero el cableado de parámetros es el mismo y menos puertos.
- Si el docente exige TSEND_C: los parámetros (CONT, REQ, LEN, DATA, CONNECT) son los mismos que aquí; solo cambia que la conexión se define en *Propiedades ▸ Parámetros de conexión*. El simulador actual no abre el segundo puerto.

## 3. Formato de trama (idéntico en ambos sentidos, 8 bytes)

| Byte | PLC → PC | PC → PLC |
| --- | --- | --- |
| 0 bit .0 | PLC_CajaEnLectura | RB_Listo |
| 0 bit .1 | PLC_ModoCiclico | RB_ResNegro |
| 0 bit .2 | PLC_ResultadoRecibido | RB_ResBlanco |
| 0 bit .3 | PLC_Emergencia | RB_ResNoSeguro |
| 0 bit .4 | reservado | RB_RetiroCompleto |
| 0 bit .5 | reservado | RB_FueraDeZona |
| 0 bits .6-.7 | reservado (0) | reservado (0) |
| 1 | contador de vida PLC (0-255) | contador de vida PC (0-255) |
| 2-7 | 0 | 0 |

Se envía cada 100 ms. Largo fijo = 8: TCP no marca fin de mensaje, y con `LEN = 8` y `ADHOC = FALSE`, TRCV entrega bloques de 8 bytes (NO VERIFICADO el comportamiento exacto si llegan 2 tramas juntas; el simulador manda una cada 100 ms).

## 4. Datos en TIA: DB_Robot y DB_Trama

**DB_Robot** (tus 10 señales, nombres exactos de la rúbrica) + auxiliares:
1. Panel del proyecto ▸ `PLC_1` ▸ *Bloques de programa* ▸ **Agregar nuevo bloque** ▸ *Bloque de datos (DB)* ▸ nombre `DB_Robot` ▸ **Aceptar**.
2. Escribe en la columna *Nombre* (tipo Bool): `PLC_CajaEnLectura`, `PLC_ModoCiclico`, `PLC_ResultadoRecibido`, `PLC_Emergencia`, `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `RB_RetiroCompleto`, `RB_FueraDeZona`.
3. Añade: `ResGuardado` (Int: 0 nada, 1 negro, 2 blanco, 3 no seguro), `VidaTx` (Byte), `VidaRxAnt` (Byte), `ComCaida` (Bool), `ComOK` (Bool).

**DB_Trama** (buffer de bytes para los bloques):
1. Mismo procedimiento, nombre `DB_Trama`. Clic derecho sobre él ▸ **Propiedades ▸ Atributos** ▸ **desmarca «Acceso optimizado al bloque»** ▸ Aceptar (por seguridad con el puntero de TSEND/TRCV; NO VERIFICADO que sea obligatorio con Array de Byte en V4.6).
2. Variables: `Tx` : `Array[0..7] of Byte`, `Rx` : `Array[0..7] of Byte`.

**Cómo sé que salió bien:** compila sin errores y `DB_Robot` muestra 10 Bool con esos nombres.

## 5. Conexión y envío/recepción en TIA V20

### 5.1 IP del PLC
1. *Vista de dispositivos* ▸ clic en el puerto Ethernet verde de la CPU ▸ *Propiedades ▸ General ▸ Interfaz PROFINET [X1] ▸ Direcciones Ethernet*.
2. «Establecer dirección IP en el proyecto»: IP `192.168.125.30`, máscara `255.255.255.0`. Sin router.
3. Anota el **identificador HW** de la interfaz: pestaña *Constantes del sistema* → `Local~PROFINET_interface_1` (suele ser `64`; NO VERIFICADO el número).

### 5.2 Bloque TCON (crea la conexión)
1. En `Main [OB1]` (o un FC `FC_Comm` que llamas desde Main): panel derecho *Instrucciones ▸ Comunicación ▸ Comunicación abierta* ▸ arrastra **TCON** a un segmento.
2. Ventana «Opciones de llamada»: elige **DB individual** (instancia) ▸ nombre `TCON_DB`.
3. Crea un DB `DB_Conn` y dentro una variable `Con` de tipo **`TCON_IP_v4`** (escríbelo en la columna *Tipo*). Rellena los *Valores de arranque*:

| Campo | Valor |
| --- | --- |
| InterfaceId | 64 (el HW id del paso 5.1.3) |
| ID | 16#1 |
| ConnectionType | 16#0B (TCP) |
| ActiveEstablished | TRUE (el PLC inicia) |
| RemoteAddress | 192.168.125.1 (pruebas: .31) — en 4 bytes ADDR[1..4] = 192,168,125,1 |
| RemotePort | 2000 |
| LocalPort | 0 |

4. Conecta TCON: `REQ` ← `ReintentoCon` (ver 5.5), `ID` ← `16#1`, `CONNECT` ← `"DB_Conn".Con`; salidas `DONE` → `"DB_Robot".ComOK`, `BUSY`, `ERROR`, `STATUS` a variables.

### 5.3 TSEND (PLC → PC)
Instrucciones ▸ Comunicación abierta ▸ **TSEND** (DB `TSEND_DB`). Parámetros: `REQ` ← pulso cada 100 ms (5.4), `ID` = 16#1, `LEN` = 8, `DATA` = `"DB_Trama".Tx` (si pide puntero: `P#DB2.DBX0.0 BYTE 8`, con tu número de DB), `DONE/BUSY/ERROR/STATUS` a variables.

### 5.4 TRCV (PC → PLC)
**TRCV** (DB `TRCV_DB`): `EN_R` = TRUE (contacto siempre activo), `ID` = 16#1, `LEN` = 8, `ADHOC` = FALSE, `DATA` = `"DB_Trama".Rx`, salidas `NDR` (datos nuevos), `ERROR`, `STATUS`, `RCVD_LEN`.

### 5.5 Pulso de envío y reintento (Ladder)
- Segmento A: contacto `NOT "T_Tx".Q` → **TON** `T_Tx` (PT = `T#100ms`). `T_Tx.Q` dura un ciclo: úsalo como `REQ` de TSEND y para sumar a la vida: `ADD` `VidaTx + 1 → VidaTx`, luego `MOVE VidaTx → "DB_Trama".Tx[1]`.
- Segmento B (reintento): `NOT "DB_Robot".ComOK` → TON `T_Reint` (`T#3s`); su `Q` va a `REQ` de TCON.
- Codificar bits: en el contacto/bobina escribe `"DB_Trama".Tx[0].%X0` (bit 0 del byte). Ejemplo: contacto `"DB_Robot".PLC_CajaEnLectura` → bobina `"DB_Trama".Tx[0].%X0`; `PLC_ModoCiclico` → `.%X1`; `PLC_ResultadoRecibido` → `.%X2`; `PLC_Emergencia` → `.%X3`. (Acceso `.%Xn` a bits de Byte: soportado en V4.2+, NO VERIFICADO en tu proyecto: si no compila, usa un bloque SCL de 4 líneas: `"DB_Trama".Tx[0] := ...`.)
- Decodificar: contacto `"DB_Trama".Rx[0].%X0` → bobina `"DB_Robot".RB_Listo`; `.%X1` → `RB_ResNegro`; `.%X2` → `RB_ResBlanco`; `.%X3` → `RB_ResNoSeguro`; `.%X4` → `RB_RetiroCompleto`; `.%X5` → `RB_FueraDeZona`.

**Cómo sé que salió bien:** *Compilar* sin errores; tras cargar, `TCON.DONE` = TRUE, `TRCV.NDR` parpadea y `Rx[1]` (vida PC) cambia en la tabla de observación.

## 6. Handshake en Ladder (C2)

Orden (lo lleva la etapa E2 del GRAFCET; aquí solo la parte de comunicación):
1. Caja detenida frente a CW → `SET PLC_CajaEnLectura`.
2. **Guardar resultado** (segmento): contactos `PLC_CajaEnLectura` · `NOT PLC_ResultadoRecibido` · (`RB_ResNegro` OR `RB_ResBlanco` OR `RB_ResNoSeguro`) → ejecutan:
   - `ResGuardado` = 3 si dos bits a la vez (por pares: Negro·Blanco, Negro·NoSeg, Blanco·NoSeg) o si `RB_ResNoSeguro`; =1 solo Negro; =2 solo Blanco. Ponlo en este orden: primero los segmentos de «solo uno», y después uno de «dos o más → 3» que sobrescriba.
   - `SET PLC_ResultadoRecibido` y `RESET PLC_CajaEnLectura`.
3. **Borrado:** `RESET PLC_ResultadoRecibido` cuando `NOT RB_ResNegro` AND `NOT RB_ResBlanco` AND `NOT RB_ResNoSeguro` (la PC ya borró). Entonces E2 usa `ResGuardado` para elegir rama (E3N / E4B / E4D).
4. `PLC_ModoCiclico` y `PLC_Emergencia` se copian de tus variables de modo y de la seta a cada trama (ya van en byte 0).
5. Tiempo de espera `T_Robot`: si pasa sin respuesta → alarma (ver prioridades en guía 01).

**Cómo sé que salió bien:** con el simulador en `--lectura blanco`, en la tabla de observación ves: CajaEnLectura 1 → (2 s) RB_ResBlanco 1 → ResultadoRecibido 1 y CajaEnLectura 0 → RB_ResBlanco 0 → ResultadoRecibido 0. `ResGuardado` = 2.

## 7. Señal de vida y pérdida de comunicación

1. Segmento: contacto `"DB_Trama".Rx[1] <> "DB_Robot".VidaRxAnt` (comparador *Distinto*) → `MOVE Rx[1] → VidaRxAnt` y bobina marca `VidaCambio`.
2. TON `T_Vida`: `IN` = `NOT VidaCambio`, `PT` = `T#2s`. Mientras llegue vida, el TON se reinicia.
3. `ComCaida` = `T_Vida.Q` OR `TRCV.ERROR` OR `NOT ComOK` (bobina).
4. Efecto: `Arranque_Permitido` = `NOT ComCaida` AND `RB_Listo`. Si estando en marcha `ComCaida` OR `NOT RB_Listo` → apagar motores/cilindros, ir a reposo y `SET Alarma_Comunicacion` (se muestra en el HMI y se reconoce con el botón de alarmas). Cuando `ComCaida`, borra `Rx` (`MOVE 0` a cada byte, o `FILL_BLK`), para no actuar con resultados viejos.
5. Reconexión: tras caída, TCON puede exigir antes un **TDISCON** (mismo `ID`) y luego TCON otra vez — NO VERIFICADO; pruébalo con `--cortar-tras`.

**Cómo sé que salió bien:** con `--congelar-vida-tras 30` a los ~32 s se enciende la alarma y el arranque queda bloqueado; con `--sin-listo` no arranca desde el inicio.

## 8. Probar TODO sin robot (con tu laptop)

1. Conecta la laptop y el PLC al switch (o directo con un cable). Windows: *Configuración ▸ Red e Internet ▸ Ethernet ▸ Editar asignación de IP ▸ Manual* ▸ IPv4: `192.168.125.31`, máscara `255.255.255.0`, sin puerta de enlace.
2. Prueba de red: `ping 192.168.125.30` (si falla, firewall/cable/máscara).
3. Firewall: la primera vez Windows pregunta si Python puede recibir conexiones ▸ **Permitir en red privada** (o regla de entrada TCP 2000).
4. En TIA: pon `RemoteAddress` = 192.168.125.31 en `DB_Conn.Con` y recompila/carga. (Para el robot real: 192.168.125.1.)
5. Terminal en la carpeta `comunicacion`: `python simulador_pc_ubuntu.py --lectura secuencia --orden nosegu,blanco,negro --retraso 2` (el IP por defecto 0.0.0.0 escucha en todas).
6. Observa en la consola `PLC conectado desde 192.168.125.30` y los mensajes del handshake. Añade `-v` para ver cada trama en hexadecimal.
7. Sin PLC: `python simulador_pc_ubuntu.py --autoprueba` debe terminar con `estado final: fin`.
8. Pruebas de falla: `--lectura ninguna` (T_Robot), `--lectura doble` (dos bits → no seguro), `--sin-listo`, `--cortar-tras 30`, `--congelar-vida-tras 30`.

**Cómo sé que salió bien:** la consola muestra `PLC_CajaEnLectura=1` cuando tu secuencia detiene la caja y el PLC avanza de rama según el resultado devuelto.

### PLCSIM vs hardware real (honesto)
- **PLCSIM «normal»** (el que abre *Iniciar simulación*): simula el programa, pero **no es fiable para Ethernet real** con tu laptop: no usa tu tarjeta de red para TCP abierto. Lo creo así, NO VERIFICADO en la documentación V20. Sirve para probar lógica **sin** comunicación: usa la tabla de observación (*Tabla de simulación*) y escribe tú `RB_ResBlanco`, etc. (o las variables `Sim_` ya previstas en la tabla de variables).
- **PLCSIM Advanced** tiene adaptador virtual de red y permite TCP con un PC, pero su soporte de S7-1200 depende de versión: NO VERIFICADO si V20 + 1212C FW 4.6 está soportado. Requiere licencia aparte.
- **Camino seguro:** PLC físico por cable con tu simulador. Es lo que la rúbrica exige de todos modos (enlace sin errores).

## 9. Qué hace Robótica en el nodo ROS

- Abre un **servidor TCP** en `0.0.0.0:2000` en la PC 192.168.125.1 (abrir el puerto en el firewall de Ubuntu: `sudo ufw allow 2000/tcp`).
- **Lee** del PLC cada trama de 8 bytes (exactos): byte 0 bits `CajaEnLectura`, `ModoCiclico`, `ResultadoRecibido`, `Emergencia`; byte 1 vida.
- **Escribe** cada 100 ms una trama de 8 bytes: byte 0 con `RB_*`, byte 1 contador de vida que sube en cada envío.
- Reglas: al ver `CajaEnLectura` leer el color y subir **un solo** bit de resultado; mantenerlo hasta ver `ResultadoRecibido`; entonces bajarlo. Negro: tras retirar la caja, `RetiroCompleto` = 1 un par de segundos y `FueraDeZona` = 1 (0 mientras el brazo está en la zona). Con `Emergencia` = 1: abortar, bajar resultados.
- Código entregable y **comentado**. Esqueleto (solo `socket` + `rclpy`; el color viene de su detector):

```python
import socket, struct, threading, time
import rclpy
from rclpy.node import Node

class NodoPLC(Node):
    def __init__(self):
        super().__init__('nodo_plc')
        self.plc = 0; self.vida = 0; self.rb = 0x21   # Listo + FueraDeZona
        threading.Thread(target=self.servidor, daemon=True).start()
        self.create_timer(0.05, self.logica)           # aquí lees tu cámara/ABB

    def servidor(self):
        s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('0.0.0.0', 2000)); s.listen(1)
        while True:
            c, _ = s.accept(); c.settimeout(0.05); buf = b''; t = 0
            try:
                while True:
                    try:
                        d = c.recv(64)
                        if not d: break
                        buf += d
                        while len(buf) >= 8:
                            self.plc = buf[0]; buf = buf[8:]
                    except socket.timeout: pass
                    if time.time() - t > 0.1:
                        t = time.time(); self.vida = (self.vida + 1) % 256
                        c.sendall(struct.pack('8B', self.rb, self.vida, 0,0,0,0,0,0))
            except OSError: pass
            finally: c.close()

    def logica(self):
        if self.plc & 0x01 and not self.rb & 0x0E:   # CajaEnLectura y sin resultado
            pass   # leer color -> self.rb |= 0x02 (negro) / 0x04 (blanco) / 0x08 (no seguro)
        if self.plc & 0x04:                           # ResultadoRecibido -> borrar
            self.rb &= ~0x0E & 0xFF

def main():
    rclpy.init(); rclpy.spin(NodoPLC())
```

Máscaras byte 0 PC→PLC: Listo 0x01, Negro 0x02, Blanco 0x04, NoSeguro 0x08, Retiro 0x10, FueraDeZona 0x20. Para ver la lógica completa del handshake, **copien la de `simulador_pc_ubuntu.py`** (clase `Robot.paso`). Reutilizar de `robotica/.../02_vevas_studio/nodo_rws_ros.py` lo que sirva (no lo he revisado). Acuerden que el color viene de un tópico ROS si ya existe.

**Cómo sé que salió bien:** el mismo PLC que probaste con el simulador funciona con el nodo cambiando solo la IP remota a 192.168.125.1, sin tocar el programa.

## 10. Lista de NO VERIFICADO (confírmalo en el laboratorio)
1. Valor de `InterfaceId` (64) y campos exactos de `TCON_IP_v4` en V20 / FW 4.6.
2. Acceso `.%Xn` a bits de Byte en Ladder y necesidad de DB no optimizado.
3. Comportamiento de TRCV con LEN=8/ADHOC=FALSE si llegan tramas pegadas.
4. Necesidad de TDISCON para reconectar tras caída.
5. PLCSIM normal sin TCP real; PLCSIM Advanced con S7-1200.
6. Que TSEND_C/TRCV_C no puedan compartir una conexión.
