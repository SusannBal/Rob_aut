# 01 · Cómo funciona el proceso y qué se hizo

Resumen del programa Ladder del PLC_1 (S7-1200 CPU 1212C AC/DC/Rly, V4.6, TIA Portal V20) para la clasificación de cajas negras y blancas con tres cintas (MA, MB, MC), tres cilindros (CW, CZ, CX), seis sensores (P1 a P6) y un robot ABB que lee el color.

## 1. Idea general

1. Una caja entra por la cinta MB y pasa por P4, P5 y P6.
2. En P6 se detiene frente al robot, que **lee el color** y responde al PLC con bits (`RB_ResNegro`, `RB_ResBlanco`).
3. **Negra**: el robot la retira (`RB_RetiroCompleto`, `RB_FueraDeZona`) y el ciclo termina.
4. **Blanca**: CW la transfiere a la cinta 3, MC y MA la llevan hasta P2 y P1, y espera retiro manual (en modo cíclico, CX la devuelve al inicio).
5. **Lectura no segura** (ningún bit o los dos a la vez): MC la lleva a P3, CZ la devuelve a la cinta 2 y se vuelve a leer (recirculación).
6. Cualquier irregularidad (emergencia, robot que no responde, sensor que no ve la caja a tiempo) lleva a una **etapa de seguridad** y enciende alarma.

## 2. Arquitectura del programa

Un solo **Main [OB1]** llama, en este orden, a bloques con una responsabilidad cada uno:

| Orden | Bloque | Qué hace |
| --- | --- | --- |
| 1 | `FC_Entradas` | Copia las entradas físicas (`I0.x`) a variables con nombre (P1 a P6, emergencia, marcha) y las mezcla con las órdenes de la HMI |
| 2 | `FC_Seguridad` | Calcula `EmergenciaOK` (TRUE si la seta está sana) |
| 3 | `FC_Comunicacion` | Intercambia los bits `RB_*` del robot (`DB_Robot`) y calcula `NumResultados` / `ResultadoLeido` |
| 4 | `FB_Tiempos` (`DB_Tiempos`) | Flancos (`P_Pulso`, `Marcha_Pulso`, `Reconocer_Pulso`) y 9 temporizadores TON con los tiempos de `DB_Ajustes` |
| 5 | `FC_Fallas` | Detecta `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`, calcula `FallaDet` y `Opera` |
| 6 | `FB_Secuencia` (`DB_Secuencia`) | **El cerebro**: guarda `Etapa`, `Resultado`, `Ruta`, contadores; llama a las 3 fases y aplica rearmes, falla y emergencia |
| 7 | `FC_Ordenes` | Traduce `Etapa` a órdenes (`MA_Orden` … `CX_Orden`) |
| 8 | `FC_Cintas` | Mando de MA, MB, MC con enclavamientos |
| 9 | `FC_Cilindros` | Mando de CW, CZ, CX con enclavamientos |
| 10 | `FC_Alarmas` (`DB_Alarmas`) | Alarmas retentivas de emergencia, comunicación y vigilancia |
| 11 | `FC_Salidas` | Escribe las salidas físicas `Q0.0` a `Q0.5` |

Las fases de `FB_Secuencia`: `FC_Fase1_Lectura` (marcha, P6, lectura, decisión), `FC_Fase2_Desvio` (CW, CZ, recirculación) y `FC_Fase3_Retiro` (ruta blanca, cíclico, CX).

### Regla de oro: un paso por scan
Cada fase lee `Etapa` y escribe `EtapaNueva`. Solo `FB_Secuencia` copia `EtapaNueva` a `Etapa` al final del scan. Así la secuencia avanza **una etapa por ciclo** y los flancos no se pierden.

## 3. Mapa de etapas (`Etapa`)

| Etapa | Significado | Salida activa (FC_Ordenes) |
| --- | --- | --- |
| 0 | Reposo, espera marcha | — |
| 10 | Marcha dada, MB avanza hacia P6 | MB |
| 11 | P6 detectado, espera `T_Lectura` | MB |
| 20 | Solicitud de lectura al robot | — |
| 21 | Resultado recibido, decide ruta | — |
| 30 | Ruta negra: espera retiro del robot | — |
| 31 / 32 | Ruta blanca: CW transfiere y retorna (solo con `RB_FueraDeZona`) | CW |
| 40 / 41 | No seguro: MC lleva la caja a P3 | MC |
| 50 / 51 | CZ devuelve la caja a la cinta 2 y vuelve a 10 | CZ |
| 60 / 61 / 62 | Blanca: MC y MA; P2 para MC; P1 + `T_Fin` para MA | MA, MC |
| 70 / 71 / 72 | Fin de ruta blanca; en cíclico CX devuelve la caja y reinicia | CX en 71 |
| 98 | Emergencia | todo apagado |
| 99 | Falla (robot, vigilancia o enlace) | todo apagado |

Todas las órdenes llevan `Opera` (no hay falla ni emergencia).

## 4. Seguridad y alarmas

- **Emergencia**: `EmergenciaOK` FALSE → `Etapa` 98, todo se apaga, `AlarmaEmergencia`. Soltar la seta **no reinicia**: hace falta un flanco de `HMI_Reconocer`.
- **Vigilancia** (`T_Vigilancia`): si un sensor esperado no ve la caja a tiempo → 99 + `AlarmaVigilancia`.
- **Robot** (`T_Robot`): si el robot no responde al pedido de lectura → 99 + `AlarmaComunicacion`.
- **Enlace**: si se pierde `RB_Listo` durante la marcha → `Falla_Enlace` → 99 (pendiente de probar).
- Reconocer una falla exige `EmergenciaOK` y `RB_Listo`.

## 5. Lo que se hizo, en orden

1. Requisitos y primer ensayo (`guia_01_requisitos.md`, `guia_02_primer_ensayo.md`), GRAFCET (`grafcet/`).
2. Mapa de E/S verificado contra el informe de visita (`tia/MAPA_ES_VERIFICADO.md`) y tabla de variables importada a TIA (`tags_import_TIA.xlsx`).
3. Diseño Ladder por funciones (`tia/DISENO_LADDER.md`, `DISENO_FC_IO.md`, `DISENO_COMUNICACION.md`).
4. Construcción en TIA Portal de todos los bloques de la tabla anterior; Main compila con 0 errores y 0 warnings.
5. Solución del error de carga en PLCSIM V20 (`tia/SOLUCION_PLCSIM_CPUcommon.md`).
6. Pruebas en PLCSIM (ver `02_PRUEBAS_REALIZADAS_PLCSIM.md`).
7. Pendiente: resto de pruebas en simulación, HMI, laboratorio y comunicación real (TCON/TSEND/TRCV) con el robot.
