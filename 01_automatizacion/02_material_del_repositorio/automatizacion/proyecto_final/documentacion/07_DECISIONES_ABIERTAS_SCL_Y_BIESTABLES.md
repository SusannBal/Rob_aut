> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# 07 · Decisiones abiertas: ¿SCL? y válvulas biestables

Fecha: 2026-12-09. Estado: **por decidir con el docente**; nada de esto está implementado todavía.

## 1. Posiciones físicas (según Figura 1 del enunciado)

El sinóptico del HMI debe respetar esta disposición (enunciado §6: «con la misma disposición física de la mesa»).

| Elemento | Posición |
| --- | --- |
| MA | extremo A (izquierda), a la izquierda de la cinta 1 |
| MB | extremo A (izquierda), a la izquierda de la cinta 2 |
| MC | extremo B (derecha), a la derecha de la cinta 3 |
| Cinta 1 / cinta 3 | fila superior; avanzan de derecha a izquierda (CZ las separa) |
| Cinta 2 | fila inferior; avanza de izquierda a derecha hacia el robot |
| P1, P2 | sobre la cinta 1 (P1 junto a MA, P2 junto a CZ) |
| P3 | sobre la cinta 3, junto a CZ |
| P4 | bajo la cinta 2, antes de CZ |
| P5, P6 | bajo la cinta 2, después de CZ, cerca del robot |
| CX | extremo A, arriba; traslada cinta 1 a cinta 2 |
| CZ | pórtico central entre ambas filas; traslada cinta 3 a cinta 2 |
| CW | extremo B, abajo; traslada cinta 2 a cinta 3 |
| Robot ABB | a la derecha de la cinta 2 |

Error corregido en el HMI: la primera versión de la pantalla `Proceso` puso los motores bajo las cintas y los sensores fuera de lugar.

## 2. ¿Se puede usar SCL?

Sí. El objetivo 4 del enunciado dice «Ladder/KOP o SCL». El proyecto hoy está en Ladder (`DISENO_LADDER.md`) y existe un borrador SCL (`tia/FB_Secuencia.scl`).

Dónde SCL aporta y dónde no:

| Bloque | Recomendación | Motivo |
| --- | --- | --- |
| `FC_Entradas`, `FC_Salidas`, `FC_Seguridad` | **Ladder** | Seguridad y E/S: lo más fácil de auditar en el tablero. |
| `FC_Ordenes` | SCL (`CASE Etapa OF`) | Hoy son muchas ramas OR por etapa; en SCL queda una tabla legible. |
| `FB_Secuencia` | SCL o Ladder | Máquina de estados con `CASE`; el GRAFCET se traduce 1 a 1. Ya hay borrador. |
| `FC_Comunicacion` | SCL | Contar bits de resultado activos (más de uno = no seguro) es más corto. |
| `FC_HMI_Animaciones` | SCL | Cálculos de posición de la caja por etapa. |
| Control de cilindros biestables (sección 3) | SCL | Pulsos de extender/retraer y estado recordado. |

Antes de cambiar: confirmar con el docente que SCL cuenta igual en la rúbrica «Programa del PLC» (25 pts, «código ordenado y comentado»).

## 3. Cilindros biestables

El enunciado §4.8 asume electroválvulas **monoestables** (una bobina; el cilindro retrocede al desenergizar). Si las de la mesa son biestables:

- **Faltan salidas.** 3 motores + 3 cilindros con 2 bobinas = 9 salidas, y la CPU 1212C tiene 6 (Q0.0 a Q0.5). La guía de la visita (§8.2) ofrece: cambiar la válvula a monoestable, usar un módulo de salidas, o salidas por PROFINET. El enunciado dice que los tres módulos de ampliación montados **no se usan en este proyecto**: preguntar si se pueden usar.
- **Cambia el programa.** Cada cilindro necesita un pulso de extender y otro de retraer; hay que recordar la posición en un bit retentivo (no hay finales de carrera).
- **Cambia la emergencia.** Un biestable se queda en su posición al cortar la energía: la lógica «retrocede al desenergizar» ya no es válida; hay que decidir qué hace la secuencia en reposo y al rearmar.
- **Cambia el arranque.** La condición de inicio «tres cilindros retraídos» no se puede asumir: enviar un pulso de retraer al iniciar.
- **Cambia el HMI.** La animación de los vástagos hoy usa `Q4_CW`, `Q5_CZ` y `Q6_CX`. Con biestables debe usar los bits de estado recordado.

Pendiente de comprobar en el laboratorio: tipo de válvula, número de bobinas y retorno (`PLAN_LABORATORIO.md`, tabla de cilindros).

## 4. Qué no cambia

`DISENO_LADDER.md` y el catálogo `06_CATALOGO_BLOQUES_Y_DB.md` siguen siendo válidos mientras las válvulas sean monoestables.
