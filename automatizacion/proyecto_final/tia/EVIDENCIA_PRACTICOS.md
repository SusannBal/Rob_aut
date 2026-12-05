# Evidencia de estilo de Susann (TIA Portal / S7-1200)

Fuente (solo lectura): `C:\Users\Susann\Documents\UCB\8-SEMESTRE\AUTOMATIZACION_IND\` (TIA_PORTAL y Practicos).
Los proyectos `.ap20` (unos 45) son binarios y no se leyeron. Lo legible son las tablas de tags exportadas, un `.scl`, guías `.md` y PDF de enunciados.

## 1. Archivos hallados (raíz TIA_PORTAL salvo indicación)

| Ruta | Qué contiene |
|---|---|
| `01_PRACTICOS\01_examen_prueba\tags_prensa.xlsx` (copias en `examenes_extras\02_muestra_examen\`, `HMI\examen\01_examen\`) | Tabla de tags real de la prensa: I/Q y marcas imagen (xlsx) |
| `01_PRACTICOS\01_examen_prueba\tags_memorias.xlsx` | Memorias de proceso M1/M2/M3 |
| `01_PRACTICOS\01_examen_prueba\Documentacion_Puerta_Garaje.md` | Documentación propia: bloques, variables, pruebas PLCSIM |
| `HMI\Ej6_fuentes\Ej6_HMI_bloques.scl` | Único código fuente SCL exportado: DB `HMI`, DB `DB_Receta`, FC `Mandos_HMI`, FC `Animacion_Alarmas` |
| `HMI\guias\**\*.md` (en especial `03_EXAMEN\Ej34_Prensa_industrial\GUIA_EJ34_PRENSA_HMI.md`, `03_EXAMEN\Ej06_Limpieza_aceitunas\`, `00_GENERAL\GUIA_GENERAL_PLC_HMI_DESDE_CERO.md`) | Guías con nombres de FC/DB/tags de sus proyectos reales y rúbrica (C1 PLC, C3 Variables, etc.) |
| `Practicos\Practica1\Practica Nº1.pdf`, `Practicos\Practica Nº 2.pdf`, `Practicos\Practicas Nº 3.pdf` | Enunciados con mapa de E/S absoluto |
| `...\Logs\*.xml/.html` (MassDataHandler) | Solo logs de importación de tags, sin tags. El de Pozos_Riego falló con "does not have the required format" |

Sin contenido legible:
- `Practicos\Practica N4.pdf` y `Practicos\Evaluacion Elemento de Competencia.pdf` son escaneos, sin texto.
- No hay `.scl` ni XML SimaticML de bloques LAD/FC aparte del `Ej6_HMI_bloques.scl`.

## 2. Ejemplos textuales reales

Entradas físicas (prensa): `I1_Marcha %I0.0`, `I2_Paro_Emergencia %I0.1`, `I3_Sensor_Lamina`, `I6_FC_Inferior %I0.5`, `I7_Barrera_Seguridad`, `I8_FC_Superior`, `I11_Llave_Rearme %I1.2`, `I12_Reset_Contador %I1.3`.

Salidas físicas (prensa): `Q1_Bajada_Prensa %Q0.0`, `Q2_Freno_Prensa`, `Q3_Subida_Prensa`, `Q4_Motor_Derecha %Q0.3`, `Q5_Motor_Izquierda`.

Marcas imagen de entradas, en `%M100.x` y `%M101.x`: `M_Marcha %M100.0`, `M_Paro_Emergencia`, `M_FC_Inferior %M100.5`, `M_Reset_Contador %M101.3`. El comentario es "Imagen de I1_Marcha: Pulsador de marcha general".

Marcas de mando de salidas, en `%M200.x`: `M_Bajada_Prensa %M200.0`, `M_Motor_Izquierda %M200.4`. El comentario es "Mando de Q1_Bajada_Prensa: ...".

Memorias de proceso, en `%M300.x` y `%M301.x`:
- `M1_Sistema_Activo %M300.0`
- `M2_Proceso_Prensado %M300.1`
- `M3_Freno %M300.6`
- `M_Fin_Bajada %M300.2`
- `M_Pulso_Freno %M300.5`
- `M_Bloqueo_Intrusiones %M301.0`
- `M_Lote_Completo %M301.5`

Tags de tendencia en MW: `Trend_Q1 (%MW504)`, `Trend_Q3 (%MW506)`.

Puerta de garaje:
- `I_Pulsador_Apertura %I0.1`, `I_Paro_Emergencia_NC`, `I_FC_Superior`, `I_Fotocelula`
- `Q_KM1_Subida %Q0.1`, `Q_KM2_Bajada`, `Q_Luz_Averia_Motor`
- `M_Sistema_OK %M500.0`, `M_Pausa_Fotocelula %M501.0`

Proyecto aceitunas (SCL):
- Marcas de entrada: `"M_Pulsador Marcha General"`, `"M_Parada Emergencia"`, `"M_Detector Tolva 1"`, `"M_Rele Termico Motor Cinta 1"`
- Salidas: `"IO_Motor Cinta 1"`, `"IO_Aviso_Termico"`
- Otros: `"Clock_2Hz"`, `"SetPointTimer1"`, `"Timer Paso 3"`

Bloques:
- OB: `OB1 Main`.
- Puerta de garaje: `FC1 FC_Entradas`, `FC2 FC_Control_Puerta`, `FC3 FC_Seguridad`, `FC4 FC_Salidas`, DB de temporizadores `T_Espera_Abierta`, `T_Pausa_Fotocelula`.
- Prensa: `FC1 I/O`, `FC2 Marcha_Paro`, `FC3 Rollo_Lamina`, `FC4 Ciclo_Prensa`, `FC5 Seguridad`, `FC6 Contadores`, `FC7 Animaciones`, `FC Alarmas`.
- Aceitunas: FC `Mandos_HMI`, FC `Animacion_Alarmas`.

DBs:
- `"HMI"` (DB5): `HMI_Marcha`, `HMI_Paro`, `HMI_Reset_Contador`, `HMI_Prueba_Bimanual`. En el SCL de aceitunas los campos son `Marcha`, `Paro`, `Tolva1`, `Alarmas : Word`.
- `"DB_Receta"`: `Freno_ms`, `SetPoint_Freno : Time`, `Limite_Celula`, `Retardo_Limpieza : Time := T#7S`.
- DB `aux`: `T_Freno`, `C_Intrusiones`.
- Instancias por tipo: `Anim_Prensa`, `Anim_RolloDer`, `Anim_Lamina`.
- Opciones del DB: `{ S7_Optimized_Access := 'TRUE' }`.

Enunciados PDF (docente), con direccionamiento absoluto: `%I0.6` = parada NC, `%I0.7` = Start, `Motor1 (Cinta 1) %Q0.0`, `Pistón1..5 %Q0.3..%Q0.7`, parámetros en `%MW10`, `%MW20`, `%MW100`. Piden "Regla de seguridad: ninguna salida se energiza si %I0.6 está abierto" y arranque con autoenclave.

## 3. Conclusiones de estilo

1. **Prefijo con número de E/S.** En entradas y salidas físicas usa `I<n>_` y `Q<n>_` más una descripción en PascalCase con guion bajo. El número es el del esquema (I1, Q1), distinto de la dirección (`I1_Marcha` está en `%I0.0`). En la puerta de garaje usa `I_` y `Q_` sin número, con sufijos `_NC`, `_Subida`.
2. **Patrón imagen de proceso.** `FC1 I/O` copia `I` a `M_<mismo nombre sin prefijo>` (`%M100.x/101.x`). La lógica trabaja solo con `M_`, y el mando de salida va en `%M200.x` (`M_<nombre>`). Una FC final copia `M_` a `Q`. Comentarios: "Imagen de X" y "Mando de Q".
3. **Bandas de memoria fijas por función.** `%M100` imagen de entradas, `%M200` mando de salidas, `%M300` o `%M301` memorias de proceso (`M1_`, `M2_`, `M3_` más `M_Fin_`, `M_Pulso_`, `M_Bloqueo_`) y `%M500` en otro proyecto. `%MW` para tendencias, setpoints y parámetros.
4. **Memorias numeradas** `M1_`, `M2_`, `M3_` cuando son los estados principales exigidos por el enunciado.
5. **Bloques.** Un `FC` por función (I/O, Marcha_Paro, Seguridad, Contadores, Alarmas). Llamados en OB1 en orden Entradas, Seguridad, Control, Salidas. Los nombres son `FC_Entradas` o `FC1 I/O`, sin convención única. Temporizadores y contadores en DB de instancia propio, `T_<Nombre>` o `C_<Nombre>`. Usa FC con memorias y no FB, salvo instancias de IEC timer/counter.
6. **DBs de interfaz y parámetros.** Un DB `HMI` para mandos y animaciones y un `DB_Receta` para setpoints y tiempos, con acceso optimizado. En los `.scl` los nombres van entre comillas dobles y con comentarios `//` en español sin tildes.
7. **Seguridad.** Paro y térmico en NC (1 = sano). Enclavamiento lógico en salidas (KM1/KM2). Sin permiso, resetea y no rearranca solo. Bloqueo con llave de rearme.
8. **Documentación.** Escribe tabla de variables (nombre, dirección, descripción) y una tabla de pruebas PLCSIM (Normal, Falla, Seguridad). Los tags llevan comentario en español en la columna Comment del xlsx.
9. **Inconsistencias a tener en cuenta.** El proyecto de aceitunas usa nombres con espacios (`"M_Detector Tolva 1"`, `"IO_Motor Cinta 1"`), y `IO_` para salidas. Las tablas de prensa y puerta usan guion bajo y `Q`. Para el proyecto final conviene adoptar el patrón de la prensa y la puerta, que es el más reciente y consistente. Los nombres con espacios corresponden al ejemplo más antiguo.

## 4. Pendiente de exportar desde TIA (no hay nada de esto legible hoy)
- Bloques LAD: clic derecho en el bloque, "Export" (SimaticML XML), o "Generate source from blocks" a `.scl` (solo FB/FC/OB/DB en SCL/STL).
- Tablas de tags: "Export" a `.xlsx` (ya hay para prensa, faltan Pozos/aceitunas y proyectos de Factory IO).
- Convendría exportar el proyecto Factory IO / `Practico5`, o `Practico4`/`FactoryIO_Template_S7-1200_V20`, que es lo más cercano al proyecto final.
