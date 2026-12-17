> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# Diseño de la capa de E/S: `Entradas [FC1]` y `Salidas [FC7]`

Complemento de `DISENO_LADDER.md`. Idea: **la lógica nunca toca `%I` ni `%Q`**. Al inicio del ciclo `Entradas` copia las entradas físicas a memorias imagen `M_*` (`%M100.x`); al final `Salidas` copia los mandos `M_*` (`%M200.x`) a las salidas físicas. Ventajas: la rúbrica (cero direcciones absolutas en la lógica) se cumple, el estado de las E/S es coherente durante todo el scan y en PLCSIM se puede forzar cualquier memoria sin pelear con la imagen de proceso.

**Convención de nombres (la de Susann):** entradas físicas `I<n>_<Descripcion>` con n = índice del bit + 1 (`%I0.0` = `I1_P1` … `%I0.7` = `I8_Marcha`); salidas físicas `Q<n>_<Descripcion>` (`%Q0.0` = `Q1_MA` … `%Q0.5` = `Q6_CX`); imágenes de entrada `M_*` en `%M100.x`; mandos de salida `M_*` en `%M200.x`; bits HMI `"HMI".HMI_*` en el Global DB `HMI` (no en `%M`). No se usa `%M0.0`–`%M1.5` (MB0 = relojes y MB1 = sistema de ella).

Regla: **las únicas etiquetas que apuntan a `%I`/`%Q` son las usadas por estos dos FC** (`I1_P1`…`I6_P6`, `I7_Emergencia_NC`, `I8_Marcha`, `Q1_MA`…`Q6_CX`). Todo el resto del programa (`Secuencia [FB1]`, `Seguridad [FC2]`, `Cintas [FC4]`, `Cilindros [FC5]`, `Comunicacion [FC3]`, `Alarmas [FC6]`) usa solo las memorias `M_*` y `HMI_*`.

## 1. Etiquetas (Default tag table)

Todas `Bool`. Se importan, junto con las físicas, con `tags_import_TIA.xlsx` (hoja `PLC Tags`, 28 etiquetas). Los bits `HMI_*` no van en la tabla: viven en el DB global `HMI` (4 Bool: `HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`, `HMI_ParoSim`, con *Accessible/Writable/Visible in HMI*), que se crea a mano antes de `Entradas`.

Entradas físicas y su imagen:

| Nombre físico | Dirección | Imagen | Dirección imagen | Comentario |
| --- | --- | --- | --- | --- |
| `I1_P1` | `%I0.0` | `M_P1` | `%M100.0` | Sensor P1 |
| `I2_P2` | `%I0.1` | `M_P2` | `%M100.1` | Sensor P2 |
| `I3_P3` | `%I0.2` | `M_P3` | `%M100.2` | Sensor P3 |
| `I4_P4` | `%I0.3` | `M_P4` | `%M100.3` | Sensor P4 |
| `I5_P5` | `%I0.4` | `M_P5` | `%M100.4` | Sensor P5 |
| `I6_P6` | `%I0.5` | `M_P6` | `%M100.5` | Sensor P6 |
| `I7_Emergencia_NC` | `%I0.6` | `M_Emergencia_OK` | `%M100.6` | 1 = sana (contacto NC; no se invierte) |
| `I8_Marcha` | `%I0.7` | `M_Marcha` | `%M100.7` | Pulsador verde NA, en paralelo con `"HMI".HMI_Marcha` |

Mandos de salida y su salida física:

| Mando | Dirección | Salida física | Dirección | Comentario |
| --- | --- | --- | --- | --- |
| `M_MA` | `%M200.0` | `Q1_MA` | `%Q0.0` | Orden motor cinta 1 |
| `M_MB` | `%M200.1` | `Q2_MB` | `%Q0.1` | Orden motor cinta 2 |
| `M_MC` | `%M200.2` | `Q3_MC` | `%Q0.2` | Orden motor cinta 3 |
| `M_CW` | `%M200.3` | `Q4_CW` | `%Q0.3` | Orden cilindro CW |
| `M_CZ` | `%M200.4` | `Q5_CZ` | `%Q0.4` | Orden cilindro CZ |
| `M_CX` | `%M200.5` | `Q6_CX` | `%Q0.5` | Orden cilindro CX |

Importante: dejar estas memorias **no retentivas** (por defecto) y fuera del área de retención de la CPU.

## 2. `Entradas`

Sin interfaz (todo con etiquetas globales). 8 redes, una por señal, todas sin condición previa. Estilo de Susann (EJ6 §1.6): el contacto `%I` en paralelo con el bit HMI cuando existe.

| Red | Título | Ladder |
| --- | --- | --- |
| 1 | Sensor P1 | `—[ I1_P1 ]—( M_P1 )` |
| 2 | Sensor P2 | `—[ I2_P2 ]—( M_P2 )` |
| 3 | Sensor P3 | `—[ I3_P3 ]—( M_P3 )` |
| 4 | Sensor P4 | `—[ I4_P4 ]—( M_P4 )` |
| 5 | Sensor P5 | `—[ I5_P5 ]—( M_P5 )` |
| 6 | Sensor P6 | `—[ I6_P6 ]—( M_P6 )` |
| 7 | Emergencia NC | `—[ I7_Emergencia_NC ]—( M_Emergencia_OK )` |
| 8 | Marcha | `—[ I8_Marcha ]—+—( M_Marcha )` con rama paralela `—[ HMI_Marcha ]—` (`M_Marcha` = `I8_Marcha` OR `HMI_Marcha`) |

Comentario de bloque: "Único lugar donde se leen las entradas físicas. Aquí no hay lógica: solo copia." Nota de PLCSIM: cuando se simula, `Entradas` sobrescribe `M_*` en cada scan con el valor de `%I`; ver sección 5.

## 3. `Salidas`

Interfaz: **Input** `EmergenciaOK` (Bool, la señal de OB1 que ya incluye `HMI_ParoSim`). Sin más variables.

| Red | Título | Ladder |
| --- | --- | --- |
| 1 | Motor A | `—[ M_MA ]—[ EmergenciaOK ]—( Q1_MA )` |
| 2 | Motor B | `—[ M_MB ]—[ EmergenciaOK ]—( Q2_MB )` |
| 3 | Motor C | `—[ M_MC ]—[ EmergenciaOK ]—( Q3_MC )` |
| 4 | Cilindro CW | `—[ M_CW ]—[ EmergenciaOK ]—( Q4_CW )` |
| 5 | Cilindro CZ | `—[ M_CZ ]—[ EmergenciaOK ]—( Q5_CZ )` |
| 6 | Cilindro CX | `—[ M_CX ]—[ EmergenciaOK ]—( Q6_CX )` |

Con emergencia (`EmergenciaOK` = 0) las seis salidas físicas caen a 0 aunque las memorias `M_*` sigan en 1. Es un segundo nivel de seguridad: `Cintas`/`Cilindros` ya usan `EmergenciaOK`, pero este bloque es la última barrera antes del hardware. Bobinas simples, sin Set/Reset.

## 4. Lugar en `Main [OB1]`

| Red | Llamada | Motivo |
| --- | --- | --- |
| 1 | `Entradas` | Primero: congela las entradas del scan |
| 2 | `Seguridad` | Lee `M_Emergencia_OK`, `M_Marcha` (ya incluye `HMI_Marcha`) |
| 3 | `Comunicacion` | |
| 4 | `Secuencia` (`DB_Secuencia`) | Lee `M_P1`…`M_P6` |
| 5 | `Cintas` | Escribe `M_MA`, `M_MB`, `M_MC` |
| 6 | `Cilindros` | Escribe `M_CW`, `M_CZ`, `M_CX` |
| 7 | `Alarmas` | |
| 8 | `Salidas` (`EmergenciaOK`) | Último: copia las memorias a `%Q` |

## 5. Simulación en PLCSIM forzando memorias

1. Con `Entradas` activo, escribir en `M_P1` etc. se pierde: el bloque la pisa con `%I` en cada scan. Hay dos formas:
   - **Forzar las entradas físicas** desde la *SIM table* de PLCSIM (`I1_P1`, `I7_Emergencia_NC`, `I8_Marcha`...). `Entradas` las copia. Es lo recomendado: se prueba también la copia.
   - **Saltar `Entradas`**: mientras pruebas, deshabilita la llamada en OB1 y modifica `M_P1`…`M_Marcha` desde la *Watch table* (*Modify value*). Restaura la llamada antes de entregar.
2. Las salidas no se fuerzan a mano: se observan `M_MA`…`M_CX` (orden lógica) y `Q1_MA`…`Q6_CX` (física tras `Salidas`). Si `M_MB` = 1 y `Q2_MB` = 0, el bloqueo de emergencia está actuando.
3. Watch table sugerida: `I1_P1..I6_P6`, `M_P1..M_P6`, `I7_Emergencia_NC`, `M_Emergencia_OK`, `I8_Marcha`, `M_Marcha`, `M_MA..M_CX`, `Q1_MA..Q6_CX`, `Etapa`.
4. Prueba de emergencia: `I7_Emergencia_NC` = 0 (o `M_Emergencia_OK` = 0 con `Entradas` saltado) → `M_*` y `Q1_MA..Q6_CX` a 0, `Etapa` 98.
5. Antes de entregar: *Tools > Cross-references*; solo `Entradas` y `Salidas` deben usar `I1_P1..I6_P6`, `I7_Emergencia_NC`, `I8_Marcha`, `Q1_MA..Q6_CX`.

## 6. Supuestos

- `%M100.0`–`%M100.7` (imágenes) y `%M200.0`–`%M200.5` (mandos) son las zonas habituales de Susann (GEN Paso 2); verificar que nada más en el proyecto las use. MB0/MB1 quedan libres para sus relojes y sistema.
- Las direcciones `%I`/`%Q` siguen sujetas a las discrepancias de `DISENO_LADDER.md` sección 9; ahora se corrigen solo en la tabla de variables.
- No se mapean `M_*` para los bits del HMI (`"HMI".HMI_*`, DB `HMI`) ni para `Sim_*`: no son E/S física. `HMI_Marcha` entra a `M_Marcha` en `Entradas` (red 8); `HMI_ParoSim` se combina con `M_Emergencia_OK` en `Seguridad`.
