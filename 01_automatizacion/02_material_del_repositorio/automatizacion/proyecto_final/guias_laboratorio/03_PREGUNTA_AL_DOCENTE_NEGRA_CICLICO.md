# Guía 3 – Pregunta al docente: caja negra en modo cíclico

> **RESPUESTA RECIBIDA (14-dic-2026, 9:05, por mensaje del grupo, tras consultar al docente):** con el modo cíclico activo el robot **no retira ni la caja negra ni la blanca**: solo da vueltas. **Si el modo se desactiva en medio de una lectura y la caja es negra, el robot la recoge.** Queda **cerrada la duda sobre la ruta** (la negra en cíclico recircula como la blanca: es lo que ya hace el programa). **Conteo resuelto (9:20):** los contadores cuentan **por lectura de caja**: aunque dé 5 vueltas en cíclico, cada vez que el robot lee una caja (blanca, negra o no segura) se contabiliza. **Desactivación (9:19):** si se desactiva el cíclico *justo antes* de la lectura, el robot la recoge como en modo normal; si se desactiva *justo cuando* el robot lee, puede comportarse como cíclico. **Tiempos:** los define el grupo según pruebas (`T_Vigilancia` 25 s es válido). Todo coincide con el programa actual: no se cambió la lógica. Falta **observar en mesa** (prueba adicional E4-X de la guía 04).

## Lo que ya dice el enunciado (para no preguntar lo que ya está resuelto)

Sección 4.7 del enunciado: "Con el modo activo, el PLC informa al robot por PROFINET y el robot **no retira** la caja. Si el modo se desactiva durante el recorrido, la caja termina el ciclo en curso y se detiene en el punto de retiro."

Es decir, que el robot **no retira** en cíclico **ya está definido**. Lo que no dice es **qué recorrido hace una caja negra** en cíclico (la sección 4.6 solo describe el cíclico para la blanca) ni cómo se cuenta. Esa es la duda real.

## Qué preguntar (puntual)

> Ingeniero, el enunciado dice que en modo cíclico el robot no retira la caja. Pero describe el recorrido cíclico solo para la caja blanca (CW, cintas 3 y 1, CX). Si el robot lee una caja **negra** con el cíclico activo, ¿está bien que el PLC la trate como la blanca (CW, MC y MA juntas, P2, P1, y CX la reinyecte) y la cuente como negra una sola vez?

## Si pide más detalle

1. **¿Se cuenta como negra en la primera lectura o cada vuelta?** Propuesta: una vez, en la primera lectura.
2. **Si se desactiva el cíclico a mitad de recorrido**, ¿la negra termina junto a MA como indica 4.7 (en vez de retirarla el robot)? Propuesta: sí, termina en el punto de retiro.
3. **¿CW exige `RB_FueraDeZona` también para la negra en cíclico?** Propuesta: sí, igual que con la blanca.

## Qué hace hoy el programa

- Normal + negra: el robot la retira (etapa 30), CW no actúa, negras +1.
- Cíclico + negra: ruta de la blanca (CW → cinta 3 → MC y MA → CX), negras +1 al acusar. Es nuestro supuesto.
- La etapa 70 consulta el selector: si ya no está en cíclico, no reinyecta.

## Anotar la respuesta

| Pregunta | Respuesta |
|---|---|
| ¿Negra en cíclico sigue la ruta de la blanca? | |
| ¿Se cuenta una vez o por vuelta? | |
| ¿Qué pasa al desactivar el modo a mitad de recorrido? | |
| Fecha y quién lo confirmó | |

## Si responde que no

Se cambia una condición en `FB_Secuencia_SCL` (etapa 21) y se repite E4. Es un cambio pequeño.

**Para Ubuntu:** en cíclico el robot **no retira** (lo dice el enunciado). Lo único pendiente es la ruta de la negra; avisaré cuando el docente responda.


