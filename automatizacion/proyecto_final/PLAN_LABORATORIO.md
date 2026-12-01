# Plan de laboratorio · una página para llevar a la mesa

Imprímelo. Todo con el docente presente. Para continuidad, el tablero va **desenergizado**. Las pruebas con tensión y con el robot las autoriza y supervisa el docente. Lo que no puedas probar, déjalo «pendiente» y anota la duda.

## Antes de ir

- [ ] `registro_es.csv` impreso, o abierto en el celular con punto y coma como separador.
- [ ] Multímetro, celular para fotos y una caja metálica.
- [ ] Este plan y `tia/tabla_variables.csv`: lo que confirmes aquí se corrige en esa tabla.

## 1. Entradas (I0.0 a I0.7)

Por cada una: sigue el cable desde el dispositivo hasta su bornera y hasta el borne del PLC. Foto del rótulo y de la bornera.

| Entrada | Hipótesis | Qué confirmar | Reposo | Con caja o pulsada | Bornera | Foto |
| --- | --- | --- | --- | --- | --- | --- |
| I0.0 | P1 | ¿Qué sensor es y dónde está? Tecnología | | | | [ ] |
| I0.1 | P2 | idem | | | | [ ] |
| I0.2 | P3 | idem | | | | [ ] |
| I0.3 | P4 | idem | | | | [ ] |
| I0.4 | P5 (OMRON E3FB-TP11) | idem y sufijo del modelo | | | | [ ] |
| I0.5 | P6 (fotoeléctrico con reflector) | idem y reflector | | | | [ ] |
| I0.6 | emergencia NC (el informe dice verde/reset) | ¿Cuál pulsador es? ¿NC o NA? | | | | [ ] |
| I0.7 | marcha NA (el informe dice emergencia) | idem | | | | [ ] |

Con tensión y autorización: el LED de entrada del PLC debe cambiar al actuar cada uno. Anota el valor en reposo (0 o 1).

## 2. Salidas (Q0.0 a Q0.5)

Por cada una: relé, contactor o válvula, y qué mueve. Prueba funcional **solo con autorización**: forzar una salida a la vez, con las cintas libres y las manos fuera.

| Salida | Hipótesis | Qué confirmar | Relé / contactor / válvula | Sentido o transferencia observada | Foto |
| --- | --- | --- | --- | --- | --- |
| Q0.0 | MA (cinta 1, hacia el retiro) | ¿Cuál cinta mueve? ¿Hacia dónde? | | | [ ] |
| Q0.1 | MB (cinta 2, hacia el robot) | idem | | | [ ] |
| Q0.2 | MC (cinta 3, hacia CZ) | idem | | | [ ] |
| Q0.3 | CW (cinta 2 a 3, junto al robot) | **La foto rotula Q0.3 en el extremo izquierdo.** ¿Empuja junto al robot o junto al retiro? | | | [ ] |
| Q0.4 | CZ (cinta 3 a 2) | ¿Es el cilindro central en pórtico? | | | [ ] |
| Q0.5 | CX (cinta 1 a 2, junto al retiro) | **La foto rotula Q0.5 junto al robot.** Probable cruce con Q0.3 | | | [ ] |

Para cada cilindro anota también: tipo de válvula (monoestable o biestable), cuántas bobinas, cómo retorna y si hay finales de carrera conectados al PLC (el enunciado dice que no).

## 3. Tiempos (con una caja real, en modo manual o con la secuencia)

- [ ] `T_Lectura`: desde que la caja pasa P6 hasta quedar frente a CW. Valor: ____ s
- [ ] `T_CZ`: desde P3 hasta quedar frente a CZ. Valor: ____ s
- [ ] `T_Fin`: desde P1 hasta quedar junto a MA. Valor: ____ s
- [ ] Duración del empuje de CW, CZ y CX. Valores: ____ / ____ / ____ s

## 4. Preguntas para el docente

- [ ] ¿Qué hace el PLC con una caja **negra en modo cíclico**? (el enunciado no lo dice; en el código asumí que sigue la ruta blanca y no espera el retiro)
- [ ] ¿Cómo se reinicia el intercambio con el ABB tras una emergencia o una pérdida de enlace?
- [ ] ¿Cómo lee el color el ABB (sensor o cámara) y con qué retira las cajas negras? ¿Adónde las deja?
- [ ] ¿El IRC5 de la mesa tiene PROFINET Device? ¿Cuál puerto y qué archivo GSDML?
- [ ] ¿El HMI de la entrega es el panel KTP400 real o WinCC en simulación?
- [ ] ¿Qué corte de seguridad cableado exige la emergencia?
- [ ] ¿Fecha de la demostración y de entrega del informe?

## 5. Al volver

- [ ] Corregir `tia/tabla_variables.csv` con lo confirmado (cambia «Hipótesis» a «Verificado»).
- [ ] Completar `registro_es.csv` y pasar las fotos con nombre claro, por ejemplo `I0.4_bornera.jpg`.
- [ ] Si Q0.3 y Q0.5 estaban cruzados, intercambia las direcciones de `CW` y `CX` en la tabla de etiquetas. No hace falta tocar el programa.
