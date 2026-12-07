# 03 · Pruebas que faltan en simulación (PLCSIM), en orden

Misma técnica que en `02_PRUEBAS_REALIZADAS_PLCSIM.md`. Antes de empezar: tiempos en `T#1M` online, `I0.6` = TRUE, `RB_Listo` = TRUE. El código del caso apunta a `protocolo_pruebas.csv` (columna SIM).

| Orden | Prueba | Cómo hacerla | Resultado esperado | Caso |
| --- | --- | --- | --- | --- |
| 1 | Marcha sin robot listo | `RB_Listo` = FALSE, pulso de `HMI_Marcha` | `Etapa` se queda en 0; alarma de comunicación | P08 |
| 2 | Pérdida de `RB_Listo` en marcha | marcha, P6 y etapa 20; poner `RB_Listo` = FALSE | 99, `AlarmaComunicacion`, salidas apagadas; una marcha nueva queda inhibida | P10 |
| 3 | Emergencia en mitad del ciclo | en etapa 31 y en 60: `I0.6` = FALSE | 98, `Q0.0` a `Q0.5` todo apagado | P12 |
| 4 | Soltar la seta no reinicia | tras la 3, `I0.6` = TRUE sin tocar nada | sigue en 98 hasta flanco de `HMI_Reconocer` y nueva marcha | P12 |
| 5 | Reconocer con la seta pulsada | en 98, `I0.6` = FALSE y pulso de `HMI_Reconocer` | no sale de 98 | P12 |
| 6 | CW inhibido con robot en zona | blanca con `RB_FueraDeZona` = FALSE | `Etapa` espera, `Q0.3` (CW) apagado hasta recibir `RB_FueraDeZona` | P14 |
| 7 | Dos lecturas no seguras seguidas y luego blanca | repetir la prueba de no seguro dos veces y la tercera blanca | `CntRecirc` = 2; la tercera sigue ruta blanca | P04 |
| 8 | Desactivar cíclico a mitad de ruta | blanca en cíclico, antes de P2: `HMI_Ciclico` = FALSE | termina el recorrido, CX no actúa, vuelve a 0 | P06 |
| 9 | Contadores | tras varios ciclos ver `CntNegras`, `CntBlancas`, `CntRecirc` | suman 1 por ciclo correspondiente | — |
| 10 | Marcha en pleno ciclo | pulso de `HMI_Marcha` en etapa 20 | se ignora | — |
| 11 | Enclavamiento cinta–cilindro | observar `Q0.x` en 31, 50 y 71 | ninguna cinta arranca durante el empuje o retorno | P15 |
| 12 | Tiempos reales | volver a cargar `DB_Ajustes`, repetir un ciclo con los tiempos de fábrica | secuencia completa sin falla | — |
| 13 | Comunicación con el simulador del robot | `comunicacion/simulador_pc_ubuntu.py` contra TCON/TSEND/TRCV | bits `RB_*` llegan al PLC | P07, P09 |

## Cierre
- Guardar el proyecto en TIA y exportar los bloques a PDF.
- Copiar los resultados observados a `protocolo_pruebas.csv` (columnas SIM).
- Borrar la fila inválida de `T_Vigilancia` en la tabla de observación.
