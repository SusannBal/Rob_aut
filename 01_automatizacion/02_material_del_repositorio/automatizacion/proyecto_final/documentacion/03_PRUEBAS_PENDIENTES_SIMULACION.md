# 03 · Qué probar del programa SIN estar en el laboratorio (PLCSIM)

Todo esto se hace en **S7-PLCSIM V20** con la CPU virtual y la `Watch table`. No hace falta mesa, robot ni panel. Técnica y casos ya validados: [`02_PRUEBAS_REALIZADAS_PLCSIM.md`](02_PRUEBAS_REALIZADAS_PLCSIM.md). Lo que solo se puede probar en la mesa está en [`04_PRUEBAS_PENDIENTES_LABORATORIO.md`](04_PRUEBAS_PENDIENTES_LABORATORIO.md).

**Regla de evidencia:** una prueba cuenta como hecha solo si anotaste qué variable viste y qué valor tuvo (captura o texto). «Debería pasar» no es un resultado.

---

## 0. Preparación (antes de cada sesión)

1. PLCSIM con `PLC_1` en **RUN** y el programa cargado (con la parte A de la HMI, `05A`).
2. Entradas simuladas: `I0.6` = TRUE (seta sana en el simulador; **ojo**: en la mesa real la seta quedó cableada en `I0.7` y la marcha en `I0.6`; en la tabla de etiquetas se intercambiaron las direcciones, así que usa los **nombres** `I7_Marcha` / `I8_Emergencia`, no la dirección).
3. `RB_Listo` = TRUE en `DB_Robot`.
4. **Tiempos largos para probar a mano:** edita en el DB **`HMI`** (no en `DB_Ajustes`, porque `FC_HMI_Tiempos` lo sobrescribe cada ciclo):
   `T_Vigilancia_ms` = 60000 · `T_Robot_ms` = 60000 (los demás pueden quedar de fábrica o en 5000).
5. `Watch table` con: `Etapa`, `AlarmaActiva`, `AlarmaEmergencia`, `AlarmaComunicacion`, `AlarmaVigilancia`, `AlarmaRobotSinRespuesta`, `HMI.Alarms`, `HMI.Trend_MA/MB/P6`, `CntNegras`, `CntBlancas`, `CntRecirc`, las seis salidas `Q`, `RB_*`, `HMI_Marcha`, `HMI_Reconocer`, `HMI_Ciclico`.

---

## 1. Parte A de la HMI (A1 a A8) — HECHAS el 9-dic-2026

Un compañero las ejecutó en PLCSIM y **las 8 pasaron** (informe `Resultados_simulacion_PLCSIM_actualizado.md`): emergencia `16#0100`, pérdida de `RB_Listo` `16#0200` (cubre P10), vigilancia `16#0400`, robot sin respuesta `16#0800` con `AlarmaComunicacion` = FALSE, suma `16#0900`, reconocimiento a `16#0000`, señales de curvas y `T_Lectura_ms` = 2500 → `T#2S_500MS`. Se restauraron los tiempos de fábrica y se guardó el proyecto. **No hay que repetirlas** salvo que cambies el programa.

---

## 2. Pruebas del ciclo (7, 8, 9, 11 y 12)

Un compañero confirmó (8-dic-2026) que las pruebas **7, 8, 9, 11 y 12 ya se hicieron a mano, una por una**, en PLCSIM. Quedan como **hechas**. Falta solo guardar la evidencia (ver abajo).

| # | Prueba | Esperado | Caso | Estado |
| --- | --- | --- | --- | --- |
| 7 | Dos lecturas no seguras y luego blanca | `CntRecirc` = 2; la tercera lectura va por la ruta blanca | P04 | Hecha a mano (confirmada) |
| 8 | Quitar el cíclico a mitad de ruta | termina el recorrido, CX no actúa, la etapa vuelve a 0 | P06 | Hecha a mano (confirmada) |
| 9 | Contadores | cada ciclo (negro, blanco, no seguro) suma 1 a su contador y a ningún otro | — | Hecha a mano (confirmada) |
| 11 | Enclavamiento cinta–cilindro | ninguna cinta arranca mientras un cilindro empuja o retorna (etapas 31, 50, 71 y retorno) | P15 | Hecha a mano (confirmada) |
| 12 | Ciclo con tiempos de fábrica | sin falla, sin alarma | — | Hecha (confirmada) |

**Evidencia que falta:** no hay traza individual guardada de 7, 8, 9 y 11 (el informe del 8-dic solo registra el criterio). Para dejarlas cerradas en el informe, anota en `protocolo_pruebas.csv` (columnas SIM) la fecha, quién la hizo y el valor final visto (p. ej. `CntRecirc` = 2, etapa final 0). Si el docente pide captura, repite solo esa prueba.

### Ya validadas (no repetir salvo que cambies el programa)
Marcha en pleno ciclo se ignora (10) · soltar la seta no reinicia (4) · reconocer con la seta pulsada no sale de 98 (5) · emergencia en 31 y 60 (3, solo repetir si cambia `FC_Alarmas`) · CW inhibido con robot en zona (6: la salida; la etapa sí avanza a 31).

---

## 2b. Lo que SÍ falta en el simulador (resumen)

| # | Qué | Cómo | Prioridad |
| --- | --- | --- | --- |
| S1 | **Decisión de la prueba 1** (marcha sin `RB_Listo` no avisa) | Ver sección 3; si agregas el aviso, repetir A2 y A6 | Alta (decidir) |
| S2 | Emergencia en etapas **31 y 60** (prueba 3) | Solo se probó desde etapa 0 (A1). Llegar a 31 y a 60 y bajar la seta: debe ir a 98 y apagar las 6 salidas | Media |
| S3 | Reconocer con la seta **pulsada** (prueba 5) | En 98 con la seta abajo, pulso de `HMI_Reconocer`: sigue en 98 | Media |
| S4 | CW inhibido con robot en zona (prueba 6) | `RB_FueraDeZona` = FALSE: la salida de CW no se enciende | Media |
| S5 | Marcha durante el ciclo se ignora (prueba 10) | Pulso de marcha en etapa 20: no cambia nada | Baja |
| S6 | **Evidencia** de 7, 8, 9 y 11 (hechas a mano el 8-dic, sin traza) | Anotar en `protocolo_pruebas.csv` (columnas SIM) o repetir con captura | Media |
| S7 | **HMI en WinCC Runtime Simulation** | Cuando armes las pantallas: ver sección 4 | Después de 05C/05D |

Las pruebas **P07 y P09** (TCP con Python) **no** son del simulador: ver sección 5.

---

## 3. Decisión pendiente (prueba 1)

Marcha sin `RB_Listo`: el sistema **no arranca** (correcto) pero **no avisa**. Opciones: (1) dejarlo así y documentarlo; (2) activar `AlarmaComunicacion` en `FC_Alarmas` ante marcha en etapa 0 con `RB_Listo` = FALSE y repetir las pruebas de alarmas. Es decisión tuya; si el enunciado o la rúbrica no piden el aviso, la 1.

---

## 4. Pruebas de la HMI en simulación (cuando la tengas armada)

WinCC Runtime Simulation + PLCSIM. Tabla completa de 17 casos con rúbrica en [`05D_HMI_RESTO_DE_PANTALLAS.md`](05D_HMI_RESTO_DE_PANTALLAS.md), apartado 7.2. Resumen: navegar las 6 pantallas, fecha/hora, estados EN MARCHA/DETENIDO/EMERGENCIA, colores de sensores/motores/válvulas, vástagos de CW/CZ/CX, caja por etapa, contadores, las 4 alarmas con su texto, acuse, cambio de un tiempo (y que el PLC lo use), receta, curvas, usuarios y tema claro/oscuro.

---

## 5. Lo que NO se puede probar en simulación

| Qué | Por qué | Dónde |
| --- | --- | --- |
| Comunicación PLC–Python por TCP (P07, P09) | En PLCSIM V20 estándar el modo es *Softbus interno* y Python no llega por TCP; además **todavía no existe** `TCON`/`TSEND`/`TRCV` en el programa (`FC_Comunicacion` solo maneja las señales `RB_*`) | Diseñar el bloque (ver `tia/DISENO_COMUNICACION.md`) y probar en el laboratorio |
| Sensores, seta, motores y cilindros reales; sentidos de giro | Hardware | `04` (ya hechas entradas y salidas, falta calibrar) |
| Tiempos de cilindro y de cinta | Hardware | `04`, Fases B y C |
| Cinta 3 que «vibra sin arrancar» y cinta 2 con saltos (según la tabla de campo) | Posible falla eléctrica | Avisar al docente |
| Panel KTP400 real | Hardware | `05D`, apartado 7.5 |

---

## 6. Orden recomendado

1. S1: decidir la prueba 1.
2. S2 a S5 (todas rápidas, en una sola sesión, tras la sección 0).
3. S6: anotar o repetir la evidencia de 7, 8, 9 y 11.
4. S7: HMI en simulación (sección 4) cuando esté armada.

## Cierre
- Guardar el proyecto en TIA y exportar los bloques modificados a PDF (`tia/exportados_tia/`).
- Copiar los resultados observados a `protocolo_pruebas.csv` (columnas SIM).
- Los 5 tiempos editables desde la HMI se cambian en el DB `HMI`; los otros 4 (`T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`) siguen en `DB_Ajustes`.
