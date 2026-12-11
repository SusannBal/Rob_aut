> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# Reparto de la secuencia en varios bloques (5-dic-2026)

Sustituye la parte de `DISENO_LADDER.md` que ponía las 57 redes de `Secuencia` en un solo FB. Motivo (pedido de Susann): legibilidad y rúbrica A (bloques separados por proceso). La lógica de las redes no cambia; solo cambia dónde vive. Los números de red entre paréntesis son los del `DISENO_LADDER.md` original, sección 4.3.

Regla de reparto: **lo que necesita memoria va en FB, lo que solo calcula va en FC.**

| Bloque | Tipo | Contenido | Redes originales | Estado |
| --- | --- | --- | --- | --- |
| `FB_Tiempos` [FB2] | FB | Flancos (`-|P|-` con memoria `mX` en Static) y 9 `TON_TIME` | 2 a 16 | Hecho; revisar títulos |
| `FC_Fallas` [FC8] | FC | Detecta fallas y calcula `Opera` | 17 a 21 | Hecho y verificado |
| `FC_Ordenes` [FC9] | FC | `Etapa` a `MA_Orden`…`CX_Orden` | 46 a 51 | Hecho; corregir red 3 (60) y red 5 (CZ_Orden) |
| `FC_Fase1_Lectura` [FC10] | FC | Marcha, P6, lectura, decisión por resultado, retiro de negro | 22 a 30 | Hecho y verificado (PDF en exportados_tia) |
| `FC_Fase2_Desvio` [FC11] | FC | CW, CZ y recirculación | 31 a 37 | Hecho y verificado |
| `FC_Fase3_Retiro` [FC12] | FC | Ruta blanca, cíclico y CX | 38 a 45 | Hecho y verificado |
| `FB_Secuencia` [FB1] | FB | Guarda `Etapa`, `Resultado`, `Ruta`, contadores; llama a las fases; rearme, falla, emergencia y aplica `Etapa` | 1, 52 a 57 | Hecho (9 redes, compila sin errores; faltan títulos) |

`FB_Secuencia` [FB1]: solo `Etapa` es Output; `Ruta`, `Resultado`, `CntNegras`, `CntBlancas` y `CntRecirc` son Static (un InOut de FC no puede recibir un Output del FB que llama). Redes: 1 copia `Etapa` a `EtapaNueva`; 2 a 4 llaman a las fases 1, 2 y 3; 5 rearme de emergencia (98, `EmergenciaOK`, `Reconocer_Pulso` → 0); 6 rearme de falla (99, `EmergenciaOK`, `Reconocer_Pulso`, `RB_Listo` → 0); 7 `FallaDet` → 99; 8 `/EmergenciaOK` → 98; 9 `EtapaNueva` a `Etapa`. No hay red de etapa inválida: `Etapa` solo recibe constantes del programa.

## Idea del paso único por scan

Cada FC de fase recibe `Etapa` como entrada y escribe la etapa siguiente en `EtapaNueva` (InOut compartido). Solo `FB_Secuencia` copia `EtapaNueva` a `Etapa`, al final del scan. Las fases no ven el cambio dentro del mismo scan.

Orden de llamadas dentro de `FB_Secuencia`: copia `Etapa` a `EtapaNueva`, `FC_Fase1_Lectura`, `FC_Fase2_Desvio`, `FC_Fase3_Retiro`, rearme (redes 52 y 53), etapa inválida (54), falla (55), emergencia (56), aplicar `Etapa` (57).

Orden en `Main [OB1]`: Entradas, Seguridad, Comunicacion, `FB_Tiempos`, `FC_Fallas`, `FB_Secuencia`, `FC_Ordenes`, Cintas, Cilindros, Alarmas, Salidas. `FB_Tiempos` y `FC_Fallas` leen la `Etapa` del scan anterior (retardo de un scan, igual que `Comunicacion`).

## Estado de Main [OB1] (6-dic-2026)

Compila con 0 errores y 0 warnings. Redes: 1 `FC_Entradas`, 2 `FC_Seguridad`, 3 `FC_Comunicacion`, 4 `FB_Tiempos` (`DB_Tiempos`), 5 `FC_Fallas`, 6 `FB_Secuencia` (`DB_Secuencia`), 7 `FC_Ordenes`, 8 `FC_Cintas`, 9 `FC_Cilindros`, 10 `FC_Alarmas` (escribe en `DB_Alarmas`), 11 `FC_Salidas`. Todas las entradas `Etapa` leen `"DB_Secuencia".Etapa`. Las señales entre bloques son Temp de Main (`#Marcha_Pulso`, `#Fin_*`, `#Venc_*`, `#Falla_*`, `#Opera`, `#*_Orden`, `#NumResultados`, `#ResultadoLeido`).

`FC_Comunicacion` usa `NumResultados` y `ResultadoLeido` como InOut.

`FC_Cintas` y `FC_Cilindros` (hechos, compilan): sin la salida `Rechazo` del diseño original (diagnóstico opcional). Las salidas `Mando_*` van a `M_MA…M_CX`; `FC_Cintas` lee `M_CW/M_CZ/M_CX` del scan anterior y `FC_Cilindros` lee `M_MA/M_MB/M_MC` ya actualizadas.

`FC_Alarmas` [FC6] y `DB_Alarmas` [DB15] (hechos, compilan; 1 warning por leer su propia salida `AlarmaEmergencia`): Input `Etapa`, `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`, `Reconocer_Cmd`, `EmergenciaOK`, `RB_Listo`; Output `AlarmaEmergencia`, `AlarmaActiva`; InOut `AlarmaComunicacion`, `AlarmaVigilancia`. Diferencias con el diseño original (no hay NOT ni rama OR en la herramienta): 10 redes. 1 `/EmergenciaOK` a `AlarmaEmergencia`; 2 `Etapa==98` pone (S) `AlarmaEmergencia`; 3 y 4 reconocer (`Reconocer_Cmd`, `EmergenciaOK`, `RB_Listo`) resetean (R) `AlarmaVigilancia` y `AlarmaComunicacion`; 5 `Falla_Vigilancia` pone (S) `AlarmaVigilancia`; 6 `Falla_Robot` y 7 `Falla_Enlace` ponen (S) `AlarmaComunicacion`; 8 `AlarmaEmergencia` a `AlarmaActiva`; 9 y 10 `AlarmaComunicacion` y `AlarmaVigilancia` ponen (S) `AlarmaActiva`. Las bobinas S sobre una salida de FC equivalen al OR.

**Pendiente:** títulos de redes, pruebas en PLCSIM (continuar con sensores y ciclo completo), HMI.

## Pruebas en PLCSIM (6-dic-2026)

Tabla de observación `Watch table_1` en TIA (online) más SimTable en PLCSIM. `I0.6` (`I7_Emergencia_NC`) se pone en TRUE desde PLCSIM; TIA no puede forzar entradas del proceso.

| Prueba | Condición | Resultado |
| --- | --- | --- |
| Emergencia al arrancar | `I0.6` = FALSE | `Etapa` = 98 y `AlarmaActiva` = TRUE. Correcto |
| Reconocer con emergencia sana | `I0.6` = TRUE, flanco en `HMI_Reconocer` | `Etapa` pasa a 0 y `AlarmaActiva` = FALSE. Correcto |
| Marcha | `RB_Listo` = TRUE, `HMI_Marcha` = TRUE | `Etapa` pasa a 10. Correcto |

| Falla al no avanzar | marcha, P6 y lectura sin que el robot simulado responda a tiempo | `Etapa` pasa a 99 y `AlarmaActiva` = TRUE (venció `T_Robot` en 20/21 y `T_Vigilancia` en 60). Correcto |
| Reconocer falla | `RB_Listo` = TRUE, flanco en `HMI_Reconocer` | `Etapa` 99 pasa a 0. Correcto |
| Lectura P6 a 20 | marcha y flanco de P6 | `Etapa` 10, 11 y 20 en orden; `MB` (`Q0.1`) activa en 10. Correcto |
| Resultado blanco | `RB_ResBlanco` = TRUE en etapa 20 y luego FALSE | `Etapa` 21, 31 y 60 (ruta blanca). Correcto |

| Ciclo blanco completo | `T_Vigilancia` y `T_Robot` en 1 min (modificados online en `DB_Ajustes`), `RB_ResBlanco`, luego P2 y P1 | `Etapa` 10, 11, 20, 21, 31, 32, 60, 61, 62, 70 y 0; `MA` (`Q0.0`) activa en 61. Correcto |
| Ciclo negro normal | marcha, P6, `RB_ResNegro`, luego `RB_RetiroCompleto` y `RB_FueraDeZona` | `Etapa` 10, 11, 20, 21, 30 y 0. Correcto |

| Resultado no seguro | `RB_ResBlanco` y `RB_ResNegro` a la vez en etapa 20, luego ambos a FALSE, luego P3 | `Etapa` 20, 21, 40 (MC en marcha); con P3, CZ (`Q0.4`) se activa en 50 y `Etapa` vuelve a 10 (recirculación). Correcto |

| Modo cíclico | `HMI_Ciclico` = TRUE, `RB_ResNegro` en etapa 20, luego P2 y P1 | `Etapa` 21, 60 (la negra sigue la ruta blanca), CX (`Q0.5`) activa en 71 y `Etapa` vuelve a 10 sin marcha nueva. Correcto |
| Alarma de vigilancia | no dar P6 en etapa 10 durante `T_Vigilancia` | `Etapa` 99 y `AlarmaActiva` = TRUE; se limpia con el flanco de `HMI_Reconocer`. Correcto |

Notas: `HMI_Reconocer` necesita un flanco nuevo (bajar y subir); mantenido en TRUE no repite el reconocimiento. Los tiempos modificados online se pierden al volver a cargar el bloque; el programa guardado conserva `T_Vigilancia` y `T_Robot` originales. En la tabla de observación de TIA, tras editar una celda de «Modify value» hay que pulsar «Modify now» antes de editar la siguiente; si no, la selección se desplaza una fila. En esta tabla también conviene editar con doble clic (no con clic y Return). Pendiente de pruebas: pérdida de `RB_Listo` en marcha (`Falla_Enlace`) y paro de emergencia en mitad de un ciclo. Siguiente fase: HMI y verificación en laboratorio.

## Interfaces

**FB_Tiempos** — Input Bool: `P1`, `P2`, `P3`, `P6`, `Marcha_Cmd`, `Reconocer_Cmd`, `RB_FueraDeZona`; Int `Etapa`; Time `T_Lectura`, `T_CZ`, `T_Fin`, `T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`, `T_Vigilancia`, `T_Robot`. Output Bool: `Marcha_Pulso`, `Reconocer_Pulso`, `P1_Pulso`, `P2_Pulso`, `P3_Pulso`, `P6_Pulso`, `Fin_Lectura`, `Fin_CZ`, `Fin_Fin`, `Fin_CW`, `Fin_CZ_empuje`, `Fin_CX`, `Fin_Retorno`, `Venc_Vigilancia`, `Venc_Robot`. Static: `mMarcha`, `mReconocer`, `mP1`, `mP2`, `mP3`, `mP6` (memorias de flanco) y 9 instancias TON (`tLect`, `tCZp`, `tFin`, `tCW`, `tCZe`, `tCX`, `tRet`, `tVig`, `tRobot`). Condiciones de los TON: ver `DISENO_LADDER.md` redes 8 a 16; `tCW` lleva `RB_FueraDeZona` en serie; `tVig` lleva `/RB_FueraDeZona` con `Etapa==31`.

**FC_Fallas** — Input: `EmergenciaOK`, `Etapa`, `RB_Listo`, `Venc_Vigilancia`, `Venc_Robot`. Output: `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`, `FallaDet`, `Opera`. Los cuatro contactos que leen salidas propias salen naranja y dan 4 warnings en compilación: es inofensivo porque se escriben antes en el mismo ciclo.

**FC_Ordenes** — Input: `Etapa`, `Opera`, `RB_FueraDeZona`. Output: `MA_Orden`, `MB_Orden`, `MC_Orden`, `CW_Orden`, `CZ_Orden`, `CX_Orden`. MA: 60, 61, 62. MB: 10, 11. MC: 40, 41, 60. CW: 31 y `RB_FueraDeZona`. CZ: 50. CX: 71. Todas con `Opera`.

**FC_Fase1_Lectura** — Input Int: `Etapa`, `ResultadoLeido`, `NumResultados`; Bool: `Opera`, `Marcha_Pulso`, `P6_Pulso`, `Fin_Lectura`, `RB_Listo`, `Ciclico`, `RB_RetiroCompleto`, `RB_FueraDeZona`. InOut: `EtapaNueva`, `Resultado`, `Ruta` (Int), `CntNegras` (DInt). 9 redes (22 a 30). La red de «guardar resultado» (original 25) **debe llevar `Etapa==20`**.

**FC_Fase2_Desvio** — Input: `Etapa` (Int), `Ruta` (Int), `Opera`, `Fin_CW`, `Fin_Retorno`, `P3_Pulso`, `Fin_CZ`, `Fin_CZ_empuje` (Bool). InOut: `EtapaNueva` (Int), `CntRecirc` (DInt). 7 redes (31 a 37).

## Supuestos que siguen abiertos

- Negro en modo cíclico sigue la ruta blanca y se cuenta al acusar (pendiente con el docente).
- Los `FC_*` y `FB_*` llevan prefijo en TIA; los documentos anteriores usan los nombres sin prefijo.
- Los bloques se exportan a PDF desde TIA para revisar; las versiones con errores no se guardan en el repositorio.
