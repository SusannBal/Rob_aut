# 03 · Pruebas en simulación (PLCSIM): estado tras la corrida del 7-dic-2026

Misma técnica que en `02_PRUEBAS_REALIZADAS_PLCSIM.md`. Antes de empezar: `I0.6` = TRUE, `RB_Listo` = TRUE y **`T_Vigilancia` y `T_Robot` en `T#1M`** (los demás tiempos en su valor de fábrica, salvo que la prueba diga otra cosa). El código del caso apunta a `protocolo_pruebas.csv` (columna SIM). Salidas: `Q0.3` = CW, `Q0.4` = CZ, `Q0.5` = CX.

Resultados detallados de la corrida: `Resultados_Prueba_03_PLCSIM.md` (en Descargas).

| # | Prueba | Cómo hacerla | Esperado | Caso | Estado |
| --- | --- | --- | --- | --- | --- |
| 1 | Marcha sin robot listo | `RB_Listo` = FALSE, pulso de `HMI_Marcha` | `Etapa` = 0 y alarma de comunicación | P08 | **Discrepancia:** la etapa se queda en 0 pero **no hay alarma** (ver «Decisión» abajo) |
| 2 | Pérdida de `RB_Listo` en marcha | marcha, P6, etapa 20, `RB_Listo` = FALSE | 99, alarma, salidas apagadas, marcha inhibida | P10 | **Verificada** |
| 3 | Emergencia en 31 y 60 | `I0.6` = FALSE | 98, `Q0.0`–`Q0.5` apagadas | P12 | **Verificada** |
| 4 | Soltar la seta | `I0.6` = TRUE sin más | sigue en 98 hasta `HMI_Reconocer` y nueva marcha | P12 | **Verificada** |
| 5 | Reconocer con seta pulsada | en 98, `I0.6` = FALSE y reconocer | no sale de 98 | P12 | **Verificada** |
| 6 | CW con robot en zona | blanca con `RB_FueraDeZona` = FALSE | `Q0.3` apagada hasta recibirlo | P14 | **Parcial:** `Q0.3` verificada; la etapa avanza a 31 aunque CW no actúa (esperado en este diseño: la etapa espera con la salida inhibida) |
| 7 | Dos no seguras y luego blanca | no seguro ×2, tercera blanca | `CntRecirc` = 2, tercera por ruta blanca | P04 | **Pendiente** (terminó en 99) |
| 8 | Quitar cíclico en mitad de ruta | blanca cíclico, antes de P2: `HMI_Ciclico` = FALSE | termina, CX no actúa, vuelve a 0 | P06 | **Parcial:** verificado hasta P1; falta volver a 0 (terminó en 99) |
| 9 | Contadores | varios ciclos completos | +1 por ciclo | — | **Pendiente** (solo lectura basal) |
| 10 | Marcha en pleno ciclo | pulso de `HMI_Marcha` en 20 | se ignora | — | **Verificada** |
| 11 | Enclavamiento cinta–cilindro | observar `Q0.x` en 31, 50, 71 y retorno | ninguna cinta arranca | P15 | **Parcial:** solo etapa 31; faltan 50, 71 y retorno |
| 12 | Ciclo con tiempos de fábrica | recargar `DB_Ajustes` y un ciclo | sin falla | — | **Parcial:** recarga verificada; el ciclo terminó en 99 |
| 13 | Comunicación con el simulador Python | `simulador_pc_ubuntu.py` contra TCON/TSEND/TRCV | bits `RB_*` llegan al PLC | P07, P09 | **Pendiente** (aún no hay bloque de comunicación) |

## Decisión pendiente (prueba 1)
Marcha sin `RB_Listo`: el sistema **no arranca** (correcto) pero **no avisa**. Opciones:
1. **Dejarlo así** y documentarlo: «sin robot listo la marcha se ignora». Es lo más simple.
2. **Hacer que avise:** en `FC_Alarmas`, activar `AlarmaComunicacion` si hay pulso de marcha con `RB_Listo` = FALSE en etapa 0. Hay que repetir las pruebas de alarmas.

Si la rúbrica o el enunciado exigen el aviso, elige la 2.

## Los «99» inesperados (pruebas 7, 8 y 12)
Tres corridas terminaron en 99 sin que se aísle la causa. Lo más probable: con estímulos manuales lentos, venció `T_Vigilancia` (10 s de fábrica) o `T_Robot` (15 s). **Repite esas tres con `T_Vigilancia` y `T_Robot` en `T#1M`** y da P1/P2/P3/P6 sin pausas largas. Si aun así cae en 99, mira `AlarmaVigilancia`, `AlarmaComunicacion` y `Falla_*` en la tabla para saber cuál fue.

## Orden recomendado para lo que falta
1. Repetir 7, 8 y 12 con vigilancia/robot en `T#1M` (da también 9, el incremento de contadores). **Hazlo antes de la parte A de la HMI**, así si algo falla sabes que no fue por ella.
2. Completar 11: observar `Q0.x` en etapas 50, 71 y en el retorno.
3. Decidir la prueba 1.
4. Hacer la parte A de la HMI (`05A_HMI_PLC_DB_Y_FC.md`). **Al terminarla, repite las pruebas de alarmas** (emergencia, comunicación, vigilancia y la nueva «robot sin respuesta»); la tabla está en el apartado de pruebas de la 05A.
5. Prueba 13 cuando tengas el bloque de comunicación TCON/TSEND/TRCV.
6. Pruebas de la HMI (`05D`, apartado 7) cuando la tengas armada.

## Cierre
- Guardar el proyecto en TIA y exportar los bloques a PDF.
- Copiar los resultados a `protocolo_pruebas.csv` (columnas SIM).
- La fila inválida de `T_Vigilancia` en la tabla de observación ya se quitó.
