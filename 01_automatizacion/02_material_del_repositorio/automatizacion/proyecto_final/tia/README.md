# Programa del PLC · borrador para TIA Portal

> **Actualizado 4-dic.** Los `.scl` son **solo referencia de la lógica**. La rúbrica exige programar en **Ladder, por bloques separados** (OB1 solo llama a bloques; secuencia, cintas, cilindros, robot y alarmas en bloques distintos; FB con DB de instancia), **sin direcciones absolutas en la lógica**. Las señales `PLC_`/`RB_` van en un **DB propio** (`DB_Robot`), no en `%M`. La comunicación con el robot es **Ethernet** con la PC Ubuntu/ROS (p. ej. TSEND_C), no PROFINET.

**Estado: borrador sin compilar.** Lo escribí a mano a partir del enunciado y de `guia_02_primer_ensayo.md`. Nadie lo ha compilado ni probado. Tu primera tarea es importarlo, corregir lo que marque el compilador y ensayarlo en PLCSIM con la guía de abajo.

| Archivo | Qué es |
| --- | --- |
| [tabla_variables.csv](tabla_variables.csv) | Etiquetas del PLC: 8 entradas, 6 salidas, 10 señales PLC↔robot (en DB_Robot), bits del HMI (en el DB `HMI`) y memorias de simulación. |
| [DB_Ajustes.scl](DB_Ajustes.scl) | Bloque de datos con los 9 tiempos, para ajustar desde el HMI. |
| [FB_Secuencia.scl](FB_Secuencia.scl) | La secuencia completa (etapas 0 a 99). |
| [FB_ABB_Sim.scl](FB_ABB_Sim.scl) | ABB simulado que contesta negro, blanco o no seguro, según lo que elijas. |

## Paso a paso para importarlo

1. **Proyecto.** Crea un proyecto con el S7-1200 CPU 1212C AC/DC/Relé. Usa la referencia que confirmes en la mesa.
2. **Etiquetas.** En *Etiquetas PLC* abre la tabla estándar y usa *Importar desde Excel* con `tags_import_TIA.xlsx` (28 etiquetas: físicas `I1_P1`…`Q6_CX`, imágenes `M_*` en `%M100.x` y mandos `M_*` en `%M200.x`). Los 4 bits `HMI_*` no están en esa tabla: viven en el Global DB `HMI` (`"HMI".HMI_Marcha`, etc.), que se crea a mano junto a `DB_Ajustes`, `DB_Robot` y `DB_Alarmas`. `tabla_variables.csv` es la referencia completa con estados (incluye `DB_Robot` y `Sim_*`). Nota: `Entradas [FC1]` y `Salidas [FC7]` (ver `DISENO_FC_IO.md`) son los únicos bloques que tocan `%I`/`%Q`.
3. **Fuentes.** En *Fuentes externas* agrega los tres `.scl`. Clic derecho en cada uno → *Generar bloques*. Orden: `DB_Ajustes`, `Secuencia [FB1]`, `FB_ABB_Sim`.
4. **Compilar.** Corrige errores. Los más probables: nombre de tipo `TON_TIME`, comparación dentro de `IN :=`, o nombres de variable en conflicto con etiquetas. Anota qué cambiaste.
5. **OB1.** Crea una red en SCL con este llamado (instancias `DB_Secuencia` y `DB_ABB_Sim`, TIA las crea al arrastrar los FB):

```
"DB_Secuencia"(P1 := "M_P1", P2 := "M_P2", P3 := "M_P3", P4 := "M_P4", P5 := "M_P5", P6 := "M_P6",
    Marcha := "M_Marcha",   // M_Marcha = I8_Marcha OR "HMI".HMI_Marcha (lo hace Entradas)
    EmergenciaOK := "M_Emergencia_OK" AND NOT "HMI".HMI_ParoSim,
    Ciclico := "HMI".HMI_Ciclico,
    Reconocer := "HMI".HMI_Reconocer,
    RB_Listo := "RB_Listo", RB_ResNegro := "RB_ResNegro", RB_ResBlanco := "RB_ResBlanco",
    RB_ResNoSeguro := "RB_ResNoSeguro", RB_RetiroCompleto := "RB_RetiroCompleto",
    RB_FueraDeZona := "RB_FueraDeZona",
    T_Lectura := "DB_Ajustes".T_Lectura, T_CZ := "DB_Ajustes".T_CZ, T_Fin := "DB_Ajustes".T_Fin,
    T_CW := "DB_Ajustes".T_CW, T_CZ_empuje := "DB_Ajustes".T_CZ_empuje, T_CX := "DB_Ajustes".T_CX,
    T_Retorno := "DB_Ajustes".T_Retorno, T_Vigilancia := "DB_Ajustes".T_Vigilancia,
    T_Robot := "DB_Ajustes".T_Robot);
"M_MA" := "DB_Secuencia".MA;  "M_MB" := "DB_Secuencia".MB;  "M_MC" := "DB_Secuencia".MC;
"M_CW" := "DB_Secuencia".CW;  "M_CZ" := "DB_Secuencia".CZ;  "M_CX" := "DB_Secuencia".CX;
// Salidas copia M_MA..M_CX a Q1_MA..Q6_CX (con EmergenciaOK). La lógica no toca %I/%Q.
"PLC_CajaEnLectura" := "DB_Secuencia".PLC_CajaEnLectura;
"PLC_ModoCiclico" := "DB_Secuencia".PLC_ModoCiclico;
"PLC_ResultadoRecibido" := "DB_Secuencia".PLC_ResultadoRecibido;
"PLC_Emergencia" := "DB_Secuencia".PLC_Emergencia;

// Solo en simulación (quitar en la mesa y conectar los RB_* a la comunicación Ethernet, Actualizado 4-dic):
"DB_ABB_Sim"(PLC_CajaEnLectura := "PLC_CajaEnLectura", PLC_ResultadoRecibido := "PLC_ResultadoRecibido",
    SimListo := "Sim_SimListo", Reiniciar := "Sim_Reiniciar",
    Lectura1 := "Sim_Lectura1", Lectura2 := "Sim_Lectura2", Lectura3 := "Sim_Lectura3", Lectura4 := "Sim_Lectura4");
"RB_Listo" := "DB_ABB_Sim".RB_Listo;  "RB_ResNegro" := "DB_ABB_Sim".RB_ResNegro;
"RB_ResBlanco" := "DB_ABB_Sim".RB_ResBlanco;  "RB_ResNoSeguro" := "DB_ABB_Sim".RB_ResNoSeguro;
"RB_RetiroCompleto" := "DB_ABB_Sim".RB_RetiroCompleto;  "RB_FueraDeZona" := "DB_ABB_Sim".RB_FueraDeZona;
```

En PLCSIM las entradas `%I` se fuerzan a mano. `I7_Emergencia_NC` debe estar en 1 (sana) para que arranque.

## Primer ensayo en PLCSIM (una caja: no seguro, luego blanco)

Prepara la tabla de observación con: `Etapa`, `I1_P1`–`I6_P6`, `Q1_MA`, `Q2_MB`, `Q3_MC`, `Q4_CW`, `Q5_CZ`, `PLC_CajaEnLectura`, `PLC_ResultadoRecibido`, `RB_ResNoSeguro`, `RB_ResBlanco`, `Resultado`, `CntRecirc`, `CntBlancas`.

Antes: `I7_Emergencia_NC` = 1, `Sim_SimListo` = 1, `Sim_Lectura1` = 3 (no seguro), `Sim_Lectura2` = 2 (blanco), pulsa una vez `Sim_Reiniciar`.

| Paso | Qué haces | Qué debes ver |
| --- | --- | --- |
| 1 | Pulso en `I8_Marcha` (o `HMI_Marcha`) | `Etapa` = 10, `Q2_MB` = 1 |
| 2 | Activa y suelta `I6_P6` | `Etapa` = 11; al vencer `T_Lectura`, `Q2_MB` = 0, `Etapa` = 20, `PLC_CajaEnLectura` = 1 |
| 3 | Espera 2 s | `RB_ResNoSeguro` = 1, `Etapa` = 21, `PLC_ResultadoRecibido` = 1; luego se borra el resultado |
| 4 | Con `RB_FueraDeZona` = 1 | `Q4_CW` = 1 por `T_CW`, luego retorna. `Etapa` pasa por 31 y 32 y llega a 40 |
| 5 | Activa `I3_P3` | `Etapa` = 41, `Q3_MC` sigue. Al vencer `T_CZ`, `Q3_MC` = 0 y `Q5_CZ` = 1 |
| 6 | Espera | `Q5_CZ` retorna, `CntRecirc` = 1, `Q2_MB` = 1 (`Etapa` = 10) |
| 7 | Activa `I6_P6` de nuevo | **Segunda solicitud**. `RB_ResBlanco` = 1, acuse y borrado |
| 8 | Rama blanca | `Q4_CW` empuja, luego `Q3_MC` = 1 y `Q1_MA` = 1 (`Etapa` = 60) |
| 9 | Activa `I2_P2` | `Q3_MC` = 0, `Q1_MA` sigue (`Etapa` = 61) |
| 10 | Activa `I1_P1` | `Etapa` = 62; al vencer `T_Fin`, `Q1_MA` = 0, `CntBlancas` = 1, `Etapa` = 0 |

Guarda una captura de la tabla de observación en los pasos 3, 7 y 10. Es la traza que pide el primer ensayo.

## Otros casos para el protocolo

- **Negro normal:** `Sim_Lectura1` = 1. Debe verse `RB_FueraDeZona` bajando, luego `RB_RetiroCompleto`, `CntNegras` = 1 y `Etapa` = 0.
- **Emergencia:** en cualquier etapa pon `I7_Emergencia_NC` = 0. Todo se apaga y `Etapa` = 98. Para rearmar: `I7_Emergencia_NC` = 1 y pulso de `HMI_Reconocer`; después hace falta otra marcha.
- **Sin respuesta del robot:** `Sim_Lectura1` = 0. Tras `T_Robot` hay falla (`Etapa` = 99, `AlarmaComunicacion`).
- **Pérdida de enlace:** apaga `Sim_SimListo` con la secuencia en marcha. Falla igual.
- **Modo cíclico:** `HMI_Ciclico` = 1 con una caja blanca. Al terminar `T_Fin`, `Q6_CX` empuja y `Q2_MB` arranca otra vuelta sin marcha nueva.

## Qué NO está resuelto

- **Direcciones físicas.** Las entradas y salidas son hipótesis. Verifícalas en el laboratorio antes de cargar al PLC real.
- **Ethernet real (Actualizado 4-dic; antes PROFINET).** En la mesa las diez señales viajan por Ethernet a la PC Ubuntu/ROS. En el borrador usan `%M30` y `%M31` para simular; en el proyecto real deben estar en `DB_Robot`.
- **Negro en modo cíclico.** Es una asunción, marcada en el código. Confírmala con el docente.
- **Cilindros sin finales de carrera.** Los tiempos `T_CW`, `T_CZ_empuje` y `T_CX` son estimados. Ajústalos en la mesa.
- **Rearme tras falla.** El código la libera con `Reconocer` y vuelve a reposo. Falta acordar si hay que retirar la caja primero.
