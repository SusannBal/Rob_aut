# Convenciones de trabajo de Susann (extraídas de sus guías TIA Portal)

Fuente (solo lectura): `C:\Users\Susann\Documents\UCB\8-SEMESTRE\AUTOMATIZACION_IND\TIA_PORTAL\HMI\guias\`. Abreviaturas de las citas: **GEN** = `00_GENERAL/GUIA_GENERAL_PLC_HMI_DESDE_CERO.md`; **EJ1** = `02_PRACTICOS/Ej01_Transporte_cajas/GUIA_EJ1_TRANSPORTE_CAJAS.md`; **EJ3** = `02_PRACTICOS/Ej03_Llenado_vaciado_tanque/GUIA_EJ3_LLENADO_VACIADO_HMI.md`; **EJ5** = `02_PRACTICOS/Ej05_Alineado_expulsion/GUIA_EJ5_ALINEADO_EXPULSION.md`; **EJ6** = `03_EXAMEN/Ej06_Limpieza_aceitunas/GUIA_EJ6_LIMPIEZA_ACEITUNAS_HMI.md`; **EJ34** = `03_EXAMEN/Ej34_Prensa_industrial/GUIA_EJ34_PRENSA_HMI.md`; **IDX** = `INDICE.md`.

Importante: son guías de ejercicios con PLC S7-1200 + HMI WinCC RT Advanced en **Ladder**, no del proyecto de clasificación de cajas. Lo que sigue es lo que ella repite en todas.

---

## 1. Nombres de etiquetas (PLC tags)

### 1.1 Patrón de nombres
| Clase | Patrón | Ejemplos citados |
|---|---|---|
| Entrada física | `I<n>_<Descripcion_con_guion_bajo>` (examen) o nombre corto (prácticas viejas) | `I1_Marcha`, `I2_Paro_Seta`, `I3_Detector_Tolva1` (EJ6 §1.2); `I2_Paro_Emergencia`, `I4_Prensa_Izq` (EJ34 §1.5); prácticas: `Start`, `Parada`, `Sensor4`, `E_Stop` (EJ1 §2, EJ5 §1.2) |
| Salida física | `Q<n>_<Descripcion>` | `Q1_Motor_Cinta1`, `Q5_Electrovalvula` (EJ6 §1.2); `Q1_Bajada_Prensa`, `Q3_Subida_Prensa` (EJ34 §2) |
| Imagen de entrada (la escribe el FC de E/S) | `M_<Nombre>` (mayúscula inicial) o, en prácticas, `m_<nombre>` | `M_Marcha`, `M_Tolva1`, `M_RT_Cinta1` (EJ6); `m_start`, `m_parada`, `M_sensor1` (EJ1 §2) |
| Mando de salida (lo escribe la lógica) | `M_<Nombre_Salida>` en `%M200.x` | `M_Bajada_Prensa %M200.0` (GEN Paso 2) |
| Memoria de proceso / etapa | `M<n>_<Nombre>` (número = M1, M2… del enunciado) | `M1_Sistema_Activo`, `M2_Proceso_Prensado`, `M3_Freno` (GEN Paso 0, EJ34 §2); `M_Termico_Activo`, `M_Lote_Completo` |
| Marcas de flanco | `m_flanco_<x>`, `flanco_clk` | `m_flanco_s4 %M20.2` (EJ5 §1.2); `flanco_clk %M300.2` (EJ1 §8) |
| Bits de la HMI | `HMI_<Nombre>` dentro del **Global DB `HMI`** (decisión de Susann; opción A de GEN 4.2) | `"HMI".HMI_Marcha`, `HMI_Paro`, `HMI_Prueba_Bimanual` (EJ34 §1.3) |
| Simuladores de sensor | `Sim_<Nombre>` | `Sim_Sensor4`, `Sim_Sup` (EJ5 §1.3, EJ3 §3) |
| Temporizadores (DB de instancia) | `T_<Funcion>` | `T_Freno`, `T_Vaciado_C1`, `T_Retardo_L1`, `T_Paro_Criba` (EJ6 §1.3); `TP_Pinza` (EJ5) |
| Contadores | `C_<Funcion>` | `C_Piezas`, `C_Intrusiones` (EJ34 §1.2); `CTU_Exp` (EJ5) |
| Animación | `Anim_<Objeto>` (CTU/CTUD) | `Anim_Prensa`, `Anim_Lamina`, `Anim_RolloDer` (EJ34 §1.8) |
| Alarmas | `Alarms` (Int `%MW500`) + `Alarma1…n` (`%M500.0…`) | EJ6 §1.2, EJ5 §1.2, GEN Paso 13 |
| Estado para la HMI | `Estado_<Equipo>` o `Etapa_<X>` (Int, dirección par) | `Estado_Motor2 %MW48` (GEN 10.1); `Etapa_Tanque %MW320` (EJ3 §1) |
| Relojes / sistema | `Clock_10Hz … Clock_0.5Hz`, `FirstScan`, `AlwaysTRUE` | GEN Paso 1.2 |

Prefijo/sufijo: **prefijo** `I<n>_`/`Q<n>_` para físicos, `M_`/`m_` para memorias, `HMI_`, `Sim_`, `T_`, `C_`, `Anim_`. No usa sufijos tipo `_Orden`. Mezcla mayúsculas/minúsculas entre prácticas (`m_start`) y examen (`M_Marcha`); el estilo más reciente y de examen es **`M_` con mayúscula**.

### 1.2 Mapa de direcciones %M que ella usa (GEN Paso 1.2 y Paso 2; EJ5; EJ6)
| Zona | Rango | Uso | Cita |
|---|---|---|---|
| Reloj | `%M0.0–M0.7` (byte MB0) | `Clock_10Hz`…`Clock_0.5Hz` (MB0 reservado) | GEN Paso 1.2 |
| Sistema | `%M1.0`, `%M1.2` (byte MB1) | `FirstScan`, `AlwaysTRUE`. "Comprueba que nada más use MB0 ni MB1" | GEN Paso 1.2 pt. 4 |
| Marcas sueltas de ejercicio | `%M20.x`, `%M21.x` | marcas de EJ5 | EJ5 §1.2 |
| Palabras Int / DInt / Time | direcciones **pares**: `%MW48`, `%MW50`, `%MD20`, `%MD56`, `%MW80`… | "Words e Ints en direcciones pares (`%MW81` se solapa con `%MW80`)" | GEN Paso 0 regla 3 |
| **Imagen de entradas** | `%M100.0…%M101.x` | `M_Marcha %M100.0`, `M_Paro_OK %M100.1`, … | GEN Paso 2; EJ6 §1.2 |
| **Mando de salidas** | `%M200.x` | `M_Bajada_Prensa %M200.0` | GEN Paso 2 |
| Proceso / etapas | `%M300.x`, `%M301.x` (Int de etapa `%MW320`) | `arranque %M300.0`, `inicio_llenado %M300.5` | EJ1 §2, EJ3 §1 |
| Bits HMI (en el DB `HMI`, no en `%M`) | `"HMI".HMI_*` | `"HMI".HMI_Marcha` | GEN 4.2 opción A |
| Alarmas | `%MW500` + `%M500.0…` | trigger bit 8, 9… | GEN Paso 13 |

El proyecto de cajas ya no usa `%M400.x` para la HMI (los bits `HMI_*` viven en el DB `HMI`); usa `%M410.x`, `%MW412–418` (Sim) y, propuesto en `DISENO_FC_IO.md`, `%M0.0–%M1.5`. **Esto último choca con su convención** (ver §7).

### 1.3 Cómo copia entradas y salidas
- **Entradas:** FC1 `I/O` (EJ1/EJ3/EJ5) o `FC1 I_O` (EJ6 §1.3, EJ34): **una network por entrada**, contacto de `%I` **en paralelo** con el bit HMI, bobina a la imagen `M_*`. Ejemplo: `I1_Marcha ∥ "HMI".HMI_Marcha → ( ) M_Marcha` (EJ6 §1.6). Seta NC: `I2_Paro_Seta |/| HMI_Paro`... en EJ6 la seta se deja NA con bit HMI en NC en serie: `I2 —| |— "HMI".HMI_Paro —|/|—( ) M_Paro_OK` (EJ6 §1.6 Network 2). Sin lógica adicional en el FC1.
- **Regla de oro:** "La lógica nunca lee `%I` directo; solo FC1 las toca" (EJ1 §9, GEN 3.3/Paso 4.1). `%I` "solo se usa en el FC1".
- **Salidas:** en la práctica real **la bobina final de la lógica es la salida `%Q` directamente** (EJ1 §9: "La bobina final debe ser `%Q0.0`", una sola network; EJ6 FC3 `( ) Q1_Motor_Cinta1`). La guía general sí contempla la capa "mando → salida" ("copia cada mando a su salida (`M_Bajada → %Q0.0`)", GEN Paso 3.1 fila `I/O [FC1]` y Paso 2 fila "Mando de cada salida `%M200.x`"), así que **un FC1 que copie `%I→M_` y `M_→%Q` coincide con su estructura general**; solo no lo ha aplicado en los ejercicios.
- **Emergencia en la salida:** `"m_parada" |/|` en serie con cada bobina de salida ("ninguna salida queda energizada con la emergencia abierta", EJ1 §3, EJ3 §5 Network 5, EJ5 Network 5).
- **Nombre del FC de E/S:** `I/O [FC1]` (prácticas) / `FC1 I_O` (examen). No hay en sus guías FC separados de entradas y salidas (aquí `Entradas` y `Salidas`).

---

## 2. Nombres de bloques y OB1

| Tipo | Nombres en sus guías | Cita |
|---|---|---|
| OB | `Main [OB1]` ("Solo llama a los FC, en orden") | GEN 3.1 |
| FC | Numerados + nombre: `I/O [FC1]`, `Proceso [FC2]`, `Parada Proceso [FC3]`, `Alarmas [FC4]`, `animacion [FC5]`; en el examen `FC1 I_O`, `FC2 Marcha_Paro`, `FC3 Tolva1`, `FC4 Tolva2`, `FC5 Animaciones`, `FC6 Alarmas`; Ej34: `FC1 I/O, FC2 Marcha_Paro, FC3 Rollo_Lamina, FC4 Ciclo_Prensa, FC5 Seguridad, FC6 Contadores, FC7 Animaciones`; prácticas: `01_transporte_automatico`, `ejef5`, `03_llenado_vaciado` | GEN 3.1; EJ6 §1.3; EJ34 cabecera; EJ1 §3 |
| FB | **No usa FB.** Todo es FC + DB de instancia por timer/contador. | (no aparece ninguno) |
| DB global | `HMI` (bits de pantalla), `DB_Receta` (parámetros, `Time`/DInt/Int con *Start value*), `aux` (instancias, EJ34) | EJ6 §1.3-1.5; EJ34 §1.4 |
| DB de instancia | Un DB por timer/contador, nombre que ella elige: `T_Freno`, `C_Piezas`, `Anim_Prensa` ("una instancia por timer, nunca compartida") | GEN 3.2; EJ6 §1.3 |

### Estructura de OB1
Lista plana de llamadas, una network por FC, **I/O primero, animación y alarmas al final**:
- EJ1: `I/O [FC1]` → `01_transporte_automatico [FC2]` (EJ1 §3).
- EJ5: `FC1 → FC4 → FC5 (animación) → FC6 (alarmas)` (EJ5 §1.8).
- EJ34: FC7 `Animaciones` "debe estar llamado en Main [OB1], al final" (EJ34 §1.8).
- "Revisa que `Main` llame a todos los FC, incluido el de animación y el de alarmas" (GEN 3.1). "Quita de Main cualquier otro FC que escriba la misma salida" (EJ3 §5.1).

Por tanto el orden de `DISENO_FC_IO.md` §4 (Entradas primero, Salidas último, alarmas penúltimo) es compatible con su estilo.

---

## 3. Estilo de Ladder

- **Enclavamiento:** `(S)` y `(R)` en networks **separadas**; el `(R)` va **después** del `(S)` y gana (EJ6 §1.7 Network 2/3: "va DESPUÉS de la 2, el reset gana"; EJ1 §3: "El Reset va después del Set, así que es dominante"). Nunca el mismo contacto en S y R (GEN 3.4). Marcha/Paro con permisos en serie: `M1_Sistema ── permiso1 ──|/| bloqueo ──| | M_Paro_Emergencia ──( ) M_Motor` (GEN 3.3).
- **Una bobina, un sitio** por salida (GEN Regla 2, 3.4; EJ1 §9; EJ3 §5.1). Las S/R también cuentan como escritura: se mantienen en un solo FC.
- **Emergencia:** `M_Paro_Emergencia`/`M_Paro_OK` = **1 → todo bien** (imagen directa de la NC); `m_eStop`/`m_parada` = 1 → emergencia en prácticas. "Si prefieres la contraria, invierte solo la network que la genera" (GEN 3.5). La emergencia aborta y deja estado seguro; no rearranca sola (EJ3 §5 Network 4, "hay que pulsar Start otra vez").
- **Flancos:** `|P|` / `|N|` con **memoria propia** del flanco (`m_flanco_s4`, `m_fin_pinza`) o `R_TRIG`/`F_TRIG`; para una secuencia por pieza: `|P|` + `|/| m_ciclo` (EJ5 N2). Aviso: si el sensor ya estaba en 1, llevarlo a 0 y a 1 (GEN 3.4).
- **Temporizadores:** `TON`/`TOF`/`TP`, **un DB de instancia propio por cada uno**, `PT` **siempre variable** (nunca `T#5S` fijo): `"DB_Receta".Vaciado_Cintas` (EJ6 §1.8), `SetPoint_Freno` por `MOVE`/`T_CONV` desde DInt en ms (EJ34 §1.8-1.9). Arranque retardado: `TON ... Q → (S)`; parada diferida: `TOF ... Q |/| → (R)`.
- **Contadores:** `CTU`/`CTUD` con `PV` variable (`"DB_Receta".Limite_Celula`), reset por entrada HMI (`hmi_reset_expulsiones`).
- **Estados / etapas:** no usa una única variable de etapa con `CASE`. Usa **bits de etapa** (`inicio_llenado`, `inicio_vaciado`, `m_ciclo`, `M1_Sistema_Activo`, `M2_Proceso_Prensado`) con S/R, y **además un Int de estado para la HMI** que se calcula con `MOVE` en networks consecutivas "la última que se cumple manda" (EJ3 §5 Network 6; GEN 10.1 opción A: parado 0, marcha 1, emergencia 2 va última). Textos tipo `0 ESPERANDO · 1 ALINEANDO · 2 EXPULSANDO · 3 EMERGENCIA` (EJ5 §tabla Text list `Etapa_Ej5`).
- **Interbloqueo cruzado:** cada salida lleva el NC de la contraria (`Expulsor |/|` en `Pinza`, EJ5 Network 5; válvulas llenado/vaciado EJ3 §5 Network 5).
- **Permisos en serie, nunca en paralelo** (GEN 3.3, Paso 17 "La salida parpadea… permisos en paralelo").
- **Networks pequeñas, una idea por network, título tipo `Network 3 – Retardo de 7 s para la limpieza`** (EJ6 §1.8; EJ5 §1.5).
- **Patrón de animación en un FC aparte** `animacion/Animaciones` con CTU/CTUD + `Clock_xHz` + `FirstScan` para reset (GEN Paso 9; EJ5 §1.6; EJ34 §1.8). Los dibujos se mueven con `.CV` de esos contadores.
- **Copia a Int para tendencias** porque Trend view no grafica Bool: `Trend_Q1 %MW504` con rama NA `MOVE 1` / rama NC `MOVE 0` (EJ34 §Paso 7, EJ6 §1.2).

---

## 4. Estilo de HMI

- **Pantallas:** `Proceso` (inicial), `Recetas`, `Alarmas`, `Tendencias`, opcional `Usuarios` (EJ34 §3.1; EJ6 mapa C10). Barra de navegación en **plantilla común** `Plantilla` con título, fecha/hora, botones de pie (PROCESO/RECETAS/ALARMAS/TENDENCIAS/USUARIOS), `Alarm indicator`, LOGIN/LOGOFF y nombre de usuario arriba a la derecha con fondo transparente (EJ34 §3.2). Contenido entre y=60 y y=700 ("nada se sale ni se tapa").
- **Botones (rúbrica v2):** pulsador momentáneo = **Press `SetBit` + Release `ResetBit`** (mismo tag); interruptor = objeto **Switch** o **`InvertBit` en Click**; no `SetBitWhileKeyPressed` en el examen (IDX "Reglas"; GEN 8.1 cuadro ⚠; EJ34 §4.2). Botones con **texto** (Mode Text) y la seta con Appearance 0 gris / 1 rojo parpadeando.
- **Escritura:** la HMI nunca escribe `%I` ni imágenes; escribe en `"HMI".HMI_*` (Global DB `HMI`) + contacto paralelo en FC1 (GEN 4.0–4.3, IDX "Reglas").
- **Tags HMI:** nombre `HMI_<DB>_<var>` para los de DB (`HMI_HMI_Marcha`, `DB_Receta_Freno_ms`), mismo nombre que el PLC para Q/M; **Acquisition cycle 100 ms** en todo lo que se mueve; 1 s para parámetros; `Usuario_Actual` (WString, interno) única interna (EJ34 §2).
- **Colores:** gris = parado, verde = marcha, amarillo = espera/sensor, **rojo solo falla/emergencia (parpadea)**, azul = agua/info (GEN 10.6; EJ34 cabecera). Verde `0,200,0`, gris `128,128,128`, rojo `255,0,0` (EJ34 §4.4). Símbolos desde *Symbol library* con *Fill style* Shaded; el color va en *Foreground color*.
- **Animaciones:** Appearance **Range**; Visibility por `M_*`/`.CV`; Movements Vertical/Horizontal/Diagonal con `.CV` 0–10; Graphic list + Graphic I/O field para giros (GEN Paso 10; EJ34 §4.5).
- **Alarmas:** `Alarms` Int + bits, `HMI alarms → Discrete alarms`, trigger bits 8, 9, 10…; texto formato **"Equipo: causa"** (`Seta I2: parada de emergencia activada`); clase **Errors** con **acuse**; `Alarm view` Pending+Unacknowledged y `Alarm indicator` en la plantilla (EJ34 §6, GEN Paso 13). No proteger el visor ni el acuse.
- **Nombres de objetos HMI:** casi no los normaliza; el nombre sale del tag o del texto. Menciona *Properties → Miscellaneous → Name* (GEN Paso 7) y, para reutilizar, faceplates `FP_<Cosa>` (`FP_Motor`, `FP_Lampara`, `FP_Valvula`, `FP_Cinta`…) y `Types`/`Master copies` (`01_PLANTILLAS_Y_ANIMACIONES/GUIA_PLANTILLAS_REUTILIZABLES.md` §1-§7). Pantallas y listas con nombre sin prefijo (`Proceso`, `Giro_Rollo`, `Estado_Tanque`, `Cambio_Usuario`).
- **Seguridad:** grupos `Administrador`/`Operador`; autorizaciones `Recetas`, `Parametros` (+ Operate/Monitor/User administration). Seta, marcha y navegación **sin protección** (EJ34 §8).

---

## 5. Comentarios y documentación

- **Comentario de columna** en cada tag (`Comment`): "Pulsador de marcha general (NA)", "KM1 motor cinta transportadora 1" (EJ6 §1.2). Pide marcar *Accessible/Writable/Visible in HMI*.
- **Título de network** descriptivo y numerado (`Network 3 – …`); **comentario de network** cuando hay una decisión de diseño (EJ3 §4.1: "Documéntalo en el comentario de la network… El enunciado pide esta documentación").
- **Supuestos escritos antes de empezar**: tabla "Supuestos sobre los contactos" (NA/NC, polaridad) "dilo al presentar" (EJ6 §1.1).
- **Ficha en papel (Paso 0):** entradas, salidas, memorias, timers, contadores, parámetros, qué se mueve, botones, alarmas (GEN Paso 0).
- **Tabla "¿Quién escribe cada variable?"** en cada guía (GEN 4.0; EJ1 §1b; EJ3; EJ5 §1.0) y **lista de errores ya cometidos** (EJ1 §9).
- **Guion de prueba** en PLCSIM con resultados esperados paso a paso (EJ1 §7; EJ34 §9) y **checklist final** (GEN Paso 18).
- Todo en español, sin emojis requeridos pero usa ✅/⚠️ para marcar lo probado/no probado ("sin probar aún" en IDX).

---

## 6. Lo que evaluó el docente / rúbrica (si aparece)

Rúbrica del inge, 100 pts (GEN cabecera): botones/interruptores/deslizadores 18; conexión con variables 18; animaciones de color/visibilidad 18; movimiento y visibilidad dinámica 15; tendencias 15; recetas 10; seguridad en runtime 6.

Rúbrica v2 (examen "2.º Elemento de Competencia", EJ34 §0 y EJ6 mapa): C1 PLC al 100 % (10), C2 mandos (14), C3 variables externas en DB (14), C4 color (14), C5 movimiento y visibilidad (10), C6 tendencias (10), C7 alarmas (8), C8 recetas (8), C9 seguridad (6), C10 navegación (6). Reglas literales: pulsador = Press SetBit/Release ResetBit; interruptor = Switch o InvertBit en Click; verde/gris/rojo solo falla; grupos `Operador`/`Administrador`; seta nunca con contraseña; **"lo que falte se califica incorrecto, lo extra no suma"**; la docente "fuerza variables en la Watch table" y revisa que se vean en la HMI en <= 1 s (EJ34 §2). Tendencias: ciclo 1 s, ventana 2 min, leyenda. Alarmas con formato "Equipo: causa" y acuse. Recetas con unidad en el nombre, >= 3 registros, Cargar y Guardar. Entrega: `Project → Archive`, compilado con 0 errores (EJ34 §10).

No hay en estas guías una rúbrica específica del proyecto final de clasificación; la rúbrica A del proyecto (cero direcciones absolutas, OB1 solo llama, FB con DB de instancia, señales en DB propio) está en `DISENO_LADDER.md`.

---

## 7. Cómo aplicarlo al proyecto

### 7.1 Conflicto principal con `DISENO_FC_IO.md`
`DISENO_FC_IO.md` coloca las memorias `M_*` en **`%M0.0`–`%M1.5`**. En la convención de Susann **MB0 es el byte de marcas de reloj y MB1 el byte de memoria de sistema** (`Clock_10Hz %M0.0 … Clock_0.5Hz %M0.7`, `FirstScan %M1.0`, `AlwaysTRUE %M1.2`; GEN Paso 1.2 y "Comprueba que nada más use MB0 ni MB1"). Si activa esos bytes en la CPU 1212C (como en EJ1 §8, EJ6 Paso 0.6) las `M_*` se pisarían. **Recomendación:** mover las imágenes a `%M100.x` y los mandos a `%M200.x`, sus zonas habituales. El diseño de Entradas/Salidas, el orden en OB1 y la regla "solo estos FC tocan %I/%Q" **no cambian** y encajan con GEN Paso 3.1.

### 7.2 Tabla de renombres/direcciones propuestos
Solo donde su convención difiere de lo propuesto en `DISENO_FC_IO.md`:

| Elemento en DISENO_FC_IO | Propuesta alineada con Susann | Motivo / cita |
|---|---|---|
| `M_P1`…`M_P6` en `%M0.0–%M0.5` | `M_P1`…`M_P6` en `%M100.0–%M100.5` | MB0 = reloj, MB1 = sistema (GEN 1.2); imágenes en `%M100.x` (GEN Paso 2) |
| `M_Emergencia_OK` `%M0.6` | `M_Emergencia_OK` en `%M100.6` (nombre válido; equivalente a su `M_Paro_OK`/`M_Paro_Emergencia`, 1 = sana) | Polaridad 1 = todo bien (GEN 3.5; EJ6 `M_Paro_OK`) |
| `M_Marcha` `%M0.7` | `M_Marcha` en `%M100.7` | Mismo nombre que EJ6 §1.2 |
| `M_MA, M_MB, M_MC, M_CW, M_CZ, M_CX` `%M1.0–%M1.5` | Mismos nombres en `%M200.0–%M200.5` | Mando de salidas en `%M200.x` (GEN Paso 2) |
| Entradas físicas `P1`…`P6`, `Emergencia_NC`, `Marcha` | Opcional: `I0_P1…` o mantener; si se renombra, patrón `I<n>_<Desc>` (`I1_P1_Sensor`, `I7_Emergencia_NC`, `I8_Marcha`). Mantener los actuales no rompe nada | EJ6 §1.2. Sin cambio necesario: ya son nombres cortos y consistentes con `tabla_variables.csv` |
| Salidas físicas `MA`…`CX` | Opcional: `Q1_MA`…; si no, mantener | EJ6 §1.2 |
| `Entradas` / `Salidas` | Mantener (el proyecto pide esos nombres). En su estilo sería un solo `FC1 I_O` con ambas direcciones; dos FC es una variante aceptable que ya cubre "mando → salida" de GEN Paso 3.1 | EJ6 §1.3; GEN 3.1 |
| Una network por señal sin condición | Igual | EJ6 §1.6 |
| `Salidas`: `M_xx ∧ EmergenciaOK → Q` | Igual (equivale a `m_parada` NC en serie con la bobina) | EJ1 §3; EJ5 N5 |
| HMI en el Global DB `HMI` (`"HMI".HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`, `HMI_ParoSim`; Bool, Accessible/Writable/Visible in HMI) | Decidido (opción A de GEN 4.2, estilo de sus prácticas). **Contacto en paralelo en Entradas** para `HMI_Marcha` con `M_Marcha` y `HMI_ParoSim` (NC en serie) con `M_Emergencia_OK` si se quiere que el HMI simule entradas | GEN 4.2-4.3; EJ6 §1.6 |
| `Sim_*` `%M410.x`, `%MW412–418` | Mantener (Words pares ya cumplen) | GEN Paso 0 regla 3 |
| `DB_Ajustes` (9 tiempos `Time`) | Mantener; su equivalente es `DB_Receta` (Time, ms, Start value). Si quiere sus nombres: `DB_Receta` | EJ6 §1.5; EJ34 §1.4 |
| `DB_Alarmas` (`Alarma*` Bool) | Mantener (el proyecto lo pide); si se usa HMI de WinCC con su método añadir `Alarms` Int `%MW500` + `Alarma1…` `%M500.x` y bobinas en `Alarmas [FC6]` (bits 8, 9…) | GEN Paso 13; EJ5 §1.2 |
| `Secuencia [FB1]` + `DB_Secuencia` | Mantener (rúbrica A pide FB con instancia). En su estilo propio no usa FB; no cambiar | Rúbrica A en `DISENO_LADDER.md` |
| `Etapa` (Int) | Mantener; exponerla a la HMI como Int par (`%MW` en zona 3xx si no está en el DB) con Text list `Etapa_<X>` | EJ3 §1; EJ5 Text list |
| `EmergenciaOK` (Temp OB1) | Mantener | Equivale a `M_Paro_Emergencia` |
| Timers/contadores | Nombres `T_<Funcion>`, `C_<Funcion>`; PT variables desde `DB_Ajustes` (ya así) | GEN 3.2; EJ6 §1.5 |
| Estilo de Ladder | Títulos `Network N – <qué hace>`, un FC por tema, una bobina por salida, S/R separadas con R después | EJ6 §1.7-1.8 |
| Watch table | Añadir `Clock`/`FirstScan` no necesarios; sí incluir `M_*`, `Q`, `Etapa` | GEN 8.4; EJ5 §1.8 |

### 7.3 Si se mantienen `%M0.0–%M1.5`
Solo es seguro si **no** se activan el byte de reloj ni el de sistema en la CPU (el proyecto de cajas no necesita animaciones con `Clock_xHz`). Verificar en *Properties → System and clock memory* que ambos estén sin marcar; si se necesita `FirstScan` o reloj, usar la propuesta de la tabla.

> Nota (renombre): la convencion de nombres vigente es I<n>_/Q<n>_ para fisicas y M_* en %M100.x/%M200.x para la logica; ver DISENO_FC_IO.md. Los %M0.0-%M1.5 ya no se usan.

---

## Ajuste 5-dic: lo que aportan los dos enunciados de práctica

Fuentes: `Practicos/Evaluacion Elemento de Competencia.pdf` (1.er elemento: ejercicios 1 a 10, semáforos, puerta de garaje, aguas, lavado...) y `TIA_PORTAL/HMI/Enunciado – Evaluación HMI (2.º Elemento de Competencia).pdf`. **Son de otra materia/evaluación, no del proyecto final.** La rúbrica del proyecto final (A PLC, B HMI, C comunicación, D informe) manda; aquí solo se toma el estilo.

Lo que se adopta (porque no choca con la rúbrica del proyecto):

| Del enunciado de práctica | Cómo se aplica al proyecto |
| --- | --- |
| Entradas con `I1`, `I2`… y salidas `Q1`, `Q2`… con nombre funcional | Ya aplicado: `I1_P1`…`I8_Marcha`, `Q1_MA`…`Q6_CX` |
| «La HMI no puede escribir entradas %I; usar marcas o bits de DB en paralelo (OR) con la entrada física» | Ya aplicado: `M_Marcha` = `I8_Marcha` OR `HMI_Marcha` en `Entradas` |
| Variables HMI externas, agrupadas en un DB | Ya aplicado: los `HMI_*` viven en el Global DB `HMI` (junto a `DB_Ajustes`, `DB_Robot`, `DB_Alarmas`) |
| Tiempos como variables de un DB, no constantes (`PT = "DB_Receta".T_Verde`) | Ya aplicado: `DB_Ajustes` (9 tiempos). Si se hacen recetas, usar este mismo DB |
| Alarmas con texto «Equipo: causa» (nunca «Alarm_1») | Aplicar en `Alarmas` y en la HMI. Ej.: «Robot: sin respuesta», «Emergencia: seta accionada», «Cinta B: caja atascada» |
| Visor de alarmas con botón de acuse | Pantalla Alarmas con `HMI_Reconocer` |
| Paro y emergencia nunca se protegen con usuario | Aplicar: el pulsador de paro/emergencia de la HMI sin contraseña |
| Plantilla común en todas las pantallas (título, fecha/hora, navegación) | Aplicar si hay tiempo; es estilo, no requisito del proyecto |
| Código de colores: verde marcha, gris detenido, rojo falla | Aplicar en el sinóptico de la mesa |
| Entrega con nombre claro del proyecto archivado | `Apellido_Nombre_Proyecto` o lo que pida el LMS |

Lo que **no** se adopta, salvo que la rúbrica del proyecto lo pida: recetas con 3 registros, tendencias de 2 minutos y grupos Operador/Administrador. En esos enunciados «lo extra no suma»; se revisará contra la rúbrica B del proyecto antes de invertir tiempo.
