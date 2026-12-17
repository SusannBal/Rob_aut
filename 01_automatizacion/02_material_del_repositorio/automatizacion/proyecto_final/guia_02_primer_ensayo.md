# Empieza aquí · Automatización paso a paso

**Tu primera tarea es seguir una caja en el plano.** Trabaja en modo normal. Imagina que, frente a CW, el robot da una primera lectura «no seguro» y una segunda «blanco». Al terminar debes poder señalar dónde vuelve la caja, qué sensor vuelve a ver y dónde la retira el operador. Puedes hacer esta parte en casa, con las dos planillas y el PDF abiertos.

## 1. En casa · Abre estos archivos y arma tu recorrido

| Qué abrir | Qué hacer hoy | Qué debe quedar |
| --- | --- | --- |
| [Plano de la mesa, pág. 4 del enunciado](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=4) | Marca entrada junto a MB, lectura frente a CW, reingreso por CZ entre P4 y P5, y retiro junto a MA. Traza con dos colores la vuelta por CZ y el camino hacia MA. | Un croquis que permita explicar por qué la segunda vuelta llega a P5 sin pasar por P4. |
| [Excel de la visita](../visita_indaen/Informe_02/02_Excel/VEVAS_INDAEN.xlsx) y [registro de E/S](registro_es.csv) | Compara las hojas **Entradas** y **Salidas** con las filas ya precargadas del CSV. Señala las dudas sobre marcha y emergencia, los cilindros de ambos extremos y el giro de las tres cintas. Al abrir los CSV en Excel, usa el punto y coma como separador. | Una lista corta para llevar al laboratorio. Las columnas de medición quedan pendientes hasta la prueba física. |
| [Protocolo de pruebas](protocolo_pruebas.csv) | Lee qué esperan los casos `P01-SIM` (llegada), `P03-SIM` (blanca) y `P04-SIM` (dudosa repetida). Recorre primero en papel la variante corta de una única recirculación. | Puedes narrar de dónde parte la caja, qué salida la mueve y qué sensor o confirmación permite cada cambio. Deja el resultado observado para la ejecución. |

### Dibuja el GRAFCET con los nombres de proceso

Cada fila del borrador aporta una etapa, su acción y la condición para salir. En tu dibujo separa las tres ramas después de E2 y muestra dónde se reúnen. Los identificadores de etapa son una propuesta del equipo. El PLC y el HMI usarán los mismos nombres para que sea fácil comparar el dibujo con la prueba.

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

## 2. En el laboratorio · Completa el mapa físico con el docente

1. Lleva el croquis y el registro de E/S. Localiza cada sensor P1–P6, compáralo con la mesa y anota su identificación y bornera. Para I0.6 e I0.7, el levantamiento y el enunciado discrepan sobre el pulsador verde y la emergencia. Registra la función y el estado observados en cada dirección.
2. Para cada salida, documenta su relé, el contactor o la válvula y el actuador al que llega. Comprueba a qué cinta pertenece cada motor y por dónde transfiere la caja cada cilindro. Anota el giro, el tipo de válvula y el retorno que se verificaron. Esto permite diferenciar CW, frente al robot, y CX, junto al retiro.
3. El docente supervisa las pruebas del tablero y el robot. Para continuidad, la guía de visita prescribe tablero desenergizado. Registra los extremos comprobados y el resultado. En la prueba funcional autorizada anota estado de reposo y de actuación, fecha, responsable y evidencia. Si algo no se pudo probar, deja esa fila pendiente y señala cuál es la duda. [Guía de visita, págs. 3–8](../enunciados/Laboratorio_Visita_Tecnica_INDAEN.pdf#page=3)

**Cómo sabes que terminaste.** Puedes seguir cada una de las ocho entradas y seis salidas desde el dispositivo hasta su dirección y mostrar en la fila correspondiente qué se comprobó. Para asignar direcciones físicas en el programa toma solo las identificaciones confirmadas con el docente. [Registro de campo](registro_es.csv) · [Proyecto final, pág. 10](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=10)

## 3. En TIA Portal · Construye primero el recorrido hasta CW

| Paso | Qué haces en TIA Portal | Cómo compruebas el avance |
| --- | --- | --- |
| 1. Crear el proyecto | Agrega el S7-1200 CPU 1212C AC/DC/relé utilizando la referencia y la versión verificadas en el laboratorio. Crea una tabla de etiquetas para la mesa. | Puedes identificar P6, MB y CW por nombre y rastrear cada dirección física hasta la fila del registro. |
| 2. Preparar los datos | Crea un bloque de datos para etapa, modo, resultado guardado, contadores, alarmas y consignas de tiempo. En la tabla de observación añade la etapa, P6, la orden de MB, el tiempo transcurrido y la solicitud al ABB. | Puedes seguir una caja desde la misma tabla. Para trabajar sin hardware, usa variables internas de simulación separadas de las E/S físicas. |
| 3. Programar E0, E1 y E2 | En Ladder (Actualizado 4-dic: la rúbrica exige Ladder, en bloques separados y sin direcciones absolutas), separa marcha, avance hasta P6, posicionamiento y solicitud de lectura. Comenta cada transición con su condición. Compila y ensaya este tramo en simulación local. | Al llegar a P6, MB sigue durante el retardo. Cuando vence, se detiene y se activa `PLC_CajaEnLectura`. Conserva una traza de esa transición. |
| 4. Agregar las ramas y bloqueos | Incorpora retiro por ABB, vuelta por CZ y salida por MA/CX. Implementa el acuse, borrado del resultado, vigilancia, alarma y rearme. En simulación usa las seis señales de retorno del ABB y observa las cuatro del PLC. | Cada solicitud produce una decisión y se libera antes de la próxima lectura. Las protecciones y prioridades de la sección 1 siguen activas en todas las ramas. |
| 5. Construir y vincular el HMI | Reproduce la disposición del plano y vincula sensores, motores, válvulas, vástagos, caja y robot. Añade modo, etapa, última lectura, contadores, alarmas, reconocimiento y ajustes. | Durante la lectura, la caja está quieta frente a CW. Tras la vuelta por CZ aparece entre P4 y P5. El estado del vástago se estima por tiempo. |
| 6. Documentar la comunicación Ethernet (Actualizado 4-dic; antes PROFINET) | Con el docente, configura el enlace del PLC (192.168.125.30) con la PC Ubuntu/robot (192.168.125.1) por Ethernet, con el protocolo elegido (por ejemplo TSEND_C con IP y puerto) y el nodo ROS en Python. Documenta IP, puerto, parámetros y las señales PLC_/RB_ en su DB propio. Guarda el diagrama de red y la traza del acuse real. | La evidencia muestra el protocolo configurado y el intercambio real. Anota dónde se observa solicitud, resultado, acuse y borrado. [Interfaz del robot](../../integracion/contexto_robotica.md) |

**Ejemplo para el paso 3.** Puedes llamar `SensorP6` (Bool) a la detección y `TiempoHastaCW` (Time) al ajuste. Al detectar P6 en E1, pasa a una subetapa de posicionamiento y activa un temporizador TON mientras esa subetapa esté activa. Así el conteo continúa aunque la caja ya haya dejado atrás el sensor. Cuando vence el TON, el PLC sale de la subetapa, detiene MB y pasa a E2. Comprueba en la traza que la solicitud aparece después del retardo. El valor real de `TiempoHastaCW` se ajusta en la mesa. [Temporizadores y rúbrica](guia_01_requisitos.md)

## 4. Ejecuta el primer ensayo y guarda el resultado

Para el primer ensayo en simulación, elige modo normal y registra los contadores iniciales. Sigue **una sola caja** con una lectura dudosa y otra blanca. Puedes repetir el recorrido en la mesa cuando el docente autorice y supervise la prueba.

| Momento del primer ensayo | Evidencia esperada |
| --- | --- |
| Primera lectura frente a CW | Con MB detenido, se activa `PLC_CajaEnLectura`. El ABB simulado devuelve `RB_ResNoSeguro`. Se ve el acuse y después el borrado de las señales. |
| Vuelta corta | Con `RB_FueraDeZona` activo, CW transfiere. MC se detiene tras P3 y `T_CZ`. CZ devuelve la caja. MB pasa por P5 y P6 sin esperar otra activación de P4. |
| Segunda lectura, ahora blanca | Aparece una **nueva solicitud**, seguida de `RB_ResBlanco` y su acuse. En la rama blanca, P3 deja pasar la caja y P2 detiene MC. |
| Fin normal | P1 y `T_Fin` detienen MA. El HMI muestra retiro manual, última lectura blanca y el incremento de una recirculación y una caja blanca. |

**Criterio de cierre del primer ensayo.** La misma caja generó dos solicitudes de lectura separadas, una transferencia por CZ y una llegada a retiro manual. El contador de recirculaciones aumentó en uno y el de blancas también. Guarda una traza donde se vean ambas solicitudes y el comportamiento de MC y MA al llegar a P2. Si el comportamiento difiere, anota la etapa y las señales observadas.

**Cómo registrar los demás casos.** El caso completo `P04-SIM` de la planilla exige **dos** lecturas dudosas seguidas y una tercera blanca. Para marcarlo conforme, realiza esa variante y verifica dos recirculaciones. Usa las filas `-SIM` para simulación y `-MESA` para las pruebas físicas autorizadas. En cada una anota lo observado, conformidad, fecha, responsable y archivo de evidencia. Un nombre como `P03-SIM.png` permite relacionar la captura de una blanca en modo normal con su fila. [Protocolo de pruebas](protocolo_pruebas.csv)

**Para cerrar la entrega**, comprueba los seis escenarios obligatorios: negro, blanco, lectura no segura, modo cíclico, emergencia y falla de comunicación. Reúne el GRAFCET, la exportación comentada de TIA, el diagrama de red y la configuración Ethernet (Actualizado 4-dic), las capturas HMI, los resultados y el video de la mesa. La guía de requisitos conserva la lista completa y la rúbrica oficial A-F (entrega 15-dic 23:59 al LMS). [Guía de requisitos](guia_01_requisitos.md) · [Enunciado, pág. 11](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=11)
