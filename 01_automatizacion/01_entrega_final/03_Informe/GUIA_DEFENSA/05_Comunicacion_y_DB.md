# 05 · Comunicación PLC–Ubuntu–robot y bloques de datos

## Índice
1. Estado · 2. Arquitectura · 3. FC_Enlace_PC · 4. FB_Comm_PC · 5. Trama y handshake · 6. Pérdida de comunicación vs. falta de resultado · 7. Lectura real vs. simulada · 8. DB uno por uno · 9. Defensa · 10. Sin comprobar

> **Actualización:** FC_Enlace_PC y FB_Comm_PC (líneas 1–149 de 152) se vieron en pantalla y coinciden con el export; `FB_Principal_SCL_DB` se abrió (Sec es multiinstancia); los archivos Ubuntu `protocolo.py`, `puente.py`, `nodo_plc.py` (copias locales) se leyeron y su protocolo coincide con el PLC. Detalle en `08`. Ese servidor envía cada 0,1 s, cierra a 1,5 s sin trama, y hace caducar `RB_Listo`/`RB_FueraDeZona` a 1 s si no se renuevan. Estos archivos **no clasifican color**.

## 1. Estado
- FC_Enlace_PC [FC18] y FB_Comm_PC [FB5]: **[EXPORT]** del código; de FB_Comm_PC vi en pantalla la interfaz (Input HW_ID, CajaEnLectura, ModoCiclico, ResultadoRecibido, Emergencia; Output EnlaceOK, RB_*) y las últimas ~40 líneas (vigilante, TDISCON, `#EnlaceOK := …`, `#primerCiclo := FALSE`) [VISTO EN TIA]. El resto no está comparado con el bloque abierto.
- DB [VISTO EN TIA]: HMI [DB2], DB_Ajustes [DB1], DB_Robot [DB3], DB_Secuencia [DB14], DB_Alarmas [DB15], DB_Diagnostico [DB18], DB_Comm_PC [DB17] (parcial). `FB_Principal_SCL_DB [DB16]`: abierto después (ver `08`).
- Ubuntu/ROS (`nodo_plc.py`, `protocolo.py`, `puente.py`): los leí después (ver `08`); son copias locales, no necesariamente las que corren en la PC Ubuntu.

## 2. Arquitectura
```
PLC_1 (cliente TCP) ──TCON/TSEND/TRCV──► PC Ubuntu (servidor 192.168.125.50:2000) ── cámara / ABB
```
Del código [EXPORT]: `ConnectionType := B#16#0B` (TCP), `ActiveEstablished := TRUE` (el PLC abre la conexión), `RemoteAddress` 192.168.125.50, `RemotePort := 2000`, `Con.ID := 1`, `LocalPort := 0`, `HW_ID := "Local~PROFINET_interface_1"` (nombre del puerto Ethernet de la CPU; el enlace **no** es PROFINET IO). Que el servidor Ubuntu realmente escuche en esa IP/puerto: informe [MESA/reportado]; sin traza.

## 3. FC_Enlace_PC [FC18]
**A.** 05_Comunicacion → FC_Enlace_PC [FC18]. Lo llama Main red 3 **antes** de FB_Principal_SCL.
```scl
"DB_Comm_PC"(HW_ID := "Local~PROFINET_interface_1",
             CajaEnLectura := "DB_Robot".PLC_CajaEnLectura, ModoCiclico := "DB_Robot".PLC_ModoCiclico,
             ResultadoRecibido := "DB_Robot".PLC_ResultadoRecibido, Emergencia := "DB_Robot".PLC_Emergencia);
"DB_Robot".RB_Listo := "DB_Comm_PC".RB_Listo;   (y RB_ResNegro, RB_ResBlanco, RB_ResNoSeguro, RB_RetiroCompleto, RB_FueraDeZona)
```
Llama al **DB de instancia** `DB_Comm_PC` (que es la instancia de FB_Comm_PC) y copia las salidas a `DB_Robot`.

| Entrada o dato | De dónde viene | Qué hace | Resultado | A dónde va |
|---|---|---|---|---|
| PLC_CajaEnLectura… | DB_Robot (publicado en el scan anterior) | pasa a FB_Comm_PC | bits de la trama | Ubuntu |
| RB_* | DB_Comm_PC (decodificados) | copia | DB_Robot.RB_* | FB_Principal_SCL → `#Sec` |

## 4. FB_Comm_PC [FB5] (resumen del código [EXPORT])
- **Conectar:** `tRetry` (2 s) reintenta `TCON` mientras no esté conectado; `tConWd` (3 s) suelta REQ si no hay DONE/ERROR; `DONE` → `conectado:=TRUE`.
- **Enviar:** si conectado y no hay envío pendiente y (`iTRCV.NDR` o `tTx` 100 ms) → arma 4 bytes → `TSEND` (el código intenta enviar periódicamente; el tiempo real de entrega no se midió); `tWd` 1 s suelta REQ colgado.
- **Recibir:** `TRCV(LEN:=4)`; si `rxBuf[0]=0x5A` y XOR correcto → decodifica `RB_*`, `rxValida:=TRUE`; si no, `fallosChk+1`.
- **Vigilante (visto en pantalla):** `tRx(IN := conectado AND NOT rxValida, PT := T#500ms)`; si `tRx.Q` o error de TRCV/TSEND o `fallosChk>=3` → `reqDis:=TRUE` → `TDISCON` → `conectado:=FALSE`.
- **Sin enlace:** `EnlaceOK := conectado AND NOT tRx.Q`; si `NOT EnlaceOK`, las seis `RB_*` := FALSE.
Es **FB** porque necesita recordar la conexión, temporizadores y buffers entre scans (todo Static en `DB_Comm_PC`).

## 5. Trama y handshake
| Byte | Contenido |
|---|---|
| 0 | `0x5A` marca de inicio |
| 1 | contador `seq` (USInt, da la vuelta en 255) |
| 2 | bits |
| 3 | XOR de los bytes 0, 1 y 2 |

Bits PLC→Ubuntu (byte 2): 0x01 CajaEnLectura, 0x02 ModoCiclico, 0x04 ResultadoRecibido, 0x08 Emergencia. Bits Ubuntu→PLC: 0x01 RB_Listo, 0x02 ResNegro, 0x04 ResBlanco, 0x08 ResNoSeguro, 0x10 RetiroCompleto, 0x20 FueraDeZona.

**Handshake de una lectura:**
1. Etapa 20: `PLC_CajaEnLectura`=1 → trama a Ubuntu.
2. Ubuntu (cámara/robot) responde con **un** bit de color (+ `RB_Listo`).
3. El PLC guarda `Resultado`, pasa a 21: `PLC_ResultadoRecibido`=1.
4. Ubuntu borra su bit de color; el PLC (nRes=0) decide el camino. En negro normal espera `RB_RetiroCompleto` y `RB_FueraDeZona` (etapa 30).
Se ve en el código (TIA/EXPORT); el lado Ubuntu según las copias locales de los .py (ver `08`); lo que realmente corre en Ubuntu [PENDIENTE]; el simulador Python (32 casos) [SIMULADO].

## 6. Pérdida de comunicación vs. falta de resultado (importante)
| Situación | Qué ocurre en el código | Alarma |
|---|---|---|
| Ubuntu **no envía tramas válidas** durante 500 ms (o 3 tramas malas, o error TCP) | `FB_Comm_PC` desconecta; `RB_*`=0; `RB_Listo`=0 → en marcha: `Falla_Enlace` → 99; en reposo no se arranca | Alarma de comunicación (bit 9) |
| Ubuntu **conectado, tramas válidas, `RB_Listo`=1, pero sin color** | la comunicación está bien; en etapa 20/21/30 vence `T_Robot` | Robot sin respuesta (bit 11) |
Si el robot tarda más que T_Robot en retirar (etapa 30), `Falla_Robot` también: por eso T_Robot (Start value 60 000 ms en `HMI [DB2]`; el informe 60 000 y dice que la consola pide ≥45 s) cubre el retiro. Valor online: [PENDIENTE].

## 7. Cámara real, color simulado, retiro simulado
- La lógica del PLC acepta color de tres orígenes: (1) `DB_Robot.RB_Res*` que llega de Ubuntu; (2) las marcas `Prueba_*` del HMI (OR en FB_Principal_SCL) [VISTO EN TIA]; (3) Ubuntu puede enviar un color fijo configurado a mano (informe/sesiones) [MESA/SIMULADO]. Ninguno prueba por sí solo que la cámara clasificó una caja.
- El informe Fig. 12 muestra la consola de la celda con cámaras y color; falta relacionar, en un mismo ensayo, imagen de la caja, clasificación y resultado recibido por el PLC [PENDIENTE].
- `RB_RetiroCompleto`/`RB_FueraDeZona` los entrega Ubuntu: un retiro "simulado" es solo ese bit en 1; no hay movimiento del ABB.

## 8. DB (todos Start values; Retain según vista)
| DB | Guarda | Quién escribe | Quién lee | Notas [VISTO EN TIA] |
|---|---|---|---|---|
| HMI [DB2] | HMI_Marcha %DB2.DBX0.0, HMI_Ciclico 0.1, HMI_Reconocer 0.2, HMI_ParoSim 0.3, Alarms (Word 2.0), Trend_MA/MB/P6 (Int 4.0/6.0/8.0), T_*_ms (DInt 10.0…42.0) | HMI; FC_HMI_Alarmas, FC_HMI_Animaciones | FC_Entradas, FC_Seguridad, FB_Principal_SCL | Offset visible (acceso no optimizado: requerido por KTP400 Basic); Start: T_Lectura 1850, T_CZ 2400, T_Fin 4600, T_Vigilancia 25000, **T_Robot 60000**, T_CW/T_CZe/T_CX 1500, T_Ret 1000; Retain sin marcar |
| DB_Ajustes [DB1] | T_Lectura… T_Robot (Time) | FB_Principal_SCL cada scan | `#Sec(…)` | Start values (T#1s, T#2s_400MS, …) se sobrescriben mientras corre FB_Principal_SCL; comparar valores actuales de ambos DB |
| DB_Robot [DB3] | 4 PLC_* + 6 RB_* (10 Bool) | FB_Principal_SCL (PLC_*), FC_Enlace_PC (RB_*) | FB_Comm_PC, FB_Principal_SCL, FC_Alarmas, HMI | offsets 0.0–0.3 PLC; 0.4–0.7 y 1.0–1.1 RB (RB_Listo %DB3.DBX0.4) |
| DB_Secuencia [DB14] | Etapa, Resultado, CntNegras/Blancas/Recirc (+ campos heredados de FB1) | FB_Principal_SCL | HMI, FC_Alarmas | instancia de FB1 reutilizada |
| DB_Alarmas [DB15] | 5 Bool | FC_Alarmas | FC_HMI_Alarmas, HMI | |
| DB_Diagnostico [DB18] | Reset_Conteo, Conteo_S4/S5/S6 (Int), Ant_S4/S5/S6 | FC_Diagnostico_Sensores | HMI/diagnóstico | |
| DB_Comm_PC [DB17] | instancia FB_Comm_PC (TCON_IP_v4, TCON, TSEND, TRCV, temporizadores, buffers, contadores) | FB_Comm_PC | FC_Enlace_PC | Retain aparece marcado en esta vista; no concluyo qué se conserva sin revisar configuración efectiva e inicialización |
| FB_Principal_SCL_DB [DB16] | instancia de FB_Principal_SCL + multiinstancia Sec | FB_Principal_SCL | — | [VISTO EN TIA] abierto (ver `08`): Sec es multiinstancia |

## 9. Defensa
- 20 s: "El PLC es cliente TCP y la PC Ubuntu el servidor. Intercambian una trama de 4 bytes con bits: yo envío caja en lectura, modo cíclico, acuse y emergencia; recibo listo, color, retiro completo y brazo fuera de zona."
- Mostrar: FC_Enlace_PC; FB_Comm_PC (configuración TCON, vigilante 500 ms); DB_Robot.
- Repregunta: "¿Qué pasa si Ubuntu se cae?" → 500 ms sin trama válida → desconexión, RB_*=0, en marcha Falla_Enlace/99.
- Error común: mezclar "enlace caído" con "robot sin respuesta".

## 10. Sin comprobar
Archivos Ubuntu/ROS; IP/puertos en Device configuration; trazas TCP; tiempos reales; `FB_Principal_SCL_DB`; valores online; si el bloque abierto equivale al cargado en la CPU.
Práctica: (1) ¿Quién escribe `RB_Listo` en DB_Robot? FC_Enlace_PC. (2) ¿Cuántos bytes tiene la trama? 4. (3) ¿Qué bit indica emergencia al robot? 0x08.
