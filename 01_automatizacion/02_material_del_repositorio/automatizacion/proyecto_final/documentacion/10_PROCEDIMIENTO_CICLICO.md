# 10 – Procedimiento de la prueba del modo cíclico (2 vueltas, con CX)

Actualizado el 11-dic-2026 (laboratorio, PLC real 192.168.125.30, TIA Portal V20 en línea).
Complementa `09_PROCEDIMIENTO_PRUEBA_CICLO_MANUAL.md` (vuelta simple). Aquí está todo lo propio del cíclico y lo aprendido en las pruebas.

## A. Qué hace el modo cíclico

- Con `"HMI".HMI_Ciclico` = TRUE, al terminar la vuelta (etapa 70) la secuencia **no** se detiene: **CX** (etapa 71/72) devuelve la caja al inicio de la cinta 2 y vuelve a la etapa 10.
- El modo se lee **en vivo** en la etapa 70. Si pones `HMI_Ciclico` = FALSE durante la vuelta 2, esa vuelta termina en reposo (etapa 0) → **exactamente 2 vueltas**.
- En cíclico el resultado "negro" sigue la ruta blanca (suposición documentada).
- Salidas: CW = %Q0.5 (`Q6_CW`), CX = %Q0.3 (`Q4_CX`), CZ = %Q0.4. En la etapa 31/32 debe encenderse **Q0.5**; en la 71 debe encenderse **Q0.3**.

## B. Valores finales (fijados como Start value en `HMI [DB2]`)

| Variable (`"HMI".`) | Valor | Notas |
|---|---|---|
| `T_Lectura_ms` | **2000** | dónde queda la caja bajo CW (2300 se pasaba, 1900 quedaba corto) |
| `T_Fin_ms` | **4600** | espera tras P1 hasta que CX empuja (subió 600 → 3100 → 3800 → 4000 → 4400 → 4600) |
| `T_Vigilancia_ms` | **25000** | máximo por etapa de movimiento (10, 60, 61); no confundir con `T_Fin` |
| `HMI_Ciclico` | TRUE | en la vuelta 2 se pone FALSE |

Quedaron fijados como Start value en `HMI [DB2]` (descarga de software, sin Stop all).

## C. Requisitos previos

1. PLC en RUN, `EnlaceOK` y `RB_Listo` TRUE (mira `DB_Robot.RB_Listo`), servidor de Ubuntu corriendo. **Si `RB_Listo` = FALSE la secuencia no arranca**; arranca primero el servidor de Ubuntu y espera la reconexión.
2. Docente presente, mesa despejada, **persona en la seta**.
3. `Etapa` = 0 (rearmar si es 99/98).
4. Caja en la **cinta 2, antes de P4**.

## D. Secuencia paso a paso

| # | Acción (`tabla_pruebas_conexion`, columna *Modify value*) | Verificación (`Watch table_3`) |
|---|---|---|
| 1 | Solo si `Etapa` ≠ 0: `HMI_Reconocer` = TRUE → aplicar → FALSE → aplicar. **Repetir** si no baja a 0 | `Etapa` = 0, `AlarmaVigilancia` FALSE |
| 2 | `HMI_Ciclico` = TRUE → aplicar | `HMI.HMI_Ciclico` = TRUE |
| 3 | `HMI_Marcha` = TRUE → aplicar → FALSE → aplicar | `Etapa` = 10 (si no, repetir el pulso) |
| 4 | Mirar la secuencia: 10 → 11 → 20/21 → 32 (CW) → 60 → 61 → 62 → 70 → **71 → 72 (CX)** | Q0.5 en CW, **Q0.3 en CX** |
| 5 | Cuando `Etapa` vuelve a **10** (vuelta 2): `HMI_Ciclico` = FALSE → aplicar | `HMI_Ciclico` = FALSE |
| 6 | Esperar que termine la vuelta 2 | `Etapa` = 0 |
| 7 | Dejar `HMI_Marcha`, `HMI_Reconocer`, `Reset_Conteo` en **FALSE** | – |

Si `Etapa` cae a **99**: parar, anotar etapa y dónde quedó la caja, retirar la caja y rearmar.

## E. Lo que se ha comprobado (11-dic-2026)

- CW/CX están bien mapeados desde la corrección de `FC_Salidas` (CW → Q0.5, CX → Q0.3).
- El cíclico dio al menos una vuelta completa con CX (etapas 71 y 72) y entró en la vuelta 2.
- Contadores de diagnóstico (`DB_Diagnostico`): `Conteo_S4` = P4, **`Conteo_S5` = P2** (reasignado), `Conteo_S6` = P6. P2 **sí cuenta** pasos.
- Fallos vistos: etapa 60 sin ver P2 en algunas vueltas (no siempre), etapa 10 en la vuelta 2 sin ver P6 cuando CX no deja la caja sobre la cinta 2, y caída del enlace cuando se detiene el servidor de Ubuntu.

## F. Cómo se dan las órdenes en TIA (trampas conocidas)

1. **Tabla de comandos** = `tabla_pruebas_conexion` (derecha). **Tabla de lectura en vivo** = `Watch table_3` (izquierda).
2. Cambiar un valor: clic en *Modify value* de la fila → `F2` → `Ctrl+A` → valor → `Enter` → casilla de la fila **marcada** → ícono **"Modify all selected values once and now"** (confirma el tooltip; el ícono de al lado es otra función y las gafas / `Ctrl+T` solo activan o apagan el monitoreo).
3. Aplicar **escribe todas las filas marcadas**: mantén Marcha, Reconocer y Reset en FALSE salvo en su pulso.
4. **Las filas de la tabla pueden desplazarse** (aparecen filas en blanco al editar). Antes de escribir, mira el nombre de la fila: se escribió "FALSE" en `T_Lectura` por no hacerlo.
5. El monitor tarda ~1 s; el **primer pulso de Marcha o Reconocer a veces no se registra**: repetir.
6. Si la tabla derecha se queda gris, pulsa `Ctrl+T`; la lectura fiable es `Watch table_3`.
7. Si otra ventana toma el foco (Opera, Nitro PDF, el propio chat), las órdenes **no llegan**: deja TIA al frente y no muevas el mouse mientras se escribe.
8. **No uses la descarga completa** (`Ctrl+L` sobre PLC_1 → muestra "Stop all"). Para cambios usa clic derecho en el bloque → *Download to device* → **Software (only changes)**.

## G. Mensajes para Ubuntu

- Antes: *"Voy a hacer 2 vueltas en cíclico: el PLC pedirá `CajaEnLectura` dos veces seguidas. Responde cada una (negro/blanco). No reinicies el servidor."*
- Después: *"Terminé las 2 vueltas. ¿Qué resultados devolviste y se mantuvo el enlace sin caídas?"*
- Si el PLC pierde el enlace (`RB_Listo` FALSE, `cTCONerr` sube): *"Arranca `servidor_pc.py --host 192.168.125.50 --puerto 2000` y avísame cuando diga que escucha."*

## H. Qué anotar en cada prueba

- Etapa en que terminó (0 o 99) y dónde quedó la caja.
- Contadores P4 / P2 / P6 antes y después.
- Si CX empujó justo frente a la caja y si la dejó sobre la cinta 2.
- Tiempos usados (`T_Lectura`, `T_Fin`, `T_Vigilancia`).
