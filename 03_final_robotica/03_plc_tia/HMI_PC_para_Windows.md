# HMI en el PC: qué necesita Windows (TIA Portal) para que el panel vea y maneje el PLC

Objetivo del usuario (2026-12-15): desde el panel web del PC poder **ver toda la lógica del PLC** (entradas, salidas, etapas, temporizadores) y **manejarlo** (modo cíclico/normal, marcha/paro de la banda, reset de fallas). Hoy el enlace TCP solo lleva 4 bits PLC→PC y 6 bits PC→PLC, así que el PC no ve ni controla nada más. Hay dos caminos; pueden convivir.

## Regla de seguridad (no negociable)
- El **paro de emergencia físico (NC) sigue cableado y con prioridad**. El PC nunca puede levantar una emergencia ni saltarse un enclavamiento del PLC.
- Los comandos del PC son **solicitudes**: el PLC decide si las acepta (enclavamientos, modo, estado). Cada comando lleva un **latido** (el PC lo refresca cada 100–200 ms; sin latido el PLC ignora los comandos y vuelve a su estado seguro).
- Probar con el docente presente.

## Camino A · más bits en el mismo enlace TCP (el más simple de probar)
Hoy la trama es `[0x5A, seq, bits, chk]` con 1 byte de bits por sentido. Ampliar a **2 bytes de bits** (o una segunda trama) **sin romper la actual**.
PC→PLC (comandos, nuevos): `Cmd_ModoCiclico_Solicitado`, `Cmd_Marcha`, `Cmd_Paro`, `Cmd_ResetFalla`, `Cmd_Latido` (los 6 de siempre no cambian).
PLC→PC (estado, nuevos): `Est_MA`, `Est_MB`, `Est_MC` (motores), `Est_CW`, `Est_CZ`, `Est_CX` (cilindros), `Est_P1..P6` (sensores), `Est_Marcha`, `Est_Falla`, y un `Est_Etapa` (SInt/Byte con el número de etapa del GRAFCET). Con 4–5 bytes de estado se ve toda la lógica.
**Qué hace el PC (yo):** ampliar `protocolo.py` y `servidor_pc.py` y mostrarlo en el panel («Lógica del sistema» y HMI). **Qué hace Windows:** ampliar el bloque `FB_Comm_PC` (TSEND/TRCV) con los bytes nuevos y mapearlos a las variables del programa.

## Camino B · acceso directo por S7 (PUT/GET) a un DB del PLC
1. En la CPU: *Propiedades → Protección y seguridad → Mecanismos de conexión* → marcar **«Permitir acceso vía comunicación PUT/GET del interlocutor remoto»**. (Reduce la seguridad de la CPU: hacerlo solo en la red del laboratorio, con el docente.)
2. Crear un **DB global sin acceso optimizado** (desmarcar «Acceso optimizado al bloque»), p. ej. `DB_HMI_PC`, con esta estructura (los offsets se leen en la vista compilada):
   - **Estado (el PC solo lee):** `Etapa : Int`, `Modo_Ciclico : Bool`, `Marcha : Bool`, `Falla : Bool`, `CodigoFalla : Int`, sensores `P1..P6 : Bool`, motores `MA, MB, MC : Bool`, cilindros `CW, CZ, CX : Bool`, temporizadores `T_Lectura_ET, T_Robot_ET, ... : Time` (tiempo transcurrido) y los bits del enlace con el robot.
   - **Comandos (el PC escribe):** `Cmd_ModoCiclico : Bool`, `Cmd_Marcha : Bool`, `Cmd_Paro : Bool`, `Cmd_ResetFalla : Bool`, `Latido_PC : Int` (el PC lo incrementa).
3. En el programa: el PLC **combina** el comando del PC con su lógica y enclavamientos (por ejemplo `ModoCiclico := HMI_local OR (Cmd_ModoCiclico AND Latido_ok)`), y vigila el latido con un TON.
4. Pasar a Linux: IP del PLC (hoy 192.168.125.30 según el enlace; confirmar), rack 0 / slot 1 y el número de DB. En el PC se usa la biblioteca `python-snap7` (hoy NO instalada; se instala con `pip install python-snap7`, previa autorización).
**Ventaja:** ver y escribir cualquier variable sin tocar el protocolo TCP. **Inconveniente:** hay que habilitar PUT/GET y fijar la estructura del DB.

## Lo que ya puedo mostrar sin cambios en el PLC
La pestaña «Lógica del sistema» del panel dibuja el handshake y el GRAFCET con los 10 bits que sí llegan hoy, y marca como **«inferido»** todo lo que el PC no ve (sensores, cintas, cilindros, temporizadores internos). Con el Camino A o B esos «inferidos» pasan a ser **medidos**.

## Preguntas para Windows
1. ¿Prefieren el Camino A (bits en el TCP) o el B (DB con PUT/GET)?
2. ¿Qué variables del programa corresponden a: etapa actual del GRAFCET, falla, motores, cilindros y sensores?
3. ¿El modo cíclico lo fija hoy el HMI físico o un interruptor? ¿Se acepta un segundo origen (el PC) o debe seguir siendo local?
4. ¿Qué temporizadores quieren ver (T_Lectura, T_CZ, T_Fin, T_Vigilancia, T_Robot)?
