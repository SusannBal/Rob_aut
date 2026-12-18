# Objetivo de la visión y plan de entrenamiento (propuesta, 2026-12-03)

## Objetivo (una frase)
Las cámaras reemplazan la lectura de color del robot: entregan NEGRO / BLANCO / NO_SEGURO al PLC (por el puente PC), y el robot solo retira la caja negra en una pose fija. No hay guiado por visión del brazo.

## Por qué no hacer más
- El enunciado ya define el trabajo del robot: leer el color y retirar las cajas negras (resultado A); la blanca la retira el operador.
- La caja siempre se detiene en la misma posición (sensor P6 + temporizador), así que el brazo recoge en una pose fija: no hace falta localizar la caja ni calibrar cámara-robot (mano-ojo).
- El brazo hoy no está sincronizado y no hay pinza documentada: cuanto más dependa del robot, más riesgo.

## Alcance por fases
1. NÚCLEO (lo que se evalúa): clasificación negro/blanco/no seguro con 2 cámaras + puente PC-PLC + recirculación.
2. Retiro de la caja negra por el robot en pose fija (cuando el brazo esté sincronizado y haya pinza y destino definidos).
3. OPCIONAL: presencia/posición de la caja, conteo, detección de personas (solo aviso), video de evidencia.

## Cámaras
- Cenital: color y presencia (la banda es clara, ver ESTADO_Y_CONEXIONES.md).
- Frontal: segunda opinión, altura y orientación de la caja (de pie, inclinada, tapa), y confirma presencia.
- Fusión: si no coinciden o alguna falla -> NO_SEGURO (la caja recircula). Un NEGRO leído como BLANCO es el error caro; NO_SEGURO es el error barato.

## Entrenamiento: qué significa aquí
- Con solo negro y blanco, un umbral de brillo + comparación con la banda vacía puede bastar. Primero se arma ese método y se usa el conjunto de fotos para EVALUARLO y ajustar umbrales.
- Un modelo aprendido (por ejemplo un clasificador pequeño) solo si el método simple no llega a la meta con la luz real. Si se usa, se compara contra el método simple.

## Meta (a confirmar por el grupo)
- 0 casos de NEGRO <-> BLANCO invertidos en el conjunto de prueba.
- NO_SEGURO <= 10 % de las lecturas buenas (si no, la caja recircula demasiado).
- Tiempo de decisión < 1 s (T_Robot es 15 s).

## Conjunto de fotos
Clases: negra, blanca, vacia, dudosa (mano, sombra, caja inclinada, reflejo, caja a medio entrar).
Variaciones: luz (ventana/lámparas/atardecer), posición ±2 cm, giro ±15°, distintas cajas, banda sucia/limpia.
Cantidad inicial: 100 por clase y cámara; ambas cámaras disparadas a la vez (mismo instante).
División: entrenamiento/validación/prueba POR SESIÓN (no al azar por foto), para no engañarse con fotos casi idénticas.
Etiqueta en el nombre: <clase>_<cam>_<sesion>_<nn>.jpg. Anotar luz y hora en una hoja por sesión.

## Pendiente de definir
- ¿Hay pinza en el IRB 120? ¿A dónde deja el robot la caja negra?
- Confirmar CW para fijar ambas cámaras.
- Soportes fijos para las dos cámaras (no se mueven entre sesiones).

## Actualización (2026-12-03, tarde)
- Pinza: el grupo cree que hay una pinza NEUMÁTICA gobernada por el robot (se ven mangueras). No confirmada. Lectura RWS: el IRC5 tiene una placa de E/S DSQC 652 (DeviceNet, dirección 10, "d652") con DI0-DI15 y DO0-DO15, todas con nombres genéricos y valor 0. No hay una señal con nombre de pinza: hay que averiguar cuál DO va a la electroválvula (FlexPendant > Entrada/Salida, o seguir el cable).
- Destino de la caja negra: sin definir.
- Meta (0 invertidos, no seguro <= 10 %, < 1 s): propuesta, SIN CONFIRMAR por el grupo.
