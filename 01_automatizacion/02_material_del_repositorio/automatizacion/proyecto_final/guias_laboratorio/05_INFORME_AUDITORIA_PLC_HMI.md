# Informe de auditoría PLC + HMI (IMT-343) — versión 2, 13-dic-2026 21:30

**Copia inspeccionada:** `C:\Users\Susann\Downloads\Clasificacion_Cajas_TCP.zap20\...` (TIA V20), guardada.
**Alcance:** A1–A4 y B1–B5 (más lo que afecta al robot desde el PLC). Fuera: Ubuntu, informe, defensa.

## Estados usados
- `CONFIG` verificado en configuración (TIA, editor/referencias cruzadas/compilación).
- `FUENTE` leído en el SCL del repo (`tia/scl`), **no** cotejado línea a línea con el bloque compilado (salvo donde se indica).
- `SIM` probado en simulación → **nada en esta pasada** (no se usó PLCSIM ni Runtime).
- `MESA` observado en mesa → **nada todavía**.
- `PEND` pendiente.

**Cambios hechos en la copia durante la auditoría (13-dic):** (1) quitada la llamada a `FC_HMI_Tiempos` en OB1 red 8 (red vacía, FC15 conservado); (2) tags HMI renombrados `Q4_CW→Q6_CW`, `Q6_CX→Q4_CX`; (3) comentarios PLC de `Q6_CW` y `Q4_CX` corregidos. Compilación PLC tras (1) y (3): 0 errores, 0 advertencias. **Nada descargado a la mesa. Nada subido a git.** En esta segunda pasada **no se modificó nada** (solo lectura y compilación de HMI).

---

## 1. Qué quedó demostrado (CONFIG)

| # | Hecho | Evidencia |
|---|---|---|
| 1 | Orden real de OB1: `FC_Entradas`, `FC_Seguridad`, `FC_Enlace_PC`+`FB_Principal_SCL_DB`, `FC_Alarmas`, `FC_Salidas`, `FC_HMI_Alarmas`, `FC_HMI_Animaciones`, (red 8 vacía), `FC_Diagnostico_Sensores`, red 10 vacía | OB1 abierto |
| 2 | Un solo escritor de los tiempos: `FB_Principal_SCL` [FB4] escribe 9 tiempos en `DB_Ajustes` con `LIMIT` (200–30000 / 1000–120000 / 200–10000) | FB4 abierto en TIA |
| 3 | Cadena de cada pistón (ver §3) | Referencias cruzadas |
| 4 | Seta: `EmergenciaOK = M_Emergencia_OK AND NOT HMI.HMI_ParoSim` (`FC_Seguridad` red 1); cada salida física es `M_x AND EmergenciaOK` (`FC_Salidas` redes 1–6: Q1_MA, Q2_MB, Q3_MC, Q6_CW, Q5_CZ, Q4_CX) | FC2, FC7 abiertos |
| 5 | Marcha = `M_Marcha`; Reconocer = `HMI.HMI_Reconocer` (nivel, `FC_Seguridad` red 3) | FC2 |
| 6 | RECONOCER (Alarmas): Press = SetBit `HMI_Reconocer`, Release = ResetBit `HMI_Reconocer`. **Ningún bloque del PLC escribe ese bit.** Dos pulsaciones seguidas son posibles por diseño | Eventos del botón |
| 7 | Alarmas: `FC_Alarmas` → `DB_Alarmas` → `FC_HMI_Alarmas` → `HMI.Alarms` bits 8–11 (Emergencia, Comunicación, Vigilancia, RobotSinRespuesta) → 4 alarmas HMI clase "Errors" | FC6, FC13, HMI alarms |
| 8 | Pruebas NEGRA/BLANCA/NO SEGURO: Press SetBit / Release ResetBit | Eventos |
| 9 | Ajustes: 5 filas, 20 botones, Restaurar (5 SetTag), límites de los 5 tags | Editor |
| 10 | Compilación HMI: 0 errores, 1 advertencia (texto en §6) | Compile |

---

## 2. Hallazgos que pueden costar puntos

| # | Hallazgo | Dónde | Estado | Corrección mínima |
|---|---|---|---|---|
| H1 | **Vástagos con solo animación de visibilidad** (sin movimiento): `Graphic view_8` (CW), `_9` (CZ), `_10` (CX), cada uno visible cuando su tag = 1. Con salida 0 el vástago no se dibuja; con 1 aparece. Hay también un `Circle_x` que cambia de apariencia por tag. No se comprobó en Runtime si ida/vuelta "se distinguen" | Proceso | CONFIG (las tres; Movements vacío en las tres) | Si B4.1–3 exige "sale y entra", añadir objeto de reposo o animar posición; decidir con prueba en Runtime |
| H2 | **Segmentos sin título/comentario** (A2.5): OB1 (redes 1, 2, 4…), `FC_Alarmas` (casi todas), `FC_Seguridad` (el texto "Red 1 Seta NC sana" está en comentario, no en título), `FC_HMI_Animaciones` | OB1, FC6, FC2, FC14 | CONFIG | Poner título + comentario breve a cada red |
| H3 | **Advertencia HMI**: `Ajustes > Text field_1` sin texto en en-US | Ajustes | CONFIG | Borrar el objeto si está vacío/no usado, o definir texto. **No tocado** (auditoría) |
| H4 | **Comentarios de tags HMI desactualizados**: la tabla HMI aún muestra el comentario viejo de `Q6_CW`/`Q4_CX` (copia propia del HMI); el comentario PLC ya está corregido | Tabla tags HMI | CONFIG | Se actualiza al sincronizar/compilar; verificar tras descargar |
| H5 | **Bloques ladder antiguos sin llamar** (`FB_Secuencia`, `FC_Fase1..3`, `FC_Ordenes`, `FC_Fallas`, `FB_Tiempos`, `FC_Cintas`, `FC_Cilindros`, `FC_HMI_Tiempos`) | Program blocks | CONFIG (OB1 no los llama; no revisado si `FB_Principal_SCL` los llama) | Conservar durante la revisión; decidir antes de archivar |
| H6 | **Estado general / textos solapados en el editor**: `Text field_16` (Etapa = 99), `Text field_14` (Etapa = 0), botón `Button_1` PARO (Etapa 1–97). Son excluyentes por rangos de Etapa. No identifiqué el objeto de EMERGENCIA (esperable Etapa = 98) | Proceso | CONFIG parcial | Confirmar en Runtime que nunca se ven dos a la vez |
| H7 | **Reconocer con la causa activa** (lógica): `FC_Alarmas` redes 3–5 borran las alarmas con `Reconocer AND EmergenciaOK AND RB_Listo` y las redes 6–8 las vuelven a activar si `Falla_*` sigue en 1; el FB (etapa 99) solo sale con reconocer + `RB_Listo` + seta sana. Con la seta pulsada o `RB_Listo` = 0, reconocer no rearma | FC6, FB (FUENTE) | CONFIG/FUENTE, SIM PEND | Probar en SIM/mesa |
| H8 | **Marca "retenida" por salir de Pruebas con botón pulsado**: sin evidencia; la etapa 21 espera resultados a cero | Pruebas | PEND | Probar en Runtime |

(Se retira el hallazgo previo de "doble escritor de tiempos": corregido, ver §1.)

---

## 3. Los tres pistones (CONFIG tras renombrado)

| Cilindro | Tag HMI → PLC (dir.) | Objetos Proceso | Escritor PLC | Animación inspeccionada |
|---|---|---|---|---|
| CW | `Q6_CW` → `Q6_CW` (%Q0.5) | `Circle_12` (apariencia), `Graphic view_8` (visibilidad) | `FC_Salidas` red 4 "Cilindro cinta 2 a 3, junto al robot" | view_8: Visible si = 1 (rango 1–1), sin Movements |
| CZ | `Q5_CZ` → `Q5_CZ` (%Q0.4) | `Circle_11`, `Graphic view_9` | `FC_Salidas` red 5 "Cilindro zona central, cinta 3 a 2" | view_9: Visible si = 1, sin Movements |
| CX | `Q4_CX` → `Q4_CX` (%Q0.3) | `Circle_10`, `Graphic view_10` | `FC_Salidas` red 6 "Cilindro cinta 1 a 2, junto al retiro" | view_10: Visible si = 1, sin Movements |

**Qué ve el operador (inferido de la configuración; no visto en Runtime):** salida 0 → vástago oculto, círculo en su color de reposo; salida 1 → vástago visible. Ida y vuelta se distinguen por aparecer/desaparecer.
**Para la mesa:** comparar en el mismo instante salida (Q0.5/Q0.4/Q0.3), pistón físico y dibujo, ida y vuelta, 3 cilindros. Las conclusiones previas sobre view_9/view_10 estaban extendidas sin evidencia; ahora están inspeccionadas.
Distinguir: **posición dibujada** (visibilidad), **orden eléctrica** (Q), **posición física** (solo MESA). Sin finales de carrera: el retorno es por `T_Retorno`.

---

## 4. Reconocer, falla (99) y emergencia (98) (FUENTE + CONFIG)

| Aspecto | Comportamiento |
|---|---|
| Bit `HMI_Reconocer` | 0 → 1 al pulsar (SetBit), vuelve a 0 al soltar (ResetBit). Quien lo baja: el evento Release del botón (nadie en el PLC). Dos veces seguidas: posible si Release se ejecuta; **riesgo si se pierde el Release** (se queda en 1: el FB usa flanco R_TRIG, `FC_Alarmas` usa nivel) |
| Acuse del mensaje (visor) | Es independiente: alarma clase "Errors", sin tag de acuse HMI (`<No tag>`): se acusa en el visor |
| Rearme del proceso | Etapa 98: `EmergenciaOK` + flanco de Reconocer → etapa 0. Etapa 99: flanco de Reconocer + `RB_Listo` + `EmergenciaOK` → etapa 0 y borra `Falla_*` |
| Marcha nueva | Sí: etapa 0 solo avanza con flanco de marcha + `EmergenciaOK` + `RB_Listo` |
| Reconocer con causa activa | Seta pulsada o `RB_Listo` = 0 → no sale de 98/99 (ver H7) |
| Alarma Emergencia | `FC_Alarmas` red 1 = NOT `EmergenciaOK`; red 2 la deja activa mientras Etapa = 98 |
| SIM | **PEND**: registrar bit antes / al pulsar / después de soltar y dos fallas sucesivas |

### Las cuatro alarmas

| Bit `HMI.Alarms` | Causa PLC | Alarma HMI | Texto (visible, recortado) |
|---|---|---|---|
| 8 | `DB_Alarmas.AlarmaEmergencia` (seta / etapa 98) | `Alarma_Emergencia` | "Seta: parada de emergencia" |
| 9 | `AlarmaComunicacion` (`Falla_Enlace`) | `Alarma_Comunicacion` | "ABB: falla de comunicación con el…" |
| 10 | `AlarmaVigilancia` (`Falla_Vigilancia`) | `Alarma_Vigilancia` | "Mesa: tiempo de vigilancia excedido…" |
| 11 | `DB_Alarmas.AlarmaRobotSinRespuesta` (`Falla_Robot`) | `Alarma_RobotSinRespuesta` | "ABB: sin respuesta a la lectura de…" |

Los bits 8–10 los vi en `FC_HMI_Alarmas` (redes 1–3); el bit 11 consta en el trigger de la alarma 4 (`HMI.Alarms.x11`), no abrí la red 4 completa. Aparición y acuse en el visor: **PEND (Runtime)**. Texto completo de cada mensaje: **PEND** (abrir cada alarma).

---

## 5. Proceso — indicadores

| Elemento | Estado |
|---|---|
| 6 sensores, 3 motores, 3 válvulas: colores y código verde/gris/rojo | PEND (no inspeccionados) |
| Indicador de estado general | CONFIG parcial (textos por rangos de Etapa, ver H6) |
| Dos animaciones de visibilidad | CONFIG: `Graphic view_8/9/10` (por tag Q), `Button_1` PARO (Etapa 1–97), `Text field_16` (Etapa 99), `Text field_14` (Etapa 0) |
| Caja: movimiento/color por ruta negra/blanca/no segura | PEND |
| PARO visible y accesible | CONFIG parcial: visible con Etapa 1–97 |
| Última lectura / contadores | Campos presentes (LECT., NEGRAS, BLANCAS, RECIRC.); comportamiento PEND |

---

## 6. Ajustes, Recetas, navegación y compilación

**Ajustes (CONFIG):** 5 filas × (−100, −5, +5, +100), Restaurar = 2000 / 1000 / 4600 / 25000 / 15000 ms. Cadena de datos: tag HMI (`HMI [DB2]`) → `FB_Principal_SCL` (con LIMIT) → `DB_Ajustes` → entrada PT del TON en `FB_Secuencia_SCL`. Los límites de los tags están configurados. **Prueba extremo a extremo y "+0": PEND (Runtime/mesa).** Distinguir `T_CZ` (parada de cinta) y `T_CZ_empuje` (tiempo de válvula).
**Recetas:** PEND (CW, empuje CZ, CX, RET 200–10000; qué escriben NORMAL/LENTA).
**Navegación:** barra con PROCESO, AJUSTES, RECETAS, ALARMAS, CURVAS, USUARIO + Inicio/"?" en plantilla común. Recorrido y regreso en Runtime: PEND.
**Compilación HMI_1 (hoy, 21:26):** `Compiling finished (errors: 0; warnings: 1)`. Advertencia: **HMI_1 > Screens > Ajustes > Text field_1: "No text is defined in the en-US language for the 'Text field_1' t…"** (texto recortado en pantalla). Además, línea informativa `Time stamp: 12/14/2026 1:19:25 AM - the device uses 14458…` (recortada).
**Compilación PLC:** 0 errores, 0 advertencias.

---

## 7. Matriz de los 45 indicadores

Estado: ✔ cumplido en configuración / fuente; ◐ parcial; ✘ riesgo; ? pendiente. "MESA/SIM" pendiente en casi todos los de comportamiento.

### A1 Estructura y modularidad
| # | Indicador | Objeto/bloque | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A1.1 | OB1 solo llama bloques | Main [OB1] | 10 redes: solo llamadas (red 3 en SCL con 2 llamadas) | ✔ CONFIG | — |
| A1.2 | Bloques separados | `FB_Secuencia_SCL`, `FC_Cintas_SCL`, `FC_Cilindros_SCL`, `FC_Enlace_PC`/`FB_Comm_PC`, `FC_Alarmas` | Existen en el árbol | ✔ CONFIG | confirmar quién llama cada uno |
| A1.3 | FB con DB donde hay memoria, FC donde no | FB1–FB5, FC* | `FB_Secuencia_SCL` tiene TON/R_TRIG (FUENTE) | ◐ FUENTE | revisar cada bloque |
| A1.4 | DB por función | `DB_Ajustes`, `DB_Alarmas`, `DB_Robot`, `DB_Secuencia`, `DB_Comm_PC`, `DB_Diagnostico`, `DB_Tiempos` | árbol | ✔ CONFIG | — |
| A1.5 | Sin código copiado | `FC_Cilindros_SCL` (3 cilindros por parámetros) | FUENTE; `FC_Salidas` repite el patrón en 6 redes | ◐ | valorar si 6 redes iguales cuentan como copia |

### A2 Variables y nomenclatura
| # | Indicador | Objeto | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A2.1 | E/S con nombre y comentario | Tabla PLC (60 tags) | I1–I8 y Q1–Q6 con comentario | ✔ CONFIG | comentarios aún con "verificar en lab" |
| A2.2 | Nombres `PLC_`/`RB_` en DB propio | `DB_Robot` | `RB_Listo`, `RB_FueraDeZona` vistos; `PLC_*` en FB | ◐ | listar los 4 `PLC_` y 6 `RB_` en el DB |
| A2.3 | Idioma/estilo único | tags | mezcla `M_Emergencia_OK`, `HMI_ParoSim`, `Prueba_*` | ? | criterio |
| A2.4 | Sin direcciones absolutas en la lógica | bloques | lo visto es simbólico (OB1, FC2, FC6, FC7, FC13, FC14, FC15) | ◐ CONFIG | Find de `%` y `DB1.` en todos |
| A2.5 | Título y comentario por segmento | OB1, FC2, FC6, FC14 | muchos sin título (H2) | ✘ | completar |

### A3 Lógica de la secuencia
| # | Indicador | Objeto | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A3.1 | Un paso activo | `#Etapa` (CASE) | FUENTE | ✔ FUENTE | SIM |
| A3.2 | Tres salidas de la lectura | etapas 21→30/31/… | FUENTE | ✔ FUENTE | E1–E3 mesa |
| A3.3 | Cíclico y su desactivación en recorrido | etapa 70 lee selector en vivo | FUENTE | ✔ FUENTE; **decisión docente** | E4 mesa |
| A3.4 | Tiempos en DB y ajustables desde HMI | `DB_Ajustes`, Ajustes, Recetas | CONFIG | ◐ | probar en HMI |
| A3.5 | Resultado memorizado y contadores | `DB_Secuencia.Resultado`, `Cnt*` | FUENTE | ✔ FUENTE | contar cajas |

### A4 Seguridad y enclavamientos
| # | Indicador | Objeto | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A4.1 | Seta NC | `M_Emergencia_OK` (I0.7), `FC_Seguridad` red 1 | CONFIG | ✔ CONFIG | cable cortado (MESA) |
| A4.2 | Apaga motores y válvulas, `PLC_Emergencia`, reposo | `FC_Salidas`, FB | las 6 Q llevan `AND EmergenciaOK` (CONFIG); `PLC_Emergencia` y etapa 98 (FUENTE) | ✔ | trama y etapa en mesa |
| A4.3 | Sin rearranque | etapas 98/99→0 y marcha | FUENTE | ✔ FUENTE | mesa |
| A4.4 | Enclavamientos 7.2 | `FC_Cilindros_SCL`, `FC_Cintas_SCL` | cilindros con cintas paradas y CW con brazo fuera de zona (FUENTE); "ninguna cinta arranca con cilindro extendido" (`FC_Cintas_SCL`) no revisado | ◐ | revisar `FC_Cintas_SCL` |
| A4.5 | Vigilancia y robot en falla | `tVig`, `tRobot` | FUENTE | ✔ FUENTE | provocar cada una |

### B1 Sinóptico y pantallas
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B1.1 | Disposición física | sinóptico con 3 cintas, sensores, cilindros, robot (editor) | ◐ CONFIG | comparar con la Fig. 1 |
| B1.2 | ≥3 pantallas (Proceso, Ajustes, Alarmas) | existen las tres | ✔ CONFIG | — |
| B1.3 | Plantilla común (título, fecha/hora, navegación) | plantilla con barra y fecha/hora | ✔ CONFIG | — |
| B1.4 | Ida y vuelta a todas | barra de navegación | ? | Runtime |
| B1.5 | Sin solapes ni fuera de pantalla | solape en editor, excluyente por Etapa (H6) | ◐ | panel real |

### B2 Variables y mandos
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B2.1 | Variables externas, mismo tipo | tags Bool/Int/DInt vs PLC | ✔ CONFIG | — |
| B2.2 | Selector normal/cíclico | `HMI_Ciclico`, control NORM en Proceso | ✔ CONFIG | Runtime |
| B2.3 | Botón de reconocimiento | RECONOCER (Alarmas, Proceso) | ✔ CONFIG | Runtime |
| B2.4 | No escribe en %I; bits de DB en OR | Marcha = `M_Marcha` (I8 OR HMI) por comentario; Reconocer usa bit de DB | ◐ | ver `FC_Entradas` |
| B2.5 | Temporizadores con unidad y límites | Ajustes: ms visible y rangos; Recetas sin ver | ◐ CONFIG | Recetas |

### B3 Estados y colores (no inspeccionado: todo ?)
| # | Indicador | Estado | Pendiente |
|---|---|---|---|
| B3.1 | 6 sensores cambian de color | ? | revisar apariencia/tags M_P1–P6 |
| B3.2 | 3 motores | ? | tags Q1–Q3 |
| B3.3 | 3 electroválvulas | ◐ | `Circle_10/11/12` con apariencia por tag Q (CONFIG) |
| B3.4 | Código verde/gris/rojo | ? | verificar colores y "rojo falla" |
| B3.5 | Estado general | ◐ | textos por Etapa (H6) |

### B4 Animaciones
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B4.1 | CW sale y entra | `Graphic view_8` visibilidad = Q6_CW | ◐ (H1) | Runtime y mesa |
| B4.2 | CZ sale y entra | `Graphic view_9` visibilidad = Q5_CZ | ◐ (H1) | Runtime y mesa |
| B4.3 | CX sale y entra | `Graphic view_10` visibilidad = Q4_CX | ◐ (H1) | Runtime y mesa |
| B4.4 | Caja según paso | ? | ? | Runtime |
| B4.5 | ≥2 animaciones de visibilidad | view_8/9/10, Button_1, textos por Etapa | ✔ CONFIG | — |

### B5 Información de proceso y alarmas
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B5.1 | Paso actual | campo "PASO" | ✔ CONFIG | valor en Runtime |
| B5.2 | Última lectura | campo "LECT." | ◐ | conserva último válido (PEND) |
| B5.3 | Contadores | NEGRAS/BLANCAS/RECIRC. | ✔ CONFIG | cuándo incrementan (mesa) |
| B5.4 | Cuatro alarmas "Equipo: causa" | HMI alarms 1–4 | ✔ CONFIG | texto completo |
| B5.5 | Visor con acuse | AlarmView + clase Errors | ◐ CONFIG | acuse en Runtime |

---

## 8. Qué sobra / qué conservar

| Elemento | Usos | Qué se perdería al retirarlo | Clasificación |
|---|---|---|---|
| `FC_HMI_Tiempos` (FC15) | ninguno (ya sin llamada) | nada | candidato a retirar |
| Ladder viejo (H5) | no llamado por OB1 | nada en ejecución; sí historial | candidato a retirar con evidencia |
| `Text field_1` en Ajustes | genera la advertencia | si está vacío, nada | candidato a retirar |
| Pantallas Inicio, Ayuda, Curvas, Usuario | navegación | no exigidas por B1.2 | opcional |
| Pruebas | mandos de laboratorio | prueba de ramas sin robot | opcional útil |
| `Trend_MA/MB/P6` | `FC_HMI_Animaciones` → Curvas | curvas | conservar |
| Tags `Ayuda_Visible`, `Tema` | sin referencias | retirados hoy | hecho |

---

## 9. Pruebas que solo se cierran en la mesa (orden)

1. Preparación: backup, docente presente, mesa despejada, persona en la seta. Descargar solo cambios (PLC) y HMI (Ctrl+L, panel en Transfer).
2. Seta: con la seta pulsada → alarma 8, sin movimiento; desenclavar + reconocer → no arranca; marcha → arranca. Cable cortado (A4.1) con el docente.
3. Reconocer dos veces seguidas (bit antes/al pulsar/tras soltar) con dos fallas sucesivas.
4. Cada pistón: salida / pistón físico / dibujo en el mismo instante, ida y vuelta.
5. Ajustes ±5/±100, límites y Restaurar; ver efecto en tiempo real (lectura, parada CZ, parada P1, vigilancia, espera robot). Capturar valores si aparece "+0".
6. Recetas NORMAL/LENTA.
7. Pruebas NEGRA/BLANCA/NO SEGURO y salir de pantalla con el botón pulsado.
8. Cíclico: dos vueltas (etapa 60/P2 y etapa 10/P6 en la segunda vuelta), desactivar en recorrido.
9. Alarmas 8–11 una por una, acusar en el visor, rearmar y marcha nueva.
10. Contadores: cuándo suman negras, blancas, recirculaciones (por lectura o por caja física: ver decisión docente).

---

## 10. Decisiones docentes pendientes
1. **Negra en cíclico:** hoy el código no la retira, la cuenta como negra, la manda por la ruta blanca (CW → MA) y vuelve por CX; no suma a blancas.
2. **Contadores:** si la misma caja que recircula se cuenta por **lectura** (cada vez que se lee) o por **caja física** (una sola vez). Hoy `CntRecirc` suma cada recirculación y `CntBlancas`/`CntNegras` cuentan al decidir/leer.

---

## 11. Resumen de lo que no se pudo verificar en esta pasada
Runtime y PLCSIM no se usaron (los comportamientos "SIM" quedan PEND); colores de sensores/motores/válvulas; caja y última lectura; Recetas; recorrido de navegación; texto completo de las alarmas y de la advertencia; `FC_Cintas_SCL` y la red 4 de `FC_HMI_Alarmas`.


---

## 12. Limpieza y renombrado `(NU)` del 13-dic (copia de trabajo, sin descargar, sin borrar)

**Respaldo previo:** `C:\Users\Susann\Documents\Automation\Clasificacion_Cajas_TCP_20261213_2153.zap20`. **Compilación PLC_1 tras renombrar:** 0 errores, 4 advertencias (todas en `FC_Fallas (NU) [FC8]`, red 4 y 5: etiquetas de salida `#Falla_Vigilancia`, `#Falla_Robot`, `#Falla_Enlace`, `#FallaDet` con lectura; bloque no utilizado, sin efecto en la ejecución). HMI no se tocó. Nada descargado, nada subido a Git.

Evidencia: estructura de llamadas desde Main [OB1] (único OB), estructura de dependencias y referencias cruzadas "Used by".

| tipo y número | nombre anterior | nombre final | estado | quién lo llama | función o motivo del desuso |
|---|---|---|---|---|---|
| FC3 | FC_Comunicacion | FC_Comunicacion (NU) | NO UTILIZADO | nadie | sustituido por FC_Enlace_PC / FB_Comm_PC |
| FC4 | FC_Cintas | FC_Cintas (NU) | NO UTILIZADO | nadie | sustituido por FC_Cintas_SCL |
| FC5 | FC_Cilindros | FC_Cilindros (NU) | NO UTILIZADO | nadie | sustituido por FC_Cilindros_SCL |
| FC8 | FC_Fallas | FC_Fallas (NU) | NO UTILIZADO | nadie | lógica ladder previa; fallas ahora en FB_Secuencia_SCL |
| FC9 | FC_Ordenes | FC_Ordenes (NU) | NO UTILIZADO | nadie | idem |
| FC10 | FC_Fase1_Lectura | FC_Fase1_Lectura (NU) | NO UTILIZADO | solo FB_Secuencia FB1 (nadie lo llama) | fases ladder previas |
| FC11 | FC_Fase2_Desvio | FC_Fase2_Desvio (NU) | NO UTILIZADO | solo FB1 | idem |
| FC12 | FC_Fase3_Retiro | FC_Fase3_Retiro (NU) | NO UTILIZADO | solo FB1 | idem |
| FC15 | FC_HMI_Tiempos | FC_HMI_Tiempos (NU) | NO UTILIZADO | nadie (se quitó de OB1 red 8) | un solo escritor de tiempos: FB_Principal_SCL |
| FB2 | FB_Tiempos | FB_Tiempos (NU) | NO UTILIZADO | nadie (solo DB_Tiempos DB13 como instancia) | temporizadores sueltos DB4–DB12 sin uso en OB |
| FB1 | FB_Secuencia | sin cambio | POR CONFIRMAR | nadie lo llama; DB_Secuencia DB14 es su instancia | **DB_Secuencia lo usan el programa activo, HMI y alarmas**; falta decidir si DB14 pasa a DB global independiente (cambio de estructura) o consultar al docente |

**Resumen:** 24 bloques de código (5 FB + 19 FC). USADOS 13 (3 FB: FB3, FB4, FB5; 10 FC: FC1, FC2, FC6, FC7, FC13, FC14, FC16, FC17, FC18, FC19). `(NU)` 10 (1 FB + 9 FC). POR CONFIRMAR 1 (FB1).

### External source files (no se borró ninguno)

| archivo | qué define | situación |
|---|---|---|
| `Enlace_TCP_PC.scl` | FB_Comm_PC, DB_Comm_PC, FC_Enlace_PC | VIGENTE; MD5 idéntico a `_v7` (BE2A76AB…9435); el FB5 activo coincide con v7 línea a línea (tConWd 3 s, tWd 1 s, envío con NDR OR tTx.Q) |
| `Enlace_TCP_PC_v7.scl` | los mismos 3 | igual a la anterior (duplicado exacto) |
| `Enlace_TCP_PC_v2` … `_v6.scl` | los mismos 3 | versiones anteriores superadas; candidatas a retirar cuando la usuaria lo confirme |
| `Diagnostico_Sensores.scl` | DB_Diagnostico, FC_Diagnostico_Sensores | coincide con FC19 activo (la copia de Descargas es antigua) |
| `FB_Principal_SCL.scl`, `FB_Secuencia_SCL.scl`, `FC_Cilindros_SCL.scl`, `FC_Cintas_SCL.scl` | un bloque cada una | única fuente por función; no hay duplicados |
| `Group_1` | carpeta vacía en el árbol | sin contenido visible |

Respuesta a la pregunta del enlace TCP: la fuente que reconstruye el enlace actual es `Enlace_TCP_PC_v7.scl` (idéntica a `Enlace_TCP_PC.scl`). Se comprobó con el hash MD5 y leyendo el FB_Comm_PC [FB5] y FC_Enlace_PC [FC18] activos en TIA. No se pudo abrir el contenido embebido de la fuente dentro de TIA (el doble clic lanza «Abrir con»).

## 13. Hallazgos de lógica de la auditoría del 13-dic (sin corregir)

1. **tVig 60→61 no se reinicia.** `#EtapaAnt := #Etapa` está en la última línea de FB_Secuencia_SCL (línea 244 en TIA) y `tVig.IN = vigilando AND (Etapa = EtapaAnt)` se evalúa al inicio del scan: en ese punto siempre son iguales. 60 y 61 están en `vigilando`, así que P1 solo recibe el resto del plazo de P2. Corrección mínima: guardar EtapaAnt justo tras la llamada a tVig, o reiniciar con marca propia. Confirmada en el proyecto guardado.
2. **T_Robot** cubre en un solo plazo solicitud, acuse y retiro (etapas 20, 21, 30). Retiro lento ⇒ Falla_Robot. Confirmada en proyecto.
3. **rP2/rP6** solo valen en su etapa; sensor ya en 1 al entrar a 60 o 10 ⇒ espera una caída y subida hasta vencer vigilancia. Pendiente de observación en mesa (`M_P2`, `Sec.rP2.Q`, `Sec.tVig.ET`, `DB_Diagnostico.Conteo_S5`).
4. **11→20:** en el scan en que vence tLect, `MB_Orden` y `PLC_CajaEnLectura` valen TRUE a la vez; MB cae al siguiente scan. Corrección mínima: `PLC_CajaEnLectura := (Etapa=20) AND NOT MB_Orden`. Confirmada en proyecto, efecto real pendiente de mesa.
5. **Enclavamientos** (confirmados en TIA): cintas `Permiso := EmergenciaOK AND NOT(CW/CZ/CX_Orden) AND NOT(CW/CZ/CX_Salida)`; cilindros `Permiso := EmergenciaOK AND NOT(MA/MB/MC_Salida)`; CW exige además `RB_FueraDeZona`. Los temporizadores de CZ/CX cuentan por etapa, no por válvula real: si el enclavamiento rechaza el empuje, la etapa avanza igual.
6. **Falla/emergencia:** 98→0 con `EmergenciaOK AND rReconocer` no limpia Falla_Vigilancia/Robot/Enlace (solo la salida de 99). Puede quedar etapa 0 con falla pendiente (la alarma se borra con Reconocer + EmergenciaOK + RB_Listo en FC_Alarmas). Red 4 de FC_HMI_Alarmas (bit 11, AlarmaRobotSinRespuesta) existe y está bien.
7. **FC_Entradas NW8:** «I8_Marcha OR HMI_Marcha» (no escribe en %I). Redes sin título en el proyecto: FC_Alarmas redes 1–4, 6, 8–12; Main redes 1–5, 7–10; FC_Seguridad 1–3; FC_HMI_Animaciones 1–6; FC_Entradas red 9.

### 12.1 Fuentes externas retiradas (13-dic, 22:19)
Con autorización de la usuaria se eliminaron de `PLC_1 > External source files` **`Enlace_TCP_PC_v2.scl`, `_v3.scl`, `_v4.scl`, `_v5.scl` y `_v6.scl`** (versiones intermedias superadas por v7). **Se conservan:** `Enlace_TCP_PC.scl` (vigente), `Enlace_TCP_PC_v7.scl` (copia idéntica, MD5 igual), `Diagnostico_Sensores.scl`, `FB_Principal_SCL.scl`, `FB_Secuencia_SCL.scl`, `FC_Cilindros_SCL.scl`, `FC_Cintas_SCL.scl` y la carpeta `Group_1`. Los bloques generados no cambiaron. Compilación PLC_1 posterior (solo cambios): 0 errores, 0 advertencias. Proyecto guardado. Los archivos v2–v6 siguen en disco en Descargas.

## 14. Correcciones de lógica del 13-dic (copia local de TIA, versión `FB_Secuencia_SCL` v0.3)

**Respaldos:** proyecto `C:\Users\Susann\Documents\Automation\Clasificacion_Cajas_TCP_20261213_2224.zap20` (antes de corregir) y fuente anterior en `tia\scl\respaldo_20261213_antes_correccion\FB_Secuencia_SCL.scl`. **Alcance:** solo `FB_Secuencia_SCL [FB3]` (interfaz sin cambios, por lo que `FB_Principal_SCL`, `DB16` e instancias no cambian). Regenerado desde `tia\scl\FB_Secuencia_SCL.scl` (fuente y bloque activo alineados; la fuente anterior quedó en TIA como `FB_Secuencia_SCL_v02_anterior.scl` hasta que se decida borrarla). **Nada descargado, nada subido a Git.**

| # | Rúbrica | Bloque / línea (TIA) | Qué pasaba | Corrección | Estado |
|---|---|---|---|---|---|
| 1 | A4.5 | FB3 líneas 34–39 | `EtapaAnt` se guardaba en la última línea; al inicio del scan `Etapa = EtapaAnt` siempre era TRUE y `tVig` no se reiniciaba en 60→61 (P1 recibía solo el resto del plazo de P2) | `#EtapaAnt := #Etapa;` justo después de `#tVig(...)` | Corregido; **comprobado por lectura**; efecto pendiente de mesa (prueba adicional E2-X, T6.23) |
| 2 | A4.2/A4.3 | FB3 etapa 0 y etapa 98 | 98→0 dejaba `Falla_*` activas con etapa 0, y en 0 la marcha no miraba fallas | 98 → 99 si hay `Falla_*` pendiente (se acusan con la regla de 99); la marcha en 0 exige además ninguna `Falla_*` | Corregido; por lectura; pendiente de mesa (prueba adicional E5-X, T7.5–T7.7) |
| 3 | A3 | FB3 etapas 11 y 20 y sección 6 | en el scan de `tLect.Q` coincidían `MB_Orden` y `PLC_CajaEnLectura`; la etapa 20 aceptaba un resultado ya presente | MB no se ordena en el scan de vencimiento; `PLC_CajaEnLectura := (Etapa=20) AND (EtapaAnt=20) AND (PLC_CajaEnLectura OR nRes=0)`; la etapa 20 solo evalúa resultados si la solicitud ya estaba publicada | Corregido; por lectura; la parada física se verá en mesa (E1 pasos 2–3, T6.22) |
| 4 | A3/A4.4 | `FC_Cintas_SCL`, `FC_Cilindros_SCL`, FB3 etapas 31, 50, 71 | ¿empuje rechazado de CZ/CX? | **No alcanzable**: en 50 y 71 la secuencia no ordena ninguna cinta y la emergencia pasa a 98 en el mismo scan, así que `Permiso` de cilindros no puede negarse con la secuencia en esa etapa. En CW sí (`RB_FueraDeZona` = 0): `tCW` no cuenta y `tVig` vence → falla 99 (sin espera indefinida) | Sin cambios; documentado |
| 5 | A2.5 | OB1 1–10, `FC_Seguridad` 1–3, `FC_Alarmas` 1–12, `FC_HMI_Animaciones` 1–6, `FC_Entradas` 7–9, `FC_Salidas` comentarios | redes sin título ni comentario; títulos de `FC_Entradas` 7–8 con nombres de tag equivocados; `FC_HMI_Animaciones` no anima: publica tendencias | títulos y comentarios completados; contenido real descrito | Hecho |

**Se mantiene para mañana:** flancos `rP2/rP6` (sin cambios), `T_Robot` como plazo total (solicitud + acuse + retiro), `FB1/DB14`, bloques `(NU)`, ruta de la negra en cíclico (decisión docente).

**Hallazgo adicional de lectura:** el comentario de la red 5 de `FC_Alarmas` y `FC_HMI_Alarmas` (red 4, bit 11) son correctos; `FC_Seguridad` red 1: `EmergenciaOK = M_EmergenciaOK AND NOT HMI_ParoSim`; `Reconocer_Cmd = HMI.HMI_Reconocer` (el acuse del visor no lo escribe).

**Compilación completa del PLC** (Software, rebuild all, 13-dic 22:41): **0 errores, 50 advertencias.** Por bloque: `FB_Secuencia_SCL (FB3)` 45 («The parameter '#Etapa' might not be initialized», lecturas de salidas propias del FB; incluye la lectura de `#PLC_CajaEnLectura` añadida), `FC_Fallas (NU) (FC8)` 4 (redes 4 y 5, etiquetas de salida con lectura), `FC_Alarmas (FC6)` 1 (red 9, `#AlarmaEmergencia` salida leída). No se modificó el HMI ni se recompiló.

### 14.1 Cierre del 13-dic (noche)

- **Archivo final de TIA (v0.3):** `C:\Users\Susann\Documents\Automation\Clasificacion_Cajas_TCP_20261213_2252.zap20` (creado con Project > Archive tras guardar y compilar). El de las 22:24 es **anterior** a las correcciones; el de las 21:53 es el original de la limpieza.
- **Nueva compilación completa (22:52): 0 errores / 50 advertencias** (igual que a las 22:41): `FB_Secuencia_SCL` 45, `FC_Fallas (NU)` 4, `FC_Alarmas` red 9: 1. Se completaron antes los títulos y comentarios de `FC_HMI_Alarmas` (título de bloque y redes 1–4) y se confirmó la red 12 de `FC_Alarmas`.
- **Análisis de advertencias:** `PLC_CajaEnLectura` (línea ~237 y ~394 de la fuente) es `VAR_OUTPUT` de un FB: vive en el DB de instancia y **conserva su valor entre scans a propósito** (autorretención de la solicitud); el valor inicial tras descarga es FALSE. `AlarmaEmergencia` (FC_Alarmas red 9) se asigna en la red 1 con bobina en todos los caminos antes de leerse. Ninguna es un defecto funcional; «no cambian el comportamiento» queda como razonamiento de lectura, no observación.
- **Falta de hoy a mañana:** identificar qué HMI hay en el panel (la pantalla nueva de Ajustes es de la copia local; la corrección v0.3 solo cambió el PLC) y, si es la vieja, cargar `HMI_1`.
- **Guías:** 01 (ficha por bloque, T1.7–T1.9, Pruebas 5.1, traza, recorridos A y B), 02 (resumen por indicador), 04 (E2-X y E5-X como pruebas adicionales sin puntuación; distinción del sexto caso).

