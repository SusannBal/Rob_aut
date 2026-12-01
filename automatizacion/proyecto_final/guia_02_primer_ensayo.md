# Guía 2 · De la tabla de señales al primer ensayo

**Objetivo de la primera sesión de diseño.** Seguir una sola caja desde MB hasta CW, recibir «no seguro», verla volver por CZ y llevarla al retiro manual tras una segunda lectura «blanco». El ejercicio comprueba que el PLC distingue la vuelta corta de la salida hacia MA. Se puede recorrer el GRAFCET en papel antes de tener acceso a la mesa.

[Guía 1 y rúbrica](guia_01_requisitos.md) · [Enunciado del proyecto, págs. 5–11](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf) · [Planilla de campo](registro_es.csv) · [Protocolo de pruebas](protocolo_pruebas.csv)

## 1. Preparar la mesa de trabajo

1. Abrir las hojas **Entradas** y **Salidas** del Excel de la visita. El informe Rev. 03 identifica ocho entradas y ubica los seis actuadores, pero deja la continuidad y los estados como pendientes. El registro de campo conserva esa distinción. [Excel de la visita](../visita_indaen/Informe_02/02_Excel/VEVAS_INDAEN.xlsx)
2. Dibujar la mesa en la orientación de la figura 1 del enunciado. Marcar con flechas la **entrada junto a MB**, la **lectura frente a CW**, el **reingreso entre P4 y P5** y el **retiro junto a MA**. Ubicar P1–P6 en el dibujo con sus nombres de proceso. Completar la dirección física de cada uno a partir de la verificación.
3. En la sesión autorizada con el docente, completar en el registro los bornes, la continuidad, la lectura en reposo y al actuar, y el dispositivo observado. Priorizar I0.6/I0.7 (reset o marcha frente a emergencia), CW junto al robot frente al retorno CX y los sentidos de MA/MB/MC. Verificar también el tipo y retorno de las válvulas. La pág. 10 pide cerrar las tablas antes de programar. El docente supervisa las pruebas físicas según las págs. 9–10.
4. Acordar quién se encarga de las E/S, quién del GRAFCET y PLC, quién del HMI y quién de la interfaz ABB. En la revisión, recorrer juntos la misma caja y anotar qué señal hace avanzar cada etapa.

## 2. Dibujar el GRAFCET antes de abrir TIA

Usar la tabla siguiente como borrador para dibujar etapas, acciones y condiciones de transición. Los identificadores de etapa son una propuesta del equipo. El entregable será el GRAFCET completo y su correspondencia con los segmentos del programa.

| Etapa propuesta | Acción | Condición para avanzar |
| --- | --- | --- |
| E0 · Reposo | Esperar con cintas detenidas. | Una caja en la entrada, emergencia liberada, cilindros retraídos, robot listo, enlace disponible y pulso de marcha. |
| E1 · Transporte a lectura | MB mueve la caja por P4, P5 y P6. Al detectar P6 empieza `T_Lectura`. | Cumplido el tiempo, MB se detiene frente a CW. |
| E2 · Solicitud y acuse | El PLC solicita lectura, guarda el resultado de este intento y ejecuta el acuse de la pág. 8. | Al cerrarse el intercambio, elegir la rama usando el resultado guardado. Sin respuesta, actuar al vencer `T_Robot`. |
| E3N · Negra en modo normal | Esperar el retiro de la caja por el ABB. | Con retiro completo y brazo fuera de zona, registrar el fin y volver a reposo. La siguiente caja requiere marcha. |
| E3T · Transferencia por CW | Para «no seguro» o «blanco», con el brazo fuera de zona y ambas cintas detenidas, extender y dejar retornar CW. | Cumplido el retorno, ir a E4D para dudosa o E4B para blanca. |
| E4D · Dudosa hacia CZ | MC mueve la caja. P3 inicia `T_CZ`. Cuando vence, MC se detiene frente a CZ. | Con las cintas de la transferencia detenidas, pasar a E5D. |
| E5D · Recirculación | CZ devuelve la caja a la cinta 2 y retorna. Tras el retorno arranca MB. | La misma caja ya está **entre P4 y P5**. Pasa por P5 y P6, se posiciona con `T_Lectura` y vuelve a E2. Cada nueva lectura dudosa repite esta rama. |
| E4B · Blanca hacia la cinta 1 | Tras el retorno de CW, arrancan juntas MC y MA. La caja pasa P3 con CZ en reposo. | En P2 se detiene **solo MC**. MA continúa hasta P1. |
| E5B · Retiro o vuelta larga | P1 inicia `T_Fin`. Al vencer, MA se detiene. En normal, queda para retiro manual. | En normal, nueva caja y nueva marcha. En cíclico, CX transfiere la caja al inicio de la cinta 2 y retorna antes de arrancar MB. |

**Prioridades comunes.** La emergencia devuelve la secuencia a reposo, apaga motores y electroválvulas, informa al ABB y activa la alarma. El restablecimiento requiere desenclavar la seta, retirar la caja si quedó en medio, reconocer la alarma y pulsar marcha. Una pérdida de enlace, `RB_Listo` inactivo o un tiempo de vigilancia vencido detienen la secuencia y se indican en el HMI. El programa debe impedir que un cilindro empuje con sus cintas en movimiento y que una cinta arranque con un cilindro extendido. El docente define el corte físico de seguridad de la instalación.

**Decisión pendiente para el cíclico.** El PDF exige avisar al ABB, impedir el retiro y terminar en el punto de retiro si el operador desactiva el modo durante el recorrido. Para una caja negra en cíclico no especifica la transición que sustituye la espera de `RB_RetiroCompleto`. Acordar con el docente la ruta y el criterio de conteo, y registrarlos en el GRAFCET y en la prueba. Implementar una espera de retiro en ese caso dejaría la secuencia detenida.

## 3. Organizar el proyecto de TIA Portal

| Paso en el proyecto | Qué preparar | Qué verificar |
| --- | --- | --- |
| Equipo y etiquetas | Seleccionar la CPU 1212C AC/DC/Relé de la mesa según su referencia y firmware. Trasladar las direcciones verificadas. Los módulos de ampliación quedan fuera del alcance del enunciado. | Distinguir entradas físicas, salidas físicas, periferia PROFINET y variables internas del HMI. |
| Datos de proceso | Preparar un bloque de datos con etapa, modo, resultado guardado, contadores, alarmas y consignas de tiempo. | Un resultado sostenido por el robot se usa una sola vez por lectura. Cada recirculación se cuenta una vez al efectuar la vuelta por CZ. |
| Programa | Elegir KOP o SCL. Separar por segmentos condiciones de inicio y parada, secuencia, temporizadores, intercambio ABB y mandos a las salidas. Comentar cada transición con el sensor o la confirmación que la habilita. | Poder pasar del número de etapa del GRAFCET al segmento correspondiente en TIA y a la etapa mostrada en el HMI. |
| Prueba sin hardware | En una simulación aislada, representar el ABB con sus seis bits de retorno y registrar las cuatro señales emitidas por el PLC. | Ver el ciclo de solicitud, respuesta, acuse y borrado antes de pedir una segunda lectura. Reservar la evidencia del enlace físico para el apartado PROFINET. |
| Interfaz de operador | Hacer primero un sinóptico sencillo con la disposición de la figura 1. Vincular caja y etapa, sensores, motores, válvulas, vástagos y robot. Añadir modo, última lectura, tres contadores, alarmas, reconocimiento y ajustes. | La caja queda quieta durante la lectura y aparece en el punto correcto después de CZ o CX. Indicar que la posición del vástago se **estima por tiempo**. El docente define KTP o WinCC en simulación. |

**Temporizadores de la pág. 7.** `T_Lectura`, `T_CZ` y `T_Fin` son retardos de posicionamiento ajustables desde el HMI y sus valores se determinan en la mesa. Para los empujes `T_CW`, `T_CZ_empuje` y `T_CX`, el punto de partida es **1,5 s**. Para `T_Retorno`, **1 s**. La vigilancia de llegada al sensor parte de **10 s** y la espera de respuesta del robot de **15 s**. La guía trata estos tiempos como referencias de ajuste.

## 4. Ensayar una caja y guardar evidencia

| Momento del primer ensayo | Evidencia esperada |
| --- | --- |
| Primera lectura frente a CW | Con MB detenido, se activa `PLC_CajaEnLectura`. El ABB simulado devuelve `RB_ResNoSeguro`. Se ve el acuse y después el borrado de las señales. |
| Vuelta corta | Con `RB_FueraDeZona` activo, CW transfiere. MC se detiene tras P3 y `T_CZ`. CZ devuelve la caja. MB pasa por P5 y P6 sin esperar otra activación de P4. |
| Segunda lectura, ahora blanca | Aparece una **nueva solicitud**, seguida de `RB_ResBlanco` y su acuse. En la rama blanca, P3 deja pasar la caja y P2 detiene MC. |
| Fin normal | P1 y `T_Fin` detienen MA. El HMI muestra retiro manual, última lectura blanca y el incremento de una recirculación y una caja blanca. |

Completar una fila del protocolo por escenario y entorno, con resultado observado, conformidad y evidencia. Probar después negro normal, blanco directo, cíclico, emergencia y falla de comunicación. Añadir doble resultado simultáneo (lectura no segura), ausencia de respuesta y vigilancia de cinta. El enunciado final pide el informe en PDF, el programa exportado, capturas de red y HMI, un video corto y una demostración en la mesa. [Protocolo para completar](protocolo_pruebas.csv) · [Contexto del ABB y señales PROFINET](../../integracion/contexto_robotica.md)

**Qué guardar en Git tras cada avance.** Los seis casos exigidos son negro, blanco, no seguro, modo cíclico, emergencia y falla de comunicación. Las filas adicionales del protocolo ayudan a localizar problemas durante el desarrollo. Al tener los primeros archivos sugerimos guardar el GRAFCET en `proyecto_final/grafcet/`, la exportación comentada del PLC y las pantallas en `proyecto_final/tia/`, y las capturas o trazas en `proyecto_final/evidencias/`. Nombrar cada evidencia con el identificador del caso y su entorno, por ejemplo `P03-SIM.png`, y escribir en la fila qué se observó al activarse P2.

**Dónde entra la Raspberry.** Conviene incorporarla después de demostrar el ciclo desde el PLC y el HMI. Puede repetir en una página de lectura la etapa, el color y los contadores. El proyecto obligatorio conserva el enlace cableado PLC–ABB y el HMI indicado por el docente.
