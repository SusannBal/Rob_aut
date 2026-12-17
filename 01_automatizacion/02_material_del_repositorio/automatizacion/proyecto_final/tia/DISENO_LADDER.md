> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# Diseño en Ladder (KOP), red por red

> **Actualización 5-dic:** la sección 4 (`Secuencia`, 57 redes) se reparte en varios bloques; ver `DISENO_REPARTO_SECUENCIA.md`. Las redes siguen siendo las mismas, pero viven en `FB_Tiempos`, `FC_Fallas`, `FC_Ordenes`, `FC_Fase1_Lectura`, `FC_Fase2_Desvio`, `FC_Fase3_Retiro` y `FB_Secuencia`.

Plano para armar el programa del PLC (S7-1200 CPU 1212C, TIA Portal V20, interfaz en inglés) tal como lo pide la rúbrica A: **OB1 solo llama; bloques separados para secuencia, cintas, cilindros, robot y alarmas; FB con DB de instancia, FC sin memoria; sin direcciones absolutas en la lógica; señales `PLC_`/`RB_` en un DB propio.**

Capa de E/S: ver `DISENO_FC_IO.md` (`Entradas [FC1]` copia `%I` a memorias `M_*` al inicio; `Salidas [FC7]` copia memorias a `%Q` al final; etiquetas en `tags_import_TIA.xlsx`). **En todos los bloques de abajo, la lógica usa solo las memorias `M_P1`…`M_P6`, `M_Emergencia_OK`, `M_Marcha`, `M_MA`…`M_CX` (y `HMI_*`); nunca las físicas `I1_P1`…`I8_Marcha`, `Q1_MA`…`Q6_CX`, que aparecen solo en `Entradas`/`Salidas`.** Convención de nombres de Susann: `I<n>_...` / `Q<n>_...` físicas, `M_*` en `%M100.x` (imágenes) y `%M200.x` (mandos), `HMI_*` en el Global DB `HMI` (`"HMI".HMI_Marcha`, no en `%M`).

Fuentes: `FB_Secuencia.scl` (lógica de referencia, **borrador sin compilar ni probar**), `tabla_variables.csv`, `DB_Ajustes.scl`, `grafcet/README.md`, `guia_01_requisitos.md` y `docs/guia_maestra/aprender/02_programa_por_bloques_ladder.md`.

> **Diferencia con la guía 02.** Aquella guía proponía `FB_Cinta`, `FB_Cilindro`, `FB_ComRobot`, `FB_Alarmas`. Este documento usa los nombres de bloque pedidos para la entrega (`Cintas [FC4]`, `Cilindros [FC5]`, `Comunicacion [FC3]`, `Alarmas [FC6]`, `Secuencia [FB1]`) y **sustituye** esa parte de la guía 02. La numeración de etapas (0, 10 a 72, 98, 99) es la misma del SCL y del GRAFCET.

Convenciones de este documento:

- `—[ A ]—` contacto NA, `—[/A]—` contacto NC, `( X )` bobina, `(S X)` / `(R X)` set / reset, `[P]` flanco, `[CMP ==]` comparador, `[MOVE a → b]`, `[ADD]`.
- `Etapa==10` significa comparador `==` de Int entre `Etapa` y la constante 10.
- **SUPUESTO** = no confirmado. Todos están reunidos en la sección 9.
- Los nombres de tipos TIA en inglés: `Bool`, `Int`, `DInt`, `Time`, `R_TRIG`, `TON_TIME`.

---

## 0. Arquitectura y flujo de datos

| Bloque | Tipo | Memoria | Función |
| --- | --- | --- | --- |
| `Main [OB1]` | OB | no | Solo llama, en este orden |
| `Entradas` | FC | no | Primero en OB1: copia `I1_P1`…`I6_P6`, `I7_Emergencia_NC`, `I8_Marcha` (esta en paralelo con `HMI_Marcha`) a `M_P1`…`M_P6`, `M_Emergencia_OK`, `M_Marcha` |
| `Seguridad [FC2]` | FC | no | `EmergenciaOK`, mando de marcha y de reconocer. **Bloque extra** (no está en tu lista de cinco, pero la guía 02 ya lo tenía y evita lógica en OB1) |
| `Comunicacion` | FC | no | Interpreta los `RB_Res*` (un único resultado, dos a la vez = no seguro) y genera las señales `PLC_*` |
| `Secuencia` + `DB_Secuencia` | FB | sí (etapa, flancos, temporizadores, contadores) | Máquina de etapas, tiempos y órdenes |
| `Cintas` | FC | no | Convierte `MA_Orden`/`MB_Orden`/`MC_Orden` en mandos `M_MA`/`M_MB`/`M_MC` con enclavamientos |
| `Cilindros` | FC | no | Ídem para los mandos `M_CW`/`M_CZ`/`M_CX` |
| `Alarmas` | FC | no (la memoria vive en `DB_Alarmas`) | Alarmas de emergencia, vigilancia y comunicación, enclavadas hasta reconocer |
| `Salidas` | FC | no | Último en OB1: copia `M_MA`…`M_CX` a `Q1_MA`…`Q6_CX` físicas, con bloqueo si `EmergenciaOK` = 0 |

Bloques de datos (todos con **acceso optimizado**):

| DB | Contenido |
| --- | --- |
| `DB_Ajustes` | Ya existe en `DB_Ajustes.scl`: 9 tiempos tipo `Time` |
| `DB_Robot` | `PLC_CajaEnLectura`, `PLC_ModoCiclico`, `PLC_ResultadoRecibido`, `PLC_Emergencia`, `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `RB_RetiroCompleto`, `RB_FueraDeZona` (todos Bool, con comentario) |
| `DB_Alarmas` | `AlarmaEmergencia`, `AlarmaComunicacion`, `AlarmaVigilancia`, `AlarmaActiva` (Bool). Es la memoria de `Alarmas` |
| `HMI` | `HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`, `HMI_ParoSim` (Bool; *Accessible/Writable/Visible in HMI*). Se accede como `"HMI".HMI_Marcha` etc. |
| `DB_Secuencia` | DB de instancia de `Secuencia` (lo crea TIA al llamar el FB) |

Las E/S físicas (`I1_P1`…`I6_P6`, `I8_Marcha`, `I7_Emergencia_NC`, `Q1_MA`…`Q6_CX`) solo las usan `Entradas` y `Salidas`; el resto del programa usa sus memorias `M_*` (imágenes `%M100.0`–`%M100.7`, mandos `%M200.0`–`%M200.5`; MB0/MB1 quedan para sus relojes y sistema). Las marcas del HMI (`HMI_*`, `Sim_*`) siguen en la tabla estándar. Las direcciones aparecen solo en esa tabla. **No hace falta `DB_Mesa`**: no se pueden poner E/S físicas en un DB.

Flujo por ciclo de scan:

```
Main
 1 Entradas    : I1_P1..I6_P6, I7_Emergencia_NC, I8_Marcha (+HMI_Marcha) -> M_P1..M_P6, M_Emergencia_OK, M_Marcha
 2 Seguridad   : M_Emergencia_OK, HMI_ParoSim, M_Marcha, HMI_Reconocer
                    -> EmergenciaOK, Marcha_Cmd, Reconocer_Cmd            (Temp de OB1)
 3 Comunicacion: Etapa, Ciclico, EmergenciaOK, RB_Res*  
                    -> PLC_* (DB_Robot), NumResultados, ResultadoLeido     (Temp de OB1)
 4 Secuencia   : M_P1..M_P6, mandos, RB_*, T_* (DB_Ajustes)
                    -> MA_Orden..CX_Orden, Etapa, Resultado, Cnt*, Falla_*
 5 Cintas      : MA_Orden..MC_Orden, CW_Orden..CX_Orden, EmergenciaOK, M_CW/M_CZ/M_CX
                    -> M_MA, M_MB, M_MC
 6 Cilindros   : CW_Orden..CX_Orden, EmergenciaOK, RB_FueraDeZona, M_MA/M_MB/M_MC
                    -> M_CW, M_CZ, M_CX
 7 Alarmas     : EmergenciaOK, Etapa, Falla_*, Reconocer_Cmd, RB_Listo
                    -> DB_Alarmas
 8 Salidas     : M_MA..M_CX, EmergenciaOK -> Q1_MA..Q6_CX (%Q, ultima llamada)
```

Notas de diseño:

- **Retardo de un scan.** `Comunicacion` se llama antes de la secuencia, así que usa la `Etapa` del scan anterior. Las señales `PLC_*` salen un scan (unos ms) después del cambio de etapa. No afecta al protocolo.
- **Prioridad cilindro sobre cinta**, igual que el SCL: si hay orden de algún cilindro, las cintas se bloquean; los cilindros solo se bloquean si una cinta está realmente energizada.
- **Los temporizadores de vigilancia (`tVig`, `tRobot`) están dentro de `Secuencia`**, porque dependen de `Etapa` y los FC no tienen memoria. `Alarmas` recibe sus disparos (`Falla_*`) y se encarga de enclavar, mostrar y reconocer. Variante si el docente quiere los temporizadores "en Alarmas": pasar `tVig`/`tRobot` como `InOut` tipo `TON_TIME` desde un DB global. **No verificado en TIA** que un FC acepte una instancia de parámetro para `TON_TIME`; por eso no es el diseño base.
- **Instancias en FB.** `R_TRIG` y `TON_TIME` se declaran en **Static** y se insertan como *Multi-instance* (al soltar la instrucción TIA pregunta *Single instance / Multi-instance*, elige *Multi-instance*). Así `Secuencia` necesita un único DB.

---

## 1. `Main`

**Interfaz.** Input: la que crea TIA (`Initial_Call`, `Remanence`). **Temp** (solo cables entre llamadas, no son lógica):

| Temp | Tipo | Lo escribe | Lo lee |
| --- | --- | --- | --- |
| `EmergenciaOK` | Bool | `Seguridad` | `Comunicacion`, `Secuencia`, `Cintas`, `Cilindros`, `Alarmas`, `Salidas` |
| `Marcha_Cmd` | Bool | `Seguridad` | `Secuencia` |
| `Reconocer_Cmd` | Bool | `Seguridad` | `Secuencia`, `Alarmas` |
| `NumResultados` | Int | `Comunicacion` | `Secuencia` |
| `ResultadoLeido` | Int | `Comunicacion` | `Secuencia` |

Redes (una llamada por red, todas con EN sin condición; **cero contactos propios**):

| Red | Título | Llamada | Comentario |
| --- | --- | --- | --- |
| 1 | Leer entradas | `Entradas` | Primero: copia las entradas físicas a memorias `M_*`. Congela el estado del scan. |
| 2 | Seguridad | `Seguridad` | Se ejecuta antes que la lógica para que la emergencia mande. |
| 3 | Comunicación con el robot | `Comunicacion` | Traduce las señales RB_ y publica las PLC_. |
| 4 | Secuencia | `Secuencia`, DB `DB_Secuencia` | Máquina de etapas: un solo paso activo. |
| 5 | Cintas | `Cintas` | Aplica enclavamientos a las órdenes de motor. |
| 6 | Cilindros | `Cilindros` | Aplica enclavamientos a las órdenes de cilindro. |
| 7 | Alarmas | `Alarmas` | Enclava y reconoce alarmas. |
| 8 | Escribir salidas | `Salidas` (`EmergenciaOK`) | Último: copia `M_MA`…`M_CX` a las salidas físicas; con emergencia las pone a 0. |

Cableado de parámetros (símbolos; la tabla es la llamada de cada bloque):

- `Entradas`: sin parámetros (`I1_P1`…`I6_P6`, `I7_Emergencia_NC`, `I8_Marcha` → `M_P1`…`M_P6`, `M_Emergencia_OK`, `M_Marcha`).
- `Seguridad`: `M_Emergencia_OK`, `HMI_ParoSim`, `M_Marcha`, `HMI_Reconocer` → `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd`.
- `Comunicacion`: `"DB_Secuencia".Etapa`, `HMI_Ciclico`, `EmergenciaOK`, `"DB_Robot".RB_ResNegro/RB_ResBlanco/RB_ResNoSeguro` → `"DB_Robot".PLC_CajaEnLectura`, `PLC_ModoCiclico`, `PLC_ResultadoRecibido`, `PLC_Emergencia`, `NumResultados`, `ResultadoLeido`.
- `Secuencia`: ver sección 4.
- `Cintas`: `"DB_Secuencia".MA_Orden/MB_Orden/MC_Orden/CW_Orden/CZ_Orden/CX_Orden`, `EmergenciaOK`, `M_CW`, `M_CZ`, `M_CX` → `M_MA`, `M_MB`, `M_MC` y `Rechazo` (esta última puede quedar sin conectar o ir a un Temp de OB1).
- `Cilindros`: órdenes de cilindro, `EmergenciaOK`, `"DB_Robot".RB_FueraDeZona`, `M_MA`, `M_MB`, `M_MC` → `M_CW`, `M_CZ`, `M_CX`.
- `Salidas`: `EmergenciaOK` (lee `M_MA`…`M_CX`, escribe `Q1_MA`…`Q6_CX`).
- `Alarmas`: `EmergenciaOK`, `"DB_Secuencia".Etapa`, `"DB_Secuencia".Falla_Vigilancia/Falla_Robot/Falla_Enlace`, `Reconocer_Cmd`, `"DB_Robot".RB_Listo` → `"DB_Alarmas".*`.

**Orden obligatorio de llamadas:** `Entradas` primera y `Salidas` última; `Cintas` antes que `Cilindros` (el segundo lee `M_MA/M_MB/M_MC` ya actualizadas en este scan).

---

## 2. `Seguridad`

| Sección | Nombre | Tipo | Comentario |
| --- | --- | --- | --- |
| Input | `M_Emergencia_OK` | Bool | Copia (de `Entradas`) del contacto NC de la seta: 1 = sana, 0 = accionada o cable cortado |
| Input | `HMI_ParoSim` | Bool | Paro simulado, solo PLCSIM |
| Input | `M_Marcha` | Bool | Imagen de marcha: pulsador verde NA o `HMI_Marcha` (el OR lo hace `Entradas`) |
| Input | `HMI_Reconocer` | Bool | Reconocer desde la pantalla (momentáneo) |
| Output | `EmergenciaOK` | Bool | 1 = emergencia liberada |
| Output | `Marcha_Cmd` | Bool | Marcha física o de pantalla (ya unidas en `M_Marcha`) |
| Output | `Reconocer_Cmd` | Bool | Reconocimiento de alarma |
| Temp | (ninguna) | | |

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 1 | Seta NC sana | `—[ M_Emergencia_OK ]—[/HMI_ParoSim]—( EmergenciaOK )` | La seta es NC: con 1 está sana; si se pulsa o se corta el cable pasa a 0 y todo se detiene. No se invierte por software. `HMI_ParoSim` solo existe para PLCSIM. |
| 2 | Marcha | `—[ M_Marcha ]—( Marcha_Cmd )` | `M_Marcha` ya es `I8_Marcha` OR `HMI_Marcha` (red 8 de `Entradas`). El flanco se detecta dentro de `Secuencia`. |
| 3 | Reconocer | `—[ HMI_Reconocer ]—( Reconocer_Cmd )` | Solo desde la pantalla. **SUPUESTO**: no hay pulsador físico de reconocer confirmado. |

Advertencias:

- La emergencia por el PLC es **señal de proceso**. El corte cableado o relé de seguridad lo define el docente (guía 01, sección 2).
- **SUPUESTO:** `I7_Emergencia_NC` = `%I0.6` y `I8_Marcha` = `%I0.7` (`I7_Emergencia_NC`/`I8_Marcha`, copiadas por `Entradas` a `M_Emergencia_OK`/`M_Marcha`). El informe de visita los registra al revés (I0.6 pulsador verde/reset, I0.7 emergencia). Si en la mesa I0.6 resulta ser un NA, `EmergenciaOK` valdrá 0 en reposo y nada arranca: es el síntoma. Se corrige cambiando **solo las direcciones de `I7_Emergencia_NC`/`I8_Marcha` en la tabla de variables** (el nombre numerado `I7`/`I8` se puede conservar o intercambiar con ellas).
- Antes de entregar o de probar en la mesa, quita `HMI_ParoSim` de la red 1 (o déjalo, pero con valor fijo 0 desde el HMI de la mesa). La tabla lo marca "no usar en la mesa".

---

## 3. `Comunicacion`

Los datos viven en `DB_Robot`. El enlace Ethernet real (TSEND_C/TRCV_C, Modbus TCP o acceso S7 desde Python) **no está definido** y va en otro bloque aparte que solo lee y escribe `DB_Robot`. Hasta que exista, las señales `RB_*` se fuerzan a mano en una tabla de observación (sección 8).

| Sección | Nombre | Tipo | Comentario |
| --- | --- | --- | --- |
| Input | `Etapa` | Int | Etapa actual de `DB_Secuencia` |
| Input | `Ciclico` | Bool | Selector de modo cíclico (HMI) |
| Input | `EmergenciaOK` | Bool | 1 = sana |
| Input | `RB_ResNegro` | Bool | Resultado negro del robot |
| Input | `RB_ResBlanco` | Bool | Resultado blanco |
| Input | `RB_ResNoSeguro` | Bool | Resultado no seguro |
| Output | `PLC_CajaEnLectura` | Bool | Solicitud de lectura (etapa 20) |
| Output | `PLC_ResultadoRecibido` | Bool | Acuse (etapa 21) |
| Output | `PLC_ModoCiclico` | Bool | Modo cíclico activo |
| Output | `PLC_Emergencia` | Bool | Aviso de emergencia |
| Output | `NumResultados` | Int | Cuántos `RB_Res*` están activos (0 a 3) |
| Output | `ResultadoLeido` | Int | 0 ninguno, 1 negro, 2 blanco, 3 no seguro (o dos a la vez) |
| Temp | (ninguna) | | |

En OB1 las cuatro salidas `PLC_*` se conectan a las variables de `DB_Robot`.

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 1 | Solicitud de lectura | `—[Etapa==20]—( PLC_CajaEnLectura )` | Con la caja detenida en lectura se pide al ABB el color. Baja al guardar el resultado. |
| 2 | Acuse | `—[Etapa==21]—( PLC_ResultadoRecibido )` | Resultado guardado. Dura hasta que el ABB borra el suyo. |
| 3 | Modo cíclico | `—[ Ciclico ]—( PLC_ModoCiclico )` | Se informa al ABB para que no retire cajas. |
| 4 | Aviso de emergencia | `—[/EmergenciaOK]—+—( PLC_Emergencia )` con rama paralela `—[Etapa==98]—` | Aviso inmediato al robot; sigue activo en la etapa 98 hasta rearmar. |
| 5 | Poner a cero | `—[MOVE 0 → NumResultados ]` y `[MOVE 0 → ResultadoLeido ]` (EN sin condición, un MOVE con OUT1 y OUT2) | Los parámetros de un FC no se conservan: se inicializan en cada llamada. |
| 6 | Contar resultados activos | Tres redes: `—[ RB_ResNegro ]—[ADD Int: NumResultados + 1 → NumResultados]`; igual con `RB_ResBlanco`; igual con `RB_ResNoSeguro` | Cuenta cuántos resultados hay a la vez. Con más de uno se trata como no seguro. |
| 7 | Resultado único | Cuatro redes: `[NumResultados==1]—[ RB_ResNegro ]—[MOVE 1 → ResultadoLeido]`; `...[ RB_ResBlanco ]— [MOVE 2 → ...]`; `...[ RB_ResNoSeguro ]—[MOVE 3 → ...]`; `[NumResultados>1]—[MOVE 3 → ResultadoLeido]` | Un solo resultado válido pasa tal cual; dos o más a la vez son no seguro (enunciado, p. 8). |

Comentarios para el informe: `Secuencia` solo guarda `ResultadoLeido` en la etapa 20, así que un `RB_Res*` que llegue fuera de esa etapa se ignora (pero sí cuenta en `NumResultados` para el acuse de la etapa 21).

**SUPUESTO sobre el nodo ROS.** (a) El ABB/ROS no publica un resultado hasta ver `PLC_CajaEnLectura = 1`; si dejara uno viejo activo, la etapa 20 lo aceptaría en el primer scan. (b) Tras ver `PLC_ResultadoRecibido = 1`, el nodo borra su resultado. (c) El bloque Ethernet pone `RB_Listo = 0` si se pierde el enlace; el enunciado no define latido, así que esa conversión "enlace perdido a RB_Listo = 0" hay que programarla en el bloque Ethernet.

---

## 4. `Secuencia` (el cerebro)

### 4.1 Interfaz

| Sección | Nombre | Tipo | Comentario |
| --- | --- | --- | --- |
| Input | `P1`…`P6` | Bool | Sensores (6 entradas). En OB1 se conectan a `M_P1`…`M_P6`, nunca a `%I` |
| Input | `Marcha_Cmd` | Bool | De `Seguridad` |
| Input | `Reconocer_Cmd` | Bool | De `Seguridad` |
| Input | `EmergenciaOK` | Bool | 1 = sana |
| Input | `Ciclico` | Bool | Modo cíclico |
| Input | `RB_Listo` | Bool | Robot listo |
| Input | `RB_RetiroCompleto` | Bool | El ABB terminó el retiro |
| Input | `RB_FueraDeZona` | Bool | Brazo fuera de la zona de CW |
| Input | `NumResultados` | Int | De `Comunicacion` |
| Input | `ResultadoLeido` | Int | De `Comunicacion` |
| Input | `T_Lectura`, `T_CZ`, `T_Fin`, `T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`, `T_Vigilancia`, `T_Robot` | Time | Desde `DB_Ajustes` |
| Output | `MA_Orden`, `MB_Orden`, `MC_Orden` | Bool | Orden de marcha de cada cinta |
| Output | `CW_Orden`, `CZ_Orden`, `CX_Orden` | Bool | Orden de empuje de cada cilindro |
| Output | `Etapa` | Int | Etapa activa (0, 10 a 72, 98, 99) |
| Output | `Resultado` | Int | 0 ninguno, 1 negro, 2 blanco, 3 no seguro |
| Output | `CntNegras`, `CntBlancas`, `CntRecirc` | DInt | Contadores para el HMI |
| Output | `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace` | Bool | Pulso de un scan al entrar en falla (etapa 99) |
| InOut | (ninguno) | | |
| Static | `Ruta` | Int | 2 = ruta blanca (hacia MA), 3 = ruta dudosa (hacia CZ) |
| Static | `rMarcha`, `rReconocer`, `rP1`, `rP2`, `rP3`, `rP6` | R_TRIG | Flancos (multi-instancia) |
| Static | `tLect`, `tCZp`, `tFin`, `tCW`, `tCZe`, `tCX`, `tRet`, `tVig`, `tRobot` | TON_TIME | Temporizadores (multi-instancia) |
| Temp | `EtapaNueva` | Int | Etapa que se escribirá al final del scan |
| Temp | `FallaDet` | Bool | Se detectó una falla en este scan |
| Temp | `Opera` | Bool | Marcha normal: sin emergencia ni falla en este scan |

Al crear el FB: **Properties > General > desmarca "Retain"** en `Etapa`, `Resultado` y `Ruta` (valor inicial 0) para que tras un corte de energía arranque en reposo (decisión mía, **SUPUESTO**: el SCL no lo define). Los contadores quedan no retentivos, como en `DB_Ajustes`.

### 4.2 Técnica Ladder para "un solo paso por scan"

El SCL usa `CASE`, que ejecuta una sola etapa por scan. En Ladder, si cada red hace `MOVE n → Etapa` directamente, las redes de abajo verían la etapa nueva y la secuencia correría varias etapas en un scan (y se saltaría las salidas intermedias). Por eso:

1. La red 1 copia `Etapa` a `EtapaNueva`.
2. **Todas** las condiciones de etapa comparan contra `Etapa` (que no cambia durante el scan).
3. **Todas** las transiciones escriben en `EtapaNueva`.
4. Las redes de falla y de emergencia escriben al final, así ganan.
5. La última red hace `MOVE EtapaNueva → Etapa`.

Esto además garantiza "un solo paso activo" (rúbrica A3): `Etapa` es un único Int.

### 4.3 Redes

Cada red lleva título y comentario (rúbrica A2). Escribo la condición; todas las transiciones llevan implícito `—[Etapa==N]—` y `—[ Opera ]—` salvo que se indique otra cosa.

**Preparación**

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 1 | Copia de etapa | `[MOVE Etapa → EtapaNueva]` (EN sin condición) | Las transiciones escriben en EtapaNueva; Etapa cambia solo al final. |
| 2 a 7 | Flanco de Marcha_Cmd, Reconocer_Cmd, P1, P2, P3, P6 | Seis redes: caja `R_TRIG` multi-instancia (`rMarcha`, `rReconocer`, `rP1`, `rP2`, `rP3`, `rP6`) con `CLK` = señal (`P1`, `P2`, `P3`, `P6` del FB = `M_P1`, `M_P2`, `M_P3`, `M_P6`) | Flancos ascendentes. Se evalúan siempre: así no se pierde un pulso corto. |

**Temporizadores** (una red por TON, con su comentario). `IN` es la condición; la salida `Q` se usa como contacto `<inst>.Q`.

| Red | Instancia | `IN` | `PT` | Comentario sugerido |
| --- | --- | --- | --- | --- |
| 8 | `tLect` | `Etapa==11` | `T_Lectura` | Posicionamiento en lectura después de P6. |
| 9 | `tCZp` | `Etapa==41` | `T_CZ` | Posicionamiento frente a CZ después de P3. |
| 10 | `tFin` | `Etapa==62` | `T_Fin` | Parada final junto a MA después de P1. |
| 11 | `tCW` | `Etapa==31` y `RB_FueraDeZona` | `T_CW` | Duración del empuje de CW; solo corre con el brazo fuera de zona. |
| 12 | `tCZe` | `Etapa==50` | `T_CZ_empuje` | Duración del empuje de CZ. |
| 13 | `tCX` | `Etapa==71` | `T_CX` | Duración del empuje de CX. |
| 14 | `tRet` | `Etapa==32` o `==51` o `==72` | `T_Retorno` | Espera de retorno del cilindro (sin finales de carrera). |
| 15 | `tVig` | `Etapa==10` o `==40` o `==60` o `==61` o (`Etapa==31` y no `RB_FueraDeZona`) | `T_Vigilancia` | Vigilancia: cinta en marcha esperando su sensor, o CW esperando brazo fuera de zona. |
| 16 | `tRobot` | `Etapa==20` o `==21` o `==30` | `T_Robot` | Tiempo máximo del robot, desde la solicitud hasta el retiro. |

Los temporizadores se reinician solos al bajar `IN` (al salir de la etapa).

**Detección de fallas y emergencia** (se calculan antes de las transiciones; la emergencia manda sobre la falla)

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 17 | Falla de vigilancia | `—[ EmergenciaOK ]—[Etapa<>98]—[Etapa<>99]—[ tVig.Q ]—( Falla_Vigilancia )` | Caja atascada o sensor muerto. Sin emergencia y fuera de 98/99. |
| 18 | Falla de robot | `—[ EmergenciaOK ]—[Etapa<>98]—[Etapa<>99]—[/ tVig.Q ]—[ tRobot.Q ]—( Falla_Robot )` | Venció T_Robot sin respuesta. |
| 19 | Falla de enlace | `—[ EmergenciaOK ]—[Etapa<>98]—[Etapa<>99]—[/ tVig.Q ]—[/ tRobot.Q ]—[Etapa<>0]—[/ RB_Listo ]—( Falla_Enlace )` | Pérdida de RB_Listo con la mesa en marcha. En reposo solo impide arrancar. |
| 20 | Hay falla | `—[ Falla_Vigilancia ]—+—( FallaDet )` con ramas paralelas `Falla_Robot`, `Falla_Enlace` | Resumen de las tres fallas para bloquear órdenes en este scan. |
| 21 | Marcha normal | `—[ EmergenciaOK ]—[/ FallaDet ]—( Opera )` | Habilita transiciones y órdenes. Con emergencia o falla, este scan no avanza ni ordena. |

Cada `Falla_*` es una bobina simple, que se reescribe en cada scan. Dura un solo scan porque al escribir 99 en `Etapa` la condición `Etapa<>99` deja de cumplirse (y `tVig`/`tRobot` pierden su `IN`). `Alarmas` la enclava. El SCL usa `ELSIF`, es decir una causa por vez: las exclusiones `/tVig.Q`, `/tRobot.Q` de las redes 18 y 19 lo reproducen.

**Transiciones normales** (condición implícita: `Etapa==N` y `Opera`)

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 22 | E0 a E1 Marcha | `[Etapa==0]—[Opera]—[ rMarcha.Q ]—[ RB_Listo ]—[MOVE 0 → Resultado, MOVE 10 → EtapaNueva]` | Marcha con emergencia liberada y robot listo. La siguiente caja exige una marcha nueva. |
| 23 | E1 llega a P6 | `[Etapa==10]—[Opera]—[ rP6.Q ]—[MOVE 11 → EtapaNueva]` | P6 detecta la caja; empieza el posicionamiento. |
| 24 | E1 posicionada | `[Etapa==11]—[Opera]—[ tLect.Q ]—[MOVE 0 → Resultado, MOVE 20 → EtapaNueva]` | Caja detenida frente al robot: se pide la lectura. |
| 25 | E2 guardar resultado | `[Etapa==20]—[Opera]—[ResultadoLeido<>0]—[MOVE ResultadoLeido → Resultado, MOVE 21 → EtapaNueva]` | Se guarda un único resultado (dos a la vez ya llegan como 3). Pasa al acuse. |
| 26 | E2 acuse, negro cíclico | `[Etapa==21]—[Opera]—[NumResultados==0]—[Resultado==1]—[ Ciclico ]—[ADD DInt: CntNegras+1 → CntNegras, MOVE 2 → Ruta, MOVE 31 → EtapaNueva]` | **SUPUESTO (pendiente con el docente):** el negro en modo cíclico sigue la ruta blanca, el ABB no lo retira y se cuenta aquí. |
| 27 | E2 acuse, negro normal | `[Etapa==21]—[Opera]—[NumResultados==0]—[Resultado==1]—[/ Ciclico ]—[MOVE 30 → EtapaNueva]` | El robot retira la caja negra. |
| 28 | E2 acuse, blanco | `[Etapa==21]—[Opera]—[NumResultados==0]—[Resultado==2]—[MOVE 2 → Ruta, MOVE 31 → EtapaNueva]` | Blanca va por la ruta de retiro manual. |
| 29 | E2 acuse, no seguro | `[Etapa==21]—[Opera]—[NumResultados==0]—[Resultado==3]—[MOVE 3 → Ruta, MOVE 31 → EtapaNueva]` | Dudosa: recircular y volver a leer. |
| 30 | E3N retiro negro | `[Etapa==30]—[Opera]—[ RB_RetiroCompleto ]—[ RB_FueraDeZona ]—[ADD DInt: CntNegras+1 → CntNegras, MOVE 0 → EtapaNueva]` | Fin de ciclo negro normal: retiro confirmado y brazo fuera de zona. |
| 31 | E3T CW terminó | `[Etapa==31]—[Opera]—[ tCW.Q ]—[MOVE 32 → EtapaNueva]` | CW empujó el tiempo configurado. |
| 32 | CW retorna, ruta dudosa | `[Etapa==32]—[Opera]—[ tRet.Q ]—[Ruta==3]—[MOVE 40 → EtapaNueva]` | Cilindro retraído; MC lleva la caja a P3. |
| 33 | CW retorna, ruta blanca | `[Etapa==32]—[Opera]—[ tRet.Q ]—[Ruta==2]—[MOVE 60 → EtapaNueva]` | Cilindro retraído; MC y MA juntas. |
| 34 | E4D llega a P3 | `[Etapa==40]—[Opera]—[ rP3.Q ]—[MOVE 41 → EtapaNueva]` | P3 detecta la caja en cinta 3. |
| 35 | E4D posicionada | `[Etapa==41]—[Opera]—[ tCZp.Q ]—[MOVE 50 → EtapaNueva]` | Caja frente a CZ. |
| 36 | E5D CZ terminó | `[Etapa==50]—[Opera]—[ tCZe.Q ]—[MOVE 51 → EtapaNueva]` | CZ devolvió la caja a cinta 2 (entre P4 y P5). |
| 37 | CZ retorna: recirculación | `[Etapa==51]—[Opera]—[ tRet.Q ]—[ADD DInt: CntRecirc+1 → CntRecirc, MOVE 10 → EtapaNueva]` | Recirculación contada; vuelve a leer sin marcha nueva. |
| 38 | E4B llega a P2 | `[Etapa==60]—[Opera]—[ rP2.Q ]—[MOVE 61 → EtapaNueva]` | MC se detiene; sigue MA. P3 se ignora con CZ retraído. |
| 39 | MA llega a P1 | `[Etapa==61]—[Opera]—[ rP1.Q ]—[MOVE 62 → EtapaNueva]` | P1 inicia la parada final. |
| 40 | E5B parada final | `[Etapa==62]—[Opera]—[ tFin.Q ]—[MOVE 70 → EtapaNueva]` | Caja junto a MA. |
| 41 | E5B cíclico | `[Etapa==70]—[Opera]—[ Ciclico ]—[MOVE 71 → EtapaNueva]` | En cíclico la caja vuelve por CX. |
| 42 | E5B normal, blanca | `[Etapa==70]—[Opera]—[/ Ciclico ]—[Resultado==2]—[ADD DInt: CntBlancas+1 → CntBlancas, MOVE 0 → EtapaNueva]` | Fin de ciclo; retiro manual. |
| 43 | E5B normal, otro | `[Etapa==70]—[Opera]—[/ Ciclico ]—[Resultado<>2]—[MOVE 0 → EtapaNueva]` | Si el modo cíclico se apagó durante el recorrido de una negra ya contada, termina sin contar otra vez. |
| 44 | CX terminó | `[Etapa==71]—[Opera]—[ tCX.Q ]—[MOVE 72 → EtapaNueva]` | CX devolvió la caja al inicio de cinta 2. |
| 45 | CX retorna | `[Etapa==72]—[Opera]—[ tRet.Q ]—[MOVE 10 → EtapaNueva]` | Nueva vuelta sin marcha nueva. |

Comentario común de cada transición, según la guía 02: "De etapa X a Y cuando Z. Solo avanza con la etapa actual (un solo paso activo)".

**Salidas lógicas** (órdenes; todas con `Opera`, así que en el scan de la emergencia o la falla ya salen en 0)

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 46 | MA pide marcha | `[Etapa==60 ∥ 61 ∥ 62]—[Opera]—( MA_Orden )` | Cinta 1 hacia el retiro manual. |
| 47 | MB pide marcha | `[Etapa==10 ∥ 11]—[Opera]—( MB_Orden )` | Cinta 2 hacia el robot; sigue durante el posicionamiento. |
| 48 | MC pide marcha | `[Etapa==40 ∥ 41 ∥ 60]—[Opera]—( MC_Orden )` | Cinta 3: a P3 en recirculación; en la ruta blanca hasta P2. |
| 49 | CW pide empuje | `[Etapa==31]—[Opera]—[ RB_FueraDeZona ]—( CW_Orden )` | CW solo empuja con el brazo fuera de zona. |
| 50 | CZ pide empuje | `[Etapa==50]—[Opera]—( CZ_Orden )` | Devuelve la caja a cinta 2. |
| 51 | CX pide empuje | `[Etapa==71]—[Opera]—( CX_Orden )` | Devuelve la caja al inicio de cinta 2 (modo cíclico). |

**Estados terminales y rearme**

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 52 | Rearme de emergencia | `[Etapa==98]—[ EmergenciaOK ]—[ rReconocer.Q ]—[MOVE 0 → EtapaNueva]` | Rearme = desenclavar + retirar caja + reconocer. La siguiente caja exige una marcha nueva. |
| 53 | Rearme de falla | `[Etapa==99]—[ EmergenciaOK ]—[ rReconocer.Q ]—[ RB_Listo ]—[MOVE 0 → EtapaNueva]` | Reconocer con la causa resuelta y el robot listo. |
| 54 | Etapa inválida | `[Etapa<0 ∥ Etapa>99 ∥ otros valores no usados]—[MOVE 99 → EtapaNueva]` | Equivale al `ELSE` del SCL. Opcional, pero útil si alguien fuerza `Etapa` desde la tabla de observación. Basta con `<0` y `>99` más los huecos que quieras. |
| 55 | Falla manda | `[ FallaDet ]—[MOVE 99 → EtapaNueva]` | Falla de vigilancia, robot o enlace: etapa 99. |
| 56 | Emergencia manda | `[/ EmergenciaOK ]—[Etapa<>98]—[MOVE 98 → EtapaNueva]` | La emergencia gana sobre todo (se escribe después de las demás). |
| 57 | Aplicar etapa | `[MOVE EtapaNueva → Etapa]` (EN sin condición) | Única red que modifica `Etapa`. Debe ser la **última** del bloque. |

Redes 52 a 56 van después de todas las transiciones normales. La red 56 (emergencia) escribe `EtapaNueva` en último lugar, así que gana sobre la falla (55) y sobre todo lo demás; la red 57 es la última del bloque.

---

## 5. `Cintas`

| Sección | Nombre | Tipo | Comentario |
| --- | --- | --- | --- |
| Input | `MA_Orden`, `MB_Orden`, `MC_Orden` | Bool | Órdenes de marcha de la secuencia |
| Input | `CW_Orden`, `CZ_Orden`, `CX_Orden` | Bool | Órdenes de empuje (para bloquear cintas) |
| Input | `CW_Salida`, `CZ_Salida`, `CX_Salida` | Bool | Estado actual de las órdenes de cilindro (`M_CW`, `M_CZ`, `M_CX`) |
| Input | `EmergenciaOK` | Bool | 1 = sana |
| Output | `Mando_MA`, `Mando_MB`, `Mando_MC` | Bool | Órdenes de motor ya con enclavamientos (parámetros locales del bloque, no etiquetas globales). En OB1 se conectan a `M_MA`, `M_MB`, `M_MC` (las pasa a `%Q` `Salidas`) |
| Output | `Rechazo` | Bool | Hay orden de cinta pero el permiso la bloquea (diagnóstico) |
| Temp | `PermisoCintas` | Bool | Permiso general |

En OB1 las salidas `Mando_MA`, `Mando_MB`, `Mando_MC` se conectan a `M_MA`, `M_MB`, `M_MC`; `CW_Salida` etc. a `M_CW`, `M_CZ`, `M_CX`.

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 1 | Permiso para cintas | `—[ EmergenciaOK ]—[/CW_Orden]—[/CZ_Orden]—[/CX_Orden]—[/CW_Salida]—[/CZ_Salida]—[/CX_Salida]—( PermisoCintas )` | Ninguna cinta arranca con un cilindro extendido o con una orden de empuje, y con emergencia no arranca ninguna. Si hay orden de cilindro, tiene prioridad. |
| 2 | Motor A | `—[ MA_Orden ]—[ PermisoCintas ]—( Mando_MA )` | El motor gira solo si la secuencia lo pide y el permiso lo autoriza. Sin permiso se apaga solo. |
| 3 | Motor B | `—[ MB_Orden ]—[ PermisoCintas ]—( Mando_MB )` | Ídem para la cinta 2. |
| 4 | Motor C | `—[ MC_Orden ]—[ PermisoCintas ]—( Mando_MC )` | Ídem para la cinta 3. |
| 5 | Orden rechazada | `—[ MA_Orden ]—+—[/ PermisoCintas ]—( Rechazo )` con ramas paralelas `MB_Orden`, `MC_Orden` | Diagnóstico: orden de cinta bloqueada por enclavamiento. |

Bobinas simples (no set/reset): al caer el permiso la salida cae sola, que es lo deseado.

Limitación (se documenta en el informe): los cilindros no tienen finales de carrera en el PLC; "extendido" es la salida energizada, y el retorno se espera por tiempo (`T_Retorno`, etapas 32, 51, 72).

---

## 6. `Cilindros`

| Sección | Nombre | Tipo | Comentario |
| --- | --- | --- | --- |
| Input | `CW_Orden`, `CZ_Orden`, `CX_Orden` | Bool | Órdenes de empuje |
| Input | `EmergenciaOK` | Bool | 1 = sana |
| Input | `RB_FueraDeZona` | Bool | Brazo fuera de la zona de CW |
| Input | `MA_Salida`, `MB_Salida`, `MC_Salida` | Bool | Estado actual de las órdenes de motor (`M_MA`, `M_MB`, `M_MC`, ya calculadas por `Cintas`) |
| Output | `Mando_CW`, `Mando_CZ`, `Mando_CX` | Bool | Órdenes a las válvulas (parámetros locales); en OB1 van a `M_CW`, `M_CZ`, `M_CX` (las pasa a `%Q` `Salidas`) |
| Output | `Rechazo` | Bool | Orden de cilindro bloqueada (diagnóstico) |
| Temp | `PermisoCilindros` | Bool | Permiso general |

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 1 | Permiso para cilindros | `—[ EmergenciaOK ]—[/MA_Salida]—[/MB_Salida]—[/MC_Salida]—( PermisoCilindros )` | Un cilindro solo empuja con las cintas detenidas. Es más estricto que "las cintas involucradas": se piden las tres. |
| 2 | CW | `—[ CW_Orden ]—[ PermisoCilindros ]—[ RB_FueraDeZona ]—( Mando_CW )` | CW necesita permiso y brazo fuera de zona. Con emergencia se desenergiza la válvula. |
| 3 | CZ | `—[ CZ_Orden ]—[ PermisoCilindros ]—( Mando_CZ )` | Devuelve la caja de cinta 3 a cinta 2. |
| 4 | CX | `—[ CX_Orden ]—[ PermisoCilindros ]—( Mando_CX )` | Devuelve la caja de cinta 1 al inicio de cinta 2. |
| 5 | Orden rechazada | `—[ CW_Orden ]—+—[/ PermisoCilindros ]—( Rechazo )` con ramas paralelas `CZ_Orden`, `CX_Orden` | Diagnóstico: orden bloqueada por enclavamiento. |

**SUPUESTOS:** válvulas monoestables (se retraen al desenergizar); retorno solo por tiempo; no hay espera de rodadura del motor al parar (la guía no la pide; si hace falta se añade un temporizador de arranque de cilindro). **SUPUESTO sobre direcciones:** el CSV marca `Q4_CW` = Q0.3 y `Q6_CX` = Q0.5 como discrepancia (la foto rotula Q0.3 junto al robot). Si resultan cruzados, solo se intercambian las direcciones de esas dos etiquetas. Comprobar con una prueba de movimiento a baja energía antes de cargar la secuencia completa; el cambio es solo en la tabla de variables.

---

## 7. `Alarmas`

La memoria de las alarmas está en `DB_Alarmas`, pasado como `InOut`/`Output` desde OB1. Así el FC no tiene memoria propia.

| Sección | Nombre | Tipo | Comentario |
| --- | --- | --- | --- |
| Input | `EmergenciaOK` | Bool | 1 = sana |
| Input | `Etapa` | Int | De `DB_Secuencia` |
| Input | `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace` | Bool | Pulsos de `Secuencia` |
| Input | `Reconocer_Cmd` | Bool | Reconocer desde la pantalla |
| Input | `RB_Listo` | Bool | Robot listo |
| Output | `AlarmaEmergencia` | Bool | Emergencia accionada o en etapa 98 |
| Output | `AlarmaActiva` | Bool | Alguna alarma activa (aviso general del HMI) |
| InOut | `AlarmaComunicacion` | Bool | Enclavada hasta reconocer |
| InOut | `AlarmaVigilancia` | Bool | Enclavada hasta reconocer |
| Temp | (ninguna) | | |

| Red | Título | Ladder | Comentario sugerido |
| --- | --- | --- | --- |
| 1 | Alarma de emergencia | `—[/EmergenciaOK]—+—( AlarmaEmergencia )` con rama paralela `—[Etapa==98]—` | Sigue activa mientras la mesa esté en etapa 98, aunque suelten la seta. Se borra al rearmar. |
| 2 | Reconocer | `—[ Reconocer_Cmd ]—[ EmergenciaOK ]—[ RB_Listo ]—(R AlarmaVigilancia)(R AlarmaComunicacion)` | Reconocer borra las alarmas solo si la causa ya no está: seta liberada y robot listo. |
| 3 | Alarma de vigilancia | `—[ Falla_Vigilancia ]—(S AlarmaVigilancia)` | Se queda activa hasta reconocer. Va **después** del reset (red 2) para que un fallo nuevo gane. |
| 4 | Alarma de comunicación | `—[ Falla_Robot ]—+—(S AlarmaComunicacion)` con rama paralela `—[ Falla_Enlace ]—` | Venció T_Robot o se perdió RB_Listo. Enclavada. |
| 5 | Alarma activa | `—[ AlarmaEmergencia ]—+—( AlarmaActiva )` con ramas paralelas `AlarmaComunicacion`, `AlarmaVigilancia` | Resumen para el HMI. |

Comentarios para el informe: las tres alarmas se configuran en el HMI como alarmas discretas sobre los bits de `DB_Alarmas`.

Observación sobre una condición de carrera: en las redes 2 y 3 del mismo scan, set después de reset deja la alarma activa; el reset solo ocurre si `Reconocer_Cmd` sigue activo y la causa ya cesó. `Secuencia` usa el **flanco** de `Reconocer_Cmd` para salir de 98/99; este FC usa el **nivel**. Si se mantiene pulsado después de volver a 0, nada se rompe: la secuencia vuelve a reposo y la alarma ya está borrada.

---

## 8. Orden de construcción recomendado y checklist de prueba en PLCSIM

Antes de empezar: proyecto con CPU 1212C AC/DC/Rly (V4.6), tabla de variables importada de `tabla_variables.csv` (las filas "Hipótesis" y "Discrepancia" se verifican en la mesa), `DB_Ajustes` generado desde el `.scl`, `DB_Robot`, `DB_Alarmas` y `HMI` creados a mano. Para cada prueba: *Start simulation*, cargar, y tabla de observación (*Watch table*) con `Etapa`, `Resultado`, `Ruta`, sensores, salidas, `PLC_*`, `RB_*`, contadores y alarmas. Forzar entradas físicas (`I1_P1`…, `I7_Emergencia_NC`, `I8_Marcha`) desde la *SIM table*: `Entradas` las copia a `M_*` (forzar `M_*` directamente solo sirve si se salta `Entradas`, ver `DISENO_FC_IO.md` sección 5); modificar `DB_Robot.RB_*` desde la tabla de observación (*Modify*).

**Regla de oro:** no pases al paso siguiente si el anterior no repite su prueba. Guarda una copia del proyecto por paso.

| Paso | Qué armas | Prueba en PLCSIM (qué debes ver) |
| --- | --- | --- |
| 1 | Tablas de variables, `DB_Ajustes`, `DB_Robot`, `DB_Alarmas`, `HMI`, `Main` vacío con las ocho llamadas, tabla `tags_import_TIA.xlsx` importada, `Entradas` y `Salidas` (ver `DISENO_FC_IO.md`) | Compila sin errores. |
| 2 | `Seguridad` | `I7_Emergencia_NC` = 1: `EmergenciaOK` = 1. A 0: `EmergenciaOK` = 0. `HMI_ParoSim` = 1 lo baja. `I8_Marcha`/`HMI_Marcha` dan `Marcha_Cmd`. |
| 3 | `Secuencia` solo con redes 1 a 7, 8, 14 a 16, 21 a 24, 46 y 47, 52 a 57. Etapas 0, 10, 11, 20 | Con `RB_Listo` = 1 y `I7_Emergencia_NC` = 1, pulso de `I8_Marcha`: `Etapa` pasa a 10 y `MB_Orden` = 1. Pulso de `I6_P6`: 11; al vencer `T_Lectura`: 20. |
| 4 | `Cintas` + `Comunicacion` (redes 1 a 7) + redes 25 a 29 de la secuencia | En 10, el motor `Q2_MB` = 1. En 20, `PLC_CajaEnLectura` = 1. Con `RB_ResBlanco` = 1: `Resultado` = 2, `Etapa` = 21, `PLC_ResultadoRecibido` = 1. Bajar `RB_ResBlanco`: sale de 21. Repetir con negro (1) y no seguro (3). Con `RB_ResNegro` y `RB_ResBlanco` a la vez: `Resultado` = 3. |
| 5 | Redes 30 a 33, 49 y `Cilindros` | Negro normal: `Etapa` 30; `RB_RetiroCompleto` = 1 con `RB_FueraDeZona` = 0 no avanza; con ambas, `Etapa` = 0 y `CntNegras` = 1. Blanco: `Q4_CW` = 1 solo con `RB_FueraDeZona` = 1, `T_CW`, retorno; llega a 60. |
| 6 | Redes 34 a 37, 50 | No seguro: 40, `Q3_MC`; `I3_P3`: 41; tras `T_CZ`, `Q3_MC` = 0 y `Q5_CZ` = 1; retorna; `CntRecirc` = 1; `Q2_MB` = 1 (etapa 10). Nueva solicitud con `RB_ResBlanco` = 1. |
| 7 | Redes 38 a 43, 46, 48 | Blanco: `Q3_MC` y `Q1_MA` juntas; `I2_P2`: `Q3_MC` = 0; `I1_P1`: 62; `T_Fin`: `Q1_MA` = 0, `CntBlancas` = 1, etapa 0. |
| 8 | Redes 41, 44, 45, 51 | `HMI_Ciclico` = 1 con blanca: tras `T_Fin`, `Q6_CX` = 1, `T_Retorno`, vuelve a 10 sin `I8_Marcha`. Negro en cíclico (**supuesto**): 21, `CntNegras` = 1, ruta blanca, `Q6_CX`, 10. |
| 9 | `Alarmas`, redes 17 a 21, 55 y 56 | Ver checklist siguiente. |

### Checklist final de PLCSIM

Marca cada fila. Fíjate que las salidas no se tocan a mano: solo sensores y `RB_*`.

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Arranque normal | Todo en reposo; `I7_Emergencia_NC` = 1, `RB_Listo` = 1; `I8_Marcha` | `Etapa` 10, `Q2_MB` = 1, resto 0 |
| 2 | Sin robot listo | `RB_Listo` = 0 en etapa 0; `I8_Marcha` | `Etapa` sigue en 0 (no arranca) |
| 3 | Negro normal | Hasta 20; `RB_ResNegro` = 1; bajarlo; `RB_FueraDeZona` = 0 y luego 1 con `RB_RetiroCompleto` = 1 | 21 → 30 → 0; `CntNegras` = 1; la siguiente caja exige otra `I8_Marcha` |
| 4 | Blanco normal | `RB_ResBlanco`; `RB_FueraDeZona` = 1; `I2_P2`, `I1_P1` | 21 → 31 (`Q4_CW`) → 32 → 60 (`Q1_MA`+`Q3_MC`) → 61 → 62 → 70 → 0; `CntBlancas` = 1 |
| 5 | No seguro | `RB_ResNoSeguro`; `I3_P3` | 31 → 32 → 40 → 41 → 50 (`Q5_CZ`) → 51 → 10; `CntRecirc` = 1; luego segunda lectura |
| 6 | Dos resultados a la vez | `RB_ResNegro` y `RB_ResBlanco` juntos | `Resultado` = 3 (no seguro) |
| 7 | Modo cíclico | `HMI_Ciclico` = 1; blanco hasta 70 | 71 (`Q6_CX`) → 72 → 10 sin `I8_Marcha` |
| 8 | Cíclico apagado en ruta | `HMI_Ciclico` = 1 y luego 0 antes del 70 | En 70 pasa a 0 (retiro manual), cuenta blanca |
| 9 | CW sin permiso | En 31 con `RB_FueraDeZona` = 0 | `Q4_CW` = 0; `tCW` no corre; tras `T_Vigilancia`, `Etapa` 99 y `AlarmaVigilancia` |
| 10 | Emergencia en cada etapa | `I7_Emergencia_NC` = 0 (o `HMI_ParoSim`) en 10, 31, 50, 60, 71 | `Etapa` 98; `Q1_MA`, `Q2_MB`, `Q3_MC`, `Q4_CW`, `Q5_CZ`, `Q6_CX` = 0; `PLC_Emergencia` = 1; `AlarmaEmergencia` = 1 |
| 11 | Rearme de emergencia | `I7_Emergencia_NC` = 1; pulso `HMI_Reconocer`; luego `I8_Marcha` | 98 → 0; la secuencia no arranca sola; hace falta una marcha nueva |
| 12 | Vigilancia | En 10 no activar `I6_P6` durante `T_Vigilancia` | 99; `AlarmaVigilancia` = 1; salidas a 0 |
| 13 | Robot no responde | En 20 sin `RB_Res*` durante `T_Robot` | 99; `AlarmaComunicacion` = 1 |
| 14 | Pérdida de enlace | `RB_Listo` = 0 con la mesa en marcha | 99 y `AlarmaComunicacion` |
| 15 | Reconocer con la causa activa | En 99 con `RB_Listo` = 0: `HMI_Reconocer` | Sigue en 99 y la alarma no se borra |
| 16 | Reconocer con causa resuelta | `RB_Listo` = 1 y `HMI_Reconocer` | Etapa 0, alarmas borradas |
| 17 | Enclavamiento cintas-cilindros | Forzar `CW_Orden` y `MB_Orden` a la vez desde la tabla | `Q2_MB` = 0 (prioridad cilindro); con `Q2_MB` = 1 forzado, `Q4_CW` = 0 |
| 18 | Flanco | Mantener `I6_P6` en 1 antes de entrar en 10 | No avanza hasta un flanco nuevo (comportamiento esperado) |
| 19 | Etapa inválida | Forzar `Etapa` = 55 en la tabla | 99 (red 54) |
| 20 | Tiempos desde el HMI | Cambiar un `T_*` en `DB_Ajustes` | El cambio se nota en el recorrido siguiente |
| 21 | Cero absolutas | *Tools > Cross-references* y revisa cada bloque | Ninguna `%I`/`%Q`/`%M` en la lógica; solo nombres. `I1_P1..I6_P6`, `I7_Emergencia_NC`, `I8_Marcha`, `Q1_MA..Q6_CX` aparecen solo en `Entradas`/`Salidas` |
| 22 | Un solo paso | Observa `Etapa` en una transición rápida | Un único valor; no salta por etapas intermedias |

Para la demostración (rúbrica E: 5 casos de 4 pasos) los cinco casos son los de las filas 3, 4, 5, 7 y 10 más el 14.

---

## 9. SUPUESTOS y pendientes (lo no confirmado)

1. **Negro en modo cíclico (pendiente con el docente).** Se asume que sigue la ruta blanca (CW, MC+MA, CX), el ABB no lo retira, se cuenta en la etapa 21 y no se espera retiro. El enunciado no lo define (guía 01, sección 1). Redes 26 y 27 de `Secuencia`.
2. **Q4_CW = Q0.3 y Q6_CX = Q0.5.** La foto de la visita rotula Q0.3 junto al robot y Q0.5 al extremo opuesto, al revés que el CSV y que el enunciado (CW junto al robot, CX junto al retiro). Hasta que se compruebe con la mesa, todo se programa por nombre; si están cruzados se cambian solo dos direcciones en la tabla.
3. **I7_Emergencia_NC = I0.6 y I8_Marcha = I0.7.** El informe de visita registra I0.6 como pulsador verde/reset e I0.7 como emergencia. Verificar continuidad y estado en reposo; el síntoma de error es `EmergenciaOK` = 0 en reposo.
4. **I1_P1…I6_P6 = I0.0…I0.5, Q1_MA/Q2_MB/Q3_MC = Q0.0…Q0.2 y Q5_CZ = Q0.4**: son "Hipótesis" del CSV (rótulos de foto, planos en borrador).
5. **Cilindros monoestables, sin finales de carrera.** El retorno se espera por `T_Retorno` y el HMI solo puede mostrar la orden. Verificar tipo de válvula, número de bobinas y retorno.
6. **Reconocer** solo por `HMI_Reconocer`; **Marcha** por `I8_Marcha` o `HMI_Marcha` (unidas en `M_Marcha`). No hay pulsador físico de reconocer confirmado.
7. **`RB_Listo` debe seguir en 1 durante todo el ciclo del robot**, incluido el retiro (etapa 30). Si el ABB lo baja mientras retira, la secuencia entra en falla (red 19). Hay que acordarlo con quien haga el nodo ROS.
8. **Enlace perdido = `RB_Listo` = 0.** El bloque Ethernet debe garantizarlo; el enunciado no define latido. El protocolo (TSEND_C, Modbus TCP, S7 desde Python) no está elegido; este diseño solo asume que lee y escribe `DB_Robot`.
9. **El ABB no publica un resultado antes de ver `PLC_CajaEnLectura` y lo borra tras `PLC_ResultadoRecibido`.** Si no, la etapa 20 aceptaría uno viejo o la 21 no cerraría.
10. **Cíclico y contadores.** Se hereda del SCL: `CntBlancas` solo cuenta en modo normal (no en cíclico); `CntNegras` cuenta en la etapa 21 en cíclico y al retirar en modo normal. Confirmar si el docente quiere contar las blancas en cíclico.
11. **Cambio de modo entre la solicitud y el acuse.** Si `Ciclico` cambia entre que el ABB decide y la etapa 21, una negra podría ir por la rama equivocada (30 sin retiro del ABB termina en falla por `T_Robot`). Mitigación opcional: guardar `Ciclico` al entrar en la etapa 20. No incluida en el diseño base.
12. **No retentividad.** Etapa y contadores no retentivos: tras un corte de energía arranca en 0. Decisión del diseño, no del SCL.
13. **`HMI_ParoSim`** es solo para PLCSIM; quitarlo o inhabilitarlo en la mesa.
14. **Bloques con temporizadores.** Los temporizadores de vigilancia están en `Secuencia`, no en `Alarmas`, porque el FC no tiene memoria y el soporte de instancia de parámetro `TON_TIME` en FC **no está verificado**.
15. **La lógica de referencia nunca se compiló ni se probó** (`FB_Secuencia.scl`: "BORRADOR SIN COMPILAR"). Este Ladder la reproduce con la técnica de `EtapaNueva`; las diferencias con el SCL (flags `Falla_*` como pulsos, `Opera`, red 54) son decisiones de este diseño y hay que probarlas.
16. **Simulación.** `FB_ABB_Sim.scl` es solo una ayuda de prueba y está en SCL; no forma parte de la entrega en Ladder. Para PLCSIM basta modificar `DB_Robot.RB_*` a mano.
