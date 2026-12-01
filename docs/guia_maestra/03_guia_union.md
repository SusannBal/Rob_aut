# Guía de unión: PLC S7-1200 ↔ ABB IRC5 por PROFINET

Cómo juntar los dos lados en cinco hitos, de menos a más riesgo. Cada hito termina con evidencia guardada. Referencias: [requisitos](../../automatizacion/proyecto_final/guia_01_requisitos.md) (sec. 2) · [primer ensayo](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md) · [interfaz PLC–ABB](../../integracion/contexto_robotica.md) · [ideas del 26-nov](../ideas/2026-11-26.md).

Convención: **A** = Automatización (PLC/HMI), **R** = Robótica (ABB/RAPID/VEVAS), **A+R** = ambos. La evidencia va en `evidencia/H1` … `evidencia/H5` con fecha y responsable.

## Quién hace qué

| Tarea | Quién |
| --- | --- |
| Tabla de señales, nombres, bytes y bits | A+R |
| Lógica del PLC, acuse, `T_Robot`, HMI, emergencia | A |
| PLC simulado (PLCSIM) y bloque de "ABB simulado" en DB | A |
| Simulador de señales del ABB fuera del PLC (script) | R |
| Opción PROFINET del IRC5, GSDML, RAPID de las señales | R |
| Lectura de color, retiro, `RB_FueraDeZona` | R |
| Vista de red TIA, IP, nombres de dispositivo | A (con R presente) |
| Pruebas con tensión y robot | A+R con docente |

## H1 · Tabla de señales y direcciones

- [ ] Plantilla llena y revisada por ambos lados (una fila por bit):

| Señal | Sentido | Tipo | Byte.bit PLC (Q/I) | Byte.bit/Signal ABB | Reposo | Significado en 1 |
| --- | --- | --- | --- | --- | --- | --- |
| `PLC_CajaEnLectura` | PLC→ABB | Bool | Q__._ | do/di__ | 0 | Caja detenida frente a CW |
| `PLC_ModoCiclico` | PLC→ABB | Bool | Q__._ | | 0 | Modo cíclico activo |
| `PLC_ResultadoRecibido` | PLC→ABB | Bool | Q__._ | | 0 | Acuse |
| `PLC_Emergencia` | PLC→ABB | Bool | Q__._ | | 0 | Emergencia activa |
| `RB_Listo` | ABB→PLC | Bool | I__._ | | 0 | Automático, sin fallas |
| `RB_ResNegro` / `RB_ResBlanco` / `RB_ResNoSeguro` | ABB→PLC | Bool | I__._ | | 0 | Un solo bit a la vez |
| `RB_RetiroCompleto` | ABB→PLC | Bool | I__._ | | 0 | Negra retirada |
| `RB_FueraDeZona` | ABB→PLC | Bool | I__._ | | 0 | Brazo fuera de CW y cinta 2 |

- [ ] Acordados: longitud de módulos (1 byte de salida y 1 de entrada bastan para 4 y 6 bits), orden de bits, `T_Robot` = 15 s inicial, tratamiento de 2 o 3 bits activos = no seguro.
- [ ] Estados seguros: con enlace caído, entradas del PLC leídas como 0 → alarma de comunicación.
- Evidencia: tabla firmada en `evidencia/H1/tabla_senales.md`.

## H2 · ABB simulado que responde a las señales

Reutilizable de Robótica: [VEVAS Studio](../../robotica/04_hito3_4_control_real/02_vevas_studio/README.md) arranca en `--modo sim` (`BackendSim`, solo cinemática de juntas) y trae [`mock_rws.py`](../../robotica/04_hito3_4_control_real/02_vevas_studio/06_tests/mock_rws.py) para pruebas. **No existe** un simulador de las diez señales: hay que construirlo.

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

## H4 · PROFINET real, actuadores en reposo

- [ ] Con docente: IRC5 revisado (RobotWare 6.12.01.00 según auditoría `G0-001`); confirmar opción **PROFINET Device** instalada. Si falta: opción **888-2 / 888-3** según módulo (cuál aplica depende de la tarjeta/puerto del IRC5; verificarlo, no suponerlo), y anotar el costo.
- [ ] Obtener el GSDML del RobotWare del equipo e instalarlo en TIA (Opciones > Gestionar archivos GSDML).
- [ ] Acordar nombre PROFINET del IRC5 (minúsculas, sin espacios), IP/máscara en la misma subred que el PLC, puerto del switch; no usar el puerto SERVICE.
- [ ] Agregar el dispositivo, módulos de E/S y direcciones; asignar nombre al dispositivo; cargar.
- [ ] Mapear señales en RAPID/Configuración de E/S del IRC5 con los nombres de H1.
- [ ] Con motores y válvulas **desconectados o en reposo**: forzar cada bit en un lado y verlo en el otro; verificar `RB_Listo`, desconexión del cable (alarma del PLC).
- [ ] Repetir un ciclo de intercambio (solicitud, resultado, acuse, borrado) con respuesta de prueba.
- Evidencia: vista de red TIA, nombres/IP, tabla de direcciones, foto de la opción del IRC5, captura de ambos lados con el mismo bit.

## H5 · Prueba completa en mesa con docente

- [ ] Autorización y supervisión del docente; zona despejada; paro de emergencia probado antes.
- [ ] Seis casos: negro, blanco, no seguro, cíclico, emergencia, falla de comunicación (filas `-MESA`).
- [ ] `T_Lectura` y retardos ajustados con cajas reales; retiro de negra confirmado por `RB_RetiroCompleto`.
- [ ] Emergencia: paran motores, válvulas sin energía, `PLC_Emergencia` llega al ABB, reanudación según lo acordado.
- Evidencia: video de la mesa, planilla de pruebas completa, vista PROFINET, GRAFCET.

## Decisiones pendientes con el docente

- [ ] **Negro en modo cíclico:** propuesta: registrar "negro" como lectura, continuar por CW hasta CX sin esperar retiro; definir conteo y qué pasa si se desactiva el modo en el recorrido.
- [ ] **Reinicio tras emergencia/reconexión:** cuándo se borra `RB_RetiroCompleto`, estado conocido de ambos extremos, quién reconoce la alarma; tres bits activos = no seguro.
- [ ] Corte cableado o relé de seguridad para la emergencia (el bit PROFINET es solo aviso).
- [ ] Lector/cámara, herramienta de retiro, punto de depósito de las negras.
- [ ] Tras varias lecturas dudosas: ¿límite de recirculaciones?

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| IRC5 sin opción PROFINET (888-x) o sin tiempo de compra | Avanzar H1–H3; documentar costo; acordar alcance con el docente |
| GSDML/RobotWare incompatibles | Verificar versión antes de H4; pedir GSDML al fabricante |
| Direcciones y nombres cambian entre simulación y real | Un solo archivo de H1 como fuente |
| Respuesta vieja aceptada como nueva | Acuse + borrado antes de cada solicitud; trazas de H3 |
| Red mal configurada (IP, subred, nombre) | Tabla de H4; probar con actuadores en reposo |
| Robot se mueve con la mesa en marcha | Pruebas solo con docente; CW solo con `RB_FueraDeZona` |
