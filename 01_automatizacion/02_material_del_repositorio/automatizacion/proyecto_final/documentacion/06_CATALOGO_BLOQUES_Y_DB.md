> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# 06 · Catálogo completo de bloques (FC, FB, OB) y bases de datos

Reúne en un solo lugar lo que antes estaba repartido en `tia/DISENO_*.md`. Nombres con el prefijo que usas en TIA (`FC_*`, `FB_*`). Los números entre corchetes son los que aparecen en tu árbol; donde pongo «—» no está anotado en el repositorio: míralo en *Program blocks* y complétalo.

## 1. Bloques de programa

| Bloque | Tipo | N.º | Llamado desde | Memoria propia |
| --- | --- | --- | --- | --- |
| `Main` | OB1 | 1 | Ciclo del PLC | — |
| `FC_Entradas` | FC | — | Main red 1 | no |
| `FC_Seguridad` | FC | — | Main red 2 | no |
| `FC_Comunicacion` | FC | — | Main red 3 | no (usa `DB_Robot`) |
| `FB_Tiempos` | FB | 2 | Main red 4 (`DB_Tiempos`) | sí: flancos y 9 TON |
| `FC_Fallas` | FC | 8 | Main red 5 | no |
| `FB_Secuencia` | FB | 1 | Main red 6 (`DB_Secuencia`) | sí: `Etapa`, `Resultado`, `Ruta`, contadores |
| `FC_Fase1_Lectura` | FC | 10 | `FB_Secuencia` red 2 | no |
| `FC_Fase2_Desvio` | FC | 11 | `FB_Secuencia` red 3 | no |
| `FC_Fase3_Retiro` | FC | 12 | `FB_Secuencia` red 4 | no |
| `FC_Ordenes` | FC | 9 | Main red 7 | no |
| `FC_Cintas` | FC | — | Main red 8 | no |
| `FC_Cilindros` | FC | — | Main red 9 | no |
| `FC_Alarmas` | FC | 6 | Main red 10 (`DB_Alarmas`) | no (usa `DB_Alarmas`) |
| `FC_Salidas` | FC | — | Main red 11 | no |
| `FC_HMI_Alarmas` | FC (nuevo, HMI) | — | Main red 12 | no |
| `FC_HMI_Animaciones` | FC (nuevo, HMI) | — | Main red 13 | no |
| `FC_HMI_Tiempos` | FC (nuevo, HMI) | — | Main red 14 | no |

`FB_ABB_Sim` (SCL) es solo ayuda de prueba y no forma parte de la entrega en Ladder.

## 2. Interfaz de cada bloque

**FC_Entradas** — sin interfaz. Copia `I0.0` a `I0.5` a `M_P1`…`M_P6`, `I0.6` a `M_Emergencia_OK` y `I0.7` OR `HMI_Marcha` a `M_Marcha`. Único bloque que lee `%I`.

**FC_Seguridad** — Input: `M_Emergencia_OK`, `HMI_ParoSim`, `M_Marcha`, `HMI_Reconocer`. Output: `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd`.

**FC_Comunicacion** — Input: `Etapa`, `Ciclico`, `EmergenciaOK`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`. Output: `PLC_CajaEnLectura`, `PLC_ResultadoRecibido`, `PLC_ModoCiclico`, `PLC_Emergencia`. InOut: `NumResultados`, `ResultadoLeido` (0 ninguno, 1 negro, 2 blanco, 3 no seguro).

**FB_Tiempos** — Input Bool: `P1`, `P2`, `P3`, `P6`, `Marcha_Cmd`, `Reconocer_Cmd`, `RB_FueraDeZona`; Int `Etapa`; Time: los 9 de `DB_Ajustes`. Output Bool: `Marcha_Pulso`, `Reconocer_Pulso`, `P1_Pulso`, `P2_Pulso`, `P3_Pulso`, `P6_Pulso`, `Fin_Lectura`, `Fin_CZ`, `Fin_Fin`, `Fin_CW`, `Fin_CZ_empuje`, `Fin_CX`, `Fin_Retorno`, `Venc_Vigilancia`, `Venc_Robot`. Static: `mMarcha`, `mReconocer`, `mP1`, `mP2`, `mP3`, `mP6`, TON `tLect`, `tCZp`, `tFin`, `tCW`, `tCZe`, `tCX`, `tRet`, `tVig`, `tRobot`.

**FC_Fallas** — Input: `EmergenciaOK`, `Etapa`, `RB_Listo`, `Venc_Vigilancia`, `Venc_Robot`. Output: `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`, `FallaDet`, `Opera`.

**FB_Secuencia** — Output: `Etapa`. Static: `Ruta`, `Resultado`, `CntNegras`, `CntBlancas`, `CntRecirc`. 9 redes: copia `Etapa` a `EtapaNueva`; llamadas a las tres fases; rearme de emergencia (98); rearme de falla (99); `FallaDet` a 99; `/EmergenciaOK` a 98; aplicar `EtapaNueva` a `Etapa`.

**FC_Fase1_Lectura** (9 redes, 22 a 30) — Input Int: `Etapa`, `ResultadoLeido`, `NumResultados`; Bool: `Opera`, `Marcha_Pulso`, `P6_Pulso`, `Fin_Lectura`, `RB_Listo`, `Ciclico`, `RB_RetiroCompleto`, `RB_FueraDeZona`. InOut: `EtapaNueva`, `Resultado`, `Ruta` (Int), `CntNegras` (DInt).

**FC_Fase2_Desvio** (7 redes, 31 a 37) — Input: `Etapa`, `Ruta`, `Opera`, `Fin_CW`, `Fin_Retorno`, `P3_Pulso`, `Fin_CZ`, `Fin_CZ_empuje`. InOut: `EtapaNueva`, `CntRecirc` (DInt).

**FC_Fase3_Retiro** (redes 38 a 45) — ruta blanca, cíclico y CX. Contadores de blancas (`CntBlancas`) en esta fase o en `FB_Secuencia`, según tu compilación; confírmalo en el PDF `exportados_tia/FC_Fase3_Retiro.pdf`.

**FC_Ordenes** — Input: `Etapa`, `Opera`, `RB_FueraDeZona`. Output: `MA_Orden`, `MB_Orden`, `MC_Orden`, `CW_Orden`, `CZ_Orden`, `CX_Orden`. MA: 60, 61, 62. MB: 10, 11. MC: 40, 41, 60. CW: 31 con `RB_FueraDeZona`. CZ: 50. CX: 71.

**FC_Cintas** — Input: órdenes de cintas y cilindros, `M_CW`, `M_CZ`, `M_CX`, `EmergenciaOK`. Output: `Mando_MA`, `Mando_MB`, `Mando_MC` (van a `M_MA`, `M_MB`, `M_MC`). Ninguna cinta arranca con un cilindro extendido.

**FC_Cilindros** — Input: órdenes de cilindros, `EmergenciaOK`, `RB_FueraDeZona`, `M_MA`, `M_MB`, `M_MC`. Output: `Mando_CW`, `Mando_CZ`, `Mando_CX` (van a `M_CW`, `M_CZ`, `M_CX`). Ningún cilindro empuja con cintas en movimiento.

**FC_Alarmas** — Input: `Etapa`, `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`, `Reconocer_Cmd`, `EmergenciaOK`, `RB_Listo`. Output: `AlarmaEmergencia`, `AlarmaActiva`. InOut: `AlarmaComunicacion`, `AlarmaVigilancia`. 10 redes con bobinas S/R.

**FC_Salidas** — Input: `EmergenciaOK`. Copia `M_MA`…`M_CX` a `Q0.0`…`Q0.5` en serie con `EmergenciaOK`. Único bloque que escribe `%Q`.

**FC_HMI_Alarmas** (parte A de la guía HMI) — copia `DB_Alarmas.AlarmaEmergencia`, `AlarmaComunicacion`, `AlarmaVigilancia` y `AlarmaRobotSinRespuesta` a los bits `%X8` a `%X11` de `HMI.Alarms` (Word), que disparan las 4 alarmas discretas.

**FC_HMI_Animaciones** — copia `Q1_MA`, `Q2_MB` y `M_P6` a `HMI.Trend_MA`, `Trend_MB`, `Trend_P6` (Int 0/1), porque la Trend view no grafica Bool.

**FC_HMI_Tiempos** — convierte `HMI.T_Lectura_ms`, `T_CZ_ms`, `T_Fin_ms`, `T_Vigilancia_ms` y `T_Robot_ms` (DInt, ms) a Time en `DB_Ajustes`.

## 3. Bases de datos

| DB | N.º | Tipo | Contenido |
| --- | --- | --- | --- |
| `DB_Ajustes` | 1 | Global | `T_Lectura` 1 s, `T_CZ` 1 s, `T_Fin` 1 s, `T_CW` 1.5 s, `T_CZ_empuje` 1.5 s, `T_CX` 1.5 s, `T_Retorno` 1 s, `T_Vigilancia` 10 s, `T_Robot` 15 s (todos Time) |
| `HMI` | 2 | Global | `HMI_Marcha` (DBX0.0), `HMI_Ciclico` (0.1), `HMI_Reconocer` (0.2), `HMI_ParoSim` (0.3). Todos Bool |
| `DB_Robot` | 3 | Global | `PLC_CajaEnLectura`, `PLC_ModoCiclico`, `PLC_ResultadoRecibido`, `PLC_Emergencia`, `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `RB_RetiroCompleto`, `RB_FueraDeZona`. En tu DB construido `RB_Listo` = DBX0.4, `RB_ResNegro` = 0.5, `RB_ResBlanco` = 0.6, `RB_RetiroCompleto` = 1.0, `RB_FueraDeZona` = 1.1. El diseño de la trama TCP (`DISENO_COMUNICACION.md` §1) prevé otros offsets (bytes 0 a 7 PLC→PC, 8 a 15 PC→PLC): revísalo cuando hagas el bloque de comunicación |
| `DB_Alarmas` | 15 | Global | `AlarmaEmergencia`, `AlarmaComunicacion`, `AlarmaVigilancia`, `AlarmaActiva` (Bool) |
| `DB_Secuencia` | — | Instancia de `FB_Secuencia` | `Etapa` (Int), `Ruta`, `Resultado` (Int), `CntNegras`, `CntBlancas`, `CntRecirc` (DInt) |
| `DB_Tiempos` | — | Instancia de `FB_Tiempos` | las memorias de flanco y los 9 TON |

Ampliaciones para la HMI (ver `05A_HMI_PLC_DB_Y_FC.md`): el DB `HMI` se amplía con `Alarms` (Word), `Trend_MA`, `Trend_MB`, `Trend_P6` (Int) y los 5 `T_*_ms` (DInt); `DB_Alarmas` suma `AlarmaRobotSinRespuesta` (Bool). Todo en el DB `HMI`; no se crea ningún DB auxiliar.

## 4. Variables globales (tabla de etiquetas)

| Grupo | Etiquetas |
| --- | --- |
| Entradas físicas | `I1_P1` `%I0.0`, `I2_P2` `%I0.1`, `I3_P3` `%I0.2`, `I4_P4` `%I0.3`, `I5_P5` `%I0.4`, `I6_P6` `%I0.5`, `I7_Emergencia_NC` `%I0.6`, `I8_Marcha` `%I0.7` |
| Salidas físicas | `Q1_MA` `%Q0.0`, `Q2_MB` `%Q0.1`, `Q3_MC` `%Q0.2`, `Q4_CW` `%Q0.3`, `Q5_CZ` `%Q0.4`, `Q6_CX` `%Q0.5` |
| Imágenes de entrada | `M_P1`…`M_P6` `%M100.0`…`100.5`, `M_Emergencia_OK` `%M100.6`, `M_Marcha` `%M100.7` |
| Mandos de salida | `M_MA`…`M_CX` `%M200.0`…`200.5` |
| Simulación | `Sim_SimListo` `%M410.0`, `Sim_Reiniciar` `%M410.1` |

Fuente completa y estados (hipótesis, contradicciones): `tia/tabla_variables.csv` y `tia/MAPA_ES_VERIFICADO.md`.
