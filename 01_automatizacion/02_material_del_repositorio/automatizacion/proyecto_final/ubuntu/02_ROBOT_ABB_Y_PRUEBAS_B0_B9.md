# Ubuntu 2/3 – Robot ABB y pruebas del brazo (B0 a B9)

Para quien trabaja en la laptop Ubuntu. Aquí está **qué debe hacer el brazo ABB IRB 120** y **cómo probarlo paso a paso con el PLC**. Antes lee `01_SERVIDOR_TCP_Y_PROTOCOLO.md`.

## 1. Qué tiene que hacer el robot (resumen de la guía del docente)

El robot hace dos tareas frente al cilindro CW, junto a la cinta 2:

1. **Leer el color** de la caja detenida y decir `negro`, `blanco` o `no seguro`.
2. **Solo en modo normal y solo si es negra:** retirar la caja de la mesa.

Todo lo demás (cintas, cilindros, ruta) lo decide el PLC.

## 2. Qué falta definir y medir (decisiones abiertas)

Esto no está resuelto todavía; hay que cerrarlo con el docente antes de la demostración.

| Tema | Qué hay que decidir / medir |
|---|---|
| Cómo se lee el color | Qué sensor o cámara hay y cómo se obtiene "no seguro" (por ejemplo: valor intermedio, cámara sin confianza, dos lecturas distintas) |
| Posición de lectura | Medir en la mesa la pose del brazo frente a CW (herramienta/TCP incluidos) |
| Retiro de la caja negra | Efector (pinza/ventosa), punto de depósito y qué significa "retiro completo" |
| Zona libre | Qué condición real hace `FueraDeZona = 1` (brazo fuera de CW y de la cinta 2) |
| Negro en modo cíclico | La guía exige dejar la caja en la mesa. Propuesta para el docente: mandar `ResNegro`, **no retirar**, y el PLC la lleva por la ruta blanca hasta CX (vuelta 2) |
| Conexión con el IRC5 | Qué método usará Ubuntu para mandar la trayectoria (RWS/EGM/RAPID) y cómo se lee el estado "automático y sin fallas" para `Listo`. La referencia de Robótica (`robotica/`, `integracion/contexto_robotica.md`) ya conectó por RWS en el puerto SERVICE |
| Estado seguro | Qué hace el brazo al recibir `Emergencia = 1` o al perder el enlace (parar y quedarse quieto) |

Anota cada decisión con fecha en el log; se necesita para el informe.

## 3. Reglas de seguridad para todas las pruebas

- Docente presente, mesa despejada, **una persona con la mano en la seta**.
- Una caja por prueba. Avisar a la persona del PLC **antes** de cada prueba.
- Servidor primero, y **no reiniciarlo** durante una prueba.
- Si el brazo hace algo inesperado: seta primero, explicación después.

## 4. Orden de arranque

1. Ubuntu: servidor escuchando (`servidor_pc.py --host 192.168.125.50 --puerto 2000`).
2. PLC: si ya estaba conectado, STOP → 5 s → RUN. Debe quedar `RB_Listo` en TRUE.
3. Mesa en MARCHA desde el panel (o botón físico).

## 5. Pruebas con el brazo (en este orden)

| Fase | Objetivo | Qué hace Ubuntu / el robot | Qué debe verse en el PLC / mesa |
|---|---|---|---|
| **B0** | Enlace estable 15 min | Solo servidor activo y `Listo = 1` | Enlace OK; contadores de error sin subir |
| **B1** | `Listo` | Subir y bajar `Listo` | `RB_Listo` sigue al bit; con `Listo = 0` no hay MARCHA |
| **B2** | **Caja negra, modo normal** | Al `CajaEnLectura`: enviar `ResNegro`; retirar la caja; luego `RetiroCompleto` y `FueraDeZona` | Etapas 20 → 21 → 30 → 0. **CW no empuja.** Negras +1 |
| **B3** | **Caja blanca** | Enviar `ResBlanco`; borrar el resultado cuando llegue `ResultadoRecibido` | 20 → 21 → 31/32 (CW) → 60 → 61 → 62 → 70 → 0. Blancas +1 |
| **B4** | **No seguro** | Enviar `ResNoSeguro` (o dos resultados a la vez) | 21 → CW → 40/41/50 (CZ) → vuelve a leer |
| **B5** | CW solo con brazo fuera | Mandar `FueraDeZona = 0` un momento | CW **no** empuja hasta `FueraDeZona = 1` |
| **B6** | **Cíclico**, 2 vueltas | Responder cada `CajaEnLectura`; el negro sigue la ruta blanca | Etapas 71/72 con CX; segunda vuelta; reposo |
| **B7** | Seta | Verificar que llega `Emergencia = 1` y que el brazo se detiene | Etapa 98. Rearme: seta sana + RECONOCER |
| **B8** | Corte de enlace | Parar el servidor 5 s y volver a arrancarlo | Etapa 99; rearmar con RECONOCER y `RB_Listo` |
| **B9** | Robot que no responde | No enviar resultado | A los 15 s (`T_Robot`) → etapa 99 |

**Atajo para ensayar sin robot:** en el panel, pantalla *Ajustes → PRUEBAS*, mantener pulsado NEGRA/BLANCA/NO SEGURO inyecta el resultado en el PLC. Sirve para probar la mesa sola; **no la uses a la vez que mandas resultados desde Ubuntu**.

## 6. Qué debe anotar Ubuntu en cada fase

1. Resultado enviado (negro/blanco/no seguro) y la hora.
2. Si le llegó `CajaEnLectura` y `ModoCiclico` como se esperaba.
3. Si llegó `ResultadoRecibido` y cuánto después del resultado.
4. Caídas del enlace: hora y causa; mensajes del log.
5. Una foto o video corto de la fase (sirve para el informe).

## 7. Criterios de aceptación

- Negro en modo normal: el robot retira y la secuencia vuelve a 0 sin que CW actúe.
- Blanco: llega a P1 y termina; contador de blancas +1.
- No seguro: pasa por CZ y se vuelve a leer.
- Cíclico: dos vueltas completas con CX y parada limpia.
- Ninguna falla (99) sin explicación; enlace sin caídas más de 15 min.

## 8. Mensaje listo para la persona de Ubuntu

> Hola. El protocolo del PLC no cambió (4 bytes `[0x5A, seq, bits, chk]`). Falta probar el brazo completo con las fases B0 a B9 de este documento. Reglas: servidor primero y no lo reinicies durante una prueba, una caja por prueba, y avísame antes de cada una. En cada fase dime qué resultado mandaste, qué bits te llegaron y si hubo caídas. Si algo se mueve raro, seta primero.
