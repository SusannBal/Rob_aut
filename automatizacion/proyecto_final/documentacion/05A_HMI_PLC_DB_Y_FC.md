# 05A · HMI, parte 1: el PLC (DB `HMI` y los dos FC nuevos)

Todo esto se hace en **TIA Portal, dentro de `PLC_1`**, antes de tocar la HMI. Sin esto, la pantalla no tendrá de dónde leer las alarmas ni las curvas.

> **Antes de empezar, lee `05_GUIA_HMI.md` (el mapa de la ventana de TIA y los nombres que uso).** Cuando digo «Inspector» me refiero a la franja de abajo de TIA (Properties / Info / Diagnostics).

## 0. Qué vas a crear y para qué

| Qué | Dónde | Para qué sirve |
| --- | --- | --- |
| Variables nuevas en el DB `HMI` [DB2] | Program blocks → `HMI` | Un solo DB con **todo lo que la pantalla escribe o necesita leer y no existe ya** en otro DB |
| `FC_HMI_Alarmas` | Program blocks (nuevo FC) | Junta las 4 alarmas Bool de `DB_Alarmas` en **una palabra** (`HMI.Alarms`), que es lo que el panel necesita para disparar alarmas |
| `FC_HMI_Animaciones` | Program blocks (nuevo FC) | Copia señales Bool (`Q1_MA`, `Q2_MB`, `M_P6`) a números 0/1, porque la **Trend view no grafica Bool** |
| `FC_HMI_Tiempos` | Program blocks (nuevo FC) | Pasa los 5 tiempos que edita la pantalla (en **ms**, tipo DInt) al formato **Time** de `DB_Ajustes`, que es lo que usa `FB_Tiempos`. Aquí viven también los elementos de las **recetas** |
| 3 redes nuevas en `Main [OB1]` | Main | Llaman a los tres FC |

**Casi todo es agregar bloques nuevos.** Los únicos cambios a lo que ya tienes: la cuarta alarma (`DB_Alarmas` + 3 redes de `FC_Alarmas`, sección 2b) y marcar como escribibles los contadores de `FB_Secuencia` (sección 2.4b); la lógica de la secuencia no cambia. Además, desde que existe `FC_HMI_Tiempos`, los 5 tiempos clave se cambian en `"HMI".T_*_ms` (o en la pantalla), **no** en `DB_Ajustes`, porque `FC_HMI_Tiempos` los reescribe en cada ciclo.

**Por qué DInt en ms y no Time:** el panel y las recetas trabajan bien con enteros; el tipo Time de S7 en pantalla es incómodo. Es lo mismo que hiciste en Ej34 (`Freno_ms` DInt → `SetPoint_Freno` Time).

---

## 1. Contenido final del DB `HMI` [DB2]

Tabla completa; lo que ya tienes está marcado «existe». Lo demás lo agregas en el Paso 2.

| # | Name | Data type | Offset | Start value | Quién escribe | Quién lee | Para qué |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `HMI_Marcha` | Bool | 0.0 | false | la HMI (botón MARCHA) | `FC_Entradas` | Marcha desde la pantalla (existe) |
| 2 | `HMI_Ciclico` | Bool | 0.1 | false | la HMI (switch CÍCLICO) | `FC_Comunicacion`, fases | Modo cíclico (existe) |
| 3 | `HMI_Reconocer` | Bool | 0.2 | false | la HMI (botón RECONOCER) | `FC_Seguridad` | Reconocer alarmas y fallas (existe) |
| 4 | `HMI_ParoSim` | Bool | 0.3 | false | solo PLCSIM / tabla de observación | `FC_Seguridad` | Emergencia simulada. **No va en la HMI de la mesa** (existe) |
| 5 | `Alarms` | Word | 2.0 | 16#0000 | `FC_HMI_Alarmas` | la HMI (alarmas discretas) | Bit 8 = emergencia, bit 9 = comunicación con el robot, bit 10 = vigilancia excedida, bit 11 = robot sin respuesta |
| 6 | `Trend_MA` | Int | 4.0 | 0 | `FC_HMI_Animaciones` | la HMI (curvas) | 1 si `Q1_MA` está activo, 0 si no |
| 7 | `Trend_MB` | Int | 6.0 | 0 | `FC_HMI_Animaciones` | la HMI (curvas) | 1 si `Q2_MB` está activo, 0 si no |
| 8 | `Trend_P6` | Int | 8.0 | 0 | `FC_HMI_Animaciones` | la HMI (curvas) | 1 si `M_P6` detecta, 0 si no |
| 9 | `T_Lectura_ms` | DInt | 10.0 | 1000 | la HMI (Ajustes / Recetas) | `FC_HMI_Tiempos` | Espera en lectura, en **ms** (posicionamiento) |
| 10 | `T_CZ_ms` | DInt | 14.0 | 1000 | la HMI | `FC_HMI_Tiempos` | Parada antes de CZ, en **ms** (posicionamiento) |
| 11 | `T_Fin_ms` | DInt | 18.0 | 1000 | la HMI | `FC_HMI_Tiempos` | Parada al final (P1), en **ms** (posicionamiento) |
| 12 | `T_Vigilancia_ms` | DInt | 22.0 | 10000 | la HMI | `FC_HMI_Tiempos` | Tiempo de vigilancia por tramo, en **ms** |
| 13 | `T_Robot_ms` | DInt | 26.0 | 15000 | la HMI | `FC_HMI_Tiempos` | Tiempo máximo de respuesta del robot, en **ms** |

Los offsets de la columna **deben coincidir** con lo que TIA muestre en la columna *Offset* del DB (Paso 2.4). Si no coinciden, no pasa nada grave: lo importante es que `Alarms` quede en una **dirección par** y los DInt también (un Word o DInt no puede empezar en un byte impar).

**Lo que NO va en el DB `HMI`** (ya existe en otro DB y la HMI lo enlaza directo): `Etapa`, `Resultado`, `CntNegras`, `CntBlancas`, `CntRecirc` (están en `DB_Secuencia`), los otros 4 tiempos `T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno` (siguen en `DB_Ajustes`, sin pantalla), `RB_Listo` y `RB_FueraDeZona` (`DB_Robot`), `AlarmaActiva` y las 3 alarmas Bool (`DB_Alarmas`), y los sensores/motores/cilindros (tabla de etiquetas). El bit del tema claro/oscuro (`Tema`) vive **dentro de la HMI**, no en el PLC.

---

## 2. Paso a paso: ampliar el DB `HMI`

### 2.1 Abrir el DB
1. Árbol del proyecto (columna de la izquierda) → `PLC_1` → **Program blocks**.
2. **Doble clic** en `HMI [DB2]`. Se abre una tabla con las columnas *Name, Data type, Offset, Start value, Retain, Accessible from HMI/OPC UA/Web API, Writable from HMI/OPC UA/Web API, Visible in HMI engineering, Setpoint, Supervision, Comment*.
   - Si **no ves la columna Offset**, el DB está con *Optimized block access* y no hay offsets: es normal y funciona igual. Salta el Paso 2.4.

### 2.2 Agregar las 9 variables nuevas (4 de la tabla, 5 tiempos)
1. En la última fila de la tabla, en la celda **Name** que dice `<Add new>`, haz clic y escribe `Alarms` → **Enter**.
2. En la celda **Data type** de esa fila haz clic: aparece una lista. Escribe `Word` y elígelo.
3. En **Start value** escribe `16#0000` → Enter.
4. En **Comment** escribe: `Alarmas del panel: bit 8 emergencia, 9 comunicación, 10 vigilancia, 11 robot sin respuesta`.
5. Haz clic en la siguiente fila `<Add new>`: Name `Trend_MA`, Data type `Int`, Start value `0`, Comment `Curva: motor MA (1 = en marcha)`.
6. Otra fila: Name `Trend_MB`, `Int`, `0`, Comment `Curva: motor MB (1 = en marcha)`.
7. Otra fila: Name `Trend_P6`, `Int`, `0`, Comment `Curva: sensor P6 (1 = detecta)`.
8. Cinco filas más, todas **Data type `DInt`** (escribe `DInt` en la celda y elígelo de la lista):

| Name | Start value | Comment |
| --- | --- | --- |
| `T_Lectura_ms` | `1000` | `Espera en lectura (ms)` |
| `T_CZ_ms` | `1000` | `Parada antes de CZ (ms)` |
| `T_Fin_ms` | `1000` | `Parada al final en P1 (ms)` |
| `T_Vigilancia_ms` | `10000` | `Vigilancia por tramo (ms)` |
| `T_Robot_ms` | `15000` | `Respuesta máxima del robot (ms)` |

9. Comentarios de las 4 que ya existían (si no los tienen): `HMI_Marcha` → `Marcha desde la pantalla (momentáneo)`; `HMI_Ciclico` → `Modo cíclico (switch)`; `HMI_Reconocer` → `Reconocer alarmas (momentáneo)`; `HMI_ParoSim` → `Emergencia simulada, solo PLCSIM`.

### 2.3 Marcar las columnas de acceso desde HMI (solo si existen)
En cada una de las 13 filas, marca **las tres casillas**: *Accessible from HMI/OPC UA/Web API*, *Writable from HMI/OPC UA/Web API* y *Visible in HMI engineering*.
(`Alarms`, `Trend_*` solo se leen en la HMI; marcar *Writable* en ellas no hace daño pero tampoco es necesario.)

### 2.4 Comprobar offsets
Con el DB abierto, mira la columna **Offset**: `HMI_Marcha` 0.0, `HMI_Ciclico` 0.1, `HMI_Reconocer` 0.2, `HMI_ParoSim` 0.3, **`Alarms` 2.0**, `Trend_MA` 4.0, `Trend_MB` 6.0, `Trend_P6` 8.0, `T_Lectura_ms` 10.0, `T_CZ_ms` 14.0, `T_Fin_ms` 18.0, `T_Vigilancia_ms` 22.0, `T_Robot_ms` 26.0. Si algún valor difiere, anótalo; no cambia nada del programa.

### 2.4b Marcar escribibles los contadores de `DB_Secuencia` (para el botón RESET CONTADORES)
1. Árbol → `FB_Secuencia` (doble clic) → en la interfaz, variables `CntNegras`, `CntBlancas`, `CntRecirc` y `Resultado` (sección **Static**) y `Etapa` (sección **Output**). **No muevas `Etapa` de sección**: se queda en Output y la HMI la lee igual desde `DB_Secuencia`.
2. En esas filas marca *Accessible from HMI/OPC UA/Web API* y *Visible in HMI engineering*; en los **tres contadores** marca también **Writable from HMI/OPC UA/Web API**. En `Etapa` y `Resultado` **deja Writable sin marcar** (la HMI nunca escribe la etapa).
3. Compila `FB_Secuencia` (**0 errores**). Esto no cambia su lógica; el botón RESET de la HMI solo escribirá 0 en esos tres contadores.

### 2.5 Compilar el DB
Clic en el DB (en el árbol) → barra de herramientas → botón **Compile** (icono de engranajes con tilde), o clic derecho → **Compile → Software (only changes)**. Debe quedar **0 errores**.

---

## 2b. Cuarta alarma: «robot sin respuesta» (cambios pequeños en `DB_Alarmas` y `FC_Alarmas`)

**Por qué:** la rúbrica del proyecto (B5, indicador 4) pide alarmas de **emergencia, comunicación con el robot, vigilancia y robot sin respuesta**: son **cuatro**. Hoy `FC_Alarmas` junta «robot no respondió a tiempo» (`Falla_Robot`) y «se perdió `RB_Listo`» (`Falla_Enlace`) en una sola alarma (`AlarmaComunicacion`). Hay que separarlas.

| Alarma | Variable en `DB_Alarmas` | La activa | Texto en la HMI |
| --- | --- | --- | --- |
| Emergencia | `AlarmaEmergencia` | `/EmergenciaOK` o etapa 98 | `Seta: parada de emergencia activada` |
| Comunicación con el robot | `AlarmaComunicacion` | `Falla_Enlace` (se perdió `RB_Listo`) | `ABB: falla de comunicación con el robot` |
| Vigilancia | `AlarmaVigilancia` | `Falla_Vigilancia` (`T_Vigilancia`) | `Mesa: tiempo de vigilancia excedido` |
| **Robot sin respuesta (nueva)** | **`AlarmaRobotSinRespuesta`** | `Falla_Robot` (`T_Robot`) | `ABB: sin respuesta a la lectura de color` |

### 2b.1 Agregar la variable al DB
1. Árbol → **Program blocks** → doble clic en `DB_Alarmas [DB15]`.
2. En la última fila `<Add new>` → Name `AlarmaRobotSinRespuesta` · Data type `Bool` · Start value `false` · Comment `El robot no respondió a la solicitud de lectura dentro de T_Robot`. Marca las tres casillas de acceso HMI (como en 2.3).
3. **Compile** el DB (0 errores).

### 2b.2 Cambiar `FC_Alarmas`
Abre `FC_Alarmas [FC6]` (doble clic). **Antes de tocar nada**, haz clic derecho en el bloque en el árbol → **Copy** y luego **Paste** en *Program blocks* (te queda una copia de respaldo `FC_Alarmas_1`; bórrala al final si todo va bien).

Redes actuales (de tu diseño): 1 `/EmergenciaOK`; 2 `Etapa==98`; 3 y 4 reconocer (R); 5 vigilancia (S); **6 `Falla_Robot` (S `AlarmaComunicacion`)**; 7 `Falla_Enlace` (S `AlarmaComunicacion`); 8 emergencia a `AlarmaActiva`; 9 y 10 comunicación/vigilancia a `AlarmaActiva`.

**Cambio 1 – Red 6:** en la **bobina `S`** de esa red, doble clic en la dirección (hoy `#AlarmaComunicacion`) y cámbiala por `"DB_Alarmas".AlarmaRobotSinRespuesta`. Título: `Robot sin respuesta: Falla_Robot activa la alarma`. Comentario: `Si el robot no responde en T_Robot se activa esta alarma (no la de comunicación).`

**Cambio 2 – Red nueva, reconocer:** inserta una red debajo de la 4 (clic derecho en la red 4 → **Insert network**). Copia el mismo contacto de condiciones de la red 3/4 (los contactos `Reconocer_Cmd`, `EmergenciaOK`, `RB_Listo` en serie, como en tu red 3) y termina con una bobina **`R` (Reset coil)** sobre `"DB_Alarmas".AlarmaRobotSinRespuesta`. Título: `Reconocer: borra robot sin respuesta`. Comentario: `Mismas condiciones que las otras alarmas: reconocer con seta sana y robot listo.`
 *Truco:* copia la red 4 entera (clic derecho en el título → **Copy**, luego **Paste** debajo) y solo cambia la dirección de la bobina `R`.

**Cambio 3 – Red nueva, alarma general:** al final, red nueva con contacto `"DB_Alarmas".AlarmaRobotSinRespuesta` y bobina **`S`** sobre `#AlarmaActiva` (`AlarmaActiva` es el Output del bloque). Copia la red de `AlarmaComunicacion` → `AlarmaActiva` y cambia solo el contacto. Título: `Alarma general: robot sin respuesta`.

**Compile** `FC_Alarmas` (0 errores; el warning de lectura propia de `AlarmaEmergencia` que ya tenías puede seguir).

### 2b.3 Repetir tus pruebas de alarmas en PLCSIM
Estas pruebas ya las hiciste y hay que **repetirlas** porque cambió `FC_Alarmas`:

| Prueba | Resultado ahora |
| --- | --- |
| Robot no responde (`T_Robot`) | `Etapa` 99, `AlarmaRobotSinRespuesta` = TRUE, `AlarmaComunicacion` = FALSE |
| Perder `RB_Listo` en marcha | `Etapa` 99, `AlarmaComunicacion` = TRUE |
| Vigilancia | `AlarmaVigilancia` = TRUE |
| Emergencia | `AlarmaEmergencia` = TRUE |
| Reconocer | todas FALSE, `AlarmaActiva` FALSE |

Si algo falla, restaura `FC_Alarmas_1` (la copia de respaldo) y avísame.

---

## 3. Crear `FC_HMI_Alarmas`

### 3.1 Crear el bloque
1. Árbol → **Program blocks** → doble clic en **Add new block**.
2. En la ventana: botón **Function (FC)** · **Name** `FC_HMI_Alarmas` · **Language** `LAD` · **Number** déjalo en Automatic · marca *Add new and open* → **OK**. Se abre el editor.
3. Título y comentario del bloque: clic derecho sobre `FC_HMI_Alarmas` en el árbol → **Properties** → pestaña **General** → *Title* = `Alarmas hacia la HMI`; *Comment* = `Junta las alarmas Bool de DB_Alarmas en la palabra HMI.Alarms. La HMI dispara cada alarma discreta con un bit de esa palabra.` → OK.
4. La interfaz del bloque (tabla de arriba del editor) se **deja vacía**: no hay Input/Output.

### 3.2 Red 1 – Alarma de emergencia (bit 8)
1. Clic en el título de la red (**Network 1**), escribe `Emergencia: AlarmaEmergencia a bit 8 de Alarms`.
2. En el campo **Comment** (justo debajo del título; si no se ve, clic en la flechita ▸ a la izquierda del título) escribe: `Cuando el PLC activa la alarma de emergencia, se enciende el bit 8; la HMI muestra «Seta: parada de emergencia activada».`
3. Panel **Instructions** (derecha, pestaña *Instructions*) → **Basic instructions → Bit logic operations**. Arrastra **`—| |—` (Normally open contact)** al riel izquierdo de la red (la línea vertical de la izquierda).
4. Arrastra **`—( )—` (Assignment)** a la derecha del contacto, sobre la línea.
5. Doble clic sobre el `<??.?>` encima del contacto y escribe `"DB_Alarmas".AlarmaEmergencia` → Enter.
6. Doble clic sobre el `<??.?>` encima de la bobina y escribe `"HMI".Alarms.%X8` → Enter.

```
 "DB_Alarmas".AlarmaEmergencia                  "HMI".Alarms.%X8
 ├────────────| |──────────────────────────────────────( )──┤
```
**Qué debes ver:** contacto y bobina en negro, sin subrayado rojo. Si la bobina queda roja, comprueba que el DB `HMI` está compilado y que escribiste `%X8` con el punto y el `%`.

### 3.3 Red 2 – Falla de comunicación (bit 9)
Mismo procedimiento. Título: `Falla de comunicación: AlarmaComunicacion a bit 9`. Comentario: `Se enciende cuando el robot no responde o se pierde RB_Listo; la HMI muestra «ABB: falla de comunicación con el robot».`
Contacto `"DB_Alarmas".AlarmaComunicacion` → bobina `"HMI".Alarms.%X9`.

### 3.4 Red 3 – Vigilancia excedida (bit 10)
Título: `Vigilancia: AlarmaVigilancia a bit 10`. Comentario: `Se enciende cuando un sensor esperado no ve la caja a tiempo (T_Vigilancia); la HMI muestra «Mesa: tiempo de vigilancia excedido».`
Contacto `"DB_Alarmas".AlarmaVigilancia` → bobina `"HMI".Alarms.%X10`.

### 3.5 Red 4 – Robot sin respuesta (bit 11)
Título: `Robot sin respuesta: AlarmaRobotSinRespuesta a bit 11`. Comentario: `Se enciende cuando el robot no responde a la lectura dentro de T_Robot; la HMI muestra «ABB: sin respuesta a la lectura de color».`
Contacto `"DB_Alarmas".AlarmaRobotSinRespuesta` → bobina `"HMI".Alarms.%X11`.

### 3.6 Compilar
Clic en el bloque → **Compile**. **0 errores, 0 warnings.**

---

## 4. Crear `FC_HMI_Animaciones`

### 4.1 Crear el bloque
Igual que 3.1 con **Name** `FC_HMI_Animaciones`. *Title* = `Copias numéricas para curvas`; *Comment* = `Convierte Q1_MA, Q2_MB y M_P6 (Bool) en números 0/1 dentro de HMI, porque la Trend view de la HMI no grafica Bool.` Interfaz vacía.

### 4.2 Redes (6): una pareja por cada señal
Cada señal usa **dos redes**: una con contacto normalmente abierto que mueve `1` y otra con contacto normalmente cerrado que mueve `0`.

**Red 1 – MA activo → 1**
- Título: `Curva MA: activo = 1`. Comentario: `Si el motor MA está activo, Trend_MA vale 1.`
- Panel Instructions → **Basic instructions → Bit logic operations** → arrastra **`—| |—`** al riel izquierdo.
- Panel Instructions → **Basic instructions → Move operations** → arrastra **MOVE** a la derecha del contacto. Aparece un cuadro con `EN`, `IN`, `OUT1`, `ENO`.
- Doble clic en el `<??.?>` del contacto: `Q1_MA`.
- Doble clic sobre `IN` del MOVE: escribe `1`.
- Doble clic sobre `OUT1`: escribe `"HMI".Trend_MA`.

```
   Q1_MA        ┌────────────┐
 ├───| |────────┤EN      ENO ├
                │ MOVE       │
          1 ────┤IN     OUT1 ├── "HMI".Trend_MA
                └────────────┘
```

**Red 2 – MA parado → 0**
- Título: `Curva MA: parado = 0`. Contacto **normalmente cerrado** (`—|/|—`, en Bit logic operations) con `Q1_MA`; MOVE con `IN` = `0` y `OUT1` = `"HMI".Trend_MA`.

**Redes 3 y 4 (MB):** igual que 1 y 2 con `Q2_MB` y `"HMI".Trend_MB`. Títulos: `Curva MB: activo = 1` y `Curva MB: parado = 0`.

**Redes 5 y 6 (P6):** igual con `M_P6` y `"HMI".Trend_P6`. Títulos: `Curva P6: detecta = 1` y `Curva P6: libre = 0`.

### 4.3 Compilar
**0 errores, 0 warnings** (puede avisar de ENO sin usar: ignóralo).

---

## 4b. Crear `FC_HMI_Tiempos`

Pasa los tiempos de la pantalla (DInt, ms) al formato **Time** de `DB_Ajustes`.

### 4b.1 Crear el bloque
Igual que 3.1 con **Name** `FC_HMI_Tiempos`. *Title* = `Tiempos de la HMI a DB_Ajustes`; *Comment* = `Convierte los tiempos editados en pantalla (DInt, ms) al tipo Time de DB_Ajustes, que leen FB_Tiempos y la secuencia.` Interfaz vacía.

### 4b.2 Redes (5, una por tiempo)
Sin contactos: la entrada de energía va directa al riel.
1. Título `Espera en lectura (ms a Time)`. Comentario: `T_Lectura = T_Lectura_ms milisegundos.`
2. Panel Instructions → **Basic instructions → Move operations** → arrastra **MOVE** directo al riel izquierdo (quedará sin contacto: se ejecuta siempre).
3. `IN` = `"HMI".T_Lectura_ms`. `OUT1` = `"DB_Ajustes".T_Lectura`.
4. **Si TIA marca el MOVE en rojo** (DInt a Time no coinciden): borra el MOVE y usa **Basic instructions → Conversion operations → T_CONV**: `IN` = `"HMI".T_Lectura_ms`, `OUT` = `"DB_Ajustes".T_Lectura`. (Es lo mismo que hiciste en Ej34.)

Repite en las otras 4 redes:

| Red | Título | `IN` | `OUT` |
| --- | --- | --- | --- |
| 2 | `Parada antes de CZ (ms a Time)` | `"HMI".T_CZ_ms` | `"DB_Ajustes".T_CZ` |
| 3 | `Parada al final P1 (ms a Time)` | `"HMI".T_Fin_ms` | `"DB_Ajustes".T_Fin` |
| 4 | `Vigilancia por tramo (ms a Time)` | `"HMI".T_Vigilancia_ms` | `"DB_Ajustes".T_Vigilancia` |
| 5 | `Respuesta del robot (ms a Time)` | `"HMI".T_Robot_ms` | `"DB_Ajustes".T_Robot` |

### 4b.3 Compilar
**0 errores.** Desde este momento esos 5 tiempos se cambian en `"HMI".T_*_ms`; si editas `DB_Ajustes.T_Lectura` a mano, el bloque lo reescribe en el siguiente ciclo.

---

## 5. Llamar los tres FC desde `Main [OB1]`

**Por qué al final de Main:** leen `Q1_MA`/`Q2_MB`, que `FC_Salidas` escribe en la red 11, y `FC_HMI_Tiempos` solo necesita ejecutarse una vez por ciclo (un ciclo de retraso en los tiempos no importa). Así `FC_Salidas` sigue siendo la última lógica del proceso.

1. Árbol → **Program blocks** → doble clic en **Main [OB1]**.
2. Baja hasta el final. Si hay una **red 12 vacía**, úsala; si no, clic derecho en la red 11 → **Insert network**.
3. Arrastra **`FC_HMI_Alarmas`** desde el árbol a esa red (suelta sobre el riel izquierdo). Aparece el bloque con `EN` y `ENO`. Título de la red: `HMI: alarmas hacia la palabra del panel`. Comentario: `Copia las alarmas de DB_Alarmas a HMI.Alarms para las alarmas discretas del panel.`
4. Inserta otra red debajo y arrastra **`FC_HMI_Animaciones`**. Título: `HMI: copias numéricas para curvas`. Comentario: `Convierte MA, MB y P6 a 0/1 para la vista de tendencias.`
5. Inserta otra red debajo y arrastra **`FC_HMI_Tiempos`**. Título: `HMI: tiempos de la pantalla a DB_Ajustes`. Comentario: `Pasa los tiempos en ms de la HMI al tipo Time de DB_Ajustes.`
6. Si quedó una red vacía al final, clic derecho en ella → **Delete**.
7. **Compile** `Main`: debe seguir en **0 errores**.

Orden final de Main: 1 Entradas, 2 Seguridad, 3 Comunicación, 4 Tiempos, 5 Fallas, 6 Secuencia, 7 Órdenes, 8 Cintas, 9 Cilindros, 10 Alarmas, 11 Salidas, **12 HMI Alarmas, 13 HMI Animaciones, 14 HMI Tiempos**.

---

## 6. Cargar y probar en PLCSIM (antes de hacer la HMI)

### 6.1 Cargar
1. Que PLCSIM esté abierto, con `Instance_1` en RUN.
2. Árbol → clic en `PLC_1` → barra superior → **Download to device** (icono con flecha hacia abajo) → en la ventana: *PG/PC interface* `PLCSIM`, *Start search* → selecciona el PLC → **Load**.
3. Si aparece **Load preview** con advertencias del DB (valores actuales), elige **Stop all** / **Consistent download** cuando lo pida → **Load** → **Finish** (marca *Start all* si aparece).

### 6.2 Tabla de pruebas (usa tu `Watch table_1`)
Agrega estas filas a la tabla de observación: `"HMI".Alarms` (formato **Hex**), `"HMI".Trend_MA`, `"HMI".Trend_MB`, `"HMI".Trend_P6`, `"HMI".T_Lectura_ms` y `"DB_Ajustes".T_Lectura`. Activa **Monitor all** (gafas, Ctrl+T) y prueba:

| Prueba | Cómo | Resultado |
| --- | --- | --- |
| Emergencia | En PLCSIM pon `I0.6` = FALSE | `"HMI".Alarms` = `16#0100` (bit 8) |
| Vigilancia | Con marcha, no des P6 hasta que venza `T_Vigilancia` | `Alarms` = `16#0400` (bit 10) |
| Comunicación | `RB_Listo` = FALSE con la mesa en marcha | `Alarms` = `16#0200` (bit 9) |
| Dos a la vez | Provoca emergencia + vigilancia | `Alarms` = `16#0500` |
| Robot sin respuesta | marcha, P6 y sin respuesta del robot hasta `T_Robot` | `Alarms` = `16#0800` (bit 11) |
| Reconocer | Normaliza y pulsa `HMI_Reconocer` | `Alarms` = `16#0000` |
| Tiempos | En la tabla pon `"HMI".T_Lectura_ms` = 2500 | `"DB_Ajustes".T_Lectura` = `T#2s_500ms` |
| Curva MB | En marcha, con `Q0.1` activo | `Trend_MB` = 1; al parar = 0 |
| Curva P6 | Activa `I0.5` | `Trend_P6` = 1 |

Si algo no coincide, **no sigas a la HMI**: revisa las redes de `FC_HMI_Alarmas` y `FC_HMI_Animaciones`.

---

## 7. Al terminar esta parte

- Árbol de `Program blocks` debe mostrar los bloques nuevos: `FC_HMI_Alarmas`, `FC_HMI_Animaciones`, `FC_HMI_Tiempos`.
- DB `HMI` con 13 variables; `DB_Alarmas` con `AlarmaRobotSinRespuesta`.
- `Main` compila con 0 errores.
- **Guarda el proyecto** (Ctrl+S).

Siguiente: [`05B_HMI_PROYECTO_Y_VARIABLES.md`](05B_HMI_PROYECTO_Y_VARIABLES.md).
