# Guía 2 – Fase 4: revisión según la rúbrica oficial (PLC, HMI, comunicación e informe)

Fuente: *Rúbrica de evaluación del Proyecto Final (IMT-343)*. Los **5 indicadores de cada criterio** son los oficiales, sin cambios. Marca ✔ solo si el indicador se cumple **por completo**.

| Indicadores cumplidos | Nivel | Puntos |
|---|---|---|
| 5 de 5 | Excelente | 100 % |
| 4 de 5 | Bueno | 75 % |
| 2 o 3 de 5 | Regular | 50 % |
| 0 o 1 de 5 | Deficiente | 0 % |

**Importante:** la Parte 1 (40 pts) se califica **solo sobre lo entregado en el LMS** (proyecto TIA archivado + informe PDF). Lo que no esté en lo entregado no se califica. Entrega: **15-dic, 23:59**.

| Bloque | Pts |
|---|---:|
| A. Programa del PLC | 16 |
| B. HMI | 10 |
| C. Comunicación PLC–robot | 4 |
| D. Informe | 10 |

---

## 0. Cómo leer esta guía (actualizada el 13-dic-2026 con el informe 05 v2)

**Origen de cada evidencia** (siempre se indica):
- **TIA** = visto por nosotros en TIA Portal V20 (configuración, referencias cruzadas, compilación). *No* es prueba de comportamiento.
- **SCL** = leído en el código fuente del repo (`tia/scl`), **no** cotejado línea a línea con el bloque compilado.
- **MESA** = pendiente: se comprobará mañana con PLC y HMI cargados. Nada está probado en simulación ni en mesa todavía.

**Los números `T…` remiten a la guía 01** (hoja del panel): una sola observación sirve en ambas guías. Los `E…` remiten a la guía 04.

### 0.1 Hechos de configuración registrados (TIA)
- OB1: red 8 **vacía** (se quitó la llamada a `FC_HMI_Tiempos`); **FC15 conservado**, ahora llamado `FC_HMI_Tiempos (NU) [FC15]`.
- Limpieza 13-dic (copia de trabajo, solo renombrado, nada borrado): los bloques que ningún OB alcanza se marcaron `(NU)`: `FC_Comunicacion`, `FC_Cintas`, `FC_Cilindros`, `FC_Fallas`, `FC_Ordenes`, `FC_Fase1_Lectura`, `FC_Fase2_Desvio`, `FC_Fase3_Retiro`, `FC_HMI_Tiempos`, `FB_Tiempos`. `FB_Secuencia [FB1]` queda por confirmar (define la estructura de `DB_Secuencia`). Detalle en informe 05, sección 12.
- `FB_Principal_SCL` (FB4) **escribe los nueve tiempos** en `DB_Ajustes` con `LIMIT` (200–30000; 1000–120000; 200–10000). Un solo escritor.
- Tags HMI renombrados: `Q6_CW` (%Q0.5) y `Q4_CX` (%Q0.3), coinciden con el PLC; CZ = `Q5_CZ` (%Q0.4).
- Tres **animaciones por visibilidad** (`Graphic view_8/9/10`, visibles con su salida = 1; sin movimiento) más `Circle_12/11/10` por apariencia.
- RECONOCER (Alarmas): Press = SetBit y Release = ResetBit sobre `HMI_Reconocer`; ningún bloque del PLC escribe ese bit.
- Compilaciones: **PLC (compilación completa, 13-dic 22:52, v0.3) 0 errores / 50 advertencias** (45 en `FB_Secuencia_SCL` por lectura de sus propias salidas, 4 en `FC_Fallas (NU)`, 1 en `FC_Alarmas` red 9; analizadas por lectura, ninguna es un defecto; «no cambian el comportamiento» no está observado en mesa). **HMI 0 errores / 1 advertencia** (compilación anterior, no modificado el 13-dic) ("No text is defined in the en-US language for the 'Text field_1'…", `Ajustes > Text field_1`).

### 0.2 Puntos abiertos (visibles)
| Abierto | Indicador | Cómo se cierra |
|---|---|---|
| ~~Redes sin título/comentario (OB1, `FC_Alarmas`, `FC_Seguridad`, `FC_HMI_Animaciones`)~~ | A2.5 | **Hecho el 13-dic** (ver fila A2.5); queda comprobar en TIA que ninguna red activa quedó sin título |
| Enclavamiento de cintas (no arrancar con cilindro extendido) y espera de retorno: `FC_Cintas_SCL` no revisado | A4.4 | Leer el SCL + T6.3–T6.8 |
| Colores de sensores, motores y válvulas, código verde/gris/rojo | B3.1–B3.4 | T6.9–T6.12 |
| Ida/vuelta de pistones y recorrido de la caja | B4.1–B4.4 | T6.3–T6.8, T6.13 |
| Última lectura conservada y acuse en el visor | B5.2, B5.5 | T6.16–T6.17, T7.1 |
| Objeto **EMERGENCIA** de Proceso aún sin identificar | B1.5, B3.5 | Mirar en TIA qué objeto se ve con Etapa 98 + T2.12 |
| ~~Red 4 de `FC_HMI_Alarmas` (bit 11) no abierta~~ | B5.4 | **Abierta el 13-dic**: copia `AlarmaRobotSinRespuesta` al bit 11; redes 1–4 con título y comentario; título de bloque puesto |
| Textos completos de las 4 alarmas sin leer | B5.4 | Abrir cada alarma en TIA + T7 |

---

## Resumen por indicador (13-dic, versión final v0.3; archivo `Clasificacion_Cajas_TCP_20261213_2252.zap20`)

«Confirmado en TIA» = visto en la configuración o el código, **no** probado con movimiento. «Mañana» = lo que solo la mesa puede confirmar.

| Indicador | Confirmado en TIA / por lectura (hoy) | Falta observar mañana | Evidencia (fila de guía 01 o 04) |
|---|---|---|---|
| A1 Estructura | OB1 de 10 redes solo con llamadas; FB/FC separados; DB por función; bloques sin uso marcados `(NU)`; `FB1/DB14` sin tocar (por confirmar) | Decidir si las 6 redes de `FC_Salidas` cuentan como copia (A1.5) | T1.2; árbol de bloques; informe 05 §12 |
| A2 Nomenclatura | Títulos y comentarios en OB1, `FC_Seguridad`, `FC_Alarmas`, `FC_HMI_Animaciones`, `FC_HMI_Alarmas`, `FC_Entradas`, `FC_Salidas` | Quitar «verificar en lab» de comentarios de E/S; Find de `%` | T6.3–T6.11 |
| A3 Secuencia | Etapas completas; 11→20 corregido (MB antes de la solicitud; solicitud solo sin resultado previo); contadores | Parada física de la caja en lectura; las tres salidas; cíclico y su desactivación; **sin dudas docentes abiertas** (ruta de la negra y conteo por lectura resueltos el 14-dic) | E1 pasos 2–3, E2–E4, T6.22, T6.18–T6.20 |
| A4 Seguridad | Seta NC; 6 salidas con `AND EmergenciaOK`; 98/99 sin rearranque; falla pendiente no se borra al salir de 98; `tVig` se reinicia en 60→61; CZ/CX rechazado no alcanzable, CW cubierto por `tVig` | Seis salidas a 0; recuperación con uno y dos RECONOCER; `tVig.ET` en 60→61; `T_Robot` y `T_Vigilancia` | E5 + E5-X, E2-X, T6.23–T6.25, T7.1–T7.7 |
| B1 Pantallas | Pantallas, plantilla y navegación presentes; ajuste de Ajustes (5 filas, 20 botones, Restaurar) en la copia local | **Qué HMI tiene el panel** (T1.8); recorrido real; solapes; objeto EMERGENCIA sin identificar | T1.8, T2.1–T2.13 |
| B2 Mandos | Tags con tipo PLC; selector, RECONOCER, límites | Efecto real de los botones y de Restaurar | T3.1–T3.12, T4.1–T4.9, T5.1–T5.11, T7.5–T7.9 |
| B3 Estados y colores | Apariencia de válvulas por tag | Colores de sensores, motores y falla | T6.9–T6.12 |
| B4 Animaciones | Tres vástagos por visibilidad | Ida y vuelta real en seis filas; recorrido y color de la caja | T6.3–T6.8, T6.13–T6.15 |
| B5 Información | PASO, LECT., contadores, cuatro alarmas (bits 8–11, redes 1–4 abiertas) | Última lectura conservada; incremento de contadores; acuse del visor | T6.16–T6.21, T7 (recorridos A y B) |

**Pendientes reales aunque compile:** (1) HMI cargado en el panel sin identificar; (2) todo el comportamiento en marcha sin observar; (3) ~~decisión docente sobre la negra en cíclico y el conteo~~ resuelta el 14-dic; (4) `FB1/DB14` por confirmar; (5) objeto EMERGENCIA de Proceso sin identificar.

---
## A. PROGRAMA DEL PLC (16 pts)

Columnas: *Pide* = lo que exige la rúbrica; *Evidencia hoy* = qué tenemos y de dónde; *Falta*; *Cómo comprobarlo mañana*; *Captura/registro*.

### A1. Estructura y modularidad (4)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| A1.1 | OB1 solo llama a bloques, sin lógica del proceso | OB1 de 10 redes: FC_Entradas, FC_Seguridad, FC_Enlace_PC + FB_Principal_SCL_DB, FC_Alarmas, FC_Salidas, FC_HMI_Alarmas, FC_HMI_Animaciones, (red 8 vacía), FC_Diagnostico_Sensores, red 10 vacía (**TIA**) | Confirmar que la red 3 (SCL) solo contiene las dos llamadas | T1.2 (OB1 en línea) | Captura de OB1 completo | |
| A1.2 | Bloques separados para secuencia, cintas, cilindros, comunicación y alarmas | Existen `FB_Secuencia_SCL`, `FC_Cintas_SCL`, `FC_Cilindros_SCL`, `FC_Enlace_PC`/`FB_Comm_PC`, `FC_Alarmas` (**TIA**: árbol; llamadas desde FB4 **SCL**) | Mostrar quién llama a cada uno | Captura del árbol + FB4 | Árbol de bloques | |
| A1.3 | FB con DB de instancia donde hay memoria; FC donde no | `FB_Secuencia_SCL` con TON/R_TRIG y `FB_Comm_PC` con TCON/TSEND/TRCV (multiinstancia `Sec` en `FB_Principal_SCL`, DB `DB_Comm_PC`, DB `FB_Principal_SCL_DB`); resto FC (**TIA**, call structure y referencias cruzadas del 13-dic). Los bloques ladder antiguos quedaron marcados `(NU)` (informe 05, sección 12) | Revisar cada bloque | Revisión en TIA | Lista bloque → tipo → motivo (sección 12 del informe 05) | |
| A1.4 | DB globales por función | `DB_Ajustes`, `DB_Alarmas`, `DB_Robot`, `DB_Secuencia`, `HMI`, `DB_Comm_PC`… (**TIA**) | — | — | Captura del árbol de DB | |
| A1.5 | Sin código copiado: mismo bloque con parámetros distintos | Cilindros por un solo bloque con parámetros (**SCL**); pero `FC_Salidas` repite el patrón `M_x AND EmergenciaOK` en 6 redes (**TIA**) | Decidir si esas 6 redes cuentan como copia | Criterio con el docente; opción: un FC con parámetro | Nota de la decisión | |

### A2. Variables y nomenclatura (4)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| A2.1 | **Todas** las E/S con nombre y **comentario** | I1–I8 y Q1–Q6 con comentario; algunos dicen "verificar en lab" (**TIA**); comentarios de `Q6_CW` (%Q0.5) y `Q4_CX` (%Q0.3) corregidos | Quitar "verificar en lab" tras comprobar; comentarios de marcas `Prueba_*` | Con las pruebas T6.3–T6.11 se confirma qué hace cada salida | Tabla de variables con comentarios | |
| A2.2 | Señales del robot con nombres `PLC_…` y `RB_…` en DB propio | `DB_Robot` con `RB_Listo`, `RB_FueraDeZona` (**TIA**); `PLC_*` escritos por FB4 (**SCL**) | Listar los 4 `PLC_` y 6 `RB_` exactos | Abrir `DB_Robot` | Captura de `DB_Robot` | |
| A2.3 | Un solo idioma y estilo | Mezcla `M_Emergencia_OK`, `HMI_ParoSim`, `Prueba_*` (**TIA**) | Criterio | Revisión de la tabla | Lista de excepciones | |
| A2.4 | Sin direcciones absolutas en la lógica | Lo visto es simbólico (OB1, FC2, FC6, FC7, FC13, FC14, FC15) (**TIA**) | Find de `%` y `DB1.` en todos los bloques activos | Buscar en TIA | Captura del Find sin resultados | |
| A2.5 | Cada segmento con **título y comentario** | **Hecho el 13-dic en la copia (TIA, guardado, compilado):** OB1 redes 1–10, `FC_Seguridad` 1–3, `FC_Alarmas` 1–12, `FC_HMI_Animaciones` 1–6, `FC_Entradas` red 9 y títulos de las redes 7–8 corregidos (tags reales `I8_Emergencia` %I0.7 e `I7_Marcha` %I0.6), comentarios de `FC_Salidas` redes 1–6 con su número. Redes 8 y 10 de OB1 y red 9 de `FC_Entradas` quedan **vacías a propósito** y así rotuladas | Revisar en TIA que cada red de los bloques activos tenga título y comentario (no se revisaron los bloques `(NU)`, `FC_HMI_Alarmas`, `FC_Salidas` títulos antiguos «verificar en lab») | Revisión red por red | Captura de cada bloque con títulos | |

### A3. Lógica de la secuencia (4)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| A3 (11→20) | Orden de parada y solicitud de lectura (11→20) | **Corregido el 13-dic (v0.3):** en el scan en que vence `T_Lectura` ya no se ordena MB; `PLC_CajaEnLectura` se publica un scan después (`EtapaAnt = 20`) y solo si el robot no tiene un resultado anterior (`nRes = 0`); la etapa 20 ignora resultados hasta que la solicitud estaba publicada. `FC_Enlace_PC` va antes de `FB_Principal_SCL` en OB1 red 3, por lo que el envío sale como pronto dos scans después de retirar MB. El PLC asegura el **orden de bits**; la parada física de la caja se verá en mesa | Ver `Q2_MB` y `PLC_CajaEnLectura` en línea; observar si la caja desliza | E1 pasos 2 y 3 | Captura con las dos señales | |
| A3.1 | Pasos claros, un solo paso activo | `Etapa` con CASE: 0, 10, 11, 20, 21, 30–32, 40, 41, 50, 51, 60–62, 70–72, 98, 99 (**SCL**) | Verlo en mesa | T6.2 | Lista de etapas vistas en orden | |
| A3.2 | Tres salidas de la lectura (negra, no segura, blanca) | Rutas 30–32, 40–51, 60–62 (**SCL**) | E1, E2, E3 | E1–E3 (guía 04) | Video + `Etapa` | |
| A3.3 | Cíclico, incluida su desactivación | Etapa 70 lee el selector; 71/72 (**SCL**). **Ruta de la negra en cíclico: resuelta el 14-dic** (cíclico = ninguna caja se retira; da vueltas; si se desactiva en medio de una lectura y es negra, el robot la recoge: prueba E4-X). **Conteo resuelto el 14-dic: por lectura de caja** (coincide con el programa) | E4 | E4 (guía 04) | Video de las dos vueltas y la desactivación | |
| A3.4 | Tiempos de posicionamiento y cilindros en un DB, ajustables desde el HMI | `DB_Ajustes` escrito por FB4 con límites (**TIA**); botones y Restaurar (**TIA**) | Efecto real | T3.1–T3.12, T4.1–T4.9 | Tabla de cadena panel→HMI→`DB_Ajustes`→PT (T3.4) | |
| A3.5 | Resultado memorizado y contadores | `DB_Secuencia.Resultado`, `CntNegras/Blancas/Recirc` (**SCL**) | Contar cajas | T6.16–T6.20 | Valores antes/después | |

### A4. Seguridad y enclavamientos (4)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| A4.1 | Seta NC: cable cortado detiene igual | `EmergenciaOK = M_Emergencia_OK AND NOT HMI_ParoSim` (`FC_Seguridad` red 1) (**TIA**) | Probarlo físicamente | E5 + cable cortado con el docente | Video; `I0.7` | |
| A4.2 | La seta apaga motores y válvulas, activa `PLC_Emergencia`, lleva a reposo | Las 6 salidas (`Q1_MA`…`Q4_CX`) llevan `AND EmergenciaOK` en `FC_Salidas` redes 1–6 (**TIA**); `PLC_Emergencia` y etapa 98 (**SCL**) | Ver las 6 salidas a 0, el bit en la trama y la etapa | T7.1, E5 | Tabla de observación con 6 Q | |
| A4.3 | Sin rearranque automático | Salidas de 98/99 exigen flanco de RECONOCER y marcha nueva (**TIA**, `FB_Secuencia_SCL` v0.3). **Corregido el 13-dic:** al salir de 98 con `Falla_*` pendiente se vuelve a 99 (no se borran las fallas); en etapa 0 la marcha exige además ninguna falla pendiente. Leído en el programa: desenclavar, acusar en el visor (no escribe `Reconocer_Cmd`) y RECONOCER no ponen `Etapa` en 10; hace falta el flanco de `Marcha_Cmd` en etapa 0 | Probar | T7.1–T7.7, E5 pasos 3 y 4 + prueba adicional E5-X (guía 04) | Video del desenclavado | |
| A4.4 | Enclavamientos 7.2 | Cilindros con cintas paradas y CW con `RB_FueraDeZona` (**TIA**); cintas: `Permiso = EmergenciaOK AND NOT(orden o salida de CW/CZ/CX)` (`FC_Cintas_SCL`, leído en TIA el 13-dic). **Empuje rechazado:** en 50 y 71 la secuencia no ordena ninguna cinta, así que el enclavamiento no puede negar CZ/CX con la emergencia sana (la emergencia pasa a 98 en el mismo scan): no alcanzable, sin cambios. En CW sí es alcanzable (`RB_FueraDeZona` = 0): `tCW` no cuenta y `tVig` vence → falla 99 | Leer `FC_Cintas_SCL`; ver el retorno | T6.4, T6.6, T6.8 (cinta arranca solo tras `T_Retorno`) | Etapa + salida + estado de la cinta en cada vuelta | |
| A4.5 | `T_Vigilancia` y `T_Robot` detienen en falla | `tVig`, `tRobot` → `Falla_*` → etapa 99 (**TIA**). **Corregido el 13-dic (v0.3):** `EtapaAnt` se guarda justo después de `tVig` (antes estaba al final del bloque y `Etapa = EtapaAnt` siempre era cierto): `tVig` se reinicia en 60→61 y P1 recibe todo `T_Vigilancia`. `T_Robot` sigue siendo **un solo plazo** para solicitud + acuse + retiro | Provocar cada una; ver `Sec.tVig.ET` en 60→61 | T7.3, T7.4, prueba adicional E2-X (guía 04) | Mensaje 4/3 y etapa 99; `ET` de `tVig` al pasar a 61 | |

Enclavamientos 7.2 a verificar: ningún cilindro empuja con cinta de origen o destino en movimiento; ninguna cinta arranca con cilindro extendido; CW solo con `RB_FueraDeZona`; un solo bit de resultado válido; cada cinta con tiempo de vigilancia. Nota: el enunciado propone `T_Vigilancia` = 10 s; nuestro valor es 25 s (ajustable).

Limpieza: tablas de modificación sin `HMI_Marcha`/`HMI_Ciclico` en TRUE sobrantes; sin forzados.

---

## B. HMI (10 pts)

### B1. Sinóptico y pantallas (2)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| B1.1 | Sinóptico con la disposición física: 3 cintas, 3 cilindros, 6 sensores, robot | Dibujo con esos elementos (**TIA**, editor) | Comparar con la Figura 1 | Mirar la mesa vs panel | Foto panel + mesa | |
| B1.2 | ≥3 pantallas: Proceso, Ajustes, Alarmas | Existen las tres (**TIA**) | — | T2.2, T2.4 | Captura de cada una | |
| B1.3 | Plantilla común: título, fecha/hora, navegación | Plantilla con barra y fecha/hora (**TIA**) | — | T2.9 | Foto del panel | |
| B1.4 | Se llega a todas y se vuelve | Barra de navegación (**TIA**) | Recorrido real | T2.1–T2.8 | Tabla T2 rellena | |
| B1.5 | Ningún objeto fuera de pantalla ni tapando a otro | En el editor los textos de estado se solapan, pero son excluyentes por rango de `Etapa` (Etapa 0, Etapa 99, PARO en 1–97) (**TIA**). **Abierto:** objeto EMERGENCIA | Verlo en el panel en las 4 situaciones | T2.10–T2.13 | Foto en cada situación | |

### B2. Variables y mandos (2)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| B2.1 | Variables externas con el mismo tipo que en el PLC | Tags Bool/Int/DInt (**TIA**) | — | Revisión tabla | Captura de la tabla HMI | |
| B2.2 | Selector normal/cíclico | `HMI_Ciclico`, control NORM en Proceso (**TIA**) | Efecto en mesa | E4 paso 1 | Foto del chip de modo | |
| B2.3 | Botón de reconocimiento | RECONOCER en Alarmas (Press SetBit / Release ResetBit) (**TIA**); falta revisar el de Proceso | Probar | T7.5–T7.9 | `HMI_Reconocer` 0→1→0 | |
| B2.4 | HMI no escribe en %I; bits de DB en OR con la entrada física | Reconocer usa bit de DB; Marcha = `M_Marcha` (**TIA/SCL**) | Ver `FC_Entradas` | Revisar OR de marcha | Captura de `FC_Entradas` | |
| B2.5 | Temporizadores con unidad y límites | Ajustes con ms y rangos; Recetas 200–10000 (**TIA**) | Efecto | T3.5–T3.7, T4.3–T4.4 | Valores en los topes | |

### B3. Estados y colores (2) — todo pendiente de ver

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| B3.1 | 6 sensores cambian de color | **Abierto:** no inspeccionado | Ver en panel y revisar apariencia | T6.9 | Foto con sensor activo/inactivo | |
| B3.2 | 3 motores | **Abierto:** no inspeccionado | idem | T6.10 | Foto | |
| B3.3 | 3 electroválvulas | `Circle_12/11/10` con apariencia por tag Q (**TIA**) | Ver el color | T6.11 | Foto | |
| B3.4 | Verde activo, gris detenido, rojo falla | **Abierto** | Ver los tres colores | T6.12 | Foto en falla | |
| B3.5 | Indicador del estado general | Textos por rango de `Etapa` (**TIA**); EMERGENCIA sin identificar | Ver en 4 situaciones | T2.10–T2.13 | Fotos | |

### B4. Animaciones (2)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| B4.1 | Vástago de CW sale y entra | `Graphic view_8` visible con `Q6_CW` = 1; sin movimiento (**TIA**) | Ida/vuelta en vivo | T6.3, T6.4 | Fotos ida y vuelta | |
| B4.2 | Vástago de CZ | `Graphic view_9` con `Q5_CZ` (**TIA**) | idem | T6.5, T6.6 | idem | |
| B4.3 | Vástago de CX | `Graphic view_10` con `Q4_CX` (**TIA**) | idem | T6.7, T6.8 | idem | |
| B4.4 | La caja se desplaza según el paso | **Abierto:** no inspeccionado | Ver | T6.13, T6.14 | Video | |
| B4.5 | ≥2 animaciones de visibilidad | `Graphic view_8/9/10`, `Button_1` (PARO, Etapa 1–97), textos por Etapa 0/99 (**TIA**) | — | T6.15 | Captura de propiedades | |

### B5. Información de proceso y alarmas (2)

| # | Pide | Evidencia hoy (origen) | Falta | Cómo comprobarlo | Captura / registro | ✔ |
|---|---|---|---|---|---|---|
| B5.1 | Paso actual | Campo PASO (**TIA**) | Valor vivo | T6.1, T6.2 | Foto | |
| B5.2 | Resultado de la última lectura | Campo LECT. (**TIA**) | Que conserve el último válido | T6.16, T6.17 | Fotos antes/después | |
| B5.3 | Contadores de negras, blancas y recirculaciones | Campos presentes (**TIA**) | Incremento real | T6.18–T6.20 | Valores antes/después | |
| B5.4 | Cuatro alarmas "Equipo: causa" | 4 alarmas clase Errors, bits 8–11 (**TIA**). **Abierto:** red 4 (bit 11) y textos completos | Abrir red 4 y textos | Abrir en TIA + T7.1–T7.4 | Textos completos | |
| B5.5 | Visor de alarmas con acuse | Visor y clase Errors (**TIA**); sin tag de acuse HMI | Acuse en vivo | tabla 7.1 de la guía 01 | Foto del visor con acuse | |

---

## C. COMUNICACIÓN PLC–ROBOT POR ETHERNET (4 pts)

### C1. Enlace Ethernet (2)

| # | Indicador (rúbrica) | Evidencia | ✔ |
|---|---|---|---|
| 1 | **Arquitectura documentada**: PLC, PC Ubuntu con ROS y HMI en el mismo switch, **IP fijas en la misma subred** | Diagrama de red con IP | |
| 2 | **Protocolo definido y configurado en el PLC**, con IP, puerto y parámetros documentados | TCP, PLC cliente `192.168.125.30`, servidor Ubuntu puerto 2000, trama de 4 bytes | |
| 3 | Señales de intercambio en **un DB propio** con nombres `PLC_…` y `RB_…` | `DB_Robot` (verificar nombres) | |
| 4 | **Nodo ROS en Python** que lee y escribe esas señales, **con su código entregado y comentado** | Código del servidor/nodo comentado en el informe | |
| 5 | **Enlace funcionando sin errores** | Log de 15 min sin caídas | |

### C2. Handshake y supervisión (2)

| # | Indicador (rúbrica) | ✔ |
|---|---|---|
| 1 | `PLC_CajaEnLectura` con la caja detenida en lectura | |
| 2 | El PLC guarda el resultado, activa `PLC_ResultadoRecibido` y desactiva `PLC_CajaEnLectura` | |
| 3 | `PLC_ResultadoRecibido` se desactiva cuando la PC borra el resultado; se envían `PLC_ModoCiclico` y `PLC_Emergencia` | |
| 4 | **Dos bits de resultado a la vez = "no seguro"** | |
| 5 | La **pérdida de comunicación se detecta** (señal de vida o estado de la conexión) y, junto con `RB_Listo` inactivo, **impide el arranque o detiene con alarma** | |

Esta parte la ejecuta Ubuntu: ver la carpeta `ubuntu/`.

---

## D. INFORME (10 pts) – PDF que se sube al LMS

### D1. Formato y redacción (2)
1. Carátula completa (asignatura, título, integrantes, grupo, fecha).
2. Orden de los entregables (sección 9.1 del enunciado).
3. Cada foto o captura con explicación técnica.
4. Figuras y tablas numeradas.
5. Redacción técnica clara. **No se aceptan informes con solo fotos o capturas sin explicación.**

### D2. Componentes y E/S verificadas (3)
1. Tabla de componentes **con fotos**.
2. Tabla de entradas completa (I0.0 a I0.7).
3. Tabla de salidas completa (Q0.0 a Q0.5).
4. **Resultado de continuidad o prueba funcional en cada E/S.**
5. Tabla de señales de intercambio con el robot y variables internas.

### D3. Documentación técnica (2)
1. Descripción escrita de la secuencia implementada.
2. Programa exportado y comentado.
3. Diagrama de red con IP y configuración de la conexión PLC–PC del robot.
4. Capturas explicadas de las pantallas del HMI.
5. Video de la demostración.

### D4. Pruebas y conclusiones (3)
1. Protocolo con los **6 casos de prueba** (negro, blanco, no seguro, cíclico, emergencia, falla de comunicación).
2. Resultado esperado, observado y **conformidad** en cada caso.
3. Problemas encontrados **con su causa**.
4. **Solución** de cada problema.
5. **Conclusiones técnicas propias.**

El enunciado (9.1) también pide un **GRAFCET completo** (con modo cíclico y emergencia): inclúyelo en el informe.

---

## Fallos intermitentes: ficha para registrar

| Dato | Etapa 60 (espera P2) | Etapa 10, 2.ª vuelta (espera P6) |
|---|---|---|
| ¿La caja llegó al sensor? | | |
| ¿Cambió la entrada online? | | |
| ¿El PLC vio el flanco? | | |
| ¿Qué temporizador venció? | | |

Estos fallos pueden costar pasos en E2 y E4: no los escondas subiendo tiempos; diagnostícalos. (Se registran en E2 paso 3 y E4 paso 3 de la guía 04.)

## Orden de trabajo recomendado

1. Hoy: documentación (esta guía, 01 y 04). No cambiar TIA, no descargar.
2. Mañana: bloque A y B de la guía 01 (reposo), luego C y D con el docente.
3. Tras las pruebas: cerrar en TIA los abiertos de 0.2 (títulos de redes, advertencia `Text field_1`, objetos de Proceso) según lo que se observe.
4. Archivar el proyecto TIA y subir PDF + proyecto al LMS antes del **15-dic 23:59**.
5. Ensayar E1–E5 (guía 04) dos veces cronometrado.







---

> **Actualización 14-dic-2026:** Ajustes con pasos ±250/±500 ms y tags HMI nuevos para los cinco tiempos (guía 07). Para B2.2/B2.5 y A3.4 la cadena panel → HMI → DB_Ajustes → PT se prueba con estos tags; la evidencia de mesa sigue pendiente.




> **Actualización 15-dic-2026 (A1/A2 hechos y pruebas de mesa).** Proyecto `Clasificacion_Cajas_TCP_FINALV2-H_20261215_1027`.
> - **A1:** nuevo `FC_Habilitar_Salida` [FC3] (LAD; entradas `Orden` y `EmergenciaOK`, salida `Salida`). Las seis redes de `FC_Salidas` lo llaman: M_MA→Q1_MA, M_MB→Q2_MB, M_MC→Q3_MC, M_CW→Q6_CW, M_CZ→Q5_CZ, M_CX→Q4_CX. Con esto A1.5 ya no repite la condición en seis redes. Los bloques `(NU)` ya se borraron del proyecto. `FB_Secuencia` [FB1] sigue como plantilla de `DB_Secuencia` [DB14]: **por consultar con el docente** (no borrar).
> - **A2:** títulos de las seis redes de `FC_Salidas` con su dirección; comentario «verificar Q0.3/Q0.5 en lab» reemplazado (mapa de salidas confirmado con el docente el 11-dic); cinco comentarios de la tabla de variables corregidos (`I8_Emergencia`, `Q1_MA`, `Q3_MC`, `M_Emergencia_OK`, `M_Marcha`). Búsqueda en el proyecto de `%`, `DBX`, `DBW` y `DBD`: `DBX`, `DBW` y `DBD` sin coincidencias; las de `%` están en títulos, comentarios, tabla de variables y accesos a bits `"HMI".Alarms.%X8…%X11` (variable simbólica, no dirección física). Estilo de nombres: prefijo + descripción en español; excepciones documentadas: `M_Emergencia_OK`, `HMI_ParoSim`, `Prueba_*`.
> - **Reparación:** en `FB_Principal_SCL` línea 4 había texto insertado dentro de `LIMIT(...)` (3 errores); se dejó igual que las otras líneas. Compilación: 0 errores / 1 advertencia (nivel de protección, normal).
> - Cargado al PLC por el grupo (solo cambios) y probado en la mesa: ver el resumen de la guía 04. Las casillas de esta guía siguen sin marcar: las marca el grupo con sus propios datos.


> **Actualización 15-dic-2026 (tarde, versión corregida, pendiente de probar).** El grupo preparó una versión corregida del proyecto (detalle en `documentacion/15_CAMBIOS_TIA_VERSION_CORREGIDA_15DIC.md`): se eliminó `FB_Secuencia` [FB1], `DB_Secuencia` [DB14] pasó a DB global con los mismos nombres, se quitaron redes vacías (OB1 queda con 8 redes) y se corrigieron títulos y comentarios; en el HMI se ordenó Proceso y se quitó `Text field_1` de Ajustes. Con eso el punto «por consultar con el docente» sobre `FB_Secuencia` deja de existir **si se adopta esa versión**. **No está probada** en mesa: las pruebas del 15-dic son de la versión anterior. Hasta decidirlo, A1.3/A1.5 y B1.5 se leen con la versión probada (`FINALV2-H`).
