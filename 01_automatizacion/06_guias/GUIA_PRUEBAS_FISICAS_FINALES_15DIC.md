# Guía de pruebas físicas finales (15-dic-2026)

Para usar junto a la mesa. Proyecto: clasificación de cajas por color con recirculación y robot ABB (IMT-343).
Lenguaje sencillo: una acción por paso. Las casillas "Observado" y "Hecho / Pendiente" están **vacías a propósito**: se llenan en la mesa.

> **Regla de oro:** si algo no coincide, **no corrijas, no fuerces, no descargues y no cambies el programa**. Detente, anota lo que ves (etapa, salida, qué pasó) y consulta al docente.

---

## 0. Lo que debes saber antes (estado real y diferencias entre guías)

### 0.1 Cómo se marca cada dato

| Etiqueta | Significa |
|---|---|
| **MESA** | Lo viste tú, hoy, en la mesa |
| **SIMULADO** | El resultado (negro/blanco/no seguro) lo dio el botón de la pantalla PRUEBAS, no el robot ni la cámara |
| **UBUNTU** | El resultado lo mandó el servidor de Ubuntu (aún hay que aclarar si fue el simulador o la cámara) |
| **CAMARA/ROBOT REAL** | Solo si el compañero de Ubuntu lo confirma por escrito antes de la prueba |
| **REPORTADO** | Alguien lo dijo, pero no hay captura o registro. No cuenta como probado |

### 0.2 Qué está probado y qué no (según lo que reportaste; no lo verifiqué en la mesa)

| Tema | Estado | Qué falta para darlo por hecho |
|---|---|---|
| Ajustes y Recetas | Probados en el panel (SIMULADO/MESA, reportado) | Capturas y comprobar el PT del temporizador (guía 01 sec. 3.4) |
| Cinco tags de Ajustes corregidos | Corregidos; confirmaste que cambian los 5 | Foto de la cadena panel → `HMI` [DB2] → `DB_Ajustes` → PT |
| Botones NEGRA / BLANCA / NO SEGURO | Probados (reportado) | Captura de cada uno |
| Caja negra y blanca en NORMAL | Probadas con resultado **simulado** | Video; no prueban cámara ni robot |
| NO SEGURO, CÍCLICO y emergencia | **Reportados**; faltan datos | Repetirlos con la hoja de la sec. 3 |
| Cámara real | **Sin confirmar** | El compañero de Ubuntu lo confirma (sec. 4) |
| Retiro físico de la negra por el brazo | **Sin confirmar** | No darlo por probado si el robot sigue simulado |
| Forzados en CX y CZ | Aparecieron en el diagnóstico | El docente comprueba que no hay ninguno activo (sec. 1) |

### 0.3 Información más reciente que tu resumen (con fuente)

1. **Hoy (15-dic) se limpiaron 11 bloques NU del PLC** y se cargó "Software (only changes)": `FC_Fase1/2/3`, `FC_Ordenes`, `FC_Fallas`, `FC_Comunicacion`, `FC_Cintas (NU)`, `FC_Cilindros (NU)`, `FC_HMI_Tiempos`, `FB_Tiempos` y `DB_Tiempos`. También se borraron las tres llamadas a `FC_Fase*` dentro de `FB_Secuencia [FB1]`, que se conserva vacío de esas llamadas porque es la base de `DB_Secuencia`. Compilación 0 errores / 46 advertencias (las de `FB_Secuencia_SCL`). **Efecto sobre las guías:** donde dicen "`FC_HMI_Tiempos (NU)`", "`FC_Fallas (NU)`" o "bloques ladder de respaldo", esos bloques **ya no existen** (guía 01 sec. 0 y T1.2; guía 02 sec. 0.1). La prueba T1.2 ahora es solo mirar que OB1 no llame nada raro. **Falta probar en la mesa que todo siga funcionando tras la carga.**
2. **Proceso (HMI):** el 14-dic se rehízo la animación de la pantalla Proceso: 13 cajas por etapa y, en cada pistón (CW, CZ, CX), un tope gris retraído, un vástago naranja en el retorno y uno verde extendido. Compiló con 0 errores / 1 advertencia, **pero no está confirmado que ese HMI esté cargado en el panel**. Las guías 01 (T6.13–T6.15, sec. 0) y 02 (B4.1–B4.4) todavía describen la animación vieja ("solo por visibilidad").
3. **Ajustes, pasos por fila (guía 07, notas del 14-dic tarde):** filas 1–3 con −100/+100 y un campo de entrada para teclear; filas 4–5 con −500/−250/+250/+500. La guía 01 sec. 3.2 y la guía 04 (nota final) dicen ±250/±500 en todas. **Qué falta confirmar:** cuál de las dos versiones está realmente en el panel (se confirma mirando la pantalla, sec. 2.2).
4. **Negra en cíclico y conteo:** resueltos por el docente el 14-dic (guía 04 sec. 7 y guía 03). `14_LO_QUE_FALTA.md` y `08_ESTADO_Y_PRUEBAS_ACTUALES.md` (10 y 11-dic) los dan como abiertos: **vale la guía 04 (más reciente)**. Esas dos guías también piden decidir Ladder vs SCL: esa decisión no se resuelve en la mesa.
5. **Regla de negra en cíclico que consulta Ubuntu:** el brazo actúa con negro solo en modo NORMAL; en cíclico no retira nada (guía 04 sec. 7, punto 1). Coincide con el programa.

> Si el compañero de Ubuntu o el docente te dicen algo distinto, **gana lo más reciente**: anótalo con fecha y quién lo dijo.

---

## 1. Antes de empezar en el laboratorio

### 1.1 Lista corta (marcar cada ítem)

| # | Comprobación | ☐ Ok | Si no se cumple |
|---|---|---|---|
| 1 | **Roles asignados:** (a) opera el HMI, (b) observa TIA, (c) maneja Ubuntu, (d) tiene la mano junto a la **seta** (paro de emergencia). Si falta alguien, el de TIA también toma fotos | | No empezar con movimiento |
| 2 | **Docente presente** para toda prueba con movimiento y la emergencia | | Hacer solo las pruebas "sin movimiento" (sec. 2) |
| 3 | **Mesa despejada:** sin herramientas ni manos; cajas solo las de la prueba | | Despejar |
| 4 | **Cilindros retraídos, cintas detenidas, seta desenclavada, PASO = 0** | | Anotar qué se ve; no arrancar |
| 5 | **Sin forzados**, comprobado **con el docente** (ver 1.2) | | No mover nada; avisar |
| 6 | **Enlace Ubuntu–PLC:** `RB_Listo` = 1 (sec. 1.3) | | No pruebas con resultados reales |
| 7 | **Ajustes y Recetas con los valores finales** (sec. 1.4) | | Anotarlos antes de corregir |
| 8 | **Versión del proyecto guardado** identificada (sec. 1.5) | | Anotar la diferencia |
| 9 | **Contadores anotados:** NEGRAS __ BLANCAS __ RECIRC. __ | | — |
| 10 | Tabla de observación en línea lista (guía 04 sec. 3, 6ª viñeta) | | — |

**Qué hacer si una condición no se cumple:** deténganse, no sigan con la siguiente prueba, anoten qué vieron (hora, pantalla, etapa, salida) y avisen al docente.

**Solo observación (no hace falta arrancar la mesa):** puntos 4, 5, 6, 7, 8 y 9, y toda la sec. 2.

### 1.2 Comprobar que no hay forzados (observación con el docente)

1. En TIA, con PLC_1 en línea, abre la **tabla de forzado** ("Force table") de la carpeta *Watch and force tables*.
2. Mira la columna de forzado: no debe haber ninguna variable con valor forzado ni el aviso de "forzado activo".
3. Mira especialmente `Q4_CX` (%Q0.3) y `Q5_CZ` (%Q0.4).
4. Si hay alguno: **no lo quites tú**. Fotografía la tabla y pídele al docente que decida (guía 02 A4, "Limpieza").
5. Revisa también las tablas de modificación: `HMI_Marcha` y `HMI_Ciclico` **no** deben estar en TRUE (`14_LO_QUE_FALTA.md`, sec. C).

Foto/captura: `PF_00_forzados_forcetable.png` (tabla vacía, con fecha y hora visibles).

### 1.3 Enlace Ubuntu–PLC y robot (solo mirar)

1. En la tabla de observación en línea mira `DB_Robot.RB_Listo`.
2. Esperado: `RB_Listo` = 1 con el servidor de Ubuntu escuchando. **No reiniciar el servidor** (guía 01 sec. 1).
3. Pregunta al compañero: ¿el servidor manda resultados **simulados** o los saca de la **cámara**? ¿El brazo está habilitado para retirar? Anota la respuesta y la hora.

### 1.4 Valores finales (anotar antes de cualquier botón "Restaurar")

| Ajustes | Esperado | Antes (anotar) |
|---|---|---|
| P6 a lectura | 2000 ms | |
| P3 a cilindro CZ | 1000 ms | |
| P1 a punto de retiro | 4600 ms | |
| Límite sensor/zona | 25000 ms | |
| Espera máx. robot | 15000 ms | |

| Recetas | Esperado en NORMAL | Antes |
|---|---|---|
| CW / Empuje CZ / CX / RET | 1500 / 1500 / 1500 / 1000 ms | |

Fuente: guía 04 sec. 3 y guía 01 sec. 3.1 y 4.1. Si algún valor está en 0, **no poner la mesa en marcha** (guía 01, tras la tabla 1.1).

### 1.5 Versión guardada

1. Anota qué proyecto abriste (carpeta y nombre) y la fecha de **hoy** de la última carga al PLC y al HMI.
2. En el PLC cargado, abre `FB_Secuencia_SCL [FB3]` y confirma **versión 0.3** (guía 01 T1.7).
3. En el panel, mira Ajustes (sec. 2.2): sirve para saber si el HMI cargado es el nuevo.

---

## 2. Pruebas que puedes hacer sin tu compañero de Ubuntu (mesa parada)

Condición para toda la sección: mesa parada y despejada, seta desenclavada, `Etapa` = 0, sin MARCHA. Etiqueta MESA.

### 2.1 Navegación del HMI (guía 01 T2.1–T2.9)

| | |
|---|---|
| **Dónde** | Panel en Proceso. En TIA: nada |
| **Pasos** | 1) Toca Inicio y vuelve a Proceso. 2) Repite con Ajustes, Recetas, Alarmas, Curvas y Usuario. 3) Toca "?" (Ayuda) y vuelve. 4) Desde Ajustes entra a PRUEBAS y vuelve |
| **Debes ver** | Cada pantalla abre y regresa; fecha y hora cambian cada segundo; ningún objeto cortado ni encima de otro |
| **Si no coincide** | Anota pantalla y qué objeto falla. No cambies nada |
| **Captura** | Una foto por pantalla: `PF_21_hmi_<pantalla>.jpg` |
| Observado | ______ |
| ☐ Hecho ☐ Pendiente | |

### 2.2 Ajustes: ver qué versión está cargada y probar los botones (guía 01 sec. 3; guía 07)

| | |
|---|---|
| **Dónde** | Panel: Proceso → Ajustes. TIA: tabla en línea con `HMI.T_Lectura_ms`… `HMI.T_Robot_ms` y `DB_Ajustes.T_Lectura`… |
| **Pasos** | 1) Mira la pantalla: ¿filas 1–3 con −100/+100 y campo de entrada? ¿o cuatro botones por fila? Anota cuál. 2) **Anota los 5 valores antes de tocar nada.** 3) En **una fila**, pulsa un botón + una vez. 4) Mira que solo cambie esa fila. 5) Pulsa el botón − una vez para volver. 6) Repite con otra fila |
| **Debes ver** | El valor cambia solo en la fila pulsada, por el paso que dice el botón; no queda en 0 ni raro; el valor del panel = `HMI.T_xxx_ms` en TIA |
| **Si no coincide** | Anota fila, botón, valor antes y después. No sigas pulsando |
| **Captura** | Foto del panel (valor antes) y (valor después): `PF_22_ajustes_fila<n>_antes.jpg` / `_despues.jpg` |
| Observado | ______ |
| ☐ Hecho ☐ Pendiente | |

**Al terminar:** deja los valores otra vez en 2000 / 1000 / 4600 / 25000 / 15000 (con los botones o Restaurar) y fotografía el panel. No dejes tiempos cambiados.

### 2.3 Cadena panel → `HMI` [DB2] → `DB_Ajustes` → PT (guía 01 sec. 3.4)

Pendiente de la guía de Ubuntu: la cadena se comprobó hasta `DB_Ajustes`; **falta el PT del temporizador y las capturas**.

| | |
|---|---|
| **Dónde** | Panel en Ajustes. TIA: `HMI [DB2]`, `DB_Ajustes` y `FB_Principal_SCL_DB` (instancia de la secuencia) |
| **Pasos** | 1) Elige una fila (idealmente las cinco, una por una). 2) Pon +500 si la fila lo tiene (o +100 en las filas 1–3). 3) Anota los cuatro eslabones: panel, `HMI.T_xxx_ms`, `DB_Ajustes.T_xxx`, `PT` del temporizador. Ej.: 4600 ms = `T#4s_600ms` |
| **Debes ver** | Los cuatro valores significan lo mismo |
| **Si no coincide** | Si panel y `HMI` coinciden pero `DB_Ajustes` no: anota y **no corrijas** (hay `LIMIT` en `FB_Principal_SCL`). Si no encuentras el PT, anota "PT no localizado": solo `tVig` y `tRobot` aparecen nombrados en las guías |
| **Captura** | Cuatro capturas o una sola montada: `PF_23_cadena_fila<n>.png` |
| Observado | Panel __ · HMI __ · DB_Ajustes __ · PT __ |
| ☐ Hecho ☐ Pendiente | |

### 2.4 Recetas (guía 01 sec. 4)

| | |
|---|---|
| **Dónde** | Panel: Proceso → Recetas. TIA: `HMI.T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms` y `DB_Ajustes.T_CW`… |
| **Pasos** | 1) Anota los cuatro valores. 2) Pulsa + en CW y mira. 3) Pulsa − en CZ, CX y RET (una vez cada uno). 4) Pulsa **RECETA NORMAL** |
| **Debes ver** | Solo cambia la fila pulsada (±100). NORMAL deja 1500 / 1500 / 1500 / 1000. LENTA deja 2500 / 2500 / 2500 / 1500. Ajustes no cambia |
| **Si no coincide** | Anota fila y valor |
| **Captura** | `PF_24_recetas_NORMAL.jpg` (con los cuatro valores) |
| Observado | ______ |
| ☐ Hecho ☐ Pendiente | |

**Deja la receta en NORMAL** antes de los casos con caja.

### 2.5 Botones de la pantalla PRUEBAS, en reposo (guía 01 sec. 5, T5.1–T5.3)

| | |
|---|---|
| **Dónde** | Panel: Ajustes → PRUEBAS. TIA: `HMI.Prueba_Negro`, `Prueba_Blanco`, `Prueba_NoSeguro` |
| **Pasos** | 1) Mantén pulsado NEGRA y mira en TIA. 2) Suelta. 3) Repite con BLANCA y con NO SEGURO. 4) Mira el campo Resultado (`DB_Secuencia.Resultado`) |
| **Debes ver** | Cada `Prueba_*` = TRUE al mantener y FALSE al soltar. En reposo el Resultado puede seguir en 0 |
| **Si no coincide** | Si queda en TRUE al soltar: **hallazgo**, foto y anotar. No lo arregles |
| **Captura** | `PF_25_pruebas_<boton>_TRUE.png` (TIA con el tag en TRUE) |
| Observado | ______ |
| ☐ Hecho ☐ Pendiente | |

**Cuidado:** esta pantalla da resultados **SIMULADOS**. No la uses a la vez que Ubuntu manda resultados (`ubuntu/02`, sec. 5).

### 2.6 Rótulos de estado en reposo (guía 01 T2.10)

Anota qué rótulos se ven en reposo (EN MARCHA, EMERGENCIA, FALLA, PARO) y si se solapan. Captura: `PF_26_estado_reposo.jpg`.

---

## 3. Pruebas con cajas y movimiento

**Fuente:** guía 04 (14-dic) y guía 01 secs. 6 y 7. **Los 4 pasos de cada caso E1–E5 son los oficiales evaluados** (1 punto cada uno: Sí 1; Con ayuda 0,5; No 0). Las pruebas con "X" o "adicional" **no tienen puntuación**.

**Reglas para toda la sección:** docente presente, persona con la mano en la seta, una caja por prueba, cilindros retraídos, cintas paradas, `RB_Listo` = 1, receta NORMAL, panel en Proceso. **No ajustar tiempos durante la prueba** (baja el paso a 0,5 en la defensa; en el ensayo se pueden tocar, anotándolo).

**Tabla de observación en línea (para el que mira TIA):** `DB_Secuencia.Etapa`, `Resultado`, `DB_Robot.RB_Listo`, `RB_FueraDeZona`, `PLC_CajaEnLectura`, `PLC_ResultadoRecibido`, `Q1_MA`, `Q2_MB`, `Q3_MC`, `Q6_CW`, `Q5_CZ`, `Q4_CX`, `M_P1`…`M_P6`, `CntNegras`, `CntBlancas`, `CntRecirc`.

**Antes de cada caso anota:** NEGRAS __ BLANCAS __ RECIRC. __ · hora de inicio __:__ · **de dónde viene el resultado:** ☐ botón PRUEBAS (SIMULADO) ☐ Ubuntu (¿simulador o cámara? __) 

**Si falla un paso:** el docente coloca la caja en la posición del siguiente y se sigue (guía 04 sec. 1). Registra la falla con la **ficha de incidencia** (guía 01 sec. 8) sin suponer la causa: pantalla, etapa, qué hiciste, esperado, observado, archivo de foto/video.

### E1 – Caja negra en modo NORMAL (guía 04, E1)

| | |
|---|---|
| **Objetivo** | La mesa arranca, para la caja frente a CW, el robot la lee como negra y la retira |
| **Personas** | HMI · TIA · seta · Ubuntu si el resultado es real |
| **Estado inicial** | Caja **negra** en la entrada de la cinta 2; `Etapa` 0; modo NORMAL |
| **Origen del resultado** | ☐ SIMULADO (botón NEGRA) ☐ UBUNTU. **Retiro:** si el brazo está simulado, el retiro físico **NO está probado** |
| **HMI, paso a paso** | 1) Confirma Proceso. 2) Si es simulado: no pulses NEGRA todavía. 3) Pulsa MARCHA. 4) Cuando `PLC_CajaEnLectura` = 1 (etapa 20), mantén NEGRA. 5) Suéltala cuando `PLC_ResultadoRecibido` = 1 (guía 01 T5.8–T5.10) |
| **TIA debe mirar** | `Etapa` 10 → 11 → 20 → 21 → 30 → 0; `Q2_MB` pasa a 0 antes de que `PLC_CajaEnLectura` suba; `Resultado` = 1; `CntNegras` |
| **Físicamente** | MB gira, la caja para frente a CW, **CW no empuja**, el robot la retira (si está real), la mesa queda lista |
| **Anotar** | Contadores antes y después; si la caja siguió deslizando tras `Q2_MB` = 0 |
| **Foto/video** | Video de todo el recorrido; foto de `CntNegras` antes y después; foto del panel con LECT. |
| Observado | ______ |
| **Resultado** | ☐ Sí ☐ Con ayuda ☐ No |
| **No probado si el robot es simulado** | El retiro físico y la lectura real de color |

### E2 – Caja blanca en modo NORMAL (guía 04, E2)

| | |
|---|---|
| **Objetivo** | CW pasa la caja a la cinta 3 solo con el brazo fuera de zona; MC y MA giran juntas; P2 corta MC; P1 deja la caja junto a MA |
| **Personas** | HMI · TIA · seta |
| **Estado inicial** | Caja **blanca**; `Etapa` 0; NORMAL |
| **Origen** | ☐ SIMULADO (botón BLANCA) ☐ UBUNTU. `RB_FueraDeZona` debe ser 1 al empujar CW |
| **HMI** | MARCHA; mantener BLANCA en la etapa 20 y soltar al acuse |
| **TIA** | `Etapa` 31 → 32 → 60 → 61 → 62 → 0; `Q6_CW`; `Q3_MC` y `Q1_MA` juntos en 60; **P2 cambia en la etapa 60**; MC para y MA sigue; `T_Fin`; `CntBlancas` |
| **Físicamente** | CW sale y vuelve; la caja pasa a la cinta 3; MC para en P2; MA para con la caja junto a MA |
| **Anotar** | `CntBlancas` antes y después; si P2 cambió en la etapa 60 (☐ sí ☐ no); si CW empujó con `RB_FueraDeZona` = 0 (no debe) |
| **Foto/video** | Video completo; foto del `CntBlancas` antes y después; foto final de la caja junto a MA |
| Observado | ______ |
| **Resultado** | ☐ Sí ☐ Con ayuda ☐ No |

**Adicional E2-X (sin puntuación):** reinicio de la vigilancia P2 → P1 (guía 04, E2-X). Solo si hay traza. Si no, anotar "no registrable" y deducir solo de lo visible. Guardar la captura de `Sec.tVig.ET`.

### E3 – Lectura NO SEGURA, dos recirculaciones y tercera lectura válida (guía 04, E3)

| | |
|---|---|
| **Objetivo** | Dos lecturas no seguras mandan la caja por CZ de vuelta a la cinta 2; la tercera es válida |
| **Personas** | HMI · TIA · seta · Ubuntu (si el resultado es real) |
| **Estado inicial** | Caja en la entrada; `CntRecirc` antes: __ |
| **Origen** | ☐ SIMULADO (botón NO SEGURO en las dos primeras lecturas y NEGRA o BLANCA en la tercera) ☐ UBUNTU. **Con simulación solo se prueba el PLC, no la cámara** |
| **HMI** | MARCHA; en cada lectura (etapa 20) mantén NO SEGURO y suelta al acuse. **No pulses MARCHA otra vez** entre recirculaciones. En la tercera lectura da un resultado válido |
| **TIA** | `Etapa` 31 → 32 → 40 → 41 → 50 → 51 → 10 (dos veces); `Q3_MC`; P3; `T_CZ`; `Q5_CZ`; `CntRecirc` |
| **Físicamente** | CW la pasa a la cinta 3; MC la para frente a CZ; CZ la devuelve a la cinta 2 **entre P4 y P5**; MB arranca sola y se vuelve a leer |
| **Anotar** | Recirculación 1: ☐ ocurrió, contador __; Recirculación 2: ☐ ocurrió, contador __; tercera lectura: resultado __ |
| **Foto/video** | Video de las dos recirculaciones; foto de `CntRecirc` = antes + 2 |
| Observado | ______ |
| **Resultado** | ☐ Sí ☐ Con ayuda ☐ No |

### E4 – Caja blanca en modo CÍCLICO, dos vueltas y desactivación (guía 04, E4)

| | |
|---|---|
| **Objetivo** | En cíclico el robot no retira; CX devuelve la caja; al quitar el modo termina el ciclo y se detiene en el retiro |
| **Personas** | HMI · TIA · seta |
| **Estado inicial** | Caja **blanca**; selector en NORMAL; `Etapa` 0 |
| **Origen** | ☐ SIMULADO ☐ UBUNTU |
| **HMI** | 1) Pon CÍCLICO y pulsa MARCHA. 2) En cada lectura da BLANCA. 3) Cuando complete **dos vueltas**, quita CÍCLICO a mitad del recorrido |
| **TIA** | `HMI_Ciclico`; `PLC_ModoCiclico`; `Etapa` 70 → 71 → 72 → 10; `Q4_CX`; P6 en la etapa 10 de la segunda vuelta |
| **Físicamente** | CX empuja la caja al inicio de la cinta 2 y vuelve; la cinta 2 arranca sola; al desactivar, la caja termina y se detiene junto a MA **sin reinyectarse** |
| **Anotar** | Vuelta 1 ☐ completa; vuelta 2 ☐ completa; P6 detectó en la 2.ª vuelta ☐ sí ☐ no; **en qué etapa quitaste CÍCLICO** __ y qué hizo |
| **Foto/video** | Foto del chip de modo CÍCLICO; video de las dos vueltas y de la desactivación |
| Observado | ______ |
| **Resultado** | ☐ Sí ☐ Con ayuda ☐ No |

### E4-X – Caja negra en cíclico y desactivación (guía 04, E4-X). **ADICIONAL. Sin puntuación oficial.**

| | |
|---|---|
| **Qué pruebas** | X1: negra en cíclico, el robot **no la retira** y `CntNegras` sube +1 **en cada lectura**. X2: quitar CÍCLICO **antes** de pedir la lectura (etapas 10–11): el robot la retira. X3: quitar CÍCLICO **durante** la lectura (etapas 20–21): el programa mantiene el modo fijado en la 20 |
| **Anotar** | En qué etapa quitaste el modo y qué hizo la caja. Si el robot la retira pero el PLC la manda por CX: **hallazgo**, no corregir en la mesa |
| **Variables** | `PLC_ModoCiclico`, `Etapa`, `FB_Principal_SCL_DB.Sec.CicloGuardado` |
| **Foto/video** | Video + captura de esas tres variables |
| ⚠ | Si el brazo es simulado, X2 (el retiro) **no se puede dar por probado** |
| ☐ Conforme ☐ No conforme | |

### E5 – Emergencia (guía 04, E5; guía 01 T7.1)

| | |
|---|---|
| **Objetivo** | La seta detiene todo, avisa, no rearranca sola y permite reanudar tras reconocer y dar marcha |
| **Personas** | HMI · TIA (mira las seis salidas) · **persona en la seta** · docente |
| **Estado inicial** | Mesa en movimiento con una caja a medio camino |
| **Pasos** | 1) **Pulsa la seta.** 2) Mira que las seis salidas pasen a 0 a la vez. 3) Mira el aviso en el HMI y `PLC_Emergencia`. 4) **Desenclava** la seta sin pulsar nada más. 5) Confirma que **nada arranca solo**. 6) Retira la caja si quedó a medio camino. 7) Pulsa RECONOCER. 8) Pulsa MARCHA |
| **TIA** | `EmergenciaOK` = 0; `Q1_MA`, `Q2_MB`, `Q3_MC`, `Q6_CW`, `Q5_CZ`, `Q4_CX` = 0; `Etapa` 98; `PLC_Emergencia` = 1; luego `Etapa` 98 → 0 → 10; mensaje 1 (bit 8) |
| **Importante** | La **detención total** y el **no rearranque** no admiten "con ayuda" (guía 04, sec. 1) |
| **Foto/video** | Foto de la tabla con las seis salidas en 0 y `PLC_Emergencia` = 1; foto del panel en EMERGENCIA; video del desenclavado y de la reanudación |
| Observado | ______ |
| **Resultado** | ☐ Sí ☐ Con ayuda ☐ No |

**Adicional E5-X (sin puntuación):** seta con una falla pendiente (guía 04, E5-X). Hacer **después** de E5 y fuera del cronómetro: provocar una falla en 99, pulsar seta, desenclavar, RECONOCER (vuelve a 99), quitar la causa, RECONOCER otra vez, MARCHA. Provocar la falla requiere al docente.

**Seta cableada y cable cortado:** probar la seta física y, **solo con el docente**, el cable cortado (por ser NC debe detener igual) (guía 02, A4.1).

### Pruebas adicionales con el docente (guía 04 sec. 5; guía 01 sec. 7)

| Prueba | Cómo | Alarma esperada | ☐ Hecha ☐ Pendiente |
|---|---|---|---|
| Robot conectado que no responde | No enviar resultado y esperar 15 s | Mensaje 4 (bit 11) y etapa 99 | |
| Vigilancia de sensor vencida | Impedir que la caja llegue a un sensor; esperar 25 s (**con el docente**) | Mensaje 3 (bit 10) y etapa 99 | |
| Dos resultados a la vez | Negro y blanco juntos (con Ubuntu) | Sin alarma; recircula como no seguro | |
| PARO del panel (guía 01 T7.10) | Pulsar PARO en marcha | Emergencia y `PLC_Emergencia` = 1 | |
| Animación nueva de Proceso | Mirar las 13 cajas y los 3 pistones durante E1–E4 | Cada caja solo en su etapa; cada pistón con tope gris, naranja al volver y verde al extender | |

**Pistón que se queda extendido** (guía 01 sec. 6.2): anota pistón, etapa y salida; mira en línea si la salida baja. Si baja, el fallo es de la animación; si no baja, de la secuencia; si la salida está en 0 y no vuelve: válvula o aire, **avisa al docente**.

### Diferencias entre guías que afectan estas pruebas

- **Pasos de Ajustes:** ver sec. 0.3, punto 3.
- **Duración de E3 y conteo:** la guía 04 (14-dic) dice que cada lectura suma; la guía 01 (13-dic) lo daba como pendiente. Vale la 04.
- **Dibujo de los pistones:** guías 01 y 02 dicen "solo por visibilidad"; ver sec. 0.3, punto 2.

---

## 4. Pruebas con el compañero de Ubuntu

**Fuente:** `ubuntu/02` (B0 a B9) y `documentacion/11`. **Regla:** servidor primero; **no reiniciarlo ni cortar el enlace sin acordarlo antes con el compañero y el docente**; una caja por prueba; avisar antes de cada una.

### 4.1 Observar el enlace (B0 y B1)

1. El compañero arranca el servidor y confirma que escucha (puerto 2000).
2. Tú en TIA: `RB_Listo` = 1 y que los contadores de error del enlace (`cTxErr`, `cRxErr`) no suban.
3. Observar **15 minutos** sin caídas (criterio de `ubuntu/03`, C1 punto 5).
4. B1: con el compañero, que baje y suba `Listo`. Esperado: `RB_Listo` lo sigue y con `Listo` = 0 no hay MARCHA.
5. Captura: `PF_41_enlace_RBListo.png`; log de Ubuntu con fecha (lo guarda el compañero).

### 4.2 Pérdida y recuperación del enlace (B8; sexto caso del informe)

**Solo con el docente y el compañero de acuerdo.**

1. Mesa parada o con una caja; sin fallas.
2. El compañero **para el servidor unos 5 s** y lo vuelve a arrancar. **No reiniciar la máquina.**
3. Mira: `Falla_Enlace`, `DB_Alarmas.AlarmaComunicacion`, mensaje 2 (bit 9), `Etapa` 99 si estaba en marcha.
4. Al volver el servidor: RECONOCER con `RB_Listo` = 1 y MARCHA nueva.
5. Captura: alarma en el panel, `DB_Alarmas`, y `RB_Listo` cayendo y volviendo. Anota las horas.

### 4.3 Antes de probar la cámara real (lo confirma el compañero, por escrito)

☐ La cámara está conectada y el servidor la lee.
☐ Ve la caja en la posición de lectura (frente a CW).
☐ Distingue negro / blanco / no seguro y manda un solo bit de resultado.
☐ Dos bits a la vez = "no seguro".
☐ El brazo está habilitado para retirar. Si no, se anota **"brazo no disponible"**.

Si alguna casilla queda vacía: las pruebas se hacen como **SIMULADO** y así se registran.

### 4.4 Caja blanca y negra con imágenes reales

1. Una caja **blanca** en la posición de lectura. El compañero muestra la **imagen de la cámara** y la clasificación.
2. Tú comparas: resultado de Ubuntu = `RB_ResBlanco` en `DB_Robot` = `Resultado` = 2 en el PLC = LECT. en el HMI.
3. Repite con una **negra** (`RB_ResNegro`, `Resultado` = 1).
4. Si una de las tres no coincide: anota cuál y a qué hora, y no corrijas.

**Qué señales comparar entre Ubuntu, PLC y HMI:** el resultado enviado y su hora; `PLC_CajaEnLectura`; `PLC_ResultadoRecibido` y cuánto tardó después del resultado; `PLC_ModoCiclico`; `PLC_Emergencia`; `RB_Listo`; el valor de LECT. en el panel.

### 4.5 Retiro físico del brazo

1. Con docente, mesa despejada y persona en la seta. Una caja negra, modo NORMAL.
2. El compañero confirma que el brazo está habilitado.
3. Mira `Etapa` 20 → 21 → 30 → 0, `RB_RetiroCompleto` y `RB_FueraDeZona`, y que CW no empuje.
4. Graba el movimiento del brazo y la caja saliendo de la mesa.
5. **Si el brazo o la cámara aún no están disponibles:** anota "no disponible / simulado", la hora y quién lo dijo. **No** lo des por probado.

### 4.6 Emergencia, robot sin respuesta (B7, B9)

- **B7:** al pulsar la seta, el compañero confirma que le llega `Emergencia` = 1 y que el brazo se detiene (el PLC no puede parar el brazo; la seguridad real es la seta cableada).
- **B9:** el compañero **no envía resultado**; a los 15 s debe aparecer el mensaje 4 y la etapa 99.

---

## 5. Lista de evidencias

**Qué es obligatorio y qué es recomendado:** la rúbrica pide, en el informe, **fotos de componentes (D2.1), capturas explicadas del HMI (D3.4), el video de la demostración (D3.5) y los 6 casos con esperado / observado / conformidad (D4)** (guía 02 secs. D2–D4). Todo lo demás de esta lista es **evidencia recomendada**: sirve de respaldo, pero la rúbrica no la exige archivo por archivo.

Convención de nombres: `PF_<número>_<descripción>.<ext>`. Cada captura debe mostrar **fecha y hora**.

| ☐ | Archivo sugerido | Prueba | Tipo | Qué debe verse | En movimiento | Ubuntu / cámara / brazo |
|---|---|---|---|---|---|---|
| ☐ | `PF_00_forzados_forcetable.png` | Sec. 1.2 | Captura | Force table sin forzados | No | No |
| ☐ | `PF_01_version_FB3_v03.png` | Sec. 1.5 | Captura | `FB_Secuencia_SCL` versión 0.3 | No | No |
| ☐ | `PF_21_hmi_<pantalla>.jpg` | 2.1 | Foto ×9 | Cada pantalla sin solapes | No | No |
| ☐ | `PF_22_ajustes_fila<n>_antes/despues.jpg` | 2.2 | Foto | Valor antes y después | No | No |
| ☐ | `PF_23_cadena_fila<n>.png` | 2.3 | Captura | Panel, `HMI.T_xxx_ms`, `DB_Ajustes.T_xxx` y PT | No | No |
| ☐ | `PF_24_recetas_NORMAL.jpg` | 2.4 | Foto | 1500/1500/1500/1000 | No | No |
| ☐ | `PF_25_pruebas_<boton>_TRUE.png` | 2.5 | Captura ×3 | `Prueba_*` = TRUE al mantener | No | No |
| ☐ | `PF_E1_negra_video.mp4` | E1 | Video | Marcha, parada frente a CW, lectura, retiro | Sí | Retiro real: brazo |
| ☐ | `PF_E1_negras_antes_despues.jpg` | E1 | Foto ×2 | `CntNegras` antes y después | No | No |
| ☐ | `PF_E2_blanca_video.mp4` | E2 | Video | Recorrido de la caja blanca (CW, P2, P1 y parada) | Sí | No |
| ☐ | `PF_E2_blancas_antes_despues.jpg` | E2 | Foto ×2 | `CntBlancas` antes y después | No | No |
| ☐ | `PF_E3_recirculacion_video.mp4` | E3 | Video | Dos recirculaciones por CZ y tercera lectura | Sí | No (con simulación) |
| ☐ | `PF_E3_recirc_contador.jpg` | E3 | Foto | `CntRecirc` = antes + 2 | No | No |
| ☐ | `PF_E4_chip_ciclico.jpg` | E4 | Foto | Chip de modo CÍCLICO | No | No |
| ☐ | `PF_E4_dos_vueltas_video.mp4` | E4 | Video | Dos vueltas con CX y la desactivación | Sí | No |
| ☐ | `PF_E4X_negra_ciclico_video.mp4` | E4-X | Video | Negra en cíclico (adicional) | Sí | Brazo si X2 |
| ☐ | `PF_E5_seis_salidas_PLCEmerg.png` | E5 | Captura | Seis `Q` en 0, `EmergenciaOK` = 0, `PLC_Emergencia` = 1 | Sí (momento de la seta) | Ubuntu: `Emergencia` = 1 |
| ☐ | `PF_E5_panel_emergencia.jpg` | E5 | Foto | Rótulo EMERGENCIA y mensaje 1 | Sí | No |
| ☐ | `PF_E5_desenclavado_video.mp4` | E5 | Video | No rearranca; RECONOCER y MARCHA | Sí | No |
| ☐ | `PF_61_RBListo_caida_recuperacion.png` | 4.2 | Captura | `RB_Listo` cae y vuelve; alarma 2 | Opcional | Ubuntu |
| ☐ | `PF_61_alarma_comunicacion.jpg` | 4.2 | Foto | Mensaje 2 en el panel | Opcional | Ubuntu |
| ☐ | `PF_62_camara_imagen_blanca/negra.png` | 4.4 | Captura | Imagen de la cámara, clasificación y valor recibido | No | **Cámara real** |
| ☐ | `PF_62_resultado_recibido_PLC.png` | 4.4 | Captura | `RB_ResBlanco`/`RB_ResNegro` y `Resultado` | No | Ubuntu |
| ☐ | `PF_63_retiro_negra_video.mp4` | 4.5 | Video | El brazo retira la negra | Sí | **Brazo real** |
| ☐ | `PF_64_log_ubuntu_15min.txt` | 4.1 | Archivo | Log de 15 min sin caídas, con fecha | Opcional | Ubuntu |
| ☐ | `PF_65_incidencias.xlsx` o foto | Todas | Hoja | Fichas de incidencia llenas | — | — |

### Qué evidencias antiguas se pueden reutilizar

| Evidencia antigua | Sirve si… | No sirve si… |
|---|---|---|
| Capturas de Ajustes/Recetas del 14-dic | Muestran fecha/hora y la pantalla nueva | No se ve la fecha, o son de la pantalla vieja |
| Capturas de la cadena hasta `DB_Ajustes` | Se ven `HMI.T_xxx_ms` y `DB_Ajustes.T_xxx` con valores | Falta el PT: la cadena **no está completa** |
| Videos de E1/E2 con resultado simulado | Dicen en la nota que el resultado fue **SIMULADO** | Se presentan como lectura real o retiro físico |
| Fotos de NO SEGURO / CÍCLICO / emergencia reportadas | Tienen contador antes y después, etapa y seis salidas | Falta cualquiera de esos datos |
| Capturas del PLC antes de la limpieza del 15-dic | Se usan como evidencia de lo que se probó **antes** | Se presentan como estado final del PLC |

---

## 6. Orden recomendado para el día

1. **Reposo (sin movimiento, unos 30 min):** sec. 1 completa (forzados con el docente, versión, valores) y sec. 2 completa. Aquí también se confirma si el HMI nuevo está en el panel.
2. **Cajas con resultado disponible (SIMULADO):** E1 → E2 → E3 → E4 → E4-X, con el docente y la seta. Un caso a la vez, anotando contadores.
3. **Ubuntu (sin cámara aún):** 4.1 (enlace 15 min) y 4.2 (pérdida y recuperación) **antes** de la emergencia, para tener el enlace estable.
4. **Cámara y brazo con Ubuntu:** 4.3 → 4.4 → 4.5. Solo si el compañero confirma cada casilla.
5. **Emergencia (E5 y E5-X)** y B9: al final, porque dejan la mesa en 98/99 y piden rearmar. La guía 04 también pone E5 al final.
6. **Ensayo general:** E1 a E5 seguidos y cronometrados a 20 min, **dos veces** (guía 04 sec. 6), con un ensayo grabado completo para el informe.

**Cuándo cambiar el orden:** si el docente solo puede estar un rato, empieza por E5 y la pérdida de comunicación (son las que necesitan al docente), y deja lo demás para después. Si el forzado no se puede descartar o `RB_Listo` no sube, **no pases al paso 2**.

---

## 7. Hoja rápida para la mesa

| Prueba | Quién debe estar | Qué hago | Qué observo | Foto o video | Resultado |
|---|---|---|---|---|---|
| Forzados | TIA + docente | Abrir la Force table | Ningún forzado (CX, CZ incluidos) | Captura | ☐ |
| Versión | TIA | FB3 versión 0.3; mirar Ajustes | v0.3; pantalla nueva o vieja | Captura | ☐ |
| Ajustes | HMI + TIA | +/− en una fila; valores antes/después | Solo cambia esa fila; panel = `HMI` = `DB_Ajustes` = PT | Fotos antes/después | ☐ |
| Recetas | HMI + TIA | +/−; NORMAL | 1500/1500/1500/1000 | Foto | ☐ |
| Pruebas | HMI + TIA | Mantener NEGRA/BLANCA/NO SEGURO | `Prueba_*` TRUE/FALSE | Captura | ☐ |
| E1 negra | HMI + TIA + seta + docente | MARCHA; NEGRA en etapa 20 | Etapa 10→11→20→21→30→0; negras +1 | Video + contador | ☐ |
| E2 blanca | idem | MARCHA; BLANCA | CW, MC+MA, P2, P1; blancas +1 | Video + contador | ☐ |
| E3 no seguro | idem | NO SEGURO ×2, luego válido | Recircula ×2 por CZ; RECIRC +2 | Video + contador | ☐ |
| E4 cíclico | idem | CÍCLICO + MARCHA; quitar a mitad | Dos vueltas con CX; termina junto a MA | Chip + video | ☐ |
| E4-X (extra) | idem | Negra en cíclico; quitar el modo | Ver guía 04 | Video | ☐ |
| E5 emergencia | HMI + TIA + seta + docente | Seta; desenclavar; RECONOCER; MARCHA | Seis salidas en 0; no rearranca | Captura + video | ☐ |
| Enlace | Ubuntu + TIA | Observar 15 min | `RB_Listo` = 1; sin caídas | Captura + log | ☐ |
| Pérdida de enlace | Ubuntu + TIA + docente | Parar el servidor ~5 s | Mensaje 2, etapa 99 | Captura + foto | ☐ |
| Cámara real | Ubuntu + TIA | Blanca y negra con imagen real | Imagen = `RB_Res*` = `Resultado` = LECT. | Captura | ☐ |
| Retiro físico | Ubuntu + TIA + docente | Negra en NORMAL | Etapa 30 → 0; robot retira | Video | ☐ |

---

## Apéndice: qué no hace esta guía

- No modifica el PLC, el HMI, Ubuntu ni Git.
- No da por completada ninguna prueba que solo fue simulada, reportada o configurada.
- No sustituye las fichas de las guías 01, 02 y 04: las resume para usarlas junto a la mesa. Si hay diferencia, vale la guía más reciente y lo que diga el docente.

**Fuentes usadas:** `guias_laboratorio/01_FASE3_PRUEBAS_HMI_EN_LA_MESA.md`, `02_FASE4_REVISION_RUBRICA_PLC_Y_HMI.md`, `04_CASOS_E1_A_E5_Y_PRUEBAS_EXTRA.md`, `07_HALLAZGO_AJUSTES_HMI_TAGS_NUEVOS.md`, `ubuntu/02_ROBOT_ABB_Y_PRUEBAS_B0_B9.md`, `ubuntu/03_RUBRICA_EVIDENCIAS_Y_DEFENSA.md`, `documentacion/11_PLAN_PRUEBAS_BRAZO_UBUNTU.md`, `documentacion/14_LO_QUE_FALTA.md` y `documentacion/08_ESTADO_Y_PRUEBAS_ACTUALES.md`. Los cambios del 15-dic (limpieza del PLC) y del 14-dic (animación de Proceso) salen de esta sesión de trabajo y todavía **no están reflejados en esas guías**.
