# Mapa de E/S verificado contra el informe de visita y el enunciado

> ## RESULTADO EN LABORATORIO (11-dic-2026, con el docente): ESTE BLOQUE MANDA SOBRE EL RESTO DEL ARCHIVO
> Todo lo de abajo son hipótesis previas a la prueba. Lo medido en la mesa real es:
>
> | Dirección | Etiqueta en TIA | Resultado |
> | --- | --- | --- |
> | %I0.0 a %I0.5 | `I1_P1` a `I6_P6` | Los 6 sensores marcan donde corresponde |
> | %I0.6 | `I7_Marcha` | Pulsador verde = **Marcha** |
> | %I0.7 | `I8_Emergencia` | **Seta NC** (1 = sana, 0 = pulsada). Emergencia y rearme probados con el PLC real |
> | %Q0.0 | `Q1_MA` | Motor cinta 1 |
> | %Q0.1 | `Q3_MC` | Motor cinta 3 (**antes se creía MB**) |
> | %Q0.2 | `Q2_MB` | Motor cinta 2 (**antes se creía MC**) |
> | %Q0.3 | `Q4_CX` | Cilindro CX |
> | %Q0.4 | `Q5_CZ` | Cilindro CZ |
> | %Q0.5 | `Q6_CW` | Cilindro CW |
>
> Las filas de `Q0.x` de este archivo y los nombres `Q4_CW`, `Q6_CX`, `I7_Emergencia_NC`, `I8_Marcha` quedaron viejos. La fuente vigente es `tabla_variables.csv`.
>
> Comportamiento observado de Marcha: la primera pulsación arranca el ciclo, las siguientes se ignoran mientras dura el ciclo, y solo la seta lo detiene. Tras la emergencia (Etapa 98) hace falta rearmar (seta sana + flanco de `HMI_Reconocer`) antes de que Marcha funcione otra vez.
> Fallas mecánicas anotadas: la cinta 3 vibra y la cinta 2 da saltos (avisar al docente).

Fuentes y alcance:

- **Informe real con fotos**: `automatizacion/visita_indaen/Informe_02/01_Informe/VEVAS_INDAEN_Informe_LaTeX.pdf` (Rev. 03, 49 págs). Las páginas citadas abajo son las del **contador del visor PDF** (la numeración impresa va una menos).
- `docss/automatizacion/Laboratorio Visita Tecnica INDAEN.pdf` es la **guía de la visita** (tablas en blanco, una sola figura: el plano). No contiene datos medidos ni fotos de E/S; solo sirve de contraste (p. 5: "según la guía, I0.0-I0.5 sensores, I0.6 emergencia, I0.7 marcha, pero no se sabe qué sensor va en cada dirección").
- Enunciado `Proyecto_Final_Clasificacion_Cajas.pdf` §8 (p. 10-11): da I0.0-I0.5 = sensores, I0.6 = emergencia NC, I0.7 = marcha NA "según la guía", y declara que la correspondencia **no está confirmada**. Las tablas de salidas están en blanco.
- **Nada fue medido** (el informe marca reposo/acción "No medido", bornera "Por trazar", relé "Por trazar", p. 7-8). "Confirmado por informe" significa "consta en el apunte o foto de campo", no "ensayado". Todo debe cerrarse con la prueba funcional del docente.

Leyenda de confianza: **Confirmado por informe** · **Hipótesis** · **Contradicción** (informe vs enunciado, o informe consigo mismo).

## Entradas

Evidencia principal: croquis manuscrito F-030 (Fig. 45, p. 38 y Fig. 2, p. 7). Muestra la fila superior `M1 [] I0 I1 | I2 M3` y la inferior `M2 ... I3 | I4 I5 []`, con la línea vertical de CZ en medio. Eso coincide con el plano del enunciado (fila superior MA, P1, P2, CZ, P3, MC; fila inferior MB, P4, CZ, P5, P6). De ahí P1..P6 = I0.0..I0.5. Es deducción geométrica mía; el informe dice solo "tramo superior/inferior, posición n" y no nombra los P.

| Dir. | Dispositivo | Tipo | NC/NA | Evidencia | Confianza |
|---|---|---|---|---|---|
| I0.0 | I1_P1 (cinta 1, lado MA/CX) | Sensor "metal inductivo" (apunte) | NA, PNP (enunciado p. 4, no medido) | Cuadro 4 p. 7; croquis p. 7 y 38 | Confirmado por informe (croquis, sin medir) |
| I0.1 | I2_P2 (cinta 1, junto a CZ) | Inductivo (apunte) | NA, PNP | idem | Confirmado por informe (croquis, sin medir) |
| I0.2 | I3_P3 (cinta 3, junto a CZ) | Inductivo (apunte) | NA, PNP | idem | Confirmado por informe (croquis, sin medir) |
| I0.3 | I4_P4 (cinta 2, antes de CZ) | Inductivo (apunte, escrito "3 sensor metal inductivo") | NA, PNP | idem | Confirmado por informe (croquis, sin medir) |
| I0.4 | I5_P5 (cinta 2, después de CZ) | OMRON E3FB-TP11 fotoeléctrico, sufijo pendiente (F-029, Fig. 44, p. 38) | NA, PNP ("TP" = PNP, por catálogo) | En el croquis la línea I4 estaba en blanco y "I4" se añadió después (p. 7 y 38); el informe pide "confirmar P1-P6" | **Hipótesis**: la foto prueba el modelo del sensor, no que sea I0.4 |
| I0.5 | I6_P6 (cinta 2, posición de lectura) | Fotoeléctrico reflectivo con placa (apunte "reflectivo-con placa") | NA, PNP; con reflector el LED/salida puede estar invertido, comprobar en reposo | Croquis p. 38; Cuadro 4 p. 7; el plano G-03 lo dibujaba como reserva y el informe lo corrige (anexo G, ver "no reserva") | Confirmado por informe (croquis, sin medir) |
| I0.6 | Ver contradicción abajo | Pulsador | Por definir | Croquis p. 38: "I6 -> reseteador verde"; Cuadro 4 p. 7: "Pulsador verde / reset"; Cuadro 6 p. 9 | **Contradicción** informe vs enunciado |
| I0.7 | Ver contradicción abajo | Pulsador | Por definir | Croquis p. 38: "I7 -> botón de emergencia"; Cuadro 4 p. 7: "Parada de emergencia" | **Contradicción** informe vs enunciado |

### I0.6 / I0.7: emergencia vs marcha/reset (no se puede cerrar con documentos)

- Informe (observación de campo, manuscrita, cuatro apariciones coherentes entre sí): I0.6 = pulsador verde, anotado como **reset** y explícitamente "no como marcha confirmada"; I0.7 = botón de emergencia. El propio informe marca "Verificar contacto NC y corte físico" y "Crítico: verificar antes de energizar" (Cuadro 6 p. 9; tabla de seguridad p. 15).
- Enunciado/guía: I0.6 = emergencia NC (1 = sana), I0.7 = marcha NA, y el enunciado §8 admite que es "según la guía" y sin confirmar.
- **Qué creer**: para saber *qué botón está en qué borne*, creer al informe (es lo único observado en la mesa; la guía es documentación genérica y la propia guía dice que no se sabe). Para saber *qué función cumple el verde* (marcha o rearme), creer al enunciado (el pulsador verde NA es la marcha, p. 4 y 5), porque el informe solo dice "reset" por rótulo y no ensayó. Cuenta como hipótesis de trabajo: **I0.6 = verde (NA), I0.7 = emergencia (NC)**, pero no programar como definitivo.
- **Qué verificar en el laboratorio** (solo lectura, tabla de observación en línea, con el docente): con ambos pulsadores sin accionar, la entrada que lee **1** es la seta NC; la que lee **0** es el verde NA. Luego accionar cada uno y confirmar que la seta pasa 1 a 0 y el verde 0 a 1. Si la seta resulta estar en I0.7, intercambiar solo las direcciones de `I7_Emergencia_NC` e `I8_Marcha` en la tabla de etiquetas (el programa usa símbolos). Además confirmar que la seta corta físicamente la potencia o aclarar con el docente (enunciado §7.1 p. 9).
- Riesgo si se programa sin verificar: con el mapa del enunciado y el cableado del informe, el "OK de emergencia" lo daría el pulsador verde y pulsar la seta no detendría nada. No energizar con la lógica hasta cerrar esto.

## Salidas

Evidencia: tabla de salidas (Cuadro 5, p. 8), fotos rotuladas F-034 (Fig. 3 p. 8 y Fig. 49 p. 40), F-031 (Fig. 4 p. 9 y Fig. 46 p. 39). El informe aclara que los nombres MA, MB, MC, CW, CZ y CX se adoptaron "exclusivamente como hipótesis" en orden consecutivo, y que no hay continuidad, giro ni retorno probados.

Orientación de las fotos: el robot ABB aparece al extremo derecho, los motores al izquierdo. En el plano del enunciado el robot y CW están en el extremo B (derecha, junto a MC) y MA, MB y CX en el extremo A (izquierda).

| Dir. | Actuador según la tabla del informe (hipótesis consecutiva) | Lo que dice la foto rotulada | Confianza |
|---|---|---|---|
| Q0.0 | Q1_MA (cinta 1) | Rótulo "Q0.0" en el extremo derecho, junto al robot (Fig. 49 p. 40). Ahí está MC, no MA. | **Contradicción** (informe vs informe). Probable MC |
| Q0.1 | Q2_MB (cinta 2) | Rótulo grande en el motor delantero izquierdo (Fig. 49) | Hipótesis (consistente con MB; no se ve cuál cinta es la delantera) |
| Q0.2 | Q3_MC (cinta 3) | Rótulo en el motor trasero izquierdo (Fig. 49). Ahí está el extremo A (MA, MB), no MC. | **Contradicción**. Probable MA |
| Q0.3 | Q4_CW (cinta 2 a 3, junto al robot) | Rótulo a la izquierda, lejos del robot (Fig. 4 p. 9). Ahí está CX, no CW. | **Contradicción**. Probable CX |
| Q0.4 | Q5_CZ (cinta 3 a 2, centro) | Rótulo en el cilindro central, el pórtico (Fig. 4) | Confirmado por informe (único cilindro central; sin ensayo) |
| Q0.5 | Q6_CX (cinta 1 a 2, extremo A) | Rótulo junto al robot (Fig. 4). Ahí está CW, no CX. | **Contradicción**. Probable CW |

El enunciado **no asigna** direcciones a las salidas (§8.2 p. 10 en blanco), así que no hay contradicción literal informe vs enunciado en las direcciones; la contradicción es entre los nombres propuestos por el informe y las posiciones que el propio informe rotula, contrastadas con el plano del enunciado (CW junto al robot, CX en el extremo opuesto, §2.1-2.2 p. 4).

### Q0.3 / Q0.5 (CW vs CX)

- Por posición rotulada, el mapa coherente con el plano es **Q0.3 = CX** (izquierda, junto a MA), **Q0.4 = CZ**, **Q0.5 = CW** (junto al robot). El orden consecutivo CW-CZ-CX del informe sería lo contrario.
- Debilidad de la evidencia: en la foto original (F-031, Fig. 46) el rótulo junto al robot decía **Q0.3** (repetido) y se "corrigió a Q0.5 por indicación del equipo" en el texto (p. 8); es decir, la posición del extremo derecho no está fotografiada con el rótulo correcto, solo declarada. Tampoco hay relé, mangueras ni ensayo.
- Veredicto: **no se cambia la dirección todavía**. Es una hipótesis fuerte de intercambio, no un hecho. Un error aquí hace empujar a CW o CX en el momento equivocado (el informe lo advierte, p. 8), así que se deja la tabla como está y la prueba decide.
- **Verificar en el laboratorio** (solo con el docente, mesa despejada, aire autorizado): forzar un Q a la vez 1-2 s desde la tabla de forzado y mirar qué cilindro se mueve. Si Q0.3 mueve el de la izquierda y Q0.5 el del robot, intercambiar las direcciones de `Q4_CW` y `Q6_CX` en la tabla de etiquetas y regenerar `tags_import_TIA.xlsx`.

### Q0.0 / Q0.2 (aviso adicional, no pedido pero relacionado)

La misma foto de motores sugiere el orden invertido: Q0.0 = MC (derecha), Q0.2 = MA (trasero izquierdo). Es el mismo patrón que los cilindros (los rótulos van de derecha a izquierda en las fotos), lo que hace verosímil un cableado en orden inverso. Probarlo con la misma tabla de forzado: observar qué motor gira y en qué sentido (el requerido: MA hacia el retiro, MB hacia el robot, MC hacia CZ, Cuadro 5 p. 8). Si se confirma, `Q1_MA` y `Q3_MC` también se intercambian en la tabla (solo cambian las direcciones; los nombres numerados siguen la tabla).

## Resumen

| Estado | Elementos |
|---|---|
| Confirmado por informe (croquis o foto, sin medir) | I0.0, I0.1, I0.2, I0.3, I0.5 = `I1_P1`, `I2_P2`, `I3_P3`, `I4_P4`, `I6_P6`; Q0.4 = `Q5_CZ` |
| Hipótesis | I0.4 = `I5_P5` (OMRON); Q0.1 = `Q2_MB` |
| Contradicción | I0.6 / I0.7 (verde-reset vs emergencia); Q0.3 / Q0.5 (`Q4_CW` vs `Q6_CX`); Q0.0 / Q0.2 (`Q1_MA` vs `Q3_MC`) |
| Nunca medido | Estados en reposo y acción, borneras, relés, continuidad, giro, número de bobinas y retorno de las válvulas |

Las direcciones `%I`/`%Q` de este mapa no cambiaron: solo cambiaron los nombres de las etiquetas. Convención de nombres actual (la de Susann): entradas `I<n>_...` (n = bit + 1: `I1_P1` = %I0.0 … `I7_Emergencia_NC` = %I0.6, `I8_Marcha` = %I0.7), salidas `Q<n>_...` (`Q1_MA` = %Q0.0 … `Q6_CX` = %Q0.5). La lógica usa solo las imágenes `M_*` (`%M100.x` entradas, `%M200.x` mandos); las físicas aparecen solo en `FC_Entradas`/`FC_Salidas`. Las etiquetas se importan con `tags_import_TIA.xlsx`.
