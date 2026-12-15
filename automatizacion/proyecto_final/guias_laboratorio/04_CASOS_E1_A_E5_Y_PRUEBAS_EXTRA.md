# Guía 4 – Casos de prueba: E1 a E5, falla de comunicación y pruebas adicionales (IMT-343)

Fuente: *Rúbrica de evaluación del Proyecto Final*, "Parte 2 – Funcionamiento en la mesa (20 pts, grupal)". **Los 4 pasos de cada caso son los oficiales**; cada paso vale 1 punto. Actualizada el 13-dic-2026 con el informe 05 v2. Los `T…` remiten a la guía 01 (hoja del panel) y los `A…`/`B…` a la guía 02: una observación sirve en las tres. **Todas las casillas, "Observado" y resultados están vacíos a propósito.**

## 1. Cómo se califica (léelo dos veces)

| Resultado | Puntos | Cuándo |
|---|---:|---|
| **Sí** | 1 | El paso ocurre **solo, al primer intento, sin tocar nada** |
| **Con ayuda** | 0,5 | Tras acomodar la caja, pulsar de nuevo, reintentar, **ajustar un tiempo en el HMI** o tras la corrección de 5 min |
| **No** | 0 | No ocurre aunque se ayude, o no se alcanzó a probar en los 20 min |

- **20 minutos fijos** para los 5 casos (unos 3–4 min por caso). Lo no probado vale 0.
- **E5:** la detención total y el no rearranque **no admiten "con ayuda"**: si algo sigue en marcha o arranca solo, ese paso vale 0.
- **Un dado decide quién opera mesa y HMI** en cada caso; esa persona explica. Los 4 integrantes deben saber operar todo.
- Si un paso falla, el docente pone la caja en la posición del siguiente y se sigue.
- **Una sola vez** en toda la defensa se pueden pedir hasta **5 minutos** para corregir el programa (con el docente). Se descuentan de los 20 min; luego se repite el caso desde el inicio y los pasos logrados valen 0,5 (los que ya estaban en Sí se mantienen).
- Si falla el equipo del laboratorio (robot, red, aire, tablero) y no depende de ustedes, solo esa parte se reprograma sin penalización.
- Se usa **el programa que cargan**; la revisión previa se califica sobre lo entregado en el LMS.
- **Ajustar un tiempo en el HMI durante la prueba baja ese paso a 0,5.** Los tiempos deben estar bien **antes**.

## 2. Dos cuadernos separados: ensayo vs. defensa oficial

Este documento se usa en **dos momentos distintos**; no mezclar registros.

| | Ensayos previos (mañana y siguientes) | Defensa oficial |
|---|---|---|
| Objetivo | Encontrar y diagnosticar fallas | Que salga solo, al primer intento |
| Tiempo | Libre, con pausas para anotar | **20 min fijos** (E1 0–4, E2 4–8, E3 8–12, E4 12–16, E5 16–20) |
| Ajustes | Se pueden tocar tiempos (anotándolo) | **No** (baja el paso a 0,5) |
| Dónde anotar | Columna "Ensayo" de cada ficha | Columna "Oficial" (solo el día de la defensa) |
| Cronómetro | Opcional, por caso | Obligatorio |

Cada ficha de paso tiene una casilla `Sí / Con ayuda / No` para el **ensayo** y otra para la **defensa**: están en columnas distintas.

## 3. Antes de empezar cualquier ensayo (y antes de la defensa)

- [ ] Proyecto TIA cargado y **versión identificada** (T1.1–T1.2); mesa lista.
- [ ] Servidor Ubuntu escuchando; PLC conectado (`RB_Listo` = 1). No reiniciar Ubuntu.
- [ ] Tiempos finales: Ajustes 2000 / 1000 / 4600 / 25000 / 15000 y Recetas en NORMAL (guía 01, secciones 3 y 4); valores anotados antes de Restaurar (T1.4).
- [ ] Cilindros retraídos, cintas detenidas, seta desenclavada.
- [ ] Contadores en cero o anotados (antes: negras __ blancas __ recirc. __).
- [ ] Panel en **Proceso**. Una persona con la mano cerca de la seta.
- [ ] En la tabla de observación en línea: `DB_Secuencia.Etapa`, `Resultado`, `DB_Robot.RB_Listo`, `RB_FueraDeZona`, `Q1_MA`, `Q2_MB`, `Q3_MC`, `Q6_CW`, `Q5_CZ`, `Q4_CX`, y las entradas P1–P6.

Condiciones de inicio del enunciado (4.1): seta desenclavada, tres cilindros retraídos y tres cintas paradas, robot listo y comunicación sin fallas, una caja en la entrada de la cinta 2, pulsar el botón verde de marcha.

Leyenda de las fichas: **Cond.** = condición inicial; **Mirar** = señal/etapa; **Ensayo / Oficial** = Sí · Con ayuda · No (marcar una).

Salidas: MA `Q1_MA` %Q0.0, MC `Q3_MC` %Q0.1, MB `Q2_MB` %Q0.2, CX `Q4_CX` %Q0.3, CZ `Q5_CZ` %Q0.4, CW `Q6_CW` %Q0.5. Resultado: 1 negra, 2 blanca, 3 no segura.

---

## E1. Arranque y caja negra

Cond. del caso: caja negra en la entrada de la cinta 2, todo en reposo, `Etapa` = 0, modo NORMAL.

| Paso | Qué evalúa el docente | Cond. inicial | Acción | Mirar | Esperado | Observado | Evidencia | Ensayo | Oficial |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Arranque con marcha** | Etapa 0, caja en la entrada | Pulsar MARCHA | EN MARCHA; `Etapa` 10; `Q2_MB` = 1 | Arranca y MB gira (T6.1) | | foto/video | ☐Sí ☐Ayuda ☐No | ☐Sí ☐Ayuda ☐No |
| 2 | **Detención frente a CW** | MB girando | Dejar correr | P4, P5, P6; `Etapa` 10 → 11; `T_Lectura`; **`Q2_MB`** | P6 detecta, vence `T_Lectura`, MB para frente a CW. **Versión v0.3:** `Q2_MB` pasa a 0 **antes** de que `PLC_CajaEnLectura` se ponga en 1 (anotar si la caja siguió deslizando tras `Q2_MB` = 0 y cuánto) | | video + tabla en línea con `Q2_MB`, `DB_Secuencia.Etapa`, `DB_Robot.PLC_CajaEnLectura` | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 3 | **Lectura del robot** | Caja parada en lectura | Ninguna (el robot responde) | `PLC_CajaEnLectura`, `Etapa` 20 → 21, `Resultado` = 1, `RB_ResNegro` | Se activa la solicitud (**un scan después de la etapa 20**, solo si el robot no tenía un resultado anterior puesto); llega negro; se guarda y se acusa (`PLC_ResultadoRecibido`). Si un resultado viejo seguía en `DB_Robot` la solicitud no sale y a los `T_Robot` hay falla (mensaje 4) | | captura de `DB_Robot` | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 4 | **Retiro y sistema listo para otro ciclo** | Resultado negro guardado | Ninguna | `RB_RetiroCompleto`, `RB_FueraDeZona`, `Etapa` 30 → 0, `CntNegras` | El robot retira, avisa, etapa 0, negras +1 (antes __ después __), lista para **nueva marcha** | | video + contador | ☐ ☐ ☐ | ☐ ☐ ☐ |

**Qué decir:** "Arranca MB; P6 inicia T_Lectura y la caja se detiene frente a CW; el PLC avisa al robot; el robot responde negro; la retira y el sistema queda listo."

Tiempo del caso (oficial): inicio __:__ fin __:__

## E2. Caja blanca (modo normal)

Cond. del caso: caja blanca en la entrada de la cinta 2, `Etapa` = 0, modo NORMAL, `RB_FueraDeZona` posible = 1 al llegar el resultado.

| Paso | Qué evalúa | Cond. inicial | Acción | Mirar | Esperado | Observado | Evidencia | Ensayo | Oficial |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Empuje de CW con el robot fuera de zona** | Resultado = 2, `RB_FueraDeZona` = 1 | Ninguna | `Etapa` 31 → 32, `Q6_CW` | CW solo empuja con `RB_FueraDeZona` = 1; sale y retrocede (T6.3–T6.4). Anotar si empujó con fuera de zona = 0 (no debe) | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 2 | **Cintas 3 y 1 juntas** | CW retraído | Ninguna | `Etapa` 60; `Q3_MC` y `Q1_MA` | MC y MA arrancan **a la vez**; CZ no actúa (`Q5_CZ` = 0) | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 3 | **Cambio de cinta en P2** | MC y MA girando, etapa 60 | Ninguna | **P2 cambia en etapa 60**; `Q3_MC`; `Q1_MA` | P2 detecta; **MC se detiene y MA sigue** (anotar: P2 cambió en etapa 60 ☐sí ☐no; MC paró ☐sí ☐no; MA siguió ☐sí ☐no) | | video + ficha de fallos | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 4 | **Detención junto a MA** | MA girando, etapa 61 | Ninguna | P1, `T_Fin`, `Etapa` 61 → 62 → 0, `CntBlancas` | P1 inicia `T_Fin` (4600 ms); al vencer MA para con la caja junto a MA; blancas +1 (antes __ después __) | | video + contador | ☐ ☐ ☐ | ☐ ☐ ☐ |

> ### Prueba adicional E2-X (sin puntuación): reinicio de la vigilancia P2 → P1 (v0.3, A4.5)
> No es un quinto paso oficial; valida la corrección v0.3. Se observa durante el paso 3 o 4 de E2 y no cambia la nota.
>
> | Campo | Contenido |
> |---|---|
> | Esperado | Al pasar `Etapa` 60 → 61: en el primer scan `Sec.tVig.IN` = 0 y `ET` = 0; después `IN` = 1 y `ET` cuenta desde 0. P1 dispone de todo `T_Vigilancia` (25000 ms) |
> | Cómo registrarlo | Traza con ciclo de OB1 (guía 01, 6.6) si existe; si no, tabla en línea y anotar «no registrable» |
> | Variables | `FB_Principal_SCL_DB.Sec.tVig.ET`, `.IN`, `Sec.EtapaAnt`, `Etapa`, `M_P2`, `M_P1` |
> | Observado | |
> | Evidencia | captura / traza |
> | Conformidad | ☐ Conforme ☐ No conforme |
**Qué decir:** "El robot dice blanco; CW pasa la caja a la cinta 3 solo con el brazo fuera de zona; MC y MA giran juntas para que no se frene en la unión; P2 corta MC; P1 con T_Fin deja la caja junto a MA."

Si P2 no cambia en etapa 60: completar la ficha de fallos intermitentes de la guía 02 (¿llegó la caja?, ¿cambió la entrada en línea?, ¿el PLC vio el flanco?, ¿qué temporizador venció?). No subir tiempos para esconderlo.

Tiempo (oficial): inicio __:__ fin __:__

## E3. Lectura no segura (dos recirculaciones)

Cond. del caso: caja en la entrada; el robot enviará `ResNoSeguro` (o dos bits a la vez) en las **dos primeras** lecturas y un resultado válido en la tercera. Contador `CntRecirc` antes: ____.

| Paso | Qué evalúa | Cond. inicial | Acción | Mirar | Esperado | Observado | Evidencia | Ensayo | Oficial |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Llegada frente a CZ** | Resultado = 3 | Ninguna | `Etapa` 31 → 32 → 40; P3; `T_CZ`; `Q3_MC` | CW pasa la caja a la cinta 3; MC arranca; P3 inicia `T_CZ` y MC para frente a CZ | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 2 | **Reingreso con CZ** | MC parada frente a CZ | Ninguna | `Etapa` 41 → 50 → 51; `Q5_CZ` | CZ empuja la caja a la cinta 2, **entre P4 y P5**, y retrocede (T6.5–T6.6) | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 3 | **Nueva lectura sin pulsar marcha** | CZ retraído | **No pulsar nada** | `Etapa` 51 → 10; `Q2_MB`; P5, P6 | MB arranca, la caja pasa P5 y P6, se posiciona y el robot lee de nuevo sin tocar MARCHA | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 4 | **Dos recirculaciones seguidas** | Primera recirculación hecha | Ninguna | `CntRecirc` | Dos lecturas no seguras seguidas; contador llega a **2** (antes __ después __); la tercera lectura es válida | | contador + video | ☐ ☐ ☐ | ☐ ☐ ☐ |

Registrar: recirculación 1 ☐ ocurrió, contador tras ella __; recirculación 2 ☐ ocurrió, contador __; tercera lectura: resultado __.

**Qué decir:** "Lectura dudosa: CW la manda a la cinta 3, P3 y T_CZ la paran frente a CZ, CZ la devuelve entre P4 y P5 y se vuelve a leer sola. Cada recirculación suma uno."

Conteo (resuelto por el docente el 14-dic): se cuenta por lectura; las dos recirculaciones suman 2 en `CntRecirc`.

Tiempo (oficial): inicio __:__ fin __:__

## E4. Modo cíclico

Cond. del caso: **caja blanca** recomendada (ver pregunta abierta, sec. 7), selector en NORMAL, `Etapa` = 0, `T_Retorno` en receta NORMAL.

| Paso | Qué evalúa | Cond. inicial | Acción | Mirar | Esperado | Observado | Evidencia | Ensayo | Oficial |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Activación desde el HMI** | Selector NORMAL | Poner CÍCLICO y pulsar MARCHA | chip de modo; `HMI_Ciclico`; `PLC_ModoCiclico` | El chip cambia; el robot recibe `PLC_ModoCiclico` y **no retira** la caja | | foto del chip | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 2 | **Reinyección con CX** | Resultado blanco, caja llegó al final de la cinta 1 | Ninguna | `Etapa` 70 → 71 → 72; `Q4_CX` | CX empuja la caja al inicio de la cinta 2 y retrocede (T6.7–T6.8) | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 3 | **Dos vueltas seguidas** | CX retraído | Ninguna | `Etapa` 72 → 10; **P6 en etapa 10 de la 2.ª vuelta** | La cinta 2 arranca sola y se repite desde el paso 1; completa dos vueltas. Anotar: vuelta 1 ☐ completa; vuelta 2 ☐ completa; P6 detectó en la 2.ª vuelta ☐sí ☐no | | video + ficha de fallos | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 4 | **Desactivación durante el recorrido** | Ciclo en curso | Quitar CÍCLICO a mitad del recorrido | `HMI_Ciclico` = 0; `Etapa`; `Q4_CX` | La caja termina el ciclo en curso y se detiene en el punto de retiro (junto a MA), **sin reinyectarse**. Anotar en qué etapa se quitó __ y qué hizo | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |

**Qué decir:** "Con el cíclico activo el PLC avisa al robot y este no retira; CX devuelve la caja al inicio; al desactivar el modo, la caja termina el ciclo y se detiene en el retiro."

Tiempo (oficial): inicio __:__ fin __:__

> ### Prueba adicional E4-X (sin puntuación): caja negra en cíclico y desactivación a mitad de lectura
> No es un quinto paso oficial; valida lo que dijo el docente el 14-dic.
>
> | Campo | Contenido |
> |---|---|
> | X1 | Con CÍCLICO activo, caja **negra**: el robot **no la retira**; da vueltas por la ruta blanca. `PLC_ModoCiclico` = 1; `CntNegras` **+1 en cada lectura** (el docente lo confirmó: por lectura) |
> | X2 | Quitar CÍCLICO **antes** de que se pida la lectura (etapas 10 u 11) con la negra: el modo se fija al pedir la lectura, así que la lectura sale con `PLC_ModoCiclico` = 0 y el robot **la retira** (etapa 30). Esperado según el docente |
> | X3 | Quitar CÍCLICO **durante** la lectura (etapas 20 o 21) con la negra: **el programa mantiene el modo fijado en la etapa 20** (para que robot y PLC decidan igual), así que esa lectura sigue como cíclica y la retirada ocurre en la vuelta siguiente. El docente dijo (9:19) que *justo antes* de la lectura la recoge como en normal, y que *justo cuando* el robot lee puede comportarse como cíclico: esto coincide con el programa. **Anotar qué pasó y en qué etapa se quitó.** Si el robot la retira pero el PLC la manda por CX: **hallazgo** (no corregir en la mesa) |
> | Observado | |
> | Evidencia | video + `PLC_ModoCiclico`, `Etapa`, `CicloGuardado` (`FB_Principal_SCL_DB.Sec.CicloGuardado`) |
> | Conformidad | ☐ Conforme ☐ No conforme |
## E5. Parada de emergencia

Cond. del caso: mesa en movimiento con una caja a medio camino; persona operando según el dado; otra con la mano en la seta; docente presente. Salidas a observar: las seis (`Q1_MA`, `Q2_MB`, `Q3_MC`, `Q6_CW`, `Q5_CZ`, `Q4_CX`).

| Paso | Qué evalúa | Cond. inicial | Acción | Mirar | Esperado | Observado | Evidencia | Ensayo | Oficial |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Detención total** (sin "con ayuda") | Mesa moviéndose | **Seta pulsada** | `EmergenciaOK` = 0; **seis salidas** | MA, MB, MC paran y CW, CZ, CX desenergizados (seis salidas a 0 en el mismo instante) (T7.1) | | tabla de observación foto | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 2 | **Aviso en el HMI y al robot** | Seta pulsada | Mirar | EMERGENCIA en panel; mensaje 1 (bit 8); `PLC_Emergencia` = 1; `Etapa` 98 | HMI y robot avisados (T2.12) | | foto panel + `DB_Robot` | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 3 | **Sin rearranque al desenclavar** (sin "con ayuda") | Seta pulsada, 98 | **Desenclavar** la seta (no pulsar nada más) | seis salidas, `Etapa` | **Nada arranca solo**; sigue en 98 hasta reconocer | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |
| 4 | **Reanudación correcta** | Seta desenclavada | Retirar la caja si quedó a medio camino, **RECONOCER**, luego **MARCHA** | `HMI_Reconocer` 0→1→0; `Etapa` 98 → 0 → 10 | Reanuda bien tras reconocer **y** marcha nueva | | video | ☐ ☐ ☐ | ☐ ☐ ☐ |

> ### Prueba adicional E5-X (sin puntuación): seta con una falla pendiente (v0.3, A4.2/A4.3)
> No es un quinto paso oficial. Hacerla después de E5, fuera del cronómetro.
>
> | Campo | Contenido |
> |---|---|
> | Cond. inicial | Falla activa en etapa 99 (vigilancia o robot), sin reconocer |
> | Acción | Pulsar seta, desenclavar, **RECONOCER** (primero), eliminar la causa (`RB_Listo` = 1), **RECONOCER** (segundo), **MARCHA** |
> | Esperado | `Etapa` 99 → 98 → **99** (la falla sigue pendiente; la alarma no se borra) → segundo RECONOCER → 0 → MARCHA nueva → 10. Con falla pendiente MARCHA no arranca |
> | Observado | |
> | Evidencia | video + `Etapa` + `Falla_*` |
> | Conformidad | ☐ Conforme ☐ No conforme |
Registro separado:
- Seta pulsada ☐ · seis salidas desenergizadas ☐ · aviso HMI ☐ · aviso PLC (`PLC_Emergencia`) ☐ · desenclavada ☐ · acuse en el visor ☐ · RECONOCER (rearme) ☐ · marcha nueva ☐.

**Qué decir:** "La seta es NC: apaga motores y electroválvulas, avisa al robot y pasa a reposo. Al desenclavar no arranca sola; hay que retirar la caja si quedó a medio camino, reconocer y dar una marcha nueva."

Probar también la seta **cableada** de verdad y, con el docente, el cable cortado (por ser NC debe detener igual) (guía 02, A4.1).

Tiempo (oficial): inicio __:__ fin __:__

---

## 4. Sexto caso del informe: falla de comunicación (ficha completa)

La rúbrica de informe (D4) pide **6 casos**: negro, blanco, no seguro, cíclico, emergencia y **falla de comunicación**. Este sexto no se evalúa en la mesa pero debe estar documentado con esperado / observado / conformidad.

| Campo | Contenido |
|---|---|
| Objetivo | Demostrar que la pérdida de comunicación con el robot se detecta y detiene/impide el arranque con alarma (guía 02, C2.5) |
| Condición inicial | Mesa parada o con una caja en marcha; `RB_Listo` = 1; sin fallas activas; `Etapa` 0 o en curso |
| Acción | Con el docente: parar el servidor Ubuntu unos 5 s, o bajar `RB_Listo`. **Sin reiniciar la máquina** (lo hace el compañero de Ubuntu, de forma controlada) |
| Mirar en el PLC | `Falla_Enlace`, `DB_Alarmas.AlarmaComunicacion`, `HMI.Alarms` bit 9, `Etapa` (99 si estaba en marcha), `RB_Listo` |
| Mirar en el HMI | Mensaje 2 "ABB: falla de comunicación…"; rótulo FALLA (T2.13) |
| Esperado | Alarma 2 (bit 9); la mesa no arranca o se detiene; el HMI avisa; al volver el servidor se puede reconocer (con `RB_Listo` = 1) y exigir marcha nueva |
| Observado | |
| Evidencia | foto del visor, captura de `DB_Alarmas`, video |
| Conformidad | ☐ Conforme ☐ No conforme |
| Problemas y causa | |
| Solución | |

**Distinguir tres situaciones que parecen iguales:**

| Situación | `RB_Listo` | Alarma | Plazo | Cómo se provoca |
|---|---|---|---|---|
| **Pérdida de comunicación** (este sexto caso) | cae a 0 / conexión TCP caída | Mensaje 2 (bit 9), `Falla_Enlace` | detección por la señal de vida/estado de conexión | parar el servidor Ubuntu ~5 s (sin reiniciar la máquina) |
| **Robot conectado sin respuesta** | 1 | Mensaje 4 (bit 11), `Falla_Robot` | `T_Robot` (15 s) | no enviar resultado |
| **Sensor que no llega** | 1 | Mensaje 3 (bit 10), `Falla_Vigilancia` | `T_Vigilancia` (25 s) | impedir que la caja llegue (con el docente) |

Registro del caso 6: Esperado ______ · Observado ______ · Evidencia ______ · Conformidad ☐ Conforme ☐ No conforme.
## 5. Pruebas adicionales (para saber qué alarma esperamos en cada situación)

| Prueba | Situación | Alarma esperada | Variable | Cómo provocarla | Esperado | Observado | Conformidad |
|---|---|---|---|---|---|---|---|
| Robot **conectado que no responde** | Servidor en línea (`RB_Listo` = 1) pero no envía resultado | **Mensaje 4** "ABB: sin respuesta a la lectura…" (bit 11), a los `T_Robot` (15 s) — **no** la 2 | `Falla_Robot`, `AlarmaRobotSinRespuesta` | No enviar resultado (con Ubuntu) | Etapa 21 → 99 a los 15 s (T7.3) | | |
| **Vigilancia de sensor vencida** | La caja no llega a un sensor | **Mensaje 3** "Mesa: tiempo de vigilancia excedido…" (bit 10), a los `T_Vigilancia` (25 s) | `Falla_Vigilancia`, `AlarmaVigilancia` | Impedir la llegada de la caja (con docente) | Se detiene en etapa 99 (T7.4) | | |
| Dos resultados a la vez | Negro y blanco juntos | Ninguna alarma: se toma como no seguro (`Resultado` = 3) | `RB_ResNegro`, `RB_ResBlanco` | Con Ubuntu | Recircula | | |
| Falla de comunicación | ver sec. 4 | **Mensaje 2** (bit 9) | `Falla_Enlace` | ver sec. 4 | ver sec. 4 | | |

## 6. Ensayo general (dos veces antes de la defensa)

1. E1 a E5 seguidos, **cronometrados a 20 min**, usando la columna "Ensayo".
2. Anotar cada paso: Sí / Con ayuda / No.
3. Arreglar lo que falle **sin ajustar tiempos desde el HMI durante el ensayo final** (guardar el ajuste definitivo antes).
4. Grabar un ensayo completo: sirve de video para el informe (D3.5).
5. Confirmar que el proyecto archivado es el mismo que se ensayó (versión de T1.1).

Reparto sugerido: uno opera panel y mesa (lo decide el dado), otro vigila la seta, otro maneja el robot/Ubuntu, otro explica. Antes de cada caso di **qué va a pasar**.

| Ensayo | Fecha/hora | E1 | E2 | E3 | E4 | E5 | Duración total | Notas |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | |
| 2 | | | | | | | | |

## 7. Preguntas abiertas para el docente (no se resuelven en la mesa)

1. **Negra en cíclico — RESUELTA el 14-dic (docente, por mensaje):** en cíclico el robot **no retira ninguna caja** (ni negra ni blanca): da vueltas. Es lo que ya hace el programa (la negra sigue la ruta blanca y vuelve por CX). Si el modo se desactiva en medio de una lectura y la caja es negra, **el robot la recoge** (ver prueba adicional E4-X). Ver `03_PREGUNTA_AL_DOCENTE_NEGRA_CICLICO.md`. E4 oficial se sigue ensayando con caja blanca.
2. **Conteo — RESUELTA el 14-dic (9:20):** se cuenta **por lectura de caja**: aunque dé 5 vueltas en cíclico, cada lectura (blanca, negra o no segura) suma. Es lo que hace el programa: `CntBlancas` en la etapa 70 (cada vuelta, en ambos modos), `CntNegras` en la 30 (normal) o en la 21 (cíclico), `CntRecirc` en la 51 (cada recirculación). **Tiempos:** los define el grupo según pruebas (`T_Vigilancia` 25 s es válido).

Respuesta del docente: ______________________  Fecha: ______








---

> **Actualización 14-dic-2026:** en Ajustes los botones suben o bajan 250 ms o 500 ms; antes de cada caso, deja los tiempos en 2000 / 1000 / 4600 / 25000 / 15000 y comprueba que el panel los muestra al entrar (guía 07).




> **Actualización 15-dic-2026 (resultados declarados por el grupo en la mesa, con A1/A2 cargados).** Lo anotado aquí es lo que el grupo informó; **hora, valores y número de intento los registra el grupo** en las casillas de arriba, que siguen vacías.
> - **Ciclos:** blanca en normal, no segura (recirculación) y cíclico, correctos. Contadores bien; en cíclico la negra suma `CntNegras` y la blanca `CntBlancas` una vez **por vuelta** (coincide con el programa: `CntNegras` en la etapa 21, `CntBlancas` en la etapa 70, y una negra no suma blancas).
> - **LECT.:** conserva la última lectura hasta que entra otra.
> - **PARO del HMI (`HMI_ParoSim`):** detiene; Alarmas marca la emergencia correcta; RECONOCER funciona.
> - **Seta física (E5):** detiene; las seis salidas quedan en 0; Proceso muestra el texto EMERGENCIA. **E5 en medio del ciclo:** correcto. **E5-X (emergencia con una falla pendiente):** correcto.
> - **Vigilancia (E2-X, sin caja en la cinta 2):** pasa a etapa 99 y se queda ahí hasta RECONOCER; tras RECONOCER pasa a 0 y permite una marcha nueva, sin rearranque automático.
> - **Sensores, motores y válvulas** (ida y vuelta de CW, CZ y CX): correctos.
> - **No probado:** cable cortado de la seta; `T_Robot` (robot sin respuesta); pérdida de comunicación. El rojo de falla no se confirmó de forma explícita.
> - **Abierto:** al iniciar, `T_CZ` mostró 1000 y tras Restaurar 2400 (las guías dicen 1000): decidir el valor correcto y dejar igual el start value de `HMI.T_CZ_ms`, el `SetTag` de Restaurar y las guías.
