# Guía de unión: PLC S7-1200 ↔ robot ABB (PC Ubuntu con ROS) por Ethernet

> **Actualizado 4-dic:** la comunicación PLC–robot NO es PROFINET. El robot lo controla una PC Ubuntu con ROS (nodo Python) y el PLC habla con ella por Ethernet con un protocolo elegido por el grupo (p. ej. TSEND_C con TCP/UDP, o Modbus TCP). Red por cable: PC Ubuntu/robot 192.168.125.1, PLC 192.168.125.30, HMI 192.168.125.67. Las señales PLC_/RB_ no cambian, pero van en un DB propio (no en Q/I ni %M). Se eliminan 888-2/888-3 y GSDML.

Cómo juntar los dos lados en cinco hitos, de menos a más riesgo. Cada hito termina con evidencia guardada. Referencias: [requisitos](../../automatizacion/proyecto_final/guia_01_requisitos.md) (sec. 2) · [primer ensayo](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md) · [interfaz PLC–ABB](../../integracion/contexto_robotica.md) · [ideas del 26-nov](../ideas/2026-11-26.md).

Convención: **A** = Automatización (PLC/HMI), **R** = Robótica (ABB/RAPID/VEVAS), **A+R** = ambos. La evidencia va en `evidencia/H1` … `evidencia/H5` con fecha y responsable.

## Quién hace qué

| Tarea | Quién |
| --- | --- |
| Tabla de señales, nombres, bytes y bits | A+R |
| Lógica del PLC, acuse, `T_Robot`, HMI, emergencia | A |
| PLC simulado (PLCSIM) y bloque de "ABB simulado" en DB | A |
| Simulador de señales del ABB fuera del PLC (script) | R |
| Nodo ROS en Python (PC Ubuntu) que lee y escribe las señales (Actualizado 4-dic) | R |
| Lectura de color, retiro, `RB_FueraDeZona` | R |
| Configuración Ethernet en TIA (TSEND_C/TRCV u otro protocolo), IP y puerto | A (con R presente) |
| Pruebas con tensión y robot | A+R con docente |

## H1 · Tabla de señales y direcciones

- [ ] Plantilla llena y revisada por ambos lados (una fila por bit):

| Señal | Sentido | Tipo | Variable en DB_Robot (PLC) | Variable en nodo ROS | Reposo | Significado en 1 |
| --- | --- | --- | --- | --- | --- | --- |
| `PLC_CajaEnLectura` | PLC→ABB | Bool | DB_Robot._ | ros_ | 0 | Caja detenida frente a CW |
| `PLC_ModoCiclico` | PLC→ABB | Bool | DB_Robot._ | | 0 | Modo cíclico activo |
| `PLC_ResultadoRecibido` | PLC→ABB | Bool | DB_Robot._ | | 0 | Acuse |
| `PLC_Emergencia` | PLC→ABB | Bool | DB_Robot._ | | 0 | Emergencia activa |
| `RB_Listo` | ABB→PLC | Bool | DB_Robot._ | | 0 | Automático, sin fallas |
| `RB_ResNegro` / `RB_ResBlanco` / `RB_ResNoSeguro` | ABB→PLC | Bool | DB_Robot._ | | 0 | Un solo bit a la vez |
| `RB_RetiroCompleto` | ABB→PLC | Bool | DB_Robot._ | | 0 | Negra retirada |
| `RB_FueraDeZona` | ABB→PLC | Bool | DB_Robot._ | | 0 | Brazo fuera de CW y cinta 2 |

- [ ] Acordados: formato del mensaje (p. ej. 1 byte de salida y 1 de entrada bastan para 4 y 6 bits), puerto, orden de bits, `T_Robot` = 15 s inicial, tratamiento de 2 o 3 bits activos = no seguro.
- [ ] Estados seguros: con enlace caído (señal de vida o estado de la conexión), señales del robot leídas como 0 → alarma de comunicación.
- Evidencia: tabla firmada en `evidencia/H1/tabla_senales.md`.

## H2 · ABB simulado que responde a las señales

Reutilizable de Robótica: [VEVAS Studio](../../../../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/02_vevas_studio/README.md) arranca en `--modo sim` (`BackendSim`, solo cinemática de juntas) y trae [`mock_rws.py`](../../../../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/02_vevas_studio/06_tests/mock_rws.py) para pruebas. **No existe** un simulador de las diez señales: hay que construirlo.

- [ ] **Opción A (rápida, A):** bloque `ABB_Sim` en el PLC/PLCSIM con un DB de "respuestas elegibles" (negro, blanco, no seguro, doble bit, sin respuesta, tardía). Reacciona a `PLC_CajaEnLectura`, mantiene el bit hasta `PLC_ResultadoRecibido`, lo borra y emula `RB_FueraDeZona`/`RB_RetiroCompleto`.
- [ ] **Opción B (R):** script (Python) que implemente la misma máquina de estados del ABB y hable con PLCSIM Advanced o un servidor S7 (p. ej. snap7). Opcional: mostrar el brazo en VEVAS al mismo tiempo.
- [ ] Máquina de estados del ABB escrita en un diagrama y compatible con A y B (reutilizable luego en RAPID).
- [ ] Casos: `100`, `010`, `001`, `110`, `111`, `000` (vence `T_Robot`), `RB_Listo`=0, emergencia.
- Evidencia: capturas de la tabla de observación; diagrama de estados; script o bloque versionado.

## H3 · Secuencia no seguro → blanco (una caja)

- [ ] Una caja, modo normal, ABB simulado devuelve `001` y luego `010`.
- [ ] Traza (Trace TIA o capturas en secuencia) con **dos solicitudes** `PLC_CajaEnLectura`, **dos acuses** `PLC_ResultadoRecibido` y borrado del resultado antes de cada nueva solicitud.
- [ ] CW solo se activa con `RB_FueraDeZona`=1; CZ devuelve la caja entre P4 y P5; MB no espera otra activación de P4.
- [ ] Contadores: +1 recirculación, +1 blanca. HMI muestra el recorrido.
- [ ] Repetir con dos no seguros seguidos y un blanco (`P04-SIM`), y con respuesta tardía y pérdida de enlace.
- Evidencia: `H3_traza.png` (ambas solicitudes y acuses), exportación TIA comentada, fila de la planilla de pruebas.

## H4 · Ethernet real con la PC Ubuntu/ROS, actuadores en reposo (Actualizado 4-dic)

- [ ] Con docente: PC Ubuntu con ROS conectada por cable al switch (192.168.125.1); PLC 192.168.125.30; HMI 192.168.125.67. Las computadoras del grupo usan otras 192.168.125.x.
- [ ] Definir protocolo (TSEND_C/TCP o UDP, Modbus TCP, o S7 desde Python): IP, puerto y parámetros documentados; el puerto debe estar abierto del lado receptor.
- [ ] Configurar la conexión en el PLC y el nodo ROS en Python que lee/escribe las señales de H1 con los mismos nombres.
- [ ] Con motores y válvulas **desconectados o en reposo**: forzar cada bit en un lado y verlo en el otro; verificar `RB_Listo` y la desconexión del cable (alarma del PLC).
- [ ] Repetir un ciclo de intercambio (solicitud, resultado, acuse, borrado) con respuesta de prueba.
- Evidencia: diagrama de red con IP, configuración de la conexión, código del nodo ROS, captura de ambos lados con el mismo bit.

## H5 · Prueba completa en mesa con docente

- [ ] Autorización y supervisión del docente; zona despejada; paro de emergencia probado antes.
- [ ] Seis casos: negro, blanco, no seguro, cíclico, emergencia, falla de comunicación (filas `-MESA`).
- [ ] `T_Lectura` y retardos ajustados con cajas reales; retiro de negra confirmado por `RB_RetiroCompleto`.
- [ ] Emergencia: paran motores, válvulas sin energía, `PLC_Emergencia` llega al ABB, reanudación según lo acordado.
- Evidencia: video de la mesa, planilla de pruebas completa, diagrama de red/configuración Ethernet, GRAFCET.

## Decisiones pendientes con el docente

- [ ] **Negro en modo cíclico:** propuesta: registrar "negro" como lectura, continuar por CW hasta CX sin esperar retiro; definir conteo y qué pasa si se desactiva el modo en el recorrido.
- [ ] **Reinicio tras emergencia/reconexión:** cuándo se borra `RB_RetiroCompleto`, estado conocido de ambos extremos, quién reconoce la alarma; tres bits activos = no seguro.
- [ ] Corte cableado o relé de seguridad para la emergencia (el bit enviado por Ethernet es solo aviso).
- [ ] Lector/cámara, herramienta de retiro, punto de depósito de las negras.
- [ ] Tras varias lecturas dudosas: ¿límite de recirculaciones?

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| Puerto cerrado o IP en conflicto con la PC Ubuntu (Actualizado 4-dic) | Verificar puerto abierto y usar otras IP 192.168.125.x en las PC del grupo |
| Direcciones y nombres cambian entre simulación y real | Un solo archivo de H1 como fuente |
| Respuesta vieja aceptada como nueva | Acuse + borrado antes de cada solicitud; trazas de H3 |
| Red mal configurada (IP, subred, nombre) | Diagrama de red de H4; probar con actuadores en reposo |
| Robot se mueve con la mesa en marcha | Pruebas solo con docente; CW solo con `RB_FueraDeZona` |
