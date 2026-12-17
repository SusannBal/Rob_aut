# 03 · FB_Principal_SCL y FB_Secuencia_SCL

## Índice
1. Estado y fuentes · 2. FB_Principal_SCL (interfaz, tiempos/LIMIT, llamadas, publicación) · 3. FB_Secuencia_SCL: interfaz, flancos, temporizadores, transiciones globales, CASE · 4. Etapa por etapa · 5. Señales al robot · 6. Tablas de scans · 7. Recorridos A (blanca), B (negra), C (no segura), D (cíclico) · 8. Defensa · 9. Sin comprobar

> **Actualización:** FB_Secuencia_SCL se vio **completo en pantalla (líneas 1–269 e interfaz)** y la lógica coincide con el export; solo difieren comentarios (marcados "v0.3" en el proyecto). Ver `08`. Donde este archivo diga [EXPORT] para este bloque, léelo como [VISTO EN TIA].

## 1. Estado y fuentes
- **FB_Principal_SCL [FB4]** (02_Secuencia): interfaz y código [VISTO EN TIA]; el texto de abajo coincide con el `.scl` exportado en lo que vi [EXPORT].
- **FB_Secuencia_SCL [FB3]**: interfaz y primeras ~40 líneas, y las últimas ~20 (desde `99:` hasta "EtapaAnt ya no se guarda aqui") [VISTO EN TIA]; el resto del código citado [EXPORT] — **no comparado completo con el bloque abierto**. El código en TIA termina en la línea 269; el export numera distinto porque incluye cabecera; **busca por frase, no por número de línea**.
- Offline: no hay Monitor values.

## 2. FB_Principal_SCL [FB4]

**A.** PLC_1 → Program blocks → 02_Secuencia → FB_Principal_SCL [FB4]. DB de instancia: `FB_Principal_SCL_DB [DB16]` en 08_Datos [VISTO EN TIA] (ver `08`).
**B.** Director del ciclo: convierte tiempos del HMI, llama la secuencia, aplica enclavamientos, publica a robot/HMI. Lo llama Main red 3 cada scan.
**C. Interfaz [VISTO EN TIA]:** Input EmergenciaOK, Marcha_Cmd, Reconocer_Cmd; Output Falla_Vigilancia, Falla_Robot, Falla_Enlace; InOut vacío; **Static** `Sec : "FB_Secuencia_SCL"` (multiinstancia: la memoria de la secuencia vive dentro de DB16); **Temp** Mando_MA/MB/MC/CW/CZ/CX, RechazoCintas, RechazoCilindros.

**D/E. Tiempos con LIMIT** (texto del código):
```scl
"DB_Ajustes".T_Lectura := DINT_TO_TIME(LIMIT(MN := 200, IN := "HMI".T_Lectura_ms, MX := 30000));
```
- `"HMI".T_Lectura_ms`: DInt (ms) del DB HMI, escrito por el panel.
- `LIMIT(MN, IN, MX)`: si IN<MN devuelve MN; si IN>MX devuelve MX; si no, IN.
- `DINT_TO_TIME`: convierte ms a tipo `Time` (que exige el temporizador).
- `:=` guarda el resultado en `"DB_Ajustes".T_Lectura`.
- Se ejecuta cada scan, así que un cambio en el HMI actúa en el siguiente scan.

| Tiempo | Origen (DInt ms) | Límite | Destino |
|---|---|---|---|
| T_Lectura, T_CZ, T_Fin | HMI.T_Lectura_ms, T_CZ_ms, T_Fin_ms | 200–30000 | DB_Ajustes |
| T_Vigilancia, T_Robot | HMI.T_Vigilancia_ms, T_Robot_ms | 1000–120000 | DB_Ajustes |
| T_CW, T_CZ_empuje, T_CX, T_Retorno | HMI.T_CW_ms, T_CZe_ms, T_CX_ms, T_Ret_ms | 200–10000 | DB_Ajustes |

**Ejercicio LIMIT con `T_Lectura_ms` (rango 200–30000):** 100 → **200**; 1850 → **1850**; 40000 → **30000**. Para `T_Robot_ms` (1000–120000): 500 → 1000; 60000 → 60000; 150000 → 120000.
**Qué significa 1850 ms físicamente:** es solo el Start value en `HMI [DB2]` (no es el valor online). Si ese fuera el valor actual, tras detectar P6 la cinta 2 seguiría girando 1,85 s antes de parar para la lectura. El efecto real en la caja: [PENDIENTE] (depende de velocidad de cinta y de la posición del sensor).

**Llamada a la secuencia** (texto real; muestro las líneas clave):
```scl
#Sec(P1 := "M_P1", P2 := "M_P2", P3 := "M_P3", P6 := "M_P6",
     Marcha_Cmd := #Marcha_Cmd, Reconocer_Cmd := #Reconocer_Cmd, EmergenciaOK := #EmergenciaOK,
     Ciclico := "HMI".HMI_Ciclico,
     RB_Listo := "DB_Robot".RB_Listo,
     RB_ResNegro := "DB_Robot".RB_ResNegro OR "Prueba_Negro",
     RB_ResBlanco := "DB_Robot".RB_ResBlanco OR "Prueba_Blanco",
     RB_ResNoSeguro := "DB_Robot".RB_ResNoSeguro OR "Prueba_NoSeguro",
     RB_RetiroCompleto := "DB_Robot".RB_RetiroCompleto, RB_FueraDeZona := "DB_Robot".RB_FueraDeZona,
     T_Lectura := "DB_Ajustes".T_Lectura, ... T_Robot := "DB_Ajustes".T_Robot);
```
Una **multiinstancia** se llama con `#Sec(...)` (con `#`, porque `Sec` es variable Static local). El **OR con `Prueba_*`** mezcla el resultado real con los botones de la pantalla Pruebas: si una marca `Prueba_*` queda en 1, la lectura "real" queda contaminada. [VISTO EN TIA]

**Enclavamientos y publicación:**
```scl
"FC_Cintas_SCL"(MA_Orden := #Sec.MA_Orden, ... CW_Salida := "M_CW", ..., Mando_MA => #Mando_MA, ...);
"M_MA" := #Mando_MA;  "M_MB" := #Mando_MB;  "M_MC" := #Mando_MC;
"FC_Cilindros_SCL"(CW_Orden := #Sec.CW_Orden, ..., MA_Salida := "M_MA", ..., RB_FueraDeZona := "DB_Robot".RB_FueraDeZona, ...);
"M_CW" := #Mando_CW;  "M_CZ" := #Mando_CZ;  "M_CX" := #Mando_CX;
"DB_Robot".PLC_CajaEnLectura := #Sec.PLC_CajaEnLectura;  (idem PLC_ResultadoRecibido, PLC_ModoCiclico, PLC_Emergencia)
"DB_Secuencia".Etapa := #Sec.Etapa;  Resultado; CntNegras; CntBlancas; CntRecirc
#Falla_Vigilancia := #Sec.Falla_Vigilancia; ... (Robot, Enlace)
```
Orden importante: FC_Cintas va primero; FC_Cilindros ya usa `M_MA/MB/MC` recién calculadas. `#Sec.X` lee un Output de la multiinstancia.

| Entrada o dato | De dónde viene | Qué hace | Resultado | A dónde va |
|---|---|---|---|---|
| T_Lectura_ms | HMI [DB2] | LIMIT + DINT_TO_TIME | T_Lectura (Time) | DB_Ajustes → `#Sec(T_Lectura)` → PT de tLect |
| M_P6 | FC_Entradas | pasa a `#Sec.P6` | rP6 | etapa 10 → 11 |
| MB_Orden | `#Sec` | FC_Cintas_SCL | Mando_MB → `M_MB` | FC_Salidas → `%Q0.2` |
| Etapa | `#Sec` | copia | `"DB_Secuencia".Etapa` | HMI (PASO), FC_Alarmas |

**G. Defensa.** 20 s: "FB_Principal_SCL no decide nada: limita los tiempos del HMI, llama a la secuencia, pasa sus órdenes por los enclavamientos y publica al robot y al HMI." Mostrar: sección de `LIMIT`, la llamada `#Sec(` y los `"M_MA" := ...`. Repregunta: "¿Dónde está la memoria de la secuencia?" → en `FB_Principal_SCL_DB [DB16]` por la multiinstancia `Sec`. Error: decir que tiene su DB propio.

## 3. FB_Secuencia_SCL [FB3] — estructura

**A.** PLC_1 → Program blocks → 02_Secuencia → FB_Secuencia_SCL [FB3]. Cabecera del export: versión 0.3, `S7_Optimized_Access := TRUE`.
**C. Interfaz** [VISTO EN TIA la tabla; detalle del export]:
- **Input:** P1, P2, P3, P6; Marcha_Cmd; Reconocer_Cmd; EmergenciaOK ("contacto NC: TRUE = sana"); Ciclico; RB_Listo, RB_ResNegro/Blanco/NoSeguro, RB_RetiroCompleto, RB_FueraDeZona; tiempos T_Lectura, T_CZ, T_Fin, T_CW, T_CZ_empuje, T_CX, T_Retorno, T_Vigilancia, T_Robot (Time).
- **Output:** MA/MB/MC/CW/CZ/CX_Orden; PLC_CajaEnLectura, PLC_ResultadoRecibido, PLC_ModoCiclico, PLC_Emergencia; Falla_Vigilancia/Robot/Enlace (**se mantienen hasta reconocer**: por eso son Output de un FB, conservan su valor entre scans); Etapa, Resultado, CntNegras, CntBlancas, CntRecirc.
- **Static:** Ruta, EtapaAnt, CicloGuardado, `R_TRIG` rMarcha/rReconocer/rP1/rP2/rP3/rP6, `TON_TIME` tLect/tCZp/tFin/tCW/tCZe/tCX/tRet/tVig/tRobot. (Static porque deben recordar su estado entre scans.)
- **Temp:** nRes, vigilando. **Constant:** E_REPOSO=0 … E_FALLA=99.
- Comentario de interfaz de `CicloGuardado`: "modo ciclico fijado al pedir la lectura". La **asignación real** está en el código de la etapa 11 (ver abajo): ocurre cuando vence `tLect`, justo antes de pasar a 20.

**Sección 1 — flancos y nRes**
```scl
#rMarcha(CLK := #Marcha_Cmd);  ... #rP6(CLK := #P6);
#nRes := BOOL_TO_INT(#RB_ResNegro) + BOOL_TO_INT(#RB_ResBlanco) + BOOL_TO_INT(#RB_ResNoSeguro);
```
`rX.Q` es 1 un solo scan cuando la entrada sube. `nRes` cuenta cuántos bits de color están activos (0, 1, 2 o 3).

Tabla de verdad de resultados (simplificada: en la etapa 20 además se exige `PLC_CajaEnLectura` ya publicada):

| Negro | Blanco | NoSeguro | nRes | Resultado que se guarda |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | (nada, sigue esperando) |
| 1 | 0 | 0 | 1 | 1 negro |
| 0 | 1 | 0 | 1 | 2 blanco |
| 0 | 0 | 1 | 1 | 3 no seguro |
| 1 | 1 | 0 | 2 | 3 no seguro (dos a la vez) |
| 1 | 1 | 1 | 3 | 3 no seguro |

**Sección 2 — temporizadores** (cada uno corre solo en su etapa; al salir se reinicia):
```scl
#tLect(IN := (#Etapa = #E_POS_LECTURA), PT := #T_Lectura);
#tCW(IN := ((#Etapa = #E_CW_EXTIENDE) AND #RB_FueraDeZona), PT := #T_CW);
#tRet(IN := ((#Etapa = #E_CW_RETORNA) OR (#Etapa = #E_CZ_RETORNA) OR (#Etapa = #E_CX_RETORNA)), PT := #T_Retorno);
#vigilando := (#Etapa = #E_AVANCE_P6) OR (#Etapa = #E_MC_P3) OR (#Etapa = #E_MC_MA_P2) OR (#Etapa = #E_MA_P1)
              OR ((#Etapa = #E_CW_EXTIENDE) AND NOT #RB_FueraDeZona);
#tVig(IN := #vigilando AND (#Etapa = #EtapaAnt), PT := #T_Vigilancia);
#EtapaAnt := #Etapa;
#tRobot(IN := ((#Etapa = #E_SOLICITUD) OR (#Etapa = #E_ACUSE) OR (#Etapa = #E_NEGRO_RETIRO)), PT := #T_Robot);
```
- `tVig`: vigila que la caja llegue al sensor; `Etapa = EtapaAnt` hace que en el **primer scan tras cambiar de etapa** IN=0 y se reinicie (así P1 recibe todo `T_Vigilancia` después de P2). `EtapaAnt` se guarda **aquí**, no al final del scan.
- `tRobot`: **plazo total** de las etapas 20+21+30; no se reinicia entre ellas.
- `tCW` cuenta solo con el brazo fuera de zona.
- **T_CZ vs T_CZ_empuje:** `T_CZ` (tCZp, etapa 41) = cuánto sigue MC tras P3 para que la caja quede frente a CZ; `T_CZ_empuje` (tCZe, etapa 50) = cuánto tiempo el vástago de CZ permanece extendido.

**Sección 3 — transiciones globales**
```scl
IF (#Etapa <> #E_EMERGENCIA) AND NOT #EmergenciaOK THEN  #Etapa := #E_EMERGENCIA;
ELSIF (#Etapa <> #E_EMERGENCIA) AND (#Etapa <> #E_FALLA) THEN
   IF #tVig.Q THEN #Falla_Vigilancia := TRUE; #Etapa := #E_FALLA;
   ELSIF #tRobot.Q THEN #Falla_Robot := TRUE; #Etapa := #E_FALLA;
   ELSIF (#Etapa <> #E_REPOSO) AND NOT #RB_Listo THEN #Falla_Enlace := TRUE; #Etapa := #E_FALLA;
   END_IF;
END_IF;
```
Prioridad: emergencia > vigilancia > robot sin respuesta > enlace/robot no listo. Se evalúa **antes** del CASE, así que cortan cualquier etapa.

**Sección 4:** las seis órdenes a FALSE cada scan; **cada etapa activa solo las suyas** (así si la etapa cambia, la orden cae sola sin SET/RESET).
**Sección 5:** `CASE #Etapa OF … ELSE #Etapa := #E_FALLA; END_CASE;` — una etapa por scan; etapa inválida → falla.

## 4. Etapa por etapa

| Etapa | Representa | Se llega desde | Consulta | Órdenes | Temporizador | Avanza cuando | Falla posible |
|---|---|---|---|---|---|---|---|
| 0 reposo | espera | 70/30/98/99 | `rMarcha.Q`, EmergenciaOK, RB_Listo, sin Falla_* | — | — | marcha válida → 10 (`Resultado:=0`) | — |
| 10 | MB lleva caja a P6 | 0, 51, 72 | `rP6.Q` | MB | tVig | P6 → 11 | tVig |
| 11 | posicionar lectura | 10 | `tLect.Q` | MB (no en el scan en que vence) | tLect (T_Lectura) | vence → `Resultado:=0; CicloGuardado:=Ciclico` → 20 | — |
| 20 | solicitud de lectura | 11 | `PLC_CajaEnLectura`, nRes | — | tRobot (inicia) | resultado válido → 21 | tRobot |
| 21 | acuse | 20 | `nRes=0` | — | tRobot | nRes=0 y según Resultado: negro normal→30; negro cíclico→CntNegras+1, Ruta=2, →31; blanco→Ruta=2,→31; no seguro→Ruta=3,→31 | tRobot |
| 30 | retiro negra (modo normal) | 21 | `RB_RetiroCompleto AND RB_FueraDeZona` | — | tRobot | CntNegras+1 → 0 | tRobot |
| 31 | CW extiende | 21 | `RB_FueraDeZona`, `tCW.Q` | CW (=RB_FueraDeZona) | tCW (T_CW), tVig si brazo en zona | tCW.Q → 32 | tVig (brazo no sale) |
| 32 | CW retorna | 31 | `tRet.Q` | — | tRet (T_Retorno) | Ruta=3→40; si no →60 | — |
| 40 | MC hasta P3 | 32 | `rP3.Q` | MC | tVig | P3 → 41 | tVig |
| 41 | posicionar frente a CZ | 40 | `tCZp.Q` | MC | tCZp (T_CZ) | → 50 | — |
| 50 | CZ extiende | 41 | `tCZe.Q` | CZ | tCZe (T_CZ_empuje) | → 51 | — |
| 51 | CZ retorna | 50 | `tRet.Q` | — | tRet | CntRecirc+1 → 10 | — |
| 60 | MC+MA hasta P2 | 32 | `rP2.Q` | MC, MA | tVig | P2 → 61 | tVig |
| 61 | MA hasta P1 | 60 | `rP1.Q` | MA | tVig (reiniciado) | P1 → 62 | tVig |
| 62 | posicionar final | 61 | `tFin.Q` | MA | tFin (T_Fin) | → 70 | — |
| 70 | decide | 62 | Resultado, **Ciclico en vivo** | — | — | si Resultado=2: CntBlancas+1; Ciclico→71, si no →0 | — |
| 71 | CX extiende | 70 | `tCX.Q` | CX | tCX (T_CX) | → 72 | — |
| 72 | CX retorna | 71 | `tRet.Q` | — | tRet | → 10 | — |
| 98 | emergencia | cualquiera | `EmergenciaOK AND rReconocer.Q` | todo 0 | — | → 99 si hay falla pendiente, si no → 0 | — |
| 99 | falla | cualquiera | `rReconocer.Q AND RB_Listo AND EmergenciaOK` | todo 0 | — | limpia Falla_*, `Resultado:=0`, → 0 | — |

**Qué debe mostrar el HMI:** `PASO` = Etapa; textos de `Etapa_Texto` (lista de texto) para los números; EMERGENCIA en 98/alarma; FALLA en 99 (cómo se ligan: ver archivo 06). Qué es [MESA]: ver sección 7 (resumen de pruebas) y archivo 07; el HMI mostrando cada texto en el panel real: [PENDIENTE].

**Contadores:** CntNegras +1 en etapa 21 (negra en cíclico) o en etapa 30 (negra normal); CntBlancas +1 en etapa 70 si Resultado=2 (ambos modos); CntRecirc +1 en etapa 51.

**Negro en cíclico:** sigue la ruta blanca (supuesto; el informe lo atribuye a la respuesta del docente del 14-dic).
**Desactivar el cíclico:** durante 20, 21 y 30 se usa `CicloGuardado` (decidido al vencer T_Lectura). En la etapa 70 se lee `Ciclico` **en vivo**: si se desactivó durante el recorrido, la caja termina en 70→0 y se detiene para retiro.

## 5. Señales al robot (sección 6 del código)
```scl
#PLC_CajaEnLectura := (#Etapa = #E_SOLICITUD) AND (#EtapaAnt = #E_SOLICITUD) AND (#PLC_CajaEnLectura OR (#nRes = 0));
#PLC_ResultadoRecibido := (#Etapa = #E_ACUSE);
IF (#Etapa = #E_SOLICITUD) OR (#Etapa = #E_ACUSE) OR (#Etapa = #E_NEGRO_RETIRO) THEN #PLC_ModoCiclico := #CicloGuardado; ELSE #PLC_ModoCiclico := #Ciclico; END_IF;
#PLC_Emergencia := (NOT #EmergenciaOK) OR (#Etapa = #E_EMERGENCIA);
```
`PLC_CajaEnLectura`: se publica cuando la etapa 20 lleva ≥1 scan (`EtapaAnt=20`: así `MB_Orden` ya estaba en 0) y el robot no tiene resultado pendiente (`nRes=0`); se **autorretiene** (`PLC_CajaEnLectura OR …`) hasta salir de 20.

## 6. Scans (lógicos, [DEDUCIDO]; el movimiento físico y el envío TCP no se midieron)

**P6 detectado → T_Lectura → solicitud.** (T_Lectura = 1850 ms solo si ese fuera el valor vigente; Start value)

| Scan | Etapa al comenzar | Entrada | Orden | Temporizador | Señal publicada | Etapa al terminar |
|---|---|---|---|---|---|---|
| a | 10 | M_P6 0→1, `rP6.Q`=1 | MB=1 | — | — | 11 |
| a+1 | 11 | M_P6=1 | MB=1 | tLect IN=1, ET empieza | — | 11 |
| … | 11 | | MB=1 | ET < PT | — | 11 |
| b | 11 | | **MB=0** (rama `IF tLect.Q`) | tLect.Q=1 | `PLC_CajaEnLectura`=0 (EtapaAnt=11) | 20 (`CicloGuardado:=Ciclico`, `Resultado:=0`) |
| b+1 | 20 | | MB=0 | tLect reinicia; tRobot IN=1 | `EtapaAnt`=20 → `PLC_CajaEnLectura`=1 | 20 (el CASE usa el valor viejo =0: no acepta aún) |
| b+2 | 20 | Ubuntu pone un color | | tRobot corre | `PLC_CajaEnLectura`=1 (autorretenida) | 21 si `Resultado≠0` |
| b+3 | 21 | color sigue | | tRobot corre | `PLC_ResultadoRecibido`=1 | 21 hasta nRes=0 |

La solicitud sale por TCP en la siguiente trama: el código intenta enviar al recibir una trama o, de respaldo, cuando vence un temporizador de 100 ms; `FC_Enlace_PC` envía lo publicado en el scan anterior. El tiempo real de entrega a Ubuntu **no se midió** [PENDIENTE] (sin traza).

**P2 detectado, 60→61.**

| Scan | Etapa | Entrada | Órdenes | tVig | Etapa final |
|---|---|---|---|---|---|
| c | 60 | M_P2 0→1; `rP2.Q`=1 | MC=1, MA=1 | corriendo | 61 |
| c+1 | 61 | | MA=1, **MC=0** | IN=0 (Etapa≠EtapaAnt) → reinicia | 61 |
| c+2 | 61 | | MA=1 | IN=1, cuenta T_Vigilancia completo | 61 hasta `rP1.Q` |

**P2 ya estaba en 1 al entrar a 60:** `R_TRIG` detecta solo cambio 0→1; si P2 ya era 1, **no hay flanco** y la etapa no avanza; vencerá `tVig` → 99. [DEDUCIDO]. En la mesa esto equivale a "caja ya sobre P2 al empezar".

## 7. Recorridos

**A. Caja blanca (normal).** MARCHA (flanco) → 10 (MB) → P6 → 11 (T_Lectura) → 20 (`PLC_CajaEnLectura`) → color blanco → 21 (`PLC_ResultadoRecibido`, `nRes=0`) → 31 (CW, solo con `RB_FueraDeZona`) → 32 (T_Retorno) → 60 (MC+MA) → P2 → 61 (MA) → P1 → 62 (T_Fin) → 70 (CntBlancas+1) → 0. Salidas: Q2_MB; luego Q6_CW (cintas detenidas por enclavamiento); luego Q3_MC y Q1_MA, después solo Q1_MA. En el HMI: PASO 10, 11, 20, 21, 31, 32, 60, 61, 62, 70, 0; BLANCAS +1. Evidencia: flujo completo y contador correcto [MESA, reportado]; el color blanco: depende de si fue la cámara o un resultado simulado [PENDIENTE: confirmar cuál se usó en cada ensayo].

**B. Caja negra (normal).** …→ 21 con negro → 30: el **PLC** solo espera `RB_RetiroCompleto AND RB_FueraDeZona` (con `tRobot` vigilando 20+21+30); el **robot** debe retirar físicamente la caja. Al cumplirse, CntNegras+1 → 0. [MESA]: recorrido hasta lectura y retorno observado con caja, color negro y retiro **simulados**; el retiro físico por el ABB [PENDIENTE]. Simulador Python del otro agente (32 casos) [SIMULADO].

**C. No segura.** 21 con Resultado=3 (o dos bits) → Ruta=3 → 31 CW pasa la caja a cinta 3 → 32 → 40 (MC hasta P3) → 41 (T_CZ) → 50 (CZ extiende, T_CZ_empuje) → 51 (retorna, CntRecirc+1) → **10**: vuelve a leer sin MARCHA porque la etapa 51 asigna `Etapa := E_AVANCE_P6` directamente (no pasa por el reposo 0, que es donde se exige la marcha). [MESA, reportado correcto; dos recirculaciones].

**D. Cíclico.** `HMI_Ciclico` en 1 → se guarda en `CicloGuardado` en el momento en que vence T_Lectura (fin de 11). Blanca: …→70 (CntBlancas+1)→71 (CX)→72→10. Negra: etapa 21 suma CntNegras y sigue ruta blanca. Si se desactiva durante el recorrido: 70 lee `Ciclico` en vivo → 0. [MESA, reportado: una lectura por vuelta].

## 8. Defensa (secuencia)
- 20 s: "Es una máquina de estados: una variable Etapa y un CASE. Cada etapa activa solo sus órdenes y avanza por un sensor o un temporizador; la emergencia y las fallas están antes del CASE y mandan sobre todo."
- 1 min: añade flancos, TON, vigilancia por sensor, handshake con el robot, contadores.
- Mostrar: interfaz Static; "2. Temporizadores"; "3. Transiciones globales"; etapa 20 y 21; "6. Senales hacia el robot".
- Repregunta: "¿Por qué no hace falta MARCHA en la recirculación?" → La 51 va directo a 10.
- Error común: decir que `CicloGuardado` se guarda al pedir la lectura "en 20": se asigna al terminar 11.

## 9. Sin comprobar
Texto del código entre las líneas no vistas en pantalla [EXPORT]; `FB_Principal_SCL_DB`; valores online; tiempo real de scan y de la trama TCP; efecto físico de cada tiempo; retiro negro con ABB real; cámara.
Práctica: (1) ¿Qué etapas suma `tRobot`? 20, 21, 30. (2) ¿Qué pasa si P1 nunca se activa en 61? tVig → 99. (3) ¿Por qué Falla_* es Output y no Temp? Debe mantenerse hasta reconocer.
