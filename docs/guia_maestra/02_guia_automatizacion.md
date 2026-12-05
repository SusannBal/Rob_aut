# Guía maestra 02 · Automatización por fases (PLC, HMI y Ethernet con la PC del robot)

Plan de trabajo para la mesa INDAEN (3 cintas MA/MB/MC, cilindros CW/CZ/CX, sensores P1-P6, S7-1200 1212C, HMI y ABB IRB 120 controlado por una PC Ubuntu con ROS; **Actualizado 4-dic: la comunicación PLC–robot es Ethernet (p. ej. TSEND_C), no PROFINET**). Programación en Ladder, en bloques separados, sin direcciones absolutas en la lógica y con las señales PLC_/RB_ en un DB propio. Entrega: 15-dic 23:59 al LMS. No se usa Raspberry Pi: todo el control corre en el PLC. Esta guía **resume y apunta**; el detalle está en:

- [Guía 01 · Requisitos](../../automatizacion/proyecto_final/guia_01_requisitos.md) (recorrido, temporizadores, señales, rúbrica)
- [Guía 02 · Primer ensayo](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md) (etapas E0-E5B, pasos TIA, primer ensayo)
- [Registro de E/S](../../automatizacion/proyecto_final/registro_es.csv) · [Protocolo de pruebas](../../automatizacion/proyecto_final/protocolo_pruebas.csv) · [Contexto de robótica](../../integracion/contexto_robotica.md)

## Mapa de fases y rúbrica (100 puntos)

> **Actualizado 4-dic:** la rúbrica oficial es A-F: Parte 1 (40 pts: A Programa PLC 16, B HMI 10, C Comunicación Ethernet/ROS 4, D Informe 10) y Parte 2 (60 pts: E Mesa 20, F Individual 40). Los puntajes entre paréntesis de la tabla son los del enunciado anterior; úsalos solo como guía de fases. Ver [guía 01 §4](../../automatizacion/proyecto_final/guia_01_requisitos.md).

| Fase | Qué se cierra | Criterio de rúbrica al que aporta |
| --- | --- | --- |
| F1 Papel | Croquis y GRAFCET | GRAFCET (15) |
| F2 Laboratorio | Mapa E/S físico verificado | Verificación de E/S (10) |
| F3 TIA Portal | Tags, DB, E0-E2 hasta CW | Programa PLC (25, parte) |
| F4 Ramas completas | Ramas, emergencia, cíclico, enclavamientos | Programa PLC (25), Seguridad (10) |
| F5 HMI | Sinóptico, ajustes, alarmas | HMI (15) |
| F6 Ethernet real (Actualizado 4-dic) | Intercambio PLC–PC Ubuntu/ROS en la mesa | C. Comunicación Ethernet/ROS (4) |
| F7 Pruebas | 6 casos obligatorios con evidencia | Seguridad (10), Informe y demostración (10) |
| F8 Entrega | Informe PDF y video | Informe y demostración (10) |

Orden sugerido: F1 y F2 en paralelo; F3 y F4 con variables de simulación mientras no haya hardware; F5 en paralelo a F4; F6 cuando el docente autorice el ABB; F7 y F8 al final.

---

## F1 · Papel: croquis y GRAFCET
Detalle: [guia_02 §1 En casa](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md) (tabla de etapas y "Dibuja el GRAFCET").
- [ ] Croquis de la mesa con entrada junto a MB, lectura frente a CW, reingreso por CZ entre P4 y P5 y retiro junto a MA.
- [ ] GRAFCET con E0, E1, E2, E3N, E3T, E4D, E5D, E4B, E5B y las tres ramas separadas tras E2.
- [ ] Rama de modo cíclico (CX al inicio de cinta 2) y desactivación del modo a mitad de recorrido.
- [ ] Emergencia, falla de comunicación y vigilancia vencida como prioridades globales.
- [ ] Caso "negro en cíclico" acordado con el docente y anotado (decisión pendiente de guía_02).

**Terminado cuando:** puedes narrar con el dedo en el GRAFCET la caja "no seguro, luego blanco" indicando qué sensor o temporizador habilita cada transición.

## F2 · Laboratorio: mapa E/S físico
Detalle: [guia_02 §2 En el laboratorio](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md) y [registro_es.csv](../../automatizacion/proyecto_final/registro_es.csv).
- [ ] 8 entradas (I0.0-I0.7): sensor P asignado, borne, continuidad, reposo/acción.
- [ ] Resolver I0.6/I0.7 (verde/reset vs emergencia NC vs marcha NA) con el docente.
- [ ] 6 salidas (Q0.0-Q0.5): relé, contactor/válvula, giro de cada cinta, transferencia de cada cilindro.
- [ ] Resolver la discrepancia CW (junto al robot) vs CX (junto al retiro).
- [ ] Fecha, responsable y evidencia en cada fila; lo no probado queda "Pendiente" con su duda.

**Terminado cuando:** las 14 filas tienen "Identificación confirmada" y estado de verificación distinto de Pendiente. Solo entonces se asignan direcciones físicas en TIA.

## F3 · TIA Portal: tags, DB y E0-E2 hasta CW
Detalle: [guia_02 §3 En TIA Portal](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md), pasos 1-3.
- [ ] Proyecto con CPU 1212C AC/DC/relé (referencia verificada) y tabla de tags con nombres funcionales (P1-P6, MA/MB/MC, CW/CZ/CX).
- [ ] DB con etapa, modo, resultado guardado, contadores, alarmas y consignas T_Lectura, T_CZ, T_Fin, T_Robot, T_Vigilancia.
- [ ] Variables de simulación separadas de las E/S físicas.
- [ ] E0, E1 (P6 + subetapa con TON), E2 (solicitud) compiladas y comentadas por segmento.
- [ ] Tabla de observación con etapa, P6, MB, tiempo y solicitud.

**Terminado cuando:** en simulación, MB sigue tras P6 durante `T_Lectura`, se detiene y aparece `PLC_CajaEnLectura`, con traza guardada.

## F4 · Ramas completas, emergencia y modo cíclico
Detalle: [guia_01 §2 Seguridad](../../automatizacion/proyecto_final/guia_01_requisitos.md) y [guia_02 §3 pasos 4](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md).
- [ ] Acuse completo: guardar resultado, `PLC_ResultadoRecibido`, borrado, doble resultado = no seguro.
- [ ] Ramas E3N, E3T/E4D/E5D (recirculación) y E4B/E5B (blanco).
- [ ] Modo cíclico con CX y fin ordenado si se desactiva a mitad.
- [ ] Emergencia con prioridad: paro de motores, válvulas apagadas, aviso al ABB, retorno a E0, rearme en 3 pasos.
- [ ] Enclavamientos: cilindro solo con cintas detenidas, cinta no arranca con cilindro extendido, CW solo con `RB_FueraDeZona`.
- [ ] T_Vigilancia por cinta, T_Robot y alarma de comunicación.

**Terminado cuando:** el primer ensayo (no seguro, luego blanco) cierra con 2 solicitudes, 1 recirculación y 1 blanca, y las filas P12-SIM a P15-SIM se pueden ejecutar.

## F5 · HMI
Detalle: [guia_01 §2 HMI](../../automatizacion/proyecto_final/guia_01_requisitos.md) y [guia_02 §3 paso 5](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md).
- [ ] Sinóptico desde arriba: 3 cintas, 3 cilindros, 6 sensores, robot, caja animada.
- [ ] Etapa, última lectura, contadores (negras, blancas, recirculaciones), selector normal/cíclico.
- [ ] Ajuste de T_Lectura, T_CZ y T_Fin (y demás tiempos) desde pantalla.
- [ ] Alarmas: emergencia, falla de comunicación, vigilancia vencida, con reconocimiento.
- [ ] Vástagos animados por tiempo, sin presentarlos como posición medida.

**Terminado cuando:** la fila P17-SIM se cumple y hay capturas de sinóptico, ajustes y alarmas.

## F6 · Ethernet real con la PC Ubuntu/ROS (Actualizado 4-dic)
Detalle: [contexto_robotica.md](../../integracion/contexto_robotica.md) (señales, consumo de lectura, acuerdos) y [guia_02 §3 paso 6](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md).
- [ ] Elegir protocolo (TSEND_C/TCP-UDP, Modbus TCP o S7 desde Python); IP y puerto registrados. Red: PC Ubuntu/robot 192.168.125.1, PLC 192.168.125.30, HMI 192.168.125.67.
- [ ] Las 4 señales PLC→robot y 6 robot→PLC en un DB propio del PLC y leídas/escritas por el nodo ROS en Python.
- [ ] Protocolo solicitud, resultado, acuse y borrado observado en el enlace real.
- [ ] Caída de enlace y de `RB_Listo` provocan falla.

**Terminado cuando:** hay diagrama de red con IP, la configuración del protocolo y una traza real de una solicitud con su acuse.

## F7 · Pruebas de los 6 casos obligatorios
Detalle: [protocolo_pruebas.csv](../../automatizacion/proyecto_final/protocolo_pruebas.csv) (filas -SIM y -MESA).

| Caso obligatorio | Filas |
| --- | --- |
| Negro | P02 |
| Blanco | P03 (y P04 con no seguro repetido) |
| Lectura no segura | P04, P11 |
| Modo cíclico | P05, P06 |
| Emergencia | P12 |
| Falla de comunicación | P08, P09, P10 (y P07 por T_Robot) |

- [ ] Todos los casos en -SIM con observado, conformidad, fecha, responsable y evidencia (`P03-SIM.png`).
- [ ] Repetir en -MESA con docente presente (el docente supervisa tensión y robot).
- [ ] Completar P13-P16 (vigilancia, CW inhibido, enclavamiento, acuse).

**Terminado cuando:** los 6 casos tienen filas SIM y MESA conformes o con la limitación explicada.

## F8 · Informe PDF y video
Detalle: [guia_01 §4 Entregables](../../automatizacion/proyecto_final/guia_01_requisitos.md).
- [ ] Portada: asignatura, título, integrantes, grupo, fecha.
- [ ] Los 9 entregables en orden (componentes, E/S, GRAFCET, programa TIA, comunicación Ethernet, HMI, protocolo, video, conclusiones).
- [ ] Cada imagen explica qué acredita; anexar planos corregidos.
- [ ] Video corto con recorrido de la caja y estados relevantes.
- [ ] Todos los integrantes participan en la demostración.

**Terminado cuando:** el PDF se sube al LMS y la demo se ensaya completa una vez antes de la fecha fijada por el docente.
