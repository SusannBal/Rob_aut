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
