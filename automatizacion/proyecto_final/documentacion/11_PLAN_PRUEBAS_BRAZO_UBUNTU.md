# 11 – Plan de pruebas del brazo completo (PLC ↔ Ubuntu ↔ ABB) y cambios del PLC

Fecha: 11-dic-2026. PLC real 192.168.125.30 (cliente TCP activo) · Ubuntu/servidor 192.168.125.50:2000 · TIA/Windows 192.168.125.60.
Para pasar a la persona de Ubuntu. Todo lo que sigue ya se probó en el PLC real salvo el brazo.

## 1. Cambios hechos en el PLC desde la última vez que Ubuntu lo vio

| # | Cambio | Efecto para Ubuntu |
|---|---|---|
| 1 | Mapa de salidas verificado con el docente: MA=Q0.0, MC=Q0.1, MB=Q0.2, **CX=Q0.3**, CZ=Q0.4, **CW=Q0.5**. Entradas P1–P6 = I0.0–I0.5, Marcha I0.6, Seta I0.7 (NC) | ninguno en el protocolo |
| 2 | `FC_Salidas` corregido: el mando de CW salía por CX y viceversa | ninguno |
| 3 | Entradas I0.0–I0.5 con *pulse catch* + filtro 0.4 ms; I0.6/I0.7 intactas | los sensores ya no pierden pasos |
| 4 | `FB_Comm_PC` v7 (TX por flanco/timer 100 ms, vigilancia de conexión 3 s) | tramas más regulares; reconecta solo |
| 5 | Tiempos fijados (Start value en `HMI [DB2]`): lectura 2000 ms, `T_CZ` 1000, `T_Fin` 4600, vigilancia 25000, `T_Robot` 15000 | la secuencia espera al robot hasta `T_Robot` (15 s) |
| 6 | Diagnóstico temporal: `FC_Diagnostico_Sensores` cuenta P4, P2 y P6 | ninguno (no mueve salidas) |

El protocolo **no cambió**: trama de 4 bytes `[0x5A, seq, bits, chk]`.
- PLC→PC: bit0 `CajaEnLectura`, bit1 `ModoCiclico`, bit2 `ResultadoRecibido`, bit3 `Emergencia`.
- PC→PLC: bit0 `Listo`, bit1 `ResNegro`, bit2 `ResBlanco`, bit3 `ResNoSeguro`, bit4 `RetiroCompleto`, bit5 `FueraDeZona`.

## 2. Orden de arranque (siempre)

1. Ubuntu: arrancar `servidor_pc.py --host 192.168.125.50 --puerto 2000` y confirmar que escucha.
2. PLC: si estaba conectado, STOP → 5 s → RUN. Debe quedar `RB_Listo` TRUE.
3. **No reiniciar el servidor** durante una prueba: corta el enlace y el PLC cae a falla (etapa 99).

## 3. Fases de prueba con el brazo

Siempre con docente presente, mesa despejada y una persona en la seta. Una caja por prueba.

| Fase | Objetivo | Qué hace Ubuntu/robot | Qué debe ver el PLC |
|---|---|---|---|
| B0 | Enlace estable 15 min sin caídas | solo servidor activo, `Listo` = 1 | `EnlaceOK` TRUE, `cTxErr`/`cRxErr` sin subir |
| B1 | Listo | enviar `Listo` = 1 y quitarlo | `RB_Listo` sigue al bit; sin él no hay Marcha |
| B2 | **Caja negra, modo normal** | al `CajaEnLectura`: `ResNegro`; retirar la caja; luego `RetiroCompleto` y `FueraDeZona` | etapas 20 → 21 → **30** → 0; CW **no** empuja; cuenta negras +1 |
| B3 | **Caja blanca** | `ResBlanco`; borrar el resultado tras `ResultadoRecibido` | 20 → 21 → **31/32 (CW, Q0.5)** → 60 → 61 → 62 → 70 → 0 |
| B4 | **No seguro** | `ResNoSeguro` (o dos resultados a la vez) | 21 → CW → **40/41/50 (CZ, Q0.4)** → vuelve y relee |
| B5 | CW solo con brazo fuera | enviar `FueraDeZona` = 0 un momento | CW (Q0.5) **no** empuja hasta `FueraDeZona` = 1 |
| B6 | **Cíclico** (2 vueltas) | responder cada `CajaEnLectura`; en cíclico el negro sigue la ruta blanca | etapas 71/72 con CX (Q0.3); vuelta 2; luego reposo |
| B7 | Seta (emergencia) | ver `Emergencia` = 1 en la trama | etapa 98; rearme: seta sana + `HMI_Reconocer` |
| B8 | Corte de enlace | parar el servidor 5 s y volverlo a arrancar | etapa 99; rearmar con `HMI_Reconocer` y `RB_Listo` |
| B9 | Robot que no responde | no enviar resultado | tras `T_Robot` (15 s) → etapa 99 |

## 4. Qué debe reportar Ubuntu en cada fase

- Resultado enviado (negro/blanco/no seguro) y a qué hora.
- Si le llegó `CajaEnLectura` (bit0) y `ModoCiclico` (bit1) como se esperaba.
- Si `ResultadoRecibido` (bit2) llegó y cuánto después del resultado.
- Caídas del enlace (hora y causa) y mensajes de su log.

## 5. Criterios de aceptación

- Negro (normal): el robot retira y la secuencia vuelve a 0 sin que CW actúe.
- Blanco: la caja llega a P1 y la secuencia termina; contador de blancas +1.
- No seguro: pasa por CZ y se vuelve a leer.
- Cíclico: 2 vueltas completas con CX y parada limpia.
- Ninguna falla (99) no explicada; enlace sin caídas > 15 min.

## 6. Mensaje listo para Ubuntu

> Hola. Te paso el estado del PLC: el protocolo no cambió (4 bytes `[0x5A, seq, bits, chk]`), pero cambié el mapa de salidas, la lógica de CW/CX, la lectura de sensores y los tiempos (lectura 2000 ms, `T_Fin` 4600, `T_Robot` 15 s). El enlace es estable.
>
> Ahora toca probar el brazo completo: B0 enlace, B1 `Listo`, B2 negra, B3 blanca, B4 no seguro, B5 CW solo con `FueraDeZona`, B6 cíclico (2 vueltas), B7 seta, B8 corte de enlace, B9 robot sin respuesta. El detalle está en `11_PLAN_PRUEBAS_BRAZO_UBUNTU.md`.
>
> Reglas: servidor primero, **no lo reinicies** durante una prueba, una caja por prueba, y avísame antes de cada una. Dime en cada fase qué resultado mandaste, qué bits te llegaron y si hubo caídas.
