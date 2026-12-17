# 01 · Fundamentos y FC_Entradas

## Índice
1. Proyecto revisado y estado de TIA
2. Etiquetas de evidencia
3. Conceptos desde cero (a: sencillo · b: técnico · c: en mi programa · d: dónde en TIA · e: error común)
4. Mapa de la mesa y tabla de entradas/salidas
5. Cómo leer la interfaz de un bloque (Input/Output/InOut/Temp/Static/Constant/Return)
6. FC_Entradas — las 9 redes
7. Qué quedó sin comprobar · Práctica · Dónde mostrarlo

## 1. Proyecto revisado y estado de TIA

- Proyecto abierto [VISTO EN TIA]: `C:\Users\Susann\Downloads\V3_FINAL\Clasificacion_Cajas_TCP_FINALV2-H_20261215_1027\Clasificacion_Cajas_TCP_FINALV2-H_20261215_1027.ap20` (título de la ventana).
- Dispositivos [VISTO EN TIA]: `PLC_1 [CPU 1212C AC/DC/Rly]` y `HMI_1 [KTP400 Basic PN]`; también aparece "Ungrouped devices" (no revisado).
- Estado: TIA está **offline** [VISTO EN TIA]: en la barra superior "Go online" está activo y "Go offline" apagado. No cambié ese estado. Por eso **no hay Monitor values** en esta guía y **no puedo afirmar que el programa cargado en la CPU sea igual al proyecto abierto** (no se comparó online/offline) [PENDIENTE].
- Carpetas de `Program blocks` [VISTO EN TIA]: `Main [OB1]` (suelto), `01_Entradas_y_Seguridad`, `02_Secuencia`, `03_Cintas_y_Cilindros`, `04_Salidas`, `05_Comunicacion`, `06_Alarmas_y_HMI`, `07_Diagnostico`, `08_Datos` (los DB). Las carpetas son solo orden visual.
- Fuentes complementarias: archivos `.scl` exportados en `03_Informe\LaTeX\fig\`, el informe PDF (15-dic 23:49), las guías del repositorio. Ningún export fue comparado byte a byte con el proyecto abierto.

## 2. Etiquetas

`[VISTO EN TIA]` `[ONLINE]` (no se usa: estuve offline) `[EXPORT]` `[DEDUCIDO]` `[MESA]` `[SIMULADO]` `[PENDIENTE]`. Los números de DB son **Start values** salvo que diga otra cosa.

## 3. Conceptos desde cero

**PLC.** (a) La computadora de la mesa que decide qué se enciende. (b) Controlador lógico programable: ejecuta cíclicamente un programa leyendo entradas y escribiendo salidas. (c) PLC_1, CPU 1212C. (d) `PLC_1` en el árbol. (e) Error: decir "el PLC piensa" como si entendiera cajas; solo evalúa bits y números cada scan.

**HMI.** (a) La pantalla táctil con botones y números. (b) Interfaz hombre-máquina; lee/escribe variables del PLC por la red. (c) HMI_1, KTP400. (d) `HMI_1`. (e) Error: creer que la lógica corre en el panel; corre en el PLC.

**Scan.** (a) Una vuelta del PLC. (b) Ciclo: leer entradas → ejecutar OB1 → escribir salidas. (c) Cada ejecución de Main [OB1]. (d) `Main [OB1]`. (e) Error: pensar que todo pasa "a la vez"; dentro de un scan los bloques se ejecutan en orden.

**Etapa y ciclo de una caja.** (a) Un paso numerado del recorrido. (b) Valor de la variable `Etapa` (Int) de la máquina de estados. (c) 10 = MB hasta P6, 60 = MC+MA hasta P2. (d) `FB_Secuencia_SCL` → `CASE #Etapa OF`. (e) Error: confundir etapa (software) con posición física confirmada.

**Bit, byte, Word.** (a) Un interruptor 0/1; 8 interruptores; 16 interruptores. (b) 1 bit; 8 bits; 16 bits. (c) `%I0.5` = byte 0, bit 5; `"HMI".Alarms` es Word. (d) Tablas de DB, columna Offset. (e) Error: llamar "byte" a un bit.

**Tipos.** `Bool` 1 bit (sensores, órdenes); `Int` 16 bits con signo (Etapa, Resultado); `DInt` 32 bits con signo (CntNegras, T_*_ms); `Time` duración (`T#1500ms`); `Word` 16 bits (Alarms); `Byte` (bits de la trama); `USInt`/`UInt` enteros sin signo (seq, contadores); `HW_ANY` identificador de interfaz (HW_ID). [VISTO EN TIA] en DB_Comm_PC, DB_Secuencia, HMI [DB2]. Error: guardar milisegundos en `Time` desde el HMI; el HMI usa DInt y el PLC convierte.

**Entrada física, salida física, marca.** (a) Cable que entra; cable que sale; memoria interna. (b) `%I`, `%Q`, `%M`. (c) `%I0.5 "I6_P6"`, `%Q0.2 "Q2_MB"`, `%M100.5 "M_P6"`. (d) `PLC tags` (tablas de variables) y las redes de FC_Entradas/FC_Salidas. (e) Error: afirmar que una salida `%Q` activa significa que el motor giró.

**Variable local, global, parámetro.** (a) Local: privada del bloque; global: visible en todo el programa; parámetro: dato que se pasa al llamar. (b) Local en la interfaz del bloque, se escribe con `#`; global entre comillas `"..."`. (c) `#Etapa` (local) y `"DB_Robot".RB_Listo` (global). (d) Tabla de interfaz arriba del editor. (e) Error: pensar que `"M_P6"` y `#P6` son la misma variable; `#P6` recibe una copia al llamar.

**Contacto NA y NC (KOP).** (a) NA deja pasar cuando la variable es 1; NC cuando es 0. (b) `--| |--` y `--|/|--`. (c) En FC_Seguridad el contacto `"HMI".HMI_ParoSim` es **NC** (deja pasar cuando PARO=0). (d) `FC_Seguridad` red 1. (e) **Error clave:** el contacto del programa no es la seta. La seta física es NC (cierra el circuito cuando no está pulsada) y entra por `%I0.7`; en el programa se usa un contacto **normalmente abierto** sobre esa entrada (1 = sana).

**Bobina, serie, paralelo, AND, OR, NOT.** (a) Bobina = "resultado"; serie = Y; paralelo = O; NOT = lo contrario. (b) AND = serie, OR = paralelo. (c) FC_Entradas red 8: `I7_Marcha` en paralelo con `HMI_Marcha` → `M_Marcha`. (d) FC_Entradas red 8. (e) Error: confundir una bobina con "energiza el motor": una bobina `M_*` solo escribe una marca.

**OB, FC, FB, DB.** OB: lo llama el sistema (Main [OB1] cada scan). FC: función sin memoria. FB: bloque con memoria que necesita DB de instancia. DB: solo datos. **DB global**: lo usa todo el programa (`HMI [DB2]`, `DB_Robot`). **DB de instancia**: memoria de un FB (`FB_Principal_SCL_DB [DB16]`, `DB_Comm_PC [DB17]`). **Multiinstancia**: un FB dentro de otro; no tiene DB propio, vive en el del padre (`Sec : "FB_Secuencia_SCL"` en FB_Principal_SCL). [VISTO EN TIA]. Error: decir que FB_Secuencia_SCL tiene su propio DB; no lo tiene.

**Flanco y R_TRIG.** (a) El instante en que algo pasa de 0 a 1. (b) `R_TRIG`: `.Q` vale 1 solo un scan cuando `CLK` sube. (c) `#rMarcha(CLK := #Marcha_Cmd)`. (d) FB_Secuencia_SCL, sección "1. Flancos". (e) Error: usar el nivel de MARCHA; si la marcha queda pulsada la secuencia arrancaría repetidamente.

**TON.** (a) Cronómetro que cuenta mientras se lo permiten. (b) `TON_TIME`: `IN` habilita; `PT` tiempo preseleccionado; `ET` tiempo transcurrido; `Q` pasa a 1 cuando ET ≥ PT. Si IN cae a 0, ET vuelve a 0. (c) `#tLect(IN := (#Etapa = #E_POS_LECTURA), PT := #T_Lectura)`. (d) FB_Secuencia_SCL sección 2. (e) Error: olvidar que Q vuelve a 0 si IN cae; no es memoria.

**Orden, mando, salida física.** Orden = lo que la secuencia pide (`MB_Orden`). Mando = orden ya pasada por enclavamientos (`M_MB`). Salida = lo que el PLC activa tras habilitar con emergencia (`%Q0.2`). Error: llamarlos igual.

**Enclavamiento, reconocer, acusar, rearme.** Enclavamiento: condición que bloquea una acción (cintas no arrancan con cilindro pedido). *Reconocer* la falla: orden al PLC (RECONOCER → `HMI_Reconocer`) que limpia alarmas y permite salir de 98/99. *Acusar* un mensaje: acción del visor del panel sobre el aviso mostrado. *Nueva marcha*: flanco de MARCHA tras reconocer.

**Cliente, servidor, Ethernet, TCP, trama, handshake.** Ethernet: cable. TCP: conexión confiable. Cliente: quien abre la conexión (PLC). Servidor: quien espera (Ubuntu, `192.168.125.50:2000`) [EXPORT]. Trama: paquete de 4 bytes (0x5A, SEQ, bits, XOR) [EXPORT]. Handshake: intercambio solicitud→resultado→acuse. **TCP vs PROFINET:** PROFINET es la familia industrial de Siemens sobre Ethernet; aquí el intercambio con Ubuntu es TCP abierto (`TCON/TSEND/TRCV`) usando la interfaz Ethernet de la CPU (`"Local~PROFINET_interface_1"` es solo el nombre del puerto).

**Start value, Monitor value, retentividad.** Start value: valor con que nace la variable en la tabla offline. Monitor value: valor actual en la CPU (solo online). Retain: casilla de la tabla; **no** concluyas qué se conserva solo por la casilla; hay que revisar configuración efectiva e inicialización.

## 4. Mapa de la mesa y entradas/salidas

Componentes [informe + código]: tres cintas (MA, MB, MC), tres cilindros (CW, CZ, CX), seis sensores P1–P6, PLC, panel KTP400, PC Ubuntu (servidor), cámara y robot ABB.

```
HMI ──(Ethernet)── PLC_1 ──(Ethernet / TCP)── PC Ubuntu ── cámara
                    │                            └── robot ABB
              entradas P1-P6, marcha, seta
              salidas MA, MB, MC, CW, CZ, CX
```
(Esquema de la arquitectura según informe y código; las IP del PLC .30, HMI .67 y Ubuntu .50 vienen del informe/export; no verifiqué las IP en Device configuration.)

| Señal | Dirección [VISTO EN TIA] | Marca imagen | Función |
|---|---|---|---|
| I1_P1 | %I0.0 | M_P1 %M100.0 | P1, cinta 1 lado CX (título de red) |
| I2_P2 | %I0.1 | M_P2 %M100.1 | P2, cinta 1 junto a CZ |
| I3_P3 | %I0.2 | M_P3 %M100.2 | P3, cinta 3 |
| I4_P4 | %I0.3 | M_P4 %M100.3 | P4, cinta 2 entrada |
| I5_P5 | %I0.4 | M_P5 %M100.4 | P5 [VISTO EN TIA, red 5] |
| I6_P6 | %I0.5 | M_P6 %M100.5 | P6, cinta 2, lectura |
| I7_Marcha | %I0.6 | M_Marcha %M100.7 | pulsador de marcha (OR con HMI) |
| I8_Emergencia | %I0.7 | M_Emergencia_OK %M100.6 | seta, 1 = sana |

| Salida | Dirección | Marca de mando | Dispositivo |
|---|---|---|---|
| Q1_MA | %Q0.0 | M_MA %M200.0 | motor cinta 1 |
| Q2_MB | %Q0.2 | M_MB %M200.1 | motor cinta 2 |
| Q3_MC | %Q0.1 | M_MC %M200.2 | motor cinta 3 |
| Q4_CX | %Q0.3 | M_CX %M200.5 | cilindro CX |
| Q5_CZ | %Q0.4 | M_CZ %M200.4 | cilindro CZ |
| Q6_CW | %Q0.5 | M_CW %M200.3 | cilindro CW |

Nota de evidencia: las direcciones `%Q` de FC_Salidas redes 2–6 las vi en pantalla; la red 1 (MA) la tomo de la lista de tags. Que cada `%Q` esté **cableada** a ese actuador físico: [PENDIENTE] (necesita los planos o verificación en la mesa; el informe incluye planos de conexión).

## 5. Interfaz de un bloque

Ruta: abre el bloque; arriba está la tabla de interfaz.

| Sección | Qué es | Ejemplo en mi proyecto |
|---|---|---|
| Input | lo que el bloque solo lee | `FB_Principal_SCL`: EmergenciaOK, Marcha_Cmd, Reconocer_Cmd |
| Output | lo que calcula y entrega | FB_Principal_SCL: Falla_Vigilancia, Falla_Robot, Falla_Enlace |
| InOut | lo que lee y modifica (pasa por referencia) | FC_Alarmas: AlarmaComunicacion, AlarmaVigilancia |
| Temp | variables de paso; se pierden al terminar | FB_Principal_SCL: Mando_MA…Mando_CX |
| Static | memoria entre scans (solo FB) | Sec (multiinstancia), tLect, rMarcha, EtapaAnt |
| Constant | valores fijos con nombre | E_REPOSO=0 … E_FALLA=99 |
| Return | valor devuelto; aquí `Void` | FC_Entradas : Void |

Columnas: **Name**; **Data type**; **Default value / Start value** (valor inicial); **Monitor value** (solo online; no aparece offline); **Comment**. `#` = variable de la interfaz del propio bloque; entre comillas `"..."` = variable global (tabla de tags o DB). La tabla de interfaz de FC_Entradas está vacía [VISTO EN TIA] porque lee y escribe globales directamente (se ve en cada red).

## 6. FC_Entradas [FC1]

**A. Ubicación.** PLC_1 → Program blocks → 01_Entradas_y_Seguridad → FC_Entradas [FC1] → Networks 1 a 9. Lenguaje KOP/LAD [VISTO EN TIA]. Título de bloque vacío; comentarios de red 1–6 repetidos ("Red 1 Sensor …").
**B. Para qué sirve.** Copia las entradas físicas a marcas. Lo llama Main [OB1] red 1, cada scan, lo primero. Dependen de él FB_Principal_SCL, FB_Secuencia_SCL (vía `M_P*`), FC_Seguridad (vía `M_Emergencia_OK`, `M_Marcha`).
**C. Interfaz.** Solo Return `FC_Entradas : Void` [VISTO EN TIA]. Sin parámetros: usa globales.

**D/E. Redes** (en KOP: contacto `--| |--` → bobina `--( )--`)

Red 1–6 (idénticas en forma):
```
%I0.5 "I6_P6"  ──| |──────────────( )── %M100.5 "M_P6"
```
Contacto NA sobre la entrada; bobina sobre la marca. Si la entrada vale 1, la marca 1; si 0, la marca 0 (la bobina simple se escribe cada scan). Si falta el sensor (cable cortado, sin alimentación) la entrada queda 0 y el programa ve "no hay caja": la secuencia esperará hasta `T_Vigilancia` y pasará a 99.
Direcciones vistas: red 5 `%I0.4`→`%M100.4`; red 6 `%I0.5`→`%M100.5` [VISTO EN TIA]; redes 1–4 vistas en la pasada anterior.

Red 7 (título: "Imagen de I8_Emergencia (%I0.7, NC): 1 = sana, 0 = accionada (no se invierte)"):
```
%I0.7 "I8_Emergencia" ──| |────────( )── %M100.6 "M_Emergencia_OK"
```
Entrada 1 (seta sana) → marca 1. Seta pulsada o cable cortado → entrada 0 → marca 0 → todo el programa trata "emergencia". Esto es lógica de falla segura *por software*.

Red 8:
```
%I0.6 "I7_Marcha" ──┬──| |──────────( )── %M100.7 "M_Marcha"
%DB2.DBX0.0 "HMI".HMI_Marcha ──┘
```
Dos contactos NA **en paralelo** = OR. `%DB2.DBX0.0` es la dirección que TIA muestra sobre el nombre simbólico `"HMI".HMI_Marcha`; en la lógica se escribió el nombre, no la dirección.

Red 9: vacía a propósito ("Reservada: sin logica") [VISTO EN TIA].

**Tabla de verdad (red 8)** — simplificada: solo OR; M_Marcha no incluye otras condiciones.

| I7_Marcha | HMI_Marcha | M_Marcha |
|---|---|---|
| 0 | 0 | 0 |
| 1 | 0 | 1 |
| 0 | 1 | 1 |
| 1 | 1 | 1 |

| Entrada o dato | De dónde viene | Qué hace el bloque | Resultado | A dónde va |
|---|---|---|---|---|
| I6_P6 `%I0.5` | sensor P6 | copia | M_P6 | `#Sec(P6 := "M_P6")` en FB_Principal_SCL |
| I8_Emergencia `%I0.7` | seta NC | copia sin invertir | M_Emergencia_OK | FC_Seguridad red 1 |
| I7_Marcha / HMI_Marcha | pulsador / botón del panel | OR | M_Marcha | FC_Seguridad red 2 |

**F. Ejemplo.** `P6 → I6_P6 (%I0.5) → FC_Entradas red 6 → M_P6 (%M100.5) → FB_Principal_SCL (#Sec.P6) → FB_Secuencia_SCL (rP6) → Etapa → DB_Secuencia.Etapa → tag HMI "Etapa" → campo PASO`. Conexiones vistas: FC_Entradas red 6, FB_Principal_SCL (código), tag `Etapa` → `DB_Secuencia.Etapa` (tabla de tags del HMI) [VISTO EN TIA]; `rP6`, etapa 10→11 [EXPORT]; que el campo PASO esté ligado al tag `Etapa`: [PENDIENTE] (no abrí sus propiedades). Observado en mesa: la secuencia avanza al pasar la caja [MESA, reportado por la usuaria].

**G. Defensa.**
- 20 s: "FC_Entradas copia cada entrada física a una marca interna. El resto del programa solo usa esas marcas; así hay un único lugar que toca las entradas, y la emergencia se lee tal cual: 1 es sana."
- 1 min: añade NC, cable cortado = emergencia, marcha = pulsador OR HMI.
- Mostrar: FC_Entradas red 7 y red 8.
- Repregunta: "¿Por qué no invertiste la emergencia?" → Porque la seta es NC: 1 = sana; si se corta el cable la entrada baja a 0 y se detecta como emergencia sin lógica extra.
- Error común: decir que la seta es "normalmente abierta".

## 7. Sin comprobar · Práctica · Dónde mostrarlo

Sin comprobar: valores online; cableado real de cada entrada; IP en Device configuration; campo PASO ligado a `Etapa`.
Práctica: (1) ¿Qué vale `M_P5` si `I5_P5`=1? (2) ¿Qué pasa si se corta el cable de la seta? (3) ¿Es `%DB2.DBX0.0` una dirección escrita en la lógica? Respuestas: (1) 1; (2) la entrada baja a 0, `M_Emergencia_OK`=0, emergencia; (3) no, TIA la muestra sobre el nombre simbólico.
Mostrar en TIA: FC_Entradas redes 5–8; árbol de carpetas.
