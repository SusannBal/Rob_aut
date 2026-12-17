> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# Diseño de la comunicación PLC <-> PC (TIA V20, S7-1200 CPU 1212C FW V4.6, Ladder)

Complementa `docs/guia_maestra/aprender/03_comunicacion_plc_pc.md` (que explica el "por qué") con el diseño concreto para programar. Contrato: `comunicacion/simulador_pc_ubuntu.py`. Nombres de señales: los de `tia/tabla_variables.csv` (`DB_Robot.<señal>`), sin cambios.

Leyenda: **NO VERIFICADO** = no pude comprobarlo en documentación Siemens ni en un equipo; se confirma en el laboratorio. Los menús se escriben como en TIA en inglés; si un nombre difiere, busca por el nombre de la instrucción.

Datos de red: PLC `192.168.125.30` (cliente activo), PC Ubuntu `192.168.125.1` (servidor, puerto TCP `2000`), laptop de pruebas `192.168.125.31`.

---

## 1. DB_Robot: estructura exacta

### 1.1 Idea de diseño
La trama de 8 bytes **vive dentro de DB_Robot**: bytes 0..7 = trama PLC->PC y bytes 8..15 = trama PC->PLC. Los 10 Bool con nombre de la rúbrica están **en la posición de bit exacta de la trama**. Resultado: no hay segmentos de "empaquetar/desempaquetar" bits; TSEND envía directamente `DB_Robot` desde el byte 0 y TRCV escribe directamente desde el byte 8. Esto exige **DB sin acceso optimizado** (si no, el orden/offset no está garantizado).

Crear: *Program blocks ▸ Add new block ▸ Data block (DB)* ▸ tipo *Global DB* ▸ nombre `DB_Robot` ▸ OK. Clic derecho ▸ *Properties ▸ Attributes* ▸ **desmarcar "Optimized block access"** ▸ OK. (Si la casilla está gris, el DB ya tiene datos: bórralos, desmarca, vuelve a escribirlos.)

### 1.2 Campos, en este orden (el orden manda; luego revisa la columna *Offset*)

| # | Nombre | Tipo | Offset esperado | Rol |
| --- | --- | --- | --- | --- |
| 1 | PLC_CajaEnLectura | Bool | 0.0 | PLC->PC bit 0 |
| 2 | PLC_ModoCiclico | Bool | 0.1 | PLC->PC bit 1 |
| 3 | PLC_ResultadoRecibido | Bool | 0.2 | PLC->PC bit 2 |
| 4 | PLC_Emergencia | Bool | 0.3 | PLC->PC bit 3 |
| 5-8 | Rsv_Tx_4 .. Rsv_Tx_7 | Bool | 0.4 .. 0.7 | reservados, siempre 0 |
| 9 | Tx_Vida | Byte | 1 | contador de vida PLC (0..255) |
| 10 | Tx_Res | Array[0..5] of Byte | 2..7 | reservados, siempre 0 |
| 11 | RB_Listo | Bool | 8.0 | PC->PLC bit 0 |
| 12 | RB_ResNegro | Bool | 8.1 | PC->PLC bit 1 |
| 13 | RB_ResBlanco | Bool | 8.2 | PC->PLC bit 2 |
| 14 | RB_ResNoSeguro | Bool | 8.3 | PC->PLC bit 3 |
| 15 | RB_RetiroCompleto | Bool | 8.4 | PC->PLC bit 4 |
| 16 | RB_FueraDeZona | Bool | 8.5 | PC->PLC bit 5 |
| 17-18 | Rsv_Rx_6, Rsv_Rx_7 | Bool | 8.6, 8.7 | reservados |
| 19 | Rx_Vida | Byte | 9 | contador de vida PC (0..255) |
| 20 | Rx_Res | Array[0..5] of Byte | 10..15 | reservados |
| 21 | ComOK | Bool | 16.0 | enlace establecido y vivo |
| 22 | ComCaida | Bool | 16.1 | enlace perdido (para la secuencia) |
| 23 | AlarmaCom | Bool | 16.2 | alarma enclavada (HMI) |
| 24 | VidaCambio | Bool | 16.3 | pulso: llegó vida nueva |
| 25 | ModoLaptop | Bool | 16.4 | 1 = conectar a .31 (pruebas), 0 = .1 (real) |
| 26 | VidaRxAnt | Byte | 17 | última vida PC vista |
| 27 | ResGuardado | Int | 18 | 0 nada, 1 negro, 2 blanco, 3 no seguro |
| 28 | Con_Status | Word | 20 | STATUS de TCON |
| 29 | Tx_Status | Word | 22 | STATUS de TSEND |
| 30 | Rx_Status | Word | 24 | STATUS de TRCV |

**Verificación obligatoria:** en la columna *Offset* (se ve con el DB abierto y *Show/Hide offset* si no aparece) deben coincidir los offsets de la tabla, sobre todo `RB_Listo` = 8.0 y `Rx_Vida` = 9. Si TIA desplazó algo, la trama queda corrida: corrige el orden/relleno antes de seguir. Las variables 21-30 pueden estar en otro DB si lo prefieres; no forman parte de la trama.

### 1.3 Trama exacta (8 bytes, ambos sentidos, 1 trama cada 100 ms)

PLC -> PC (`DB_Robot` DBB0..DBB7):

| Byte | Bit | Señal | Máscara |
| --- | --- | --- | --- |
| 0 | .0 | PLC_CajaEnLectura | 0x01 |
| 0 | .1 | PLC_ModoCiclico | 0x02 |
| 0 | .2 | PLC_ResultadoRecibido | 0x04 |
| 0 | .3 | PLC_Emergencia | 0x08 |
| 0 | .4 - .7 | reservados (0) | - |
| 1 | todo | contador de vida PLC: +1 por trama enviada, vuelve de 255 a 0 | - |
| 2..7 | todo | 0 | - |

PC -> PLC (`DB_Robot` DBB8..DBB15, llega como 8 bytes y TRCV los deja en 8..15):

| Byte (trama / DB) | Bit | Señal | Máscara |
| --- | --- | --- | --- |
| 0 / 8 | .0 | RB_Listo | 0x01 |
| 0 / 8 | .1 | RB_ResNegro | 0x02 |
| 0 / 8 | .2 | RB_ResBlanco | 0x04 |
| 0 / 8 | .3 | RB_ResNoSeguro | 0x08 |
| 0 / 8 | .4 | RB_RetiroCompleto | 0x10 |
| 0 / 8 | .5 | RB_FueraDeZona | 0x20 |
| 0 / 8 | .6 - .7 | reservados (0) | - |
| 1 / 9 | todo | contador de vida PC (+1 por trama) | - |
| 2..7 / 10..15 | todo | 0 | - |

Reposo del simulador: byte 0 = `0x21` (Listo + FueraDeZona), útil para reconocer una trama sana en hexadecimal.

Acceso por si la trama dentro del DB no te convence (alternativa, NO VERIFICADO que compile en V20/FW 4.6): DB aparte con `Tx`/`Rx : Array[0..7] of Byte` y bits por rebanada `"DB".Tx[0].%X0`, más segmentos que copien a/desde los Bool de `DB_Robot`. Es más trabajo y no aporta nada si el diseño de arriba funciona.

---

## 2. Bloque de comunicación: TSEND_C/TRCV_C vs TCON+TSEND+TRCV

| | TSEND_C + TRCV_C | TCON + TSEND + TRCV (+ TDISCON) |
| --- | --- | --- |
| Conexión | Cada bloque trae la suya (asistente en *Properties*); dos puertos o una compartida (compartirla: NO VERIFICADO) | Una sola explícita (datos en un DB), TSEND y TRCV la usan por `ID` |
| Reintento / cierre | Menos control: el bloque conecta y desconecta solo con `CONT` | Control total: tú decides cuándo TCON y cuándo TDISCON |
| Simulador | Hoy solo un puerto (2000) y una conexión; con dos conexiones no encaja | Encaja tal cual: una conexión bidireccional en el 2000 |
| Facilidad | Asistente gráfico (más fácil la primera vez) | Más bloques y un DB de conexión (algo más largo) |
| **Recomendación** | | **TCON+TSEND+TRCV+TDISCON**: el requisito de watchdog y recuperación se resuelve con una máquina de estados clara, y coincide con el simulador |

---

## 3. FB_Comunicacion en Ladder, paso a paso

### 3.1 Objetos a crear
1. **DB_Conn** (Global DB, **sin acceso optimizado**; NO VERIFICADO si TCON lo exige sin optimizar, pero es lo habitual). Variable `Con` de tipo `TCON_IP_v4` (escribir el nombre en la columna *Data type*). Valores de arranque:

| Campo de `Con` | Valor | Nota |
| --- | --- | --- |
| InterfaceId | HW id de la interfaz PROFINET del PLC | Habitualmente 64; **NO VERIFICADO**. Léelo en *Device view ▸ clic en el puerto ▸ Properties ▸ General ▸ System constants* (nombre `Local~PROFINET_interface_1`). |
| ID | 16#0001 | el mismo que se pone en el pin `ID` de TCON/TSEND/TRCV/TDISCON |
| ConnectionType | 16#0B | TCP |
| ActiveEstablished | TRUE | el PLC inicia la conexión |
| RemoteAddress.ADDR[1..4] | 192, 168, 125, 1 | se sobreescribe en ejecución (segmento 1); estructura exacta del campo: NO VERIFICADO |
| RemotePort | 2000 | |
| LocalPort | 0 | NO VERIFICADO que 0 sea aceptado en cliente activo; si da error usar un puerto fijo libre (p. ej. 2001) |

2. **FB_Comunicacion** (*Add new block ▸ Function block ▸ Ladder*). Se llama desde `Main [OB1]` en cada ciclo, con su DB de instancia `DB_Comunicacion` (en OB1 elige *Single instance*/crear DB cuando TIA pregunte, o arrastra el FB y acepta). Interfaz:
   - Input: `Habilitar` (Bool).
   - Output: `Conectado` (Bool) <- `DB_Robot.ComOK`, `Caida` (Bool).
   - Static: `Estado` (Int), `TCON_I` (TCON), `TSEND_I` (TSEND), `TRCV_I` (TRCV), `TDISCON_I` (TDISCON), `T_Reint`, `T_Con`, `T_Tx`, `T_Vida` (los cuatro de tipo `TON_TIME`), `TxDisp` (Bool).
   - Al arrastrar TCON/TSEND/TRCV/TDISCON dentro del FB, en *Call options* elige **Multi-instance** (quedan dentro de `DB_Comunicacion`). Los temporizadores igual (*TON_TIME* como multi-instancia).
   - Instrucciones en *Instructions ▸ Communication ▸ Open user communication* (nombre del grupo en inglés: NO VERIFICADO; busca "TCON").
3. Número de DB: el pin `DATA` de TSEND/TRCV usa puntero. El número de `DB_Robot` está en *Program blocks* (p. ej. DB1). Abajo se escribe `DBn`: sustituye por el tuyo.

### 3.2 Máquina de estados (variable `Estado`)

| Estado | Significado | Sale a... cuando |
| --- | --- | --- |
| 0 | Desconectado, esperando para reintentar | `T_Reint.Q` (3 s) y `Habilitar` -> 1 |
| 1 | Conectando (TCON en curso) | `TCON.DONE` -> 2; `TCON.ERROR` o `T_Con.Q` (10 s) -> 3 |
| 2 | Conectado, intercambio de tramas | `ComCaida` -> 3 |
| 3 | Cerrando (TDISCON) | `TDISCON.DONE` o `TDISCON.ERROR` -> 0 |

### 3.3 Segmentos (en este orden, todos dentro de FB_Comunicacion)

Notación: `[ A ]--[ B ]--( C )` = contactos en serie A y B que energizan la bobina/caja C. `#x` = variable del FB; `"DB_Robot".x` = global.

**Seg. 1 - Selección de IP remota (cada ciclo)**
- `"DB_Robot".ModoLaptop` ---- `MOVE` IN=`31` OUT=`"DB_Conn".Con.RemoteAddress.ADDR[4]`
- `NOT "DB_Robot".ModoLaptop` ---- `MOVE` IN=`1` OUT=`"DB_Conn".Con.RemoteAddress.ADDR[4]`
- Solo se aplica en la siguiente conexión: cambia `ModoLaptop` solo con la comunicación en reposo. (Ruta exacta de `ADDR[4]`: NO VERIFICADO; mira cómo la expone `TCON_IP_v4` en el DB.)

**Seg. 2 - Reintento y vigilancia de conexión**
- Contacto `#Estado == 0` y `#Habilitar` -> `TON_TIME` `#T_Reint` (IN) PT=`T#3s`.
- Contacto `#Estado == 1` -> `TON_TIME` `#T_Con` (IN) PT=`T#10s`.

**Seg. 3 - TCON (se llama siempre, cada ciclo; el REQ lo da el estado)**

| Pin | Conectar a |
| --- | --- |
| REQ | contacto `#Estado == 1` |
| ID | `16#0001` |
| CONNECT | `"DB_Conn".Con` |
| DONE | `#TCON_DONE` (variable temporal/estática Bool) |
| BUSY | `#TCON_BUSY` |
| ERROR | `#TCON_ERR` |
| STATUS | `"DB_Robot".Con_Status` |

TCON arranca con flanco ascendente de REQ (`Estado` pasa de 0 a 1). Que quitar REQ después de DONE **no** cierre la conexión: NO VERIFICADO, pero es el comportamiento documentado; si la conexión cae en cuanto REQ baja, mantén REQ = `#Estado == 1 OR #Estado == 2`.

**Seg. 4 - Transiciones de estado (Ladder con MOVE)**
- `#Estado==0` ∧ `#T_Reint.Q` -> `MOVE 1 -> #Estado`
- `#Estado==1` ∧ `#TCON_DONE` -> `MOVE 2 -> #Estado` y `SET "DB_Robot".ComOK`
- `#Estado==1` ∧ (`#TCON_ERR` ∨ `#T_Con.Q`) -> `MOVE 3 -> #Estado`
- `#Estado==2` ∧ `"DB_Robot".ComCaida` -> `MOVE 3 -> #Estado`
- `#Estado==3` ∧ (`#TDISC_DONE` ∨ `#TDISC_ERR`) -> `MOVE 0 -> #Estado`

**Seg. 5 - TDISCON**

| Pin | Conectar a |
| --- | --- |
| REQ | contacto `#Estado == 3` |
| ID | `16#0001` |
| DONE | `#TDISC_DONE` |
| BUSY | `#TDISC_BUSY` |
| ERROR | `#TDISC_ERR` |
| STATUS | variable local Word |

Nota: si el enlace ya está cerrado por el otro lado, TDISCON puede devolver ERROR; por eso el estado 3 sale con DONE **o** ERROR. Que TCON deba precederse siempre de TDISCON tras una caída: NO VERIFICADO (por eso existe el estado 3).

**Seg. 6 - Contador de vida y disparo de TSEND (cada 100 ms)**
- `#Estado == 2` ∧ `NOT #T_Tx.Q` -> `TON_TIME` `#T_Tx` (IN) PT=`T#100ms`. Con IN = `NOT Q` el temporizador se auto-reinicia y `Q` vale 1 durante **un solo ciclo** cada 100 ms. Si `#Estado <> 2` el temporizador queda a 0.
- `#T_Tx.Q` ∧ `NOT #TSEND_BUSY` -> `SET #TxDisp`, y en el mismo contacto: `ADD` IN1=`"DB_Robot".Tx_Vida` IN2=`1` OUT=`"DB_Robot".Tx_Vida` (tipo Byte, se desborda 255->0; si TIA rechaza ADD en Byte, usa `INC` sobre el Byte).
- `TxDisp` se usa como `REQ` de TSEND en el segmento siguiente y se borra al final (`RESET #TxDisp` en el segmento 8).

**Seg. 7 - TSEND (PLC -> PC)**

| Pin | Conectar a |
| --- | --- |
| REQ | `#TxDisp` |
| ID | `16#0001` |
| LEN | `8` |
| DATA | `P#DBn.DBX0.0 BYTE 8` (bytes 0..7 de `DB_Robot`). Alternativa simbólica si TIA no acepta el puntero: NO VERIFICADO |
| DONE | `#TSEND_DONE` |
| BUSY | `#TSEND_BUSY` |
| ERROR | `#TSEND_ERR` |
| STATUS | `"DB_Robot".Tx_Status` |

`TSEND.REQ` es por flanco: no relances mientras `BUSY`. A 100 ms no hay problema si la red responde; el contacto `NOT #TSEND_BUSY` del segmento 6 ya lo evita.

**Seg. 8 - Cierre de pulso**
- `#TSEND_DONE` ∨ `#TSEND_ERR` -> `RESET #TxDisp`.

**Seg. 9 - TRCV (PC -> PLC)**

| Pin | Conectar a |
| --- | --- |
| EN_R | contacto `#Estado == 2` (nivel; mientras 1 el bloque recibe) |
| ID | `16#0001` |
| LEN | `8` |
| ADHOC | `FALSE` |
| DATA | `P#DBn.DBX8.0 BYTE 8` (bytes 8..15 de `DB_Robot`) |
| NDR | `#TRCV_NDR` (1 un ciclo cuando llegó una trama completa) |
| BUSY | `#TRCV_BUSY` |
| ERROR | `#TRCV_ERR` |
| STATUS | `"DB_Robot".Rx_Status` |
| RCVD_LEN | `#TRCV_LEN` (debe valer 8) |

Con `LEN=8` y `ADHOC=FALSE`, TRCV debe entregar bloques de 8 bytes aunque TCP los parta; que las tramas pegadas (llegan 2 de golpe) se entreguen una a una: NO VERIFICADO. El simulador manda una cada 100 ms.
Si en el laboratorio TRCV escribe a medias (se ven bits raros), cambia `DATA` a un DB de buffer `Array[0..7] of Byte` y copia con `MOVE_BLK` solo cuando `NDR` = 1 (sustituyendo 8 MOVE hacia los bytes de la trama). No lo implementes de entrada.

**Seg. 10 - Salidas del FB**
- Contacto `#Estado == 2` -> bobina `Conectado` (`ComOK` se sube en el seg. 4 y se baja en la sección 4.2).

### 3.4 Qué se ve cuando funciona
Con la laptop en `192.168.125.31` y el simulador activo: `Estado` pasa 0 -> 1 -> 2 en menos de ~4 s, `TCON_DONE` se activa un ciclo, `Rx_Vida` cambia 10 veces por segundo, `RB_Listo` = 1 y `RB_FueraDeZona` = 1 (byte 8 = 16#21), y la consola del simulador muestra `PLC conectado desde 192.168.125.30`.

---

## 4. Pérdida de enlace y watchdog

### 4.1 Detección (3 criterios, cualquiera activa `ComCaida`)
1. **Vida congelada:** en cada `TRCV_NDR` comparar `"DB_Robot".Rx_Vida <> "DB_Robot".VidaRxAnt` (comparador *Not equal*). Si es distinto: `MOVE Rx_Vida -> VidaRxAnt` y pulso `VidaCambio`. `TON_TIME` `#T_Vida`: IN = `#Estado == 2 AND NOT VidaCambio`, PT = `T#2s`. `T_Vida.Q` = vida congelada. (20 tramas de margen; 255->0 cuenta como cambio.)
2. **Error de bloque:** `#TRCV_ERR` o `#TSEND_ERR` mientras `Estado == 2` (el simulador cerrando el socket produce error en TRCV; el valor exacto de STATUS: NO VERIFICADO, consulta la tabla de STATUS en la ayuda).
3. **Conexión no establecida:** `Estado <> 2`.

Segmento: `#T_Vida.Q` ∨ `#TRCV_ERR` ∨ `#TSEND_ERR` (con `#Estado == 2`) -> `SET "DB_Robot".ComCaida`. `ComCaida` se borra solo cuando vuelve a `Estado == 2` y llega vida nueva (`RESET` en ese contacto con `VidaCambio`).

### 4.2 Acciones en `ComCaida` (una sola vez al subir)
- `RESET "DB_Robot".ComOK`.
- Borrar lo recibido para no actuar con datos viejos: 6 bobinas `RESET` sobre `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `RB_RetiroCompleto`, `RB_FueraDeZona` (se puede usar `RESET_BF` sobre `RB_Listo` con `n=6` porque están contiguos; NO VERIFICADO en Ladder simbólico). Al caer `RB_Listo` el arranque queda bloqueado.
- Bajar `PLC_CajaEnLectura` y `PLC_ResultadoRecibido`, y `ResGuardado` = 0. Motivo real: el simulador (y debe ser igual el nodo ROS) detecta el **flanco** de `CajaEnLectura`; si queda en 1 durante el corte el robot nunca vuelve a ver un flanco.
- `SET "DB_Robot".AlarmaCom` (enclavada; se rearma con `HMI_Reconocer` solo cuando `ComOK` = 1).
- La secuencia (GRAFCET/`Secuencia [FB1]`) debe tratar `ComCaida` ∨ `AlarmaCom` como paro: motores/cilindros a reposo, igual que en emergencia. Para esto añade `ComCaida` en las condiciones de paro del Secuencia (esta tarea solo define la condición, no se tocó ese archivo).
- **No** pongas `PLC_Emergencia` = 1 por caída de red: es la seta real; usa `AlarmaCom`.

### 4.3 Recuperación
El FB vuelve solo: estado 3 (TDISCON) -> 0 -> espera 3 s -> TCON. Cuando `Estado` = 2 y llega vida nueva, `ComCaida` baja y `ComOK` sube. La secuencia no se reanuda sola: requiere reconocer la alarma y `I8_Marcha` (o `HMI_Marcha`).

### 4.4 Lado PC
El nodo ROS debe vigilar también la vida del PLC (el simulador avisa a los 3 s; ver `--timeout-vida`) y detener la lectura/acciones del robot si no cambia. El PLC no puede parar el robot ABB directamente: toda la seguridad real sigue siendo la seta cableada.

---

## 5. Probar contra `simulador_pc_ubuntu.py`

### 5.1 Configuración de la laptop (Windows)
1. IP fija en el adaptador Ethernet: *Settings ▸ Network & Internet ▸ Ethernet ▸ IP assignment ▸ Edit ▸ Manual*: IPv4 `192.168.125.31`, máscara `255.255.255.0`, **sin gateway ni DNS**. Si la laptop va directo al PLC (sin switch) un cable normal sirve.
2. Perfil de red del adaptador: *Private* (con *Public* el firewall bloquea el puerto). *Settings ▸ Network & Internet ▸ Ethernet ▸ Network profile type*.
3. Firewall: regla de entrada TCP 2000 (PowerShell **como administrador**):
   `New-NetFirewallRule -DisplayName "Sim PLC 2000" -Direction Inbound -Protocol TCP -LocalPort 2000 -Action Allow -Profile Private`
4. Comprobar: `ping 192.168.125.30` (si no responde: cable, máscara, IP del PLC). Con el simulador en marcha: `netstat -an | findstr :2000` debe mostrar `LISTENING`.
5. En el PLC: `"DB_Robot".ModoLaptop` = 1 (IP remota .31). Para el nodo real: 0 (.1) sin recompilar.
6. Servidor en la laptop (puerto por defecto 2000, escucha en 0.0.0.0): desde `automatizacion/proyecto_final/comunicacion`:
   `python simulador_pc_ubuntu.py --lectura blanco --retraso 2 -v`
   (`-v` imprime cada trama recibida en hexadecimal.)
7. Antes de tocar el PLC: `python simulador_pc_ubuntu.py --autoprueba` debe terminar con `estado final: fin`.
8. Orden de arranque: primero el simulador, luego poner el PLC en RUN (o esperar el reintento de 3 s).

PLCSIM normal no sirve para esta prueba (no abre TCP real: NO VERIFICADO); se prueba con el PLC físico y el cable.

### 5.2 Tabla de observación (*Watch table*) recomendada
`DB_Comunicacion.Estado`, `DB_Robot.ComOK`, `ComCaida`, `AlarmaCom`, `Tx_Vida`, `Rx_Vida`, `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `PLC_CajaEnLectura`, `PLC_ResultadoRecibido`, `ResGuardado`, `Con_Status`, `Tx_Status`, `Rx_Status`.

### 5.3 Casos de prueba

| # | Comando del simulador | Qué haces en el PLC | Resultado esperado |
| --- | --- | --- | --- |
| 1 | `--lectura blanco` | RUN | Estado 0->1->2, `ComOK`=1, `Rx_Vida` sube, `RB_Listo`=1; consola: `PLC conectado desde 192.168.125.30` |
| 2 | `--lectura blanco -v` | mirar consola | tramas `RX 00 nn 00 00 00 00 00 00` con `nn` creciente 1 por trama (cada 100 ms) |
| 3 | `--lectura blanco` | forzar `PLC_CajaEnLectura`=1 | a los 2 s `RB_ResBlanco`=1 -> tu lógica: `ResGuardado`=2, `ResultadoRecibido`=1, `CajaEnLectura`=0 -> `RB_ResBlanco`=0 -> `ResultadoRecibido`=0 |
| 4 | `--lectura negro` | igual | `ResGuardado`=1; `RB_FueraDeZona`=0 unos 3 s, luego `RB_RetiroCompleto`=1 durante 1 s y `RB_FueraDeZona`=1 |
| 5 | `--lectura doble` | igual | llegan dos bits (Negro+Blanco): `ResGuardado`=3 (no seguro) |
| 6 | `--lectura nosegu` | igual | `ResGuardado`=3 |
| 7 | `--lectura ninguna` | igual | no hay respuesta: debe disparar el `T_Robot` de tu secuencia |
| 8 | `--sin-listo` | intentar marcha (`I8_Marcha`/`HMI_Marcha`) | `RB_Listo`=0: arranque bloqueado |
| 9 | `--cortar-tras 30` | esperar | a los 30 s el simulador cierra; PLC: `ComCaida`=1, `AlarmaCom`=1, `RB_*`=0, estado 3->0; tras ~3 s reconecta (**el simulador volverá a cortar a los 30 s de cada conexión**) |
| 10 | `--congelar-vida-tras 30` | esperar | a ~32 s `T_Vida.Q`: `ComCaida`=1, `AlarmaCom`=1 (el socket sigue abierto, TRCV sin error) |
| 11 | simulador detenido con Ctrl+C con el PLC conectado | | `ComCaida`=1; el PLC intenta reconectar cada ~3 s; al volver a lanzar el simulador reconecta solo |
| 12 | cable desconectado 10 s | | `TRCV/TSEND` en error o `T_Vida.Q` (a los 2 s): misma reacción que en 9 |

Si en 3 no llega el resultado: revisa que `CajaEnLectura` esté en 1 de verdad (el simulador reacciona al **flanco** y lo muestra como `PLC_CajaEnLectura=1`), que `Tx_Vida` cambie, y activa `-v` para ver el byte 0 que recibe.

### 5.4 Pasar a la PC Ubuntu real
Solo `ModoLaptop` = 0 (IP remota 192.168.125.1). El nodo ROS debe escuchar en `0.0.0.0:2000` y tener el puerto abierto (`sudo ufw allow 2000/tcp`). El programa del PLC no cambia.

---

## 6. NO VERIFICADO (confirmar en laboratorio)
1. `InterfaceId` real (64) y dónde verlo; campos exactos y ruta `RemoteAddress.ADDR[4]` de `TCON_IP_v4`.
2. `LocalPort = 0` en conexión activa; DB de conexión debe ser no optimizado.
3. `DATA` como puntero `P#DBn.DBX0.0 BYTE 8` en V20/FW 4.6 y TRCV escribiendo directo en el DB de datos.
4. TRCV con `LEN=8`/`ADHOC=FALSE` y tramas pegadas.
5. Que quitar `REQ` de TCON tras `DONE` no cierre la conexión; si hace falta TDISCON antes de reconectar tras caída.
6. `RESET_BF` en Ladder con operando simbólico; `ADD` sobre `Byte`.
7. Nombres exactos de menús en inglés (*Open user communication*, *System constants*).
8. Que TSEND_C y TRCV_C no puedan compartir una conexión (afecta solo la comparación de la sección 2).
9. PLCSIM normal no abre TCP real.
10. Valores de STATUS concretos: usar la tabla de la ayuda de TIA, no se listan aquí.

Nota para Robótica: al reconectar con el nodo real, el nodo debe resetear su detección de flanco de `CajaEnLectura` al aceptar una conexión nueva; el simulador no lo hace (mantiene el último byte 0 recibido entre conexiones), por eso el PLC baja `CajaEnLectura` al caer.
