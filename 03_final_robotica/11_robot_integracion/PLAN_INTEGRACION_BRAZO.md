# Integración del brazo ABB IRB 120: retirar la caja negra (propuesta, 2026-12-11)

Alcance confirmado por el grupo: el brazo levanta la caja negra; 2 cámaras dan la visión; el robot se maneja por RWS (conexión que ya funciona desde la laptop).

## Arquitectura
```
 cámaras (2) --> clasificador (negro/blanco/no seguro) --+
                                                          v
 PLC S7-1200 <== TCP 192.168.125.30 -> :50:2000 ==> servidor_pc.py (Robot)
                                                          | solo si ResNegro y NO cíclico
                                                          v
                                   robot_integracion.RobotRWS --RWS (HTTP, 192.168.125.1)--> IRC5
                                   (secuencia de poses; VEVAS_RWS.mod en el controlador)
```
- El servidor ya tiene el hueco: `Robot(actuador=...)`. Sin actuador hace el retiro simulado de siempre.
- `--robot sim` (hoy) | `--robot rws-dry` (ensayo en seco: imprime lo que haría, no mueve) | `--robot rws-real` (BLOQUEADO a propósito hasta pasar las puertas).
- Fallo seguro: si el robot falla, el enlace se pierde o hay emergencia durante el retiro, el servidor baja `RB_Listo` y `RB_FueraDeZona` (no se sabe dónde está el brazo), no avisa `RetiroCompleto`, y solo un `rearmar` explícito (`resultado rearmar`) lo libera. Reconectar NO lo libera.

## Hallazgos al leer el repo de Flor (cambian el plan)
1. **El servidor RAPID VEVAS_RWS.mod NO maneja la pinza.** Solo hace `MoveAbsJ` de objetivos articulares; el cliente RWS solo puede escribir `vvPcTarget`, `vvPcSeq`, `vvPcFin` y `vvPcZona`. Abrir y cerrar la pinza necesita otra vía (ver decisión D2).
2. **Va despacio a propósito:** cada junta se limita al 5 % de la ficha (C02): 12,5 °/s en J1 a J3. Un tramo de 45° en J1 tarda como mínimo 9 s. Con poses de ejemplo (10 pasos, tramos de 20 a 40°), **un retiro completo dura ~31 s como mínimo** según la fórmula del RAPID; con poses reales y tramos más largos puede pasar de 1 minuto.
3. **Exige a una persona en el FlexPendant:** al arrancar `VevasServidor` pregunta "Aceptar objetivos enviados por la PC?" y hay que pulsar "Iniciar" antes de 30 s. Modo AUTO o manual reducido.
4. **Cada orden mueve como máximo 45° por junta**; tramos mayores necesitan poses intermedias.
5. **El módulo VEVAS no está cargado hoy** en el controlador (hay otros: IMT342_Automatico, LabJointRws, ROS_BRIDGE...).
6. **Ejes sin sincronizar** (1, 3, 5 y 6 el 2026-12-11) y juntas ilegibles por RWS (HTTP 400).

## Puertas (en orden; no se pasa a la siguiente sin cerrar la anterior)
| Puerta | Qué | Quién | Criterio de cierre |
|---|---|---|---|
| R0 | Leer el robot por RWS | Ubuntu | HECHO (solo lectura) |
| R1 | Sincronizar los ejes (04_robot_abb/actualizar_cuentarrevoluciones.md) | Grupo + docente, FlexPendant | `conectar_robot.py` lee las juntas sin HTTP 400 |
| R2 | Cargar `VEVAS_RWS.mod` y arrancar `VevasServidor` | Grupo + docente | `modulo_vevas: True`, `vvRbActivo = 1` |
| R3 | Un movimiento mínimo (p. ej. 3° en J1) con el brazo libre, 5 %, manual reducido | Grupo + docente | llega (`vvRbCodigo = 2`) y vuelve |
| R4 | Definir la pinza y enseñar las poses (poses_plantilla.json -> poses_robot.json) | Grupo | `validar_poses` sin problemas; ensayo en seco OK |
| R5 | Retiro real de UNA caja, mano en la seta | Grupo + docente | retiro completo sin rechazos; `RetiroCompleto` llega al PLC |
| R6 | Integración con la visión (2 cámaras) y ciclos repetidos | Grupo | criterios de la sección "Aceptación" |

## Decisiones pendientes (de ustedes y del docente)
- **D1 · Destino de la caja negra:** RESUELTO en lo conceptual (2026-12-11): una caja fuera de la cinta, con una trayectoria guardada (poses `sobre_destino` y `soltar`). Falta enseñarlas y medir la caja de destino.
- **D2 · Pinza:** es NEUMÁTICA, paralela de 2 dedos (fotos en 01_documentacion/fotos_pinza). Falta: tipo de válvula (monoestable 1 señal / biestable 2 señales), qué salida DO de la placa DSQC 652 la maneja y cómo se acciona. Ya existe `PinzaRWS` (POST action=set, en seco por defecto, sin probar con el robot). Opciones: (a) añadir al RAPID una `PERS` de pinza que haga `SetDO` (hay que modificar y cargar el módulo y ampliar la lista de escritura del cliente), (b) poner la salida por RWS de IO (acción de escritura, a validar con el docente), (c) otra. Sin esto, `rws-real` seguirá bloqueado.
- **D3 · Tiempos del PLC para el retiro:** el retiro real tarda ~30 s como mínimo (probablemente más) y `T_Robot` es 15 s, la vigilancia 25 s. ¿Qué espera el PLC después de `ResNegro` mientras el brazo retira? Hay que ampliar ese tiempo (cambio en el programa del PLC) o aceptar la falla.
- **D4 · Programa RAPID a usar:** VEVAS_RWS (PC-driven) u otro ya cargado. Lo elige el grupo con el docente.
- **D5 · Zona del brazo:** qué objetos hay alrededor (cintas, cámaras, soportes) para la revisión de colisiones del repo (config.json `entorno`).
- **D6 · Agarre:** qué caras se agarran (las que no tienen la faja de aluminio), fuerza y apertura de la pinza, altura de la caja.

## Seguridad (no negociables)
- Docente presente, zona del brazo libre, una persona con la mano en la seta en R3 y R5.
- Velocidad C02 al 5 % y archivo GO del día (repo de Flor); no se cambia ese límite sin el docente.
- El brazo no se mueve con ejes sin sincronizar ni desde un script sin pasar R1 y R2.
- La cámara de personas es un aviso, no sustituye la emergencia cableada.

## Visión en la integración
- `Robot.clasificar` es la función que hoy devuelve un resultado simulado: ahí se conecta el clasificador de las 2 cámaras (05_vision). Ante la duda: NO_SEGURO.
- Fusión de las dos cámaras: si discrepan, NO_SEGURO (recircula).

## Aceptación (R6)
- 10 cajas negras seguidas retiradas sin intervención y sin fallas no explicadas.
- Ninguna negra clasificada como blanca en el conjunto de prueba.
- Tiempo del retiro dentro del tiempo permitido por el PLC.

## Archivos
- `robot_integracion.py`: validación de poses, estimación de tiempo, `RetiroSimulado`, `RobotRWS` (en seco por defecto).
- `poses_plantilla.json`: poses y secuencia por enseñar.
- `test_robot.py` (11 pruebas) y, en 10_puente_tcp, `test_puente.py` (16 pruebas con la integración del actuador).
- Estado: probado en simulación y ensayo en seco. NO probado con el brazo real.

## Actualización 2026-12-11: de dónde sale el aire y quién manda la válvula (decisión del grupo)
- Se usará una válvula de la isla del tablero que el PLC NO controla; de ahí sale una manguera al brazo. El IRB 120/IRC5 no traen compresor ni válvula propios (verificar en el manual).
- La señal de apertura/cierre saldrá de una salida digital de la placa DSQC 652 del IRC5 (DO0-DO15). Hay que CABLEARLA hasta la bobina de esa válvula: trabajo eléctrico en el tablero, solo con el docente.
- Recomendación de diseño (a validar con el docente): DO del robot -> relé de interfaz -> contacto -> bobina de la válvula, con los 24 V del tablero, para no cargar la salida del robot ni mezclar fuentes. Comprobar si la bobina tiene diodo/LED de protección.
- Decisión de software: las órdenes de abrir/cerrar las da nuestro servidor (PC) y las ejecuta el robot con su DO (PinzaRWS por RWS, o una rutina en RAPID). El robot no decide solo.
- Consecuencias a revisar: (1) si se corta el aire de la mesa (como pide el enunciado antes de intervenir cilindros), la pinza también pierde aire; (2) válvula monoestable: la pinza se abre sola si se pierde la señal; biestable: conserva el estado; (3) holgura de las mangueras para todo el recorrido del brazo; (4) una pinza de doble efecto necesita DOS mangueras (cerrar y abrir).

## Fotos del aire (2026-12-11) y lectura provisional
Fotos en 01_documentacion/fotos_aire/. Lo que se ve (sin confirmar):
- Pinza: UNA sola manguera en el racor marcado "S"; el puerto marcado "O" lleva un tornillo. Indicio de pinza de simple efecto (aire en S = cerrar, resorte = abrir), a confirmar con una prueba a baja presión.
- Antebrazo: dos racores de aire; de uno sale la manguera a la pinza y del otro otra manguera que rodea el brazo hacia la base.
- Base del robot: panel con puertos rotulados "Air 1, Air 2..." (según se lee en la foto); al menos dos con racor azul.
- Isla de válvulas del tablero (marca MICRO): bobinas arriba, etiquetas de cinta con "Q..." en algunas; las etiquetas de las válvulas no se leen en la foto.
Pendiente de confirmar: tipo de la válvula libre, correspondencia Air 1 base <-> racor del antebrazo, diámetro de las mangueras (la isla parece de mayor diámetro que las del brazo) y presión máxima admitida.

## Válvula de la isla (foto de la etiqueta, 2026-12-11) — lectura provisional
- Marca MICRO, referencia que se lee como 0 262 002 511. Símbolo de válvula 5/2 con salidas 4 y 2, entrada 1 y escapes 5 y 3. Presión de trabajo 2,5 a 8 bar. Una bobina por válvula (un conector negro arriba de cada una) y resorte: monoestable. SIN CONFIRMAR el símbolo exacto ni la tensión de la bobina (no se ve).
- Mínimo 2,5 bar para conmutar; el brazo admite menos que 8 bar (verificar en el manual, ~5 bar): poner un regulador en la línea al robot.
- Propuesta: salida 4 -> manguera -> Air 1 de la base -> racor del antebrazo -> puerto S de la pinza. Salida 2 tapada. Escapes 3 y 5 libres. Bobina energizada = pinza cierra; sin señal = abre (el resorte). `valvula: "mono"`, `senal_cerrar: DOx`.
- Malentendido a aclarar: el robot NO trae válvula propia. Con aire "constante" directo a la pinza, esta quedaría cerrada siempre. La válvula libre de la isla es la que conmuta, mandada por una salida del robot (con relé).

## 2026-12-11: prueba manual de la pinza (reportada por el grupo)
Con el accionamiento manual de la válvula y 4 bar de presión, la pinza abre y agarra la caja y no la suelta. Válvula MICRO 5/2 monoestable (una bobina): energizada = cierra, sin señal = abre. A confirmar: tiempos de cierre/apertura, ancho de la caja y apertura de los dedos, y que 4 bar esté dentro de lo que admite la línea de aire del brazo (el manual del IRB 120 indica un máximo; verificar). Pendiente: cablear una salida DO a la bobina (con relé) y decir cuál.

## Regla de trayectoria segura (grupo, 2026-12-11) y hallazgo de alcance
Regla: SUBIR recto primero -> VIAJAR a altura constante y solo entonces acomodar/girar -> BAJAR recto al final; igual al soltar. Implementada en `trayectoria_segura.py` (--proponer / --analizar), con FK/IK del repo; comprueba bajada/subida recta (deriva horizontal <= 15 mm), viaje sin hundirse, y que lo último antes de agarre/soltar sea bajar desde su pose "sobre_*".
- Los tramos con saltos > 45° por junta ya no son error: `pasos_expandidos()` los parte solos en pasos de <= 40° (el RAPID acepta hasta 45).
- HALLAZGO: la pose `agarre` (brida X=482, Y=106, Z=510 mm) está cerca del límite de alcance. Con la pinza apuntando hacia abajo (misma orientación) solo se puede subir ~40 mm en vertical; a +60 mm no hay solución. Propuesta calculada (NO enseñada): sobre_lectura [12.39, 47.45, -62.47, 0.30, 88.32, 19.42] y sobre_destino [35.85, 19.34, -19.58, 0.24, 67.80, -2.45], ambas a Z = 549 mm. Hay que comprobarlas moviendo el brazo antes de enseñarlas.
- Opciones si 40 mm no alcanza (altura de la caja, guías de la cinta): inclinar la muñeca en el agarre, acercar la posición de recogida al robot, o aceptar subida + retroceso.
