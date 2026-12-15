# Guía 06 – Estudio y defensa oral del PLC y el HMI (versión final v0.3)

Proyecto IMT-343 «Clasificación de cajas por color con recirculación y robot ABB». Preparada el 14-dic-2026 sobre el archivo `Clasificacion_Cajas_TCP_20261213_2252.zap20`, los fuentes de `tia/scl/`, el enunciado y las guías 00–05. **No cambia el programa ni las guías de prueba.**

## Cómo usar esta guía

1. Léela en orden: de lo que ves en la mesa (parte 1) a lo que piensa el PLC (2), la secuencia (3), el HMI (4), las decisiones (5) y la defensa oral (6).
2. Cada vez que leas una sección, abre TIA Portal y **encuentra lo que acabas de leer**. Defender es poder señalar.
3. Practica en voz alta: la parte 6 tiene el discurso y las preguntas.

**Etiquetas de evidencia que uso en todo el documento**

| Etiqueta | Significa | ¿Es prueba de comportamiento? |
|---|---|---|
| **CONFIG** | Lo vimos en TIA (configuración, referencias cruzadas, compilación) | No |
| **CÓDIGO** | Lo deduzco de leer el SCL v0.3 | No: es razonamiento |
| **MESA** | Se observó en la mesa y quedó registrado | Sí |
| **PENDIENTE** | Falta observarlo (mesa del 14-dic) | — |

**Estado honesto a hoy:** no hay ningún resultado de mesa registrado para la v0.3 (las casillas de las guías 01 y 04 están vacías). Lo que sí se midió con el docente el 11-dic está en `MAPA_ES_VERIFICADO.md` (sensores, marcha, seta, salidas). Cuando una decisión no tiene el motivo original escrito en el repositorio, lo marco como **«justificación técnica razonable»** (lo que puedes argumentar hoy), distinto de **«motivo documentado»**.

---

## Vocabulario que vas a necesitar (se repite en el texto, aquí está el resumen)

| Palabra | Explicación con ejemplo del proyecto |
|---|---|
| **Scan (ciclo del PLC)** | Una pasada completa del PLC: lee entradas, ejecuta `OB1` de arriba abajo, escribe salidas. Dura unos milisegundos. Ejemplo: en un scan el PLC ve `M_P2` = 1 por primera vez. |
| **Etapa** | El «estado» de la secuencia (`Etapa` = 60, 61…). Dura muchos scans. Ejemplo: la etapa 60 dura desde que MC y MA arrancan hasta que P2 detecta. |
| **Ciclo de una caja** | Todo el viaje de una caja: desde MARCHA (etapa 0 → 10) hasta volver a la etapa 0. |
| **Flanco** | El instante en que una señal pasa de 0 a 1. Ejemplo: `rP2.Q` vale 1 **solo en el scan** en que P2 pasa de 0 a 1; en los siguientes vale 0 aunque la caja siga sobre el sensor. |
| **Instancia / DB de instancia** | La «libreta» donde un FB guarda su memoria entre scans. Ejemplo: `FB_Principal_SCL_DB` [DB16]. |
| **Multiinstancia** | Un FB que vive dentro de otro FB y comparte su libreta. Ejemplo: `Sec` (`FB_Secuencia_SCL`) está dentro de `FB_Principal_SCL`; sus temporizadores se ven en `FB_Principal_SCL_DB.Sec.tVig`. |
| **Enclavamiento** | Una condición de seguridad que impide una acción aunque la secuencia la pida. Ejemplo: CZ no empuja si algún motor de cinta está en marcha. |
| **Acuse** | Dos cosas distintas: (a) `PLC_ResultadoRecibido`: el PLC avisa al robot «ya tomé tu resultado»; (b) **acuse del visor**: reconocer un mensaje en la pantalla del panel. No confundir con RECONOCER del proceso. |
| **Orden vs. mando vs. salida** | **Orden** (`MB_Orden`) = lo que pide la secuencia. **Mando** (`M_MB`) = la orden ya filtrada por enclavamientos. **Salida** (`Q2_MB`, `%Q0.2`) = el contacto físico que mueve el relé. |
| **Falla pendiente** | `Falla_Vigilancia`, `Falla_Robot` o `Falla_Enlace` en 1: quedan guardadas hasta RECONOCER en la etapa 99. |

---

# PARTE 1. Lo que puedes ver en la mesa

## 1.1 El problema, en tres frases

Una línea de envasado debe separar **cajas metálicas negras y blancas** sin que una persona decida el color. El **robot ABB lee el color** (el PLC no lo sabe por sí mismo) y el PLC mueve **tres cintas** y **tres cilindros** según el resultado: la **negra** la retira el robot; la **blanca** va hasta el punto de retiro junto a MA, donde la recoge el operador; si la lectura **no es segura**, la caja **recircula** por la cinta 3 y vuelve a leerse. En **modo cíclico** la caja nunca sale de la mesa: el proceso se repite para demostrar el circuito completo. Se procesa **una caja a la vez**.

## 1.2 Por dónde entra, quién decide el color, qué recorridos hay

- **Entrada:** inicio de la cinta 2, junto a MB; el operador coloca la caja.
- **Lectura:** final de la cinta 2, frente a CW. **Decide el color el robot ABB** (vía la laptop Ubuntu, por TCP). El PLC solo pide la lectura y recibe uno de tres resultados.
- **Cuatro recorridos posibles:**
  1. **Negra, modo normal:** el robot la retira → etapa 0.
  2. **Blanca, modo normal:** CW → cintas 3 y 1 → punto de retiro (MA); el operador la retira.
  3. **No segura:** CW → cinta 3 → CZ → vuelve a la cinta 2 entre P4 y P5 → nueva lectura (recirculación).
  4. **Cíclico:** igual que la blanca, pero al final CX la devuelve al inicio de la cinta 2 y se repite.

## 1.3 Esquema de la mesa

```
 EXTREMO A (izquierda)                                       EXTREMO B (derecha)
   CX ↓ (cinta 1 → cinta 2)
 [MA] ◄──── CINTA 1 (MA) ◄──────────────── CZ ───── CINTA 3 (MC) ◄── [MC]
        P1                 P2              │↓↑        P3
 [MB] ────► CINTA 2 (MB) ──────────────────┼───────────────────────► Robot ABB
        (entrada)           P4            CZ    P5   P6 ← lectura, frente a CW ↓ (cinta 2 → cinta 3)
```

Flechas: la caja va por la cinta 2 hacia el robot; vuelve por la cinta 3 y la cinta 1 (sentido contrario). **CW** pasa la caja de la 2 a la 3; **CZ** (pórtico) devuelve de la 3 a la 2, entre P4 y P5; **CX** pasa de la 1 a la 2.

### Mapa nombre físico → tag → dirección → función

Fuente: `tia/MAPA_ES_VERIFICADO.md` (medido con el docente el 11-dic) y `documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md`. **Dentro del programa nunca se usan las `%I` directas: `FC_Entradas` las copia a imágenes `M_*`** y `FC_Salidas` copia los mandos `M_*` a las `%Q`.

| Elemento físico | Tag PLC | Dirección | Imagen interna | Función |
|---|---|---|---|---|
| Sensor P1 (cinta 1, lado MA) | `I1_P1` | %I0.0 | `M_P1` (%M100.0) | detecta la caja al final de la cinta 1; arranca `T_Fin` |
| Sensor P2 (cinta 1, junto a CZ) | `I2_P2` | %I0.1 | `M_P2` | detecta la caja que pasó a la cinta 1; detiene MC |
| Sensor P3 (cinta 3, junto a CZ) | `I3_P3` | %I0.2 | `M_P3` | arranca `T_CZ` en la recirculación |
| Sensor P4 (cinta 2, antes de CZ) | `I4_P4` | %I0.3 | `M_P4` | solo informa (no lo usa la secuencia) |
| Sensor P5 (cinta 2, después de CZ) | `I5_P5` | %I0.4 | `M_P5` | solo informa (no lo usa la secuencia) |
| Sensor P6 (posición de lectura) | `I6_P6` | %I0.5 | `M_P6` | arranca `T_Lectura` |
| Pulsador verde (Marcha, NA) | `I7_Marcha` | %I0.6 | `M_Marcha` | orden de arranque (OR con `HMI_Marcha`) |
| Seta (NC: 1 = sana) | `I8_Emergencia` | %I0.7 | `M_Emergencia_OK` | detiene todo |
| Motor cinta 1 (MA) | `Q1_MA` | %Q0.0 | `M_MA` | lleva la caja a retiro |
| Motor cinta 3 (MC) | `Q3_MC` | %Q0.1 | `M_MC` | lleva la caja de CW hacia CZ |
| Motor cinta 2 (MB) | `Q2_MB` | %Q0.2 | `M_MB` | lleva la caja a lectura |
| Cilindro CX | `Q4_CX` | %Q0.3 | `M_CX` | cinta 1 → cinta 2 (cíclico) |
| Cilindro CZ | `Q5_CZ` | %Q0.4 | `M_CZ` | cinta 3 → cinta 2 (recirculación) |
| Cilindro CW | `Q6_CW` | %Q0.5 | `M_CW` | cinta 2 → cinta 3 |

Dato importante para defender: **P4 y P5 están cableados y se leen, pero la secuencia v0.3 no los usa** (solo P1, P2, P3, P6). Sirven para el HMI y el diagnóstico.

**Correspondencias físicas que siguen pendientes de comprobar** (honesto):
- **CONFIG:** los vínculos dibujo → tag → salida de los tres pistones están verificados por referencias cruzadas (informe 05 §3).
- **PENDIENTE (MESA):** que cada pistón físico empuje en la etapa esperada (T6.3–T6.8 de la guía 01) y que las electroválvulas sean **monoestables** (el enunciado 4.8 dice «el grupo debe verificarlo»).
- **Observación mecánica del 11-dic:** la cinta 3 vibra y la cinta 2 da saltos (avisar al docente).
- Los documentos antiguos (`04`, `05B–D`, `06`, `07`, `DISENO_*`) usan nombres viejos (`Q4_CW`, `Q6_CX`, `I7_Emergencia_NC`, `I8_Marcha`). **Vale la tabla de arriba.**

## 1.4 El viaje de una caja blanca en modo normal (contado mirando la mesa)

1. El operador pone la caja al inicio de la cinta 2 y pulsa el botón verde (o MARCHA en el panel).
2. La cinta 2 (MB) arranca; la caja pasa P4, P5 y llega a P6. Al ver P6 empieza un contador de tiempo corto (`T_Lectura`) para que la caja avance un poco más y quede **frente a CW**.
3. MB se detiene. El PLC avisa al robot: «hay una caja lista para leer».
4. El robot lee el color y contesta «blanca». El PLC anota el resultado, dice «recibido», y el robot suelta su respuesta.
5. El robot sale de la zona. CW empuja la caja a la cinta 3 y vuelve atrás.
6. Arrancan **juntas** la cinta 3 (MC) y la cinta 1 (MA): la caja viaja por la 3, pasa bajo CZ (CZ **no** actúa) y llega a la cinta 1.
7. Al ver P2, MC se detiene y MA sigue. Al ver P1 empieza `T_Fin`; al terminar, MA para con la caja junto a MA.
8. Se suma 1 a «blancas». La mesa queda en reposo; el operador retira la caja y pulsa MARCHA con la siguiente.

## 1.5 El mismo viaje, ahora con la técnica

| # | Qué ves | Señal / sensor | `Etapa` | Bloque que decide | Señales del robot | Objeto del HMI |
|---|---|---|---|---|---|---|
| 1 | Pulsas MARCHA | `I7_Marcha` o `HMI_Marcha` → `M_Marcha` | 0 → 10 | `FC_Entradas` → `FC_Seguridad` → `FB_Secuencia_SCL` (flanco `rMarcha`) | `RB_Listo` = 1 obligatorio | rótulo EN MARCHA, PASO |
| 2 | MB gira | `MB_Orden` → `M_MB` → `Q2_MB` | 10 | FB3 → `FC_Cintas_SCL` → `FC_Salidas` | — | círculo/ motor MB verde |
| 3 | La caja llega a P6 | `rP6.Q` | 10 → 11 | FB3 | — | sensor P6 cambia de color |
| 4 | MB sigue un rato y para | `tLect` (`T_Lectura`) | 11 | FB3 | — | PASO = 11 |
| 5 | Pide lectura | `PLC_CajaEnLectura` = 1 | 20 | FB3 → `FC_Enlace_PC` → `FB_Comm_PC` (TCP) | bit 1 PLC→PC | PASO = 20 |
| 6 | El robot contesta blanca | `RB_ResBlanco` = 1 | 20 → 21 | FB3 (`nRes`, `Resultado` = 2) | bit 04 PC→PLC | LECT. muestra BLANCO; la caja del dibujo se vuelve blanca |
| 7 | El robot borra su respuesta | `nRes` = 0, `PLC_ResultadoRecibido` = 1 | 21 → 31 | FB3 | bit 4 PLC→PC | PASO = 21 |
| 8 | CW empuja | `RB_FueraDeZona` = 1, `CW_Orden` → `Q6_CW` | 31 | `FC_Cilindros_SCL` | bit 20 PC→PLC | vástago de CW visible |
| 9 | CW vuelve | `tRet` (`T_Retorno`) | 32 | FB3 | — | vástago oculto |
| 10 | MC y MA juntas | `MC_Orden`, `MA_Orden` | 60 | FB3, `FC_Cintas_SCL` | — | motores MA y MC verdes |
| 11 | Detecta P2 → MC para | `rP2.Q` | 60 → 61 | FB3 | — | sensor P2 |
| 12 | Detecta P1 | `rP1.Q` | 61 → 62 | FB3 | — | sensor P1 |
| 13 | `T_Fin` y MA para | `tFin` | 62 → 70 | FB3 | — | — |
| 14 | Se cuenta y se termina | `CntBlancas` + 1 | 70 → 0 | FB3 → FB4 → `DB_Secuencia` | — | contador BLANCAS |

---

# PARTE 2. Cómo piensa el PLC

## 2.1 Scan, etapa y ciclo: una sola caja, la llegada a P2

- **Scan:** el PLC ejecuta `OB1` una y otra vez, unos milisegundos cada vez. En la etapa 60 la caja tarda segundos en llegar a P2: durante **miles de scans** `M_P2` vale 0.
- **Etapa:** mientras la caja viaja, `Etapa` vale 60 durante todos esos scans (MC y MA giran).
- **El scan en que llega P2:** `M_P2` pasa a 1. En ese scan `rP2.Q` = 1; el `CASE` de la etapa 60 ejecuta `Etapa := 61`. En el scan siguiente `rP2.Q` ya vale 0 (aunque la caja siga sobre P2) y el `CASE` ejecuta la etapa 61.
- **Ciclo de la caja:** es todo el recorrido (etapas 10 → … → 70 → 0). Un ciclo de caja contiene **miles de scans** y **varias etapas**.

Regla para decirlo en voz alta: *un scan es lo que hace el PLC; una etapa es dónde está la caja; un ciclo es todo el viaje de la caja.*

**¿Qué pasa si P2 ya estaba en 1?** Los flancos se calculan en **todos** los scans (sección 1 de FB3), no solo en la etapa 60. Si P2 ya valía 1 antes de entrar a la 60, el flanco **ya pasó** y la etapa 60 espera otro 0 → 1 que quizá nunca llegue: vence `T_Vigilancia` y hay falla 99. (Sin evidencia de mesa aún: guía 04, ficha de fallos intermitentes.)

## 2.2 OB, FB, FC, DB, instancia, multiinstancia (con ejemplos reales)

| Tipo | Qué es | Ejemplo en el proyecto | ¿Tiene memoria entre scans? |
|---|---|---|---|
| **OB** | El PLC lo llama solo, cada scan | `Main [OB1]` | no |
| **FC** | Función: calcula y termina; no recuerda nada | `FC_Entradas`, `FC_Cintas_SCL` | no |
| **FB** | Bloque con memoria propia | `FB_Secuencia_SCL`, `FB_Principal_SCL`, `FB_Comm_PC` | sí, en un DB de instancia |
| **DB global** | Datos compartidos, sin código | `DB_Ajustes`, `DB_Robot`, `HMI` [DB2] | sí |
| **DB de instancia** | La memoria de un FB | `FB_Principal_SCL_DB` [DB16], `DB_Comm_PC` [DB17] | sí |
| **Multiinstancia** | FB dentro de FB, usa la libreta del FB padre | `Sec` dentro de `FB_Principal_SCL`: se ve como `FB_Principal_SCL_DB.Sec…` | sí |

**¿Por qué la secuencia necesita memoria?** Porque recuerda en qué etapa está (`Etapa`), si venía de otra etapa (`EtapaAnt`), el último resultado, los contadores, las fallas pendientes y el estado interno de cada temporizador (`TON`: cuánto lleva contado) y detector de flanco (`R_TRIG`: cuál era el valor anterior). Un FC olvida todo al terminar el scan; si el temporizador viviera en un FC, volvería a empezar a cada scan y nunca vencería.

**Entre dos scans un temporizador debe recordar** su tiempo transcurrido (`ET`) y si su entrada estaba activa; **un detector de flanco** debe recordar el valor anterior de su señal. Eso es lo que guarda el DB.

## 2.3 El árbol real de llamadas desde OB1

```
Main [OB1]
├─ red 1  FC_Entradas [FC1]            (llamada directa)
├─ red 2  FC_Seguridad [FC2]
├─ red 3  (SCL)
│    ├─ FC_Enlace_PC [FC18]  ─► DB_Comm_PC [DB17] (instancia de FB_Comm_PC [FB5]; TCON/TSEND/TRCV)
│    └─ FB_Principal_SCL_DB [DB16] (instancia de FB_Principal_SCL [FB4])
│         ├─ Sec = FB_Secuencia_SCL [FB3]   (multiinstancia: llamada interna)
│         ├─ FC_Cintas_SCL [FC17]           (llamada interna)
│         └─ FC_Cilindros_SCL [FC16]        (llamada interna)
├─ red 4  FC_Alarmas [FC6]
├─ red 5  FC_Salidas [FC7]
├─ red 6  FC_HMI_Alarmas [FC13]
├─ red 7  FC_HMI_Animaciones [FC14]
├─ red 8  (vacía, reservada)
├─ red 9  FC_Diagnostico_Sensores [FC19]
└─ red 10 (vacía, reservada)
```

**Distingue:** *llamada directa* = la ves en OB1. *Llamada interna* = la ves dentro de `FB_Principal_SCL` (FB4). *DB que guarda el estado* = `FB_Principal_SCL_DB` [DB16], que contiene a `Sec` (toda la memoria de la secuencia) y a la libreta que usa FB4.

Datos que comparten los bloques (globales): `DB_Ajustes` [DB1] (tiempos como `TIME`), `HMI` [DB2] (lo que escribe el panel), `DB_Robot` [DB3], `DB_Secuencia` [DB14] (etapa, resultado, contadores para el panel), `DB_Alarmas` [DB15], `DB_Diagnostico` [DB18].

## 2.4 Ficha de cada bloque activo

| Bloque | Lo llama | Entradas importantes | Qué decide | Qué escribe | Por qué está separado | Si fallara |
|---|---|---|---|---|---|---|
| **OB1 Main** | el sistema | — | el **orden** de ejecución | nada propio | OB1 «solo llama»: se lee como un índice | no se ejecuta el programa |
| **FC_Entradas [FC1]** | OB1 red 1 | `%I0.0–%I0.7`, `HMI_Marcha` | traduce entradas físicas a imágenes | `M_P1…M_P6`, `M_Marcha` (OR de `I7_Marcha` y `HMI_Marcha`), `M_Emergencia_OK` | el resto del programa no toca `%I` | la secuencia no ve cajas ni marcha |
| **FC_Seguridad [FC2]** | OB1 red 2 | `M_Emergencia_OK`, `HMI_ParoSim`, `M_Marcha`, `HMI_Reconocer` | `EmergenciaOK` = seta sana AND NOT PARO del panel | `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd` | un solo lugar decide «¿hay emergencia?» | no se detecta la seta: **crítico** |
| **FC_Enlace_PC [FC18]** | OB1 red 3 (primero) | `PLC_*` de `DB_Robot` | copia entre `DB_Robot` y el FB de comunicación | `RB_*` en `DB_Robot` | aísla la red de la lógica | sin `RB_Listo` → falla 2 |
| **FB_Comm_PC [FB5] / DB17** | `FC_Enlace_PC` | `HW_ID`, bits `PLC_*` | conecta TCP (PLC cliente → 192.168.125.50:2000), envía/recibe trama de 4 bytes con checksum, detecta pérdida de enlace | `RB_*`, `EnlaceOK` | necesita memoria (TCON/TSEND/TRCV, temporizadores) | pierde el robot |
| **FB_Principal_SCL [FB4] / DB16** | OB1 red 3 | `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd`, `HMI`, `DB_Robot` | **director de orquesta**: limita tiempos, llama la secuencia y los enclavamientos, publica | `DB_Ajustes`, `M_MA…M_CX`, `DB_Robot.PLC_*`, `DB_Secuencia`, `Falla_*` | une las piezas sin mezclar lógica | nada se mueve |
| **FB_Secuencia_SCL [FB3] (`Sec`)** | FB4 | sensores, marcha, `RB_*`, nueve tiempos | la **máquina de estados**: etapas, resultados, contadores, fallas | órdenes `*_Orden`, `PLC_*`, `Etapa`, `Resultado`, contadores | contiene toda la memoria del proceso | la mesa no funciona |
| **FC_Cintas_SCL [FC17]** | FB4 | órdenes de cintas, estado de cilindros, `EmergenciaOK` | permiso de cintas (enclavamiento) | `Mando_MA/MB/MC` | una regla = un bloque | una cinta arrancaría con cilindro extendido |
| **FC_Cilindros_SCL [FC16]** | FB4 | órdenes de cilindros, estado de motores, `RB_FueraDeZona` | permiso de cilindros | `Mando_CW/CZ/CX` | idem | un cilindro empujaría con cinta en marcha |
| **FC_Alarmas [FC6]** | OB1 red 4 | `Falla_*`, `Etapa`, `EmergenciaOK`, `Reconocer_Cmd`, `RB_Listo` | enciende/apaga las 4 alarmas | `DB_Alarmas` | la alarma tiene su propia lógica (enclavar/borrar) | el panel no avisa |
| **FC_Salidas [FC7]** | OB1 red 5 | `M_MA…M_CX`, `EmergenciaOK` | `Q = M AND EmergenciaOK` (6 redes) | `%Q0.0–%Q0.5` | **última barrera**: aunque falle todo, la seta apaga las salidas | salidas sin corte por seta |
| **FC_HMI_Alarmas [FC13]** | OB1 red 6 | `DB_Alarmas` | copia a los bits 8–11 de `HMI.Alarms` | `HMI.Alarms` | el panel lee un solo word | no aparecen en el visor |
| **FC_HMI_Animaciones [FC14]** | OB1 red 7 | `M_MA`, `M_MB`, `M_P6` | valores para la pantalla Curvas | `HMI.Trend_MA/MB/P6` | datos de presentación | la pantalla Curvas queda plana |
| **FC_Diagnostico_Sensores [FC19]** | OB1 red 9 | `M_P*` | cuenta flancos de sensores | `DB_Diagnostico` (`Conteo_S…`) | solo diagnóstico, no mueve nada | se pierde el diagnóstico |

(Los nombres exactos de `DB_Diagnostico` ábrelos en TIA antes de la defensa.)

## 2.5 Por qué importa el orden de las redes de OB1

El PLC ejecuta de arriba abajo; cada bloque usa lo que **ya** calculó el anterior en este scan.

| Orden actual | Por qué |
|---|---|
| 1 Entradas → 2 Seguridad | La seta y los sensores se **leen primero**; la secuencia decide con datos frescos. |
| 3 Enlace → Principal | `FC_Enlace_PC` va **antes**: entrega al FB4 las señales del robot recién recibidas, y envía lo que FB4 publicó en el scan anterior. Eso añade **un scan de retardo** a la solicitud de lectura (es una consecuencia del orden; el motivo original no está documentado; importa en la etapa 20). |
| 4 Alarmas después de la secuencia | `Falla_*` ya está actualizada en este scan. |
| 5 Salidas casi al final | Los `Q` reflejan los mandos de este scan. |
| 6–7 HMI al final | Publica lo ya decidido. |

**Ejemplo de qué pasaría si se invirtiera:** si `FC_Salidas` (5) se pusiera antes que `FB_Principal_SCL` (3), los motores obedecerían las órdenes del **scan anterior**: al pulsar la seta, `EmergenciaOK` ya valdría 0 pero la `%Q` seguiría ordenada un scan más. Si `FC_Seguridad` (2) fuera después de la 3, la secuencia usaría la emergencia vieja.

## 2.6 `(NU)`, bloques antiguos, FB1/DB14 y .scl vs. bloque

- **`(NU)` = «no utilizado»:** bloques que ningún OB alcanza (`FC_Comunicacion`, `FC_Cintas`, `FC_Cilindros`, `FC_Fallas`, `FC_Ordenes`, `FC_Fase1/2/3`, `FC_HMI_Tiempos`, `FB_Tiempos`). **Motivo documentado:** en la limpieza del 13-dic (informe 05 §12) se marcaron en lugar de borrarlos para no arriesgar el entregable. Eran la primera versión de la secuencia en Ladder; la secuencia final está en SCL.
- **FB1 `FB_Secuencia` y DB14:** nadie llama a FB1, pero **`DB_Secuencia` [DB14] es su instancia** y lo usan `FB_Principal_SCL` (escribe `Etapa`, `Resultado`, contadores), las alarmas y el HMI. Convertirlo en DB global sería otro cambio con impacto en PLC, HMI y alarmas, y no hacía falta. **Decisión documentada:** dejarlo como está.
- **Fuente `.scl` vs. bloque:** el `.scl` es **texto en el repositorio/Descargas**; el bloque es lo que TIA generó y compiló (**Generate blocks from source**) y lo que el PLC ejecuta. Si cambias el `.scl` y no regeneras, el PLC no lo sabe. En la v0.3 regeneré `FB_Secuencia_SCL` desde su fuente y verifiqué las líneas 29–44 en el editor.

---

# PARTE 3. La secuencia, sus decisiones y sus tiempos

## 3.1 Las etapas, agrupadas por recorrido

Todas viven en `FB_Secuencia_SCL` [FB3], sección 5 (`CASE #Etapa OF`). Cada etapa **solo ordena lo suyo**: antes del `CASE` todas las órdenes se ponen a 0.

### Grupo A – Arranque y lectura (común a todas las cajas)

| Etapa | Qué ocurre | Qué se ordena | Para avanzar | Si nunca llega |
|---|---|---|---|---|
| 0 reposo | espera | nada | `rMarcha.Q` AND `EmergenciaOK` AND `RB_Listo` AND sin `Falla_*` → `Resultado` := 0 | no arranca (nadie lo pide) |
| 10 | MB lleva la caja por P4, P5, P6 | `MB_Orden` | `rP6.Q` | `tVig` (25 s) → falla 99 |
| 11 | posiciona frente a CW | `MB_Orden` hasta que vence `tLect` | `tLect.Q` (`T_Lectura`) | siempre vence |
| 20 | solicitud de lectura | nada (MB ya retirada) | llega un resultado y la solicitud estaba publicada | `tRobot` (15 s) → falla 99, mensaje 4 |
| 21 | acuse | nada | `nRes` = 0 (el robot borró su resultado) | `tRobot` → falla 99, mensaje 4 |

### Grupo B – Negra (modo normal)

| Etapa | Qué ocurre | Orden | Avanza con | Si nunca llega |
|---|---|---|---|---|
| 30 | el robot retira la caja | nada | `RB_RetiroCompleto` AND `RB_FueraDeZona` → `CntNegras`+1 → 0 | `tRobot` → falla 4 (sigue contando desde la 20) |
|---|---|---|---|---|

### Grupo C – Transferencia con CW (blanca, no segura, negra cíclica)

| Etapa | Qué ocurre | Orden | Avanza con | Si nunca llega |
|---|---|---|---|---|
| 31 | CW empuja la caja a la cinta 3 | `CW_Orden` = `RB_FueraDeZona` | `tCW.Q` (solo cuenta con brazo fuera de zona) | brazo en zona: `tCW` no cuenta; `tVig` vence → falla 99 |
| 32 | CW retorna (por tiempo) | ninguna | `tRet.Q` (`T_Retorno`) → 40 si `Ruta` = 3, 60 si `Ruta` = 2 | siempre vence |

### Grupo D – No segura (hacia CZ)

| Etapa | Qué ocurre | Orden | Avanza con | Si nunca llega |
|---|---|---|---|---|
| 40 | MC lleva la caja a P3 | `MC_Orden` | `rP3.Q` | `tVig` → falla |
|---|---|---|---|---|
| 41 | posiciona frente a CZ | `MC_Orden` | `tCZp.Q` (`T_CZ`) | siempre vence |
| 50 | CZ empuja a la cinta 2 (entre P4 y P5) | `CZ_Orden` | `tCZe.Q` (`T_CZ_empuje`) | siempre vence |
| 51 | CZ retorna; `CntRecirc`+1 | ninguna | `tRet.Q` → etapa 10 | siempre vence |

### Grupo E – Blanca (hacia MA) y cíclico

| Etapa | Qué ocurre | Orden | Avanza con | Si nunca llega |
|---|---|---|---|---|
| 60 | MC y MA juntas | `MC_Orden`, `MA_Orden` | `rP2.Q` | `tVig` → falla |
|---|---|---|---|---|
| 61 | MA sigue | `MA_Orden` | `rP1.Q` | `tVig` → falla |
| 62 | posiciona junto a MA | `MA_Orden` | `tFin.Q` (`T_Fin`) | siempre vence |
| 70 | decide (cuenta blanca) | ninguna | lee `Ciclico` en vivo: 1 → 71; 0 → etapa 0 | decide en un scan |
| 71 | CX empuja a la cinta 2 | `CX_Orden` | `tCX.Q` (`T_CX`) | siempre vence |
| 72 | CX retorna | ninguna | `tRet.Q` → etapa 10 | siempre vence |

### Grupo F – Seguridad

| Etapa | Qué ocurre | Orden | Avanza con | Si nunca llega |
|---|---|---|---|---|
| 98 | emergencia | todo a 0 | `EmergenciaOK` AND `rReconocer.Q` → 99 si hay `Falla_*` pendiente, si no → 0 | permanece en 98 |
|---|---|---|---|---|
| 99 | falla | todo a 0 | `rReconocer.Q` AND `RB_Listo` AND `EmergenciaOK` → borra fallas → 0 | permanece en 99 |

Transiciones globales (antes del `CASE`, sección 3 del FB): la **seta manda** (cualquier etapa → 98); luego `tVig.Q` → `Falla_Vigilancia`, `tRobot.Q` → `Falla_Robot`, `RB_Listo` = 0 fuera de reposo → `Falla_Enlace`; las tres llevan a 99.

## 3.2 Los cinco recorridos, paso a paso

**Negra normal:** 10 → 11 → 20 → 21 (`Resultado` = 1) → 30 → 0. `CntNegras` +1 en la etapa 30 al terminar el retiro.

**Blanca normal:** 10 → 11 → 20 → 21 (`Resultado` = 2, `Ruta` = 2) → 31 → 32 → 60 → 61 → 62 → 70 → 0. `CntBlancas` +1 en la etapa 70.

**No segura:** 10 → 11 → 20 → 21 (`Resultado` = 3, `Ruta` = 3) → 31 → 32 → 40 → 41 → 50 → 51 → 10 (recircula y vuelve a leer sin MARCHA nueva). `CntRecirc` +1 en la 51. También es «no seguro» si llegan **dos o tres** bits de resultado a la vez.

**Cíclico:** como la blanca hasta la 62; en la 70 `Ciclico` = 1 → 71 → 72 → 10. Cuenta **blancas +1 en cada vuelta** (CÓDIGO).

**Desactivar el cíclico a mitad:** la etapa 70 lee el selector **en vivo**. Si lo quitas durante la vuelta, la caja termina el ciclo en curso y en la 70 pasa a 0: se detiene junto a MA (enunciado 4.7). Importante: el modo con que el robot decide si retira (`PLC_ModoCiclico`) se **fija** en la etapa 11→20 (`CicloGuardado`) y se mantiene durante 20, 21 y 30; fuera de ellas sigue al selector en vivo.

**Cuándo se guarda el resultado y cuándo se incrementa cada contador (CÓDIGO):**

| Dato | Se escribe en | Cuándo |
|---|---|---|
| `Resultado` (1/2/3) | etapa 20 | el scan en que llega un resultado con la solicitud ya publicada |
| `Resultado` := 0 | 0→10, 11→20, 98, 99 | para que la etapa 20 no acepte un resultado viejo |
| `CntNegras` | etapa 30 (normal) o 21 (cíclico) | al retirarse la caja / al confirmar la negra en cíclico |
| `CntBlancas` | etapa 70 | cada vez que la caja blanca llega al final (también en cada vuelta cíclica) |
| `CntRecirc` | etapa 51 | cada recirculación por CZ |

**CX frente a CZ (el significado de cada reinyección):** CZ en la etapa 50 es una **recirculación por lectura no segura**: la caja vuelve para ser **leída de nuevo** y suma `CntRecirc`. CX en la etapa 71 es una **reinyección del modo cíclico**: la caja ya fue leída y aceptada (blanca); se devuelve para repetir el espectáculo, **no suma** `CntRecirc`. El primero es «la lectura falló»; el segundo es «el operador quiere repetir».

## 3.3 El intercambio con el robot desde el lado del PLC

Canal: el PLC es **cliente TCP** (192.168.125.30) del servidor Python en la laptop Ubuntu (192.168.125.50:2000); trama de 4 bytes `[0x5A, secuencia, bits, XOR]`, enviada cada ~100 ms o al recibir. El enunciado habla de PROFINET; **el motivo original de usar TCP con la laptop no está en los archivos que leí para esta guía** (mira `tia/DISENO_COMUNICACION.md`); como respuesta razonable: la CPU 1212C no tenía entradas libres y el robot se alcanzó mediante la laptop.

| PLC → PC (byte `bits`) | Significado |
|---|---|
| 0x01 | `PLC_CajaEnLectura` |
| 0x02 | `PLC_ModoCiclico` |
| 0x04 | `PLC_ResultadoRecibido` |
| 0x08 | `PLC_Emergencia` |

| PC → PLC | Significado |
|---|---|
| 0x01 `RB_Listo` · 0x02 negro · 0x04 blanco · 0x08 no seguro · 0x10 `RB_RetiroCompleto` · 0x20 `RB_FueraDeZona` | |

**Handshake:** caja lista → solicitud → resultado → acuse → liberación:
1. Etapa 20: `PLC_CajaEnLectura` = 1 (un scan después de entrar a la 20 y solo si `nRes` = 0).
2. El robot activa **un** bit de resultado.
3. El PLC guarda `Resultado`, pasa a 21 y pone `PLC_ResultadoRecibido` = 1 y `PLC_CajaEnLectura` = 0.
4. El robot borra su bit; con `nRes` = 0 la secuencia sigue (21 → 30/31).

| Caso | Qué hace el PLC |
|---|---|
| **0 resultados** | espera en 20; a los `T_Robot` (15 s) → falla 99, mensaje 4 |
| **1 resultado** | lo guarda (negro 1, blanco 2, no seguro 3) y pasa a 21 |
| **2 o 3 a la vez** | lo trata como no seguro (`Resultado` = 3) |
| **Resultado anterior retenido** (el robot no lo borró) | con v0.3 la solicitud **no se publica** (`nRes` ≠ 0) y la etapa 20 no acepta nada; vence `T_Robot` → falla 4 |
| **Robot conectado pero sin responder** | `RB_Listo` = 1, no hay resultado: falla 4 (mensaje 4) a los `T_Robot` |
| **Enlace perdido** | `FB_Comm_PC` suelta todas las `RB_*` a 0: `RB_Listo` = 0 → `Falla_Enlace`, mensaje 2 |

`T_Robot` es **un solo plazo total** desde la solicitud hasta el retiro (etapas 20, 21 y 30): no se reinicia entre ellas.

## 3.4 Los nueve tiempos

Cadena: **panel → tag HMI (`HMI.T_xxx_ms`, DInt) → `FB_Principal_SCL` (con `LIMIT`) → `DB_Ajustes.T_xxx` (Time) → temporizador de `Sec`.**

| Pantalla (nombre) | Tag HMI | `DB_Ajustes` | Temporizador | Original | Límites | Efecto físico al subir / bajar |
|---|---|---|---|---|---|---|
| Ajustes: P6 a lectura | `T_Lectura_ms` | `T_Lectura` | `tLect` | 2000 | 200–30000 | subir: la caja avanza más tras P6 antes de que MB pare; bajar: para antes |
| Ajustes: P3 a cilindro CZ | `T_CZ_ms` | `T_CZ` | `tCZp` | 1000 | 200–30000 | cuánto avanza MC tras P3 hasta quedar frente a CZ |
| Ajustes: P1 a punto de retiro | `T_Fin_ms` | `T_Fin` | `tFin` | 4600 | 200–30000 | cuánto avanza MA tras P1 hasta el punto de retiro |
| Ajustes: Límite sensor/zona | `T_Vigilancia_ms` | `T_Vigilancia` | `tVig` | 25000 | 1000–120000 | plazo para que la caja llegue al sensor (falla 3 si vence) |
| Ajustes: Espera máx. robot | `T_Robot_ms` | `T_Robot` | `tRobot` | 15000 | 1000–120000 | plazo total de la lectura (falla 4 si vence) |
| Recetas: CW | `T_CW_ms` | `T_CW` | `tCW` | 1500 | 200–10000 | cuánto empuja CW |
| Recetas: CZ (empuje) | `T_CZe_ms` | `T_CZ_empuje` | `tCZe` | 1500 | 200–10000 | cuánto empuja CZ |
| Recetas: CX | `T_CX_ms` | `T_CX` | `tCX` | 1500 | 200–10000 | cuánto empuja CX |
| Recetas: RET | `T_Ret_ms` | `T_Retorno` | `tRet` | 1000 | 200–10000 | espera antes de dar por «vuelto» un cilindro |

**Ejemplo `T_CZ_ms` frente a `T_CZe_ms`:** se parecen en el nombre y no tienen nada que ver. `T_CZ_ms` (**Ajustes**, etapa 41) mueve la **cinta 3** después de P3 y decide **dónde se detiene la caja** frente a CZ: si es muy corto, la caja queda antes de CZ y CZ empuja al aire o roza; si es muy largo, la caja se pasa. `T_CZe_ms` (**Recetas**, etapa 50) es cuánto tiempo la **válvula** de CZ está energizada empujando. Si es muy corto, la caja no llega a la cinta 2; si es muy largo, el vástago pega o empuja de más.

**Ejemplo `T_Ret_ms`:** no hay finales de carrera, así que el PLC **no sabe** si el cilindro volvió. `T_Retorno` es una **espera** (1,0 s) después de desenergizar, antes de arrancar la siguiente cinta. Si lo bajas demasiado, la cinta puede arrancar con el vástago aún afuera (el enclavamiento solo mira la **salida**, no el vástago real); si lo subes, solo pierdes tiempo.

Nota: el enunciado propone `T_Vigilancia` = 10 s; el nuestro es 25 s porque una vuelta completa de cinta lenta tarda más y el valor es ajustable (**justificación técnica razonable**; no vi el motivo original escrito).

## 3.5 Enclavamientos

**Por qué existen:** un cilindro que empuja mientras la cinta se mueve atasca o daña la caja; una cinta que arranca con el vástago extendido lo arranca de su soporte. Enunciado 7.2.

**Cómo se comprueban en ambos sentidos (CÓDIGO):**
- **Cintas → exigen cilindros quietos** (`FC_Cintas_SCL`): `Permiso` = `EmergenciaOK` AND NOT (`CW/CZ/CX_Orden`) AND NOT (`M_CW/M_CZ/M_CX`). Un motor gira solo si la secuencia lo pide **y** hay permiso.
- **Cilindros → exigen cintas paradas** (`FC_Cilindros_SCL`): `Permiso` = `EmergenciaOK` AND NOT (`M_MA/M_MB/M_MC`). CW además exige `RB_FueraDeZona`.
- El orden de llamada en FB4 hace que los cilindros miren los **motores de este scan** y las cintas miren los **cilindros del scan anterior** (`M_CW`).

**Qué añade `RB_FueraDeZona` para CW:** el robot y CW comparten la zona de la cinta 2; si el brazo está dentro, CW no debe empujar. En el PLC también hace que `tCW` **no cuente** si no hay brazo fuera: la espera queda cubierta por `tVig` (falla 99), no por una espera infinita.

**Qué sabe el PLC sobre la retracción sin finales de carrera:** **nada medido**. Solo sabe que desenergizó la salida (`M_CW` = 0) y que pasó `T_Retorno`. «Retraído» se **supone** por tiempo (válvula monoestable). **PENDIENTE:** verificar la monoestabilidad (el enunciado lo pide).

## 3.6 Lo definido por el enunciado y lo que sigue pendiente

- **Definido:** el robot no retira en cíclico (4.7); la desactivación termina el ciclo en curso; la blanca se cuenta; la recirculación suma.
- **Resuelto por el docente el 14-dic (mensaje del grupo, guía 03):** (1) en cíclico el robot no retira ninguna caja, ni negra ni blanca: dan vueltas (la negra sigue la ruta blanca CW → MC+MA → CX); si se desactiva el modo justo antes de la lectura, el robot la recoge como en normal; si es justo cuando lee, puede comportarse como cíclico. (2) Los contadores cuentan **por lectura de caja**: aunque dé 5 vueltas, cada lectura suma. Coincide con el código: negras +1 por lectura (etapa 21 en cíclico, 30 en normal), blancas +1 por vuelta (70), `CntRecirc` +1 por recirculación. La «propuesta de contar una sola vez» de la guía 03 queda descartada.

---

# PARTE 4. Cómo construimos el HMI y por qué

Panel KTP400 Basic (480×272), `HMI_1`, IP 192.168.125.67; comunica con el PLC por PUT/GET (necesario: sin eso el panel muestra `###`).

## 4.1 Las nueve pantallas

| Pantalla | Qué necesita el operador | Objetos principales | Tags |
|---|---|---|---|
| **Inicio** | llegar a donde quiere y ver el estado general | 6 botones (Proceso, Ajustes, Alarmas, Curvas, Recetas, Usuario); estado grande y robot | `Etapa` (lista `Estado_Texto`), `RB_Listo` (lista `Robot_Texto`) |
| **Proceso** | ver la mesa y operarla | sinóptico (3 cintas, 3 cilindros, 6 sensores, robot), MARCHA, PARO, RECONOCER, selector NORMAL/CÍCLICO, PASO, LECT., contadores | `Etapa`, `Resultado`, `CntNegras/Blancas/Recirc`, `Q1_MA…Q6_CW`, `M_P1…M_P6`, `HMI_Marcha`, `HMI_ParoSim`, `HMI_Reconocer`, `HMI_Ciclico` |
| **Ajustes** | ajustar cinco tiempos | 5 filas × (campo + −500, −250, +250, +500 ms), RESTAURAR, PRUEBAS | `HMI.T_Lectura_ms`, `T_CZ_ms`, `T_Fin_ms`, `T_Vigilancia_ms`, `T_Robot_ms` |
| **Recetas** | ajustar tiempos de cilindros | 4 filas (CW, CZ, CX, RET) con −/+; RECETA NORMAL / LENTA | `T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms` |
| **Alarmas** | ver y reconocer fallas | visor de alarmas, RECONOCER | `HMI.Alarms` bits 8–11, `HMI_Reconocer` |
| **Pruebas** | dar un resultado sin robot (prueba) | NEGRA, BLANCA, NO SEGURO, campo Resultado | `Prueba_Negro/Blanco/NoSeguro`, `Resultado` |
| **Curvas** | ver el comportamiento en el tiempo | tendencias de MA, MB, P6 | `Trend_MA`, `Trend_MB`, `Trend_P6` |
| **Usuario** | (no revisada para esta guía) | — | ábrela en TIA antes de la defensa |
| **Ayuda («?»)** | ayuda corta | texto y botón VOLVER | — |

Plantilla común: barra con título, fecha/hora, botón Inicio y «?». **Motivo documentado:** la rúbrica B1 exige plantilla común y navegación completa.

## 4.2 Tres cadenas completas

**Cadena 1 – Sensor P2 → PLC → indicador del HMI**

| Eslabón | Qué ocurre | Dónde mirar si falla |
|---|---|---|
| 1 | sensor P2 físico | LED del sensor |
| 2 | `I2_P2` (%I0.1) | entrada online |
| 3 | `FC_Entradas` → `M_P2` (%M100.1) | tabla de observación |
| 4 | `Sec` recibe `P2` (por `FB_Principal_SCL`) y calcula `rP2` | `Sec.rP2.Q` |
| 5 | HMI lee `M_P2` (polling 100 ms) | tag `M_P2` en el panel |
| 6 | el indicador de P2 cambia de color | propiedades del objeto |

**Mira primero** el LED del sensor: si no está encendido, nada más importa; luego `%I0.1`; después `M_P2`.

**Cadena 2 – Botón de tiempo → `HMI` → `DB_Ajustes` → temporizador**

| Eslabón | Qué ocurre | Dónde mirar |
|---|---|---|
| 1 | botón (ej. +500 en P1 a punto de retiro) | el campo de la pantalla |
| 2 | tag HMI `T_Fin_ms` | valor en `HMI.T_Fin_ms` |
| 3 | `FB_Principal_SCL`: `DB_Ajustes.T_Fin := DINT_TO_TIME(LIMIT(200, T_Fin_ms, 30000))` | `DB_Ajustes.T_Fin` |
| 4 | `Sec.T_Fin` (entrada) → `tFin.PT` | `FB_Principal_SCL_DB.Sec.tFin.PT` |

**Mira primero** `HMI.T_Fin_ms` en línea: si cambia con el botón, el problema no es del panel; después `DB_Ajustes`; al final el `PT`.

**Cadena 3 – Orden de CW → salida → círculo y vástago**

| Eslabón | Qué ocurre | Dónde mirar |
|---|---|---|
| 1 | etapa 31: `CW_Orden` := `RB_FueraDeZona` | `Sec.CW_Orden` |
| 2 | `FC_Cilindros_SCL`: `Mando_CW` = orden AND permiso AND fuera de zona | `M_CW` |
| 3 | `FC_Salidas`: `Q6_CW` = `M_CW` AND `EmergenciaOK` | `Q6_CW` (%Q0.5) |
| 4 | HMI lee `Q6_CW` | tag en el panel |
| 5 | círculo de la válvula y `Graphic view_8` (vástago) | propiedades de visibilidad/apariencia |

**Mira primero** `Q6_CW` en línea; si vale 1 y el dibujo no aparece, es el HMI; si vale 0 y esperabas 1, mira `M_CW` y el permiso.

## 4.3 Decisiones de diseño del HMI

- **Botones −500, −250, +250, +500 ms:** *Necesidad:* ajustar tiempos sin teclado en un panel de 4" y en el laboratorio. *Qué hicimos:* cuatro botones por fila (el 14-dic se cambiaron de ±100/±5 ms a ±1 s/±0,5 s y después a ±500/±250 ms). **Justificación técnica razonable** (el motivo original no está escrito): salto grueso (±500 ms) para llegar rápido y fino (±250 ms; ±1 s resultó demasiado grande en la mesa) para afinar.
- **RESTAURAR:** cinco `SetTag` que devuelven las cinco filas de Ajustes a su valor original (2000 / 1000 / 4600 / 25000 / 15000). **No** toca Recetas.
- **NORMAL/LENTA:** escribe los cuatro tiempos de cilindros (1500/1500/1500/1000 o 2500/2500/2500/1500). Permite demostrar el proceso a distinta velocidad sin tocar Ajustes.
- **Normal/cíclico:** es un **selector de modo** (`HMI_Ciclico`) que cambia el **recorrido** (70 → CX → 10 en vez de 70 → 0); no cambia tiempos.
- **Investigar un `+0`:** en el diseñador offline `+0000000` es solo vista previa (guía 00). En el panel, compara **panel → `HMI.T_xxx_ms` → `DB_Ajustes.T_xxx` → PT**. Si `HMI` y `DB_Ajustes` están bien, es formato; si `HMI` vale 0, el valor del DB se reinicializó (una descarga del PLC lo hace) → Restaurar.

## 4.4 Cuatro cosas que parecen la misma

| Qué | De dónde sale | Qué dice | Qué **no** dice |
|---|---|---|---|
| **Color de la caja** del dibujo | `Resultado`: 0 gris, 1 negra, 2 blanca, 3 naranja | el resultado de la última lectura | dónde está la caja física |
| **Color de estado de un equipo** | tag `Q…` o `M_P…` | verde activo, gris detenido, rojo falla | que el equipo físico responda |
| **Visibilidad de un dibujo** | `Q6_CW` = 1 → vástago visible | que el PLC **ordenó** salida | que el cilindro físico salió |
| **Posición física** | el cilindro real | lo único que importa | no la ve el PLC (sin finales de carrera) |

**Respuesta a «Si desapareció el vástago en la pantalla, ¿cómo sabes si el cilindro volvió de verdad?»:** «El vástago del panel solo depende de que la salida esté en 0. Para saber si volvió **miro físicamente el cilindro**; el PLC no tiene finales de carrera y solo espera `T_Retorno`. Si el dibujo desapareció pero el cilindro sigue afuera, es un problema de válvula, aire o tiempo, no de pantalla.»

## 4.5 Las cuatro alarmas, de la causa al visor

Cadena: `Falla_*` / emergencia → `FC_Alarmas` [FC6] → `DB_Alarmas` [DB15] → `FC_HMI_Alarmas` [FC13] → `HMI.Alarms` (bit) → visor.

| Mensaje | Bit | Texto (lo que ve el operador) | Causa en el PLC |
|---|---|---|---|
| 1 | 8 | «Seta: parada de emergencia» | `EmergenciaOK` = 0 o `Etapa` = 98 |
| 2 | 9 | «ABB: falla de comunicación…» | `Falla_Enlace` (`RB_Listo` = 0 en marcha) |
| 3 | 10 | «Mesa: tiempo de vigilancia excedido…» | `Falla_Vigilancia` (`tVig`) |
| 4 | 11 | «ABB: sin respuesta a la lectura…» | `Falla_Robot` (`tRobot`) |

(Textos completos exactos: ábrelos en TIA; la guía 02 anota que había que leerlos.)

**Cuatro cosas distintas:**
- **Número de mensaje** (1–4) = fila del visor. **Bit** (8–11) = el mismo mensaje en `HMI.Alarms` (mensaje n ↔ bit n+7).
- **Acuse del visor** = reconocer un mensaje en la pantalla; **no escribe nada en el PLC**.
- **RECONOCER** (`HMI_Reconocer`) = rearme del PLC: borra alarmas de fallas si la causa terminó.
- **MARCHA** = **única** orden que arranca la mesa, siempre nueva tras cualquier rearme.

**¿Uno o dos RECONOCER?** Sin falla pendiente tras la seta: **uno** (98 → 0). Con falla pendiente: **dos** (98 → 99, y desde la 99 el segundo → 0). Siempre después, MARCHA nueva.


---

# PARTE 5. Las decisiones y correcciones reales (fichas)

Formato de cada ficha: **problema → causa → cambio → por qué resuelve la causa → cómo demostrarlo**. Al final de cada una: indicador de rúbrica y tipo de evidencia. **Ningún resultado de mesa de la v0.3 está registrado todavía**; todo lo marcado CÓDIGO o CONFIG es razonamiento o configuración, no observación.

## Ficha 1 – Cinco tiempos de Ajustes y llamada duplicada a `FC_HMI_Tiempos`

- **Problema:** los tiempos que el operador cambia en el panel debían llegar a los temporizadores; había **dos lugares** que escribían `DB_Ajustes`.
- **Causa:** `FC_HMI_Tiempos` (llamado desde OB1 red 8) y `FB_Principal_SCL` escribían los mismos campos. Con dos escritores, el último en el scan gana y el otro queda anulado (razonamiento; el hallazgo está en el informe 05 §1: «doble escritor de tiempos, corregido»).
- **Cambio:** se quitó la llamada en OB1 (red 8 vacía); `FB_Principal_SCL` es el **único escritor** de los nueve tiempos, con `LIMIT` (200–30000 / 1000–120000 / 200–10000). El bloque se conserva como `FC_HMI_Tiempos (NU) [FC15]`.
- **Por qué sirve:** un solo escritor significa un solo valor; el `LIMIT` protege los temporizadores de ceros o valores absurdos.
- **Cómo demostrarlo:** **CONFIG** — referencias cruzadas de `DB_Ajustes.T_Fin`: solo escribe FB4. **PENDIENTE (MESA)** — cadena T3.4 de la guía 01.
- **Rúbrica:** A3.4, B2.5.

## Ficha 2 – Nombres y comentarios de CW/CX

- **Problema:** el HMI llamaba `Q4_CW` y `Q6_CX` a tags que en el PLC eran `Q6_CW` (%Q0.5) y `Q4_CX` (%Q0.3): el nombre del panel no decía lo que la dirección hacía.
- **Causa:** un cruce heredado de la primera hipótesis de cableado (`MAPA_ES_VERIFICADO.md`), corregido en el laboratorio el 11-dic.
- **Cambio:** tags HMI renombrados `Q6_CW` y `Q4_CX`; comentarios del PLC corregidos.
- **Por qué sirve:** el nombre y el comentario ahora coinciden con la válvula física.
- **Cómo demostrarlo:** **CONFIG** — referencias cruzadas: `Graphic view_8` ↔ `Q6_CW`, `Graphic view_9` ↔ `Q5_CZ`, `Graphic view_10` ↔ `Q4_CX`. **PENDIENTE (MESA)** — T6.3–T6.8: el pistón que se ve empujar es el del nombre.
- **Rúbrica:** A2.1, B4.1–B4.3.

## Ficha 3 – Reinicio de `tVig` entre 60 y 61 (A4.5)

- **Problema:** al pasar de la etapa 60 (esperando P2) a la 61 (esperando P1), el temporizador de vigilancia **no se reiniciaba**; P1 recibía solo el tiempo que le sobraba a P2.
- **Causa:** `EtapaAnt` se guardaba en la **última línea** del bloque. Al inicio del scan siguiente `Etapa = EtapaAnt` era siempre cierto, así que `tVig` nunca veía un «cambio de etapa» y no se reiniciaba.
- **Cambio:** `#EtapaAnt := #Etapa;` quedó **justo después de** `#tVig(IN := #vigilando AND (#Etapa = #EtapaAnt), …)`.
- **Por qué sirve:** en el primer scan tras el cambio de etapa, `Etapa` ≠ `EtapaAnt` ⇒ `IN` = FALSE ⇒ `tVig` se reinicia.

| Scan | `Etapa` | `EtapaAnt` al evaluar `tVig` | `tVig.IN` | `tVig.ET` | Comentario |
|---|---|---|---|---|---|
| **antes**, n | 60 | 60 | 1 | 24 s | llega P2 → `Etapa` := 61 al final |
| **antes**, n+1 | 61 | **61** (guardado al final del scan n) | **1** | 24,0 s (sigue) | P1 solo dispone de 1 s |
| **ahora**, n | 60 | 60 | 1 | 24 s | llega P2 → `Etapa` := 61 |
| **ahora**, n+1 | 61 | **60** | **0** | **0** | reinicio; luego `EtapaAnt` := 61 |
| **ahora**, n+2 | 61 | 61 | 1 | cuenta desde 0 | P1 recibe todo `T_Vigilancia` |

(Los 24 s son un ejemplo.) Si falta P2 o P1, la etapa sigue en `vigilando` y `tVig` vence → falla 99 mensaje 3.
- **Cómo demostrarlo:** **CÓDIGO** — líneas 176–180 de `FB_Secuencia_SCL`. **PENDIENTE (MESA)** — E2-X de la guía 04 (`Sec.tVig.ET/IN`, `Sec.EtapaAnt`, mejor con traza).
- **Rúbrica:** A4.5.

## Ficha 4 – Transición 11 → 20 (A3)

- **Problema:** la orden de MB y la solicitud de lectura podían coincidir en el mismo scan, y la etapa 20 aceptaba un resultado ya presente.
- **Causa:** al vencer `tLect` se daba la orden de MB y se publicaba `PLC_CajaEnLectura` sin separación; `PLC_CajaEnLectura` no distinguía una respuesta nueva de una vieja.
- **Cambio (v0.3):** (1) etapa 11: la orden de MB **no se da** en el scan en que vence `tLect`; (2) `PLC_CajaEnLectura := (Etapa = 20) AND (EtapaAnt = 20) AND (PLC_CajaEnLectura OR nRes = 0)`: sale **un scan después** y solo si no hay resultado anterior, y se **retiene**; (3) etapa 20 solo evalúa resultados si `PLC_CajaEnLectura` ya estaba publicada.
- **Tres cosas que no hay que confundir:**
  - **Retirar una orden:** `MB_Orden` = FALSE → `M_MB` = 0 → `Q2_MB` = 0 (en el mismo scan, CÓDIGO).
  - **Detener físicamente la caja:** depende de la inercia de la cinta y la caja; **no está medido** (PENDIENTE: ver si desliza tras `Q2_MB` = 0).
  - **Enviar la señal por la red:** `FC_Enlace_PC` va antes de FB4, publica lo del scan anterior y `FB_Comm_PC` envía cada ~100 ms o al recibir: el robot ve la solicitud **después** de que MB ya está apagado.
- **Cómo demostrarlo:** **CÓDIGO** — líneas 223–232, 234–252 y 393–394. **PENDIENTE (MESA)** — E1 pasos 2–3, T6.22.
- **Rúbrica:** A3 (secuencia), C2.1–C2.2.

## Ficha 5 – Recorrido 99 → 98 → 99 → 0 con falla pendiente (A4.2/A4.3)

- **Problema:** al pulsar la seta con una falla activa, salir de 98 llevaba a 0 con `Falla_*` aún en 1 y sin que la marcha lo mirara.
- **Causa:** la salida de 98 no distinguía «emergencia sin falla» de «emergencia con falla pendiente».
- **Cambio:** salida de 98 con `EmergenciaOK` + flanco de RECONOCER: si hay `Falla_*` → 99 (no se borran); si no → 0. La etapa 0 exige además «ninguna `Falla_*`» para aceptar MARCHA. La 99 sigue necesitando RECONOCER + `RB_Listo` + seta sana.
- **Por qué sirve:** la falla no se «pierde» por haber pulsado la seta; hay que atenderla (y su alarma sigue activa porque `FC_Alarmas` la mantiene).
- **Recorrido:** `99` (falla) → seta → `98` → desenclavar + RECONOCER (1.º) → `99` → arreglar causa + RECONOCER (2.º) → `0` → MARCHA nueva.
- **Cómo demostrarlo:** **CÓDIGO** — etapas 0, 98, 99. **PENDIENTE (MESA)** — E5-X de la guía 04, recorrido B de la guía 01 §7.
- **Rúbrica:** A4.2, A4.3.

## Ficha 6 – Flancos de P2 y P6, plazo total de `T_Robot`, segunda vuelta

- **Qué decidimos:** la secuencia usa **flancos** (R_TRIG) de P1, P2, P3 y P6 para avanzar: «la caja llegó» = 0 → 1, no «hay algo sobre el sensor». `T_Robot` es **un solo plazo** que cubre solicitud + acuse + retiro (20, 21, 30).
- **Por qué (justificación técnica razonable):** un nivel permanente avanzaría etapas sin que la caja llegara; un flanco exige que algo **entre** a la zona del sensor.
- **Riesgo conocido (no cambiado a propósito):** si el sensor ya estaba en 1 al entrar a la etapa (caja detenida sobre él, o rebote), el flanco ya pasó y la etapa espera un 0 → 1 que no llega: vence `tVig` → falla 3.
- **Síntomas esperables en la 2.ª vuelta (cíclico o recirculación):** etapa 10 que no sale (P6 no hizo flanco), falla 3 a los 25 s, o `T_Robot` que vence si el robot tarda en la lectura + retiro. Se registran con la ficha de fallos intermitentes (guía 02) y los contadores `DB_Diagnostico`.
- **Cómo demostrarlo:** **CÓDIGO** — sección 1 y 2 de FB3. **PENDIENTE (MESA)** — E2 paso 3, E4 paso 3, T6.24.
- **Rúbrica:** A3.1, A4.5.

## Ficha 7 (extra) – El empuje rechazado de CZ/CX no es alcanzable

- **Pregunta posible:** «¿Qué pasa si un cilindro quiere empujar y el enclavamiento lo rechaza?».
- **Respuesta razonada (CÓDIGO):** en las etapas 50 y 71 la secuencia **no ordena** ninguna cinta, y la emergencia pasa a 98 en el mismo scan con el mismo `EmergenciaOK`; por eso `Permiso` no puede quedar en 0 con la secuencia en 50/71. En **CW** sí es alcanzable (`RB_FueraDeZona` = 0): `tCW` no cuenta y `tVig` vence → falla 99, sin espera indefinida.
- **Rúbrica:** A4.4.

## Tabla resumen: decisión → indicador → tipo de evidencia

| Decisión | Indicador | CONFIG | CÓDIGO | MESA |
|---|---|---|---|---|
| Un solo escritor de tiempos | A3.4, B2.5 | ✔ | ✔ | pendiente |
| Nombres CW/CX | A2.1, B4 | ✔ | — | pendiente |
| Reinicio de `tVig` | A4.5 | — | ✔ | pendiente |
| 11 → 20 | A3, C2 | — | ✔ | pendiente |
| 99 → 98 → 99 → 0 | A4.2, A4.3 | — | ✔ | pendiente |
| Flancos y `T_Robot` | A3.1, A4.5 | — | ✔ | pendiente |
| Seta NC y `FC_Salidas` | A4.1, A4.2 | ✔ | ✔ | medido el 11-dic (seta y rearme), pendiente v0.3 |

---

# PARTE 6. Hablar frente al ingeniero

## 6.1 Presentación de 90 segundos («Explíqueme su proyecto»)

«Nuestro proyecto clasifica cajas metálicas negras y blancas en la mesa del laboratorio. Una caja entra por la cinta 2, llega frente al robot ABB y el PLC S7-1200 le pide que lea el color. Si es negra, el robot la retira; si es blanca, tres cilindros y las cintas 3 y 1 la llevan al punto de retiro; si la lectura no es segura, la caja recircula y se vuelve a leer. En modo cíclico la caja se repite sin salir de la mesa.

El programa está hecho en TIA Portal con un OB1 que solo llama a bloques: entradas, seguridad, comunicación, una secuencia en SCL con etapas, alarmas, salidas y datos para el panel. La secuencia es un FB con memoria porque guarda la etapa, los temporizadores y los flancos. Los enclavamientos impiden que un cilindro empuje con una cinta en marcha y al revés, y la seta apaga todas las salidas y manda el sistema a emergencia. El panel KTP400 tiene un sinóptico, ajustes de tiempos, recetas, alarmas y una pantalla de pruebas. Lo que está comprobado en la mesa y lo que falta comprobar lo tenemos registrado por separado.»

## 6.2 Explicación técnica de cinco minutos (caja blanca)

«Parto de la etapa 0, con la mesa en reposo. Pulso MARCHA: `FC_Entradas` lo convierte en `M_Marcha`, `FC_Seguridad` lo entrega como `Marcha_Cmd` y la secuencia detecta el flanco. Con la seta sana y el robot listo, la etapa pasa a 10 y se ordena MB. `FB_Principal_SCL` pasa la orden por `FC_Cintas_SCL`, que solo da permiso si ningún cilindro está activo, y `FC_Salidas` la copia a `Q2_MB` con el corte por emergencia.

La caja pasa P4 y P5 y al llegar a P6 hay un flanco: etapa 11 y arranca `T_Lectura`. Al vencer, MB se retira y la etapa 20 espera un scan antes de publicar `PLC_CajaEnLectura`, para que el robot reciba la solicitud con la cinta ya parada. El robot contesta con un solo bit; si llegan dos, lo tomamos como no seguro. El PLC guarda el resultado, activa `PLC_ResultadoRecibido` y espera a que el robot borre su bit; en blanca la etapa pasa a 31. CW solo empuja con el brazo fuera de zona; al terminar su tiempo, la 32 espera `T_Retorno`, porque no hay finales de carrera.

Después MC y MA arrancan juntas en la 60. Al llegar a P2, la etapa pasa a 61 y el temporizador de vigilancia se reinicia: ese fue el cambio de la versión 0.3. Con P1 empieza `T_Fin` y MA para junto al punto de retiro; en la 70 se cuenta la caja blanca. En normal vuelve al reposo y pide una marcha nueva; en cíclico CX la devuelve y se repite. Si algo se atasca, un temporizador de vigilancia o el de robot nos manda a la etapa 99 con su alarma; si se pulsa la seta, la 98 apaga todo. Del panel viene todo lo ajustable y se muestra la etapa, el resultado, los contadores y las alarmas.»

## 6.3 Preguntas para practicar (solo las preguntas)

**Básicas**
1. ¿Qué hace su máquina y quién decide el color de la caja?
2. ¿Qué es un scan y en qué se diferencia de una etapa?
3. ¿Quién llama a la secuencia?
4. ¿Por qué usaron un FB y no un FC para la secuencia?
5. ¿Cómo sabe el PLC que la caja llegó a un sensor?
6. ¿Qué diferencia hay entre una orden, un mando y una salida?

**Intermedias**
7. ¿Por qué importa el orden de las redes de OB1?
8. ¿Para qué sirve `FC_Salidas` si la secuencia ya conoce la emergencia?
9. ¿Cómo es el intercambio con el robot, paso por paso?
10. ¿Qué pasa si llegan dos resultados a la vez?
11. ¿Cómo llega un tiempo cambiado en el panel hasta el temporizador, y qué hace Restaurar?
12. ¿Qué diferencia hay entre `T_CZ_ms` y `T_CZe_ms`?

**Avanzadas**
13. ¿Qué pasa si P2 ya estaba en 1?
14. ¿Qué corrigieron entre las etapas 60 y 61 y por qué?
15. ¿Por qué no basta con desenclavar la seta?
16. ¿Cómo sabe el PLC que un cilindro volvió, si no hay finales de carrera?
17. ¿Por qué CW exige `RB_FueraDeZona` y qué pasa si no se cumple?
18. ¿Qué diferencia hay entre una recirculación por CZ y una reinyección por CX, y cómo afectan a los contadores?

**Diagnóstico**
19. ¿Qué ocurre si desconecto el enlace con el robot durante la marcha?
20. La mesa quedó en la etapa 99. ¿Qué miras y en qué orden?
21. El vástago desapareció de la pantalla pero el cilindro sigue afuera. ¿Qué haces?
22. La caja se pasa de CZ. ¿Qué tiempo tocas y cómo lo compruebas?
23. El panel muestra `###` o `+0`. ¿Qué revisas?
24. ¿Qué parte de lo que me dice comprobó físicamente?
25. (Extra) ¿Qué son los bloques `(NU)` y por qué siguen en el proyecto?
26. (Extra) El robot está conectado pero no contesta. ¿Qué alarma sale y cuándo?

## 6.4 Respuestas

Formato: **Dices (20–40 s)** · **Abres** · **Repregunta posible**.

**1. ¿Qué hace su máquina y quién decide el color?**
Dices: «Clasifica cajas negras y blancas. El color lo decide el robot ABB; el PLC solo pide la lectura y mueve cintas y cilindros según el resultado: la negra la retira el robot, la blanca va al punto de retiro y la no segura recircula.» Abres: `FB_Secuencia_SCL`, etapa 20–21. Repregunta: «¿Y si no se puede leer?» → no segura, recircula.

**2. Scan vs. etapa.**
Dices: «El scan es una pasada del PLC por OB1, unos milisegundos. La etapa es el estado de la secuencia y dura miles de scans: por ejemplo, la 60 dura hasta que P2 detecta.» Abres: tabla de observación con `Etapa` y el ciclo en Online & diagnostics. Repregunta: «¿Cuánto dura un scan?» → se ve en el tiempo de ciclo del CPU.

**3. ¿Quién llama a la secuencia?**
Dices: «OB1 llama a `FB_Principal_SCL` en la red 3; dentro, `Sec` es una multiinstancia de `FB_Secuencia_SCL`. OB1 no tiene lógica del proceso.» Abres: OB1 red 3 y FB4. Repregunta: «¿Por qué no desde OB1 directamente?» → para que OB1 sea un índice y la secuencia comparta DB con el director.

**4. ¿Por qué un FB?**
Dices: «Porque la secuencia necesita memoria entre scans: la etapa, los temporizadores TON y los detectores de flanco. Un FC olvida todo al terminar y los temporizadores nunca vencerían.» Abres: `FB_Secuencia_SCL`, sección VAR; `FB_Principal_SCL_DB.Sec`. Repregunta: «¿Y los enclavamientos?» → FC porque son puro cálculo sin memoria.

**5. ¿Cómo sabe que la caja llegó?**
Dices: «Cada sensor entra por `FC_Entradas` como `M_Px`. La secuencia usa un detector de flanco: avanza cuando el sensor pasa de 0 a 1, no mientras vale 1.» Abres: FB3 sección 1 (`rP6`, `rP2`). Repregunta: «¿Y P4 y P5?» → se leen pero la secuencia no los usa.

**6. Orden, mando, salida.**
Dices: «La orden es lo que pide la secuencia; el mando es la orden filtrada por enclavamientos; la salida es el contacto físico, que además pasa por el corte de la seta.» Abres: `MB_Orden` → `M_MB` → `Q2_MB`. Repregunta: «¿Dónde se corta con la seta?» → `FC_Salidas`.

**7. Orden de OB1.**
Dices: «Cada bloque usa lo que acaba de calcular el anterior. Entradas y seguridad primero, luego enlace y secuencia, después alarmas y salidas, y al final el HMI. Si las salidas fueran antes, obedecerían la orden del scan anterior.» Abres: OB1. Repregunta: «¿Qué consecuencia tiene que `FC_Enlace_PC` vaya antes?» → un scan de retardo en la solicitud.

**8. `FC_Salidas` con `AND EmergenciaOK`.**
Dices: «Es una segunda barrera: aunque un mando se quedara en 1 por un error de la secuencia, la salida no sale con la seta pulsada.» Abres: `FC_Salidas` red 1. Repregunta: «¿Es suficiente como seguridad?» → no: el enunciado dice que una entrada de PLC no sustituye un circuito cableado; el docente decide el corte.

**9. Intercambio con el robot.**
Dices: «Etapa 20: el PLC publica `PLC_CajaEnLectura`. El robot responde con un solo bit. El PLC guarda el resultado y activa `PLC_ResultadoRecibido`; el robot borra su bit; el PLC sigue. Todo viaja por TCP en tramas de cuatro bytes con checksum.» Abres: etapas 20–21 y `FB_Comm_PC`. Repregunta: «¿Por qué TCP y no PROFINET?» → el motivo original no está en estos archivos; razonable: no había entradas libres y el robot se alcanzó por la laptop.

**10. Dos resultados a la vez.**
Dices: «`nRes` cuenta los bits activos; si es mayor que 1, el resultado se toma como no seguro, como pide el enunciado 5.4.» Abres: etapa 20. Repregunta: «¿Y si queda un resultado viejo?» → la solicitud no se publica y vence `T_Robot`.

**11. Tiempos del panel y Restaurar.**
Dices: «El panel escribe `HMI.T_xxx_ms`; `FB_Principal_SCL` lo limita, lo convierte a TIME y lo deja en `DB_Ajustes`; el temporizador lo recibe como PT. Restaurar devuelve las cinco filas de Ajustes a sus valores originales; no toca Recetas.» Abres: FB4 líneas 47–57. Repregunta: «¿Qué pasa si descargo el PLC?» → el DB `HMI` vuelve a sus valores iniciales.

**12. `T_CZ_ms` vs. `T_CZe_ms`.**
Dices: «`T_CZ_ms`, en Ajustes, es cuánto avanza la cinta 3 tras P3 para dejar la caja frente a CZ. `T_CZe_ms`, en Recetas, es cuánto tiempo la válvula de CZ empuja.» Abres: `DB_Ajustes.T_CZ` y `T_CZ_empuje`; etapas 41 y 50. Repregunta: «¿Qué ves si T_CZ es muy corto?» → CZ empuja al aire.

**13. P2 ya estaba en 1.**
Dices: «El flanco se calcula en todos los scans; si P2 ya valía 1 al entrar a la 60, el flanco ya pasó. La etapa espera otro 0 → 1 y vence `T_Vigilancia`: falla 99, mensaje 3.» Abres: FB3 sección 1 y `tVig`. Repregunta: «¿Lo comprobaron?» → no; es la ficha de fallos intermitentes, pendiente de mesa.

**14. Corrección 60 → 61.**
Dices: «`EtapaAnt` se guardaba al final del bloque, así que el temporizador de vigilancia nunca se reiniciaba al cambiar de etapa. La guardamos justo después de usarla; ahora P1 recibe todo `T_Vigilancia`.» Abres: FB3 líneas 176–180; tabla de tres scans (ficha 3). Repregunta: «¿Lo vieron en la mesa?» → aún no: es E2-X, con traza.

**15. Desenclavar la seta.**
Dices: «Desenclavar solo restablece `EmergenciaOK`. La etapa sigue en 98: hay que reconocer y además dar una marcha nueva. Con una falla pendiente, el reconocimiento nos lleva a 99 y hace falta otro.» Abres: etapas 98, 99 y 0. Repregunta: «¿Y el acuse del visor?» → no escribe en el PLC.

**16. ¿Volvió el cilindro?**
Dices: «No lo sabe: no hay finales de carrera. Desenergiza la válvula, que es monoestable, y espera `T_Retorno`. El vástago del panel sigue a la salida, no al cilindro real.» Abres: etapas 32/51/72 y `tRet`. Repregunta: «¿Qué verifican?» → que la válvula sea monoestable, pendiente de mesa.

**17. CW y `RB_FueraDeZona`.**
Dices: «El brazo y CW comparten zona; si el brazo está dentro, CW no empuja. Además `tCW` no cuenta; la espera la corta `tVig` con una falla 99, así que no queda esperando para siempre.» Abres: `FC_Cilindros_SCL` línea 33, `tCW` en FB3. Repregunta: «¿Y si el robot nunca sale?» → falla 3.

**18. CZ vs. CX y contadores.**
Dices: «CZ recircula una lectura no segura y suma `CntRecirc`; CX reinyecta en cíclico una caja ya leída y no suma recirculación. En cíclico cada vuelta suma una blanca.» Abres: etapas 51 y 70–72. Repregunta: «¿Debería contarse por caja física?» → el docente respondió el 14-dic que se cuenta **por lectura de caja**, aunque dé 5 vueltas.

**19. Desconectar el enlace en marcha.**
Dices: «`FB_Comm_PC` suelta todas las señales del robot a 0, `RB_Listo` cae y la secuencia pasa a 99 con `Falla_Enlace`: mensaje 2, bit 9. Para volver: reconocer con `RB_Listo` = 1 y dar una marcha nueva.» Abres: FB5 final y FB3 transición global. Repregunta: «¿En reposo?» → no genera falla, pero MARCHA no arranca sin `RB_Listo`.

**20. Etapa 99.**
Dices: «Miro qué `Falla_*` está en 1 y qué mensaje muestra el visor: 2 comunicación, 3 vigilancia, 4 robot. Luego la causa: `RB_Listo`, el sensor esperado o la respuesta del robot.» Abres: `Etapa`, `Falla_*`, `DB_Alarmas`. Repregunta: «¿Cómo salgo?» → causa resuelta + RECONOCER.

**21. Vástago desapareció, cilindro afuera.**
Dices: «El dibujo sigue a la salida; si vale 0, el PLC ya desenergizó. Miro `Q6_CW` y el aire/válvula. No es del panel.» Abres: `Q6_CW` en la tabla en línea. Repregunta: «¿Y si la salida vale 1?» → válvula o secuencia, anotar etapa.

**22. La caja se pasa de CZ.**
Dices: «`T_CZ_ms` en Ajustes, que es el avance de la cinta 3 tras P3. Lo bajo en pasos pequeños y lo verifico mirando dónde para la caja; no subo `T_CZe_ms`, que solo es el empuje.» Abres: Ajustes y etapa 41. Repregunta: «¿Se puede cambiar durante la defensa?» → baja ese paso a 0,5.

**23. `###` o `+0`.**
Dices: «`###` es falta de comunicación: reviso PUT/GET y la conexión a 192.168.125.30. `+0` lo comparo en cadena: panel, `HMI.T_xxx_ms`, `DB_Ajustes` y PT.» Abres: `HMI` en línea. Repregunta: «¿Qué es `+0` offline?» → vista previa del diseñador.

**24. ¿Qué comprobaron físicamente?**
Dices (honesto): «El 11-dic con el docente verificamos los seis sensores, marcha, seta NC y rearme y las direcciones de las salidas. La versión 0.3 está compilada y revisada por lectura, pero su comportamiento en la mesa se está registrando ahora.» Abres: `MAPA_ES_VERIFICADO.md` y las guías 01/04. Repregunta: «¿Qué falta?» → E2-X, E5-X, tiempos, colores y alarmas.

**25. Bloques (NU).**
Dices: «Son bloques de la versión Ladder que ningún OB alcanza. Los marcamos y no los borramos para no arriesgar el entregable.» Abres: árbol de bloques e informe 05 §12. Repregunta: «¿Y FB1?» → su DB14 sigue en uso, lo dejamos.

**26. Robot conectado que no contesta.**
Dices: «No es falla de comunicación: `RB_Listo` está en 1. A los 15 s (`T_Robot`) sale el mensaje 4 «ABB sin respuesta», con la secuencia en 99.» Abres: `Falla_Robot` y `tRobot`. Repregunta: «¿Desde cuándo cuenta?» → desde la solicitud, y es un único plazo hasta el retiro.

---

## 6.5 Hoja de repaso (una página)

**Mapa de bloques:** OB1 → FC_Entradas(1) · FC_Seguridad(2) · FC_Enlace_PC(18)+FB_Principal_SCL(4: Sec=FB3, FC_Cintas(17), FC_Cilindros(16)) · FC_Alarmas(6) · FC_Salidas(7) · FC_HMI_Alarmas(13) · FC_HMI_Animaciones(14) · FC_Diagnostico(19).

**Recorridos:** negra 10-11-20-21-30-0 · blanca 10-11-20-21-31-32-60-61-62-70-0 · no segura …-31-32-40-41-50-51-10 · cíclico …-70-71-72-10 · seta 98 · falla 99.

**Tiempos (original):** `T_Lectura` 2000 · `T_CZ` 1000 · `T_Fin` 4600 · `T_Vigilancia` 25000 · `T_Robot` 15000 · `T_CW/T_CZe/T_CX` 1500 · `T_Ret` 1000.

**Señales clave:** `Etapa` · `Resultado` · `RB_Listo` · `RB_FueraDeZona` · `PLC_CajaEnLectura` · `PLC_ResultadoRecibido` · `EmergenciaOK` · `Falla_*` · `Q1_MA…Q6_CW`.

**Alarmas:** 1 (bit 8) seta · 2 (bit 9) enlace · 3 (bit 10) vigilancia · 4 (bit 11) robot sin respuesta. Acuse del visor ≠ RECONOCER ≠ MARCHA. Seta sin falla: 1 reconocer; con falla pendiente: 2.

**Qué abrir primero en TIA:**
- *Secuencia:* `FB_Secuencia_SCL [FB3]` (CASE) → `FB_Principal_SCL_DB.Sec`.
- *Seguridad:* `FC_Seguridad` red 1 → `FC_Salidas` → etapas 98/99.
- *HMI:* `HMI [DB2]` → `DB_Ajustes` → pantalla Ajustes.
- *Diagnóstico:* tabla de observación con `Etapa`, `Falla_*`, `RB_Listo`, `M_P1…M_P6`, `Q*`.

**Frase de seguridad:** «Lo que está comprobado en mesa lo digo comprobado; lo que deduzco del código lo digo deducido.»

---

## Simulacro oral

Terminado el documento, empieza el simulacro: una pregunta básica a la vez, tú respondes con tus palabras y yo te corrijo (qué entendiste bien, qué faltó, cómo decirlo mejor), subiendo la dificultad.


---

> **Actualización 14-dic-2026 (pregunta posible en la defensa):** *«¿Por qué Ajustes no escribía y Recetas sí?»* Los cinco objetos-tag HMI originales de tiempos estaban dañados; las variables del PLC y la pantalla estaban bien. Se recrearon con las mismas variables (T_LecturaN_ms … T_RobotN_ms) y Ajustes leyó y escribió. Detalle y pruebas en la guía 07.




> **Actualización 15-dic-2026 (pregunta posible en la defensa):** *«¿Qué es `FC_Habilitar_Salida` y por qué existe?»* Las seis salidas físicas repetían la misma condición (`orden AND EmergenciaOK`). Se creó un FC sin memoria con entradas `Orden` y `EmergenciaOK` y salida `Salida`, y `FC_Salidas` lo llama seis veces con distintos parámetros (la rúbrica A1 pide reutilizar un bloque parametrizado). La lógica es la misma: con la emergencia sana la salida sigue a la orden, con emergencia queda en FALSE. *«¿Y `FB_Secuencia` [FB1]?»* Es la plantilla de `DB_Secuencia` [DB14]; nadie lo llama; la secuencia real es `FB_Secuencia_SCL` [FB3]. Está por consultar con el docente.


> **Actualización 15-dic-2026 (tarde, versión corregida):** *«¿Por qué quitaron `FB_Secuencia`?»* Era la primera versión en Ladder, ningún bloque la llamaba y la reemplazó `FB_Secuencia_SCL`. *«¿Por qué `DB_Secuencia` es un DB global?»* Solo publica etapa, resultado y contadores para el panel y las alarmas; la memoria real de la secuencia está en `FB_Principal_SCL_DB`, dentro de `Sec`. *«¿Cambió el funcionamiento?»* La lógica no cambió, pero **esa versión aún no se probó en la mesa**; decir la verdad si preguntan. Solo vale como respuesta si el grupo decide usarla (ver `documentacion/15_...`).
