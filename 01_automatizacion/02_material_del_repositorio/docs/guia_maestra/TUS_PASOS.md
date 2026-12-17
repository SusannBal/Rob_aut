# Tus pasos · lo que tienes que hacer tú, en orden

> **Qué cambió el 4-dic (Actualizado 4-dic).** (1) La comunicación PLC–robot **no es PROFINET**: el robot lo controla una PC Ubuntu con ROS (nodo Python) y el PLC habla con ella por Ethernet con el protocolo que elija el grupo (p. ej. TSEND_C). (2) Red por cable: PC Ubuntu/robot 192.168.125.1, PLC 192.168.125.30, HMI 192.168.125.67. (3) Equipo fijo: CPU 1212C AC/DC/Relé firmware V4.6, HMI KTP400 Basic v17.0.0.0, TIA Portal V20 parchado. (4) La rúbrica pide Ladder, bloques separados, sin direcciones absolutas en la lógica y señales PLC_/RB_ en un DB propio. (5) La rúbrica oficial es A-F (40 pts de revisión previa + 60 de defensa). **Entrega: 15 de diciembre, 23:59, al LMS.** La fecha de la defensa no se dijo en clase: confirmarla con el docente.

Lo que se podía adelantar sin la mesa ya está hecho (borradores). Tú haces lo que exige TIA Portal, el laboratorio y el docente. Marca cada casilla al terminar. Si un paso falla, no sigas: anota qué pasó y pregunta.

## Qué ya está hecho (a revisar, no a empezar de cero)

| Entregable | Archivo | Qué revisar tú |
| --- | --- | --- |
| GRAFCET | [grafcet/](../../automatizacion/proyecto_final/grafcet/README.md) | Que coincida con tu croquis de papel y con lo que entendiste del enunciado. |
| Tabla de variables | [tia/tabla_variables.csv](../../automatizacion/proyecto_final/tia/tabla_variables.csv) | Las direcciones son **hipótesis**. Las filas «Discrepancia» se resuelven en el laboratorio. |
| Programa del PLC | [tia/](../../automatizacion/proyecto_final/tia/README.md) | **Nadie lo compiló.** Puede tener errores de sintaxis. Léelo contra el GRAFCET. |
| ABB simulado | [tia/FB_ABB_Sim.scl](../../automatizacion/proyecto_final/tia/FB_ABB_Sim.scl) | Solo sirve para ensayar sin robot. |
| Maqueta del HMI | [hmi/](../../automatizacion/proyecto_final/hmi/README.md) | Que tenga todo lo que pide el enunciado (págs. 8 y 9). |
| Plan de laboratorio | [PLAN_LABORATORIO.md](../../automatizacion/proyecto_final/PLAN_LABORATORIO.md) | Imprímelo y llévalo a la mesa. |

## Parte A · En casa, hoy

- [ ] **A1. Lee el GRAFCET** ([grafcet.svg](../../automatizacion/proyecto_final/grafcet/grafcet.svg)) con el enunciado abierto (págs. 5 a 8). Comprueba una por una las tres ramas: negra, no seguro y blanca. Anota lo que no cuadre.
- [ ] **A2. Pasa tu croquis de papel** a limpio y compáralo con el GRAFCET. El informe necesita el tuyo.
- [ ] **A3. Abre TIA Portal** y crea el proyecto con el S7-1200 CPU 1212C AC/DC/Relé. Sigue los pasos 1 a 4 de [tia/README.md](../../automatizacion/proyecto_final/tia/README.md).
- [ ] **A4. Importa los bloques** y compila. Anota cada error y cómo lo corregiste. Ese registro sirve para la sección «problemas y soluciones» del informe.
- [ ] **A5. Arma el OB1** con el llamado del README y descarga a PLCSIM.
- [ ] **A6. Haz el primer ensayo** (10 pasos del README: no seguro y luego blanco). Guarda las capturas de la tabla de observación en los pasos 3, 7 y 10.

**Listo cuando:** la misma caja genera dos solicitudes, pasa por CZ y termina junto a MA, con `CntRecirc` = 1 y `CntBlancas` = 1.

## Parte B · Más casos en simulación

- [ ] **B1.** Negro en modo normal.
- [ ] **B2.** Modo cíclico con una caja blanca.
- [ ] **B3.** Emergencia y rearme.
- [ ] **B4.** Sin respuesta del robot y pérdida de enlace.
- [ ] **B5.** Pasa cada resultado a su fila `-SIM` de [protocolo_pruebas.csv](../../automatizacion/proyecto_final/protocolo_pruebas.csv): lo observado, conformidad, fecha y archivo de evidencia.

## Parte C · HMI

- [ ] **C1.** Lee los Pasos 4 a 6 de `TIA_PORTAL\HMI\guias\00_GENERAL\GUIA_GENERAL_PLC_HMI_DESDE_CERO.md`.
- [ ] **C2.** Agrega la HMI (si el docente dijo WinCC en simulación, así; si es el KTP400 real, pregúntale qué funciones admite).
- [ ] **C3.** Dibuja el sinóptico copiando [la maqueta](../../automatizacion/proyecto_final/hmi/sinoptico_maqueta.svg). Usa `Ej01_Transporte_cajas` como ejemplo resuelto.
- [ ] **C4.** Botones, animaciones, contadores, ajustes de tiempos y alarmas, según [hmi/README.md](../../automatizacion/proyecto_final/hmi/README.md).

## Parte D · En el laboratorio, con el docente

- [ ] **D1.** Lleva [PLAN_LABORATORIO.md](../../automatizacion/proyecto_final/PLAN_LABORATORIO.md) impreso. Haz las preguntas de la sección 4.
- [ ] **D2.** Verifica las 8 entradas y las 6 salidas. Foto de cada una.
- [ ] **D3.** Vuelve y corrige [tabla_variables.csv](../../automatizacion/proyecto_final/tia/tabla_variables.csv). Si Q0.3 y Q0.5 estaban cruzados, intercambia las direcciones de `CW` y `CX`.
- [ ] **D4.** Ajusta los tiempos en la mesa y repite los casos con la tabla corregida (filas `-MESA`).

## Parte E · Unión con Robótica

- [ ] **E1.** Acuerden juntos la tabla de las 10 señales ([guía de unión](03_guia_union.md), hito H1).
- [ ] **E2.** Quita el ABB simulado del OB1 y conecta las señales por Ethernet con la PC Ubuntu/ROS (Actualizado 4-dic; ya no periferia PROFINET).
- [ ] **E3.** Prueba del enlace con el docente (hitos H4 y H5).

## Parte F · Entrega

- [ ] Informe PDF, video y demás entregables, según la tabla de [guia_01_requisitos.md](../../automatizacion/proyecto_final/guia_01_requisitos.md), sección 4.

## Qué NO inventé y debes confirmar

- Las direcciones físicas, el sentido de las cintas y cuál cilindro es cuál.
- Qué hace una caja negra en modo cíclico (el código asume una ruta; está marcado).
- El protocolo Ethernet con la PC Ubuntu/ROS (Actualizado 4-dic; antes opción PROFINET del ABB), el sensor de color y la pinza.
- Si el HMI de la entrega es el panel real o WinCC en simulación.
