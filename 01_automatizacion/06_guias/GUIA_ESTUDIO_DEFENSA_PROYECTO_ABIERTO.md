# Guía de estudio y defensa — Clasificación de cajas (proyecto abierto en TIA Portal)

Fecha de la revisión: 16-dic-2026. Solo se **observó**; no se modificó, renombró, descargó ni forzó nada.

## 0. Cómo leer esta guía

**Alcance:** esto es una **revisión parcial del proyecto abierto en TIA, complementada con archivos `.scl` exportados**. No es una lectura línea por línea de todo. Que el export y el bloque tengan igual cantidad de líneas no prueba que el contenido sea idéntico.

Cada afirmación lleva una etiqueta:

- **[VISTO]** lo vi en tu pantalla de TIA Portal en esta revisión.
- **[EXPORT]** lo leí en un archivo `.scl` exportado (`03_Informe\LaTeX\fig\`) y comprobé que el bloque abierto en TIA tiene el mismo número de líneas y las mismas líneas que miré. No lo leí línea por línea en pantalla.
- **[DEDUCIDO]** lo concluyo leyendo la lógica; no lo vi ejecutarse.
- **[MESA]** lo dijiste tú o lo dice el informe sobre pruebas físicas. No tengo foto ni video, solo tu palabra y el informe.
- **[NO COMPROBADO]** no lo pude abrir, leer o verificar.

Regla de oro del PLC: **valor inicial (Start value) no es valor online (Monitor value)**. En esta revisión no estuve online, así que todo valor numérico de un DB es un valor inicial.

---

## 1. Qué proyecto es

**[VISTO]**
- Nombre: `Clasificacion_Cajas_TCP_FINALV2-H_20261215_1027`.
- Ruta: `C:\Users\Susann\Downloads\V3_FINAL\`.
- PLC_1: CPU 1212C AC/DC/Rly (S7-1200).
- HMI_1: KTP400 Basic PN.
- Hay un dispositivo "Ungrouped devices" sin revisar.

**Carpetas de bloques [VISTO]:**

| Carpeta | Contenido |
|---|---|
| (sin carpeta) | `Main [OB1]` |
| 01_Entradas_y_Seguridad | FC_Entradas [FC1], FC_Seguridad [FC2] |
| 02_Secuencia | FB_Principal_SCL [FB4], FB_Secuencia [FB1], FB_Secuencia_SCL [FB3] |
| 03_Cintas_y_Cilindros | FC_Cilindros_SCL [FC16], FC_Cintas_SCL [FC17] |
| 04_Salidas | FC_Habilitar_Salida [FC3], FC_Salidas [FC7] |
| 05_Comunicacion | FC_Enlace_PC [FC18], FB_Comm_PC [FB5] |
| 06_Alarmas_y_HMI | FC_Alarmas [FC6], FC_HMI_Alarmas [FC13], FC_HMI_Animaciones [FC14] |
| 07_Diagnostico | FC_Diagnostico_Sensores [FC19] |
| 08_Datos | DB_Ajustes [DB1], DB_Alarmas [DB15], DB_Comm_PC [DB17], DB_Diagnostico [DB18], DB_Robot [DB3], DB_Secuencia [DB14], FB_Principal_SCL_DB [DB16], HMI [DB2] |

Las carpetas son solo orden visual. No cambian cómo corre el programa.

---

## 2. Fundamentos (desde cero)

**PLC (controlador lógico programable):** computadora industrial que repite sin parar un ciclo de tres pasos.
1. Lee las entradas físicas (sensores, pulsadores, seta) y las copia a una memoria llamada *imagen de proceso*.
2. Ejecuta el programa (aquí, OB1) usando esa imagen.
3. Escribe las salidas físicas (motores, válvulas).

Una vuelta completa es un **scan**. En tu mesa el scan dura milisegundos.

**HMI (interfaz hombre-máquina):** la pantalla táctil KTP400. No ejecuta la lógica. Lee y escribe variables del PLC por la red (aquí, símbolos del PLC con *symbolic access*) y las muestra.

**Direcciones [VISTO]:**
- `%I0.5`: entrada física, byte 0, bit 5 (sensor P6).
- `%Q0.2`: salida física, byte 0, bit 2 (motor MB).
- `%M100.5`: marca (memoria interna), byte 100, bit 5.
- `%DB2.DBX0.0`: bit 0 del byte 0 del DB 2.

Un **bit** vale 0 o 1. Un **byte** son 8 bits. Una **palabra (Word)** son 16 bits.

**Aviso importante:** que TIA muestre `%I0.5` encima de `"I6_P6"` **no significa** que el programa use direccionamiento absoluto. TIA muestra la dirección como ayuda. El programa usa el **nombre simbólico** y la dirección sale de la tabla de variables.

**Tipos de bloque:**

| Bloque | Qué es | Memoria propia | Ejemplo en tu proyecto |
|---|---|---|---|
| **OB** | Bloque de organización: lo llama el sistema operativo del PLC. OB1 se ejecuta en cada scan. | No | Main [OB1] |
| **FC** | Función: calcula con lo que recibe y lo que lee. Al terminar olvida sus variables locales. | No | FC_Entradas, FC_Seguridad, FC_Salidas |
| **FB** | Bloque de función: tiene memoria (sección Static) y necesita un **DB de instancia**. | Sí | FB_Principal_SCL, FB_Secuencia_SCL, FB_Comm_PC |
| **DB** | Bloque de datos: solo guarda datos. | (es memoria) | HMI, DB_Ajustes, DB_Robot |

**Tipos de DB:**
- **DB global:** lo ve todo el programa. Ej.: `DB_Robot`, `HMI`, `DB_Ajustes`.
- **DB de instancia:** es la memoria de un FB. Ej.: `FB_Principal_SCL_DB [DB16]`.
- **Multiinstancia:** un FB dentro de otro FB, sin DB propio; su memoria vive en el DB del FB padre. Ej.: en `FB_Principal_SCL`, la variable `Sec : "FB_Secuencia_SCL"` [VISTO en la interfaz Static]. La secuencia no tiene un DB aparte: su memoria está dentro de `FB_Principal_SCL_DB`.

**Variables locales y globales:**
- Local (en la interfaz del bloque): en SCL se escribe con `#`, p. ej. `#Etapa`.
- Global (tabla de variables o DB): en SCL va entre comillas, p. ej. `"M_P1"` o `"DB_Robot".RB_Listo`.

**Interfaz de un bloque** (la tabla de arriba):

| Sección | Significado |
|---|---|
| Input | datos que el bloque solo lee |
| Output | datos que el bloque calcula y devuelve |
| InOut | datos que lee y modifica; vuelven modificados |
| Temp | variables de paso; se pierden al terminar el bloque |
| Static | variables con memoria entre scans (solo FB) |
| Constant | valores fijos |
| Return | valor de retorno; en tu proyecto, `Void` (nada) |

Columnas: **Name** (nombre), **Data type** (tipo), **Default/Start value** (valor inicial), **Comment**.

**Tipos de datos:**
- `Bool`: 1 bit.
- `Int`: entero de 16 bits (−32768 a 32767).
- `DInt`: entero de 32 bits.
- `Word`: 16 bits sin signo.
- `Time`: duración (p. ej. `T#2s`).
- `USInt`: entero de 8 bits sin signo.
- `UInt`: entero de 16 bits sin signo.
- `Byte`: 8 bits.
- `HW_ANY`: identificador de un puerto de hardware.

**Etapa:** un paso de la secuencia (número guardado en `Etapa`). **Flanco:** el instante en que una señal pasa de 0 a 1 (flanco de subida). En SCL se detecta con `R_TRIG`. **Temporizador TON:** cuenta tiempo mientras `IN` vale 1; cuando llega a `PT` pone `Q` en 1. Si `IN` cae a 0, se reinicia.

---

## 3. FC_Entradas [FC1] — red por red

**Para qué existe:** copia las entradas físicas a marcas internas (`M_*`). El resto del programa solo usa esas marcas. Así hay un solo lugar donde se toca el hardware de entrada.

**Interfaz [VISTO]:** Input, Output, InOut, Temp y Constant vacíos. Return: `FC_Entradas : Void`. Está vacía porque el FC no recibe parámetros: lee y escribe **variables globales** directamente (se ve en las redes). Se comprueba abriendo las redes: cada nombre entre comillas es global.

**Quién lo llama:** `Main [OB1]`, red 1 [VISTO]. **Cuándo:** en cada scan, lo primero.

| Red | Qué lee | Qué escribe | Notas |
|---|---|---|---|
| 1 | `%I0.0` "I1_P1" | `%M100.0` "M_P1" | Sensor P1 (cinta 1, lado CX) |
| 2 | `%I0.1` "I2_P2" | `%M100.1` "M_P2" | P2 (cinta 1, junto a CZ) |
| 3 | `%I0.2` "I3_P3" | `%M100.2` "M_P3" | P3 (cinta 3) |
| 4 | `%I0.3` "I4_P4" | `%M100.3` "M_P4" | P4 (cinta 2, entrada) |
| 5 | `%I0.4` "I5_P5" | `%M100.4` "M_P5" | [VISTO, 16-dic, segunda pasada] |
| 6 | `%I0.5` "I6_P6" | `%M100.5` "M_P6" | P6 (lectura) |
| 7 | `%I0.7` "I8_Emergencia" | `%M100.6` "M_Emergencia_OK" | Contacto normalmente abierto **sin invertir**: 1 = seta sana, 0 = pulsada o cable cortado |
| 8 | `%I0.6` "I7_Marcha" **OR** `%DB2.DBX0.0` "HMI".HMI_Marcha | `%M100.7` "M_Marcha" | Marcha física o marcha del panel |
| 9 | (vacía) | | Título "Reservada: sin lógica" |

Cada red es un contacto en serie con una bobina, salvo la red 8, que tiene dos contactos en paralelo (OR).

**Qué pasa con 0 y 1:**
- Sensor en 1 → su marca `M_Pn` en 1; en 0 → marca en 0.
- Emergencia: entrada I0.7 en 1 → `M_Emergencia_OK` = 1 (sana). Con la seta pulsada o el cable cortado, la entrada vale 0 → `M_Emergencia_OK` = 0. No hay inversión; la lógica **sigue la lógica positiva del contacto NC**.
- Marcha: se activa si el pulsador físico **o** el botón MARCHA del HMI valen 1. Es un **nivel**, no un pulso. El pulso lo extrae después `R_TRIG` en la secuencia.

**Por qué marcas internas:** (1) un único punto de cambio si se cambia una dirección; (2) el HMI y el programa ven el mismo estado; (3) en PLCSIM se puede forzar la marca sin tocar el hardware.

**Ejemplo con una caja:** la caja llega a P6 → `%I0.5` = 1 → `M_P6` = 1 en esa red → `FB_Secuencia_SCL` (más adelante, en el mismo scan) ve `P6 := "M_P6"` y detecta el flanco.

**Observaciones [VISTO]:**
- El campo "Block title" del bloque aparece vacío (`.....`).
- Los comentarios de red de las redes 1 a 6 dicen todos "Red 1 Sensor Pn" (texto repetido por copia). Los títulos de red sí son correctos.
- La red 9 es una red vacía a propósito.

**Qué decirle al docente:** "FC_Entradas centraliza la lectura de entradas físicas y las deja en marcas M_*. La seta es NC y no se invierte: un cable cortado se ve como emergencia." **Qué mostrarle en TIA:** red 7 y red 8.

---

## 4. Main [OB1] — red por red, en orden de ejecución [VISTO]

Título del bloque: "Main Program Sweep (Cycle)" (el predeterminado). Tiene **10 redes**. Las redes 8 y 10 están vacías.

| Red | Qué contiene | Datos que entran | Datos que salen |
|---|---|---|---|
| 1 | `FC_Entradas` | (ninguno) | marcas M_P1..M_P6, M_Emergencia_OK, M_Marcha |
| 2 | `FC_Seguridad` | M_Emergencia_OK, M_Marcha, HMI | `#EmergenciaOK`, `#Marcha_Cmd`, `#Reconocer_Cmd` (variables del OB1) |
| 3 | Bloque SCL con dos llamadas: `"FC_Enlace_PC"();` y `"FB_Principal_SCL_DB"(...)` | los tres `#...` anteriores | `#Falla_Vigilancia`, `#Falla_Robot`, `#Falla_Enlace` |
| 4 | `FC_Alarmas` | Etapa, las tres fallas, Reconocer, EmergenciaOK, RB_Listo | AlarmaEmergencia, AlarmaActiva, InOut a DB_Alarmas |
| 5 | `FC_Salidas` | `#EmergenciaOK` | salidas físicas `%Q0.0..0.5` |
| 6 | `FC_HMI_Alarmas` | DB_Alarmas | `"HMI".Alarms` (bits 8 a 11) |
| 7 | `FC_HMI_Animaciones` | salidas y marcas | `"HMI".Trend_MA, Trend_MB, Trend_P6` |
| 8 | vacía | | (era `FC_HMI_Tiempos`; la comentan como retirada) |
| 9 | `FC_Diagnostico_Sensores` | M_P4, M_P2, M_P6... [ver sección 14] | `DB_Diagnostico` |
| 10 | vacía | | |

**Por qué este orden [DEDUCIDO + comentarios de las redes]:**
1. Primero se leen las entradas (red 1) y se calcula la seguridad (red 2).
2. Luego se actualiza el enlace con la PC y se ejecuta la secuencia (red 3). `FC_Enlace_PC` va **antes** de la secuencia: lee lo que llegó de Ubuntu y envía lo publicado en el scan anterior (lo dice el comentario de la red 3).
3. Las alarmas (red 4) van después de la secuencia porque usan sus fallas del mismo scan.
4. Las salidas (red 5) van casi al final, ya con los enclavamientos aplicados.
5. HMI y diagnóstico son solo lectura de estado.

**Si se cambiara el orden:**
- Salidas antes de la secuencia: los motores y válvulas reaccionarían un scan tarde.
- Enlace después de la secuencia: la secuencia leería datos de Ubuntu del scan anterior (un scan de retraso). Con scans de milisegundos casi no se nota, pero el comentario deja claro que el orden es intencional.

**Llamadas directas contra llamadas anidadas [VISTO/EXPORT]:**
- Directas desde OB1: FC_Entradas, FC_Seguridad, FC_Enlace_PC, FB_Principal_SCL (con su DB16), FC_Alarmas, FC_Salidas, FC_HMI_Alarmas, FC_HMI_Animaciones, FC_Diagnostico_Sensores.
- Dentro de `FB_Principal_SCL`: `#Sec` (FB_Secuencia_SCL como multiinstancia), `FC_Cintas_SCL`, `FC_Cilindros_SCL`.
- Dentro de `FC_Salidas`: `FC_Habilitar_Salida`, seis veces.
- Dentro de `FC_Enlace_PC`: `"DB_Comm_PC"(...)`, que es la instancia de `FB_Comm_PC`.

**Bloques que existen pero no se llaman [VISTO en *Cross-references* de FB_Secuencia: solo aparece su DB de instancia `DB_Secuencia` con Type=Instance; no vi ningún lugar de llamada, ni en Main]:** `FB_Secuencia [FB1]` (secuencia en KOP de una versión anterior). Su propio título lo dice: "Secuencia Ladder de una versión anterior... El ciclo actual se ejecuta en FB_Secuencia_SCL". No aparece en OB1 ni en `FB_Principal_SCL`. El DB `DB_Secuencia [DB14]` es el DB de instancia de FB1, y hoy se usa solo como almacén de `Etapa`, `Resultado`, `CntNegras`, `CntBlancas` y `CntRecirc`.

---

## 5. FC_Seguridad [FC2] [VISTO]

Interfaz: Output `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd` (los vi en la llamada de OB1; la tabla de interfaz de FC_Seguridad **no** la abrí).

| Red | Lógica | Significado |
|---|---|---|
| 1 | `M_Emergencia_OK` en serie con `NOT "HMI".HMI_ParoSim` → `#EmergenciaOK` | Emergencia sana = seta sana **Y** no se pulsó PARO en el panel |
| 2 | `M_Marcha` → `#Marcha_Cmd` | La orden de marcha (nivel) |
| 3 | `"HMI".HMI_Reconocer` (`%DB2.DBX0.2`) → `#Reconocer_Cmd` | La orden de reconocer |

**NC explicado:** una seta NC (normalmente cerrada) conduce cuando no está pulsada. Entonces la entrada del PLC recibe 24 V = 1. Al pulsarla, o si se corta el cable, la entrada cae a 0. Por eso "0 = emergencia".

**Qué pasa con 0 y 1:**
- `EmergenciaOK = 1`: se permite operar.
- `EmergenciaOK = 0`: `FB_Secuencia_SCL` va a etapa 98, `FC_Habilitar_Salida` corta las 6 salidas, `FC_Alarmas` activa la alarma de emergencia.

**Cómo se evita el rearranque automático [EXPORT/DEDUCIDO]:**
1. `Marcha_Cmd` es un nivel, pero la etapa 0 arranca solo con el **flanco** (`rMarcha.Q`).
2. Para salir de la etapa 98 hace falta `EmergenciaOK` **y** el flanco de RECONOCER (`rReconocer.Q`). Va a reposo (etapa 0), no a marcha.
3. Desde la etapa 0 se necesita un flanco nuevo de marcha.

**Qué está implementado por software [VISTO]:** todo lo anterior. **Qué está confirmado físicamente [MESA]:** tú dijiste que la seta física detiene todo, que las 6 salidas quedan en 0, que aparece EMERGENCIA, y que reconocer permite marchar sin rearranque. **No comprobado:** el cable cortado de la seta (en la mesa).

**Límite honesto:** esta es una **parada por programa**. No encontré evidencia de un circuito de seguridad cableado ni de un corte físico de potencia. No afirmes en la defensa que sea una función de seguridad certificada; el enunciado (7.1) incluso dice que el docente decide si se agrega corte cableado.

**Qué mostrarle al docente:** red 1 de `FC_Seguridad` y red 7 de `FC_Entradas`.

---

## 6. FB_Principal_SCL [FB4] (SCL, 93 líneas de código en pantalla) [VISTO + EXPORT]

**Para qué existe:** coordina un ciclo de secuencia.
1. Convierte los tiempos del HMI a `Time` con límites.
2. Llama a la secuencia.
3. Pasa sus órdenes por los enclavamientos.
4. Publica señales al robot y el estado al HMI.

**Interfaz [VISTO]:**
- Input: `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd`.
- Output: `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`.
- InOut: vacío.
- Static: `Sec : "FB_Secuencia_SCL"` (multiinstancia).
- Temp [EXPORT]: `Mando_MA/MB/MC/CW/CZ/CX`, `RechazoCintas`, `RechazoCilindros`.
- DB de instancia: `FB_Principal_SCL_DB [DB16]`.

**Código explicado (numeración de secciones del propio código):**

**Sección 0 — tiempos de posicionamiento y vigilancia.** Ejemplo:
```
"DB_Ajustes".T_Lectura := DINT_TO_TIME(LIMIT(MN := 200, IN := "HMI".T_Lectura_ms, MX := 30000));
```
- `"HMI".T_Lectura_ms`: DInt en milisegundos escrito por el HMI (`%DB2`, offset 10.0).
- `LIMIT(MN, IN, MX)`: si IN < 200 devuelve 200; si IN > 30000 devuelve 30000; si no, IN. Protege contra un valor absurdo escrito desde el panel.
- `DINT_TO_TIME`: convierte un número de milisegundos a tipo `Time`.
- Resultado: va a `"DB_Ajustes".T_Lectura`, que luego entra al `PT` de un temporizador.
- Si el HMI escribiera 5 (5 ms), el PLC usaría 200 ms.

Límites [EXPORT]: T_Lectura, T_CZ, T_Fin: 200–30000 ms. T_Vigilancia y T_Robot: 1000–120000 ms. T_CW, T_CZ_empuje, T_CX, T_Retorno: 200–10000 ms.

**Sección 1 — llamada a la secuencia `#Sec(...)`:** pasa P1, P2, P3, P6 (marcas `M_P*`), las tres órdenes, `Ciclico := "HMI".HMI_Ciclico`, las señales del robot y los tiempos. Aquí está un detalle clave **[VISTO en el código]**:
```
RB_ResNegro := "DB_Robot".RB_ResNegro OR "Prueba_Negro",
RB_ResBlanco := "DB_Robot".RB_ResBlanco OR "Prueba_Blanco",
RB_ResNoSeguro := "DB_Robot".RB_ResNoSeguro OR "Prueba_NoSeguro",
```
La lectura que ve la secuencia es la del robot **o** la de los botones de prueba del HMI (pantalla Pruebas). Esto permite probar sin cámara, pero hay que saber que existe: si un botón de prueba queda en 1, se mezcla con la lectura real.

**Sección 2 — enclavamientos:** llama `FC_Cintas_SCL` y copia sus mandos a `M_MA`, `M_MB`, `M_MC`. Luego llama `FC_Cilindros_SCL` (que usa `M_MA`, `M_MB`, `M_MC` ya calculadas) y copia a `M_CW`, `M_CZ`, `M_CX`. El orden importa: los cilindros miran el resultado de las cintas del mismo scan.

**Sección 3 — señales al robot:** copia `#Sec.PLC_*` a `"DB_Robot".PLC_*`. `FC_Enlace_PC` las envía por TCP en el scan siguiente.

**Sección 4 — estado para HMI/alarmas:** copia `#Sec.Etapa`, `Resultado`, `CntNegras`, `CntBlancas`, `CntRecirc` a `"DB_Secuencia"`. Desde ahí lo leen el HMI y `FC_Alarmas`.

**Sección 5 — fallas:** copia `#Sec.Falla_*` a sus salidas, que OB1 pasa a `FC_Alarmas`.

**Cómo viaja un dato (ejemplo `M_P6`):** `%I0.5` → `FC_Entradas` → `M_P6` → `#Sec(P6 := "M_P6")` → `R_TRIG` interno → `Etapa` → `DB_Secuencia.Etapa` → HMI (PASO).

**Qué decir:** "FB_Principal_SCL es el director: no decide nada, solo prepara tiempos, llama a la secuencia y a los enclavamientos y publica resultados." **Qué mostrar:** líneas 59–93 (visibles en pantalla) y la interfaz Static.

---

## 7. FB_Secuencia_SCL [FB3] — línea por línea y etapa por etapa

Código **[VISTO + EXPORT]**: 269 líneas en pantalla; las primeras 40 y las últimas 20 vistas directamente; el resto del `.scl` exportado con el mismo número de líneas.

### 7.1 Interfaz

- **Input:** P1, P2, P3, P6 (sensores ya como marcas), Marcha_Cmd, Reconocer_Cmd, EmergenciaOK, Ciclico, RB_Listo, RB_ResNegro/Blanco/NoSeguro, RB_RetiroCompleto, RB_FueraDeZona y los 9 tiempos tipo Time.
- **Output:** órdenes `MA_Orden..CX_Orden`; `PLC_CajaEnLectura`, `PLC_ResultadoRecibido`, `PLC_ModoCiclico`, `PLC_Emergencia`; `Falla_Vigilancia/Robot/Enlace`; `Etapa : Int`, `Resultado : Int`, `CntNegras/CntBlancas/CntRecirc : DInt`.
- **Static (memoria):** `Ruta`, `EtapaAnt`, `CicloGuardado`, seis `R_TRIG` (rMarcha, rReconocer, rP1, rP2, rP3, rP6) y nueve `TON_TIME` (tLect, tCZp, tFin, tCW, tCZe, tCX, tRet, tVig, tRobot).
- **Temp:** `nRes`, `vigilando`.
- **Constant:** nombres de las etapas, p. ej. `E_REPOSO = 0`.

Una **orden** (`MA_Orden`) es lo que la secuencia *quiere*. El **mando** (`M_MA`) es lo que queda después de los enclavamientos. La **salida física** (`%Q0.0`) es lo que el PLC activa después de `FC_Habilitar_Salida`. Que la salida esté activada no confirma que el motor, la válvula o el cilindro hayan respondido: eso se comprueba mirando la máquina (no hay realimentación).

### 7.2 Estructura del código (6 secciones)

1. **Flancos:** `#rMarcha(CLK := #Marcha_Cmd)` etc. `.Q` vale 1 solo durante **un scan** cuando CLK sube. Se usa para que "pulsar marcha" valga una vez. `#nRes := BOOL_TO_INT(RB_ResNegro) + ... ` cuenta cuántos bits de resultado hay activos.
2. **Temporizadores:** cada `TON` corre solo en su etapa (`IN := (#Etapa = #E_...)`). Al salir de la etapa, `IN` cae a 0 y se reinicia solo.
   - `tCW` cuenta solo si `RB_FueraDeZona` está activo.
   - `tVig` vigila: `IN := #vigilando AND (#Etapa = #EtapaAnt)`. `EtapaAnt` se guarda ahí mismo. Así, en el primer scan tras cambiar de etapa, `IN` vale 0 y `tVig` se reinicia. Esto resolvió el problema de P1 sin plazo completo (corrección v0.3).
   - `tRobot` corre en las etapas 20, 21 y 30 (**no se reinicia entre ellas**): es el plazo total desde la solicitud hasta el retiro.
3. **Transiciones globales (la emergencia manda):**
   - Si no estamos en 98 y no hay emergencia sana → etapa 98.
   - Si no, y no estamos en 98 ni 99: `tVig.Q` → `Falla_Vigilancia` y etapa 99; `tRobot.Q` → `Falla_Robot` y 99; `(Etapa <> 0) AND NOT RB_Listo` → `Falla_Enlace` y 99.
4. **Órdenes a cero:** las seis órdenes se ponen en FALSE al inicio; cada etapa activa solo lo suyo.
5. **Máquina de estados:** `CASE #Etapa OF ... END_CASE`. Solo una etapa activa a la vez, porque `Etapa` es un solo número.
6. **Señales hacia el robot:**
   - `PLC_CajaEnLectura := (Etapa = 20) AND (EtapaAnt = 20) AND (PLC_CajaEnLectura OR nRes = 0)`: se publica un scan después de entrar en 20 y solo si el robot no tiene un resultado anterior pendiente; luego se auto-retiene.
   - `PLC_ResultadoRecibido := (Etapa = 21)`.
   - `PLC_ModoCiclico`: durante 20, 21 y 30 usa `CicloGuardado`; fuera, el selector en vivo.
   - `PLC_Emergencia := NOT EmergenciaOK OR Etapa = 98`.

### 7.3 Etapa por etapa

**Etapa 0 — Reposo.**
- Entrada: al terminar un ciclo, o tras reconocer 98/99.
- Observa: `rMarcha.Q`, `EmergenciaOK`, `RB_Listo` y que no haya ninguna falla pendiente.
- Ordena: nada.
- Sale a 10 cuando se cumplen esas condiciones (pone `Resultado := 0`).
- HMI: "Etapa 0 · Reposo", estado DETENIDO.

**Etapa 10 — MB avanza hasta P6.**
- Ordena: `MB_Orden`.
- Sale a 11 con el flanco de P6 (`rP6.Q`).
- Falla: `tVig` (25 s por defecto) si P6 no llega.

**Etapa 11 — Posicionamiento de lectura.**
- Sigue `MB_Orden` hasta que vence `tLect` (T_Lectura). En el scan en que vence, **no** se da la orden a MB (así la cinta se retira un scan antes de pedir la lectura).
- Al vencer: `Resultado := 0`, `CicloGuardado := Ciclico`, etapa 20.
- Por qué: los sensores no están exactamente donde debe parar la caja, así que se agrega un tiempo ajustable.

**Etapa 20 — Solicitud de lectura.**
- Publica `PLC_CajaEnLectura` (un scan después).
- Acepta un resultado **solo si `PLC_CajaEnLectura` ya estaba publicado** y `nRes = 1` (uno solo): negro → `Resultado := 1`, blanco → 2, no seguro → 3. Si `nRes > 1` → `Resultado := 3` (dos resultados a la vez = no seguro).
- Cuando `Resultado <> 0` → etapa 21.
- Falla: `tRobot` (T_Robot).

**Etapa 21 — Acuse.**
- `PLC_ResultadoRecibido` = 1. Espera `nRes = 0` (el robot borró su resultado).
- Luego decide:
  - Negro y `CicloGuardado` falso: etapa 30 (el robot la retira).
  - Negro y modo cíclico: `CntNegras + 1`, `Ruta := 2` y etapa 31 (**asunción documentada**: en cíclico la negra sigue la ruta blanca; el docente lo confirmó el 14-dic según el informe).
  - Blanco: `Ruta := 2`, etapa 31.
  - No seguro: `Ruta := 3`, etapa 31.

**Etapa 30 — Negra en modo normal.**
- Espera `RB_RetiroCompleto AND RB_FueraDeZona`. Entonces `CntNegras + 1` y etapa 0.
- Falla: `tRobot` (el plazo total incluye el movimiento del brazo).

**Etapa 31 — CW extiende.**
- `CW_Orden := RB_FueraDeZona`. `tCW` cuenta solo con el brazo fuera de zona. Vence → 32.
- Falla de vigilancia si el brazo no sale de zona en `T_Vigilancia`.

**Etapa 32 — CW retorna.**
- Espera `tRet` (T_Retorno). Luego: `Ruta = 3` → etapa 40; si no → etapa 60.
- No hay final de carrera: se **supone** que el cilindro regresó por tiempo.

**Etapa 40 — MC hasta P3 (recirculación).** `MC_Orden`. Flanco de P3 → 41. Vigilancia activa.

**Etapa 41 — Posicionando frente a CZ.** `MC_Orden` sigue. Vence `tCZp` (**T_CZ**) → 50.

**Etapa 50 — CZ extiende.** `CZ_Orden`. Vence `tCZe` (**T_CZ_empuje**) → 51.

**Etapa 51 — CZ retorna.** Vence `tRet` → `CntRecirc + 1` y vuelve a la etapa 10 (se lee otra vez sin pulsar marcha).

**Etapa 60 — Ruta blanca: MC y MA.** Ambas giran juntas. Flanco de P2 → 61. La caja pasa P3 con CZ retraído.

**Etapa 61 — MA hasta P1.** Solo `MA_Orden` (MC se detuvo en P2). Flanco de P1 → 62.

**Etapa 62 — Posicionamiento final.** `MA_Orden`. Vence `tFin` (T_Fin) → 70.

**Etapa 70 — Decide.**
- Si `Resultado = 2`: `CntBlancas + 1` (en ambos modos).
- Si `Ciclico` (en vivo): etapa 71. Si no: etapa 0 (el operador retira la caja y pulsa marcha).
- **Qué pasa al desactivar el modo cíclico:** como `Ciclico` se lee **en vivo** en la etapa 70, la caja termina el recorrido en curso y se detiene en el retiro (etapa 0). Coincide con el enunciado 4.7.

**Etapa 71 — CX extiende.** `CX_Orden`. Vence `tCX` → 72.

**Etapa 72 — CX retorna.** Vence `tRet` → 10. Ciclo cíclico reinicia sin marcha.

**Etapa 98 — Emergencia.**
- Todo en 0. `PLC_Emergencia = 1`.
- Sale solo con `EmergenciaOK AND rReconocer.Q`: pone `Resultado := 0`; si hay una falla pendiente va a 99, si no a 0.

**Etapa 99 — Falla.**
- Todo en 0. Sale con `rReconocer.Q AND RB_Listo AND EmergenciaOK`: borra las tres fallas, `Resultado := 0`, etapa 0.
- `ELSE` del `CASE`: cualquier etapa inválida va a 99 por seguridad.

### 7.4 Recorridos completos

**Caja negra, modo normal [simulación y lógica; física NO probada]:**
`0 → 10 → 11 → 20 → 21 → 30 → 0`, `CntNegras + 1`. CW no actúa.
Evidencia: simulador Python del informe, y en la mesa se observó el recorrido con una caja hasta la lectura y el retorno de la secuencia (`10 → 11 → 20 → 21 → 30 → 0`), con el resultado negro y el retiro del robot **simulados**. El retiro físico por el ABB quedó pendiente.

**Caja blanca, modo normal [MESA]:**
`0 → 10 → 11 → 20 → 21 → 31 → 32 → 60 → 61 → 62 → 70 → 0`, `CntBlancas + 1`.

**No segura [MESA]:**
`... 20 → 21 → 31 → 32 → 40 → 41 → 50 → 51 → 10 → 11 → 20 ...`, `CntRecirc + 1`. Repite hasta tener una lectura válida.

**Cíclico [MESA]:** blanca como arriba pero en 70 va a 71 → 72 → 10 (con una lectura por vuelta; blanca suma `CntBlancas` por vuelta, negra suma `CntNegras` en la etapa 21).

---

## 8. FC_Cintas_SCL [FC17] y FC_Cilindros_SCL [FC16] [EXPORT]

(No los abrí en pantalla; el export coincide con el informe.)

**FC_Cintas_SCL**
- Input: órdenes de las 3 cintas, `CW/CZ/CX_Orden`, `CW/CZ/CX_Salida` (el mando actual), `EmergenciaOK`.
- Output: `Mando_MA/MB/MC`, `Rechazo`.
- Lógica: `Permiso := EmergenciaOK AND NOT (CW_Orden OR CZ_Orden OR CX_Orden) AND NOT (CW_Salida OR CZ_Salida OR CX_Salida)`. Cada mando `:= Orden AND Permiso`. `Rechazo` indica que hay orden de cinta bloqueada.
- Significado: **ninguna cinta arranca con un cilindro pedido o activo**.

**FC_Cilindros_SCL**
- Input: órdenes de cilindros, estado de los 3 motores (`M_MA..M_MC`), `RB_FueraDeZona`, `EmergenciaOK`.
- Lógica: `Permiso := EmergenciaOK AND NOT (MA OR MB OR MC)`. `Mando_CW := CW_Orden AND Permiso AND RB_FueraDeZona`. `CZ` y `CX` solo con `Permiso`.
- Significado: **ningún cilindro empuja con una cinta en marcha**, y CW exige el brazo fuera de zona.

**Por qué no hay lazo:** `FC_Cintas_SCL` mira las órdenes de cilindros y sus salidas; `FC_Cilindros_SCL` mira los motores ya calculados. Se evitan conflictos porque la secuencia nunca pide cinta y cilindro a la vez.

**Sin finales de carrera:** el PLC **no sabe** si un cilindro llegó o volvió. "Extendido" se supone cuando la salida está energizada, y "retornó" cuando pasó `T_Retorno`. Si la válvula se atascara o hubiera poca presión, el programa no lo detectaría.

---

## 9. FC_Habilitar_Salida [FC3] y FC_Salidas [FC7] [VISTO]

**FC_Habilitar_Salida:** una red: `Salida = Orden AND EmergenciaOK` (contactos `#Orden` y `#EmergenciaOK` en serie, bobina `#Salida`). Título: "Habilitar salida: Salida = Orden Y EmergenciaOK". Comentario: "Bloque reutilizable para las seis salidas físicas".

**FC_Salidas:** 6 redes; cada una llama a `FC_Habilitar_Salida` con parámetros distintos. `#EmergenciaOK` es su Input.

| Red | Orden (marca) | Salida física | Dirección | Dispositivo |
|---|---|---|---|---|
| 1 | M_MA `%M200.0` [de la lista de tags; red no abierta] | Q1_MA | `%Q0.0` | Motor cinta 1 |
| 2 | M_MB `%M200.1` | Q2_MB | `%Q0.2` | Motor cinta 2 |
| 3 | M_MC `%M200.2` | Q3_MC | `%Q0.1` | Motor cinta 3 |
| 4 | M_CW `%M200.3` | Q6_CW | `%Q0.5` | Cilindro CW (cinta 2→3) |
| 5 | M_CZ `%M200.4` | Q5_CZ | `%Q0.4` | Cilindro CZ (cinta 3→2) |
| 6 | M_CX `%M200.5` | Q4_CX | `%Q0.3` | Cilindro CX (cinta 1→2) |

**Por qué el mismo FC seis veces:** un FC sin memoria con parámetros evita copiar la misma lógica seis veces. Si hay que cambiarla, se cambia en un solo sitio. Esto responde al indicador A1(5) de la rúbrica ("sin código copiado").

**Doble protección de emergencia [VISTO]:** la emergencia ya se aplicó en `FC_Cintas_SCL`/`FC_Cilindros_SCL`, y se vuelve a comprobar en cada una de las seis salidas. Aunque la secuencia fallara, ninguna salida se activa con `EmergenciaOK = 0`.

**Importante:** las salidas se escriben desde un solo lugar (`FC_Habilitar_Salida` dentro de `FC_Salidas`). Escribir la misma salida desde dos bloques haría que ganara el último en ejecutarse.

---

## 10. Alarmas y diagnóstico [VISTO]

### 10.1 FC_Alarmas [FC6] (12 redes KOP)

Interfaz usada en OB1: Input `Etapa`, `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`, `Reconocer_Cmd`, `EmergenciaOK`, `RB_Listo`; Output `AlarmaEmergencia`, `AlarmaActiva`; InOut `AlarmaComunicacion`, `AlarmaVigilancia`. Las variables `AlarmaEmergencia`, `AlarmaActiva`, `AlarmaComunicacion`, `AlarmaVigilancia` y `"DB_Alarmas".AlarmaRobotSinRespuesta` viven en `DB_Alarmas`.

| Red | Hace |
|---|---|
| 1 | `AlarmaEmergencia = NOT EmergenciaOK` (bobina simple, cada scan) |
| 2 | Con `Etapa = 98`, **SET** `AlarmaEmergencia` (queda activa aunque la seta ya se liberó) |
| 3 | `Reconocer_Cmd AND EmergenciaOK AND RB_Listo` → **RESET** `AlarmaVigilancia` |
| 4 | Lo mismo → RESET `AlarmaComunicacion` |
| 5 | Lo mismo → RESET `AlarmaRobotSinRespuesta` |
| 6 | `Falla_Vigilancia` → SET `AlarmaVigilancia` (va después del reset para que la falla pendiente prevalezca) |
| 7 | `Falla_Robot` → SET `AlarmaRobotSinRespuesta` |
| 8 | `Falla_Enlace` → SET `AlarmaComunicacion` |
| 9 | `AlarmaActiva := AlarmaEmergencia` |
| 10–12 | SET `AlarmaActiva` si comunicación, vigilancia o robot sin respuesta |

**Detalle:** las redes 5, 7 y 12 usan directamente `"DB_Alarmas".AlarmaRobotSinRespuesta` (global dentro de un FC con parámetros), mientras las otras alarmas pasan por la interfaz. Funciona, pero mezcla dos estilos.

**Diferencias que debes poder explicar:**
- **Emergencia:** seta o PARO. Se baja al soltar la seta **y** salir de la etapa 98.
- **Falla de comunicación (alarma 2):** `RB_Listo = 0` durante la marcha, o enlace perdido.
- **Vigilancia (alarma 3):** `T_Vigilancia` vencido (la caja no llegó al sensor).
- **Robot sin respuesta (alarma 4):** `T_Robot` vencido.
- **Reconocer una falla del proceso:** botón RECONOCER; el PLC borra la alarma con emergencia sana y robot listo, y la etapa 99 sale a 0.
- **Acusar un mensaje en el visor:** acción del HMI sobre el aviso mostrado (HMI alarms). Aquí es independiente de la lógica del PLC. **[NO COMPROBADO]**: el editor *HMI alarms* no lo abrí.

### 10.2 FC_HMI_Alarmas [FC13] [VISTO]

Título: "Alarmas del PLC hacia el visor del panel (bits 8 a 11)". Cuatro redes copian cada alarma de `DB_Alarmas` a un bit de `"HMI".Alarms` (Word en `%DB2.DBW2`):
- bit 8 `AlarmaEmergencia`;
- bit 9 `AlarmaComunicacion`;
- bit 10 `AlarmaVigilancia`;
- bit 11 `AlarmaRobotSinRespuesta`.

Se accede al bit de una variable simbólica, `"HMI".Alarms.%X8`.

### 10.3 FC_Diagnostico_Sensores [FC19] (SCL, 21 líneas) [VISTO]

```
IF "DB_Diagnostico".Reset_Conteo THEN
    Conteo_S4 := 0; Conteo_S5 := 0; Conteo_S6 := 0;
ELSE
    IF "I4_P4" AND NOT "DB_Diagnostico".Ant_S4 THEN Conteo_S4 := Conteo_S4 + 1; END_IF;
    IF "I2_P2" AND NOT Ant_S5 THEN Conteo_S5 ... ; IF "I6_P6" AND NOT Ant_S6 THEN Conteo_S6 ...
END_IF;
Ant_S4 := "I4_P4"; Ant_S5 := "I2_P2"; Ant_S6 := "I6_P6";
```
- Cuenta flancos de P4, P2 y P6 (`Conteo_S4`, `S5`, `S6` — los nombres no coinciden con los sensores: S5 cuenta P2).
- Es solo diagnóstico: no actúa sobre la secuencia.
- Como un FC no tiene memoria, la "memoria del flanco" (`Ant_*`) vive en `DB_Diagnostico`.
- Lee las entradas **físicas** (`I4_P4`, etc.), no las marcas `M_P*`. Es una excepción al criterio de "todo por marcas".

### 10.4 Cómo investigarías (diagnóstico)

- **La caja no llega a P2 o P6:** mira el PASO en el HMI (etapa 60/61 o 10), mira si `M_P2`/`M_P6` cambian al pasar la caja, mira `Conteo_S5`/`S6` en `DB_Diagnostico`, y comprueba la alimentación y la alineación del sensor. A los 25 s aparecerá la alarma de vigilancia y la etapa 99.
- **Un cilindro no se mueve:** ¿hay `CW/CZ/CX_Orden` en esa etapa? ¿Hay permiso (cintas detenidas, brazo fuera de zona para CW)? ¿`M_CX` en 1? ¿`Q4_CX` en 1? ¿Llega aire y energía a la válvula? Cada paso está en un bloque distinto: secuencia → FC_Cilindros → FC_Habilitar_Salida → salida física.
- **Un valor del HMI no llega al PLC:** compara el tag HMI con el campo del DB `HMI` (`PLC tag` en la tabla de tags). Confirma *PUT/GET* activado, conexión del HMI y que el tipo coincida (el campo `T_*_ms` es `DInt`).

---

## 11. Comunicación PLC ↔ PC Ubuntu / robot

**Ethernet:** red de cable con switch. **TCP:** protocolo de transporte confiable (conexión, orden y confirmación de datos). **PROFINET:** familia de protocolos industriales de Siemens basados en Ethernet. El enunciado pedía PROFINET; según el informe, desde el 4-dic-2026 el enlace se cambió a **TCP abierto** con una PC Ubuntu. Aquí usas el mismo puerto físico, pero **no PROFINET IO**.

**Configuración real [EXPORT de FB_Comm_PC, 152 líneas, coinciden con pantalla]:**
- `HW_ID := "Local~PROFINET_interface_1"` (el puerto Ethernet de la CPU).
- `ConnectionType := B#16#0B` (TCP), `ActiveEstablished := TRUE` → **el PLC es el cliente** y abre la conexión.
- Remoto: `192.168.125.50`, puerto `2000` (servidor = PC Ubuntu). `Con.ID = 1`.
- Instrucciones: `TCON` (conectar), `TSEND` (enviar), `TRCV` (recibir), `TDISCON` (desconectar).

**Cómo funciona [EXPORT]:**
- Reintenta conectar cada 2 s. Un perro guardián suelta el `TCON` si tarda 3 s.
- Envía una trama de **4 bytes**: `0x5A`, contador, bits, XOR de los tres anteriores. Se envía al recibir una trama o cada 100 ms.
- Bits PLC→robot: bit 0 CajaEnLectura, 1 ModoCiclico, 2 ResultadoRecibido, 3 Emergencia.
- Bits robot→PLC: bit 0 RB_Listo, 1 ResNegro, 2 ResBlanco, 3 ResNoSeguro, 4 RetiroCompleto, 5 FueraDeZona.
- Una trama válida requiere `0x5A` y XOR correcto. Tres tramas malas seguidas → desconexión.
- Si pasan 500 ms sin trama válida, se desconecta. Sin enlace, **todas las señales `RB_*` se ponen en 0**.

**FC_Enlace_PC [FC18]** [EXPORT]: llama a `"DB_Comm_PC"(...)` (la instancia de `FB_Comm_PC [FB5]`) con las señales de `DB_Robot` y copia las seis `RB_*` de vuelta a `DB_Robot`.

**DB_Robot [DB3] [VISTO]** (10 señales Bool: 4 `PLC_*` y 6 `RB_*`): `PLC_CajaEnLectura 0.0`, `PLC_ModoCiclico 0.1`, `PLC_ResultadoRecibido 0.2`, `PLC_Emergencia 0.3`, `RB_Listo 0.4`, `RB_ResNegro 0.5`, `RB_ResBlanco 0.6`, `RB_ResNoSeguro 0.7`, `RB_RetiroCompleto 1.0`, `RB_FueraDeZona 1.1`. Todos `Bool`, sin retención. Coinciden con los nombres del enunciado.

**Handshake paso a paso:**
1. La caja se detiene en la lectura → etapa 20 → `PLC_CajaEnLectura = 1`.
2. El robot analiza y activa **un** bit de color.
3. El PLC guarda el resultado, activa `PLC_ResultadoRecibido` (etapa 21) y la solicitud se retira.
4. El robot borra su resultado; el PLC retira el acuse.
5. Negra en modo normal: el PLC espera `RB_RetiroCompleto` y `RB_FueraDeZona`. CW solo actúa con `RB_FueraDeZona = 1`.

**Qué pasa si falla algo:**
- *Sin tramas válidas del servidor (enlace caído):* `FB_Comm_PC` vigila 500 ms sin trama válida; entonces desconecta y las `RB_*` pasan a 0. En reposo, la mesa **no arranca** (`RB_Listo = 0`). En marcha → `Falla_Enlace`, etapa 99, alarma 2.
- *Servidor conectado y enviando tramas válidas, pero sin entregar color:* **no** es pérdida de comunicación a los 500 ms. Es otra condición: vence `T_Robot` → `Falla_Robot`, etapa 99 (alarma 4).
- *Robot no responde en T_Robot:* ver la línea anterior. **Observación [EXPORT]:** el informe dice que la consola pide ≥45 s si el robot retira; el Start value en `HMI [DB2]` es 60 s y la Tabla 7 del informe (versión del 15-dic 23:49) también dice 60 000 ms; los 15 s aparecen en el informe solo como valor ajustado en un ensayo simulado de "servidor que deja de enviar". Valor online no comprobado.
- *Dos resultados a la vez:* `nRes > 1` → `Resultado := 3` (no seguro).

**Cámara real, color simulado y retiro simulado:**
- **Cámara:** el informe (Fig. 12) muestra la consola de la celda con las cámaras, un color y la llegada del PLC. Eso evidencia el estado de esa consola; falta relacionar, para un mismo ensayo, la imagen de la caja, la clasificación y el resultado recibido por el PLC.
- **Color simulado, método 1 (PLC):** los botones de la pantalla Pruebas (`Prueba_Negro/Blanco/NoSeguro`) se mezclan con `RB_Res*` en el PLC [VISTO en el código de FB_Principal_SCL].
- **Color simulado, método 2 (Ubuntu):** Ubuntu puede enviar un resultado fijo configurado a mano. Ninguno de los dos métodos demuestra que la cámara clasificó la caja.
- **Retiro simulado del brazo:** el PLC no tiene ninguna lógica que lo simule. Si el servidor Python simula `RB_RetiroCompleto` o `RB_FueraDeZona`, estaría en `puente.py` / `nodo_plc.py`. **[NO COMPROBADO]**: no leí esos archivos en esta revisión.

**Detalle técnico:** `EnlaceOK` (salida de `FB_Comm_PC`) **no se usa** en `FC_Enlace_PC`; la pérdida de enlace llega a la secuencia porque las `RB_*` se ponen en 0 y la condición `NOT RB_Listo` detecta la falla.

**Observación [VISTO]:** los comentarios de `FB_Comm_PC` muestran tildes dañadas ("vÃ¡lida", "seÃ±ales").

---

## 12. Datos importantes [VISTO]

**HMI [DB2]** (acceso no optimizado: tiene columna Offset), `Retain` sin marcar:

| Nombre | Tipo | Offset | Start value | Uso |
|---|---|---|---|---|
| HMI_Marcha | Bool | 0.0 | false | Marcha desde el panel (momentáneo) |
| HMI_Ciclico | Bool | 0.1 | false | Modo cíclico (switch) |
| HMI_Reconocer | Bool | 0.2 | false | Reconocer alarmas |
| HMI_ParoSim | Bool | 0.3 | false | Emergencia simulada (el comentario dice "solo PLCSIM"; en el programa actúa como PARO del panel) |
| Alarms | Word | 2.0 | 16#0000 | Palabra de alarmas |
| Trend_MA / MB / P6 | Int | 4.0 / 6.0 / 8.0 | 0 | Datos de la pantalla Curvas |
| T_Lectura_ms | DInt | 10.0 | **1850** | |
| T_CZ_ms | DInt | 14.0 | **2400** | |
| T_Fin_ms | DInt | 18.0 | 4600 | |
| T_Vigilancia_ms | DInt | 22.0 | 25000 | |
| T_Robot_ms | DInt | 26.0 | **60000** | |
| T_CW_ms / T_CZe_ms / T_CX_ms | DInt | 30.0 / 34.0 / 38.0 | 1500 | |
| T_Ret_ms | DInt | 42.0 | 1000 | |

**DB_Ajustes [DB1]** (`Time`, sin retención): start values `T_Lectura T#1s`, `T_CZ T#2s_400MS`, `T_Fin T#1s`, `T_CW T#1500ms`, `T_CZ_empuje T#2s100ms`, `T_CX T#4s200ms`, `T_Retorno T#2s`, `T_Vigilancia T#10s`, `T_Robot T#60s`. Mientras `FB_Principal_SCL` se ejecute normalmente, escribe en cada scan los tiempos de `DB_Ajustes` a partir del DB `HMI`. Por eso se deben comprobar los valores actuales de ambos, no decidir solo por sus valores iniciales (importa al inicializar, al descargar o si ese bloque aún no se ejecuta).

**Camino de un tiempo, ejemplo T_Lectura [VISTO/EXPORT]:** campo de Ajustes del HMI → **tag HMI** (nombre por confirmar: la reparación de la guía 07 creó un tag nuevo, posiblemente `T_LecturaN_ms`; **no lo confirmé en la pantalla Ajustes**, no confundir con la variable del PLC) → variable del PLC `HMI [DB2].T_Lectura_ms` (DInt) → `LIMIT(200..30000)` → `DINT_TO_TIME` → `DB_Ajustes.T_Lectura` (Time) → `#Sec(T_Lectura := ...)` → `PT` de `tLect`.

**Start value, Monitor value y retentividad:** Start value es el valor con que nace el DB al cargarlo. Monitor value es el valor actual en la CPU (solo online). Al no estar marcados como retentivos, no debemos suponer que los valores actuales se conservarán tras una pérdida de alimentación. Ante una descarga, hay que revisar qué DB se reinicializan y comparar los valores actuales antes y después. **No comprobado:** qué valor tiene hoy el PLC real.

**DB_Robot [DB3]:** ver sección 11.

**DB_Secuencia [DB14]** [VISTO]: tiene secciones Input (EmergenciaOK, Opera, FallaDet, Ciclico, RB_Listo, ..., NumResultados, ResultadoLeido), Output (`Etapa : Int`) y Static (`Ruta`, `Resultado`, `CntNegras`, `CntBlancas`, `CntRecirc` : DInt). Es el DB de instancia de `FB_Secuencia [FB1]` (bloque histórico). Hoy el programa activo solo escribe `Etapa`, `Resultado` y los tres contadores. **No comprobado:** si tiene "Optimized block access" activado (en la tabla no se veía columna Offset). El HMI lo lee por acceso simbólico (tags `Etapa`, `Resultado`, `CntNegras`... en la tabla de tags), que es lo que funciona en el panel.

**DB_Alarmas [DB15], DB_Comm_PC [DB17], DB_Diagnostico [DB18], FB_Principal_SCL_DB [DB16]:** [NO COMPROBADO] no abiertos. De DB_Diagnostico se infieren por el código: `Reset_Conteo`, `Conteo_S4/S5/S6`, `Ant_S4/S5/S6`. DB_Comm_PC es la instancia de FB_Comm_PC. FB_Principal_SCL_DB es la instancia de FB_Principal_SCL (y contiene la multiinstancia de la secuencia).

---

## 13. HMI [VISTO parcial]

**Conexión y tags [VISTO]:** `HMI_Connection_1` hacia PLC_1; tabla "Default tag table" con 49 tags; todos con **symbolic access**, ciclos de adquisición de 100 ms a 1 s. Tags observados y su origen:

| Tag HMI | Variable del PLC |
|---|---|
| AlarmaActiva, AlarmaComunicacion, AlarmaEmergencia, AlarmaRobotSinRespuesta, AlarmaVigilancia | `DB_Alarmas.*` |
| Alarms | `HMI.Alarms` |
| CntBlancas, CntNegras, CntRecirc, Etapa, Resultado | `DB_Secuencia.*` |
| HMI_Ciclico, HMI_Marcha, HMI_ParoSim, HMI_Reconocer | `HMI.HMI_*` (DB2) |
| M_P1..M_P6 | marcas `M_P1..M_P6` |
| Prueba_Blanco, Prueba_Negro, Prueba_NoSeguro | marcas del mismo nombre |
| Q1_MA, Q2_MB, Q3_MC, Q4_CX, Q5_CZ, Q6_CW | salidas |
| RB_FueraDeZona, RB_Listo | `DB_Robot.*` |
| T_CW_ms... | `HMI.T_*_ms` |

**Pantalla Proceso [VISTO en el editor]:** botones MARCHA, selector NORM/CÍCL, RECONOCER, PARO; campos NEGRAS, BLANCAS, RECIRC., PASO, LECT.; textos EMERGENCIA y FALLA en rojo; barra de navegación PROCESO, AJUSTES, RECETAS, ALARMAS, CURVAS, USUARIO.

**Pantalla Ajustes [VISTO en el editor]:** cinco filas ("P6 a lectura", "P3 a cilindro CZ", "P1 a punto de retiro", "Límite sensor/zona", "Espera máx. robot"), dos campos por fila (valor y límite o de entrada), botones −100/+100 en las tres primeras, −500/−250/+250/+500 en las dos últimas, PRUEBAS y Restaurar.

**Listas de texto [VISTO]:** `Etapa_Texto` con entradas 0, 10, 11, 20, 21, 30, 31, 32, 40, 41, 50, 51, 60, 61, 62, 70, 71, 72, 98. Los textos 41, 60, 61, 62 y 70 se modificaron en la sesión de trabajo anterior (15-dic), **no** durante esta revisión; esta revisión fue solo de lectura. Otras listas: ABB_Texto, Estado_Texto, Modo_Texto, Resultado_Texto, Robot_Texto, Zona_Texto.

**Funciones del sistema (IncreaseTag, DecreaseTag, SetTag, SetBit, ResetBit):** [NO COMPROBADO] en esta revisión no abrí los eventos de los botones. Por las guías: `IncreaseTag`/`DecreaseTag` suman o restan el paso al tag de ajuste; `SetTag` escribe un valor fijo (Restaurar); `SetBit`/`ResetBit` ponen o quitan un bit (MARCHA, RECONOCER, PARO).

**Problema anterior de Ajustes:** guía 07: ligar un campo a `T_CW_ms` leía 1500; ligarlo a un tag **nuevo** que apunta a `HMI.T_Lectura_ms` leía 2000. Los cinco tags viejos mostraban 0. **Lo observado:** los tags nuevos funcionan. **La causa** (tags dañados) **no está demostrada**; el informe la llama "dañadas". Mismo cuidado con el `###` anterior: se resolvió activando PUT/GET.

**Pantallas no revisadas en esta pasada:** Inicio, Alarmas, Curvas, Recetas, Usuario, Ayuda, Pruebas y el editor *HMI alarms*. Hay que revisarlas antes de afirmar B5(4,5).

---

## 14. Diferencias entre fuentes (muéstralas antes de concluir)

1. **Tiempos:** el DB `HMI` del proyecto abierto tiene `T_Lectura_ms 1850`, `T_CZ_ms 2400`, `T_Robot_ms 60000`. El informe actual (PDF del 15-dic 23:49; Tabla 7 y Fig. 17) también dice 1850, 2400 y **60 000**, y explica que T_Robot incluye el retiro del brazo y que la consola pide ≥45 s; los 15 000 ms se usaron solo en un ensayo simulado de robot sin respuesta. Las guías antiguas dicen 2000, 1000 y 15 000. **Corrección:** una versión anterior de esta guía decía que el informe citaba 15 000; era un error mío por leer un texto extraído de una versión vieja del PDF. Proyecto e informe coinciden. Valor online del PLC: no comprobado.
2. **Main [OB1] tiene 10 redes** (8 y 10 vacías); el informe numera `FC_Diagnostico_Sensores` como segmento 8, pero aquí es la **red 9**. FC_Entradas tiene una red 9 vacía; el informe dice 1–8.
3. **FB_Secuencia [FB1]** existe en el proyecto abierto como bloque histórico no llamado. El informe no lo menciona.
4. **Títulos de bloque vacíos:** `FC_Entradas` muestra "Block title" vacío. En otros bloques sí hay título.
5. **Comentarios repetidos** "Red 1 Sensor Pn" en las redes 2 a 6 de `FC_Entradas`.
6. **Tildes dañadas** en comentarios de `FB_Comm_PC`.
7. **Compilación:** informe dice "0 errores y 1 advertencia" para el PLC; hoy dio 0 errores y 0 advertencias.
8. **Cintas y cilindros** (export): los comentarios de cabecera del `.scl` ya hablan de Q6_CW/Q4_CX (corregidos). Cuidado con guías antiguas que cruzaban CW y CX.
9. **Comentario de `HMI_ParoSim`:** dice "solo PLCSIM", pero la red 1 de `FC_Seguridad` lo usa también en la mesa como botón PARO.

---

## 15. Pruebas E1–E5 y casos adicionales

(No hay fotos ni videos disponibles para mí; lo "MESA" viene de lo que me dijiste y del informe.)

| Caso | Debe pasar | Evidencia |
|---|---|---|
| **E1** Arranque y negra | Marcha, MB hasta P6, lectura, el robot retira, listo para otro ciclo | Mesa: recorrido con caja hasta lectura y retorno observado, con color negro y retiro simulados; retiro físico por el ABB pendiente. Simulador Python: `0-10-11-20-21-30-0`. |
| **E2** Blanca normal | CW empuja con brazo fuera, MC y MA juntas, cambio en P2, parada en MA | **[MESA]** reportado como correcto, contador de blancas correcto. |
| **E3** No segura | CZ devuelve, nueva lectura sin marcha, dos recirculaciones | **[MESA]** reportado correcto. |
| **E4** Cíclico | Activación desde HMI, CX reinyecta, dos vueltas, desactivar en el recorrido | **[MESA]** reportado correcto (una lectura por vuelta). |
| **E5** Emergencia | Detención total, aviso, sin rearranque, reanudación | **[MESA]** seta física, 6 salidas en 0, texto EMERGENCIA, sin rearranque, RECONOCER, marcha nueva. **No probado:** cable cortado. |
| Falla de comunicación | Detiene o no arranca; alarma | **Simulación** (corte a 500 ms, alarma 2). Física: no probada. |
| Vigilancia | Etapa 99 hasta RECONOCER | **[MESA]** correcta. |
| T_Robot | Etapa 99, alarma 4 | Simulación. Física: no probada. |

**Evidencia útil para la defensa:** video de la demostración (**falta**; en el informe el enlace está vacío), Fig. 15 (foto del panel), Fig. 12 (consola de la PC con la llegada del PLC), tabla 12 del informe.

---

## 16. Relación con la rúbrica (sin garantizar nota)

| Criterio | Dónde se ve | Estado |
|---|---|---|
| A1 Estructura | OB1 solo llamadas [VISTO]; FB con instancia, FC sin memoria; carpetas | Se ve. Existe `FB_Secuencia [FB1]` no llamado: explícalo como histórico. |
| A2 Variables | Tabla de variables, comentarios, nombres PLC_/RB_ en DB_Robot | Revisé comentarios hoy. Ninguna dirección absoluta en las redes revisadas (solo se **muestra** la dirección). |
| A3 Secuencia | FB_Secuencia_SCL | Etapas, 3 salidas, cíclico, tiempos en DB, contadores [VISTO/EXPORT]. |
| A4 Seguridad | FC_Seguridad, FC_Habilitar_Salida, etapa 98/99 | Software. Seta NC [VISTO]. |
| B1–B5 HMI | pantallas, tags | Parcialmente revisado (Proceso y Ajustes). |
| C1–C2 Comunicación | FB_Comm_PC, DB_Robot | Código [EXPORT]; el nodo ROS no lo revisé. |
| D Informe | `Informe_Final_VEVAS_IMT343.pdf` | Falta el video. |

---

## 17. Limitaciones y pruebas pendientes

- Cable cortado de la seta, T_Robot físico, pérdida de comunicación física, caja negra con robot real.
- Valores online de los tiempos del DB `HMI`.
- Revisión de las pantallas Inicio, Alarmas, Curvas, Recetas, Usuario, Ayuda y Pruebas; eventos y animaciones de los botones; *HMI alarms*.
- Nodo ROS 2 / `puente.py` / `protocolo.py` (no leídos).
- (Hecho en la segunda pasada: las referencias cruzadas de FB1 no muestran ninguna llamada.)
- **Los `.scl` exportados** (carpeta `fig\` del informe) **no los comparé byte a byte** con el proyecto abierto; solo coincidían en número de líneas y en las líneas que vi. Lo no visto en pantalla es [EXPORT], no [VISTO].
- En *External source files* del proyecto hay archivos `.scl` (`Enlace_TCP_PC.scl`, `Enlace_TCP_PC_v7.scl`, `FB_Principal_SCL.scl`, `FB_Secuencia_SCL.scl`, `FC_Cilindros_SCL.scl`, `FC_Cintas_SCL.scl`, `Diagnostico_Sensores.scl`) que son las fuentes de importación; **no** son lo que corre, y no los abrí.

## 17b. Datos revisados en la segunda pasada [VISTO]

- **DB_Alarmas [DB15]:** 5 Bool sin retención: AlarmaEmergencia, AlarmaComunicacion, AlarmaVigilancia, AlarmaActiva, AlarmaRobotSinRespuesta (comentario: "El robot no respondió a la solicitud de lectura…").
- **DB_Diagnostico [DB18]:** `Reset_Conteo` (Bool), `Conteo_S4/S5/S6` (Int), `Ant_S4/S5/S6` (Bool); todo en 0/false inicial, sin retención.
- **DB_Comm_PC [DB17]** (instancia de FB_Comm_PC): Input HW_ID, CajaEnLectura, ModoCiclico, ResultadoRecibido, Emergencia; Output EnlaceOK y las seis RB_*; Static con Con (TCON_IP_v4), iTCON, iTDISCON, iTSEND, iTRCV, temporizadores, txBuf/rxBuf (Array[0..3] of Byte), seq, bits, fallosChk, conectado, reqCon… y contadores (cTCONok, cTx, cRx, cRxErr…). **En esta vista aparece marcada la columna Retain** (distinto de los otros DB). Hay que revisar la configuración efectiva y la inicialización de sus campos (`primerCiclo`, conexión, temporizadores) antes de afirmar qué valores se conservarán después de un apagado; no concluyo nada solo por la casilla. `primerCiclo` tiene valor inicial TRUE.
- **FC_Entradas red 5** vista (ver sección 3). El título de la red 6 dice "sensor P6 (cinta 2, lectura)".

---

## 18. Preguntas y respuestas para la defensa

### Fáciles
1. **¿Qué es OB1?** El bloque que el PLC ejecuta en cada scan. En tu proyecto solo contiene llamadas a otros bloques.
2. **¿Qué hace FC_Entradas?** Copia las entradas físicas a marcas internas `M_*`.
3. **¿Qué significa NC en la seta?** Normalmente cerrada: conduce sin pulsar. Entrada en 1 = sana; cable cortado = 0 = emergencia.
4. **¿Qué es una etapa?** Un paso de la secuencia, guardado en `Etapa`. Solo una activa a la vez.
5. **¿Qué es un flanco?** El momento en que una señal pasa de 0 a 1. Se detecta con `R_TRIG`.
6. **¿Cuál es la diferencia entre FC y FB?** El FB tiene memoria y necesita DB de instancia; el FC no.

### Intermedias
7. **¿Por qué hay marcas `M_*` y no se usa la entrada directamente?** Un solo punto de lectura, el HMI ve lo mismo, y se pueden simular en PLCSIM.
8. **¿Cómo se evita que el sistema arranque solo tras una emergencia?** Se sale de 98 con reconocer, va a reposo, y se necesita un flanco de marcha nuevo.
9. **¿Qué diferencia hay entre orden, mando y salida?** Orden: lo que pide la secuencia. Mando: después de enclavamientos. Salida: después de `FC_Habilitar_Salida` (emergencia sana).
10. **¿Qué es T_CZ y qué es T_CZ_empuje?** T_CZ: posicionamiento de la cinta 3 frente a CZ tras detectar P3 (etapa 41). T_CZ_empuje: tiempo con el vástago de CZ extendido (etapa 50).
11. **¿Cómo llega un tiempo del HMI a un temporizador?** HMI → `HMI.T_*_ms` (DInt) → `LIMIT` → `DINT_TO_TIME` → `DB_Ajustes` → `PT`.
12. **¿Por qué los Start values de DB_Ajustes son distintos a lo que corre?** Porque `FB_Principal_SCL` los reescribe cada scan desde el DB `HMI`.
13. **¿Quién es el cliente y quién el servidor TCP?** El PLC es el cliente (`ActiveEstablished = TRUE`) y la PC Ubuntu en 192.168.125.50:2000 es el servidor.
14. **¿Qué pasa si se pierde la comunicación?** Tras 500 ms sin trama las `RB_*` pasan a 0; en reposo no arranca; en marcha va a la etapa 99 con la alarma 2.

### Difíciles
15. **¿Qué pasa si P2 no detecta?** Etapa 60 sin salida; tras `T_Vigilancia` → etapa 99, alarma 3. Se sale con RECONOCER y marcha nueva.
16. **¿Qué pasa si el robot devuelve negro y blanco a la vez?** `nRes > 1` → `Resultado := 3` (no seguro): recircula.
17. **Se desactiva el modo cíclico en la etapa 62. ¿Qué ocurre?** En la etapa 70 se lee `Ciclico` en vivo, así que va a reposo en vez de CX.
18. **¿Por qué la solicitud se publica un scan después de entrar en la etapa 20?** Para que `MB_Orden` ya esté en 0 y no se acepte un resultado anterior (`nRes = 0`).
19. **¿Qué no se puede deducir sin finales de carrera?** Que el cilindro realmente extendió o retornó; el programa lo supone por tiempo.
20. **Tu emergencia es por programa. ¿Cumple una función de seguridad?** No debo afirmar eso. Es una parada por programa; no hay evidencia de corte cableado en este proyecto.
21. **Dos bloques escriben la misma salida, ¿qué pasa?** Gana el último en ejecutarse. Por eso las salidas se escriben solo en `FC_Salidas`.
22. **El HMI muestra ### en un campo. ¿Qué revisas?** PUT/GET activado, el tag apunta al DB correcto, el tipo coincide, y si el DB es optimizado (acceso absoluto no funciona).
23. **¿Por qué `FB_Secuencia [FB1]` sigue en el proyecto?** Es la secuencia en KOP de una versión anterior, no llamada; se conserva como historial. Su DB de instancia (`DB_Secuencia`) se reutiliza para guardar `Etapa`, `Resultado` y contadores.

---

## 19. Tabla final de revisión

| Bloque o pantalla revisado | Qué hace | Dónde se ve en TIA | Comprobado / no comprobado |
|---|---|---|---|
| FC_Entradas [FC1] | Copia entradas a marcas | 01_Entradas_y_Seguridad | Comprobado (las 9 redes vistas) |
| Main [OB1] | Llama a todos los bloques | Program blocks | Comprobado (10 redes vistas) |
| FC_Seguridad [FC2] | EmergenciaOK, Marcha, Reconocer | 01_Entradas_y_Seguridad | Comprobado (3 redes); interfaz no abierta |
| FB_Principal_SCL [FB4] | Director del ciclo | 02_Secuencia | Comprobado (interfaz y líneas 58–93 en pantalla; resto por export) |
| FB_Secuencia_SCL [FB3] | Máquina de etapas | 02_Secuencia | Comprobado parcialmente (269 líneas; vistas ~60 en pantalla, resto por export) |
| FB_Secuencia [FB1] | Secuencia KOP histórica | 02_Secuencia | Parcial: en las referencias cruzadas consultadas se observó su DB de instancia (`DB_Secuencia`) y no aparecieron llamadas. Se conserva porque `DB_Secuencia` está asociado a ese FB |
| FC_Cintas_SCL [FC17] | Enclavamiento de cintas | 03_Cintas_y_Cilindros | **No comprobado en pantalla** (solo export) |
| FC_Cilindros_SCL [FC16] | Enclavamiento de cilindros | 03_Cintas_y_Cilindros | **No comprobado en pantalla** (solo export) |
| FC_Habilitar_Salida [FC3] | Salida = Orden Y EmergenciaOK | 04_Salidas | Comprobado |
| FC_Salidas [FC7] | Llama 6 veces al anterior | 04_Salidas | Comprobado (redes 2–6; red 1 por tabla de tags) |
| FC_Enlace_PC [FC18] | Adapta DB_Robot a la instancia TCP | 05_Comunicacion | **No comprobado en pantalla** (solo export) |
| FB_Comm_PC [FB5] | Cliente TCP | 05_Comunicacion | Comprobado parcialmente (interfaz y final en pantalla; 152 líneas coinciden) |
| FC_Alarmas [FC6] | 4 alarmas con memoria | 06_Alarmas_y_HMI | Comprobado (12 redes) |
| FC_HMI_Alarmas [FC13] | Alarmas a `HMI.Alarms` | 06_Alarmas_y_HMI | Comprobado (4 redes) |
| FC_HMI_Animaciones [FC14] | Datos de Curvas | 06_Alarmas_y_HMI | No comprobado (solo su descripción en OB1) |
| FC_Diagnostico_Sensores [FC19] | Cuenta flancos P4, P2, P6 | 07_Diagnostico | Comprobado (21 líneas) |
| DB_Ajustes [DB1] | Tiempos Time | 08_Datos | Comprobado (start values) |
| DB_Robot [DB3] | Señales PLC_/RB_ | 08_Datos | Comprobado |
| DB_Secuencia [DB14] | Etapa, resultado, contadores | 08_Datos | Comprobado (estructura); optimización no comprobada |
| HMI [DB2] | Mandos y tiempos del panel | 08_Datos | Comprobado (start values) |
| DB_Alarmas, DB_Comm_PC, DB_Diagnostico | Alarmas, instancia TCP, contadores | 08_Datos | Comprobado (segunda pasada) |
| FB_Principal_SCL_DB | Instancia del director | 08_Datos | No comprobado (no abierto) |
| HMI: Default tag table | 49 tags | HMI_1 > HMI tags | Comprobado (parcial; lista visible) |
| HMI: Proceso y Ajustes | Pantallas principales | HMI_1 > Screens | Comprobado en el editor (no online, no en panel hoy) |
| HMI: Etapa_Texto | Textos de etapas | Text and graphic lists | Comprobado |
| HMI: Inicio, Alarmas, Curvas, Recetas, Usuario, Ayuda, Pruebas, HMI alarms, eventos y animaciones | | HMI_1 | **No comprobado** |
| Nodo ROS 2 / puente.py / protocolo.py | Lado Ubuntu | informe, anexo B | **No comprobado** |

**Bloques que no pude revisar y por qué:** los marcados "No comprobado" arriba, por falta de tiempo en la sesión (no por un bloqueo técnico), salvo las pantallas HMI que no abrí y los archivos de Ubuntu, que están fuera del proyecto de TIA.
