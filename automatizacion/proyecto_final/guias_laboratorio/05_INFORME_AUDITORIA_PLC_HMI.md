# Informe de auditorÃ­a PLC + HMI (IMT-343) â€” versiÃ³n 2, 13-dic-2026 21:30

**Copia inspeccionada:** `C:\Users\Susann\Downloads\Clasificacion_Cajas_TCP.zap20\...` (TIA V20), guardada.
**Alcance:** A1â€“A4 y B1â€“B5 (mÃ¡s lo que afecta al robot desde el PLC). Fuera: Ubuntu, informe, defensa.

## Estados usados
- `CONFIG` verificado en configuraciÃ³n (TIA, editor/referencias cruzadas/compilaciÃ³n).
- `FUENTE` leÃ­do en el SCL del repo (`tia/scl`), **no** cotejado lÃ­nea a lÃ­nea con el bloque compilado (salvo donde se indica).
- `SIM` probado en simulaciÃ³n â†’ **nada en esta pasada** (no se usÃ³ PLCSIM ni Runtime).
- `MESA` observado en mesa â†’ **nada todavÃ­a**.
- `PEND` pendiente.

**Cambios hechos en la copia durante la auditorÃ­a (13-dic):** (1) quitada la llamada a `FC_HMI_Tiempos` en OB1 red 8 (red vacÃ­a, FC15 conservado); (2) tags HMI renombrados `Q4_CWâ†’Q6_CW`, `Q6_CXâ†’Q4_CX`; (3) comentarios PLC de `Q6_CW` y `Q4_CX` corregidos. CompilaciÃ³n PLC tras (1) y (3): 0 errores, 0 advertencias. **Nada descargado a la mesa. Nada subido a git.** En esta segunda pasada **no se modificÃ³ nada** (solo lectura y compilaciÃ³n de HMI).

---

## 1. QuÃ© quedÃ³ demostrado (CONFIG)

| # | Hecho | Evidencia |
|---|---|---|
| 1 | Orden real de OB1: `FC_Entradas`, `FC_Seguridad`, `FC_Enlace_PC`+`FB_Principal_SCL_DB`, `FC_Alarmas`, `FC_Salidas`, `FC_HMI_Alarmas`, `FC_HMI_Animaciones`, (red 8 vacÃ­a), `FC_Diagnostico_Sensores`, red 10 vacÃ­a | OB1 abierto |
| 2 | Un solo escritor de los tiempos: `FB_Principal_SCL` [FB4] escribe 9 tiempos en `DB_Ajustes` con `LIMIT` (200â€“30000 / 1000â€“120000 / 200â€“10000) | FB4 abierto en TIA |
| 3 | Cadena de cada pistÃ³n (ver Â§3) | Referencias cruzadas |
| 4 | Seta: `EmergenciaOK = M_Emergencia_OK AND NOT HMI.HMI_ParoSim` (`FC_Seguridad` red 1); cada salida fÃ­sica es `M_x AND EmergenciaOK` (`FC_Salidas` redes 1â€“6: Q1_MA, Q2_MB, Q3_MC, Q6_CW, Q5_CZ, Q4_CX) | FC2, FC7 abiertos |
| 5 | Marcha = `M_Marcha`; Reconocer = `HMI.HMI_Reconocer` (nivel, `FC_Seguridad` red 3) | FC2 |
| 6 | RECONOCER (Alarmas): Press = SetBit `HMI_Reconocer`, Release = ResetBit `HMI_Reconocer`. **NingÃºn bloque del PLC escribe ese bit.** Dos pulsaciones seguidas son posibles por diseÃ±o | Eventos del botÃ³n |
| 7 | Alarmas: `FC_Alarmas` â†’ `DB_Alarmas` â†’ `FC_HMI_Alarmas` â†’ `HMI.Alarms` bits 8â€“11 (Emergencia, ComunicaciÃ³n, Vigilancia, RobotSinRespuesta) â†’ 4 alarmas HMI clase "Errors" | FC6, FC13, HMI alarms |
| 8 | Pruebas NEGRA/BLANCA/NO SEGURO: Press SetBit / Release ResetBit | Eventos |
| 9 | Ajustes: 5 filas, 20 botones, Restaurar (5 SetTag), lÃ­mites de los 5 tags | Editor |
| 10 | CompilaciÃ³n HMI: 0 errores, 1 advertencia (texto en Â§6) | Compile |

---

## 2. Hallazgos que pueden costar puntos

| # | Hallazgo | DÃ³nde | Estado | CorrecciÃ³n mÃ­nima |
|---|---|---|---|---|
| H1 | **VÃ¡stagos con solo animaciÃ³n de visibilidad** (sin movimiento): `Graphic view_8` (CW), `_9` (CZ), `_10` (CX), cada uno visible cuando su tag = 1. Con salida 0 el vÃ¡stago no se dibuja; con 1 aparece. Hay tambiÃ©n un `Circle_x` que cambia de apariencia por tag. No se comprobÃ³ en Runtime si ida/vuelta "se distinguen" | Proceso | CONFIG (las tres; Movements vacÃ­o en las tres) | Si B4.1â€“3 exige "sale y entra", aÃ±adir objeto de reposo o animar posiciÃ³n; decidir con prueba en Runtime |
| H2 | **Segmentos sin tÃ­tulo/comentario** (A2.5): OB1 (redes 1, 2, 4â€¦), `FC_Alarmas` (casi todas), `FC_Seguridad` (el texto "Red 1 Seta NC sana" estÃ¡ en comentario, no en tÃ­tulo), `FC_HMI_Animaciones` | OB1, FC6, FC2, FC14 | CONFIG | Poner tÃ­tulo + comentario breve a cada red |
| H3 | **Advertencia HMI**: `Ajustes > Text field_1` sin texto en en-US | Ajustes | CONFIG | Borrar el objeto si estÃ¡ vacÃ­o/no usado, o definir texto. **No tocado** (auditorÃ­a) |
| H4 | **Comentarios de tags HMI desactualizados**: la tabla HMI aÃºn muestra el comentario viejo de `Q6_CW`/`Q4_CX` (copia propia del HMI); el comentario PLC ya estÃ¡ corregido | Tabla tags HMI | CONFIG | Se actualiza al sincronizar/compilar; verificar tras descargar |
| H5 | **Bloques ladder antiguos sin llamar** (`FB_Secuencia`, `FC_Fase1..3`, `FC_Ordenes`, `FC_Fallas`, `FB_Tiempos`, `FC_Cintas`, `FC_Cilindros`, `FC_HMI_Tiempos`) | Program blocks | CONFIG (OB1 no los llama; no revisado si `FB_Principal_SCL` los llama) | Conservar durante la revisiÃ³n; decidir antes de archivar |
| H6 | **Estado general / textos solapados en el editor**: `Text field_16` (Etapa = 99), `Text field_14` (Etapa = 0), botÃ³n `Button_1` PARO (Etapa 1â€“97). Son excluyentes por rangos de Etapa. No identifiquÃ© el objeto de EMERGENCIA (esperable Etapa = 98) | Proceso | CONFIG parcial | Confirmar en Runtime que nunca se ven dos a la vez |
| H7 | **Reconocer con la causa activa** (lÃ³gica): `FC_Alarmas` redes 3â€“5 borran las alarmas con `Reconocer AND EmergenciaOK AND RB_Listo` y las redes 6â€“8 las vuelven a activar si `Falla_*` sigue en 1; el FB (etapa 99) solo sale con reconocer + `RB_Listo` + seta sana. Con la seta pulsada o `RB_Listo` = 0, reconocer no rearma | FC6, FB (FUENTE) | CONFIG/FUENTE, SIM PEND | Probar en SIM/mesa |
| H8 | **Marca "retenida" por salir de Pruebas con botÃ³n pulsado**: sin evidencia; la etapa 21 espera resultados a cero | Pruebas | PEND | Probar en Runtime |

(Se retira el hallazgo previo de "doble escritor de tiempos": corregido, ver Â§1.)

---

## 3. Los tres pistones (CONFIG tras renombrado)

| Cilindro | Tag HMI â†’ PLC (dir.) | Objetos Proceso | Escritor PLC | AnimaciÃ³n inspeccionada |
|---|---|---|---|---|
| CW | `Q6_CW` â†’ `Q6_CW` (%Q0.5) | `Circle_12` (apariencia), `Graphic view_8` (visibilidad) | `FC_Salidas` red 4 "Cilindro cinta 2 a 3, junto al robot" | view_8: Visible si = 1 (rango 1â€“1), sin Movements |
| CZ | `Q5_CZ` â†’ `Q5_CZ` (%Q0.4) | `Circle_11`, `Graphic view_9` | `FC_Salidas` red 5 "Cilindro zona central, cinta 3 a 2" | view_9: Visible si = 1, sin Movements |
| CX | `Q4_CX` â†’ `Q4_CX` (%Q0.3) | `Circle_10`, `Graphic view_10` | `FC_Salidas` red 6 "Cilindro cinta 1 a 2, junto al retiro" | view_10: Visible si = 1, sin Movements |

**QuÃ© ve el operador (inferido de la configuraciÃ³n; no visto en Runtime):** salida 0 â†’ vÃ¡stago oculto, cÃ­rculo en su color de reposo; salida 1 â†’ vÃ¡stago visible. Ida y vuelta se distinguen por aparecer/desaparecer.
**Para la mesa:** comparar en el mismo instante salida (Q0.5/Q0.4/Q0.3), pistÃ³n fÃ­sico y dibujo, ida y vuelta, 3 cilindros. Las conclusiones previas sobre view_9/view_10 estaban extendidas sin evidencia; ahora estÃ¡n inspeccionadas.
Distinguir: **posiciÃ³n dibujada** (visibilidad), **orden elÃ©ctrica** (Q), **posiciÃ³n fÃ­sica** (solo MESA). Sin finales de carrera: el retorno es por `T_Retorno`.

---

## 4. Reconocer, falla (99) y emergencia (98) (FUENTE + CONFIG)

| Aspecto | Comportamiento |
|---|---|
| Bit `HMI_Reconocer` | 0 â†’ 1 al pulsar (SetBit), vuelve a 0 al soltar (ResetBit). Quien lo baja: el evento Release del botÃ³n (nadie en el PLC). Dos veces seguidas: posible si Release se ejecuta; **riesgo si se pierde el Release** (se queda en 1: el FB usa flanco R_TRIG, `FC_Alarmas` usa nivel) |
| Acuse del mensaje (visor) | Es independiente: alarma clase "Errors", sin tag de acuse HMI (`<No tag>`): se acusa en el visor |
| Rearme del proceso | Etapa 98: `EmergenciaOK` + flanco de Reconocer â†’ etapa 0. Etapa 99: flanco de Reconocer + `RB_Listo` + `EmergenciaOK` â†’ etapa 0 y borra `Falla_*` |
| Marcha nueva | SÃ­: etapa 0 solo avanza con flanco de marcha + `EmergenciaOK` + `RB_Listo` |
| Reconocer con causa activa | Seta pulsada o `RB_Listo` = 0 â†’ no sale de 98/99 (ver H7) |
| Alarma Emergencia | `FC_Alarmas` red 1 = NOT `EmergenciaOK`; red 2 la deja activa mientras Etapa = 98 |
| SIM | **PEND**: registrar bit antes / al pulsar / despuÃ©s de soltar y dos fallas sucesivas |

### Las cuatro alarmas

| Bit `HMI.Alarms` | Causa PLC | Alarma HMI | Texto (visible, recortado) |
|---|---|---|---|
| 8 | `DB_Alarmas.AlarmaEmergencia` (seta / etapa 98) | `Alarma_Emergencia` | "Seta: parada de emergencia" |
| 9 | `AlarmaComunicacion` (`Falla_Enlace`) | `Alarma_Comunicacion` | "ABB: falla de comunicaciÃ³n con elâ€¦" |
| 10 | `AlarmaVigilancia` (`Falla_Vigilancia`) | `Alarma_Vigilancia` | "Mesa: tiempo de vigilancia excedidoâ€¦" |
| 11 | `DB_Alarmas.AlarmaRobotSinRespuesta` (`Falla_Robot`) | `Alarma_RobotSinRespuesta` | "ABB: sin respuesta a la lectura deâ€¦" |

Los bits 8â€“10 los vi en `FC_HMI_Alarmas` (redes 1â€“3); el bit 11 consta en el trigger de la alarma 4 (`HMI.Alarms.x11`), no abrÃ­ la red 4 completa. ApariciÃ³n y acuse en el visor: **PEND (Runtime)**. Texto completo de cada mensaje: **PEND** (abrir cada alarma).

---

## 5. Proceso â€” indicadores

| Elemento | Estado |
|---|---|
| 6 sensores, 3 motores, 3 vÃ¡lvulas: colores y cÃ³digo verde/gris/rojo | PEND (no inspeccionados) |
| Indicador de estado general | CONFIG parcial (textos por rangos de Etapa, ver H6) |
| Dos animaciones de visibilidad | CONFIG: `Graphic view_8/9/10` (por tag Q), `Button_1` PARO (Etapa 1â€“97), `Text field_16` (Etapa 99), `Text field_14` (Etapa 0) |
| Caja: movimiento/color por ruta negra/blanca/no segura | PEND |
| PARO visible y accesible | CONFIG parcial: visible con Etapa 1â€“97 |
| Ãšltima lectura / contadores | Campos presentes (LECT., NEGRAS, BLANCAS, RECIRC.); comportamiento PEND |

---

## 6. Ajustes, Recetas, navegaciÃ³n y compilaciÃ³n

**Ajustes (CONFIG):** 5 filas Ã— (âˆ’100, âˆ’5, +5, +100), Restaurar = 2000 / 1000 / 4600 / 25000 / 15000 ms. Cadena de datos: tag HMI (`HMI [DB2]`) â†’ `FB_Principal_SCL` (con LIMIT) â†’ `DB_Ajustes` â†’ entrada PT del TON en `FB_Secuencia_SCL`. Los lÃ­mites de los tags estÃ¡n configurados. **Prueba extremo a extremo y "+0": PEND (Runtime/mesa).** Distinguir `T_CZ` (parada de cinta) y `T_CZ_empuje` (tiempo de vÃ¡lvula).
**Recetas:** PEND (CW, empuje CZ, CX, RET 200â€“10000; quÃ© escriben NORMAL/LENTA).
**NavegaciÃ³n:** barra con PROCESO, AJUSTES, RECETAS, ALARMAS, CURVAS, USUARIO + Inicio/"?" en plantilla comÃºn. Recorrido y regreso en Runtime: PEND.
**CompilaciÃ³n HMI_1 (hoy, 21:26):** `Compiling finished (errors: 0; warnings: 1)`. Advertencia: **HMI_1 > Screens > Ajustes > Text field_1: "No text is defined in the en-US language for the 'Text field_1' tâ€¦"** (texto recortado en pantalla). AdemÃ¡s, lÃ­nea informativa `Time stamp: 12/14/2026 1:19:25 AM - the device uses 14458â€¦` (recortada).
**CompilaciÃ³n PLC:** 0 errores, 0 advertencias.

---

## 7. Matriz de los 45 indicadores

Estado: âœ” cumplido en configuraciÃ³n / fuente; â— parcial; âœ˜ riesgo; ? pendiente. "MESA/SIM" pendiente en casi todos los de comportamiento.

### A1 Estructura y modularidad
| # | Indicador | Objeto/bloque | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A1.1 | OB1 solo llama bloques | Main [OB1] | 10 redes: solo llamadas (red 3 en SCL con 2 llamadas) | âœ” CONFIG | â€” |
| A1.2 | Bloques separados | `FB_Secuencia_SCL`, `FC_Cintas_SCL`, `FC_Cilindros_SCL`, `FC_Enlace_PC`/`FB_Comm_PC`, `FC_Alarmas` | Existen en el Ã¡rbol | âœ” CONFIG | confirmar quiÃ©n llama cada uno |
| A1.3 | FB con DB donde hay memoria, FC donde no | FB1â€“FB5, FC* | `FB_Secuencia_SCL` tiene TON/R_TRIG (FUENTE) | â— FUENTE | revisar cada bloque |
| A1.4 | DB por funciÃ³n | `DB_Ajustes`, `DB_Alarmas`, `DB_Robot`, `DB_Secuencia`, `DB_Comm_PC`, `DB_Diagnostico`, `DB_Tiempos` | Ã¡rbol | âœ” CONFIG | â€” |
| A1.5 | Sin cÃ³digo copiado | `FC_Cilindros_SCL` (3 cilindros por parÃ¡metros) | FUENTE; `FC_Salidas` repite el patrÃ³n en 6 redes | â— | valorar si 6 redes iguales cuentan como copia |

### A2 Variables y nomenclatura
| # | Indicador | Objeto | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A2.1 | E/S con nombre y comentario | Tabla PLC (60 tags) | I1â€“I8 y Q1â€“Q6 con comentario | âœ” CONFIG | comentarios aÃºn con "verificar en lab" |
| A2.2 | Nombres `PLC_`/`RB_` en DB propio | `DB_Robot` | `RB_Listo`, `RB_FueraDeZona` vistos; `PLC_*` en FB | â— | listar los 4 `PLC_` y 6 `RB_` en el DB |
| A2.3 | Idioma/estilo Ãºnico | tags | mezcla `M_Emergencia_OK`, `HMI_ParoSim`, `Prueba_*` | ? | criterio |
| A2.4 | Sin direcciones absolutas en la lÃ³gica | bloques | lo visto es simbÃ³lico (OB1, FC2, FC6, FC7, FC13, FC14, FC15) | â— CONFIG | Find de `%` y `DB1.` en todos |
| A2.5 | TÃ­tulo y comentario por segmento | OB1, FC2, FC6, FC14 | muchos sin tÃ­tulo (H2) | âœ˜ | completar |

### A3 LÃ³gica de la secuencia
| # | Indicador | Objeto | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A3.1 | Un paso activo | `#Etapa` (CASE) | FUENTE | âœ” FUENTE | SIM |
| A3.2 | Tres salidas de la lectura | etapas 21â†’30/31/â€¦ | FUENTE | âœ” FUENTE | E1â€“E3 mesa |
| A3.3 | CÃ­clico y su desactivaciÃ³n en recorrido | etapa 70 lee selector en vivo | FUENTE | âœ” FUENTE; **decisiÃ³n docente** | E4 mesa |
| A3.4 | Tiempos en DB y ajustables desde HMI | `DB_Ajustes`, Ajustes, Recetas | CONFIG | â— | probar en HMI |
| A3.5 | Resultado memorizado y contadores | `DB_Secuencia.Resultado`, `Cnt*` | FUENTE | âœ” FUENTE | contar cajas |

### A4 Seguridad y enclavamientos
| # | Indicador | Objeto | Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| A4.1 | Seta NC | `M_Emergencia_OK` (I0.7), `FC_Seguridad` red 1 | CONFIG | âœ” CONFIG | cable cortado (MESA) |
| A4.2 | Apaga motores y vÃ¡lvulas, `PLC_Emergencia`, reposo | `FC_Salidas`, FB | las 6 Q llevan `AND EmergenciaOK` (CONFIG); `PLC_Emergencia` y etapa 98 (FUENTE) | âœ” | trama y etapa en mesa |
| A4.3 | Sin rearranque | etapas 98/99â†’0 y marcha | FUENTE | âœ” FUENTE | mesa |
| A4.4 | Enclavamientos 7.2 | `FC_Cilindros_SCL`, `FC_Cintas_SCL` | cilindros con cintas paradas y CW con brazo fuera de zona (FUENTE); "ninguna cinta arranca con cilindro extendido" (`FC_Cintas_SCL`) no revisado | â— | revisar `FC_Cintas_SCL` |
| A4.5 | Vigilancia y robot en falla | `tVig`, `tRobot` | FUENTE | âœ” FUENTE | provocar cada una |

### B1 SinÃ³ptico y pantallas
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B1.1 | DisposiciÃ³n fÃ­sica | sinÃ³ptico con 3 cintas, sensores, cilindros, robot (editor) | â— CONFIG | comparar con la Fig. 1 |
| B1.2 | â‰¥3 pantallas (Proceso, Ajustes, Alarmas) | existen las tres | âœ” CONFIG | â€” |
| B1.3 | Plantilla comÃºn (tÃ­tulo, fecha/hora, navegaciÃ³n) | plantilla con barra y fecha/hora | âœ” CONFIG | â€” |
| B1.4 | Ida y vuelta a todas | barra de navegaciÃ³n | ? | Runtime |
| B1.5 | Sin solapes ni fuera de pantalla | solape en editor, excluyente por Etapa (H6) | â— | panel real |

### B2 Variables y mandos
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B2.1 | Variables externas, mismo tipo | tags Bool/Int/DInt vs PLC | âœ” CONFIG | â€” |
| B2.2 | Selector normal/cÃ­clico | `HMI_Ciclico`, control NORM en Proceso | âœ” CONFIG | Runtime |
| B2.3 | BotÃ³n de reconocimiento | RECONOCER (Alarmas, Proceso) | âœ” CONFIG | Runtime |
| B2.4 | No escribe en %I; bits de DB en OR | Marcha = `M_Marcha` (I8 OR HMI) por comentario; Reconocer usa bit de DB | â— | ver `FC_Entradas` |
| B2.5 | Temporizadores con unidad y lÃ­mites | Ajustes: ms visible y rangos; Recetas sin ver | â— CONFIG | Recetas |

### B3 Estados y colores (no inspeccionado: todo ?)
| # | Indicador | Estado | Pendiente |
|---|---|---|---|
| B3.1 | 6 sensores cambian de color | ? | revisar apariencia/tags M_P1â€“P6 |
| B3.2 | 3 motores | ? | tags Q1â€“Q3 |
| B3.3 | 3 electrovÃ¡lvulas | â— | `Circle_10/11/12` con apariencia por tag Q (CONFIG) |
| B3.4 | CÃ³digo verde/gris/rojo | ? | verificar colores y "rojo falla" |
| B3.5 | Estado general | â— | textos por Etapa (H6) |

### B4 Animaciones
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B4.1 | CW sale y entra | `Graphic view_8` visibilidad = Q6_CW | â— (H1) | Runtime y mesa |
| B4.2 | CZ sale y entra | `Graphic view_9` visibilidad = Q5_CZ | â— (H1) | Runtime y mesa |
| B4.3 | CX sale y entra | `Graphic view_10` visibilidad = Q4_CX | â— (H1) | Runtime y mesa |
| B4.4 | Caja segÃºn paso | ? | ? | Runtime |
| B4.5 | â‰¥2 animaciones de visibilidad | view_8/9/10, Button_1, textos por Etapa | âœ” CONFIG | â€” |

### B5 InformaciÃ³n de proceso y alarmas
| # | Indicador | Evidencia | Estado | Pendiente |
|---|---|---|---|---|
| B5.1 | Paso actual | campo "PASO" | âœ” CONFIG | valor en Runtime |
| B5.2 | Ãšltima lectura | campo "LECT." | â— | conserva Ãºltimo vÃ¡lido (PEND) |
| B5.3 | Contadores | NEGRAS/BLANCAS/RECIRC. | âœ” CONFIG | cuÃ¡ndo incrementan (mesa) |
| B5.4 | Cuatro alarmas "Equipo: causa" | HMI alarms 1â€“4 | âœ” CONFIG | texto completo |
| B5.5 | Visor con acuse | AlarmView + clase Errors | â— CONFIG | acuse en Runtime |

---

## 8. QuÃ© sobra / quÃ© conservar

| Elemento | Usos | QuÃ© se perderÃ­a al retirarlo | ClasificaciÃ³n |
|---|---|---|---|
| `FC_HMI_Tiempos` (FC15) | ninguno (ya sin llamada) | nada | candidato a retirar |
| Ladder viejo (H5) | no llamado por OB1 | nada en ejecuciÃ³n; sÃ­ historial | candidato a retirar con evidencia |
| `Text field_1` en Ajustes | genera la advertencia | si estÃ¡ vacÃ­o, nada | candidato a retirar |
| Pantallas Inicio, Ayuda, Curvas, Usuario | navegaciÃ³n | no exigidas por B1.2 | opcional |
| Pruebas | mandos de laboratorio | prueba de ramas sin robot | opcional Ãºtil |
| `Trend_MA/MB/P6` | `FC_HMI_Animaciones` â†’ Curvas | curvas | conservar |
| Tags `Ayuda_Visible`, `Tema` | sin referencias | retirados hoy | hecho |

---

## 9. Pruebas que solo se cierran en la mesa (orden)

1. PreparaciÃ³n: backup, docente presente, mesa despejada, persona en la seta. Descargar solo cambios (PLC) y HMI (Ctrl+L, panel en Transfer).
2. Seta: con la seta pulsada â†’ alarma 8, sin movimiento; desenclavar + reconocer â†’ no arranca; marcha â†’ arranca. Cable cortado (A4.1) con el docente.
3. Reconocer dos veces seguidas (bit antes/al pulsar/tras soltar) con dos fallas sucesivas.
4. Cada pistÃ³n: salida / pistÃ³n fÃ­sico / dibujo en el mismo instante, ida y vuelta.
5. Ajustes Â±5/Â±100, lÃ­mites y Restaurar; ver efecto en tiempo real (lectura, parada CZ, parada P1, vigilancia, espera robot). Capturar valores si aparece "+0".
6. Recetas NORMAL/LENTA.
7. Pruebas NEGRA/BLANCA/NO SEGURO y salir de pantalla con el botÃ³n pulsado.
8. CÃ­clico: dos vueltas (etapa 60/P2 y etapa 10/P6 en la segunda vuelta), desactivar en recorrido.
9. Alarmas 8â€“11 una por una, acusar en el visor, rearmar y marcha nueva.
10. Contadores: cuÃ¡ndo suman negras, blancas, recirculaciones (por lectura o por caja fÃ­sica: ver decisiÃ³n docente).

---

## 10. Decisiones docentes pendientes
1. **Negra en cÃ­clico:** hoy el cÃ³digo no la retira, la cuenta como negra, la manda por la ruta blanca (CW â†’ MA) y vuelve por CX; no suma a blancas.
2. **Contadores:** si la misma caja que recircula se cuenta por **lectura** (cada vez que se lee) o por **caja fÃ­sica** (una sola vez). Hoy `CntRecirc` suma cada recirculaciÃ³n y `CntBlancas`/`CntNegras` cuentan al decidir/leer.

---

## 11. Resumen de lo que no se pudo verificar en esta pasada
Runtime y PLCSIM no se usaron (los comportamientos "SIM" quedan PEND); colores de sensores/motores/vÃ¡lvulas; caja y Ãºltima lectura; Recetas; recorrido de navegaciÃ³n; texto completo de las alarmas y de la advertencia; `FC_Cintas_SCL` y la red 4 de `FC_HMI_Alarmas`.


---

## 12. Limpieza y renombrado `(NU)` del 13-dic (copia de trabajo, sin descargar, sin borrar)

**Respaldo previo:** `C:\Users\Susann\Documents\Automation\Clasificacion_Cajas_TCP_20261213_2153.zap20`. **CompilaciÃ³n PLC_1 tras renombrar:** 0 errores, 4 advertencias (todas en `FC_Fallas (NU) [FC8]`, red 4 y 5: etiquetas de salida `#Falla_Vigilancia`, `#Falla_Robot`, `#Falla_Enlace`, `#FallaDet` con lectura; bloque no utilizado, sin efecto en la ejecuciÃ³n). HMI no se tocÃ³. Nada descargado, nada subido a Git.

Evidencia: estructura de llamadas desde Main [OB1] (Ãºnico OB), estructura de dependencias y referencias cruzadas "Used by".

| tipo y nÃºmero | nombre anterior | nombre final | estado | quiÃ©n lo llama | funciÃ³n o motivo del desuso |
|---|---|---|---|---|---|
| FC3 | FC_Comunicacion | FC_Comunicacion (NU) | NO UTILIZADO | nadie | sustituido por FC_Enlace_PC / FB_Comm_PC |
| FC4 | FC_Cintas | FC_Cintas (NU) | NO UTILIZADO | nadie | sustituido por FC_Cintas_SCL |
| FC5 | FC_Cilindros | FC_Cilindros (NU) | NO UTILIZADO | nadie | sustituido por FC_Cilindros_SCL |
| FC8 | FC_Fallas | FC_Fallas (NU) | NO UTILIZADO | nadie | lÃ³gica ladder previa; fallas ahora en FB_Secuencia_SCL |
| FC9 | FC_Ordenes | FC_Ordenes (NU) | NO UTILIZADO | nadie | idem |
| FC10 | FC_Fase1_Lectura | FC_Fase1_Lectura (NU) | NO UTILIZADO | solo FB_Secuencia FB1 (nadie lo llama) | fases ladder previas |
| FC11 | FC_Fase2_Desvio | FC_Fase2_Desvio (NU) | NO UTILIZADO | solo FB1 | idem |
| FC12 | FC_Fase3_Retiro | FC_Fase3_Retiro (NU) | NO UTILIZADO | solo FB1 | idem |
| FC15 | FC_HMI_Tiempos | FC_HMI_Tiempos (NU) | NO UTILIZADO | nadie (se quitÃ³ de OB1 red 8) | un solo escritor de tiempos: FB_Principal_SCL |
| FB2 | FB_Tiempos | FB_Tiempos (NU) | NO UTILIZADO | nadie (solo DB_Tiempos DB13 como instancia) | temporizadores sueltos DB4â€“DB12 sin uso en OB |
| FB1 | FB_Secuencia | sin cambio | POR CONFIRMAR | nadie lo llama; DB_Secuencia DB14 es su instancia | **DB_Secuencia lo usan el programa activo, HMI y alarmas**; falta decidir si DB14 pasa a DB global independiente (cambio de estructura) o consultar al docente |

**Resumen:** 24 bloques de cÃ³digo (5 FB + 19 FC). USADOS 13 (3 FB: FB3, FB4, FB5; 10 FC: FC1, FC2, FC6, FC7, FC13, FC14, FC16, FC17, FC18, FC19). `(NU)` 10 (1 FB + 9 FC). POR CONFIRMAR 1 (FB1).

### External source files (no se borrÃ³ ninguno)

| archivo | quÃ© define | situaciÃ³n |
|---|---|---|
| `Enlace_TCP_PC.scl` | FB_Comm_PC, DB_Comm_PC, FC_Enlace_PC | VIGENTE; MD5 idÃ©ntico a `_v7` (BE2A76ABâ€¦9435); el FB5 activo coincide con v7 lÃ­nea a lÃ­nea (tConWd 3 s, tWd 1 s, envÃ­o con NDR OR tTx.Q) |
| `Enlace_TCP_PC_v7.scl` | los mismos 3 | igual a la anterior (duplicado exacto) |
| `Enlace_TCP_PC_v2` â€¦ `_v6.scl` | los mismos 3 | versiones anteriores superadas; candidatas a retirar cuando la usuaria lo confirme |
| `Diagnostico_Sensores.scl` | DB_Diagnostico, FC_Diagnostico_Sensores | coincide con FC19 activo (la copia de Descargas es antigua) |
| `FB_Principal_SCL.scl`, `FB_Secuencia_SCL.scl`, `FC_Cilindros_SCL.scl`, `FC_Cintas_SCL.scl` | un bloque cada una | Ãºnica fuente por funciÃ³n; no hay duplicados |
| `Group_1` | carpeta vacÃ­a en el Ã¡rbol | sin contenido visible |

Respuesta a la pregunta del enlace TCP: la fuente que reconstruye el enlace actual es `Enlace_TCP_PC_v7.scl` (idÃ©ntica a `Enlace_TCP_PC.scl`). Se comprobÃ³ con el hash MD5 y leyendo el FB_Comm_PC [FB5] y FC_Enlace_PC [FC18] activos en TIA. No se pudo abrir el contenido embebido de la fuente dentro de TIA (el doble clic lanza Â«Abrir conÂ»).

## 13. Hallazgos de lÃ³gica de la auditorÃ­a del 13-dic (sin corregir)

1. **tVig 60â†’61 no se reinicia.** `#EtapaAnt := #Etapa` estÃ¡ en la Ãºltima lÃ­nea de FB_Secuencia_SCL (lÃ­nea 244 en TIA) y `tVig.IN = vigilando AND (Etapa = EtapaAnt)` se evalÃºa al inicio del scan: en ese punto siempre son iguales. 60 y 61 estÃ¡n en `vigilando`, asÃ­ que P1 solo recibe el resto del plazo de P2. CorrecciÃ³n mÃ­nima: guardar EtapaAnt justo tras la llamada a tVig, o reiniciar con marca propia. Confirmada en el proyecto guardado.
2. **T_Robot** cubre en un solo plazo solicitud, acuse y retiro (etapas 20, 21, 30). Retiro lento â‡’ Falla_Robot. Confirmada en proyecto.
3. **rP2/rP6** solo valen en su etapa; sensor ya en 1 al entrar a 60 o 10 â‡’ espera una caÃ­da y subida hasta vencer vigilancia. Pendiente de observaciÃ³n en mesa (`M_P2`, `Sec.rP2.Q`, `Sec.tVig.ET`, `DB_Diagnostico.Conteo_S5`).
4. **11â†’20:** en el scan en que vence tLect, `MB_Orden` y `PLC_CajaEnLectura` valen TRUE a la vez; MB cae al siguiente scan. CorrecciÃ³n mÃ­nima: `PLC_CajaEnLectura := (Etapa=20) AND NOT MB_Orden`. Confirmada en proyecto, efecto real pendiente de mesa.
5. **Enclavamientos** (confirmados en TIA): cintas `Permiso := EmergenciaOK AND NOT(CW/CZ/CX_Orden) AND NOT(CW/CZ/CX_Salida)`; cilindros `Permiso := EmergenciaOK AND NOT(MA/MB/MC_Salida)`; CW exige ademÃ¡s `RB_FueraDeZona`. Los temporizadores de CZ/CX cuentan por etapa, no por vÃ¡lvula real: si el enclavamiento rechaza el empuje, la etapa avanza igual.
6. **Falla/emergencia:** 98â†’0 con `EmergenciaOK AND rReconocer` no limpia Falla_Vigilancia/Robot/Enlace (solo la salida de 99). Puede quedar etapa 0 con falla pendiente (la alarma se borra con Reconocer + EmergenciaOK + RB_Listo en FC_Alarmas). Red 4 de FC_HMI_Alarmas (bit 11, AlarmaRobotSinRespuesta) existe y estÃ¡ bien.
7. **FC_Entradas NW8:** Â«I8_Marcha OR HMI_MarchaÂ» (no escribe en %I). Redes sin tÃ­tulo en el proyecto: FC_Alarmas redes 1â€“4, 6, 8â€“12; Main redes 1â€“5, 7â€“10; FC_Seguridad 1â€“3; FC_HMI_Animaciones 1â€“6; FC_Entradas red 9.

### 12.1 Fuentes externas retiradas (13-dic, 22:19)
Con autorizaciÃ³n de la usuaria se eliminaron de `PLC_1 > External source files` **`Enlace_TCP_PC_v2.scl`, `_v3.scl`, `_v4.scl`, `_v5.scl` y `_v6.scl`** (versiones intermedias superadas por v7). **Se conservan:** `Enlace_TCP_PC.scl` (vigente), `Enlace_TCP_PC_v7.scl` (copia idÃ©ntica, MD5 igual), `Diagnostico_Sensores.scl`, `FB_Principal_SCL.scl`, `FB_Secuencia_SCL.scl`, `FC_Cilindros_SCL.scl`, `FC_Cintas_SCL.scl` y la carpeta `Group_1`. Los bloques generados no cambiaron. CompilaciÃ³n PLC_1 posterior (solo cambios): 0 errores, 0 advertencias. Proyecto guardado. Los archivos v2â€“v6 siguen en disco en Descargas.

## 14. Correcciones de lÃ³gica del 13-dic (copia local de TIA, versiÃ³n `FB_Secuencia_SCL` v0.3)

**Respaldos:** proyecto `C:\Users\Susann\Documents\Automation\Clasificacion_Cajas_TCP_20261213_2224.zap20` (antes de corregir) y fuente anterior en `tia\scl\respaldo_20261213_antes_correccion\FB_Secuencia_SCL.scl`. **Alcance:** solo `FB_Secuencia_SCL [FB3]` (interfaz sin cambios, por lo que `FB_Principal_SCL`, `DB16` e instancias no cambian). Regenerado desde `tia\scl\FB_Secuencia_SCL.scl` (fuente y bloque activo alineados; la fuente anterior quedÃ³ en TIA como `FB_Secuencia_SCL_v02_anterior.scl` hasta que se decida borrarla). **Nada descargado, nada subido a Git.**

| # | RÃºbrica | Bloque / lÃ­nea (TIA) | QuÃ© pasaba | CorrecciÃ³n | Estado |
|---|---|---|---|---|---|
| 1 | A4.5 | FB3 lÃ­neas 34â€“39 | `EtapaAnt` se guardaba en la Ãºltima lÃ­nea; al inicio del scan `Etapa = EtapaAnt` siempre era TRUE y `tVig` no se reiniciaba en 60â†’61 (P1 recibÃ­a solo el resto del plazo de P2) | `#EtapaAnt := #Etapa;` justo despuÃ©s de `#tVig(...)` | Corregido; **comprobado por lectura**; efecto pendiente de mesa (prueba adicional E2-X, T6.23) |
| 2 | A4.2/A4.3 | FB3 etapa 0 y etapa 98 | 98â†’0 dejaba `Falla_*` activas con etapa 0, y en 0 la marcha no miraba fallas | 98 â†’ 99 si hay `Falla_*` pendiente (se acusan con la regla de 99); la marcha en 0 exige ademÃ¡s ninguna `Falla_*` | Corregido; por lectura; pendiente de mesa (prueba adicional E5-X, T7.5â€“T7.7) |
| 3 | A3 | FB3 etapas 11 y 20 y secciÃ³n 6 | en el scan de `tLect.Q` coincidÃ­an `MB_Orden` y `PLC_CajaEnLectura`; la etapa 20 aceptaba un resultado ya presente | MB no se ordena en el scan de vencimiento; `PLC_CajaEnLectura := (Etapa=20) AND (EtapaAnt=20) AND (PLC_CajaEnLectura OR nRes=0)`; la etapa 20 solo evalÃºa resultados si la solicitud ya estaba publicada | Corregido; por lectura; la parada fÃ­sica se verÃ¡ en mesa (E1 pasos 2â€“3, T6.22) |
| 4 | A3/A4.4 | `FC_Cintas_SCL`, `FC_Cilindros_SCL`, FB3 etapas 31, 50, 71 | Â¿empuje rechazado de CZ/CX? | **No alcanzable**: en 50 y 71 la secuencia no ordena ninguna cinta y la emergencia pasa a 98 en el mismo scan, asÃ­ que `Permiso` de cilindros no puede negarse con la secuencia en esa etapa. En CW sÃ­ (`RB_FueraDeZona` = 0): `tCW` no cuenta y `tVig` vence â†’ falla 99 (sin espera indefinida) | Sin cambios; documentado |
| 5 | A2.5 | OB1 1â€“10, `FC_Seguridad` 1â€“3, `FC_Alarmas` 1â€“12, `FC_HMI_Animaciones` 1â€“6, `FC_Entradas` 7â€“9, `FC_Salidas` comentarios | redes sin tÃ­tulo ni comentario; tÃ­tulos de `FC_Entradas` 7â€“8 con nombres de tag equivocados; `FC_HMI_Animaciones` no anima: publica tendencias | tÃ­tulos y comentarios completados; contenido real descrito | Hecho |

**Se mantiene para maÃ±ana:** flancos `rP2/rP6` (sin cambios), `T_Robot` como plazo total (solicitud + acuse + retiro), `FB1/DB14`, bloques `(NU)`, ruta de la negra en cÃ­clico (decisiÃ³n docente).

**Hallazgo adicional de lectura:** el comentario de la red 5 de `FC_Alarmas` y `FC_HMI_Alarmas` (red 4, bit 11) son correctos; `FC_Seguridad` red 1: `EmergenciaOK = M_EmergenciaOK AND NOT HMI_ParoSim`; `Reconocer_Cmd = HMI.HMI_Reconocer` (el acuse del visor no lo escribe).

**CompilaciÃ³n completa del PLC** (Software, rebuild all, 13-dic 22:41): **0 errores, 50 advertencias.** Por bloque: `FB_Secuencia_SCL (FB3)` 45 (Â«The parameter '#Etapa' might not be initializedÂ», lecturas de salidas propias del FB; incluye la lectura de `#PLC_CajaEnLectura` aÃ±adida), `FC_Fallas (NU) (FC8)` 4 (redes 4 y 5, etiquetas de salida con lectura), `FC_Alarmas (FC6)` 1 (red 9, `#AlarmaEmergencia` salida leÃ­da). No se modificÃ³ el HMI ni se recompilÃ³.

### 14.1 Cierre del 13-dic (noche)

- **Archivo final de TIA (v0.3):** `C:\Users\Susann\Documents\Automation\Clasificacion_Cajas_TCP_20261213_2252.zap20` (creado con Project > Archive tras guardar y compilar). El de las 22:24 es **anterior** a las correcciones; el de las 21:53 es el original de la limpieza.
- **Nueva compilaciÃ³n completa (22:52): 0 errores / 50 advertencias** (igual que a las 22:41): `FB_Secuencia_SCL` 45, `FC_Fallas (NU)` 4, `FC_Alarmas` red 9: 1. Se completaron antes los tÃ­tulos y comentarios de `FC_HMI_Alarmas` (tÃ­tulo de bloque y redes 1â€“4) y se confirmÃ³ la red 12 de `FC_Alarmas`.
- **AnÃ¡lisis de advertencias:** `PLC_CajaEnLectura` (lÃ­nea ~237 y ~394 de la fuente) es `VAR_OUTPUT` de un FB: vive en el DB de instancia y **conserva su valor entre scans a propÃ³sito** (autorretenciÃ³n de la solicitud); el valor inicial tras descarga es FALSE. `AlarmaEmergencia` (FC_Alarmas red 9) se asigna en la red 1 con bobina en todos los caminos antes de leerse. Ninguna es un defecto funcional; Â«no cambian el comportamientoÂ» queda como razonamiento de lectura, no observaciÃ³n.
- **Falta de hoy a maÃ±ana:** identificar quÃ© HMI hay en el panel (la pantalla nueva de Ajustes es de la copia local; la correcciÃ³n v0.3 solo cambiÃ³ el PLC) y, si es la vieja, cargar `HMI_1`.
- **GuÃ­as:** 01 (ficha por bloque, T1.7â€“T1.9, Pruebas 5.1, traza, recorridos A y B), 02 (resumen por indicador), 04 (E2-X y E5-X como pruebas adicionales sin puntuaciÃ³n; distinciÃ³n del sexto caso).

